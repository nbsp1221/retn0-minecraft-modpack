#!/usr/bin/env python3
"""Regression tests for stack-selectable server tooling."""

from __future__ import annotations

import importlib.util
import json
import os
import signal
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock, patch
from contextlib import ExitStack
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
STOP_RECORD = "[12:00:00] [Server thread/INFO] [minecraft/MinecraftServer]: Stopping server\n"
SAVED_RECORD = "[12:00:01] [Server thread/INFO] [minecraft/MinecraftServer]: ThreadedAnvilChunkStorage: All dimensions are saved\n"
CLEAN_SHUTDOWN = STOP_RECORD + SAVED_RECORD
LAG_RECORD = "[11:59:59] [Server thread/WARN] [minecraft/MinecraftServer]: Can't keep up! Is the server overloaded? Running 2905ms or 58 ticks behind\n"


class SmokeToolingTest(unittest.TestCase):
    def test_first_backup_requires_proof_of_empty_directory(self):
        line = ("\033[K[18:54:03] [Server thread/WARN] [de.ft.mo.ft.Backups/]: "
                "can't parse backups index /data/ftbbackups3/backups.json\n")
        with patch.object(SMOKE, "run", return_value=SimpleNamespace(stdout="")) as run:
            for log in (line * 2, line.replace("backups.json", "other.json"), "other warning"):
                self.assertEqual(SMOKE.fresh_backup_log(log, ["compose"]), log)
            run.assert_not_called()
            self.assertEqual(SMOKE.fresh_backup_log(line + "other warning", ["compose"]), "\nother warning")
            run.assert_called_once_with(["compose", "exec", "-T", "minecraft-server", "ls", "-A", "/data/ftbbackups3"])
            run.return_value.stdout = "backups.json\n"
            self.assertEqual(SMOKE.fresh_backup_log(line, ["compose"]), line)

    def setUp(self):
        self.saved = SMOKE.GUARD, SMOKE.CLEANING_UP, SMOKE.ABORT_REQUESTED
        SMOKE.GUARD, SMOKE.CLEANING_UP, SMOKE.ABORT_REQUESTED = None, False, None
        self.addCleanup(self.restore_globals)

    def restore_globals(self):
        SMOKE.GUARD, SMOKE.CLEANING_UP, SMOKE.ABORT_REQUESTED = self.saved

    def test_rcon_negative_coordinates_are_command_arguments(self):
        command = "execute in ad_astra:moon run forceload add -96 -96 95 95"
        with patch.object(SMOKE, "run", return_value=subprocess.CompletedProcess([], 0, "ok", "")) as run:
            self.assertEqual(SMOKE.rcon(["compose"], command).strip(), "ok")
            run.assert_called_once_with(
                ["compose", "exec", "-T", "minecraft-server", "rcon-cli", "--", *command.split()],
                check=False,
            )

    def test_clean_shutdown_requires_saved_world_and_normal_exit(self):
        SMOKE.require_clean_shutdown(CLEAN_SHUTDOWN, "0", "false")
        for log, code, oom in [
            ("Stopping server", "0", "false"),
            (CLEAN_SHUTDOWN, "137", "false"),
            (CLEAN_SHUTDOWN, "0", "true"),
        ]:
            with self.assertRaises(SMOKE.SmokeFailure):
                SMOKE.require_clean_shutdown(log, code, oom)

    def test_shutdown_audit_is_scoped_and_accepts_transport_decoration(self):
        decorated = "".join("minecraft-server-1  | \x1b[K\x1b[32m" + line.rstrip("\n") + "\r\n"
                            for line in CLEAN_SHUTDOWN.splitlines(keepends=True))
        SMOKE.require_clean_shutdown(LAG_RECORD + decorated, "0", "false")

    def test_shutdown_rejects_missing_ambiguous_malformed_or_quoted_marker(self):
        for log in (
            SAVED_RECORD,
            STOP_RECORD + CLEAN_SHUTDOWN,
            STOP_RECORD.rstrip("\n"),
            STOP_RECORD.replace("Stopping server", "Stopping server extra") + SAVED_RECORD,
            '[12:00:00] [Server thread/INFO] [example/Logger]: quoted "' + STOP_RECORD.rstrip() + '"\n' + SAVED_RECORD,
            '[12:00:00] [Server thread/INFO] [example/Logger]: quote | ' + STOP_RECORD + SAVED_RECORD,
            SAVED_RECORD + STOP_RECORD,
            STOP_RECORD + 'unrelated All dimensions are saved\n',
        ):
            with self.subTest(log=log), self.assertRaises(SMOKE.SmokeFailure):
                SMOKE.require_clean_shutdown(log, "0", "false")

    def test_shutdown_reports_lag_but_rejects_save_failures(self):
        SMOKE.require_clean_shutdown(STOP_RECORD + LAG_RECORD + SAVED_RECORD, "0", "false")
        for issue in (
            '[12:00:01] [Server thread/ERROR] [example/Logger]: save failed\n',
            '[12:00:01] [Server thread/WARN] [example/Logger]: Failed to save chunk\n',
        ):
            with self.subTest(issue=issue), self.assertRaisesRegex(SMOKE.SmokeFailure, "shutdown log audit"):
                SMOKE.require_clean_shutdown(STOP_RECORD + issue + SAVED_RECORD, "0", "false")

    def test_shutdown_audit_failure_stops_both_and_preserves_raw_evidence(self):
        stopped_services = []
        bad_log = STOP_RECORD + "[Server thread/WARN] save failed\n" + SAVED_RECORD
        def inspect(identifier):
            return {"Config": {"Labels": {"com.docker.compose.project": "test",
                    "com.docker.compose.service": identifier}},
                    "State": {"Running": identifier not in stopped_services,
                              "StartedAt": "2026-10-03T00:00:00Z", "ExitCode": 0,
                              "OOMKilled": False}}
        def run(command, **kwargs):
            output = ""
            if command[1] == "ps":
                output = next(value.split("=", 2)[-1] for value in command
                              if value.startswith("label=com.docker.compose.service=")) + "\n"
            elif command[1] == "stop":
                stopped_services.append(command[-1])
            elif command[1] == "logs":
                output = bad_log if command[-1] == "minecraft-server" else "pack server stopped\n"
            elif "down" in command:
                self.fail("failed shutdown must preserve containers and volumes")
            return subprocess.CompletedProcess(command, 0, output, "")
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(SMOKE, "inspect_container", side_effect=inspect), \
                patch.object(SMOKE, "run", side_effect=run):
            errors = SMOKE.cleanup_owned(["docker", "compose"], "test", Path(folder),
                                         destroy=True, ready=True)
            self.assertEqual((Path(folder) / "minecraft-server-shutdown.log").read_text(), bad_log)
        self.assertEqual(stopped_services, ["minecraft-server", "packwiz-server"])
        self.assertEqual(len(errors), 1)
        self.assertIn("shutdown log audit failed", errors[0])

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

    def test_ready_server_must_expose_every_twilight_rule(self):
        replies = {
            "list": "There are 0 of a max of 20 players online:",
            "help chunky": "/chunky",
            "help spark": "/spark",
            "gamerule playersSleepingPercentage": "Gamerule playersSleepingPercentage is currently set to: 100",
            "gamerule randomTickSpeed": "Gamerule randomTickSpeed is currently set to: 3",
            "gamerule tfEnforcedProgression": "Gamerule tfEnforcedProgression is currently set to: false",
            "gamerule playersTfPortalDefaultDelay": "Gamerule playersTfPortalDefaultDelay is currently set to: 30",
            "gamerule playersTfPortalCreativeDelay": "Gamerule playersTfPortalCreativeDelay is currently set to: 0",
        }
        pack = ROOT / "stacks/1.21.1/pack"
        with patch.object(SMOKE, "rcon", side_effect=lambda _, cmd: replies[cmd]):
            SMOKE.rcon_smoke([], pack)
            for command in list(replies):
                if command.startswith("gamerule "):
                    with self.subTest(command=command), patch.dict(replies, {command: "Unknown command"}):
                        with self.assertRaisesRegex(SMOKE.SmokeFailure, command.split()[1]):
                            SMOKE.rcon_smoke([], pack)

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
        self.assertIn("mem_limit: 18g", content)
        self.assertIn("memswap_limit: 18g", content)
        self.assertIn("stop_grace_period: 120s", content)

    def test_effective_isolation_rejects_world_bind_and_unbounded_memory(self):
        container = {"Config": {"Labels": {"com.docker.compose.project": "test",
                      "com.docker.compose.service": "minecraft-server"}},
                     "HostConfig": {"Memory": 18 * 1024**3, "MemorySwap": 18 * 1024**3,
                                    "PortBindings": {}},
                     "Mounts": [{"Destination": "/data", "Type": "volume",
                                 "Name": "test_qa-server-data"}]}
        SMOKE.verify_isolation(container, "test", "minecraft-server", 18 * 1024**3)
        for mutation in ("memory", "swap", "mount", "ports", "owner"):
            changed = json.loads(json.dumps(container))
            if mutation == "memory": changed["HostConfig"]["Memory"] = 0
            if mutation == "swap": changed["HostConfig"]["MemorySwap"] = -1
            if mutation == "mount": changed["Mounts"][0]["Type"] = "bind"
            if mutation == "ports": changed["HostConfig"]["PortBindings"] = {"25565/tcp": [{}]}
            if mutation == "owner": changed["Config"]["Labels"]["com.docker.compose.project"] = "production"
            with self.subTest(mutation=mutation), self.assertRaises(SMOKE.SmokeFailure):
                SMOKE.verify_isolation(changed, "test", "minecraft-server", 18 * 1024**3)

    def test_late_abort_or_monitor_failure_preserves_volume(self):
        for reason in ("signal", "monitor"):
            SMOKE.ABORT_REQUESTED = None
            guard = Mock(failure=None)
            SMOKE.GUARD = guard
            def stop(*_args, **_kwargs):
                if reason == "signal": SMOKE.request_abort(signal.SIGTERM, None)
                else: guard.check.side_effect = SMOKE.ResourceFailure("lost monitor")
            def run(command, **kwargs):
                return subprocess.CompletedProcess(command, 0, "owned-id\n", "")
            with patch.object(SMOKE, "run", side_effect=run) as calls, \
                    patch.object(SMOKE, "stop_owned", side_effect=stop):
                errors = SMOKE.cleanup_owned(["docker", "compose"], "test", ROOT,
                                             destroy=True, ready=True)
            self.assertTrue(errors)
            self.assertFalse(any("down" in c.args[0] for c in calls.call_args_list))

    def test_cleanup_failure_still_attempts_other_service_and_never_removes(self):
        with patch.object(SMOKE, "run", return_value=SimpleNamespace(stdout="id\n")) as run, \
                patch.object(SMOKE, "stop_owned", side_effect=[SMOKE.SmokeFailure("stop failed"), None]) as stop:
            errors = SMOKE.cleanup_owned(["docker", "compose"], "test", ROOT,
                                         destroy=True, ready=True)
        self.assertEqual(stop.call_count, 2)
        self.assertIn("stop failed", errors[0])
        self.assertFalse(any("down" in c.args[0] for c in run.call_args_list))

    def test_removal_failure_is_reported(self):
        def run(command, **kwargs):
            if "down" in command: raise SMOKE.SmokeFailure("volume busy")
            return SimpleNamespace(stdout="")
        with patch.object(SMOKE, "run", side_effect=run):
            errors = SMOKE.cleanup_owned(["docker", "compose"], "test", ROOT,
                                         destroy=True, ready=True)
        self.assertTrue(any("volume busy" in error for error in errors))

    def test_stop_keeps_monitor_until_container_exits_and_checks_saved_data(self):
        events = []
        guard = Mock()
        guard.expect_cgroup_exit.side_effect = lambda: events.append("expect-exit")
        guard.attach_cgroup.side_effect = lambda path: events.append("detach")
        SMOKE.GUARD = guard
        container = {"Config": {"Labels": {"com.docker.compose.project": "test",
                     "com.docker.compose.service": "minecraft-server"}},
                     "State": {"Running": True, "StartedAt": "2026-10-03T00:00:00Z"}}
        stopped = {**container, "State": {**container["State"], "Running": False,
                                          "ExitCode": 0, "OOMKilled": False}}
        def run(command, **kwargs):
            events.append(command[1])
            return subprocess.CompletedProcess(command, 0, CLEAN_SHUTDOWN, "")
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(SMOKE, "inspect_container", side_effect=[container, stopped]), \
                patch.object(SMOKE, "run", side_effect=run):
            SMOKE.stop_owned("id", "test", "minecraft-server", Path(folder), require_saved=True)
        self.assertLess(events.index("expect-exit"), events.index("stop"))
        self.assertLess(events.index("stop"), events.index("detach"))

    def test_delayed_log_reader_receives_all_input_across_polls(self):
        log = "서버 로그\n" * 65536
        reader = "import sys, time; time.sleep(.4); sys.stdout.write(sys.stdin.read())"
        result = SMOKE.run([sys.executable, "-c", reader], input_text=log, timeout=5)
        self.assertEqual(result.stdout, log)

    def test_blocking_command_timeout_and_abort_are_bounded(self):
        with self.assertRaisesRegex(SMOKE.SmokeFailure, "timed out"):
            SMOKE.run([sys.executable, "-c", "import time; time.sleep(30)"], timeout=0.05)
        SMOKE.ABORT_REQUESTED = "test abort"
        with patch.object(SMOKE.subprocess, "Popen") as spawn:
            with self.assertRaisesRegex(SMOKE.SmokeFailure, "test abort"):
                SMOKE.run([sys.executable, "-c", "pass"])
            spawn.assert_not_called()

    def test_only_one_heavy_run_can_own_admission(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(SMOKE.tempfile, "gettempdir", return_value=folder):
            descriptor = SMOKE.acquire_test_lock()
            try:
                with self.assertRaisesRegex(SMOKE.SmokeFailure, "another heavy"):
                    SMOKE.acquire_test_lock()
            finally:
                os.close(descriptor)
            os.close(SMOKE.acquire_test_lock())

    def exercise_main(self, folder, *, cleanup_errors=(), stop_failure=None, fresh=True,
                      capture_failure=None, capture=False, soak_failure=None, soak=False,
                      workload_audit_failure=None):
        args = SimpleNamespace(timeout=10, quest_runtime_output=None, restart=False,
                               soak_duration=60 if soak else 0, soak_radius=2048,
                               soak_poll=10, soak_save_interval=30,
                               recipe_runtime_output=Path(folder)/"recipes" if capture else None,
                               fresh_volume=fresh, destroy_fresh_volume=fresh, readiness_only=False,
                               container_memory_gib=18, minimum_available_gib=29,
                               minimum_disk_gib=1, evidence_dir=Path(folder)/"evidence",
                               pack=ROOT/"stacks/1.21.1/pack", server_root=ROOT/"stacks/1.21.1/server")
        if soak:
            args.restart = True
        guard = Mock(failure=None)
        guard.summary.return_value = {"failure": None}
        if stop_failure:
            guard.stop.side_effect = lambda: guard.summary.configure_mock(return_value={"failure": stop_failure})
        calls = []
        guard.admit.side_effect = lambda: calls.append(["admit"])
        def run(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0, folder if "info" in command else "", "")
        with ExitStack() as stack:
            for name, value in {
                "parse_args": Mock(return_value=args), "ResourceGuard": Mock(return_value=guard),
                "acquire_test_lock": Mock(side_effect=lambda: os.open(os.devnull, os.O_RDWR)),
                "run": Mock(side_effect=run), "validate_heap_budget": Mock(),
                "container_id": Mock(return_value="id"), "inspect_container": Mock(return_value={"State":{"Running":True}}),
                "verify_isolation": Mock(), "wait_for_health": Mock(), "attach_monitor": Mock(),
                "started_at": Mock(return_value="now"), "current_log": Mock(return_value="server log\n"),
                "require_done_marker": Mock(),
                "audit": Mock(side_effect=[None, workload_audit_failure] if workload_audit_failure else None),
                "rcon_smoke": Mock(),
                "cleanup_owned": Mock(side_effect=lambda *a, **k: calls.append(['cleanup']) or list(cleanup_errors)),
                "capture_runtime": Mock(side_effect=capture_failure, return_value={"schema": 1}),
                "exercise_soak": Mock(side_effect=soak_failure, return_value={"passed": True}),
            }.items(): stack.enter_context(patch.object(SMOKE, name, value))
            result = SMOKE.main()
        return result, calls, guard, json.loads((args.evidence_dir/"result.json").read_text())

    def test_soak_failure_still_runs_owned_cleanup_and_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            result, calls, _, evidence = self.exercise_main(folder, soak=True, soak_failure=ValueError('workload failed'))
        self.assertEqual(result, 1)
        self.assertFalse(evidence['passed'])
        self.assertIn('workload failed', evidence['failures'])
        self.assertIn(['cleanup'], calls)

    def test_soak_rejects_existing_deployment_before_launch(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(SystemExit, 'fresh-volume'):
                self.exercise_main(folder, soak=True, fresh=False)

    def test_soak_log_error_fails_even_when_workload_health_passed(self):
        with tempfile.TemporaryDirectory() as folder:
            result, calls, _, evidence = self.exercise_main(
                folder, soak=True, workload_audit_failure=SMOKE.SmokeFailure('generation error'))
            self.assertTrue((Path(folder)/'evidence/soak.log').is_file())
        self.assertEqual(result, 1)
        self.assertTrue(evidence['soak']['passed'])
        self.assertIn('generation error', evidence['failures'])
        self.assertIn(['cleanup'], calls)

    def test_main_propagates_cleanup_and_late_monitor_failure(self):
        for cleanup, monitor in [(["could not clean"], None), ([], "thread did not stop")]:
            with tempfile.TemporaryDirectory() as folder:
                result, _, _, evidence = self.exercise_main(folder, cleanup_errors=cleanup, stop_failure=monitor)
            self.assertEqual(result, 1)
            self.assertFalse(evidence["passed"])

    def test_fresh_launch_readmits_after_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            result, calls, guard, evidence = self.exercise_main(folder)
        self.assertEqual(result, 0)
        self.assertTrue(evidence["passed"])
        self.assertTrue(any("create" in c for c in calls))
        guard.admit.assert_called_once()
        admission = calls.index(["admit"])
        creation = next(i for i, c in enumerate(calls) if "create" in c)
        startup = next(i for i, c in enumerate(calls) if c[-2:] == ["start", "minecraft-server"])
        self.assertLess(creation, admission)
        self.assertLess(admission, startup)

    def test_existing_deployment_inspection_does_not_start_or_stop(self):
        with tempfile.TemporaryDirectory() as folder:
            result, calls, _, evidence = self.exercise_main(folder, fresh=False)
        self.assertEqual(result, 0)
        self.assertTrue(evidence["passed"])
        self.assertFalse(any(word in c for c in calls for word in ("start", "stop", "up", "down", "create")))

    def test_recipe_capture_readmits_and_records_result(self):
        with tempfile.TemporaryDirectory() as folder:
            result, _, guard, evidence = self.exercise_main(folder, capture=True)
        self.assertEqual(result, 0)
        self.assertEqual(guard.admit.call_count, 2)
        self.assertIn("recipe_capture", evidence)

    def test_recipe_capture_failure_prevents_success(self):
        with tempfile.TemporaryDirectory() as folder:
            result, _, _, evidence = self.exercise_main(
                folder, capture=True, capture_failure=ValueError("partial export"))
        self.assertEqual(result, 1)
        self.assertFalse(evidence["passed"])
        self.assertIn("partial export", evidence["failures"])

    def test_recipe_capture_cannot_mutate_existing_deployment(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(SystemExit, "requires --fresh-volume"):
                self.exercise_main(folder, capture=True, fresh=False)


if __name__ == "__main__":
    unittest.main()
