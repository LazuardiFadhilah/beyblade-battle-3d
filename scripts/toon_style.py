"""Shared Toon Shader, Global Outline, Scale & Lighting Rig for Beyblade Battle 3D.

Scale convention (PRD): 1 Blender unit = 1 cm (length_unit='CENTIMETERS', scale_length=0.01).
Engine: BLENDER_EEVEE (Blender 5.3+), view_transform='Standard' so anime colors stay vibrant.
Outline thickness comes from ONE global setting: GLOBAL_OUTLINE_CM.
"""
import math
import os
import bpy

# ==============================================================================
# ONE GLOBAL SETTING FOR OUTLINE & SCALE
# ==============================================================================
GLOBAL_OUTLINE_CM = 0.024  # 0.24 mm in 1-unit=1-cm space (blades)
GLOBAL_OUTLINE_COLOR = (0.047, 0.039, 0.078)  # #0C0A14 anime ink (sRGB)

NG_TOON_BASE = "NG_ToonBase"
NG_TOON_METAL = "NG_ToonMetal"
MAT_OUTLINE = "mat_outline_global"
MOD_OUTLINE = "mod_outline_global"


def srgb_to_linear(rgb):
    """Convert 0..1 sRGB tuple to Blender linear RGBA."""
    out = []
    for c in rgb[:3]:
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def hex_to_linear(hex_str):
    h = hex_str.lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return srgb_to_linear(rgb)


# Official G1 Opsi B (1:1 Anime) Palette: (base_hex, shadow_tint_hex, rim, spec)
PALETTE = {
    # Dragoon S (Anime Version — White plastic, Red/Black/Green decals, Cool Silver WD)
    "mat_toon_dragoon_white":  ("#F2F5FA", "#7D90BE", 0.25, 0.14),
    "mat_toon_dragoon_grey":   ("#D8DEE8", "#6B7B9E", 0.20, 0.12),
    "mat_toon_dragoon_red":    ("#E62028", "#6B2442", 0.25, 0.18),
    "mat_toon_dragoon_green":  ("#10B858", "#205B58", 0.25, 0.12),
    "mat_toon_dragoon_rubber": ("#232838", "#353E5C", 0.15, 0.04),
    "mat_toon_silver_cool":    ("#BAC6D4", "#5C6D8A", 0.35, 0.58),
    # Dranzer S (Anime Version — Royal Blue plastic, Red/Yellow decals, Zinc WD)
    "mat_toon_dranzer_blue":   ("#1543B4", "#374285", 0.30, 0.16),
    "mat_toon_dranzer_red":    ("#E53935", "#6B2442", 0.25, 0.18),
    "mat_toon_dranzer_yellow": ("#FFEB3B", "#8F6A30", 0.25, 0.15),
    "mat_toon_dranzer_green":  ("#00C853", "#205B58", 0.25, 0.12),
    "mat_toon_silver_warm":    ("#A4AEB8", "#565E73", 0.35, 0.58),
    # Shared & Arena
    "mat_toon_dark_ink":       ("#141624", "#2B2D47", 0.10, 0.00),
    "mat_toon_arena_dish":     ("#1E2436", "#424E73", 0.08, 0.00),
    "mat_toon_arena_rim":      ("#D4DCEB", "#6A78A3", 0.15, 0.05),
    "mat_toon_arena_mark":     ("#4CE0FF", "#3A6FA8", 0.20, 0.00),
    "mat_toon_arena_blue":     ("#1E6BFF", "#4F5D9E", 0.20, 0.05),
    "mat_toon_arena_red":      ("#E62028", "#6B2A4A", 0.20, 0.05),
}


def setup_scene_defaults(scene=None, samples=16, res_x=1080, res_y=1920, fps=30):
    """Apply PRD scale, Eevee engine, Standard view transform, and render specs."""
    sc = scene or bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.01  # 1 Blender unit = 1 cm
    sc.unit_settings.length_unit = "CENTIMETERS"

    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = samples
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    if hasattr(sc.render.image_settings, "media_type"):
        sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"

    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    return sc


def ensure_toon_node_group(force_rebuild=False):
    """Build shared NG_ToonBase using Shader to RGB + 3-tone ColorRamp + Rim + Specular."""
    ng = bpy.data.node_groups.get(NG_TOON_BASE)
    if ng is not None and not force_rebuild and len(ng.nodes) > 0:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(NG_TOON_BASE, "ShaderNodeTree")
    ng.nodes.clear()
    ng.interface.clear()

    inputs = (
        ("Base Color", "Color", (0.8, 0.8, 0.8, 1.0)),
        ("Shadow Tint", "Color", (0.35, 0.35, 0.55, 1.0)),
        ("Rim Strength", "Float", 0.3),
        ("Spec Strength", "Float", 0.15),
    )
    for name, kind, default in inputs:
        sock = ng.interface.new_socket(name, in_out="INPUT", socket_type=f"NodeSocket{kind}")
        sock.default_value = default
    ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")

    def n(ntype, loc=(0, 0)):
        node = ng.nodes.new(ntype)
        node.location = loc
        return node

    gi = n("NodeGroupInput", (-900, 0))
    go = n("NodeGroupOutput", (650, 0))

    # 1. Diffuse -> Shader to RGB (reacts to scene lights & colored flashes in Eevee)
    diff = n("ShaderNodeBsdfDiffuse", (-700, 150))
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = n("ShaderNodeShaderToRGB", (-500, 150))
    ng.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])

    bw = n("ShaderNodeRGBToBW", (-320, 150))
    ng.links.new(s2r.outputs["Color"], bw.inputs["Color"])

    # Soft anime airbrush Z/surface gradient + AO crevice darkening for rich painted depth
    texc = n("ShaderNodeTexCoord", (-700, 380))
    sep = n("ShaderNodeSeparateXYZ", (-520, 380))
    ng.links.new(texc.outputs["Generated"], sep.inputs["Vector"])
    z_grad = n("ShaderNodeMapRange", (-340, 380))
    z_grad.clamp = True
    z_grad.inputs[1].default_value = 0.0
    z_grad.inputs[2].default_value = 1.0
    z_grad.inputs[3].default_value = 0.86
    z_grad.inputs[4].default_value = 1.04
    ng.links.new(sep.outputs["Z"], z_grad.inputs[0])

    ao = n("ShaderNodeAmbientOcclusion", (-520, 560))
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.35
    ao_ramp = n("ShaderNodeMapRange", (-340, 560))
    ao_ramp.clamp = True
    ao_ramp.inputs[1].default_value = 0.35
    ao_ramp.inputs[2].default_value = 0.95
    ao_ramp.inputs[3].default_value = 0.45
    ao_ramp.inputs[4].default_value = 1.0
    ng.links.new(ao.outputs["AO"], ao_ramp.inputs[0])

    # Modulate lighting luminance slightly by AO so crevices fall naturally into shadow band
    bw_ao = n("ShaderNodeMath", (-220, 260))
    bw_ao.operation = "MULTIPLY"
    ng.links.new(bw.outputs["Val"], bw_ao.inputs[0])
    ng.links.new(ao_ramp.outputs[0], bw_ao.inputs[1])

    # 2. Smooth-stepped 3-tone anime ColorRamp (Shadow -> Mid -> Lit with rich airbrush falloff)
    ramp = n("ShaderNodeValToRGB", (-80, 150))
    ramp.color_ramp.interpolation = "LINEAR"
    elts = ramp.color_ramp.elements
    elts[0].position = 0.10
    elts[0].color = (0.0, 0.0, 0.0, 1.0)
    mid = elts.new(0.28)
    mid.color = (0.62, 0.62, 0.62, 1.0)
    elts[-1].position = 0.52
    elts[-1].color = (1.0, 1.0, 1.0, 1.0)
    ng.links.new(bw_ao.outputs[0], ramp.inputs["Fac"])

    # Apply subtle vertical paint gradient to Base Color
    grad_col = n("ShaderNodeMix", (-260, 20))
    grad_col.data_type = "RGBA"
    grad_col.blend_type = "MULTIPLY"
    grad_col.inputs[0].default_value = 1.0
    ng.links.new(gi.outputs["Base Color"], grad_col.inputs[6])
    ng.links.new(z_grad.outputs[0], grad_col.inputs[7])

    # Shadow color = Base Color * Shadow Tint
    shad_mix = n("ShaderNodeMix", (-140, -120))
    shad_mix.data_type = "RGBA"
    shad_mix.blend_type = "MULTIPLY"
    shad_mix.inputs[0].default_value = 1.0
    ng.links.new(grad_col.outputs[2], shad_mix.inputs[6])
    ng.links.new(gi.outputs["Shadow Tint"], shad_mix.inputs[7])

    # Tone mix: Shadow -> Base Color driven by ColorRamp
    tone_mix = n("ShaderNodeMix", (120, 60))
    tone_mix.data_type = "RGBA"
    tone_mix.blend_type = "MIX"
    ng.links.new(ramp.outputs["Color"], tone_mix.inputs[0])
    ng.links.new(shad_mix.outputs[2], tone_mix.inputs[6])
    ng.links.new(grad_col.outputs[2], tone_mix.inputs[7])

    # 3. Hard anime specular highlight (Glossy -> ShaderToRGB -> sharp step)
    gloss = n("ShaderNodeBsdfGlossy", (-700, -250))
    gloss.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gloss.inputs["Roughness"].default_value = 0.22
    gs2r = n("ShaderNodeShaderToRGB", (-500, -250))
    ng.links.new(gloss.outputs["BSDF"], gs2r.inputs["Shader"])
    gbw = n("ShaderNodeRGBToBW", (-320, -250))
    ng.links.new(gs2r.outputs["Color"], gbw.inputs["Color"])
    gsmooth = n("ShaderNodeMapRange", (-140, -290))
    gsmooth.interpolation_type = "SMOOTHSTEP"
    gsmooth.clamp = True
    gsmooth.inputs[1].default_value = 0.26
    gsmooth.inputs[2].default_value = 0.32
    ng.links.new(gbw.outputs["Val"], gsmooth.inputs[0])

    spec_scale = n("ShaderNodeMath", (40, -250))
    spec_scale.operation = "MULTIPLY"
    ng.links.new(gsmooth.outputs[0], spec_scale.inputs[0])
    ng.links.new(gi.outputs["Spec Strength"], spec_scale.inputs[1])

    spec_mix = n("ShaderNodeMix", (260, -80))
    spec_mix.data_type = "RGBA"
    spec_mix.blend_type = "SCREEN"
    ng.links.new(spec_scale.outputs[0], spec_mix.inputs[0])
    ng.links.new(tone_mix.outputs[2], spec_mix.inputs[6])
    spec_mix.inputs[7].default_value = (1.0, 1.0, 1.0, 1.0)

    # 4. Rim light on grazing angles (weighted toward lit side)
    lw = n("ShaderNodeLayerWeight", (-320, -450))
    lw.inputs["Blend"].default_value = 0.45
    rim_step = n("ShaderNodeMapRange", (-140, -450))
    rim_step.interpolation_type = "SMOOTHSTEP"
    rim_step.clamp = True
    rim_step.inputs[1].default_value = 0.64
    rim_step.inputs[2].default_value = 0.68
    ng.links.new(lw.outputs["Facing"], rim_step.inputs[0])

    rim_lit = n("ShaderNodeMath", (40, -420))
    rim_lit.operation = "MULTIPLY"
    ng.links.new(rim_step.outputs[0], rim_lit.inputs[0])
    ng.links.new(ramp.outputs["Color"], rim_lit.inputs[1])

    rim_scale = n("ShaderNodeMath", (200, -420))
    rim_scale.operation = "MULTIPLY"
    ng.links.new(rim_lit.outputs[0], rim_scale.inputs[0])
    ng.links.new(gi.outputs["Rim Strength"], rim_scale.inputs[1])

    rim_mix = n("ShaderNodeMix", (390, 0))
    rim_mix.data_type = "RGBA"
    rim_mix.blend_type = "SCREEN"
    ng.links.new(rim_scale.outputs[0], rim_mix.inputs[0])
    ng.links.new(spec_mix.outputs[2], rim_mix.inputs[6])
    rim_mix.inputs[7].default_value = (0.95, 0.98, 1.0, 1.0)

    em = n("ShaderNodeEmission", (520, 0))
    ng.links.new(rim_mix.outputs[2], em.inputs["Color"])
    ng.links.new(em.outputs["Emission"], go.inputs["Shader"])
    return ng


def ensure_toon_metal_node_group(force_rebuild=False):
    """Build shared NG_ToonMetal: brushed steel grain + multi-stop chrome anime gradient + AO."""
    ng = bpy.data.node_groups.get(NG_TOON_METAL)
    if ng is not None and not force_rebuild and len(ng.nodes) > 0:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(NG_TOON_METAL, "ShaderNodeTree")
    ng.nodes.clear()
    ng.interface.clear()

    inputs = (
        ("Base Color", "Color", (0.72, 0.78, 0.85, 1.0)),
        ("Shadow Tint", "Color", (0.28, 0.34, 0.48, 1.0)),
        ("Rim Strength", "Float", 0.45),
        ("Spec Strength", "Float", 0.70),
    )
    for name, kind, default in inputs:
        sock = ng.interface.new_socket(name, in_out="INPUT", socket_type=f"NodeSocket{kind}")
        sock.default_value = default
    ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")

    def n(ntype, loc=(0, 0)):
        node = ng.nodes.new(ntype)
        node.location = loc
        return node

    gi = n("NodeGroupInput", (-1000, 0))
    go = n("NodeGroupOutput", (700, 0))

    # Brushed cast-metal micro-grain via radial lathe wave
    tc = n("ShaderNodeTexCoord", (-1000, 320))
    wave = n("ShaderNodeTexWave", (-780, 360))
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z"
    wave.inputs["Scale"].default_value = 34.0
    wave.inputs["Distortion"].default_value = 1.2
    wave.inputs["Detail"].default_value = 3.0
    ng.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    # Reflection-driven glossy + diffuse combo -> ShaderToRGB
    gloss = n("ShaderNodeBsdfGlossy", (-780, 100))
    gloss.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gloss.inputs["Roughness"].default_value = 0.24
    diff = n("ShaderNodeBsdfDiffuse", (-780, -80))
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf_mix = n("ShaderNodeMixShader", (-580, 40))
    bsdf_mix.inputs[0].default_value = 0.72  # mostly reflective metal response
    ng.links.new(diff.outputs["BSDF"], bsdf_mix.inputs[1])
    ng.links.new(gloss.outputs["BSDF"], bsdf_mix.inputs[2])

    s2r = n("ShaderNodeShaderToRGB", (-420, 40))
    ng.links.new(bsdf_mix.outputs["Shader"], s2r.inputs["Shader"])
    bw = n("ShaderNodeRGBToBW", (-260, 40))
    ng.links.new(s2r.outputs["Color"], bw.inputs["Color"])

    # Blend subtle brushed ring variation + reflection view band + AO
    refl_dot = n("ShaderNodeVectorMath", (-580, 240))
    refl_dot.operation = "DOT_PRODUCT"
    ng.links.new(tc.outputs["Reflection"], refl_dot.inputs[0])
    refl_dot.inputs[1].default_value = (0.35, -0.45, 0.82)

    refl_map = n("ShaderNodeMapRange", (-420, 240))
    refl_map.clamp = True
    refl_map.inputs[1].default_value = -0.8
    refl_map.inputs[2].default_value = 0.9
    refl_map.inputs[3].default_value = 0.0
    refl_map.inputs[4].default_value = 1.0
    ng.links.new(refl_dot.outputs["Value"], refl_map.inputs[0])

    comb1 = n("ShaderNodeMath", (-120, 120))
    comb1.operation = "MULTIPLY_ADD"
    comb1.inputs[1].default_value = 0.65
    ng.links.new(bw.outputs["Val"], comb1.inputs[0])
    # Mix with reflection angle & brushed grain
    grain_scale = n("ShaderNodeMapRange", (-560, 360))
    grain_scale.inputs[1].default_value = 0.0
    grain_scale.inputs[2].default_value = 1.0
    grain_scale.inputs[3].default_value = -0.05
    grain_scale.inputs[4].default_value = 0.05
    ng.links.new(wave.outputs["Fac"], grain_scale.inputs[0])

    refl_w = n("ShaderNodeMath", (-260, 200))
    refl_w.operation = "MULTIPLY"
    refl_w.inputs[1].default_value = 0.35
    ng.links.new(refl_map.outputs[0], refl_w.inputs[0])
    ng.links.new(refl_w.outputs[0], comb1.inputs[2])

    comb2 = n("ShaderNodeMath", (30, 120))
    comb2.operation = "ADD"
    comb2.use_clamp = True
    ng.links.new(comb1.outputs[0], comb2.inputs[0])
    ng.links.new(grain_scale.outputs[0], comb2.inputs[1])

    # 5-stop Anime Chrome / Brushed Steel Gradient ColorRamp
    # Classic dark reflection dip before sharp white specular peak, bounce-lifted shadow!
    chrome_ramp = n("ShaderNodeValToRGB", (180, 120))
    chrome_ramp.color_ramp.interpolation = "LINEAR"
    ce = chrome_ramp.color_ramp.elements
    ce[0].position = 0.12
    ce[0].color = (0.26, 0.30, 0.42, 1.0)     # bounce-lit cool gunmetal shadow (no crush)
    c1 = ce.new(0.32)
    c1.color = (0.50, 0.56, 0.67, 1.0)        # cool mid steel
    c2 = ce.new(0.52)
    c2.color = (0.84, 0.89, 0.95, 1.0)        # bright brushed silver
    c3 = ce.new(0.67)
    c3.color = (0.42, 0.48, 0.60, 1.0)        # anime chrome dark reflection band!
    ce[-1].position = 0.80
    ce[-1].color = (0.98, 0.99, 1.0, 1.0)     # razor white specular highlight
    ng.links.new(comb2.outputs[0], chrome_ramp.inputs["Fac"])

    # Multiply with Base Color tint + AO crevices
    ao = n("ShaderNodeAmbientOcclusion", (0, -140))
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.28
    ao_map = n("ShaderNodeMapRange", (180, -140))
    ao_map.clamp = True
    ao_map.inputs[1].default_value = 0.30
    ao_map.inputs[2].default_value = 0.95
    ao_map.inputs[3].default_value = 0.48
    ao_map.inputs[4].default_value = 1.0
    ng.links.new(ao.outputs["AO"], ao_map.inputs[0])

    tint_mix = n("ShaderNodeMix", (380, 60))
    tint_mix.data_type = "RGBA"
    tint_mix.blend_type = "MULTIPLY"
    tint_mix.inputs[0].default_value = 0.65
    ng.links.new(chrome_ramp.outputs["Color"], tint_mix.inputs[6])
    ng.links.new(gi.outputs["Base Color"], tint_mix.inputs[7])

    ao_mix = n("ShaderNodeMix", (480, -40))
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs[0].default_value = 1.0
    ng.links.new(tint_mix.outputs[2], ao_mix.inputs[6])
    ng.links.new(ao_map.outputs[0], ao_mix.inputs[7])

    # Grazing metallic rim light
    lw = n("ShaderNodeLayerWeight", (180, -320))
    lw.inputs["Blend"].default_value = 0.55
    rim_step = n("ShaderNodeMapRange", (340, -320))
    rim_step.clamp = True
    rim_step.inputs[1].default_value = 0.62
    rim_step.inputs[2].default_value = 0.70
    ng.links.new(lw.outputs["Facing"], rim_step.inputs[0])
    rim_sc = n("ShaderNodeMath", (480, -300))
    rim_sc.operation = "MULTIPLY"
    ng.links.new(rim_step.outputs[0], rim_sc.inputs[0])
    ng.links.new(gi.outputs["Rim Strength"], rim_sc.inputs[1])

    rim_mix = n("ShaderNodeMix", (560, 0))
    rim_mix.data_type = "RGBA"
    rim_mix.blend_type = "SCREEN"
    ng.links.new(rim_sc.outputs[0], rim_mix.inputs[0])
    ng.links.new(ao_mix.outputs[2], rim_mix.inputs[6])
    rim_mix.inputs[7].default_value = (0.95, 0.98, 1.0, 1.0)

    em = n("ShaderNodeEmission", (630, 0))
    ng.links.new(rim_mix.outputs[2], em.inputs["Color"])
    ng.links.new(em.outputs["Emission"], go.inputs["Shader"])
    return ng


def get_or_create_toon_material(mat_name, base_hex=None, shadow_hex=None, rim=0.25, spec=0.15):
    """Create or update a mat_toon_* material (auto-selects NG_ToonMetal for metallic parts)."""
    is_metal = ("silver" in mat_name) or ("metal" in mat_name)
    ng = ensure_toon_metal_node_group() if is_metal else ensure_toon_node_group()
    if mat_name in PALETTE and base_hex is None:
        base_hex, shadow_hex, rim, spec = PALETTE[mat_name]
    base_hex = base_hex or "#CCCCCC"
    shadow_hex = shadow_hex or "#556688"

    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.name = "mat_toon_base"
    grp.node_tree = ng
    grp.location = (0, 0)

    grp.inputs["Base Color"].default_value = hex_to_linear(base_hex)
    grp.inputs["Shadow Tint"].default_value = hex_to_linear(shadow_hex)
    grp.inputs["Rim Strength"].default_value = rim
    grp.inputs["Spec Strength"].default_value = spec

    nt.links.new(grp.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = hex_to_linear(base_hex)
    return mat


def get_or_create_textured_toon_material(mat_name, image_path, shadow_hex="#6878A8", rim=0.18, spec=0.12):
    """Create a mat_toon_* material driven by a crisp anime sticker/emblem Image Texture."""
    ng = ensure_toon_node_group()
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (320, 0)
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.name = "mat_toon_base"
    grp.node_tree = ng
    grp.location = (60, 0)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 80)
    tex.extension = "EXTEND"
    abs_p = os.path.abspath(image_path)
    img = bpy.data.images.load(abs_p, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img

    nt.links.new(tex.outputs["Color"], grp.inputs["Base Color"])
    grp.inputs["Shadow Tint"].default_value = hex_to_linear(shadow_hex)
    grp.inputs["Rim Strength"].default_value = rim
    grp.inputs["Spec Strength"].default_value = spec
    nt.links.new(grp.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.85, 0.85, 0.85, 1.0)
    return mat


def get_or_create_outline_material():
    """Global inverted-hull outline material (opaque backface-culled, crisp zero-dither ink)."""
    mat = bpy.data.materials.get(MAT_OUTLINE) or bpy.data.materials.new(MAT_OUTLINE)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = srgb_to_linear(GLOBAL_OUTLINE_COLOR)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    mat.use_backface_culling = True
    if hasattr(mat, "use_backface_culling_shadow"):
        mat.use_backface_culling_shadow = True
    if hasattr(mat, "use_transparent_shadow"):
        mat.use_transparent_shadow = True
    mat.diffuse_color = srgb_to_linear(GLOBAL_OUTLINE_COLOR)
    return mat


def apply_global_outline(ob, multiplier=1.0):
    """Attach inverted-hull outline modifier using ONE global thickness setting."""
    omat = get_or_create_outline_material()
    if ob.data.materials.find(MAT_OUTLINE) < 0:
        ob.data.materials.append(omat)
    slot_idx = ob.data.materials.find(MAT_OUTLINE)

    md = ob.modifiers.get(MOD_OUTLINE) or ob.modifiers.new(MOD_OUTLINE, "SOLIDIFY")
    md.thickness = GLOBAL_OUTLINE_CM * multiplier
    md.offset = 1.0
    md.use_flip_normals = True
    md.use_rim = False
    md.use_quality_normals = True
    md.material_offset = slot_idx
    return md


def rig_lighting_standard(scene=None):
    """Create consistent anime look-dev lighting rig for G1/G2/G3 asset checks."""
    from mathutils import Vector
    sc = scene or bpy.context.scene
    col = bpy.data.collections.get("Rig_Lighting")
    if col is None:
        col = bpy.data.collections.new("Rig_Lighting")
        sc.collection.children.link(col)

    # World ambient slate so unlit undersides stay tinted, not pure black
    world = sc.world or bpy.data.worlds.new("World_Beyblade")
    sc.world = world
    if world.node_tree:
        bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs["Color"].default_value = hex_to_linear("#1A2240")
            bg.inputs["Strength"].default_value = 0.85

    def ensure_sun(name, light_from, energy, color_hex):
        ob = bpy.data.objects.get(name)
        if ob is None:
            ldata = bpy.data.lights.new(name, "SUN")
            ob = bpy.data.objects.new(name, ldata)
            col.objects.link(ob)
        direction = (-Vector(light_from)).normalized()
        ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        ob.data.energy = energy
        ob.data.color = hex_to_linear(color_hex)[:3]
        ob.data.angle = math.radians(1.5)  # crisp anime shadow edge
        return ob

    key = ensure_sun("Rig_Key_Sun", (0.55, -0.75, 0.90), 3.4, "#FFF8EB")
    rim = ensure_sun("Rig_Rim_Sun", (-0.65, 0.90, 0.45), 2.0, "#CBE7FF")
    fill = ensure_sun("Rig_Fill_Sun", (-0.80, -0.45, 0.40), 0.75, "#92B4FF")
    return key, rim, fill
