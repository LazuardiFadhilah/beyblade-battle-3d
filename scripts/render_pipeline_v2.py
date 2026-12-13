"""Render v2 (540 frames = 18.0s @ 30fps, 1080x1920) and mux with sfx_v2.wav."""
import json
import os
import subprocess
import sys
import time
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SHOTS_V2 = [
    ("shot01_launch.blend",   1, 60),
    ("shot02_chase.blend",    1, 75),
    ("shot03_closeup.blend",  1, 55),
    ("shot04_clash1.blend",   1, 65),
    ("shot05_exchange.blend", 1, 75),
    ("shot06_climax.blend",   1, 85),
    ("shot07_spinout.blend",  1, 65),
    ("shot08_finish.blend",   1, 60),
]


def configure_render(sc):
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.eevee.taa_render_samples = 16
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.use_compositing = True
    sc.view_settings.view_transform = "Standard"


def main():
    frames_dir = os.path.join(ROOT, "50_render", "frames_v2")
    os.makedirs(frames_dir, exist_ok=True)
    global_idx = 1
    t0 = time.perf_counter()

    for fname, fs, fe in SHOTS_V2:
        fpath = os.path.join(ROOT, "40_shots", "v2", fname)
        bpy.ops.wm.open_mainfile(filepath=fpath)
        sc = bpy.context.scene
        configure_render(sc)
        for f in range(fs, fe + 1):
            sc.frame_set(f)
            sc.render.filepath = os.path.join(frames_dir, f"frame_{global_idx:04d}.png")
            bpy.ops.render.render(write_still=True)
            global_idx += 1

    total_frames = global_idx - 1
    sfx_wav = os.path.join(ROOT, "50_render", "sfx_v2.wav")
    mp4_master = os.path.join(ROOT, "50_render", "beyblade_battle_v2.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", "beyblade_battle_v2_discord.mp4")

    subprocess.run([
        "ffmpeg", "-y", "-framerate", "30",
        "-i", os.path.join(frames_dir, "frame_%04d.png"),
        "-i", sfx_wav,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", mp4_master,
    ], check=True)

    subprocess.run([
        "ffmpeg", "-y", "-i", mp4_master,
        "-vf", "scale=540:960",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", mp4_discord,
    ], check=True)

    elapsed_min = (time.perf_counter() - t0) / 60.0
    print("@@JSON@@ " + json.dumps({
        "ok": True,
        "total_frames": total_frames,
        "elapsed_min": round(elapsed_min, 2),
        "mp4_master": mp4_master,
        "mp4_discord": mp4_discord,
    }))


if __name__ == "__main__":
    main()
