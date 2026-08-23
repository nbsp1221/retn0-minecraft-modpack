#!/usr/bin/env python3
"""Validate a packwiz Modrinth export against exact pack artifact sides."""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
import zipfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

from pack_paths import pack_root


def expected_artifacts(root: Path) -> dict[str, str]:
    artifacts: dict[str, str] = {}
    for path in sorted((root / "mods").glob("*.pw.toml")):
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        filename = data.get("filename")
        side = data.get("side")
        if not isinstance(filename, str) or side not in {"both", "client", "server"}:
            raise ValueError(f"invalid artifact record: {path.relative_to(root)}")
        if filename in artifacts:
            raise ValueError(f"duplicate artifact output: {filename}")
        artifacts[filename] = side
    return artifacts


def manifest_side(entry: dict) -> str:
    environment = entry.get("env", {})
    client = environment.get("client")
    server = environment.get("server")
    if client == "required" and server == "required":
        return "both"
    if client == "required" and server == "unsupported":
        return "client"
    if client == "unsupported" and server == "required":
        return "server"
    raise ValueError(f"unsupported manifest environment: {environment}")


def exported_artifacts(root: Path, archive: zipfile.ZipFile, errors: list[str]) -> dict[str, str]:
    try:
        manifest = json.loads(archive.read("modrinth.index.json"))
    except (KeyError, json.JSONDecodeError) as exc:
        errors.append(f"invalid modrinth.index.json: {exc}")
        return {}

    pack = tomllib.loads((root / "pack.toml").read_text(encoding="utf-8"))
    dependencies = manifest.get("dependencies", {})
    for component, version in pack.get("versions", {}).items():
        if dependencies.get(component) != version:
            errors.append(f"{component} version differs from pack.toml")

    exported: dict[str, str] = {}

    def add(filename: str, side: str, source: str) -> None:
        if filename in exported:
            errors.append(f"artifact exported more than once: {filename} ({source})")
        else:
            exported[filename] = side

    for entry in manifest.get("files", []):
        path = entry.get("path", "")
        if not isinstance(path, str) or not path.startswith("mods/") or "/" in path[5:]:
            errors.append(f"unexpected manifest artifact path: {path!r}")
            continue
        try:
            side = manifest_side(entry)
        except ValueError as exc:
            errors.append(f"{path}: {exc}")
            continue
        add(path[5:], side, "manifest")

    prefixes = {
        "overrides/mods/": "both",
        "client-overrides/mods/": "client",
        "server-overrides/mods/": "server",
    }
    for name in archive.namelist():
        for prefix, side in prefixes.items():
            if name.startswith(prefix) and name != prefix and "/" not in name[len(prefix):]:
                add(name[len(prefix):], side, prefix.rstrip("/"))
                break

    return exported


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=pack_root, help="pack root under packs/")
    parser.add_argument("archive", type=Path, help="path to a .mrpack file")
    args = parser.parse_args()

    errors: list[str] = []
    try:
        expected = expected_artifacts(args.pack)
        with zipfile.ZipFile(args.archive) as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                errors.append(f"corrupt archive member: {bad_member}")
            exported = exported_artifacts(args.pack, archive, errors)
            for relative in ("options.txt", "servers.dat"):
                source = args.pack / relative
                if not source.is_file():
                    continue
                archive_path = f"overrides/{relative}"
                try:
                    exported_content = archive.read(archive_path)
                except KeyError:
                    errors.append(f"client default missing from export: {archive_path}")
                    continue
                if exported_content != source.read_bytes():
                    errors.append(f"client default differs in export: {archive_path}")
    except (OSError, ValueError, zipfile.BadZipFile, tomllib.TOMLDecodeError) as exc:
        errors.append(str(exc))
        expected = {}
        exported = {}

    for filename in sorted(set(expected) - set(exported)):
        errors.append(f"artifact missing from export: {filename}")
    for filename in sorted(set(exported) - set(expected)):
        errors.append(f"unknown artifact in export: {filename}")
    for filename in sorted(set(expected) & set(exported)):
        if expected[filename] != exported[filename]:
            errors.append(
                f"artifact side mismatch: {filename} "
                f"expected={expected[filename]} exported={exported[filename]}"
            )

    expected_sides = Counter(expected.values())
    client_count = expected_sides["both"] + expected_sides["client"]
    server_count = expected_sides["both"] + expected_sides["server"]
    print(
        f"artifacts={len(exported)}/{len(expected)} "
        f"sides={dict(expected_sides)} client={client_count} server={server_count} "
        f"errors={len(errors)}"
    )
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
