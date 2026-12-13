"""Build Gate 5 modular Anime VFX Pack in 30_vfx/vfx_pack.blend.

Assets (each in its own Collection for clean linking with link=True):
  - Asset_VFX_SpinTrail_Dragoon (cyan #2EE8FF / ice white leading edge)
  - Asset_VFX_SpinTrail_Dranzer (flame #FF4824 / gold leading edge)
  - Asset_VFX_SparkBurst        (core #FFF3B0 + outer #FF8C1A + cyan clash #5EE8FF)
  - Asset_VFX_Shockwave         (gold #FFE875 + cyan #70F3FF expanding rings)
  - Asset_VFX_SpeedLines        (radial peripheral anime action lines)
  - Asset_VFX_ImpactFlash       (camera-space impact flash card)

Scale: 1 Blender unit = 1 cm.
"""
import json
import math
import os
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


def make_emissive_mat(name, hex_color, strength=3.5):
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


def make_trail_mat(name, head_hex, tail_hex, strength=3.2):
    """UV-faded anime spin trail (U: 0=tail -> 1=head, V: soft edge falloff)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength

    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # Color ramp along U (tail -> bright head)
    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ce = col_ramp.color_ramp.elements
    ce[0].position = 0.0
    ce[0].color = ts.hex_to_linear(tail_hex)
    ce[1].position = 0.88
    ce[1].color = ts.hex_to_linear(head_hex)
    nt.links.new(sep.outputs["X"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], em.inputs["Color"])

    # Alpha along U (fade out cleanly at tail)
    a_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ae = a_ramp.color_ramp.elements
    ae[0].position = 0.0
    ae[0].color = (0.0, 0.0, 0.0, 1.0)
    mid = ae.new(0.45)
    mid.color = (0.45, 0.45, 0.45, 1.0)
    ae[-1].position = 0.92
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


def make_blended_emissive_mat(name, hex_color, alpha=0.65, strength=3.0):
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


def make_radial_flash_mat(name, hex_color, max_alpha=0.26, strength=2.2, radius=14.0):
    """Soft radial anime impact flash (never obscures the whole screen)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = ts.hex_to_linear(hex_color)
    em.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = "LENGTH"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs[1].default_value = 0.0
    mr.inputs[2].default_value = radius
    mr.inputs[3].default_value = max_alpha
    mr.inputs[4].default_value = 0.0

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Object"], vm.inputs[0])
    nt.links.new(vm.outputs["Value"], mr.inputs[0])
    nt.links.new(mr.outputs[0], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.diffuse_color = ts.hex_to_linear(hex_color)
    return mat


def build_spin_trail_mesh(name, col, mat, direction=1.0, r_in=2.45, r_out=3.25, z_base=1.15):
    """Build two stacked anime crescent ribbon arcs with clean UVs (U=0 tail -> U=1 head)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs = 28
    arc_span = math.radians(230.0)

    for layer_idx, (ri, ro, z0, z1, ang_off) in enumerate((
        (r_in, r_out, z_base - 0.12, z_base + 0.16, 0.0),
        (r_in + 0.25, r_out + 0.45, z_base + 0.32, z_base + 0.52, math.radians(140.0) * direction),
    )):
        rings = []
        for i in range(segs + 1):
            u = i / segs
            # Taper width from sharp tail (0.08) to full head (1.0)
            w_scale = 0.08 + 0.92 * (u ** 0.7)
            r_mid = 0.5 * (ri + ro)
            half_w = 0.5 * (ro - ri) * w_scale
            ang = ang_off + direction * u * arc_span
            ca, sa = math.cos(ang), math.sin(ang)
            v_in_b = bm.verts.new(((r_mid - half_w) * ca, (r_mid - half_w) * sa, z0))
            v_out_b = bm.verts.new(((r_mid + half_w) * ca, (r_mid + half_w) * sa, z0))
            v_out_t = bm.verts.new(((r_mid + half_w) * ca, (r_mid + half_w) * sa, z1))
            v_in_t = bm.verts.new(((r_mid - half_w) * ca, (r_mid - half_w) * sa, z1))
            rings.append((u, (v_in_b, v_out_b, v_out_t, v_in_t)))

        for i in range(segs):
            u0, q0 = rings[i]
            u1, q1 = rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                f = bm.faces.new((q0[k], q1[k], q1[kn], q0[kn]))
                f.material_index = 0
                for loop, u_val, v_val in zip(
                    f.loops,
                    (u0, u1, u1, u0),
                    (k / 4.0, k / 4.0, (k + 1) / 4.0, (k + 1) / 4.0),
                ):
                    loop[uv_layer].uv = (u_val, v_val)
        # End caps
        for idx, quad in ((0, rings[0][1]), (1, rings[-1][1])):
            verts = (quad[3], quad[2], quad[1], quad[0]) if idx == 0 else quad
            f = bm.faces.new(verts)
            f.material_index = 0
            u_c = 0.0 if idx == 0 else 1.0
            for loop in f.loops:
                loop[uv_layer].uv = (u_c, 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object(name, bm, col, [mat], smooth=True, auto_uv=False)
    ob.visible_shadow = False
    return ob


def build_spark_burst(col, m_core, m_outer, m_cyan):
    """Build spiky 3D anime clash spark star (14 radial shards + bright core)."""
    bm = bmesh.new()
    # Central core octahedron
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.55)
    for f in bm.faces:
        f.material_index = 0

    # 14 sharp radial anime spark spikes
    dirs = []
    for i in range(10):
        a = i * (2.0 * math.pi / 10.0)
        z_tilt = 0.38 * math.sin(i * 1.9)
        dirs.append((Vector((math.cos(a), math.sin(a), z_tilt)).normalized(), 2.8 + 0.9 * (i % 2), 1 if i % 3 else 2))
    for i in range(4):
        a = i * (math.pi / 2.0) + 0.4
        dirs.append((Vector((0.55 * math.cos(a), 0.55 * math.sin(a), 0.85)).normalized(), 3.2, 1))

    for d, length, mat_i in dirs:
        q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=4,
            radius1=0.26, radius2=0.02, depth=length,
            matrix=Matrix.Translation(d * (length * 0.52)) @ q,
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mat_i

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object("vfx_spark_burst", bm, col, [m_core, m_outer, m_cyan], smooth=False, auto_uv=True)
    ob.visible_shadow = False
    return ob


def build_shockwave(col, m_gold, m_cyan):
    """Build dual concentric anime shockwave rings."""
    bm = bmesh.new()
    # Main flat-angled energy ring
    bg.add_annular_lathe(
        bm,
        outer_rz=[(1.35, -0.10), (1.45, 0.0), (1.35, 0.10)],
        inner_rz=[(1.00, 0.10), (0.95, 0.0), (1.00, -0.10)],
        segs=36, mat_idx=0,
    )
    # Outer thin cyan halo ring
    bg.add_annular_lathe(
        bm,
        outer_rz=[(1.72, -0.05), (1.76, 0.0), (1.72, 0.05)],
        inner_rz=[(1.56, 0.05), (1.54, 0.0), (1.56, -0.05)],
        segs=36, mat_idx=1,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object("vfx_shockwave", bm, col, [m_gold, m_cyan], smooth=True, auto_uv=True)
    ob.visible_shadow = False
    return ob


def build_speed_lines(col, m_lines):
    """Build 24 radial anime speed-line needles around outer 9:16 periphery (XY plane)."""
    bm = bmesh.new()
    n_lines = 24
    for i in range(n_lines):
        a = i * (2.0 * math.pi / n_lines) + (0.04 if i % 2 else -0.03)
        r_in = 5.4 + 0.9 * (i % 3)
        r_out = 13.5
        w_in = 0.025
        w_out = 0.14
        ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa, ca
        pts = [
            (r_in * ca - w_in * nx, r_in * sa - w_in * ny),
            (r_out * ca - w_out * nx, r_out * sa - w_out * ny),
            (r_out * ca + w_out * nx, r_out * sa + w_out * ny),
            (r_in * ca + w_in * nx, r_in * sa + w_in * ny),
        ]
        bg.add_prism_from_2d(bm, pts, z_bot=-0.02, z_top=0.02, bevel=0.0, mat_body=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bg.finish_mesh_object("vfx_speed_lines", bm, col, [m_lines], smooth=False, auto_uv=True)
    ob.visible_shadow = False
    return ob


def build_impact_flash(col, m_flash):
    """Build thin camera-space flash quad."""
    bm = bmesh.new()
    bg.add_box(bm, 0.0, 0.0, 0.0, 26.0, 42.0, 0.04, mat_idx=0)
    ob = bg.finish_mesh_object("vfx_impact_flash", bm, col, [m_flash], smooth=False, auto_uv=True)
    ob.visible_shadow = False
    return ob


def main():
    bg.create_empty_scene_for_part()
    sc = ts.setup_scene_defaults(samples=16)

    m_trail_drag = make_trail_mat("mat_vfx_trail_dragoon", "#EBF2FF", "#2EE8FF", strength=3.4)
    m_trail_dran = make_trail_mat("mat_vfx_trail_dranzer", "#FFE875", "#FF4824", strength=3.4)
    m_spark_core = make_emissive_mat("mat_vfx_spark_core", "#FFF3B0", strength=6.5)
    m_spark_outer = make_emissive_mat("mat_vfx_spark_outer", "#FF8C1A", strength=4.8)
    m_spark_cyan = make_emissive_mat("mat_vfx_spark_cyan", "#5EE8FF", strength=4.8)
    m_shock_gold = make_blended_emissive_mat("mat_vfx_shock_gold", "#FFE875", alpha=0.80, strength=4.5)
    m_shock_cyan = make_blended_emissive_mat("mat_vfx_shock_cyan", "#70F3FF", alpha=0.72, strength=4.0)
    m_speed = make_blended_emissive_mat("mat_vfx_speed_lines", "#EBF6FF", alpha=0.58, strength=2.8)
    m_flash = make_radial_flash_mat("mat_vfx_impact_flash", "#FFF7D6", max_alpha=0.14, strength=1.4, radius=6.5)

    def make_col(name):
        c = bpy.data.collections.new(name)
        sc.collection.children.link(c)
        return c

    c_tr_d = make_col("Asset_VFX_SpinTrail_Dragoon")
    build_spin_trail_mesh("vfx_trail_dragoon", c_tr_d, m_trail_drag, direction=-1.0)

    c_tr_r = make_col("Asset_VFX_SpinTrail_Dranzer")
    build_spin_trail_mesh("vfx_trail_dranzer", c_tr_r, m_trail_dran, direction=1.0)

    c_sp = make_col("Asset_VFX_SparkBurst")
    build_spark_burst(c_sp, m_spark_core, m_spark_outer, m_spark_cyan)

    c_sw = make_col("Asset_VFX_Shockwave")
    build_shockwave(c_sw, m_shock_gold, m_shock_cyan)

    c_sl = make_col("Asset_VFX_SpeedLines")
    build_speed_lines(c_sl, m_speed)

    c_fl = make_col("Asset_VFX_ImpactFlash")
    build_impact_flash(c_fl, m_flash)

    all_obs = [o.name for o in bpy.data.objects if o.type == "MESH"]
    per_asset = {}
    errors = []
    for ob_name in all_obs:
        rep = qa_check.run(objects=[ob_name], profile="render", eps=0.01, tol=0.05)
        per_asset[ob_name] = rep["objects"][ob_name]["tris"]
        if not rep["pass"]:
            errors.extend(f"{ob_name}: {e}" for e in rep["errors"])

    out_path = os.path.join(ROOT, "30_vfx", "vfx_pack.blend")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_path)

    print("@@JSON@@ " + json.dumps({
        "ok": len(errors) == 0,
        "path": out_path,
        "tris": per_asset,
        "errors": errors,
    }))


if __name__ == "__main__":
    main()
