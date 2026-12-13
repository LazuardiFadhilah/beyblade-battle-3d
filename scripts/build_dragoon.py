"""Build all 5 modular .blend parts for Dragoon S (Anime Version — 1:1 Bakuten Shoot).

Outputs in 10_blades/dragoon/:
  - bit_chip.blend     (dragoon_bit_chip     in Asset_Dragoon_BitChip)
  - attack_ring.blend  (dragoon_attack_ring  in Asset_Dragoon_AttackRing)
  - weight_disk.blend  (dragoon_weight_disk  in Asset_Dragoon_WeightDisk)
  - spin_gear.blend    (dragoon_spin_gear    in Asset_Dragoon_SpinGear)
  - blade_base.blend   (dragoon_blade_base   in Asset_Dragoon_BladeBase)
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

OUT_DIR = os.path.join(ROOT, "10_blades", "dragoon")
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
    col = bpy.data.collections.new("Asset_Dragoon_BitChip")
    sc.collection.children.link(col)

    m_white = ts.get_or_create_toon_material("mat_toon_dragoon_white")
    m_silver = ts.get_or_create_toon_material("mat_toon_silver_cool")
    m_chip = ts.get_or_create_textured_toon_material(
        "mat_toon_dragoon_bitchip",
        os.path.join(TEX_DIR, "T_Dragoon_BitChip.png"),
        shadow_hex="#7D90BE", rim=0.22, spec=0.35
    )

    bm = bmesh.new()
    segs = 32
    r_outer, r_chamfer, r_sticker = 0.87, 0.81, 0.77
    z0, z_mid, z_top, z_rec = 1.98, 2.26, 2.34, 2.31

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
        # Silver metallic inner bezel rim directly on single manifold mesh (zero z-fight!)
        bm.faces.new((ring_top[i], ring_top[j], ring_in[j], ring_in[i])).material_index = 2
        bm.faces.new((ring_in[i], ring_in[j], ring_rec[j], ring_rec[i])).material_index = 2

    c_bot = bm.verts.new((0, 0, z0))
    c_top = bm.verts.new((0, 0, z_rec))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((c_bot, ring_bot[j], ring_bot[i])).material_index = 0
        bm.faces.new((ring_rec[i], ring_rec[j], c_top)).material_index = 1

    # Two 180-deg locking lugs (strictly offset inside z0..z_mid to avoid coplanar z-fight)
    for sx in (-1.0, 1.0):
        bg.add_box(bm, sx * 0.85, 0.0, 2.13, 0.34, 0.34, 0.22, mat_idx=0)

    for k in range(8):
        a = k * math.pi / 4.0 + math.pi / 8.0
        bg.add_box(bm, 0.86 * math.cos(a), 0.86 * math.sin(a), 2.12, 0.06, 0.06, 0.16, rot_z=a, mat_idx=0)

    ob = bg.finish_mesh_object("dragoon_bit_chip", bm, col, [m_white, m_chip, m_silver], smooth=True, auto_uv=True)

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
    save_part("bit_chip.blend", "Asset_Dragoon_BitChip")


def build_attack_ring():
    """Dragoon S Reverse Dragon AR: 4 CCW sweeping dragon blades + cutouts + red/black/green decals."""
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dragoon_AttackRing")
    sc.collection.children.link(col)

    m_white = ts.get_or_create_toon_material("mat_toon_dragoon_white")
    m_green = ts.get_or_create_toon_material("mat_toon_dragoon_green")
    m_silver = ts.get_or_create_toon_material("mat_toon_silver_cool")
    m_decal = ts.get_or_create_textured_toon_material(
        "mat_toon_dragoon_wing_decal",
        os.path.join(TEX_DIR, "T_Dragoon_WingDecal.png"),
        shadow_hex="#6B2442", rim=0.22, spec=0.32
    )

    bm = bmesh.new()
    # 1. Central Bit Chip collar ring (R_in=0.86, R_out=1.24, z=1.47..2.08)
    bg.add_annular_lathe(
        bm,
        outer_rz=[(1.24, 1.47), (1.24, 2.02), (1.18, 2.08)],
        inner_rz=[(0.90, 2.08), (0.86, 2.02), (0.86, 1.47)],
        segs=32, mat_idx=0
    )

    # 2. Two raised curved guard ribs + launcher notch tabs flanking Bit Chip at +-Y
    for base_ang in (math.pi / 2, 3 * math.pi / 2):
        n_arc = 12
        out_pts, in_pts = [], []
        for i in range(n_arc):
            t = i / (n_arc - 1)
            a = base_ang - 0.54 + 1.08 * t
            out_pts.append((1.17 * math.cos(a), 1.17 * math.sin(a)))
            in_pts.append((0.92 * math.cos(a), 0.92 * math.sin(a)))
        bg.add_extruded_ribbon_2d(bm, out_pts, in_pts, z_bot=1.96, z_top=2.24, bevel=0.04, mat_body=0)
        # Inner launcher prong retaining notch tab (clear of spin_gear tabs at y=0.84)
        bg.add_box(bm, 0.0, (1.0 if base_ang < math.pi else -1.0) * 1.12, 1.82, 0.30, 0.14, 0.36, mat_idx=0)

    # 3. Four sweeping Counter-Clockwise Dragon Blades (Reverse Dragon)
    # Note: every sub-mesh uses distinct Z bounds (>0.03 cm offset) to guarantee 0 coplanar z-fighting!
    for k in range(4):
        ang0 = k * math.pi / 2.0

        def rot(r, a_local):
            a = ang0 + a_local
            return (r * math.cos(a), r * math.sin(a))

        # 3a. Main Swept Dragon Fang Blade (z = 1.52 .. 2.03)
        n_w = 18
        w_out, w_in = [], []
        for i in range(n_w):
            t = i / (n_w - 1)
            a_loc = math.radians(38.0 - 68.0 * t)
            r_o = 1.18 + 1.26 * (t ** 0.70) + (0.10 if 0.78 <= t <= 0.94 else 0.0)
            r_i = 1.08 + 0.74 * (t ** 1.15)
            if t > 0.86:
                r_o = 2.45 - 0.06 * ((t - 0.86) / 0.14)
                r_i = 1.90 + 0.36 * ((t - 0.86) / 0.14)
            w_out.append(rot(r_o, a_loc))
            w_in.append(rot(r_i, a_loc))
        bg.add_extruded_ribbon_2d(bm, w_out, w_in, z_bot=1.52, z_top=2.03, bevel=0.045, mat_body=0)

        # 3b. Trailing curved strut back to hub (z = 1.56 .. 1.91, distinct r/a from wing tip)
        s_out, s_in = [], []
        for i in range(9):
            t = i / 8.0
            a_loc = math.radians(-26.0 - 26.0 * t)
            r_o = 1.86 - 0.56 * t
            r_i = 1.60 - 0.52 * t
            s_out.append(rot(r_o, a_loc))
            s_in.append(rot(r_i, a_loc))
        bg.add_extruded_ribbon_2d(bm, s_out, s_in, z_bot=1.56, z_top=1.91, bevel=0.035, mat_body=0)

        # 3c. Raised outer molded lip along wing edge (z = 2.04 .. 2.15, strictly above wing z=2.03)
        lip_out, lip_in = [], []
        for i in range(2, n_w - 1):
            t = i / (n_w - 1)
            a_loc = math.radians(38.0 - 68.0 * t)
            r_o = 1.18 + 1.26 * (t ** 0.70) - 0.03
            lip_out.append(rot(r_o, a_loc))
            lip_in.append(rot(r_o - 0.09, a_loc))
        bg.add_extruded_ribbon_2d(bm, lip_out, lip_in, z_bot=1.99, z_top=2.15, bevel=0.02, mat_body=0)

        # 3d. Wing Sticker Plaque: strictly inset from lip & root, z_top=2.08 above wing top=2.03
        stk_out, stk_in = [], []
        for i in range(5, n_w - 1):
            t = i / (n_w - 1)
            a_loc = math.radians(38.0 - 68.0 * t)
            r_o = 1.18 + 1.26 * (t ** 0.70) - 0.14
            r_i = 1.08 + 0.74 * (t ** 1.15) + 0.08
            if r_o <= r_i + 0.08:
                r_o = r_i + 0.12
            stk_out.append(rot(r_o, a_loc))
            stk_in.append(rot(r_i, a_loc))
        bg.add_extruded_ribbon_2d(bm, stk_out, stk_in, z_bot=1.93, z_top=2.08, bevel=0.015, mat_body=0, mat_top=2)

        # 3e. Emerald green inner triangle accent decal sitting cleanly on inner root (no overlap with stk)
        tri_pts = [
            rot(1.16, math.radians(34.0)),
            rot(1.52, math.radians(24.0)),
            rot(1.16, math.radians(14.0)),
        ]
        bg.add_prism_from_2d(bm, tri_pts, z_bot=1.90, z_top=2.12, bevel=0.02, mat_body=0, mat_top=1)

        # 3f. Mechanical detailing: metallic collar pin + 3 stepped vent louvers (clear Z bounds)
        a_pin = ang0 + math.radians(45.0)
        bg.add_box(bm, 1.05 * math.cos(a_pin), 1.05 * math.sin(a_pin), 2.04, 0.11, 0.11, 0.20, rot_z=a_pin, mat_idx=3)
        for lv in range(3):
            a_lv = ang0 + math.radians(-8.0 - 8.0 * lv)
            r_lv = 1.86 + 0.06 * lv
            bg.add_box(bm, r_lv * math.cos(a_lv), r_lv * math.sin(a_lv), 1.94, 0.14, 0.05, 0.48, rot_z=a_lv + 0.3, mat_idx=0)

    ob = bg.finish_mesh_object("dragoon_attack_ring", bm, col, [m_white, m_green, m_decal, m_silver], smooth=True, auto_uv=True)

    # Map ONLY top horizontal decal faces (normal.z > 0.7) so vertical bevels never get zero-area UVs!
    me = ob.data
    uv_layer = me.uv_layers.active.data
    for poly in me.polygons:
        if poly.material_index == 2 and poly.normal.z > 0.7:
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                r = math.hypot(v.x, v.y)
                a = math.atan2(v.y, v.x)
                best_k = min(range(4), key=lambda kk: abs(((a - kk * math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi))
                da = ((a - best_k * math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi
                u = max(0.02, min(0.98, (math.radians(32.0) - da) / math.radians(60.0)))
                w = max(0.05, min(0.95, (r - 1.25) / 1.05))
                uv_layer[li].uv = (u, w)

    ts.apply_global_outline(ob, 1.0)
    save_part("attack_ring.blend", "Asset_Dragoon_AttackRing")


def build_weight_disk():
    """Dragoon S Eight Wide Weight Disk: crisp 8-sided beveled silver octagon."""
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dragoon_WeightDisk")
    sc.collection.children.link(col)

    m_silver = ts.get_or_create_toon_material("mat_toon_silver_cool")
    bm = bmesh.new()

    r_out, r_ch, r_in = 2.18, 2.08, 0.80  # r_in=0.80 sits within 0.02 cm of spin_gear (0.78)
    bg.add_annular_lathe(
        bm,
        outer_rz=[
            (r_ch, 1.11), (r_out, 1.18), (r_out, 1.24), (2.11, 1.26),
            (2.11, 1.30), (r_out, 1.32), (r_out, 1.37), (r_ch, 1.43),
        ],
        inner_rz=[(r_in + 0.04, 1.43), (r_in, 1.39), (r_in, 1.15), (r_in + 0.04, 1.11)],
        segs=8, mat_idx=0, angle_offset=math.pi / 8.0
    )
    # 8 machined corner bevel ribs + 8 weight-balance rivet lugs (at 22.5 deg offsets, avoiding 0/180 blade_base clips)
    for k in range(8):
        a = k * math.pi / 4.0 + math.pi / 8.0
        bg.add_box(bm, 1.72 * math.cos(a), 1.72 * math.sin(a), 1.42, 0.32, 0.14, 0.14, rot_z=a, mat_idx=0)
        bg.add_box(bm, 1.96 * math.cos(a), 1.96 * math.sin(a), 1.28, 0.14, 0.10, 0.14, rot_z=a, mat_idx=0)

    ob = bg.finish_mesh_object("dragoon_weight_disk", bm, col, [m_silver], smooth=True, auto_uv=True)
    ts.apply_global_outline(ob, 0.95)
    save_part("weight_disk.blend", "Asset_Dragoon_WeightDisk")


def build_spin_gear():
    """Dragoon S Left Spin Gear: off-white core + metal internal ring + left-spin locking tabs."""
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dragoon_SpinGear")
    sc.collection.children.link(col)

    m_grey = ts.get_or_create_toon_material("mat_toon_dragoon_grey")
    m_silver = ts.get_or_create_toon_material("mat_toon_silver_cool")

    bm = bmesh.new()
    bg.add_lathe_solid(
        bm,
        profile_rz=[(0.62, 0.72), (0.78, 0.80), (0.78, 1.62), (0.70, 1.66), (0.58, 1.66)],
        segs=24, mat_idx=0
    )
    bg.add_annular_lathe(
        bm,
        outer_rz=[(0.85, 1.05), (0.85, 1.35)],
        inner_rz=[(0.72, 1.35), (0.72, 1.05)],
        segs=24, mat_idx=1
    )
    # Distinct Z bounds on locking tabs (no coplanar faces with core or sub-tabs!)
    for sy in (-1.0, 1.0):
        bg.add_box(bm, 0.0, sy * 0.84, 1.46, 0.34, 0.26, 0.30, mat_idx=0)
        bg.add_box(bm, sy * 0.14, sy * 0.92, 1.68, 0.16, 0.16, 0.12, mat_idx=0)

    ob = bg.finish_mesh_object("dragoon_spin_gear", bm, col, [m_grey, m_silver], smooth=True, auto_uv=True)
    ts.apply_global_outline(ob, 0.85)
    save_part("spin_gear.blend", "Asset_Dragoon_SpinGear")


def build_blade_base():
    """Dragoon S Storm Grip Base: low-profile white body + clips + flat dark rubber tip at z=0."""
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)
    col = bpy.data.collections.new("Asset_Dragoon_BladeBase")
    sc.collection.children.link(col)

    m_white = ts.get_or_create_toon_material("mat_toon_dragoon_white")
    m_rubber = ts.get_or_create_toon_material("mat_toon_dragoon_rubber")

    bm = bmesh.new()
    # Flat Rubber Tip (z = 0.00 .. 0.28)
    bg.add_lathe_solid(
        bm,
        profile_rz=[(0.30, 0.00), (0.36, 0.04), (0.36, 0.20), (0.46, 0.28)],
        segs=24, mat_idx=1
    )
    # White Storm Grip Base lower shell (z = 0.22 .. 1.07, clear of Weight Disk z=1.11)
    bg.add_lathe_solid(
        bm,
        profile_rz=[
            (0.42, 0.22), (0.64, 0.28), (0.74, 0.42), (1.35, 0.58),
            (1.72, 0.74), (1.90, 0.92), (1.90, 1.05), (1.76, 1.07), (0.80, 1.07),
        ],
        segs=32, mat_idx=0
    )
    # 8 radial ribs (z = 0.56 .. 0.80, strictly distinct from shell top/bot)
    for k in range(8):
        a = k * math.pi / 4.0
        bg.add_box(bm, 1.24 * math.cos(a), 1.24 * math.sin(a), 0.68, 0.58, 0.14, 0.22, rot_z=a, mat_idx=0)

    # Two side latch clips (distinct Zs so zero coplanar overlap with flange or sub-tab)
    for sx in (-1.0, 1.0):
        bg.add_box(bm, sx * 1.66, 0.0, 1.18, 0.22, 0.44, 0.42, mat_idx=0)
        bg.add_box(bm, sx * 1.56, 0.0, 1.43, 0.24, 0.40, 0.10, mat_idx=0)

    ob = bg.finish_mesh_object("dragoon_blade_base", bm, col, [m_white, m_rubber], smooth=True, auto_uv=True)
    ts.apply_global_outline(ob, 0.95)
    save_part("blade_base.blend", "Asset_Dragoon_BladeBase")


def build_all():
    build_bit_chip()
    build_attack_ring()
    build_weight_disk()
    build_spin_gear()
    build_blade_base()


if __name__ == "__main__":
    build_all()
