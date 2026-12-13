"""Render Clean 3D Base Frames for v2 (zero 3D cone VFX, real EEVEE rotational motion blur)
and export exact 2D screen coordinates (v2_clean_meta.json) for 2D Sakuga compositing.

Usage:
  blender -b --factory-startup -P scripts/render_clean_v2.py -- --mode sample
  blender -b --factory-startup -P scripts/render_clean_v2.py -- --mode full
"""
import argparse
import json
import math
import os
import sys
import time
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SHOTS_V2 = [
    ("shot01", "shot01_launch.blend",   1, 60),
    ("shot02", "shot02_chase.blend",    1, 75),
    ("shot03", "shot03_closeup.blend",  1, 55),
    ("shot04", "shot04_clash1.blend",   1, 65),
    ("shot05", "shot05_exchange.blend", 1, 75),
    ("shot06", "shot06_climax.blend",   1, 85),
    ("shot07", "shot07_spinout.blend",  1, 65),
    ("shot08", "shot08_finish.blend",   1, 60),
]

CLASH_FRAMES = {
    "shot01": [18],
    "shot02": [],
    "shot03": [],
    "shot04": [24],
    "shot05": [22, 50],
    "shot06": [26, 45],
    "shot07": [],
    "shot08": [],
}

SAMPLE_SPECS = [
    ("shot01", 19),
    ("shot02", 38),
    ("shot03", 35),
    ("shot04", 24),
    ("shot04", 26),
    ("shot06", 46),
]

BURST_SAMPLE_SPECS = [
    ("shot06", 45),
    ("shot06", 52),
    ("shot06", 68),
    ("shot07", 30),
]

PART_PIVOTS = {
    "BitChip": 2.55,
    "AttackRing": 2.15,
    "WeightDisk": 1.70,
    "SpinGear": 1.35,
    "BladeBase": 0.55,
}


def prepare_clean_scene(sc):
    """Hide rigid 3D VFX meshes, disable raw B&W compositor, enable smooth EEVEE motion blur."""
    for ob in bpy.data.objects:
        if ob.name.startswith("VFX_"):
            ob.hide_render = True
            ob.hide_viewport = True
            if ob.animation_data:
                ob.animation_data_clear()

    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.eevee.taa_render_samples = 12
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.35
    if hasattr(sc.eevee, "motion_blur_steps"):
        sc.eevee.motion_blur_steps = 12
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.use_compositing = False
    sc.view_settings.view_transform = "Standard"


def project_blade(sc, cam, root_ob):
    """Return [px, py, radius_px, visible] in 1080x1920 image pixel space (y=0 top)."""
    w_pos = root_ob.matrix_world.translation + Vector((0.0, 0.0, 1.1))
    ndc = world_to_camera_view(sc, cam, w_pos)
    px = ndc.x * 1080.0
    py = (1.0 - ndc.y) * 1920.0
    # Estimate screen-space blade radius (2.4 cm blade)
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


def run_sample(specs=None, sub_dir="v2_clean_sample"):
    specs = specs or SAMPLE_SPECS
    out_dir = os.path.join(ROOT, "50_render", sub_dir)
    os.makedirs(out_dir, exist_ok=True)
    meta = []
    t0 = time.perf_counter()

    # For sample mode, also export 8-frame trail history before each target frame
    shot_map = {s[0]: s[1] for s in SHOTS_V2}
    for idx, (sid, fnum) in enumerate(specs):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "40_shots", "v2", shot_map[sid]))
        sc = bpy.context.scene
        prepare_clean_scene(sc)

        trail_d, trail_r = [], []
        for hf in range(max(1, fnum - 7), fnum + 1):
            sc.frame_set(hf)
            bpy.context.view_layer.update()
            m = collect_frame_meta(sc, sid, hf, idx + 1)
            trail_d.append(m["dragoon"])
            trail_r.append(m["dranzer"])

        sc.frame_set(fnum)
        bpy.context.view_layer.update()
        fm = collect_frame_meta(sc, sid, fnum, idx + 1)
        fm["trail_dragoon"] = trail_d
        fm["trail_dranzer"] = trail_r
        meta.append(fm)

        sc.render.filepath = os.path.join(out_dir, f"clean_{idx:02d}.png")
        bpy.ops.render.render(write_still=True)

    meta_path = os.path.join(out_dir, "sample_meta.json")
    with open(meta_path, "w") as fp:
        json.dump(meta, fp, indent=2)

    elapsed = time.perf_counter() - t0
    print("@@JSON@@ " + json.dumps({
        "ok": True, "samples": len(specs),
        "avg_sec": round(elapsed / len(specs), 2),
        "est_full_min": round((elapsed / len(specs)) * 540.0 / 60.0, 2),
        "meta": meta_path,
    }))


def run_full(shots_filter=None):
    out_dir = os.path.join(ROOT, "50_render", "frames_v2_clean")
    os.makedirs(out_dir, exist_ok=True)
    meta_path = os.path.join(ROOT, "50_render", "v2_clean_meta.json")

    existing_by_gf = {}
    if shots_filter and os.path.exists(meta_path):
        with open(meta_path) as fp:
            for item in json.load(fp):
                existing_by_gf[item["global_frame"]] = item

    meta = []
    global_idx = 1
    rendered_count = 0
    t0 = time.perf_counter()

    for sid, fn, fs, fe in SHOTS_V2:
        if shots_filter and sid not in shots_filter:
            for f in range(fs, fe + 1):
                if global_idx not in existing_by_gf:
                    raise RuntimeError(f"Missing existing metadata for global_frame={global_idx} ({sid})")
                meta.append(existing_by_gf[global_idx])
                global_idx += 1
            continue

        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "40_shots", "v2", fn))
        sc = bpy.context.scene
        prepare_clean_scene(sc)
        for f in range(fs, fe + 1):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            meta.append(collect_frame_meta(sc, sid, f, global_idx))
            sc.render.filepath = os.path.join(out_dir, f"frame_{global_idx:04d}.png")
            bpy.ops.render.render(write_still=True)
            global_idx += 1
            rendered_count += 1

    with open(meta_path, "w") as fp:
        json.dump(meta, fp)

    print("@@JSON@@ " + json.dumps({
        "ok": True,
        "rendered_frames": rendered_count,
        "total_frames": len(meta),
        "elapsed_min": round((time.perf_counter() - t0) / 60.0, 2),
        "meta": meta_path,
    }))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sample", "burst_sample", "full"], default="sample")
    ap.add_argument("--shots", nargs="*", default=None)
    args = ap.parse_args(argv)
    if args.mode == "sample":
        run_sample()
    elif args.mode == "burst_sample":
        run_sample(BURST_SAMPLE_SPECS, "v2_burst_sample")
    else:
        run_full(set(args.shots) if args.shots else None)


if __name__ == "__main__":
    main()
