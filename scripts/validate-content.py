#!/usr/bin/env python3
"""Validate authored KubeJS and FTB Quests content."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

from pack_paths import pack_root  # noqa: E402


CUSTOM_ITEM_PATTERN = re.compile(r"event\.create\(['\"]([a-z0-9_./-]+)['\"]")
KUBEJS_RESOURCE_PATTERN = re.compile(r"['\"]kubejs:([a-z0-9_./-]+)['\"]")
REPOSITORY = Path(__file__).resolve().parents[1]
QUEST_TOOL = (
    REPOSITORY
    / ".agents"
    / "skills"
    / "develop-modpack-quests"
    / "scripts"
    / "quest_tool.py"
)
QUEST_DESIGN_VALIDATOR = (
    REPOSITORY
    / ".agents"
    / "skills"
    / "develop-modpack-quests"
    / "scripts"
    / "validate_design.py"
)
METALLURGY_TOOL = REPOSITORY / "scripts" / "sync-metallurgy-contract.py"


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


def validate_kubejs_languages(
    root: Path, scripts: list[Path], errors: list[str]
) -> set[str]:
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
    return set(custom_items)


def validate_quest_kubejs_resources(
    root: Path, custom_items: set[str], errors: list[str]
) -> None:
    quests = root / "config" / "ftbquests" / "quests"
    if not quests.is_dir():
        return
    quest_source = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(quests.rglob("*.snbt"))
    )
    referenced_items = set(KUBEJS_RESOURCE_PATTERN.findall(quest_source))
    for item_id in sorted(referenced_items - custom_items):
        errors.append(f"quest references undefined KubeJS item: kubejs:{item_id}")


def validate_process_supplements(root: Path, errors: list[str]) -> int:
    paths = sorted((root / "sources" / "processes").glob("*.supplement.json"))
    process_ids: set[str] = set()
    for path in paths:
        document = load_json(root, path, errors)
        evidence = document.get("evidence", {})
        processes = document.get("processes", [])
        if document.get("schema") != 1:
            errors.append(f"{path.relative_to(root)}: schema must be 1")
        if not isinstance(evidence, dict) or not evidence:
            errors.append(f"{path.relative_to(root)}: evidence must be a non-empty object")
            evidence = {}
        if not isinstance(processes, list) or not processes:
            errors.append(f"{path.relative_to(root)}: processes must be a non-empty array")
            continue
        for evidence_id, record in evidence.items():
            if not isinstance(record, dict) or record.get("id") != evidence_id:
                errors.append(
                    f"{path.relative_to(root)}: malformed evidence record {evidence_id!r}"
                )
                continue
            source = record.get("path")
            if not isinstance(source, str) or not (root / source).is_file():
                errors.append(
                    f"{path.relative_to(root)}: evidence path does not exist: {source!r}"
                )
        for process in processes:
            if not isinstance(process, dict) or not isinstance(process.get("id"), str):
                errors.append(f"{path.relative_to(root)}: process is missing an ID")
                continue
            process_id = process["id"]
            if process_id in process_ids:
                errors.append(f"duplicate process supplement ID: {process_id}")
            process_ids.add(process_id)
            missing = set(process.get("evidence", [])) - set(evidence)
            if missing:
                errors.append(
                    f"{path.relative_to(root)}: {process_id} references missing evidence: "
                    + ", ".join(sorted(missing))
                )
            for field in ("in", "catalyst", "out"):
                if not isinstance(process.get(field), dict):
                    errors.append(
                        f"{path.relative_to(root)}: {process_id}.{field} must be an object"
                    )
    return len(paths)


def validate_progression_contracts(root: Path, errors: list[str]) -> int:
    source = root / "sources" / "progression" / "metallurgy.yaml"
    if not source.is_file():
        return 0
    result = subprocess.run(
        [
            "uv",
            "run",
            "python",
            str(METALLURGY_TOOL),
            "--check",
            "--pack",
            str(root),
            "--allow-missing-output",
        ],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        errors.append(f"metallurgy contract validation failed: {detail}")
    return 1


def quest_tool(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["uv", "run", "python", str(QUEST_TOOL), *arguments],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=False,
    )


def record_quest_tool_failure(
    label: str, result: subprocess.CompletedProcess[str], errors: list[str]
) -> None:
    if result.returncode == 0:
        return
    detail = (
        result.stderr.strip() or result.stdout.strip() or f"exit {result.returncode}"
    )
    errors.append(f"{label}: {detail}")


def tree_hashes(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def validate_quest_sources(root: Path, quests: Path, errors: list[str]) -> int:
    sources = sorted((root / "sources" / "ftbquests" / "chapters").glob("*.yaml"))
    current = tree_hashes(quests)
    for source in sources:
        design = root / "sources" / "ftbquests" / "designs" / source.name
        if design.is_file() and "platform-independent-modpack-quest-design" in design.read_text(
            encoding="utf-8"
        ):
            alignment = subprocess.run(
                [
                    "uv",
                    "run",
                    "python",
                    str(QUEST_DESIGN_VALIDATOR),
                    str(design),
                    "--implementation",
                    str(source),
                ],
                cwd=REPOSITORY,
                capture_output=True,
                text=True,
                check=False,
            )
            record_quest_tool_failure(
                f"quest design alignment failed ({source.relative_to(root)})",
                alignment,
                errors,
            )
        with tempfile.TemporaryDirectory(prefix="retn0-ftbq-source-") as parent:
            output = Path(parent) / "quests"
            result = quest_tool(
                "compile",
                str(source),
                "--base",
                str(quests),
                "--output",
                str(output),
            )
            if result.returncode:
                record_quest_tool_failure(
                    f"quest source compile failed ({source.relative_to(root)})",
                    result,
                    errors,
                )
                continue
            staged = tree_hashes(output)
            changed = sorted(
                relative
                for relative in set(current) | set(staged)
                if current.get(relative) != staged.get(relative)
            )
            if changed:
                errors.append(
                    f"quest source differs from installed SNBT ({source.relative_to(root)}): "
                    + ", ".join(changed)
                )
    return len(sources)


def validate_quests(root: Path, errors: list[str]) -> tuple[int, int, int]:
    quests = root / "config" / "ftbquests" / "quests"
    if not quests.is_dir():
        return 0, 0, 0
    if not QUEST_TOOL.is_file():
        errors.append(f"FTB Quests tool missing: {QUEST_TOOL.relative_to(REPOSITORY)}")
        return 0, 0, 0

    validation = quest_tool(
        "validate",
        str(quests),
        "--require-locale",
        "en_us",
        "--require-locale",
        "ko_kr",
        "--localization-layout",
        "flat",
    )
    record_quest_tool_failure("FTB Quests validation failed", validation, errors)
    try:
        summary = json.loads(validation.stdout)
    except json.JSONDecodeError:
        summary = {}
        errors.append("FTB Quests validator did not emit a JSON summary")

    roundtrip = quest_tool("roundtrip", str(quests))
    record_quest_tool_failure("FTB Quests typed round-trip failed", roundtrip, errors)
    source_count = validate_quest_sources(root, quests, errors)
    return int(summary.get("chapters", 0)), int(summary.get("quests", 0)), source_count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=pack_root, help="managed pack root")
    args = parser.parse_args()

    errors: list[str] = []
    scripts = validate_javascript(args.pack, errors)
    custom_items = (
        validate_kubejs_languages(args.pack, scripts, errors)
        if (args.pack / "kubejs").is_dir()
        else set()
    )
    validate_quest_kubejs_resources(args.pack, custom_items, errors)
    process_supplements = validate_process_supplements(args.pack, errors)
    progression_contracts = validate_progression_contracts(args.pack, errors)
    chapters, quests, quest_sources = validate_quests(args.pack, errors)

    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(
        f"scripts={len(scripts)} custom_items={len(custom_items)} "
        f"process_supplements={process_supplements} "
        f"progression_contracts={progression_contracts} chapters={chapters} quests={quests} "
        f"quest_sources={quest_sources} errors={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
