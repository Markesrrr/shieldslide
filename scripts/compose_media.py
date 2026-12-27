#!/usr/bin/env python3
"""ShieldSlide v4 Screenshot & Infographic Compositor.
Uses ONLY the official Minecraft bitmap font engine (default.json, ascii.png prioritized,
1px shadow, shared baseline, asserting zero missing glyphs)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ICON_PATH = ROOT / "src" / "main" / "resources" / "assets" / "shieldslide" / "icon.png"
TEX_DIR = ROOT / "media" / ".tmp_textures"
FONT_DIR = TEX_DIR / "font"
RAW_SHOTS_DIR = ROOT / "media" / ".tmp_raw_shots"
OUT_SHOTS = ROOT / "media" / "screenshots"


def clamp01(t: float) -> float:
    return 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)


class MinecraftFont:
    def __init__(self, font_dir: Path) -> None:
        cfg = json.loads((font_dir / "default.json").read_text(encoding="utf-8"))
        providers = sorted(
            cfg["providers"],
            key=lambda p: 0 if "ascii.png" in p["file"] else (1 if "accented.png" in p["file"] else 2),
        )
        self.glyphs: dict[str, tuple[Image.Image, int, int, int]] = {}
        self.missing: set[str] = set()
        for prov in providers:
            if prov.get("type") != "bitmap":
                continue
            sheet_path = font_dir / prov["file"].split("/")[-1]
            if not sheet_path.exists():
                continue
            sheet = Image.open(sheet_path).convert("RGBA")
            rows = prov["chars"]
            cw = sheet.width // len(rows[0])
            ch = sheet.height // len(rows)
            height = int(prov.get("height", 8))
            ascent = int(prov.get("ascent", 7))
            for r_idx, row in enumerate(rows):
                for c_idx, char in enumerate(row):
                    if char == "\x00" or char in self.glyphs:
                        continue
                    cell = sheet.crop((c_idx * cw, r_idx * ch, (c_idx + 1) * cw, (r_idx + 1) * ch))
                    bbox = cell.getchannel("A").getbbox()
                    if bbox is None:
                        continue
                    ratio = height / float(ch)
                    advance = max(2, int(round(bbox[2] * ratio)) + 1)
                    if height != ch:
                        cell = cell.resize((max(1, int(round(cw * ratio))), height), Image.Resampling.NEAREST)
                    self.glyphs[char] = (cell.getchannel("A"), advance, ascent, height)
        self.fallbacks = {
            "—": "--",
            "–": "-",
            "•": "·",
            "²": "2",
            "≤": "<=",
            "≥": ">=",
            "°": " deg",
            "’": "'",
            "“": '"',
            "”": '"',
        }

    def _expand(self, text: str) -> str:
        out = []
        for ch in text:
            if ch == " " or ch in self.glyphs:
                out.append(ch)
            elif ch in self.fallbacks:
                fb = self.fallbacks[ch]
                out.append(fb if all(c == " " or c in self.glyphs for c in fb) else "-")
            else:
                self.missing.add(ch)
                out.append("?")
        return "".join(out)

    def measure(self, text: str, scale: int) -> tuple[int, int]:
        s = self._expand(text)
        w = sum((4 * scale if ch == " " else self.glyphs[ch][1] * scale) for ch in s)
        return max(0, w - scale), 8 * scale

    def render_mask(self, text: str, scale: int = 1) -> Image.Image:
        s = self._expand(text)
        tw, _ = self.measure(s, 1)
        if tw <= 0:
            return Image.new("L", (1, 10 * scale), 0)
        m1 = Image.new("L", (tw + 1, 12), 0)
        cx = 0
        for ch in s:
            if ch == " ":
                cx += 4
                continue
            gmask, adv, asc, _ = self.glyphs[ch]
            m1.paste(gmask, (cx, 10 - asc), gmask)
            cx += adv
        bb = m1.getbbox()
        if bb is None:
            return Image.new("L", (1, 10 * scale), 0)
        c = m1.crop(bb)
        return c.resize((c.width * scale, c.height * scale), Image.Resampling.NEAREST) if scale > 1 else c

    def draw_text(
        self,
        canvas: Image.Image,
        x: int,
        y: int,
        text: str,
        scale: int,
        color: tuple[int, int, int],
        alpha: float = 1.0,
        shadow: bool = True,
        center_x: int | None = None,
    ) -> int:
        if alpha <= 0.02:
            return 0
        s = self._expand(text)
        tw, _ = self.measure(s, scale)
        start_x = (center_x - tw // 2) if center_x is not None else x
        baseline = y + 7 * scale
        fg_a = int(255 * clamp01(alpha))
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        cx = start_x
        for ch in s:
            if ch == " ":
                cx += 4 * scale
                continue
            gmask, adv, asc, gh = self.glyphs[ch]
            sm = gmask.resize((gmask.width * scale, gh * scale), Image.Resampling.NEAREST)
            gy = baseline - asc * scale
            if shadow:
                layer.paste((color[0] // 4, color[1] // 4, color[2] // 4, fg_a), (cx + scale, gy + scale), sm)
            layer.paste((*color, fg_a), (cx, gy), sm)
            cx += adv * scale
        canvas.alpha_composite(layer)
        return tw

    def draw_3d_title(
        self,
        canvas: Image.Image,
        cx: int,
        y: int,
        text: str,
        scale: int,
        top_rgb,
        bot_rgb,
        depth_rgb,
        depth_layers: int = 3,
    ) -> tuple[int, int]:
        m1 = self.render_mask(text, scale=1)
        mw, mh = m1.size
        pad = 2
        cw, ch = mw + pad * 2, mh + pad * 2 + depth_layers
        tile = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        out_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        for dy in range(depth_layers + 1):
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                out_img.paste((7, 11, 17, 255), (pad + ox, pad + dy + oy), m1)
        tile.alpha_composite(out_img)
        for dy in range(depth_layers, 0, -1):
            sh = 0.72 + 0.28 * (1.0 - dy / max(1, depth_layers))
            tile.paste(
                (int(depth_rgb[0] * sh), int(depth_rgb[1] * sh), int(depth_rgb[2] * sh), 255),
                (pad, pad + dy),
                m1,
            )
        grad = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        for ry in range(mh):
            t = ry / max(1, mh - 1)
            r = min(255, int(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * t) + (35 if ry == 0 else 0))
            g = min(255, int(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * t) + (35 if ry == 0 else 0))
            b = min(255, int(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * t) + (35 if ry == 0 else 0))
            gd.line((0, ry, mw - 1, ry), fill=(r, g, b, 255))
        tile.paste(grad, (pad, pad), m1)
        ow, oh = cw * scale, ch * scale
        ts = tile.resize((ow, oh), Image.Resampling.NEAREST)
        canvas.alpha_composite(ts, (cx - ow // 2, y))
        return ow, oh


def load_sprite(name: str, size: int, tint: tuple[float, float, float] | None = None) -> Image.Image:
    img = Image.open(TEX_DIR / f"{name}.png").convert("RGBA")
    if tint is not None:
        r, g, b, a = img.split()
        img = Image.merge("RGBA", (
            r.point(lambda v: int(min(255, v * tint[0]))),
            g.point(lambda v: int(min(255, v * tint[1]))),
            b.point(lambda v: int(min(255, v * tint[2]))),
            a,
        ))
    return img.resize((size, size), Image.Resampling.NEAREST)


def draw_air_flip_icon(canvas: Image.Image, x: int, y: int, size: int) -> None:
    """Crisp pixel-art 'airborne flip shield down' glyph for Step 2."""
    d = ImageDraw.Draw(canvas)
    # Dark blue tile background
    d.rectangle((x, y, x + size - 1, y + size - 1), fill=(18, 36, 56, 255))
    # Downward cyan chevron arrow
    cx = x + size // 2
    d.rectangle((cx - 4, y + 6, cx + 4, y + 26), fill=(104, 232, 255, 255))
    d.polygon([(cx - 14, y + 22), (cx + 14, y + 22), (cx, y + 36)], fill=(104, 232, 255, 255))
    # Horizontal shield board beneath
    d.rectangle((x + 6, y + 40, x + size - 7, y + 48), fill=(196, 146, 86, 255), outline=(10, 14, 20, 255), width=2)
    d.rectangle((x + 8, y + 40, x + 12, y + 48), fill=(192, 210, 228, 255))
    d.rectangle((x + size - 13, y + 40, x + size - 9, y + 48), fill=(192, 210, 228, 255))


def draw_mc_panel(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    bg_rgba=(14, 18, 26, 228),
    outer_rgba=(5, 7, 11, 255),
    hi_rgba=(68, 92, 122, 255),
    lo_rgba=(16, 22, 32, 255),
    border: int = 2,
    corner_accent=None,
) -> None:
    draw.rectangle((x0, y0, x1, y1), fill=bg_rgba)
    draw.rectangle((x0, y0, x1, y0 + border - 1), fill=outer_rgba)
    draw.rectangle((x0, y1 - border + 1, x1, y1), fill=outer_rgba)
    draw.rectangle((x0, y0, x0 + border - 1, y1), fill=outer_rgba)
    draw.rectangle((x1 - border + 1, y0, x1, y1), fill=outer_rgba)
    ix0, iy0, ix1, iy1 = x0 + border, y0 + border, x1 - border, y1 - border
    draw.rectangle((ix0, iy0, ix1, iy0 + border - 1), fill=hi_rgba)
    draw.rectangle((ix0, iy0, ix0 + border - 1, iy1), fill=hi_rgba)
    draw.rectangle((ix0, iy1 - border + 1, ix1, iy1), fill=lo_rgba)
    draw.rectangle((ix1 - border + 1, iy0, ix1, iy1), fill=lo_rgba)
    if corner_accent is not None:
        cs = border * 2
        for cx, cy in ((x0, y0), (x1 - cs + 1, y0), (x0, y1 - cs + 1), (x1 - cs + 1, y1 - cs + 1)):
            draw.rectangle((cx, cy, cx + cs - 1, cy + cs - 1), fill=corner_accent)


def draw_mc_slot(draw: ImageDraw.ImageDraw, x: int, y: int, size: int, bg=(22, 26, 34, 255)) -> None:
    draw.rectangle((x, y, x + size, y + size), fill=bg)
    draw.rectangle((x, y, x + size, y + 2), fill=(10, 12, 16, 255))
    draw.rectangle((x, y, x + 2, y + size), fill=(10, 12, 16, 255))
    draw.rectangle((x, y + size - 2, x + size, y + size), fill=(72, 84, 102, 255))
    draw.rectangle((x + size - 2, y, x + size, y + size), fill=(72, 84, 102, 255))


def draw_crosshair(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int = 12, thickness: int = 3) -> None:
    draw.rectangle((cx - size - 1, cy - thickness // 2 - 1, cx + size + 1, cy + thickness // 2 + 1), fill=(0, 0, 0, 130))
    draw.rectangle((cx - thickness // 2 - 1, cy - size - 1, cx + thickness // 2 + 1, cy + size + 1), fill=(0, 0, 0, 130))
    draw.rectangle((cx - size, cy - thickness // 2, cx + size, cy + thickness // 2), fill=(255, 255, 255, 235))
    draw.rectangle((cx - thickness // 2, cy - size, cx + thickness // 2, cy + size), fill=(255, 255, 255, 235))


def draw_tiled_deepslate_bg(w: int, h: int, brightness: float = 0.22) -> Image.Image:
    tile = Image.open(TEX_DIR / "deepslate.png").convert("RGBA").resize((64, 64), Image.Resampling.NEAREST)
    r, g, b, a = tile.split()
    tile = Image.merge("RGBA", (
        r.point(lambda v: int(v * brightness)),
        g.point(lambda v: int(v * brightness * 1.05)),
        b.point(lambda v: int(v * brightness * 1.18)),
        a,
    ))
    bg = Image.new("RGBA", (w, h), (10, 12, 18, 255))
    for y in range(0, h, 64):
        for x in range(0, w, 64):
            bg.paste(tile, (x, y))
    return bg


def draw_surf_hud(
    canvas: Image.Image,
    font: MinecraftFont,
    surface_label: str,
    right_tag: str,
    right_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    speed_norm: float,
    tilt_ratio: float,
) -> None:
    """Clean pixel-beveled ShieldSlide in-game HUD positioned cleanly at bottom-center."""
    draw = ImageDraw.Draw(canvas)
    bar_w = 340
    cx = canvas.width // 2
    x0 = cx - bar_w // 2 - 14
    x1 = cx + bar_w // 2 + 14
    y0 = canvas.height - 134
    y1 = canvas.height - 56
    draw_mc_panel(
        draw, x0, y0, x1, y1,
        bg_rgba=(12, 17, 26, 212),
        outer_rgba=(5, 7, 11, 255),
        hi_rgba=(*accent_rgb, 195),
        lo_rgba=(14, 20, 28, 255),
        border=3,
    )
    font.draw_text(canvas, x0 + 16, y0 + 14, surface_label, 3, accent_rgb, shadow=True)
    rw, _ = font.measure(right_tag, 3)
    font.draw_text(canvas, x1 - 16 - rw, y0 + 14, right_tag, 3, right_rgb, shadow=True)

    # Track + filled bar
    tx0, tx1 = cx - bar_w // 2, cx + bar_w // 2
    ty0, ty1 = y0 + 48, y0 + 64
    draw.rectangle((tx0, ty0, tx1, ty1), fill=(24, 32, 44, 255), outline=(8, 12, 18, 255), width=2)
    fill_w = max(4, int(round(bar_w * clamp01(speed_norm))))
    draw.rectangle((tx0 + 2, ty0 + 2, tx0 + fill_w - 2, ty1 - 2), fill=(*accent_rgb, 255))
    draw.rectangle((tx0 + 2, ty0 + 2, tx0 + fill_w - 2, ty0 + 5), fill=(
        min(255, accent_rgb[0] + 45), min(255, accent_rgb[1] + 45), min(255, accent_rgb[2] + 45), 255
    ))

    # Carve tilt indicator tick
    tick_x = cx + int(round(tilt_ratio * 90))
    draw.rectangle((tick_x - 3, ty0 - 4, tick_x + 3, ty1 + 4), fill=(255, 255, 255, 255), outline=(10, 12, 18, 255), width=1)


def draw_mc_subtitle(canvas: Image.Image, font: MinecraftFont, text: str) -> None:
    """Authentic bottom-right vanilla Minecraft subtitle box."""
    draw = ImageDraw.Draw(canvas)
    tw, th = font.measure(text, 3)
    pad_x, pad_y = 18, 12
    x1 = canvas.width - 36
    x0 = x1 - tw - pad_x * 2
    y1 = canvas.height - 36
    y0 = y1 - th - pad_y * 2
    draw.rectangle((x0, y0, x1, y1), fill=(0, 0, 0, 198))
    font.draw_text(canvas, x0 + pad_x, y0 + pad_y, text, 3, (255, 255, 255), shadow=True)


def compose_screenshots(font: MinecraftFont) -> None:
    specs = [
        ("01_deep_freeze_brittle_ice.png", "Brittle Ice", "SPIN", (197, 244, 255), (99, 216, 255), 0.94, -0.55, False, "Shield carves brittle ice"),
        ("02_frozen_peak_powder_snow.png", "Snow", "WAX 52s", (255, 213, 79), (230, 246, 255), 0.78, -0.70, True, "Shield slides through snow"),
        ("03_stone_mineshaft_sparks_bowling.png", "Stone", "1.4s", (162, 178, 198), (255, 169, 77), 0.68, 0.45, False, "Shield scrapes stone with sparks"),
        ("04_glacial_lake_hydroplane.png", "Hydroplane", "WAX 38s", (255, 213, 79), (77, 166, 255), 0.86, 0.30, False, "Shield skims across water"),
    ]
    OUT_SHOTS.mkdir(parents=True, exist_ok=True)
    for fname, label, rtag, rrgb, argb, spd, tilt, fp_cross, sub in specs:
        src = RAW_SHOTS_DIR / fname
        if not src.exists():
            raise FileNotFoundError(f"Missing raw render: {src}")
        img = Image.open(src).convert("RGBA")
        if fp_cross:
            draw_crosshair(ImageDraw.Draw(img), img.width // 2, img.height // 2)
        draw_surf_hud(img, font, label, rtag, rrgb, argb, spd, tilt)
        draw_mc_subtitle(img, font, sub)
        img.save(OUT_SHOTS / fname)
        print(f"Composited {fname}")


def build_infographic_guide(font: MinecraftFont, out_path: Path) -> None:
    w, h = 1920, 1080
    img = draw_tiled_deepslate_bg(w, h, brightness=0.22)
    draw = ImageDraw.Draw(img)

    # Top glacier cyan trim bar
    draw.rectangle((0, 0, w, 6), fill=(86, 224, 255, 255))
    draw.rectangle((0, 6, w, 10), fill=(22, 68, 98, 255))

    # Option A pixel-art icon in MC slot
    if ICON_PATH.exists():
        icon = Image.open(ICON_PATH).convert("RGBA").resize((104, 104), Image.Resampling.NEAREST)
        draw_mc_slot(draw, 54, 28, 112, bg=(14, 20, 30, 245))
        img.alpha_composite(icon, (58, 32))

    title_mask_w = font.render_mask("SHIELDSLIDE", scale=1).width + 4
    font.draw_3d_title(
        img, 198 + (title_mask_w * 7) // 2, 26, "SHIELDSLIDE", 7,
        (222, 252, 255), (72, 210, 248), (18, 66, 98), depth_layers=3,
    )
    font.draw_text(img, 198, 116, "Physics Shield Surfing for Any Vanilla or Modded Shield", 3, (132, 232, 255), shadow=True)

    ver_txt = "1.21.1 · 26.1.2 · 26.4.1"
    vtw, vth = font.measure(ver_txt, 3)
    vx1 = w - 54
    draw_mc_panel(draw, vx1 - vtw - 36, 52, vx1, 52 + vth + 24,
                  bg_rgba=(14, 22, 34, 240), hi_rgba=(82, 174, 212, 255),
                  border=2, corner_accent=(104, 236, 255, 255))
    font.draw_text(img, vx1 - vtw - 18, 64, ver_txt, 3, (238, 248, 255), shadow=True)

    py0, py1 = 172, 962
    panels = [
        (52, 622, "HOW TO SURF"),
        (648, 1326, "SURFACE FEEL"),
        (1352, 1868, "SKILL MOVES & COMPAT"),
    ]
    for px0, px1, heading in panels:
        draw_mc_panel(draw, px0, py0, px1, py1,
                      bg_rgba=(16, 20, 28, 236), hi_rgba=(72, 98, 128, 255),
                      lo_rgba=(10, 14, 20, 255), border=3, corner_accent=(92, 214, 248, 255))
        draw.rectangle((px0 + 6, py0 + 6, px1 - 6, py0 + 56), fill=(24, 34, 48, 255))
        draw.line((px0 + 6, py0 + 56, px1 - 6, py0 + 56), fill=(68, 114, 148, 255), width=2)
        font.draw_text(img, px0 + 22, py0 + 19, heading, 3, (148, 236, 255), shadow=True)

    # Panel 1: 3 simple steps + Honeycomb Waxing card
    steps = [
        ("1", "shield_sprite_64", "HOLD ANY SHIELD", "Main hand or offhand.\nWorks with modded shields!"),
        ("2", "__AIR_FLIP__", "AIR + SHIFT + RIGHT-CLICK", "Flip shield beneath feet.\nOr bind an optional hotkey."),
        ("3", "packed_ice", "CARVE, JUMP & SPIN", "A/D carve, Space ramp jump,\nLeft-Click 360 spin boost!"),
    ]
    sy = py0 + 76
    for num, sprite, stitle, sdesc in steps:
        draw_mc_panel(draw, 74, sy, 600, sy + 112, bg_rgba=(22, 28, 38, 242), hi_rgba=(58, 78, 102, 255), border=2)
        draw_mc_slot(draw, 88, sy + 28, 56, bg=(18, 42, 60, 255))
        font.draw_text(img, 0, sy + 44, num, 3, (112, 240, 255), shadow=True, center_x=116)
        draw_mc_slot(draw, 156, sy + 24, 64, bg=(16, 20, 26, 255))
        if sprite == "__AIR_FLIP__":
            draw_air_flip_icon(img, 161, sy + 29, 54)
        else:
            img.alpha_composite(load_sprite(sprite, 54), (161, sy + 29))
        font.draw_text(img, 236, sy + 18, stitle, 2, (244, 250, 255), shadow=True)
        for li, line in enumerate(sdesc.split("\n")):
            font.draw_text(img, 236, sy + 48 + li * 24, line, 2, (186, 208, 228), shadow=True)
        sy += 128

    # Honeycomb Waxing Synergy Card
    wy0, wy1 = sy + 14, py1 - 24
    draw_mc_panel(draw, 74, wy0, 600, wy1, bg_rgba=(28, 24, 16, 244), hi_rgba=(212, 162, 52, 255), lo_rgba=(62, 42, 14, 255), border=3, corner_accent=(255, 214, 78, 255))
    font.draw_text(img, 98, wy0 + 18, "HONEYCOMB WAXING", 3, (255, 216, 86), shadow=True)
    font.draw_text(img, 98, wy0 + 52, "No new items needed! Craft anywhere:", 2, (236, 220, 184), shadow=True)

    slot_y = wy0 + 96
    draw_mc_slot(draw, 108, slot_y, 76, bg=(18, 20, 26, 255))
    img.alpha_composite(load_sprite("shield_sprite_64", 62), (115, slot_y + 7))
    font.draw_text(img, 202, slot_y + 24, "+", 4, (255, 224, 118), shadow=True)
    draw_mc_slot(draw, 242, slot_y, 76, bg=(18, 20, 26, 255))
    img.alpha_composite(load_sprite("honeycomb", 62), (249, slot_y + 7))
    font.draw_text(img, 340, slot_y + 24, "=", 4, (255, 224, 118), shadow=True)
    draw_mc_slot(draw, 386, slot_y, 76, bg=(38, 30, 14, 255))
    img.alpha_composite(load_sprite("waxed_shield_sprite_64", 62), (393, slot_y + 7))
    font.draw_text(img, 480, slot_y + 18, "60s", 3, (255, 216, 86), shadow=True)
    font.draw_text(img, 480, slot_y + 46, "WAXED", 2, (242, 226, 178), shadow=True)

    font.draw_text(img, 98, slot_y + 106, "-20% friction   ·   -50% wear", 2, (255, 226, 128), shadow=True)
    font.draw_text(img, 98, slot_y + 134, "Keeps banner, enchants & durability.", 2, (206, 198, 178), shadow=True)
    font.draw_text(img, 98, slot_y + 162, "Re-wax anytime in crafting grid!", 2, (192, 184, 166), shadow=True)

    # Panel 2: Surface Feel (6 crisp visual rows, zero scary formulas!)
    rows = [
        ("brittle_ice_2", None, "ICE & 26.4 BRITTLE ICE", (99, 216, 255), "Blazing fast  ·  0 wear  ·  Brittle ice cracks!"),
        ("powder_snow", (0.76, 0.87, 0.98), "SNOW & POWDER SNOW", (234, 246, 255), "Fast glide  ·  0 wear  ·  Skims powder snow!"),
        ("water_still", (0.18, 0.56, 1.0), "WATER HYDROPLANE", (77, 166, 255), "Enter at high speed to skim 5-9 blocks!"),
        ("grass_block_snow", None, "SLOPES, STAIRS & RAIN", (158, 214, 112), "Smooth step-down  ·  Rain boosts glide!"),
        ("stone", None, "STONE, CALCITE & METAL", (255, 169, 77), "Orange spark trail  ·  Medium wear"),
        ("soul_sand", None, "SOUL SAND / HONEY / WEB", (224, 122, 95), "Instant brake lock & forward hop!"),
    ]
    ry = py0 + 76
    for tex, tint, name, rgb, desc in rows:
        draw_mc_panel(draw, 670, ry, 1304, ry + 104, bg_rgba=(22, 28, 38, 242), hi_rgba=(58, 78, 102, 255), border=2)
        draw_mc_slot(draw, 688, ry + 16, 72, bg=(14, 18, 24, 255))
        img.alpha_composite(load_sprite(tex, 60, tint=tint), (694, ry + 22))
        font.draw_text(img, 780, ry + 20, name, 3, rgb, shadow=True)
        font.draw_text(img, 780, ry + 60, desc, 2, (206, 222, 238), shadow=True)
        ry += 116

    # Panel 3: Skill Moves & Compatibility
    skills = [
        ("SLOPE CUSHION", (132, 236, 255), "Land on slopes to cut fall\ndamage up to 50% & gain speed."),
        ("360 SPIN-BOOST", (214, 246, 255), "Left-click while surfing to\nspin, boost & knock back mobs."),
        ("RAMP JUMP", (164, 236, 152), "Press Space at edges for 100%\nspeed + 20% higher jump."),
        ("MOB BOWLING", (255, 174, 86), "Slam mobs at high speed for\n2-4 hearts kinetic knockback!"),
    ]
    ky = py0 + 76
    for stitle, srgb, sdesc in skills:
        draw_mc_panel(draw, 1374, ky, 1846, ky + 114, bg_rgba=(22, 28, 38, 242), hi_rgba=(*srgb, 185), border=2)
        draw.rectangle((1382, ky + 8, 1390, ky + 106), fill=(*srgb, 255))
        font.draw_text(img, 1408, ky + 18, stitle, 3, srgb, shadow=True)
        for li, line in enumerate(sdesc.split("\n")):
            font.draw_text(img, 1408, ky + 56 + li * 24, line, 2, (202, 218, 236), shadow=True)
        ky += 128

    # Bottom Compatibility Card
    draw_mc_panel(draw, 1374, ky + 8, 1846, py1 - 24, bg_rgba=(14, 24, 36, 245), hi_rgba=(72, 178, 218, 230), border=2, corner_accent=(104, 236, 255, 230))
    font.draw_text(img, 1396, ky + 24, "ZERO-BLOAT & SAFE", 3, (112, 236, 255), shadow=True)
    for idx, line in enumerate([
        "Zero Mixins & zero custom shaders",
        "26.4 Vulkan, Sodium & Iris safe",
        "Server-side speed & anti-cheat cap",
        "Full shieldslide.json config",
        "10 languages & banner support",
    ]):
        font.draw_text(img, 1396, ky + 60 + idx * 24, "- " + line, 2, (202, 222, 240), shadow=True)

    # Bottom clean footer bar
    footer = "NO NEW ITEMS  ·  NO WORLDGEN  ·  FABRIC & NEOFORGE  ·  FREE & MIT LICENSED"
    font.draw_text(img, 0, 1004, footer, 3, (176, 198, 222), shadow=True, center_x=w // 2)

    img.save(out_path)
    print(f"Built {out_path.name}")


def main() -> None:
    font = MinecraftFont(FONT_DIR)
    mode = sys.argv[1] if len(sys.argv) > 1 else "shots"
    if mode == "shots":
        compose_screenshots(font)
        build_infographic_guide(font, OUT_SHOTS / "05_how_it_works_guide.png")
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    if font.missing:
        raise RuntimeError(f"Missing Minecraft bitmap font glyphs: {sorted(font.missing)}")
    print("Minecraft bitmap font glyph check: 0 missing glyphs!")


if __name__ == "__main__":
    main()
