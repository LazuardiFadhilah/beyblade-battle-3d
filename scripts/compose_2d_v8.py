"""v8 Organic Cinema Compositor:
- ZERO circular rings (no spin_arcs, no landing ellipse rings, no shockwave ellipses)
- Directional wind-shear streaks trailing tangentially behind fast-moving blades
- Realistic touchdown friction sparks (shot01 f66..74) instead of ring circles
- Clash FX: soft arena surface illumination flash + horizontal anamorphic lens streak +
  ground-bouncing metal sparks + jagged lightning + 4-point star flare (NO circles!)
- Clean cinema letterbox, minimal drop-shadow subtitles, 35mm grain, synced audio_v7.wav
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
import compose_2d_v7 as v7  # noqa: E402

W, H = 1080, 1920


def draw_soft_glow_dot(draw, cx, cy, rad, rgba):
    """Feathered concentric radial glow (zero hard ring edges)."""
    r_rgb = rgba[:3]
    a_max = rgba[3]
    for step in (1.0, 0.65, 0.35):
        rr = rad * step
        aa = int(a_max * (0.28 if step == 1.0 else 0.45 if step == 0.65 else 0.70))
        draw.ellipse([cx - rr, cy - rr * 0.65, cx + rr, cy + rr * 0.65], fill=(*r_rgb, aa))


def draw_directional_wind_streaks(glow_draw, core_draw, trail, outer_rgb, core_rgb, intensity=1.0):
    """Subtle aerodynamic air-shear streaks trailing behind moving blade (non-circular)."""
    if len(trail) < 3 or intensity <= 0.05:
        return
    p_now = trail[-1]
    p_prev = trail[-3]
    if not p_now[3] or not p_prev[3]:
        return
    vx = p_now[0] - p_prev[0]
    vy = p_now[1] - p_prev[1]
    spd = math.hypot(vx, vy)
    if spd < 6.0:
        return
    ux, uy = vx / spd, vy / spd
    nx, ny = -uy, ux
    rad = max(24.0, p_now[2])

    # Two asymmetric tangential air-shear blades peeling off the sides of the Beyblade
    for side, len_m, off_m in ((-1.0, 1.35, 0.72), (1.0, 1.05, 0.85)):
        bx = p_now[0] + nx * rad * off_m * side
        by = p_now[1] + ny * rad * off_m * side
        streak_len = min(210.0, max(55.0, spd * 2.6)) * len_m * intensity
        tx = bx - ux * streak_len
        ty = by - uy * streak_len
        v5.draw_dagger_needle(
            glow_draw, tx, ty, bx, by,
            3.8 * intensity, (*outer_rgb, int(135 * intensity)), bulge_t=0.82
        )
        v5.draw_dagger_needle(
            core_draw, tx + ux * streak_len * 0.25, ty + uy * streak_len * 0.25, bx, by,
            1.4 * intensity, (*core_rgb, int(195 * intensity)), bulge_t=0.85
        )


def draw_touchdown_sparks(glow_draw, core_draw, blade_pt, dt, col_rgb, seed):
    """Crisp outward friction sparks spraying along the dish surface on touchdown (no vertical rods, no rings)."""
    if not blade_pt[3]:
        return
    px, py, rad, _ = blade_pt
    rng = random.Random(seed)
    fade = max(0.0, 1.0 - dt / 8.0)
    if fade <= 0.05:
        return
    draw_soft_glow_dot(glow_draw, px, py + rad * 0.18, rad * 1.6, (*col_rgb, int(115 * fade)))
    for i in range(14):
        side = -1.0 if i % 2 == 0 else 1.0
        ang = (0.0 if side > 0 else math.pi) + rng.uniform(-0.48, 0.48)
        spd = rng.uniform(35.0, 82.0)
        travel = spd * (dt + 0.7) * 0.65
        grav = 1.2 * (dt * dt)
        x1 = px + math.cos(ang) * travel
        y1 = py + rad * 0.22 + math.sin(ang) * travel * 0.40 + grav
        ln = max(24.0, spd * 1.15 * fade)
        x0 = x1 - math.cos(ang) * ln
        y0 = y1 - math.sin(ang) * ln * 0.40
        v5.draw_dagger_needle(glow_draw, x0, y0, x1, y1, 4.4 * fade, (*col_rgb, int(235 * fade)), bulge_t=0.76)
        v5.draw_dagger_needle(core_draw, x0, y0, x1, y1, 1.9 * fade, (255, 252, 230, int(250 * fade)), bulge_t=0.78)


def draw_organic_clash_fx(glow_draw, core_draw, cx, cy, dt, dur, power, seed):
    """Ring-free anime clash FX:
    1. Soft arena illumination glow + anamorphic horizontal lens streak
    2. Ground-bouncing directional metal spark daggers
    3. Jagged anime lightning bolts
    4. Razor 4-point diamond star-flare on impact peak
    """
    u = dt / max(1.0, dur - 1.0)
    rng = random.Random(seed)

    # 1. Soft diffuse arena glow (feathered gradient, zero hard ring edge!)
    if dt <= 10:
        g_fade = max(0.0, 1.0 - dt / 10.0)
        draw_soft_glow_dot(glow_draw, cx, cy, 260.0 * power, (110, 225, 255, int(135 * g_fade)))
        draw_soft_glow_dot(glow_draw, cx, cy, 140.0 * power, (255, 195, 110, int(165 * g_fade)))

    # Horizontal anamorphic cinema lens streak (first 4 frames)
    if dt <= 4:
        lf_fade = 1.0 - dt / 4.5
        half_w = 540.0 * power * (1.0 - dt * 0.12)
        v5.draw_dagger_needle(glow_draw, cx - half_w, cy, cx + half_w, cy, 11.0 * power * lf_fade, (110, 238, 255, int(190 * lf_fade)), bulge_t=0.5)
        v5.draw_dagger_needle(core_draw, cx - half_w * 0.72, cy, cx + half_w * 0.72, cy, 3.8 * power * lf_fade, (255, 255, 255, int(240 * lf_fade)), bulge_t=0.5)

    # 2. Ground-bouncing directional metal spark daggers
    n_sparks = int(62 * power)
    for i in range(n_sparks):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(22.0, 86.0) * power
        drag = 0.87
        travel = spd * (1.0 - drag ** (dt + 1.0)) / (1.0 - drag)
        vel_now = spd * (drag ** dt)
        grav_y = 1.70 * (dt * dt)
        # Simulated stadium floor bounce for low-angle sparks
        raw_y = math.sin(ang) * travel * 0.65 + grav_y
        if raw_y > 140.0:
            raw_y = 140.0 - (raw_y - 140.0) * 0.45
        x1 = cx + math.cos(ang) * travel
        y1 = cy + raw_y
        streak_len = max(16.0, vel_now * 1.95)
        x0 = x1 - math.cos(ang) * streak_len
        y0 = y1 - math.sin(ang) * streak_len * 0.65 - 2.5 * dt * 0.25

        fade = max(0.0, 1.0 - (u ** 1.45))
        if fade < 0.06:
            continue
        col_sp = (85, 238, 255) if i % 4 == 0 else (255, 130, 28)
        hw = max(1.6, 5.2 * fade)
        v5.draw_dagger_needle(glow_draw, x0, y0, x1, y1, hw, (*col_sp, int(235 * fade)), bulge_t=0.76)
        v5.draw_dagger_needle(core_draw, x0, y0, x1, y1, hw * 0.40, (255, 254, 235, int(250 * fade)), bulge_t=0.78)

    # 3. Tapered jagged anime lightning bolts
    if dt <= 8:
        bolt_rng = random.Random(seed * 31 + dt)
        a_b = int(245 * (1.0 - dt / 9.0))
        for b in range(int(7 * power)):
            ang = bolt_rng.uniform(0.0, 2.0 * math.pi)
            length = bolt_rng.uniform(155.0, 365.0) * power
            pts = [(cx, cy)]
            segs = 7
            nx, ny = -math.sin(ang), math.cos(ang)
            for s in range(1, segs + 1):
                t = s / segs
                jit = bolt_rng.uniform(-44.0, 44.0) * math.sin(math.pi * t)
                pts.append((cx + math.cos(ang) * length * t + nx * jit, cy + math.sin(ang) * length * t * 0.72 + ny * jit))
            col_b = (95, 240, 255) if b % 2 == 0 else (255, 225, 95)
            v5.draw_jagged_lightning_poly(glow_draw, core_draw, pts, 6.0 * power, 0.4, (*col_b, a_b), (255, 255, 255, a_b))

    # 4. Crisp 4-point diamond star-flare on impact peak (first 3 frames)
    if dt <= 2:
        sc_f = (1.0 - dt * 0.25) * power
        fl_a = int(245 * (1.0 - dt * 0.28))
        hx = 480.0 * sc_f
        vy = 205.0 * sc_f
        dx = 140.0 * sc_f
        dy = 65.0 * sc_f
        v5.draw_dagger_needle(glow_draw, cx - hx, cy, cx + hx, cy, 18.0 * sc_f, (110, 240, 255, fl_a), 0.5)
        v5.draw_dagger_needle(glow_draw, cx, cy - vy, cx, cy + vy, 15.0 * sc_f, (110, 240, 255, fl_a), 0.5)
        v5.draw_dagger_needle(glow_draw, cx - dx, cy - dy, cx + dx, cy + dy, 8.5 * sc_f, (255, 230, 120, fl_a), 0.5)
        v5.draw_dagger_needle(glow_draw, cx - dx, cy + dy, cx + dx, cy - dy, 8.5 * sc_f, (255, 230, 120, fl_a), 0.5)
        v5.draw_dagger_needle(core_draw, cx - hx * 0.75, cy, cx + hx * 0.75, cy, 6.5 * sc_f, (255, 255, 255, fl_a), 0.5)
        v5.draw_dagger_needle(core_draw, cx, cy - vy * 0.75, cx, cy + vy * 0.75, 5.5 * sc_f, (255, 255, 255, fl_a), 0.5)


def compose_v8_frame(base_path, out_path, fm, trail_d, trail_r):
    base = Image.open(base_path).convert("RGBA")
    sid = fm["shot_id"]
    lf = fm["local_frame"]
    gf = fm["global_frame"]

    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    core_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)
    core_draw = ImageDraw.Draw(core_layer)

    # Subtle slim light-streak trails + aerodynamic wind shear (ZERO circular spin arcs, NO vertical launch rods!)
    spin_d = 1.0
    spin_r = 1.0
    if sid == "shot01" and lf <= 70:
        spin_d = spin_r = 0.0
    elif sid == "shot06" and lf >= 43:
        spin_r = 0.0
    elif sid in ("shot07", "shot08"):
        spin_r = 0.0

    if spin_d > 0.05:
        v5.draw_motion_trail(glow_draw, core_draw, trail_d, (30, 175, 255), (230, 252, 255), max_w=9.5)
        draw_directional_wind_streaks(glow_draw, core_draw, trail_d, (55, 220, 255), (240, 254, 255), spin_d)
    if spin_r > 0.05:
        v5.draw_motion_trail(glow_draw, core_draw, trail_r, (255, 80, 24), (255, 242, 185), max_w=9.5)
        draw_directional_wind_streaks(glow_draw, core_draw, trail_r, (255, 105, 32), (255, 248, 200), spin_r)

    # Touchdown friction sparks on shot01 f66..74 (NO ring circles!)
    if sid == "shot01" and 66 <= lf <= 74:
        dt_l = lf - 66
        draw_touchdown_sparks(glow_draw, core_draw, fm["dragoon"], dt_l, (85, 238, 255), seed=101 + lf)
        draw_touchdown_sparks(glow_draw, core_draw, fm["dranzer"], dt_l, (255, 120, 32), seed=202 + lf)

    # Organic Clash VFX (NO shockwave ellipses!)
    is_impact_now = False
    ca_shift = 0
    zoom_punch = 1.0
    for fc, dur, power, do_impact_bw in v7.CLASH_EVENTS_V7.get(sid, []):
        if fc <= lf < fc + dur:
            dt = lf - fc
            cxy = fm["clash_xy"] or [W * 0.5, H * 0.5]
            draw_organic_clash_fx(glow_draw, core_draw, cxy[0], cxy[1], dt, dur, power, seed=fc * 100 + int(power * 10))
            if dt == 0 and do_impact_bw:
                is_impact_now = True
            if dt <= 2 and do_impact_bw:
                ca_shift = int(8 * (1.0 - dt * 0.35))
            if dt <= 4 and do_impact_bw:
                zoom_punch = 1.0 + 0.048 * (1.0 - dt / 4.0) * power

    # Shatter embers on flying Dranzer parts (shot06 f44..66) + subtle sparks (shot07)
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
                v5.draw_dagger_needle(glow_draw, x0, y0, x1, y1, 4.8 * (0.4 + 0.6 * fade_p), (*col_e, int(235 * fade_p)), 0.72)
                v5.draw_dagger_needle(core_draw, x0, y0, x1, y1, 1.8 * (0.4 + 0.6 * fade_p), (255, 252, 225, int(248 * fade_p)), 0.75)
    elif sid == "shot07" and parts_2d:
        for p_idx, pname in enumerate(("AttackRing", "WeightDisk", "BladeBase")):
            pxy = parts_2d.get(pname)
            if pxy and pxy[2] and ((lf + p_idx * 9) % 14) in (0, 1, 2):
                rng_e = random.Random(lf * 13 + p_idx)
                pts = [(pxy[0], pxy[1])]
                for _ in range(5):
                    pts.append((pts[-1][0] + rng_e.uniform(-40, 40), pts[-1][1] + rng_e.uniform(-30, 22)))
                v5.draw_jagged_lightning_poly(glow_draw, core_draw, pts, 4.0, 0.3, (80, 240, 255, 235), (255, 255, 255, 250))

    if is_impact_now:
        base = v5.apply_impact_frame_grade(base)
    elif ca_shift > 0:
        base = v5.apply_chromatic_shift(base, ca_shift)

    sl_int = 0.0
    if sid == "shot03" and lf >= 14:
        sl_int = 0.75
    elif sid == "shot04" and 14 <= lf <= 40:
        sl_int = 0.85
    elif sid == "shot05" and any(abs(lf - fc) <= 10 for fc, _, _, _ in v7.CLASH_EVENTS_V7["shot05"]):
        sl_int = 0.80
    elif sid == "shot06" and 14 <= lf <= 66:
        sl_int = 0.90

    comp = base.convert("RGB")
    if sl_int > 0.05:
        sl_img = v5.draw_speed_lines_layer(gf, sl_int)
        comp = Image.alpha_composite(comp.convert("RGBA"), sl_img).convert("RGB")

    glow_tight = glow_layer.filter(ImageFilter.GaussianBlur(5.0))
    glow_rgb = Image.composite(glow_tight.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), glow_tight.split()[3])
    comp = ImageChops.screen(comp, glow_rgb)
    comp = Image.alpha_composite(comp.convert("RGBA"), core_layer).convert("RGB")

    if zoom_punch > 1.002:
        zw, zh = int(W / zoom_punch), int(H / zoom_punch)
        x0, y0 = (W - zw) // 2, (H - zh) // 2
        comp = comp.crop((x0, y0, x0 + zw, y0 + zh)).resize((W, H), Image.Resampling.BICUBIC)

    comp = v7.draw_cinema_atmosphere(comp, gf, sid, lf)

    # Minimal Cinematic Typography Overlay
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.rectangle([0, 0, W, 86], fill=(4, 6, 12, 235))
    d.rectangle([0, H - 86, W, H], fill=(4, 6, 12, 235))

    if sid == "shot01" and 2 <= lf <= 58:
        if lf <= 14:
            v7.draw_clean_shadow_text(d, (W // 2, H // 2 - 40), "3", v7.F_COUNT, (255, 255, 255, 235), stroke=6)
        elif lf <= 27:
            v7.draw_clean_shadow_text(d, (W // 2, H // 2 - 40), "2", v7.F_COUNT, (255, 255, 255, 235), stroke=6)
        elif lf <= 40:
            v7.draw_clean_shadow_text(d, (W // 2, H // 2 - 40), "1", v7.F_COUNT, (255, 225, 110, 245), stroke=6)
        else:
            v7.draw_clean_shadow_text(d, (W // 2, H // 2 - 40), "GO SHOOT!!", v7.load_font(v7.FONT_BLACK, 88), (110, 242, 255, 250), stroke=6)
    elif sid == "shot08" and lf >= 10:
        u_e = min(1.0, (lf - 10) / 14.0)
        a_e = int(245 * u_e)
        v7.draw_clean_shadow_text(d, (W // 2, 1525), "BURST FINISH", v7.F_TITLE, (255, 235, 110, a_e), stroke=5)
        v7.draw_clean_shadow_text(d, (W // 2, 1580), "DRAGOON S WINS", v7.F_SUBTITLE_END, (215, 245, 255, a_e), stroke=3)

    t_sec = (gf - 1) / 30.0
    for ts_0, ts_1, en_txt in v7.SUBTITLES_V7:
        if ts_0 <= t_sec <= ts_1:
            v7.draw_clean_shadow_text(d, (W // 2, H - 148), en_txt, v7.F_SUB, (255, 255, 255, 255), stroke=5)
            break

    comp = Image.alpha_composite(comp.convert("RGBA"), ov).convert("RGB")
    comp = ImageEnhance.Contrast(comp).enhance(1.08)
    comp = ImageEnhance.Color(comp).enhance(1.12)
    comp.save(out_path, "PNG")


def run_sample():
    in_dir = os.path.join(ROOT, "50_render", "v7_clean_sample")
    out_dir = os.path.join(ROOT, "50_render", "v8_comp_sample")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(in_dir, "sample_meta.json")) as fp:
        meta = json.load(fp)
    gf_map = [24, 67, 187, 230, 388, 399, 475, 545]
    for idx, fm in enumerate(meta):
        fm["global_frame"] = gf_map[idx]
        compose_v8_frame(
            os.path.join(in_dir, f"clean_{idx:02d}.png"),
            os.path.join(out_dir, f"v8s_{idx:02d}.png"),
            fm, fm["trail_dragoon"], fm["trail_dranzer"],
        )
    sheet = os.path.join(ROOT, "50_render", "v8_sample_sheet.png")
    subprocess.run([
        "ffmpeg", "-y", "-i", os.path.join(out_dir, "v8s_%02d.png"),
        "-filter_complex", "scale=540:960,tile=4x2", "-update", "1", "-frames:v", "1", sheet,
    ], check=True)
    print("@@JSON@@ " + json.dumps({"ok": True, "sheet": sheet}))


def run_full():
    in_dir = os.path.join(ROOT, "50_render", "frames_v7_clean")
    out_dir = os.path.join(ROOT, "50_render", "frames_v8_comp")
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
        compose_v8_frame(
            os.path.join(in_dir, f"frame_{gf:04d}.png"),
            os.path.join(out_dir, f"frame_{gf:04d}.png"),
            fm, trail_d, trail_r,
        )

    audio_wav = os.path.join(ROOT, "50_render", "audio_v7.wav")
    mp4_master = os.path.join(ROOT, "50_render", "beyblade_battle_v8.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", "beyblade_battle_v8_discord.mp4")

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

    subprocess.run(["cp", mp4_master, os.path.expanduser("~/Downloads/beyblade_battle_v8.mp4")], check=True)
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
