"""Exercise resource policy using tiny proc/cgroup fixtures, never a server."""

import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from server_resources import GIB, ResourceFailure, ResourceGuard


class ResourceGuardTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.proc = self.root / "proc"
        (self.proc / "pressure").mkdir(parents=True)
        self.set_available(40)
        (self.proc / "vmstat").write_text("pswpin 10\npswpout 20\n")
        (self.proc / "pressure/memory").write_text(
            "some avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"
            "full avg10=0.00 avg60=0.00 avg300=0.00 total=0\n")
        (self.proc / "stat").write_text("cpu 100 0 50 800 50 0 0 0 0 0\n")
        (self.proc / "loadavg").write_text("0.50 0.25 0.10 1/200 123\n")
        self.now = 100.0
        self.guard = ResourceGuard(self.root / "resources.jsonl", proc_root=self.proc,
                                   clock=lambda: self.now)
        self.addCleanup(self.guard.stop)

    def set_available(self, gib):
        (self.proc / "meminfo").write_text(
            f"MemAvailable: {int(gib * GIB / 1024)} kB\nSwapTotal: 2048 kB\nSwapFree: 1024 kB\n")

    def cgroup(self):
        path = self.root / "cgroup"
        path.mkdir()
        (path / "memory.current").write_text(str(GIB))
        (path / "memory.peak").write_text(str(2 * GIB))
        (path / "memory.events").write_text("low 0\nhigh 0\nmax 0\noom 2\noom_kill 1\n")
        return path

    def test_admission_and_jsonl_metrics(self):
        self.guard.admit()
        self.guard.set_phase("reload")
        (self.proc / "vmstat").write_text("pswpin 13\npswpout 25\n")
        (self.proc / "stat").write_text("cpu 150 0 50 840 60 0 0 0 0 0\n")
        sample = self.guard.sample()
        self.assertEqual(sample["swap_in_pages_delta"], 3)
        self.assertEqual(sample["swap_out_pages_delta"], 5)
        self.assertEqual(sample["swap_used_bytes"], 1024**2)
        self.assertEqual(sample["cpu_percent"], 50)
        self.assertEqual(sample["phase"], "reload")
        lines = self.guard.log_path.read_text().splitlines()
        self.assertEqual(json.loads(lines[-1]), sample)
        self.assertEqual(self.guard.summary()["min_available_bytes"], 40 * GIB)

    def test_low_admission_prevents_thread_launch(self):
        self.set_available(27)
        with self.assertRaisesRegex(ResourceFailure, "admission"):
            self.guard.start()
        self.assertIsNone(self.guard._thread)

    def test_threshold_reset_and_three_low_samples(self):
        self.guard.admit()
        for available in (15, 15, 16, 15, 15):
            self.set_available(available)
            self.guard.sample()
            self.guard.check()
        self.guard.sample()
        with self.assertRaisesRegex(ResourceFailure, "sustained"):
            self.guard.check()
        self.set_available(40)
        self.guard.sample()
        self.assertIsNotNone(self.guard.failure)

    def test_immediate_abort_and_cleanup_still_samples(self):
        self.guard.admit()
        self.set_available(11)
        self.guard.sample()
        with self.assertRaisesRegex(ResourceFailure, "immediate"):
            self.guard.check()
        self.guard.set_phase("cleanup")
        self.guard.attach_cgroup(None)
        self.guard.sample()
        self.assertEqual(self.guard.summary()["samples"], 3)
        self.guard.stop()  # Never rethrows an abort during caller cleanup.

    def test_oom_baseline_and_aggregate_peak(self):
        cgroup = self.cgroup()
        self.guard.attach_cgroup(cgroup)
        self.guard.admit()
        self.guard.check()  # Historical counters are a baseline, not new OOMs.
        (cgroup / "memory.events").write_text("oom 3\noom_kill 1\n")
        self.guard.sample()
        with self.assertRaisesRegex(ResourceFailure, "oom"):
            self.guard.check()
        self.guard.detach_cgroup()
        self.guard.sample()
        self.assertEqual(self.guard.summary()["peak_cgroup_bytes"], 2 * GIB)

    def test_missing_cgroup_fails_closed(self):
        cgroup = self.cgroup()
        self.guard.attach_cgroup(cgroup)
        (cgroup / "memory.current").unlink()
        with self.assertRaisesRegex(ResourceFailure, "observation failed"):
            self.guard.sample()

    def test_expected_exit_retains_samples_until_disappearance(self):
        cgroup = self.cgroup()
        self.guard.attach_cgroup(cgroup)
        self.guard.expect_cgroup_exit()
        self.assertIsNotNone(self.guard.sample()["cgroup"])
        for path in cgroup.iterdir():
            path.unlink()
        cgroup.rmdir()
        self.assertIsNone(self.guard.sample()["cgroup"])
        self.guard.check()
        self.assertEqual(self.guard.summary()["samples"], 2)
        self.assertEqual(self.guard.summary()["peak_cgroup_bytes"], 2 * GIB)

    def test_oom_during_expected_shutdown_still_aborts(self):
        cgroup = self.cgroup()
        self.guard.attach_cgroup(cgroup)
        self.guard.expect_cgroup_exit()
        (cgroup / "memory.events").write_text("oom 2\noom_kill 2\n")
        self.guard.sample()
        with self.assertRaisesRegex(ResourceFailure, "oom_kill"):
            self.guard.check()

    def test_expected_exit_does_not_hide_other_monitor_errors(self):
        cgroup = self.cgroup()
        self.guard.attach_cgroup(cgroup)
        self.guard.expect_cgroup_exit()
        (cgroup / "memory.current").write_text("invalid")
        with self.assertRaises(ResourceFailure):
            self.guard.sample()

    def test_fresh_attachment_rejects_preexisting_oom(self):
        cgroup = self.cgroup()
        with self.assertRaisesRegex(ResourceFailure, "before attachment"):
            self.guard.attach_cgroup(cgroup, allow_existing_oom=False)

    def test_fresh_zero_oom_attachment(self):
        cgroup = self.cgroup()
        (cgroup / "memory.events").write_text("oom 0\noom_kill 0\n")
        self.guard.attach_cgroup(cgroup, allow_existing_oom=False)
        self.guard.sample()
        self.guard.check()

    def test_identity_change_discards_obsolete_errors_and_events(self):
        cgroup = self.cgroup()
        original = Path.read_text
        for outcome in ("missing", "oom"):
            with self.subTest(outcome=outcome):
                self.guard.attach_cgroup(cgroup)
                switched = False

                def change_identity(path, *args, **kwargs):
                    nonlocal switched
                    if path == cgroup / "memory.current" and not switched:
                        # Same path attached again must also replace identity.
                        self.guard.detach_cgroup()
                        self.guard.attach_cgroup(cgroup)
                        switched = True
                        if outcome == "missing":
                            raise FileNotFoundError("old cgroup disappeared")
                    if path == cgroup / "memory.events" and switched:
                        return "oom 99\noom_kill 99\n"
                    return original(path, *args, **kwargs)

                with patch.object(Path, "read_text", change_identity):
                    observation = self.guard.sample()
                self.assertTrue(switched)
                self.assertIsNone(observation["cgroup"])
                self.guard.check()
                self.assertEqual(self.guard.summary()["peak_cgroup_bytes"], 0)
                self.assertIsNotNone(self.guard.sample()["cgroup"])
                # Reset only aggregate fixture state for the next subcase.
                self.guard._peak = 0

    def test_read_and_write_failure_latch(self):
        for failure in ("read", "write"):
            with self.subTest(failure=failure):
                guard = ResourceGuard(self.root if failure == "write" else self.root / "log",
                                      proc_root=self.proc)
                if failure == "read":
                    with patch.object(Path, "read_text", side_effect=OSError("broken proc")):
                        with self.assertRaises(ResourceFailure):
                            guard.sample()
                else:
                    with self.assertRaises(ResourceFailure):
                        guard.sample()
                with self.assertRaises(ResourceFailure):
                    guard.check()

    def test_stale_heartbeat(self):
        self.guard.admit()
        self.now += 6
        with self.assertRaisesRegex(ResourceFailure, "stale"):
            self.guard.check()
        self.assertEqual(self.guard.summary()["last_sample_age_seconds"], 6)

    def test_live_admission_never_waits_for_sampler_lock(self):
        for state in ("fresh", "old", "missing", "insufficient"):
            with self.subTest(state=state):
                guard = ResourceGuard(self.root / f"admission-{state}.jsonl", proc_root=self.proc,
                                      clock=lambda: self.now)
                guard.sample()
                worker_release = threading.Event()
                worker = threading.Thread(target=worker_release.wait, daemon=True)
                worker.start()
                guard._thread = worker
                if state == "old":
                    guard._last_sample -= 3  # Younger than heartbeat failure, too old for admission.
                    guard._last_observation["monotonic"] -= 3
                elif state == "missing":
                    guard._last_observation = None
                elif state == "insufficient":
                    guard._last_observation["available_bytes"] = 27 * GIB
                done = threading.Event()
                results = []

                def admit():
                    try:
                        results.append(guard.admit())
                    except ResourceFailure as exc:
                        results.append(exc)
                    finally:
                        done.set()

                guard._sample_lock.acquire()
                admission = threading.Thread(target=admit, daemon=True)
                try:
                    with patch.object(Path, "read_text", side_effect=AssertionError("Main admission did I/O")):
                        admission.start()
                        self.assertTrue(done.wait(0.5), "Live admission blocked behind sampler")
                finally:
                    guard._sample_lock.release()
                    worker_release.set()
                    admission.join(1)
                    worker.join(1)
                    guard.stop()
                self.assertEqual(len(results), 1)
                if state == "fresh":
                    self.assertEqual(results[0]["available_bytes"], 40 * GIB)
                else:
                    self.assertIsInstance(results[0], ResourceFailure)

    def test_sustained_pressure_warning(self):
        self.guard.admit()
        for total in (1000, 2000, 3000):
            (self.proc / "pressure/memory").write_text(
                f"some avg10=0.00 avg60=0.00 avg300=0.00 total={total}\n"
                "full avg10=0.00 avg60=0.00 avg300=0.00 total=0\n")
            sample = self.guard.sample()
        self.assertEqual(sample["memory_stall_us_delta"], {"some": 1000, "full": 0})
        self.assertTrue(any("pressure" in warning for warning in sample["warnings"]))
        self.guard.check()

    def test_lingering_average_does_not_turn_one_host_stall_into_repeated_pressure(self):
        self.guard.admit()
        (self.proc / "pressure/memory").write_text(
            "some avg10=4.00 avg60=1.00 avg300=0.25 total=500000\n"
            "full avg10=3.00 avg60=0.50 avg300=0.10 total=400000\n")
        self.assertEqual(self.guard.sample()["memory_stall_us_delta"]["full"], 400000)
        for _ in range(4):
            sample = self.guard.sample()
            self.assertEqual(sample["memory_stall_us_delta"], {"some": 0, "full": 0})
            self.assertEqual(sample["warnings"], [])
        for count in (21, 22, 23):
            (self.proc / "vmstat").write_text(f"pswpin 10\npswpout {count}\n")
            sample = self.guard.sample()
        self.assertTrue(sample["warnings"])

    def test_cgroup_pressure_and_swap_are_distinct_from_host_and_optional(self):
        cg = self.cgroup()
        self.guard.attach_cgroup(cg)
        group = self.guard.sample()["cgroup"]
        self.assertIsNone(group["memory_psi"])
        self.assertIsNone(group["swap_current_bytes"])
        (cg / "memory.pressure").write_text(
            "some avg10=0.00 avg60=0.00 avg300=0.00 total=98\n"
            "full avg10=0.00 avg60=0.00 avg300=0.00 total=72\n")
        (cg / "memory.swap.current").write_text("0\n")
        sample = self.guard.sample()
        self.assertEqual(sample["cgroup"]["memory_psi"]["some"]["total"], 98)
        self.assertEqual(sample["cgroup"]["swap_current_bytes"], 0)
        self.assertEqual(sample["memory_psi"]["some"]["total"], 0)

    def test_background_sampling_during_blocking_work(self):
        guard = ResourceGuard(self.root / "background.jsonl", proc_root=self.proc,
                              interval=0.01, stale_seconds=1)
        self.addCleanup(guard.stop)
        guard.start()
        deadline = time.monotonic() + 2
        while guard.summary()["samples"] < 3 and time.monotonic() < deadline:
            threading.Event().wait(0.01)
        guard.stop()
        self.assertGreaterEqual(guard.summary()["samples"], 3)
        self.assertFalse(guard._thread.is_alive())
        self.assertIsNone(guard.failure)

    def test_dead_thread_and_start_failure(self):
        self.guard.admit()
        self.guard._thread = threading.Thread(target=lambda: None)
        with self.assertRaisesRegex(ResourceFailure, "stopped unexpectedly"):
            self.guard.check()
        guard = ResourceGuard(self.root / "start-failure.jsonl", proc_root=self.proc)
        with patch.object(threading.Thread, "start", side_effect=RuntimeError("no threads")):
            with self.assertRaisesRegex(ResourceFailure, "failed to start"):
                guard.start()
        guard.stop()

    def test_worker_keeps_observing_after_monitor_failure(self):
        guard = ResourceGuard(self.root / "recovery.jsonl", proc_root=self.proc,
                              interval=0.01, stale_seconds=1)
        self.addCleanup(guard.stop)
        original = guard.sample
        recovered = threading.Event()
        calls = 0

        def interrupted_sample():
            nonlocal calls
            calls += 1
            if calls == 2:
                guard._fail("Injected read failure")
                raise ResourceFailure("Injected read failure")
            result = original()
            if calls > 2:
                recovered.set()
            return result

        with patch.object(guard, "sample", interrupted_sample):
            guard.start()
            self.assertTrue(recovered.wait(1))
            with self.assertRaisesRegex(ResourceFailure, "Injected read failure"):
                guard.check()
            guard.stop()
        self.assertGreaterEqual(guard.summary()["samples"], 2)
        self.assertFalse(guard._thread.is_alive())

    def test_blocked_observation_does_not_block_staleness_check(self):
        self.guard.admit()
        entered, release = threading.Event(), threading.Event()
        original = Path.read_text

        def slow_read(path, *args, **kwargs):
            entered.set()
            release.wait(2)
            return original(path, *args, **kwargs)

        with patch.object(Path, "read_text", slow_read):
            worker = threading.Thread(target=self.guard.sample)
            worker.start()
            self.assertTrue(entered.wait(1))
            try:
                self.now += 6
                with self.assertRaisesRegex(ResourceFailure, "stale"):
                    self.guard.check()
            finally:
                release.set()
                worker.join(2)
            self.assertFalse(worker.is_alive())


if __name__ == "__main__":
    unittest.main()
