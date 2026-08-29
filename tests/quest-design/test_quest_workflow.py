from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".agents/skills/develop-modpack-quests"
WORKFLOW_SCRIPT = SKILL / "scripts/quest_workflow.py"
QUEST_TOOL_SCRIPT = SKILL / "scripts/quest_tool.py"


def import_script(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


workflow = import_script("quest_workflow", WORKFLOW_SCRIPT)
quest_tool = import_script("quest_tool_for_workflow", QUEST_TOOL_SCRIPT)


class QuestWorkflowTest(unittest.TestCase):
    def asset(self, name: str) -> dict:
        return yaml.safe_load((SKILL / "assets" / name).read_text(encoding="utf-8"))

    def write(self, root: Path, name: str, value: object) -> None:
        workflow.write_yaml(root / name, value)

    def initialize(self, root: Path) -> None:
        self.write(root, "workflow.yaml", workflow.new_manifest("kinetic_mechanism_supply"))

    def approved_intent(self) -> dict:
        intent = self.asset("chapter-intent.example.yaml")
        intent["status"] = "approved"
        intent["approval"]["source"] = "explicit-user-decision"
        intent["approval"]["evidence"] = "conversation-reference"
        intent["approval"]["unresolved_material_decisions"] = []
        return intent

    def write_all_artifacts(self, root: Path) -> None:
        self.write(root, "intent.yaml", self.approved_intent())
        self.write(root, "graph.yaml", self.asset("chapter-design.example.yaml"))
        self.write(root, "tracking.yaml", self.asset("chapter-tracking.example.yaml"))
        self.write(root, "copy.yaml", self.asset("chapter-copy.example.yaml"))
        self.write(root, "layout.yaml", self.asset("chapter-layout.example.yaml"))

    def advance_all(self, root: Path) -> None:
        for target in ("graph", "tracking", "copy", "layout", "ready"):
            args = type("Args", (), {"chapter": root, "to": target})()
            workflow.command_advance(args)

    def test_draft_intent_cannot_advance(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "chapter"
            self.initialize(root)
            self.write(root, "intent.yaml", self.asset("chapter-intent.example.yaml"))
            args = type("Args", (), {"chapter": root, "to": "graph"})()
            with self.assertRaisesRegex(workflow.WorkflowError, "must be approved"):
                workflow.command_advance(args)

    def test_cannot_skip_a_stage(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "chapter"
            self.initialize(root)
            self.write(root, "intent.yaml", self.approved_intent())
            args = type("Args", (), {"chapter": root, "to": "tracking"})()
            with self.assertRaisesRegex(workflow.WorkflowError, "exactly one stage"):
                workflow.command_advance(args)

    def test_builds_authoring_yaml_after_every_stage_is_locked(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "chapter"
            self.initialize(root)
            self.write_all_artifacts(root)
            self.advance_all(root)

            authoring = workflow.assemble(root)
            model = quest_tool.AuthoringSpec.model_validate(authoring)
            compiled = quest_tool.compile_spec(model)

            self.assertEqual(len(model.chapter.quests), 2)
            self.assertEqual(compiled.quest_ids.keys(), {"automate_timber_input", "operate_mechanism_line"})

    def test_upstream_change_marks_locked_downstream_stale(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "chapter"
            self.initialize(root)
            self.write_all_artifacts(root)
            self.advance_all(root)

            graph = self.asset("chapter-design.example.yaml")
            graph["chapter"]["working_label"] = "Changed after lock"
            self.write(root, "graph.yaml", graph)

            manifest = workflow.load_manifest(root)
            statuses = workflow.effective_statuses(root, manifest)
            self.assertEqual(statuses["intent"], "approved")
            self.assertEqual(statuses["graph"], "stale")
            self.assertTrue(all(statuses[stage] == "stale" for stage in ("tracking", "copy", "layout")))
            with self.assertRaisesRegex(workflow.WorkflowError, "fresh and locked"):
                workflow.assemble(root)

    def test_reopen_preserves_downstream_files_as_stale_review_material(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "chapter"
            self.initialize(root)
            self.write_all_artifacts(root)
            self.advance_all(root)

            args = type("Args", (), {"chapter": root, "stage": "graph"})()
            workflow.command_reopen(args)

            manifest = workflow.load_manifest(root)
            statuses = workflow.effective_statuses(root, manifest)
            self.assertEqual(statuses["graph"], "draft")
            self.assertTrue(
                all(statuses[stage] == "stale" for stage in ("tracking", "copy", "layout"))
            )
            self.assertTrue((root / "copy.yaml").is_file())

    def test_layout_measurements_are_evidence_not_errors(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "chapter"
            self.initialize(root)
            self.write_all_artifacts(root)
            for target in ("graph", "tracking", "copy", "layout"):
                args = type("Args", (), {"chapter": root, "to": target})()
                workflow.command_advance(args)

            layout = self.asset("chapter-layout.example.yaml")
            layout["quests"][1]["position"] = copy.deepcopy(layout["quests"][0]["position"])
            self.write(root, "layout.yaml", layout)

            evidence = workflow.evidence_for(root, "layout")
            self.assertEqual(evidence["kind"], "evidence")
            self.assertEqual(evidence["observations"]["duplicate_centers"], [[0.0, 0.0]])

    def test_stage_ownership_rejects_semantic_fields_in_layout(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "chapter"
            self.initialize(root)
            self.write_all_artifacts(root)
            for target in ("graph", "tracking", "copy", "layout"):
                args = type("Args", (), {"chapter": root, "to": target})()
                workflow.command_advance(args)

            layout = self.asset("chapter-layout.example.yaml")
            layout["quests"][0]["prerequisites"] = []
            self.write(root, "layout.yaml", layout)
            with self.assertRaisesRegex(workflow.WorkflowError, "owned by another stage"):
                workflow.validate_stage(root, "layout")

    def test_evidence_output_is_serializable_and_unscored(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "chapter"
            self.initialize(root)
            self.write_all_artifacts(root)
            for target in ("graph", "tracking"):
                args = type("Args", (), {"chapter": root, "to": target})()
                workflow.command_advance(args)

            evidence = workflow.evidence_for(root, "tracking")
            encoded = json.dumps(evidence)
            self.assertIn('"kind": "evidence"', encoded)
            self.assertNotIn("score", encoded.lower())
            self.assertNotIn("good", encoded.lower())
            self.assertNotIn("bad", encoded.lower())


if __name__ == "__main__":
    unittest.main()
