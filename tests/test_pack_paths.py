#!/usr/bin/env python3
"""Regression tests for managed pack and server root resolution."""

from __future__ import annotations

import argparse
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from pack_paths import (  # noqa: E402
    pack_has_curseforge_project,
    pack_root,
    require_stack_pair,
    server_root,
)


class PackRootTest(unittest.TestCase):
    def test_accepts_transitional_pack_layout(self):
        expected = (ROOT / "packs" / "compatibility-fixture").resolve()

        with mock.patch.object(Path, "is_file", return_value=True):
            self.assertEqual(pack_root("packs/compatibility-fixture"), expected)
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


class ServerRootTest(unittest.TestCase):
    def test_accepts_operated_stack_server_roots(self):
        for stack in ("1.16.5", "1.21.1"):
            expected = (ROOT / "stacks" / stack / "server").resolve()
            with self.subTest(stack=stack):
                self.assertEqual(server_root(f"stacks/{stack}/server"), expected)
                self.assertEqual(server_root(str(expected)), expected)

    def test_rejects_non_server_stack_path(self):
        with self.assertRaisesRegex(argparse.ArgumentTypeError, "server root must use"):
            server_root("stacks/1.16.5/pack")

    def test_rejects_server_without_compose(self):
        with self.assertRaisesRegex(argparse.ArgumentTypeError, "compose.yaml not found"):
            server_root("stacks/future/server")

    def test_requires_sibling_pack_and_server(self):
        pack = pack_root("stacks/1.16.5/pack")
        matching = server_root("stacks/1.16.5/server")
        mismatched = server_root("stacks/1.21.1/server")

        require_stack_pair(pack, matching)
        with self.assertRaisesRegex(argparse.ArgumentTypeError, "not the sibling pack"):
            require_stack_pair(pack, mismatched)


class PackCapabilityTest(unittest.TestCase):
    def test_detects_projects_by_curseforge_identity_not_metadata_filename(self):
        legacy = pack_root("stacks/1.16.5/pack")
        active = pack_root("stacks/1.21.1/pack")

        self.assertFalse(pack_has_curseforge_project(legacy, 485681))
        self.assertTrue(pack_has_curseforge_project(active, 485681))
        self.assertTrue(pack_has_curseforge_project(legacy, 361579))
        self.assertTrue(pack_has_curseforge_project(active, 361579))


if __name__ == "__main__":
    unittest.main()
