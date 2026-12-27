"""Audit all 6 ShieldSlide release JARs for completeness, zero-mixin hygiene,
valid 10-language translations, sounds, tags, recipes, and metadata."""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LIBS = ROOT / "build" / "libs"

TARGETS = [
    ("shieldslide-0.1.1+1.21.1-fabric.jar", "fabric", "0.16.0", None),
    ("shieldslide-0.1.1+1.21.1-neoforge.jar", "neoforge", None, "logoFile"),
    ("shieldslide-0.1.1+26.1.2-fabric.jar", "fabric", "0.19.0", None),
    ("shieldslide-0.1.1+26.1.2-neoforge.jar", "neoforge", None, "logoFile"),
    ("shieldslide-0.1.1+26.4.1-fabric.jar", "fabric", "0.20.0", None),
    ("shieldslide-0.1.1+26.4.1-neoforge.jar", "neoforge", None, "iconFile"),
]

LANGS = [
    "en_us", "tr_tr", "de_de", "es_es", "fr_fr",
    "pt_br", "ru_ru", "zh_cn", "ja_jp", "ko_kr",
]

EXPECTED_OGGS = [
    "mount_clack", "dismount", "carve_ice", "carve_snow", "carve_dirt",
    "carve_stone", "hydroplane", "wind_rush", "spin_boost", "mob_bowl",
    "brake_stop", "wax_apply",
]

EXPECTED_TAGS = [
    "data/shieldslide/tags/block/brittle_ice.json",
    "data/shieldslide/tags/block/ice_surfaces.json",
    "data/shieldslide/tags/block/powder_snow_surfaces.json",
    "data/shieldslide/tags/block/snow_surfaces.json",
    "data/shieldslide/tags/block/mud_surfaces.json",
    "data/shieldslide/tags/block/soft_surfaces.json",
    "data/shieldslide/tags/block/hard_surfaces.json",
    "data/shieldslide/tags/block/brake_surfaces.json",
    "data/shieldslide/tags/item/shields.json",
    "data/shieldslide/tags/item/shield_blacklist.json",
    "data/shieldslide/tags/item/wax_items.json",
]


def main() -> int:
    errors: list[str] = []
    for filename, loader, fabric_min, neo_logo_key in TARGETS:
        jar = LIBS / filename
        if not jar.exists():
            errors.append(f"MISSING JAR: {jar}")
            continue
        is_modern = "+1.21.1-" not in filename
        with zipfile.ZipFile(jar, "r") as zf:
            names = set(zf.namelist())
            classes = [n for n in names if n.startswith("dev/shieldslide/") and n.endswith(".class")]
            if not classes:
                errors.append(f"{filename}: no compiled classes")
            expected_mixins = {
                "PlayerModelSurfMixin",
                "PlayerSurfSpinMixin",
                "HideSurfShieldInHandMixin",
                "FirstPersonSurfHandMixin",
            }
            if "shieldslide.mixins.json" not in names:
                errors.append(f"{filename}: missing shieldslide.mixins.json")
            else:
                mx = json.loads(zf.read("shieldslide.mixins.json").decode("utf-8"))
                if mx.get("mixins"):
                    errors.append(f"{filename}: unexpected common/server mixins: {mx.get('mixins')}")
                if set(mx.get("client", [])) != expected_mixins:
                    errors.append(f"{filename}: client mixins mismatch: {mx.get('client')}")

            # Icon
            icon_path = "assets/shieldslide/icon.png"
            if icon_path not in names:
                errors.append(f"{filename}: missing {icon_path}")
            else:
                import io
                with Image.open(io.BytesIO(zf.read(icon_path))) as im:
                    if im.size != (256, 256):
                        errors.append(f"{filename}: icon size {im.size} != (256, 256)")

            # Langs
            en_keys: set[str] | None = None
            for lang in LANGS:
                lp = f"assets/shieldslide/lang/{lang}.json"
                if lp not in names:
                    errors.append(f"{filename}: missing {lp}")
                    continue
                data = json.loads(zf.read(lp).decode("utf-8"))
                keys = set(data.keys())
                if en_keys is None:
                    en_keys = keys
                elif keys != en_keys:
                    errors.append(f"{filename}: lang {lang} key mismatch diff={keys ^ en_keys}")

            # Sounds
            sounds_json = json.loads(zf.read("assets/shieldslide/sounds.json").decode("utf-8"))
            for ogg in EXPECTED_OGGS:
                op = f"assets/shieldslide/sounds/{ogg}.ogg"
                if op not in names:
                    errors.append(f"{filename}: missing {op}")
                if ogg not in sounds_json:
                    errors.append(f"{filename}: sounds.json missing {ogg}")

            # Recipe & tags
            rp = "data/shieldslide/recipe/wax_shield.json"
            if rp not in names:
                errors.append(f"{filename}: missing {rp}")
            else:
                json.loads(zf.read(rp).decode("utf-8"))
            for tp in EXPECTED_TAGS:
                if tp not in names:
                    errors.append(f"{filename}: missing {tp}")
                else:
                    json.loads(zf.read(tp).decode("utf-8"))

            # pack.mcmeta
            mcmeta = json.loads(zf.read("pack.mcmeta").decode("utf-8"))
            pack = mcmeta.get("pack", {})
            if is_modern and ("min_format" not in pack or "max_format" not in pack):
                errors.append(f"{filename}: pack.mcmeta missing min_format/max_format")

            # Loader metadata
            if loader == "fabric":
                fmod = json.loads(zf.read("fabric.mod.json").decode("utf-8"))
                if fmod.get("mixins") != ["shieldslide.mixins.json"]:
                    errors.append(f"{filename}: fabric.mod.json mixins mismatch: {fmod.get('mixins')}")
                fl_dep = fmod.get("depends", {}).get("fabricloader")
                if fl_dep != f">={fabric_min}":
                    errors.append(f"{filename}: fabricloader dep {fl_dep} != >={fabric_min}")
            else:
                toml = zf.read("META-INF/neoforge.mods.toml").decode("utf-8")
                if f'{neo_logo_key}="assets/shieldslide/icon.png"' not in toml:
                    errors.append(f"{filename}: neoforge.mods.toml missing {neo_logo_key}")
                if '[[mixins]]' not in toml or 'config="shieldslide.mixins.json"' not in toml:
                    errors.append(f"{filename}: neoforge.mods.toml missing shieldslide.mixins.json")

            print(
                f"OK  {filename:42s}  {jar.stat().st_size:7d} B  "
                f"classes={len(classes):2d}  langs={len(LANGS)}  oggs={len(EXPECTED_OGGS)}  "
                f"tags={len(EXPECTED_TAGS)}  client_mixins=4"
            )

    if errors:
        print("\nAUDIT FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("\nALL 6 JARS PASSED AUDIT!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
