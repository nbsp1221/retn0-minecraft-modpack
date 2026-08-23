#!/usr/bin/env python3
"""Validate authored KubeJS and FTB Quests content before runtime loading."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
KUBEJS = ROOT / "kubejs"
QUESTS = ROOT / "config" / "ftbquests" / "quests"
CUSTOM_ITEM_PATTERN = re.compile(r"event\.create\(['\"]([a-z0-9_./-]+)['\"]")
SNBT_ID_PATTERN = re.compile(r'\bid:\s*"([0-9A-F]{16})"')
SNBT_DEPENDENCIES_PATTERN = re.compile(r'\bdependencies:\s*\[([^]]*)\]')
SNBT_REFERENCE_PATTERN = re.compile(r'"([0-9A-F]{16})"')
LANG_KEY_PATTERN = re.compile(r'^\s*([^\s].*?):', re.MULTILINE)


def load_json(path: Path, errors: list[str]) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path.relative_to(ROOT)}: {exc}")
        return {}
    if not isinstance(value, dict):
        errors.append(f"{path.relative_to(ROOT)}: root must be an object")
        return {}
    return value


def validate_javascript(errors: list[str]) -> list[Path]:
    scripts = sorted(KUBEJS.glob("*_scripts/**/*.js"))
    for path in scripts:
        result = subprocess.run(
            ["node", "--check", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            errors.append(f"{path.relative_to(ROOT)}: {result.stderr.strip()}")
    return scripts


def validate_kubejs_languages(scripts: list[Path], errors: list[str]) -> int:
    lang_dir = KUBEJS / "assets" / "kubejs" / "lang"
    english = load_json(lang_dir / "en_us.json", errors)
    korean = load_json(lang_dir / "ko_kr.json", errors)
    if set(english) != set(korean):
        for key in sorted(set(english) - set(korean)):
            errors.append(f"Korean KubeJS translation missing: {key}")
        for key in sorted(set(korean) - set(english)):
            errors.append(f"English KubeJS translation missing: {key}")

    source = "\n".join(path.read_text(encoding="utf-8") for path in scripts)
    custom_items = sorted(set(CUSTOM_ITEM_PATTERN.findall(source)))
    for item_id in custom_items:
        key = f"item.kubejs.{item_id}"
        if key not in english:
            errors.append(f"custom item translation missing: {key}")
    return len(custom_items)


def validate_quests(errors: list[str]) -> tuple[int, int]:
    if not QUESTS.is_dir():
        return 0, 0

    content_files = sorted(QUESTS.glob("chapters/*.snbt"))
    all_text = "\n".join(path.read_text(encoding="utf-8") for path in content_files)
    ids = SNBT_ID_PATTERN.findall(all_text)
    for value, count in sorted(Counter(ids).items()):
        if count > 1:
            errors.append(f"duplicate FTB Quests ID ({count}): {value}")

    known_ids = set(ids)
    for block in SNBT_DEPENDENCIES_PATTERN.findall(all_text):
        for target in SNBT_REFERENCE_PATTERN.findall(block):
            if target not in known_ids:
                errors.append(f"unknown FTB Quests dependency: {target}")

    for relative in ("chapter.snbt", "chapter_group.snbt"):
        en_path = QUESTS / "lang" / "en_us" / relative
        ko_path = QUESTS / "lang" / "ko_kr" / relative
        if not en_path.exists() and not ko_path.exists():
            continue
        en_keys = set(LANG_KEY_PATTERN.findall(en_path.read_text(encoding="utf-8")))
        ko_keys = set(LANG_KEY_PATTERN.findall(ko_path.read_text(encoding="utf-8")))
        for key in sorted(en_keys - ko_keys):
            errors.append(f"Korean quest translation missing in {relative}: {key}")
        for key in sorted(ko_keys - en_keys):
            errors.append(f"English quest translation missing in {relative}: {key}")

    return len(content_files), len(ids)


def main() -> int:
    errors: list[str] = []
    scripts = validate_javascript(errors)
    custom_items = validate_kubejs_languages(scripts, errors)
    chapters, quest_ids = validate_quests(errors)

    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(
        f"scripts={len(scripts)} custom_items={custom_items} "
        f"chapters={chapters} quest_ids={quest_ids} errors={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
