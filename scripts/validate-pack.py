#!/usr/bin/env python3
"""Validate packwiz metadata invariants that packwiz itself does not report."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

from pack_paths import artifact_records, pack_root

VALID_SIDES = {"both", "client", "server"}


def load_toml(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def project_key(metadata: dict) -> str | None:
    update = metadata.get("update", {})
    if "curseforge" in update:
        return f"curseforge:{update['curseforge'].get('project-id')}"
    if "modrinth" in update:
        return f"modrinth:{update['modrinth'].get('mod-id')}"
    url = metadata.get("download", {}).get("url")
    if isinstance(url, str) and url:
        return f"url:{url}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=pack_root, help="managed pack root")
    args = parser.parse_args()

    root = args.pack
    index_path = root / "index.toml"
    bcc_config_path = root / "config" / "bcc-common.toml"
    errors: list[str] = []
    pack = load_toml(root / "pack.toml")
    metadata_paths = artifact_records(root)
    index_bytes = index_path.read_bytes()
    if pack.get("index") != {
        "file": "index.toml",
        "hash-format": "sha256",
        "hash": hashlib.sha256(index_bytes).hexdigest(),
    }:
        errors.append("pack.toml must reference index.toml with its current SHA-256; run packwiz refresh")
    index = tomllib.loads(index_bytes.decode("utf-8"))
    files = index.get("files", [])
    all_records = {record["file"]: record for record in files}
    if len(all_records) != len(files):
        errors.append("duplicate file in index.toml")
    index_records = {
        path: record
        for path, record in all_records.items()
        if record.get("metafile") is True
    }

    if not (root / ".packwizignore").is_file():
        errors.append("missing .packwizignore")
    for name in all_records:
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or path.name in {".env", "servers.dat"}:
            errors.append(f"unsafe or private path in index: {name}")

    expected_paths = {path.relative_to(root).as_posix() for path in metadata_paths}
    actual_paths = set(index_records)
    for missing in sorted(expected_paths - actual_paths):
        errors.append(f"metadata missing from index: {missing}")
    for stale in sorted(actual_paths - expected_paths):
        errors.append(f"index references missing metadata: {stale}")

    # Use the installer's file selection rules. Refresh only a disposable copy.
    if not shutil.which("packwiz"):
        raise SystemExit("Install packwiz on PATH first (see stacks/README.md).")
    if errors:
        raise SystemExit("\n".join(errors))
    with tempfile.TemporaryDirectory() as tmp:
        staging = shutil.copytree(root, Path(tmp) / "pack")
        subprocess.run(["packwiz", "refresh"], cwd=staging, check=True, stdout=subprocess.DEVNULL)
        refreshed = load_toml(staging / "index.toml")
    expected = {item["file"]: item for item in refreshed.get("files", [])}
    for missing in sorted(expected.keys() - all_records.keys()):
        errors.append(f"runtime file missing from index: {missing}")
    for stale in sorted(all_records.keys() - expected.keys()):
        errors.append(f"unexpected runtime file in index: {stale}")
    for relative in sorted(expected.keys() & all_records.keys()):
        if expected[relative] != all_records[relative]:
            errors.append(f"{relative}: stale index entry; run packwiz refresh")
    if index.get("hash-format") != refreshed.get("hash-format"):
        errors.append("index hash format differs from packwiz refresh")

    filenames: list[str] = []
    projects: list[str] = []
    sides: Counter[str] = Counter()

    for path in metadata_paths:
        relative = path.relative_to(root).as_posix()
        metadata = load_toml(path)
        name = metadata.get("name")
        filename = metadata.get("filename")
        side = metadata.get("side")

        if not isinstance(name, str) or not name.strip():
            errors.append(f"{relative}: missing name")
        if not isinstance(filename, str) or not filename.strip() or Path(filename).name != filename or filename == "..":
            errors.append(f"{relative}: invalid filename")
        else:
            filenames.append((path.parent.relative_to(root) / filename).as_posix())
        if side not in VALID_SIDES:
            errors.append(f"{relative}: invalid side {side!r}")
        else:
            sides[side] += 1

        download = metadata.get("download", {})
        if not download.get("hash-format") or not download.get("hash"):
            errors.append(f"{relative}: incomplete download hash")

        key = project_key(metadata)
        if key is None or key.endswith(":None"):
            errors.append(f"{relative}: missing update provider ID or pinned download URL")
        else:
            projects.append(key)

    for filename, count in sorted(Counter(filenames).items()):
        if count > 1:
            errors.append(f"duplicate output filename ({count}): {filename}")
    for project, count in sorted(Counter(projects).items()):
        if count > 1:
            errors.append(f"duplicate provider project ({count}): {project}")

    if bcc_config_path.is_file():
        bcc_general = load_toml(bcc_config_path).get("general", {})
        expected_bcc = {
            "modpackName": pack.get("name"),
            "modpackVersion": pack.get("version"),
        }
        for key, expected in expected_bcc.items():
            if bcc_general.get(key) != expected:
                errors.append(
                    f"{bcc_config_path.relative_to(root)}: {key} must match pack.toml "
                    f"({bcc_general.get(key)!r} != {expected!r})"
                )

    for error in errors:
        print(f"error: {error}", file=sys.stderr)

    print(
        f"metadata={len(metadata_paths)} indexed_runtime={len(all_records)} "
        f"projects={len(projects)} sides={dict(sorted(sides.items()))} errors={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
