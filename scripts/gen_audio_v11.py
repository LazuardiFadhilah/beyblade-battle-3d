"""Generate v11 Audio (19.00s, 44.1kHz Stereo) using Gemini 3.8 Flash TTS with SpeechAnnotation:
  - Expressive hyped Indonesian casual/esports commentator via speech_metadata style
  - Clear VO mix: lower BGM + stronger ducking so commentator is never buried
  - Continuous stadium audience bed + reactive crowd cheers/roar + peak-aligned SFX
"""
import base64
import json
import math
import os
import random
import sqlite3
import struct
import subprocess
import wave

from google import genai

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "50_render", "audio_assets")
VO_DIR = os.path.join(ROOT, "50_render", "vo_gemini_v11_b")
SR = 44100
DUR = 19.0
N_FRAMES = int(SR * DUR)

# (id, text, style, start_sec, gain, atempo)
VO_LINES = [
    (
        "vo_countdown",
        "Three! Two! One! Go shoot!!",
        "hyped, explosive esports tournament MC shouting a fast countdown with rising excitement",
        0.04,
        1.45,
        1.65,
    ),
    (
        "vo_go",
        "Maju, Dragoon! Gas terus!",
        "energetic, casual Indonesian esports shoutcaster cheering excitedly in natural Jakarta Indonesian",
        5.15,
        1.45,
        1.15,
    ),
    (
        "vo_combo",
        "Hantam terus! Jangan kasih kendor!",
        "excited Indonesian esports commentator reacting fast to rapid intense clashes",
        9.10,
        1.45,
        1.10,
    ),
    (
        "vo_finisher",
        "Ini dia, jurus pamungkas, Storm Attack!",
        "dramatic, intense Indonesian anime & esports commentator building up a finishing move",
        10.90,
        1.48,
        1.55,
    ),
    (
        "vo_burst",
        "Burst Finish!! Gila, hancur berkeping-keping!",
        "mind-blown, ecstatic Indonesian shoutcaster screaming in hype disbelief at a huge knockout",
        13.45,
        1.55,
        1.15,
    ),
    (
        "vo_winner",
        "Pemenangnya, Dragoon S!",
        "proud, triumphant Indonesian tournament announcer declaring the champion clearly",
        16.80,
        1.45,
        1.30,
    ),
]


def get_gemini_keys():
    if os.environ.get("GEMINI_API_KEY"):
        return [os.environ["GEMINI_API_KEY"]]
    db = os.path.expanduser("~/.9router/db/data.sqlite")
    con = sqlite3.connect(db)
    rows = con.execute(
        "SELECT authType, data FROM providerConnections WHERE provider LIKE '%gemini%' AND isActive=1"
    ).fetchall()
    keys = []
    for atype, raw in rows:
        if atype != "apikey":
            continue
        d = json.loads(raw)
        key = d.get("apiKey") or d.get("api_key")
        if key:
            keys.append(key)
    if not keys:
        raise RuntimeError("No active Gemini API key found")
    return keys


def synth_vo_lines():
    os.makedirs(VO_DIR, exist_ok=True)
    keys = get_gemini_keys()
    wav_paths = {}

    for idx, (vid, text, style, _t0, _g, tempo) in enumerate(VO_LINES):
        raw_wav = os.path.join(VO_DIR, f"{vid}_raw.wav")
        wav_p = os.path.join(VO_DIR, f"{vid}.wav")
        if not os.path.exists(raw_wav):
            last_err = None
            for k_off in range(min(8, len(keys))):
                key = keys[(10 + idx + k_off) % len(keys)]
                try:
                    client = genai.Client(api_key=key, http_options={"api_version": "v1beta", "timeout": 45000})
                    inter = client.interactions.create(
                        model="gemini-3.8-flash-tts",
                        input=f"({style}): {text}",
                        response_format={"type": "audio"},
                    )
                    dump = inter.model_dump()
                    b64 = (dump.get("output_audio") or {}).get("data")
                    if not b64:
                        raise RuntimeError(f"Empty audio for {vid}")
                    with open(raw_wav, "wb") as fp:
                        fp.write(base64.b64decode(b64))
                    break
                except Exception as exc:  # noqa: BLE001
                    last_err = exc
            else:
                raise RuntimeError(f"Gemini TTS failed for {vid}: {last_err}")

        af = (
            "silenceremove=start_periods=1:start_threshold=-38dB:stop_periods=-1:stop_duration=0.05:stop_threshold=-38dB,"
            f"atempo={tempo},"
            "highpass=f=110,lowpass=f=10500,"
            "acompressor=threshold=-16dB:ratio=3.0:attack=4:release=50"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", raw_wav, "-af", af, "-ar", str(SR), "-ac", "2", wav_p],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wav_paths[vid] = wav_p
    return wav_paths


def load_wav_stereo(path, start_sec=0.0, dur_sec=None):
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        n = wf.getnframes()
        raw = wf.readframes(n)
    if sw != 2:
        raise ValueError(f"Expected 16-bit WAV: {path}")
    samples = struct.unpack(f"<{n * nch}h", raw)
    if nch == 1:
        stereo = [(s / 32768.0, s / 32768.0) for s in samples]
    else:
        stereo = [(samples[i] / 32768.0, samples[i + 1] / 32768.0) for i in range(0, len(samples), 2)]
    if sr != SR:
        ratio = sr / SR
        out_len = int(len(stereo) / ratio)
        stereo = [stereo[min(len(stereo) - 1, int(i * ratio))] for i in range(out_len)]
    i0 = max(0, int(start_sec * SR))
    i1 = len(stereo) if dur_sec is None else min(len(stereo), i0 + int(dur_sec * SR))
    return stereo[i0:i1]


def mix_at(buf, clip, t_sec, gain=1.0, fade_in=0.01, fade_out=0.02):
    i0 = int(t_sec * SR)
    n = len(clip)
    fi = max(1, int(fade_in * SR))
    fo = max(1, int(fade_out * SR))
    for k in range(n):
        idx = i0 + k
        if idx < 0 or idx >= N_FRAMES:
            continue
        env = 1.0
        if k < fi:
            env *= k / fi
        if k >= n - fo:
            env *= max(0.0, (n - k) / fo)
        buf[idx][0] += clip[k][0] * gain * env
        buf[idx][1] += clip[k][1] * gain * env


def add_sub_drop(buf, t_sec, f_start=110.0, f_end=35.0, dur=0.55, gain=0.65):
    i0 = int(t_sec * SR)
    n = int(dur * SR)
    phase = 0.0
    for k in range(n):
        idx = i0 + k
        if idx < 0 or idx >= N_FRAMES:
            continue
        u = k / max(1, n)
        freq = f_start * ((f_end / f_start) ** (u ** 0.7))
        phase += 2.0 * math.pi * freq / SR
        env = math.exp(-u * 4.5) * (min(1.0, k / 60.0))
        val = math.sin(phase) * gain * env
        buf[idx][0] += val
        buf[idx][1] += val


def build_audio():
    vo_wavs = synth_vo_lines()

    bgm_buf = [[0.0, 0.0] for _ in range(N_FRAMES)]
    sfx_buf = [[0.0, 0.0] for _ in range(N_FRAMES)]
    vo_buf = [[0.0, 0.0] for _ in range(N_FRAMES)]
    vo_windows = []

    # 1. Psy-Electronic BGM (controlled so commentator cuts through clearly)
    bgm_main = load_wav_stereo(os.path.join(ASSETS, "bgm_psy1.wav"), start_sec=2.0, dur_sec=11.08)
    mix_at(bgm_buf, bgm_main, 1.92, gain=0.14, fade_in=0.22, fade_out=0.08)
    bgm_outro = load_wav_stereo(os.path.join(ASSETS, "bgm_psy1.wav"), start_sec=32.0, dur_sec=2.3)
    mix_at(bgm_buf, bgm_outro, 16.80, gain=0.12, fade_in=0.35, fade_out=0.65)

    # 2. Live Tournament Audience Bed + Reactive Cheers & Roar
    c_crowd_stad = load_wav_stereo(os.path.join(ASSETS, "sfx_crowd_stadium.wav"), start_sec=0.0, dur_sec=6.4)
    c_crowd_short = load_wav_stereo(os.path.join(ASSETS, "sfx_crowd_short.wav"))
    c_crowd_vic = load_wav_stereo(os.path.join(ASSETS, "sfx_crowd_victory.wav"), start_sec=0.1, dur_sec=6.2)

    mix_at(sfx_buf, c_crowd_stad, 0.0, gain=0.20, fade_in=0.25, fade_out=0.50)
    mix_at(sfx_buf, c_crowd_stad, 5.8, gain=0.22, fade_in=0.50, fade_out=0.50)
    mix_at(sfx_buf, c_crowd_short, 1.75, gain=0.40, fade_in=0.10, fade_out=0.40)
    mix_at(sfx_buf, c_crowd_short, 7.68, gain=0.42, fade_in=0.08, fade_out=0.45)
    mix_at(sfx_buf, c_crowd_short, 10.65, gain=0.40, fade_in=0.08, fade_out=0.45)
    mix_at(sfx_buf, c_crowd_vic, 12.95, gain=0.68, fade_in=0.15, fade_out=1.10)
    mix_at(sfx_buf, c_crowd_stad, 13.30, gain=0.42, fade_in=0.30, fade_out=1.20)

    # 3. Spin Turbine Bed
    rng = random.Random(55)
    ph1 = ph2 = 0.0
    for idx in range(N_FRAMES):
        t = idx / SR
        if t < 2.15:
            continue
        fi = min(1.0, (t - 2.15) / 0.25)
        f1 = 158.0 + (26.0 if 5.17 <= t <= 6.83 else 0.0) + (34.0 if 11.50 <= t <= 12.95 else 0.0)
        g1 = 0.040 * fi
        if t < 12.90:
            f2 = 176.0
            g2 = 0.040 * fi
        else:
            f2 = 60.0
            g2 = 0.0
        ph1 += 2.0 * math.pi * f1 / SR
        ph2 += 2.0 * math.pi * f2 / SR
        hum = (math.sin(ph1) + 0.3 * math.sin(2.0 * ph1)) * g1 + (math.sin(ph2) + 0.3 * math.sin(2.0 * ph2)) * g2
        air = rng.uniform(-1.0, 1.0) * 0.008 * fi
        sfx_buf[idx][0] += hum + air
        sfx_buf[idx][1] += hum - air

    # 4. Peak-Aligned SFX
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

    mix_at(sfx_buf, c_fwhoosh, 1.92, gain=0.65)
    mix_at(sfx_buf, c_mwoosh, 2.233 - 0.157, gain=0.65)
    mix_at(sfx_buf, c_hammer, 2.233 - 0.100, gain=0.72)
    add_sub_drop(sfx_buf, 2.233, f_start=95.0, f_end=45.0, dur=0.35, gain=0.40)
    mix_at(sfx_buf, c_fwhoosh, 5.65, gain=0.62)

    mix_at(sfx_buf, c_cine, 7.600 - 1.172, gain=0.76)
    mix_at(sfx_buf, c_smash, 7.600 - 0.334, gain=0.86)
    mix_at(sfx_buf, c_sword, 7.600 - 0.028, gain=0.80)
    add_sub_drop(sfx_buf, 7.600, f_start=120.0, f_end=38.0, dur=0.65, gain=0.68)

    mix_at(sfx_buf, c_samurai, 9.700 - 0.278, gain=0.80)
    mix_at(sfx_buf, c_sword, 9.700 - 0.028, gain=0.72)
    add_sub_drop(sfx_buf, 9.700, f_start=110.0, f_end=42.0, dur=0.45, gain=0.50)

    mix_at(sfx_buf, c_smash, 10.633 - 0.334, gain=0.84)
    mix_at(sfx_buf, c_explo, 10.633 - 0.034, gain=0.38)
    add_sub_drop(sfx_buf, 10.633, f_start=115.0, f_end=40.0, dur=0.50, gain=0.55)

    mix_at(sfx_buf, c_scrape, 12.400 - 0.178, gain=0.76)
    mix_at(sfx_buf, c_sword, 12.400 - 0.028, gain=0.64)
    mix_at(sfx_buf, c_epic, 12.900 - 0.925, gain=0.88)
    mix_at(sfx_buf, c_shatter, 12.900 - 0.018, gain=1.08)
    mix_at(sfx_buf, c_factory, 12.900 - 0.261, gain=0.86)
    mix_at(sfx_buf, c_explo, 12.900 - 0.034, gain=1.00)
    mix_at(sfx_buf, c_echo, 12.900 - 0.041, gain=0.76)
    mix_at(sfx_buf, c_shock, 12.900 - 0.250, gain=0.64)
    add_sub_drop(sfx_buf, 12.900, f_start=135.0, f_end=28.0, dur=1.35, gain=0.95)

    mix_at(sfx_buf, c_collapse, 13.15, gain=0.58, fade_in=0.05, fade_out=0.60)
    mix_at(sfx_buf, c_hammer, 13.52, gain=0.40)
    mix_at(sfx_buf, c_hammer, 13.82, gain=0.32)

    # 5. Layer Gemini 3.8 Flash TTS VO
    vo_timings = []
    for vid, _txt, _st, t_start, gain, _tempo in VO_LINES:
        clip = load_wav_stereo(vo_wavs[vid])
        dur_c = len(clip) / SR
        mix_at(vo_buf, clip, t_start, gain=gain, fade_in=0.01, fade_out=0.03)
        vo_windows.append((t_start, t_start + dur_c))
        vo_timings.append({"id": vid, "start": t_start, "end": round(t_start + dur_c, 3), "dur": round(dur_c, 3)})

    duck_events = [(7.600, 0.55, 0.45), (9.700, 0.45, 0.55), (10.633, 0.45, 0.55)]
    out_pcm = bytearray()
    for idx in range(N_FRAMES):
        t = idx / SR
        bgm_d = 1.0
        sfx_d = 1.0
        for t0, t1 in vo_windows:
            if t0 - 0.05 <= t <= t1 + 0.08:
                bgm_d = min(bgm_d, 0.22)
                sfx_d = min(sfx_d, 0.58)
        for tc, dl, amt in duck_events:
            if tc - 0.04 <= t <= tc + dl:
                bgm_d = min(bgm_d, amt)
        l = math.tanh((bgm_buf[idx][0] * bgm_d + sfx_buf[idx][0] * sfx_d + vo_buf[idx][0]) * 0.92)
        r = math.tanh((bgm_buf[idx][1] * bgm_d + sfx_buf[idx][1] * sfx_d + vo_buf[idx][1]) * 0.92)
        out_pcm += struct.pack("<hh", max(-32767, min(32767, int(l * 32767))), max(-32767, min(32767, int(r * 32767))))

    out_wav = os.path.join(ROOT, "50_render", "audio_v11.wav")
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(out_pcm))
    print("@@JSON@@", json.dumps({"ok": True, "out_wav": out_wav, "vo_timings": vo_timings}))


if __name__ == "__main__":
    build_audio()
