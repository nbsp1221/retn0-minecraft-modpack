#!/usr/bin/env python3
"""Generate and validate the client defaults shipped by the modpack."""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

import tomllib

sys.dont_write_bytecode = True

from pack_paths import pack_root


SUPPORTED_MINECRAFT = "1.21.1"
OPTIONS_VERSION = 3955
SERVER_NAME = "retn0 Minecraft Modpack"
SERVER_ADDRESS = "minecraft.retn0.dev"


def expected_options() -> bytes:
    return (
        f"version:{OPTIONS_VERSION}\n"
        "key_key.chat:key.keyboard.enter\n"
    ).encode("utf-8")


def nbt_name(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return struct.pack(">H", len(encoded)) + encoded


def nbt_string(name: str, value: str) -> bytes:
    return b"\x08" + nbt_name(name) + nbt_name(value)


def expected_servers() -> bytes:
    entry = (
        b"\x01" + nbt_name("hidden") + b"\x00"
        + nbt_string("ip", SERVER_ADDRESS)
        + nbt_string("name", SERVER_NAME)
        + b"\x00"
    )
    return (
        b"\x0a\x00\x00"
        + b"\x09" + nbt_name("servers") + b"\x0a" + struct.pack(">I", 1)
        + entry
        + b"\x00"
    )


def expected_client_defaults() -> dict[str, bytes]:
    return {
        "options.txt": expected_options(),
        "servers.dat": expected_servers(),
    }


def validate_supported_pack(root: Path, errors: list[str]) -> None:
    try:
        with (root / "pack.toml").open("rb") as handle:
            minecraft = tomllib.load(handle).get("versions", {}).get("minecraft")
    except (OSError, tomllib.TOMLDecodeError) as exc:
        errors.append(f"pack.toml: {exc}")
        return
    if minecraft != SUPPORTED_MINECRAFT:
        errors.append(
            f"client defaults generator supports Minecraft {SUPPORTED_MINECRAFT}, got {minecraft!r}"
        )


def validate_client_defaults(root: Path, errors: list[str]) -> int:
    validate_supported_pack(root, errors)
    expected = expected_client_defaults()
    for relative, content in expected.items():
        path = root / relative
        try:
            actual = path.read_bytes()
        except OSError as exc:
            errors.append(f"{relative}: {exc}")
            continue
        if actual != content:
            errors.append(f"{relative}: does not match scripts/client_defaults.py")
    return len(expected)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=pack_root, help="pack root under packs/")
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate existing files instead of generating them",
    )
    args = parser.parse_args()

    if args.check:
        errors: list[str] = []
        validate_client_defaults(args.pack, errors)
        for error in errors:
            print(f"error: {error}")
        return 1 if errors else 0

    errors: list[str] = []
    validate_supported_pack(args.pack, errors)
    if errors:
        for error in errors:
            print(f"error: {error}")
        return 1
    for relative, content in expected_client_defaults().items():
        (args.pack / relative).write_bytes(content)
        print(f"generated {relative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
