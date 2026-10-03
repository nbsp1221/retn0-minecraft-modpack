#!/usr/bin/env python3
"""Validate a packwiz Modrinth export against exact pack contents and sides."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tomllib
import zipfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

from pack_paths import pack_root

ARTIFACT_DIRS = ("mods", "resourcepacks", "shaderpacks")


def expected_artifacts(root: Path) -> dict[str, str]:
    artifacts: dict[str, str] = {}
    metadata_paths = sorted(
        path
        for directory in ARTIFACT_DIRS
        for path in (root / directory).glob("*.pw.toml")
    )
    for path in metadata_paths:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        filename = data.get("filename")
        side = data.get("side")
        if not isinstance(filename, str) or side not in {"both", "client", "server"}:
            raise ValueError(f"invalid artifact record: {path.relative_to(root)}")
        output = f"{path.parent.name}/{filename}"
        if output in artifacts:
            raise ValueError(f"duplicate artifact output: {output}")
        artifacts[output] = side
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

    def add(path: str, side: str, source: str) -> None:
        if path in exported:
            errors.append(f"artifact exported more than once: {path} ({source})")
        else:
            exported[path] = side

    for entry in manifest.get("files", []):
        path = entry.get("path", "")
        directory, separator, filename = path.partition("/") if isinstance(path, str) else ("", "", "")
        if not separator or directory not in ARTIFACT_DIRS or not filename or "/" in filename:
            errors.append(f"unexpected manifest artifact path: {path!r}")
            continue
        try:
            side = manifest_side(entry)
        except ValueError as exc:
            errors.append(f"{path}: {exc}")
            continue
        add(path, side, "manifest")

    prefixes = {
        f"{override}/{directory}/": side
        for override, side in (
            ("overrides", "both"),
            ("client-overrides", "client"),
            ("server-overrides", "server"),
        )
        for directory in ARTIFACT_DIRS
    }
    for name in archive.namelist():
        for prefix, side in prefixes.items():
            if name.startswith(prefix) and name != prefix and "/" not in name[len(prefix):]:
                directory = prefix.rstrip("/").rsplit("/", 1)[-1]
                add(f"{directory}/{name[len(prefix):]}", side, prefix.rstrip("/"))
                break

    return exported


def validate_overrides(root: Path, archive: zipfile.ZipFile, errors: list[str]) -> int:
    index = tomllib.loads((root / "index.toml").read_text(encoding="utf-8"))
    count = 0
    for record in index.get("files", []):
        if record.get("metafile") is True:
            continue
        relative = record.get("file")
        if not isinstance(relative, str) or not relative:
            errors.append(f"invalid ordinary index record: {record!r}")
            continue
        count += 1
        archive_path = f"overrides/{relative}"
        try:
            exported_content = archive.read(archive_path)
        except KeyError:
            errors.append(f"override missing from export: {archive_path}")
            continue
        source = root / relative
        if exported_content != source.read_bytes():
            errors.append(f"override differs in export: {archive_path}")
    return count


def validate_artifact_hashes(root: Path, archive: zipfile.ZipFile, errors: list[str]) -> None:
    """Bind named artifacts to pack metadata, including embedded CurseForge JARs."""
    try:
        manifest = json.loads(archive.read("modrinth.index.json"))
    except (KeyError, json.JSONDecodeError) as exc:
        errors.append(f"invalid manifest for artifact hash verification: {exc}")
        return
    entries = {entry.get("path"): entry for entry in manifest.get("files", [])}
    prefixes = {"both": "overrides", "client": "client-overrides", "server": "server-overrides"}
    for directory in ARTIFACT_DIRS:
        for metadata in sorted((root / directory).glob("*.pw.toml")):
            record = tomllib.loads(metadata.read_text(encoding="utf-8"))
            artifact = f"{directory}/{record['filename']}"
            download = record.get("download", {})
            algorithm = download.get("hash-format")
            expected = download.get("hash")
            if algorithm not in {"sha1", "sha256", "sha512", "md5"} or not isinstance(expected, str):
                errors.append(f"cannot verify artifact hash: {artifact} ({algorithm!r})")
                continue
            if not re.fullmatch(r"[0-9a-fA-F]{" + str(hashlib.new(algorithm).digest_size * 2) + "}", expected):
                errors.append(f"invalid expected artifact hash: {artifact} ({algorithm})")
                continue
            if artifact in entries:
                actual = entries[artifact].get("hashes", {}).get(algorithm)
                if not isinstance(actual, str) or actual.lower() != expected.lower():
                    errors.append(f"manifest artifact hash differs from pack: {artifact} ({algorithm})")
                continue
            member = f"{prefixes[record['side']]}/{artifact}"
            try:
                digest = hashlib.new(algorithm)
                with archive.open(member) as source:
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest() != expected.lower():
                    errors.append(f"embedded artifact hash differs from pack: {artifact} ({algorithm})")
            except KeyError:
                errors.append(f"artifact missing for hash verification: {member}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=pack_root, help="managed pack root")
    parser.add_argument("archive", type=Path, help="path to a .mrpack file")
    args = parser.parse_args()

    errors: list[str] = []
    override_count = 0
    try:
        expected = expected_artifacts(args.pack)
        with zipfile.ZipFile(args.archive) as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                errors.append(f"corrupt archive member: {bad_member}")
            exported = exported_artifacts(args.pack, archive, errors)
            override_count = validate_overrides(args.pack, archive, errors)
            validate_artifact_hashes(args.pack, archive, errors)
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
        f"overrides={override_count} "
        f"sides={dict(expected_sides)} client={client_count} server={server_count} "
        f"errors={len(errors)}"
    )
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
