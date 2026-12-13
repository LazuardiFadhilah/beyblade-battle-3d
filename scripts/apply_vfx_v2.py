"""Apply Gate 5 VFX + Spin Motion-Blur Disc to v2 shots (40_shots/v2/shot01..shot08.blend)
and render 50_render/v2_preview_sheet.png (8 key frames, 4x2 grid).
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

SHOTS_V2 = [
    ("shot01", "shot01_launch.blend"),
    ("shot02", "shot02_chase.blend"),
    ("shot03", "shot03_closeup.blend"),
    ("shot04", "shot04_clash1.blend"),
    ("shot05", "shot05_exchange.blend"),
    ("shot06", "shot06_climax.blend"),
    ("shot07", "shot07_spinout.blend"),
    ("shot08", "shot08_finish.blend"),
]


def setup_compositor_v2(sc, impact_frames):
    """Blender 5.3 Compositor: subtle Fog Glow + 1-frame high-contrast B&W sakuga impact."""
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
    glare.inputs["Threshold"].default_value = 1.15
    glare.inputs["Strength"].default_value = 0.55
    glare.inputs["Size"].default_value = 0.65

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
    ng.links.new(glare.outputs["Image"], mix.inputs[6])
    ng.links.new(ramp.outputs["Color"], mix.inputs[7])
    ng.links.new(mix.outputs[2], out.inputs[0])

    sc.compositing_node_group = ng
    sc.render.use_compositing = True

    impact_set = set(impact_frames)
    for f in range(sc.frame_start, sc.frame_end + 1):
        mix.inputs["Factor"].default_value = 0.88 if f in impact_set else 0.0
        mix.inputs["Factor"].keyframe_insert("default_value", frame=f)


def link_vfx(sc, col_name, inst_name, parent_ob=None):
    with bpy.data.libraries.load(VFX_BLEND, link=True) as (df, dt):
        dt.collections = [col_name]
    ob = bpy.data.objects.new(inst_name, None)
    ob.instance_type = "COLLECTION"
    ob.instance_collection = dt.collections[0]
    if parent_ob is not None:
        ob.parent = parent_ob
    sc.collection.objects.link(ob)
    return ob


def set_vis_scale(ob, f, visible, scale_xyz=(1.0, 1.0, 1.0), rot_z=None, loc=None):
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


def apply_vfx_shot_v2(shot_id, filename):
    fpath = os.path.join(ROOT, "40_shots", "v2", filename)
    bpy.ops.wm.open_mainfile(filepath=fpath)
    sc = bpy.context.scene

    for ob in list(bpy.data.objects):
        if ob.name.startswith("VFX_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)

    # Clash windows: (f_hit, duration, spark_max, shock_max)
    clash_windows = {
        "shot01": [(18, 12, 1.05, 3.2)],
        "shot02": [],
        "shot03": [],
        "shot04": [(24, 24, 1.65, 5.2)],
        "shot05": [(22, 14, 1.45, 4.2), (50, 14, 1.55, 4.6)],
        "shot06": [(26, 18, 1.25, 3.6), (45, 34, 2.25, 7.6)],
        "shot07": [],
        "shot08": [],
    }[shot_id]
    impact_frames = {
        "shot01": [],
        "shot02": [],
        "shot03": [],
        "shot04": [24],
        "shot05": [22, 50],
        "shot06": [45],
        "shot07": [],
        "shot08": [],
    }[shot_id]

    setup_compositor_v2(sc, impact_frames)

    drag_root = bpy.data.objects["Dragoon_Root"]
    dran_root = bpy.data.objects["Dranzer_Root"]
    cam = bpy.data.objects["Shot_Cam"]

    tr_drag = link_vfx(sc, "Asset_VFX_SpinTrail_Dragoon", "VFX_Trail_Dragoon", drag_root)
    tr_dran = link_vfx(sc, "Asset_VFX_SpinTrail_Dranzer", "VFX_Trail_Dranzer", dran_root)
    spark = link_vfx(sc, "Asset_VFX_SparkBurst", "VFX_Spark_Clash")
    shock = link_vfx(sc, "Asset_VFX_Shockwave", "VFX_Shockwave_Clash")
    speed = link_vfx(sc, "Asset_VFX_SpeedLines", "VFX_SpeedLines", cam)
    flare = link_vfx(sc, "Asset_VFX_ImpactFlash", "VFX_ImpactFlash")

    speed.location = (0.0, 0.0, -18.0)

    ang_d = ang_r = ang_s = 0.0
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()

        ang_d += 0.65
        ang_r -= 0.65
        ang_s += 0.28

        # Spin trails
        vis_d = vis_r = True
        sc_d = sc_r = 1.05
        if shot_id == "shot01" and f < 18:
            vis_d = vis_r = False
        elif shot_id in ("shot05", "shot06"):
            sc_d = sc_r = 1.18
        elif shot_id == "shot07":
            if f >= 34:
                vis_r = False
            else:
                sc_r = max(0.05, 1.05 * (1.0 - f / 34.0))
        elif shot_id == "shot08":
            vis_r = False

        set_vis_scale(tr_drag, f, vis_d, (sc_d, sc_d, sc_d * 0.90), rot_z=ang_d)
        set_vis_scale(tr_dran, f, vis_r, (sc_r, sc_r, sc_r * 0.90), rot_z=ang_r)

        # Clash sparks, shockwaves & 3D star-flare
        active = None
        for fc, dur, sp_max, sw_max in clash_windows:
            if fc <= f < fc + dur:
                active = (fc, dur, sp_max, sw_max)
                break

        if active is not None:
            fc, dur, sp_max, sw_max = active
            u = (f - fc) / max(1.0, dur - 1.0)
            p_mid = 0.5 * (drag_root.matrix_world.translation + dran_root.matrix_world.translation) + Vector((0.0, 0.0, 1.15))

            sp_curve = math.sin(min(1.0, u * 1.6) * math.pi * 0.5) * (1.0 - max(0.0, (u - 0.60) / 0.40))
            sp_s = max(0.20, sp_max * sp_curve)
            set_vis_scale(spark, f, True, (sp_s, sp_s, sp_s), rot_z=f * 0.42, loc=p_mid)

            sw_s = 0.7 + sw_max * (1.0 - (1.0 - u) ** 2.3)
            sw_z = max(0.30, 1.2 * (1.0 - u * 0.65))
            set_vis_scale(shock, f, True, (sw_s, sw_s, sw_z), rot_z=f * 0.14, loc=p_mid)

            flare_on = (f - fc) <= 1 and shot_id in ("shot04", "shot05", "shot06")
            set_vis_scale(flare, f, flare_on, (1.45, 1.45, 1.45), rot_z=f * 0.3, loc=p_mid)
        else:
            set_vis_scale(spark, f, False)
            set_vis_scale(shock, f, False)
            set_vis_scale(flare, f, False)

        # Speed lines during high-speed dashes & clashes
        speed_on = False
        if shot_id == "shot03" and f >= 20:
            speed_on = True
        elif shot_id == "shot04" and 12 <= f <= 42:
            speed_on = True
        elif shot_id == "shot05" and any(abs(f - fc) <= 10 for fc, _, _, _ in clash_windows):
            speed_on = True
        elif shot_id == "shot06" and 12 <= f <= 66:
            speed_on = True
        set_vis_scale(speed, f, speed_on, (1.0, 1.0, 1.0), rot_z=ang_s)

    bpy.ops.wm.save_as_mainfile(filepath=fpath)
    return fpath


def render_v2_preview_sheet():
    specs = [
        ("shot01_launch.blend", 20),
        ("shot02_chase.blend", 38),
        ("shot03_closeup.blend", 35),
        ("shot04_clash1.blend", 26),
        ("shot05_exchange.blend", 51),
        ("shot06_climax.blend", 49),
        ("shot07_spinout.blend", 42),
        ("shot08_finish.blend", 30),
    ]
    out_dir = os.path.join(ROOT, "50_render", "v2_preview_frames")
    os.makedirs(out_dir, exist_ok=True)
    for idx, (fn, fnum) in enumerate(specs):
        fpath = os.path.join(ROOT, "40_shots", "v2", fn)
        bpy.ops.wm.open_mainfile(filepath=fpath)
        sc = bpy.context.scene
        sc.render.resolution_x = 540
        sc.render.resolution_y = 960
        sc.render.resolution_percentage = 100
        sc.eevee.taa_render_samples = 16
        sc.frame_set(fnum)
        sc.render.filepath = os.path.join(out_dir, f"v2p_{idx:02d}.png")
        bpy.ops.render.render(write_still=True)

    sheet = os.path.join(ROOT, "50_render", "v2_preview_sheet.png")
    subprocess.run([
        "ffmpeg", "-y", "-i", os.path.join(out_dir, "v2p_%02d.png"),
        "-filter_complex", "tile=4x2", "-update", "1", "-frames:v", "1", sheet
    ], check=True)
    return sheet


def main():
    for sid, fn in SHOTS_V2:
        apply_vfx_shot_v2(sid, fn)
    sheet = render_v2_preview_sheet()
    print("@@JSON@@ " + json.dumps({"ok": True, "sheet": sheet}))


if __name__ == "__main__":
    main()
