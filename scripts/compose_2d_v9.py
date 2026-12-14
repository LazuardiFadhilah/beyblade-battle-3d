"""v9 Live-Action CGI Compositor (Transformers-style):
- ZERO circular blobs/rings (removed round flash ellipses completely)
- Multi-stage ballistic metal sparks: fast primary streaks + stadium floor ricochet sparks + lingering cooling embers
- Thin razor-sharp anamorphic horizontal lens flare + wide soft ground-bounce illumination (blur=48)
- Subtle micro-plasma static arcs at metal contact point (2-3 frames) + dust/smoke wisps
- Impact camera shake + micro zoom-punch (1.035x) + 35mm sensor grain & synced audio_v7.wav
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import time
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import compose_2d_v7 as v7  # noqa: E402

W, H = 1080, 1920


def draw_anamorphic_flare(glow_draw, core_draw, cx, cy, intensity):
    """Thin Michael-Bay-style horizontal anamorphic optical streak (no round blob)."""
    if intensity <= 0.05:
        return
    sx = 460.0 * min(1.3, intensity)
    sy = 3.2 * min(1.2, intensity)
    glow_draw.polygon([
        (cx - sx, cy),
        (cx, cy - sy * 2.2),
        (cx + sx, cy),
        (cx, cy + sy * 2.2),
    ], fill=(165, 215, 255, int(135 * min(1.0, intensity))))
    core_draw.polygon([
        (cx - sx * 0.55, cy),
        (cx, cy - sy * 0.7),
        (cx + sx * 0.55, cy),
        (cx, cy + sy * 0.7),
    ], fill=(255, 248, 235, int(220 * min(1.0, intensity))))

    gl = 44.0 * intensity
    core_draw.line([(cx - gl, cy), (cx + gl, cy)], fill=(255, 252, 240, int(230 * intensity)), width=2)
    core_draw.line([(cx, cy - gl * 0.55), (cx, cy + gl * 0.55)], fill=(255, 240, 210, int(190 * intensity)), width=2)


def draw_ground_bounce_light(bounce_draw, cx, cy, intensity, col_rgb=(255, 155, 70)):
    """Wide, heavily blurred elliptical light cast onto the stadium floor (not a sharp circle)."""
    if intensity <= 0.05:
        return
    rx, ry = 240 * intensity, 115 * intensity
    bounce_draw.ellipse(
        [cx - rx, cy + 20 - ry, cx + rx, cy + 20 + ry],
        fill=(*col_rgb, int(95 * min(1.0, intensity)))
    )


def draw_transformers_sparks(glow_draw, core_draw, cx, cy, dt, dur, count, power, seed):
    """Multi-layered ballistic metal sparks with stadium floor ricochets & lingering embers."""
    if dt < 0 or dt > dur:
        return
    fade = max(0.0, 1.0 - (dt / dur) ** 1.25)
    if fade <= 0.04:
        return

    rng = random.Random(seed)
    t_sec = dt / 30.0
    g_px = 1650.0
    floor_y = cy + rng.uniform(55.0, 95.0)

    for _ in range(count):
        ang = rng.uniform(-math.pi * 0.96, math.pi * 0.14)
        spd = rng.uniform(420.0, 1280.0) * power
        vx = math.cos(ang) * spd
        vy = math.sin(ang) * spd

        def eval_pos(ts):
            px = cx + vx * ts
            py = cy + vy * ts + 0.5 * g_px * (ts ** 2)
            if py > floor_y:
                overshoot = py - floor_y
                py = floor_y - overshoot * 0.45
                px += vx * 0.012
            return px, py

        x1, y1 = eval_pos(t_sec)
        x0, y0 = eval_pos(max(0.0, t_sec - 0.026))

        temp = rng.uniform(0.0, 1.0)
        glow_col = (255, int(115 + 105 * temp), int(25 + 65 * temp), int(235 * fade))
        core_col = (255, int(230 + 25 * temp), int(165 + 85 * temp), int(255 * fade))

        w_g = rng.uniform(3.0, 5.5) * (0.45 + 0.55 * fade)
        w_c = max(1.0, w_g * 0.40)
        glow_draw.line([(x0, y0), (x1, y1)], fill=glow_col, width=max(1, int(round(w_g))))
        core_draw.line([(x0, y0), (x1, y1)], fill=core_col, width=max(1, int(round(w_c))))

    ember_n = max(8, count // 3)
    for _ in range(ember_n):
        ang = rng.uniform(-math.pi, math.pi * 0.2)
        spd = rng.uniform(110.0, 340.0) * power
        ex = cx + math.cos(ang) * spd * t_sec + rng.uniform(-12, 12)
        ey = cy + math.sin(ang) * spd * t_sec + 0.35 * g_px * (t_sec ** 2)
        er = rng.uniform(1.8, 3.6) * fade
        glow_draw.ellipse([ex - er * 1.8, ey - er * 1.8, ex + er * 1.8, ey + er * 1.8], fill=(255, 130, 35, int(195 * fade)))
        core_draw.ellipse([ex - er * 0.7, ey - er * 0.7, ex + er * 0.7, ey + er * 0.7], fill=(255, 245, 200, int(245 * fade)))


def draw_micro_plasma_arcs(glow_draw, core_draw, cx, cy, dt, seed, col_rgb=(110, 210, 255)):
    """Short, razor-thin electrical discharge arcs at metal-to-metal impact (2-3 frames)."""
    if dt < 0 or dt > 3:
        return
    fade = 1.0 - dt / 3.5
    rng = random.Random(seed + dt * 31)
    for _ in range(5):
        ang = rng.uniform(0, 2.0 * math.pi)
        pts = [(cx, cy)]
        cur_x, cur_y = cx, cy
        segs = rng.randint(4, 6)
        step_len = rng.uniform(22.0, 42.0)
        for _ in range(segs):
            ang += rng.uniform(-0.85, 0.85)
            cur_x += math.cos(ang) * step_len
            cur_y += math.sin(ang) * step_len * 0.75
            pts.append((cur_x, cur_y))
        glow_draw.line(pts, fill=(*col_rgb, int(175 * fade)), width=4)
        core_draw.line(pts, fill=(240, 250, 255, int(235 * fade)), width=1)


def draw_impact_smoke_wisps(smoke_draw, cx, cy, dt, dur, seed):
    """Feathered directional friction-smoke wisps expanding along the stadium floor."""
    if dt < 1 or dt > dur:
        return
    u = dt / dur
    fade = math.sin(math.pi * min(1.0, u)) * 0.65
    rng = random.Random(seed)
    for _ in range(7):
        ang = rng.uniform(-math.pi * 0.9, math.pi * 0.1)
        dist = rng.uniform(35.0, 145.0) * (u ** 0.65)
        sx = cx + math.cos(ang) * dist
        sy = cy + 25 + math.sin(ang) * dist * 0.45 - u * 22.0
        rad = rng.uniform(26.0, 56.0) * (0.6 + 0.8 * u)
        smoke_draw.ellipse([sx - rad, sy - rad * 0.65, sx + rad, sy + rad * 0.65], fill=(175, 185, 200, int(48 * fade)))


def compose_v9_frame(base_path, out_path, fm):
    base = Image.open(base_path).convert("RGBA")
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    core_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bounce_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    smoke_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    glow_draw = ImageDraw.Draw(glow_layer)
    core_draw = ImageDraw.Draw(core_layer)
    bounce_draw = ImageDraw.Draw(bounce_layer)
    smoke_draw = ImageDraw.Draw(smoke_layer)

    sid = fm["shot_id"]
    lf = fm["local_frame"]
    gf = fm["global_frame"]

    if sid == "shot01" and 66 <= lf <= 76:
        dt = lf - 66
        if fm["dragoon"][3]:
            draw_transformers_sparks(glow_draw, core_draw, fm["dragoon"][0], fm["dragoon"][1] + 22, dt, 10, 22, 0.80, 101)
            draw_ground_bounce_light(bounce_draw, fm["dragoon"][0], fm["dragoon"][1], 0.55 * (1.0 - dt / 11.0))
        if fm["dranzer"][3]:
            draw_transformers_sparks(glow_draw, core_draw, fm["dranzer"][0], fm["dranzer"][1] + 22, dt, 10, 22, 0.80, 202)
            draw_ground_bounce_light(bounce_draw, fm["dranzer"][0], fm["dranzer"][1], 0.55 * (1.0 - dt / 11.0))

    zoom_punch = 1.0
    shake = 0
    if sid == "shot04" and 24 <= lf <= 40 and fm.get("clash_xy"):
        cx, cy = fm["clash_xy"]
        dt = lf - 24
        if dt <= 4:
            draw_anamorphic_flare(glow_draw, core_draw, cx, cy, 1.15 * (1.0 - dt / 4.5))
            draw_ground_bounce_light(bounce_draw, cx, cy, 1.0 - dt / 5.0)
            zoom_punch = 1.0 + 0.032 * (1.0 - dt / 4.5)
            shake = 5
        draw_micro_plasma_arcs(glow_draw, core_draw, cx, cy, dt, 404, (120, 215, 255))
        draw_transformers_sparks(glow_draw, core_draw, cx, cy, dt, 16, 68, 1.15, 404)
        draw_impact_smoke_wisps(smoke_draw, cx, cy, dt, 15, 404)

    if sid == "shot05" and fm.get("clash_xy"):
        cx, cy = fm["clash_xy"]
        if 22 <= lf <= 35:
            dt = lf - 22
            if dt <= 4:
                draw_anamorphic_flare(glow_draw, core_draw, cx, cy, 0.95 * (1.0 - dt / 4.2))
                draw_ground_bounce_light(bounce_draw, cx, cy, 0.85 * (1.0 - dt / 4.5))
                zoom_punch = 1.0 + 0.025 * (1.0 - dt / 4.5)
                shake = 4
            draw_micro_plasma_arcs(glow_draw, core_draw, cx, cy, dt, 501, (255, 195, 110))
            draw_transformers_sparks(glow_draw, core_draw, cx, cy, dt, 13, 56, 1.05, 501)
            draw_impact_smoke_wisps(smoke_draw, cx, cy, dt, 13, 501)
        elif 46 <= lf <= 60:
            dt = lf - 46
            if dt <= 4:
                draw_anamorphic_flare(glow_draw, core_draw, cx, cy, 1.05 * (1.0 - dt / 4.2))
                draw_ground_bounce_light(bounce_draw, cx, cy, 0.95 * (1.0 - dt / 4.5))
                zoom_punch = 1.0 + 0.028 * (1.0 - dt / 4.5)
                shake = 4
            draw_micro_plasma_arcs(glow_draw, core_draw, cx, cy, dt, 502, (120, 215, 255))
            draw_transformers_sparks(glow_draw, core_draw, cx, cy, dt, 14, 62, 1.10, 502)
            draw_impact_smoke_wisps(smoke_draw, cx, cy, dt, 14, 502)

    if sid == "shot06" and 42 <= lf <= 68 and fm.get("clash_xy"):
        cx, cy = fm["clash_xy"]
        dt = lf - 42
        if dt <= 6:
            draw_anamorphic_flare(glow_draw, core_draw, cx, cy, 1.45 * (1.0 - dt / 6.5))
            draw_ground_bounce_light(bounce_draw, cx, cy, 1.35 * (1.0 - dt / 6.5))
            zoom_punch = 1.0 + 0.045 * (1.0 - dt / 6.5)
            shake = 7
        draw_micro_plasma_arcs(glow_draw, core_draw, cx, cy, dt, 606, (120, 220, 255))
        draw_transformers_sparks(glow_draw, core_draw, cx, cy, dt, 25, 115, 1.40, 606)
        draw_impact_smoke_wisps(smoke_draw, cx, cy, dt, 24, 606)

    comp_rgba = base
    smoke_blur = smoke_layer.filter(ImageFilter.GaussianBlur(radius=22.0))
    comp_rgba = Image.alpha_composite(comp_rgba, smoke_blur)
    comp_rgb = comp_rgba.convert("RGB")

    bounce_blur = bounce_layer.filter(ImageFilter.GaussianBlur(radius=48.0))
    glow_blur = glow_layer.filter(ImageFilter.GaussianBlur(radius=6.0))
    comp_rgb = ImageChops.lighter(comp_rgb, bounce_blur.convert("RGB"))
    comp_rgb = ImageChops.lighter(comp_rgb, glow_blur.convert("RGB"))
    comp_rgb = ImageChops.lighter(comp_rgb, core_layer.convert("RGB"))

    if zoom_punch > 1.002:
        nw, nh = int(W * zoom_punch), int(H * zoom_punch)
        zoomed = comp_rgb.resize((nw, nh), Image.Resampling.BILINEAR)
        x0 = (nw - W) // 2
        y0 = (nh - H) // 2
        comp_rgb = zoomed.crop((x0, y0, x0 + W, y0 + H))

    if shake > 0:
        srng = random.Random(gf * 71)
        dx, dy = srng.randint(-shake, shake), srng.randint(-shake, shake)
        shifted = Image.new("RGB", (W, H), (0, 0, 0))
        shifted.paste(comp_rgb, (dx, dy))
        comp_rgb = shifted

    comp_rgb = v7.draw_cinema_atmosphere(comp_rgb, gf, sid, lf)
    comp_rgb.save(out_path, "PNG")


def run_full():
    in_dir = os.path.join(ROOT, "50_render", "frames_v9_real")
    out_dir = os.path.join(ROOT, "50_render", "frames_v9_comp")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(ROOT, "50_render", "v9_real_meta.json")) as fp:
        meta = json.load(fp)

    t0 = time.perf_counter()
    for fm in meta:
        gf = fm["global_frame"]
        compose_v9_frame(
            os.path.join(in_dir, f"frame_{gf:04d}.png"),
            os.path.join(out_dir, f"frame_{gf:04d}.png"),
            fm,
        )

    audio_wav = os.path.join(ROOT, "50_render", "audio_v7.wav")
    mp4_master = os.path.join(ROOT, "50_render", "beyblade_battle_v9_real.mp4")
    mp4_discord = os.path.join(ROOT, "50_render", "beyblade_battle_v9_real_discord.mp4")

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

    subprocess.run(["cp", mp4_master, os.path.expanduser("~/Downloads/beyblade_battle_v9_real.mp4")], check=True)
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
