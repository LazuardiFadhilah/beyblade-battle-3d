"""v10 Ultra-Real Live-Action CGI Compositor (Transformers-style + 3D Clash Light/Sparks base)."""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import compose_2d_v9 as v9  # noqa: E402


def run_full():
    in_dir = os.path.join(ROOT, "50_render", "frames_v10_real")
    out_dir = os.path.join(ROOT, "50_render", "frames_v10_comp")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(ROOT, "50_render", "v10_real_meta.json")) as fp:
        meta = json.load(fp)

    t0 = time.perf_counter()
    for fm in meta:
        gf = fm["global_frame"]
        v9.compose_v9_frame(
            os.path.join(in_dir, f"frame_{gf:04d}.png"),
            os.path.join(out_dir, f"frame_{gf:04d}.png"),
            fm,
        )

    audio_wav = os.path.join(ROOT, "50_render", "audio_v7.wav")
    mp4_master = os.path.join(ROOT, "50_render", "beyblade_battle_v10_real.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", "beyblade_battle_v10_real_discord.mp4")

    vf_post = (
        "unsharp=5:5:0.45:5:5:0.0,"
        "split[orig][b];"
        "[b]eq=brightness=-0.14:contrast=1.35,gblur=sigma=7[gl];"
        "[orig][gl]blend=all_mode=screen:all_opacity=0.12,"
        "noise=alls=5:allf=t+u,"
        "vignette=angle=PI/6"
    )
    subprocess.run([
        "ffmpeg", "-y", "-framerate", "30",
        "-i", os.path.join(out_dir, "frame_%04d.png"),
        "-i", audio_wav,
        "-vf", vf_post,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
        "-c:a", "aac", "-b:a", "256k", "-shortest",
        "-movflags", "+faststart", mp4_master,
    ], check=True)

    subprocess.run([
        "ffmpeg", "-y", "-i", mp4_master,
        "-vf", "scale=540:960",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", mp4_discord,
    ], check=True)

    subprocess.run(["cp", mp4_master, os.path.expanduser("~/Downloads/beyblade_battle_v10_real.mp4")], check=True)
    print("@@JSON@@ " + json.dumps({
        "ok": True, "frames": len(meta),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "mp4_master": mp4_master, "mp4_discord": mp4_discord,
    }))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["full"], default="full")
    ap.parse_args()
    run_full()


if __name__ == "__main__":
    main()
