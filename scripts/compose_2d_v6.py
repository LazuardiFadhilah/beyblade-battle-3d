"""v6 Full Anime Broadcast Compositor (Razor-Sharp VFX + Bit-Beasts + Anime HUD + JP VO English Subtitles + Stadium Lights).

Composites onto clean 3D motion-blurred frames (50_render/frames_v2_clean/):
  1. Stadium atmosphere: sweeping volumetric spotlight beams + crowd camera-flash twinkles
  2. Razor-sharp polygon 2D Sakuga VFX (inherited from v5)
  3. Bit-Beast Spirit Manifestations (bitbeast_dragoon.png & bitbeast_dranzer.png)
  4. Anime Tournament HUD (Top Spin/HP bars, Countdown, Hit Popups, BURST FINISH! stamp, WINNER banner)
  5. Crisp English Subtitles synced 1:1 to Japanese edge-tts VO (audio_v6.wav)

Usage:
  python3 scripts/compose_2d_v6.py --mode sample
  python3 scripts/compose_2d_v6.py --mode full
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
FONT_BOLD_IT = "/Library/Fonts/SF-Pro-Display-BoldItalic.otf"
FONT_BOLD = "/Library/Fonts/SF-Pro-Display-Bold.otf"
FONT_JP = "/System/Library/Fonts/Hiragino Sans GB.ttc"

# Synced 1:1 to audio_v6.wav VO timestamps (seconds)
SUBTITLES = [
    (0.02,  1.45, "3... 2... 1... LET IT RIP!!",         "スリー・ツー・ワン、ゴーシュート！"),
    (4.50,  5.65, "GO, DRAGOON!!",                        "行け！ドラグーン！"),
    (8.60,  9.85, "A RELENTLESS BARRAGE OF STRIKES!!",    "連続攻撃だ！"),
    (10.40, 12.15,"THIS ENDS NOW! STORM ATTACK!!",        "これで終わりだ！ストームアタック！"),
    (12.78, 14.30,"BURST FINISH!!",                       "バーストフィニッシュ！！"),
    (15.75, 17.65,"WINNER: DRAGOON S!!",                  "勝者、ドラグーンS！"),
]


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


F_HUD_NAME = load_font(FONT_BLACK, 30)
F_HUD_SM = load_font(FONT_BOLD, 22)
F_COUNT = load_font(FONT_BLACK, 138)
F_CALLOUT = load_font(FONT_BLACK, 64)
F_STAMP = load_font(FONT_BLACK, 108)
F_WINNER_SUB = load_font(FONT_BOLD_IT, 38)
F_SUB_EN = load_font(FONT_BOLD_IT, 42)
F_SUB_JP = load_font(FONT_JP, 26)

SPRITE_SEIRYUU = Image.open(os.path.join(ROOT, "50_render", "bitbeast_dragoon.png")).convert("RGBA")
SPRITE_SUZAKU = Image.open(os.path.join(ROOT, "50_render", "bitbeast_dranzer.png")).convert("RGBA")


def draw_outlined_text(draw, pos, text, font, fill, outline=(8, 10, 22, 255), stroke=6, anchor="mm"):
    draw.text(pos, text, font=font, fill=fill, stroke_width=stroke, stroke_fill=outline, anchor=anchor)


def draw_stadium_atmosphere(comp_rgb, gf, sid, lf):
    """Add animated sweeping stadium spotlights and crowd camera-flash sparkles in stands."""
    atm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(atm)

    # 1. Sweeping spotlight cones from upper stadium truss
    t = gf / 30.0
    ang1 = math.sin(t * 1.1) * 0.28 + 0.35
    ang2 = -math.sin(t * 0.9 + 1.2) * 0.28 - 0.35
    for ox, ang, col in (
        (160, ang1, (90, 225, 255, 26)),
        (W - 160, ang2, (255, 120, 60, 24)),
    ):
        dx = math.sin(ang) * 1450
        dy = math.cos(ang) * 1450
        poly = [(ox - 18, -20), (ox + 18, -20), (ox + dx + 260, dy), (ox + dx - 260, dy)]
        d.polygon(poly, fill=col)

    # 2. Crowd camera flashes in the upper stands (boosted on clashes & Burst!)
    flash_boost = 1.0
    if sid == "shot04" and 24 <= lf <= 36:
        flash_boost = 2.2
    elif sid == "shot06" and lf >= 45:
        flash_boost = 3.2
    elif sid in ("shot07", "shot08"):
        flash_boost = 2.6

    n_flashes = int(6 * flash_boost)
    rng = random.Random(gf * 37)
    for _ in range(n_flashes):
        fx = rng.randint(40, W - 40)
        fy = rng.randint(235, 580)
        r = rng.uniform(10.0, 24.0)
        d.polygon([(fx - r, fy), (fx, fy - 3), (fx + r, fy), (fx, fy + 3)], fill=(255, 252, 235, 195))
        d.polygon([(fx, fy - r), (fx + 3, fy), (fx, fy + r), (fx - 3, fy)], fill=(255, 252, 235, 195))
        d.ellipse([fx - 5, fy - 5, fx + 5, fy + 5], fill=(255, 255, 255, 230))

    atm_blur = atm.filter(ImageFilter.GaussianBlur(8))
    atm_rgb = Image.composite(atm_blur.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), atm_blur.split()[3])
    return ImageChops.screen(comp_rgb, atm_rgb)


def paste_spirit(base_rgb, sprite, cx, cy, size_px, opacity, angle_deg=0.0):
    if opacity <= 0.02 or size_px < 40:
        return base_rgb
    sp = sprite.resize((int(size_px), int(size_px)), Image.Resampling.BILINEAR)
    if abs(angle_deg) > 0.5:
        sp = sp.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=False)
    r, g, b, a = sp.split()
    a = a.point(lambda v: int(v * opacity))
    sp_rgb = Image.merge("RGB", (r, g, b))
    # Screen blend spirit glow over scene so it reads like a holographic Bit-Beast energy summon!
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(sp_rgb, (int(cx - sp.width // 2), int(cy - sp.height // 2)), mask=a)
    return ImageChops.screen(base_rgb, canvas)


def apply_bitbeasts(comp_rgb, fm, gf, sid, lf):
    """Summon glowing Seiryuu (Dragon) and Suzaku (Phoenix) Bit-Beast spirits at key hype moments."""
    d_pt = fm["dragoon"]
    r_pt = fm["dranzer"]

    # shot03: Dragoon attack charge -> Seiryuu rises blazing behind Dragoon!
    if sid == "shot03" and lf >= 8:
        u = min(1.0, (lf - 8) / 14.0)
        op = 0.78 * u
        cx = d_pt[0] + 60 if d_pt[3] else W * 0.55
        cy = (d_pt[1] - 260) if d_pt[3] else H * 0.36
        comp_rgb = paste_spirit(comp_rgb, SPRITE_SEIRYUU, cx, cy, 740 + 40 * math.sin(lf * 0.3), op, angle_deg=-6.0)

    # shot04: First Clash -> quick spirit clash flash (f16..38)
    elif sid == "shot04" and 16 <= lf <= 38:
        u = (lf - 16) / 22.0
        op = 0.68 * math.sin(math.pi * u)
        comp_rgb = paste_spirit(comp_rgb, SPRITE_SEIRYUU, W * 0.72, H * 0.34, 620, op, angle_deg=-8.0)
        comp_rgb = paste_spirit(comp_rgb, SPRITE_SUZAKU, W * 0.28, H * 0.34, 620, op, angle_deg=8.0)

    # shot06: Climax Gridlock -> BOTH giant spirits clash, then Suzaku shatters at f45!
    elif sid == "shot06":
        if 14 <= lf < 45:
            u = min(1.0, (lf - 14) / 14.0)
            vib = 8.0 * math.sin(lf * 1.9)
            comp_rgb = paste_spirit(comp_rgb, SPRITE_SEIRYUU, W * 0.72 + vib, H * 0.33, 760, 0.80 * u, angle_deg=-6.0)
            comp_rgb = paste_spirit(comp_rgb, SPRITE_SUZAKU, W * 0.28 - vib, H * 0.33, 760, 0.80 * u, angle_deg=6.0)
        elif 45 <= lf <= 72:
            u = (lf - 45) / 27.0
            # Seiryuu surges huge and victorious
            comp_rgb = paste_spirit(comp_rgb, SPRITE_SEIRYUU, W * 0.54, H * 0.30, 860 + 90 * u, 0.85 * (1.0 - u * 0.65), angle_deg=-4.0)
            # Suzaku blows back & fades rapidly
            if u < 0.55:
                us = u / 0.55
                comp_rgb = paste_spirit(comp_rgb, SPRITE_SUZAKU, W * 0.24 - 180 * us, H * 0.34 - 80 * us, 760 * (1.0 + 0.2 * us), 0.75 * (1.0 - us), angle_deg=18.0 * us)

    # shot08: Hero Finish -> Seiryuu towering behind victorious Dragoon!
    elif sid == "shot08":
        u = min(1.0, lf / 14.0)
        pulse = 1.0 + 0.03 * math.sin(lf * 0.25)
        comp_rgb = paste_spirit(comp_rgb, SPRITE_SEIRYUU, W * 0.50, H * 0.33, 820 * pulse, 0.76 * u, angle_deg=-3.0)

    return comp_rgb


def compute_hp_bars(gf):
    """Return (dragoon_hp, dranzer_hp) in [0..1] across 540 frames."""
    # Clash global frames: shot04 f24 -> gf=214; shot05 f22->277, f50->305; shot06 f26->356, f45->375
    d_hp = 1.0
    r_hp = 1.0
    if gf >= 214:
        d_hp, r_hp = 0.90, 0.74
    if gf >= 277:
        d_hp, r_hp = 0.84, 0.52
    if gf >= 305:
        d_hp, r_hp = 0.78, 0.32
    if gf >= 356:
        d_hp, r_hp = 0.70, 0.16
    if gf >= 375:
        d_hp, r_hp = 0.68, 0.0
    return d_hp, r_hp


def draw_anime_hud_and_subs(comp_rgb, gf, sid, lf):
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    t_sec = (gf - 1) / 30.0

    # --- 1. Top Broadcast Battle HUD (Spin/HP Bars) ---
    d_hp, r_hp = compute_hp_bars(gf)
    bar_y = 76
    bar_h = 28
    bar_w = 395

    # Dragoon S (Left, Cyan)
    d.polygon([(42, bar_y), (42 + bar_w, bar_y), (42 + bar_w - 18, bar_y + bar_h), (24, bar_y + bar_h)], fill=(12, 18, 38, 205), outline=(65, 225, 255, 240), width=3)
    if d_hp > 0:
        fw = int((bar_w - 10) * d_hp)
        d.polygon([(46, bar_y + 5), (46 + fw, bar_y + 5), (46 + fw - 12, bar_y + bar_h - 5), (34, bar_y + bar_h - 5)], fill=(46, 232, 255, 245))
    draw_outlined_text(d, (46, bar_y - 22), "DRAGOON S", F_HUD_NAME, (220, 252, 255, 255), stroke=5, anchor="lm")

    # Dranzer S (Right, Crimson-Gold -> SHATTERED at 0)
    rx0 = W - 42
    d.polygon([(rx0 - bar_w, bar_y), (rx0, bar_y), (rx0 + 18, bar_y + bar_h), (rx0 - bar_w + 18, bar_y + bar_h)], fill=(18, 12, 24, 205), outline=(255, 90, 45, 240), width=3)
    if r_hp > 0:
        fw = int((bar_w - 10) * r_hp)
        # Fill drains from outer right or inward toward center
        fx1 = rx0 - 6
        fx0 = fx1 - fw
        col_r = (255, 75, 40, 245) if r_hp > 0.35 else (255, 195, 35, 245)
        d.polygon([(fx0, bar_y + 5), (fx1, bar_y + 5), (fx1 + 12, bar_y + bar_h - 5), (fx0 + 12, bar_y + bar_h - 5)], fill=col_r)
    else:
        draw_outlined_text(d, (rx0 - bar_w // 2 + 8, bar_y + bar_h // 2), "BURST!", F_HUD_SM, (255, 230, 90, 255), stroke=4, anchor="mm")
    draw_outlined_text(d, (rx0 - 6, bar_y - 22), "DRANZER S", F_HUD_NAME, (255, 220, 195, 255), stroke=5, anchor="rm")

    # Center VS Badge
    d.polygon([(W // 2 - 44, bar_y - 12), (W // 2 + 44, bar_y - 12), (W // 2 + 34, bar_y + bar_h + 12), (W // 2 - 34, bar_y + bar_h + 12)], fill=(15, 20, 42, 235), outline=(255, 224, 90, 255), width=3)
    draw_outlined_text(d, (W // 2, bar_y + bar_h // 2), "VS", F_HUD_NAME, (255, 235, 110, 255), stroke=4, anchor="mm")

    # --- 2. Shot-Specific Anime Callouts & Stamps ---
    # Launch Countdown (shot01)
    if sid == "shot01":
        if 1 <= lf <= 7:
            draw_outlined_text(d, (W // 2, 310), "3", F_COUNT, (255, 248, 220, 255), stroke=10)
        elif 8 <= lf <= 14:
            draw_outlined_text(d, (W // 2, 310), "2", F_COUNT, (255, 235, 120, 255), stroke=10)
        elif 15 <= lf <= 18:
            draw_outlined_text(d, (W // 2, 310), "1", F_COUNT, (255, 155, 50, 255), stroke=10)
        elif 19 <= lf <= 42:
            pop = 1.0 + 0.12 * max(0.0, 1.0 - (lf - 19) / 6.0)
            draw_outlined_text(d, (W // 2, 310), "GO SHOOT!!", load_font(FONT_BLACK, int(92 * pop)), (90, 242, 255, 255), stroke=9)

    # Clash Hit Popups
    elif sid == "shot04" and 24 <= lf <= 46:
        draw_outlined_text(d, (W // 2, 290), "CLASH!!", F_CALLOUT, (255, 235, 95, 255), stroke=8)
    elif sid == "shot05":
        if 22 <= lf <= 38:
            draw_outlined_text(d, (260, 285), "2 HITS!", F_CALLOUT, (95, 240, 255, 255), stroke=8)
        elif 50 <= lf <= 68:
            draw_outlined_text(d, (W - 260, 285), "3 HITS!!", F_CALLOUT, (255, 145, 55, 255), stroke=8)

    # BURST FINISH!! Giant Stamp (shot06 f46..85)
    elif sid == "shot06" and lf >= 46:
        dt_b = lf - 46
        jit_x = random.Random(lf).randint(-8, 8) if dt_b < 8 else 0
        jit_y = random.Random(lf + 9).randint(-8, 8) if dt_b < 8 else 0
        sc_t = 1.0 + 0.25 * max(0.0, 1.0 - dt_b / 6.0)
        f_b = load_font(FONT_BLACK, int(96 * sc_t))
        # Dark slanted banner backing
        d.polygon([(0, 220), (W, 185), (W, 355), (0, 390)], fill=(12, 10, 26, 175))
        draw_outlined_text(d, (W // 2 + jit_x, 285 + jit_y), "BURST FINISH!!", f_b, (255, 228, 70, 255), outline=(220, 25, 35, 255), stroke=10)

    # WINNER Banner (shot08)
    elif sid == "shot08":
        u_w = min(1.0, lf / 12.0)
        a_w = int(245 * u_w)
        d.polygon([(60, 215), (W - 60, 215), (W - 90, 355), (30, 355)], fill=(10, 18, 42, int(215 * u_w)), outline=(65, 232, 255, a_w), width=4)
        draw_outlined_text(d, (W // 2, 265), "WINNER: DRAGOON S", load_font(FONT_BLACK, 58), (255, 238, 105, a_w), stroke=7)
        draw_outlined_text(d, (W // 2, 322), "BURST FINISH  •  2 PTS", F_WINNER_SUB, (125, 245, 255, a_w), stroke=5)

    # --- 3. Crisp Anime Subtitles (JP micro-tag + English Main Sub) ---
    for ts_0, ts_1, en_txt, jp_txt in SUBTITLES:
        if ts_0 <= t_sec <= ts_1:
            # Subtle dark pill at bottom for 100% legibility
            d.rounded_rectangle([70, 1650, W - 70, 1795], radius=18, fill=(8, 12, 26, 175), outline=(70, 220, 255, 110), width=2)
            draw_outlined_text(d, (W // 2, 1688), jp_txt, F_SUB_JP, (165, 238, 255, 245), stroke=4)
            draw_outlined_text(d, (W // 2, 1748), en_txt, F_SUB_EN, (255, 255, 255, 255), stroke=7)
            break

    return Image.alpha_composite(comp_rgb.convert("RGBA"), overlay).convert("RGB")


def compose_v6_frame(base_path, out_path, fm, trail_d, trail_r):
    # First run v5 sharp VFX compositor into an in-memory / temp PNG or reuse v5 logic directly
    tmp_v5 = out_path + ".tmp_v5.png"
    v5.compose_frame(base_path, tmp_v5, fm, trail_d, trail_r)
    comp_rgb = Image.open(tmp_v5).convert("RGB")
    os.remove(tmp_v5)

    gf = fm["global_frame"]
    sid = fm["shot_id"]
    lf = fm["local_frame"]

    comp_rgb = draw_stadium_atmosphere(comp_rgb, gf, sid, lf)
    comp_rgb = apply_bitbeasts(comp_rgb, fm, gf, sid, lf)
    comp_rgb = draw_anime_hud_and_subs(comp_rgb, gf, sid, lf)
    comp_rgb.save(out_path, "PNG")


def run_sample():
    # Pick 6 representative frames across the full battle from existing clean frames (frames_v2_clean)
    # gf: 20 (shot01 launch+GO SHOOT), 155 (shot03 Seiryuu), 214 (shot04 clash), 372 (shot06 gridlock spirits), 378 (shot06 BURST FINISH!), 510 (shot08 WINNER)
    sample_gfs = [20, 155, 214, 372, 378, 510]
    in_dir = os.path.join(ROOT, "50_render", "frames_v2_clean")
    out_dir = os.path.join(ROOT, "50_render", "v6_sample")
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(ROOT, "50_render", "v2_clean_meta.json")) as fp:
        meta = json.load(fp)

    by_gf = {}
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
        by_gf[fm["global_frame"]] = (fm, list(trail_d), list(trail_r))

    for idx, gf in enumerate(sample_gfs):
        fm, td, tr = by_gf[gf]
        compose_v6_frame(
            os.path.join(in_dir, f"frame_{gf:04d}.png"),
            os.path.join(out_dir, f"v6s_{idx:02d}.png"),
            fm, td, tr,
        )

    sheet = os.path.join(ROOT, "50_render", "v6_sample_sheet.png")
    subprocess.run([
        "ffmpeg", "-y", "-i", os.path.join(out_dir, "v6s_%02d.png"),
        "-filter_complex", "scale=540:960,tile=3x2", "-update", "1", "-frames:v", "1", sheet,
    ], check=True)
    print("@@JSON@@ " + json.dumps({"ok": True, "sheet": sheet}))


def run_full():
    in_dir = os.path.join(ROOT, "50_render", "frames_v2_clean")
    out_dir = os.path.join(ROOT, "50_render", "frames_v6_comp")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(ROOT, "50_render", "v2_clean_meta.json")) as fp:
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
        compose_v6_frame(
            os.path.join(in_dir, f"frame_{gf:04d}.png"),
            os.path.join(out_dir, f"frame_{gf:04d}.png"),
            fm, trail_d, trail_r,
        )

    audio_wav = os.path.join(ROOT, "50_render", "audio_v6.wav")
    mp4_master = os.path.join(ROOT, "50_render", "beyblade_battle_v6.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", "beyblade_battle_v6_discord.mp4")

    vf_post = (
        "unsharp=5:5:0.55:5:5:0.0,"
        "split[orig][b];"
        "[b]eq=brightness=-0.16:contrast=1.42,gblur=sigma=8[gl];"
        "[orig][gl]blend=all_mode=screen:all_opacity=0.14,"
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

    subprocess.run(["cp", mp4_master, os.path.expanduser("~/Downloads/beyblade_battle_v6.mp4")], check=True)

    print("@@JSON@@ " + json.dumps({
        "ok": True,
        "frames": len(meta),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "mp4_master": mp4_master,
        "mp4_discord": mp4_discord,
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
