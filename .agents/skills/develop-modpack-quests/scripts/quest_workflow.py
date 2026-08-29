#!/usr/bin/env python3
"""Gate staged quest design and emit neutral review evidence."""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import tempfile
from typing import Any

import yaml


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from validate_design import ValidationError as DesignValidationError  # noqa: E402
from validate_design import validate_design  # noqa: E402


STAGES = ("intent", "graph", "tracking", "copy", "layout")
STAGE_FILES = {stage: f"{stage}.yaml" for stage in STAGES}
TERMINAL_STAGE = "ready"
LOCKED = {"approved", "locked"}
PROXY_STRENGTHS = {"exact", "partial", "manual", "untracked"}


class WorkflowError(ValueError):
    pass


def require_mapping(value: object, path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise WorkflowError(f"{path} must be a mapping")
    return value


def require_list(value: object, path: str) -> list[Any]:
    if not isinstance(value, list):
        raise WorkflowError(f"{path} must be a list")
    return value


def require_text(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WorkflowError(f"{path} must be non-empty text")
    return value


def require_fields(value: Mapping[str, Any], fields: list[str], path: str) -> None:
    missing = [field for field in fields if field not in value]
    if missing:
        raise WorkflowError(f"{path} is missing: {', '.join(missing)}")


def require_only_fields(
    value: Mapping[str, Any], fields: set[str], path: str
) -> None:
    extra = sorted(set(value) - fields)
    if extra:
        raise WorkflowError(f"{path} contains fields owned by another stage: {', '.join(extra)}")


def load_yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise WorkflowError(f"missing stage artifact: {path}") from error
    except yaml.YAMLError as error:
        raise WorkflowError(f"invalid YAML in {path}: {error}") from error


def write_yaml(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = yaml.safe_dump(value, sort_keys=False, allow_unicode=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        handle.write(content)
        temporary = Path(handle.name)
    temporary.replace(path)


def stage_path(chapter: Path, stage: str) -> Path:
    return chapter / STAGE_FILES[stage]


def file_hash(path: Path) -> str:
    if not path.is_file():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def upstream_hash(chapter: Path, stage: str) -> str:
    digest = hashlib.sha256()
    for upstream in STAGES[: STAGES.index(stage)]:
        digest.update(upstream.encode("utf-8"))
        digest.update(file_hash(stage_path(chapter, upstream)).encode("ascii"))
    return digest.hexdigest()


def new_manifest(chapter_key: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "artifact": "modpack-quest-workflow",
        "chapter_key": chapter_key,
        "current_stage": "intent",
        "stages": {
            stage: {
                "status": "draft" if stage == "intent" else "missing",
                "hash": None,
                "input_hash": None,
            }
            for stage in STAGES
        },
    }


def load_manifest(chapter: Path) -> dict[str, Any]:
    raw = require_mapping(load_yaml(chapter / "workflow.yaml"), "workflow")
    require_fields(
        raw,
        ["schema_version", "artifact", "chapter_key", "current_stage", "stages"],
        "workflow",
    )
    if raw["schema_version"] != 1 or raw["artifact"] != "modpack-quest-workflow":
        raise WorkflowError("unsupported workflow manifest")
    require_text(raw["chapter_key"], "workflow.chapter_key")
    if raw["current_stage"] not in {*STAGES, TERMINAL_STAGE}:
        raise WorkflowError("workflow.current_stage is invalid")
    records = require_mapping(raw["stages"], "workflow.stages")
    if set(records) != set(STAGES):
        raise WorkflowError("workflow.stages must contain every stage exactly once")
    return dict(raw)


def effective_statuses(chapter: Path, manifest: Mapping[str, Any]) -> dict[str, str]:
    records = require_mapping(manifest["stages"], "workflow.stages")
    result: dict[str, str] = {}
    upstream_stale = False
    for stage in STAGES:
        record = require_mapping(records[stage], f"workflow.stages.{stage}")
        status = record.get("status")
        if status not in {"missing", "draft", "approved", "locked", "stale"}:
            raise WorkflowError(f"workflow.stages.{stage}.status is invalid")
        if status in LOCKED:
            fresh = (
                record.get("hash") == file_hash(stage_path(chapter, stage))
                and record.get("input_hash") == upstream_hash(chapter, stage)
                and not upstream_stale
            )
            effective = status if fresh else "stale"
        else:
            effective = "stale" if upstream_stale and status != "missing" else status
        result[stage] = effective
        upstream_stale = upstream_stale or effective == "stale"
    return result


def require_upstream_locked(
    chapter: Path, manifest: Mapping[str, Any], stage: str
) -> None:
    statuses = effective_statuses(chapter, manifest)
    for upstream in STAGES[: STAGES.index(stage)]:
        if statuses[upstream] not in LOCKED:
            raise WorkflowError(
                f"stage {stage} requires fresh locked upstream stage {upstream}; "
                f"found {statuses[upstream]}"
            )


def validate_common(
    document: object, artifact: str, chapter_key: str, stage: str
) -> Mapping[str, Any]:
    root = require_mapping(document, stage)
    require_fields(root, ["schema_version", "artifact", "chapter_key"], stage)
    if root["schema_version"] != 1 or root["artifact"] != artifact:
        raise WorkflowError(f"{stage} has an unsupported schema or artifact")
    if root["chapter_key"] != chapter_key:
        raise WorkflowError(f"{stage}.chapter_key must match workflow.chapter_key")
    return root


def validate_intent(document: object, chapter_key: str) -> None:
    root = require_mapping(document, "intent")
    require_fields(
        root, ["schema_version", "artifact", "status", "chapter", "approval"], "intent"
    )
    if root["schema_version"] != 1 or root["artifact"] != "modpack-quest-chapter-intent":
        raise WorkflowError("intent has an unsupported schema or artifact")
    chapter = require_mapping(root["chapter"], "intent.chapter")
    if chapter.get("key") != chapter_key:
        raise WorkflowError("intent.chapter.key must match workflow.chapter_key")
    if root["status"] != "approved":
        raise WorkflowError("intent.status must be approved before advancing")
    approval = require_mapping(root["approval"], "intent.approval")
    if not approval.get("source"):
        raise WorkflowError("intent.approval.source must identify the approval")
    unresolved = require_list(
        approval.get("unresolved_material_decisions"),
        "intent.approval.unresolved_material_decisions",
    )
    if unresolved:
        raise WorkflowError("intent has unresolved material decisions")


def graph_document(chapter: Path) -> Mapping[str, Any]:
    return require_mapping(load_yaml(stage_path(chapter, "graph")), "graph")


def graph_quests(chapter: Path) -> dict[str, Mapping[str, Any]]:
    graph = graph_document(chapter)
    quests = require_list(graph.get("quests"), "graph.quests")
    result: dict[str, Mapping[str, Any]] = {}
    for index, value in enumerate(quests):
        quest = require_mapping(value, f"graph.quests[{index}]")
        key = require_text(quest.get("key"), f"graph.quests[{index}].key")
        result[key] = quest
    return result


def keyed_records(value: object, path: str) -> dict[str, Mapping[str, Any]]:
    result: dict[str, Mapping[str, Any]] = {}
    for index, raw in enumerate(require_list(value, path)):
        record = require_mapping(raw, f"{path}[{index}]")
        key = require_text(record.get("key"), f"{path}[{index}].key")
        if key in result:
            raise WorkflowError(f"duplicate key in {path}: {key}")
        result[key] = record
    return result


def require_exact_quest_keys(
    chapter: Path, records: Mapping[str, Any], path: str
) -> None:
    expected = set(graph_quests(chapter))
    actual = set(records)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise WorkflowError(f"{path} quest coverage mismatch; missing={missing}, extra={extra}")


def validate_graph(document: object, chapter_key: str) -> None:
    try:
        validate_design(document)
    except DesignValidationError as error:
        raise WorkflowError(str(error)) from error
    root = require_mapping(document, "graph")
    chapter = require_mapping(root["chapter"], "graph.chapter")
    if chapter.get("key") != chapter_key:
        raise WorkflowError("graph.chapter.key must match workflow.chapter_key")


def validate_tracking(document: object, chapter: Path, chapter_key: str) -> None:
    root = validate_common(document, "modpack-quest-tracking", chapter_key, "tracking")
    require_only_fields(root, {"schema_version", "artifact", "chapter_key", "quests"}, "tracking")
    quests = keyed_records(root.get("quests"), "tracking.quests")
    require_exact_quest_keys(chapter, quests, "tracking")
    for key, quest in quests.items():
        require_only_fields(
            quest,
            {"key", "completion_proxy", "tasks", "rewards", "ftb"},
            f"tracking.{key}",
        )
        proxy = require_mapping(quest.get("completion_proxy"), f"tracking.{key}.completion_proxy")
        strength = proxy.get("strength")
        if strength not in PROXY_STRENGTHS:
            raise WorkflowError(f"tracking.{key}.completion_proxy.strength is invalid")
        limitation = proxy.get("limitation")
        if strength == "exact" and limitation not in {None, ""}:
            raise WorkflowError(f"tracking.{key} exact proxy must not claim a limitation")
        if strength != "exact":
            require_text(limitation, f"tracking.{key}.completion_proxy.limitation")
        tasks = keyed_records(quest.get("tasks"), f"tracking.{key}.tasks")
        if not tasks:
            raise WorkflowError(f"tracking.{key}.tasks must not be empty")
        for task_key, task in tasks.items():
            require_text(task.get("type"), f"tracking.{key}.tasks.{task_key}.type")
        rewards = keyed_records(quest.get("rewards", []), f"tracking.{key}.rewards")
        for reward_key, reward in rewards.items():
            require_text(reward.get("type"), f"tracking.{key}.rewards.{reward_key}.type")
        ftb = require_mapping(quest.get("ftb", {}), f"tracking.{key}.ftb")
        require_only_fields(ftb, {"optional", "fields"}, f"tracking.{key}.ftb")
        if "optional" in ftb and not isinstance(ftb["optional"], bool):
            raise WorkflowError(f"tracking.{key}.ftb.optional must be boolean")


def validate_localized(
    value: object, locales: list[str], path: str, optional: bool = False
) -> None:
    mapping = require_mapping(value, path)
    if optional and not mapping:
        return
    if set(mapping) != set(locales):
        raise WorkflowError(f"{path} must contain exactly these locales: {locales}")
    for locale in locales:
        require_text(mapping[locale], f"{path}.{locale}")


def validate_copy(document: object, chapter: Path, chapter_key: str) -> None:
    root = validate_common(document, "modpack-quest-copy", chapter_key, "copy")
    require_only_fields(
        root,
        {"schema_version", "artifact", "chapter_key", "locales", "chapter", "quests"},
        "copy",
    )
    locales = [
        require_text(value, f"copy.locales[{index}]")
        for index, value in enumerate(require_list(root.get("locales"), "copy.locales"))
    ]
    if len(locales) != len(set(locales)) or not locales:
        raise WorkflowError("copy.locales must be non-empty and unique")
    chapter_copy = require_mapping(root.get("chapter"), "copy.chapter")
    require_only_fields(chapter_copy, {"title", "description"}, "copy.chapter")
    validate_localized(chapter_copy.get("title"), locales, "copy.chapter.title")
    validate_localized(
        chapter_copy.get("description", {}), locales, "copy.chapter.description", optional=True
    )
    quests = keyed_records(root.get("quests"), "copy.quests")
    require_exact_quest_keys(chapter, quests, "copy")
    for key, quest in quests.items():
        require_only_fields(
            quest, {"key", "title", "subtitle", "description"}, f"copy.{key}"
        )
        validate_localized(quest.get("title"), locales, f"copy.{key}.title")
        validate_localized(quest.get("subtitle", {}), locales, f"copy.{key}.subtitle", optional=True)
        validate_localized(
            quest.get("description", {}), locales, f"copy.{key}.description", optional=True
        )


def numeric_pair(value: object, path: str) -> tuple[float, float]:
    pair = require_list(value, path)
    if len(pair) != 2 or any(not isinstance(item, (int, float)) for item in pair):
        raise WorkflowError(f"{path} must contain two numbers")
    return float(pair[0]), float(pair[1])


def validate_layout(document: object, chapter: Path, chapter_key: str) -> None:
    root = validate_common(document, "modpack-quest-layout", chapter_key, "layout")
    require_only_fields(
        root,
        {"schema_version", "artifact", "chapter_key", "namespace", "chapter", "quests"},
        "layout",
    )
    require_text(root.get("namespace"), "layout.namespace")
    chapter_layout = require_mapping(root.get("chapter"), "layout.chapter")
    require_only_fields(
        chapter_layout,
        {
            "filename",
            "group",
            "order_index",
            "icon",
            "default_quest_shape",
            "default_hide_dependency_lines",
            "fields",
            "images",
        },
        "layout.chapter",
    )
    require_fields(chapter_layout, ["filename", "group", "order_index"], "layout.chapter")
    require_text(chapter_layout["filename"], "layout.chapter.filename")
    if not isinstance(chapter_layout["order_index"], int):
        raise WorkflowError("layout.chapter.order_index must be an integer")
    quests = keyed_records(root.get("quests"), "layout.quests")
    require_exact_quest_keys(chapter, quests, "layout")
    semantic = graph_quests(chapter)
    for key, quest in quests.items():
        require_only_fields(
            quest,
            {"key", "position", "shape", "size", "icon", "dependency_lines"},
            f"layout.{key}",
        )
        numeric_pair(quest.get("position"), f"layout.{key}.position")
        lines = require_mapping(quest.get("dependency_lines", {}), f"layout.{key}.dependency_lines")
        prerequisites = set(require_list(semantic[key].get("prerequisites"), f"graph.{key}.prerequisites"))
        if not set(lines).issubset(prerequisites):
            raise WorkflowError(f"layout.{key}.dependency_lines contains a non-prerequisite")
        for dependency, line in lines.items():
            line_data = require_mapping(line, f"layout.{key}.dependency_lines.{dependency}")
            points = require_list(
                line_data.get("control_points"),
                f"layout.{key}.dependency_lines.{dependency}.control_points",
            )
            if len(points) != 2:
                raise WorkflowError("dependency control points must contain exactly two points")
            for index, point in enumerate(points):
                numeric_pair(point, f"layout.{key}.dependency_lines.{dependency}[{index}]")


def validate_stage(chapter: Path, stage: str) -> None:
    manifest = load_manifest(chapter)
    require_upstream_locked(chapter, manifest, stage)
    chapter_key = manifest["chapter_key"]
    document = load_yaml(stage_path(chapter, stage))
    if stage == "intent":
        validate_intent(document, chapter_key)
    elif stage == "graph":
        validate_graph(document, chapter_key)
    elif stage == "tracking":
        validate_tracking(document, chapter, chapter_key)
    elif stage == "copy":
        validate_copy(document, chapter, chapter_key)
    elif stage == "layout":
        validate_layout(document, chapter, chapter_key)


def segment_intersection(
    first: tuple[tuple[float, float], tuple[float, float]],
    second: tuple[tuple[float, float], tuple[float, float]],
) -> bool:
    def orientation(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    a, b = first
    c, d = second
    return orientation(a, b, c) * orientation(a, b, d) < 0 and orientation(c, d, a) * orientation(c, d, b) < 0


def evidence_for(chapter: Path, stage: str) -> dict[str, Any]:
    validate_stage(chapter, stage)
    document = require_mapping(load_yaml(stage_path(chapter, stage)), stage)
    observations: dict[str, Any]
    if stage == "intent":
        approval = require_mapping(document["approval"], "intent.approval")
        observations = {
            "status": document["status"],
            "unresolved_material_decisions": len(approval["unresolved_material_decisions"]),
        }
    elif stage == "graph":
        quests = graph_quests(chapter)
        edges = sum(len(quest["prerequisites"]) for quest in quests.values())
        observations = {
            "quest_count": len(quests),
            "required_count": sum(bool(quest["required"]) for quest in quests.values()),
            "optional_count": sum(not bool(quest["required"]) for quest in quests.values()),
            "edge_count": edges,
            "root_keys": sorted(key for key, quest in quests.items() if not quest["prerequisites"]),
        }
    elif stage == "tracking":
        quests = keyed_records(document["quests"], "tracking.quests")
        strengths = Counter(quest["completion_proxy"]["strength"] for quest in quests.values())
        observations = {
            "proxy_strength_counts": dict(sorted(strengths.items())),
            "proxy_limitations": {
                key: quest["completion_proxy"].get("limitation")
                for key, quest in quests.items()
                if quest["completion_proxy"]["strength"] != "exact"
            },
        }
    elif stage == "copy":
        locales = document["locales"]
        quests = keyed_records(document["quests"], "copy.quests")
        strings: dict[str, list[str]] = {locale: [] for locale in locales}
        for quest in quests.values():
            for field in ("title", "subtitle", "description"):
                for locale, text in quest.get(field, {}).items():
                    strings[locale].append(str(text))
        observations = {
            "character_counts": {
                locale: [len(text) for text in strings[locale]] for locale in locales
            },
            "repeated_strings": {
                locale: {
                    text: count
                    for text, count in Counter(strings[locale]).items()
                    if count > 1 and text
                }
                for locale in locales
            },
        }
    else:
        layout = keyed_records(document["quests"], "layout.quests")
        semantic = graph_quests(chapter)
        positions = {key: numeric_pair(value["position"], f"layout.{key}.position") for key, value in layout.items()}
        position_counts = Counter(positions.values())
        nearest = []
        for key, position in positions.items():
            distances = [math.dist(position, other) for other_key, other in positions.items() if other_key != key]
            if distances:
                nearest.append(min(distances))
        segments = []
        for key, quest in semantic.items():
            for dependency in quest["prerequisites"]:
                segments.append((dependency, key, (positions[dependency], positions[key])))
        crossings = []
        for index, first in enumerate(segments):
            for second in segments[index + 1 :]:
                if {first[0], first[1]} & {second[0], second[1]}:
                    continue
                if segment_intersection(first[2], second[2]):
                    crossings.append([[first[0], first[1]], [second[0], second[1]]])
        xs = Counter(position[0] for position in positions.values())
        ys = Counter(position[1] for position in positions.values())
        observations = {
            "coordinates": {key: list(value) for key, value in positions.items()},
            "duplicate_centers": [list(value) for value, count in position_counts.items() if count > 1],
            "x_alignment_groups": {str(value): count for value, count in sorted(xs.items()) if count > 1},
            "y_alignment_groups": {str(value): count for value, count in sorted(ys.items()) if count > 1},
            "nearest_neighbor": {
                "minimum": min(nearest) if nearest else None,
                "median": statistics.median(nearest) if nearest else None,
                "maximum": max(nearest) if nearest else None,
            },
            "straight_edge_crossings": crossings,
        }
    return {"kind": "evidence", "stage": stage, "observations": observations}


def assemble(chapter: Path) -> dict[str, Any]:
    manifest = load_manifest(chapter)
    statuses = effective_statuses(chapter, manifest)
    if manifest["current_stage"] != TERMINAL_STAGE or any(
        statuses[stage] not in LOCKED for stage in STAGES
    ):
        raise WorkflowError("all stages must be fresh and locked before build")
    for stage in STAGES:
        validate_stage(chapter, stage)

    graph = graph_document(chapter)
    semantic = graph_quests(chapter)
    tracking_document = require_mapping(load_yaml(stage_path(chapter, "tracking")), "tracking")
    tracking = keyed_records(tracking_document["quests"], "tracking.quests")
    copy_document = require_mapping(load_yaml(stage_path(chapter, "copy")), "copy")
    copy_quests = keyed_records(copy_document["quests"], "copy.quests")
    layout_document = require_mapping(load_yaml(stage_path(chapter, "layout")), "layout")
    layout_quests = keyed_records(layout_document["quests"], "layout.quests")

    quests = []
    for graph_quest in graph["quests"]:
        key = graph_quest["key"]
        track = tracking[key]
        copy = copy_quests[key]
        layout = layout_quests[key]
        dependencies = []
        lines = layout.get("dependency_lines", {})
        for prerequisite in graph_quest["prerequisites"]:
            dependency = {"quest": prerequisite}
            dependency.update(lines.get(prerequisite, {}))
            dependencies.append(dependency)
        ftb = track.get("ftb", {})
        quest = {
            "key": key,
            "position": layout["position"],
            "title": copy["title"],
            "tasks": track["tasks"],
            "rewards": track.get("rewards", []),
            "dependencies": dependencies,
            "optional": ftb.get("optional", False),
            "fields": ftb.get("fields", {}),
        }
        for field in ("subtitle", "description"):
            if copy.get(field):
                quest[field] = copy[field]
        for field in ("shape", "size", "icon"):
            if field in layout and layout[field] is not None and layout[field] != {}:
                quest[field] = layout[field]
        quests.append(quest)

    chapter_copy = copy_document["chapter"]
    chapter_layout = dict(layout_document["chapter"])
    chapter_layout["key"] = manifest["chapter_key"]
    chapter_layout["title"] = chapter_copy["title"]
    if chapter_copy.get("description"):
        chapter_layout["description"] = chapter_copy["description"]
    chapter_layout["quests"] = quests
    return {
        "schema_version": 1,
        "namespace": layout_document["namespace"],
        "locales": copy_document["locales"],
        "chapter": chapter_layout,
    }


def command_init(args: argparse.Namespace) -> None:
    chapter = args.chapter
    manifest_path = chapter / "workflow.yaml"
    if manifest_path.exists():
        raise WorkflowError(f"workflow already exists: {manifest_path}")
    write_yaml(manifest_path, new_manifest(args.key))
    print(manifest_path)


def command_status(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.chapter)
    payload = {
        "chapter_key": manifest["chapter_key"],
        "current_stage": manifest["current_stage"],
        "stages": effective_statuses(args.chapter, manifest),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))


def command_validate(args: argparse.Namespace) -> None:
    validate_stage(args.chapter, args.stage)
    print(f"PASS (structural only): {args.stage}")


def command_evidence(args: argparse.Namespace) -> None:
    print(json.dumps(evidence_for(args.chapter, args.stage), ensure_ascii=False, indent=2, sort_keys=True))


def command_advance(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.chapter)
    current = manifest["current_stage"]
    expected = (
        STAGES[STAGES.index(current) + 1]
        if current in STAGES and current != STAGES[-1]
        else TERMINAL_STAGE
    )
    if current == TERMINAL_STAGE or args.to != expected:
        raise WorkflowError(f"advance must move exactly one stage from {current} to {expected}")
    validate_stage(args.chapter, current)
    records = manifest["stages"]
    records[current] = {
        "status": "approved" if current == "intent" else "locked",
        "hash": file_hash(stage_path(args.chapter, current)),
        "input_hash": upstream_hash(args.chapter, current),
    }
    manifest["current_stage"] = args.to
    if args.to in STAGES:
        records[args.to] = {"status": "draft", "hash": None, "input_hash": None}
    write_yaml(args.chapter / "workflow.yaml", manifest)
    print(f"advanced: {current} -> {args.to}")


def command_reopen(args: argparse.Namespace) -> None:
    manifest = load_manifest(args.chapter)
    start = STAGES.index(args.stage)
    for index, stage in enumerate(STAGES[start:], start=start):
        status = "draft" if index == start else (
            "stale" if stage_path(args.chapter, stage).is_file() else "missing"
        )
        manifest["stages"][stage] = {
            "status": status,
            "hash": None,
            "input_hash": None,
        }
    manifest["current_stage"] = args.stage
    write_yaml(args.chapter / "workflow.yaml", manifest)
    print(f"reopened: {args.stage}")


def command_build(args: argparse.Namespace) -> None:
    write_yaml(args.output, assemble(args.chapter))
    print(args.output)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init")
    init.add_argument("chapter", type=Path)
    init.add_argument("--key", required=True)
    init.set_defaults(handler=command_init)

    status = commands.add_parser("status")
    status.add_argument("chapter", type=Path)
    status.set_defaults(handler=command_status)

    for name, handler in (("validate", command_validate), ("evidence", command_evidence)):
        command = commands.add_parser(name)
        command.add_argument("chapter", type=Path)
        command.add_argument("--stage", choices=STAGES, required=True)
        command.set_defaults(handler=handler)

    advance = commands.add_parser("advance")
    advance.add_argument("chapter", type=Path)
    advance.add_argument("--to", choices=(*STAGES, TERMINAL_STAGE), required=True)
    advance.set_defaults(handler=command_advance)

    reopen = commands.add_parser("reopen")
    reopen.add_argument("chapter", type=Path)
    reopen.add_argument("--stage", choices=STAGES, required=True)
    reopen.set_defaults(handler=command_reopen)

    build = commands.add_parser("build")
    build.add_argument("chapter", type=Path)
    build.add_argument("--output", type=Path, required=True)
    build.set_defaults(handler=command_build)
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        args.handler(args)
    except (OSError, WorkflowError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
