"""Gate 6 Render Pipeline:
  --mode test10 : Render 10 key frames at full 1080x1920 (16 samples) + timing ETA + contact sheet.
  --mode full   : Render all 1080 frames across shot01..shot06 to 50_render/frames/ and encode MP4.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SHOTS = [
    ("shot01_intro.blend", 1, 165),
    ("shot02_circling.blend", 1, 180),
    ("shot03_first_clash.blend", 1, 165),
    ("shot04_escalation.blend", 1, 195),
    ("shot05_climax_impact.blend", 1, 210),
    ("shot06_finish.blend", 1, 165),
]

TEST10_SPECS = [
    ("shot01_intro.blend", 18),
    ("shot01_intro.blend", 95),
    ("shot02_circling.blend", 90),
    ("shot03_first_clash.blend", 66),
    ("shot03_first_clash.blend", 78),
    ("shot04_escalation.blend", 57),
    ("shot04_escalation.blend", 167),
    ("shot05_climax_impact.blend", 86),
    ("shot05_climax_impact.blend", 102),
    ("shot06_finish.blend", 135),
]


def configure_render(sc, res_x=1080, res_y=1920, samples=16):
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.eevee.taa_render_samples = samples
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.use_compositing = True
    sc.view_settings.view_transform = "Standard"


def run_test10():
    out_dir = os.path.join(ROOT, "50_render", "test_10")
    os.makedirs(out_dir, exist_ok=True)
    times = []
    cached_file = None

    for idx, (fname, fnum) in enumerate(TEST10_SPECS):
        fpath = os.path.join(ROOT, "40_shots", fname)
        if cached_file != fpath:
            bpy.ops.wm.open_mainfile(filepath=fpath)
            cached_file = fpath
        sc = bpy.context.scene
        configure_render(sc, 1080, 1920, 16)
        sc.frame_set(fnum)
        out_png = os.path.join(out_dir, f"test_{idx:02d}.png")
        sc.render.filepath = out_png
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        times.append(dt)

    sheet_path = os.path.join(ROOT, "50_render", "g6_test10_sheet.png")
    subprocess.run([
        "ffmpeg", "-y", "-i", os.path.join(out_dir, "test_%02d.png"),
        "-filter_complex", "scale=540:960,tile=5x2", "-update", "1", "-frames:v", "1", sheet_path
    ], check=True)

    avg_s = sum(times) / len(times)
    est_min = (avg_s * 1080.0) / 60.0
    print("@@JSON@@ " + json.dumps({
        "ok": True,
        "frames_rendered": len(times),
        "avg_sec_per_frame": round(avg_s, 3),
        "est_total_min_1080f": round(est_min, 2),
        "sheet": sheet_path,
    }))


def run_full():
    frames_dir = os.path.join(ROOT, "50_render", "frames")
    os.makedirs(frames_dir, exist_ok=True)
    global_idx = 1
    t_start = time.perf_counter()

    for fname, f_start, f_end in SHOTS:
        fpath = os.path.join(ROOT, "40_shots", fname)
        bpy.ops.wm.open_mainfile(filepath=fpath)
        sc = bpy.context.scene
        configure_render(sc, 1080, 1920, 16)
        for f in range(f_start, f_end + 1):
            sc.frame_set(f)
            sc.render.filepath = os.path.join(frames_dir, f"frame_{global_idx:04d}.png")
            bpy.ops.render.render(write_still=True)
            global_idx += 1

    total_frames = global_idx - 1
    mp4_path = os.path.join(ROOT, "50_render", "beyblade_battle_final.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-framerate", "30",
        "-i", os.path.join(frames_dir, "frame_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
        "-movflags", "+faststart", mp4_path
    ], check=True)

    elapsed_min = (time.perf_counter() - t_start) / 60.0
    print("@@JSON@@ " + json.dumps({
        "ok": True,
        "total_frames": total_frames,
        "elapsed_min": round(elapsed_min, 2),
        "mp4": mp4_path,
    }))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["test10", "full"], default="test10")
    args = ap.parse_args(argv)
    if args.mode == "test10":
        run_test10()
    else:
        run_full()


if __name__ == "__main__":
    main()
