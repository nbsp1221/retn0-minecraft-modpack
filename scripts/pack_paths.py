"""Resolve explicit pack roots in the repository's managed layouts."""

from __future__ import annotations

import argparse
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKS_ROOT = (REPO_ROOT / "packs").resolve()
STACKS_ROOT = (REPO_ROOT / "stacks").resolve()


def _uses_managed_layout(candidate: Path) -> bool:
    legacy_pack = candidate.parent == PACKS_ROOT
    stack_pack = candidate.name == "pack" and candidate.parent.parent == STACKS_ROOT
    return legacy_pack or stack_pack


def pack_root(value: str) -> Path:
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = REPO_ROOT / candidate
    candidate = candidate.resolve()
    if not _uses_managed_layout(candidate):
        raise argparse.ArgumentTypeError(
            "pack root must use packs/<compatibility-line> or stacks/<stack-name>/pack"
        )
    if not (candidate / "pack.toml").is_file():
        raise argparse.ArgumentTypeError(f"pack.toml not found under {candidate}")
    return candidate
