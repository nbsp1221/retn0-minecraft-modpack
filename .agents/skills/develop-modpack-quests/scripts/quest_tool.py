#!/usr/bin/env python3
"""Parse, validate, render, and compile FTB Quests without hand-writing SNBT."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import html
import json
import math
import re
import shutil
import statistics
import sys
import tempfile
import tomllib
import zipfile
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import ftb_snbt_lib as snbt
import ftb_snbt_lib.parse as snbt_parse
import ftb_snbt_lib.token as snbt_token
import ftb_snbt_lib.write as snbt_write
import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)


# FTB Quests 2101.1.33 parses persistent IDs with Java Long.parseLong(hex, 16).
# Therefore the high bit must be clear; 8-F as the first nibble is not loadable.
ID_PATTERN = re.compile(r"^[0-7][0-9A-F]{15}$")
HEX_ID_PATTERN = re.compile(r"^[0-9A-F]{16}$")
KEY_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")
UNQUOTED_SNBT_KEY_PATTERN = re.compile(r"^[A-Za-z0-9._+-]+$")
FILENAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
MC_FORMAT_PATTERN = re.compile(r"(?:&|§)[0-9a-fk-or]", re.IGNORECASE)
LOCALIZATION_ID_PATTERN = re.compile(
    r"^(?:chapter|chapter_group|quest|task|reward|image)\.([0-9A-F]{16})\."
)
SUPPORTED_FTB_QUESTS_VERSION = "2101.1.33"
TAG_WRAPPERS = {
    "$byte": snbt.Byte,
    "$short": snbt.Short,
    "$int": snbt.Integer,
    "$long": snbt.Long,
    "$float": snbt.Float,
    "$double": snbt.Double,
    "$bool": snbt.Bool,
    "$string": snbt.String,
}
TASK_FIELD_TYPES: dict[str, dict[str, type[snbt.Base]]] = {
    "advancement": {"advancement": snbt.String, "criterion": snbt.String},
    "biome": {"biome": snbt.String},
    "checkmark": {},
    "dimension": {"dimension": snbt.String},
    "energy": {"value": snbt.Long, "max_input": snbt.Long},
    "fluid": {},
    "gamestage": {"stage": snbt.String, "team_stage": snbt.Bool},
    "item": {
        "count": snbt.Long,
        "match_components": snbt.String,
        "task_screen_only": snbt.Bool,
    },
    "kill": {
        "entity": snbt.String,
        "entityTypeTag": snbt.String,
        "value": snbt.Long,
        "custom_name": snbt.String,
        "nbt_filter": snbt.String,
    },
    "location": {"dimension": snbt.String, "ignore_dimension": snbt.Bool},
    "observation": {
        "timer": snbt.Long,
        "observation_type": snbt.String,
        "observe_type": snbt.Integer,
        "to_observe": snbt.String,
    },
    "stage": {"stage": snbt.String, "team_stage": snbt.Bool},
    "stat": {"stat": snbt.String, "value": snbt.Integer},
    "structure": {"structure": snbt.String},
    "xp": {"value": snbt.Long, "points": snbt.Bool},
}
REWARD_FIELD_TYPES: dict[str, dict[str, type[snbt.Base]]] = {
    "advancement": {"advancement": snbt.String, "criterion": snbt.String},
    "all_table": {},
    "choice": {},
    "command": {
        "command": snbt.String,
        "permission_level": snbt.Integer,
        "silent": snbt.Bool,
        "feedback_message": snbt.String,
    },
    "currency": {"amount": snbt.Integer},
    "gamestage": {"stage": snbt.String, "remove": snbt.Bool},
    "item": {
        "count": snbt.Integer,
        "random_bonus": snbt.Integer,
        "only_one": snbt.Bool,
    },
    "loot": {},
    "random": {"table_id": snbt.Long},
    "stage": {"stage": snbt.String, "remove": snbt.Bool},
    "toast": {"description": snbt.String},
    "xp": {"xp": snbt.Integer},
    "xp_levels": {"xp_levels": snbt.Integer},
}
COMMON_TASK_FIELD_TYPES = {"optional_task": snbt.Bool}
COMMON_REWARD_FIELD_TYPES = {
    "auto": snbt.String,
    "exclude_from_claim_all": snbt.Bool,
    "ignore_reward_blocking": snbt.Bool,
    "disable_reward_screen_blur": snbt.Bool,
}


def _compat_string_token(token: Any) -> Any:
    r'''(?:"[^"\\]*(?:\\.[^"\\]*)*"|'[^'\\]*(?:\\.[^'\\]*)*')'''
    quote = token.value[0]
    body = token.value[1:-1]
    token.value = snbt.String(
        body.replace("\\" + quote, quote).replace("\\\\", "\\")
    )
    return token


# ftb-snbt-lib 0.4.1 rejects legal whitespace before a key colon and does not
# accept single-quoted strings. Build a dedicated lexer with Minecraft-compatible
# forms instead of rewriting source text with regexes.
snbt_token.t_NAME.__doc__ = r"[a-zA-Z0-9._+-]+(?=\s*:)"
snbt_token.t_STRING = _compat_string_token
SNBT_LEXER = snbt_token.lex.lex(module=snbt_token)
SNBT_PARSER = snbt_parse.get_parser()


def parse_snbt(text: str) -> snbt.Compound:
    SNBT_LEXER.lineno = 1
    SNBT_LEXER.level = 0
    return SNBT_PARSER.parse(text, lexer=SNBT_LEXER)


class CompatibleSnbtWriter(snbt_write.Writer):
    def stringify_compound_key(self, key: snbt.String | str) -> str:
        raw = str(key)
        if not isinstance(key, snbt.String) and UNQUOTED_SNBT_KEY_PATTERN.fullmatch(raw):
            return raw
        return self.write_string(snbt.String(raw))


def dump_snbt(tag: snbt.Base, comma_sep: bool = False) -> str:
    return CompatibleSnbtWriter(comma_sep=comma_sep).write(tag) + "\n"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DependencySpec(StrictModel):
    quest: str
    control_points: list[tuple[float, float]] | None = None

    @field_validator("quest")
    @classmethod
    def valid_key(cls, value: str) -> str:
        return validate_key(value)

    @field_validator("control_points")
    @classmethod
    def two_control_points(
        cls, value: list[tuple[float, float]] | None
    ) -> list[tuple[float, float]] | None:
        if value is not None and len(value) != 2:
            raise ValueError("control_points must contain exactly two [x, y] points")
        return value


class TaskRewardSpec(StrictModel):
    key: str
    type: str = Field(min_length=1)
    id: str | None = None
    title: dict[str, str] = Field(default_factory=dict)
    fields: dict[str, Any] = Field(default_factory=dict)

    @field_validator("key")
    @classmethod
    def valid_key(cls, value: str) -> str:
        return validate_key(value)

    @field_validator("id")
    @classmethod
    def valid_id(cls, value: str | None) -> str | None:
        return validate_id(value)

    @model_validator(mode="after")
    def reserved_fields(self) -> "TaskRewardSpec":
        reject_reserved(self.fields, {"id", "type", "title"}, f"{self.key}.fields")
        return self


class QuestSpec(StrictModel):
    key: str
    position: tuple[float, float]
    title: dict[str, str]
    tasks: list[TaskRewardSpec] = Field(min_length=1)
    rewards: list[TaskRewardSpec] = Field(default_factory=list)
    dependencies: list[DependencySpec] = Field(default_factory=list)
    id: str | None = None
    subtitle: dict[str, str] = Field(default_factory=dict)
    description: dict[str, str | list[str]] = Field(default_factory=dict)
    shape: str | None = None
    size: float | None = None
    icon: dict[str, Any] | str | None = None
    optional: bool = False
    fields: dict[str, Any] = Field(default_factory=dict)

    @field_validator("key")
    @classmethod
    def valid_key(cls, value: str) -> str:
        return validate_key(value)

    @field_validator("id")
    @classmethod
    def valid_id(cls, value: str | None) -> str | None:
        return validate_id(value)

    @field_validator("title")
    @classmethod
    def nonempty_titles(cls, value: dict[str, str]) -> dict[str, str]:
        if not value or any(not text.strip() for text in value.values()):
            raise ValueError("title values must be non-empty")
        return value

    @model_validator(mode="after")
    def reserved_fields(self) -> "QuestSpec":
        reject_reserved(
            self.fields,
            {
                "x",
                "y",
                "id",
                "title",
                "subtitle",
                "description",
                "shape",
                "size",
                "icon",
                "optional",
                "dependencies",
                "dep_control_pts",
                "tasks",
                "rewards",
            },
            f"{self.key}.fields",
        )
        return self


class ImageSpec(StrictModel):
    key: str
    position: tuple[float, float]
    size: tuple[float, float]
    image: str = Field(min_length=1)
    id: str | None = None
    rotation: float = 0.0
    dependency: str | None = None
    title: dict[str, str] = Field(default_factory=dict)
    fields: dict[str, Any] = Field(default_factory=dict)

    @field_validator("key")
    @classmethod
    def valid_key(cls, value: str) -> str:
        return validate_key(value)

    @field_validator("dependency")
    @classmethod
    def valid_dependency(cls, value: str | None) -> str | None:
        return validate_key(value) if value is not None else None

    @field_validator("id")
    @classmethod
    def valid_id(cls, value: str | None) -> str | None:
        return validate_id(value)

    @model_validator(mode="after")
    def reserved_fields(self) -> "ImageSpec":
        reject_reserved(
            self.fields,
            {
                "x",
                "y",
                "width",
                "height",
                "rotation",
                "image",
                "id",
                "title",
                "dependency",
            },
            f"{self.key}.fields",
        )
        return self


class QuestLinkSpec(StrictModel):
    key: str
    quest: str
    position: tuple[float, float]
    id: str | None = None
    shape: str = "hexagon"
    size: float = Field(default=1.0, gt=0)

    @field_validator("key", "quest")
    @classmethod
    def valid_key(cls, value: str) -> str:
        return validate_key(value)

    @field_validator("id")
    @classmethod
    def valid_id(cls, value: str | None) -> str | None:
        return validate_id(value)


class ChapterSpec(StrictModel):
    key: str
    filename: str
    group: str
    order_index: int
    title: dict[str, str]
    quests: list[QuestSpec] = Field(min_length=1)
    id: str | None = None
    icon: dict[str, Any] | str | None = None
    description: dict[str, str | list[str]] = Field(default_factory=dict)
    default_quest_shape: str = ""
    default_hide_dependency_lines: bool = False
    images: list[ImageSpec] = Field(default_factory=list)
    quest_links: list[QuestLinkSpec] = Field(default_factory=list)
    fields: dict[str, Any] = Field(default_factory=dict)

    @field_validator("key")
    @classmethod
    def valid_key(cls, value: str) -> str:
        return validate_key(value)

    @field_validator("filename")
    @classmethod
    def valid_filename(cls, value: str) -> str:
        if not FILENAME_PATTERN.fullmatch(value):
            raise ValueError(
                "filename must contain only lowercase letters, digits, underscore, or hyphen"
            )
        return value

    @field_validator("group")
    @classmethod
    def valid_group(cls, value: str) -> str:
        return "" if value == "" else (validate_id(value) or value)

    @field_validator("id")
    @classmethod
    def valid_id(cls, value: str | None) -> str | None:
        return validate_id(value)

    @field_validator("title")
    @classmethod
    def nonempty_titles(cls, value: dict[str, str]) -> dict[str, str]:
        if not value or any(not text.strip() for text in value.values()):
            raise ValueError("title values must be non-empty")
        return value

    @model_validator(mode="after")
    def reserved_fields(self) -> "ChapterSpec":
        reject_reserved(
            self.fields,
            {
                "id",
                "group",
                "order_index",
                "filename",
                "title",
                "description",
                "icon",
                "default_quest_shape",
                "default_hide_dependency_lines",
                "quests",
                "quest_links",
                "images",
            },
            f"{self.key}.fields",
        )
        return self


class AuthoringSpec(StrictModel):
    schema_version: Literal[1]
    namespace: str
    locales: list[str] = Field(min_length=1)
    chapter: ChapterSpec
    external_quests: dict[str, str] = Field(default_factory=dict)

    @field_validator("external_quests")
    @classmethod
    def valid_external_quests(cls, value: dict[str, str]) -> dict[str, str]:
        for key, identifier in value.items():
            validate_key(key)
            validate_id(identifier)
        assert_unique(list(value.values()), "external quest ID")
        return value

    @field_validator("namespace")
    @classmethod
    def valid_namespace(cls, value: str) -> str:
        if not KEY_PATTERN.fullmatch(value):
            raise ValueError("namespace must be a stable lowercase semantic key")
        return value

    @field_validator("locales")
    @classmethod
    def valid_locales(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("locales must be unique")
        for locale in value:
            if not re.fullmatch(r"[a-z]{2}_[a-z]{2}", locale):
                raise ValueError(f"invalid locale: {locale}")
        return value

    @model_validator(mode="after")
    def validate_semantics(self) -> "AuthoringSpec":
        quests = self.chapter.quests
        assert_unique([quest.key for quest in quests], "quest key")
        assert_unique([image.key for image in self.chapter.images], "image key")
        assert_unique([link.key for link in self.chapter.quest_links], "quest link key")

        quest_keys = {quest.key for quest in quests}
        if quest_keys & self.external_quests.keys():
            raise ValueError("external quest keys must not shadow local quests")
        for link in self.chapter.quest_links:
            if link.quest not in quest_keys | self.external_quests.keys():
                raise ValueError(f"unknown quest link target: {link.quest}")
        for quest in quests:
            assert_unique(
                [task.key for task in quest.tasks], f"task key in quest {quest.key}"
            )
            assert_unique(
                [reward.key for reward in quest.rewards],
                f"reward key in quest {quest.key}",
            )
            require_locales(quest.title, self.locales, f"quest {quest.key} title")
            require_locales(
                quest.subtitle,
                self.locales,
                f"quest {quest.key} subtitle",
                optional=True,
            )
            require_locales(
                quest.description,
                self.locales,
                f"quest {quest.key} description",
                optional=True,
            )
            for task in quest.tasks:
                require_locales(
                    task.title,
                    self.locales,
                    f"task {quest.key}.{task.key} title",
                    optional=True,
                )
            for reward in quest.rewards:
                require_locales(
                    reward.title,
                    self.locales,
                    f"reward {quest.key}.{reward.key} title",
                    optional=True,
                )
            for dependency in quest.dependencies:
                if dependency.quest not in quest_keys | self.external_quests.keys():
                    raise ValueError(
                        f"quest {quest.key} references unknown dependency {dependency.quest}"
                    )
                if dependency.quest == quest.key:
                    raise ValueError(f"quest {quest.key} depends on itself")

        require_locales(self.chapter.title, self.locales, "chapter title")
        require_locales(
            self.chapter.description, self.locales, "chapter description", optional=True
        )
        for image in self.chapter.images:
            require_locales(
                image.title, self.locales, f"image {image.key} title", optional=True
            )
            if image.dependency is not None and image.dependency not in quest_keys:
                raise ValueError(
                    f"image {image.key} references unknown dependency {image.dependency}"
                )

        graph = {
            quest.key: [dependency.quest for dependency in quest.dependencies]
            for quest in quests
        }
        cycles = find_cycles(graph)
        if cycles:
            raise ValueError(f"cyclic quest dependency: {' -> '.join(cycles[0])}")
        return self


def validate_key(value: str) -> str:
    if not KEY_PATTERN.fullmatch(value):
        raise ValueError(
            "semantic keys must be lowercase and contain only letters, digits, dot, underscore, or hyphen"
        )
    return value


def validate_id(value: str | None) -> str | None:
    if value is not None and not ID_PATTERN.fullmatch(value):
        raise ValueError(
            "FTB IDs must be 16 uppercase hexadecimal digits representing a positive signed Java long (first digit 0-7)"
        )
    if value in {"0000000000000000", "0000000000000001"}:
        raise ValueError("FTB IDs 0 and 1 are reserved")
    return value


def is_runtime_loadable_id(value: str) -> bool:
    return bool(ID_PATTERN.fullmatch(value)) and value not in {
        "0000000000000000",
        "0000000000000001",
    }


def reject_reserved(fields: dict[str, Any], reserved: set[str], location: str) -> None:
    collisions = sorted(set(fields) & reserved)
    if collisions:
        raise ValueError(
            f"{location} overrides compiler-owned fields: {', '.join(collisions)}"
        )


def assert_unique(values: list[str], label: str) -> None:
    duplicates = sorted(value for value, count in Counter(values).items() if count > 1)
    if duplicates:
        raise ValueError(f"duplicate {label}: {', '.join(duplicates)}")


def require_locales(
    values: dict[str, Any], locales: list[str], label: str, optional: bool = False
) -> None:
    if optional and not values:
        return
    missing = sorted(set(locales) - set(values))
    extra = sorted(set(values) - set(locales))
    if missing or extra:
        parts = []
        if missing:
            parts.append(f"missing {missing}")
        if extra:
            parts.append(f"unexpected {extra}")
        raise ValueError(f"{label} locale mismatch: {', '.join(parts)}")


def stable_id(namespace: str, kind: str, key: str) -> str:
    payload = f"{namespace}\0{kind}\0{key}".encode()
    for counter in range(256):
        digest = hashlib.blake2b(
            payload + b"\0" + bytes([counter]), digest_size=8
        ).digest()
        value = int.from_bytes(digest, "big") & 0x7FFF_FFFF_FFFF_FFFF
        if value > 1:
            return f"{value:016X}"
    raise RuntimeError("could not derive a non-reserved FTB ID")


def to_tag(value: Any, location: str = "value") -> snbt.Base:
    if isinstance(value, snbt.Base):
        return value
    if isinstance(value, dict):
        wrapper_keys = set(value) & set(TAG_WRAPPERS)
        if wrapper_keys:
            if len(value) != 1 or len(wrapper_keys) != 1:
                raise ValueError(
                    f"{location}: typed wrapper must contain exactly one supported key"
                )
            key = next(iter(wrapper_keys))
            raw = value[key]
            if key == "$bool" and not isinstance(raw, bool):
                raise ValueError(f"{location}: $bool requires true or false")
            try:
                return TAG_WRAPPERS[key](raw)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{location}: invalid {key} value: {raw!r}") from exc
        return snbt.Compound(
            {key: to_tag(item, f"{location}.{key}") for key, item in value.items()}
        )
    if isinstance(value, list) or isinstance(value, tuple):
        items = [
            to_tag(item, f"{location}[{index}]") for index, item in enumerate(value)
        ]
        try:
            return snbt.List(items)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"{location}: NBT lists must contain one homogeneous tag type"
            ) from exc
    if isinstance(value, bool):
        return snbt.Bool(value)
    if isinstance(value, int):
        return snbt.Integer(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{location}: non-finite numbers are not supported")
        return snbt.Double(value)
    if isinstance(value, str):
        return snbt.String(value)
    raise ValueError(f"{location}: unsupported value type {type(value).__name__}")


def icon_tag(value: dict[str, Any] | str | None, location: str) -> snbt.Compound | None:
    if value is None:
        return None
    if isinstance(value, str):
        value = {"id": value}
    tag = to_tag(value, location)
    if not isinstance(tag, snbt.Compound):
        raise ValueError(f"{location}: icon must compile to a compound")
    return tag


def merge_fields(target: snbt.Compound, fields: dict[str, Any], location: str) -> None:
    for key, value in fields.items():
        target[key] = to_tag(value, f"{location}.{key}")


def merge_task_reward_fields(
    target: snbt.Compound,
    fields: dict[str, Any],
    kind: str,
    type_name: str,
    location: str,
) -> None:
    normalized_type = (
        type_name.split(":", 1)[-1] if type_name.startswith("ftbquests:") else type_name
    )
    registry = TASK_FIELD_TYPES if kind == "task" else REWARD_FIELD_TYPES
    common = COMMON_TASK_FIELD_TYPES if kind == "task" else COMMON_REWARD_FIELD_TYPES
    type_hints = registry.get(normalized_type)
    for key, value in fields.items():
        expected = common.get(key) or (type_hints or {}).get(key)
        if expected is not None:
            if isinstance(value, dict) and set(value) & set(TAG_WRAPPERS):
                tagged = to_tag(value, f"{location}.{key}")
                if not isinstance(tagged, expected):
                    raise ValueError(
                        f"{location}.{key}: expected {expected.__name__}, got {type(tagged).__name__}"
                    )
                target[key] = tagged
            else:
                try:
                    target[key] = expected(value)
                except (TypeError, ValueError) as exc:
                    raise ValueError(
                        f"{location}.{key}: invalid {expected.__name__} value {value!r}"
                    ) from exc
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if type_hints is not None:
                raise ValueError(
                    f"{location}.{key}: unknown numeric field for built-in {kind} type {type_name}"
                )
            raise ValueError(
                f"{location}.{key}: numeric fields for addon type {type_name} require an explicit NBT wrapper"
            )
        target[key] = to_tag(value, f"{location}.{key}")


@dataclass
class BuildResult:
    chapter: snbt.Compound
    chapter_id: str
    quest_ids: dict[str, str]
    files: dict[Path, snbt.Compound]


def compile_spec(spec: AuthoringSpec) -> BuildResult:
    chapter = spec.chapter
    chapter_id = chapter.id or stable_id(spec.namespace, "chapter", chapter.key)
    quest_ids = {
        quest.key: quest.id
        or stable_id(spec.namespace, "quest", f"{chapter.key}.{quest.key}")
        for quest in chapter.quests
    }

    generated_ids = [chapter_id, *quest_ids.values()]
    quest_ids.update(spec.external_quests)
    generated_ids.extend(
        task.id
        or stable_id(spec.namespace, "task", f"{chapter.key}.{quest.key}.{task.key}")
        for quest in chapter.quests
        for task in quest.tasks
    )
    generated_ids.extend(
        reward.id
        or stable_id(
            spec.namespace, "reward", f"{chapter.key}.{quest.key}.{reward.key}"
        )
        for quest in chapter.quests
        for reward in quest.rewards
    )
    generated_ids.extend(
        image.id or stable_id(spec.namespace, "image", f"{chapter.key}.{image.key}")
        for image in chapter.images
    )
    generated_ids.extend(
        link.id or stable_id(spec.namespace, "quest_link", f"{chapter.key}.{link.key}")
        for link in chapter.quest_links
    )
    assert_unique(generated_ids, "generated FTB ID")
    if set(generated_ids) & set(spec.external_quests.values()):
        raise ValueError("external quest IDs must not alias local objects")

    chapter_tag = snbt.Compound(
        {
            "id": snbt.String(chapter_id),
            "group": snbt.String(chapter.group),
            "order_index": snbt.Integer(chapter.order_index),
            "filename": snbt.String(chapter.filename),
        }
    )
    if (icon := icon_tag(chapter.icon, "chapter.icon")) is not None:
        chapter_tag["icon"] = icon
    chapter_tag["default_quest_shape"] = snbt.String(chapter.default_quest_shape)
    chapter_tag["default_hide_dependency_lines"] = snbt.Bool(
        chapter.default_hide_dependency_lines
    )
    merge_fields(chapter_tag, chapter.fields, "chapter.fields")

    quest_tags = []
    for quest in chapter.quests:
        quest_id = quest_ids[quest.key]
        quest_tag = snbt.Compound(
            {
                "x": snbt.Double(quest.position[0]),
                "y": snbt.Double(quest.position[1]),
                "id": snbt.String(quest_id),
            }
        )
        if quest.shape is not None:
            quest_tag["shape"] = snbt.String(quest.shape)
        if quest.size is not None:
            quest_tag["size"] = snbt.Double(quest.size)
        if (icon := icon_tag(quest.icon, f"quest.{quest.key}.icon")) is not None:
            quest_tag["icon"] = icon
        if quest.optional:
            quest_tag["optional"] = snbt.Bool(True)
        if quest.dependencies:
            dependency_ids = [
                quest_ids[dependency.quest] for dependency in quest.dependencies
            ]
            quest_tag["dependencies"] = snbt.List(
                [snbt.String(value) for value in dependency_ids]
            )
            control_points = {}
            for dependency in quest.dependencies:
                dependency_id = quest_ids[dependency.quest]
                if dependency.control_points is not None:
                    control_points[dependency_id] = snbt.List(
                        [
                            snbt.Double(coordinate)
                            for point in dependency.control_points
                            for coordinate in point
                        ]
                    )
            if control_points:
                quest_tag["dep_control_pts"] = snbt.Compound(control_points)
        merge_fields(quest_tag, quest.fields, f"quest.{quest.key}.fields")

        task_tags = []
        for task in quest.tasks:
            task_id = task.id or stable_id(
                spec.namespace, "task", f"{chapter.key}.{quest.key}.{task.key}"
            )
            task_tag = snbt.Compound(
                {"id": snbt.String(task_id), "type": snbt.String(task.type)}
            )
            merge_task_reward_fields(
                task_tag,
                task.fields,
                "task",
                task.type,
                f"quest.{quest.key}.task.{task.key}.fields",
            )
            task_tags.append(task_tag)
        quest_tag["tasks"] = snbt.List(task_tags)

        reward_tags = []
        for reward in quest.rewards:
            reward_id = reward.id or stable_id(
                spec.namespace, "reward", f"{chapter.key}.{quest.key}.{reward.key}"
            )
            reward_tag = snbt.Compound(
                {"id": snbt.String(reward_id), "type": snbt.String(reward.type)}
            )
            merge_task_reward_fields(
                reward_tag,
                reward.fields,
                "reward",
                reward.type,
                f"quest.{quest.key}.reward.{reward.key}.fields",
            )
            reward_tags.append(reward_tag)
        quest_tag["rewards"] = snbt.List(reward_tags)
        quest_tags.append(quest_tag)
    chapter_tag["quests"] = snbt.List(quest_tags)

    if chapter.quest_links:
        chapter_tag["quest_links"] = snbt.List([
            snbt.Compound({
                "id": snbt.String(link.id or stable_id(spec.namespace, "quest_link", f"{chapter.key}.{link.key}")),
                "linked_quest": snbt.String(quest_ids[link.quest]),
                "x": snbt.Double(link.position[0]),
                "y": snbt.Double(link.position[1]),
                "shape": snbt.String(link.shape),
                "size": snbt.Double(link.size),
            })
            for link in chapter.quest_links
        ])

    if chapter.images:
        image_tags = []
        for image in chapter.images:
            image_tag = snbt.Compound(
                {
                    "x": snbt.Double(image.position[0]),
                    "y": snbt.Double(image.position[1]),
                    "width": snbt.Double(image.size[0]),
                    "height": snbt.Double(image.size[1]),
                    "rotation": snbt.Double(image.rotation),
                    "id": snbt.String(
                        image.id
                        or stable_id(
                            spec.namespace, "image", f"{chapter.key}.{image.key}"
                        )
                    ),
                    "image": snbt.String(image.image),
                }
            )
            if image.dependency is not None:
                image_tag["dependency"] = snbt.String(quest_ids[image.dependency])
            merge_fields(image_tag, image.fields, f"image.{image.key}.fields")
            image_tags.append(image_tag)
        chapter_tag["images"] = snbt.List(image_tags)

    files: dict[Path, snbt.Compound] = {
        Path("chapters") / f"{chapter.filename}.snbt": chapter_tag
    }
    for locale in spec.locales:
        localized: dict[str, snbt.Base] = {
            f"chapter.{chapter_id}.title": snbt.String(chapter.title[locale])
        }
        if chapter.description:
            raw = chapter.description[locale]
            lines = [raw] if isinstance(raw, str) else raw
            localized[f"chapter.{chapter_id}.chapter_subtitle"] = snbt.List(
                [snbt.String(line) for line in lines]
            )
        for quest in chapter.quests:
            quest_id = quest_ids[quest.key]
            localized[f"quest.{quest_id}.title"] = snbt.String(quest.title[locale])
            if quest.subtitle:
                localized[f"quest.{quest_id}.quest_subtitle"] = snbt.String(
                    quest.subtitle[locale]
                )
            if quest.description:
                raw = quest.description[locale]
                lines = [raw] if isinstance(raw, str) else raw
                localized[f"quest.{quest_id}.quest_desc"] = snbt.List(
                    [snbt.String(line) for line in lines]
                )
            for task in quest.tasks:
                if task.title:
                    task_id = task.id or stable_id(
                        spec.namespace, "task", f"{chapter.key}.{quest.key}.{task.key}"
                    )
                    localized[f"task.{task_id}.title"] = snbt.String(task.title[locale])
            for reward in quest.rewards:
                if reward.title:
                    reward_id = reward.id or stable_id(
                        spec.namespace,
                        "reward",
                        f"{chapter.key}.{quest.key}.{reward.key}",
                    )
                    localized[f"reward.{reward_id}.title"] = snbt.String(
                        reward.title[locale]
                    )
        for image in chapter.images:
            if image.title:
                image_id = image.id or stable_id(
                    spec.namespace, "image", f"{chapter.key}.{image.key}"
                )
                localized[f"image.{image_id}.title"] = snbt.String(image.title[locale])
        files[Path("lang") / f"{locale}.snbt"] = snbt.Compound(localized)
    return BuildResult(chapter_tag, chapter_id, quest_ids, files)


def load_spec(path: Path) -> AuthoringSpec:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"cannot read YAML {path}: {exc}") from exc
    try:
        return AuthoringSpec.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc


def verify_spec_resources(spec: AuthoringSpec, jar: Path) -> dict[str, int]:
    if not jar.is_file():
        raise ValueError(f"JAR does not exist: {jar}")
    advancements: set[str] = set()
    items: set[str] = set()

    def collect_icon(value: dict[str, Any] | str | None) -> None:
        if isinstance(value, str):
            items.add(value)
        elif isinstance(value, dict) and isinstance(value.get("id"), str):
            items.add(value["id"])

    collect_icon(spec.chapter.icon)
    for quest in spec.chapter.quests:
        collect_icon(quest.icon)
        for task in quest.tasks:
            normalized = task.type.removeprefix("ftbquests:")
            if normalized == "advancement" and isinstance(
                task.fields.get("advancement"), str
            ):
                advancements.add(task.fields["advancement"])
            if normalized == "item":
                item = task.fields.get("item")
                if isinstance(item, dict) and isinstance(item.get("id"), str):
                    items.add(item["id"])
        for reward in quest.rewards:
            normalized = reward.type.removeprefix("ftbquests:")
            if normalized == "item":
                item = reward.fields.get("item")
                if isinstance(item, dict) and isinstance(item.get("id"), str):
                    items.add(item["id"])

    missing: list[str] = []
    try:
        with zipfile.ZipFile(jar) as archive:
            names = set(archive.namelist())
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValueError(f"cannot read JAR {jar}: {exc}") from exc

    for resource in sorted(advancements):
        namespace, separator, path = resource.partition(":")
        if not separator or not path:
            missing.append(f"invalid advancement resource ID: {resource}")
            continue
        candidates = {
            f"data/{namespace}/advancement/{path}.json",
            f"data/{namespace}/advancements/{path}.json",
        }
        if not candidates & names:
            missing.append(f"advancement missing from JAR: {resource}")

    for resource in sorted(items):
        namespace, separator, path = resource.partition(":")
        if not separator or not path:
            missing.append(f"invalid item resource ID: {resource}")
            continue
        candidates = {
            f"assets/{namespace}/models/item/{path}.json",
            f"assets/{namespace}/items/{path}.json",
        }
        if not candidates & names:
            missing.append(f"item model missing from JAR: {resource}")

    if missing:
        raise ValueError("resource verification failed:\n" + "\n".join(missing))
    return {"advancements": len(advancements), "items": len(items)}


def make_tree_pack_readable(root: Path) -> None:
    """Set deterministic pack-source permissions suitable for a read-only web server."""
    for path in [root, *root.rglob("*")]:
        path.chmod(0o755 if path.is_dir() else 0o644)


def atomic_write_new_directory(files: dict[Path, snbt.Compound], output: Path) -> None:
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}.", dir=output.parent))
    try:
        for relative, tag in files.items():
            target = temporary / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            assert_ir_roundtrip(tag, str(relative))
            text = dump_snbt(tag, comma_sep=False).rstrip("\n")
            reparsed = parse_snbt(text)
            if typed_value(reparsed) != typed_value(tag):
                raise ValueError(
                    f"generated SNBT failed semantic round-trip: {relative}"
                )
            target.write_text(text + "\n", encoding="utf-8")
        make_tree_pack_readable(temporary)
        temporary.rename(output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def write_tag(path: Path, tag: snbt.Compound) -> None:
    assert_ir_roundtrip(tag, str(path))
    text = dump_snbt(tag, comma_sep=False).rstrip("\n")
    reparsed = parse_snbt(text)
    if typed_value(reparsed) != typed_value(tag):
        raise ValueError(f"generated SNBT failed semantic round-trip: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")


def stage_from_base(result: BuildResult, base: Path, output: Path) -> None:
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    if not base.is_dir():
        raise ValueError(f"base quest root does not exist: {base}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}.", dir=output.parent))
    try:
        shutil.rmtree(temporary)
        shutil.copytree(base, temporary)
        chapter_relative = next(
            path for path in result.files if path.parts[0] == "chapters"
        )
        chapter_target = temporary / chapter_relative
        if chapter_target.is_file():
            existing = load_snbt(chapter_target)
            existing_id = str(existing.get("id", ""))
            if existing_id != result.chapter_id:
                raise ValueError(
                    f"existing chapter ID would change for {chapter_relative}: {existing_id} -> {result.chapter_id}; "
                    "set the existing ID explicitly in YAML"
                )
        write_tag(chapter_target, result.files[chapter_relative])

        # An omitted authored field is a deletion, not permission to inherit
        # stale copy from the base. Only synchronize this chapter's own objects;
        # external quest references and other chapters remain untouched.
        chapter = result.files[chapter_relative]
        owned_keys = {
            f"chapter.{result.chapter_id}.{field}"
            for field in ("title", "chapter_subtitle")
        }
        for quest in chapter.get("quests", []):
            owned_keys.update(
                f"quest.{quest['id']}.{field}"
                for field in ("title", "quest_subtitle", "quest_desc")
            )
            for kind, collection in (("task", "tasks"), ("reward", "rewards")):
                owned_keys.update(
                    f"{kind}.{item['id']}.title"
                    for item in quest.get(collection, [])
                )
        owned_keys.update(
            f"image.{image['id']}.title" for image in chapter.get("images", [])
        )

        for relative, generated in result.files.items():
            if relative.parts[0] != "lang":
                continue
            target = temporary / relative
            merged = load_snbt(target) if target.is_file() else snbt.Compound()
            for key in owned_keys:
                if key not in generated:
                    merged.pop(key, None)
            for key, value in generated.items():
                merged[key] = value
            write_tag(target, merged)
        make_tree_pack_readable(temporary)
        temporary.rename(output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def migrate_localization(
    base: Path, output: Path, required_locales: list[str]
) -> dict[str, int]:
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    if not base.is_dir():
        raise ValueError(f"base quest root does not exist: {base}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}.", dir=output.parent))
    try:
        shutil.rmtree(temporary)
        shutil.copytree(base, temporary)
        lang_root = temporary / "lang"
        locales = sorted(
            {path.name for path in lang_root.iterdir() if path.is_dir()}
            | {path.stem for path in lang_root.glob("*.snbt") if path.is_file()}
        )
        for locale in required_locales:
            if locale not in locales:
                raise ValueError(
                    f"localization source missing for required locale: {locale}"
                )
        merged_keys = 0
        source_files = 0
        for locale in locales:
            candidates = []
            flat = lang_root / f"{locale}.snbt"
            nested = lang_root / locale
            if flat.is_file():
                candidates.append(flat)
            if nested.is_dir():
                candidates.extend(sorted(nested.rglob("*.snbt")))
            merged = snbt.Compound()
            origins: dict[str, Path] = {}
            for candidate in candidates:
                source_files += 1
                tag = load_snbt(candidate)
                for key, value in tag.items():
                    if key in merged and typed_value(merged[key]) != typed_value(value):
                        raise ValueError(
                            f"conflicting localization key {key!r}: {origins[key].relative_to(temporary)} and {candidate.relative_to(temporary)}"
                        )
                    merged[key] = value
                    origins.setdefault(key, candidate)
            write_tag(flat, merged)
            merged_keys += len(merged)
            if nested.is_dir():
                shutil.rmtree(nested)
        make_tree_pack_readable(temporary)
        temporary.rename(output)
        return {
            "locales": len(locales),
            "source_files": source_files,
            "merged_keys": merged_keys,
        }
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def collect_object_ids(value: Any) -> set[str]:
    """Collect persistent object IDs, including legacy unsigned-long values."""
    result: set[str] = set()
    if isinstance(value, snbt.Compound):
        object_id = value.get("id")
        if isinstance(object_id, snbt.String) and HEX_ID_PATTERN.fullmatch(
            str(object_id)
        ):
            result.add(str(object_id))
        for child in value.values():
            result.update(collect_object_ids(child))
    elif isinstance(value, (snbt.List, snbt.Array)):
        for child in value:
            result.update(collect_object_ids(child))
    return result


def migrate_id_references(value: snbt.Base, replacements: dict[str, str]) -> snbt.Base:
    """Replace known object IDs without changing unrelated SNBT values or types."""
    if isinstance(value, snbt.Compound):
        migrated = snbt.Compound()
        for key, child in value.items():
            migrated_key = key
            for old, new in replacements.items():
                if old in migrated_key:
                    migrated_key = migrated_key.replace(old, new)
            if migrated_key in migrated:
                raise ValueError(f"ID migration creates duplicate compound key: {migrated_key}")
            migrated[migrated_key] = migrate_id_references(child, replacements)
        return migrated
    if isinstance(value, snbt.Array):
        return snbt.Array(
            value.array_prefix,
            [migrate_id_references(child, replacements) for child in value],
        )
    if isinstance(value, snbt.List):
        return snbt.List(
            [migrate_id_references(child, replacements) for child in value]
        )
    if isinstance(value, snbt.String):
        text = str(value)
        return snbt.String(replacements.get(text, text))
    return value


def migrate_runtime_ids(base: Path, output: Path) -> dict[str, int]:
    """Map legacy unsigned-long IDs to positive signed-long IDs in a staged copy."""
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    if not base.is_dir():
        raise ValueError(f"base quest root does not exist: {base}")

    files = collect_snbt_files(base)
    tags = {path: load_snbt(path) for path in files}
    object_ids: set[str] = set()
    for tag in tags.values():
        object_ids.update(collect_object_ids(tag))

    replacements = {
        object_id: f"{int(object_id, 16) & 0x7FFF_FFFF_FFFF_FFFF:016X}"
        for object_id in object_ids
        if not is_runtime_loadable_id(object_id)
    }
    migrated_ids = (object_ids - set(replacements)) | set(replacements.values())
    if len(migrated_ids) != len(object_ids):
        raise ValueError("ID migration would collide with an existing persistent object ID")
    for old, new in replacements.items():
        if new in {"0000000000000000", "0000000000000001"}:
            raise ValueError(f"ID migration would create reserved ID: {old} -> {new}")

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}.", dir=output.parent))
    try:
        shutil.rmtree(temporary)
        shutil.copytree(base, temporary)
        changed_files = 0
        for source, tag in tags.items():
            migrated = migrate_id_references(tag, replacements)
            if typed_value(migrated) != typed_value(tag):
                changed_files += 1
                write_tag(temporary / source.relative_to(base), migrated)
        make_tree_pack_readable(temporary)
        temporary.rename(output)
        return {
            "object_ids": len(object_ids),
            "migrated_ids": len(replacements),
            "changed_files": changed_files,
        }
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def typed_value(value: Any) -> Any:
    if isinstance(value, snbt.Compound):
        return ["compound", [[key, typed_value(item)] for key, item in value.items()]]
    if isinstance(value, snbt.Array):
        return [f"array:{value.array_prefix}", [typed_value(item) for item in value]]
    if isinstance(value, snbt.List):
        subtype = getattr(value, "subtype", None)
        name = subtype.__name__ if subtype is not None else "empty"
        return [f"list:{name}", [typed_value(item) for item in value]]
    for kind in (
        snbt.Byte,
        snbt.Short,
        snbt.Integer,
        snbt.Long,
        snbt.Float,
        snbt.Double,
        snbt.Bool,
        snbt.String,
    ):
        if isinstance(value, kind):
            return [
                kind.__name__.lower(),
                str(value) if isinstance(value, snbt.Long) else value,
            ]
    raise TypeError(f"unknown SNBT value: {type(value).__name__}")


def tag_to_ir(value: Any) -> dict[str, Any]:
    """Convert SNBT tags to a lossless, JSON-safe typed intermediate form."""
    if isinstance(value, snbt.Compound):
        return {
            "type": "compound",
            "value": [
                {"key": key, "value": tag_to_ir(item)}
                for key, item in value.items()
            ],
        }
    if isinstance(value, snbt.Array):
        return {
            "type": {"B": "byte_array", "I": "int_array", "L": "long_array"}[
                value.array_prefix
            ],
            "value": [tag_to_ir(item) for item in value],
        }
    if isinstance(value, snbt.List):
        subtype = getattr(value, "subtype", None)
        return {
            "type": "list",
            "element_type": subtype.__name__.lower() if subtype else None,
            "value": [tag_to_ir(item) for item in value],
        }
    scalar_types = (
        (snbt.Bool, "bool"),
        (snbt.Byte, "byte"),
        (snbt.Short, "short"),
        (snbt.Integer, "integer"),
        (snbt.Long, "long"),
        (snbt.Float, "float"),
        (snbt.Double, "double"),
        (snbt.String, "string"),
    )
    for cls, name in scalar_types:
        if isinstance(value, cls):
            if cls is snbt.String:
                raw: Any = str(value)
            elif cls is snbt.Bool:
                raw = bool(value)
            elif cls in {snbt.Float, snbt.Double}:
                raw = float(value)
            else:
                raw = int(value)
            return {"type": name, "value": raw}
    raise TypeError(f"unknown SNBT value: {type(value).__name__}")


def ir_to_tag(value: Any, location: str = "$") -> snbt.Base:
    """Rebuild an SNBT tag from the strict typed intermediate form."""
    if not isinstance(value, dict) or set(value) - {"type", "value", "element_type"}:
        raise ValueError(f"{location}: malformed typed IR object")
    kind = value.get("type")
    raw = value.get("value")
    if kind == "compound":
        if set(value) != {"type", "value"} or not isinstance(raw, list):
            raise ValueError(f"{location}: malformed compound IR")
        result = snbt.Compound()
        for index, entry in enumerate(raw):
            if not isinstance(entry, dict) or set(entry) != {"key", "value"}:
                raise ValueError(f"{location}[{index}]: malformed compound entry")
            key = entry["key"]
            if not isinstance(key, str) or key in result:
                raise ValueError(f"{location}[{index}]: invalid or duplicate key")
            result[key] = ir_to_tag(entry["value"], f"{location}.{key}")
        return result
    if kind == "list":
        if set(value) != {"type", "element_type", "value"} or not isinstance(raw, list):
            raise ValueError(f"{location}: malformed list IR")
        items = [ir_to_tag(item, f"{location}[{index}]") for index, item in enumerate(raw)]
        try:
            result = snbt.List(items)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{location}: heterogeneous list IR") from exc
        actual = getattr(result, "subtype", None)
        actual_name = actual.__name__.lower() if actual else None
        if actual_name != value["element_type"]:
            raise ValueError(
                f"{location}: list element type mismatch: expected {value['element_type']!r}, got {actual_name!r}"
            )
        return result
    array_prefixes = {"byte_array": "B", "int_array": "I", "long_array": "L"}
    if kind in array_prefixes:
        if set(value) != {"type", "value"} or not isinstance(raw, list):
            raise ValueError(f"{location}: malformed array IR")
        items = [ir_to_tag(item, f"{location}[{index}]") for index, item in enumerate(raw)]
        try:
            return snbt.Array(array_prefixes[kind], items)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{location}: invalid {kind} IR") from exc
    scalar_types = {
        "bool": snbt.Bool,
        "byte": snbt.Byte,
        "short": snbt.Short,
        "integer": snbt.Integer,
        "long": snbt.Long,
        "float": snbt.Float,
        "double": snbt.Double,
        "string": snbt.String,
    }
    cls = scalar_types.get(kind)
    if cls is None or set(value) != {"type", "value"}:
        raise ValueError(f"{location}: unknown or malformed IR type {kind!r}")
    if cls is snbt.Bool and not isinstance(raw, bool):
        raise ValueError(f"{location}: bool IR requires a JSON boolean")
    if cls is snbt.String and not isinstance(raw, str):
        raise ValueError(f"{location}: string IR requires a JSON string")
    try:
        return cls(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{location}: invalid {kind} value {raw!r}") from exc


def assert_ir_roundtrip(value: snbt.Base, label: str = "SNBT") -> None:
    ir = tag_to_ir(value)
    rebuilt = ir_to_tag(json.loads(json.dumps(ir, ensure_ascii=False)))
    if typed_value(value) != typed_value(rebuilt):
        raise ValueError(f"typed IR round-trip mismatch: {label}")


def canonical_semantic_value(value: Any) -> Any:
    """Canonicalize tags while ignoring compound field order only."""
    if isinstance(value, snbt.Compound):
        return {
            key: canonical_semantic_value(value[key]) for key in sorted(value)
        }
    if isinstance(value, snbt.Array):
        return {
            "type": f"array:{value.array_prefix}",
            "value": [canonical_semantic_value(item) for item in value],
        }
    if isinstance(value, snbt.List):
        subtype = getattr(value, "subtype", None)
        return {
            "type": f"list:{subtype.__name__.lower() if subtype else 'empty'}",
            "value": [canonical_semantic_value(item) for item in value],
        }
    return typed_value(value)


def runtime_contract_signature(root: Path, locales: list[str]) -> dict[str, Any]:
    chapters = {}
    groups: dict[str, list[tuple[str, snbt.Compound]]] = defaultdict(list)
    for path in chapter_files(root):
        chapter = load_snbt(path)
        chapter.setdefault("images", snbt.List())
        chapter.setdefault("quest_links", snbt.List())
        for image in chapter["images"]:
            # ChapterImage.putBoolean saves these as NBT bytes, not SNBT bools.
            for field in ("text_on_image", "text_shadow"):
                if isinstance(image.get(field), snbt.Bool):
                    image[field] = snbt.Byte(int(image[field]))
        for link in chapter["quest_links"]:
            # QuestLink writes size only when != 1 and reads absence as 1.
            link.setdefault("size", snbt.Double(1))
        for quest in chapter.get("quests", []):
            quest.setdefault("rewards", snbt.List())
            for reward in quest.get("rewards", []):
                # ItemReward omits count=1 and reads it from the saved stack.
                item = reward.get("item")
                if (str(reward.get("type", "")).removeprefix("ftbquests:") == "item"
                        and isinstance(item, snbt.Compound)
                        and int(item.get("count", 1)) == 1):
                    reward.setdefault("count", snbt.Integer(1))
            for task in quest.get("tasks", []):
                # ItemTask.readData defaults to 1; writeData omits that value.
                if str(task.get("type", "")).removeprefix("ftbquests:") == "item":
                    task.setdefault("count", snbt.Long(1))
        groups[str(chapter.get("group", ""))].append((path.name, chapter))
    # FTB serializes each group's ordered chapter list as contiguous indices.
    # Compare the resulting order, retaining group membership and tie order.
    for members in groups.values():
        members.sort(key=lambda pair: (int(pair[1].get("order_index", 0)), pair[0]))
        for index, (name, chapter) in enumerate(members):
            chapter["order_index"] = snbt.Integer(index)
            chapters[name] = canonical_semantic_value(chapter)
    languages = {
        locale: canonical_semantic_value(
            snbt.Compound(
                {
                    key: to_tag(value)
                    for key, value in load_localization(root, locale, "flat").items()
                }
            )
        )
        for locale in locales
    }
    return {"chapters": chapters, "languages": languages}


def assert_runtime_equivalent(
    authored: Path, runtime_saved: Path, locales: list[str]
) -> None:
    before = runtime_contract_signature(authored, locales)
    after = runtime_contract_signature(runtime_saved, locales)
    if before == after:
        return
    before_text = json.dumps(before, ensure_ascii=False, indent=2, sort_keys=True)
    after_text = json.dumps(after, ensure_ascii=False, indent=2, sort_keys=True)
    difference = "\n".join(
        difflib.unified_diff(
            before_text.splitlines(),
            after_text.splitlines(),
            fromfile="authored",
            tofile="runtime-saved",
            lineterm="",
        )
    )
    raise ValueError("FTB Quests runtime changed authored semantics:\n" + difference)


def collect_snbt_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    if target.is_dir():
        return sorted(target.rglob("*.snbt"))
    raise ValueError(f"path does not exist: {target}")


def chapter_files(target: Path) -> list[Path]:
    files = collect_snbt_files(target)
    result = []
    for path in files:
        if "lang" in path.parts:
            continue
        try:
            tag = load_snbt(path)
        except ValueError:
            continue
        if isinstance(tag.get("quests"), snbt.List):
            result.append(path)
    return result


def load_snbt(path: Path) -> snbt.Compound:
    try:
        return parse_snbt(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"malformed or unsupported SNBT in {path}: {exc}") from exc


def find_quest_root(path: Path) -> Path | None:
    current = path if path.is_dir() else path.parent
    for candidate in [current, *current.parents]:
        if (candidate / "chapters").is_dir() and (candidate / "lang").is_dir():
            return candidate
        nested = candidate / "config" / "ftbquests" / "quests"
        if nested.is_dir():
            return nested
    return None


def load_localization(
    root: Path | None, locale: str, layout: str = "auto"
) -> dict[str, Any]:
    if root is None:
        return {}
    lang_root = root / "lang"
    flat_file = lang_root / f"{locale}.snbt"
    nested_root = lang_root / locale
    files = []
    if layout in {"auto", "flat"} and flat_file.is_file():
        files.append(flat_file)
    if layout in {"auto", "nested"} and nested_root.is_dir():
        files.extend(sorted(nested_root.rglob("*.snbt")))
    values = {}
    for path in files:
        tag = load_snbt(path)
        values.update({key: plain_value(value) for key, value in tag.items()})
    return values


def plain_value(value: Any) -> Any:
    if isinstance(value, snbt.Compound):
        return {key: plain_value(item) for key, item in value.items()}
    if isinstance(value, (snbt.List, snbt.Array)):
        return [plain_value(item) for item in value]
    if isinstance(value, snbt.String):
        return str(value)
    if isinstance(value, snbt.Bool):
        return bool(value)
    if isinstance(value, (snbt.Byte, snbt.Short, snbt.Integer, snbt.Long)):
        return int(value)
    if isinstance(value, (snbt.Float, snbt.Double)):
        return float(value)
    return value


def collect_hex_id_fields(value: Any) -> set[str]:
    result = set()
    if isinstance(value, snbt.Compound):
        object_id = value.get("id")
        if isinstance(object_id, snbt.String) and ID_PATTERN.fullmatch(str(object_id)):
            result.add(str(object_id))
        for child in value.values():
            result.update(collect_hex_id_fields(child))
    elif isinstance(value, (snbt.List, snbt.Array)):
        for child in value:
            result.update(collect_hex_id_fields(child))
    return result


@dataclass
class QuestRecord:
    id: str
    chapter_id: str
    chapter_file: str
    x: float
    y: float
    shape: str
    size: float
    dependencies: list[str]
    hide_dependency_lines: bool
    tasks: list[dict[str, Any]]
    rewards: list[dict[str, Any]]
    titles: dict[str, str] = field(default_factory=dict)
    descriptions: dict[str, list[str]] = field(default_factory=dict)
    control_points: dict[str, list[float]] = field(default_factory=dict)


def extract_records(
    target: Path, locales: list[str], localization_layout: str = "auto"
) -> tuple[list[dict[str, Any]], list[QuestRecord]]:
    root = find_quest_root(target)
    localization = {
        locale: load_localization(root, locale, localization_layout)
        for locale in locales
    }
    chapters = []
    quests = []
    for path in chapter_files(target):
        tag = load_snbt(path)
        chapter_id = str(tag.get("id", ""))
        chapter_titles = {
            locale: str(values.get(f"chapter.{chapter_id}.title", ""))
            for locale, values in localization.items()
        }
        chapters.append(
            {
                "id": chapter_id,
                "filename": str(tag.get("filename", path.stem)),
                "path": str(path),
                "group": str(tag.get("group", "")),
                "title": chapter_titles,
                "quest_count": len(tag.get("quests", [])),
            }
        )
        for raw in tag.get("quests", []):
            quest_id = str(raw.get("id", ""))
            dep_points = {}
            for dep_id, points in raw.get("dep_control_pts", {}).items():
                dep_points[str(dep_id)] = [float(value) for value in points]
            titles = {
                locale: str(values.get(f"quest.{quest_id}.title", raw.get("title", "")))
                for locale, values in localization.items()
            }
            descriptions = {}
            for locale, values in localization.items():
                value = values.get(
                    f"quest.{quest_id}.quest_desc", raw.get("description", [])
                )
                descriptions[locale] = [
                    str(item)
                    for item in (value if isinstance(value, list) else [value])
                    if str(item)
                ]
            tasks = []
            for value in raw.get("tasks", []):
                task = plain_value(value)
                task_id = str(value.get("id", ""))
                task["_title"] = {
                    locale: str(values.get(f"task.{task_id}.title", ""))
                    for locale, values in localization.items()
                }
                tasks.append(task)
            rewards = []
            for value in raw.get("rewards", []):
                reward = plain_value(value)
                reward_id = str(value.get("id", ""))
                reward["_title"] = {
                    locale: str(values.get(f"reward.{reward_id}.title", ""))
                    for locale, values in localization.items()
                }
                rewards.append(reward)
            quests.append(
                QuestRecord(
                    id=quest_id,
                    chapter_id=chapter_id,
                    chapter_file=str(path),
                    x=float(raw.get("x", 0.0)),
                    y=float(raw.get("y", 0.0)),
                    shape=str(raw.get("shape", tag.get("default_quest_shape", ""))),
                    size=float(raw.get("size", tag.get("default_quest_size", 1.0))),
                    dependencies=[str(value) for value in raw.get("dependencies", [])],
                    hide_dependency_lines=bool(
                        raw.get(
                            "hide_dependency_lines",
                            tag.get("default_hide_dependency_lines", False),
                        )
                    ),
                    tasks=tasks,
                    rewards=rewards,
                    titles=titles,
                    descriptions=descriptions,
                    control_points=dep_points,
                )
            )
    return chapters, quests


def find_cycles(graph: dict[str, list[str]]) -> list[list[str]]:
    state: dict[str, int] = {}
    stack: list[str] = []
    cycles: list[list[str]] = []

    def visit(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for dependency in graph.get(node, []):
            if dependency not in graph:
                continue
            if state.get(dependency, 0) == 0:
                visit(dependency)
            elif state.get(dependency) == 1:
                start = stack.index(dependency)
                cycles.append(stack[start:] + [dependency])
        stack.pop()
        state[node] = 2

    for node in graph:
        if state.get(node, 0) == 0:
            visit(node)
    return cycles


def graph_depths(quests: list[QuestRecord]) -> dict[str, int]:
    ids = {quest.id for quest in quests}
    children: dict[str, list[str]] = defaultdict(list)
    indegree = {quest.id: 0 for quest in quests}
    for quest in quests:
        if quest.hide_dependency_lines:
            continue
        for dependency in quest.dependencies:
            if dependency in ids:
                children[dependency].append(quest.id)
                indegree[quest.id] += 1
    queue = deque(
        sorted(quest_id for quest_id, degree in indegree.items() if degree == 0)
    )
    depth = {quest_id: 0 for quest_id in queue}
    while queue:
        current = queue.popleft()
        for child in children[current]:
            depth[child] = max(depth.get(child, 0), depth[current] + 1)
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    return depth


def strip_mc_formatting(value: str) -> str:
    return MC_FORMAT_PATTERN.sub("", value)


def layout_diagnostics(quests: list[QuestRecord]) -> dict[str, int]:
    node_overlaps = 0
    label_overlaps = 0
    for index, first in enumerate(quests):
        first_radius = max(0.24, first.size * 0.24)
        first_title = strip_mc_formatting(
            next((title for title in first.titles.values() if title), first.id)
        )
        first_label = (
            first.x - min(len(first_title) * 0.038, 1.8),
            first.y + first_radius + 0.12,
            first.x + min(len(first_title) * 0.038, 1.8),
            first.y + first_radius + 0.34,
        )
        for second in quests[index + 1 :]:
            second_radius = max(0.24, second.size * 0.24)
            if (
                math.hypot(first.x - second.x, first.y - second.y)
                < first_radius + second_radius
            ):
                node_overlaps += 1
            second_title = strip_mc_formatting(
                next((title for title in second.titles.values() if title), second.id)
            )
            second_label = (
                second.x - min(len(second_title) * 0.038, 1.8),
                second.y + second_radius + 0.12,
                second.x + min(len(second_title) * 0.038, 1.8),
                second.y + second_radius + 0.34,
            )
            if rectangles_overlap(first_label, second_label):
                label_overlaps += 1

    quest_by_id = {quest.id: quest for quest in quests}
    segments = []
    for quest in quests:
        if quest.hide_dependency_lines:
            continue
        for dependency in quest.dependencies:
            parent = quest_by_id.get(dependency)
            if parent is not None and dependency not in quest.control_points:
                segments.append(
                    (parent.id, quest.id, (parent.x, parent.y), (quest.x, quest.y))
                )
    edge_crossings = 0
    for index, first in enumerate(segments):
        for second in segments[index + 1 :]:
            if {first[0], first[1]} & {second[0], second[1]}:
                continue
            if segments_intersect(first[2], first[3], second[2], second[3]):
                edge_crossings += 1
    return {
        "node_overlaps": node_overlaps,
        "label_overlaps": label_overlaps,
        "edge_crossings": edge_crossings,
    }


def layout_metrics(quests: list[QuestRecord]) -> dict[str, float | int]:
    if not quests:
        return {
            "nodes": 0,
            "edges": 0,
            "width": 0.0,
            "height": 0.0,
            "footprint_per_node": 0.0,
            "mean_nearest_neighbor": 0.0,
            "max_nearest_neighbor": 0.0,
        }
    width = max(quest.x for quest in quests) - min(quest.x for quest in quests)
    height = max(quest.y for quest in quests) - min(quest.y for quest in quests)
    nearest = []
    for quest in quests:
        distances = [
            math.hypot(quest.x - other.x, quest.y - other.y)
            for other in quests
            if other is not quest
        ]
        nearest.append(min(distances, default=0.0))
    return {
        "nodes": len(quests),
        "edges": sum(len(quest.dependencies) for quest in quests),
        "width": width,
        "height": height,
        "footprint_per_node": ((width + 1.0) * (height + 1.0)) / len(quests),
        "mean_nearest_neighbor": statistics.fmean(nearest),
        "max_nearest_neighbor": max(nearest, default=0.0),
    }


def chapter_structure_metrics(quests: list[QuestRecord]) -> dict[str, float | int]:
    task_count = sum(len(quest.tasks) for quest in quests)
    dependency_targets = {
        dependency for quest in quests for dependency in quest.dependencies
    }
    checkmark_only = sum(
        bool(quest.tasks)
        and all(
            str(task.get("type", "")).removeprefix("ftbquests:") == "checkmark"
            for task in quest.tasks
        )
        for quest in quests
    )
    observable = sum(
        any(
            str(task.get("type", "")).removeprefix("ftbquests:") != "checkmark"
            for task in quest.tasks
        )
        for quest in quests
    )
    return {
        "edges": sum(len(quest.dependencies) for quest in quests),
        "leaves": sum(quest.id not in dependency_targets for quest in quests),
        "checkmark_only_quests": checkmark_only,
        "checkmark_only_ratio": checkmark_only / len(quests) if quests else 0.0,
        "observable_quests": observable,
        "observable_quest_ratio": observable / len(quests) if quests else 0.0,
        "tasks_per_quest": task_count / len(quests) if quests else 0.0,
    }


def rectangles_overlap(
    first: tuple[float, float, float, float], second: tuple[float, float, float, float]
) -> bool:
    return (
        first[0] < second[2]
        and first[2] > second[0]
        and first[1] < second[3]
        and first[3] > second[1]
    )


def segments_intersect(
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
    d: tuple[float, float],
) -> bool:
    def orientation(
        p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]
    ) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    first = orientation(a, b, c)
    second = orientation(a, b, d)
    third = orientation(c, d, a)
    fourth = orientation(c, d, b)
    return first * second < 0 and third * fourth < 0


def validate_target(
    target: Path, required_locales: list[str], localization_layout: str = "auto"
) -> tuple[list[str], list[str], dict[str, Any]]:
    errors = []
    warnings = []
    parsed = 0
    for path in collect_snbt_files(target):
        try:
            load_snbt(path)
            parsed += 1
        except ValueError as exc:
            errors.append(str(exc))

    root = find_quest_root(target)
    if required_locales and root is None:
        errors.append(f"could not locate quest root for localization: {target}")
    if root is not None and localization_layout == "flat":
        for locale in required_locales:
            expected = root / "lang" / f"{locale}.snbt"
            if not expected.is_file():
                errors.append(f"flat localization file missing: {expected}")
    chapters, quests = extract_records(target, required_locales, localization_layout)
    all_ids = []
    chapter_group_ids: set[str] = set()
    if root is not None and (root / "chapter_groups.snbt").is_file():
        chapter_groups = load_snbt(root / "chapter_groups.snbt")
        for group in chapter_groups.get("chapter_groups", []):
            group_id = str(group.get("id", ""))
            all_ids.append(group_id)
            chapter_group_ids.add(group_id)
    for chapter_path in chapter_files(target):
        chapter = load_snbt(chapter_path)
        all_ids.append(str(chapter.get("id", "")))
        group_id = str(chapter.get("group", ""))
        if chapter_group_ids and group_id and group_id not in chapter_group_ids:
            errors.append(f"unknown chapter group: {chapter_path} -> {group_id}")
        for quest in chapter.get("quests", []):
            all_ids.append(str(quest.get("id", "")))
            all_ids.extend(str(value.get("id", "")) for value in quest.get("tasks", []))
            all_ids.extend(
                str(value.get("id", "")) for value in quest.get("rewards", [])
            )
        all_ids.extend(
            str(value["id"]) for value in chapter.get("images", []) if "id" in value
        )
        all_ids.extend(
            str(value["id"])
            for value in chapter.get("quest_links", [])
            if "id" in value
        )

    for object_id in all_ids:
        try:
            validate_id(object_id)
        except ValueError as exc:
            errors.append(f"invalid FTB ID {object_id!r}: {exc}")
    invalid_object_ids = {
        object_id for object_id in all_ids if not is_runtime_loadable_id(object_id)
    }
    for object_id, count in Counter(all_ids).items():
        if object_id and count > 1:
            errors.append(f"duplicate FTB ID ({count}): {object_id}")

    quest_ids = {quest.id for quest in quests}
    for chapter_path in chapter_files(target):
        for link in load_snbt(chapter_path).get("quest_links", []):
            if str(link.get("linked_quest", "")) not in quest_ids:
                errors.append(f"unknown quest link: {chapter_path} -> {link.get('linked_quest', '')}")
    known_object_ids = set(quest_ids)
    for path in collect_snbt_files(target):
        if "lang" in path.parts:
            continue
        try:
            known_object_ids.update(collect_hex_id_fields(load_snbt(path)))
        except ValueError:
            pass
    graph = {quest.id: quest.dependencies for quest in quests}
    intended_dependencies = sum(len(quest.dependencies) for quest in quests)
    runtime_loadable_dependencies = sum(
        1
        for quest in quests
        for dependency in quest.dependencies
        if dependency in quest_ids and is_runtime_loadable_id(dependency)
    )
    runtime_predicted_roots = sum(
        not any(
            dependency in quest_ids and is_runtime_loadable_id(dependency)
            for dependency in quest.dependencies
        )
        for quest in quests
    )
    for quest in quests:
        for dependency in quest.dependencies:
            if not ID_PATTERN.fullmatch(dependency) or dependency in {
                "0000000000000000",
                "0000000000000001",
            }:
                errors.append(f"invalid dependency ID: {quest.id} -> {dependency}")
                continue
            if dependency not in known_object_ids:
                errors.append(f"unknown dependency: {quest.id} -> {dependency}")
        for dependency_id, points in quest.control_points.items():
            if dependency_id not in quest.dependencies:
                errors.append(
                    f"control point without dependency: {quest.id} -> {dependency_id}"
                )
            if len(points) != 4:
                errors.append(
                    f"control point list must have four doubles: {quest.id} -> {dependency_id}"
                )
        if not quest.tasks:
            warnings.append(f"quest has no tasks: {quest.id}")
        for locale in required_locales:
            if not quest.titles.get(locale, "").strip():
                errors.append(f"missing {locale} quest title: {quest.id}")

    for cycle in find_cycles(graph):
        errors.append(f"cyclic dependency: {' -> '.join(cycle)}")

    by_chapter: dict[str, list[QuestRecord]] = defaultdict(list)
    for quest in quests:
        by_chapter[quest.chapter_file].append(quest)
    for chapter_path, chapter_quests in by_chapter.items():
        position_counts = Counter((quest.x, quest.y) for quest in chapter_quests)
        for position, count in position_counts.items():
            if count > 1:
                warnings.append(
                    f"overlapping quest centers in {chapter_path}: {position} ({count})"
                )
        layout = layout_diagnostics(chapter_quests)
        if layout["node_overlaps"]:
            warnings.append(
                f"potential node overlaps in {chapter_path}: {layout['node_overlaps']}"
            )
        if layout["label_overlaps"]:
            warnings.append(
                f"potential label overlaps in {chapter_path}: {layout['label_overlaps']}"
            )
        if layout["edge_crossings"]:
            warnings.append(
                f"potential straight-edge crossings in {chapter_path}: {layout['edge_crossings']}"
            )

    for chapter in chapters:
        for locale in required_locales:
            if not chapter["title"].get(locale, "").strip():
                errors.append(f"missing {locale} chapter title: {chapter['id']}")

    runtime_orphaned_titles = 0
    if root is not None:
        for locale in required_locales:
            localization = load_localization(root, locale, localization_layout)
            orphaned = sum(
                1
                for key in localization
                if key.endswith(".title")
                and (match := LOCALIZATION_ID_PATTERN.match(key)) is not None
                and match.group(1) in invalid_object_ids
            )
            runtime_orphaned_titles += orphaned
            if orphaned:
                errors.append(
                    f"runtime-orphaned {locale} titles: {orphaned} key(s) reference unloadable object IDs"
                )
    dropped_dependencies = intended_dependencies - runtime_loadable_dependencies
    if dropped_dependencies:
        errors.append(
            f"runtime would drop {dropped_dependencies}/{intended_dependencies} dependencies because target IDs are unloadable or unresolved"
        )

    depths = graph_depths(quests)
    summary = {
        "parsed_files": parsed,
        "chapters": len(chapters),
        "quests": len(quests),
        "tasks": sum(len(quest.tasks) for quest in quests),
        "rewards": sum(len(quest.rewards) for quest in quests),
        "roots": sum(not quest.dependencies for quest in quests),
        "max_depth": max(depths.values(), default=0),
        "runtime_unloadable_ids": len(invalid_object_ids),
        "runtime_orphaned_titles": runtime_orphaned_titles,
        "intended_dependencies": intended_dependencies,
        "runtime_loadable_dependencies": runtime_loadable_dependencies,
        "runtime_predicted_roots": runtime_predicted_roots,
        **chapter_structure_metrics(quests),
    }
    return errors, warnings, summary


def inspect_target(
    target: Path, locales: list[str], localization_layout: str = "auto"
) -> dict[str, Any]:
    chapters, quests = extract_records(target, locales, localization_layout)
    depths = graph_depths(quests)
    return {
        "chapters": chapters,
        "quests": [
            {
                "id": quest.id,
                "chapter_id": quest.chapter_id,
                "chapter_file": quest.chapter_file,
                "title": quest.titles,
                "description": quest.descriptions,
                "position": [quest.x, quest.y],
                "shape": quest.shape,
                "size": quest.size,
                "dependencies": quest.dependencies,
                "hide_dependency_lines": quest.hide_dependency_lines,
                "depth": depths.get(quest.id),
                "tasks": quest.tasks,
                "rewards": quest.rewards,
                "control_points": quest.control_points,
            }
            for quest in quests
        ],
        "summary": {
            "chapter_count": len(chapters),
            "quest_count": len(quests),
            "task_count": sum(len(quest.tasks) for quest in quests),
            "reward_count": sum(len(quest.rewards) for quest in quests),
            "root_count": sum(not quest.dependencies for quest in quests),
            "max_depth": max(depths.values(), default=0),
            **chapter_structure_metrics(quests),
        },
    }


def render_chapter(path: Path, output: Path, locale: str) -> None:
    _, quests = extract_records(path, [locale], "auto")
    if not quests:
        raise ValueError(f"no quests found in {path}")
    quest_by_id = {quest.id: quest for quest in quests}
    min_x = min(quest.x for quest in quests)
    max_x = max(quest.x for quest in quests)
    min_y = min(quest.y for quest in quests)
    max_y = max(quest.y for quest in quests)
    scale = 90.0
    margin = 100.0
    width = max(600.0, (max_x - min_x) * scale + margin * 2)
    height = max(400.0, (max_y - min_y) * scale + margin * 2)

    def point(x: float, y: float) -> tuple[float, float]:
        return margin + (x - min_x) * scale, margin + (y - min_y) * scale

    edges = []
    for quest in quests:
        if quest.hide_dependency_lines:
            continue
        x2, y2 = point(quest.x, quest.y)
        for dependency in quest.dependencies:
            parent = quest_by_id.get(dependency)
            if parent is None:
                continue
            x1, y1 = point(parent.x, parent.y)
            controls = quest.control_points.get(dependency)
            if controls and len(controls) == 4:
                c1x, c1y = point(controls[0], controls[1])
                c2x, c2y = point(controls[2], controls[3])
                edges.append(
                    f'<path d="M {x1:.1f} {y1:.1f} C {c1x:.1f} {c1y:.1f}, {c2x:.1f} {c2y:.1f}, {x2:.1f} {y2:.1f}" />'
                )
            else:
                edges.append(f'<path d="M {x1:.1f} {y1:.1f} L {x2:.1f} {y2:.1f}" />')

    nodes = []
    for quest in quests:
        x, y = point(quest.x, quest.y)
        title = strip_mc_formatting(quest.titles.get(locale) or quest.id)
        radius = max(22.0, quest.size * 22.0)
        shape = render_shape(quest.shape, x, y, radius)
        nodes.append(
            f'<g class="node">{shape}'
            f'<text x="{x:.1f}" y="{y + radius + 18:.1f}">{html.escape(title)}</text>'
            f"<title>{html.escape(quest.id)} | {html.escape(quest.shape)}</title></g>"
        )

    diagnostics = layout_diagnostics(quests)

    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(path.stem)} quest graph</title>
<style>
body {{ margin: 0; background: #20252b; color: #f5f7fa; font: 14px system-ui, sans-serif; }}
header {{ padding: 16px 24px; border-bottom: 1px solid #414851; }}
header h1 {{ display: inline; font-size: 15px; }}
header span {{ margin-left: 12px; color: #b7c0ca; }}
svg {{ display: block; width: 100%; min-width: {width:.0f}px; height: auto; background: #282e35; }}
.edges path {{ fill: none; stroke: #8c98a5; stroke-width: 3; }}
.node circle, .node rect, .node polygon {{ fill: #3b4652; stroke: #d7dee6; stroke-width: 3; }}
.node text {{ fill: #f5f7fa; text-anchor: middle; font-size: 13px; paint-order: stroke; stroke: #20252b; stroke-width: 4px; }}
</style>
</head>
<body>
<header><h1>{html.escape(path.name)}</h1><span>{len(quests)} quests · locale {html.escape(locale)} · potential node overlaps {diagnostics["node_overlaps"]} · label overlaps {diagnostics["label_overlaps"]} · edge crossings {diagnostics["edge_crossings"]}</span></header>
<main>
<svg viewBox="0 0 {width:.1f} {height:.1f}" role="img" aria-label="FTB Quests graph preview">
<g class="edges">{"".join(edges)}</g>
<g class="nodes">{"".join(nodes)}</g>
</svg>
</main>
</body>
</html>
"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(document, encoding="utf-8")


def render_shape(shape: str, x: float, y: float, radius: float) -> str:
    normalized = shape.lower()
    if normalized in {"square", "rsquare"}:
        rounded = radius * 0.28 if normalized == "rsquare" else 0.0
        return f'<rect x="{x - radius:.1f}" y="{y - radius:.1f}" width="{radius * 2:.1f}" height="{radius * 2:.1f}" rx="{rounded:.1f}" />'
    sides = {"diamond": 4, "hexagon": 6, "octagon": 8}.get(normalized)
    if sides is not None:
        offset = -math.pi / 2 if normalized != "diamond" else -math.pi / 4
        points = " ".join(
            f"{x + math.cos(offset + index * 2 * math.pi / sides) * radius:.1f},{y + math.sin(offset + index * 2 * math.pi / sides) * radius:.1f}"
            for index in range(sides)
        )
        return f'<polygon points="{points}" />'
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" />'


def command_compile(args: argparse.Namespace) -> int:
    spec = load_spec(args.spec)
    result = compile_spec(spec)
    if args.base is None:
        atomic_write_new_directory(result.files, args.output)
    else:
        stage_from_base(result, args.base, args.output)
    errors, warnings, summary = validate_target(args.output, spec.locales, "flat")
    if errors:
        shutil.rmtree(args.output)
        raise ValueError("compiled output failed validation:\n" + "\n".join(errors))
    print(
        json.dumps(
            {
                "output": str(args.output),
                "chapter_id": result.chapter_id,
                "quest_ids": result.quest_ids,
                **summary,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


def command_validate(args: argparse.Namespace) -> int:
    errors, warnings, summary = validate_target(
        args.target, args.require_locale, args.localization_layout
    )
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(json.dumps(summary, indent=2))
    return 1 if errors else 0


def command_roundtrip(args: argparse.Namespace) -> int:
    failures = []
    files = collect_snbt_files(args.target)
    for path in files:
        try:
            original = load_snbt(path)
            reparsed = parse_snbt(dump_snbt(original, comma_sep=False))
            if typed_value(original) != typed_value(reparsed):
                failures.append(f"parser dump mismatch: {path}")
                continue
            assert_ir_roundtrip(original, str(path))
        except Exception as exc:
            failures.append(f"{path}: {exc}")
    for failure in failures:
        print(f"error: {failure}", file=sys.stderr)
    print(
        json.dumps(
            {
                "files": len(files),
                "passed": len(files) - len(failures),
                "failed": len(failures),
            },
            indent=2,
        )
    )
    return 1 if failures else 0


def command_export_ir(args: argparse.Namespace) -> int:
    tag = load_snbt(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(tag_to_ir(tag), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(args.output)
    return 0


def command_import_ir(args: argparse.Namespace) -> int:
    try:
        raw = json.loads(args.source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read typed IR {args.source}: {exc}") from exc
    tag = ir_to_tag(raw)
    if not isinstance(tag, snbt.Compound):
        raise ValueError("top-level typed IR must represent an SNBT compound")
    if args.output.exists():
        raise ValueError(f"output already exists: {args.output}")
    write_tag(args.output, tag)
    print(args.output)
    return 0


def command_runtime_diff(args: argparse.Namespace) -> int:
    locales = args.locale or ["en_us", "ko_kr"]
    for label, target in (("authored", args.authored), ("runtime-saved", args.runtime_saved)):
        errors, _, _ = validate_target(target, locales, "flat")
        if errors:
            raise ValueError(f"{label} quest root failed validation:\n" + "\n".join(errors))
    assert_runtime_equivalent(args.authored, args.runtime_saved, locales)
    report = inspect_target(args.runtime_saved, locales, "flat")["summary"]
    print(
        json.dumps(
            {
                "runtime_equivalent": True,
                "profile": SUPPORTED_FTB_QUESTS_VERSION,
                "locales": locales,
                **report,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def command_compare_layout(args: argparse.Namespace) -> int:
    _, target_quests = extract_records(args.target, [args.locale], "auto")
    _, reference_quests = extract_records(args.reference, [args.locale], "auto")
    target = layout_metrics(target_quests)
    reference = layout_metrics(reference_quests)

    def ratio(key: str) -> float | None:
        denominator = float(reference[key])
        return float(target[key]) / denominator if denominator else None

    footprint_ratio = ratio("footprint_per_node")
    report = {
        "target": target,
        "reference": reference,
        "ratios": {
            "footprint_per_node": footprint_ratio,
            "mean_nearest_neighbor": ratio("mean_nearest_neighbor"),
            "max_nearest_neighbor": ratio("max_nearest_neighbor"),
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if (
        args.max_footprint_ratio is not None
        and footprint_ratio is not None
        and footprint_ratio > args.max_footprint_ratio
    ):
        print(
            f"error: target footprint per node is {footprint_ratio:.3f}x the reference; maximum is {args.max_footprint_ratio:.3f}x",
            file=sys.stderr,
        )
        return 1
    return 0


def command_inspect(args: argparse.Namespace) -> int:
    locales = args.locale or ["en_us"]
    report = inspect_target(args.target, locales, args.localization_layout)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(text + "\n", encoding="utf-8")
    summary = report["summary"]
    print(
        f"chapters={summary['chapter_count']} quests={summary['quest_count']} tasks={summary['task_count']} "
        f"rewards={summary['reward_count']} roots={summary['root_count']} max_depth={summary['max_depth']}"
    )
    for chapter in report["chapters"]:
        title = chapter["title"].get(locales[0], "")
        print(
            f"chapter {chapter['id']} quests={chapter['quest_count']} title={title!r} file={chapter['path']}"
        )
    if not args.json_output:
        print(text)
    return 0


def command_render(args: argparse.Namespace) -> int:
    render_chapter(args.chapter, args.output, args.locale)
    print(args.output)
    return 0


def command_doctor(args: argparse.Namespace) -> int:
    pack = args.pack.resolve()
    pack_toml = pack / "pack.toml"
    mods = pack / "mods"
    if not pack_toml.is_file() or not mods.is_dir():
        raise ValueError(f"not a packwiz pack root: {pack}")
    artifact = None
    artifact_data = None
    for path in sorted(mods.glob("*.pw.toml")):
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        if data.get("name") == "FTB Quests (NeoForge)" or str(
            data.get("name", "")
        ).startswith("FTB Quests"):
            artifact = path
            artifact_data = data
            break
    if artifact is None or artifact_data is None:
        raise ValueError(f"FTB Quests packwiz metadata not found under {mods}")
    filename = str(artifact_data.get("filename", ""))
    match = re.search(r"(\d{4}\.\d+\.\d+)", filename)
    version = match.group(1) if match else "unknown"
    if version != SUPPORTED_FTB_QUESTS_VERSION:
        raise ValueError(
            f"compiler profile mismatch: installed {version}, supported {SUPPORTED_FTB_QUESTS_VERSION}; inspect matching official source before use"
        )
    quest_root = pack / "config" / "ftbquests" / "quests"
    errors, warnings, summary = validate_target(quest_root, args.require_locale, "flat")
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(
        json.dumps(
            {
                "profile": SUPPORTED_FTB_QUESTS_VERSION,
                "artifact": str(artifact.relative_to(pack)),
                "filename": filename,
                "quest_root": str(quest_root),
                **summary,
            },
            indent=2,
        )
    )
    return 1 if errors else 0


def command_migrate_localization(args: argparse.Namespace) -> int:
    migration = migrate_localization(args.quest_root, args.output, args.require_locale)
    errors, warnings, summary = validate_target(
        args.output, args.require_locale, "flat"
    )
    if errors:
        shutil.rmtree(args.output)
        raise ValueError("migrated output failed validation:\n" + "\n".join(errors))
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    print(json.dumps({"output": str(args.output), **migration, **summary}, indent=2))
    return 0


def command_migrate_ids(args: argparse.Namespace) -> int:
    migration = migrate_runtime_ids(args.quest_root, args.output)
    errors, warnings, summary = validate_target(
        args.output, args.require_locale, "flat"
    )
    if errors:
        shutil.rmtree(args.output)
        raise ValueError("migrated output failed validation:\n" + "\n".join(errors))
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    print(json.dumps({"output": str(args.output), **migration, **summary}, indent=2))
    return 0


def command_verify_resources(args: argparse.Namespace) -> int:
    summary = verify_spec_resources(load_spec(args.spec), args.jar)
    print(json.dumps({"jar": str(args.jar), **summary}, indent=2))
    return 0


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    subparsers = result.add_subparsers(dest="command", required=True)

    compile_parser = subparsers.add_parser(
        "compile", help="compile strict YAML intent into a new staging directory"
    )
    compile_parser.add_argument("spec", type=Path)
    compile_parser.add_argument("--base", type=Path)
    compile_parser.add_argument("--output", type=Path, required=True)
    compile_parser.set_defaults(func=command_compile)

    inspect_parser = subparsers.add_parser(
        "inspect", help="emit a semantic quest graph report"
    )
    inspect_parser.add_argument("target", type=Path)
    inspect_parser.add_argument("--locale", action="append")
    inspect_parser.add_argument(
        "--localization-layout", choices=["auto", "flat", "nested"], default="auto"
    )
    inspect_parser.add_argument("--json-output", type=Path)
    inspect_parser.set_defaults(func=command_inspect)

    validate_parser = subparsers.add_parser(
        "validate",
        help="validate syntax, IDs, graph, localization, and mechanical invariants",
    )
    validate_parser.add_argument("target", type=Path)
    validate_parser.add_argument("--require-locale", action="append", default=[])
    validate_parser.add_argument(
        "--localization-layout", choices=["auto", "flat", "nested"], default="auto"
    )
    validate_parser.set_defaults(func=command_validate)

    roundtrip_parser = subparsers.add_parser(
        "roundtrip", help="prove parse-dump-parse typed AST equivalence"
    )
    roundtrip_parser.add_argument("target", type=Path)
    roundtrip_parser.set_defaults(func=command_roundtrip)

    export_ir_parser = subparsers.add_parser(
        "export-ir", help="convert one SNBT compound to lossless typed JSON IR"
    )
    export_ir_parser.add_argument("source", type=Path)
    export_ir_parser.add_argument("--output", type=Path, required=True)
    export_ir_parser.set_defaults(func=command_export_ir)

    import_ir_parser = subparsers.add_parser(
        "import-ir", help="convert lossless typed JSON IR back to SNBT"
    )
    import_ir_parser.add_argument("source", type=Path)
    import_ir_parser.add_argument("--output", type=Path, required=True)
    import_ir_parser.set_defaults(func=command_import_ir)

    runtime_parser = subparsers.add_parser(
        "runtime-diff",
        help="compare authored quests with files saved by the exact FTB Quests runtime",
    )
    runtime_parser.add_argument("authored", type=Path)
    runtime_parser.add_argument("runtime_saved", type=Path)
    runtime_parser.add_argument("--locale", action="append")
    runtime_parser.set_defaults(func=command_runtime_diff)

    layout_parser = subparsers.add_parser(
        "compare-layout",
        help="report spacing metrics for a target and benchmark without judging UI quality",
    )
    layout_parser.add_argument("target", type=Path)
    layout_parser.add_argument("reference", type=Path)
    layout_parser.add_argument("--locale", default="en_us")
    layout_parser.add_argument("--max-footprint-ratio", type=float)
    layout_parser.set_defaults(func=command_compare_layout)

    render_parser = subparsers.add_parser(
        "render", help="render an approximate diagnostic HTML graph preview"
    )
    render_parser.add_argument("chapter", type=Path)
    render_parser.add_argument("--output", type=Path, required=True)
    render_parser.add_argument("--locale", default="en_us")
    render_parser.set_defaults(func=command_render)

    doctor_parser = subparsers.add_parser(
        "doctor", help="verify the installed artifact matches this compiler profile"
    )
    doctor_parser.add_argument("pack", type=Path)
    doctor_parser.add_argument(
        "--require-locale", action="append", default=["en_us", "ko_kr"]
    )
    doctor_parser.set_defaults(func=command_doctor)

    migrate_parser = subparsers.add_parser(
        "migrate-localization",
        help="flatten legacy localization shards into a new staging root",
    )
    migrate_parser.add_argument("quest_root", type=Path)
    migrate_parser.add_argument("--output", type=Path, required=True)
    migrate_parser.add_argument("--require-locale", action="append", default=[])
    migrate_parser.set_defaults(func=command_migrate_localization)

    migrate_ids_parser = subparsers.add_parser(
        "migrate-ids",
        help="map legacy unsigned-long object IDs into the runtime-loadable range",
    )
    migrate_ids_parser.add_argument("quest_root", type=Path)
    migrate_ids_parser.add_argument("--output", type=Path, required=True)
    migrate_ids_parser.add_argument("--require-locale", action="append", default=[])
    migrate_ids_parser.set_defaults(func=command_migrate_ids)

    resource_parser = subparsers.add_parser(
        "verify-resources",
        help="verify authored advancement and item references against an exact JAR",
    )
    resource_parser.add_argument("spec", type=Path)
    resource_parser.add_argument("--jar", type=Path, required=True)
    resource_parser.set_defaults(func=command_verify_resources)
    return result


def main() -> int:
    args = parser().parse_args()
    try:
        return args.func(args)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
