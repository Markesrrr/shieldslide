"""Generate 3 crisp hand-crafted 16x16 pixel-art icons (scaled 16x nearest to 256x256)
plus a Modrinth-style comparison sheet (256x256 + 48x48 previews)."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "media" / "icons"
RES_ICON = ROOT / "src" / "main" / "resources" / "assets" / "shieldslide" / "icon.png"


def render_grid(rows: list[str], palette: dict[str, tuple[int, int, int, int]]) -> Image.Image:
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), f"Grid must be 16x16, got {[len(r) for r in rows]}"
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            px[x, y] = palette[ch]
    return img.resize((256, 256), Image.NEAREST)


def make_option_a_ice_carve() -> Image.Image:
    """Sleek tilted Minecraft shield carving across a bright cyan glacier wave with frost spray."""
    pal = {
        ".": (9, 15, 28, 255),       # deep ice-cave midnight
        "b": (15, 27, 48, 255),      # cave gradient mid
        "B": (24, 46, 78, 255),      # subtle icy halo
        "k": (9, 12, 19, 255),       # crisp 1px dark contour
        "L": (222, 236, 252, 255),   # bright iron highlight
        "I": (152, 170, 192, 255),   # iron rim mid
        "D": (82, 96, 118, 255),     # iron rim shadow
        "W": (208, 154, 92, 255),    # spruce/oak plank light
        "w": (166, 112, 58, 255),    # spruce/oak plank mid
        "d": (116, 74, 38, 255),     # plank seam / shadow
        "r": (242, 248, 255, 255),   # iron corner rivet / frost peak
        "C": (132, 238, 255, 255),   # bright cyan carve edge
        "c": (48, 188, 242, 255),    # glacier cyan wave
        "g": (26, 118, 178, 255),    # deep blue ice wake
    }
    grid = [
        ".....bbBBBbb....",
        "...bbBkkkkkBb...",
        "..bBBkLrLLIkBb..",
        "..bBkLWWWwwIkB..",
        "...BkIWWdwwDkB..",
        "...BkIWwddwDkB..",
        "..rBkIwddwwDkB..",
        "..CBkIdwddwDkB..",
        ".rCCkIwdwwdDkB..",
        ".CCrkDwwwwDDkB..",
        "rCCrCkDrDDkkgB..",
        ".CCCrCkkkkccgBb.",
        "..CCCCccccgggBb.",
        "...BBccgggggbb..",
        "....bbbbBBbbb...",
        "................",
    ]
    return render_grid(grid, pal)


def make_option_b_spark_crest() -> Image.Image:
    """Diagonal carving shield throwing bright orange-gold sparks down a dark stone ramp."""
    pal = {
        ".": (14, 16, 22, 255),      # dark deepslate bg
        "b": (24, 28, 36, 255),      # slate gradient
        "B": (38, 44, 56, 255),      # slate rim glow
        "k": (10, 10, 14, 255),      # crisp 1px dark contour
        "L": (228, 236, 248, 255),   # iron highlight
        "I": (154, 166, 184, 255),   # iron mid
        "D": (84, 92, 108, 255),     # iron shade
        "W": (210, 154, 90, 255),    # wood light
        "w": (166, 112, 58, 255),    # wood mid
        "d": (112, 70, 34, 255),     # wood seam
        "C": (104, 224, 255, 255),   # cyan speed streak
        "y": (255, 234, 102, 255),   # hot white-yellow spark
        "o": (255, 144, 34, 255),    # bright orange spark
        "e": (198, 62, 22, 255),     # ember tail
        "s": (244, 248, 255, 255),   # bright glint
        "r": (235, 242, 252, 255),   # iron corner rivet
    }
    grid = [
        "....bbbbBBbbb...",
        "..bbBBkkkkkBBb..",
        "..bBkLrLLIIkBb..",
        ".bBBkLWWwwwIkB..",
        ".bBkIWWdwwIDkB..",
        "..BkIWwddwIDkB..",
        "..BkIwddwwIDkB..",
        "..BkIdwddwIDke..",
        ".CBkIwddwwIDoy..",
        "CCskDwwwwwwDoy..",
        ".e.sykDrDDkoys..",
        "e.oyoekkkkyo..e.",
        ".oyo.o..ey..o...",
        "..e...o...e..o..",
        ".....bBBbbb.....",
        "................",
    ]
    return render_grid(grid, pal)


def make_option_c_waxed_glacier() -> Image.Image:
    """Honeycomb-waxed golden shield surfing flat-angled on a blue-ice & white-snow wave."""
    pal = {
        ".": (9, 17, 32, 255),       # arctic night bg
        "b": (15, 30, 52, 255),      # glacier dark
        "B": (24, 52, 84, 255),      # icy glow
        "k": (10, 12, 18, 255),      # crisp 1px dark contour
        "Y": (255, 244, 156, 255),   # bright wax sheen glint
        "G": (255, 206, 64, 255),    # golden honeycomb rim
        "g": (214, 148, 30, 255),    # amber wax mid
        "h": (146, 92, 18, 255),     # deep wax shade
        "W": (204, 150, 88, 255),    # wood light
        "w": (160, 108, 56, 255),    # wood mid
        "d": (108, 68, 34, 255),     # wood seam
        "s": (244, 250, 255, 255),   # bright snow rooster-tail
        "n": (188, 222, 246, 255),   # cool snow shade
        "C": (132, 236, 255, 255),   # cyan glacier edge
        "c": (52, 182, 240, 255),    # blue ice body
        "i": (28, 108, 176, 255),    # deep blue ice
    }
    grid = [
        "....bbbBBBbb....",
        "..bbBkkkkkBBb...",
        "..bBkGYGGggkBb..",
        "..bBkGWWWwwgkB..",
        "..bBkgWWdwwhkB..",
        "..sBkgWwddwhkB..",
        ".ssBkgwddwwhkB..",
        "sssBkgdwddwhkB..",
        "nssCkgwwwwwhkB..",
        "nnssChhgGhghkB..",
        ".nnsCCkkkkkkc...",
        "..nsCCCCccccib..",
        "...CCCccciiib...",
        "....Bccciibbb...",
        ".....bbbbbb.....",
        "................",
    ]
    return render_grid(grid, pal)


def draw_comparison_sheet(options: list[tuple[str, str, Image.Image]], out_path: Path) -> None:
    w, h = 1040, 440
    sheet = Image.new("RGBA", (w, h), (22, 24, 28, 255))
    draw = ImageDraw.Draw(sheet)

    draw.rectangle((4, 4, w - 5, h - 5), outline=(58, 66, 82, 255), width=2)
    draw.text((24, 18), "ShieldSlide Icon Candidates v2  (Top: 256x256  |  Bottom: 48x48 Modrinth Search Size)", fill=(235, 242, 255, 255))

    for i, (code, label, img) in enumerate(options):
        ox = 24 + i * 338
        oy = 56
        draw.rectangle((ox, oy, ox + 314, oy + 362), fill=(30, 34, 42, 255), outline=(72, 82, 102, 255), width=2)
        sheet.paste(img, (ox + 16, oy + 18), img)
        draw.rectangle((ox + 15, oy + 17, ox + 272, oy + 274), outline=(10, 12, 16, 255), width=2)
        mini_y = oy + 292
        draw.rectangle((ox + 16, mini_y - 4, ox + 298, mini_y + 52), fill=(20, 22, 26, 255), outline=(50, 56, 68, 255), width=1)
        mini = img.resize((48, 48), Image.NEAREST)
        sheet.paste(mini, (ox + 22, mini_y), mini)
        draw.text((ox + 80, mini_y + 6), f"Option {code}: {label}", fill=(248, 250, 255, 255))
        draw.text((ox + 80, mini_y + 24), "48x48 list preview", fill=(160, 174, 196, 255))

    sheet.save(out_path)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RES_ICON.parent.mkdir(parents=True, exist_ok=True)

    opt_a = make_option_a_ice_carve()
    opt_b = make_option_b_spark_crest()
    opt_c = make_option_c_waxed_glacier()

    opt_a.save(OUT_DIR / "option_a_ice_carve.png")
    opt_b.save(OUT_DIR / "option_b_spark_crest.png")
    opt_c.save(OUT_DIR / "option_c_waxed_glacier.png")
    opt_a.save(RES_ICON)

    draw_comparison_sheet(
        [
            ("A", "Ice Carve", opt_a),
            ("B", "Spark Crest", opt_b),
            ("C", "Waxed Glacier", opt_c),
        ],
        OUT_DIR / "icon_comparison_sheet.png",
    )
    print("Generated upgraded v2 icon candidates + comparison sheet + provisional icon.png")


if __name__ == "__main__":
    main()
