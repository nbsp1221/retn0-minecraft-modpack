"""Resolve explicit pack and server roots in the repository's managed layouts."""

from __future__ import annotations

import argparse
import tomllib
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKS_ROOT = (REPO_ROOT / "packs").resolve()
STACKS_ROOT = (REPO_ROOT / "stacks").resolve()


def _uses_managed_pack_layout(candidate: Path) -> bool:
    legacy_pack = candidate.parent == PACKS_ROOT
    stack_pack = candidate.name == "pack" and candidate.parent.parent == STACKS_ROOT
    return legacy_pack or stack_pack


def pack_root(value: str) -> Path:
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = REPO_ROOT / candidate
    candidate = candidate.resolve()
    if not _uses_managed_pack_layout(candidate):
        raise argparse.ArgumentTypeError(
            "pack root must use packs/<compatibility-line> or stacks/<stack-name>/pack"
        )
    if not (candidate / "pack.toml").is_file():
        raise argparse.ArgumentTypeError(f"pack.toml not found under {candidate}")
    return candidate


def server_root(value: str) -> Path:
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = REPO_ROOT / candidate
    candidate = candidate.resolve()
    if candidate.name != "server" or candidate.parent.parent != STACKS_ROOT:
        raise argparse.ArgumentTypeError(
            "server root must use stacks/<stack-name>/server"
        )
    if not (candidate / "compose.yaml").is_file():
        raise argparse.ArgumentTypeError(f"compose.yaml not found under {candidate}")
    return candidate


def require_stack_pair(pack: Path, server: Path) -> None:
    expected_pack = (server.parent / "pack").resolve()
    if pack.resolve() != expected_pack:
        raise argparse.ArgumentTypeError(
            f"pack root {pack} is not the sibling pack for server root {server}"
        )


def pack_has_curseforge_project(pack: Path, project_id: int) -> bool:
    for metadata in (pack / "mods").glob("*.pw.toml"):
        with metadata.open("rb") as handle:
            update = tomllib.load(handle).get("update", {})
        curseforge = update.get("curseforge", {})
        if curseforge.get("project-id") == project_id:
            return True
    return False
