from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".agents/skills/develop-modpack-quests/scripts/validate_design.py"
EXAMPLE = ROOT / ".agents/skills/develop-modpack-quests/assets/chapter-design.example.yaml"
INTENT_EXAMPLE = ROOT / ".agents/skills/develop-modpack-quests/assets/chapter-intent.example.yaml"
SPEC = importlib.util.spec_from_file_location("validate_design", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ValidateQuestDesignTests(unittest.TestCase):
    def load_example(self) -> dict:
        return yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))

    def implementation_for(self, design: dict) -> dict:
        return {
            "chapter": {
                "key": design["chapter"]["key"],
                "quests": [
                    {
                        "key": quest["key"],
                        "optional": not quest["required"],
                        "dependencies": [
                            {"quest": prerequisite}
                            for prerequisite in quest["prerequisites"]
                        ],
                    }
                    for quest in design["quests"]
                ],
            }
        }

    def test_example_is_valid(self) -> None:
        MODULE.validate_design(self.load_example())

    def test_matching_implementation_is_valid(self) -> None:
        design = self.load_example()
        MODULE.validate_implementation_alignment(
            design, self.implementation_for(design)
        )

    def test_implementation_cannot_invent_quest(self) -> None:
        design = self.load_example()
        implementation = self.implementation_for(design)
        implementation["chapter"]["quests"].append(
            {"key": "invented", "dependencies": []}
        )
        with self.assertRaisesRegex(MODULE.ValidationError, "invents quests"):
            MODULE.validate_implementation_alignment(design, implementation)

    def test_implementation_dependency_drift_is_rejected(self) -> None:
        design = self.load_example()
        implementation = self.implementation_for(design)
        implementation["chapter"]["quests"][1]["dependencies"] = []
        with self.assertRaisesRegex(MODULE.ValidationError, "dependency drift"):
            MODULE.validate_implementation_alignment(design, implementation)

    def test_implementation_optionality_drift_is_rejected(self) -> None:
        design = self.load_example()
        implementation = self.implementation_for(design)
        implementation["chapter"]["quests"][0]["optional"] = True
        with self.assertRaisesRegex(MODULE.ValidationError, "optionality drift"):
            MODULE.validate_implementation_alignment(design, implementation)

    def test_intent_template_defaults_to_draft(self) -> None:
        intent = yaml.safe_load(INTENT_EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(intent["status"], "draft")
        self.assertIsNone(intent["approval"]["source"])
        self.assertTrue(intent["approval"]["unresolved_material_decisions"])

    def test_missing_prerequisite_is_rejected(self) -> None:
        document = self.load_example()
        quest = document["quests"][0]
        quest["prerequisites"] = ["missing_quest"]
        quest["prerequisite_reasons"] = {"missing_quest": "Required first."}
        with self.assertRaisesRegex(MODULE.ValidationError, "missing prerequisite"):
            MODULE.validate_design(document)

    def test_unapproved_intent_is_rejected(self) -> None:
        document = self.load_example()
        document["intent_contract"]["status"] = "draft"
        with self.assertRaisesRegex(MODULE.ValidationError, "must be approved"):
            MODULE.validate_design(document)

    def test_cycle_is_rejected(self) -> None:
        document = self.load_example()
        first = document["quests"][0]
        second = {**first, "key": "second", "prerequisites": [first["key"]], "prerequisite_reasons": {first["key"]: "First."}}
        first["prerequisites"] = ["second"]
        first["prerequisite_reasons"] = {"second": "Second."}
        document["quests"].append(second)
        document["coverage"].append(
            {
                "key": "second_beat",
                "subject": "Second beat",
                "disposition": "quest",
                "target": "second",
                "rationale": "Exercise cycle validation.",
                "intent_refs": [],
            }
        )
        with self.assertRaisesRegex(MODULE.ValidationError, "cycle"):
            MODULE.validate_design(document)

    def test_uncovered_quest_is_rejected(self) -> None:
        document = self.load_example()
        first = document["quests"][0]
        document["quests"].append({**first, "key": "uncovered"})
        with self.assertRaisesRegex(MODULE.ValidationError, "missing from coverage"):
            MODULE.validate_design(document)

    def test_platform_field_is_rejected(self) -> None:
        document = self.load_example()
        document["quests"][0]["x"] = 1.0
        with self.assertRaisesRegex(MODULE.ValidationError, "platform-specific"):
            MODULE.validate_design(document)

    def test_invalid_yaml_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.yaml"
            path.write_text("quest: broken: value\n", encoding="utf-8")
            with self.assertRaisesRegex(MODULE.ValidationError, "invalid YAML"):
                MODULE.load_yaml(path)

    def test_unknown_required_behavior_reference_is_rejected(self) -> None:
        document = self.load_example()
        document["coverage"][0]["intent_refs"] = ["unknown_behavior"]
        with self.assertRaisesRegex(MODULE.ValidationError, "unknown required behavior"):
            MODULE.validate_design(document)

    def test_untraced_required_behavior_is_rejected(self) -> None:
        document = self.load_example()
        document["intent_contract"]["required_behaviors"].append("missing_behavior")
        with self.assertRaisesRegex(MODULE.ValidationError, "missing from coverage traceability"):
            MODULE.validate_design(document)

    def test_invalid_quality_state_is_rejected(self) -> None:
        document = self.load_example()
        document["quality_state"]["benchmark"] = "passed"
        with self.assertRaisesRegex(MODULE.ValidationError, "quality_state.benchmark"):
            MODULE.validate_design(document)

    def test_reviewed_benchmark_requires_exact_evidence(self) -> None:
        document = self.load_example()
        document["benchmarks"] = []
        with self.assertRaisesRegex(MODULE.ValidationError, "requires exact benchmarks evidence"):
            MODULE.validate_design(document)

    def test_benchmark_requires_quest_references(self) -> None:
        document = self.load_example()
        document["benchmarks"][0]["quest_refs"] = []
        with self.assertRaisesRegex(MODULE.ValidationError, "quest_refs must not be empty"):
            MODULE.validate_design(document)


if __name__ == "__main__":
    unittest.main()
