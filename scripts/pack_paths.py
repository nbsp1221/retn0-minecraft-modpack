"""Resolve explicit pack roots inside the repository's packs directory."""

from __future__ import annotations

import argparse
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKS_ROOT = (REPO_ROOT / "packs").resolve()


def pack_root(value: str) -> Path:
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = REPO_ROOT / candidate
    candidate = candidate.resolve()
    try:
        candidate.relative_to(PACKS_ROOT)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("pack root must be inside the repository's packs directory") from exc
    if not (candidate / "pack.toml").is_file():
        raise argparse.ArgumentTypeError(f"pack.toml not found under {candidate}")
    return candidate
