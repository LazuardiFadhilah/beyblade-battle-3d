"""Gate 2 QA & 8-Angle Turntable Renderer for Dragoon S and Dranzer S.

Performs:
1. Automated qa_check.py audit per-part AND assembled 5-part blade (no non-manifold,
   no flipped normals, no loose verts, no n-gons, no z-fighting, no floating parts,
   applied scale, total tris <= 20k per blade, naming convention check).
2. 8-angle Eevee turntable renders (960x1920 each, standard lighting rig) tiled into
   a 4x2 contact sheet + 200px thumbnail readability check + side-by-side comparison.
"""
import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA_SCRIPTS = "/Users/lazuardifadhilah/.hermes/skills/blender/blender-asset-qa/scripts"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, QA_SCRIPTS)

import toon_style as ts  # noqa: E402
import qa_check          # noqa: E402

PARTS = [
    ("bit_chip.blend", "BitChip"),
    ("attack_ring.blend", "AttackRing"),
    ("weight_disk.blend", "WeightDisk"),
    ("spin_gear.blend", "SpinGear"),
    ("blade_base.blend", "BladeBase"),
]


def load_assembled_blade(blade_name, link=False):
    """Load all 5 parts of a blade into a fresh scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = ts.setup_scene_defaults(samples=24, res_x=960, res_y=1920)
    cap = blade_name.capitalize()
    blade_dir = os.path.join(ROOT, "10_blades", blade_name)

    loaded_objs = []
    for fname, part_cap in PARTS:
        fpath = os.path.join(blade_dir, fname)
        col_name = f"Asset_{cap}_{part_cap}"
        with bpy.data.libraries.load(fpath, link=link) as (data_from, data_to):
            if col_name in data_from.collections:
                data_to.collections = [col_name]
            else:
                raise RuntimeError(f"Missing collection {col_name} in {fpath}")
        for col in data_to.collections:
            if col is not None:
                sc.collection.children.link(col)
                for ob in col.objects:
                    if ob.type == "MESH":
                        loaded_objs.append(ob)
    return sc, loaded_objs


def audit_blade(blade_name):
    """Run Siti's strict Gate 2 geometry & convention checks."""
    # Check each part standalone first (with outline modifier hidden during mesh QA)
    part_reports = {}
    total_tris = 0
    naming_errors = []

    for fname, part_cap in PARTS:
        fpath = os.path.join(ROOT, "10_blades", blade_name, fname)
        bpy.ops.wm.open_mainfile(filepath=fpath)
        mesh_obs = [o for o in bpy.data.objects if o.type == "MESH"]
        for ob in mesh_obs:
            if " " in ob.name or ".00" in ob.name or not ob.name.startswith(blade_name + "_"):
                naming_errors.append(f"Bad object name: {ob.name}")
            for s in ob.material_slots:
                if s.material and (not s.material.name.startswith("mat_")) and (not s.material.name.startswith("NPR_")):
                    naming_errors.append(f"Bad material name on {ob.name}: {s.material.name}")
            md = ob.modifiers.get(ts.MOD_OUTLINE)
            if md:
                md.show_viewport = False
                md.show_render = False
        rep = qa_check.run(objects=[o.name for o in mesh_obs], profile="game", eps=0.02, tol=0.05)
        part_tris = sum(m["tris"] for m in rep["objects"].values())
        total_tris += part_tris
        part_reports[fname] = {
            "pass": rep["pass"],
            "tris": part_tris,
            "ngons": sum(m["ngons"] for m in rep["objects"].values()),
            "nonmanifold": sum(m["nonmanifold_edges"] for m in rep["objects"].values()),
            "inside_out": sum(m["inside_out_islands"] for m in rep["objects"].values()),
            "loose_verts": sum(m["loose_verts"] for m in rep["objects"].values()),
            "errors": rep["errors"],
            "warnings": rep["warnings"],
        }

    # Now check assembled 5-part blade together (ground_z, z-fighting between parts, floating)
    sc, obs = load_assembled_blade(blade_name, link=False)
    for ob in obs:
        md = ob.modifiers.get(ts.MOD_OUTLINE)
        if md:
            md.show_viewport = False
            md.show_render = False
    asm_rep = qa_check.run(objects=[o.name for o in obs], profile="game", eps=0.02, tol=0.05)

    passed = (
        all(p["pass"] for p in part_reports.values())
        and asm_rep["pass"]
        and total_tris <= 20000
        and not naming_errors
        and asm_rep["ground_z"] is not None
        and abs(asm_rep["ground_z"]) <= 0.05
    )

    return {
        "blade": blade_name,
        "pass": passed,
        "total_tris": total_tris,
        "tri_budget": 20000,
        "ground_z": asm_rep["ground_z"],
        "naming_errors": naming_errors,
        "assembled_errors": asm_rep["errors"],
        "assembled_warnings": asm_rep["warnings"],
        "parts": part_reports,
    }


def tile_images_grid(paths, out_path, cols=4, rows=2, pad=20):
    """Tile equal-sized PNGs into a grid contact sheet with clean dark margin padding."""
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
    sheet[:, :, 0] = 0.03
    sheet[:, :, 1] = 0.04
    sheet[:, :, 2] = 0.08
    sheet[:, :, 3] = 1.0
    for i, a in enumerate(imgs):
        r = rows - 1 - (i // cols)
        c = i % cols
        y0 = pad + r * ch
        x0 = pad + c * cw
        sheet[y0:y0 + h, x0:x0 + w] = a

    out_im = bpy.data.images.new("TurntableSheet", cols * cw + pad, rows * ch + pad, alpha=True)
    out_im.pixels.foreach_set(sheet.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)


def render_turntable(blade_name):
    """Render 8 angles (960x1920) under standard lighting rig + 4x2 contact sheet."""
    sc, obs = load_assembled_blade(blade_name, link=True)
    ts.rig_lighting_standard(sc)
    sc.render.resolution_x = 960
    sc.render.resolution_y = 1920
    sc.eevee.taa_render_samples = 24

    # Compact pedestal so blade + base frame cleanly inside 960x1920 without clipping borders
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.4, depth=0.18, location=(0, 0, -0.095))
    ped = bpy.context.active_object
    ped.name = "QA_Pedestal"
    ped.data.materials.append(ts.get_or_create_toon_material("mat_toon_arena_dish"))

    cam_d = bpy.data.cameras.new("Turntable_Cam")
    cam_d.lens = 65
    cam = bpy.data.objects.new("Turntable_Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    out_dir = os.path.join(ROOT, "10_blades", blade_name, "turntable_frames")
    os.makedirs(out_dir, exist_ok=True)
    target = Vector((0.0, 0.0, 1.15))

    # 8 angles: framed cleanly with breathing room inside 960x1920 portrait
    angles = [
        ("01_front",      0.0,   28.0, 14.2),
        ("02_front_r",   45.0,   28.0, 14.2),
        ("03_right",     90.0,   28.0, 14.2),
        ("04_back_r",   135.0,   28.0, 14.2),
        ("05_back",     180.0,   28.0, 14.2),
        ("06_left",     270.0,   28.0, 14.2),
        ("07_top_hero",  25.0,   72.0, 13.5),
        ("08_low_base", 315.0,   -6.0, 14.2),
    ]
    paths = []
    for label, az_deg, el_deg, dist in angles:
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        cx = dist * math.cos(el) * math.sin(az)
        cy = -dist * math.cos(el) * math.cos(az)
        cz = 1.25 + dist * math.sin(el)
        cam.location = (cx, cy, cz)
        direction = (target - cam.location).normalized()
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

        p = os.path.join(out_dir, f"{blade_name}_{label}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)

    # Downscale copies for compact 4x2 contact sheet (each tile 480x960 -> sheet 1920x1920)
    compact_paths = []
    for p in paths:
        im = bpy.data.images.load(p, check_existing=False)
        im.scale(480, 960)
        cp = p.replace(".png", "_half.png")
        im.filepath_raw = cp
        im.file_format = "PNG"
        im.save()
        bpy.data.images.remove(im)
        compact_paths.append(cp)

    sheet_path = os.path.join(ROOT, "10_blades", blade_name, "turntable_8angles.png")
    tile_images_grid(compact_paths, sheet_path, cols=4, rows=2)
    for cp in compact_paths:
        os.remove(cp)
    return sheet_path, paths


def render_hero_comparison():
    """Render Dragoon S vs Dranzer S side-by-side + 200px thumbnail readability test."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = ts.setup_scene_defaults(samples=32, res_x=1280, res_y=720)
    ts.rig_lighting_standard(sc)

    # Link both blades under Empty parents placed side-by-side
    for blade_name, xpos in (("dragoon", -3.3), ("dranzer", 3.3)):
        cap = blade_name.capitalize()
        blade_dir = os.path.join(ROOT, "10_blades", blade_name)
        root_empty = bpy.data.objects.new(f"{cap}_Root", None)
        root_empty.location = (xpos, 0.0, 0.0)
        root_empty.rotation_euler = (0.0, 0.0, math.radians(-20.0 if blade_name == "dragoon" else 20.0))
        sc.collection.objects.link(root_empty)

        for fname, part_cap in PARTS:
            fpath = os.path.join(blade_dir, fname)
            col_name = f"Asset_{cap}_{part_cap}"
            with bpy.data.libraries.load(fpath, link=True) as (df, dt):
                dt.collections = [col_name]
            for col in dt.collections:
                inst = bpy.data.objects.new(f"{cap}_{part_cap}_Inst", None)
                inst.instance_type = "COLLECTION"
                inst.instance_collection = col
                inst.parent = root_empty
                sc.collection.objects.link(inst)

    # Stadium slate disc
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=16.0, depth=0.4, location=(0, 0, -0.205))
    dish = bpy.context.active_object
    dish.name = "Hero_Arena_Dish"
    dish.data.materials.append(ts.get_or_create_toon_material("mat_toon_arena_dish"))

    cam_d = bpy.data.cameras.new("Hero_Cam")
    cam_d.lens = 60
    cam = bpy.data.objects.new("Hero_Cam", cam_d)
    sc.collection.objects.link(cam)
    cam.location = (0.0, -11.5, 8.8)
    direction = (Vector((0.0, 0.0, 1.15)) - cam.location).normalized()
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    hero_out = os.path.join(ROOT, "10_blades", "g2_hero_comparison.png")
    sc.render.filepath = hero_out
    bpy.ops.render.render(write_still=True)

    # Also save 200px wide thumbnail test (PRD Gate 2: silhouette reads at ~200px wide)
    im = bpy.data.images.load(hero_out, check_existing=False)
    im.scale(200, 112)
    thumb_out = os.path.join(ROOT, "10_blades", "g2_thumbnail_200px.png")
    im.filepath_raw = thumb_out
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    return hero_out, thumb_out


def main():
    reports = {
        "dragoon": audit_blade("dragoon"),
        "dranzer": audit_blade("dranzer"),
    }
    dragoon_sheet, _ = render_turntable("dragoon")
    dranzer_sheet, _ = render_turntable("dranzer")
    hero_out, thumb_out = render_hero_comparison()

    out = {
        "ok": True,
        "audit": reports,
        "renders": {
            "dragoon_turntable": dragoon_sheet,
            "dranzer_turntable": dranzer_sheet,
            "hero_comparison": hero_out,
            "thumbnail_200px": thumb_out,
        },
    }
    print("@@JSON@@ " + json.dumps(out))


if __name__ == "__main__":
    main()
