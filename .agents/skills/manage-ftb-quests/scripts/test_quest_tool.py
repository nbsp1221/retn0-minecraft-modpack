#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = [
#   "ftb-snbt-lib==0.4.1",
#   "pydantic==2.11.9",
#   "PyYAML==6.0.2",
# ]
# ///
"""Regression tests for the deterministic FTB Quests tool."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import yaml


sys.dont_write_bytecode = True
SCRIPT = Path(__file__).with_name("quest_tool.py")
SPEC = importlib.util.spec_from_file_location("quest_tool", SCRIPT)
assert SPEC and SPEC.loader
quest_tool = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = quest_tool
SPEC.loader.exec_module(quest_tool)


def valid_document() -> dict:
    return {
        "schema_version": 1,
        "namespace": "test-pack",
        "locales": ["en_us", "ko_kr"],
        "chapter": {
            "key": "test",
            "filename": "test",
            "group": "A000000000000001",
            "order_index": 0,
            "title": {"en_us": "Test", "ko_kr": "테스트"},
            "quests": [
                {
                    "key": "root",
                    "position": [0.0, 0.0],
                    "title": {"en_us": "Root", "ko_kr": "시작"},
                    "tasks": [{"key": "check", "type": "checkmark"}],
                },
                {
                    "key": "child",
                    "position": [2.0, 0.0],
                    "title": {"en_us": "Child", "ko_kr": "후속"},
                    "dependencies": [{"quest": "root"}],
                    "tasks": [
                        {
                            "key": "item",
                            "type": "item",
                            "fields": {
                                "item": {"id": "minecraft:iron_ingot", "count": 1}
                            },
                        }
                    ],
                },
            ],
        },
    }


class QuestToolTest(unittest.TestCase):
    def model(self, document: dict | None = None):
        return quest_tool.AuthoringSpec.model_validate(document or valid_document())

    def test_ids_are_stable_and_valid(self):
        first = quest_tool.compile_spec(self.model())
        second = quest_tool.compile_spec(self.model())
        self.assertEqual(first.chapter_id, second.chapter_id)
        self.assertEqual(first.quest_ids, second.quest_ids)
        self.assertRegex(first.chapter_id, r"^[0-9A-F]{16}$")

    def test_compile_roundtrip_and_flat_localization(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            output = Path(parent) / "staging"
            quest_tool.atomic_write_new_directory(result.files, output)
            self.assertTrue((output / "lang" / "en_us.snbt").is_file())
            self.assertFalse((output / "lang" / "en_us").exists())
            errors, _, summary = quest_tool.validate_target(
                output, ["en_us", "ko_kr"], "flat"
            )
            self.assertEqual(errors, [])
            self.assertEqual(summary["quests"], 2)
            with self.assertRaises(ValueError):
                quest_tool.atomic_write_new_directory(result.files, output)

    def test_stage_from_base_preserves_unrelated_localization(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            parent_path = Path(parent)
            base = parent_path / "base"
            output = parent_path / "output"
            quest_tool.atomic_write_new_directory(result.files, base)
            english = quest_tool.load_snbt(base / "lang" / "en_us.snbt")
            english["quest.FFFFFFFFFFFFFFFF.title"] = quest_tool.snbt.String(
                "Unrelated"
            )
            quest_tool.write_tag(base / "lang" / "en_us.snbt", english)
            quest_tool.stage_from_base(result, base, output)
            merged = quest_tool.load_snbt(output / "lang" / "en_us.snbt")
            self.assertEqual(str(merged["quest.FFFFFFFFFFFFFFFF.title"]), "Unrelated")

    def test_stage_from_base_rejects_chapter_id_change(self):
        result = quest_tool.compile_spec(self.model())
        changed_document = valid_document()
        changed_document["chapter"]["id"] = "AAAAAAAAAAAAAAAA"
        changed = quest_tool.compile_spec(self.model(changed_document))
        with tempfile.TemporaryDirectory() as parent:
            parent_path = Path(parent)
            base = parent_path / "base"
            quest_tool.atomic_write_new_directory(result.files, base)
            with self.assertRaises(ValueError):
                quest_tool.stage_from_base(changed, base, parent_path / "output")

    def test_migrate_nested_localization_to_flat_layout(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            parent_path = Path(parent)
            base = parent_path / "base"
            output = parent_path / "output"
            quest_tool.atomic_write_new_directory(result.files, base)
            for locale in ("en_us", "ko_kr"):
                flat = base / "lang" / f"{locale}.snbt"
                nested = base / "lang" / locale / "test.snbt"
                nested.parent.mkdir(parents=True)
                flat.rename(nested)

            migration = quest_tool.migrate_localization(
                base, output, ["en_us", "ko_kr"]
            )

            self.assertEqual(migration["locales"], 2)
            self.assertEqual(migration["source_files"], 2)
            self.assertTrue((output / "lang" / "en_us.snbt").is_file())
            self.assertFalse((output / "lang" / "en_us").exists())
            errors, _, _ = quest_tool.validate_target(
                output, ["en_us", "ko_kr"], "flat"
            )
            self.assertEqual(errors, [])

    def test_migrate_localization_rejects_conflicting_keys(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            parent_path = Path(parent)
            base = parent_path / "base"
            output = parent_path / "output"
            quest_tool.atomic_write_new_directory(result.files, base)
            nested = base / "lang" / "en_us" / "conflict.snbt"
            nested.parent.mkdir(parents=True)
            chapter_key = f"chapter.{result.chapter_id}.title"
            conflicting = quest_tool.snbt.Compound()
            conflicting[chapter_key] = quest_tool.snbt.String("Different")
            quest_tool.write_tag(nested, conflicting)

            with self.assertRaisesRegex(ValueError, "conflicting localization key"):
                quest_tool.migrate_localization(base, output, ["en_us", "ko_kr"])
            self.assertFalse(output.exists())

    def test_rejects_cycle(self):
        document = valid_document()
        document["chapter"]["quests"][0]["dependencies"] = [{"quest": "child"}]
        with self.assertRaises(ValueError):
            self.model(document)

    def test_rejects_missing_locale(self):
        document = valid_document()
        del document["chapter"]["quests"][0]["title"]["ko_kr"]
        with self.assertRaises(ValueError):
            self.model(document)

    def test_rejects_duplicate_position(self):
        document = valid_document()
        document["chapter"]["quests"][1]["position"] = [0.0, 0.0]
        with self.assertRaises(ValueError):
            self.model(document)

    def test_allows_task_keys_to_repeat_across_quests(self):
        document = valid_document()
        document["chapter"]["quests"][1]["tasks"][0]["key"] = "check"
        self.model(document)

    def test_rejects_duplicate_task_keys_within_one_quest(self):
        document = valid_document()
        document["chapter"]["quests"][0]["tasks"].append(
            {"key": "check", "type": "checkmark"}
        )
        with self.assertRaisesRegex(ValueError, "task key in quest root"):
            self.model(document)

    def test_rejects_unknown_schema_field(self):
        document = valid_document()
        document["chapter"]["quests"][0]["typo_shape"] = "circle"
        with self.assertRaises(Exception):
            self.model(document)

    def test_rejects_reserved_field_override(self):
        document = valid_document()
        document["chapter"]["quests"][0]["fields"] = {"dependencies": []}
        with self.assertRaises(ValueError):
            self.model(document)

    def test_explicit_numeric_wrappers(self):
        self.assertIsInstance(quest_tool.to_tag({"$long": 5}), quest_tool.snbt.Long)
        self.assertIsInstance(quest_tool.to_tag({"$float": 0.5}), quest_tool.snbt.Float)
        with self.assertRaises(ValueError):
            quest_tool.to_tag({"$bool": 1})

    def test_builtin_task_reward_numeric_types_are_profiled(self):
        task = quest_tool.snbt.Compound()
        reward = quest_tool.snbt.Compound()
        quest_tool.merge_task_reward_fields(task, {"count": 2}, "task", "item", "task")
        quest_tool.merge_task_reward_fields(
            reward, {"count": 2}, "reward", "item", "reward"
        )
        self.assertIsInstance(task["count"], quest_tool.snbt.Long)
        self.assertIsInstance(reward["count"], quest_tool.snbt.Integer)

    def test_localizes_chapter_tasks_and_rewards(self):
        document = valid_document()
        document["chapter"]["description"] = {"en_us": ["Overview"], "ko_kr": ["개요"]}
        document["chapter"]["quests"][0]["tasks"][0]["title"] = {
            "en_us": "Confirm",
            "ko_kr": "확인",
        }
        document["chapter"]["quests"][1]["rewards"] = [
            {
                "key": "xp",
                "type": "xp",
                "title": {"en_us": "Experience", "ko_kr": "경험치"},
                "fields": {"xp": 10},
            }
        ]
        result = quest_tool.compile_spec(self.model(document))
        english = result.files[Path("lang/en_us.snbt")]
        self.assertIn(f"chapter.{result.chapter_id}.chapter_subtitle", english)
        self.assertTrue(
            any(key.startswith("task.") and key.endswith(".title") for key in english)
        )
        self.assertTrue(
            any(key.startswith("reward.") and key.endswith(".title") for key in english)
        )

    def test_unknown_numeric_fields_fail_closed(self):
        with self.assertRaises(ValueError):
            quest_tool.merge_task_reward_fields(
                quest_tool.snbt.Compound(), {"mystery": 2}, "task", "item", "task"
            )
        with self.assertRaises(ValueError):
            quest_tool.merge_task_reward_fields(
                quest_tool.snbt.Compound(),
                {"amount": 2},
                "task",
                "addon:custom",
                "task",
            )
        target = quest_tool.snbt.Compound()
        quest_tool.merge_task_reward_fields(
            target, {"amount": {"$long": 2}}, "task", "addon:custom", "task"
        )
        self.assertIsInstance(target["amount"], quest_tool.snbt.Long)

    def test_verifies_advancement_and_item_resources_in_exact_jar(self):
        document = valid_document()
        document["chapter"]["icon"] = "example:chapter_icon"
        document["chapter"]["quests"][0]["tasks"][0] = {
            "key": "advancement",
            "type": "advancement",
            "fields": {"advancement": "example:start", "criterion": ""},
        }
        with tempfile.TemporaryDirectory() as parent:
            jar = Path(parent) / "content.jar"
            with zipfile.ZipFile(jar, "w") as archive:
                archive.writestr("data/example/advancement/start.json", "{}")
                archive.writestr("assets/example/models/item/chapter_icon.json", "{}")
                archive.writestr("assets/minecraft/models/item/iron_ingot.json", "{}")

            summary = quest_tool.verify_spec_resources(self.model(document), jar)

            self.assertEqual(summary, {"advancements": 1, "items": 2})

    def test_rejects_missing_authored_resources(self):
        document = valid_document()
        document["chapter"]["quests"][0]["tasks"][0] = {
            "key": "advancement",
            "type": "advancement",
            "fields": {"advancement": "example:missing", "criterion": ""},
        }
        with tempfile.TemporaryDirectory() as parent:
            jar = Path(parent) / "content.jar"
            with zipfile.ZipFile(jar, "w"):
                pass

            with self.assertRaisesRegex(ValueError, "example:missing"):
                quest_tool.verify_spec_resources(self.model(document), jar)

    def test_yaml_template_loads(self):
        template = SCRIPT.parent.parent / "assets" / "chapter.example.yaml"
        document = yaml.safe_load(template.read_text(encoding="utf-8"))
        self.model(document)


if __name__ == "__main__":
    unittest.main()
