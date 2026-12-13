"""Build Gate 5 Full-Hype Anime VFX Pack in 30_vfx/vfx_pack.blend.

Upgraded Bakuten Shoot-style VFX:
  - Asset_VFX_SpinTrail_Dragoon : 3D swirling tornado vortex shell + 4 helical wind ribbons + ground scrape ring
  - Asset_VFX_SpinTrail_Dranzer : 3D swirling flame vortex shell + 4 helical fire ribbons + ground scrape ring
  - Asset_VFX_SparkBurst        : 52 razor-thin particle spark needles + 8 jagged anime lightning bolts + flare core
  - Asset_VFX_Shockwave         : Fresnel energy dome + 3 tilted shock rings + 8 radial energy cracks
  - Asset_VFX_SpeedLines        : 64 ultra-thin tapered radial anime action lines
  - Asset_VFX_ImpactFlash       : 3D crossed star-flare at clash point (paired with 1-frame B&W compositor impact)

Scale: 1 Blender unit = 1 cm.
"""
import json
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA_SCRIPTS = "/Users/lazuardifadhilah/.hermes/skills/blender/blender-asset-qa/scripts"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, QA_SCRIPTS)

import toon_style as ts  # noqa: E402
import blade_geo as bg   # noqa: E402
import qa_check          # noqa: E402


def make_emissive_mat(name, hex_color, strength=4.0):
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


def make_blended_emissive_mat(name, hex_color, alpha=0.65, strength=3.2):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = ts.hex_to_linear(hex_color)
    em.inputs["Strength"].default_value = strength
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.diffuse_color = ts.hex_to_linear(hex_color)
    return mat


def make_vortex_shell_mat(name, core_hex, outer_hex, strength=3.4):
    """Swirling procedural anime vortex aura using stretched UV noise + vertical fade."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength

    uv = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (2.5, 14.0, 1.0)
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, 0.42)
    nt.links.new(uv.outputs["UV"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Distortion"].default_value = 0.75
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
    env = nt.nodes.new("ShaderNodeValToRGB")
    ee = env.color_ramp.elements
    ee[0].position = 0.0
    ee[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = ee.new(0.18)
    e1.color = (1.0, 1.0, 1.0, 1.0)
    e2 = ee.new(0.55)
    e2.color = (0.70, 0.70, 0.70, 1.0)
    ee[-1].position = 1.0
    ee[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Y"], env.inputs["Fac"])

    streak = nt.nodes.new("ShaderNodeValToRGB")
    se = streak.color_ramp.elements
    se[0].position = 0.42
    se[0].color = (0.0, 0.0, 0.0, 1.0)
    se[1].position = 0.68
    se[1].color = (0.78, 0.78, 0.78, 1.0)
    nt.links.new(noise.outputs["Fac"], streak.inputs["Fac"])

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    nt.links.new(streak.outputs["Color"], mult.inputs[0])
    nt.links.new(env.outputs["Color"], mult.inputs[1])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ce = col_ramp.color_ramp.elements
    ce[0].position = 0.15
    ce[0].color = ts.hex_to_linear(outer_hex)
    ce[1].position = 0.75
    ce[1].color = ts.hex_to_linear(core_hex)
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], em.inputs["Color"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mult.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.diffuse_color = ts.hex_to_linear(core_hex)
    return mat


def make_ribbon_mat(name, head_hex, tail_hex, strength=4.2):
    """UV-faded sharp helical wind/flame ribbon (U=0 tail -> U=1 head)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength

    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ce = col_ramp.color_ramp.elements
    ce[0].position = 0.0
    ce[0].color = ts.hex_to_linear(tail_hex)
    ce[1].position = 0.85
    ce[1].color = ts.hex_to_linear(head_hex)
    nt.links.new(sep.outputs["X"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], em.inputs["Color"])

    a_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ae = a_ramp.color_ramp.elements
    ae[0].position = 0.0
    ae[0].color = (0.0, 0.0, 0.0, 1.0)
    m = ae.new(0.55)
    m.color = (0.45, 0.45, 0.45, 1.0)
    ae[-1].position = 0.95
    ae[-1].color = (0.92, 0.92, 0.92, 1.0)
    nt.links.new(sep.outputs["X"], a_ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.diffuse_color = ts.hex_to_linear(head_hex)
    return mat


def make_fresnel_dome_mat(name, hex_color, strength=3.6):
    """Translucent anime energy dome bright at Fresnel rim."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = ts.hex_to_linear(hex_color)
    em.inputs["Strength"].default_value = strength

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs[1].default_value = 0.0
    mr.inputs[2].default_value = 1.0
    mr.inputs[3].default_value = 0.04
    mr.inputs[4].default_value = 0.72

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mr.inputs[0])
    nt.links.new(mr.outputs[0], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.diffuse_color = ts.hex_to_linear(hex_color)
    return mat


def build_vortex_trail(name, col, m_vortex, m_ribbon, m_ring, direction=1.0):
    """Build 3D layered tornado vortex shell + 4 helical ribbons + ground scrape ring."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    u_segs = 40
    v_segs = 10
    grid = []
    for iv in range(v_segs + 1):
        v = iv / v_segs
        r = 2.35 + 1.95 * (v ** 1.25)
        z = 0.12 + 3.45 * v
        row = []
        for iu in range(u_segs + 1):
            u = iu / u_segs
            ang = direction * (u * 2.0 * math.pi + v * 1.1)
            row.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        grid.append(row)

    for iv in range(v_segs):
        v0, v1 = iv / v_segs, (iv + 1) / v_segs
        for iu in range(u_segs):
            u0, u1 = iu / u_segs, (iu + 1) / u_segs
            f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            f.material_index = 0
            for loop, uv_p in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_layer].uv = uv_p

    segs = 24
    for k in range(4):
        base_a = k * (math.pi / 2.0)
        z_off = 0.35 + 0.45 * (k % 2)
        rings = []
        for i in range(segs + 1):
            u = i / segs
            ang = base_a + direction * u * math.radians(175.0)
            r_mid = 2.55 + 0.95 * u
            half_w = 0.03 + 0.14 * math.sin(math.pi * u) * (u ** 0.4)
            z_c = z_off + 2.15 * (u ** 1.15)
            h_z = 0.04 + 0.11 * math.sin(math.pi * u)
            ca, sa = math.cos(ang), math.sin(ang)
            v0 = bm.verts.new(((r_mid - half_w) * ca, (r_mid - half_w) * sa, z_c - h_z))
            v1 = bm.verts.new(((r_mid + half_w) * ca, (r_mid + half_w) * sa, z_c - h_z))
            v2 = bm.verts.new(((r_mid + half_w) * ca, (r_mid + half_w) * sa, z_c + h_z))
            v3 = bm.verts.new(((r_mid - half_w) * ca, (r_mid - half_w) * sa, z_c + h_z))
            rings.append((u, (v0, v1, v2, v3)))

        for i in range(segs):
            u0, q0 = rings[i]
            u1, q1 = rings[i + 1]
            for s in range(4):
                sn = (s + 1) % 4
                f = bm.faces.new((q0[s], q1[s], q1[sn], q0[sn]))
                f.material_index = 1
                for loop, uv_p in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
                    loop[uv_layer].uv = uv_p

    bg.add_annular_lathe(
        bm,
        outer_rz=[(2.62, 0.05), (2.68, 0.12), (2.62, 0.18)],
        inner_rz=[(2.38, 0.18), (2.34, 0.12), (2.38, 0.05)],
        segs=36, mat_idx=2,
    )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object(name, bm, col, [m_vortex, m_ribbon, m_ring], smooth=True, auto_uv=False)
    ob.visible_shadow = False
    return ob


def add_jagged_bolt(bm, dir_vec, length, segs, zig_amp, mat_idx, rng):
    """Create a sharp zig-zag anime lightning bolt along dir_vec."""
    up = Vector((0.0, 0.0, 1.0))
    if abs(dir_vec.dot(up)) > 0.95:
        up = Vector((1.0, 0.0, 0.0))
    side1 = dir_vec.cross(up).normalized()
    side2 = dir_vec.cross(side1).normalized()

    pts = [Vector((0.0, 0.0, 0.0))]
    for i in range(1, segs):
        t = i / segs
        jitter = (side1 * rng.uniform(-1.0, 1.0) + side2 * rng.uniform(-1.0, 1.0)) * zig_amp * math.sin(math.pi * t)
        pts.append(dir_vec * (length * t) + jitter)
    pts.append(dir_vec * length)

    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg_v = b - a
        seg_l = seg_v.length
        if seg_l < 1e-4:
            continue
        q = seg_v.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        r_seg = 0.075 * (1.0 - 0.7 * (i / len(pts)))
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=4,
            radius1=r_seg, radius2=max(0.015, r_seg * 0.75), depth=seg_l * 1.06,
            matrix=Matrix.Translation((a + b) * 0.5) @ q,
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mat_idx


def build_spark_burst(col, m_core, m_outer, m_cyan):
    """Build 52 razor-thin anime spark needles + 8 jagged lightning bolts + tight clash core."""
    bm = bmesh.new()
    rng = random.Random(42)

    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.32)
    for f in bm.faces:
        f.material_index = 0

    for i in range(52):
        az = rng.uniform(0.0, 2.0 * math.pi)
        el = rng.uniform(-0.22, 1.05)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).normalized()
        length = rng.uniform(1.5, 5.8)
        offset = rng.uniform(0.25, 1.35)
        r_base = rng.uniform(0.025, 0.085)
        mat_i = 0 if i % 4 == 0 else (1 if i % 3 != 0 else 2)
        q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=4,
            radius1=r_base, radius2=0.004, depth=length,
            matrix=Matrix.Translation(d * (offset + length * 0.5)) @ q,
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mat_i

    for i in range(8):
        az = i * (math.pi / 4.0) + rng.uniform(-0.18, 0.18)
        el = rng.uniform(0.05, 0.65)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).normalized()
        add_jagged_bolt(bm, d, length=rng.uniform(3.8, 5.6), segs=6, zig_amp=0.48, mat_idx=2 if i % 2 == 0 else 0, rng=rng)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object("vfx_spark_burst", bm, col, [m_core, m_outer, m_cyan], smooth=False, auto_uv=True)
    ob.visible_shadow = False
    return ob


def build_shockwave(col, m_dome, m_gold, m_cyan):
    """Build Fresnel energy dome + 3 tilted shock rings + 8 radial ground energy cracks."""
    bm = bmesh.new()

    res = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=12, radius=1.15)
    for v in list(res["verts"]):
        if v.co.z < -0.05:
            bm.verts.remove(v)
        else:
            v.co.z *= 0.72
    for f in bm.faces:
        f.material_index = 0

    for tilt_x, tilt_y, r_in, r_out, h_z, mat_i in (
        (0.00, 0.00, 1.18, 1.34, 0.05, 1),
        (0.18, -0.12, 1.38, 1.50, 0.04, 2),
        (-0.15, 0.20, 1.62, 1.70, 0.03, 1),
    ):
        bm_tmp = bmesh.new()
        bg.add_annular_lathe(
            bm_tmp,
            outer_rz=[(r_out, -h_z), (r_out + 0.04, 0.0), (r_out, h_z)],
            inner_rz=[(r_in, h_z), (r_in - 0.02, 0.0), (r_in, -h_z)],
            segs=36, mat_idx=mat_i,
        )
        rot_m = Matrix.Rotation(tilt_x, 4, "X") @ Matrix.Rotation(tilt_y, 4, "Y")
        bmesh.ops.transform(bm_tmp, matrix=rot_m, verts=bm_tmp.verts)
        v_map = {v: bm.verts.new(v.co) for v in bm_tmp.verts}
        for f in bm_tmp.faces:
            nf = bm.faces.new([v_map[v] for v in f.verts])
            nf.material_index = mat_i
        bm_tmp.free()

    rng = random.Random(99)
    for i in range(8):
        a = i * (math.pi / 4.0) + rng.uniform(-0.12, 0.12)
        d = Vector((math.cos(a), math.sin(a), 0.04)).normalized()
        add_jagged_bolt(bm, d, length=rng.uniform(1.8, 2.5), segs=5, zig_amp=0.18, mat_idx=2, rng=rng)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object("vfx_shockwave", bm, col, [m_dome, m_gold, m_cyan], smooth=True, auto_uv=True)
    ob.visible_shadow = False
    return ob


def build_speed_lines(col, m_lines):
    """Build 64 dense ultra-thin tapered radial anime action lines around 9:16 periphery."""
    bm = bmesh.new()
    rng = random.Random(77)
    n_lines = 64
    for i in range(n_lines):
        a = i * (2.0 * math.pi / n_lines) + rng.uniform(-0.025, 0.025)
        r_in = rng.uniform(4.4, 6.8)
        r_out = 14.5
        w_in = 0.008
        w_out = rng.uniform(0.035, 0.085)
        ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa, ca
        pts = [
            (r_in * ca - w_in * nx, r_in * sa - w_in * ny),
            (r_out * ca - w_out * nx, r_out * sa - w_out * ny),
            (r_out * ca + w_out * nx, r_out * sa + w_out * ny),
            (r_in * ca + w_in * nx, r_in * sa + w_in * ny),
        ]
        bg.add_prism_from_2d(bm, pts, z_bot=-0.015, z_top=0.015, bevel=0.0, mat_body=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object("vfx_speed_lines", bm, col, [m_lines], smooth=False, auto_uv=True)
    ob.visible_shadow = False
    return ob


def build_impact_flash(col, m_core):
    """Build 3D crossed anime star-flare at clash point (never obscures screen)."""
    bm = bmesh.new()
    for axis_vec, length in (
        (Vector((1, 0, 0)), 8.5),
        (Vector((-1, 0, 0)), 8.5),
        (Vector((0, 0, 1)), 6.0),
        (Vector((0, 0, -1)), 3.2),
        (Vector((0.7, 0.7, 0.3)).normalized(), 4.5),
        (Vector((-0.7, -0.7, 0.3)).normalized(), 4.5),
    ):
        q = axis_vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=4,
            radius1=0.35, radius2=0.01, depth=length,
            matrix=Matrix.Translation(axis_vec * (length * 0.45)) @ q,
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object("vfx_impact_flash", bm, col, [m_core], smooth=False, auto_uv=True)
    ob.visible_shadow = False
    return ob


def main():
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)

    m_vortex_drag = make_vortex_shell_mat("mat_vfx_vortex_dragoon", "#EBF6FF", "#1E6BFF", strength=3.2)
    m_ribbon_drag = make_ribbon_mat("mat_vfx_ribbon_dragoon", "#FFFFFF", "#2EE8FF", strength=4.2)
    m_ring_drag = make_blended_emissive_mat("mat_vfx_ring_dragoon", "#2EE8FF", alpha=0.65, strength=3.4)

    m_vortex_dran = make_vortex_shell_mat("mat_vfx_vortex_dranzer", "#FFE875", "#E62028", strength=3.2)
    m_ribbon_dran = make_ribbon_mat("mat_vfx_ribbon_dranzer", "#FFF8C4", "#FF4824", strength=4.2)
    m_ring_dran = make_blended_emissive_mat("mat_vfx_ring_dranzer", "#FF6A1A", alpha=0.65, strength=3.4)

    m_spark_core = make_emissive_mat("mat_vfx_spark_core", "#FFFCE0", strength=7.5)
    m_spark_outer = make_emissive_mat("mat_vfx_spark_outer", "#FF6B1A", strength=5.2)
    m_spark_cyan = make_emissive_mat("mat_vfx_spark_cyan", "#5EE8FF", strength=5.5)

    m_shock_dome = make_fresnel_dome_mat("mat_vfx_shock_dome", "#9CF4FF", strength=3.6)
    m_shock_gold = make_blended_emissive_mat("mat_vfx_shock_gold", "#FFE875", alpha=0.82, strength=4.8)
    m_shock_cyan = make_blended_emissive_mat("mat_vfx_shock_cyan", "#70F3FF", alpha=0.78, strength=4.5)

    m_speed = make_blended_emissive_mat("mat_vfx_speed_lines", "#EBF6FF", alpha=0.52, strength=2.8)
    m_flash = make_blended_emissive_mat("mat_vfx_impact_flash", "#FFFCE0", alpha=0.85, strength=6.5)

    def make_col(name):
        c = bpy.data.collections.new(name)
        sc.collection.children.link(c)
        return c

    build_vortex_trail("vfx_trail_dragoon", make_col("Asset_VFX_SpinTrail_Dragoon"), m_vortex_drag, m_ribbon_drag, m_ring_drag, -1.0)
    build_vortex_trail("vfx_trail_dranzer", make_col("Asset_VFX_SpinTrail_Dranzer"), m_vortex_dran, m_ribbon_dran, m_ring_dran, 1.0)
    build_spark_burst(make_col("Asset_VFX_SparkBurst"), m_spark_core, m_spark_outer, m_spark_cyan)
    build_shockwave(make_col("Asset_VFX_Shockwave"), m_shock_dome, m_shock_gold, m_shock_cyan)
    build_speed_lines(make_col("Asset_VFX_SpeedLines"), m_speed)
    build_impact_flash(make_col("Asset_VFX_ImpactFlash"), m_flash)

    all_obs = [o.name for o in bpy.data.objects if o.type == "MESH"]
    per_asset = {}
    for ob_name in all_obs:
        rep = qa_check.run(objects=[ob_name], profile="render", eps=0.01, tol=0.05)
        per_asset[ob_name] = rep["objects"][ob_name]["tris"]

    out_path = os.path.join(ROOT, "30_vfx", "vfx_pack.blend")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_path)

    print("@@JSON@@ " + json.dumps({"ok": True, "path": out_path, "tris": per_asset}))


if __name__ == "__main__":
    main()
