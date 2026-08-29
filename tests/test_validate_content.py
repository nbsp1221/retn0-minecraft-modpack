#!/usr/bin/env python3
"""Regression tests for repository-authored content validation."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
SPEC = importlib.util.spec_from_file_location(
    "validate_content", SCRIPT_DIR / "validate-content.py"
)
assert SPEC and SPEC.loader
validate_content = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_content)


class ValidateContentTest(unittest.TestCase):
    def test_quest_source_validation_runs_alignment_for_current_design_schema(self):
        with tempfile.TemporaryDirectory() as parent:
            pack = Path(parent)
            source = pack / "sources" / "ftbquests" / "chapters" / "test.yaml"
            design = pack / "sources" / "ftbquests" / "designs" / "test.yaml"
            quests = pack / "config" / "ftbquests" / "quests"
            source.parent.mkdir(parents=True)
            design.parent.mkdir(parents=True)
            quests.mkdir(parents=True)
            source.write_text("chapter: {key: test, quests: []}\n")
            design.write_text(
                "artifact: platform-independent-modpack-quest-design\n"
            )
            errors: list[str] = []

            with patch.object(validate_content.subprocess, "run") as run:
                run.return_value.returncode = 1
                run.return_value.stderr = "FAIL: dependency drift"
                run.return_value.stdout = ""
                validate_content.validate_quest_sources(pack, quests, errors)

            alignment_command = run.call_args_list[0].args[0]
            self.assertIn(str(validate_content.QUEST_DESIGN_VALIDATOR), alignment_command)
            self.assertIn("--implementation", alignment_command)
            self.assertTrue(
                any("quest design alignment failed" in error for error in errors)
            )

    def test_rejects_invalid_progression_contract(self):
        with tempfile.TemporaryDirectory() as parent:
            pack = Path(parent)
            source = pack / "sources" / "progression" / "metallurgy.yaml"
            source.parent.mkdir(parents=True)
            source.write_text("schema: 1\ncontract: basic-metallurgy\n")
            errors: list[str] = []

            count = validate_content.validate_progression_contracts(pack, errors)

            self.assertEqual(count, 1)
            self.assertEqual(len(errors), 1)
            self.assertIn("metallurgy contract validation failed", errors[0])

    def test_accepts_process_supplement_with_existing_evidence(self):
        with tempfile.TemporaryDirectory() as parent:
            pack = Path(parent)
            script = pack / "kubejs" / "server_scripts" / "interaction.js"
            script.parent.mkdir(parents=True)
            script.write_text("// exact interaction source\n")
            supplement = pack / "sources" / "processes" / "test.supplement.json"
            supplement.parent.mkdir(parents=True)
            supplement.write_text(
                """{
                  "schema": 1,
                  "adapter": "test",
                  "evidence": {
                    "interaction": {
                      "id": "interaction",
                      "path": "kubejs/server_scripts/interaction.js"
                    }
                  },
                  "processes": [{
                    "id": "test:interaction",
                    "in": {"item:test:input": 1},
                    "catalyst": {},
                    "out": {"item:test:output": 1},
                    "evidence": ["interaction"]
                  }]
                }"""
            )
            errors: list[str] = []

            count = validate_content.validate_process_supplements(pack, errors)

            self.assertEqual(count, 1)
            self.assertEqual(errors, [])

    def test_rejects_process_supplement_with_missing_evidence_file(self):
        with tempfile.TemporaryDirectory() as parent:
            pack = Path(parent)
            supplement = pack / "sources" / "processes" / "test.supplement.json"
            supplement.parent.mkdir(parents=True)
            supplement.write_text(
                """{
                  "schema": 1,
                  "adapter": "test",
                  "evidence": {
                    "interaction": {
                      "id": "interaction",
                      "path": "kubejs/server_scripts/missing.js"
                    }
                  },
                  "processes": [{
                    "id": "test:interaction",
                    "in": {"item:test:input": 1},
                    "catalyst": {},
                    "out": {"item:test:output": 1},
                    "evidence": ["interaction"]
                  }]
                }"""
            )
            errors: list[str] = []

            validate_content.validate_process_supplements(pack, errors)

            self.assertEqual(
                errors,
                [
                    "sources/processes/test.supplement.json: evidence path does not "
                    "exist: 'kubejs/server_scripts/missing.js'"
                ],
            )

    def test_rejects_undefined_kubejs_item_in_quests(self):
        with tempfile.TemporaryDirectory() as parent:
            pack = Path(parent)
            chapter = (
                pack
                / "config"
                / "ftbquests"
                / "quests"
                / "chapters"
                / "test.snbt"
            )
            chapter.parent.mkdir(parents=True)
            chapter.write_text('{ item: { id: "kubejs:missing_mechanism" } }\n')
            errors: list[str] = []

            validate_content.validate_quest_kubejs_resources(pack, set(), errors)

            self.assertEqual(
                errors,
                [
                    "quest references undefined KubeJS item: "
                    "kubejs:missing_mechanism"
                ],
            )

    def test_accepts_registered_kubejs_item_in_quests(self):
        with tempfile.TemporaryDirectory() as parent:
            pack = Path(parent)
            chapter = (
                pack
                / "config"
                / "ftbquests"
                / "quests"
                / "chapters"
                / "test.snbt"
            )
            chapter.parent.mkdir(parents=True)
            chapter.write_text('{ item: { id: "kubejs:known_mechanism" } }\n')
            errors: list[str] = []

            validate_content.validate_quest_kubejs_resources(
                pack, {"known_mechanism"}, errors
            )

            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
