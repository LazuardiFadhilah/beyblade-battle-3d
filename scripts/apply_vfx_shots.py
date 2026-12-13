"""Gate 5: Link 30_vfx/vfx_pack.blend into 40_shots/shot01..shot06.blend,
animate full-hype Bakuten Shoot VFX (3D Vortex Spin Trails, 52-Spark + Lightning Bursts,
Energy Dome + Multi-Ring Shockwaves, 64-Line Speed Lines, 3D Star-Flare + 1-Frame B&W Impact),
and render 30_vfx/g5_vfx_contact_sheet.png.
"""
import json
import math
import os
import subprocess
import sys
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

VFX_BLEND = os.path.join(ROOT, "30_vfx", "vfx_pack.blend")

SHOT_FILES = [
    ("shot01", "shot01_intro.blend"),
    ("shot02", "shot02_circling.blend"),
    ("shot03", "shot03_first_clash.blend"),
    ("shot04", "shot04_escalation.blend"),
    ("shot05", "shot05_climax_impact.blend"),
    ("shot06", "shot06_finish.blend"),
]


def setup_compositor_glow_and_impact(sc, impact_frames):
    """Setup Blender 5.3 Compositor with Fog Glow + 1-frame high-contrast B&W sakuga impact."""
    ng = bpy.data.node_groups.get("VFX_Anime_Comp") or bpy.data.node_groups.new("VFX_Anime_Comp", "CompositorNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-500, 0)

    glare = ng.nodes.new("CompositorNodeGlare")
    glare.location = (-220, 120)
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "Medium"
    glare.inputs["Threshold"].default_value = 1.05
    glare.inputs["Strength"].default_value = 0.68
    glare.inputs["Size"].default_value = 0.72

    bw = ng.nodes.new("CompositorNodeRGBToBW")
    bw.location = (-220, -140)
    ramp = ng.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-20, -140)
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = (0.02, 0.02, 0.04, 1.0)
    ramp.color_ramp.elements[1].position = 0.44
    ramp.color_ramp.elements[1].color = (1.0, 0.98, 0.92, 1.0)

    mix = ng.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (220, 40)
    mix.inputs["Factor"].default_value = 0.0

    out = ng.nodes.new("NodeGroupOutput")
    out.location = (440, 40)

    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], bw.inputs["Image"])
    ng.links.new(bw.outputs["Val"], ramp.inputs["Fac"])
    ng.links.new(glare.outputs["Image"], mix.inputs[6])  # A (RGBA)
    ng.links.new(ramp.outputs["Color"], mix.inputs[7])   # B (RGBA)
    ng.links.new(mix.outputs[2], out.inputs[0])          # Result (RGBA)

    sc.compositing_node_group = ng
    sc.render.use_compositing = True

    # Keyframe 1-frame B&W impact on exact hit frames
    f_start, f_end = sc.frame_start, sc.frame_end
    impact_set = set(impact_frames)
    for f in range(f_start, f_end + 1):
        mix.inputs["Factor"].default_value = 0.92 if f in impact_set else 0.0
        mix.inputs["Factor"].keyframe_insert("default_value", frame=f)


def link_vfx_instance(sc, col_name, inst_name, parent_ob=None):
    with bpy.data.libraries.load(VFX_BLEND, link=True) as (df, dt):
        if col_name not in df.collections:
            raise RuntimeError(f"Missing {col_name} in {VFX_BLEND}")
        dt.collections = [col_name]
    col = dt.collections[0]
    ob = bpy.data.objects.new(inst_name, None)
    ob.instance_type = "COLLECTION"
    ob.instance_collection = col
    if parent_ob is not None:
        ob.parent = parent_ob
    sc.collection.objects.link(ob)
    return ob


def set_vis_and_scale(ob, f, visible, scale_xyz=(1.0, 1.0, 1.0), rot_z=None, loc=None):
    ob.hide_render = not visible
    ob.hide_viewport = not visible
    ob.keyframe_insert("hide_render", frame=f)
    ob.keyframe_insert("hide_viewport", frame=f)
    ob.scale = scale_xyz if visible else (0.0001, 0.0001, 0.0001)
    ob.keyframe_insert("scale", frame=f)
    if rot_z is not None:
        ob.rotation_euler = (0.0, 0.0, rot_z)
        ob.keyframe_insert("rotation_euler", frame=f)
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=f)


def apply_vfx_to_shot(shot_id, filename):
    fpath = os.path.join(ROOT, "40_shots", filename)
    bpy.ops.wm.open_mainfile(filepath=fpath)
    sc = bpy.context.scene

    for ob in list(bpy.data.objects):
        if ob.name.startswith("VFX_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)

    clash_windows = {
        "shot01": [],
        "shot02": [],
        "shot03": [(65, 30, 1.65, 5.2)],
        "shot04": [(55, 16, 1.35, 4.2), (115, 16, 1.45, 4.6), (165, 16, 1.55, 5.0)],
        "shot05": [(85, 56, 2.25, 7.6)],
        "shot06": [],
    }[shot_id]
    impact_frames = [fc for fc, _, _, _ in clash_windows]

    setup_compositor_glow_and_impact(sc, impact_frames)

    drag_root = bpy.data.objects["Dragoon_Root"]
    dran_root = bpy.data.objects["Dranzer_Root"]
    cam = bpy.data.objects["Shot_Cam"]

    tr_drag = link_vfx_instance(sc, "Asset_VFX_SpinTrail_Dragoon", "VFX_Trail_Dragoon", drag_root)
    tr_dran = link_vfx_instance(sc, "Asset_VFX_SpinTrail_Dranzer", "VFX_Trail_Dranzer", dran_root)
    spark = link_vfx_instance(sc, "Asset_VFX_SparkBurst", "VFX_Spark_Clash")
    shock = link_vfx_instance(sc, "Asset_VFX_Shockwave", "VFX_Shockwave_Clash")
    speed = link_vfx_instance(sc, "Asset_VFX_SpeedLines", "VFX_SpeedLines", cam)
    flare = link_vfx_instance(sc, "Asset_VFX_ImpactFlash", "VFX_ImpactFlash")

    speed.location = (0.0, 0.0, -18.0)

    f_start, f_end = sc.frame_start, sc.frame_end
    ang_d = 0.0
    ang_r = 0.0
    ang_s = 0.0

    for f in range(f_start, f_end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()

        mult = 1.0
        if shot_id == "shot03" and 65 <= f <= 95:
            mult = 0.25
        elif shot_id == "shot05" and 85 <= f <= 145:
            mult = 0.18

        ang_d += 0.65 * mult
        ang_r -= 0.65 * mult
        ang_s += 0.25 * mult

        # 1. Full-Hype 3D Vortex Spin Trails
        vis_d = True
        vis_r = True
        sc_d = 1.12
        sc_r = 1.12
        if shot_id == "shot01" and f < 24:
            vis_d = vis_r = False
        elif shot_id in ("shot04", "shot05"):
            sc_d = sc_r = 1.24
        elif shot_id == "shot06":
            if f >= 135:
                vis_r = False
            elif f >= 100:
                u = (f - 100) / 35.0
                sc_r = max(0.05, 1.12 * (1.0 - u))

        set_vis_and_scale(tr_drag, f, vis_d, (sc_d, sc_d, sc_d * 0.95), rot_z=ang_d)
        set_vis_and_scale(tr_dran, f, vis_r, (sc_r, sc_r, sc_r * 0.95), rot_z=ang_r)

        # 2. Clash Sparks, Multi-Layer Shockwave & 3D Star-Flare
        active_clash = None
        for fc, dur, sp_max, sw_max in clash_windows:
            if fc <= f < fc + dur:
                active_clash = (fc, dur, sp_max, sw_max)
                break

        if active_clash is not None:
            fc, dur, sp_max, sw_max = active_clash
            u = (f - fc) / max(1.0, dur - 1.0)
            p_mid = 0.5 * (drag_root.matrix_world.translation + dran_root.matrix_world.translation) + Vector((0.0, 0.0, 1.15))

            sp_curve = math.sin(min(1.0, u * 1.6) * math.pi * 0.5) * (1.0 - max(0.0, (u - 0.60) / 0.40))
            sp_s = max(0.25, sp_max * sp_curve)
            set_vis_and_scale(spark, f, True, (sp_s, sp_s, sp_s), rot_z=f * 0.42, loc=p_mid)

            sw_s = 0.8 + sw_max * (1.0 - (1.0 - u) ** 2.3)
            sw_z = max(0.35, 1.3 * (1.0 - u * 0.65))
            set_vis_and_scale(shock, f, True, (sw_s, sw_s, sw_z), rot_z=f * 0.14, loc=p_mid)

            # 3D Star-Flare at clash midpoint for first 2 frames
            flare_on = (f - fc) <= 1
            fl_s = 1.65 if f == fc else 1.15
            set_vis_and_scale(flare, f, flare_on, (fl_s, fl_s, fl_s), rot_z=f * 0.3, loc=p_mid)
        else:
            set_vis_and_scale(spark, f, False)
            set_vis_and_scale(shock, f, False)
            set_vis_and_scale(flare, f, False)

        # 3. Dense 64-line Speed Lines
        speed_on = False
        if shot_id == "shot03" and 42 <= f <= 98:
            speed_on = True
        elif shot_id == "shot04" and any(abs(f - fc) <= 14 for fc, _, _, _ in clash_windows):
            speed_on = True
        elif shot_id == "shot05" and 30 <= f <= 150:
            speed_on = True
        set_vis_and_scale(speed, f, speed_on, (1.0, 1.0, 1.0), rot_z=ang_s)

    bpy.ops.wm.save_as_mainfile(filepath=fpath)
    return fpath


def render_vfx_contact_sheet():
    """Render 8 key VFX frames (4x2 grid) to 30_vfx/g5_vfx_contact_sheet.png."""
    samples_spec = [
        ("shot01_intro.blend", 45, "S1 f45"),
        ("shot02_circling.blend", 90, "S2 f90"),
        ("shot03_first_clash.blend", 65, "S3 f65 (Impact BW)"),
        ("shot03_first_clash.blend", 72, "S3 f72 (Spark+Dome)"),
        ("shot04_escalation.blend", 57, "S4 f57 (Clash #1)"),
        ("shot05_climax_impact.blend", 85, "S5 f85 (Impact BW)"),
        ("shot05_climax_impact.blend", 95, "S5 f95 (Full Hype)"),
        ("shot06_finish.blend", 135, "S6 f135 (Spin-Out)"),
    ]
    out_dir = os.path.join(ROOT, "30_vfx", "preview_frames")
    os.makedirs(out_dir, exist_ok=True)

    for idx, (fname, frame_num, _label) in enumerate(samples_spec):
        fpath = os.path.join(ROOT, "40_shots", fname)
        bpy.ops.wm.open_mainfile(filepath=fpath)
        sc = bpy.context.scene
        sc.render.resolution_x = 540
        sc.render.resolution_y = 960
        sc.render.resolution_percentage = 100
        sc.eevee.taa_render_samples = 16
        sc.frame_set(frame_num)
        out_png = os.path.join(out_dir, f"vfx_{idx:02d}.png")
        sc.render.filepath = out_png
        bpy.ops.render.render(write_still=True)

    sheet_path = os.path.join(ROOT, "30_vfx", "g5_vfx_contact_sheet.png")
    subprocess.run([
        "ffmpeg", "-y", "-i", os.path.join(out_dir, "vfx_%02d.png"),
        "-filter_complex", "tile=4x2", "-update", "1", "-frames:v", "1", sheet_path
    ], check=True)
    return sheet_path


def main():
    updated = []
    for sid, fname in SHOT_FILES:
        updated.append(apply_vfx_to_shot(sid, fname))
    sheet = render_vfx_contact_sheet()
    print("@@JSON@@ " + json.dumps({"ok": True, "shots_updated": len(updated), "contact_sheet": sheet}))


if __name__ == "__main__":
    main()
