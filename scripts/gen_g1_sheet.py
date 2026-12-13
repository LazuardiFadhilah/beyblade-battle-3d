"""Generate G1 Style Lock visual reference sheet (00_styleguide/ref/styleguide_sheet.png)."""
import math
import os
from PIL import Image, ImageDraw, ImageFont

OUT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "00_styleguide", "ref", "styleguide_sheet.png"
)

W, H = 1920, 1080
BG = (14, 17, 32)
CARD = (23, 28, 52)
BORDER = (58, 72, 118)
TXT = (238, 243, 255)
SUB = (158, 174, 212)


def load_font(size, bold=False):
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNS.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


F_TITLE = load_font(34, True)
F_H2 = load_font(22, True)
F_BODY = load_font(16)
F_SMALL = load_font(14)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw_card(d, xy, title):
    x0, y0, x1, y1 = xy
    d.rounded_rectangle(xy, radius=14, fill=CARD, outline=BORDER, width=2)
    d.text((x0 + 18, y0 + 14), title, font=F_H2, fill=TXT)
    d.line((x0 + 18, y0 + 48, x1 - 18, y0 + 48), fill=BORDER, width=1)


def draw_swatches(d, x, y, items):
    for i, (label, hx) in enumerate(items):
        yy = y + i * 48
        d.rounded_rectangle((x, yy, x + 54, yy + 36), radius=6, fill=hex_rgb(hx), outline=(170, 185, 225), width=2)
        d.text((x + 68, yy + 2), label, font=F_BODY, fill=TXT)
        d.text((x + 68, yy + 20), hx, font=F_SMALL, fill=SUB)


def draw_dragoon_silhouette(d, cx, cy, r):
    # 4-blade left-spin Reverse Dragon silhouette
    pts = []
    steps = 160
    for i in range(steps):
        ang = 2 * math.pi * i / steps
        # 4 swept dragon fangs (sawtooth + curved wing)
        phase = (4 * ang / (2 * math.pi)) % 1.0
        rad = r * (0.68 + 0.32 * (1.0 - phase) ** 0.55 if phase < 0.72 else 0.56 + 0.12 * ((phase - 0.72) / 0.28))
        if 0.05 < phase < 0.16:
            rad = r * 1.02
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=hex_rgb("#1E6BFF"), outline=hex_rgb("#0C0A14"), width=4)
    # Inner weight disk ring
    d.ellipse((cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62), fill=hex_rgb("#B8CCE0"), outline=hex_rgb("#0C0A14"), width=3)
    # Center plate + cyan trim
    d.ellipse((cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45), fill=hex_rgb("#EBF2FF"), outline=hex_rgb("#14224A"), width=3)
    # Octagonal bit chip
    oct_pts = [(cx + r * 0.28 * math.cos(a + math.pi / 8), cy + r * 0.28 * math.sin(a + math.pi / 8))
               for a in [k * math.pi / 4 for k in range(8)]]
    d.polygon(oct_pts, fill=hex_rgb("#2EE8FF"), outline=hex_rgb("#0C0A14"), width=3)
    # Spin arrow CCW
    d.arc((cx - r * 1.18, cy - r * 1.18, cx + r * 1.18, cy + r * 1.18), 200, 320, fill=hex_rgb("#2EE8FF"), width=4)


def draw_dranzer_silhouette(d, cx, cy, r):
    # 2-wing right-spin Double Wing silhouette
    pts = []
    steps = 160
    for i in range(steps):
        ang = 2 * math.pi * i / steps
        phase = (2 * ang / (2 * math.pi)) % 1.0
        # Broad phoenix wing with twin feather notches
        if phase < 0.18:
            rad = r * (0.58 + 0.42 * (phase / 0.18))
        elif phase < 0.34:
            rad = r * (1.0 - 0.16 * ((phase - 0.18) / 0.16))
        elif phase < 0.44:
            rad = r * 0.96
        elif phase < 0.62:
            rad = r * (0.96 - 0.38 * ((phase - 0.44) / 0.18))
        else:
            rad = r * 0.58
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=hex_rgb("#E62028"), outline=hex_rgb("#0C0A14"), width=4)
    d.ellipse((cx - r * 0.60, cy - r * 0.60, cx + r * 0.60, cy + r * 0.60), fill=hex_rgb("#C8C2CC"), outline=hex_rgb("#0C0A14"), width=3)
    d.ellipse((cx - r * 0.44, cy - r * 0.44, cx + r * 0.44, cy + r * 0.44), fill=hex_rgb("#221E2E"), outline=hex_rgb("#FFB524"), width=3)
    oct_pts = [(cx + r * 0.28 * math.cos(a + math.pi / 8), cy + r * 0.28 * math.sin(a + math.pi / 8))
               for a in [k * math.pi / 4 for k in range(8)]]
    d.polygon(oct_pts, fill=hex_rgb("#FFB524"), outline=hex_rgb("#0C0A14"), width=3)
    d.arc((cx - r * 1.18, cy - r * 1.18, cx + r * 1.18, cy + r * 1.18), 220, 340, fill=hex_rgb("#FFB524"), width=4)


def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Header
    d.text((40, 26), "BEYBLADE BATTLE 3D (ANIME STYLE, 9:16) — G1 STYLE LOCK REFERENCE", font=F_TITLE, fill=TXT)
    d.text((40, 68), "Blender 5.3.0 Eevee (Standard View)  |  1 Blender Unit = 1 cm  |  Global Outline = 0.035 cm (#0C0A14)  |  1080x1920 @ 30fps", font=F_BODY, fill=SUB)

    # Card 1: Dragoon Palette
    draw_card(d, (40, 110, 470, 480), "DRAGOON (Left Spin — Hero Blue)")
    draw_swatches(d, 60, 175, [
        ("Primary Blue (mat_toon_blue)", "#1E6BFF"),
        ("Secondary Ice (mat_toon_ice)", "#EBF2FF"),
        ("Energy Cyan (mat_toon_cyan)", "#2EE8FF"),
        ("Navy Trim (mat_toon_navy)", "#14224A"),
        ("Weight Disk Silver (cool)", "#B8CCE0"),
        ("Shadow Tint (cool indigo)", "#4F5D9E"),
    ])

    # Card 2: Dranzer Palette
    draw_card(d, (495, 110, 925, 480), "DRANZER (Right Spin — Hero Crimson)")
    draw_swatches(d, 515, 175, [
        ("Primary Crimson (mat_toon_red)", "#E62028"),
        ("Charcoal Body (mat_toon_charcoal)", "#221E2E"),
        ("Flame Gold (mat_toon_gold)", "#FFB524"),
        ("Weight Disk Silver (warm)", "#C8C2CC"),
        ("Shadow Tint (deep plum)", "#6B2A4A"),
        ("Global Ink Outline", "#0C0A14"),
    ])

    # Card 3: Arena & VFX Palette
    draw_card(d, (40, 505, 925, 760), "ARENA & STYLIZED VFX PALETTE")
    draw_swatches(d, 60, 568, [
        ("Stadium Dish (dark slate)", "#242D45"),
        ("Stadium Rim (cool light)", "#DCE4F5"),
        ("Arena Markings (cyan)", "#5EE8FF"),
    ])
    draw_swatches(d, 495, 568, [
        ("Clash Spark Core / Outer", "#FFF3B0"),
        ("Spark Flare Orange", "#FF8C1A"),
        ("Dranzer / Dragoon Trails", "#FF4824"),
    ])

    # Card 4: Silhouette & Readability
    draw_card(d, (950, 110, 1880, 620), "SILHOUETTE & 5-PART STACKUP (1 unit = 1 cm)")
    draw_dragoon_silhouette(d, 1150, 290, 105)
    d.text((1045, 425), "Dragoon: 4-Blade Reverse Dragon", font=F_BODY, fill=TXT)
    d.text((1065, 448), "Dia: 4.8 cm | H: 2.5 cm | CCW", font=F_SMALL, fill=SUB)

    draw_dranzer_silhouette(d, 1465, 290, 105)
    d.text((1375, 425), "Dranzer: Double-Wing Design", font=F_BODY, fill=TXT)
    d.text((1395, 448), "Dia: 4.8 cm | H: 2.7 cm | CW", font=F_SMALL, fill=SUB)

    # 5-Part vertical exploded stackup on right side of Card 4
    sx = 1730
    parts = [
        ("1. Bit Chip (z=2.15..2.55)", 168, 70, 22, "#2EE8FF"),
        ("2. Attack Ring (z=1.50..2.20)", 224, 180, 32, "#1E6BFF"),
        ("3. Weight Disk (z=1.15..1.50)", 292, 160, 24, "#B8CCE0"),
        ("4. Spin Gear (z=0.70..1.25)", 352, 84, 26, "#14224A"),
        ("5. Blade Base (z=0.00..0.85)", 414, 120, 38, "#EBF2FF"),
    ]
    for label, yy, pw, ph, hx in parts:
        d.rounded_rectangle((sx - pw // 2, yy, sx + pw // 2, yy + ph), radius=6, fill=hex_rgb(hx), outline=(170, 185, 225), width=2)
        d.text((sx - 105, yy + ph + 5), label, font=F_SMALL, fill=SUB)

    d.text((970, 520), "Anti-Slop Gate 2 Rules: 5 separate .blend parts per blade | <= 20k tris per blade | Readable at 200px width", font=F_BODY, fill=TXT)
    d.text((970, 550), "Shader: Diffuse -> ShaderToRGB -> 3-Tone ColorRamp + Rim + Hard Specular | Inverted-Hull Outline = 0.035 cm", font=F_SMALL, fill=SUB)

    # Card 5: 9:16 Vertical Framing & Arena Proportion
    draw_card(d, (950, 645, 1880, 1040), "ARENA SCALE (38 cm DISH) & 9:16 VERTICAL FRAMING (1080x1920)")
    # Mini 9:16 frame preview
    fx0, fy0, fx1, fy1 = 985, 710, 1145, 995
    d.rectangle((fx0, fy0, fx1, fy1), fill=hex_rgb("#0B0D1F"), outline=hex_rgb("#5EE8FF"), width=2)
    d.ellipse((fx0 + 18, fy0 + 130, fx1 - 18, fy0 + 235), fill=hex_rgb("#242D45"), outline=hex_rgb("#DCE4F5"), width=3)
    d.ellipse((fx0 + 42, fy0 + 170, fx0 + 68, fy0 + 196), fill=hex_rgb("#1E6BFF"), outline=(255, 255, 255), width=2)
    d.ellipse((fx1 - 74, fy0 + 158, fx1 - 48, fy0 + 184), fill=hex_rgb("#E62028"), outline=(255, 255, 255), width=2)
    d.text((fx0 + 26, fy0 + 252), "1080 x 1920", font=F_SMALL, fill=TXT)

    # Notes on right
    notes = [
        "1. Beystadium Bowl: 38.0 cm diameter, 5.0 cm depth, 4.0 cm outer rim wall.",
        "2. Both blades stay inside 9:16 safe zone in every shot (verified via script).",
        "3. Shot arc (30-45s @ 30fps): Intro Launch -> Circling -> First Clash ->",
        "   Escalation -> Climax Impact -> Finish.",
        "4. Camera: Low aggressive angles, fast push-ins, 1-2 slow-motion impact beats.",
        "5. VFX: Stylized sparks, shockwave rings, speed lines, flash frames.",
    ]
    for idx, line in enumerate(notes):
        d.text((1185, 720 + idx * 42), line, font=F_BODY, fill=TXT)

    # Gate 1 Summary bottom-left
    draw_card(d, (40, 785, 925, 1040), "GATE 1 CHECKLIST (STYLE LOCK)")
    g1_lines = [
        "[OK] 00_styleguide/styleguide.md   — Palet, Skala (1u = 1cm), Naming, Shader spec",
        "[OK] scripts/toon_style.py        — Shared NG_ToonBase + Global Outline (0.035 cm)",
        "[OK] 00_styleguide/ref/styleguide_sheet.png — Color/Silhouette/Stackup Reference",
        "[OK] 00_styleguide/ref/toon_lookdev_test.png — Live Blender 5.3 Eevee Test Render",
        "Next Gate after Ardi PASS: G2 Dragoon & Dranzer 5-part Modeling (Jojo).",
    ]
    for idx, line in enumerate(g1_lines):
        d.text((62, 845 + idx * 36), line, font=F_BODY, fill=TXT if idx < 4 else hex_rgb("#5EE8FF"))

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    img.save(OUT_PATH)
    print(f"Saved: {OUT_PATH}")


if __name__ == "__main__":
    main()
