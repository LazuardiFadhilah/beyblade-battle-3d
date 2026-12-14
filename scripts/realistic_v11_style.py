"""v10 Ultra-Real Live-Action CGI Style Overhaul:
1. Surface imperfections: concentric stadium scuff rings, metal/plastic micro-scratches, AO crevice wear, vinyl sticker sheen
2. Real-world tabletop set: hides anime stands/pillars/sky dome, adds dark concrete/walnut studio tabletop
3. Subtle volumetric studio haze + 3-point softbox lighting + AgX Medium High Contrast + macro DOF
4. Dynamic 3D Clash Point Light & 3D ballistic spark mesh support
"""
import math
import random
import bpy
from mathutils import Vector

PBR_SPECS = {
    "mat_toon_dragoon_white":  ("plastic", "#EAEDF2", 0.22),
    "mat_toon_dragoon_grey":   ("plastic", "#C5CCD6", 0.28),
    "mat_toon_dragoon_red":    ("plastic", "#C81D25", 0.22),
    "mat_toon_dragoon_green":  ("plastic", "#0E9A48", 0.24),
    "mat_toon_dragoon_rubber": ("rubber",  "#1A1D26", 0.78),
    "mat_toon_silver_cool":    ("metal",   "#C6D0DC", 0.22),
    "mat_toon_dranzer_blue":   ("plastic", "#123A9C", 0.22),
    "mat_toon_dranzer_red":    ("plastic", "#C92A2A", 0.22),
    "mat_toon_dranzer_yellow": ("plastic", "#E6C625", 0.24),
    "mat_toon_dranzer_green":  ("plastic", "#0D9E4A", 0.24),
    "mat_toon_silver_warm":    ("metal",   "#AEB6C0", 0.25),
    "mat_toon_dark_ink":       ("rubber",  "#14161D", 0.65),
    "mat_toon_arena_dish":     ("stadium", "#262B36", 0.24),
    "mat_toon_arena_rim":      ("plastic", "#BDC6D4", 0.30),
    "mat_toon_arena_mark":     ("decal",   "#2DA8CC", 0.36),
    "mat_toon_arena_blue":     ("plastic", "#1A52B8", 0.28),
    "mat_toon_arena_red":      ("plastic", "#B81D24", 0.28),
}


def hex_to_linear(hex_str):
    h = hex_str.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def make_scene_local_and_strip_outlines():
    for m in list(bpy.data.materials):
        if m.library:
            m.make_local()
    for o in list(bpy.data.objects):
        if o.library:
            o.make_local()
        for md in o.modifiers:
            if md.name == "mod_outline_global":
                md.show_render = False
                md.show_viewport = False
        if o.type == "MESH" and o.data and o.data.library:
            o.data.make_local()


def _build_pbr_nodes_v10(mat, kind, base_col, rough, tex_img=None):
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (550, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    texc = nt.nodes.new("ShaderNodeTexCoord")
    texc.location = (-850, -140)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-620, -140)
    noise.inputs["Scale"].default_value = 55.0 if kind != "stadium" else 22.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.72
    nt.links.new(texc.outputs["Object"], noise.inputs["Vector"])

    # Stadium concentric battle scuff rings + micro-scratches (high contrast in roughness & subtle color)
    if kind == "stadium":
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.location = (-620, -360)
        wave.wave_type = "RINGS"
        wave.rings_direction = "Z"
        wave.inputs["Scale"].default_value = 2.6
        wave.inputs["Distortion"].default_value = 1.4
        wave.inputs["Detail"].default_value = 6.0
        nt.links.new(texc.outputs["Object"], wave.inputs["Vector"])

        scuff_ramp = nt.nodes.new("ShaderNodeValToRGB")
        scuff_ramp.location = (-400, -360)
        scuff_ramp.color_ramp.elements[0].position = 0.62
        scuff_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        scuff_ramp.color_ramp.elements[1].position = 0.88
        scuff_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(wave.outputs["Fac"], scuff_ramp.inputs["Fac"])

        mix_scuff = nt.nodes.new("ShaderNodeMix")
        mix_scuff.data_type = "FLOAT"
        mix_scuff.location = (-260, -240)
        mix_scuff.inputs["Factor"].default_value = 0.65
        nt.links.new(noise.outputs["Fac"], mix_scuff.inputs[2])
        nt.links.new(scuff_ramp.outputs["Color"], mix_scuff.inputs[3])
        rough_src = mix_scuff.outputs[0]
    else:
        rough_src = noise.outputs["Fac"]

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.location = (-220, -80)
    rmap.clamp = True
    rmap.inputs[1].default_value = 0.22
    rmap.inputs[2].default_value = 0.78
    rmap.inputs[3].default_value = max(0.06, rough - 0.12)
    rmap.inputs[4].default_value = min(0.95, rough + 0.34 if kind == "stadium" else rough + 0.16)
    nt.links.new(rough_src, rmap.inputs[0])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -280)
    bump.inputs["Strength"].default_value = 0.20 if kind == "stadium" else (0.06 if kind in ("plastic", "metal") else 0.08)
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(rough_src, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if tex_img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-360, 180)
        tex.extension = "EXTEND"
        tex.image = tex_img
        if tex_img.colorspace_settings.name != "sRGB":
            tex_img.colorspace_settings.name = "sRGB"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Coat Weight"].default_value = 0.55
        bsdf.inputs["Coat Roughness"].default_value = 0.08
        return

    # Subtle AO crevice darkening for physical depth on plastic & metal
    if kind in ("plastic", "metal"):
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.location = (-420, 220)
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.6
        ao_col = nt.nodes.new("ShaderNodeMix")
        ao_col.data_type = "RGBA"
        ao_col.blend_type = "MULTIPLY"
        ao_col.location = (-140, 180)
        ao_col.inputs["Factor"].default_value = 0.35
        ao_col.inputs[6].default_value = base_col
        nt.links.new(ao.outputs["Color"], ao_col.inputs[7])
        nt.links.new(ao_col.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base_col

    if kind == "metal":
        bsdf.inputs["Metallic"].default_value = 1.0
        if "Anisotropic" in bsdf.inputs:
            bsdf.inputs["Anisotropic"].default_value = 0.70
    elif kind == "plastic":
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.42
        bsdf.inputs["Coat Roughness"].default_value = 0.09
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.08
            bsdf.inputs["Subsurface Scale"].default_value = 0.08
    elif kind == "stadium":
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.50
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    elif kind == "rubber":
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    elif kind == "decal":
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.22


def convert_all_materials_to_pbr():
    for mat in bpy.data.materials:
        if mat.name == "mat_outline_global":
            continue
        if not (mat.name.startswith("mat_toon_") or mat.name.startswith("mat_")):
            continue
        nt = mat.node_tree
        if not nt:
            continue
        tex_img = None
        fallback_col = tuple(mat.diffuse_color)
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image is not None:
                tex_img = n.image
            elif n.type == "GROUP" and "Base Color" in n.inputs:
                if not n.inputs["Base Color"].is_linked:
                    fallback_col = tuple(n.inputs["Base Color"].default_value)
        if mat.name in PBR_SPECS:
            kind, hex_c, rough = PBR_SPECS[mat.name]
            base_col = hex_to_linear(hex_c)
        elif "silver" in mat.name or "metal" in mat.name:
            kind, base_col, rough = "metal", fallback_col, 0.24
        else:
            kind, base_col, rough = "plastic", fallback_col, 0.24
        _build_pbr_nodes_v10(mat, kind, base_col, rough, tex_img=tex_img)


def build_realworld_set_and_haze(sc):
    """Replace anime stands/pillars/sky dome/floor deck with a real dark walnut tabletop + subtle volumetric haze."""
    for hide_name in ("arena_stands", "arena_pillars", "arena_sky_dome", "arena_floor_deck", "arena_pedestal"):
        ob = bpy.data.objects.get(hide_name)
        if ob:
            ob.hide_render = True
            ob.hide_viewport = True

    # Real-world dark walnut wood workshop tabletop flush under stadium (strong contact shadow)
    if bpy.data.objects.get("Studio_Tabletop") is None:
        bpy.ops.mesh.primitive_plane_add(size=280.0, location=(0.0, 0.0, 0.0))
        tbl = bpy.context.active_object
        tbl.name = "Studio_Tabletop"
        mat = bpy.data.materials.new("mat_studio_tabletop")
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        texc = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (0.12, 1.4, 1.0)
        nt.links.new(texc.outputs["Object"], mapping.inputs["Vector"])

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Y"
        wave.inputs["Scale"].default_value = 0.45
        wave.inputs["Distortion"].default_value = 6.5
        wave.inputs["Detail"].default_value = 8.0
        nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.18
        ramp.color_ramp.elements[0].color = (0.032, 0.018, 0.010, 1.0)
        ramp.color_ramp.elements[1].position = 0.82
        ramp.color_ramp.elements[1].color = (0.095, 0.052, 0.028, 1.0)
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.inputs[3].default_value = 0.34
        rmap.inputs[4].default_value = 0.62
        nt.links.new(wave.outputs["Fac"], rmap.inputs[0])
        nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.12
        bump.inputs["Distance"].default_value = 0.05
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        tbl.data.materials.append(mat)

    # Out-of-focus Live Tournament Audience Silhouettes + Arena Crowd Bokeh Lights (no haze box!)
    if bpy.data.objects.get("Audience_Sil_00") is None:
        sil_mat = bpy.data.materials.new("mat_audience_sil")
        s_bsdf = sil_mat.node_tree.nodes.get("Principled BSDF")
        s_bsdf.inputs["Base Color"].default_value = (0.018, 0.022, 0.032, 1.0)
        s_bsdf.inputs["Roughness"].default_value = 0.85

        bok_warm = bpy.data.materials.new("mat_bokeh_warm")
        b_nt = bok_warm.node_tree
        b_nt.nodes.clear()
        b_out = b_nt.nodes.new("ShaderNodeOutputMaterial")
        b_em = b_nt.nodes.new("ShaderNodeEmission")
        b_em.inputs["Color"].default_value = (1.0, 0.62, 0.25, 1.0)
        b_em.inputs["Strength"].default_value = 18.0
        b_nt.links.new(b_em.outputs["Emission"], b_out.inputs["Surface"])

        bok_cool = bpy.data.materials.new("mat_bokeh_cool")
        c_nt = bok_cool.node_tree
        c_nt.nodes.clear()
        c_out = c_nt.nodes.new("ShaderNodeOutputMaterial")
        c_em = c_nt.nodes.new("ShaderNodeEmission")
        c_em.inputs["Color"].default_value = (0.35, 0.72, 1.0, 1.0)
        c_em.inputs["Strength"].default_value = 16.0
        c_nt.links.new(c_em.outputs["Emission"], c_out.inputs["Surface"])

        rng = random.Random(77)
        for i in range(28):
            ang = (2.0 * math.pi * i) / 28.0 + rng.uniform(-0.08, 0.08)
            rad = rng.uniform(76.0, 96.0)
            z = rng.uniform(10.0, 26.0)
            x, y = math.cos(ang) * rad, math.sin(ang) * rad
            # Torso + Head silhouette
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=rng.uniform(3.2, 4.4), depth=rng.uniform(14.0, 20.0), location=(x, y, z))
            ob = bpy.context.active_object
            ob.name = f"Audience_Sil_{i:02d}"
            ob.data.materials.append(sil_mat)

        for i in range(24):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rad = rng.uniform(72.0, 94.0)
            z = rng.uniform(15.0, 38.0)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=rng.uniform(0.55, 1.1), location=(math.cos(ang) * rad, math.sin(ang) * rad, z))
            ob = bpy.context.active_object
            ob.name = f"Audience_Bokeh_{i:02d}"
            ob.data.materials.append(bok_warm if i % 2 == 0 else bok_cool)


def rig_lighting_realistic(sc):
    old_col = bpy.data.collections.get("Rig_Lighting")
    if old_col is not None:
        for ob in list(old_col.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    else:
        old_col = bpy.data.collections.new("Rig_Lighting")
        sc.collection.children.link(old_col)

    world = sc.world or bpy.data.worlds.new("World_Studio_Real")
    sc.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    texc = wnt.nodes.new("ShaderNodeTexCoord")
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    wnt.links.new(texc.outputs["Generated"], sep.inputs["Vector"])

    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.0
    elts[0].color = (0.015, 0.018, 0.025, 1.0)
    elts[1].position = 0.48
    elts[1].color = (0.06, 0.08, 0.11, 1.0)
    e_hor = ramp.color_ramp.elements.new(0.56)
    e_hor.color = (0.75, 0.80, 0.88, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.66)
    e_mid.color = (0.10, 0.12, 0.16, 1.0)
    e2 = ramp.color_ramp.elements.new(0.78)
    e2.color = (0.85, 0.88, 0.94, 1.0)
    e3 = ramp.color_ramp.elements.new(0.92)
    e3.color = (1.00, 0.99, 0.96, 1.0)
    wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wnt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

    def add_area(name, loc, target, energy, size, color_rgb):
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "RECTANGLE"
        ld.size = size
        ld.size_y = size * 0.65
        ld.energy = energy
        ld.color = color_rgb
        ob = bpy.data.objects.new(name, ld)
        ob.location = Vector(loc)
        direction = (Vector(target) - ob.location).normalized()
        ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        old_col.objects.link(ob)
        return ob

    add_area("Studio_Key_Softbox",  (22.0, -28.0, 34.0), (0.0, 0.0, 1.5), 7200.0, 9.0,  (1.00, 0.97, 0.92))
    add_area("Studio_Rim_Strip",    (-24.0, 30.0, 18.0), (0.0, 0.0, 1.5), 4600.0, 12.0, (0.78, 0.90, 1.00))
    add_area("Studio_Fill_Bounce",  (-32.0, -18.0, 20.0), (0.0, 0.0, 1.0), 650.0,  36.0, (0.86, 0.91, 1.00))

    # Dynamic 3D Clash Point Light (off by default, lit on clash frames!)
    cl_data = bpy.data.lights.new("Clash_Flash_Light", "POINT")
    cl_data.energy = 0.0
    cl_data.color = (1.0, 0.36, 0.05)  # rich warm amber-orange
    cl_data.shadow_soft_size = 1.6
    cl_ob = bpy.data.objects.new("Clash_Flash_Light", cl_data)
    old_col.objects.link(cl_ob)


def ensure_3d_spark_pool(sc, count=36):
    """Create 36 thin, needle-sharp 3D emissive spark shards that can be occluded behind Beyblades in 3D."""
    col = bpy.data.collections.get("Rig_Lighting") or sc.collection
    if bpy.data.materials.get("mat_spark_3d") is None:
        smat = bpy.data.materials.new("mat_spark_3d")
        nt = smat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (1.0, 0.38, 0.05, 1.0)
        em.inputs["Strength"].default_value = 32.0
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    else:
        smat = bpy.data.materials["mat_spark_3d"]

    sparks = []
    for i in range(count):
        name = f"Spark3D_{i:02d}"
        ob = bpy.data.objects.get(name)
        if ob is None:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -200.0))
            ob = bpy.context.active_object
            ob.name = name
            ob.scale = (0.018, 0.018, 0.35)
            ob.data.materials.append(smat)
            if ob.name not in col.objects:
                for c in list(ob.users_collection):
                    c.objects.unlink(ob)
                col.objects.link(ob)
        ob.hide_render = True
        sparks.append(ob)
    return sparks


def update_3d_clash_fx_for_frame(sid, lf, sparks):
    """Position 3D Clash Point Light & 3D Spark Shards for the current frame."""
    cl = bpy.data.objects.get("Clash_Flash_Light")
    d_root = bpy.data.objects.get("Dragoon_Root")
    r_root = bpy.data.objects.get("Dranzer_Root")
    if not (cl and d_root and r_root):
        return

    clash_start, dur, power, seed = None, 12, 1.0, 0
    if sid == "shot04" and 24 <= lf <= 38:
        clash_start, dur, power, seed = 24, 14, 1.1, 404
    elif sid == "shot05" and 22 <= lf <= 34:
        clash_start, dur, power, seed = 22, 12, 1.0, 501
    elif sid == "shot05" and 46 <= lf <= 58:
        clash_start, dur, power, seed = 46, 12, 1.05, 502
    elif sid == "shot06" and 42 <= lf <= 60:
        clash_start, dur, power, seed = 42, 18, 1.4, 606

    if clash_start is None:
        cl.data.energy = 0.0
        for sp in sparks:
            sp.hide_render = True
        return

    dt = lf - clash_start
    mid = 0.5 * (d_root.matrix_world.translation + r_root.matrix_world.translation) + Vector((0.0, 0.0, 1.4))
    cl.location = mid
    cl.data.energy = 8500.0 * power * max(0.0, 1.0 - dt / 5.0) if dt <= 5 else 0.0

    rng = random.Random(seed)
    t_sec = dt / 30.0
    g = 980.0
    fade = max(0.0, 1.0 - dt / float(dur))
    for sp in sparks:
        ang = rng.uniform(0.0, 2.0 * math.pi)
        elev = rng.uniform(0.15, 1.15)
        spd = rng.uniform(28.0, 75.0) * power
        vx = math.cos(ang) * math.cos(elev) * spd
        vy = math.sin(ang) * math.cos(elev) * spd
        vz = math.sin(elev) * spd

        pos = mid + Vector((vx * t_sec, vy * t_sec, vz * t_sec - 0.5 * g * (t_sec ** 2) * 0.08))
        if pos.z < 0.2:
            pos.z = 0.2 + abs(pos.z - 0.2) * 0.35
        vel = Vector((vx, vy, vz - g * t_sec * 0.08))
        sp.location = pos
        if vel.length > 1e-4:
            sp.rotation_euler = vel.normalized().to_track_quat("Z", "Y").to_euler()
        sp.hide_render = True  # v11: 2D ballistic sparks handle sharp streaks; keep 3D Clash_Flash_Light!


def apply_handheld_camera_micro_drift(sid, lf):
    """Apply subtle organic handheld breathing + 1-frame clash recoil on Shot_Cam via delta_rotation_euler."""
    cam = bpy.data.objects.get("Shot_Cam")
    if not cam:
        return
    dx = 0.0028 * math.sin(lf * 0.17) + 0.0014 * math.cos(lf * 0.43)
    dy = 0.0022 * math.cos(lf * 0.13)
    if (sid == "shot04" and lf == 24) or (sid == "shot05" and lf in (22, 46)) or (sid == "shot06" and lf in (42, 43)):
        dx += 0.009
        dy -= 0.006
    cam.delta_rotation_euler = (dx, dy, 0.0)


def setup_realistic_camera_and_render(sc, samples=16, mb_steps=8):
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = 30

    sc.eevee.taa_render_samples = samples
    if hasattr(sc.eevee, "use_raytracing"):
        sc.eevee.use_raytracing = True
    if hasattr(sc.eevee, "use_shadows"):
        sc.eevee.use_shadows = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.40
    if hasattr(sc.eevee, "motion_blur_steps"):
        sc.eevee.motion_blur_steps = mb_steps

    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.use_compositing = False

    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.50

    cam = bpy.data.objects.get("Shot_Cam")
    focus_ob = bpy.data.objects.get("Dragoon_Root")
    if cam and cam.data and focus_ob:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_object = focus_ob
        cam.data.dof.aperture_fstop = 2.2  # macro miniature shallow DOF


def apply_v10_overhaul(sc, samples=16, mb_steps=8):
    make_scene_local_and_strip_outlines()
    convert_all_materials_to_pbr()
    build_realworld_set_and_haze(sc)
    rig_lighting_realistic(sc)
    sparks = ensure_3d_spark_pool(sc, count=36)
    setup_realistic_camera_and_render(sc, samples=samples, mb_steps=mb_steps)
    return sparks
