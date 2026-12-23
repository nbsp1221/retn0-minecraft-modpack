#!/usr/bin/env python3
"""Regression tests for the early metallurgy contract."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from metallurgy import load_contract

SOURCE = (
    ROOT
    / "stacks"
    / "1.21.1"
    / "pack"
    / "sources"
    / "progression"
    / "metallurgy.yaml"
)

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
            return load_contract(source)

    def test_current_contract_is_valid(self):
        load_contract(SOURCE)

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
