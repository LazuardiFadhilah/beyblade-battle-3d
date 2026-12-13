"""Build Gate 3 modular Arena & Backdrop assets (Opsi A — 1:1 Anime Bakuten Shoot):
  - 20_arena/stadium.blend  (Asset_Arena_Stadium: textured dish, panel rim, clamps, vents,
                             mechanical launch gates, outer buttress ribs, clear guard shield)
  - 20_arena/backdrop.blend (Asset_Arena_Backdrop: textured tech deck, pedestal clamps,
                             12 tiered grandstands + silhouette crowd, floodlight towers,
                             double overhead truss, 4 scoreboard banners, anime sky dome)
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


def create_guard_shield_material():
    """Semi-transparent anime polycarbonate stadium barrier with bright Fresnel rim."""
    mat = bpy.data.materials.get("mat_toon_arena_guard") or bpy.data.materials.new("mat_toon_arena_guard")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = ts.hex_to_linear("#9EE8FF")
    em.inputs["Strength"].default_value = 1.25

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs[1].default_value = 0.0
    mr.inputs[2].default_value = 1.0
    mr.inputs[3].default_value = 0.16
    mr.inputs[4].default_value = 0.62

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mr.inputs[0])
    nt.links.new(mr.outputs[0], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.diffuse_color = (0.62, 0.90, 1.0, 0.26)
    return mat


def create_gradient_sky_material():
    """Anime vertical sky dome gradient shader (#050712 -> #162152 -> #3E64CC horizon)."""
    mat = bpy.data.materials.get("mat_toon_backdrop_sky") or bpy.data.materials.new("mat_toon_backdrop_sky")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs[1].default_value = -2.0
    mr.inputs[2].default_value = 88.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.0
    elts[0].color = ts.hex_to_linear("#3E64CC")
    mid = elts.new(0.28)
    mid.color = ts.hex_to_linear("#162152")
    elts[-1].position = 0.85
    elts[-1].color = ts.hex_to_linear("#050712")

    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs[0])
    nt.links.new(mr.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mat.diffuse_color = ts.hex_to_linear("#161D40")
    return mat


def add_oriented_arc_prism(bm, a0, a1, r_in, r_out, z_bot, z_top, segs=6, bevel=0.06, mat_idx=0):
    """Build a closed beveled curved sector block between angles a0..a1."""
    pts_2d = []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        pts_2d.append((r_out * math.cos(a), r_out * math.sin(a)))
    for i in range(segs, -1, -1):
        a = a0 + (a1 - a0) * (i / segs)
        pts_2d.append((r_in * math.cos(a), r_in * math.sin(a)))
    return bg.add_prism_from_2d(bm, pts_2d, z_bot=z_bot, z_top=z_top, bevel=bevel, mat_body=mat_idx)


def build_stadium():
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Arena_Stadium")
    sc.collection.children.link(col)

    dish_tex = os.path.join(ROOT, "20_arena", "textures", "T_Stadium_Dish.png")
    m_dish = ts.get_or_create_textured_toon_material(
        "mat_toon_arena_dish", dish_tex, shadow_hex="#5A637D", rim=0.08, spec=0.05
    )
    m_rim = ts.get_or_create_toon_material("mat_toon_arena_rim")
    m_mark = create_emissive_strip_material("mat_toon_arena_mark", "#4EE8FF", 1.35)
    m_blue = ts.get_or_create_toon_material("mat_toon_arena_blue")
    m_red = ts.get_or_create_toon_material("mat_toon_arena_red")
    m_dark = ts.get_or_create_toon_material("mat_toon_dark_ink")
    m_metal = ts.get_or_create_toon_material("mat_toon_silver_cool")
    m_yellow = ts.get_or_create_toon_material("mat_toon_dranzer_yellow")
    m_glow_cyan = create_emissive_strip_material("mat_toon_glow_cyan", "#3CE2FF", 2.2)
    m_glow_red = create_emissive_strip_material("mat_toon_glow_red", "#FF4638", 2.2)
    m_guard = create_guard_shield_material()

    bm = bmesh.new()
    segs = 64

    # 1. Continuous watertight revolved stadium dish + stepped rim + outer shroud
    profile = []
    n_dish = 24
    for i in range(n_dish):
        r = (am.WALL_OUTER_R * i) / (n_dish - 1)
        profile.append((r, am.stadium_z(r), 0))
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

    # 2. Molded Rim Vents, Fastener Rivets & 4 Structural Guard Clamps (away from +-X gates)
    for k in range(16):
        a = (k + 0.5) * (2.0 * math.pi / 16.0)
        if abs(math.sin(a)) < 0.48:
            continue
        bg.add_box(bm, 21.85 * math.cos(a), 21.85 * math.sin(a), 7.26, 0.90, 1.75, 0.28, rot_z=a, mat_idx=5)
        bg.add_box(bm, 23.45 * math.cos(a), 23.45 * math.sin(a), 7.76, 0.48, 0.48, 0.34, rot_z=a, mat_idx=6)

    # 4 Heavy Rim Clamps holding the clear polycarbonate guard shield (67.5, 112.5, 247.5, 292.5 deg)
    for k in range(8):
        a = k * (math.pi / 4.0) + math.pi / 8.0
        if abs(math.sin(a)) < 0.48:
            continue
        bg.add_box(bm, 23.45 * math.cos(a), 23.45 * math.sin(a), 7.75, 1.55, 1.90, 1.50, rot_z=a, mat_idx=5)
        bg.add_box(bm, 23.45 * math.cos(a), 23.45 * math.sin(a), 8.65, 1.25, 1.45, 0.40, rot_z=a, mat_idx=6)

    # 12 Outer Shroud Buttress Ribs around lower stadium wall (bottom z=0.15 clear of base slant)
    for k in range(12):
        a = k * (math.pi / 6.0) + math.pi / 12.0
        bg.add_box(bm, 24.40 * math.cos(a), 24.40 * math.sin(a), 3.45, 1.05, 1.40, 6.60, rot_z=a, mat_idx=5)
        bg.add_box(bm, 24.65 * math.cos(a), 24.65 * math.sin(a), 6.20, 0.70, 1.00, 1.15, rot_z=a, mat_idx=6)

    # 3. Two Mechanical Anime Launch Gate Bays (-X Blue Dragoon, +X Red Dranzer)
    for sx, mat_zone, mat_glow in ((-1.0, 3, 8), (1.0, 4, 9)):
        ang_c = math.pi if sx < 0 else 0.0
        n_g = 12
        g_out, g_in = [], []
        for i in range(n_g):
            a = ang_c + math.radians(-24.0 + 48.0 * (i / (n_g - 1)))
            g_out.append((24.65 * math.cos(a), 24.65 * math.sin(a)))
            g_in.append((22.55 * math.cos(a), 22.55 * math.sin(a)))
        bg.add_extruded_ribbon_2d(bm, g_out, g_in, z_bot=7.20, z_top=8.95, bevel=0.09, mat_body=mat_zone)

        # Side mechanical clamp arms + metal brackets flanking the +-24 deg gate ends cleanly
        for da in (-25.5, 25.5):
            aa = ang_c + math.radians(da)
            bg.add_box(bm, 23.62 * math.cos(aa), 23.62 * math.sin(aa), 8.15, 2.45, 1.65, 1.95, rot_z=aa, mat_idx=6)
            bg.add_box(bm, 23.62 * math.cos(aa), 23.62 * math.sin(aa), 9.08, 1.80, 1.15, 0.36, rot_z=aa, mat_idx=5)

        # 3 Dark cooling vents + glowing ready strip on gate crown
        for da in (-9.0, 0.0, 9.0):
            aa = ang_c + math.radians(da)
            bg.add_box(bm, 23.88 * math.cos(aa), 23.88 * math.sin(aa), 8.88, 0.85, 1.45, 0.36, rot_z=aa, mat_idx=5)
        bg.add_box(bm, 22.66 * math.cos(ang_c), 22.66 * math.sin(ang_c), 8.45, 0.50, 6.10, 0.32, rot_z=ang_c, mat_idx=mat_glow)

        # Warning hazard stripes on BOTH outer face AND top bevel crown of each gate
        for k_h, da in enumerate((-14.0, -7.0, 0.0, 7.0, 14.0)):
            aa = ang_c + math.radians(da)
            bg.add_box(bm, 24.72 * math.cos(aa), 24.72 * math.sin(aa), 7.68, 0.34, 1.25, 0.48,
                       rot_z=aa, mat_idx=7 if k_h % 2 == 0 else 5)
            bg.add_box(bm, 23.15 * math.cos(aa), 23.15 * math.sin(aa), 9.02, 0.90, 1.25, 0.22,
                       rot_z=aa, mat_idx=7 if k_h % 2 == 0 else 5)

    # 4. Flush glowing cyan concentric markings embedded cleanly in dish
    for r_ring, half_w in ((5.0, 0.16), (am.DISH_CENTER_R, 0.20)):
        z_s = am.stadium_z(r_ring)
        bg.add_annular_lathe(
            bm,
            outer_rz=[(r_ring + half_w, z_s - 0.12), (r_ring + half_w, z_s + 0.055)],
            inner_rz=[(r_ring - half_w, z_s + 0.055), (r_ring - half_w, z_s - 0.12)],
            segs=48, mat_idx=2
        )

    for k in range(4):
        a = k * math.pi / 2.0
        pts_o, pts_i = [], []
        for s in range(7):
            r = 5.14 + (am.DISH_CENTER_R - 5.20) * (s / 6.0)
            z = am.stadium_z(r)
            dx, dy = -0.13 * math.sin(a), 0.13 * math.cos(a)
            pts_o.append((r * math.cos(a) + dx, r * math.sin(a) + dy, z))
            pts_i.append((r * math.cos(a) - dx, r * math.sin(a) - dy, z))
        verts_top, verts_bot = [], []
        for (ox, oy, oz), (ix, iy, iz) in zip(pts_o, pts_i):
            verts_top.append((bm.verts.new((ox, oy, oz + 0.045)), bm.verts.new((ix, iy, iz + 0.045))))
            verts_bot.append((bm.verts.new((ox, oy, oz - 0.10)), bm.verts.new((ix, iy, iz - 0.10))))
        for s in range(len(pts_o) - 1):
            bm.faces.new((verts_top[s][0], verts_top[s + 1][0], verts_top[s + 1][1], verts_top[s][1])).material_index = 2
            bm.faces.new((verts_bot[s][1], verts_bot[s + 1][1], verts_bot[s + 1][0], verts_bot[s][0])).material_index = 2
            bm.faces.new((verts_bot[s][0], verts_bot[s + 1][0], verts_top[s + 1][0], verts_top[s][0])).material_index = 2
            bm.faces.new((verts_top[s][1], verts_top[s + 1][1], verts_bot[s + 1][1], verts_bot[s][1])).material_index = 2
        bm.faces.new((verts_bot[0][0], verts_top[0][0], verts_top[0][1], verts_bot[0][1])).material_index = 2
        bm.faces.new((verts_top[-1][0], verts_bot[-1][0], verts_bot[-1][1], verts_top[-1][1])).material_index = 2

    mats = [m_dish, m_rim, m_mark, m_blue, m_red, m_dark, m_metal, m_yellow, m_glow_cyan, m_glow_red]
    ob = bg.finish_mesh_object("stadium_bowl", bm, col, mats, smooth=True, auto_uv=True)

    # Planar top-down UV mapping ONLY on dish faces (mat_index==0); keep clean box UVs on rim/details
    me = ob.data
    uv_layer = me.uv_layers.active
    for poly in me.polygons:
        if poly.material_index == 0:
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                u = 0.5 + v.x / 44.0
                w = 0.5 + v.y / 44.0
                uv_layer.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, w)))

    ts.apply_global_outline(ob, 1.8)

    # 5. Thin Semi-Transparent Polycarbonate Guard Shield (2 open arcs between launch gates)
    bm_g = bmesh.new()
    for a0_deg, a1_deg in ((24.5, 155.5), (204.5, 335.5)):
        add_oriented_arc_prism(
            bm_g,
            math.radians(a0_deg), math.radians(a1_deg),
            r_in=22.90, r_out=23.15, z_bot=7.65, z_top=8.85,
            segs=24, bevel=0.04, mat_idx=0
        )
    guard_ob = bg.finish_mesh_object("stadium_guard", bm_g, col, [m_guard], smooth=True, auto_uv=True)
    guard_ob.visible_shadow = False

    path = os.path.join(ROOT, "20_arena", "stadium.blend")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def build_backdrop():
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Arena_Backdrop")
    sc.collection.children.link(col)

    deck_tex = os.path.join(ROOT, "20_arena", "textures", "T_Arena_Deck.png")
    m_sky = create_gradient_sky_material()
    m_deck = ts.get_or_create_textured_toon_material(
        "mat_toon_backdrop_deck", deck_tex, shadow_hex="#232A4A", rim=0.06, spec=0.04
    )
    m_pillar = ts.get_or_create_toon_material("mat_toon_backdrop_pillar", "#1C2340", "#323F6E", rim=0.18, spec=0.12)
    m_stand = ts.get_or_create_toon_material("mat_toon_backdrop_stand", "#161B33", "#263054", rim=0.14, spec=0.05)
    m_crowd = ts.get_or_create_toon_material("mat_toon_backdrop_crowd", "#0D1020", "#171D36", rim=0.08, spec=0.0)
    m_metal = ts.get_or_create_toon_material("mat_toon_silver_cool")
    m_glow_cyan = create_emissive_strip_material("mat_toon_glow_cyan", "#3CE2FF", 2.2)
    m_glow_red = create_emissive_strip_material("mat_toon_glow_red", "#FF4638", 2.2)
    m_lamp = create_emissive_strip_material("mat_toon_floodlight", "#EAF6FF", 3.2)

    # 1. Textured Tournament Floor Deck (R=115 cm, z=-2.0..-0.50) + Raised Pedestal Ring
    bm_deck = bmesh.new()
    bg.add_lathe_solid(
        bm_deck,
        profile_rz=[(0.0, -2.0), (115.0, -2.0), (115.0, -0.50), (0.0, -0.50)],
        segs=64, mat_idx=0, cap_bottom=False, cap_top=False
    )
    deck_ob = bg.finish_mesh_object("arena_floor_deck", bm_deck, col, [m_deck], smooth=True, auto_uv=True)
    me_d = deck_ob.data
    uv_d = me_d.uv_layers.active
    for poly in me_d.polygons:
        for li in poly.loop_indices:
            v = me_d.vertices[me_d.loops[li].vertex_index].co
            uv_d.data[li].uv = (max(0.0, min(1.0, 0.5 + v.x / 230.0)), max(0.0, min(1.0, 0.5 + v.y / 230.0)))

    # Raised Stadium Pedestal Collar & 8 Anchor Clamps around stadium base (r=24.6..30.0 cm)
    bm_ped = bmesh.new()
    bg.add_annular_lathe(
        bm_ped,
        outer_rz=[(29.8, -0.55), (29.0, 0.35)],
        inner_rz=[(24.6, 0.35), (24.6, -0.55)],
        segs=48, mat_idx=0
    )
    for k in range(8):
        a = k * (math.pi / 4.0) + math.pi / 8.0
        bg.add_box(bm_ped, 26.8 * math.cos(a), 26.8 * math.sin(a), 0.62, 3.2, 2.2, 1.9, rot_z=a, mat_idx=1)
        bg.add_box(bm_ped, 28.2 * math.cos(a), 28.2 * math.sin(a), 0.88, 1.2, 1.2, 1.5, rot_z=a, mat_idx=2)
    ped_ob = bg.finish_mesh_object("arena_pedestal", bm_ped, col, [m_pillar, m_metal, m_glow_cyan], smooth=True, auto_uv=True)
    ts.apply_global_outline(ped_ob, 1.8)

    # 2. Tiered Anime Grandstands (r=75..107 cm, zero shared radial cut planes -> 0 z-fighting)
    bm_st = bmesh.new()
    for k in range(12):
        a_mid = k * math.pi / 6.0
        a0, a1 = a_mid - math.radians(11.4), a_mid + math.radians(11.4)
        # Slightly stagger radial sector arcs between tiers so side faces never coplanar-overlap
        add_oriented_arc_prism(bm_st, a0, a1, 75.0, 84.0, -0.55, 4.0, segs=4, bevel=0.14, mat_idx=0)
        add_oriented_arc_prism(bm_st, a0 + 0.004, a1 - 0.004, 83.4, 93.0, 3.4, 9.5, segs=4, bevel=0.14, mat_idx=0)
        add_oriented_arc_prism(bm_st, a0 + 0.008, a1 - 0.008, 92.4, 102.0, 8.9, 15.5, segs=4, bevel=0.14, mat_idx=0)
        add_oriented_arc_prism(bm_st, a0 + 0.012, a1 - 0.012, 101.2, 106.5, 14.9, 24.0, segs=4, bevel=0.16, mat_idx=0)
        glow_m = 2 if k % 2 == 0 else 3
        add_oriented_arc_prism(bm_st, a0 + 0.010, a1 - 0.010, 74.7, 75.5, 3.35, 4.15, segs=4, bevel=0.05, mat_idx=glow_m)
        add_oriented_arc_prism(bm_st, a0 + 0.014, a1 - 0.014, 92.1, 92.9, 14.85, 15.65, segs=4, bevel=0.05, mat_idx=glow_m)
        for r_c, z_c in ((79.5, 5.2), (88.0, 10.7), (97.0, 16.7)):
            for s_idx in (-2, -1, 0, 1, 2):
                ac = a_mid + math.radians(s_idx * 4.0)
                bg.add_box(bm_st, r_c * math.cos(ac), r_c * math.sin(ac), z_c, 1.8, 3.8, 2.5, rot_z=ac, mat_idx=1)
    st_ob = bg.finish_mesh_object("arena_stands", bm_st, col, [m_stand, m_crowd, m_glow_cyan, m_glow_red], smooth=True, auto_uv=True)
    ts.apply_global_outline(st_ob, 2.2)

    # 3. 12 Floodlight Towers (r=82 cm) + Projector Heads + Double Overhead Truss + 4 Scoreboards
    # Heights tuned (33..41 cm) so towers, floodlights, truss & scoreboards frame naturally in 9:16 shots
    bm_pil = bmesh.new()
    for k in range(12):
        a = k * math.pi / 6.0 + math.pi / 12.0
        px, py = 82.0 * math.cos(a), 82.0 * math.sin(a)
        bg.add_box(bm_pil, px, py, 20.0, 4.6, 7.0, 41.0, rot_z=a, mat_idx=0)
        bg.add_box(bm_pil, px, py, 2.0, 6.8, 9.2, 4.9, rot_z=a, mat_idx=0)
        for s_off in (-3.9, 3.9):
            fx = px - s_off * math.sin(a)
            fy = py + s_off * math.cos(a)
            bg.add_box(bm_pil, fx, fy, 18.5, 1.5, 1.1, 33.0, rot_z=a, mat_idx=4)
        ix, iy = 79.4 * math.cos(a), 79.4 * math.sin(a)
        bg.add_box(bm_pil, ix, iy, 19.0, 0.8, 2.4, 31.0, rot_z=a, mat_idx=1 if k % 2 == 0 else 2)
        hx, hy = 77.6 * math.cos(a), 77.6 * math.sin(a)
        bg.add_box(bm_pil, hx, hy, 37.5, 4.6, 9.2, 4.2, rot_z=a, mat_idx=0)
        lx, ly = 75.0 * math.cos(a), 75.0 * math.sin(a)
        bg.add_box(bm_pil, lx, ly, 37.2, 0.8, 7.6, 2.8, rot_z=a, mat_idx=3)

    bg.add_annular_lathe(
        bm_pil,
        outer_rz=[(84.0, 33.5), (84.0, 36.2)],
        inner_rz=[(79.8, 36.2), (79.8, 33.5)],
        segs=48, mat_idx=0
    )
    bg.add_annular_lathe(
        bm_pil,
        outer_rz=[(84.0, 38.8), (84.0, 41.2)],
        inner_rz=[(79.8, 41.2), (79.8, 38.8)],
        segs=48, mat_idx=4
    )
    for k in range(4):
        a = k * math.pi / 2.0 + math.pi / 4.0
        sx, sy = 78.2 * math.cos(a), 78.2 * math.sin(a)
        bg.add_box(bm_pil, sx, sy, 29.0, 2.2, 16.0, 6.8, rot_z=a, mat_idx=0)
        for da in (-0.06, 0.06):
            sa = a + da
            bg.add_box(bm_pil, 80.2 * math.cos(sa), 80.2 * math.sin(sa), 33.0, 3.6, 1.4, 4.6, rot_z=sa, mat_idx=4)
        fx, fy = 76.9 * math.cos(a), 76.9 * math.sin(a)
        off_l = (-3.8 * math.sin(a), 3.8 * math.cos(a))
        bg.add_box(bm_pil, fx + off_l[0], fy + off_l[1], 29.2, 0.6, 6.2, 3.8, rot_z=a, mat_idx=1)
        bg.add_box(bm_pil, fx - off_l[0], fy - off_l[1], 29.2, 0.6, 6.2, 3.8, rot_z=a, mat_idx=2)

    pil_ob = bg.finish_mesh_object(
        "arena_pillars", bm_pil, col, [m_pillar, m_glow_cyan, m_glow_red, m_lamp, m_metal], smooth=True, auto_uv=True
    )
    ts.apply_global_outline(pil_ob, 2.2)

    # 4. Stylized Anime Sky Cyclorama Wall (R=138 cm, z=-2..135 cm)
    bm_sky = bmesh.new()
    bg.add_annular_lathe(
        bm_sky,
        outer_rz=[(142.0, -2.5), (142.0, 135.0)],
        inner_rz=[(138.0, 135.0), (138.0, -2.5)],
        segs=48, mat_idx=0
    )
    sky_ob = bg.finish_mesh_object("arena_sky_dome", bm_sky, col, [m_sky], smooth=True, auto_uv=True)
    sky_ob.visible_shadow = False

    path = os.path.join(ROOT, "20_arena", "backdrop.blend")
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def audit_arena_and_preview():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "20_arena", "stadium.blend"))
    for ob in bpy.data.objects:
        if ts.MOD_OUTLINE in ob.modifiers:
            ob.modifiers[ts.MOD_OUTLINE].show_viewport = False
    st_obs = [o.name for o in bpy.data.objects if o.type == "MESH"]
    st_rep = qa_check.run(objects=st_obs, profile="game", eps=0.02, tol=0.05)

    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "20_arena", "backdrop.blend"))
    for ob in bpy.data.objects:
        if ts.MOD_OUTLINE in ob.modifiers:
            ob.modifiers[ts.MOD_OUTLINE].show_viewport = False
    bd_obs = [o.name for o in bpy.data.objects if o.type == "MESH"]
    bd_rep = qa_check.run(objects=bd_obs, profile="render", eps=0.02, tol=0.05)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = ts.setup_scene_defaults(samples=24, res_x=1080, res_y=1920)
    if hasattr(sc.eevee, "shadow_ray_count"):
        sc.eevee.shadow_ray_count = 2
    ts.rig_lighting_standard(sc)

    for bpath, cname in (
        (os.path.join(ROOT, "20_arena", "stadium.blend"), "Asset_Arena_Stadium"),
        (os.path.join(ROOT, "20_arena", "backdrop.blend"), "Asset_Arena_Backdrop"),
    ):
        with bpy.data.libraries.load(bpath, link=True) as (df, dt):
            dt.collections = [cname]
        for c in dt.collections:
            sc.collection.children.link(c)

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

    cam_d = bpy.data.cameras.new("G3_Preview_Cam")
    cam_d.lens = 28
    cam = bpy.data.objects.new("G3_Preview_Cam", cam_d)
    sc.collection.objects.link(cam)
    cam.location = (0.0, -45.0, 17.5)
    direction = (Vector((0.0, 0.0, 7.5)) - cam.location).normalized()
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    out_png = os.path.join(ROOT, "20_arena", "g3_arena_preview.png")
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

    return {
        "ok": st_rep["pass"] and bd_rep["pass"],
        "stadium_qa": {
            "pass": st_rep["pass"],
            "tris": {k: v["tris"] for k, v in st_rep["objects"].items()},
            "errors": st_rep["errors"],
        },
        "backdrop_qa": {
            "pass": bd_rep["pass"],
            "tris": {k: v["tris"] for k, v in bd_rep["objects"].items()},
            "errors": bd_rep["errors"],
        },
        "preview": out_png,
    }


def main():
    build_stadium()
    build_backdrop()
    res = audit_arena_and_preview()
    print("@@JSON@@ " + json.dumps(res))


if __name__ == "__main__":
    main()
