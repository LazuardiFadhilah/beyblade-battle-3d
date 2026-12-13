"""Gate 5: Link 30_vfx/vfx_pack.blend into 40_shots/shot01..shot06.blend,
animate per-shot VFX (Spin Trails, Spark Bursts, Shockwaves, Speed Lines, Impact Flash),
setup Blender 5.3 Compositor Fog Glow, and render 30_vfx/g5_vfx_contact_sheet.png.
"""
import json
import math
import os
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


def setup_compositor_glow(sc):
    """Setup Blender 5.3 CompositorNodeTree with Fog Glow for anime VFX bloom."""
    ng = bpy.data.node_groups.get("VFX_Anime_Comp") or bpy.data.node_groups.new("VFX_Anime_Comp", "CompositorNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-300, 0)
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "Medium"
    glare.inputs["Threshold"].default_value = 1.15
    glare.inputs["Strength"].default_value = 0.55
    glare.inputs["Size"].default_value = 0.65

    out = ng.nodes.new("NodeGroupOutput")
    out.location = (300, 0)

    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], out.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True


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

    # Clean up any previous VFX objects if re-running
    for ob in list(bpy.data.objects):
        if ob.name.startswith("VFX_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)

    setup_compositor_glow(sc)

    drag_root = bpy.data.objects["Dragoon_Root"]
    dran_root = bpy.data.objects["Dranzer_Root"]
    cam = bpy.data.objects["Shot_Cam"]

    tr_drag = link_vfx_instance(sc, "Asset_VFX_SpinTrail_Dragoon", "VFX_Trail_Dragoon", drag_root)
    tr_dran = link_vfx_instance(sc, "Asset_VFX_SpinTrail_Dranzer", "VFX_Trail_Dranzer", dran_root)
    spark = link_vfx_instance(sc, "Asset_VFX_SparkBurst", "VFX_Spark_Clash")
    shock = link_vfx_instance(sc, "Asset_VFX_Shockwave", "VFX_Shockwave_Clash")
    speed = link_vfx_instance(sc, "Asset_VFX_SpeedLines", "VFX_SpeedLines", cam)
    flash = link_vfx_instance(sc, "Asset_VFX_ImpactFlash", "VFX_ImpactFlash", cam)

    speed.location = (0.0, 0.0, -18.0)
    flash.location = (0.0, 0.0, -16.0)

    f_start, f_end = sc.frame_start, sc.frame_end

    # Define clash windows: (f_hit, dur, spark_max_scale, shock_max_scale)
    clash_windows = {
        "shot01": [],
        "shot02": [],
        "shot03": [(65, 28, 1.95, 6.2)],
        "shot04": [(55, 14, 1.55, 4.8), (115, 14, 1.65, 5.2), (165, 14, 1.75, 5.6)],
        "shot05": [(85, 52, 2.75, 9.2)],
        "shot06": [],
    }[shot_id]

    ang_d = 0.0
    ang_r = 0.0
    ang_s = 0.0

    for f in range(f_start, f_end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()

        # Spin speed multiplier for slow-mo shots
        mult = 1.0
        if shot_id == "shot03" and 65 <= f <= 95:
            mult = 0.25
        elif shot_id == "shot05" and 85 <= f <= 145:
            mult = 0.18

        ang_d += 0.55 * mult
        ang_r -= 0.55 * mult
        ang_s += 0.22 * mult

        # 1. Spin Trails
        vis_d = True
        vis_r = True
        sc_d = 1.05
        sc_r = 1.05
        if shot_id == "shot01" and f < 24:
            vis_d = vis_r = False
        elif shot_id == "shot06":
            if f >= 135:
                vis_r = False
            elif f >= 100:
                u = (f - 100) / 35.0
                sc_r = max(0.05, 1.05 * (1.0 - u))

        set_vis_and_scale(tr_drag, f, vis_d, (sc_d, sc_d, 1.0), rot_z=ang_d)
        set_vis_and_scale(tr_dran, f, vis_r, (sc_r, sc_r, 1.0), rot_z=ang_r)

        # 2. Clash Sparks, Shockwave & Impact Flash
        active_clash = None
        for fc, dur, sp_max, sw_max in clash_windows:
            if fc <= f < fc + dur:
                active_clash = (fc, dur, sp_max, sw_max)
                break

        if active_clash is not None:
            fc, dur, sp_max, sw_max = active_clash
            u = (f - fc) / max(1.0, dur - 1.0)
            p_mid = 0.5 * (drag_root.matrix_world.translation + dran_root.matrix_world.translation) + Vector((0.0, 0.0, 1.15))

            # Spark pops quickly then shrinks at end
            sp_curve = math.sin(min(1.0, u * 1.4) * math.pi * 0.5) * (1.0 - max(0.0, (u - 0.65) / 0.35))
            sp_s = max(0.15, sp_max * sp_curve)
            set_vis_and_scale(spark, f, True, (sp_s, sp_s, sp_s), rot_z=f * 0.45, loc=p_mid)

            # Shockwave expands outward
            sw_s = 0.6 + sw_max * (1.0 - (1.0 - u) ** 2.2)
            sw_z = max(0.25, 1.2 * (1.0 - u * 0.7))
            set_vis_and_scale(shock, f, True, (sw_s, sw_s, sw_z), rot_z=f * 0.15, loc=p_mid)

            # Brief 2-frame anime flash right at impact
            flash_on = (f - fc) <= 1
            set_vis_and_scale(flash, f, flash_on, (1.0, 1.0, 1.0))
        else:
            set_vis_and_scale(spark, f, False)
            set_vis_and_scale(shock, f, False)
            set_vis_and_scale(flash, f, False)

        # 3. Speed Lines
        speed_on = False
        if shot_id == "shot03" and 45 <= f <= 95:
            speed_on = True
        elif shot_id == "shot04" and any(abs(f - fc) <= 12 for fc, _, _, _ in clash_windows):
            speed_on = True
        elif shot_id == "shot05" and 35 <= f <= 145:
            speed_on = True
        set_vis_and_scale(speed, f, speed_on, (1.0, 1.0, 1.0), rot_z=ang_s)

    bpy.ops.wm.save_as_mainfile(filepath=fpath)
    return fpath


def render_vfx_contact_sheet():
    """Render 8 key VFX frames (2x4 grid) to 30_vfx/g5_vfx_contact_sheet.png."""
    samples_spec = [
        ("shot01_intro.blend", 45, "S1 f45 (Trail)"),
        ("shot02_circling.blend", 90, "S2 f90 (Orbit Trail)"),
        ("shot03_first_clash.blend", 66, "S3 f66 (Flash+Clash)"),
        ("shot03_first_clash.blend", 74, "S3 f74 (SlowMo Spark)"),
        ("shot04_escalation.blend", 57, "S4 f57 (Clash #1)"),
        ("shot05_climax_impact.blend", 86, "S5 f86 (Climax Hit)"),
        ("shot05_climax_impact.blend", 98, "S5 f98 (Shockwave)"),
        ("shot06_finish.blend", 135, "S6 f135 (Spin-Out)"),
    ]
    out_dir = os.path.join(ROOT, "30_vfx", "preview_frames")
    os.makedirs(out_dir, exist_ok=True)
    rendered = []

    for idx, (fname, frame_num, label) in enumerate(samples_spec):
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
        rendered.append((out_png, label))

    # Stitch 4x2 contact sheet using ffmpeg
    import subprocess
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
