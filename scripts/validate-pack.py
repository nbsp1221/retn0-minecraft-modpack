#!/usr/bin/env python3
"""Validate packwiz metadata invariants that packwiz itself does not report."""

from __future__ import annotations

import hashlib
import sys
import tomllib
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODS_DIR = ROOT / "mods"
INDEX_PATH = ROOT / "index.toml"
BCC_CONFIG_PATH = ROOT / "config" / "bcc-common.toml"
VALID_SIDES = {"both", "client", "server"}
RUNTIME_DIRS = ("mods", "kubejs", "config", "defaultconfigs")
RUNTIME_FILES = ("options.txt", "servers.dat")


def load_toml(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def project_key(metadata: dict) -> str | None:
    update = metadata.get("update", {})
    if "curseforge" in update:
        return f"curseforge:{update['curseforge'].get('project-id')}"
    if "modrinth" in update:
        return f"modrinth:{update['modrinth'].get('mod-id')}"
    return None


def main() -> int:
    errors: list[str] = []
    pack = load_toml(ROOT / "pack.toml")
    metadata_paths = sorted(MODS_DIR.glob("*.pw.toml"))
    index = load_toml(INDEX_PATH)
    all_records = {record["file"]: record for record in index.get("files", [])}
    index_records = {
        path: record
        for path, record in all_records.items()
        if record.get("metafile") is True and record.get("file", "").startswith("mods/")
    }

    expected_paths = {path.relative_to(ROOT).as_posix() for path in metadata_paths}
    actual_paths = set(index_records)
    for missing in sorted(expected_paths - actual_paths):
        errors.append(f"metadata missing from index: {missing}")
    for stale in sorted(actual_paths - expected_paths):
        errors.append(f"index references missing metadata: {stale}")

    expected_runtime_paths = {
        path.relative_to(ROOT).as_posix()
        for directory in RUNTIME_DIRS
        if (ROOT / directory).is_dir()
        for path in (ROOT / directory).rglob("*")
        if path.is_file()
    }
    expected_runtime_paths.update(
        relative for relative in RUNTIME_FILES if (ROOT / relative).is_file()
    )
    indexed_runtime_paths = {
        path
        for path in all_records
        if path.partition("/")[0] in RUNTIME_DIRS or path in RUNTIME_FILES
    }
    for missing in sorted(expected_runtime_paths - indexed_runtime_paths):
        errors.append(f"runtime file missing from index: {missing}")
    for stale in sorted(indexed_runtime_paths - expected_runtime_paths):
        errors.append(f"index references missing runtime file: {stale}")

    hash_name = index.get("hash-format")
    for relative, record in sorted(all_records.items()):
        path = ROOT / relative
        if not path.is_file():
            continue
        try:
            digest = hashlib.new(hash_name, path.read_bytes()).hexdigest()
        except (TypeError, ValueError):
            errors.append(f"index uses unsupported hash format: {hash_name!r}")
            break
        if record.get("hash") != digest:
            errors.append(f"{relative}: stale index hash; run packwiz refresh")

    filenames: list[str] = []
    projects: list[str] = []
    sides: Counter[str] = Counter()

    for path in metadata_paths:
        relative = path.relative_to(ROOT).as_posix()
        metadata = load_toml(path)
        name = metadata.get("name")
        filename = metadata.get("filename")
        side = metadata.get("side")

        if not isinstance(name, str) or not name.strip():
            errors.append(f"{relative}: missing name")
        if not isinstance(filename, str) or not filename.strip():
            errors.append(f"{relative}: missing filename")
        else:
            filenames.append(filename)
        if side not in VALID_SIDES:
            errors.append(f"{relative}: invalid side {side!r}")
        else:
            sides[side] += 1

        download = metadata.get("download", {})
        if not download.get("hash-format") or not download.get("hash"):
            errors.append(f"{relative}: incomplete download hash")

        key = project_key(metadata)
        if key is None or key.endswith(":None"):
            errors.append(f"{relative}: missing supported update provider project ID")
        else:
            projects.append(key)

    for filename, count in sorted(Counter(filenames).items()):
        if count > 1:
            errors.append(f"duplicate output filename ({count}): {filename}")
    for project, count in sorted(Counter(projects).items()):
        if count > 1:
            errors.append(f"duplicate provider project ({count}): {project}")

    if BCC_CONFIG_PATH.is_file():
        bcc_general = load_toml(BCC_CONFIG_PATH).get("general", {})
        expected_bcc = {
            "modpackName": pack.get("name"),
            "modpackVersion": pack.get("version"),
        }
        for key, expected in expected_bcc.items():
            if bcc_general.get(key) != expected:
                errors.append(
                    f"{BCC_CONFIG_PATH.relative_to(ROOT)}: {key} must match pack.toml "
                    f"({bcc_general.get(key)!r} != {expected!r})"
                )

    for error in errors:
        print(f"error: {error}", file=sys.stderr)

    print(
        f"metadata={len(metadata_paths)} indexed_runtime={len(indexed_runtime_paths)} "
        f"projects={len(projects)} sides={dict(sorted(sides.items()))} errors={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
