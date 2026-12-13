"""Generate dynamic, asymmetric 2x-supersampled Anime Bit-Beast Sprites (Seiryuu & Suzaku)
with clean silhouettes, directional cel-shading, and zero clunky interior borders.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def scale_pts(pts, s=2.0):
    return [(x * s, y * s) for (x, y) in pts]


def add_glow_and_core(base_img, draw_fn, blur_r=22):
    glow = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    core = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(glow), ImageDraw.Draw(core))
    glow = glow.filter(ImageFilter.GaussianBlur(blur_r))
    out = Image.alpha_composite(base_img, glow)
    out = Image.alpha_composite(out, core)
    return out


def build_seiryuu(out_path):
    """Azure Dragon (Seiryuu) — open dynamic S-curve lunging left, extended claws, cel-shaded."""
    S = 2048
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 1. Spiritual Vortex Halo
    def draw_aura(gd, cd):
        cx, cy = 1024, 1024
        for r, w, col in ((840, 14, (35, 215, 255, 160)), (755, 8, (180, 248, 255, 130))):
            gd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=w)
            cd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(225, 253, 255, 95), width=4)
        for i in range(32):
            a = i * (2.0 * math.pi / 32.0)
            r0 = 735
            r1 = 965 if i % 2 == 0 else 875
            da = 0.045
            poly = [
                (cx + r0 * math.cos(a - da), cy + r0 * math.sin(a - da)),
                (cx + r1 * math.cos(a + 0.04), cy + r1 * math.sin(a + 0.04)),
                (cx + r0 * math.cos(a + da), cy + r0 * math.sin(a + da)),
            ]
            gd.polygon(poly, fill=(30, 175, 255, 145))
            cd.polygon(poly, fill=(135, 245, 255, 85))

    img = add_glow_and_core(img, draw_aura, blur_r=28)

    # 2. Uncoiled Dynamic S-Curve Dragon Body + Bold Outstretched Claws
    def draw_dragon(gd, cd):
        ink = (8, 16, 46, 250)
        shadow = (14, 48, 155, 238)
        mid = (28, 128, 255, 242)
        belly = (165, 245, 255, 246)
        rim = (115, 242, 255, 250)
        white = (245, 254, 255, 255)

        # Sweeping open S-curve spine from upper-left head down-right and whipping tail up-right
        spine = scale_pts([
            (410, 320), (540, 290), (630, 410), (575, 565), (675, 690),
            (825, 650), (920, 495), (965, 315), (900, 190),
            (850, 345), (765, 515), (665, 545), (705, 385), (585, 210), (425, 225),
        ])
        gd.polygon(spine, fill=(32, 165, 255, 220))
        cd.polygon(spine, fill=mid, outline=ink, width=10)

        # Directional cel shadow along underside of S-curve
        spine_sh = scale_pts([
            (540, 360), (615, 425), (575, 565), (675, 690), (825, 650), (920, 495),
            (890, 560), (770, 725), (610, 735), (510, 575), (545, 435),
        ])
        cd.polygon(spine_sh, fill=shadow)

        # Contrasting ice-cyan segmented underbelly along neck & chest
        belly_pts = scale_pts([
            (405, 345), (495, 425), (515, 555), (595, 680), (725, 695),
            (685, 645), (580, 545), (555, 415), (465, 330),
        ])
        cd.polygon(belly_pts, fill=belly)

        # Dorsal razor fins along upper spine (rim-lit)
        for fin in (
            [(585, 210), (660, 115), (650, 235)],
            [(665, 265), (755, 175), (725, 305)],
            [(715, 355), (815, 295), (765, 405)],
            [(860, 340), (945, 240), (920, 385)],
            [(915, 465), (995, 415), (945, 520)],
        ):
            pts_f = scale_pts(fin)
            gd.polygon(pts_f, fill=rim)
            cd.polygon(pts_f, fill=rim, outline=ink, width=7)

        # Whipping Tail Spear Tip (upper-right)
        tail_tip = scale_pts([(900, 190), (985, 85), (965, 315), (920, 235)])
        gd.polygon(tail_tip, fill=rim)
        cd.polygon(tail_tip, fill=white, outline=ink, width=7)

        # Fierce Roaring Head Lunging Left
        upper_head = scale_pts([
            (465, 265), (345, 225), (195, 250), (110, 320), (175, 370),
            (315, 345), (435, 355), (510, 310),
        ])
        lower_jaw = scale_pts([
            (415, 365), (295, 405), (165, 455), (145, 495), (245, 500),
            (375, 455), (470, 405),
        ])
        gd.polygon(upper_head, fill=(45, 210, 255, 220))
        cd.polygon(upper_head, fill=mid, outline=ink, width=10)
        cd.polygon(lower_jaw, fill=shadow, outline=ink, width=10)

        # Razor white fangs
        for fang in (
            [(180, 362), (198, 412), (220, 356)],
            [(260, 348), (275, 396), (298, 344)],
            [(200, 455), (218, 412), (240, 458)],
            [(285, 442), (302, 402), (324, 442)],
        ):
            cd.polygon(scale_pts(fang), fill=white)

        # Swept Azure Antler Horns
        for horn in (
            [(415, 240), (545, 75), (490, 240)],
            [(465, 265), (645, 115), (545, 275)],
            [(355, 230), (285, 145), (325, 240)],
        ):
            pts_h = scale_pts(horn)
            gd.polygon(pts_h, fill=rim)
            cd.polygon(pts_h, fill=rim, outline=ink, width=8)

        # Flowing Energy Whiskers
        for wh in (
            [(195, 280), (95, 200), (45, 130), (125, 180), (225, 265)],
            [(210, 325), (85, 345), (30, 395), (115, 370), (240, 335)],
        ):
            pts_w = scale_pts(wh)
            gd.polygon(pts_w, fill=rim)
            cd.polygon(pts_w, fill=white)

        # Blazing Gold-White Eye
        eye = scale_pts([(300, 268), (385, 255), (360, 295), (312, 292)])
        gd.polygon(eye, fill=(255, 235, 90, 255))
        cd.polygon(eye, fill=(255, 250, 165, 255), outline=ink, width=4)

        # Bold Outstretched Front Forelimb + 4 Giant Slashing Claws (extending well past torso!)
        arm = scale_pts([
            (475, 495), (335, 535), (205, 615), (255, 675), (395, 595), (515, 555),
        ])
        gd.polygon(arm, fill=(45, 205, 255, 220))
        cd.polygon(arm, fill=mid, outline=ink, width=10)
        cd.polygon(scale_pts([(475, 500), (340, 540), (220, 615), (245, 632), (360, 560), (490, 520)]), fill=rim)

        for cl in (
            [(215, 612), (95, 635), (220, 638)],
            [(225, 635), (90, 695), (242, 658)],
            [(242, 655), (135, 760), (268, 675)],
            [(265, 672), (210, 795), (292, 682)],
        ):
            pts_c = scale_pts(cl)
            gd.polygon(pts_c, fill=rim)
            cd.polygon(pts_c, fill=white, outline=ink, width=6)

    img = add_glow_and_core(img, draw_dragon, blur_r=20)
    out = img.resize((1024, 1024), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out.save(out_path, "PNG")
    return out_path


def build_suzaku(out_path):
    """Vermilion Phoenix (Suzaku) — dynamic 3/4 asymmetric dive pose, layered flame plumes, talons."""
    S = 2048
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 1. Flame Corona Halo
    def draw_aura(gd, cd):
        cx, cy = 1024, 1024
        for r, w, col in ((830, 16, (255, 80, 20, 175)), (740, 10, (255, 215, 65, 145))):
            gd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=w)
            cd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 238, 130, 95), width=4)
        for i in range(28):
            a = i * (2.0 * math.pi / 28.0)
            r0 = 720
            r1 = 965 if i % 2 == 0 else 875
            da = 0.055
            poly = [
                (cx + r0 * math.cos(a - da), cy + r0 * math.sin(a - da)),
                (cx + r1 * math.cos(a + 0.04), cy + r1 * math.sin(a + 0.04)),
                (cx + r0 * math.cos(a + da), cy + r0 * math.sin(a + da)),
            ]
            gd.polygon(poly, fill=(255, 95, 20, 155))
            cd.polygon(poly, fill=(255, 210, 65, 85))

    img = add_glow_and_core(img, draw_aura, blur_r=28)

    # 2. Asymmetric 3/4 Swooping Phoenix (diving forward-left, wings staggered for depth)
    def draw_phoenix(gd, cd):
        ink = (26, 8, 12, 250)
        shadow = (145, 16, 22, 240)
        crimson = (228, 36, 34, 244)
        orange = (255, 118, 22, 246)
        gold = (255, 228, 68, 250)
        white = (255, 252, 224, 255)

        # Back/Right Wing (raised high & sweeping up-right for dynamic 3/4 depth)
        wing_back = scale_pts([
            (545, 445), (675, 275), (875, 115), (780, 265), (945, 215),
            (815, 365), (955, 395), (785, 485), (865, 565), (665, 555), (565, 520),
        ])
        gd.polygon(wing_back, fill=(255, 85, 20, 215))
        cd.polygon(wing_back, fill=shadow, outline=ink, width=10)
        cd.polygon(scale_pts([(565, 460), (700, 315), (860, 215), (765, 360), (855, 415), (685, 485), (585, 505)]), fill=crimson)
        cd.polygon(scale_pts([(580, 475), (705, 360), (795, 315), (725, 410), (625, 485)]), fill=orange)

        # Sweeping Asymmetric Flame Tail Plumes (trailing lower-right)
        tail_outer = scale_pts([
            (565, 575), (675, 765), (610, 695), (775, 885), (575, 755),
            (610, 945), (505, 765), (425, 885), (485, 685), (495, 575),
        ])
        gd.polygon(tail_outer, fill=(255, 90, 20, 220))
        cd.polygon(tail_outer, fill=crimson, outline=ink, width=10)
        cd.polygon(scale_pts([(545, 595), (635, 775), (555, 725), (585, 885), (510, 735), (485, 605)]), fill=gold)

        # Torso & Extended S-Neck (angled forward-left in 3/4 dive)
        torso = scale_pts([
            (465, 425), (565, 415), (605, 555), (535, 645), (445, 595), (430, 495),
        ])
        cd.polygon(torso, fill=crimson, outline=ink, width=10)
        cd.polygon(scale_pts([(530, 440), (595, 555), (535, 640), (485, 610), (535, 535)]), fill=shadow)
        # Golden breast armor highlight
        cd.polygon(scale_pts([(455, 455), (505, 445), (520, 545), (475, 585), (445, 520)]), fill=gold)

        # Extended Phoenix Neck & Fierce Head (3/4 profile facing left!)
        neck = scale_pts([
            (465, 455), (425, 345), (365, 255), (445, 235), (510, 335), (540, 435),
        ])
        cd.polygon(neck, fill=crimson, outline=ink, width=10)
        cd.polygon(scale_pts([(435, 265), (385, 265), (435, 365), (475, 435), (495, 375)]), fill=orange)

        # Swept-back Fiery Crest Plumes
        crest = scale_pts([
            (425, 240), (515, 105), (465, 235), (615, 135), (505, 270), (635, 235), (505, 310),
        ])
        gd.polygon(crest, fill=gold)
        cd.polygon(crest, fill=orange, outline=ink, width=8)
        cd.polygon(scale_pts([(445, 245), (510, 140), (475, 245), (575, 170), (495, 265)]), fill=gold)

        # Head & Sharp Hooked Golden Beak (facing left)
        head = scale_pts([(435, 245), (355, 215), (275, 255), (335, 315), (435, 305)])
        cd.polygon(head, fill=crimson, outline=ink, width=9)
        beak = scale_pts([(295, 245), (210, 295), (295, 305), (325, 275)])
        cd.polygon(beak, fill=white, outline=ink, width=6)

        # Fierce Glowing Golden Eye
        eye = scale_pts([(330, 245), (385, 238), (365, 268), (335, 264)])
        gd.polygon(eye, fill=white)
        cd.polygon(eye, fill=gold, outline=ink, width=4)

        # Front/Left Wing (sweeping dramatically forward & down-left in foreground!)
        wing_front = scale_pts([
            (465, 475), (340, 365), (115, 285), (225, 385), (65, 405),
            (205, 485), (85, 555), (255, 575), (185, 655), (375, 610), (495, 555),
        ])
        gd.polygon(wing_front, fill=(255, 105, 20, 225))
        cd.polygon(wing_front, fill=orange, outline=ink, width=10)
        # Rim-lit golden feather highlights on front wing
        cd.polygon(scale_pts([(455, 485), (345, 395), (175, 340), (265, 425), (175, 465), (335, 535), (465, 535)]), fill=gold)
        cd.polygon(scale_pts([(375, 445), (265, 405), (315, 465), (425, 505)]), fill=white)

        # Sharp Golden Talons beneath Chest (reaching forward!)
        for leg, claws in (
            ([(465, 595), (415, 685), (455, 705), (505, 615)],
             [[(420, 685), (355, 725), (435, 705)], [(435, 695), (385, 775), (455, 708)], [(452, 702), (445, 795), (475, 705)]]),
            ([(525, 615), (510, 705), (545, 715), (565, 625)],
             [[(512, 705), (465, 755), (528, 715)], [(530, 712), (515, 795), (550, 715)]]),
        ):
            cd.polygon(scale_pts(leg), fill=gold, outline=ink, width=7)
            for cl in claws:
                pts_c = scale_pts(cl)
                gd.polygon(pts_c, fill=white)
                cd.polygon(pts_c, fill=white, outline=ink, width=5)

    img = add_glow_and_core(img, draw_phoenix, blur_r=20)
    out = img.resize((1024, 1024), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out.save(out_path, "PNG")
    return out_path


if __name__ == "__main__":
    p1 = build_seiryuu(os.path.join(ROOT, "50_render", "bitbeast_dragoon.png"))
    p2 = build_suzaku(os.path.join(ROOT, "50_render", "bitbeast_dranzer.png"))
    sheet = Image.new("RGB", (2048, 1024), (10, 14, 32))
    im1 = Image.open(p1).convert("RGBA")
    im2 = Image.open(p2).convert("RGBA")
    sheet.paste(im1, (0, 0), im1)
    sheet.paste(im2, (1024, 0), im2)
    sp = os.path.join(ROOT, "50_render", "bitbeast_preview.png")
    sheet.save(sp)
    print("Saved improved Bit-Beasts:", p1, p2, sp)
