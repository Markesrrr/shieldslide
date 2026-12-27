#!/usr/bin/env python3
"""Generate a 15.00s 120 BPM energetic trailer soundtrack + alpine/cave ambience
+ beat-synced ShieldSlide Foley normalized to -14 LUFS via ffmpeg loudnorm."""

from __future__ import annotations

import math
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SOUNDS_DIR = ROOT / "src" / "main" / "resources" / "assets" / "shieldslide" / "sounds"
OUT_DIR = ROOT / "media"
RAW_WAV = OUT_DIR / ".tmp_raw_audio.wav"
MASTER_WAV = OUT_DIR / ".tmp_master_audio.wav"

SR = 48000
DUR = 15.0
N = int(SR * DUR)


def decode_ogg_mono(path: Path, pitch_mult: float = 1.0) -> np.ndarray:
    af = f"asetrate={int(SR * pitch_mult)},aresample={SR}" if abs(pitch_mult - 1.0) > 1e-3 else f"aresample={SR}"
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-af", af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype=np.float32).copy()


def fft_bandpass(sig: np.ndarray, lo_hz: float, hi_hz: float) -> np.ndarray:
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(len(sig), 1.0 / SR)
    mask = ((freqs >= lo_hz) & (freqs <= hi_hz)).astype(np.float32)
    lo_edge = (freqs >= lo_hz * 0.65) & (freqs < lo_hz)
    hi_edge = (freqs > hi_hz) & (freqs <= hi_hz * 1.45)
    if np.any(lo_edge):
        mask[lo_edge] = 0.5 - 0.5 * np.cos(np.pi * (freqs[lo_edge] - lo_hz * 0.65) / max(1.0, lo_hz * 0.35))
    if np.any(hi_edge):
        mask[hi_edge] = 0.5 + 0.5 * np.cos(np.pi * (freqs[hi_edge] - hi_hz) / max(1.0, hi_hz * 0.45))
    return np.fft.irfft(spec * mask, n=len(sig)).astype(np.float32)


def add_stereo(mix: np.ndarray, mono: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(start_s * SR))
    if i0 >= N:
        return
    ln = min(len(mono), N - i0)
    if ln <= 0:
        return
    ang = (pan + 1.0) * math.pi * 0.25
    mix[i0 : i0 + ln, 0] += mono[:ln] * math.cos(ang) * gain
    mix[i0 : i0 + ln, 1] += mono[:ln] * math.sin(ang) * gain


def add_looped_window(mix: np.ndarray, mono: np.ndarray, s0: float, s1: float, gain: float, fade_s: float = 0.14) -> None:
    i0, i1 = int(round(s0 * SR)), min(N, int(round(s1 * SR)))
    ln = i1 - i0
    if ln <= 0 or len(mono) == 0:
        return
    tiled = np.resize(mono, ln).astype(np.float32)
    fn = min(int(SR * fade_s), ln // 3)
    if fn > 0:
        w = np.linspace(0.0, 1.0, fn, dtype=np.float32)
        tiled[:fn] *= w
        tiled[-fn:] *= w[::-1]
    mix[i0:i1, 0] += tiled * gain * 0.96
    mix[i0:i1, 1] += tiled * gain * 1.04


def make_whoosh(rng: np.random.Generator, dur_s: float = 0.34) -> np.ndarray:
    ln = int(SR * dur_s)
    t = np.linspace(0.0, dur_s, ln, dtype=np.float32)
    noise = fft_bandpass(rng.standard_normal(ln).astype(np.float32), 200.0, 3200.0)
    env = np.maximum(0.0, np.sin(np.pi * (t / dur_s))) ** 1.6
    freq = 165.0 * np.exp(-t * 5.6) + 38.0
    sub = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 7.0) * 0.85
    return (noise * env * 0.45 + sub).astype(np.float32)


def make_kick(dur_s: float = 0.26) -> np.ndarray:
    ln = int(SR * dur_s)
    t = np.linspace(0.0, dur_s, ln, dtype=np.float32)
    freq = 135.0 * np.exp(-t * 17.0) + 44.0
    return (np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 12.0) + np.exp(-t * 95.0) * 0.14).astype(np.float32)


def make_hat(rng: np.random.Generator, dur_s: float = 0.05) -> np.ndarray:
    ln = int(SR * dur_s)
    t = np.linspace(0.0, dur_s, ln, dtype=np.float32)
    return (fft_bandpass(rng.standard_normal(ln).astype(np.float32), 5000.0, 13000.0) * np.exp(-t * 70.0)).astype(np.float32)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2641)
    t = np.arange(N, dtype=np.float32) / SR

    music = np.zeros((N, 2), dtype=np.float32)
    amb = np.zeros((N, 2), dtype=np.float32)
    sfx = np.zeros((N, 2), dtype=np.float32)

    # Layer 1: Continuous alpine/cave wind ambience
    wind_l = fft_bandpass(rng.standard_normal(N).astype(np.float32), 90.0, 620.0)
    wind_r = fft_bandpass(rng.standard_normal(N).astype(np.float32), 90.0, 620.0)
    air_l = fft_bandpass(rng.standard_normal(N).astype(np.float32), 1400.0, 3800.0)
    air_r = fft_bandpass(rng.standard_normal(N).astype(np.float32), 1400.0, 3800.0)
    breath = 0.72 + 0.28 * np.sin(2.0 * np.pi * 0.30 * t)
    amb[:, 0] = (wind_l * 0.10 + air_l * 0.025) * breath
    amb[:, 1] = (wind_r * 0.10 + air_r * 0.025) * breath

    # Layer 2: 120 BPM exhilarating modern synth + bass + kick/hat
    chords = [
        (0.0, 3.2, [196.00, 246.94, 293.66], 98.00),     # G (Act 1: Deep Freeze soar)
        (3.2, 6.2, [164.81, 196.00, 246.94], 82.41),     # Em (Act 2: Alpine glide)
        (6.2, 9.0, [130.81, 164.81, 196.00], 65.41),     # C (Act 3: Spark momentum)
        (9.0, 11.5, [146.83, 185.00, 220.00], 73.42),    # D (Act 4: Hydroplane rush)
        (11.5, 15.0, [196.00, 246.94, 293.66, 392.00], 98.00),  # Bright G maj resolve (CTA)
    ]

    pad_l = np.zeros(N, dtype=np.float32)
    pad_r = np.zeros(N, dtype=np.float32)
    bass = np.zeros(N, dtype=np.float32)

    for s0, s1, freqs, bass_hz in chords:
        i0, i1 = int(s0 * SR), min(N, int(s1 * SR))
        st = np.arange(i1 - i0, dtype=np.float32) / SR
        dur_c = s1 - s0
        env = np.minimum(st / 0.12, 1.0) * np.minimum((dur_c - st) / 0.20, 1.0)
        if s0 >= 11.5:
            env = np.minimum(st / 0.14, 1.0) * np.clip((dur_c - st) / 0.90, 0.0, 1.0)
        cl = np.zeros_like(st)
        cr = np.zeros_like(st)
        for fi, f0 in enumerate(freqs):
            det = 0.003 * (fi - 1)
            wave_a = np.sin(2.0 * np.pi * f0 * (1.0 - det) * st) + 0.22 * np.sin(4.0 * np.pi * f0 * st)
            wave_b = np.sin(2.0 * np.pi * f0 * (1.0 + det) * st) + 0.22 * np.sin(4.0 * np.pi * f0 * st)
            cl += wave_a
            cr += wave_b
        pad_l[i0:i1] += (cl / len(freqs)) * env * 0.26
        pad_r[i0:i1] += (cr / len(freqs)) * env * 0.26

        # Driving 8th-note bass pulse during action (0..11.5s)
        pulse_env = 0.52 + 0.48 * (0.5 + 0.5 * np.sin(2.0 * np.pi * 4.0 * st - math.pi * 0.5)) if s0 < 11.5 else 0.72
        b_wave = (np.sin(2.0 * np.pi * bass_hz * st) + 0.30 * np.sin(4.0 * np.pi * bass_hz * st)) * env * pulse_env * 0.24
        bass[i0:i1] += b_wave

    music[:, 0] = pad_l + bass
    music[:, 1] = pad_r + bass

    # Beat grid @ 120 BPM (0.50s)
    kick = make_kick()
    hat = make_hat(rng)
    for beat_idx in range(23):
        bt = beat_idx * 0.50
        if bt >= 11.50:
            break
        add_stereo(music, kick, bt, gain=0.40 if bt >= 3.0 else 0.28, pan=0.0)
        if bt >= 0.70:
            add_stereo(music, hat, bt + 0.25, gain=0.14 if bt < 6.0 else 0.20, pan=0.22 if beat_idx % 2 == 0 else -0.22)
        if bt >= 6.20:
            add_stereo(music, hat, bt + 0.125, gain=0.10, pan=-0.18)

    # Layer 3: Real ShieldSlide Foley synced precisely to video beats
    mount_clack = decode_ogg_mono(SOUNDS_DIR / "mount_clack.ogg")
    carve_ice = decode_ogg_mono(SOUNDS_DIR / "carve_ice.ogg")
    carve_snow = decode_ogg_mono(SOUNDS_DIR / "carve_snow.ogg")
    carve_stone = decode_ogg_mono(SOUNDS_DIR / "carve_stone.ogg")
    hydroplane = decode_ogg_mono(SOUNDS_DIR / "hydroplane.ogg")
    wind_rush = decode_ogg_mono(SOUNDS_DIR / "wind_rush.ogg")
    spin_boost = decode_ogg_mono(SOUNDS_DIR / "spin_boost.ogg")
    mob_bowl = decode_ogg_mono(SOUNDS_DIR / "mob_bowl.ogg")
    wax_apply = decode_ogg_mono(SOUNDS_DIR / "wax_apply.ogg")

    # Act 1: Brittle Ice surprise mount & carve
    add_stereo(sfx, mount_clack, 0.68, gain=0.95, pan=0.0)
    add_looped_window(sfx, carve_ice, 0.72, 3.16, gain=0.48)
    add_looped_window(sfx, wind_rush, 0.90, 3.18, gain=0.22)

    # Act 2: Frozen Peak transition + snow glide + wax sparkle
    add_stereo(sfx, make_whoosh(rng), 3.12, gain=0.58)
    add_looped_window(sfx, carve_snow, 3.24, 6.16, gain=0.52)
    add_stereo(sfx, wax_apply, 3.55, gain=0.65, pan=0.18)

    # Act 3: Mineshaft transition + stone sparks + 7.50s 360° Spin-Boost + 7.62s Mob Bowl!
    add_stereo(sfx, make_whoosh(rng), 6.12, gain=0.64)
    add_looped_window(sfx, carve_stone, 6.24, 8.96, gain=0.42)
    add_stereo(sfx, spin_boost, 7.50, gain=0.92, pan=0.0)
    add_stereo(sfx, mob_bowl, 7.62, gain=0.95, pan=0.26)

    # Act 4: Glacial Lake transition + hydroplane skim + wind rush
    add_stereo(sfx, make_whoosh(rng), 8.92, gain=0.60)
    add_looped_window(sfx, hydroplane, 9.04, 11.46, gain=0.52)
    add_looped_window(sfx, wind_rush, 9.20, 11.48, gain=0.25)

    # CTA reveal boom + clean shield shimmer
    add_stereo(sfx, make_whoosh(rng, 0.48), 11.42, gain=0.70)
    add_stereo(sfx, mount_clack, 11.55, gain=0.45, pan=0.0)

    # Gentle music ducking around major SFX transients
    duck = np.ones(N, dtype=np.float32)
    for hit_s, depth in [(0.68, 0.55), (7.50, 0.45), (7.62, 0.40), (11.50, 0.35)]:
        hi = int(hit_s * SR)
        span = int(0.32 * SR)
        a, b = max(0, hi - int(0.03 * SR)), min(N, hi + span)
        t_d = np.linspace(0.0, 1.0, b - a, dtype=np.float32)
        duck[a:b] = np.minimum(duck[a:b], 1.0 - depth * np.exp(-t_d * 3.8))

    mix = music * duck[:, None] + amb + sfx
    # Soft limiter & tail fade
    tail = int(0.35 * SR)
    mix[-tail:] *= np.linspace(1.0, 0.0, tail, dtype=np.float32)[:, None]
    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix *= 0.92 / peak

    pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(RAW_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # Normalize to exact -14 LUFS broadcast target via ffmpeg loudnorm
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(RAW_WAV),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=10",
            "-ar", str(SR), "-ac", "2",
            str(MASTER_WAV),
        ],
        check=True,
    )
    RAW_WAV.unlink(missing_ok=True)

    # Verify with ebur128
    res = subprocess.run(
        ["ffmpeg", "-i", str(MASTER_WAV), "-af", "ebur128", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.findall(r"I:\s*([-\d.]+)\s*LUFS", res.stderr)
    lufs = float(m[-1]) if m else float("nan")
    print(f"Master audio written: {MASTER_WAV}  Integrated Loudness = {lufs:.1f} LUFS")


if __name__ == "__main__":
    main()
