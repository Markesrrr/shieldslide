"""Synthesize clean mono 44.1 kHz Vorbis Foley sound effects for ShieldSlide."""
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


def fft_bandpass(sig: np.ndarray, lo_hz: float, hi_hz: float) -> np.ndarray:
    freqs = np.fft.rfftfreq(sig.size, d=1.0 / SR)
    spec = np.fft.rfft(sig)
    mask = np.ones_like(freqs)
    if lo_hz > 0:
        mask *= np.clip((freqs - lo_hz * 0.65) / max(1.0, lo_hz * 0.35), 0.0, 1.0)
    if hi_hz < SR * 0.5:
        mask *= np.clip((hi_hz * 1.25 - freqs) / max(1.0, hi_hz * 0.25), 0.0, 1.0)
    return np.fft.irfft(spec * mask, n=sig.size)


def seamless_loop_fade(sig: np.ndarray, xfade_ms: float = 45.0) -> np.ndarray:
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
                "-c:a", "libvorbis", "-q:a", "4",
                str(out_path),
            ],
            check=True,
        )
    finally:
        wav_path.unlink(missing_ok=True)


def gen_mount_clack(rng: np.random.Generator) -> np.ndarray:
    dur = 0.24
    t = np.arange(int(SR * dur)) / SR
    # Crisp woody-metallic shield "shlak!" snap
    wood = 0.7 * np.sin(2 * math.pi * (180 + 90 * np.exp(-t * 48)) * t) * np.exp(-t * 32)
    metal = 0.45 * np.sin(2 * math.pi * 1180 * t) * np.exp(-t * 28)
    metal += 0.25 * np.sin(2 * math.pi * 1760 * t) * np.exp(-t * 42)
    click = fft_bandpass(rng.standard_normal(t.size), 900, 4800) * np.exp(-t * 65) * 0.65
    sig = wood + metal + click
    fade_out = np.clip((dur - t) / 0.03, 0.0, 1.0)
    return normalize(sig * fade_out, 0.88)


def gen_dismount(rng: np.random.Generator) -> np.ndarray:
    dur = 0.22
    t = np.arange(int(SR * dur)) / SR
    thud = 0.75 * np.sin(2 * math.pi * (150 - 55 * np.minimum(t * 5, 1.0)) * t) * np.exp(-t * 24)
    scuff = fft_bandpass(rng.standard_normal(t.size), 320, 2200) * np.exp(-t * 20) * 0.45
    return normalize(thud + scuff, 0.78)


def gen_carve_ice(rng: np.random.Generator) -> np.ndarray:
    dur = 1.65
    t = np.arange(int(SR * dur)) / SR
    n = rng.standard_normal(t.size)
    blade = fft_bandpass(n, 2400, 7600)
    shimmer = fft_bandpass(rng.standard_normal(t.size), 4200, 9500) * 0.35
    mod = 0.72 + 0.28 * np.sin(2 * math.pi * 2.4 * t) + 0.14 * np.sin(2 * math.pi * 6.1 * t)
    ring = 0.06 * np.sin(2 * math.pi * 3120 * t) * (0.5 + 0.5 * np.sin(2 * math.pi * 3.7 * t))
    sig = seamless_loop_fade((blade + shimmer) * mod + ring, 60.0)
    return normalize(sig, 0.74)


def gen_carve_snow(rng: np.random.Generator) -> np.ndarray:
    dur = 1.65
    t = np.arange(int(SR * dur)) / SR
    hiss = fft_bandpass(rng.standard_normal(t.size), 550, 4200)
    body = fft_bandpass(rng.standard_normal(t.size), 180, 950) * 0.55
    mod = 0.78 + 0.22 * np.sin(2 * math.pi * 1.9 * t)
    sig = seamless_loop_fade((hiss + body) * mod, 60.0)
    return normalize(sig, 0.72)


def gen_carve_dirt(rng: np.random.Generator) -> np.ndarray:
    dur = 1.60
    t = np.arange(int(SR * dur)) / SR
    grit = fft_bandpass(rng.standard_normal(t.size), 220, 2100)
    rumble = fft_bandpass(rng.standard_normal(t.size), 90, 420) * 0.65
    grain = 0.65 + 0.35 * np.abs(np.sin(2 * math.pi * 5.2 * t + 0.4 * np.sin(2 * math.pi * 1.5 * t)))
    sig = seamless_loop_fade((grit + rumble) * grain, 60.0)
    return normalize(sig, 0.72)


def gen_carve_stone(rng: np.random.Generator) -> np.ndarray:
    dur = 1.50
    t = np.arange(int(SR * dur)) / SR
    scrape = fft_bandpass(rng.standard_normal(t.size), 900, 6200)
    low = fft_bandpass(rng.standard_normal(t.size), 140, 580) * 0.55
    sparks = np.zeros_like(t)
    for _ in range(16):
        idx = int(rng.integers(0, max(1, t.size - 1200)))
        lt = np.arange(1200) / SR
        freq = rng.uniform(2200, 5800)
        sparks[idx:idx + 1200] += 0.35 * np.sin(2 * math.pi * freq * lt) * np.exp(-lt * 180)
    sig = seamless_loop_fade(scrape * 0.75 + low + sparks, 55.0)
    return normalize(sig, 0.78)


def gen_hydroplane(rng: np.random.Generator) -> np.ndarray:
    dur = 1.55
    t = np.arange(int(SR * dur)) / SR
    spray = fft_bandpass(rng.standard_normal(t.size), 700, 5200)
    swell = fft_bandpass(rng.standard_normal(t.size), 160, 720) * 0.60
    skip = 0.62 + 0.38 * np.sin(2 * math.pi * 4.2 * t)
    sig = seamless_loop_fade((spray + swell) * skip, 60.0)
    return normalize(sig, 0.74)


def gen_wind_rush(rng: np.random.Generator) -> np.ndarray:
    dur = 2.0
    t = np.arange(int(SR * dur)) / SR
    whoosh = fft_bandpass(rng.standard_normal(t.size), 160, 1450)
    air = fft_bandpass(rng.standard_normal(t.size), 700, 2900) * 0.30
    swell = 0.76 + 0.24 * np.sin(2 * math.pi * 1.1 * t)
    sig = seamless_loop_fade((whoosh + air) * swell, 85.0)
    return normalize(sig, 0.70)


def gen_spin_boost(rng: np.random.Generator) -> np.ndarray:
    dur = 0.42
    t = np.arange(int(SR * dur)) / SR
    env = np.sin(np.clip(t / dur, 0.0, 1.0) * math.pi) ** 1.3
    noise = fft_bandpass(rng.standard_normal(t.size), 350, 3800) * env
    sweep = 0.38 * np.sin(2 * math.pi * (240 + 520 * (t / dur) ** 1.5) * t) * np.exp(-t * 5.2)
    return normalize(noise * 0.8 + sweep, 0.86)


def gen_mob_bowl(rng: np.random.Generator) -> np.ndarray:
    dur = 0.30
    t = np.arange(int(SR * dur)) / SR
    punch = 0.9 * np.sin(2 * math.pi * (140 - 65 * np.minimum(t * 6, 1.0)) * t) * np.exp(-t * 16)
    clank = 0.45 * np.sin(2 * math.pi * 640 * t) * np.exp(-t * 24)
    crack = fft_bandpass(rng.standard_normal(t.size), 600, 3400) * np.exp(-t * 36) * 0.5
    return normalize(punch + clank + crack, 0.90)


def gen_brake_stop(rng: np.random.Generator) -> np.ndarray:
    dur = 0.32
    t = np.arange(int(SR * dur)) / SR
    thud = 0.8 * np.sin(2 * math.pi * (120 - 50 * np.minimum(t * 4, 1.0)) * t) * np.exp(-t * 14)
    squelch = fft_bandpass(rng.standard_normal(t.size), 280, 1400) * np.exp(-t * 12) * 0.65
    return normalize(thud + squelch, 0.84)


def gen_wax_apply(rng: np.random.Generator) -> np.ndarray:
    dur = 0.36
    t = np.arange(int(SR * dur)) / SR
    rub = fft_bandpass(rng.standard_normal(t.size), 1100, 4600) * np.sin(np.clip(t / dur, 0, 1) * math.pi) * 0.55
    chime = 0.38 * np.sin(2 * math.pi * 880 * t) * np.exp(-t * 10)
    chime += 0.28 * np.sin(2 * math.pi * 1320 * np.maximum(0, t - 0.06)) * np.exp(-np.maximum(0, t - 0.06) * 12) * (t >= 0.06)
    return normalize(rub + chime, 0.78)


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
