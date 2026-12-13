"""Gate 4 Blocking Audit (Siti):
1. Verify all 6 shot .blend files in 40_shots/ exist and match shotlist.md frame counts (total 1080 frames = 36.0s @ 30fps).
2. Verify strict asset linking (no appended/copied blade or arena meshes, zero missing library files).
3. Evaluate EVERY frame of EVERY shot:
   - Project all bounding-box corners of Dragoon & Dranzer into Shot_Cam view (world_to_camera_view).
   - Verify 0.05 <= NDC_x <= 0.95 and 0.05 <= NDC_y <= 0.95 and depth > 0 for BOTH blades on 100% of frames.
   - Verify blade center separation >= 4.40 cm (no center ghosting) and bowl surface clearance.
4. Render 6-frame key-beat blocking strips per shot + combined 6x6 blocking contact sheet for Ardi.
"""
import json
import math
import os
import sys
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import arena_math as am  # noqa: E402

SHOTS = [
    ("shot01", "shot01_intro.blend",         1, 165, [1, 24, 55, 95, 130, 165]),
    ("shot02", "shot02_circling.blend",      1, 180, [1, 36, 72, 108, 144, 180]),
    ("shot03", "shot03_first_clash.blend",   1, 165, [1, 35, 65, 80, 105, 165]),
    ("shot04", "shot04_escalation.blend",    1, 195, [1, 55, 85, 115, 165, 195]),
    ("shot05", "shot05_climax_impact.blend", 1, 210, [1, 50, 85, 115, 155, 210]),
    ("shot06", "shot06_finish.blend",        1, 165, [1, 45, 90, 118, 140, 165]),
]


def get_blade_instances(blade_cap):
    return [ob for ob in bpy.data.objects
            if ob.type == "EMPTY" and ob.instance_type == "COLLECTION" and ob.name.startswith(f"{blade_cap}_")]


def project_blade_ndc(sc, cam, instances):
    min_x, max_x = 1e9, -1e9
    min_y, max_y = 1e9, -1e9
    min_z = 1e9
    for inst in instances:
        col = inst.instance_collection
        if col is None:
            continue
        m_inst = inst.matrix_world
        for ob in col.objects:
            if ob.type == "MESH":
                m = m_inst @ ob.matrix_world
                for c in ob.bound_box:
                    ndc = world_to_camera_view(sc, cam, m @ Vector(c))
                    min_x = min(min_x, ndc.x)
                    max_x = max(max_x, ndc.x)
                    min_y = min(min_y, ndc.y)
                    max_y = max(max_y, ndc.y)
                    min_z = min(min_z, ndc.z)
    return min_x, max_x, min_y, max_y, min_z


def tile_grid(paths, out_path, cols=6, rows=6, pad=10):
    imgs = []
    w = h = 0
    for p in paths:
        im = bpy.data.images.load(p, check_existing=False)
        w, h = im.size
        a = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        imgs.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)

    cw, ch = w + pad, h + pad
    sheet = np.zeros((rows * ch + pad, cols * cw + pad, 4), dtype=np.float32)
    sheet[:, :, 0] = 0.04
    sheet[:, :, 1] = 0.05
    sheet[:, :, 2] = 0.09
    sheet[:, :, 3] = 1.0
    for i, a in enumerate(imgs):
        r = rows - 1 - (i // cols)
        c = i % cols
        y0 = pad + r * ch
        x0 = pad + c * cw
        sheet[y0:y0 + h, x0:x0 + w] = a

    out_im = bpy.data.images.new("G4_ContactSheet", cols * cw + pad, rows * ch + pad, alpha=True)
    out_im.pixels.foreach_set(sheet.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)


def audit_and_render_shot(shot_id, fname, exp_start, exp_end, beat_frames):
    fpath = os.path.join(ROOT, "40_shots", fname)
    bpy.ops.wm.open_mainfile(filepath=fpath)
    sc = bpy.context.scene
    cam = sc.camera

    errors = []
    if (sc.render.resolution_x, sc.render.resolution_y, sc.render.fps) != (1080, 1920, 30):
        errors.append(f"Bad render spec: {sc.render.resolution_x}x{sc.render.resolution_y}@{sc.render.fps}")
    if (sc.frame_start, sc.frame_end) != (exp_start, exp_end):
        errors.append(f"Frame range mismatch: {sc.frame_start}..{sc.frame_end} vs {exp_start}..{exp_end}")

    # Verify linked libraries (12 total: 2 arena + 10 blade parts) and zero local mesh copies
    local_meshes = [o.name for o in bpy.data.objects if o.type == "MESH" and o.library is None]
    if local_meshes:
        errors.append(f"Appended/local meshes found (must be linked only): {local_meshes}")
    if len(bpy.data.libraries) < 12:
        errors.append(f"Expected >=12 linked libraries, got {len(bpy.data.libraries)}")
    missing_libs = [lib.filepath for lib in bpy.data.libraries
                    if not os.path.exists(bpy.path.abspath(lib.filepath))]
    if missing_libs:
        errors.append(f"Missing linked library files: {missing_libs}")

    drag_root = bpy.data.objects.get("Dragoon_Root")
    dran_root = bpy.data.objects.get("Dranzer_Root")
    drag_inst = get_blade_instances("Dragoon")
    dran_inst = get_blade_instances("Dranzer")
    if not drag_root or not dran_root or len(drag_inst) != 5 or len(dran_inst) != 5:
        errors.append("Missing blade root or 5 linked part instances")

    out_of_frame_frames = []
    occluded_frames = []
    min_sep_cm = 1e9
    min_dish_clearance_cm = 1e9
    ndc_bounds = {"min_x": 1.0, "max_x": 0.0, "min_y": 1.0, "max_y": 0.0}
    depsgraph = bpy.context.evaluated_depsgraph_get()

    for f in range(exp_start, exp_end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()

        p1 = drag_root.matrix_world.translation
        p2 = dran_root.matrix_world.translation
        sep = math.hypot(p1.x - p2.x, p1.y - p2.y)
        min_sep_cm = min(min_sep_cm, sep)

        c1 = p1.z - am.stadium_z(math.hypot(p1.x, p1.y))
        c2 = p2.z - am.stadium_z(math.hypot(p2.x, p2.y))
        min_dish_clearance_cm = min(min_dish_clearance_cm, c1, c2)

        cam_loc = cam.matrix_world.translation
        for bname, root_ob, insts in (("Dragoon", drag_root, drag_inst), ("Dranzer", dran_root, dran_inst)):
            nx0, nx1, ny0, ny1, nz0 = project_blade_ndc(sc, cam, insts)
            ndc_bounds["min_x"] = min(ndc_bounds["min_x"], nx0)
            ndc_bounds["max_x"] = max(ndc_bounds["max_x"], nx1)
            ndc_bounds["min_y"] = min(ndc_bounds["min_y"], ny0)
            ndc_bounds["max_y"] = max(ndc_bounds["max_y"], ny1)
            if nz0 <= 0.5 or nx0 < 0.05 or nx1 > 0.95 or ny0 < 0.05 or ny1 > 0.95:
                out_of_frame_frames.append((f, bname, round(nx0, 3), round(nx1, 3), round(ny0, 3), round(ny1, 3)))

            # Line-of-sight raycast: ensure stadium rim / launch gates / pillars don't block blade
            target_pt = root_ob.matrix_world.translation + Vector((0.0, 0.0, 1.1))
            vec = target_pt - cam_loc
            dist = vec.length
            hit, _l, _n, _i, ob, _m = sc.ray_cast(
                depsgraph, cam_loc, vec / dist, distance=max(0.1, dist - 2.6)
            )
            if hit and ob is not None and (ob.name.startswith("stadium_") or ob.name.startswith("arena_")):
                occluded_frames.append((f, bname, ob.name))

    if out_of_frame_frames:
        errors.append(f"{len(out_of_frame_frames)} frame-checks violated 0.05..0.95 NDC bounds; first 3: {out_of_frame_frames[:3]}")
    if occluded_frames:
        errors.append(f"{len(occluded_frames)} frame-checks occluded by arena/stadium geometry; first 5: {occluded_frames[:5]}")
    if min_sep_cm < 4.40:
        errors.append(f"Blade center separation too small (penetration): {min_sep_cm:.2f} cm < 4.40 cm")
    if min_dish_clearance_cm < -0.05:
        errors.append(f"Blade root sank below stadium dish: {min_dish_clearance_cm:.3f} cm")

    # Render fast blocking preview beat frames (270x480, 8 samples Eevee)
    preview_dir = os.path.join(ROOT, "40_shots", "blocking_previews")
    os.makedirs(preview_dir, exist_ok=True)
    sc.render.resolution_x = 270
    sc.render.resolution_y = 480
    sc.eevee.taa_render_samples = 8

    tile_paths = []
    for idx, bf in enumerate(beat_frames):
        sc.frame_set(bf)
        p = os.path.join(preview_dir, f"{shot_id}_f{bf:03d}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        tile_paths.append(p)

    strip_path = os.path.join(preview_dir, f"g4_{shot_id}_strip.png")
    tile_grid(tile_paths, strip_path, cols=6, rows=1, pad=8)

    report = {
        "shot": shot_id,
        "pass": len(errors) == 0,
        "frames": exp_end - exp_start + 1,
        "linked_libs": len(bpy.data.libraries),
        "min_sep_cm": round(min_sep_cm, 2),
        "min_dish_clearance_cm": round(min_dish_clearance_cm, 3),
        "ndc_bounds": {k: round(v, 3) for k, v in ndc_bounds.items()},
        "errors": errors,
        "strip": strip_path,
    }
    return report, tile_paths


def main():
    reports = []
    all_tiles = []
    total_frames = 0
    for spec in SHOTS:
        rep, tiles = audit_and_render_shot(*spec)
        reports.append(rep)
        all_tiles.extend(tiles)
        total_frames += rep["frames"]

    master_sheet = os.path.join(ROOT, "40_shots", "g4_blocking_contact_sheet.png")
    tile_grid(all_tiles, master_sheet, cols=6, rows=6, pad=10)

    out = {
        "ok": all(r["pass"] for r in reports) and total_frames == 1080,
        "total_frames": total_frames,
        "duration_s": round(total_frames / 30.0, 2),
        "master_contact_sheet": master_sheet,
        "shots": reports,
    }
    print("@@JSON@@ " + json.dumps(out))


if __name__ == "__main__":
    main()
