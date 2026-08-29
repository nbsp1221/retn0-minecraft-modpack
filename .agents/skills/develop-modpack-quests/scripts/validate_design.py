#!/usr/bin/env python3
"""Validate the deterministic structure of a platform-independent quest design."""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from pathlib import Path
import sys

import yaml


DISPOSITIONS = {"quest", "merged", "optional", "reference", "excluded"}
ROLES = {"orientation", "teach", "guided_practice", "independent_application", "integrate", "milestone", "optional", "reference"}
EVIDENCE_STATES = {"reviewed", "limited", "blocked"}
BENCHMARK_STATES = {"reviewed", "unavailable"}
PLAYTEST_STATES = {"tested", "untested"}
FORBIDDEN_PLATFORM_KEYS = {
    "control_points",
    "dep_control_pts",
    "ftb_task_type",
    "hide_dependency_lines",
    "icon",
    "position",
    "shape",
    "size",
    "snbt",
    "tasks",
    "visibility",
    "x",
    "y",
}


class ValidationError(ValueError):
    pass


def require_mapping(value: object, path: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValidationError(f"{path} must be a mapping")
    return value


def require_list(value: object, path: str) -> list[object]:
    if not isinstance(value, list):
        raise ValidationError(f"{path} must be a list")
    return value


def require_text(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{path} must be non-empty text")
    return value


def require_fields(value: Mapping[str, object], fields: Sequence[str], path: str) -> None:
    missing = [field for field in fields if field not in value]
    if missing:
        raise ValidationError(f"{path} is missing: {', '.join(missing)}")


def reject_platform_fields(value: object, path: str = "root") -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if key in FORBIDDEN_PLATFORM_KEYS:
                raise ValidationError(f"{path}.{key} is platform-specific")
            reject_platform_fields(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_platform_fields(child, f"{path}[{index}]")


def validate_design(document: object) -> None:
    root = require_mapping(document, "root")
    require_fields(root, ["schema_version", "artifact", "intent_contract", "chapter", "coverage", "quests", "quality_state", "review"], "root")
    if root["schema_version"] != 1:
        raise ValidationError("schema_version must be 1")
    if root["artifact"] != "platform-independent-modpack-quest-design":
        raise ValidationError("artifact must be platform-independent-modpack-quest-design")

    intent = require_mapping(root["intent_contract"], "intent_contract")
    require_fields(intent, ["key", "status", "source", "required_behaviors"], "intent_contract")
    require_text(intent["key"], "intent_contract.key")
    require_text(intent["source"], "intent_contract.source")
    if intent["status"] != "approved":
        raise ValidationError("intent_contract.status must be approved")
    behavior_values = require_list(intent["required_behaviors"], "intent_contract.required_behaviors")
    required_behaviors = {require_text(value, f"intent_contract.required_behaviors[{index}]") for index, value in enumerate(behavior_values)}
    if len(required_behaviors) != len(behavior_values):
        raise ValidationError("intent_contract.required_behaviors must be unique")
    if not required_behaviors:
        raise ValidationError("intent_contract.required_behaviors must not be empty")

    chapter = require_mapping(root["chapter"], "chapter")
    require_fields(
        chapter,
        [
            "key",
            "working_label",
            "campaign_role",
            "target_players",
            "context",
            "primary_purpose",
            "player_promise",
            "entry_state",
            "exit_capability",
        ],
        "chapter",
    )
    chapter_key = require_text(chapter["key"], "chapter.key")
    if chapter_key != intent["key"]:
        raise ValidationError("chapter.key must match intent_contract.key")
    for field in [
        "working_label",
        "campaign_role",
        "target_players",
        "context",
        "primary_purpose",
        "player_promise",
        "exit_capability",
    ]:
        require_text(chapter[field], f"chapter.{field}")

    quest_values = require_list(root["quests"], "quests")
    if not quest_values:
        raise ValidationError("quests must not be empty")

    quests: dict[str, Mapping[str, object]] = {}
    required_fields = [
        "key",
        "working_label",
        "role",
        "player_goal",
        "purpose",
        "prerequisites",
        "prerequisite_reasons",
        "guidance",
        "completion_requirement",
        "required",
        "reward",
        "evidence",
        "playtest_hypothesis",
    ]
    for index, raw_quest in enumerate(quest_values):
        path = f"quests[{index}]"
        quest = require_mapping(raw_quest, path)
        require_fields(quest, required_fields, path)
        key = require_text(quest["key"], f"{path}.key")
        if key in quests:
            raise ValidationError(f"duplicate quest key: {key}")
        for field in ["working_label", "player_goal", "purpose", "completion_requirement", "playtest_hypothesis"]:
            require_text(quest[field], f"{path}.{field}")
        if quest["role"] not in ROLES:
            raise ValidationError(f"{path}.role must be one of {', '.join(sorted(ROLES))}")
        guidance = require_mapping(quest["guidance"], f"{path}.guidance")
        require_fields(guidance, ["prescribed", "suggested", "open"], f"{path}.guidance")
        reward = require_mapping(quest["reward"], f"{path}.reward")
        require_fields(reward, ["purpose", "intent", "balance_risk"], f"{path}.reward")
        require_text(reward["purpose"], f"{path}.reward.purpose")
        require_text(reward["balance_risk"], f"{path}.reward.balance_risk")
        require_mapping(quest["evidence"], f"{path}.evidence")
        if not isinstance(quest["required"], bool):
            raise ValidationError(f"{path}.required must be a boolean")
        quests[key] = quest

    for key, quest in quests.items():
        prerequisites = require_list(quest["prerequisites"], f"quests.{key}.prerequisites")
        reasons = require_mapping(quest["prerequisite_reasons"], f"quests.{key}.prerequisite_reasons")
        if len(prerequisites) != len(set(prerequisites)):
            raise ValidationError(f"quest {key} has duplicate prerequisites")
        for prerequisite in prerequisites:
            if not isinstance(prerequisite, str):
                raise ValidationError(f"quest {key} has a non-text prerequisite")
            if prerequisite not in quests:
                raise ValidationError(f"quest {key} references missing prerequisite {prerequisite}")
            if prerequisite not in reasons or not isinstance(reasons[prerequisite], str) or not reasons[prerequisite].strip():
                raise ValidationError(f"quest {key} lacks a reason for prerequisite {prerequisite}")
            if quest["required"] and not quests[prerequisite]["required"]:
                raise ValidationError(f"required quest {key} depends on optional quest {prerequisite}")
        extra_reasons = set(reasons) - set(prerequisites)
        if extra_reasons:
            raise ValidationError(f"quest {key} has reasons for non-prerequisites: {', '.join(sorted(extra_reasons))}")

    state: dict[str, int] = {key: 0 for key in quests}

    def visit(key: str, trail: list[str]) -> None:
        if state[key] == 1:
            cycle = " -> ".join([*trail, key])
            raise ValidationError(f"semantic prerequisite cycle: {cycle}")
        if state[key] == 2:
            return
        state[key] = 1
        for prerequisite in quests[key]["prerequisites"]:
            visit(prerequisite, [*trail, key])
        state[key] = 2

    for quest_key in quests:
        visit(quest_key, [])

    coverage_values = require_list(root["coverage"], "coverage")
    if not coverage_values:
        raise ValidationError("coverage must not be empty")
    coverage_keys: set[str] = set()
    covered_quests: set[str] = set()
    traced_behaviors: set[str] = set()
    for index, raw_entry in enumerate(coverage_values):
        path = f"coverage[{index}]"
        entry = require_mapping(raw_entry, path)
        require_fields(entry, ["key", "subject", "disposition", "target", "rationale", "intent_refs"], path)
        key = require_text(entry["key"], f"{path}.key")
        if key in coverage_keys:
            raise ValidationError(f"duplicate coverage key: {key}")
        coverage_keys.add(key)
        disposition = entry["disposition"]
        if disposition not in DISPOSITIONS:
            raise ValidationError(f"{path}.disposition must be one of {', '.join(sorted(DISPOSITIONS))}")
        require_text(entry["subject"], f"{path}.subject")
        require_text(entry["rationale"], f"{path}.rationale")
        intent_refs = require_list(entry["intent_refs"], f"{path}.intent_refs")
        for ref_index, intent_ref in enumerate(intent_refs):
            ref = require_text(intent_ref, f"{path}.intent_refs[{ref_index}]")
            if ref not in required_behaviors:
                raise ValidationError(f"coverage entry {key} references unknown required behavior {ref}")
            traced_behaviors.add(ref)
        target = entry["target"]
        if disposition in {"quest", "merged", "optional"}:
            target_key = require_text(target, f"{path}.target")
            if target_key not in quests:
                raise ValidationError(f"coverage entry {key} targets missing quest {target_key}")
            if disposition == "optional" and quests[target_key]["required"]:
                raise ValidationError(f"optional coverage entry {key} targets required quest {target_key}")
            covered_quests.add(target_key)
        elif target is not None:
            raise ValidationError(f"{path}.target must be null for {disposition}")

    uncovered = set(quests) - covered_quests
    if uncovered:
        raise ValidationError(f"quests missing from coverage ledger: {', '.join(sorted(uncovered))}")

    untraced = required_behaviors - traced_behaviors
    if untraced:
        raise ValidationError(f"required behaviors missing from coverage traceability: {', '.join(sorted(untraced))}")

    quality_state = require_mapping(root["quality_state"], "quality_state")
    require_fields(quality_state, ["evidence", "benchmark", "playtest"], "quality_state")
    if quality_state["evidence"] not in EVIDENCE_STATES:
        raise ValidationError(f"quality_state.evidence must be one of {', '.join(sorted(EVIDENCE_STATES))}")
    if quality_state["benchmark"] not in BENCHMARK_STATES:
        raise ValidationError(f"quality_state.benchmark must be one of {', '.join(sorted(BENCHMARK_STATES))}")
    if quality_state["playtest"] not in PLAYTEST_STATES:
        raise ValidationError(f"quality_state.playtest must be one of {', '.join(sorted(PLAYTEST_STATES))}")

    benchmark_values = root.get("benchmarks", [])
    benchmarks = require_list(benchmark_values, "benchmarks")
    for index, raw_benchmark in enumerate(benchmarks):
        path = f"benchmarks[{index}]"
        benchmark = require_mapping(raw_benchmark, path)
        require_fields(
            benchmark,
            ["pack", "artifact", "revision", "chapter", "quest_refs", "transfer", "limits"],
            path,
        )
        for field in ["pack", "artifact", "revision", "chapter", "transfer", "limits"]:
            require_text(benchmark[field], f"{path}.{field}")
        quest_refs = require_list(benchmark["quest_refs"], f"{path}.quest_refs")
        if not quest_refs:
            raise ValidationError(f"{path}.quest_refs must not be empty")
        for ref_index, quest_ref in enumerate(quest_refs):
            require_text(quest_ref, f"{path}.quest_refs[{ref_index}]")
    if quality_state["benchmark"] == "reviewed" and not benchmarks:
        raise ValidationError("reviewed benchmark requires exact benchmarks evidence")

    reject_platform_fields(root)


def validate_implementation_alignment(design_document: object, implementation_document: object) -> None:
    """Require the FTB authoring graph to preserve the approved semantic graph exactly."""
    validate_design(design_document)
    design = require_mapping(design_document, "design")
    implementation = require_mapping(implementation_document, "implementation")
    implementation_chapter = require_mapping(
        implementation.get("chapter"), "implementation.chapter"
    )
    implementation_key = require_text(
        implementation_chapter.get("key"), "implementation.chapter.key"
    )
    design_chapter = require_mapping(design["chapter"], "design.chapter")
    if implementation_key != design_chapter["key"]:
        raise ValidationError(
            "implementation.chapter.key must match design.chapter.key"
        )

    design_quests = {
        require_text(quest["key"], f"design.quests[{index}].key"): quest
        for index, quest in enumerate(require_list(design["quests"], "design.quests"))
    }
    implementation_quests: dict[str, Mapping[str, object]] = {}
    for index, raw_quest in enumerate(
        require_list(implementation_chapter.get("quests"), "implementation.chapter.quests")
    ):
        quest = require_mapping(raw_quest, f"implementation.chapter.quests[{index}]")
        key = require_text(quest.get("key"), f"implementation.chapter.quests[{index}].key")
        if key in implementation_quests:
            raise ValidationError(f"duplicate implementation quest key: {key}")
        implementation_quests[key] = quest

    missing = set(design_quests) - set(implementation_quests)
    extra = set(implementation_quests) - set(design_quests)
    if missing:
        raise ValidationError(
            f"implementation is missing semantic quests: {', '.join(sorted(missing))}"
        )
    if extra:
        raise ValidationError(
            f"implementation invents quests absent from semantic design: {', '.join(sorted(extra))}"
        )

    for key, design_quest in design_quests.items():
        implementation_quest = implementation_quests[key]
        design_dependencies = set(
            require_list(design_quest["prerequisites"], f"design.quests.{key}.prerequisites")
        )
        implementation_dependencies: set[str] = set()
        for index, raw_dependency in enumerate(
            implementation_quest.get("dependencies", [])
        ):
            dependency = require_mapping(
                raw_dependency,
                f"implementation.chapter.quests.{key}.dependencies[{index}]",
            )
            implementation_dependencies.add(
                require_text(
                    dependency.get("quest"),
                    f"implementation.chapter.quests.{key}.dependencies[{index}].quest",
                )
            )
        if implementation_dependencies != design_dependencies:
            added = implementation_dependencies - design_dependencies
            removed = design_dependencies - implementation_dependencies
            details = []
            if added:
                details.append(f"added {', '.join(sorted(added))}")
            if removed:
                details.append(f"removed {', '.join(sorted(removed))}")
            raise ValidationError(
                f"implementation dependency drift for {key}: {'; '.join(details)}"
            )

        expected_optional = not bool(design_quest["required"])
        actual_optional = implementation_quest.get("optional", False)
        if actual_optional is not expected_optional:
            raise ValidationError(
                f"implementation optionality drift for {key}: "
                f"expected optional={expected_optional}, got {actual_optional}"
            )


def load_yaml(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValidationError(f"invalid YAML: {error}") from error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    parser.add_argument(
        "--implementation",
        type=Path,
        help="FTB authoring YAML whose quest keys, optionality, and dependencies must match",
    )
    args = parser.parse_args()
    try:
        design = load_yaml(args.design)
        validate_design(design)
        if args.implementation is not None:
            validate_implementation_alignment(design, load_yaml(args.implementation))
    except (OSError, ValidationError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    suffix = f" -> {args.implementation}" if args.implementation else ""
    print(f"PASS (mechanical only): {args.design}{suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
