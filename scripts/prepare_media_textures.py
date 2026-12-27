#!/usr/bin/env python3
"""Extract official Minecraft 26.4.1 textures, entity skins, shield banner assets,
and bitmap fonts from the cached Loom JAR for ShieldSlide Blender 5.3 media."""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "media" / ".tmp_textures"
FONT_OUT_DIR = OUT_DIR / "font"


def find_mc_2641_jar() -> Path:
    candidates = [
        ROOT / ".gradle" / "loom-cache" / "minecraftMaven" / "net" / "minecraft",
        ROOT.parent / "echotap" / ".gradle" / "loom-cache" / "minecraftMaven" / "net" / "minecraft",
    ]
    for base in candidates:
        if base.exists():
            matches = sorted(base.rglob("*26.4.1*.jar"))
            for m in matches:
                if "sources" not in m.name and "javadoc" not in m.name:
                    return m
    raise FileNotFoundError("Could not locate cached MC 26.4.1 JAR in shieldslide or echotap .gradle caches")


BLOCK_TEXTURES = [
    "stone",
    "deepslate",
    "deepslate_top",
    "cobblestone",
    "calcite",
    "calcite_pillar_side",
    "calcite_pillar_top",
    "snow",
    "snow_bricks",
    "powder_snow",
    "ice",
    "packed_ice",
    "packed_ice_bricks",
    "blue_ice",
    "brittle_ice_0",
    "brittle_ice_1",
    "brittle_ice_2",
    "brittle_ice_3",
    "icicle_base",
    "icicle_middle",
    "icicle_tip",
    "ice_crystal",
    "water_still",
    "lava_still",
    "oak_planks",
    "spruce_planks",
    "oak_log",
    "oak_log_top",
    "spruce_log",
    "spruce_log_top",
    "spruce_leaves",
    "grass_block_top",
    "grass_block_side",
    "grass_block_snow",
    "dirt",
    "soul_sand",
    "honey_block_side",
    "honey_block_top",
    "deepslate_bricks",
    "deepslate_diamond_ore",
    "deepslate_iron_ore",
    "torch",
    "lantern",
    "glowstone",
    "cobweb",
    "barrel_side",
    "barrel_top",
    "moss_block",
    "rail",
]

DESTROY_STAGES = [f"destroy_stage_{i}" for i in range(10)]

ITEM_TEXTURES = [
    "honeycomb",
]

ENTITY_TEXTURES = [
    ("assets/minecraft/textures/entity/player/wide/steve.png", "steve.png"),
    ("assets/minecraft/textures/entity/skeleton/skeleton.png", "skeleton.png"),
    ("assets/minecraft/textures/entity/shield/shield_base.png", "shield_base.png"),
    ("assets/minecraft/textures/entity/shield/shield_base_nopattern.png", "shield_base_nopattern.png"),
    ("assets/minecraft/textures/entity/shield/stripe_downright.png", "shield_stripe_downright.png"),
    ("assets/minecraft/textures/entity/shield/diagonal_up_right.png", "shield_diag_up_right.png"),
    ("assets/minecraft/textures/entity/shield/globe.png", "shield_globe.png"),
]

FONT_FILES = [
    ("assets/minecraft/font/include/default.json", "default.json"),
    ("assets/minecraft/textures/font/ascii.png", "ascii.png"),
    ("assets/minecraft/textures/font/accented.png", "accented.png"),
    ("assets/minecraft/textures/font/nonlatin_european.png", "nonlatin_european.png"),
]


def save_square_frame(img: Image.Image, out_path: Path) -> None:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    if h > w:
        rgba = rgba.crop((0, 0, w, w))
    rgba.save(out_path)


def export_pixels_json(img: Image.Image, out_path: Path) -> None:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    if h > w:
        rgba = rgba.crop((0, 0, w, w))
        h = w
    pixels = []
    for y in range(h):
        for x in range(w):
            r, g, b, a = rgba.getpixel((x, y))
            if a > 128:
                pixels.append([x, y, round(r / 255.0, 4), round(g / 255.0, 4), round(b / 255.0, 4)])
    out_path.write_text(json.dumps({"width": w, "height": h, "pixels": pixels}), encoding="utf-8")


def build_shield_sprite_64(out_path: Path) -> None:
    """Crisp 16x16 classic Minecraft wooden/iron shield sprite scaled 4x nearest for UI slots."""
    pal = {
        ".": (0, 0, 0, 0),
        "k": (18, 22, 28, 255),
        "L": (222, 232, 244, 255),
        "I": (152, 166, 182, 255),
        "D": (88, 98, 112, 255),
        "W": (196, 146, 86, 255),
        "w": (158, 108, 56, 255),
        "d": (110, 72, 36, 255),
    }
    rows = [
        "..kkkkkkkkkk....",
        "..kLLLLLLLLIk...",
        "..kLWWWWwwwIk...",
        "..kIWwwdwwdDk...",
        "..kIWwddwwdDk...",
        "..kIwddwwdwDk...",
        "..kIdwddwwdDk...",
        "..kIwdwwdwwDk...",
        "..kIwwddwwdDk...",
        "..kDwdwwdwwDk...",
        "..kDwwwwwwwDk...",
        "..kDDDDDDDDDk...",
        "...kkkkkkkkk....",
        "................",
        "................",
        "................",
    ]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            px[x, y] = pal[ch]
    img.resize((64, 64), Image.Resampling.NEAREST).save(out_path)


def build_waxed_shield_sprite_64(out_path: Path) -> None:
    """Crisp waxed golden-trimmed shield sprite for the Honeycomb waxing UI card."""
    pal = {
        ".": (0, 0, 0, 0),
        "k": (24, 18, 10, 255),
        "Y": (255, 242, 148, 255),
        "G": (255, 198, 54, 255),
        "g": (208, 142, 28, 255),
        "h": (146, 90, 18, 255),
        "W": (204, 150, 88, 255),
        "w": (162, 110, 56, 255),
        "d": (112, 72, 36, 255),
    }
    rows = [
        "..kkkkkkkkkk....",
        "..kGYGGGGGggk...",
        "..kGWWWWwwwgk...",
        "..kgWwwdwwdhk...",
        "..kgWwddwwdhk...",
        "..kgwddwwdwhk...",
        "..kgdwddwwdhk...",
        "..kgwdwwdwwhk...",
        "..kgwwddwwdhk...",
        "..khwdwwdwwhk...",
        "..khwwwwwwwhk...",
        "..khhhhhhhhhk...",
        "...kkkkkkkkk....",
        "................",
        "................",
        "................",
    ]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            px[x, y] = pal[ch]
    img.resize((64, 64), Image.Resampling.NEAREST).save(out_path)


def build_banner_glacier_face(out_path: Path) -> None:
    """High-contrast icy cyan + deep navy + white chevron banner face for 3D surfing shield."""
    img = Image.new("RGBA", (12, 22), (16, 46, 92, 255))
    draw = ImageDraw.Draw(img)
    # Crisp snow-white diagonal mountain chevron across deep glacier blue
    for y in range(22):
        for x in range(12):
            if abs(y - (11 - abs(x - 5) * 1.4)) < 1.8:
                img.putpixel((x, y), (236, 250, 255, 255))
            elif y > 11 - abs(x - 5) * 1.4 + 1.8:
                img.putpixel((x, y), (46, 186, 238, 255))
            elif y < 4:
                img.putpixel((x, y), (20, 62, 118, 255))
    # Iron border edge
    draw.rectangle((0, 0, 11, 21), outline=(142, 162, 182, 255), width=1)
    # Subtle corner rivets
    for rx, ry in ((1, 1), (10, 1), (1, 20), (10, 20)):
        img.putpixel((rx, ry), (218, 232, 246, 255))
    img.save(out_path)


def main() -> None:
    mc_jar = find_mc_2641_jar()
    print(f"Using MC 26.4.1 JAR: {mc_jar}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FONT_OUT_DIR.mkdir(parents=True, exist_ok=True)

    missing = []
    with zipfile.ZipFile(mc_jar, "r") as zf:
        names = set(zf.namelist())
        for name in BLOCK_TEXTURES:
            arc = f"assets/minecraft/textures/block/{name}.png"
            if arc not in names:
                missing.append(arc)
                continue
            img = Image.open(io.BytesIO(zf.read(arc)))
            save_square_frame(img, OUT_DIR / f"{name}.png")
            if name in ("torch", "lantern"):
                export_pixels_json(img, OUT_DIR / f"{name}_pixels.json")

        for name in DESTROY_STAGES:
            arc = f"assets/minecraft/textures/block/{name}.png"
            if arc not in names:
                missing.append(arc)
                continue
            save_square_frame(Image.open(io.BytesIO(zf.read(arc))), OUT_DIR / f"{name}.png")

        for name in ITEM_TEXTURES:
            arc = f"assets/minecraft/textures/item/{name}.png"
            if arc not in names:
                missing.append(arc)
                continue
            img = Image.open(io.BytesIO(zf.read(arc)))
            save_square_frame(img, OUT_DIR / f"{name}.png")
            export_pixels_json(img, OUT_DIR / f"{name}_pixels.json")

        for arc, out_name in ENTITY_TEXTURES:
            if arc not in names:
                missing.append(arc)
                continue
            (OUT_DIR / out_name).write_bytes(zf.read(arc))

        for arc, out_name in FONT_FILES:
            if arc not in names:
                missing.append(arc)
                continue
            (FONT_OUT_DIR / out_name).write_bytes(zf.read(arc))

    build_shield_sprite_64(OUT_DIR / "shield_sprite_64.png")
    build_waxed_shield_sprite_64(OUT_DIR / "waxed_shield_sprite_64.png")
    build_banner_glacier_face(OUT_DIR / "shield_banner_glacier.png")

    if missing:
        raise RuntimeError(f"Missing assets in MC 26.4.1 JAR: {missing}")

    print(
        f"Prepared {len(BLOCK_TEXTURES)} blocks, {len(DESTROY_STAGES)} crack stages, "
        f"{len(ITEM_TEXTURES)} items, {len(ENTITY_TEXTURES)} entities/shields, "
        f"{len(FONT_FILES)} fonts + 3 shield sprites in {OUT_DIR}"
    )


if __name__ == "__main__":
    main()
