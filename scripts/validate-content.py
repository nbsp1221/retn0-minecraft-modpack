#!/usr/bin/env python3
"""Validate authored client defaults, KubeJS, and FTB Quests content."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

from client_defaults import validate_client_defaults
from pack_paths import pack_root


CUSTOM_ITEM_PATTERN = re.compile(r"event\.create\(['\"]([a-z0-9_./-]+)['\"]")
SNBT_ID_PATTERN = re.compile(r'\bid:\s*"([0-9A-F]{16})"')
SNBT_DEPENDENCIES_PATTERN = re.compile(r'\bdependencies:\s*\[([^]]*)\]')
SNBT_REFERENCE_PATTERN = re.compile(r'"([0-9A-F]{16})"')
LANG_KEY_PATTERN = re.compile(r'^\s*([^\s].*?):', re.MULTILINE)


def load_json(root: Path, path: Path, errors: list[str]) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path.relative_to(root)}: {exc}")
        return {}
    if not isinstance(value, dict):
        errors.append(f"{path.relative_to(root)}: root must be an object")
        return {}
    return value


def validate_javascript(root: Path, errors: list[str]) -> list[Path]:
    scripts = sorted((root / "kubejs").glob("*_scripts/**/*.js"))
    for path in scripts:
        result = subprocess.run(
            ["node", "--check", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            errors.append(f"{path.relative_to(root)}: {result.stderr.strip()}")
    return scripts


def validate_kubejs_languages(root: Path, scripts: list[Path], errors: list[str]) -> int:
    lang_dir = root / "kubejs" / "assets" / "kubejs" / "lang"
    english = load_json(root, lang_dir / "en_us.json", errors)
    korean = load_json(root, lang_dir / "ko_kr.json", errors)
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


def validate_quest_languages(quests: Path, quest_ids: set[str], errors: list[str]) -> None:
    lang_root = quests / "lang"
    en_root = lang_root / "en_us"
    ko_root = lang_root / "ko_kr"
    en_files = {path.relative_to(en_root) for path in en_root.rglob("*.snbt")}
    ko_files = {path.relative_to(ko_root) for path in ko_root.rglob("*.snbt")}

    for relative in sorted(en_files - ko_files):
        errors.append(f"Korean quest language file missing: {relative}")
    for relative in sorted(ko_files - en_files):
        errors.append(f"English quest language file missing: {relative}")

    english_keys: set[str] = set()
    korean_keys: set[str] = set()
    for relative in sorted(en_files & ko_files):
        en_keys = set(LANG_KEY_PATTERN.findall((en_root / relative).read_text(encoding="utf-8")))
        ko_keys = set(LANG_KEY_PATTERN.findall((ko_root / relative).read_text(encoding="utf-8")))
        english_keys.update(en_keys)
        korean_keys.update(ko_keys)
        for key in sorted(en_keys - ko_keys):
            errors.append(f"Korean quest translation missing in {relative}: {key}")
        for key in sorted(ko_keys - en_keys):
            errors.append(f"English quest translation missing in {relative}: {key}")

    for quest_id in sorted(quest_ids):
        for suffix in ("title", "quest_desc"):
            key = f"quest.{quest_id}.{suffix}"
            if key not in english_keys:
                errors.append(f"English quest translation missing: {key}")
            if key not in korean_keys:
                errors.append(f"Korean quest translation missing: {key}")


def validate_quests(root: Path, errors: list[str]) -> tuple[int, int]:
    quests = root / "config" / "ftbquests" / "quests"
    if not quests.is_dir():
        return 0, 0

    content_files = sorted(quests.glob("chapters/*.snbt"))
    all_text = "\n".join(path.read_text(encoding="utf-8") for path in content_files)
    ids = SNBT_ID_PATTERN.findall(all_text)
    for value, count in sorted(Counter(ids).items()):
        if count > 1:
            errors.append(f"duplicate FTB Quests ID ({count}): {value}")

    quest_ids = {value for value in ids if value.startswith("C")}
    dependency_graph: dict[str, set[str]] = {value: set() for value in quest_ids}
    for path in content_files:
        text = path.read_text(encoding="utf-8")
        quest_blocks = re.split(r"(?=\n\s*\{\n\s*x:)", text)
        for block in quest_blocks:
            block_ids = SNBT_ID_PATTERN.findall(block)
            if not block_ids or not block_ids[0].startswith("C"):
                continue
            quest_id = block_ids[0]
            for dependency_block in SNBT_DEPENDENCIES_PATTERN.findall(block):
                for target in SNBT_REFERENCE_PATTERN.findall(dependency_block):
                    if target not in quest_ids:
                        errors.append(f"unknown FTB Quests dependency: {quest_id} -> {target}")
                    else:
                        dependency_graph[quest_id].add(target)

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(quest_id: str, path: list[str]) -> None:
        if quest_id in visiting:
            cycle_start = path.index(quest_id)
            errors.append(f"cyclic FTB Quests dependency: {' -> '.join(path[cycle_start:] + [quest_id])}")
            return
        if quest_id in visited:
            return
        visiting.add(quest_id)
        path.append(quest_id)
        for dependency in sorted(dependency_graph[quest_id]):
            visit(dependency, path)
        path.pop()
        visiting.remove(quest_id)
        visited.add(quest_id)

    for quest_id in sorted(quest_ids):
        visit(quest_id, [])

    validate_quest_languages(quests, quest_ids, errors)

    return len(content_files), len(ids)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=pack_root, help="pack root under packs/")
    args = parser.parse_args()

    errors: list[str] = []
    default_paths = (args.pack / "options.txt", args.pack / "servers.dat")
    client_defaults = (
        validate_client_defaults(args.pack, errors)
        if any(path.exists() for path in default_paths)
        else 0
    )
    scripts = validate_javascript(args.pack, errors)
    custom_items = (
        validate_kubejs_languages(args.pack, scripts, errors)
        if (args.pack / "kubejs").is_dir()
        else 0
    )
    chapters, quest_ids = validate_quests(args.pack, errors)

    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(
        f"client_defaults={client_defaults} scripts={len(scripts)} custom_items={custom_items} "
        f"chapters={chapters} quest_ids={quest_ids} errors={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
