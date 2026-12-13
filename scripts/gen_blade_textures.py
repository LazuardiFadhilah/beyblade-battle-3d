"""Generate crisp 1:1 anime Bit Chip & Wing Decal textures for Dragoon S and Dranzer S."""
import math
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_font(size):
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_dragoon_bitchip(out_path):
    """Circular Dragoon S Bit Chip sticker: Cyan ring, Yellow center, Azure Dragon (Seiryuu)."""
    S = 1024
    cx, cy = S // 2, S // 2
    img = Image.new("RGBA", (S, S), (242, 245, 250, 255))
    d = ImageDraw.Draw(img)

    # Cyan outer sticker ring (#12C8E8) + crisp black outline
    d.ellipse((32, 32, S - 32, S - 32), fill=(18, 200, 232, 255), outline=(12, 10, 20, 255), width=14)
    # Bright yellow inner emblem field (#FFE02E)
    d.ellipse((145, 145, S - 145, S - 145), fill=(255, 224, 46, 255), outline=(12, 10, 20, 255), width=12)

    # Radial speed flare inside yellow field
    for k in range(8):
        a = k * math.pi / 4
        x1 = cx + 340 * math.cos(a)
        y1 = cy + 340 * math.sin(a)
        d.polygon([
            (cx, cy),
            (cx + 340 * math.cos(a - 0.08), cy + 340 * math.sin(a - 0.08)),
            (cx + 340 * math.cos(a + 0.08), cy + 340 * math.sin(a + 0.08)),
        ], fill=(255, 242, 120, 255))
    d.ellipse((220, 220, S - 220, S - 220), fill=(255, 214, 30, 255))

    # Stylized Azure Dragon (Seiryuu) — iconic anime Bit Chip silhouette
    # Coiled dragon body + horned head + open jaw + whiskers + crest
    body_pts = [
        (330, 680), (265, 590), (260, 460), (320, 355), (430, 310),
        (560, 310), (675, 365), (725, 470), (690, 585), (600, 650),
        (510, 640), (470, 560), (520, 495), (605, 505), (625, 445),
        (565, 390), (455, 390), (370, 440), (355, 540), (405, 625),
    ]
    d.polygon(body_pts, fill=(24, 96, 238, 255), outline=(12, 10, 20, 255), width=10)

    # Dragon head & horns (upper center-left fierce profile facing left-up)
    head_pts = [
        (375, 475), (305, 410), (295, 330), (360, 270), (485, 260),
        (575, 310), (540, 365), (465, 355), (495, 405), (420, 430),
    ]
    d.polygon(head_pts, fill=(32, 128, 255, 255), outline=(12, 10, 20, 255), width=10)

    # Horns & spines (bright cyan)
    for horn in [
        [(485, 265), (565, 190), (525, 285)],
        [(545, 290), (640, 235), (575, 325)],
        [(625, 345), (710, 310), (665, 380)],
        [(690, 430), (775, 435), (715, 485)],
    ]:
        d.polygon(horn, fill=(46, 232, 255, 255), outline=(12, 10, 20, 255), width=8)

    # Dragon open jaw & red tongue/fire eye
    d.polygon([(315, 355), (245, 370), (305, 415), (370, 395)], fill=(225, 240, 255, 255), outline=(12, 10, 20, 255), width=8)
    d.polygon([(365, 315), (415, 305), (395, 338)], fill=(255, 50, 50, 255), outline=(12, 10, 20, 255), width=6)

    # Top & Bottom label arcs ("YK-07" & "DRAGOON") centered inside cyan ring
    f_top = load_font(44)
    f_bot = load_font(40)
    d.text((cx - 64, 66), "YK-07", font=f_top, fill=(12, 10, 20, 255))
    d.text((cx - 108, S - 114), "DRAGOON", font=f_bot, fill=(12, 10, 20, 255))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)


def make_dranzer_bitchip(out_path):
    """Circular Dranzer S Bit Chip sticker: Green ring, Yellow center, Red Phoenix (Suzaku)."""
    S = 1024
    cx, cy = S // 2, S // 2
    img = Image.new("RGBA", (S, S), (21, 67, 180, 255))
    d = ImageDraw.Draw(img)

    # Green outer sticker ring (#00C853) + black border
    d.ellipse((32, 32, S - 32, S - 32), fill=(0, 200, 83, 255), outline=(12, 10, 20, 255), width=14)
    # Bright yellow inner emblem field (#FFEB3B)
    d.ellipse((145, 145, S - 145, S - 145), fill=(255, 235, 59, 255), outline=(12, 10, 20, 255), width=12)

    # Stylized Crimson Phoenix (Suzaku) — spread wings + sharp crest + tail feathers
    # Left & Right spread wings
    left_wing = [
        (490, 500), (350, 380), (225, 330), (275, 415), (215, 440),
        (295, 495), (245, 540), (365, 560), (470, 565),
    ]
    right_wing = [(S - x, y) for (x, y) in left_wing]
    d.polygon(left_wing, fill=(229, 57, 53, 255), outline=(12, 10, 20, 255), width=10)
    d.polygon(right_wing, fill=(229, 57, 53, 255), outline=(12, 10, 20, 255), width=10)

    # Inner flame accents on wings
    d.polygon([(470, 515), (340, 420), (295, 455), (410, 535)], fill=(255, 140, 26, 255), outline=(12, 10, 20, 255), width=6)
    d.polygon([(554, 515), (684, 420), (729, 455), (614, 535)], fill=(255, 140, 26, 255), outline=(12, 10, 20, 255), width=6)

    # Tail feathers
    tail = [
        (465, 560), (415, 745), (475, 675), (512, 785), (549, 675), (609, 745), (559, 560),
    ]
    d.polygon(tail, fill=(229, 57, 53, 255), outline=(12, 10, 20, 255), width=10)

    # Phoenix torso, chest diamond, & crest head
    torso = [(460, 470), (512, 315), (564, 470), (545, 585), (479, 585)]
    d.polygon(torso, fill=(210, 32, 32, 255), outline=(12, 10, 20, 255), width=10)
    # Head crest + sharp beak
    d.polygon([(485, 355), (445, 255), (512, 305), (579, 255), (539, 355)], fill=(255, 140, 26, 255), outline=(12, 10, 20, 255), width=8)
    d.polygon([(494, 345), (512, 410), (530, 345)], fill=(255, 248, 220, 255), outline=(12, 10, 20, 255), width=6)
    # Eyes with crisp dark outline
    d.polygon([(473, 343), (497, 355), (481, 367)], fill=(255, 255, 255, 255), outline=(12, 10, 20, 255), width=4)
    d.polygon([(551, 343), (527, 355), (543, 367)], fill=(255, 255, 255, 255), outline=(12, 10, 20, 255), width=4)

    f_top = load_font(44)
    f_bot = load_font(40)
    d.text((cx - 58, 66), "DRZ2", font=f_top, fill=(12, 10, 20, 255))
    d.text((cx - 104, S - 114), "DRANZER", font=f_bot, fill=(12, 10, 20, 255))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)


def make_wing_decal(out_path, primary_rgb, mid_rgb, tip_rgb, stripe_rgb, label_text=""):
    """Rich multi-stop anime airbrush wing sticker strip (U=0 inner root -> U=1 outer wing tip)."""
    W, H = 512, 256
    img = Image.new("RGBA", (W, H), (*primary_rgb, 255))
    d = ImageDraw.Draw(img)
    for x in range(W):
        u = x / (W - 1)
        if u < 0.5:
            t = u / 0.5
            c0, c1 = primary_rgb, mid_rgb
        else:
            t = (u - 0.5) / 0.5
            c0, c1 = mid_rgb, tip_rgb
        for y in range(H):
            v = y / (H - 1)
            # Subtle vertical sheen gradient across top bevel of sticker
            sheen = 1.0 + 0.16 * math.sin(v * math.pi)
            r = min(255, int((c0[0] * (1 - t) + c1[0] * t) * sheen))
            g = min(255, int((c0[1] * (1 - t) + c1[1] * t) * sheen))
            b = min(255, int((c0[2] * (1 - t) + c1[2] * t) * sheen))
            d.point((x, y), fill=(r, g, b, 255))
    # Metallic foil speed streaks + crisp anime border + lettering
    d.polygon([(20, 44), (485, 22), (485, 42), (20, 68)], fill=(255, 255, 255, 110))
    d.polygon([(36, 174), (470, 198), (470, 224), (36, 210)], fill=(*stripe_rgb, 255), outline=(12, 10, 20, 255), width=4)
    d.rectangle((0, 0, W - 1, H - 1), outline=(12, 10, 20, 255), width=14)
    if label_text:
        f_lbl = load_font(44)
        d.text((54, 78), label_text, font=f_lbl, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(12, 10, 20, 255))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)


def main():
    make_dragoon_bitchip(os.path.join(ROOT, "10_blades", "dragoon", "textures", "T_Dragoon_BitChip.png"))
    make_wing_decal(
        os.path.join(ROOT, "10_blades", "dragoon", "textures", "T_Dragoon_WingDecal.png"),
        primary_rgb=(240, 32, 40),
        mid_rgb=(135, 16, 36),
        tip_rgb=(20, 18, 30),
        stripe_rgb=(245, 250, 255),
        label_text="DRAGOON",
    )
    make_dranzer_bitchip(os.path.join(ROOT, "10_blades", "dranzer", "textures", "T_Dranzer_BitChip.png"))
    make_wing_decal(
        os.path.join(ROOT, "10_blades", "dranzer", "textures", "T_Dranzer_WingDecal.png"),
        primary_rgb=(220, 30, 36),
        mid_rgb=(255, 118, 20),
        tip_rgb=(255, 240, 62),
        stripe_rgb=(255, 255, 255),
        label_text="DRANZER-S",
    )
    print("Generated all 1:1 anime blade textures.")


if __name__ == "__main__":
    main()
