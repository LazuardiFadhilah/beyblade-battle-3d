"""Mix Studio BGM (Mixkit Rock/Action 'The Duel') + Peak-Aligned Multi-Layer Metal/Explosion SFX
+ Dynamic BGM Ducking + Spin Turbine Bed for Beyblade Battle v2/v3 (18.00s, 44.1kHz Stereo).
"""
import math
import os
import random
import struct
import subprocess
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "50_render", "audio_assets")
SR = 44100
DUR = 18.0
N_FRAMES = int(SR * DUR)


def load_wav_stereo(path, start_sec=0.0, dur_sec=None):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        n = w.getnframes()
        raw = w.readframes(n)
    data = struct.unpack(f"<{n * ch}h", raw)
    i0 = int(start_sec * sr)
    i1 = n if dur_sec is None else min(n, i0 + int(dur_sec * sr))
    out = []
    for i in range(i0, i1):
        if ch == 2:
            out.append((data[2 * i] / 32768.0, data[2 * i + 1] / 32768.0))
        else:
            v = data[i] / 32768.0
            out.append((v, v))
    return out


def mix_at(buf, clip, t_start, gain=1.0, fade_in=0.01, fade_out=0.04):
    i0 = int(round(t_start * SR))
    n = len(clip)
    fi_n = max(1, int(fade_in * SR))
    fo_n = max(1, int(fade_out * SR))
    for k, (l, r) in enumerate(clip):
        idx = i0 + k
        if idx < 0 or idx >= N_FRAMES:
            continue
        env = 1.0
        if k < fi_n:
            env *= k / fi_n
        if k > n - fo_n:
            env *= max(0.0, (n - k) / fo_n)
        buf[idx][0] += l * gain * env
        buf[idx][1] += r * gain * env


def add_sub_drop(buf, t_hit, f_start=110.0, f_end=34.0, dur=0.85, gain=0.75):
    i0 = int(round(t_hit * SR))
    n = int(dur * SR)
    phase = 0.0
    for k in range(n):
        idx = i0 + k
        if idx < 0 or idx >= N_FRAMES:
            continue
        t = k / SR
        u = t / dur
        freq = f_end + (f_start - f_end) * math.exp(-t * 7.5)
        phase += 2.0 * math.pi * freq / SR
        env = math.exp(-t * 3.8) * (1.0 - u * 0.25)
        val = math.sin(phase) * gain * env
        buf[idx][0] += val
        buf[idx][1] += val


def build_audio():
    bgm_buf = [[0.0, 0.0] for _ in range(N_FRAMES)]
    sfx_buf = [[0.0, 0.0] for _ in range(N_FRAMES)]

    # 1. Driving Rock/Action BGM ('The Duel' starting at 6.0s -> tension intro 0..4s, drum drop @ 4.0s!)
    bgm_clip = load_wav_stereo(os.path.join(ASSETS, "bgm_duel.wav"), start_sec=6.0, dur_sec=18.0)
    mix_at(bgm_buf, bgm_clip, 0.0, gain=0.42, fade_in=0.25, fade_out=1.20)

    # 2. Subtle Spin Turbine Bed (adds mechanical spinning presence under BGM)
    rng = random.Random(55)
    ph1 = ph2 = 0.0
    for idx in range(N_FRAMES):
        t = idx / SR
        if t < 0.52:
            continue
        fi = min(1.0, (t - 0.52) / 0.25)
        f1 = 158.0 + (26.0 if 4.5 <= t <= 6.33 else 0.0) + (34.0 if 11.0 <= t <= 12.5 else 0.0)
        g1 = 0.065 * fi
        if t < 13.83:
            f2 = 176.0
            g2 = 0.060 * fi
        elif t < 15.4:
            u = (t - 13.83) / 1.57
            f2 = 176.0 * (1.0 - 0.65 * u) + 10.0 * math.sin(t * 36.0)
            g2 = 0.060 * (1.0 - u)
        else:
            f2 = 60.0
            g2 = 0.0
        ph1 += 2.0 * math.pi * f1 / SR
        ph2 += 2.0 * math.pi * f2 / SR
        hum = (math.sin(ph1) + 0.3 * math.sin(2.0 * ph1)) * g1 + (math.sin(ph2) + 0.3 * math.sin(2.0 * ph2)) * g2
        air = rng.uniform(-1.0, 1.0) * 0.015 * fi
        sfx_buf[idx][0] += hum + air
        sfx_buf[idx][1] += hum - air

    # 3. Load Studio SFX Clips
    c_mwoosh = load_wav_stereo(os.path.join(ASSETS, "sfx_metal_woosh.wav"))
    c_fwhoosh = load_wav_stereo(os.path.join(ASSETS, "sfx_fast_whoosh.wav"))
    c_sword = load_wav_stereo(os.path.join(ASSETS, "sfx_sword_strike.wav"))
    c_smash = load_wav_stereo(os.path.join(ASSETS, "sfx_heavy_smash.wav"))
    c_samurai = load_wav_stereo(os.path.join(ASSETS, "sfx_samurai_impact.wav"))
    c_scrape = load_wav_stereo(os.path.join(ASSETS, "sfx_metal_scrape.wav"))
    c_explo = load_wav_stereo(os.path.join(ASSETS, "sfx_dramatic_explosion.wav"))
    c_shock = load_wav_stereo(os.path.join(ASSETS, "sfx_electric_shockwave.wav"), start_sec=3.55, dur_sec=2.6)
    c_cine = load_wav_stereo(os.path.join(ASSETS, "sfx_cinematic_impact.wav"), start_sec=1.0, dur_sec=2.5)
    c_epic = load_wav_stereo(os.path.join(ASSETS, "sfx_epic_impact.wav"))
    c_hammer = load_wav_stereo(os.path.join(ASSETS, "sfx_hammer_hit.wav"))

    # --- Shot 01 (0.00..2.00s): Launch Whoosh + Dish Drop @ 0.567s (f18) ---
    mix_at(sfx_buf, c_fwhoosh, 0.12, gain=0.65)
    mix_at(sfx_buf, c_mwoosh, 0.567 - 0.157, gain=0.70)
    mix_at(sfx_buf, c_hammer, 0.567 - 0.100, gain=0.80)
    add_sub_drop(sfx_buf, 0.567, f_start=95.0, f_end=45.0, dur=0.35, gain=0.45)

    # --- Shot 03 (4.50..6.33s): Dragoon Attack Dash ---
    mix_at(sfx_buf, c_fwhoosh, 4.95, gain=0.75)

    # --- Shot 04 (6.33..8.50s): FIRST CLASH @ 7.100s (f24) ---
    # Cinematic riser leads straight into 7.100s peak (peak in trimmed c_cine is at 1.172s)
    mix_at(sfx_buf, c_cine, 7.100 - 1.172, gain=0.82)
    mix_at(sfx_buf, c_smash, 7.100 - 0.334, gain=0.95)
    mix_at(sfx_buf, c_sword, 7.100 - 0.028, gain=0.85)
    add_sub_drop(sfx_buf, 7.100, f_start=120.0, f_end=38.0, dur=0.65, gain=0.70)

    # --- Shot 05 (8.50..11.00s): RAPID EXCHANGE @ 9.200s (f22) & 10.133s (f50) ---
    mix_at(sfx_buf, c_samurai, 9.200 - 0.278, gain=0.88)
    mix_at(sfx_buf, c_sword, 9.200 - 0.028, gain=0.78)
    add_sub_drop(sfx_buf, 9.200, f_start=110.0, f_end=42.0, dur=0.45, gain=0.55)

    mix_at(sfx_buf, c_smash, 10.133 - 0.334, gain=0.92)
    mix_at(sfx_buf, c_explo, 10.133 - 0.034, gain=0.42)
    add_sub_drop(sfx_buf, 10.133, f_start=115.0, f_end=40.0, dur=0.50, gain=0.60)

    # --- Shot 06 (11.00..13.83s): GRIDLOCK @ 11.833s -> CLIMAX EXPLOSION @ 12.467s (f45) ---
    mix_at(sfx_buf, c_scrape, 11.833 - 0.178, gain=0.85)
    mix_at(sfx_buf, c_sword, 11.833 - 0.028, gain=0.68)
    # Epic impact riser (peak @ 0.925s) building straight into 12.467s climax!
    mix_at(sfx_buf, c_epic, 12.467 - 0.925, gain=0.95)
    mix_at(sfx_buf, c_smash, 12.467 - 0.334, gain=0.90)
    mix_at(sfx_buf, c_explo, 12.467 - 0.034, gain=1.05)
    # Electric shockwave (peak @ 0.25s inside trimmed clip)
    mix_at(sfx_buf, c_shock, 12.467 - 0.250, gain=0.78)
    add_sub_drop(sfx_buf, 12.467, f_start=130.0, f_end=30.0, dur=1.10, gain=0.95)

    # --- Shot 07 (13.83..16.00s): Dranzer Topple Thud @ 15.233s ---
    mix_at(sfx_buf, c_hammer, 15.233 - 0.100, gain=0.60)
    add_sub_drop(sfx_buf, 15.233, f_start=80.0, f_end=38.0, dur=0.35, gain=0.45)

    # 4. Dynamic BGM Ducking around major impacts so hits smash cleanly
    duck_events = [(7.100, 0.55, 0.52), (9.200, 0.45, 0.60), (10.133, 0.45, 0.60), (12.467, 0.85, 0.42)]
    final = [[0.0, 0.0] for _ in range(N_FRAMES)]
    for idx in range(N_FRAMES):
        t = idx / SR
        duck = 1.0
        for th, dur_d, min_g in duck_events:
            if th - 0.04 <= t <= th + dur_d:
                if t < th:
                    u = (t - (th - 0.04)) / 0.04
                    d_val = 1.0 - (1.0 - min_g) * u
                else:
                    u = (t - th) / dur_d
                    d_val = min_g + (1.0 - min_g) * (u ** 1.4)
                duck = min(duck, d_val)

        l = bgm_buf[idx][0] * duck + sfx_buf[idx][0]
        r = bgm_buf[idx][1] * duck + sfx_buf[idx][1]
        # Clean soft-clip limiter
        final[idx][0] = math.tanh(l * 0.88)
        final[idx][1] = math.tanh(r * 0.88)

    out_wav = os.path.join(ROOT, "50_render", "audio_v3.wav")
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        raw = bytearray()
        for l, r in final:
            il = max(-32767, min(32767, int(l * 31500)))
            ir = max(-32767, min(32767, int(r * 31500)))
            raw.extend(struct.pack("<hh", il, ir))
        wf.writeframes(bytes(raw))
    return out_wav


def mux_video(audio_wav):
    mp4_in = os.path.join(ROOT, "50_render", "beyblade_battle_v2_comp.mp4")
    mp4_out = os.path.join(ROOT, "50_render", "beyblade_battle_v3.mp4")
    mp4_disc = os.path.join(ROOT, "50_render", "beyblade_battle_v3_discord.mp4")
    dl_out = os.path.expanduser("~/Downloads/beyblade_battle_v3.mp4")

    subprocess.run([
        "ffmpeg", "-y", "-i", mp4_in, "-i", audio_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest",
        "-movflags", "+faststart", mp4_out,
    ], check=True)

    subprocess.run([
        "ffmpeg", "-y", "-i", mp4_out,
        "-vf", "scale=540:960",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", mp4_disc,
    ], check=True)

    subprocess.run(["cp", mp4_out, dl_out], check=True)
    return mp4_out, mp4_disc, dl_out


if __name__ == "__main__":
    wav = build_audio()
    v_out, v_disc, v_dl = mux_video(wav)
    print("V3 Audio + Video ready:", v_out, v_disc, v_dl)
