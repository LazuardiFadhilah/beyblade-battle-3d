"""Build Gate 3 modular Arena & Backdrop assets:
  - 20_arena/stadium.blend  (Asset_Arena_Stadium)
  - 20_arena/backdrop.blend (Asset_Arena_Backdrop)
Run qa_check.py on both, and render g3_arena_preview.png with linked blades.
Scale: 1 Blender unit = 1 cm.
"""
import json
import math
import os
import sys
import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA_SCRIPTS = "/Users/lazuardifadhilah/.hermes/skills/blender/blender-asset-qa/scripts"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, QA_SCRIPTS)

import toon_style as ts  # noqa: E402
import blade_geo as bg   # noqa: E402
import arena_math as am  # noqa: E402
import qa_check          # noqa: E402


def build_stadium():
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Arena_Stadium")
    sc.collection.children.link(col)

    m_dish = ts.get_or_create_toon_material("mat_toon_arena_dish")
    m_rim = ts.get_or_create_toon_material("mat_toon_arena_rim")
    m_mark = create_emissive_strip_material("mat_toon_arena_mark", "#4EE8FF", 1.35)
    m_blue = ts.get_or_create_toon_material("mat_toon_arena_blue")
    m_red = ts.get_or_create_toon_material("mat_toon_arena_red")
    m_dark = ts.get_or_create_toon_material("mat_toon_dark_ink")

    bm = bmesh.new()
    segs = 64

    # Build continuous watertight revolved stadium dish + outer shroud + bottom base (mat_idx=0 dish, 1 rim)
    profile = []
    # Inner dish from r=0 -> WALL_OUTER_R
    n_dish = 22
    for i in range(n_dish):
        r = (am.WALL_OUTER_R * i) / (n_dish - 1)
        profile.append((r, am.stadium_z(r), 0))
    # Outer rim top ledge & shroud lip (mat_idx=1 rim)
    profile.extend([
        (20.8, 7.25, 1),
        (23.0, 7.35, 1),
        (23.8, 7.95, 1),
        (24.3, 7.95, 1),
        (24.5, 7.00, 1),
        (24.0, 2.40, 5),
        (24.8, 0.00, 5),
        (21.0, -0.45, 5),
        (0.0,  -0.45, 5),
    ])

    # Revolve with per-ring material assignment
    rings = []
    for r, z, _ in profile:
        if r < 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segs),
                                        r * math.sin(2 * math.pi * i / segs), z))
                          for i in range(segs)])

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        mat_k = profile[k + 1][2] if len(r0) == 1 else profile[k][2]
        if len(r0) == 1:
            c = r0[0]
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((c, r1[i], r1[j]))
                f.material_index = mat_k
        elif len(r1) == 1:
            c = r1[0]
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((r0[i], c, r0[j]))
                f.material_index = mat_k
        else:
            for i in range(segs):
                j = (i + 1) % segs
                f = bm.faces.new((r0[i], r1[i], r1[j], r0[j]))
                f.material_index = mat_k

    # Add 2 opposing stylized Launch Gate Arches on the rim at +-X (Dragoon Blue / Dranzer Red)
    for sx, mat_zone in ((-1.0, 3), (1.0, 4)):
        ang_c = math.pi if sx < 0 else 0.0
        n_g = 12
        g_out, g_in = [], []
        for i in range(n_g):
            a = ang_c + math.radians(-26.0 + 52.0 * (i / (n_g - 1)))
            g_out.append((24.45 * math.cos(a), 24.45 * math.sin(a)))
            g_in.append((22.75 * math.cos(a), 22.75 * math.sin(a)))
        bg.add_extruded_ribbon_2d(bm, g_out, g_in, z_bot=7.40, z_top=9.00, bevel=0.08, mat_body=mat_zone)

    # Flush glowing cyan concentric markings embedded cleanly in dish
    for r_ring, half_w in ((5.0, 0.18), (am.DISH_CENTER_R, 0.22)):
        z_s = am.stadium_z(r_ring)
        bg.add_annular_lathe(
            bm,
            outer_rz=[(r_ring + half_w, z_s - 0.12), (r_ring + half_w, z_s + 0.055)],
            inner_rz=[(r_ring - half_w, z_s + 0.055), (r_ring - half_w, z_s - 0.12)],
            segs=48, mat_idx=2
        )

    # 4 radial center crosshair ticks joining cleanly at outer edge of inner ring (r=5.12..14.7)
    for k in range(4):
        a = k * math.pi / 2.0
        pts_o, pts_i = [], []
        for s in range(7):
            r = 5.14 + (am.DISH_CENTER_R - 5.20) * (s / 6.0)
            z = am.stadium_z(r)
            dx, dy = -0.15 * math.sin(a), 0.15 * math.cos(a)
            pts_o.append((r * math.cos(a) + dx, r * math.sin(a) + dy, z))
            pts_i.append((r * math.cos(a) - dx, r * math.sin(a) - dy, z))
        # Build strip following dish slope directly
        verts_top = []
        verts_bot = []
        for (ox, oy, oz), (ix, iy, iz) in zip(pts_o, pts_i):
            verts_top.append((bm.verts.new((ox, oy, oz + 0.05)), bm.verts.new((ix, iy, iz + 0.05))))
            verts_bot.append((bm.verts.new((ox, oy, oz - 0.10)), bm.verts.new((ix, iy, iz - 0.10))))
        for s in range(len(pts_o) - 1):
            bm.faces.new((verts_top[s][0], verts_top[s + 1][0], verts_top[s + 1][1], verts_top[s][1])).material_index = 2
            bm.faces.new((verts_bot[s][1], verts_bot[s + 1][1], verts_bot[s + 1][0], verts_bot[s][0])).material_index = 2
            bm.faces.new((verts_bot[s][0], verts_bot[s + 1][0], verts_top[s + 1][0], verts_top[s][0])).material_index = 2
            bm.faces.new((verts_top[s][1], verts_top[s + 1][1], verts_bot[s + 1][1], verts_bot[s][1])).material_index = 2
        bm.faces.new((verts_bot[0][0], verts_top[0][0], verts_top[0][1], verts_bot[0][1])).material_index = 2
        bm.faces.new((verts_top[-1][0], verts_bot[-1][0], verts_bot[-1][1], verts_top[-1][1])).material_index = 2

    ob = bg.finish_mesh_object("stadium_bowl", bm, col, [m_dish, m_rim, m_mark, m_blue, m_red, m_dark], smooth=True, auto_uv=True)
    ts.apply_global_outline(ob, 1.8)  # crisp arena scale outline (0.043 cm)

    path = os.path.join(ROOT, "20_arena", "stadium.blend")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def create_gradient_sky_material():
    """Anime vertical sky dome gradient shader (#080A18 -> #1A2352 -> #2D3D7A horizon)."""
    mat = bpy.data.materials.get("mat_toon_backdrop_sky") or bpy.data.materials.new("mat_toon_backdrop_sky")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs[1].default_value = -2.0
    mr.inputs[2].default_value = 72.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.0
    elts[0].color = ts.hex_to_linear("#3456B8")  # luminous anime horizon glow
    mid = elts.new(0.30)
    mid.color = ts.hex_to_linear("#162152")
    elts[-1].position = 0.85
    elts[-1].color = ts.hex_to_linear("#050712")  # deep night zenith

    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs[0])
    nt.links.new(mr.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mat.diffuse_color = ts.hex_to_linear("#161D40")
    return mat


def create_emissive_strip_material(name, hex_color, strength=2.4):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = ts.hex_to_linear(hex_color)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mat.diffuse_color = ts.hex_to_linear(hex_color)
    return mat


def build_backdrop():
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Arena_Backdrop")
    sc.collection.children.link(col)

    m_sky = create_gradient_sky_material()
    m_deck = ts.get_or_create_toon_material("mat_toon_backdrop_deck", "#111526", "#232A4A", rim=0.05, spec=0.0)
    m_pillar = ts.get_or_create_toon_material("mat_toon_backdrop_pillar", "#1B223C", "#2F3A66", rim=0.18, spec=0.10)
    m_glow_cyan = create_emissive_strip_material("mat_toon_glow_cyan", "#3CE2FF", 2.2)
    m_glow_red = create_emissive_strip_material("mat_toon_glow_red", "#FF4638", 2.2)

    # 1. Outer arena floor deck (sits at z=-0.46..-2.0 under stadium base, R=110 cm)
    bm_deck = bmesh.new()
    bg.add_lathe_solid(
        bm_deck,
        profile_rz=[(0.0, -2.0), (110.0, -2.0), (110.0, -0.50), (0.0, -0.50)],
        segs=48, mat_idx=0, cap_bottom=False, cap_top=False
    )
    deck_ob = bg.finish_mesh_object("arena_floor_deck", bm_deck, col, [m_deck], smooth=True, auto_uv=True)

    # 2. 12 Stylized Anime Stadium Spotlight Pillars + Upper Overhead Truss Ring
    # Placed at r=78 cm (clear of all battle camera orbits inside r<=70 cm)
    bm_pil = bmesh.new()
    for k in range(12):
        a = k * math.pi / 6.0 + math.pi / 12.0
        px, py = 78.0 * math.cos(a), 78.0 * math.sin(a)
        bg.add_box(bm_pil, px, py, 25.0, 4.4, 7.0, 52.0, rot_z=a, mat_idx=0)
        bg.add_box(bm_pil, px, py, 1.5, 6.2, 8.8, 4.4, rot_z=a, mat_idx=0)
        ix, iy = 75.5 * math.cos(a), 75.5 * math.sin(a)
        bg.add_box(bm_pil, ix, iy, 26.0, 0.8, 2.2, 44.0, rot_z=a, mat_idx=1 if k % 2 == 0 else 2)
    # Upper arena ring truss connecting all 12 towers at z = 44..49 cm
    bg.add_annular_lathe(
        bm_pil,
        outer_rz=[(79.5, 44.0), (79.5, 49.0)],
        inner_rz=[(75.4, 49.0), (75.4, 44.0)],
        segs=48, mat_idx=0
    )
    pil_ob = bg.finish_mesh_object("arena_pillars", bm_pil, col, [m_pillar, m_glow_cyan, m_glow_red], smooth=True, auto_uv=True)
    ts.apply_global_outline(pil_ob, 2.2)

    # 3. Stylized Anime Sky Cyclorama Wall (open-top cylinder R=135 cm, z=-2..130 cm)
    bm_sky = bmesh.new()
    bg.add_annular_lathe(
        bm_sky,
        outer_rz=[(139.0, -2.5), (139.0, 130.0)],
        inner_rz=[(135.0, 130.0), (135.0, -2.5)],
        segs=48, mat_idx=0
    )
    sky_ob = bg.finish_mesh_object("arena_sky_dome", bm_sky, col, [m_sky], smooth=True, auto_uv=True)
    sky_ob.visible_shadow = False

    path = os.path.join(ROOT, "20_arena", "backdrop.blend")
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def audit_arena_and_preview():
    # QA Check Stadium
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "20_arena", "stadium.blend"))
    st_ob = bpy.data.objects["stadium_bowl"]
    st_ob.modifiers[ts.MOD_OUTLINE].show_viewport = False
    st_rep = qa_check.run(objects=["stadium_bowl"], profile="game", eps=0.02, tol=0.05)

    # QA Check Backdrop
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "20_arena", "backdrop.blend"))
    for ob in bpy.data.objects:
        if ts.MOD_OUTLINE in ob.modifiers:
            ob.modifiers[ts.MOD_OUTLINE].show_viewport = False
    bd_obs = [o.name for o in bpy.data.objects if o.type == "MESH"]
    bd_rep = qa_check.run(objects=bd_obs, profile="render", eps=0.02, tol=0.05)

    # Preview Render: Link Stadium + Backdrop + Dragoon + Dranzer on dish!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = ts.setup_scene_defaults(samples=24, res_x=1080, res_y=1920)
    ts.rig_lighting_standard(sc)

    for bpath, cname in (
        (os.path.join(ROOT, "20_arena", "stadium.blend"), "Asset_Arena_Stadium"),
        (os.path.join(ROOT, "20_arena", "backdrop.blend"), "Asset_Arena_Backdrop"),
    ):
        with bpy.data.libraries.load(bpath, link=True) as (df, dt):
            dt.collections = [cname]
        for c in dt.collections:
            sc.collection.children.link(c)

    # Place Dragoon at (-4.8, -1.2) and Dranzer at (4.8, 1.2) hugging dish surface!
    parts = [("bit_chip.blend", "BitChip"), ("attack_ring.blend", "AttackRing"),
             ("weight_disk.blend", "WeightDisk"), ("spin_gear.blend", "SpinGear"), ("blade_base.blend", "BladeBase")]
    for blade_name, bx, by in (("dragoon", -4.8, -1.2), ("dranzer", 4.8, 1.2)):
        cap = blade_name.capitalize()
        r_b = math.hypot(bx, by)
        bz = am.stadium_z(r_b)
        n_surf = am.stadium_surface_normal(bx, by)
        empty = bpy.data.objects.new(f"{cap}_PreviewRoot", None)
        empty.location = (bx, by, bz)
        empty.rotation_euler = n_surf.to_track_quat("Z", "Y").to_euler()
        sc.collection.objects.link(empty)
        for fn, pc in parts:
            fp = os.path.join(ROOT, "10_blades", blade_name, fn)
            cname = f"Asset_{cap}_{pc}"
            with bpy.data.libraries.load(fp, link=True) as (df, dt):
                dt.collections = [cname]
            for col in dt.collections:
                inst = bpy.data.objects.new(f"{cap}_{pc}_Inst", None)
                inst.instance_type = "COLLECTION"
                inst.instance_collection = col
                inst.parent = empty
                sc.collection.objects.link(inst)

    # Low aggressive 9:16 portrait anime camera showing dish + rim + backdrop pillars
    cam_d = bpy.data.cameras.new("G3_Preview_Cam")
    cam_d.lens = 38
    cam = bpy.data.objects.new("G3_Preview_Cam", cam_d)
    sc.collection.objects.link(cam)
    cam.location = (0.0, -34.0, 17.5)
    direction = (Vector((0.0, 0.0, 2.5)) - cam.location).normalized()
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    out_png = os.path.join(ROOT, "20_arena", "g3_arena_preview.png")
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

    return {
        "ok": True,
        "stadium_qa": {"pass": st_rep["pass"], "tris": st_rep["objects"]["stadium_bowl"]["tris"], "errors": st_rep["errors"]},
        "backdrop_qa": {"pass": bd_rep["pass"], "errors": bd_rep["errors"]},
        "preview": out_png,
    }


def main():
    build_stadium()
    build_backdrop()
    res = audit_arena_and_preview()
    print("@@JSON@@ " + json.dumps(res))


if __name__ == "__main__":
    main()
