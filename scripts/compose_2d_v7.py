"""v7 Clean Cinema Compositor (NO clip-art Bit-Beasts, NO cheap game HUD bars,
NO boxy AI subtitle frames — pure cinema anime framing, razor VFX, synced Japanese stadium PA VO + clean film subtitles).

Timeline (570 frames = 19.00s @ 30fps):
  shot01 (1..90,  0.00-3.00s): 48f countdown empty arena -> f49 launch drop -> f57 touchdown
  shot02 (1..65,  3.00-5.17s): High-speed ridge chase
  shot03 (1..50,  5.17-6.83s): Hero Dragoon close-up dive
  shot04 (1..65,  6.83-9.00s): Off-center Clash #1 @ f24
  shot05 (1..75,  9.00-11.50s): Rapid Exchange @ f22 & f50
  shot06 (1..95,  11.50-14.67s): High-wall dive -> Shatter Burst @ f43
  shot07 (1..65,  14.67-16.83s): Scattered wreckage slow pan
  shot08 (1..65,  16.83-19.00s): Clean hero finish + minimal cinema end card
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import time
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import compose_2d_v5 as v5  # noqa: E402

W, H = 1080, 1920

FONT_BLACK = "/Library/Fonts/SF-Pro-Display-Black.otf"
FONT_SEMIBOLD = "/Library/Fonts/SF-Pro-Display-Semibold.otf"
FONT_MEDIUM = "/Library/Fonts/SF-Pro-Display-Medium.otf"

CLASH_EVENTS_V7 = {
    "shot01": [],
    "shot02": [],
    "shot03": [],
    "shot04": [(24, 20, 1.05, True)],
    "shot05": [(22, 14, 0.95, True), (50, 14, 1.00, True)],
    "shot06": [(28, 14, 0.85, False), (43, 38, 1.85, True)],
    "shot07": [],
    "shot08": [],
}

# Clean minimal cinema English subtitles (synced to audio_v7.wav)
SUBTITLES_V7 = [
    (0.05,  1.92, "3... 2... 1... GO SHOOT!!"),
    (5.20,  6.35, "Go, Dragoon!"),
    (9.10,  10.35,"Keep pushing!"),
    (11.45, 12.80,"End this now — Storm Attack!!"),
    (13.20, 16.20,"It's over — Burst Finish!!"),
    (16.95, 18.65,"Winner: Dragoon S."),
]


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


F_SUB = load_font(FONT_SEMIBOLD, 40)
F_TITLE = load_font(FONT_BLACK, 54)
F_SUBTITLE_END = load_font(FONT_MEDIUM, 28)
F_COUNT = load_font(FONT_BLACK, 132)


def draw_clean_shadow_text(draw, pos, text, font, fill, stroke=4, anchor="mm"):
    x, y = pos
    draw.text((x + 2, y + 3), text, font=font, fill=(0, 0, 0, 210), anchor=anchor)
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(6, 8, 16, 235), anchor=anchor)


def draw_cinema_atmosphere(comp_rgb, gf, sid, lf):
    """Subtle stadium spotlight sweep + sparse realistic camera flashes (no clutter)."""
    atm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(atm)
    t = gf / 30.0
    ang1 = math.sin(t * 0.9) * 0.22 + 0.32
    ang2 = -math.sin(t * 0.75 + 1.1) * 0.22 - 0.32
    for ox, ang, col in ((170, ang1, (90, 225, 255, 20)), (W - 170, ang2, (255, 135, 70, 18))):
        dx, dy = math.sin(ang) * 1450, math.cos(ang) * 1450
        d.polygon([(ox - 16, -20), (ox + 16, -20), (ox + dx + 240, dy), (ox + dx - 240, dy)], fill=col)

    flash_boost = 2.6 if ((sid == "shot06" and lf >= 43) or sid in ("shot07", "shot08")) else 0.8
    rng = random.Random(gf * 37)
    for _ in range(int(4 * flash_boost)):
        fx = rng.randint(50, W - 50)
        fy = rng.randint(240, 560)
        r = rng.uniform(7.0, 16.0)
        d.polygon([(fx - r, fy), (fx, fy - 2), (fx + r, fy), (fx, fy + 2)], fill=(255, 252, 240, 180))
        d.polygon([(fx, fy - r), (fx + 2, fy), (fx, fy + r), (fx - 2, fy)], fill=(255, 252, 240, 180))

    atm_blur = atm.filter(ImageFilter.GaussianBlur(8))
    atm_rgb = Image.composite(atm_blur.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), atm_blur.split()[3])
    return ImageChops.screen(comp_rgb, atm_rgb)


def compose_v7_frame(base_path, out_path, fm, trail_d, trail_r):
    base = Image.open(base_path).convert("RGBA")
    sid = fm["shot_id"]
    lf = fm["local_frame"]
    gf = fm["global_frame"]

    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    core_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)
    core_draw = ImageDraw.Draw(core_layer)

    # Spin arcs only AFTER launch (shot01 f>=67) and NOT on shattered Dranzer
    spin_d = 1.0
    spin_r = 1.0
    if sid == "shot01" and lf < 67:
        spin_d = spin_r = 0.0
    elif sid == "shot06" and lf >= 43:
        spin_r = 0.0
    elif sid in ("shot07", "shot08"):
        spin_r = 0.0

    if spin_d > 0.05:
        v5.draw_motion_trail(glow_draw, core_draw, trail_d, (25, 160, 255), (235, 253, 255), max_w=15.0)
        v5.draw_spin_arcs(glow_draw, core_draw, fm["dragoon"], gf, -1.0, (40, 230, 255), (245, 254, 255), spin_d)
    if spin_r > 0.05:
        v5.draw_motion_trail(glow_draw, core_draw, trail_r, (255, 70, 20), (255, 245, 185), max_w=15.0)
        v5.draw_spin_arcs(glow_draw, core_draw, fm["dranzer"], gf, 1.0, (255, 85, 24), (255, 248, 200), spin_r)

    # Landing ring on shot01 f66..75 (exact touchdown AFTER "GO SHOOT!!" finishes!)
    if sid == "shot01" and 66 <= lf <= 75:
        dt_l = lf - 66
        for b_pt, col_l in ((fm["dragoon"], (85, 238, 255)), (fm["dranzer"], (255, 118, 35))):
            if b_pt[3]:
                u_l = min(1.0, dt_l / 9.0)
                rx = 28.0 + 118.0 * (1.0 - (1.0 - u_l) ** 2.2)
                ry = rx * 0.45
                a_l = max(0, int(235 * (1.0 - u_l)))
                glow_draw.ellipse([b_pt[0] - rx, b_pt[1] - ry, b_pt[0] + rx, b_pt[1] + ry], outline=(*col_l, a_l), width=5)
                core_draw.ellipse([b_pt[0] - rx, b_pt[1] - ry, b_pt[0] + rx, b_pt[1] + ry], outline=(255, 255, 245, a_l), width=2)

    # Clash VFX
    is_impact_now = False
    ca_shift = 0
    zoom_punch = 1.0
    for fc, dur, power, do_impact_bw in CLASH_EVENTS_V7.get(sid, []):
        if fc <= lf < fc + dur:
            dt = lf - fc
            cxy = fm["clash_xy"] or [W * 0.5, H * 0.5]
            v5.draw_clash_fx(glow_draw, core_draw, cxy[0], cxy[1], dt, dur, power, seed=fc * 100 + int(power * 10))
            if dt == 0 and do_impact_bw:
                is_impact_now = True
            if dt <= 2 and do_impact_bw:
                ca_shift = int(8 * (1.0 - dt * 0.35))
            if dt <= 4 and do_impact_bw:
                zoom_punch = 1.0 + 0.048 * (1.0 - dt / 4.0) * power

    # Shatter embers on flying Dranzer parts (shot06 f44..66) + subtle crackles (shot07)
    parts_2d = fm.get("dranzer_parts") or {}
    if sid == "shot06" and 44 <= lf <= 66 and parts_2d:
        rng_p = random.Random(gf * 17)
        fade_p = 1.0 - (lf - 44) / 23.0
        for _pname, pxy in parts_2d.items():
            if not pxy[2]:
                continue
            for k_e in range(6):
                ang = rng_p.uniform(0.0, 2.0 * math.pi)
                ln = rng_p.uniform(30.0, 82.0) * (0.35 + 0.65 * fade_p)
                x0, y0 = pxy[0], pxy[1]
                x1, y1 = x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln
                col_e = (80, 238, 255) if k_e % 3 == 0 else (255, 125, 20)
                v5.draw_dagger_needle(glow_draw, x0, y0, x1, y1, 5.0 * (0.4 + 0.6 * fade_p), (*col_e, int(235 * fade_p)), 0.72)
                v5.draw_dagger_needle(core_draw, x0, y0, x1, y1, 2.0 * (0.4 + 0.6 * fade_p), (255, 252, 225, int(248 * fade_p)), 0.75)
    elif sid == "shot07" and parts_2d:
        for p_idx, pname in enumerate(("AttackRing", "WeightDisk", "BladeBase")):
            pxy = parts_2d.get(pname)
            if pxy and pxy[2] and ((lf + p_idx * 9) % 14) in (0, 1, 2):
                rng_e = random.Random(lf * 13 + p_idx)
                pts = [(pxy[0], pxy[1])]
                for _ in range(5):
                    pts.append((pts[-1][0] + rng_e.uniform(-40, 40), pts[-1][1] + rng_e.uniform(-30, 22)))
                v5.draw_jagged_lightning_poly(glow_draw, core_draw, pts, 4.2, 0.3, (80, 240, 255, 235), (255, 255, 255, 250))

    if is_impact_now:
        base = v5.apply_impact_frame_grade(base)
    elif ca_shift > 0:
        base = v5.apply_chromatic_shift(base, ca_shift)

    sl_int = 0.0
    if sid == "shot03" and lf >= 14:
        sl_int = 0.80
    elif sid == "shot04" and 14 <= lf <= 40:
        sl_int = 0.90
    elif sid == "shot05" and any(abs(lf - fc) <= 10 for fc, _, _, _ in CLASH_EVENTS_V7["shot05"]):
        sl_int = 0.85
    elif sid == "shot06" and 14 <= lf <= 66:
        sl_int = 0.95

    comp = base.convert("RGB")
    if sl_int > 0.05:
        sl_img = v5.draw_speed_lines_layer(gf, sl_int)
        comp = Image.alpha_composite(comp.convert("RGBA"), sl_img).convert("RGB")

    glow_tight = glow_layer.filter(ImageFilter.GaussianBlur(5.5))
    glow_rgb = Image.composite(glow_tight.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), glow_tight.split()[3])
    comp = ImageChops.screen(comp, glow_rgb)
    comp = Image.alpha_composite(comp.convert("RGBA"), core_layer).convert("RGB")

    if zoom_punch > 1.002:
        zw, zh = int(W / zoom_punch), int(H / zoom_punch)
        x0, y0 = (W - zw) // 2, (H - zh) // 2
        comp = comp.crop((x0, y0, x0 + zw, y0 + zh)).resize((W, H), Image.Resampling.BICUBIC)

    comp = draw_cinema_atmosphere(comp, gf, sid, lf)

    # Minimal Cinematic Typography Overlay (NO AI HUD boxes, NO fake bit-beast stickers!)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Sleek cinema letterbox bars top & bottom (84px) to frame 9:16 like an anime theatrical cut
    d.rectangle([0, 0, W, 86], fill=(4, 6, 12, 235))
    d.rectangle([0, H - 86, W, H], fill=(4, 6, 12, 235))

    # Minimalist countdown ONLY during shot01 pre-launch (centered clean typography)
    if sid == "shot01" and 2 <= lf <= 58:
        if lf <= 14:
            draw_clean_shadow_text(d, (W // 2, H // 2 - 40), "3", F_COUNT, (255, 255, 255, 235), stroke=6)
        elif lf <= 27:
            draw_clean_shadow_text(d, (W // 2, H // 2 - 40), "2", F_COUNT, (255, 255, 255, 235), stroke=6)
        elif lf <= 40:
            draw_clean_shadow_text(d, (W // 2, H // 2 - 40), "1", F_COUNT, (255, 225, 110, 245), stroke=6)
        else:
            draw_clean_shadow_text(d, (W // 2, H // 2 - 40), "GO SHOOT!!", load_font(FONT_BLACK, 88), (110, 242, 255, 250), stroke=6)

    # Minimal lower-third end card ONLY on final shot08 (cleanly positioned below center blade, zero overlap!)
    elif sid == "shot08" and lf >= 10:
        u_e = min(1.0, (lf - 10) / 14.0)
        a_e = int(245 * u_e)
        draw_clean_shadow_text(d, (W // 2, 1525), "BURST FINISH", F_TITLE, (255, 235, 110, a_e), stroke=5)
        draw_clean_shadow_text(d, (W // 2, 1580), "DRAGOON S  WINS", F_SUBTITLE_END, (215, 245, 255, a_e), stroke=3)

    # Clean Anime Subtitles (white crisp text + drop shadow, NO ugly rounded boxes!)
    t_sec = (gf - 1) / 30.0
    for ts_0, ts_1, en_txt in SUBTITLES_V7:
        if ts_0 <= t_sec <= ts_1:
            draw_clean_shadow_text(d, (W // 2, H - 148), en_txt, F_SUB, (255, 255, 255, 255), stroke=5)
            break

    comp = Image.alpha_composite(comp.convert("RGBA"), ov).convert("RGB")
    comp = ImageEnhance.Contrast(comp).enhance(1.08)
    comp = ImageEnhance.Color(comp).enhance(1.12)
    comp.save(out_path, "PNG")


def run_sample():
    in_dir = os.path.join(ROOT, "50_render", "v7_clean_sample")
    out_dir = os.path.join(ROOT, "50_render", "v7_comp_sample")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(in_dir, "sample_meta.json")) as fp:
        meta = json.load(fp)
    # Match exact global_frame timestamps of the 8 sample frames so subtitles/countdown render accurately!
    gf_map = [24, 67, 187, 230, 388, 399, 475, 545]
    for idx, fm in enumerate(meta):
        fm["global_frame"] = gf_map[idx]
        compose_v7_frame(
            os.path.join(in_dir, f"clean_{idx:02d}.png"),
            os.path.join(out_dir, f"v7s_{idx:02d}.png"),
            fm, fm["trail_dragoon"], fm["trail_dranzer"],
        )
    sheet = os.path.join(ROOT, "50_render", "v7_sample_sheet.png")
    subprocess.run([
        "ffmpeg", "-y", "-i", os.path.join(out_dir, "v7s_%02d.png"),
        "-filter_complex", "scale=540:960,tile=4x2", "-update", "1", "-frames:v", "1", sheet,
    ], check=True)
    print("@@JSON@@ " + json.dumps({"ok": True, "sheet": sheet}))


def run_full():
    in_dir = os.path.join(ROOT, "50_render", "frames_v7_clean")
    out_dir = os.path.join(ROOT, "50_render", "frames_v7_comp")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(ROOT, "50_render", "v7_clean_meta.json")) as fp:
        meta = json.load(fp)

    t0 = time.perf_counter()
    trail_d, trail_r = [], []
    prev_sid = None
    for fm in meta:
        sid = fm["shot_id"]
        if sid != prev_sid:
            trail_d, trail_r = [], []
            prev_sid = sid
        trail_d.append(fm["dragoon"])
        trail_r.append(fm["dranzer"])
        if len(trail_d) > 8:
            trail_d.pop(0)
        if len(trail_r) > 8:
            trail_r.pop(0)
        gf = fm["global_frame"]
        compose_v7_frame(
            os.path.join(in_dir, f"frame_{gf:04d}.png"),
            os.path.join(out_dir, f"frame_{gf:04d}.png"),
            fm, trail_d, trail_r,
        )

    audio_wav = os.path.join(ROOT, "50_render", "audio_v7.wav")
    mp4_master = os.path.join(ROOT, "50_render", "beyblade_battle_v7.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", "beyblade_battle_v7_discord.mp4")

    # Subtle 35mm film grain + crisp unsharp + tight bloom
    vf_post = (
        "unsharp=5:5:0.55:5:5:0.0,"
        "split[orig][b];"
        "[b]eq=brightness=-0.16:contrast=1.42,gblur=sigma=8[gl];"
        "[orig][gl]blend=all_mode=screen:all_opacity=0.14,"
        "noise=alls=4:allf=t+u,"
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

    subprocess.run(["cp", mp4_master, os.path.expanduser("~/Downloads/beyblade_battle_v7.mp4")], check=True)
    print("@@JSON@@ " + json.dumps({
        "ok": True, "frames": len(meta),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "mp4_master": mp4_master, "mp4_discord": mp4_discord,
    }))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sample", "full"], default="sample")
    args = ap.parse_args()
    if args.mode == "sample":
        run_sample()
    else:
        run_full()


if __name__ == "__main__":
    main()
