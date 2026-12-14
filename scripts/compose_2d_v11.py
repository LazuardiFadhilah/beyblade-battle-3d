"""v11 Live-Action CGI + Broadcast Esports HUD + Gemini 3.8 Flash TTS + Audience Compositor."""
import argparse
import json
import os
import subprocess
import sys
import time
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import compose_2d_v6 as v6  # noqa: E402
import compose_2d_v9 as v9  # noqa: E402


def draw_broadcast_hud(comp_rgb, gf, sid, lf):
    """Sleek broadcast HUD (HP bars, VS badge, countdown, hit/finish callout) without duplicate subtitles."""
    ov = Image.new("RGBA", comp_rgb.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    hp_d, hp_r = v6.compute_hp_bars(gf)
    f_lbl = v6.load_font(v6.FONT_BOLD, 28)
    f_vs = v6.load_font(v6.FONT_BOLD, 34)
    f_cnt = v6.load_font(v6.FONT_BOLD, 150)
    f_pop = v6.load_font(v6.FONT_BOLD, 82)

    # Top-bar HP gauges (Dragoon left, Dranzer right) — sits cleanly below top letterbox (100px)
    bar_y = 128
    bar_w = 400
    bar_h = 26

    # Dragoon HP
    draw.rounded_rectangle([40, bar_y, 40 + bar_w, bar_y + bar_h], radius=6, fill=(12, 16, 28, 200), outline=(80, 220, 255, 220), width=2)
    fill_w = max(8, int((bar_w - 6) * hp_d))
    draw.rounded_rectangle([43, bar_y + 3, 43 + fill_w, bar_y + bar_h - 3], radius=4, fill=(45, 200, 255, 235))
    v6.draw_outlined_text(draw, (44, bar_y - 20), "DRAGOON S", f_lbl, (170, 240, 255, 255), stroke=3, anchor="lm")

    # Dranzer HP
    rx0 = 1080 - 40 - bar_w
    draw.rounded_rectangle([rx0, bar_y, rx0 + bar_w, bar_y + bar_h], radius=6, fill=(12, 16, 28, 200), outline=(255, 130, 60, 220), width=2)
    fill_rw = max(8, int((bar_w - 6) * hp_r))
    draw.rounded_rectangle([rx0 + bar_w - 3 - fill_rw, bar_y + 3, rx0 + bar_w - 3, bar_y + bar_h - 3], radius=4, fill=(255, 105, 45, 235))
    v6.draw_outlined_text(draw, (1080 - 44, bar_y - 20), "DRANZER S", f_lbl, (255, 195, 145, 255), stroke=3, anchor="rm")

    # Center VS badge
    draw.rounded_rectangle([498, bar_y - 16, 582, bar_y + 34], radius=10, fill=(14, 18, 32, 225), outline=(255, 210, 90, 235), width=2)
    v6.draw_outlined_text(draw, (540, bar_y + 9), "VS", f_vs, (255, 230, 120, 255), stroke=3, anchor="mm")

    # Countdown 3, 2, 1, LET IT RIP!
    if sid == "shot01":
        if 2 <= lf <= 14:
            v6.draw_outlined_text(draw, (540, 880), "3", f_cnt, (120, 235, 255, 255), stroke=8)
        elif 15 <= lf <= 27:
            v6.draw_outlined_text(draw, (540, 880), "2", f_cnt, (160, 245, 255, 255), stroke=8)
        elif 28 <= lf <= 40:
            v6.draw_outlined_text(draw, (540, 880), "1", f_cnt, (255, 215, 90, 255), stroke=8)
        elif 41 <= lf <= 56:
            v6.draw_outlined_text(draw, (540, 880), "GO SHOOT!!", v6.load_font(v6.FONT_BOLD, 96), (255, 245, 175, 255), stroke=8)

    # Impact & Finish callouts
    if sid == "shot05" and 49 <= lf <= 70:
        v6.draw_outlined_text(draw, (540, 320), "2 HITS!", f_pop, (255, 210, 80, 255), stroke=6)
    elif sid == "shot06" and 44 <= lf <= 85:
        v6.draw_outlined_text(draw, (540, 320), "BURST FINISH!!", f_pop, (255, 95, 65, 255), stroke=7)

    return Image.alpha_composite(comp_rgb.convert("RGBA"), ov).convert("RGB")


def compose_v11_frame(in_path, out_path, fm):
    v9.compose_v9_frame(in_path, out_path, fm)
    im = Image.open(out_path).convert("RGB")
    im = draw_broadcast_hud(im, fm["global_frame"], fm["shot_id"], fm["local_frame"])
    im.save(out_path, "PNG")


def run_sample():
    in_dir = os.path.join(ROOT, "50_render", "v11_real_sample")
    out_dir = os.path.join(ROOT, "50_render", "v11_comp_sample")
    os.makedirs(out_dir, exist_ok=True)
    # Match sample filenames from render_realistic_v11.py
    samples = [
        ("v10_00_shot01_f67.png", {"shot_id": "shot01", "local_frame": 67, "global_frame": 67, "dragoon": [430, 960, 80, True], "dranzer": [650, 960, 80, True], "clash_xy": None}),
        ("v10_02_shot04_f25.png", {"shot_id": "shot04", "local_frame": 25, "global_frame": 230, "dragoon": [490, 960, 90, True], "dranzer": [590, 960, 90, True], "clash_xy": [540, 960]}),
        ("v10_03_shot06_f44.png", {"shot_id": "shot06", "local_frame": 44, "global_frame": 389, "dragoon": [510, 960, 95, True], "dranzer": [570, 960, 95, True], "clash_xy": [540, 960]}),
    ]
    for fname, fm in samples:
        p = os.path.join(in_dir, fname)
        if os.path.exists(p):
            compose_v11_frame(p, os.path.join(out_dir, fname), fm)
    print("@@JSON@@", json.dumps({"ok": True, "out_dir": out_dir}))


def run_full():
    in_dir = os.path.join(ROOT, "50_render", "frames_v11_real")
    out_dir = os.path.join(ROOT, "50_render", "frames_v11_comp")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(ROOT, "50_render", "v11_real_meta.json")) as fp:
        meta = json.load(fp)

    t0 = time.perf_counter()
    for fm in meta:
        gf = fm["global_frame"]
        compose_v11_frame(
            os.path.join(in_dir, f"frame_{gf:04d}.png"),
            os.path.join(out_dir, f"frame_{gf:04d}.png"),
            fm,
        )

    audio_wav = os.path.join(ROOT, "50_render", "audio_v11.wav")
    mp4_master = os.path.join(ROOT, "50_render", "beyblade_battle_v11_real.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", "beyblade_battle_v11_real_discord.mp4")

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

    subprocess.run(["cp", mp4_master, os.path.expanduser("~/Downloads/beyblade_battle_v11_real.mp4")], check=True)
    print("@@JSON@@ " + json.dumps({
        "ok": True, "frames": len(meta),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "mp4_master": mp4_master, "mp4_discord": mp4_discord,
    }))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sample", "full"], default="full")
    args = ap.parse_args()
    if args.mode == "sample":
        run_sample()
    else:
        run_full()


if __name__ == "__main__":
    main()
