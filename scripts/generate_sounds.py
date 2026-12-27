"""Synthesize lush, seamless mono 44.1 kHz Vorbis ASMR Foley sound effects for ShieldSlide."""
from __future__ import annotations

import math
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

SR = 44100
OUT_DIR = Path(__file__).resolve().parent.parent / "src" / "main" / "resources" / "assets" / "shieldslide" / "sounds"


def normalize(sig: np.ndarray, peak: float = 0.85) -> np.ndarray:
    m = float(np.max(np.abs(sig))) if sig.size else 1.0
    if m < 1e-6:
        return sig
    return np.clip(sig * (peak / m), -1.0, 1.0)


def soft_limit(sig: np.ndarray, drive: float = 1.15) -> np.ndarray:
    return np.tanh(sig * drive) / math.tanh(drive)


def fft_bandpass(sig: np.ndarray, lo_hz: float, hi_hz: float) -> np.ndarray:
    freqs = np.fft.rfftfreq(sig.size, d=1.0 / SR)
    spec = np.fft.rfft(sig)
    mask = np.ones_like(freqs)
    if lo_hz > 0:
        mask *= np.clip((freqs - lo_hz * 0.62) / max(1.0, lo_hz * 0.38), 0.0, 1.0)
    if hi_hz < SR * 0.5:
        mask *= np.clip((hi_hz * 1.28 - freqs) / max(1.0, hi_hz * 0.28), 0.0, 1.0)
    # Smooth transition curve so bandpass never rings harshly
    mask = mask * mask * (3.0 - 2.0 * mask)
    return np.fft.irfft(spec * mask, n=sig.size)


def pink_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    """Warm 1/f spectral tilt noise — silky and velvety instead of harsh white static."""
    white = rng.standard_normal(n)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = np.fft.rfft(white)
    tilt = 1.0 / np.maximum(freqs, 18.0) ** 0.5
    tilt[0] = 0.0
    out = np.fft.irfft(spec * tilt, n=n)
    std = float(np.std(out))
    return out / std if std > 1e-6 else out


def scatter_micro_grains(
    rng: np.random.Generator,
    n: int,
    count: int,
    lo_hz: float,
    hi_hz: float,
    min_ms: float,
    max_ms: float,
    gain: float = 0.35,
    ring_hz: tuple[float, float] | None = None,
) -> np.ndarray:
    """Scatter delicate granular micro-bursts with wrap-around indexing for seamless looping."""
    buf = np.zeros(n, dtype=np.float64)
    for _ in range(count):
        glen = int(SR * rng.uniform(min_ms, max_ms) / 1000.0)
        glen = max(32, min(glen, n // 4))
        idx = int(rng.integers(0, n))
        win = np.hanning(glen)
        raw = rng.standard_normal(glen)
        if ring_hz is not None:
            lt = np.arange(glen) / SR
            f = rng.uniform(ring_hz[0], ring_hz[1])
            decay = np.exp(-lt * rng.uniform(110.0, 260.0))
            grain = (0.55 * fft_bandpass(raw, lo_hz, hi_hz) + 0.45 * np.sin(2.0 * math.pi * f * lt)) * win * decay
        else:
            grain = fft_bandpass(raw, lo_hz, hi_hz) * win
        amp = rng.uniform(0.35, 1.0) * gain
        gmax = float(np.max(np.abs(grain)))
        if gmax > 1e-6:
            grain = grain * (amp / gmax)
        end = idx + glen
        if end <= n:
            buf[idx:end] += grain
        else:
            first = n - idx
            buf[idx:] += grain[:first]
            buf[: glen - first] += grain[first:]
    return buf


def seamless_loop_fade(sig: np.ndarray, xfade_ms: float = 200.0) -> np.ndarray:
    """Equal-power sin/cos crossfade so continuous loop boundaries are completely imperceptible."""
    n = int(SR * xfade_ms / 1000.0)
    if sig.size <= n * 3:
        return sig
    out = sig[:-n].copy()
    t = np.linspace(0.0, 1.0, n, dtype=np.float64)
    w_in = np.sin(t * math.pi * 0.5)
    w_out = np.cos(t * math.pi * 0.5)
    out[:n] = out[:n] * w_in + sig[-n:] * w_out
    return out


def save_ogg(sig: np.ndarray, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(sig, -1.0, 1.0) * 32767.0).astype("<i2")
    out_path = OUT_DIR / f"{name}.ogg"
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = Path(tf.name)
    try:
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(wav_path),
                "-ac", "1", "-ar", str(SR),
                "-c:a", "libvorbis", "-q:a", "6",
                str(out_path),
            ],
            check=True,
        )
    finally:
        wav_path.unlink(missing_ok=True)


def gen_mount_clack(rng: np.random.Generator) -> np.ndarray:
    dur = 0.26
    t = np.arange(int(SR * dur)) / SR
    # Tactile wooden shield flip + crisp iron rim latch + airy drop snap
    wood = 0.72 * np.sin(2 * math.pi * (175 + 110 * np.exp(-t * 42)) * t) * np.exp(-t * 26)
    sub = 0.38 * np.sin(2 * math.pi * 92 * t) * np.exp(-t * 20)
    metal = 0.42 * np.sin(2 * math.pi * 1240 * t) * np.exp(-t * 24)
    metal += 0.24 * np.sin(2 * math.pi * 1890 * t) * np.exp(-t * 36)
    click = fft_bandpass(rng.standard_normal(t.size), 1100, 6200) * np.exp(-t * 62) * 0.62
    sig = soft_limit(wood + sub + metal + click, 1.2)
    fade_out = np.clip((dur - t) / 0.035, 0.0, 1.0)
    return normalize(sig * fade_out, 0.88)


def gen_dismount(rng: np.random.Generator) -> np.ndarray:
    dur = 0.24
    t = np.arange(int(SR * dur)) / SR
    thud = 0.70 * np.sin(2 * math.pi * (145 - 58 * np.minimum(t * 5.2, 1.0)) * t) * np.exp(-t * 22)
    latch = 0.25 * np.sin(2 * math.pi * 980 * np.maximum(0.0, t - 0.02)) * np.exp(-np.maximum(0.0, t - 0.02) * 34) * (t >= 0.02)
    scuff = fft_bandpass(pink_noise(rng, t.size), 280, 2600) * np.exp(-t * 18) * 0.48
    fade_out = np.clip((dur - t) / 0.04, 0.0, 1.0)
    return normalize((thud + latch + scuff) * fade_out, 0.76)


def gen_carve_snow(rng: np.random.Generator) -> np.ndarray:
    # 3.4s -> 3.2s seamless loop: deep velvety powder bed + silky whisper + 240 ASMR snow micro-crunches
    dur = 3.40
    t = np.arange(int(SR * dur)) / SR
    n = t.size
    cushion = fft_bandpass(pink_noise(rng, n), 90, 460) * 0.82
    ribbon = fft_bandpass(pink_noise(rng, n), 650, 2500) * 0.62
    air_frost = fft_bandpass(rng.standard_normal(n), 3000, 9200) * 0.14
    grains = scatter_micro_grains(rng, n, count=240, lo_hz=3200, hi_hz=11500, min_ms=4.0, max_ms=15.0, gain=0.42)
    flow = 0.84 + 0.10 * np.sin(2 * math.pi * (1.0 / 3.2) * 2.0 * t) + 0.06 * np.sin(2 * math.pi * (1.0 / 3.2) * 5.0 * t + 0.7)
    sig = seamless_loop_fade(soft_limit((cushion + ribbon + air_frost) * flow + grains, 1.12), 200.0)
    return normalize(sig, 0.76)


def gen_carve_ice(rng: np.random.Generator) -> np.ndarray:
    # 3.4s -> 3.2s seamless loop: glassy skate shave + whisper harmonics + 160 ice-crystal crackles
    dur = 3.40
    t = np.arange(int(SR * dur)) / SR
    n = t.size
    base_glide = fft_bandpass(pink_noise(rng, n), 180, 950) * 0.36
    blade = fft_bandpass(pink_noise(rng, n), 1500, 6800) * 0.78
    sheen = fft_bandpass(rng.standard_normal(n), 4500, 12000) * 0.22
    # Whisper-soft frozen harmonics
    harmonics = (
        0.032 * np.sin(2 * math.pi * 1480 * t) * (0.65 + 0.35 * np.sin(2 * math.pi * 0.9 * t))
        + 0.026 * np.sin(2 * math.pi * 2220 * t) * (0.60 + 0.40 * np.sin(2 * math.pi * 1.3 * t + 1.1))
        + 0.018 * np.sin(2 * math.pi * 3330 * t) * (0.55 + 0.45 * np.sin(2 * math.pi * 1.7 * t + 2.0))
        + 0.012 * np.sin(2 * math.pi * 4980 * t) * (0.50 + 0.50 * np.sin(2 * math.pi * 2.1 * t + 0.4))
    )
    crystals = scatter_micro_grains(
        rng, n, count=160, lo_hz=4200, hi_hz=13000, min_ms=3.0, max_ms=10.0,
        gain=0.45, ring_hz=(2800.0, 6800.0)
    )
    mod = 0.86 + 0.09 * np.sin(2 * math.pi * (1.0 / 3.2) * 3.0 * t) + 0.05 * np.sin(2 * math.pi * (1.0 / 3.2) * 7.0 * t)
    sig = seamless_loop_fade(soft_limit((base_glide + blade + sheen) * mod + harmonics + crystals, 1.10), 200.0)
    return normalize(sig, 0.78)


def gen_carve_stone(rng: np.random.Generator) -> np.ndarray:
    # 3.2s -> 3.0s seamless loop: resonant shield-edge steel grit + stone scrape + 95 sizzling sparks
    dur = 3.20
    t = np.arange(int(SR * dur)) / SR
    n = t.size
    grit = fft_bandpass(pink_noise(rng, n), 120, 720) * 0.78
    scrape = fft_bandpass(pink_noise(rng, n), 1100, 5200) * 0.65
    steel = (
        0.045 * np.sin(2 * math.pi * 410 * t) * (0.7 + 0.3 * np.sin(2 * math.pi * 2.4 * t))
        + 0.032 * np.sin(2 * math.pi * 840 * t) * (0.65 + 0.35 * np.sin(2 * math.pi * 3.6 * t + 0.8))
    )
    sparks = scatter_micro_grains(
        rng, n, count=95, lo_hz=2400, hi_hz=11000, min_ms=2.0, max_ms=12.0,
        gain=0.55, ring_hz=(2600.0, 7400.0)
    )
    flow = 0.86 + 0.14 * np.sin(2 * math.pi * (1.0 / 3.0) * 4.0 * t)
    sig = seamless_loop_fade(soft_limit((grit + scrape + steel) * flow + sparks, 1.18), 200.0)
    return normalize(sig, 0.80)


def gen_carve_dirt(rng: np.random.Generator) -> np.ndarray:
    # 3.2s -> 3.0s seamless loop: warm earthy turf brush + 170 pebble/soil micro-taps
    dur = 3.20
    t = np.arange(int(SR * dur)) / SR
    n = t.size
    turf = fft_bandpass(pink_noise(rng, n), 130, 2200) * 0.80
    sub_roll = fft_bandpass(pink_noise(rng, n), 75, 320) * 0.45
    taps = scatter_micro_grains(rng, n, count=170, lo_hz=800, hi_hz=4400, min_ms=3.5, max_ms=13.0, gain=0.38)
    flow = 0.85 + 0.15 * np.sin(2 * math.pi * (1.0 / 3.0) * 3.0 * t + 0.5)
    sig = seamless_loop_fade(soft_limit((turf + sub_roll) * flow + taps, 1.12), 200.0)
    return normalize(sig, 0.76)


def gen_hydroplane(rng: np.random.Generator) -> np.ndarray:
    # 3.2s -> 3.0s seamless loop: sparkling frothy water sheet + warm wake + 120 liquid bubble pings
    dur = 3.20
    t = np.arange(int(SR * dur)) / SR
    n = t.size
    wake = fft_bandpass(pink_noise(rng, n), 120, 500) * 0.72
    sheet = fft_bandpass(pink_noise(rng, n), 650, 6400) * 0.70
    bubbles = scatter_micro_grains(
        rng, n, count=120, lo_hz=1100, hi_hz=4600, min_ms=5.0, max_ms=18.0,
        gain=0.40, ring_hz=(950.0, 2900.0)
    )
    skip = 0.80 + 0.14 * np.sin(2 * math.pi * (1.0 / 3.0) * 5.0 * t) + 0.06 * np.sin(2 * math.pi * (1.0 / 3.0) * 9.0 * t)
    sig = seamless_loop_fade(soft_limit((wake + sheet) * skip + bubbles, 1.12), 200.0)
    return normalize(sig, 0.77)


def gen_wind_rush(rng: np.random.Generator) -> np.ndarray:
    # 3.82s -> 3.6s seamless loop: lush alpine mountain airflow (zero harshness!)
    dur = 3.82
    t = np.arange(int(SR * dur)) / SR
    n = t.size
    low_air = fft_bandpass(pink_noise(rng, n), 110, 920) * 0.82
    high_sheen = fft_bandpass(pink_noise(rng, n), 1350, 3200) * 0.28
    swell = 0.84 + 0.10 * np.sin(2 * math.pi * (1.0 / 3.6) * 2.0 * t) + 0.06 * np.sin(2 * math.pi * (1.0 / 3.6) * 3.0 * t + 1.4)
    sig = seamless_loop_fade(soft_limit((low_air + high_sheen) * swell, 1.08), 220.0)
    return normalize(sig, 0.72)


def gen_spin_boost(rng: np.random.Generator) -> np.ndarray:
    dur = 0.44
    t = np.arange(int(SR * dur)) / SR
    env = np.sin(np.clip(t / dur, 0.0, 1.0) * math.pi) ** 1.18
    whoosh = fft_bandpass(pink_noise(rng, t.size), 280, 4400) * env * 0.90
    sheen = fft_bandpass(rng.standard_normal(t.size), 2400, 7600) * (env ** 1.6) * 0.22
    sweep = 0.34 * np.sin(2 * math.pi * (210 + 620 * (t / dur) ** 1.45) * t) * np.exp(-t * 4.8)
    return normalize(soft_limit(whoosh + sheen + sweep, 1.15), 0.86)


def gen_mob_bowl(rng: np.random.Generator) -> np.ndarray:
    dur = 0.32
    t = np.arange(int(SR * dur)) / SR
    punch = 0.92 * np.sin(2 * math.pi * (148 - 72 * np.minimum(t * 6.0, 1.0)) * t) * np.exp(-t * 15)
    clank = 0.42 * np.sin(2 * math.pi * 690 * t) * np.exp(-t * 22)
    clank += 0.20 * np.sin(2 * math.pi * 1380 * t) * np.exp(-t * 30)
    crack = fft_bandpass(pink_noise(rng, t.size), 600, 4200) * np.exp(-t * 30) * 0.56
    fade_out = np.clip((dur - t) / 0.035, 0.0, 1.0)
    return normalize(soft_limit((punch + clank + crack) * fade_out, 1.22), 0.90)


def gen_brake_stop(rng: np.random.Generator) -> np.ndarray:
    dur = 0.34
    t = np.arange(int(SR * dur)) / SR
    thud = 0.78 * np.sin(2 * math.pi * (118 - 48 * np.minimum(t * 4.2, 1.0)) * t) * np.exp(-t * 13)
    dig = fft_bandpass(pink_noise(rng, t.size), 260, 2200) * np.exp(-t * 10) * 0.68
    fade_out = np.clip((dur - t) / 0.04, 0.0, 1.0)
    return normalize(soft_limit((thud + dig) * fade_out, 1.15), 0.84)


def gen_wax_apply(rng: np.random.Generator) -> np.ndarray:
    dur = 0.40
    t = np.arange(int(SR * dur)) / SR
    rub = fft_bandpass(pink_noise(rng, t.size), 950, 5200) * np.sin(np.clip(t / dur, 0, 1) * math.pi) * 0.58
    chime = 0.34 * np.sin(2 * math.pi * 880 * t) * np.exp(-t * 9.5)
    chime += 0.26 * np.sin(2 * math.pi * 1320 * np.maximum(0, t - 0.06)) * np.exp(-np.maximum(0, t - 0.06) * 11) * (t >= 0.06)
    chime += 0.16 * np.sin(2 * math.pi * 1760 * np.maximum(0, t - 0.11)) * np.exp(-np.maximum(0, t - 0.11) * 12) * (t >= 0.11)
    return normalize(soft_limit(rub + chime, 1.08), 0.78)


def main() -> None:
    rng = np.random.default_rng(26410)
    generators = {
        "mount_clack": gen_mount_clack,
        "dismount": gen_dismount,
        "carve_ice": gen_carve_ice,
        "carve_snow": gen_carve_snow,
        "carve_dirt": gen_carve_dirt,
        "carve_stone": gen_carve_stone,
        "hydroplane": gen_hydroplane,
        "wind_rush": gen_wind_rush,
        "spin_boost": gen_spin_boost,
        "mob_bowl": gen_mob_bowl,
        "brake_stop": gen_brake_stop,
        "wax_apply": gen_wax_apply,
    }
    for name, fn in generators.items():
        save_ogg(fn(rng), name)
        print(f"Generated {name}.ogg")


if __name__ == "__main__":
    main()
