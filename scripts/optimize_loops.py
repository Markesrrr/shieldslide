#!/usr/bin/env python3
"""Encode razor-sharp HD animated .webp (libwebp_anim with real inter-frame delta compression)
and clean .gif loops directly from the 1920x1080 ShieldSlide trailer MP4."""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRAILER_MP4 = ROOT / "media" / "videos" / "shieldslide_trailer_16x9.mp4"
OUT_GIFS = ROOT / "media" / "gifs"

CLIPS = [
    ("shieldslide_brittle_ice",    0.85, 2.20),
    ("shieldslide_powder_snow",    3.45, 2.30),
    ("shieldslide_sparks_bowling", 6.60, 2.20),
    ("shieldslide_hydroplane",     9.20, 2.15),
]


def encode_webp_hd(start_s: float, dur_s: float, out_path: Path, max_bytes: int) -> tuple[int, int, int, int]:
    presets = (
        (16, 1280, 720, 82),
        (16, 1280, 720, 76),
        (16, 1024, 576, 82),
        (16, 960, 540, 80),
        (15, 960, 540, 74),
        (14, 854, 480, 74),
        (12, 768, 432, 68),
        (12, 640, 360, 62),
    )
    for fps, w, h, q in presets:
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-ss", f"{start_s:.2f}",
                "-t", f"{dur_s:.2f}",
                "-i", str(TRAILER_MP4),
                "-vf", f"fps={fps},scale={w}:{h}:flags=lanczos",
                "-c:v", "libwebp_anim",
                "-lossless", "0",
                "-compression_level", "4",
                "-preset", "picture",
                "-q:v", str(q),
                "-loop", "0",
                "-an",
                str(out_path),
            ],
            check=True,
        )
        if out_path.stat().st_size <= max_bytes:
            return fps, w, h, q
    return presets[-1]


def encode_gif_hd(start_s: float, dur_s: float, out_path: Path, max_bytes: int) -> tuple[int, int, int, int]:
    presets = (
        (15, 800, 450, 192),
        (14, 720, 405, 160),
        (12, 640, 360, 128),
        (10, 560, 315, 96),
    )
    for fps, w, h, colors in presets:
        vf = (
            f"fps={fps},scale={w}:{h}:flags=lanczos,split[s0][s1];"
            f"[s0]palettegen=max_colors={colors}:stats_mode=diff[p];"
            f"[s1][p]paletteuse=dither=sierra2_4a"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-ss", f"{start_s:.2f}",
                "-t", f"{dur_s:.2f}",
                "-i", str(TRAILER_MP4),
                "-vf", vf,
                "-loop", "0",
                str(out_path),
            ],
            check=True,
        )
        if out_path.stat().st_size <= max_bytes:
            return fps, w, h, colors
    return presets[-1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Encode HD animated WebP & GIF loops from 16:9 trailer.")
    parser.add_argument("--max-kb", type=int, default=3200, help="Max KB per animated WebP (default: 3200)")
    parser.add_argument("--max-gif-kb", type=int, default=4200, help="Max KB per GIF (default: 4200)")
    args = parser.parse_args()

    if not TRAILER_MP4.exists():
        raise FileNotFoundError(f"Missing trailer MP4: {TRAILER_MP4}")

    OUT_GIFS.mkdir(parents=True, exist_ok=True)
    max_webp_b = args.max_kb * 1024
    max_gif_b = args.max_gif_kb * 1024

    for name, start_s, dur_s in CLIPS:
        wp = OUT_GIFS / f"{name}.webp"
        gp = OUT_GIFS / f"{name}.gif"
        wfps, ww, wh, wq = encode_webp_hd(start_s, dur_s, wp, max_webp_b)
        gfps, gw, gh, gc = encode_gif_hd(start_s, dur_s, gp, max_gif_b)
        print(
            f"{name:28s}  webp={wp.stat().st_size/1024:6.1f} KB ({ww}x{wh}@{wfps} q={wq})  "
            f"gif={gp.stat().st_size/1024:6.1f} KB ({gw}x{gh}@{gfps} c={gc})"
        )


if __name__ == "__main__":
    main()
