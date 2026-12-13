"""Build v7 Cinematic Shots (570 frames = 19.0s @ 30fps) in 40_shots/v7/.

Improvements over v2/v6:
- shot01 has 48-frame (1.60s) empty-arena countdown glide BEFORE launch drop at f49!
- Organic centripetal banking lean into turns & off-center asymmetric clash points.
- shot06 Dragoon climbs upper bowl wall & dive-bombs Dranzer -> 5-part Burst Finish
  with realistic wall-slope deflection & metallic disk settle.
- Clean cinematic cameras (no nauseous 360 spin, no Dutch tilt).
"""
import argparse
import json
import math
import os
import sys
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import toon_style as ts   # noqa: E402
import arena_math as am   # noqa: E402

PARTS = [
    ("bit_chip.blend", "BitChip"),
    ("attack_ring.blend", "AttackRing"),
    ("weight_disk.blend", "WeightDisk"),
    ("spin_gear.blend", "SpinGear"),
    ("blade_base.blend", "BladeBase"),
]


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def snap_out(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3.0


def enforce_blade_separation(p1, p2, min_dist=4.74):
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    d = math.hypot(dx, dy)
    if d < min_dist:
        ux, uy = (1.0, 0.0) if d < 1e-4 else (dx / d, dy / d)
        push = 0.5 * (min_dist - d)
        p1 = (p1[0] - ux * push, p1[1] - uy * push)
        p2 = (p2[0] + ux * push, p2[1] + uy * push)
    return p1, p2


def link_arena_and_blades(sc):
    for rel_path, cname in (
        (os.path.join("20_arena", "stadium.blend"), "Asset_Arena_Stadium"),
        (os.path.join("20_arena", "backdrop.blend"), "Asset_Arena_Backdrop"),
    ):
        fpath = os.path.join(ROOT, rel_path)
        with bpy.data.libraries.load(fpath, link=True) as (df, dt):
            dt.collections = [cname]
        for c in dt.collections:
            if c is not None:
                sc.collection.children.link(c)

    rigs = {}
    for blade_name in ("dragoon", "dranzer"):
        cap = blade_name.capitalize()
        root_ob = bpy.data.objects.new(f"{cap}_Root", None)
        wob_ob = bpy.data.objects.new(f"{cap}_Wobble", None)
        spin_ob = bpy.data.objects.new(f"{cap}_Spin", None)
        sc.collection.objects.link(root_ob)
        sc.collection.objects.link(wob_ob)
        sc.collection.objects.link(spin_ob)
        wob_ob.parent = root_ob
        spin_ob.parent = wob_ob

        inst_map = {}
        for fn, part_cap in PARTS:
            fpath = os.path.join(ROOT, "10_blades", blade_name, fn)
            cname = f"Asset_{cap}_{part_cap}"
            with bpy.data.libraries.load(fpath, link=True) as (df, dt):
                dt.collections = [cname]
            for c in dt.collections:
                if c is not None:
                    inst = bpy.data.objects.new(f"{cap}_{part_cap}_Inst", None)
                    inst.instance_type = "COLLECTION"
                    inst.instance_collection = c
                    inst.parent = spin_ob
                    sc.collection.objects.link(inst)
                    inst_map[part_cap] = inst

        rigs[blade_name] = {"root": root_ob, "wobble": wob_ob, "spin": spin_ob, "parts": inst_map}
    return rigs


def align_root_to_bowl(x, y, z_extra=0.0, normal_blend=0.86, extra_tilt_euler=None):
    r = math.hypot(x, y)
    z = am.stadium_z(r) + z_extra
    n = am.stadium_surface_normal(x, y)
    blended = (n * normal_blend + Vector((0.0, 0.0, 1.0 - normal_blend))).normalized()
    q = blended.to_track_quat("Z", "Y")
    if extra_tilt_euler is not None:
        q = q @ extra_tilt_euler.to_quaternion()
    return Vector((x, y, z)), q.to_euler()


# ==============================================================================
# 8 CINEMATIC SHOTS (total = 570 frames = 19.0s @ 30fps)
# ==============================================================================

def eval_shot01(f):
    """Countdown (1..58 empty arena -> finishes at 1.93s AFTER 'GO SHOOT!!') -> Launch Drop (59..67) -> Curve (68..90)."""
    if f <= 58:
        # Hold blades high & hidden during entire "3, 2, 1, GO SHOOT!!" (0.06..1.90s)
        drop_z = 95.0
        p1 = (-12.8, 0.0)
        p2 = (12.8, 0.0)
        wob1 = wob2 = (0.0, 0.0)
        sr1 = sr2 = 0.0
    else:
        fl = f - 58  # 1..32
        if fl <= 8:
            u = (fl - 1) / 7.0
            drop_z = 11.5 * ((1.0 - u) ** 2.2)
        elif fl <= 14:
            u = (fl - 8) / 6.0
            drop_z = 0.65 * math.sin(math.pi * u)
        else:
            drop_z = 0.0

        u_sp = snap_out(max(0.0, (fl - 7) / 25.0))
        r = lerp(12.6, 10.6, u_sp)
        ang = 1.45 * u_sp
        p1 = (r * math.cos(math.pi + ang), r * math.sin(math.pi + ang))
        p2 = (r * math.cos(ang), r * math.sin(ang))
        p1, p2 = enforce_blade_separation(p1, p2)

        wob_a = lerp(0.16, 0.04, smoothstep(fl / 26.0))
        wob1 = (wob_a * math.sin(fl * 0.50), wob_a * math.cos(fl * 0.44))
        wob2 = (wob_a * math.cos(fl * 0.46), wob_a * math.sin(fl * 0.42))
        sr1 = sr2 = 1.85

    # Camera: low rim glide during countdown -> pulls wide (26mm, dist 43) so BOTH blades frame cleanly at touchdown!
    if f <= 58:
        u_c = smoothstep((f - 1) / 57.0)
        cam_az = lerp(-1.82, -1.57, u_c)
        cam_dist = lerp(31.0, 43.0, u_c)
        cam_z = lerp(13.5, 20.5, u_c)
        lens = lerp(40.0, 26.0, u_c)
        mid = Vector((0.0, 0.0, lerp(4.6, 3.0, u_c)))
    else:
        u_c = smoothstep((f - 58) / 32.0)
        cam_az = lerp(-1.57, -1.45, u_c)
        cam_dist = lerp(43.0, 38.0, u_c)
        cam_z = lerp(20.5, 17.0, u_c)
        lens = lerp(26.0, 28.0, u_c)
        shake = 0.45 * math.sin(f * 3.2) if 66 <= f <= 72 else 0.0
        cam_z += shake
        mid = Vector((0.0, 0.0, 2.8))

    cam_loc = Vector((cam_dist * math.cos(cam_az), cam_dist * math.sin(cam_az), cam_z))
    return p1, p2, drop_z, drop_z, wob1, wob2, sr1, sr2, cam_loc, mid, lens, None, None


def eval_shot02(f):
    """Asymmetric High-Speed Ridge Chase (1..65, 2.17s) with banking lean."""
    t = (f - 1) / 64.0
    ang = 0.4 + t * 1.75 * math.pi
    r1 = 11.0 + 2.2 * math.sin(t * 2.5 * math.pi)
    r2 = 12.6 - 1.5 * math.cos(t * 2.5 * math.pi)
    p1 = (r1 * math.cos(ang), r1 * math.sin(ang))
    p2 = (r2 * math.cos(ang + math.pi * 0.78), r2 * math.sin(ang + math.pi * 0.78))
    p1, p2 = enforce_blade_separation(p1, p2)

    wob1 = (0.06 * math.sin(f * 0.38), 0.06 * math.cos(f * 0.34))
    wob2 = (0.05 * math.cos(f * 0.35), 0.05 * math.sin(f * 0.31))

    cam_az = lerp(-1.70, -1.48, smoothstep(t))
    cam_loc = Vector((36.5 * math.cos(cam_az), 36.5 * math.sin(cam_az), 16.5))
    mid = Vector((0.0, 0.0, 2.6))
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.85, 1.80, cam_loc, mid, 30.0, None, None


def eval_shot03(f):
    """Hero Close-Up Dragoon Banking & Diving Inward (1..50, 1.67s)."""
    t = (f - 1) / 49.0
    u = t ** 1.55
    r1 = lerp(13.8, 4.5, u)
    a1 = -2.0 + 1.25 * u
    p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
    p2 = (-4.5, 5.5)
    p1, p2 = enforce_blade_separation(p1, p2)

    # Strong dynamic banking lean inward during turn
    wob1 = (0.12 * math.sin(f * 0.32), -0.14 * (1.0 - 0.5 * t))
    wob2 = (0.03 * math.cos(f * 0.3), 0.03 * math.sin(f * 0.3))

    cam_loc = Vector((p1[0] * 0.35 - 5.5, p1[1] * 0.35 - 12.2, 11.4))
    target = Vector((p1[0], p1[1], am.stadium_z(math.hypot(*p1)) + 1.2))
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.95, 1.75, cam_loc, target, 46.0, None, None


def eval_shot04(f):
    """Off-Center Clash #1 + 3-Frame Hitstop + Slope Ricochet (1..65, 2.17s)."""
    cx_off, cy_off = 2.2, -1.6
    if f < 24:
        u = (f - 1) / 22.0
        r = lerp(10.0, 2.38, u ** 1.8)
        ang = lerp(-0.4, 0.28, u)
        sr_m = 1.0
    elif f <= 26:
        r, ang, sr_m = 2.38, 0.28, 0.08
    else:
        u = snap_out((f - 26) / 39.0)
        r = lerp(2.38, 11.4, u)
        ang = 0.28 + 0.72 * u
        sr_m = lerp(0.2, 1.0, min(1.0, u * 2.0))

    p1 = (cx_off + r * math.cos(ang), cy_off + r * math.sin(ang))
    p2 = (cx_off + r * math.cos(ang + math.pi), cy_off + r * math.sin(ang + math.pi))
    p1, p2 = enforce_blade_separation(p1, p2)

    wob_s = 0.11 if 24 <= f <= 38 else 0.035
    wob1 = (wob_s * math.sin(f * 0.36), wob_s * math.cos(f * 0.32))
    wob2 = (-wob_s * math.sin(f * 0.36), -wob_s * math.cos(f * 0.32))

    sx = sz = 0.0
    if 24 <= f <= 32:
        dec = 1.0 - (f - 24) / 8.0
        sx = 0.65 * dec * math.sin(f * 3.2)
        sz = 0.50 * dec * math.cos(f * 3.7)
    cam_loc = Vector((cx_off * 0.5 + sx, -23.8, 9.8 + sz))
    mid = Vector((cx_off + sx * 0.3, cy_off, 2.1 + sz * 0.3))
    lens = 45.0 if f <= 26 else lerp(45.0, 37.0, snap_out((f - 26) / 39.0))
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.85 * sr_m, 1.85 * sr_m, cam_loc, mid, lens, None, None


def eval_shot05(f):
    """Off-Center Rapid Exchange (2x Violent Ricochets @ f22 & f50, 1..75, 2.50s)."""
    ox, oy = -1.8, 1.4
    if f < 22:
        u = (f - 1) / 20.0
        r = lerp(10.2, 2.38, u ** 1.75)
        ang = lerp(-0.85, 0.18, u)
        sr_m = 1.0
    elif f <= 24:
        r, ang, sr_m = 2.38, 0.18, 0.08
    elif f < 50:
        u = (f - 24) / 26.0
        arc = math.sin(math.pi * u) ** 0.65
        r = lerp(2.38, 8.6, arc)
        ang = 0.18 + 1.25 * u
        sr_m = 1.0
    elif f <= 52:
        r, ang, sr_m = 2.38, 1.43, 0.08
    else:
        u = snap_out((f - 52) / 23.0)
        r = lerp(2.38, 10.6, u)
        ang = 1.43 + 0.65 * u
        sr_m = 1.0

    p1 = (ox + r * math.cos(ang), oy + r * math.sin(ang))
    p2 = (ox + r * math.cos(ang + math.pi), oy + r * math.sin(ang + math.pi))
    p1, p2 = enforce_blade_separation(p1, p2)

    wob1 = (0.065 * math.sin(f * 0.44), 0.065 * math.cos(f * 0.40))
    wob2 = (0.065 * math.cos(f * 0.42), 0.065 * math.sin(f * 0.38))

    shake = 0.0
    for fc in (22, 50):
        if fc <= f <= fc + 6:
            shake = 0.60 * (1.0 - (f - fc) / 6.0) * math.sin(f * 3.5)

    t = (f - 1) / 74.0
    cam_az = lerp(-1.56, -1.34, smoothstep(t))
    cam_loc = Vector((28.5 * math.cos(cam_az) + shake, 28.5 * math.sin(cam_az), 12.6 + shake * 0.7))
    mid = Vector((ox * 0.5, oy * 0.5, 2.2))
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.90 * sr_m, 1.90 * sr_m, cam_loc, mid, 35.0, None, None


DRANZER_BURST_PARTS = {
    # Keep ALL 5 shattered pieces inside the mid-dish/upper-dish (y >= -3.5) so none clip foreground camera!
    # part: (pivot_z, half_h, target_xy, peak_z_extra, rot_vel_xyz, rest_rot_xyz)
    "BitChip":    (2.55, 0.36, (-5.8,  7.2), 11.5, (0.36, 0.30, 0.58), (3.02, 0.15, 1.1)),
    "AttackRing": (2.15, 0.78, (-10.2, -1.2), 8.2, (0.26, -0.32, 0.44), (0.68, -0.25, 2.3)),
    "WeightDisk": (1.70, 0.62, (-7.4,  3.2),  5.8, (0.18, 0.15, 0.50), (-0.18, 0.24, 0.7)),
    "SpinGear":   (1.35, 0.45, ( 5.2,  7.6),  7.6, (-0.30, 0.28, 0.52), (1.35, 0.45, 1.9)),
    "BladeBase":  (0.55, 0.72, ( 6.8, -2.4),  5.4, (0.24, -0.22, 0.40), (1.28, -0.25, 0.4)),
}


def eval_burst_part_world(part_name, p0_world, rot0_euler, dt):
    pivot_z, half_h, target_xy, peak_z, rvel, rest_rot = DRANZER_BURST_PARTS[part_name]
    if dt <= 0:
        return p0_world, rot0_euler
    dur = 40.0
    u = min(1.0, dt / dur)
    u_xy = 1.0 - (1.0 - u) ** 1.90
    x = lerp(p0_world.x, target_xy[0], u_xy)
    y = lerp(p0_world.y, target_xy[1], u_xy)
    r = math.hypot(x, y)
    z_floor = am.stadium_z(r) + half_h

    if u < 0.55:
        ub = u / 0.55
        z_arch = peak_z * 4.0 * ub * (1.0 - ub)
        z = lerp(p0_world.z, z_floor, ub) + z_arch
    elif u < 0.86:
        ub = (u - 0.55) / 0.31
        z = z_floor + (peak_z * 0.24) * math.sin(math.pi * ub)
    else:
        z = z_floor
    z = max(z, z_floor)

    if u < 0.86:
        rx = rot0_euler.x + rvel[0] * dt
        ry = rot0_euler.y + rvel[1] * dt
        rz = rot0_euler.z + rvel[2] * dt
    else:
        us = smoothstep((u - 0.86) / 0.14)
        rx = lerp(rot0_euler.x + rvel[0] * (dur * 0.86), rest_rot[0], us)
        ry = lerp(rot0_euler.y + rvel[1] * (dur * 0.86), rest_rot[1], us)
        rz = lerp(rot0_euler.z + rvel[2] * (dur * 0.86), rest_rot[2], us)

    return Vector((x, y, z)), Euler((rx, ry, rz), "XYZ")


def eval_shot06(f):
    """High-Wall Dive Bomb -> Gridlock -> 5-Part Shatter Burst Finish (1..95, 3.17s)."""
    if f < 28:
        # Dragoon climbs outer wall r=15.4 then dives hard down the slope!
        u = (f - 1) / 26.0
        r1 = lerp(15.4, 2.36, u ** 1.85)
        r2 = lerp(10.5, 2.36, u ** 1.55)
        ang = lerp(-0.55, 0.35, u)
        sr_m = 1.15
    elif f <= 42:
        u = (f - 28) / 14.0
        vib = 0.15 * math.sin(f * 2.5)
        r1 = 2.36 + vib
        r2 = 2.36 - vib
        ang = 0.35 + 0.12 * u
        sr_m = 0.55
    elif f <= 45:
        r1, r2, ang, sr_m = 2.36, 2.38, 0.47, 0.08
    else:
        u = snap_out((f - 45) / 50.0)
        r1 = lerp(2.36, 1.85, u)
        r2 = 2.38
        ang = 0.47 + 0.35 * u
        sr_m = 1.0

    p1 = (r1 * math.cos(ang), r1 * math.sin(ang))
    p2 = (r2 * math.cos(ang + math.pi), r2 * math.sin(ang + math.pi))
    if f < 44:
        p1, p2 = enforce_blade_separation(p1, p2)

    wob_a = 0.10 if 28 <= f <= 46 else 0.025
    wob1 = (wob_a * 0.6 * math.sin(f * 0.32), wob_a * 0.6 * math.cos(f * 0.29))
    wob2 = (wob_a * math.cos(f * 0.36), wob_a * math.sin(f * 0.33)) if f < 43 else (0.0, 0.0)

    if f <= 44:
        u = (f - 1) / 43.0
        cam_dist = lerp(30.0, 21.5, smoothstep(u))
        cam_z = lerp(13.5, 9.6, smoothstep(u))
        lens = lerp(36.0, 48.0, smoothstep(u))
    else:
        u = snap_out((f - 44) / 51.0)
        cam_dist = lerp(21.5, 37.5, u)
        cam_z = lerp(9.6, 20.0, u)
        lens = lerp(48.0, 32.0, u)

    sx = sz = 0.0
    if 43 <= f <= 57:
        dec = 1.0 - (f - 43) / 14.0
        sx = 0.95 * dec * math.sin(f * 3.1)
        sz = 0.72 * dec * math.cos(f * 3.6)

    cam_loc = Vector((sx - 2.0, -cam_dist, cam_z + sz))
    mid = Vector((sx * 0.3 - 2.2, 0.5, 2.2 + sz * 0.3))
    sr2 = 1.85 * sr_m if f < 43 else 0.0
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.85 * sr_m, sr2, cam_loc, mid, lens, None, None


def eval_shot07(f):
    """Scattered Wreckage Drift (1..65, 2.17s): slow dramatic pan across broken pieces."""
    t = (f - 1) / 64.0
    p1 = (1.5 * math.cos(t * 2.0), 1.5 * math.sin(t * 2.0))
    p2 = (0.0, 0.0)
    wob1 = (0.015 * math.sin(f * 0.25), 0.015 * math.cos(f * 0.25))
    wob2 = (0.0, 0.0)

    cam_loc = Vector((lerp(-1.5, -5.8, smoothstep(t)), lerp(-27.5, -24.2, smoothstep(t)), lerp(14.8, 11.8, smoothstep(t))))
    target = Vector((lerp(-5.0, -7.4, smoothstep(t)), lerp(0.5, 1.8, smoothstep(t)), 2.0))
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.65, 0.0, cam_loc, target, 38.0, None, None


def eval_shot08(f):
    """Hero Finish (1..65, 2.17s): dignified low-angle push-in on victorious Dragoon."""
    t = (f - 1) / 64.0
    p1 = (1.1 * math.cos(t * 2.0), 1.1 * math.sin(t * 2.0))
    p2 = (0.0, 0.0)
    wob1 = (0.012 * math.sin(f * 0.25), 0.012 * math.cos(f * 0.25))
    wob2 = (0.0, 0.0)

    cam_dist = lerp(22.5, 17.5, smoothstep(t))
    cam_z = lerp(9.4, 7.6, smoothstep(t))
    cam_loc = Vector((-4.5, -cam_dist, cam_z))
    target = Vector((p1[0], p1[1], am.stadium_z(1.1) + 1.35))
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.70, 0.0, cam_loc, target, 44.0, None, None


SHOT_SPECS = [
    ("shot01", "shot01_launch.blend",   1, 90, eval_shot01),
    ("shot02", "shot02_chase.blend",    1, 65, eval_shot02),
    ("shot03", "shot03_closeup.blend",  1, 50, eval_shot03),
    ("shot04", "shot04_clash1.blend",   1, 65, eval_shot04),
    ("shot05", "shot05_exchange.blend", 1, 75, eval_shot05),
    ("shot06", "shot06_climax.blend",   1, 95, eval_shot06),
    ("shot07", "shot07_wreckage.blend", 1, 65, eval_shot07),
    ("shot08", "shot08_finish.blend",   1, 65, eval_shot08),
]


def build_shot(shot_id, filename, f_start, f_end, eval_fn):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = ts.setup_scene_defaults(samples=12, res_x=1080, res_y=1920, fps=30)
    sc.frame_start = f_start
    sc.frame_end = f_end
    if hasattr(sc.eevee, "shadow_ray_count"):
        sc.eevee.shadow_ray_count = 2

    ts.rig_lighting_standard(sc)
    rigs = link_arena_and_blades(sc)

    cam_d = bpy.data.cameras.new("Shot_Cam")
    cam_d.clip_start = 0.5
    cam_d.clip_end = 500.0
    cam = bpy.data.objects.new("Shot_Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    spin1 = 0.0
    spin2 = 0.0
    prev_rot1 = prev_rot2 = prev_crot = None
    burst_origin = {}
    prev_part_rot = {}

    for f in range(f_start, f_end + 1):
        p1, p2, z1_ex, z2_ex, wob1, wob2, sr1, sr2, cam_loc, target, lens, top1, top2 = eval_fn(f)
        spin1 += sr1
        spin2 -= sr2

        sc.frame_set(f)

        # Hide blades completely during shot01 pre-launch countdown (f<=58)
        hide_pre = (shot_id == "shot01" and f <= 58)
        for bname in ("dragoon", "dranzer"):
            for ob in rigs[bname]["parts"].values():
                ob.hide_render = hide_pre
                ob.hide_viewport = hide_pre
                ob.keyframe_insert("hide_render", frame=f)
                ob.keyframe_insert("hide_viewport", frame=f)

        loc1, rot1 = align_root_to_bowl(p1[0], p1[1], z1_ex, extra_tilt_euler=top1)
        if prev_rot1 is not None:
            rot1.make_compatible(prev_rot1)
        prev_rot1 = rot1.copy()
        rigs["dragoon"]["root"].location = loc1
        rigs["dragoon"]["root"].rotation_euler = rot1
        rigs["dragoon"]["root"].keyframe_insert("location", frame=f)
        rigs["dragoon"]["root"].keyframe_insert("rotation_euler", frame=f)
        rigs["dragoon"]["wobble"].rotation_euler = (wob1[0], wob1[1], 0.0)
        rigs["dragoon"]["wobble"].keyframe_insert("rotation_euler", frame=f)
        rigs["dragoon"]["spin"].rotation_euler = (0.0, 0.0, spin1)
        rigs["dragoon"]["spin"].keyframe_insert("rotation_euler", frame=f)

        if shot_id in ("shot07", "shot08"):
            rigs["dranzer"]["root"].location = (0.0, 0.0, 0.0)
            rigs["dranzer"]["root"].rotation_euler = (0.0, 0.0, 0.0)
            rigs["dranzer"]["wobble"].rotation_euler = (0.0, 0.0, 0.0)
            rigs["dranzer"]["spin"].rotation_euler = (0.0, 0.0, 0.0)
        elif not (shot_id == "shot06" and f >= 43):
            loc2, rot2 = align_root_to_bowl(p2[0], p2[1], z2_ex, extra_tilt_euler=top2)
            if prev_rot2 is not None:
                rot2.make_compatible(prev_rot2)
            prev_rot2 = rot2.copy()
            rigs["dranzer"]["root"].location = loc2
            rigs["dranzer"]["root"].rotation_euler = rot2
            rigs["dranzer"]["wobble"].rotation_euler = (wob2[0], wob2[1], 0.0)
            rigs["dranzer"]["spin"].rotation_euler = (0.0, 0.0, spin2)

        rigs["dranzer"]["root"].keyframe_insert("location", frame=f)
        rigs["dranzer"]["root"].keyframe_insert("rotation_euler", frame=f)
        rigs["dranzer"]["wobble"].keyframe_insert("rotation_euler", frame=f)
        rigs["dranzer"]["spin"].keyframe_insert("rotation_euler", frame=f)

        bpy.context.view_layer.update()

        m_spin_inv = rigs["dranzer"]["spin"].matrix_world.inverted()
        for part_name, inst_ob in rigs["dranzer"]["parts"].items():
            pivot_z, half_h, target_xy, _pk, _rv, rest_rot = DRANZER_BURST_PARTS[part_name]
            if shot_id == "shot06" and f >= 43:
                if part_name not in burst_origin:
                    m_spin = rigs["dranzer"]["spin"].matrix_world
                    c0 = m_spin @ Vector((0.0, 0.0, pivot_z))
                    r0 = m_spin.to_3x3().to_euler()
                    burst_origin[part_name] = (c0, r0)
                c0, r0 = burst_origin[part_name]
                cw, rw = eval_burst_part_world(part_name, c0, r0, f - 43)
                if part_name in prev_part_rot:
                    rw.make_compatible(prev_part_rot[part_name])
                prev_part_rot[part_name] = rw.copy()
                m_w = Matrix.Translation(cw) @ rw.to_matrix().to_4x4() @ Matrix.Translation((0.0, 0.0, -pivot_z))
                m_loc = m_spin_inv @ m_w
                loc_p, rot_p_q, _ = m_loc.decompose()
                inst_ob.location = loc_p
                inst_ob.rotation_euler = rot_p_q.to_euler()
            elif shot_id in ("shot07", "shot08"):
                z_rest = am.stadium_z(math.hypot(*target_xy)) + half_h
                cw = Vector((target_xy[0], target_xy[1], z_rest))
                rw = Euler(rest_rot, "XYZ")
                m_w = Matrix.Translation(cw) @ rw.to_matrix().to_4x4() @ Matrix.Translation((0.0, 0.0, -pivot_z))
                loc_p, rot_p_q, _ = m_w.decompose()
                inst_ob.location = loc_p
                inst_ob.rotation_euler = rot_p_q.to_euler()
            else:
                inst_ob.location = (0.0, 0.0, 0.0)
                inst_ob.rotation_euler = (0.0, 0.0, 0.0)
            inst_ob.keyframe_insert("location", frame=f)
            inst_ob.keyframe_insert("rotation_euler", frame=f)

        r_cam = math.hypot(cam_loc.x, cam_loc.y)
        if r_cam > 21.0 and cam_loc.z < 9.2:
            cam_loc.z = 9.2

        fwd = (target - cam_loc).normalized()
        crot = fwd.to_track_quat("-Z", "Y").to_euler()
        if prev_crot is not None:
            crot.make_compatible(prev_crot)
        prev_crot = crot.copy()
        cam.location = cam_loc
        cam.rotation_euler = crot
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.lens = lens
        cam.data.keyframe_insert("lens", frame=f)

    out_path = os.path.join(ROOT, "40_shots", "v7", filename)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    return out_path


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    args = ap.parse_args(argv)
    only = set(args.only) if args.only else None

    paths = []
    for sid, fn, fs, fe, ev in SHOT_SPECS:
        if only and sid not in only:
            continue
        paths.append(build_shot(sid, fn, fs, fe, ev))
    print("@@JSON@@ " + json.dumps({"ok": True, "shots": len(paths), "total_frames": sum(x[3] for x in SHOT_SPECS)}))


if __name__ == "__main__":
    main()
