"""Build all 5 modular .blend parts for Dranzer S (Anime Version — 1:1 Bakuten Shoot).

Outputs in 10_blades/dranzer/:
  - bit_chip.blend     (dranzer_bit_chip     in Asset_Dranzer_BitChip)
  - attack_ring.blend  (dranzer_attack_ring  in Asset_Dranzer_AttackRing)
  - weight_disk.blend  (dranzer_weight_disk  in Asset_Dranzer_WeightDisk)
  - spin_gear.blend    (dranzer_spin_gear    in Asset_Dranzer_SpinGear)
  - blade_base.blend   (dranzer_blade_base   in Asset_Dranzer_BladeBase)
Scale: 1 Blender unit = 1 cm. Transforms applied. Zero z-fighting / zero non-manifold.
"""
import math
import os
import sys
import bmesh
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import toon_style as ts  # noqa: E402
import blade_geo as bg   # noqa: E402

OUT_DIR = os.path.join(ROOT, "10_blades", "dranzer")
TEX_DIR = os.path.join(OUT_DIR, "textures")


def save_part(filename, col_name):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, filename)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print(f"Saved {path} [{col_name}]")


def build_bit_chip():
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dranzer_BitChip")
    sc.collection.children.link(col)

    m_blue = ts.get_or_create_toon_material("mat_toon_dranzer_blue")
    m_silver = ts.get_or_create_toon_material("mat_toon_silver_warm")
    m_chip = ts.get_or_create_textured_toon_material(
        "mat_toon_dranzer_bitchip",
        os.path.join(TEX_DIR, "T_Dranzer_BitChip.png"),
        shadow_hex="#374285", rim=0.22, spec=0.35
    )

    bm = bmesh.new()
    segs = 32
    r_outer, r_chamfer, r_sticker = 0.87, 0.81, 0.77
    z0, z_mid, z_top, z_rec = 2.04, 2.32, 2.40, 2.37

    ring_bot = [bm.verts.new((r_outer * math.cos(2 * math.pi * i / segs),
                              r_outer * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    ring_mid = [bm.verts.new((r_outer * math.cos(2 * math.pi * i / segs),
                              r_outer * math.sin(2 * math.pi * i / segs), z_mid)) for i in range(segs)]
    ring_top = [bm.verts.new((r_chamfer * math.cos(2 * math.pi * i / segs),
                              r_chamfer * math.sin(2 * math.pi * i / segs), z_top)) for i in range(segs)]
    ring_in = [bm.verts.new((r_sticker * math.cos(2 * math.pi * i / segs),
                             r_sticker * math.sin(2 * math.pi * i / segs), z_top)) for i in range(segs)]
    ring_rec = [bm.verts.new((r_sticker * math.cos(2 * math.pi * i / segs),
                             r_sticker * math.sin(2 * math.pi * i / segs), z_rec)) for i in range(segs)]

    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring_bot[i], ring_bot[j], ring_mid[j], ring_mid[i])).material_index = 0
        bm.faces.new((ring_mid[i], ring_mid[j], ring_top[j], ring_top[i])).material_index = 0
        bm.faces.new((ring_top[i], ring_top[j], ring_in[j], ring_in[i])).material_index = 2
        bm.faces.new((ring_in[i], ring_in[j], ring_rec[j], ring_rec[i])).material_index = 2

    c_bot = bm.verts.new((0, 0, z0))
    c_top = bm.verts.new((0, 0, z_rec))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((c_bot, ring_bot[j], ring_bot[i])).material_index = 0
        bm.faces.new((ring_rec[i], ring_rec[j], c_top)).material_index = 1

    for sx in (-1.0, 1.0):
        bg.add_box(bm, sx * 0.85, 0.0, 2.20, 0.34, 0.34, 0.22, mat_idx=0)

    for k in range(8):
        a = k * math.pi / 4.0 + math.pi / 8.0
        bg.add_box(bm, 0.86 * math.cos(a), 0.86 * math.sin(a), 2.19, 0.06, 0.06, 0.16, rot_z=a, mat_idx=0)

    ob = bg.finish_mesh_object("dranzer_bit_chip", bm, col, [m_blue, m_chip, m_silver], smooth=True, auto_uv=True)

    me = ob.data
    uv_layer = me.uv_layers.active.data
    for poly in me.polygons:
        if poly.material_index == 1:
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                u = 0.5 + (v.x / (2.0 * r_sticker))
                w = 0.5 + (v.y / (2.0 * r_sticker))
                uv_layer[li].uv = (u, w)

    ts.apply_global_outline(ob, 0.9)
    save_part("bit_chip.blend", "Asset_Dranzer_BitChip")


def build_attack_ring():
    """Dranzer S Double Wing AR: 2 sweeping crescent wings + 2 sculpted phoenix heads + open cutouts."""
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dranzer_AttackRing")
    sc.collection.children.link(col)

    m_blue = ts.get_or_create_toon_material("mat_toon_dranzer_blue")
    m_yellow = ts.get_or_create_toon_material("mat_toon_dranzer_yellow")
    m_silver = ts.get_or_create_toon_material("mat_toon_silver_warm")
    m_decal = ts.get_or_create_textured_toon_material(
        "mat_toon_dranzer_wing_decal",
        os.path.join(TEX_DIR, "T_Dranzer_WingDecal.png"),
        shadow_hex="#6B2442", rim=0.22, spec=0.32
    )

    bm = bmesh.new()
    # 1. Central Bit Chip collar ring (R_in=0.86, R_out=1.22, z=1.53..2.12)
    bg.add_annular_lathe(
        bm,
        outer_rz=[(1.22, 1.53), (1.22, 2.06), (1.16, 2.12)],
        inner_rz=[(0.90, 2.12), (0.86, 2.06), (0.86, 1.53)],
        segs=32, mat_idx=0
    )

    # Dual Bit-Chip retention clip brackets at +-X (R=1.08..1.24, clear of bit_chip lugs at R=0.85..1.02)
    for sx in (-1.0, 1.0):
        bg.add_box(bm, sx * 1.14, 0.0, 2.04, 0.18, 0.36, 0.28, mat_idx=0)
        bg.add_box(bm, sx * 1.08, 0.0, 2.23, 0.14, 0.30, 0.10, mat_idx=0)

    # 2. Two Large Sweeping Crescent Wings (180 deg apart at 0 deg & 180 deg)
    for k in range(2):
        ang0 = k * math.pi

        def rot(r, a_local):
            a = ang0 + a_local
            return (r * math.cos(a), r * math.sin(a))

        # 2a. Outer crescent wing span (-50° to +52°), z = 1.57 .. 2.07
        n_w = 20
        w_out, w_in = [], []
        for i in range(n_w):
            t = i / (n_w - 1)
            a_loc = math.radians(-50.0 + 102.0 * t)
            r_o = 1.96 + 0.48 * math.sin(math.pi * (0.15 + 0.80 * t))
            if t > 0.80:
                r_o += 0.08 * math.sin((t - 0.80) / 0.20 * math.pi)
            r_i = 1.68 + 0.14 * math.sin(math.pi * t)
            w_out.append(rot(r_o, a_loc))
            w_in.append(rot(r_i, a_loc))
        bg.add_extruded_ribbon_2d(bm, w_out, w_in, z_bot=1.57, z_top=2.07, bevel=0.045, mat_body=0)

        # 2b. Leading & Trailing Strut Arms connecting crescent wing to central hub (z = 1.61 .. 2.01)
        for a_hub, a_wing in ((math.radians(38.0), math.radians(46.0)),
                              (math.radians(-38.0), math.radians(-46.0))):
            strut_out, strut_in = [], []
            for i in range(5):
                t = i / 4.0
                r_c = 1.12 + 0.72 * t
                a_c = a_hub * (1 - t) + a_wing * t
                strut_out.append(rot(r_c, a_c + 0.11))
                strut_in.append(rot(r_c, a_c - 0.11))
            bg.add_extruded_ribbon_2d(bm, strut_out, strut_in, z_bot=1.61, z_top=2.01, bevel=0.035, mat_body=0)

        # 2c. Raised outer royal-blue border lip along wing perimeter (z = 2.02 .. 2.17)
        lip_out, lip_in = [], []
        for i in range(1, n_w - 1):
            t = i / (n_w - 1)
            a_loc = math.radians(-50.0 + 102.0 * t)
            r_o = 1.96 + 0.48 * math.sin(math.pi * (0.15 + 0.80 * t)) - 0.02
            lip_out.append(rot(r_o, a_loc))
            lip_in.append(rot(r_o - 0.09, a_loc))
        bg.add_extruded_ribbon_2d(bm, lip_out, lip_in, z_bot=2.02, z_top=2.17, bevel=0.02, mat_body=0)

        # 2d. Wing Sticker Plaque: inset clearly inside lip (r_o - 0.13), z_top=2.11 above wing 2.07
        stk_out, stk_in = [], []
        for i in range(2, n_w - 2):
            t = i / (n_w - 1)
            a_loc = math.radians(-50.0 + 102.0 * t)
            r_o = 1.96 + 0.48 * math.sin(math.pi * (0.15 + 0.80 * t)) - 0.13
            r_i = 1.68 + 0.14 * math.sin(math.pi * t) + 0.06
            if r_o <= r_i + 0.08:
                r_o = r_i + 0.10
            stk_out.append(rot(r_o, a_loc))
            stk_in.append(rot(r_i, a_loc))
        bg.add_extruded_ribbon_2d(bm, stk_out, stk_in, z_bot=1.96, z_top=2.11, bevel=0.015, mat_body=0, mat_top=2)

        # 2e. Metallic strut rivets + 3 stepped wing-tip armor ridges seated cleanly inside crescent wing
        for a_riv in (ang0 + math.radians(38.0), ang0 - math.radians(38.0)):
            bg.add_box(bm, 1.10 * math.cos(a_riv), 1.10 * math.sin(a_riv), 2.06, 0.11, 0.11, 0.22, rot_z=a_riv, mat_idx=3)
        for stp in range(3):
            a_st = ang0 + math.radians(14.0 + 10.0 * stp)
            r_st = 2.04 + 0.04 * stp
            bg.add_box(bm, r_st * math.cos(a_st), r_st * math.sin(a_st), 1.97, 0.15, 0.06, 0.46, rot_z=a_st + 0.35, mat_idx=0)

    # 3. Two Sculpted Phoenix/Eagle Heads (at 90° and 270°, facing clockwise!)
    for k in range(2):
        ang0 = math.pi / 2.0 + k * math.pi

        def rot_p(r, a_deg):
            a = ang0 + math.radians(a_deg)
            return (r * math.cos(a), r * math.sin(a))

        head_pts = [
            rot_p(1.12, -20.0),
            rot_p(1.12, 18.0),
            rot_p(1.68, 22.0),
            rot_p(2.06, 8.0),
            rot_p(1.90, -2.0),
            rot_p(2.04, -14.0),
            rot_p(1.78, -20.0),
            rot_p(1.94, -30.0),
            rot_p(1.52, -26.0),
        ]
        bg.add_prism_from_2d(bm, head_pts, z_bot=1.59, z_top=2.14, bevel=0.04, mat_body=0)

        brow_pts = [
            rot_p(1.42, 10.0),
            rot_p(1.76, 4.0),
            rot_p(1.72, -8.0),
            rot_p(1.38, -4.0),
        ]
        bg.add_prism_from_2d(bm, brow_pts, z_bot=2.04, z_top=2.21, bevel=0.025, mat_body=0)

        eye_pts = [
            rot_p(1.48, 8.0),
            rot_p(1.72, 1.0),
            rot_p(1.52, -6.0),
        ]
        bg.add_prism_from_2d(bm, eye_pts, z_bot=2.10, z_top=2.25, bevel=0.015, mat_body=0, mat_top=1)

        # Layered crest plume ridge on Phoenix head for sharper anime silhouette
        plume_pts = [
            rot_p(1.60, -10.0),
            rot_p(2.04, -14.0),
            rot_p(1.86, -24.0),
            rot_p(1.54, -20.0),
        ]
        bg.add_prism_from_2d(bm, plume_pts, z_bot=2.08, z_top=2.24, bevel=0.02, mat_body=0)

    ob = bg.finish_mesh_object("dranzer_attack_ring", bm, col, [m_blue, m_yellow, m_decal, m_silver], smooth=True, auto_uv=True)

    # Map ONLY top horizontal decal faces (normal.z > 0.7)
    me = ob.data
    uv_layer = me.uv_layers.active.data
    for poly in me.polygons:
        if poly.material_index == 2 and poly.normal.z > 0.7:
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                r = math.hypot(v.x, v.y)
                a = math.atan2(v.y, v.x)
                best_k = min(range(2), key=lambda kk: abs(((a - kk * math.pi + math.pi) % (2 * math.pi)) - math.pi))
                da = ((a - best_k * math.pi + math.pi) % (2 * math.pi)) - math.pi
                u = max(0.02, min(0.98, (math.radians(48.0) - da) / math.radians(96.0)))
                w = max(0.05, min(0.95, (r - 1.72) / 0.65))
                uv_layer[li].uv = (u, w)

    ts.apply_global_outline(ob, 1.0)
    save_part("attack_ring.blend", "Asset_Dranzer_AttackRing")


def build_weight_disk():
    """Dranzer S Eight Balance Weight Disk: stepped 8-sided zinc octagon with perimeter groove."""
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dranzer_WeightDisk")
    sc.collection.children.link(col)

    m_silver = ts.get_or_create_toon_material("mat_toon_silver_warm")
    bm = bmesh.new()

    r_out, r_groove, r_ch, r_in = 2.15, 2.04, 2.07, 0.80
    bg.add_annular_lathe(
        bm,
        outer_rz=[
            (r_ch, 1.15), (r_out, 1.22), (r_out, 1.28), (r_groove, 1.30),
            (r_groove, 1.34), (r_out, 1.36), (r_out, 1.42), (r_ch, 1.49),
        ],
        inner_rz=[(r_in + 0.04, 1.49), (r_in, 1.45), (r_in, 1.19), (r_in + 0.04, 1.15)],
        segs=8, mat_idx=0, angle_offset=math.pi / 8.0
    )
    # 8 machined perimeter balance pockets & bevel lugs (at 22.5 deg offsets, avoiding 0/180 blade_base clips)
    for k in range(8):
        a = k * math.pi / 4.0 + math.pi / 8.0
        bg.add_box(bm, 1.66 * math.cos(a), 1.66 * math.sin(a), 1.48, 0.32, 0.14, 0.14, rot_z=a, mat_idx=0)
        bg.add_box(bm, 1.94 * math.cos(a), 1.94 * math.sin(a), 1.32, 0.14, 0.10, 0.14, rot_z=a, mat_idx=0)

    ob = bg.finish_mesh_object("dranzer_weight_disk", bm, col, [m_silver], smooth=True, auto_uv=True)
    ts.apply_global_outline(ob, 0.95)
    save_part("weight_disk.blend", "Asset_Dranzer_WeightDisk")


def build_spin_gear():
    """Dranzer S Right SG (Free Shaft Version): royal blue core + metallic free-shaft bearing."""
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dranzer_SpinGear")
    sc.collection.children.link(col)

    m_blue = ts.get_or_create_toon_material("mat_toon_dranzer_blue")
    m_silver = ts.get_or_create_toon_material("mat_toon_silver_warm")

    bm = bmesh.new()
    bg.add_lathe_solid(
        bm,
        profile_rz=[(0.62, 0.78), (0.78, 0.86), (0.78, 1.66), (0.70, 1.72), (0.58, 1.72)],
        segs=24, mat_idx=0
    )
    bg.add_annular_lathe(
        bm,
        outer_rz=[(0.85, 1.10), (0.85, 1.38)],
        inner_rz=[(0.72, 1.38), (0.72, 1.10)],
        segs=24, mat_idx=1
    )
    for sy in (-1.0, 1.0):
        bg.add_box(bm, 0.0, sy * 0.84, 1.52, 0.34, 0.26, 0.30, mat_idx=0)
        bg.add_box(bm, -sy * 0.14, sy * 0.92, 1.74, 0.16, 0.16, 0.12, mat_idx=0)

    ob = bg.finish_mesh_object("dranzer_spin_gear", bm, col, [m_blue, m_silver], smooth=True, auto_uv=True)
    ts.apply_global_outline(ob, 0.85)
    save_part("spin_gear.blend", "Asset_Dranzer_SpinGear")


def build_blade_base():
    """Dranzer S Spiral Change Base: taller royal blue housing + clips + red/yellow accents + metal tip."""
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dranzer_BladeBase")
    sc.collection.children.link(col)

    m_blue = ts.get_or_create_toon_material("mat_toon_dranzer_blue")
    m_silver = ts.get_or_create_toon_material("mat_toon_silver_warm")
    m_red = ts.get_or_create_toon_material("mat_toon_dranzer_red")

    bm = bmesh.new()
    # Metal Free-Shaft Tip (z = 0.00 .. 0.36)
    bg.add_lathe_solid(
        bm,
        profile_rz=[(0.10, 0.00), (0.28, 0.14), (0.34, 0.24), (0.50, 0.36)],
        segs=24, mat_idx=1
    )
    # Royal Blue Spiral Change Base shell (z = 0.28 .. 1.11, clear of Weight Disk z=1.15)
    bg.add_lathe_solid(
        bm,
        profile_rz=[
            (0.46, 0.28), (0.72, 0.34), (0.95, 0.50), (1.42, 0.70),
            (1.86, 0.90), (1.92, 1.02), (1.82, 1.11), (0.80, 1.11),
        ],
        segs=32, mat_idx=0
    )
    # 12 radial ribs (z = 0.58 .. 0.82, strictly distinct from shell top/bot)
    for k in range(12):
        a = k * math.pi / 6.0
        bg.add_box(bm, 1.32 * math.cos(a), 1.32 * math.sin(a), 0.70, 0.56, 0.12, 0.22, rot_z=a, mat_idx=0)

    # Side latch clips + red anime side accent tabs
    for sx in (-1.0, 1.0):
        bg.add_box(bm, sx * 1.66, 0.0, 1.24, 0.22, 0.44, 0.42, mat_idx=0)
        bg.add_box(bm, sx * 1.56, 0.0, 1.49, 0.24, 0.40, 0.10, mat_idx=0)
        bg.add_box(bm, sx * 1.78, 0.0, 1.18, 0.06, 0.30, 0.20, mat_idx=2)

    ob = bg.finish_mesh_object("dranzer_blade_base", bm, col, [m_blue, m_silver, m_red], smooth=True, auto_uv=True)
    ts.apply_global_outline(ob, 0.95)
    save_part("blade_base.blend", "Asset_Dranzer_BladeBase")


def build_all():
    build_bit_chip()
    build_attack_ring()
    build_weight_disk()
    build_spin_gear()
    build_blade_base()


if __name__ == "__main__":
    build_all()
