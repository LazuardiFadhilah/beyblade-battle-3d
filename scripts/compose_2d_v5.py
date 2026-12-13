"""v5 Razor-Sharp Cel-Shaded 2D Sakuga Anime Compositor (ufotable / Beyblade X style).

Replaces blunt Pillow lines & heavy 14px blur with:
  - True tapered vector-like polygons (0px razor tips on trails, crescent slashes, sparks, speed lines, lightning)
  - Zero-blur razor-sharp cel core layer + tight 5px vibrant neon rim glow
  - Crisp star-cross impact flares + jagged radial spike crowns
  - ffmpeg unsharp + tight bloom + synced v4 audio (Psy-Electronic BGM + Burst Shatter)

Usage:
  python3 scripts/compose_2d_v5.py --mode sample
  python3 scripts/compose_2d_v5.py --mode burst_sample
  python3 scripts/compose_2d_v5.py --mode full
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
    mask = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(mask)
    cx, cy = W // 2, H // 2
    for r in range(1120, 290, -16):
        t = max(0.0, min(1.0, (r - 290) / 460.0))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(255 * (t ** 1.45)))
    return mask.filter(ImageFilter.GaussianBlur(12))


RADIAL_MASK = build_radial_mask()


def draw_tapered_ribbon_poly(draw, pts, max_half_w, fill_rgba, head_taper=0.18):
    """Draw a razor-sharp tapered ribbon polygon along pts (0px tail -> bulge -> sharp head)."""
    n = len(pts)
    if n < 2:
        return
    left, right = [], []
    for i in range(n):
        u = i / (n - 1)
        if u < 1.0 - head_taper:
            w_u = (u / (1.0 - head_taper)) ** 1.35
        else:
            w_u = max(0.05, (1.0 - u) / head_taper)
        hw = max_half_w * w_u
        p_prev = pts[max(0, i - 1)]
        p_next = pts[min(n - 1, i + 1)]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        left.append((pts[i][0] + nx * hw, pts[i][1] + ny * hw))
        right.append((pts[i][0] - nx * hw, pts[i][1] - ny * hw))
    poly = left + list(reversed(right))
    if len(poly) >= 3:
        draw.polygon(poly, fill=fill_rgba)


def draw_dagger_needle(draw, x0, y0, x1, y1, half_w, fill_rgba, bulge_t=0.72):
    """Draw a 4-vertex razor-sharp dagger/spark polygon (0px tips at both ends)."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    if ln < 1.5:
        return
    nx, ny = -dy / ln, dx / ln
    bx = x0 + dx * bulge_t
    by = y0 + dy * bulge_t
    poly = [
        (x0, y0),
        (bx + nx * half_w, by + ny * half_w),
        (x1, y1),
        (bx - nx * half_w, by - ny * half_w),
    ]
    draw.polygon(poly, fill=fill_rgba)


def draw_sharp_crescent_arc(draw, cx, cy, r_mid, a0_deg, span_deg, max_hw, fill_rgba, segs=22):
    """Draw razor-sharp tapered anime crescent slash polygon around (cx, cy)."""
    left, right = [], []
    for i in range(segs + 1):
        u = i / segs
        # Taper: 0px tail -> peak near 0.80 -> sharp tip at 1.0
        if u < 0.80:
            w_u = (u / 0.80) ** 1.45
        else:
            w_u = max(0.0, (1.0 - u) / 0.20)
        hw = max_hw * w_u
        ang = math.radians(a0_deg + u * span_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        left.append((cx + (r_mid + hw) * ca, cy + (r_mid + hw) * sa))
        right.append((cx + (r_mid - hw) * ca, cy + (r_mid - hw) * sa))
    draw.polygon(left + list(reversed(right)), fill=fill_rgba)


def draw_jagged_lightning_poly(glow_draw, core_draw, pts, w_start, w_end, glow_rgba, core_rgba):
    """Draw tapered jagged anime lightning polygon from pts[0] to sharp needle tip."""
    n = len(pts)
    if n < 2:
        return
    left, right = [], []
    for i in range(n):
        u = i / (n - 1)
        hw = max(0.4, w_start * (1.0 - u) + w_end * u)
        p0 = pts[max(0, i - 1)]
        p1 = pts[min(n - 1, i + 1)]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        left.append((pts[i][0] + nx * hw, pts[i][1] + ny * hw))
        right.append((pts[i][0] - nx * hw, pts[i][1] - ny * hw))
    glow_draw.polygon(left + list(reversed(right)), fill=glow_rgba)

    left_c, right_c = [], []
    for i in range(n):
        u = i / (n - 1)
        hw = max(0.2, (w_start * 0.42) * (1.0 - u) + (w_end * 0.42) * u)
        p0 = pts[max(0, i - 1)]
        p1 = pts[min(n - 1, i + 1)]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        left_c.append((pts[i][0] + nx * hw, pts[i][1] + ny * hw))
        right_c.append((pts[i][0] - nx * hw, pts[i][1] - ny * hw))
    core_draw.polygon(left_c + list(reversed(right_c)), fill=core_rgba)


def draw_motion_trail(glow_draw, core_draw, trail_pts, outer_rgb, core_rgb, max_w=16.0):
    pts = [(p[0], p[1]) for p in trail_pts if p[3]]
    if len(pts) < 2:
        return
    if math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]) < 8.0:
        return
    smooth = catmull_rom(pts, 4)
    draw_tapered_ribbon_poly(glow_draw, smooth, max_w * 0.75, (*outer_rgb, 195), head_taper=0.22)
    draw_tapered_ribbon_poly(core_draw, smooth, max_w * 0.28, (*core_rgb, 245), head_taper=0.20)


def draw_spin_arcs(glow_draw, core_draw, blade_pt, frame_idx, dir_sign, outer_rgb, core_rgb, intensity=1.0):
    px, py, rad, vis = blade_pt
    if not vis or intensity <= 0.05:
        return
    base_ang = frame_idx * 36.0 * dir_sign
    for k, (r_mult, span, hw, a_m) in enumerate((
        (1.06, 130.0, 5.5, 0.92),
        (1.20, 105.0, 4.0, 0.78),
        (1.34, 80.0, 2.8, 0.62),
    )):
        r = rad * r_mult
        a0 = (base_ang + k * 128.0) % 360.0
        draw_sharp_crescent_arc(glow_draw, px, py, r, a0, span * dir_sign, hw * 1.45 * intensity, (*outer_rgb, int(215 * intensity * a_m)))
        draw_sharp_crescent_arc(core_draw, px, py, r, a0 + 12 * dir_sign, span * 0.85 * dir_sign, hw * 0.52 * intensity, (*core_rgb, int(248 * intensity * a_m)))


def draw_clash_fx(glow_draw, core_draw, cx, cy, dt, dur, power, seed):
    u = dt / max(1.0, dur - 1.0)
    rng = random.Random(seed)

    # 1. Sharp multi-ring perspective shockwaves + radial jagged spike crown
    r_sw = 32.0 + 470.0 * power * (1.0 - (1.0 - u) ** 2.4)
    a_sw = int(245 * (1.0 - u ** 1.35))
    if a_sw > 8:
        for mult, ry_s, col_o, w in (
            (1.00, 0.45, (90, 238, 255), max(2, int(10 * (1.0 - u * 0.6)))),
            (0.76, 0.36, (255, 224, 90), max(2, int(7 * (1.0 - u * 0.5)))),
        ):
            rx, ry = r_sw * mult, r_sw * mult * ry_s
            bbox = [cx - rx, cy - ry, cx + rx, cy + ry]
            glow_draw.ellipse(bbox, outline=(*col_o, a_sw), width=w)
            core_draw.ellipse(bbox, outline=(255, 255, 245, min(255, a_sw)), width=max(1, w // 3))

        # Jagged shockwave spikes shooting outward on ring perimeter (first 12 frames)
        if dt <= 12:
            sp_a = int(240 * (1.0 - dt / 12.0))
            for s_i in range(20):
                ang = s_i * (2.0 * math.pi / 20.0) + dt * 0.03
                rx0, ry0 = r_sw * 0.82, r_sw * 0.82 * 0.45
                rx1, ry1 = r_sw * (1.16 + 0.14 * (s_i % 2)), r_sw * (1.16 + 0.14 * (s_i % 2)) * 0.45
                p0 = (cx + math.cos(ang) * rx0, cy + math.sin(ang) * ry0)
                p1 = (cx + math.cos(ang) * rx1, cy + math.sin(ang) * ry1)
                draw_dagger_needle(glow_draw, p0[0], p0[1], p1[0], p1[1], 5.5 * power, (110, 242, 255, sp_a), 0.25)
                draw_dagger_needle(core_draw, p0[0], p0[1], p1[0], p1[1], 2.2 * power, (255, 255, 255, sp_a), 0.25)

    # 2. Razor-sharp flying spark daggers (zero blunt ends!)
    n_sparks = int(56 * power)
    for i in range(n_sparks):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(24.0, 82.0) * power
        drag = 0.87
        travel = spd * (1.0 - drag ** (dt + 1.0)) / (1.0 - drag)
        vel_now = spd * (drag ** dt)
        grav_y = 1.55 * (dt * dt)
        x1 = cx + math.cos(ang) * travel
        y1 = cy + math.sin(ang) * travel * 0.72 + grav_y
        streak_len = max(18.0, vel_now * 1.85)
        x0 = x1 - math.cos(ang) * streak_len
        y0 = y1 - math.sin(ang) * streak_len * 0.72 - 3.0 * dt * 0.3

        fade = max(0.0, 1.0 - (u ** 1.5))
        if fade < 0.06:
            continue
        col_sp = (85, 238, 255) if i % 3 == 0 else (255, 118, 22)
        hw = max(1.8, 5.5 * fade)
        draw_dagger_needle(glow_draw, x0, y0, x1, y1, hw, (*col_sp, int(240 * fade)), bulge_t=0.76)
        draw_dagger_needle(core_draw, x0, y0, x1, y1, hw * 0.42, (255, 254, 235, int(252 * fade)), bulge_t=0.78)

    # 3. Tapered jagged anime lightning bolts + sub-branches
    if dt <= 9:
        bolt_rng = random.Random(seed * 31 + dt)
        a_b = int(250 * (1.0 - dt / 10.0))
        for b in range(int(7 * power)):
            ang = bolt_rng.uniform(0.0, 2.0 * math.pi)
            length = bolt_rng.uniform(160.0, 380.0) * power
            pts = [(cx, cy)]
            segs = 7
            nx, ny = -math.sin(ang), math.cos(ang)
            for s in range(1, segs + 1):
                t = s / segs
                jit = bolt_rng.uniform(-42.0, 42.0) * math.sin(math.pi * t)
                pts.append((cx + math.cos(ang) * length * t + nx * jit, cy + math.sin(ang) * length * t * 0.75 + ny * jit))
            col_b = (95, 240, 255) if b % 2 == 0 else (255, 225, 95)
            draw_jagged_lightning_poly(glow_draw, core_draw, pts, 6.5 * power, 0.4, (*col_b, a_b), (255, 255, 255, a_b))

    # 4. Crisp tapered slash arcs around collision
    for d_i in range(int(7 * power)):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        curve_dir = 1.0 if d_i % 2 == 0 else -1.0
        r_arc = (65.0 + 290.0 * u) * power
        pts = []
        for s in range(7):
            st = s / 6.0
            a_s = ang + curve_dir * st * 0.52
            rr = r_arc * (0.62 + 0.48 * st)
            pts.append((cx + math.cos(a_s) * rr, cy + math.sin(a_s) * rr * 0.68))
        fade_d = max(0.0, 1.0 - (u ** 1.3))
        if fade_d > 0.08:
            draw_tapered_ribbon_poly(glow_draw, pts, 4.5 * fade_d, (255, 210, 85, int(220 * fade_d)), 0.25)
            draw_tapered_ribbon_poly(core_draw, pts, 1.8 * fade_d, (255, 255, 245, int(245 * fade_d)), 0.25)

    # 5. Razor 4-point diamond star-flare on first 3 frames
    if dt <= 2:
        sc_f = (1.0 - dt * 0.25) * power
        fl_a = int(248 * (1.0 - dt * 0.28))
        hx = 520.0 * sc_f
        vy = 220.0 * sc_f
        dx = 150.0 * sc_f
        # Horizontal main diamond
        for draw_t, col, hw_x, hw_y in (
            (glow_draw, (110, 238, 255, fl_a), 22.0 * sc_f, 14.0 * sc_f),
            (core_draw, (255, 255, 255, fl_a), 7.5 * sc_f, 4.5 * sc_f),
        ):
            draw_t.polygon([(cx - hx, cy), (cx, cy - hw_x), (cx + hx, cy), (cx, cy + hw_x)], fill=col)
            draw_t.polygon([(cx, cy - vy), (cx + hw_y, cy), (cx, cy + vy), (cx - hw_y, cy)], fill=col)
            draw_t.polygon([(cx - dx, cy - dx), (cx + hw_y * 0.6, cy - hw_y * 0.6), (cx + dx, cy + dx), (cx - hw_y * 0.6, cy + hw_y * 0.6)], fill=col)
            draw_t.polygon([(cx - dx, cy + dx), (cx - hw_y * 0.6, cy - hw_y * 0.6), (cx + dx, cy - dx), (cx + hw_y * 0.6, cy + hw_y * 0.6)], fill=col)


def draw_speed_lines_layer(frame_idx, intensity=1.0):
    """Razor-sharp tapered radial anime speed-line wedges (0px tip pointing inward)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    rng = random.Random(1000 + frame_idx // 2)
    cx, cy = W * 0.5, H * 0.5
    for i in range(88):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        r_in = rng.uniform(310.0, 620.0)
        r_out = 1320.0
        half_w_out = rng.uniform(1.8, 5.2)
        ca, sa = math.cos(ang), math.sin(ang)
        nx, ny = -sa, ca
        p_in = (cx + ca * r_in, cy + sa * r_in)
        p_o1 = (cx + ca * r_out + nx * half_w_out, cy + sa * r_out + ny * half_w_out)
        p_o2 = (cx + ca * r_out - nx * half_w_out, cy + sa * r_out - ny * half_w_out)
        a = int(rng.randint(155, 240) * intensity)
        col = (180, 245, 255, a) if i % 3 == 0 else (248, 252, 255, a)
        draw.polygon([p_in, p_o1, p_o2], fill=col)
    r_ch, g_ch, b_ch, a_ch = layer.split()
    masked_a = ImageChops.multiply(a_ch, RADIAL_MASK)
    return Image.merge("RGBA", (r_ch, g_ch, b_ch, masked_a))


def apply_impact_frame_grade(img):
    rgb = img.convert("RGB")
    gray = ImageOps.grayscale(rgb)
    lut = [0 if i < 115 else 255 for i in range(256)]
    bw = gray.point(lut).convert("RGB")
    tint = Image.new("RGB", (W, H), (220, 248, 255))
    bw_tinted = ImageChops.multiply(bw, tint)
    return Image.blend(rgb, bw_tinted, 0.78).convert("RGBA")


def apply_chromatic_shift(img, shift_px=7):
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

    spin_d = 1.0
    spin_r = 1.0
    if sid == "shot01" and lf < 18:
        spin_d = spin_r = 0.0
    elif sid == "shot06" and lf >= 45:
        spin_r = 0.0
    elif sid in ("shot07", "shot08"):
        spin_r = 0.0

    # 1. Razor-sharp tapered 2D motion trails & spin crescent slashes
    if spin_d > 0.05:
        draw_motion_trail(glow_draw, core_draw, trail_d, (25, 160, 255), (235, 253, 255), max_w=17.0)
        draw_spin_arcs(glow_draw, core_draw, fm["dragoon"], gf, -1.0, (40, 230, 255), (245, 254, 255), spin_d)
    if spin_r > 0.05:
        draw_motion_trail(glow_draw, core_draw, trail_r, (255, 70, 20), (255, 245, 185), max_w=17.0)
        draw_spin_arcs(glow_draw, core_draw, fm["dranzer"], gf, 1.0, (255, 85, 24), (255, 248, 200), spin_r)

    # 2. Landing shock ring on shot01 f18..26
    if sid == "shot01" and 18 <= lf <= 26:
        dt_l = lf - 18
        for b_pt, col_l in ((fm["dragoon"], (85, 238, 255)), (fm["dranzer"], (255, 118, 35))):
            if b_pt[3]:
                u_l = dt_l / 8.0
                rx = 28.0 + 118.0 * (1.0 - (1.0 - u_l) ** 2.2)
                ry = rx * 0.45
                a_l = int(235 * (1.0 - u_l))
                glow_draw.ellipse([b_pt[0] - rx, b_pt[1] - ry, b_pt[0] + rx, b_pt[1] + ry], outline=(*col_l, a_l), width=5)
                core_draw.ellipse([b_pt[0] - rx, b_pt[1] - ry, b_pt[0] + rx, b_pt[1] + ry], outline=(255, 255, 245, a_l), width=2)

    # 3. Clash VFX & Impact Flash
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
                ca_shift = int(8 * (1.0 - dt * 0.35))
            if dt <= 4 and do_impact_bw:
                zoom_punch = 1.0 + 0.052 * (1.0 - dt / 4.0) * power

    # 4. Flying razor embers & shock sparks from each burst part + wreckage lightning
    parts_2d = fm.get("dranzer_parts") or {}
    if sid == "shot06" and 46 <= lf <= 68 and parts_2d:
        rng_p = random.Random(gf * 17)
        fade_p = 1.0 - (lf - 46) / 23.0
        for pname, pxy in parts_2d.items():
            if not pxy[2]:
                continue
            for k_e in range(7):
                ang = rng_p.uniform(0.0, 2.0 * math.pi)
                ln = rng_p.uniform(34.0, 88.0) * (0.35 + 0.65 * fade_p)
                x0, y0 = pxy[0], pxy[1]
                x1, y1 = x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln
                col_e = (80, 238, 255) if k_e % 3 == 0 else (255, 125, 20)
                draw_dagger_needle(glow_draw, x0, y0, x1, y1, 5.5 * (0.4 + 0.6 * fade_p), (*col_e, int(245 * fade_p)), 0.72)
                draw_dagger_needle(core_draw, x0, y0, x1, y1, 2.2 * (0.4 + 0.6 * fade_p), (255, 252, 225, int(252 * fade_p)), 0.75)
    elif sid == "shot07" and parts_2d:
        for p_idx, pname in enumerate(("AttackRing", "WeightDisk", "BladeBase")):
            pxy = parts_2d.get(pname)
            if pxy and pxy[2] and ((lf + p_idx * 9) % 14) in (0, 1, 2):
                rng_e = random.Random(lf * 13 + p_idx)
                pts = [(pxy[0], pxy[1])]
                for _ in range(5):
                    pts.append((pts[-1][0] + rng_e.uniform(-44, 44), pts[-1][1] + rng_e.uniform(-34, 24)))
                draw_jagged_lightning_poly(glow_draw, core_draw, pts, 4.8, 0.3, (80, 240, 255, 245), (255, 255, 255, 255))

    if is_impact_now:
        base = apply_impact_frame_grade(base)
    elif ca_shift > 0:
        base = apply_chromatic_shift(base, ca_shift)

    # 5. Razor Speed Lines
    sl_int = 0.0
    if sid == "shot03" and lf >= 16:
        sl_int = 0.85
    elif sid == "shot04" and 14 <= lf <= 40:
        sl_int = 0.95
    elif sid == "shot05" and any(abs(lf - fc) <= 10 for fc, _, _, _ in CLASH_EVENTS["shot05"]):
        sl_int = 0.90
    elif sid == "shot06" and 12 <= lf <= 66:
        sl_int = 1.00

    comp = base.convert("RGB")
    if sl_int > 0.05:
        sl_img = draw_speed_lines_layer(gf, sl_int)
        comp = Image.alpha_composite(comp.convert("RGBA"), sl_img).convert("RGB")

    # Tight crisp neon glow (5px, NOT muddy 14px) + ZERO-BLUR pure sharp cel core!
    glow_tight = glow_layer.filter(ImageFilter.GaussianBlur(5.5))
    glow_rgb = Image.composite(glow_tight.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), glow_tight.split()[3])
    comp = ImageChops.screen(comp, glow_rgb)
    # Alpha-composite sharp core directly on top so lines stay 100% razor-sharp!
    comp = Image.alpha_composite(comp.convert("RGBA"), core_layer).convert("RGB")

    if zoom_punch > 1.002:
        zw, zh = int(W / zoom_punch), int(H / zoom_punch)
        x0, y0 = (W - zw) // 2, (H - zh) // 2
        comp = comp.crop((x0, y0, x0 + zw, y0 + zh)).resize((W, H), Image.Resampling.BICUBIC)
    comp = ImageEnhance.Contrast(comp).enhance(1.10)
    comp = ImageEnhance.Color(comp).enhance(1.16)
    comp.save(out_path, "PNG")


def run_sample(sub_in, sub_out, sheet_name, tile):
    in_dir = os.path.join(ROOT, "50_render", sub_in)
    out_dir = os.path.join(ROOT, "50_render", sub_out)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(in_dir, "sample_meta.json")) as fp:
        meta = json.load(fp)
    for idx, fm in enumerate(meta):
        compose_frame(
            os.path.join(in_dir, f"clean_{idx:02d}.png"),
            os.path.join(out_dir, f"comp_{idx:02d}.png"),
            fm, fm["trail_dragoon"], fm["trail_dranzer"],
        )
    sheet = os.path.join(ROOT, "50_render", sheet_name)
    subprocess.run([
        "ffmpeg", "-y", "-i", os.path.join(out_dir, "comp_%02d.png"),
        "-filter_complex", f"scale=540:960,tile={tile}", "-update", "1", "-frames:v", "1", sheet
    ], check=True)
    print("@@JSON@@ " + json.dumps({"ok": True, "sheet": sheet}))


def run_full():
    in_dir = os.path.join(ROOT, "50_render", "frames_v2_clean")
    out_dir = os.path.join(ROOT, "50_render", "frames_v5_comp")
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
        compose_frame(
            os.path.join(in_dir, f"frame_{gf:04d}.png"),
            os.path.join(out_dir, f"frame_{gf:04d}.png"),
            fm, trail_d, trail_r,
        )

    audio_wav = os.path.join(ROOT, "50_render", "audio_v4.wav")
    mp4_master = os.path.join(ROOT, "50_render", "beyblade_battle_v5.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", "beyblade_battle_v5_discord.mp4")

    # Crisp unsharp + tight subtle bloom (sigma=9, opacity=0.16) + vignette
    vf_post = (
        "unsharp=5:5:0.65:5:5:0.0,"
        "split[orig][b];"
        "[b]eq=brightness=-0.16:contrast=1.45,gblur=sigma=9[gl];"
        "[orig][gl]blend=all_mode=screen:all_opacity=0.16,"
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

    subprocess.run(["cp", mp4_master, os.path.expanduser("~/Downloads/beyblade_battle_v5.mp4")], check=True)

    print("@@JSON@@ " + json.dumps({
        "ok": True,
        "frames": len(meta),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "mp4_master": mp4_master,
        "mp4_discord": mp4_discord,
    }))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sample", "burst_sample", "full"], default="sample")
    args = ap.parse_args()
    if args.mode == "sample":
        run_sample("v2_clean_sample", "v5_comp_sample", "v5_comp_sample_sheet.png", "3x2")
    elif args.mode == "burst_sample":
        run_sample("v2_burst_sample", "v5_burst_sample", "v5_burst_sample_sheet.png", "2x2")
    else:
        run_full()


if __name__ == "__main__":
    main()
