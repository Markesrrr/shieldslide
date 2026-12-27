#!/usr/bin/env python3
"""ShieldSlide v4 Video & Loop Compositor.
Uses ONLY official Minecraft bitmap fonts (0 missing glyphs):
  - trailer: 1920x1080 @ 30 FPS (15.00s) -> media/videos/shieldslide_trailer_16x9.mp4
  - shorts:  1080x1920 @ 30 FPS (15.00s) -> media/videos/shieldslide_shorts_15s.mp4
             STRICT mobile safe zone: top >= 220, bottom <= 1500, right <= 900
  - loops:   4x 640x360 @ 16 FPS animated .webp (<600 KB) + .gif (<2.5 MB) in media/gifs/"""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import compose_media as cm

ROOT = SCRIPT_DIR.parent
ICON_PATH = cm.ICON_PATH
FONT_DIR = cm.FONT_DIR
MASTER_WAV = ROOT / "media" / ".tmp_master_audio.wav"
FRAMES_TRAILER_DIR = ROOT / "media" / ".tmp_frames_trailer"
FRAMES_SHORTS_DIR = ROOT / "media" / ".tmp_frames_shorts"
COMP_TRAILER_DIR = ROOT / "media" / ".tmp_comp_trailer"
COMP_SHORTS_DIR = ROOT / "media" / ".tmp_comp_shorts"
OUT_VIDEOS = ROOT / "media" / "videos"
OUT_GIFS = ROOT / "media" / "gifs"


def ease_out_cubic(t: float) -> float:
    t = cm.clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def draw_flash(canvas: Image.Image, local_f: int) -> None:
    if local_f == 0:
        canvas.alpha_composite(Image.new("RGBA", canvas.size, (220, 248, 255, 165)))
    elif local_f == 1:
        canvas.alpha_composite(Image.new("RGBA", canvas.size, (220, 248, 255, 85)))


def build_cta_frame(
    font: cm.MinecraftFont,
    w: int,
    h: int,
    local_f: int,
    total_f: int,
    is_shorts: bool,
) -> Image.Image:
    t = local_f / max(1, total_f - 1)
    pulse = 0.5 + 0.5 * math.sin(local_f * 0.25)
    img = cm.draw_tiled_deepslate_bg(w, h, brightness=0.20)
    draw = ImageDraw.Draw(img)

    for i in range(44):
        sx = (i * 197 + local_f * (2 + (i % 3))) % w
        sy = (i * 131 + local_f * (3 + (i % 4))) % h
        sz = 4 if i % 3 == 0 else 2
        draw.rectangle((sx, sy, sx + sz, sy + sz), fill=(168, 232, 255, 110 + (i % 5) * 20))

    if is_shorts:
        # STRICT mobile safe zone: x <= 860, y in [220, 1500]
        cx = 480
        draw.rectangle((100, 250, 860, 256), fill=(86, 224, 255, 255))
        draw.rectangle((100, 1444, 860, 1450), fill=(86, 224, 255, 255))

        if ICON_PATH.exists():
            icon = Image.open(ICON_PATH).convert("RGBA").resize((192, 192), Image.Resampling.NEAREST)
            cm.draw_mc_slot(draw, cx - 102, 330, 204, bg=(12, 18, 28, 245))
            img.alpha_composite(icon, (cx - 96, 336))

        font.draw_3d_title(img, cx, 578, "SHIELDSLIDE", 7, (224, 252, 255), (68, 208, 248), (18, 66, 98), depth_layers=3)
        font.draw_text(img, 0, 682, "ANY SHIELD. ZERO NEW ITEMS.", 3, (172, 234, 255), shadow=True, center_x=cx)
        font.draw_text(img, 0, 728, "26.4 DEEP FREEZE READY", 3, (255, 218, 96), shadow=True, center_x=cx)

        cm.draw_mc_panel(draw, 140, 816, 820, 886, bg_rgba=(16, 24, 36, 235), hi_rgba=(86, 198, 238, 255), border=3)
        font.draw_text(img, 0, 838, "1.21.1 · 26.1.2 · 26.4.1", 3, (238, 248, 255), shadow=True, center_x=cx)
        cm.draw_mc_panel(draw, 180, 916, 780, 982, bg_rgba=(16, 24, 36, 235), hi_rgba=(255, 206, 84, 255), border=3)
        font.draw_text(img, 0, 936, "FABRIC & NEOFORGE", 3, (255, 224, 128), shadow=True, center_x=cx)

        glow = int(190 + 65 * pulse)
        cm.draw_mc_panel(draw, 120, 1068, 840, 1188, bg_rgba=(14, 52, 76, 245), hi_rgba=(98, glow, 255, 255), lo_rgba=(12, 34, 52, 255), border=4, corner_accent=(255, 226, 102, 255))
        font.draw_text(img, 0, 1094, "DOWNLOAD FREE ON", 3, (238, 252, 255), shadow=True, center_x=cx)
        font.draw_text(img, 0, 1134, "MODRINTH & CURSEFORGE", 3, (112, 242, 255), shadow=True, center_x=cx)

        font.draw_text(img, 0, 1260, "ZERO MIXINS · VULKAN SAFE", 2, (164, 194, 220), shadow=True, center_x=cx)
    else:
        cx = w // 2
        draw.rectangle((0, 0, w, 8), fill=(86, 224, 255, 255))
        draw.rectangle((0, h - 8, w, h), fill=(86, 224, 255, 255))

        if ICON_PATH.exists():
            icon = Image.open(ICON_PATH).convert("RGBA").resize((184, 184), Image.Resampling.NEAREST)
            cm.draw_mc_slot(draw, cx - 98, 120, 196, bg=(12, 18, 28, 245))
            img.alpha_composite(icon, (cx - 92, 126))

        font.draw_3d_title(img, cx, 356, "SHIELDSLIDE", 11, (226, 252, 255), (68, 208, 248), (18, 66, 98), depth_layers=4)
        font.draw_text(img, 0, 502, "ANY SHIELD  ·  ZERO NEW ITEMS  ·  26.4 DEEP FREEZE", 4, (176, 236, 255), shadow=True, center_x=cx)

        cm.draw_mc_panel(draw, cx - 510, 588, cx - 24, 658, bg_rgba=(16, 26, 40, 238), hi_rgba=(86, 198, 238, 255), border=3)
        font.draw_text(img, 0, 610, "1.21.1 · 26.1.2 · 26.4.1", 3, (238, 248, 255), shadow=True, center_x=cx - 267)
        cm.draw_mc_panel(draw, cx + 24, 588, cx + 510, 658, bg_rgba=(16, 26, 40, 238), hi_rgba=(255, 206, 84, 255), border=3)
        font.draw_text(img, 0, 610, "FABRIC & NEOFORGE", 3, (255, 224, 128), shadow=True, center_x=cx + 267)

        glow = int(190 + 65 * pulse)
        cm.draw_mc_panel(draw, cx - 490, 728, cx + 490, 828, bg_rgba=(14, 52, 76, 245), hi_rgba=(98, glow, 255, 255), lo_rgba=(12, 34, 52, 255), border=4, corner_accent=(255, 226, 102, 255))
        font.draw_text(img, 0, 762, "DOWNLOAD FREE ON MODRINTH & CURSEFORGE", 4, (242, 252, 255), shadow=True, center_x=cx)

        font.draw_text(img, 0, 892, "ZERO MIXINS  ·  VULKAN & SODIUM SAFE  ·  MIT LICENSED", 3, (166, 192, 218), shadow=True, center_x=cx)

    if t > 0.90:
        fade = int(255 * ((t - 0.90) / 0.10))
        img.alpha_composite(Image.new("RGBA", (w, h), (6, 10, 16, min(200, fade))))
    return img


def compose_trailer(font: cm.MinecraftFont) -> None:
    COMP_TRAILER_DIR.mkdir(parents=True, exist_ok=True)
    OUT_VIDEOS.mkdir(parents=True, exist_ok=True)

    acts = [
        (0, 95, "Brittle Ice", "SPIN", (197, 244, 255), (99, 216, 255), "26.4 BRITTLE ICE ESCAPE", "Shield carves brittle ice"),
        (96, 185, "Snow", "WAX 52s", (255, 213, 79), (230, 246, 255), "WAXED POWDER SNOW GLIDE", "Shield slides through snow"),
        (186, 269, "Stone", "SPIN", (197, 244, 255), (255, 169, 77), "360 SPIN & MOB BOWLING", "Shield scrapes stone with sparks"),
        (270, 344, "Hydroplane", "WAX 38s", (255, 213, 79), (77, 166, 255), "GLACIAL LAKE HYDROPLANE", "Shield skims across water"),
    ]

    for f in range(450):
        out_path = COMP_TRAILER_DIR / f"f_{f:04d}.png"
        if f >= 345:
            img = build_cta_frame(font, 1920, 1080, f - 345, 105, is_shorts=False)
            draw_flash(img, f - 345)
            img.save(out_path)
            continue

        img = Image.open(FRAMES_TRAILER_DIR / f"f_{f:04d}.png").convert("RGBA")
        act = next(a for a in acts if a[0] <= f <= a[1])
        a0, a1, label, rtag, rrgb, argb, headline, sub = act
        lf = f - a0
        spd = 0.25 + 0.70 * ease_out_cubic(lf / 22.0) if a0 == 0 else (0.72 + 0.20 * math.sin(f * 0.14))
        tilt = math.sin(f * 0.12) * 0.55

        if a0 == 96:
            cm.draw_crosshair(ImageDraw.Draw(img), 960, 540)

        if not (a0 == 0 and lf < 20):
            cm.draw_surf_hud(img, font, label, rtag, rrgb, argb, spd, tilt)
            cm.draw_mc_subtitle(img, font, sub)

        if 4 <= lf <= (a1 - a0 - 6):
            fade_a = 1.0
            if lf < 14:
                fade_a = (lf - 4) / 10.0
            elif lf > a1 - a0 - 16:
                fade_a = (a1 - a0 - 6 - lf) / 10.0
            if fade_a > 0.05:
                hw, hh = font.measure(headline, 4)
                hx0, hx1 = 960 - hw // 2 - 20, 960 + hw // 2 + 20
                hy0, hy1 = 34, 34 + hh + 20
                pill = Image.new("RGBA", img.size, (0, 0, 0, 0))
                pd = ImageDraw.Draw(pill)
                pd.rectangle((hx0, hy0, hx1, hy1), fill=(8, 12, 20, int(175 * fade_a)), outline=(*argb, int(160 * fade_a)), width=2)
                img.alpha_composite(pill)
                font.draw_text(img, 0, 44, headline, 4, argb, alpha=fade_a, shadow=True, center_x=960)

        if a0 > 0:
            draw_flash(img, lf)
        img.save(out_path)

    out_mp4 = OUT_VIDEOS / "shieldslide_trailer_16x9.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", "30",
            "-i", str(COMP_TRAILER_DIR / "f_%04d.png"),
            "-i", str(MASTER_WAV),
            "-t", "15.00",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    print(f"Encoded {out_mp4} ({out_mp4.stat().st_size / 1024:.0f} KB)")


def compose_shorts(font: cm.MinecraftFont) -> None:
    COMP_SHORTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_VIDEOS.mkdir(parents=True, exist_ok=True)

    cx = 480
    acts = [
        (0, 95, "26.4 ICE CAVES", "WERE MADE FOR THIS", (99, 216, 255), "Brittle Ice", "SPIN", (197, 244, 255)),
        (96, 185, "GLIDE POWDER SNOW", "WAX WITH HONEYCOMB", (255, 222, 106), "Snow", "WAX 52s", (255, 213, 79)),
        (186, 269, "360 SPIN-BOOST", "BOWL MOBS ON STAIRS", (255, 169, 77), "Stone", "SPIN", (197, 244, 255)),
        (270, 344, "SKIM ACROSS WATER", "ZERO NEW ITEMS", (77, 166, 255), "Hydroplane", "WAX 38s", (255, 213, 79)),
    ]

    for f in range(450):
        out_path = COMP_SHORTS_DIR / f"f_{f:04d}.png"
        if f >= 345:
            img = build_cta_frame(font, 1080, 1920, f - 345, 105, is_shorts=True)
            draw_flash(img, f - 345)
            img.save(out_path)
            continue

        img = Image.open(FRAMES_SHORTS_DIR / f"f_{f:04d}.png").convert("RGBA")
        act = next(a for a in acts if a[0] <= f <= a[1])
        a0, a1, t_top, t_sub, argb, label, rtag, rrgb = act
        lf = f - a0

        if a0 == 96:
            cm.draw_crosshair(ImageDraw.Draw(img), 540, 960, size=14, thickness=4)

        font.draw_3d_title(img, cx, 248, t_top, 5, (242, 252, 255), argb, (18, 42, 68), depth_layers=3)
        font.draw_text(img, 0, 324, t_sub, 3, (238, 248, 255), shadow=True, center_x=cx)

        if not (a0 == 0 and lf < 20):
            draw = ImageDraw.Draw(img)
            x0, x1, y0, y1 = 190, 770, 1368, 1448
            cm.draw_mc_panel(draw, x0, y0, x1, y1, bg_rgba=(12, 17, 26, 218), hi_rgba=(*argb, 210), border=3)
            font.draw_text(img, x0 + 18, y0 + 14, label, 3, argb, shadow=True)
            rw, _ = font.measure(rtag, 3)
            font.draw_text(img, x1 - 18 - rw, y0 + 14, rtag, 3, rrgb, shadow=True)
            spd = 0.25 + 0.70 * ease_out_cubic(lf / 22.0) if a0 == 0 else (0.72 + 0.20 * math.sin(f * 0.14))
            draw.rectangle((x0 + 18, y0 + 48, x1 - 18, y0 + 64), fill=(24, 32, 44, 255), outline=(8, 12, 18, 255), width=2)
            bw = x1 - x0 - 36
            fw = max(6, int(bw * cm.clamp01(spd)))
            draw.rectangle((x0 + 20, y0 + 50, x0 + 18 + fw, y0 + 62), fill=(*argb, 255))

        if a0 > 0:
            draw_flash(img, lf)
        img.save(out_path)

    out_mp4 = OUT_VIDEOS / "shieldslide_shorts_15s.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", "30",
            "-i", str(COMP_SHORTS_DIR / "f_%04d.png"),
            "-i", str(MASTER_WAV),
            "-t", "15.00",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    print(f"Encoded {out_mp4} ({out_mp4.stat().st_size / 1024:.0f} KB)")


def build_loops() -> None:
    OUT_GIFS.mkdir(parents=True, exist_ok=True)
    clips = [
        ("shieldslide_brittle_ice", 24, 68),
        ("shieldslide_powder_snow", 104, 72),
        ("shieldslide_sparks_bowling", 196, 66),
        ("shieldslide_hydroplane", 276, 64),
    ]
    for name, start_f, count_f in clips:
        webp_path = OUT_GIFS / f"{name}.webp"
        q = 66
        while q >= 28:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-framerate", "30", "-start_number", str(start_f),
                    "-i", str(COMP_TRAILER_DIR / "f_%04d.png"),
                    "-frames:v", str(count_f),
                    "-vf", "fps=16,scale=640:360:flags=lanczos",
                    "-c:v", "libwebp", "-lossless", "0", "-compression_level", "5",
                    "-q:v", str(q), "-loop", "0", "-an",
                    str(webp_path),
                ],
                check=True,
            )
            if webp_path.stat().st_size < 590_000:
                break
            q -= 10

        gif_path = OUT_GIFS / f"{name}.gif"
        colors = 128
        while colors >= 48:
            vf = (
                f"fps=16,scale=640:360:flags=lanczos,split[s0][s1];"
                f"[s0]palettegen=max_colors={colors}:stats_mode=diff[p];"
                f"[s1][p]paletteuse=dither=bayer:bayer_scale=3"
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-framerate", "30", "-start_number", str(start_f),
                    "-i", str(COMP_TRAILER_DIR / "f_%04d.png"),
                    "-frames:v", str(count_f),
                    "-vf", vf, "-loop", "0",
                    str(gif_path),
                ],
                check=True,
            )
            if gif_path.stat().st_size < 2_450_000:
                break
            colors -= 32

        print(
            f"Loop {name:28s}: webp={webp_path.stat().st_size / 1024:5.0f} KB (q={q})  "
            f"gif={gif_path.stat().st_size / 1024:6.0f} KB (colors={colors})"
        )


def main() -> None:
    font = cm.MinecraftFont(FONT_DIR)
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("trailer", "all"):
        compose_trailer(font)
    if mode in ("shorts", "all"):
        compose_shorts(font)
    if mode in ("loops", "all"):
        build_loops()
    if font.missing:
        raise RuntimeError(f"Missing MC bitmap glyphs: {sorted(font.missing)}")
    print("Video/Loop compositor glyph check: 0 missing glyphs!")


if __name__ == "__main__":
    main()
