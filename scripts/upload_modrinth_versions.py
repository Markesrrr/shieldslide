#!/usr/bin/env python3
"""Optional batch uploader for all 6 ShieldSlide 0.1.0 release JARs to Modrinth API v2 (stdlib only).

Safety: defaults to --dry-run (no network calls). Pass --execute with MODRINTH_TOKEN set to upload.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JARS_DIR = ROOT / "build" / "libs"
CHANGELOG_PATH = ROOT / "modrinth-ready" / "VERSION_CHANGELOG.md"
FABRIC_API_PROJECT_ID = "P7dR8mSH"
API_URL = "https://api.modrinth.com/v2/version"

RELEASES = [
    {
        "file": "shieldslide-0.1.0+26.4.1-fabric.jar",
        "version_number": "0.1.0+26.4.1-fabric",
        "name": "ShieldSlide 0.1.0 (Fabric 26.4.x)",
        "game_versions": ["26.4", "26.4.1"],
        "loaders": ["fabric"],
        "featured": True,
        "fabric_api": True,
    },
    {
        "file": "shieldslide-0.1.0+26.4.1-neoforge.jar",
        "version_number": "0.1.0+26.4.1-neoforge",
        "name": "ShieldSlide 0.1.0 (NeoForge 26.4.x)",
        "game_versions": ["26.4", "26.4.1"],
        "loaders": ["neoforge"],
        "featured": True,
        "fabric_api": False,
    },
    {
        "file": "shieldslide-0.1.0+26.1.2-fabric.jar",
        "version_number": "0.1.0+26.1.2-fabric",
        "name": "ShieldSlide 0.1.0 (Fabric 26.1.x)",
        "game_versions": ["26.1", "26.1.1", "26.1.2"],
        "loaders": ["fabric"],
        "featured": False,
        "fabric_api": True,
    },
    {
        "file": "shieldslide-0.1.0+26.1.2-neoforge.jar",
        "version_number": "0.1.0+26.1.2-neoforge",
        "name": "ShieldSlide 0.1.0 (NeoForge 26.1.x)",
        "game_versions": ["26.1", "26.1.1", "26.1.2"],
        "loaders": ["neoforge"],
        "featured": False,
        "fabric_api": False,
    },
    {
        "file": "shieldslide-0.1.0+1.21.1-fabric.jar",
        "version_number": "0.1.0+1.21.1-fabric",
        "name": "ShieldSlide 0.1.0 (Fabric 1.21.1)",
        "game_versions": ["1.21.1"],
        "loaders": ["fabric"],
        "featured": False,
        "fabric_api": True,
    },
    {
        "file": "shieldslide-0.1.0+1.21.1-neoforge.jar",
        "version_number": "0.1.0+1.21.1-neoforge",
        "name": "ShieldSlide 0.1.0 (NeoForge 1.21.1)",
        "game_versions": ["1.21.1"],
        "loaders": ["neoforge"],
        "featured": False,
        "fabric_api": False,
    },
]


def build_multipart(data_json: dict, jar_path: Path) -> tuple[bytes, str]:
    boundary = f"----ShieldSlideBoundary{uuid.uuid4().hex}"
    parts: list[bytes] = []

    def add_field(name: str, value: str) -> None:
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode("utf-8")
        )

    add_field("data", json.dumps(data_json))

    jar_bytes = jar_path.read_bytes()
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{jar_path.name}"\r\n'
            f"Content-Type: application/java-archive\r\n\r\n"
        ).encode("utf-8")
        + jar_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload ShieldSlide 0.1.0 JARs to Modrinth API v2.")
    parser.add_argument("--project-id", default="shieldslide", help="Modrinth project ID or slug (default: shieldslide)")
    parser.add_argument("--jars-dir", default=str(JARS_DIR), help="Directory containing the 6 release JARs")
    parser.add_argument("--execute", action="store_true", help="Actually POST versions to Modrinth API")
    parser.add_argument("--dry-run", action="store_true", help="Print JSON payloads without uploading (default)")
    args = parser.parse_args()

    execute = args.execute and not args.dry_run
    jars_dir = Path(args.jars_dir)
    if not CHANGELOG_PATH.exists():
        raise FileNotFoundError(f"Changelog not found at {CHANGELOG_PATH}")
    changelog = CHANGELOG_PATH.read_text(encoding="utf-8").strip()

    token = os.environ.get("MODRINTH_TOKEN", "")
    if execute and not token:
        print("ERROR: Set MODRINTH_TOKEN env var with VERSION_CREATE scope before running --execute.", file=sys.stderr)
        sys.exit(2)

    for rel in RELEASES:
        jar_path = jars_dir / rel["file"]
        if not jar_path.exists():
            raise FileNotFoundError(f"Missing release JAR: {jar_path}")

        deps = [{"project_id": FABRIC_API_PROJECT_ID, "dependency_type": "required"}] if rel["fabric_api"] else []
        payload = {
            "name": rel["name"],
            "version_number": rel["version_number"],
            "changelog": changelog,
            "dependencies": deps,
            "game_versions": rel["game_versions"],
            "version_type": "release",
            "loaders": rel["loaders"],
            "featured": rel["featured"],
            "status": "listed",
            "project_id": args.project_id,
            "file_parts": ["file"],
            "primary_file": "file",
        }

        if not execute:
            print(f"[DRY-RUN] {jar_path.name} ({jar_path.stat().st_size:,} B) -> {json.dumps(payload)}")
            continue

        body, content_type = build_multipart(payload, jar_path)
        req = urllib.request.Request(
            API_URL,
            data=body,
            method="POST",
            headers={
                "Authorization": token,
                "Content-Type": content_type,
                "User-Agent": "ShieldSlide-Release-Uploader/0.1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                print(f"[UPLOADED] {rel['version_number']} -> id={res.get('id')} url=https://modrinth.com/mod/{args.project_id}/version/{res.get('id')}")
        except urllib.error.HTTPError as ex:
            err_body = ex.read().decode("utf-8", errors="replace")
            print(f"[FAILED] {rel['version_number']}: HTTP {ex.code} — {err_body}", file=sys.stderr)
            sys.exit(1)

    print("Dry-run complete — all 6 JARs and metadata verified." if not execute else "All 6 versions uploaded successfully!")


if __name__ == "__main__":
    main()
