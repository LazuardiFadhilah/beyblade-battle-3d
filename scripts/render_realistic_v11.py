"""Render v10 Ultra-Real Live-Action CGI Base Frames (570 frames = 19.0s @ 30fps).

Usage:
  blender -b --factory-startup -P scripts/render_realistic_v10.py -- --mode sample
  blender -b --factory-startup -P scripts/render_realistic_v10.py -- --mode full
"""
import argparse
import json
import os
import sys
import time
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import realistic_v11_style as rs10  # noqa: E402

SHOTS_V7 = [
    ("shot01", "shot01_launch.blend",   1, 90),
    ("shot02", "shot02_chase.blend",    1, 65),
    ("shot03", "shot03_closeup.blend",  1, 50),
    ("shot04", "shot04_clash1.blend",   1, 65),
    ("shot05", "shot05_exchange.blend", 1, 75),
    ("shot06", "shot06_climax.blend",   1, 95),
    ("shot07", "shot07_wreckage.blend", 1, 65),
    ("shot08", "shot08_finish.blend",   1, 65),
]

SAMPLE_SPECS = [
    ("shot01", 67),
    ("shot03", 32),
    ("shot04", 25),
    ("shot06", 44),
    ("shot07", 35),
]

PART_PIVOTS = {
    "BitChip": 2.55,
    "AttackRing": 2.15,
    "WeightDisk": 1.70,
    "SpinGear": 1.35,
    "BladeBase": 0.55,
}


def project_blade(sc, cam, root_ob):
    w_pos = root_ob.matrix_world.translation + Vector((0.0, 0.0, 1.1))
    ndc = world_to_camera_view(sc, cam, w_pos)
    px = ndc.x * 1080.0
    py = (1.0 - ndc.y) * 1920.0
    cam_right = cam.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))
    ndc_edge = world_to_camera_view(sc, cam, w_pos + cam_right * 2.4)
    rad_px = abs(ndc_edge.x - ndc.x) * 1080.0
    vis = (ndc.z > 0.5) and (-120 <= px <= 1200) and (-120 <= py <= 2040)
    return [round(px, 2), round(py, 2), round(max(12.0, rad_px), 2), bool(vis)]


def collect_frame_meta(sc, sid, local_f, global_f):
    cam = bpy.data.objects["Shot_Cam"]
    d_root = bpy.data.objects["Dragoon_Root"]
    r_root = bpy.data.objects["Dranzer_Root"]
    d_pt = project_blade(sc, cam, d_root)
    r_pt = project_blade(sc, cam, r_root)
    if sid == "shot01" and local_f <= 58:
        d_pt[3] = False
        r_pt[3] = False

    clash_mid = None
    if sid in ("shot04", "shot05", "shot06"):
        mid_w = 0.5 * (d_root.matrix_world.translation + r_root.matrix_world.translation) + Vector((0.0, 0.0, 1.1))
        ndc_m = world_to_camera_view(sc, cam, mid_w)
        clash_mid = [round(ndc_m.x * 1080.0, 2), round((1.0 - ndc_m.y) * 1920.0, 2)]

    parts_2d = {}
    if sid in ("shot06", "shot07", "shot08"):
        for pname, pz in PART_PIVOTS.items():
            ob = bpy.data.objects.get(f"Dranzer_{pname}_Inst")
            if ob is not None:
                pw = ob.matrix_world @ Vector((0.0, 0.0, pz))
                ndc_p = world_to_camera_view(sc, cam, pw)
                px, py = ndc_p.x * 1080.0, (1.0 - ndc_p.y) * 1920.0
                vis = (ndc_p.z > 0.5) and (-120 <= px <= 1200) and (-120 <= py <= 2040)
                parts_2d[pname] = [round(px, 2), round(py, 2), bool(vis)]

    return {
        "global_frame": global_f,
        "shot_id": sid,
        "local_frame": local_f,
        "dragoon": d_pt,
        "dranzer": r_pt,
        "clash_xy": clash_mid,
        "dranzer_parts": parts_2d,
    }


def run_sample():
    out_dir = os.path.join(ROOT, "50_render", "v11_real_sample")
    os.makedirs(out_dir, exist_ok=True)
    meta = []
    t0 = time.perf_counter()
    shot_map = {s[0]: s[1] for s in SHOTS_V7}

    for idx, (sid, fnum) in enumerate(SAMPLE_SPECS):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "40_shots", "v7", shot_map[sid]))
        sc = bpy.context.scene
        sparks = rs10.apply_v10_overhaul(sc, samples=16, mb_steps=8)
        sc.frame_set(fnum)
        bpy.context.view_layer.update()
        rs10.update_3d_clash_fx_for_frame(sid, fnum, sparks)
        rs10.apply_handheld_camera_micro_drift(sid, fnum)
        bpy.context.view_layer.update()
        meta.append(collect_frame_meta(sc, sid, fnum, idx + 1))
        sc.render.filepath = os.path.join(out_dir, f"v10_{idx:02d}_{sid}_f{fnum}.png")
        bpy.ops.render.render(write_still=True)

    meta_path = os.path.join(out_dir, "sample_meta.json")
    with open(meta_path, "w") as fp:
        json.dump(meta, fp, indent=2)

    elapsed = time.perf_counter() - t0
    print("@@JSON@@ " + json.dumps({
        "ok": True, "samples": len(SAMPLE_SPECS),
        "avg_sec": round(elapsed / len(SAMPLE_SPECS), 2),
        "est_full_min": round((elapsed / len(SAMPLE_SPECS)) * 570.0 / 60.0, 2),
        "out_dir": out_dir,
    }))


def run_full():
    out_dir = os.path.join(ROOT, "50_render", "frames_v11_real")
    os.makedirs(out_dir, exist_ok=True)
    meta = []
    global_idx = 1
    t0 = time.perf_counter()

    for sid, fn, fs, fe in SHOTS_V7:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "40_shots", "v7", fn))
        sc = bpy.context.scene
        sparks = rs10.apply_v10_overhaul(sc, samples=16, mb_steps=8)
        for f in range(fs, fe + 1):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            rs10.update_3d_clash_fx_for_frame(sid, f, sparks)
            rs10.apply_handheld_camera_micro_drift(sid, f)
            bpy.context.view_layer.update()
            meta.append(collect_frame_meta(sc, sid, f, global_idx))
            sc.render.filepath = os.path.join(out_dir, f"frame_{global_idx:04d}.png")
            bpy.ops.render.render(write_still=True)
            global_idx += 1

    meta_path = os.path.join(ROOT, "50_render", "v11_real_meta.json")
    with open(meta_path, "w") as fp:
        json.dump(meta, fp)

    print("@@JSON@@ " + json.dumps({
        "ok": True, "total_frames": len(meta),
        "elapsed_min": round((time.perf_counter() - t0) / 60.0, 2),
        "meta": meta_path,
    }))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sample", "full"], default="sample")
    args = ap.parse_args(argv)
    if args.mode == "sample":
        run_sample()
    else:
        run_full()


if __name__ == "__main__":
    main()
