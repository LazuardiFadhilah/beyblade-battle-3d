"""2D Sakuga Anime Compositor for Beyblade Battle v2 (Pillow + ffmpeg).

Takes Clean 3D motion-blurred frames + 2D screen coordinates (v2_clean_meta.json)
and composites:
  1. Smooth tapered Catmull-Rom 2D motion trails + spinning energy arcs
  2. Physics-driven 2D spark streaks + jagged anime lightning bolts
  3. Perspective-squashed concentric shockwave rings + anamorphic lens flare
  4. Soft radial vignette speed lines (smooth center falloff, zero harsh clipping)
  5. 1-frame high-contrast Sakuga impact flash + chromatic aberration RGB shift
  6. Screen-mode Gaussian Bloom + filmic anime color grade + synced sfx_v2.wav

Usage:
  python3 scripts/compose_2d_v2.py --mode sample
  python3 scripts/compose_2d_v2.py --mode full
"""
import argparse
import json
import math
import os
import random
import subprocess
import time
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920

CLASH_EVENTS = {
    "shot01": [],
    "shot02": [],
    "shot03": [],
    "shot04": [(24, 20, 1.05, True)],
    "shot05": [(22, 14, 0.95, True), (50, 14, 1.00, True)],
    "shot06": [(26, 16, 0.80, False), (45, 36, 1.85, True)],
    "shot07": [],
    "shot08": [],
}


def catmull_rom(pts, samples_per_seg=5):
    if len(pts) < 2:
        return pts
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out


def build_radial_mask():
    """Soft radial gradient mask: transparent in center (r<320), opaque at outer rim (r>720)."""
    mask = Image.new("L", (W, H), 0)
    # Draw concentric filled circles from outside in for fast pure-PIL gradient
    draw = ImageDraw.Draw(mask)
    cx, cy = W // 2, H // 2
    r_max = 1120
    for r in range(r_max, 300, -16):
        t = max(0.0, min(1.0, (r - 300) / 480.0))
        val = int(255 * (t ** 1.6))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=val)
    return mask.filter(ImageFilter.GaussianBlur(18))


RADIAL_MASK = build_radial_mask()


def draw_motion_trail(glow_draw, core_draw, trail_pts, outer_rgb, core_rgb, max_w=26.0):
    pts = [(p[0], p[1]) for p in trail_pts if p[3]]
    if len(pts) < 2:
        return
    # Skip if trail collapsed (blade stationary)
    dist = math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])
    if dist < 8.0:
        return
    smooth = catmull_rom(pts, 4)
    n = len(smooth) - 1
    for i in range(n):
        u = (i + 1) / n
        w_o = max(2, int(max_w * (u ** 1.4)))
        w_c = max(1, int(max_w * 0.36 * (u ** 1.6)))
        a_o = int(175 * (u ** 1.5))
        a_c = int(235 * (u ** 1.8))
        p0, p1 = smooth[i], smooth[i + 1]
        glow_draw.line([p0, p1], fill=(*outer_rgb, a_o), width=w_o)
        core_draw.line([p0, p1], fill=(*core_rgb, a_c), width=w_c)


def draw_spin_arcs(glow_draw, core_draw, blade_pt, frame_idx, dir_sign, outer_rgb, core_rgb, intensity=1.0):
    px, py, rad, vis = blade_pt
    if not vis or intensity <= 0.05:
        return
    base_ang = frame_idx * 34.0 * dir_sign
    for k, (r_mult, span, w_o, a_mult) in enumerate((
        (1.08, 125.0, 9, 0.85),
        (1.22, 95.0, 6, 0.65),
        (1.36, 70.0, 4, 0.45),
    )):
        r = rad * r_mult
        a0 = (base_ang + k * 135.0) % 360.0
        a1 = a0 + span
        bbox = [px - r, py - r, px + r, py + r]
        glow_draw.arc(bbox, start=a0, end=a1, fill=(*outer_rgb, int(190 * intensity * a_mult)), width=max(2, int(w_o * intensity)))
        core_draw.arc(bbox, start=a0 + 18, end=a1, fill=(*core_rgb, int(235 * intensity * a_mult)), width=max(1, int(w_o * 0.38)))


def draw_clash_fx(glow_draw, core_draw, cx, cy, dt, dur, power, seed):
    u = dt / max(1.0, dur - 1.0)
    rng = random.Random(seed)

    # 1. Perspective-squashed expanding concentric shockwaves
    r_sw = (35.0 + 440.0 * power * (1.0 - (1.0 - u) ** 2.4))
    a_sw = int(230 * (1.0 - u ** 1.4))
    if a_sw > 5:
        for rx, ry, col_o, w in (
            (r_sw, r_sw * 0.46, (100, 238, 255), int(14 * (1.0 - u * 0.6))),
            (r_sw * 0.78, r_sw * 0.36, (255, 224, 102), int(10 * (1.0 - u * 0.5))),
        ):
            bbox = [cx - rx, cy - ry, cx + rx, cy + ry]
            glow_draw.ellipse(bbox, outline=(*col_o, a_sw), width=max(2, w))
            core_draw.ellipse(bbox, outline=(255, 252, 235, min(255, int(a_sw * 1.1))), width=max(1, w // 3))

    # 2. Physics-driven flying spark streaks (drag + gravity)
    n_sparks = int(44 * power)
    for i in range(n_sparks):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(22.0, 72.0) * power
        drag = 0.87
        # Analytical integrated displacement with drag
        travel = spd * (1.0 - drag ** (dt + 1.0)) / (1.0 - drag)
        vel_now = spd * (drag ** dt)
        grav_y = 1.6 * (dt * dt)
        x1 = cx + math.cos(ang) * travel
        y1 = cy + math.sin(ang) * travel * 0.72 + grav_y
        streak_len = max(12.0, vel_now * 1.45)
        x0 = x1 - math.cos(ang) * streak_len
        y0 = y1 - math.sin(ang) * streak_len * 0.72 - 3.2 * dt * 0.3

        fade = max(0.0, 1.0 - (u ** 1.6))
        if fade < 0.05:
            continue
        col_sp = (95, 235, 255) if i % 4 == 0 else (255, 130, 35)
        glow_draw.line([(x0, y0), (x1, y1)], fill=(*col_sp, int(225 * fade)), width=max(2, int(8 * fade)))
        core_draw.line([(x0, y0), (x1, y1)], fill=(255, 252, 220, int(250 * fade)), width=max(1, int(3 * fade)))

    # 3. Jagged 2D anime lightning arcs (first 8 frames of clash)
    if dt <= 8:
        bolt_rng = random.Random(seed * 31 + dt)
        a_b = int(240 * (1.0 - dt / 9.0))
        for b in range(int(6 * power)):
            ang = bolt_rng.uniform(0.0, 2.0 * math.pi)
            length = bolt_rng.uniform(140.0, 320.0) * power
            pts = [(cx, cy)]
            segs = 6
            nx, ny = -math.sin(ang), math.cos(ang)
            for s in range(1, segs + 1):
                t = s / segs
                jit = bolt_rng.uniform(-34.0, 34.0) * math.sin(math.pi * t)
                pts.append((cx + math.cos(ang) * length * t + nx * jit, cy + math.sin(ang) * length * t * 0.75 + ny * jit))
            col_b = (115, 240, 255) if b % 2 == 0 else (255, 225, 110)
            glow_draw.line(pts, fill=(*col_b, a_b), width=7)
            core_draw.line(pts, fill=(255, 255, 255, a_b), width=2)

    # 3.5 Hand-drawn curved anime debris/energy arcs
    for d_i in range(int(6 * power)):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        curve_dir = 1.0 if d_i % 2 == 0 else -1.0
        r_arc = (60.0 + 260.0 * u) * power
        pts = []
        for s in range(5):
            st = s / 4.0
            a_s = ang + curve_dir * st * 0.48
            rr = r_arc * (0.65 + 0.45 * st)
            pts.append((cx + math.cos(a_s) * rr, cy + math.sin(a_s) * rr * 0.68))
        fade_d = max(0.0, 1.0 - (u ** 1.3))
        if fade_d > 0.08:
            glow_draw.line(pts, fill=(255, 215, 110, int(195 * fade_d)), width=5)
            core_draw.line(pts, fill=(255, 255, 240, int(220 * fade_d)), width=2)

    # 4. Anamorphic horizontal lens flare on first 3 frames
    if dt <= 2:
        fl_a = int(235 * (1.0 - dt * 0.32))
        span_x = 460.0 * power * (1.0 - dt * 0.2)
        glow_draw.line([(cx - span_x, cy), (cx + span_x, cy)], fill=(120, 235, 255, fl_a), width=26)
        core_draw.line([(cx - span_x * 0.85, cy), (cx + span_x * 0.85, cy)], fill=(255, 255, 255, fl_a), width=7)
        core_draw.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=(255, 255, 255, fl_a))


def draw_speed_lines_layer(frame_idx, intensity=1.0):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    rng = random.Random(1000 + frame_idx // 2)  # hold 2 frames for crisp anime cadence
    cx, cy = W * 0.5, H * 0.5
    for _ in range(72):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        r_in = rng.uniform(320.0, 620.0)
        r_out = 1280.0
        w = rng.randint(2, 6)
        a = int(rng.randint(110, 210) * intensity)
        x0, y0 = cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in
        x1, y1 = cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out
        draw.line([(x0, y0), (x1, y1)], fill=(235, 248, 255, a), width=w)
    # Apply smooth radial mask so lines fade cleanly toward center
    r_ch, g_ch, b_ch, a_ch = layer.split()
    masked_a = ImageChops.multiply(a_ch, RADIAL_MASK)
    return Image.merge("RGBA", (r_ch, g_ch, b_ch, masked_a))


def apply_impact_frame_grade(img, cx, cy):
    """Stylish 1-frame high-contrast Sakuga anime impact punch (keeps silhouette readable)."""
    rgb = img.convert("RGB")
    gray = ImageOps.grayscale(rgb)
    # High-contrast threshold curve while retaining mid-gray ink tones
    lut = [int(255 * ((i / 255.0) ** 2.2)) if i < 155 else 255 for i in range(256)]
    bw = gray.point(lut).convert("RGB")
    # Tint subtle cyan-ink + blend 72% over base so forms stay legible
    tint = Image.new("RGB", (W, H), (225, 248, 255))
    bw_tinted = ImageChops.multiply(bw, tint)
    blended = Image.blend(rgb, bw_tinted, 0.72).convert("RGBA")
    return blended


def apply_chromatic_shift(img, shift_px=6):
    rgb = img.convert("RGB")
    r, g, b = rgb.split()
    r = ImageChops.offset(r, shift_px, 0)
    b = ImageChops.offset(b, -shift_px, 0)
    return Image.merge("RGB", (r, g, b)).convert("RGBA")


def compose_frame(base_path, out_path, fm, trail_d, trail_r):
    base = Image.open(base_path).convert("RGBA")
    sid = fm["shot_id"]
    lf = fm["local_frame"]
    gf = fm["global_frame"]

    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    core_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)
    core_draw = ImageDraw.Draw(core_layer)

    # 1. Spin intensity factor per shot
    spin_d = 1.0
    spin_r = 1.0
    if sid == "shot01" and lf < 18:
        spin_d = spin_r = 0.0
    elif sid == "shot06" and lf >= 45:
        spin_r = 0.0
    elif sid in ("shot07", "shot08"):
        spin_r = 0.0

    # 2. 2D Catmull-Rom motion trails + spin arcs
    if spin_d > 0.05:
        draw_motion_trail(glow_draw, core_draw, trail_d, (35, 165, 255), (220, 252, 255), max_w=24.0)
        draw_spin_arcs(glow_draw, core_draw, fm["dragoon"], gf, -1.0, (46, 232, 255), (235, 252, 255), spin_d)
    if spin_r > 0.05:
        draw_motion_trail(glow_draw, core_draw, trail_r, (255, 78, 28), (255, 240, 170), max_w=24.0)
        draw_spin_arcs(glow_draw, core_draw, fm["dranzer"], gf, 1.0, (255, 95, 32), (255, 244, 185), spin_r)

    # 3. Landing dust/spark ring on shot01 f18..25 at each blade's own coordinates
    if sid == "shot01" and 18 <= lf <= 26:
        dt_l = lf - 18
        for b_pt, col_l in ((fm["dragoon"], (95, 235, 255)), (fm["dranzer"], (255, 130, 45))):
            if b_pt[3]:
                u_l = dt_l / 8.0
                rx = 30.0 + 115.0 * (1.0 - (1.0 - u_l) ** 2.0)
                ry = rx * 0.45
                a_l = int(210 * (1.0 - u_l))
                glow_draw.ellipse([b_pt[0] - rx, b_pt[1] - ry, b_pt[0] + rx, b_pt[1] + ry], outline=(*col_l, a_l), width=6)
                core_draw.ellipse([b_pt[0] - rx, b_pt[1] - ry, b_pt[0] + rx, b_pt[1] + ry], outline=(255, 255, 240, a_l), width=2)

    # 3b. Clash VFX & Impact Flash
    is_impact_now = False
    ca_shift = 0
    zoom_punch = 1.0
    for fc, dur, power, do_impact_bw in CLASH_EVENTS.get(sid, []):
        if fc <= lf < fc + dur:
            dt = lf - fc
            cxy = fm["clash_xy"] or [W * 0.5, H * 0.5]
            draw_clash_fx(glow_draw, core_draw, cxy[0], cxy[1], dt, dur, power, seed=fc * 100 + int(power * 10))
            if dt == 0 and do_impact_bw:
                is_impact_now = True
            if dt <= 2 and do_impact_bw:
                ca_shift = int(7 * (1.0 - dt * 0.35))
            if dt <= 4 and do_impact_bw:
                zoom_punch = 1.0 + 0.045 * (1.0 - dt / 4.0) * power

    # 3c. Flying shatter embers from each burst part (shot06 f46..68) + wreckage crackles (shot07)
    parts_2d = fm.get("dranzer_parts") or {}
    if sid == "shot06" and 46 <= lf <= 68 and parts_2d:
        rng_p = random.Random(gf * 17)
        fade_p = 1.0 - (lf - 46) / 23.0
        for pname, pxy in parts_2d.items():
            if not pxy[2]:
                continue
            for _ in range(4):
                ang = rng_p.uniform(0.0, 2.0 * math.pi)
                ln = rng_p.uniform(18.0, 48.0) * fade_p
                x0, y0 = pxy[0], pxy[1]
                x1, y1 = x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln
                glow_draw.line([(x0, y0), (x1, y1)], fill=(255, 145, 45, int(210 * fade_p)), width=5)
                core_draw.line([(x0, y0), (x1, y1)], fill=(255, 250, 220, int(235 * fade_p)), width=2)
    elif sid == "shot07" and parts_2d:
        # Subtle residual electric crackle flickering on broken parts
        for p_idx, pname in enumerate(("AttackRing", "WeightDisk", "BladeBase")):
            pxy = parts_2d.get(pname)
            if pxy and pxy[2] and ((lf + p_idx * 9) % 19) in (0, 1, 2):
                rng_e = random.Random(lf * 13 + p_idx)
                pts = [(pxy[0], pxy[1])]
                for s in range(3):
                    pts.append((pts[-1][0] + rng_e.uniform(-28, 28), pts[-1][1] + rng_e.uniform(-22, 18)))
                glow_draw.line(pts, fill=(100, 235, 255, 210), width=5)
                core_draw.line(pts, fill=(255, 255, 255, 240), width=2)

    # Optional Sakuga 1-frame B&W punch under the glow/sparks
    if is_impact_now:
        cxy = fm["clash_xy"] or [W * 0.5, H * 0.5]
        base = apply_impact_frame_grade(base, cxy[0], cxy[1])
    elif ca_shift > 0:
        base = apply_chromatic_shift(base, ca_shift)

    # 4. Peripheral radial speed lines
    sl_int = 0.0
    if sid == "shot03" and lf >= 16:
        sl_int = 0.75
    elif sid == "shot04" and 14 <= lf <= 40:
        sl_int = 0.90
    elif sid == "shot05" and any(abs(lf - fc) <= 10 for fc, _, _, _ in CLASH_EVENTS["shot05"]):
        sl_int = 0.85
    elif sid == "shot06" and 12 <= lf <= 66:
        sl_int = 1.00

    # Composite layers: base -> speed_lines -> blurred glow (Screen) -> sharp core (Screen)
    comp = base.convert("RGB")
    if sl_int > 0.05:
        sl_img = draw_speed_lines_layer(gf, sl_int)
        comp = Image.alpha_composite(comp.convert("RGBA"), sl_img).convert("RGB")

    glow_blurred = glow_layer.filter(ImageFilter.GaussianBlur(14))
    glow_rgb = Image.composite(glow_blurred.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), glow_blurred.split()[3])
    core_blurred = core_layer.filter(ImageFilter.GaussianBlur(1.5))
    core_rgb = Image.composite(core_blurred.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), core_blurred.split()[3])

    comp = ImageChops.screen(comp, glow_rgb)
    comp = ImageChops.screen(comp, core_rgb)

    # Subtle anime saturation/contrast polish + impact zoom-punch
    if zoom_punch > 1.002:
        zw, zh = int(W / zoom_punch), int(H / zoom_punch)
        x0 = (W - zw) // 2
        y0 = (H - zh) // 2
        comp = comp.crop((x0, y0, x0 + zw, y0 + zh)).resize((W, H), Image.Resampling.BICUBIC)
    comp = ImageEnhance.Contrast(comp).enhance(1.06)
    comp = ImageEnhance.Color(comp).enhance(1.12)
    comp.save(out_path, "PNG")


def run_sample(sub_in="v2_clean_sample", sub_out="v2_comp_sample", sheet_name="v2_comp_sample_sheet.png", tile="3x2"):
    in_dir = os.path.join(ROOT, "50_render", sub_in)
    out_dir = os.path.join(ROOT, "50_render", sub_out)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(in_dir, "sample_meta.json")) as fp:
        meta = json.load(fp)

    for idx, fm in enumerate(meta):
        in_png = os.path.join(in_dir, f"clean_{idx:02d}.png")
        out_png = os.path.join(out_dir, f"comp_{idx:02d}.png")
        compose_frame(in_png, out_png, fm, fm["trail_dragoon"], fm["trail_dranzer"])

    sheet = os.path.join(ROOT, "50_render", sheet_name)
    subprocess.run([
        "ffmpeg", "-y", "-i", os.path.join(out_dir, "comp_%02d.png"),
        "-filter_complex", f"scale=540:960,tile={tile}", "-update", "1", "-frames:v", "1", sheet
    ], check=True)
    print("@@JSON@@ " + json.dumps({"ok": True, "sheet": sheet}))


def run_full(min_global=1, audio_wav=None, out_prefix="beyblade_battle_v4"):
    in_dir = os.path.join(ROOT, "50_render", "frames_v2_clean")
    out_dir = os.path.join(ROOT, "50_render", "frames_v2_comp")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(ROOT, "50_render", "v2_clean_meta.json")) as fp:
        meta = json.load(fp)

    t0 = time.perf_counter()
    trail_d, trail_r = [], []
    prev_sid = None
    rendered = 0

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
        if gf < min_global:
            continue
        in_png = os.path.join(in_dir, f"frame_{gf:04d}.png")
        out_png = os.path.join(out_dir, f"frame_{gf:04d}.png")
        compose_frame(in_png, out_png, fm, trail_d, trail_r)
        rendered += 1

    sfx_wav = audio_wav or os.path.join(ROOT, "50_render", "audio_v4.wav")
    mp4_master = os.path.join(ROOT, "50_render", f"{out_prefix}.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", f"{out_prefix}_discord.mp4")

    vf_bloom = (
        "split[orig][b];"
        "[b]eq=brightness=-0.12:contrast=1.35,gblur=sigma=18[gl];"
        "[orig][gl]blend=all_mode=screen:all_opacity=0.30,"
        "vignette=angle=PI/6"
    )
    subprocess.run([
        "ffmpeg", "-y", "-framerate", "30",
        "-i", os.path.join(out_dir, "frame_%04d.png"),
        "-i", sfx_wav,
        "-vf", vf_bloom,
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

    subprocess.run(["cp", mp4_master, os.path.expanduser(f"~/Downloads/{out_prefix}.mp4")], check=True)

    print("@@JSON@@ " + json.dumps({
        "ok": True,
        "composited_frames": rendered,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "mp4_master": mp4_master,
        "mp4_discord": mp4_discord,
    }))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sample", "burst_sample", "full"], default="sample")
    ap.add_argument("--min-global", type=int, default=1)
    ap.add_argument("--audio-wav", default=None)
    ap.add_argument("--out-prefix", default="beyblade_battle_v4")
    args = ap.parse_args()
    if args.mode == "sample":
        run_sample()
    elif args.mode == "burst_sample":
        run_sample("v2_burst_sample", "v2_burst_comp_sample", "v2_burst_sample_sheet.png", "2x2")
    else:
        run_full(min_global=args.min_global, audio_wav=args.audio_wav, out_prefix=args.out_prefix)


if __name__ == "__main__":
    main()
