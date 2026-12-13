"""Generate v6 Anime Broadcast Audio:
  - Japanese Anime Announcer VO via edge-tts (ja-JP-KeitaNeural)
  - High-Energy Psy-Electronic BGM ('Infected Mushroom Vibes') with hard cut-out at Burst
  - Stadium Crowd Roar & Cheers (Mixkit) on countdown, first clash, and Burst Finish
  - Peak-Aligned Multi-Layer Metal/Shatter/Explosion SFX + Sub-Drops + Dynamic Ducking

Outputs:
  50_render/audio_v6.wav (18.00s, 44.1kHz Stereo)
"""
import asyncio
import math
import os
import random
import struct
import subprocess
import wave

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "50_render", "audio_assets")
VO_DIR = os.path.join(ROOT, "50_render", "vo_jp")
SR = 44100
DUR = 18.0
N_FRAMES = int(SR * DUR)

# (id, jp_text, rate, pitch, t_start_sec, gain)
VO_LINES = [
    ("vo_01_launch",  "スリーツーワン、ゴーシュート！",       "+28%", "+14Hz", 0.02, 1.20),
    ("vo_02_go",      "行け！ドラグーン！",                   "+22%", "+14Hz", 4.55, 1.15),
    ("vo_03_combo",   "連続攻撃だ！",                         "+24%", "+14Hz", 8.65, 1.12),
    ("vo_04_finisher","これで終わりだ！ストームアタック！",   "+28%", "+16Hz", 10.45, 1.18),
    ("vo_05_burst",   "バーストフィニッシュ！！",             "+20%", "+18Hz", 12.82, 1.28),
    ("vo_06_winner",  "勝者、ドラグーンS！",                  "+16%", "+14Hz", 15.80, 1.22),
]


async def synth_vo_lines():
    os.makedirs(VO_DIR, exist_ok=True)
    wav_paths = {}
    for vid, text, rate, pitch, _t0, _g in VO_LINES:
        mp3_p = os.path.join(VO_DIR, f"{vid}.mp3")
        wav_p = os.path.join(VO_DIR, f"{vid}.wav")
        comm = edge_tts.Communicate(text, voice="ja-JP-KeitaNeural", rate=rate, pitch=pitch)
        await comm.save(mp3_p)
        subprocess.run(
            ["ffmpeg", "-y", "-i", mp3_p, "-ar", str(SR), "-ac", "2",
             "-af", "silenceremove=start_periods=1:start_threshold=-40dB:stop_periods=-1:stop_duration=0.08:stop_threshold=-40dB,acompressor=threshold=-16dB:ratio=3:attack=5:release=60,treble=g=3",
             wav_p],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        wav_paths[vid] = wav_p
    return wav_paths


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


def add_sub_drop(buf, t_hit, f_start=120.0, f_end=30.0, dur=1.0, gain=0.80):
    i0 = int(round(t_hit * SR))
    n = int(dur * SR)
    phase = 0.0
    for k in range(n):
        idx = i0 + k
        if idx < 0 or idx >= N_FRAMES:
            continue
        t = k / SR
        u = t / dur
        freq = f_end + (f_start - f_end) * math.exp(-t * 7.0)
        phase += 2.0 * math.pi * freq / SR
        env = math.exp(-t * 3.2) * (1.0 - u * 0.2)
        val = math.sin(phase) * gain * env
        buf[idx][0] += val
        buf[idx][1] += val


def build_audio():
    vo_wavs = asyncio.run(synth_vo_lines())

    bgm_buf = [[0.0, 0.0] for _ in range(N_FRAMES)]
    sfx_buf = [[0.0, 0.0] for _ in range(N_FRAMES)]
    vo_buf = [[0.0, 0.0] for _ in range(N_FRAMES)]
    vo_windows = []

    # 1. Psy-Electronic High-Energy BGM up to Burst Hit (0.00..12.48s -> hard stop at shatter!)
    bgm_main = load_wav_stereo(os.path.join(ASSETS, "bgm_psy1.wav"), start_sec=2.0, dur_sec=12.52)
    mix_at(bgm_buf, bgm_main, 0.0, gain=0.30, fade_in=0.20, fade_out=0.08)

    bgm_outro = load_wav_stereo(os.path.join(ASSETS, "bgm_psy1.wav"), start_sec=32.0, dur_sec=2.1)
    mix_at(bgm_buf, bgm_outro, 15.95, gain=0.22, fade_in=0.35, fade_out=0.65)

    # 2. Stadium Crowd Ambience & Roar!
    c_crowd_stad = load_wav_stereo(os.path.join(ASSETS, "sfx_crowd_stadium.wav"), start_sec=0.2, dur_sec=6.0)
    c_crowd_short = load_wav_stereo(os.path.join(ASSETS, "sfx_crowd_short.wav"))
    c_crowd_vic = load_wav_stereo(os.path.join(ASSETS, "sfx_crowd_victory.wav"), start_sec=0.1, dur_sec=5.5)

    # Opening stadium hype buzz + cheer on launch & first clash
    mix_at(sfx_buf, c_crowd_short, 0.85, gain=0.36, fade_in=0.12, fade_out=0.45)
    mix_at(sfx_buf, c_crowd_short, 7.18, gain=0.42, fade_in=0.08, fade_out=0.45)
    # Massive stadium crowd roar erupting right after Burst Finish (12.60s..18.00s)!
    mix_at(sfx_buf, c_crowd_vic, 12.62, gain=0.68, fade_in=0.18, fade_out=1.00)
    mix_at(sfx_buf, c_crowd_stad, 13.10, gain=0.45, fade_in=0.30, fade_out=1.10)

    # 3. Spin Turbine Bed (both blades until 12.467s burst -> only Dragoon remains)
    rng = random.Random(55)
    ph1 = ph2 = 0.0
    for idx in range(N_FRAMES):
        t = idx / SR
        if t < 0.52:
            continue
        fi = min(1.0, (t - 0.52) / 0.25)
        f1 = 158.0 + (26.0 if 4.5 <= t <= 6.33 else 0.0) + (34.0 if 11.0 <= t <= 12.5 else 0.0)
        g1 = 0.048 * fi
        if t < 12.467:
            f2 = 176.0
            g2 = 0.048 * fi
        else:
            f2 = 60.0
            g2 = 0.0
        ph1 += 2.0 * math.pi * f1 / SR
        ph2 += 2.0 * math.pi * f2 / SR
        hum = (math.sin(ph1) + 0.3 * math.sin(2.0 * ph1)) * g1 + (math.sin(ph2) + 0.3 * math.sin(2.0 * ph2)) * g2
        air = rng.uniform(-1.0, 1.0) * 0.010 * fi
        sfx_buf[idx][0] += hum + air
        sfx_buf[idx][1] += hum - air

    # 4. Peak-Aligned Metal/Explosion/Shatter SFX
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
    c_shatter = load_wav_stereo(os.path.join(ASSETS, "sfx_shatter.wav"))
    c_factory = load_wav_stereo(os.path.join(ASSETS, "sfx_factory_hit.wav"))
    c_collapse = load_wav_stereo(os.path.join(ASSETS, "sfx_collapse.wav"), start_sec=0.15, dur_sec=3.1)
    c_echo = load_wav_stereo(os.path.join(ASSETS, "sfx_echo_boom.wav"))

    mix_at(sfx_buf, c_fwhoosh, 0.45, gain=0.60)
    mix_at(sfx_buf, c_mwoosh, 0.567 - 0.157, gain=0.65)
    mix_at(sfx_buf, c_hammer, 0.567 - 0.100, gain=0.75)
    add_sub_drop(sfx_buf, 0.567, f_start=95.0, f_end=45.0, dur=0.35, gain=0.45)

    mix_at(sfx_buf, c_fwhoosh, 4.95, gain=0.75)

    mix_at(sfx_buf, c_cine, 7.100 - 1.172, gain=0.80)
    mix_at(sfx_buf, c_smash, 7.100 - 0.334, gain=0.92)
    mix_at(sfx_buf, c_sword, 7.100 - 0.028, gain=0.85)
    add_sub_drop(sfx_buf, 7.100, f_start=120.0, f_end=38.0, dur=0.65, gain=0.72)

    mix_at(sfx_buf, c_samurai, 9.200 - 0.278, gain=0.88)
    mix_at(sfx_buf, c_sword, 9.200 - 0.028, gain=0.78)
    add_sub_drop(sfx_buf, 9.200, f_start=110.0, f_end=42.0, dur=0.45, gain=0.55)

    mix_at(sfx_buf, c_smash, 10.133 - 0.334, gain=0.92)
    mix_at(sfx_buf, c_explo, 10.133 - 0.034, gain=0.42)
    add_sub_drop(sfx_buf, 10.133, f_start=115.0, f_end=40.0, dur=0.50, gain=0.60)

    mix_at(sfx_buf, c_scrape, 11.833 - 0.178, gain=0.82)
    mix_at(sfx_buf, c_sword, 11.833 - 0.028, gain=0.68)
    mix_at(sfx_buf, c_epic, 12.467 - 0.925, gain=0.95)

    mix_at(sfx_buf, c_shatter, 12.467 - 0.018, gain=1.15)
    mix_at(sfx_buf, c_factory, 12.467 - 0.261, gain=0.92)
    mix_at(sfx_buf, c_explo, 12.467 - 0.034, gain=1.08)
    mix_at(sfx_buf, c_echo, 12.467 - 0.041, gain=0.82)
    mix_at(sfx_buf, c_shock, 12.467 - 0.250, gain=0.70)
    add_sub_drop(sfx_buf, 12.467, f_start=135.0, f_end=28.0, dur=1.35, gain=1.05)

    mix_at(sfx_buf, c_collapse, 12.72, gain=0.65, fade_in=0.05, fade_out=0.60)
    mix_at(sfx_buf, c_hammer, 13.08, gain=0.45)
    mix_at(sfx_buf, c_hammer, 13.38, gain=0.35)

    # 5. Layer Japanese VO Lines + Record Windows for BGM/Crowd Ducking
    vo_timings = []
    for vid, text, _r, _p, t_start, gain in VO_LINES:
        clip = load_wav_stereo(vo_wavs[vid])
        dur_c = len(clip) / SR
        mix_at(vo_buf, clip, t_start, gain=gain, fade_in=0.01, fade_out=0.03)
        vo_windows.append((t_start, t_start + dur_c))
        vo_timings.append({"id": vid, "start": t_start, "end": round(t_start + dur_c, 3), "dur": round(dur_c, 3)})

    # 6. Dynamic Ducking around Impacts & VO so voice + hits punch clearly
    duck_events = [(7.100, 0.55, 0.45), (9.200, 0.45, 0.55), (10.133, 0.45, 0.55)]
    final = [[0.0, 0.0] for _ in range(N_FRAMES)]
    for idx in range(N_FRAMES):
        t = idx / SR
        duck_bgm = 1.0
        duck_sfx = 1.0
        for th, dur_d, min_g in duck_events:
            if th - 0.04 <= t <= th + dur_d:
                if t < th:
                    u = (t - (th - 0.04)) / 0.04
                    d_val = 1.0 - (1.0 - min_g) * u
                else:
                    u = (t - th) / dur_d
                    d_val = min_g + (1.0 - min_g) * (u ** 1.4)
                duck_bgm = min(duck_bgm, d_val)

        for vs, ve in vo_windows:
            if vs - 0.05 <= t <= ve + 0.08:
                duck_bgm = min(duck_bgm, 0.45)
                duck_sfx = min(duck_sfx, 0.72)

        l = bgm_buf[idx][0] * duck_bgm + sfx_buf[idx][0] * duck_sfx + vo_buf[idx][0]
        r = bgm_buf[idx][1] * duck_bgm + sfx_buf[idx][1] * duck_sfx + vo_buf[idx][1]
        final[idx][0] = math.tanh(l * 0.88)
        final[idx][1] = math.tanh(r * 0.88)

    out_wav = os.path.join(ROOT, "50_render", "audio_v6.wav")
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
    return out_wav, vo_timings


if __name__ == "__main__":
    p, vt = build_audio()
    print("Generated v6 audio:", p)
    for row in vt:
        print(" ", row)
