#!/usr/bin/env python3
"""Assemble modrinth-ready/, shieldslide-0.1.0-modrinth-kit.zip, and shieldslide-0.1.0-release-bundle.zip.
Enforces Modrinth <900 KB gallery limit, 256x256 icon, and ZipFile.testzip() integrity."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LIBS = ROOT / "build" / "libs"
MEDIA = ROOT / "media"
MR_DIR = ROOT / "modrinth-ready"
ICON_SRC = ROOT / "src" / "main" / "resources" / "assets" / "shieldslide" / "icon.png"

JARS = [
    "shieldslide-0.1.1+1.21.1-fabric.jar",
    "shieldslide-0.1.1+1.21.1-neoforge.jar",
    "shieldslide-0.1.1+26.1.2-fabric.jar",
    "shieldslide-0.1.1+26.1.2-neoforge.jar",
    "shieldslide-0.1.1+26.4.1-fabric.jar",
    "shieldslide-0.1.1+26.4.1-neoforge.jar",
]

MAX_GALLERY_BYTES = 900_000


def save_webp_under_limit(src: Path, dst: Path) -> int:
    with Image.open(src) as im:
        rgb = im.convert("RGB")
        for q in (92, 86, 80, 74, 68, 60):
            rgb.save(dst, "WEBP", quality=q, method=6)
            sz = dst.stat().st_size
            if sz < MAX_GALLERY_BYTES:
                return sz
        raise RuntimeError(f"Could not compress {src.name} to WebP <900 KB")


def save_jpg_under_limit(src: Path, dst: Path) -> int:
    with Image.open(src) as im:
        rgb = im.convert("RGB")
        for q in (92, 86, 80, 74, 68, 60):
            rgb.save(dst, "JPEG", quality=q, optimize=True)
            sz = dst.stat().st_size
            if sz < MAX_GALLERY_BYTES:
                return sz
        raise RuntimeError(f"Could not compress {src.name} to JPG <900 KB")


def zip_dir(src_dir: Path, out_zip: Path) -> None:
    if out_zip.exists():
        out_zip.unlink()
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(src_dir.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(src_dir).as_posix())
    with zipfile.ZipFile(out_zip, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"Corrupt ZIP entry {bad} in {out_zip}")
    print(f"Verified ZIP {out_zip.name}: {out_zip.stat().st_size / (1024 * 1024):.2f} MB (testzip OK)")


def main() -> None:
    # Verify summary length < 200 chars
    summary = "Flip any vanilla or modded shield beneath your feet mid-air to carve down snowy peaks, 26.4 Ice Caves, stairs, and lakes—zero new items, 26.4 Vulkan safe."
    assert len(summary) < 200, f"Summary too long: {len(summary)}"
    print(f"Summary length check: {len(summary)} chars (<200 OK)")

    # Prepare modrinth-ready/ structure (preserve existing VERSION_CHANGELOG.md & MODRINTH_PUBLISH_GUIDE.md)
    gallery = MR_DIR / "02_gallery"
    jpg_dir = gallery / "jpg_under_1mb"
    gif_dir = gallery / "gifs_fallback"
    versions_dir = MR_DIR / "03_versions"
    videos_dir = MR_DIR / "04_videos"
    for d in (gallery, jpg_dir, gif_dir, versions_dir, videos_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    # 01_icon.png
    icon_dst = MR_DIR / "01_icon.png"
    shutil.copy2(ICON_SRC, icon_dst)
    with Image.open(icon_dst) as im:
        assert im.size == (256, 256), f"Icon size {im.size} != (256, 256)"

    # 02_gallery static screenshots (<900 KB WebP + <900 KB JPG backups)
    for png in sorted((MEDIA / "screenshots").glob("*.png")):
        w_out = gallery / f"{png.stem}.webp"
        j_out = jpg_dir / f"{png.stem}.jpg"
        wsz = save_webp_under_limit(png, w_out)
        jsz = save_jpg_under_limit(png, j_out)
        print(f"Gallery {png.stem:36s}: webp={wsz/1024:5.1f} KB  jpg={jsz/1024:5.1f} KB")

    # 02_gallery animated HD WebP loops (<4.8 MB — Modrinth allows 5 MiB) + GIF fallbacks (<4.8 MB)
    for wp in sorted((MEDIA / "gifs").glob("*.webp")):
        assert wp.stat().st_size < 4_800_000, f"Animated WebP too large: {wp} ({wp.stat().st_size} B)"
        shutil.copy2(wp, gallery / wp.name)
    for gp in sorted((MEDIA / "gifs").glob("*.gif")):
        assert gp.stat().st_size < 4_800_000, f"GIF too large: {gp} ({gp.stat().st_size} B)"
        shutil.copy2(gp, gif_dir / gp.name)

    # 03_versions (6 release JARs)
    for j in JARS:
        src = LIBS / j
        if not src.exists():
            raise FileNotFoundError(f"Missing JAR: {src}")
        shutil.copy2(src, versions_dir / j)

    # 04_videos
    for v in ("shieldslide_trailer_16x9.mp4", "shieldslide_shorts_15s.mp4"):
        src = MEDIA / "videos" / v
        if not src.exists():
            raise FileNotFoundError(f"Missing video: {src}")
        shutil.copy2(src, videos_dir / v)

    # Clean description copy
    shutil.copy2(ROOT / "MODRINTH_DESCRIPTION.md", MR_DIR / "MODRINTH_DESCRIPTION_CLEAN.md")

    # Build modrinth kit ZIP
    zip_dir(MR_DIR, ROOT / "shieldslide-0.1.1-modrinth-kit.zip")

    # Build final release bundle ZIP (jars/, icon.png, media/, docs/, source/)
    bundle_tmp = ROOT / ".tmp_bundle_stage"
    if bundle_tmp.exists():
        shutil.rmtree(bundle_tmp)
    (bundle_tmp / "jars").mkdir(parents=True)
    (bundle_tmp / "docs").mkdir(parents=True)
    (bundle_tmp / "source").mkdir(parents=True)

    for j in JARS:
        shutil.copy2(LIBS / j, bundle_tmp / "jars" / j)
    shutil.copy2(ICON_SRC, bundle_tmp / "icon.png")
    shutil.copytree(MEDIA, bundle_tmp / "media", ignore=shutil.ignore_patterns(".tmp*"))

    for doc_src, doc_name in [
        (ROOT / "README.md", "README.md"),
        (ROOT / "CHANGELOG.md", "CHANGELOG.md"),
        (ROOT / "LICENSE", "LICENSE"),
        (MR_DIR / "MODRINTH_DESCRIPTION_CLEAN.md", "MODRINTH_DESCRIPTION_CLEAN.md"),
        (MR_DIR / "VERSION_CHANGELOG.md", "VERSION_CHANGELOG.md"),
        (MR_DIR / "MODRINTH_PUBLISH_GUIDE.md", "MODRINTH_PUBLISH_GUIDE.md"),
    ]:
        shutil.copy2(doc_src, bundle_tmp / "docs" / doc_name)

    # Clean source copy
    for item in ("src", "scripts", ".github", "gradle"):
        shutil.copytree(ROOT / item, bundle_tmp / "source" / item, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for f in ("gradlew", "gradlew.bat", "settings.gradle.kts", "stonecutter.gradle.kts",
              "build.fabric.gradle.kts", "build.fabric-remap.gradle.kts", "build.neoforge.gradle.kts",
              "gradle.properties", ".gitignore", "LICENSE", "README.md", "CHANGELOG.md"):
        shutil.copy2(ROOT / f, bundle_tmp / "source" / f)
    for vp in sorted((ROOT / "versions").glob("*/gradle.properties")):
        dst = bundle_tmp / "source" / "versions" / vp.parent.name / "gradle.properties"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(vp, dst)

    zip_dir(bundle_tmp, ROOT / "shieldslide-0.1.1-release-bundle.zip")
    shutil.rmtree(bundle_tmp)
    print("PACKAGING COMPLETE!")


if __name__ == "__main__":
    main()
