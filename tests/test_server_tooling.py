#!/usr/bin/env python3
"""Regression tests for stack-selectable server tooling."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))


def load_script(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPT_DIR / filename)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load {filename}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SMOKE = load_script("server_smoke_test", "server-smoke-test.py")
SOAK = load_script("server_soak_test", "server-soak-test.py")


class SmokeToolingTest(unittest.TestCase):
    def test_clean_shutdown_requires_saved_world_and_normal_exit(self):
        SMOKE.require_clean_shutdown("All dimensions are saved", "0", "false")
        for log, code, oom in [
            ("Stopping server", "0", "false"),
            ("All dimensions are saved", "137", "false"),
            ("All dimensions are saved", "0", "true"),
        ]:
            with self.assertRaises(SMOKE.SmokeFailure):
                SMOKE.require_clean_shutdown(log, code, oom)

    def test_compose_args_use_selected_server_root(self):
        selected = (ROOT / "stacks" / "1.16.5" / "server").resolve()

        command = SMOKE.compose_args(selected, None)

        self.assertEqual(command[3], str(selected))
        self.assertEqual(command[5], str(selected / "compose.yaml"))
        self.assertNotIn("1.21.1", " ".join(command))

    def test_readiness_requires_done_marker(self):
        valid = '[Server thread/INFO] [minecraft/DedicatedServer]: Done (1.234s)! For help, type "help"'

        SMOKE.require_done_marker(valid)
        with self.assertRaisesRegex(SMOKE.SmokeFailure, "missing"):
            SMOKE.require_done_marker("server still starting")

    def test_runtime_hook_is_removed_when_reload_fails(self):
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(SMOKE, "run", return_value=SimpleNamespace(stdout="container")) as run, \
                patch.object(SMOKE, "started_at", return_value="2026-09-06T00:00:00Z"), \
                patch.object(SMOKE, "rcon", side_effect=SMOKE.SmokeFailure("reload failed")):
            with self.assertRaisesRegex(SMOKE.SmokeFailure, "reload failed"):
                SMOKE.verify_quest_serialization(["docker", "compose"], ROOT, Path(folder) / "saved")
            self.assertEqual(run.call_args.args[0][-3:-1], ["rm", "-f"])
            self.assertTrue(run.call_args.args[0][-1].endswith("quest_runtime_serialization_check.js"))

    def test_fresh_override_removes_ports_and_uses_named_volume(self):
        override = SMOKE.fresh_override()
        try:
            content = override.read_text()
        finally:
            override.unlink(missing_ok=True)

        self.assertIn("ports: !reset []", content)
        self.assertIn("qa-server-data:/data", content)
        self.assertNotIn("../pack", content)
        self.assertNotIn("image:", content)


class SoakToolingTest(unittest.TestCase):
    def test_restart_smoke_command_preserves_stack_selection(self):
        pack = (ROOT / "stacks" / "1.21.1" / "pack").resolve()
        server = (ROOT / "stacks" / "1.21.1" / "server").resolve()

        command = SOAK.smoke_command(pack, server)

        self.assertEqual(command[command.index("--pack") + 1], str(pack))
        self.assertEqual(command[command.index("--server-root") + 1], str(server))
        self.assertIn("--timeout", command)


if __name__ == "__main__":
    unittest.main()
