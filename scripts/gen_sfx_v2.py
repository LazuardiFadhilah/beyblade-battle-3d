"""Generate synchronized procedural Anime Beyblade Battle SFX (18.0s, 44.1kHz mono->stereo WAV).
Pure Python stdlib (no numpy/scipy needed).

Timeline (540 frames @ 30fps = 18.00s):
  shot01 (0.00-2.00s): Launch whoosh + dish drop clack @ 0.60s (f18)
  shot02 (2.00-4.50s): Dual high-speed turbine spin hum
  shot03 (4.50-6.33s): Dragoon attack charge pitch-up
  shot04 (6.33-8.50s): Clash #1 @ 7.10s (f24) -> metallic clang + sub punch + sparks
  shot05 (8.50-11.00s): Rapid Exchange -> Clash @ 9.20s (f22) & 10.13s (f50)
  shot06 (11.00-13.83s): Grid-Lock @ 11.83s (f26) + Climax Boom @ 12.47s (f45)
  shot07 (13.83-16.00s): Dranzer pitch-drop wobble + scrape/topple thud @ 15.0s
  shot08 (16.00-18.00s): Dragoon steady victorious hum
"""
import math
import os
import random
import struct
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 44100
DUR = 18.0
N_SAMPLES = int(SR * DUR)


def add_metal_clash(buf, t_hit, power=1.0, boom=False):
    i0 = int(t_hit * SR)
    dur_s = 0.85 if boom else 0.48
    n = int(dur_s * SR)
    rng = random.Random(int(t_hit * 1000))
    freqs = (820.0, 1290.0, 2140.0, 3420.0, 4880.0)
    for k in range(n):
        idx = i0 + k
        if idx >= N_SAMPLES:
            break
        t = k / SR
        # Sub-bass punch
        sub_f = 135.0 * math.exp(-t * 14.0) + 42.0
        sub = math.sin(2.0 * math.pi * sub_f * t) * math.exp(-t * (5.5 if boom else 12.0)) * (0.85 if boom else 0.55)
        # Inharmonic metallic clang
        ring = 0.0
        for fi, fr in enumerate(freqs):
            ring += math.sin(2.0 * math.pi * fr * t) * math.exp(-t * (7.0 + fi * 3.5)) * (0.22 / (fi + 1))
        # High-frequency spark sizzle
        sizzle = (rng.uniform(-1.0, 1.0) * math.exp(-t * 11.0)) * 0.35
        # Initial transient crack
        crack = math.sin(2.0 * math.pi * 240.0 * t) * math.exp(-t * 45.0) * 0.70
        buf[idx] += power * (sub + ring + sizzle + crack)


def add_whoosh_drop(buf, t_start, t_land):
    i0 = max(0, int(t_start * SR))
    i1 = min(N_SAMPLES, int((t_land + 0.35) * SR))
    rng = random.Random(7)
    lp = 0.0
    for idx in range(i0, i1):
        t = idx / SR
        # Air whoosh before landing
        if t <= t_land:
            u = (t - t_start) / max(0.01, t_land - t_start)
            lp = lp * 0.90 + rng.uniform(-1.0, 1.0) * 0.10
            buf[idx] += lp * math.sin(math.pi * u) * 0.75
        else:
            dt = t - t_land
            clack = math.sin(2.0 * math.pi * 420.0 * dt) * math.exp(-dt * 28.0) * 0.55
            thud = math.sin(2.0 * math.pi * 110.0 * dt) * math.exp(-dt * 18.0) * 0.50
            buf[idx] += clack + thud


def add_topple_thud(buf, t_hit):
    i0 = int(t_hit * SR)
    n = int(0.40 * SR)
    rng = random.Random(33)
    for k in range(n):
        idx = i0 + k
        if idx >= N_SAMPLES:
            break
        t = k / SR
        thud = math.sin(2.0 * math.pi * (95.0 * math.exp(-t * 10.0) + 45.0) * t) * math.exp(-t * 12.0) * 0.65
        scrape = rng.uniform(-1.0, 1.0) * math.exp(-t * 9.0) * 0.25
        buf[idx] += thud + scrape


def generate_sfx():
    buf = [0.0] * N_SAMPLES
    rng = random.Random(101)

    # 1. Continuous Dual Spin Turbine Hum
    ph1 = ph2 = 0.0
    for idx in range(N_SAMPLES):
        t = idx / SR
        if t < 0.55:
            continue
        fade_in = min(1.0, (t - 0.55) / 0.25)

        # Dragoon pitch & gain
        f1 = 155.0 + (28.0 if 4.5 <= t <= 6.33 else 0.0) + (35.0 if 11.0 <= t <= 12.5 else 0.0)
        g1 = 0.14 * fade_in

        # Dranzer pitch & gain (drops & dies in shot07 13.83..15.5s)
        if t < 13.83:
            f2 = 172.0 + (32.0 if 11.0 <= t <= 12.5 else 0.0)
            g2 = 0.13 * fade_in
        elif t < 15.4:
            u = (t - 13.83) / 1.57
            f2 = 172.0 * (1.0 - 0.68 * u) + 12.0 * math.sin(t * 38.0)
            g2 = 0.13 * (1.0 - u)
        else:
            f2 = 60.0
            g2 = 0.0

        ph1 += 2.0 * math.pi * f1 / SR
        ph2 += 2.0 * math.pi * f2 / SR
        hum1 = (math.sin(ph1) + 0.35 * math.sin(2.0 * ph1) + 0.15 * math.sin(3.0 * ph1)) * g1
        hum2 = (math.sin(ph2) + 0.35 * math.sin(2.0 * ph2) + 0.15 * math.sin(3.0 * ph2)) * g2
        air = rng.uniform(-1.0, 1.0) * 0.025 * fade_in
        buf[idx] += hum1 + hum2 + air

    # 2. Launch drop & dish hit (shot01 f1..18)
    add_whoosh_drop(buf, 0.05, 17 / 30.0)

    # 3. Exact Clash Impacts (aligned to shot frame offsets)
    # shot04 starts at f190 (6.333s), hit at f24 -> 6.333 + 23/30 = 7.100s
    add_metal_clash(buf, 6.333 + 23 / 30.0, power=0.95, boom=False)
    # shot05 starts at f255 (8.500s), hits at f22 & f50
    add_metal_clash(buf, 8.500 + 21 / 30.0, power=0.85, boom=False)
    add_metal_clash(buf, 8.500 + 49 / 30.0, power=0.90, boom=False)
    # shot06 starts at f330 (11.000s), gridlock hit at f26, climax boom at f45
    add_metal_clash(buf, 11.000 + 25 / 30.0, power=0.80, boom=False)
    add_metal_clash(buf, 11.000 + 44 / 30.0, power=1.25, boom=True)

    # 4. Dranzer topple thud (shot07 starts 13.833s, topple hits dish ~f44 -> 15.27s)
    add_topple_thud(buf, 13.833 + 42 / 30.0)

    # Soft-clip limiter & write 16-bit PCM WAV
    out_wav = os.path.join(ROOT, "50_render", "sfx_v2.wav")
    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        raw = bytearray()
        for s in buf:
            # Smooth tanh soft limiter
            v = math.tanh(s * 0.95)
            iv = max(-32767, min(32767, int(v * 30000)))
            raw.extend(struct.pack("<h", iv))
        wf.writeframes(bytes(raw))
    return out_wav


if __name__ == "__main__":
    p = generate_sfx()
    print("Generated SFX:", p)
