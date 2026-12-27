#!/usr/bin/env python3
"""Re-encode all 4 scene loops strictly under <600 KB (.webp) and <2.5 MB (.gif) with crisp motion."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMP_TRAILER_DIR = ROOT / "media" / ".tmp_comp_trailer"
OUT_GIFS = ROOT / "media" / "gifs"


def encode_webp(start_f: int, count_f: int, out_path: Path) -> tuple[int, int, int, int]:
    for fps, w, h in ((14, 640, 360), (12, 640, 360), (12, 560, 315), (10, 560, 315), (10, 480, 270)):
        for q in (50, 38, 28, 20, 14):
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-framerate", "30", "-start_number", str(start_f),
                    "-i", str(COMP_TRAILER_DIR / "f_%04d.png"),
                    "-frames:v", str(count_f),
                    "-vf", f"fps={fps},scale={w}:{h}:flags=lanczos",
                    "-c:v", "libwebp", "-lossless", "0", "-compression_level", "6",
                    "-q:v", str(q), "-loop", "0", "-an",
                    str(out_path),
                ],
                check=True,
            )
            if out_path.stat().st_size < 585_000:
                return fps, w, h, q
    return 10, 480, 270, 14


def encode_gif(start_f: int, count_f: int, out_path: Path) -> tuple[int, int, int, int]:
    for fps, w, h in ((14, 640, 360), (12, 640, 360), (12, 560, 315), (10, 560, 315), (10, 480, 270)):
        for colors in (96, 64, 48, 36):
            vf = (
                f"fps={fps},scale={w}:{h}:flags=lanczos,split[s0][s1];"
                f"[s0]palettegen=max_colors={colors}:stats_mode=diff[p];"
                f"[s1][p]paletteuse=dither=none"
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-framerate", "30", "-start_number", str(start_f),
                    "-i", str(COMP_TRAILER_DIR / "f_%04d.png"),
                    "-frames:v", str(count_f),
                    "-vf", vf, "-loop", "0",
                    str(out_path),
                ],
                check=True,
            )
            if out_path.stat().st_size < 2_450_000:
                return fps, w, h, colors
    return 10, 480, 270, 36


def main() -> None:
    OUT_GIFS.mkdir(parents=True, exist_ok=True)
    clips = [
        ("shieldslide_brittle_ice", 26, 63),      # 2.10s
        ("shieldslide_powder_snow", 106, 66),     # 2.20s
        ("shieldslide_sparks_bowling", 198, 63),  # 2.10s
        ("shieldslide_hydroplane", 276, 63),      # 2.10s
    ]
    for name, start_f, count_f in clips:
        wp = OUT_GIFS / f"{name}.webp"
        gp = OUT_GIFS / f"{name}.gif"
        wfps, ww, wh, wq = encode_webp(start_f, count_f, wp)
        gfps, gw, gh, gc = encode_gif(start_f, count_f, gp)
        print(
            f"{name:28s}  webp={wp.stat().st_size/1024:5.0f} KB ({ww}x{wh}@{wfps} q={wq})  "
            f"gif={gp.stat().st_size/1024:6.0f} KB ({gw}x{gh}@{gfps} c={gc})"
        )


if __name__ == "__main__":
    main()
