"""Generate crisp 1:1 Bakuten Shoot anime textures for Beystadium dish & arena floor deck."""
import math
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lerp_rgb(c0, c1, t):
    t = max(0.0, min(1.0, t))
    return (
        int(c0[0] * (1.0 - t) + c1[0] * t),
        int(c0[1] * (1.0 - t) + c1[1] * t),
        int(c0[2] * (1.0 - t) + c1[2] * t),
    )


def make_stadium_dish_texture(out_path):
    """2048x2048 planar top-down texture for stadium dish (world span -22..+22 cm)."""
    S = 2048
    cx, cy = S // 2, S // 2
    px_per_cm = S / 44.0  # spans r <= 22.0 cm

    img = Image.new("RGBA", (S, S), (62, 68, 86, 255))
    px = img.load()

    # Radial plastic-slate airbrush gradient + subtle circular mold brushing & micro-wear
    for y in range(S):
        dy = y - cy
        for x in range(S):
            dx = x - cx
            r_cm = math.hypot(dx, dy) / px_per_cm
            # Subtle brushed lathe rings
            ring_sheen = 0.035 * math.sin(r_cm * 5.2) + 0.015 * math.cos(r_cm * 17.0)
            if r_cm < 5.0:
                base = lerp_rgb((88, 96, 122), (70, 77, 98), r_cm / 5.0)
            elif r_cm < 14.8:
                u = (r_cm - 5.0) / 9.8
                base = lerp_rgb((66, 72, 92), (56, 62, 80), math.sin(u * math.pi))
            elif r_cm < 16.0:
                # Tornado Ridge highlight band
                base = (86, 94, 118)
            else:
                u = min(1.0, (r_cm - 16.0) / 6.0)
                base = lerp_rgb((68, 74, 94), (50, 56, 72), u)
            r = max(0, min(255, int(base[0] * (1.0 + ring_sheen))))
            g = max(0, min(255, int(base[1] * (1.0 + ring_sheen))))
            b = max(0, min(255, int(base[2] * (1.0 + ring_sheen))))
            px[x, y] = (r, g, b, 255)

    d = ImageDraw.Draw(img)

    # 16 subtle molded radial panel seam lines (r=5.2..20.3 cm)
    for k in range(16):
        a = k * math.pi / 8.0
        r0 = 5.2 * px_per_cm
        r1 = 20.3 * px_per_cm
        d.line(
            [(cx + r0 * math.cos(a), cy + r0 * math.sin(a)),
             (cx + r1 * math.cos(a), cy + r1 * math.sin(a))],
            fill=(36, 40, 54, 255), width=4,
        )
        # Subtle highlight bevel beside each panel line
        a2 = a + 0.004
        d.line(
            [(cx + r0 * math.cos(a2), cy + r0 * math.sin(a2)),
             (cx + r1 * math.cos(a2), cy + r1 * math.sin(a2))],
            fill=(98, 108, 134, 255), width=2,
        )

    # Concentric panel seams & Tornado Ridge turbine chevrons (r=14.8..16.0 cm)
    for r_cm, col, w in (
        (9.8, (40, 46, 62, 255), 5),
        (14.7, (32, 38, 52, 255), 6),
        (16.05, (104, 116, 144, 255), 5),
        (18.6, (40, 46, 62, 255), 4),
    ):
        rr = int(r_cm * px_per_cm)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=w)

    # 24 directional ridge ticks on Tornado Ridge
    for k in range(24):
        a = k * (2.0 * math.pi / 24.0)
        r0 = 15.0 * px_per_cm
        r1 = 15.85 * px_per_cm
        pts = [
            (cx + r0 * math.cos(a - 0.03), cy + r0 * math.sin(a - 0.03)),
            (cx + r1 * math.cos(a + 0.03), cy + r1 * math.sin(a + 0.03)),
            (cx + r1 * math.cos(a + 0.07), cy + r1 * math.sin(a + 0.07)),
            (cx + r0 * math.cos(a + 0.01), cy + r0 * math.sin(a + 0.01)),
        ]
        d.polygon(pts, fill=(108, 132, 178, 255))

    # Bakuten Shoot Center Starburst & BBA Target Emblem (r <= 4.8 cm)
    r_em = int(4.4 * px_per_cm)
    d.ellipse((cx - r_em, cy - r_em, cx + r_em, cy + r_em), outline=(96, 148, 210, 255), width=8)
    r_in = int(2.4 * px_per_cm)
    d.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), outline=(76, 224, 255, 255), width=6)

    # 4-point crisp compass diamond inside center ring
    r_star = 4.2 * px_per_cm
    r_mid = 1.15 * px_per_cm
    star_pts = []
    for k in range(8):
        a = k * math.pi / 4.0
        rad = r_star if k % 2 == 0 else r_mid
        star_pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    d.polygon(star_pts, fill=(52, 64, 92, 255), outline=(92, 168, 232, 255), width=5)

    # Subtle spin wear arcs near center battle floor (authentic stadium scuffing)
    for k in range(10):
        rr = int((2.8 + k * 0.85) * px_per_cm)
        a0 = (k * 47) % 360
        d.arc((cx - rr, cy - rr, cx + rr, cy + rr), start=a0, end=a0 + 65, fill=(116, 128, 156, 255), width=2)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)


def make_arena_deck_texture(out_path):
    """2048x2048 planar top-down tech-deck floor texture (world span -115..+115 cm)."""
    S = 2048
    cx, cy = S // 2, S // 2
    px_per_cm = S / 230.0  # spans r <= 115 cm

    img = Image.new("RGBA", (S, S), (18, 22, 38, 255))
    d = ImageDraw.Draw(img)

    # Concentric deck floor zones
    for r_cm, fill_col in (
        (114.0, (16, 20, 36, 255)),
        (78.0,  (22, 28, 48, 255)),
        (56.0,  (26, 33, 56, 255)),
        (38.0,  (20, 26, 46, 255)),
        (30.5,  (34, 42, 68, 255)),
    ):
        rr = int(r_cm * px_per_cm)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=fill_col, outline=(48, 62, 102, 255), width=4)

    # 12 radial expansion panel joints + glowing power conduit lines toward spotlight towers
    for k in range(12):
        a = k * math.pi / 6.0 + math.pi / 12.0
        r0 = 28.0 * px_per_cm
        r1 = 80.0 * px_per_cm
        conduit_col = (52, 206, 245, 255) if k % 2 == 0 else (235, 72, 60, 255)
        d.line(
            [(cx + r0 * math.cos(a), cy + r0 * math.sin(a)),
             (cx + r1 * math.cos(a), cy + r1 * math.sin(a))],
            fill=conduit_col, width=6,
        )
        # Neighboring dark panel seam lines
        for off in (-0.12, 0.12):
            d.line(
                [(cx + 25.0 * px_per_cm * math.cos(a + off), cy + 25.0 * px_per_cm * math.sin(a + off)),
                 (cx + 112.0 * px_per_cm * math.cos(a + off), cy + 112.0 * px_per_cm * math.sin(a + off))],
                fill=(10, 12, 24, 255), width=4,
            )

    # Caution perimeter ring around stadium pedestal (r=28..30 cm)
    r_haz = int(28.8 * px_per_cm)
    for k in range(36):
        a0 = k * 10
        col = (240, 182, 42, 255) if k % 2 == 0 else (20, 22, 34, 255)
        d.arc((cx - r_haz, cy - r_haz, cx + r_haz, cy + r_haz), start=a0, end=a0 + 6, fill=col, width=10)

    # Blue (Dragoon -X) & Red (Dranzer +X) floor launch lane markings
    d.arc((cx - int(36 * px_per_cm), cy - int(36 * px_per_cm),
           cx + int(36 * px_per_cm), cy + int(36 * px_per_cm)),
          start=152, end=208, fill=(42, 136, 255, 255), width=14)
    d.arc((cx - int(36 * px_per_cm), cy - int(36 * px_per_cm),
           cx + int(36 * px_per_cm), cy + int(36 * px_per_cm)),
          start=-28, end=28, fill=(242, 56, 56, 255), width=14)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)


def main():
    make_stadium_dish_texture(os.path.join(ROOT, "20_arena", "textures", "T_Stadium_Dish.png"))
    make_arena_deck_texture(os.path.join(ROOT, "20_arena", "textures", "T_Arena_Deck.png"))
    print("Generated 20_arena textures.")


if __name__ == "__main__":
    main()
