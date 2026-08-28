#!/usr/bin/env python3
"""Regression tests for the generated metallurgy contract."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "sync-metallurgy-contract.py"
SOURCE = (
    ROOT
    / "stacks"
    / "1.21.1"
    / "pack"
    / "sources"
    / "progression"
    / "metallurgy.yaml"
)
SPEC = importlib.util.spec_from_file_location("sync_metallurgy_contract", SCRIPT)
assert SPEC and SPEC.loader
sync = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = sync
SPEC.loader.exec_module(sync)


class MetallurgyContractTest(unittest.TestCase):
    def load_document(self) -> dict:
        return yaml.safe_load(SOURCE.read_text(encoding="utf-8"))

    def load_modified(self, document: dict):
        with tempfile.TemporaryDirectory() as parent:
            source = Path(parent) / "metallurgy.yaml"
            source.write_text(
                yaml.safe_dump(document, allow_unicode=True, sort_keys=False),
                encoding="utf-8",
            )
            return sync.load_contract(source)

    def test_current_contract_leads_with_player_flow(self):
        rendered = sync.render(sync.load_contract(SOURCE))

        self.assertLess(
            rendered.index("## 한눈에 보는 플레이 흐름"),
            rendered.index("## 제련소 입력"),
        )
        self.assertIn(
            "| 단계 | 시작 재료 | 플레이 공정 | 결과 | 새 능력 |",
            rendered,
        )
        self.assertIn(
            "| 금속 | 화로·용광로 | 제련소 | Create 습식 선광 | 최초 생산 |",
            rendered,
        )
        self.assertEqual(rendered.count("## 제련소 입력"), 1)
        self.assertEqual(rendered.count("## 핵심 금속 커버리지"), 1)
        self.assertNotIn("수동 전처리 → 제련소", rendered)
        self.assertNotIn("| 불가 |", rendered)

    def test_current_contract_has_one_shared_foundry_yield_ladder(self):
        rendered = sync.render(sync.load_contract(SOURCE))

        self.assertIn("| 원석 | 45 mB | 0.5x |", rendered)
        self.assertIn("| 분쇄된 원석 | 60 mB | 0.67x |", rendered)
        self.assertIn("| 가루 | 90 mB | 1x |", rendered)

    def test_current_contract_exposes_unified_ore_hammer_route(self):
        rendered = sync.render(sync.load_contract(SOURCE))

        self.assertIn("## 현재 유지 중인 일반 경로", rendered)
        self.assertIn("| AllTheOres 광물 망치 | 13종 |", rendered)
        self.assertIn("| 초기 7종은 주괴 1 (1x) |", rendered)
        self.assertIn("**IE 중복 제거:** 구리, 주석, 납, 철, 금, 은, 아연", rendered)

    def test_rejects_ore_hammer_metal_coverage_drift(self):
        document = self.load_document()
        document["existing_routes"]["ore_hammer"]["metals"].remove("nickel")

        with self.assertRaisesRegex(ValueError, "ATO ore hammer metal coverage"):
            self.load_modified(document)

    def test_rejects_ie_duplicate_removal_drift(self):
        document = self.load_document()
        document["existing_routes"]["ore_hammer"]["ie_duplicates_removed"].remove(
            "zinc"
        )

        with self.assertRaisesRegex(ValueError, "IE ore hammer duplicate removals"):
            self.load_modified(document)

    def test_current_contract_separates_primary_and_future_metals(self):
        rendered = sync.render(sync.load_contract(SOURCE))

        primary_section, future_section = rendered.split("## 다음 시대 경계")
        for metal in ("구리", "주석", "납", "철", "금", "은", "아연"):
            self.assertIn(f"| {metal} |", primary_section)
        for metal in ("니켈", "알루미늄", "오스뮴", "우라늄", "백금", "이리듐"):
            self.assertNotIn(f"| {metal} |", primary_section)
            self.assertIn(f"| {metal} |", future_section)

    def test_current_contract_makes_bronze_path_explicit(self):
        rendered = sync.render(sync.load_contract(SOURCE))

        self.assertIn("| 구리 주괴 3 | 용융 | 녹은 구리 270 mB |", rendered)
        self.assertIn("| 주석 주괴 1 | 용융 | 녹은 주석 90 mB |", rendered)
        self.assertIn("녹은 청동 360 mB", rendered)
        self.assertIn("청동 주괴 4 (1x)", rendered)
        self.assertIn("내화 점토 주괴 주형 4개", rendered)

    def test_rejects_stage_order_drift(self):
        document = self.load_document()
        document["stages"] = list(reversed(document["stages"]))

        with self.assertRaisesRegex(ValueError, "player-flow order"):
            self.load_modified(document)

    def test_rejects_primary_metal_coverage_drift(self):
        document = self.load_document()
        document["primary_metals"] = [
            metal for metal in document["primary_metals"] if metal["id"] != "zinc"
        ]

        with self.assertRaisesRegex(ValueError, "primary metal coverage"):
            self.load_modified(document)

    def test_rejects_grouped_future_metals(self):
        document = self.load_document()
        document["future_metals"] = [
            {
                "id": "late-metals",
                "name": "후기 금속",
                "first_stage": "후기 전용 공정",
            }
        ]

        with self.assertRaisesRegex(ValueError, "future metal coverage"):
            self.load_modified(document)

    def test_rejects_ambiguous_route_status(self):
        document = self.load_document()
        document["primary_metals"][0]["foundry"] = "blocked"

        with self.assertRaisesRegex(ValueError, "literal_error"):
            self.load_modified(document)

    def test_rejects_non_monotonic_foundry_yield(self):
        document = self.load_document()
        document["foundry"]["crushed_raw_mb"] = 45

        with self.assertRaisesRegex(ValueError, "yield must increase"):
            self.load_modified(document)

    def test_rejects_bronze_material_loss(self):
        document = self.load_document()
        document["bronze"]["molten_bronze"] = 270

        with self.assertRaisesRegex(ValueError, "conserve material"):
            self.load_modified(document)

    def test_rejects_wrong_disposable_mold_count(self):
        document = self.load_document()
        document["bronze"]["consumed_molds"] = 1

        with self.assertRaisesRegex(ValueError, "one disposable mold"):
            self.load_modified(document)

    def test_detects_generated_document_drift(self):
        expected = sync.render(sync.load_contract(SOURCE))

        with tempfile.TemporaryDirectory() as parent:
            output = Path(parent) / "contract.md"
            output.write_text("# hand-edited template\n", encoding="utf-8")
            self.assertEqual(sync.check_output(output, expected, False), 1)


if __name__ == "__main__":
    unittest.main()
