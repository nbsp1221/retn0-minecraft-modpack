#!/usr/bin/env python3
"""Regression tests for managed pack root resolution."""

from __future__ import annotations

import argparse
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from pack_paths import pack_root  # noqa: E402


class PackRootTest(unittest.TestCase):
    def test_accepts_transitional_pack_layout(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "packs") as parent:
            expected = Path(parent).resolve()
            relative = expected.relative_to(ROOT)
            (expected / "pack.toml").write_text('name = "fixture"\n')

            self.assertEqual(pack_root(str(relative)), expected)
            self.assertEqual(pack_root(str(expected)), expected)

    def test_accepts_stack_pack_layout(self):
        expected = (ROOT / "stacks" / "1.21.1" / "pack").resolve()

        self.assertEqual(pack_root("stacks/1.21.1/pack"), expected)
        self.assertEqual(pack_root(str(expected)), expected)

    def test_rejects_path_outside_repository_layouts(self):
        with tempfile.TemporaryDirectory() as parent:
            candidate = Path(parent)
            (candidate / "pack.toml").write_text('name = "outside"\n')

            with self.assertRaisesRegex(
                argparse.ArgumentTypeError, "pack root must use"
            ):
                pack_root(str(candidate))

    def test_rejects_stack_runtime_path(self):
        with self.assertRaisesRegex(argparse.ArgumentTypeError, "pack root must use"):
            pack_root("stacks/1.16.5/runtime")

    def test_rejects_managed_path_without_pack_toml(self):
        with self.assertRaisesRegex(argparse.ArgumentTypeError, "pack.toml not found"):
            pack_root("packs/does-not-exist")


if __name__ == "__main__":
    unittest.main()
