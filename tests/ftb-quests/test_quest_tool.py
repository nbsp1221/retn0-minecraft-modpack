#!/usr/bin/env python3
"""Regression tests for the deterministic FTB Quests tool."""

from __future__ import annotations

import importlib.util
import io
import json
import stat
import shutil
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import yaml


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/quest_tool.py"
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
            "group": "2000000000000001",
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
    def test_task_and_reward_icons_use_the_same_item_format_as_quests(self):
        document = valid_document()
        quest = document["chapter"]["quests"][0]
        quest["icon"] = "minecraft:iron_ingot"
        quest["tasks"][0]["fields"] = {"icon": quest["icon"]}
        quest["rewards"] = [
            {"key": "xp", "type": "xp", "fields": {"icon": {"id": quest["icon"]}}}
        ]
        compiled = quest_tool.compile_spec(self.model(document)).chapter["quests"][0]
        self.assertEqual(compiled["icon"]["id"], quest["icon"])
        for kind in ("tasks", "rewards"):
            self.assertEqual(compiled[kind][0]["icon"], compiled["icon"])

    def test_doctor_matches_selected_pack(self):
        pack = ROOT / "stacks/1.21.1/pack"
        args = quest_tool.parser().parse_args(["doctor", str(pack)])
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            self.assertEqual(args.func(args), 0, errors.getvalue())
        report = json.loads(output.getvalue())
        self.assertIn(report["profile"], report["filename"])

    def test_quest_link_preserves_target_without_duplicating_tasks(self):
        document = valid_document()
        document["external_quests"] = {"previous.exit": "1234567890ABCDEF"}
        document["chapter"]["quest_links"] = [{"key": "previous", "quest": "previous.exit", "position": [2.5, -1], "size": 1.5}]
        result = quest_tool.compile_spec(self.model(document))
        link = result.chapter["quest_links"][0]
        self.assertEqual(str(link["linked_quest"]), "1234567890ABCDEF")
        self.assertIsInstance(link["x"], quest_tool.snbt.Double)
        self.assertIsInstance(link["size"], quest_tool.snbt.Double)
        self.assertEqual(len(result.chapter["quests"]), 2)
        self.assertNotIn("tasks", link)
        self.assertEqual(quest_tool.typed_value(result.chapter), quest_tool.typed_value(quest_tool.parse_snbt(quest_tool.snbt.dumps(result.chapter))))

    def test_quest_link_requires_declared_target(self):
        document = valid_document()
        document["chapter"]["quest_links"] = [{"key": "lost", "quest": "missing", "position": [0, 0]}]
        with self.assertRaisesRegex(ValueError, "unknown quest link"):
            self.model(document)

    def test_explicit_external_dependency_is_preserved(self):
        document = valid_document()
        document["external_quests"] = {"previous.exit": "1234567890ABCDEF"}
        document["chapter"]["quests"][0]["dependencies"] = [{"quest": "previous.exit"}]
        result = quest_tool.compile_spec(self.model(document))
        self.assertEqual(list(result.chapter["quests"][0]["dependencies"]), ["1234567890ABCDEF"])

    def test_external_dependency_cannot_shadow_local_key(self):
        document = valid_document()
        document["external_quests"] = {"root": "1234567890ABCDEF"}
        with self.assertRaisesRegex(ValueError, "shadow"):
            self.model(document)

    def test_external_dependency_requires_runtime_id(self):
        document = valid_document()
        document["external_quests"] = {"previous.exit": "FFFFFFFFFFFFFFFF"}
        with self.assertRaises(ValueError):
            self.model(document)

    def model(self, document: dict | None = None):
        return quest_tool.AuthoringSpec.model_validate(document or valid_document())

    def test_ids_are_stable_and_valid(self):
        first = quest_tool.compile_spec(self.model())
        second = quest_tool.compile_spec(self.model())
        self.assertEqual(first.chapter_id, second.chapter_id)
        self.assertEqual(first.quest_ids, second.quest_ids)
        self.assertRegex(first.chapter_id, r"^[0-7][0-9A-F]{15}$")
        self.assertGreater(int(first.chapter_id, 16), 1)

    def test_generated_ids_always_fit_positive_signed_java_long(self):
        generated = {
            quest_tool.stable_id("qualification", "quest", f"node-{index}")
            for index in range(10_000)
        }
        self.assertEqual(len(generated), 10_000)
        self.assertTrue(all(1 < int(value, 16) <= 0x7FFF_FFFF_FFFF_FFFF for value in generated))

    def test_rejects_unsigned_high_bit_and_reserved_ids(self):
        for invalid in (
            "8000000000000000",
            "FFFFFFFFFFFFFFFF",
            "0000000000000000",
            "0000000000000001",
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                quest_tool.validate_id(invalid)

    def test_compile_roundtrip_and_flat_localization(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            output = Path(parent) / "staging"
            quest_tool.atomic_write_new_directory(result.files, output)
            self.assertTrue((output / "lang" / "en_us.snbt").is_file())
            self.assertFalse((output / "lang" / "en_us").exists())
            self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o755)
            self.assertEqual(
                stat.S_IMODE((output / "lang" / "en_us.snbt").stat().st_mode),
                0o644,
            )
            errors, _, summary = quest_tool.validate_target(
                output, ["en_us", "ko_kr"], "flat"
            )
            self.assertEqual(errors, [])
            self.assertEqual(summary["quests"], 2)
            self.assertEqual(summary["checkmark_only_quests"], 1)
            self.assertEqual(summary["observable_quests"], 1)
            self.assertEqual(summary["edges"], 1)
            self.assertEqual(summary["leaves"], 1)
            with self.assertRaises(ValueError):
                quest_tool.atomic_write_new_directory(result.files, output)

    def test_only_whole_book_validation_rejects_translations_of_removed_objects(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "quests"
            quest_tool.atomic_write_new_directory(result.files, root)
            stale = {
                "en_us": "quest.70000000000000AA.quest_desc",
                "ko_kr": "task.70000000000000BB.title",
            }
            for locale, key in stale.items():
                path = root / "lang" / f"{locale}.snbt"
                language = quest_tool.load_snbt(path)
                language[key] = quest_tool.snbt.String("Removed")
                language["custom.label"] = quest_tool.snbt.String("Shared")
                quest_tool.write_tag(path, language)

            chapter = root / "chapters" / "test.snbt"
            self.assertEqual(quest_tool.validate_target(chapter, list(stale), "flat")[0], [])
            errors, _, _ = quest_tool.validate_target(root, list(stale), "flat")
            self.assertEqual(len(errors), len(stale))
            for locale, key in stale.items():
                self.assertTrue(any(locale in error and key in error for error in errors))

    def test_stage_from_base_preserves_unrelated_localization(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            parent_path = Path(parent)
            base = parent_path / "base"
            output = parent_path / "output"
            quest_tool.atomic_write_new_directory(result.files, base)
            english = quest_tool.load_snbt(base / "lang" / "en_us.snbt")
            english["quest.70000000000000AA.title"] = quest_tool.snbt.String(
                "Unrelated"
            )
            quest_tool.write_tag(base / "lang" / "en_us.snbt", english)
            quest_tool.stage_from_base(result, base, output)
            merged = quest_tool.load_snbt(output / "lang" / "en_us.snbt")
            self.assertEqual(str(merged["quest.70000000000000AA.title"]), "Unrelated")

    def test_stage_from_base_rejects_chapter_id_change(self):
        result = quest_tool.compile_spec(self.model())
        changed_document = valid_document()
        changed_document["chapter"]["id"] = "3AAAAAAAAAAAAAAA"
        changed = quest_tool.compile_spec(self.model(changed_document))
        with tempfile.TemporaryDirectory() as parent:
            parent_path = Path(parent)
            base = parent_path / "base"
            quest_tool.atomic_write_new_directory(result.files, base)
            with self.assertRaises(ValueError):
                quest_tool.stage_from_base(changed, base, parent_path / "output")

    def test_stage_from_base_drops_translations_for_removed_objects(self):
        document = valid_document()
        label = {"en_us": "Old", "ko_kr": "이전"}
        child = document["chapter"]["quests"][1]
        child["description"] = child["subtitle"] = label
        child["tasks"][0]["title"] = label
        child["rewards"] = [
            {"key": "bonus", "type": "xp", "title": label, "fields": {"xp": 1}}
        ]
        document["chapter"]["images"] = [
            {
                "key": "old",
                "position": [1, 1],
                "size": [1, 1],
                "image": "test:old",
                "title": label,
            }
        ]
        previous = quest_tool.compile_spec(self.model(document))
        document["chapter"]["quests"].pop()
        document["chapter"]["images"].clear()
        revised = quest_tool.compile_spec(self.model(document))
        with tempfile.TemporaryDirectory() as parent:
            base, output = Path(parent) / "base", Path(parent) / "output"
            quest_tool.atomic_write_new_directory(previous.files, base)
            quest_tool.stage_from_base(revised, base, output)
            for locale in document["locales"]:
                relative = Path("lang") / f"{locale}.snbt"
                self.assertEqual(quest_tool.load_snbt(base / relative), previous.files[relative])
                self.assertEqual(quest_tool.load_snbt(output / relative), revised.files[relative])

    def test_stage_from_base_removes_omitted_copy_without_touching_other_quests(self):
        result = quest_tool.compile_spec(self.model())
        quest_id = next(iter(result.quest_ids.values()))
        stale_key = f"quest.{quest_id}.quest_subtitle"
        self.assertNotIn(stale_key, result.files[Path("lang/en_us.snbt")])
        with tempfile.TemporaryDirectory() as parent:
            base, output = Path(parent) / "base", Path(parent) / "output"
            quest_tool.atomic_write_new_directory(result.files, base)
            for locale in ("en_us", "ko_kr"):
                path = base / "lang" / f"{locale}.snbt"
                language = quest_tool.load_snbt(path)
                language[stale_key] = quest_tool.snbt.String("Old optional label")
                language["quest.70000000000000AA.quest_subtitle"] = quest_tool.snbt.String("Protected")
                quest_tool.write_tag(path, language)
            quest_tool.stage_from_base(result, base, output)
            for locale in ("en_us", "ko_kr"):
                language = quest_tool.load_snbt(output / "lang" / f"{locale}.snbt")
                original = quest_tool.load_snbt(base / "lang" / f"{locale}.snbt")
                self.assertNotIn(stale_key, language)
                self.assertEqual(str(language["quest.70000000000000AA.quest_subtitle"]), "Protected")
                self.assertEqual(list(language), [key for key in original if key != stale_key])
            again = Path(parent) / "again"
            quest_tool.stage_from_base(result, output, again)
            for locale in ("en_us", "ko_kr"):
                relative = Path("lang") / f"{locale}.snbt"
                self.assertEqual((output / relative).read_bytes(), (again / relative).read_bytes())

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

    def test_reports_duplicate_position_as_layout_evidence(self):
        document = valid_document()
        document["chapter"]["quests"][1]["position"] = [0.0, 0.0]
        result = quest_tool.compile_spec(self.model(document))
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "quests"
            quest_tool.atomic_write_new_directory(result.files, root)
            errors, warnings, _ = quest_tool.validate_target(
                root, ["en_us", "ko_kr"], "flat"
            )
            self.assertEqual(errors, [])
            self.assertTrue(
                any("overlapping quest centers" in warning for warning in warnings)
            )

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
        for name, key in (
            ("currency", "amount"),
            ("random", "table_id"),
            ("choice", "table_id"),
            ("loot", "table_id"),
            ("all_table", "table_id"),
        ):
            with self.subTest(reward=name):
                target = quest_tool.snbt.Compound()
                quest_tool.merge_task_reward_fields(target, {key: 2**32}, "reward", name, name)
                self.assertIsInstance(target[key], quest_tool.snbt.Long)
                self.assertEqual(int(target[key]), 2**32)

    def test_interaction_task_has_two_string_fields_and_no_count(self):
        target = quest_tool.snbt.Compound()
        fields = {"interaction_type": "block", "to_interact": "minecraft:furnace"}
        quest_tool.merge_task_reward_fields(
            target, fields, "task", "ftbquests:interaction", "task"
        )
        self.assertEqual(target, fields)
        with self.assertRaisesRegex(ValueError, "unknown numeric field"):
            quest_tool.merge_task_reward_fields(
                target, {"count": 2}, "task", "interaction", "task"
            )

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
            "fields": {"advancement": "example:start", "criterion": "", "icon": "example:task_icon"},
        }
        with tempfile.TemporaryDirectory() as parent:
            jar = Path(parent) / "content.jar"
            with zipfile.ZipFile(jar, "w") as archive:
                archive.writestr("data/example/advancement/start.json", "{}")
                archive.writestr("assets/example/models/item/chapter_icon.json", "{}")
                archive.writestr("assets/example/models/item/task_icon.json", "{}")
                archive.writestr("assets/minecraft/models/item/iron_ingot.json", "{}")

            summary = quest_tool.verify_spec_resources(self.model(document), jar)

            self.assertEqual(summary, {"advancements": 1, "items": 3})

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

    def test_lossless_typed_ir_covers_all_snbt_tag_kinds(self):
        original = quest_tool.parse_snbt(
            '''{
                byte: 1b
                short: 2s
                integer: 3
                long: 4L
                float: 1.25f
                double: -0.0d
                truth: true
                text: "한글 and English"
                single_quoted: 'safe string'
                list: [1, 2, 3]
                empty: []
                bytes: [B; 1b, -2b]
                ints: [I; 1, -2]
                longs: [L; 1L, -2L]
                nested: {"minecraft:potion_contents": "value"}
            }'''
        )
        ir = quest_tool.tag_to_ir(original)
        rebuilt = quest_tool.ir_to_tag(ir)
        self.assertEqual(quest_tool.typed_value(original), quest_tool.typed_value(rebuilt))

    def test_typed_ir_fails_closed_on_type_loss(self):
        with self.assertRaisesRegex(ValueError, "list element type mismatch"):
            quest_tool.ir_to_tag(
                {"type": "list", "element_type": "long", "value": []}
            )
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            quest_tool.ir_to_tag(
                {
                    "type": "compound",
                    "value": [
                        {"key": "x", "value": {"type": "integer", "value": 1}},
                        {"key": "x", "value": {"type": "integer", "value": 2}},
                    ],
                }
            )

    def test_deliberately_broken_fixtures_fail_with_expected_diagnostic(self):
        fixture_path = ROOT / "tests" / "ftb-quests" / "fixtures" / "invalid-cases.json"
        cases = json.loads(fixture_path.read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(case=case["name"]), tempfile.TemporaryDirectory() as parent:
                root = Path(parent) / "quests"
                result = quest_tool.compile_spec(self.model())
                quest_tool.atomic_write_new_directory(result.files, root)
                chapter_path = root / "chapters" / "test.snbt"
                chapter = quest_tool.load_snbt(chapter_path)
                quests = chapter["quests"]
                mutation = case["mutation"]
                if mutation == "high_bit_chapter_id":
                    chapter["id"] = quest_tool.snbt.String("8000000000000002")
                elif mutation == "high_bit_quest_id":
                    quests[0]["id"] = quest_tool.snbt.String("F000000000000002")
                elif mutation == "reserved_task_id":
                    quests[0]["tasks"][0]["id"] = quest_tool.snbt.String("0000000000000001")
                elif mutation == "high_bit_dependency":
                    quests[1]["dependencies"] = quest_tool.snbt.List(
                        [quest_tool.snbt.String("A000000000000003")]
                    )
                elif mutation == "missing_dependency":
                    quests[1]["dependencies"] = quest_tool.snbt.List(
                        [quest_tool.snbt.String("7000000000000003")]
                    )
                elif mutation == "duplicate_quest_id":
                    quests[1]["id"] = quest_tool.snbt.String(str(quests[0]["id"]))
                elif mutation == "dependency_cycle":
                    quests[0]["dependencies"] = quest_tool.snbt.List(
                        [quest_tool.snbt.String(str(quests[1]["id"]))]
                    )
                elif mutation == "missing_english_title":
                    english = quest_tool.load_snbt(root / "lang" / "en_us.snbt")
                    del english[f"quest.{quests[0]['id']}.title"]
                    quest_tool.write_tag(root / "lang" / "en_us.snbt", english)
                elif mutation == "nested_localization":
                    flat = root / "lang" / "en_us.snbt"
                    nested = root / "lang" / "en_us" / "test.snbt"
                    nested.parent.mkdir(parents=True)
                    shutil.move(flat, nested)
                elif mutation == "high_bit_chapter_group":
                    invalid_group = "B000000000000004"
                    chapter["group"] = quest_tool.snbt.String(invalid_group)
                    groups = quest_tool.snbt.Compound(
                        {
                            "chapter_groups": quest_tool.snbt.List(
                                [
                                    quest_tool.snbt.Compound(
                                        {"id": quest_tool.snbt.String(invalid_group)}
                                    )
                                ]
                            )
                        }
                    )
                    quest_tool.write_tag(root / "chapter_groups.snbt", groups)
                elif mutation == "malformed_snbt":
                    (root / "chapters" / "malformed.snbt").write_text(
                        "{ id: ", encoding="utf-8"
                    )
                else:
                    self.fail(f"unknown fixture mutation: {mutation}")

                if mutation not in {"missing_english_title", "nested_localization", "malformed_snbt"}:
                    quest_tool.write_tag(chapter_path, chapter)
                errors, _, _ = quest_tool.validate_target(
                    root, ["en_us", "ko_kr"], "flat"
                )
                self.assertTrue(
                    any(case["expect"] in error for error in errors),
                    f"expected {case['expect']!r}, got {errors!r}",
                )

    def test_runtime_diff_normalizes_only_known_empty_collections(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            authored = Path(parent) / "authored"
            runtime = Path(parent) / "runtime"
            quest_tool.atomic_write_new_directory(result.files, authored)
            shutil.copytree(authored, runtime)
            chapter_path = runtime / "chapters" / "test.snbt"
            chapter = quest_tool.load_snbt(chapter_path)
            chapter["images"] = quest_tool.snbt.List()
            chapter["quest_links"] = quest_tool.snbt.List()
            for quest in chapter["quests"]:
                if not quest["rewards"]:
                    del quest["rewards"]
            quest_tool.write_tag(chapter_path, chapter)
            quest_tool.assert_runtime_equivalent(
                authored, runtime, ["en_us", "ko_kr"]
            )

            changed = quest_tool.load_snbt(chapter_path)
            changed["quests"][1]["dependencies"] = quest_tool.snbt.List(
                [quest_tool.snbt.String("7000000000000003")]
            )
            quest_tool.write_tag(chapter_path, changed)
            with self.assertRaisesRegex(ValueError, "runtime changed authored semantics"):
                quest_tool.assert_runtime_equivalent(
                    authored, runtime, ["en_us", "ko_kr"]
                )

    def test_runtime_diff_preserves_explicit_observation_target_type(self):
        with tempfile.TemporaryDirectory() as parent:
            authored = Path(parent) / "authored"
            runtime = Path(parent) / "runtime"
            result = quest_tool.compile_spec(self.model())
            quest_tool.atomic_write_new_directory(result.files, authored)
            path = Path("chapters/test.snbt")
            chapter = quest_tool.load_snbt(authored / path)
            task = chapter["quests"][0]["tasks"][0]
            task["type"] = quest_tool.snbt.String("observation")
            task["observation_type"] = quest_tool.snbt.String("block")
            task["to_observe"] = quest_tool.snbt.String("immersiveengineering:blast_furnace")
            quest_tool.write_tag(authored / path, chapter)
            shutil.copytree(authored, runtime)
            task["observe_type"] = quest_tool.snbt.Integer(0)
            quest_tool.write_tag(runtime / path, chapter)
            quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])
            task["observe_type"] = quest_tool.snbt.Integer(1)
            quest_tool.write_tag(runtime / path, chapter)
            with self.assertRaisesRegex(ValueError, "runtime changed authored semantics"):
                quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])

    def test_runtime_diff_preserves_order_and_nondefault_item_counts(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            authored = Path(parent) / "authored"
            runtime = Path(parent) / "runtime"
            quest_tool.atomic_write_new_directory(result.files, authored)
            path = authored / "chapters" / "test.snbt"
            chapter = quest_tool.load_snbt(path)
            chapter["order_index"] = quest_tool.snbt.Integer(-1)
            task = chapter["quests"][0]["tasks"][0]
            task["type"] = quest_tool.snbt.String("item")
            task["count"] = quest_tool.snbt.Long(1)
            quest_tool.write_tag(path, chapter)
            second = quest_tool.load_snbt(path)
            second["order_index"] = quest_tool.snbt.Integer(5)
            second["quests"] = quest_tool.snbt.List()
            quest_tool.write_tag(authored / "chapters" / "second.snbt", second)
            shutil.copytree(authored, runtime)
            saved = runtime / "chapters" / "test.snbt"
            chapter["order_index"] = quest_tool.snbt.Integer(0)
            del chapter["quests"][0]["tasks"][0]["count"]
            quest_tool.write_tag(saved, chapter)
            second["order_index"] = quest_tool.snbt.Integer(1)
            quest_tool.write_tag(runtime / "chapters" / "second.snbt", second)
            quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])
            chapter["quests"][0]["tasks"][0]["count"] = quest_tool.snbt.Long(2)
            quest_tool.write_tag(saved, chapter)
            with self.assertRaisesRegex(ValueError, "runtime changed authored semantics"):
                quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])
            del chapter["quests"][0]["tasks"][0]["count"]
            chapter["order_index"] = quest_tool.snbt.Integer(2)
            quest_tool.write_tag(saved, chapter)
            with self.assertRaisesRegex(ValueError, "runtime changed authored semantics"):
                quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])

    def test_runtime_item_reward_default_is_equivalent_but_quantity_change_is_not(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            authored, runtime = Path(parent) / "authored", Path(parent) / "runtime"
            quest_tool.atomic_write_new_directory(result.files, authored)
            path = authored / "chapters/test.snbt"
            chapter = quest_tool.load_snbt(path)
            reward = quest_tool.to_tag({"id": "1234", "type": "item", "item": {"id": "minecraft:bread", "count": 1}, "count": 1})
            chapter["quests"][0]["rewards"] = quest_tool.snbt.List([reward])
            quest_tool.write_tag(path, chapter)
            shutil.copytree(authored, runtime)
            del reward["count"]
            quest_tool.write_tag(runtime / "chapters/test.snbt", chapter)
            quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])
            reward["count"] = quest_tool.snbt.Integer(2)
            quest_tool.write_tag(runtime / "chapters/test.snbt", chapter)
            with self.assertRaisesRegex(ValueError, "runtime changed authored semantics"):
                quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])

    def test_visibility_override_changes_only_the_line_and_survives_runtime_save(self):
        document = valid_document()
        parent_id = "1234567890ABCDEF"
        root, child = document["chapter"]["quests"]
        root["id"] = parent_id
        child["fields"] = {
            "hide_dependency_lines": True,
            "dep_line_visibility": {parent_id: True},
        }
        result = quest_tool.compile_spec(self.model(document))
        with tempfile.TemporaryDirectory() as parent:
            authored, runtime = Path(parent) / "authored", Path(parent) / "runtime"
            quest_tool.atomic_write_new_directory(result.files, authored)
            shutil.copytree(authored, runtime)
            saved = runtime / "chapters/test.snbt"
            chapter = quest_tool.load_snbt(saved)
            visibility = chapter["quests"][1]["dep_line_visibility"]
            visibility[parent_id] = quest_tool.snbt.Byte(1)
            quest_tool.write_tag(saved, chapter)
            quest_tool.assert_runtime_equivalent(authored, runtime, document["locales"])
            preview = Path(parent) / "preview.html"
            quest_tool.render_chapter(saved, preview, "en_us")
            self.assertIn("<path ", preview.read_text())
            visibility[parent_id] = quest_tool.snbt.Byte(0)
            quest_tool.write_tag(saved, chapter)
            with self.assertRaisesRegex(ValueError, "runtime changed"):
                quest_tool.assert_runtime_equivalent(authored, runtime, document["locales"])
            quest_tool.render_chapter(saved, preview, "en_us")
            self.assertNotIn("<path ", preview.read_text())
            _, quests = quest_tool.extract_records(saved, document["locales"])
            self.assertEqual(quests[1].dependencies, [parent_id])

    def test_visibility_override_requires_a_real_dependency(self):
        document = valid_document()
        document["chapter"]["quests"][1]["fields"] = {
            "dep_line_visibility": {"1234567890ABCDEF": False},
        }
        result = quest_tool.compile_spec(self.model(document))
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "quests"
            quest_tool.atomic_write_new_directory(result.files, root)
            errors, _, _ = quest_tool.validate_target(root, document["locales"], "flat")
            self.assertTrue(any("line visibility without dependency" in e for e in errors))

    def test_runtime_label_flags_and_link_size_preserve_semantics(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            authored, runtime = Path(parent) / "authored", Path(parent) / "runtime"
            quest_tool.atomic_write_new_directory(result.files, authored)
            path = authored / "chapters/test.snbt"
            chapter = quest_tool.load_snbt(path)
            chapter["images"] = quest_tool.to_tag([
                {"id": "1234", "text_on_image": True, "text_shadow": True}
            ])
            chapter["quest_links"] = quest_tool.to_tag([
                {"id": "5678", "linked_quest": str(chapter["quests"][0]["id"]), "size": 1.0}
            ])
            quest_tool.write_tag(path, chapter)
            shutil.copytree(authored, runtime)
            saved = runtime / "chapters/test.snbt"
            for field in ("text_on_image", "text_shadow"):
                chapter["images"][0][field] = quest_tool.snbt.Byte(1)
            del chapter["quest_links"][0]["size"]
            quest_tool.write_tag(saved, chapter)
            quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])
            chapter["images"][0]["text_on_image"] = quest_tool.snbt.Byte(0)
            quest_tool.write_tag(saved, chapter)
            with self.assertRaisesRegex(ValueError, "runtime changed authored semantics"):
                quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])
            chapter["images"][0]["text_on_image"] = quest_tool.snbt.Byte(1)
            chapter["quest_links"][0]["size"] = quest_tool.snbt.Double(1.5)
            quest_tool.write_tag(saved, chapter)
            with self.assertRaisesRegex(ValueError, "runtime changed authored semantics"):
                quest_tool.assert_runtime_equivalent(authored, runtime, ["en_us", "ko_kr"])

    def test_runtime_impact_predicts_dropped_dependency_and_new_root(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "quests"
            quest_tool.atomic_write_new_directory(result.files, root)
            chapter_path = root / "chapters" / "test.snbt"
            chapter = quest_tool.load_snbt(chapter_path)
            chapter["quests"][1]["dependencies"] = quest_tool.snbt.List(
                [quest_tool.snbt.String("A000000000000003")]
            )
            quest_tool.write_tag(chapter_path, chapter)

            errors, _, summary = quest_tool.validate_target(
                root, ["en_us", "ko_kr"], "flat"
            )

            self.assertTrue(any("runtime would drop 1/1" in error for error in errors))
            self.assertEqual(summary["intended_dependencies"], 1)
            self.assertEqual(summary["runtime_loadable_dependencies"], 0)
            self.assertEqual(summary["runtime_predicted_roots"], 2)

    def test_layout_metrics_are_deterministic(self):
        result = quest_tool.compile_spec(self.model())
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "quests"
            quest_tool.atomic_write_new_directory(result.files, root)
            _, quests = quest_tool.extract_records(root, ["en_us"], "flat")
            metrics = quest_tool.layout_metrics(quests)

            self.assertEqual(metrics["nodes"], 2)
            self.assertEqual(metrics["edges"], 1)
            self.assertEqual(metrics["width"], 2.0)
            self.assertEqual(metrics["height"], 0.0)
            self.assertEqual(metrics["footprint_per_node"], 1.5)
            self.assertEqual(metrics["mean_nearest_neighbor"], 2.0)

    def test_hidden_dependency_lines_do_not_report_visual_crossings(self):
        def record(
            quest_id: str,
            x: float,
            y: float,
            dependencies: list[str],
            hidden: bool = False,
        ) -> quest_tool.QuestRecord:
            return quest_tool.QuestRecord(
                id=quest_id,
                chapter_id="chapter",
                chapter_file="chapter.snbt",
                x=x,
                y=y,
                shape="square",
                size=1.0,
                dependencies=dependencies,
                hide_dependency_lines=hidden,
                tasks=[],
                rewards=[],
            )

        quests = [
            record("left_top", 0.0, 0.0, []),
            record("right_top", 2.0, 0.0, []),
            record("right_bottom", 2.0, 2.0, ["left_top"]),
            record("left_bottom", 0.0, 2.0, ["right_top"], hidden=True),
        ]

        self.assertEqual(quest_tool.layout_diagnostics(quests)["edge_crossings"], 0)

    def test_yaml_template_loads(self):
        template = ROOT / "tests/ftb-quests/fixtures/ftb-chapter.example.yaml"
        document = yaml.safe_load(template.read_text(encoding="utf-8"))
        self.model(document)


if __name__ == "__main__":
    unittest.main()
