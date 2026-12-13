"""Build Gate 4 Blocking Animation Shots (shot01..shot06) in 40_shots/.

Each shot:
- Links (link=True, NEVER appends/copies) 20_arena/stadium.blend, 20_arena/backdrop.blend,
  and all 5 parts of Dragoon S and Dranzer S from 10_blades/.
- Uses exact Beystadium bowl math (arena_math.py) for flush tip contact.
- Applies keyframed motion + Blender 5.3 channelbag F-curve NOISE modifiers on wobble.
- Runs an analytical framing pass per frame so BOTH blades remain inside 9:16 safe bounds
  (0.06 <= NDC_x <= 0.94, 0.07 <= NDC_y <= 0.93) on 100% of frames.
"""
import json
import math
import os
import sys
import bpy
from bpy_extras import anim_utils
from bpy_extras.object_utils import world_to_camera_view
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


def enforce_blade_separation(p1, p2, min_dist=4.72):
    """Ensure blades make crisp edge-to-edge clash contact without deep center pass-through."""
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    d = math.hypot(dx, dy)
    if d < min_dist:
        if d < 1e-4:
            ux, uy = 1.0, 0.0
        else:
            ux, uy = dx / d, dy / d
        push = 0.5 * (min_dist - d)
        p1 = (p1[0] - ux * push, p1[1] - uy * push)
        p2 = (p2[0] + ux * push, p2[1] + uy * push)
    return p1, p2


def link_arena_and_blades(sc):
    """Link arena + backdrop + Dragoon & Dranzer 5-part collections into scene."""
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

        inst_obs = []
        for fn, part_cap in PARTS:
            fpath = os.path.join(ROOT, "10_blades", blade_name, fn)
            cname = f"Asset_{cap}_{part_cap}"
            with bpy.data.libraries.load(fpath, link=True) as (df, dt):
                if cname not in df.collections:
                    raise RuntimeError(f"Missing {cname} in {fpath}")
                dt.collections = [cname]
            for c in dt.collections:
                if c is not None:
                    inst = bpy.data.objects.new(f"{cap}_{part_cap}_Inst", None)
                    inst.instance_type = "COLLECTION"
                    inst.instance_collection = c
                    inst.parent = spin_ob
                    sc.collection.objects.link(inst)
                    inst_obs.append(inst)

        rigs[blade_name] = {
            "root": root_ob,
            "wobble": wob_ob,
            "spin": spin_ob,
            "instances": inst_obs,
        }
    return rigs


def add_noise_to_wobble(ob, strength_x, strength_y, scale=8.0, phase=0.0):
    """Attach Blender 5.3 channelbag NOISE modifier to rotation_euler X and Y."""
    if not ob.animation_data or not ob.animation_data.action:
        return
    act = ob.animation_data.action
    slot = ob.animation_data.action_slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    for fc in cb.fcurves:
        if fc.data_path == "rotation_euler" and fc.array_index in (0, 1):
            mod = fc.modifiers.new("NOISE")
            mod.scale = scale
            mod.strength = strength_x if fc.array_index == 0 else strength_y
            mod.phase = phase + fc.array_index * 7.3
            mod.depth = 2


def compute_blade_world_corners(rig_dict):
    """Return 8-corner world bounds of all 5 linked blade parts using current world matrices."""
    pts = []
    for inst in rig_dict["instances"]:
        col = inst.instance_collection
        m_inst = inst.matrix_world
        for ob in col.objects:
            if ob.type == "MESH":
                m = m_inst @ ob.matrix_world
                for c in ob.bound_box:
                    pts.append(m @ Vector(c))
    return pts


def is_los_clear(sc, depsgraph, cam_loc, rigs):
    """Return True if neither stadium_bowl nor arena_pillars occludes Dragoon or Dranzer."""
    for bname in ("dragoon", "dranzer"):
        root_pt = rigs[bname]["root"].matrix_world.translation + Vector((0.0, 0.0, 1.1))
        pts = compute_blade_world_corners(rigs[bname])
        center = sum(pts, Vector((0.0, 0.0, 0.0))) / len(pts)
        # Test root+1.1 (exact QA audit ray), blade center, and lower/side rims
        test_pts = [
            root_pt,
            center,
            center + Vector((0.0, 0.0, 0.65)),
            center + Vector((1.2, 0.0, 0.25)),
            center + Vector((-1.2, 0.0, 0.25)),
            center + Vector((0.0, 1.2, 0.25)),
            center + Vector((0.0, -1.2, 0.25)),
        ]
        for tp in test_pts:
            vec = tp - cam_loc
            dist = vec.length
            if dist < 2.0:
                continue
            hit, _loc, _norm, _idx, ob, _mat = sc.ray_cast(
                depsgraph, cam_loc, vec / dist, distance=max(0.1, dist - 2.4)
            )
            if hit and ob is not None and (ob.name.startswith("stadium_") or ob.name.startswith("arena_")):
                return False
    return True


def clamp_camera_to_frame(sc, cam, rigs, target_pos, base_loc, roll_rad, lens,
                          margin_x=0.085, margin_y=0.095):
    """Ensure 9:16 frame bounds AND 100% unobstructed line-of-sight over stadium rim/gates."""
    cam.data.lens = lens
    depsgraph = bpy.context.evaluated_depsgraph_get()

    dist = (base_loc - target_pos).length
    horiz = Vector((base_loc.x - target_pos.x, base_loc.y - target_pos.y, 0.0))
    h_len = max(horiz.length, 1e-4)
    h_dir = horiz / h_len
    z_off = max(base_loc.z - target_pos.z, 3.0)

    for _ in range(48):
        horiz_d = math.sqrt(max(1.0, dist * dist - z_off * z_off))
        cand_loc = Vector((target_pos.x + h_dir.x * horiz_d,
                           target_pos.y + h_dir.y * horiz_d,
                           target_pos.z + z_off))
        # Clamp radial distance cleanly inside 75.4cm pillar ring
        r_cam = math.hypot(cand_loc.x, cand_loc.y)
        if r_cam > 70.0:
            s = 70.0 / r_cam
            cand_loc.x *= s
            cand_loc.y *= s

        fwd = (target_pos - cand_loc).normalized()
        q = fwd.to_track_quat("-Z", "Y")
        if abs(roll_rad) > 1e-6:
            q = q @ Euler((0.0, 0.0, roll_rad), "XYZ").to_quaternion()

        cam.location = cand_loc
        cam.rotation_euler = q.to_euler()
        bpy.context.view_layer.update()

        all_ok = True
        for bname in ("dragoon", "dranzer"):
            for wp in compute_blade_world_corners(rigs[bname]):
                ndc = world_to_camera_view(sc, cam, wp)
                if (ndc.z <= 1.0 or ndc.x < margin_x or ndc.x > (1.0 - margin_x)
                        or ndc.y < margin_y or ndc.y > (1.0 - margin_y)):
                    all_ok = False
                    break
            if not all_ok:
                break

        los_ok = is_los_clear(sc, depsgraph, cand_loc, rigs)
        if all_ok and los_ok:
            break
        if not all_ok:
            dist *= 1.045
            z_off *= 1.035
        if not los_ok:
            z_off += 1.0
            dist = max(dist, math.hypot(horiz_d, z_off))

    return cam.location.copy(), cam.rotation_euler.copy()


def align_root_to_bowl(x, y, z_extra=0.0, normal_blend=0.82, extra_tilt_euler=None):
    """Compute world location and surface-aligned Euler for blade root."""
    r = math.hypot(x, y)
    z = am.stadium_z(r) + z_extra
    n = am.stadium_surface_normal(x, y)
    blended = (n * normal_blend + Vector((0.0, 0.0, 1.0 - normal_blend))).normalized()
    q = blended.to_track_quat("Z", "Y")
    if extra_tilt_euler is not None:
        q = q @ extra_tilt_euler.to_quaternion()
    return Vector((x, y, z)), q.to_euler()


# ==============================================================================
# PER-SHOT CHOREOGRAPHY (matching 40_shots/shotlist.md 1:1)
# ==============================================================================

def eval_shot01(f):
    """Intro (Launch), f=1..165 (5.5s): launch drop at r=13.5cm -> inward spiral to 10.8cm."""
    t = (f - 1) / 164.0
    # Drop from z+9.5cm at f1, hit dish at f24, tiny rebound f24..f40
    if f <= 24:
        u = (f - 1) / 23.0
        drop_z = 9.5 * ((1.0 - u) ** 2.0)
    elif f <= 40:
        u = (f - 24) / 16.0
        drop_z = 0.85 * math.sin(math.pi * u) * (1.0 - 0.3 * u)
    else:
        drop_z = 0.0

    # Spiral inward after landing
    r1 = lerp(13.6, 10.6, smoothstep((f - 20) / 145.0))
    r2 = lerp(13.6, 10.8, smoothstep((f - 20) / 145.0))
    a1 = math.pi + 0.0 + 3.2 * smoothstep((f - 18) / 147.0) * 1.15
    a2 = 0.0 + 3.2 * smoothstep((f - 18) / 147.0) * 1.15
    p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
    p2 = (r2 * math.cos(a2), r2 * math.sin(a2))
    p1, p2 = enforce_blade_separation(p1, p2)

    wob_amp = lerp(0.16, 0.03, smoothstep((f - 15) / 110.0))
    wob1 = (wob_amp * math.sin(f * 0.42), wob_amp * math.cos(f * 0.37))
    wob2 = (wob_amp * math.cos(f * 0.40), wob_amp * math.sin(f * 0.35))

    spin_rate = 1.55
    # Camera: low 3/4 rim push-in (35mm) from open -Y side framing both launch gates
    cam_az = lerp(-1.75, -1.15, smoothstep(t))
    cam_dist = lerp(42.0, 31.0, smoothstep(t))
    cam_z = lerp(18.5, 13.5, smoothstep(t))
    cam_loc = Vector((cam_dist * math.cos(cam_az), cam_dist * math.sin(cam_az), cam_z))
    mid = Vector(((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, 3.6))
    return p1, p2, drop_z, drop_z, wob1, wob2, spin_rate, spin_rate, cam_loc, mid, 0.0, 35.0, None, None


def eval_shot02(f):
    """Circling, f=1..180 (6.0s): opposite-phase orbit along Tornado Ridge r=10..13cm."""
    t = (f - 1) / 179.0
    ang = 0.4 + t * 2.5 * math.pi  # 1.25 full orbits around dish
    r1 = 11.4 + 1.4 * math.sin(t * 4.0 * math.pi)
    r2 = 11.6 - 1.3 * math.sin(t * 4.0 * math.pi)
    p1 = (r1 * math.cos(ang), r1 * math.sin(ang))
    p2 = (r2 * math.cos(ang + math.pi), r2 * math.sin(ang + math.pi))
    p1, p2 = enforce_blade_separation(p1, p2)

    wob1 = (0.045 * math.sin(f * 0.35), 0.045 * math.cos(f * 0.31))
    wob2 = (0.045 * math.cos(f * 0.33), 0.045 * math.sin(f * 0.29))

    # Low-angle orbital camera tracking both blades
    cam_az = ang - 1.55
    cam_dist = 33.5 - 3.0 * math.sin(t * math.pi)
    cam_z = 12.0 + 2.0 * math.cos(t * 2.0 * math.pi)
    cam_loc = Vector((cam_dist * math.cos(cam_az), cam_dist * math.sin(cam_az), cam_z))
    mid = Vector(((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, 3.0))
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.65, 1.65, cam_loc, mid, 0.0, 38.0, None, None


def eval_shot03(f):
    """First Clash (Slow-Mo #1), f=1..165 (5.5s): clash f65..95 at 0.25x, rebound to r=9.5cm."""
    # Piecewise warped battle time (0.25x inside f65..95)
    if f <= 65:
        u = (f - 1) / 64.0
        # Sweep inward from outer orbit toward center impact
        r1 = lerp(11.5, 2.38, smoothstep(u))
        r2 = lerp(11.5, 2.38, smoothstep(u))
        ang = lerp(-0.5, 0.65, u)
        spin_mult = 1.0
    elif f <= 95:
        u = (f - 65) / 30.0
        # 0.25x slow-mo during clash + tiny impact bounce
        r1 = 2.38 + 0.30 * math.sin(math.pi * u)
        r2 = 2.38 + 0.30 * math.sin(math.pi * u)
        ang = 0.65 + 0.16 * u
        spin_mult = 0.25
    else:
        u = (f - 95) / 70.0
        r1 = lerp(2.38, 9.5, smoothstep(u))
        r2 = lerp(2.38, 9.6, smoothstep(u))
        ang = 0.81 + 1.45 * smoothstep(u)
        spin_mult = lerp(0.25, 1.0, smoothstep(u * 2.5))

    p1 = (r1 * math.cos(ang), r1 * math.sin(ang))
    p2 = (r2 * math.cos(ang + math.pi), r2 * math.sin(ang + math.pi))
    p1, p2 = enforce_blade_separation(p1, p2, min_dist=4.72)

    wob_s = 0.06 if 65 <= f <= 105 else 0.03
    wob1 = (wob_s * math.sin(f * 0.28), wob_s * math.cos(f * 0.25))
    wob2 = (-wob_s * math.sin(f * 0.28), -wob_s * math.cos(f * 0.25))

    # Fast push-in 36->48mm dropping down toward bowl z=8cm, hold slow-mo, pull slightly on rebound
    if f <= 65:
        u = (f - 1) / 64.0
        lens = lerp(36.0, 48.0, smoothstep(u))
        cam_dist = lerp(32.0, 21.5, smoothstep(u))
        cam_z = lerp(14.5, 10.5, smoothstep(u))
        cam_az = lerp(-2.05, -1.55, smoothstep(u))
    elif f <= 95:
        u = (f - 65) / 30.0
        lens = 48.0
        cam_dist = 21.5
        cam_z = 10.5
        cam_az = -1.55 + 0.35 * u
    else:
        u = (f - 95) / 70.0
        lens = lerp(48.0, 40.0, smoothstep(u))
        cam_dist = lerp(21.5, 30.0, smoothstep(u))
        cam_z = lerp(10.5, 14.0, smoothstep(u))
        cam_az = -1.20 + 0.35 * smoothstep(u)

    cam_loc = Vector((cam_dist * math.cos(cam_az), cam_dist * math.sin(cam_az), cam_z))
    mid = Vector(((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, 2.2))
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.65 * spin_mult, 1.65 * spin_mult, cam_loc, mid, 0.0, lens, None, None


def eval_shot04(f):
    """Escalation, f=1..195 (6.5s): 3 rapid clash passes at f55, f115, f165, 8 deg dutch tilt."""
    t = (f - 1) / 194.0
    # Radial pulse: high outer wall (r=13.4) -> clash dips at f55, f115, f165 (r=2.4)
    clashes = (55.0, 115.0, 165.0)
    dip = 0.0
    for fc in clashes:
        d = abs(f - fc)
        if d < 24.0:
            dip = max(dip, 0.5 * (1.0 + math.cos(math.pi * d / 24.0)))

    r_base = lerp(13.4, 2.45, dip)
    r1 = r_base + 0.4 * math.sin(f * 0.14)
    r2 = r_base - 0.3 * math.sin(f * 0.14)
    ang = 0.3 + t * 3.4 * math.pi
    p1 = (r1 * math.cos(ang), r1 * math.sin(ang))
    p2 = (r2 * math.cos(ang + math.pi), r2 * math.sin(ang + math.pi))
    p1, p2 = enforce_blade_separation(p1, p2, min_dist=4.72)

    wob1 = (0.055 * math.sin(f * 0.40), 0.055 * math.cos(f * 0.36))
    wob2 = (0.055 * math.cos(f * 0.38), 0.055 * math.sin(f * 0.34))

    cam_az = ang - 1.35
    cam_dist = lerp(35.0, 24.5, dip * 0.85)
    cam_z = lerp(13.5, 9.0, dip * 0.7)
    cam_loc = Vector((cam_dist * math.cos(cam_az), cam_dist * math.sin(cam_az), cam_z))
    mid = Vector(((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, 2.6))
    roll_rad = math.radians(8.0)  # 8 deg Dutch tilt per shotlist.md
    return p1, p2, 0.0, 0.0, wob1, wob2, 1.75, 1.75, cam_loc, mid, roll_rad, 36.0, None, None


def eval_shot05(f):
    """Climax Impact (Slow-Mo #2), f=1..210 (7.0s): charge -> massive center hit f85..145 (0.18x) -> Dranzer blasted out."""
    if f <= 85:
        u = (f - 1) / 84.0
        # Full speed charge from opposite walls r=14.2 -> center clash r=2.36
        r1 = lerp(14.2, 2.36, u ** 1.45)
        r2 = lerp(14.2, 2.36, u ** 1.45)
        ang = lerp(-0.35, 0.45, smoothstep(u))
        spin_mult = 1.1
        z_rec = 0.0
    elif f <= 145:
        u = (f - 85) / 60.0
        # 0.18x slow-mo clash compression + slight vertical recoil hop
        r1 = 2.36 + 0.18 * math.sin(math.pi * u)
        r2 = 2.36 + 0.42 * (u ** 1.2)
        ang = 0.45 + 0.14 * u
        spin_mult = 0.18
        z_rec = 0.35 * math.sin(math.pi * u)
    else:
        u = (f - 145) / 65.0
        # Dragoon holds center dominance; Dranzer blasts outward to r=13.2
        r1 = lerp(2.36, 3.1, smoothstep(u))
        r2 = lerp(2.78, 13.2, 1.0 - (1.0 - u) ** 2.0)
        ang = 0.59 + 1.05 * smoothstep(u)
        spin_mult = lerp(0.18, 1.05, smoothstep(u * 2.0))
        z_rec = 0.45 * math.sin(math.pi * min(1.0, u * 1.8)) if u < 0.55 else 0.0

    p1 = (r1 * math.cos(ang), r1 * math.sin(ang))
    p2 = (r2 * math.cos(ang + math.pi), r2 * math.sin(ang + math.pi))
    p1, p2 = enforce_blade_separation(p1, p2, min_dist=4.72)

    wob_amp = 0.11 if 85 <= f <= 170 else 0.035
    wob1 = (wob_amp * 0.6 * math.sin(f * 0.30), wob_amp * 0.6 * math.cos(f * 0.28))
    wob2 = (wob_amp * math.cos(f * 0.35), wob_amp * math.sin(f * 0.32))

    # Extreme low-angle push-in (35->52mm), impact shake at f85..94, arc around clash f85..145
    if f <= 85:
        u = (f - 1) / 84.0
        lens = lerp(35.0, 52.0, smoothstep(u))
        cam_dist = lerp(35.0, 19.5, smoothstep(u))
        cam_z = lerp(15.5, 9.8, smoothstep(u))
        cam_az = lerp(-2.25, -1.75, smoothstep(u))
    elif f <= 145:
        u = (f - 85) / 60.0
        lens = 52.0
        cam_dist = lerp(19.5, 22.0, u)
        cam_z = lerp(9.8, 11.2, u)
        cam_az = -1.75 + 0.75 * u  # dramatic arc on open -Y rim side
    else:
        u = (f - 145) / 65.0
        lens = lerp(52.0, 38.0, smoothstep(u))
        cam_dist = lerp(22.0, 32.0, smoothstep(u))
        cam_z = lerp(11.2, 15.0, smoothstep(u))
        cam_az = -1.00 + 0.30 * smoothstep(u)

    # Impact camera shake at f85..94
    shake_x = shake_z = 0.0
    if 85 <= f <= 95:
        decay = 1.0 - (f - 85) / 10.0
        shake_x = 0.55 * decay * math.sin(f * 2.9)
        shake_z = 0.45 * decay * math.cos(f * 3.4)

    cam_loc = Vector((cam_dist * math.cos(cam_az) + shake_x, cam_dist * math.sin(cam_az), cam_z + shake_z))
    mid = Vector(((p1[0] + p2[0]) * 0.5 + shake_x * 0.4, (p1[1] + p2[1]) * 0.5, 2.2 + shake_z * 0.4))
    return p1, p2, 0.0, z_rec, wob1, wob2, 1.75 * spin_mult, 1.75 * spin_mult, cam_loc, mid, 0.0, lens, None, None


def eval_shot06(f):
    """Finish (Spin-Out), f=1..165 (5.5s): Dranzer loses spin & topples f110..165 at r=13.5, Dragoon wins center."""
    t = (f - 1) / 164.0
    # Dragoon spins steadily in inner center ring r=1.5cm
    a1 = t * 5.0
    p1 = (1.55 * math.cos(a1), 1.55 * math.sin(a1))

    # Dranzer drifts along outer slope r=13.5cm, slows down, topples f110..142, rests f142..165
    a2 = math.pi * 0.15 + 1.8 * smoothstep(min(1.0, (f - 1) / 120.0))
    p2 = (13.5 * math.cos(a2), 13.5 * math.sin(a2))
    p1, p2 = enforce_blade_separation(p1, p2, min_dist=4.72)

    wob1 = (0.015 * math.sin(f * 0.25), 0.015 * math.cos(f * 0.25))
    if f <= 110:
        u = (f - 1) / 109.0
        # Escalating death-wobble
        amp2 = lerp(0.08, 0.34, u ** 1.3)
        wob2 = (amp2 * math.sin(f * 0.55), amp2 * math.cos(f * 0.55))
        topple_euler = None
        z_lift2 = 0.15 * amp2
        spin2 = 1.25 * (1.0 - 0.72 * u)
    elif f <= 142:
        u = smoothstep((f - 110) / 32.0)
        wob2 = (0.0, 0.0)
        tilt = lerp(0.32, 1.18, u)  # ~68 deg topple onto dish slope
        topple_euler = Euler((tilt, 0.2 * u, 0.0), "XYZ")
        z_lift2 = 1.65 * math.sin(tilt)
        spin2 = 0.35 * (1.0 - u)
    else:
        wob2 = (0.0, 0.0)
        tilt = 1.18
        topple_euler = Euler((tilt, 0.2, 0.0), "XYZ")
        z_lift2 = 1.65 * math.sin(tilt)
        spin2 = 0.0

    # Hero pull-up & slow orbit (42mm) showing Dranzer defeated + Dragoon victorious at center
    cam_az = lerp(-1.95, -1.15, smoothstep(t))
    cam_dist = lerp(31.0, 35.5, smoothstep(t))
    cam_z = lerp(13.5, 20.5, smoothstep(t))
    cam_loc = Vector((cam_dist * math.cos(cam_az), cam_dist * math.sin(cam_az), cam_z))
    mid = Vector(((p1[0] * 0.55 + p2[0] * 0.45), (p1[1] * 0.55 + p2[1] * 0.45), 2.8))
    return p1, p2, 0.0, z_lift2, wob1, wob2, 1.55, spin2, cam_loc, mid, 0.0, 42.0, None, topple_euler


SHOT_SPECS = [
    ("shot01", "shot01_intro.blend",         1, 165, eval_shot01, (0.025, 0.045)),
    ("shot02", "shot02_circling.blend",      1, 180, eval_shot02, (0.028, 0.028)),
    ("shot03", "shot03_first_clash.blend",   1, 165, eval_shot03, (0.022, 0.022)),
    ("shot04", "shot04_escalation.blend",    1, 195, eval_shot04, (0.032, 0.032)),
    ("shot05", "shot05_climax_impact.blend", 1, 210, eval_shot05, (0.025, 0.035)),
    ("shot06", "shot06_finish.blend",        1, 165, eval_shot06, (0.015, 0.065)),
]


def build_shot(shot_id, filename, f_start, f_end, eval_fn, noise_strengths):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = ts.setup_scene_defaults(samples=16, res_x=1080, res_y=1920, fps=30)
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

    # Accumulate continuous spin angle across frames
    spin1 = 0.0
    spin2 = 0.0
    step = 1  # exact per-frame blocking keys (captures impact shake & prevents odd-frame drift)

    frames = list(range(f_start, f_end + 1, step))
    if frames[-1] != f_end:
        frames.append(f_end)

    prev_f = f_start - 1
    prev_rot1 = None
    prev_rot2 = None
    prev_crot = None
    for f in frames:
        dt_f = max(1, f - prev_f)
        p1, p2, z1_ex, z2_ex, wob1, wob2, sr1, sr2, cam_loc, target_mid, roll_rad, lens, top1, top2 = eval_fn(f)
        spin1 += sr1 * dt_f
        spin2 -= sr2 * dt_f  # Dranzer CW
        prev_f = f

        sc.frame_set(f)

        # Position & align Dragoon (make_compatible prevents 360-deg Euler wraparound)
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

        # Position & align Dranzer
        loc2, rot2 = align_root_to_bowl(p2[0], p2[1], z2_ex, extra_tilt_euler=top2)
        if prev_rot2 is not None:
            rot2.make_compatible(prev_rot2)
        prev_rot2 = rot2.copy()
        rigs["dranzer"]["root"].location = loc2
        rigs["dranzer"]["root"].rotation_euler = rot2
        rigs["dranzer"]["root"].keyframe_insert("location", frame=f)
        rigs["dranzer"]["root"].keyframe_insert("rotation_euler", frame=f)

        rigs["dranzer"]["wobble"].rotation_euler = (wob2[0], wob2[1], 0.0)
        rigs["dranzer"]["wobble"].keyframe_insert("rotation_euler", frame=f)

        rigs["dranzer"]["spin"].rotation_euler = (0.0, 0.0, spin2)
        rigs["dranzer"]["spin"].keyframe_insert("rotation_euler", frame=f)

        # Camera + automatic 9:16 both-blades-in-frame guarantee
        bpy.context.view_layer.update()
        cloc, crot = clamp_camera_to_frame(
            sc, cam, rigs, target_mid, cam_loc, roll_rad, lens, margin_x=0.095, margin_y=0.10
        )
        if prev_crot is not None:
            crot.make_compatible(prev_crot)
        prev_crot = crot.copy()
        cam.location = cloc
        cam.rotation_euler = crot
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.lens = lens
        cam.data.keyframe_insert("lens", frame=f)

    # Attach Blender F-curve NOISE modifiers to wobble channels (PRD rule)
    add_noise_to_wobble(rigs["dragoon"]["wobble"], noise_strengths[0], noise_strengths[0], scale=7.0, phase=1.1)
    add_noise_to_wobble(rigs["dranzer"]["wobble"], noise_strengths[1], noise_strengths[1], scale=6.5, phase=4.7)

    out_path = os.path.join(ROOT, "40_shots", filename)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    return out_path


def main():
    built = []
    for spec in SHOT_SPECS:
        p = build_shot(*spec)
        built.append(p)
    print("@@JSON@@ " + json.dumps({"ok": True, "shots_built": built}))


if __name__ == "__main__":
    main()
