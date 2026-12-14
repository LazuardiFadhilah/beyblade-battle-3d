"""Live-Action CGI / Photorealistic PBR Style Converter for Beyblade Battle 3D.

Converts linked/local toon scenes (40_shots/v7/*.blend) at render-time into
physical PBR materials + studio softbox lighting + AgX + DOF + EEVEE Raytracing,
without modifying the original v7/v8 .blend files on disk.
"""
import math
import bpy
from mathutils import Vector

# Calibrated PBR albedo (hex) & material class per mat_toon_* name
PBR_SPECS = {
    # Dragoon S (Injection-molded ABS + rubber tip + die-cast zinc)
    "mat_toon_dragoon_white":  ("plastic", "#EAEDF2", 0.22),
    "mat_toon_dragoon_grey":   ("plastic", "#C5CCD6", 0.28),
    "mat_toon_dragoon_red":    ("plastic", "#C81D25", 0.22),
    "mat_toon_dragoon_green":  ("plastic", "#0E9A48", 0.24),
    "mat_toon_dragoon_rubber": ("rubber",  "#1A1D26", 0.78),
    "mat_toon_silver_cool":    ("metal",   "#C6D0DC", 0.22),
    # Dranzer S
    "mat_toon_dranzer_blue":   ("plastic", "#123A9C", 0.22),
    "mat_toon_dranzer_red":    ("plastic", "#C92A2A", 0.22),
    "mat_toon_dranzer_yellow": ("plastic", "#E6C625", 0.24),
    "mat_toon_dranzer_green":  ("plastic", "#0D9E4A", 0.24),
    "mat_toon_silver_warm":    ("metal",   "#AEB6C0", 0.25),
    # Shared & Stadium (Polycarbonate + Matte dark hardware)
    "mat_toon_dark_ink":       ("rubber",  "#14161D", 0.65),
    "mat_toon_arena_dish":     ("stadium", "#2A2F3B", 0.26),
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
    """Make linked objects/materials local and disable all anime ink outlines."""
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


def _build_pbr_nodes(mat, kind, base_col, rough, tex_img=None):
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (450, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Procedural micro-surface variation (eliminates flat CG plastic look)
    texc = nt.nodes.new("ShaderNodeTexCoord")
    texc.location = (-720, -140)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, -140)
    noise.inputs["Scale"].default_value = 45.0 if kind != "stadium" else 18.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(texc.outputs["Object"], noise.inputs["Vector"])

    # Roughness variation +-0.12 around target roughness (stronger break-up for realism)
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.location = (-260, -80)
    rmap.clamp = True
    rmap.inputs[1].default_value = 0.25
    rmap.inputs[2].default_value = 0.75
    rmap.inputs[3].default_value = max(0.05, rough - 0.11)
    rmap.inputs[4].default_value = min(0.95, rough + 0.13)
    nt.links.new(noise.outputs["Fac"], rmap.inputs[0])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    # Micro-bump for physical surface grain & battle scuffs
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-180, -280)
    bump.inputs["Strength"].default_value = 0.08 if kind == "stadium" else (0.045 if kind in ("plastic", "metal") else 0.08)
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if tex_img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-360, 180)
        tex.extension = "EXTEND"
        tex.image = tex_img
        if tex_img.colorspace_settings.name != "sRGB":
            tex_img.colorspace_settings.name = "sRGB"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.10
        return

    bsdf.inputs["Base Color"].default_value = base_col
    if kind == "metal":
        bsdf.inputs["Metallic"].default_value = 1.0
        if "Anisotropic" in bsdf.inputs:
            bsdf.inputs["Anisotropic"].default_value = 0.65
    elif kind == "plastic":
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.38
        bsdf.inputs["Coat Roughness"].default_value = 0.10
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.08
            bsdf.inputs["Subsurface Scale"].default_value = 0.08
    elif kind == "stadium":
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.48
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    elif kind == "rubber":
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    elif kind == "decal":
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.18


def convert_all_materials_to_pbr():
    """Convert every mat_toon_* (and bit-chip sticker materials) to Principled BSDF."""
    for mat in bpy.data.materials:
        if mat.name == "mat_outline_global":
            continue
        if not (mat.name.startswith("mat_toon_") or mat.name.startswith("mat_")):
            continue
        nt = mat.node_tree
        if not nt:
            continue

        # Detect existing image texture (e.g. BitChip emblem stickers)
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

        _build_pbr_nodes(mat, kind, base_col, rough, tex_img=tex_img)


def rig_lighting_realistic(sc):
    """Replace flat anime sun rig with studio softbox area lights + procedural studio HDRI world."""
    # Remove old anime Rig_Lighting suns
    old_col = bpy.data.collections.get("Rig_Lighting")
    if old_col is not None:
        for ob in list(old_col.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    else:
        old_col = bpy.data.collections.new("Rig_Lighting")
        sc.collection.children.link(old_col)

    # Procedural Studio Environment World (dark studio + overhead softbox reflection bands)
    world = sc.world or bpy.data.worlds.new("World_Studio_Real")
    sc.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wout.location = (450, 0)
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.location = (220, 0)
    bg.inputs["Strength"].default_value = 0.65
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    texc = wnt.nodes.new("ShaderNodeTexCoord")
    texc.location = (-550, 0)
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-360, 0)
    wnt.links.new(texc.outputs["Generated"], sep.inputs["Vector"])

    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-120, 0)
    elts = ramp.color_ramp.elements
    elts[0].position = 0.0
    elts[0].color = (0.02, 0.025, 0.035, 1.0)  # dark studio floor
    elts[1].position = 0.48
    elts[1].color = (0.08, 0.10, 0.14, 1.0)    # neutral dark horizon
    e_hor = ramp.color_ramp.elements.new(0.56)
    e_hor.color = (0.75, 0.80, 0.88, 1.0)      # horizon studio softbox strip (lights flat metal!)
    e_mid = ramp.color_ramp.elements.new(0.66)
    e_mid.color = (0.12, 0.14, 0.18, 1.0)      # dark contrast gap for crisp metal edge
    e2 = ramp.color_ramp.elements.new(0.78)
    e2.color = (0.85, 0.88, 0.94, 1.0)         # overhead softbox reflection band
    e3 = ramp.color_ramp.elements.new(0.92)
    e3.color = (1.00, 0.99, 0.96, 1.0)         # top studio ceiling strip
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

    # 3-Point Studio Softbox Rig: crisp key shadow + strong rim + gentle fill
    add_area("Studio_Key_Softbox",  (22.0, -28.0, 34.0), (0.0, 0.0, 1.5), 6800.0, 9.0,  (1.00, 0.97, 0.92))
    add_area("Studio_Rim_Strip",    (-24.0, 30.0, 18.0), (0.0, 0.0, 1.5), 4200.0, 12.0, (0.78, 0.90, 1.00))
    add_area("Studio_Fill_Bounce",  (-32.0, -18.0, 20.0), (0.0, 0.0, 1.0), 650.0,  36.0, (0.86, 0.91, 1.00))


def setup_realistic_camera_and_render(sc, samples=16, mb_steps=8):
    """Configure EEVEE Raytracing, AgX filmic view transform, motion blur, and macro DOF."""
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
    sc.view_settings.exposure = 0.45

    # Subtle physical macro Depth of Field focused on Dragoon_Root
    cam = bpy.data.objects.get("Shot_Cam")
    focus_ob = bpy.data.objects.get("Dragoon_Root")
    if cam and cam.data and focus_ob:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_object = focus_ob
        cam.data.dof.aperture_fstop = 5.6


def apply_realistic_overhaul(sc, samples=16, mb_steps=8):
    make_scene_local_and_strip_outlines()
    convert_all_materials_to_pbr()
    rig_lighting_realistic(sc)
    setup_realistic_camera_and_render(sc, samples=samples, mb_steps=mb_steps)
