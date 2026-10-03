import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from server_soak import exercise, SoakFailure, partition_soak_log


class SoakWorkloadTests(unittest.TestCase):
    def test_lag_partition_is_workload_local_and_preserves_other_errors(self):
        lag = "[20:08:15] [Server thread/WARN] [minecraft/MinecraftServer]: Can't keep up! Is the server overloaded? Running 6368ms or 127 ticks behind\n"
        before = 'startup\n' + lag
        error = '[20:08:16] [Server thread/ERROR] generation failed\n'
        after = before + '\x1b[33m' + lag + error + lag.replace('WARN', 'ERROR')
        audit, report = partition_soak_log(before, after)
        self.assertTrue(audit.startswith(before))
        self.assertIn(error, audit)
        self.assertIn(lag.replace('WARN', 'ERROR'), audit)
        self.assertEqual(len(report['warnings']), 1)
        self.assertEqual(report['max_behind_ms'], 6368)
        self.assertEqual(report['player_performance'], 'unmeasured')

    def test_rotated_or_incomplete_log_boundary_is_rejected(self):
        for before, after in [('old\n', 'new\n'), ('partial', 'partialmore\n')]:
            with self.assertRaisesRegex(SoakFailure, 'boundary'):
                partition_soak_log(before, after)

    def test_quoted_lag_in_error_and_incomplete_record_are_not_removed(self):
        lag = "[20:08:15] [Server thread/WARN] [minecraft/MinecraftServer]: Can't keep up! Is the server overloaded? Running 6368ms or 127 ticks behind"
        error = '[20:08:16] [Server thread/ERROR] [mod/]: failed while parsing | ' + lag + '\n'
        before = 'startup\n'
        audit, report = partition_soak_log(before, before + error + lag)
        self.assertEqual(audit, before + error + lag)
        self.assertEqual(report['warnings'], [])
        audit, report = partition_soak_log(before, before + 'minecraft-server-1  | ' + lag + '\n')
        self.assertEqual(audit, before)
        self.assertEqual(len(report['warnings']), 1)

    def run_workload(self, folder, *, progress=None, abort=False, low_disk=False, rejected=False):
        now = [0]
        calls = []
        def command(text):
            calls.append(text)
            if rejected and text == 'chunky start':
                return 'The server only has insufficient disk space. Type chunky confirm.'
            if text == 'chunky progress':
                if callable(progress):
                    return progress(now[0])
                return progress if progress is not None else f'Task running for overworld. Processed: {now[0] + 1} chunks'
            return {'chunky world minecraft:overworld': 'World changed to overworld.',
                    'chunky center 100000 100000': 'Center changed to 100000, 100000.',
                    'chunky radius 2048': 'Radius changed to 2048.',
                    'chunky shape square': 'Shape changed to square.',
                    'chunky start': 'Task started in overworld.',
                    'chunky pause': 'Task paused for overworld.',
                    'save-all flush': 'Saved the game'}[text]
        def check_abort():
            if abort and now[0] >= 1:
                raise RuntimeError('pressure abort')
        def sleep(seconds):
            now[0] += seconds
        with patch('server_soak.shutil.disk_usage', return_value=SimpleNamespace(free=0 if low_disk else 100 * 1024**3)):
            result = exercise(duration=5, radius=2048, poll=1, save_interval=2,
                              evidence=Path(folder)/'soak.json', command=command,
                              check_alive=lambda: None, check_abort=check_abort,
                              disk_roots=[Path(folder)], minimum_disk_gib=8,
                              clock=lambda: now[0], sleep=sleep)
        return result, calls

    def test_observed_progress_is_paused_saved_and_recorded(self):
        with tempfile.TemporaryDirectory() as folder:
            result, calls = self.run_workload(folder)
            self.assertTrue(result['passed'])
            self.assertEqual(result['elapsed_seconds'], 5)
            self.assertEqual(calls[-2:], ['chunky pause', 'save-all flush'])
            self.assertNotIn('chunky cancel', calls)
            self.assertNotIn('chunky confirm', calls)

    def test_early_completion_and_stalled_generation_do_not_pass(self):
        for progress in ('No tasks running.', 'Task running for overworld. Processed: 0 chunks'):
            with self.subTest(progress=progress), tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(SoakFailure):
                    self.run_workload(folder, progress=progress)
                self.assertFalse(json.loads((Path(folder)/'soak.json').read_text())['passed'])

    def test_pressure_propagates_promptly_with_partial_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(RuntimeError, 'pressure abort'):
                self.run_workload(folder, abort=True)
            result = json.loads((Path(folder)/'soak.json').read_text())
            self.assertFalse(result['passed'])
            self.assertEqual(result['elapsed_seconds'], 1)

    def test_completion_between_last_poll_and_deadline_is_rejected(self):
        def progress(now):
            return 'No tasks running.' if now >= 5 else f'Task running for overworld. Processed: {now + 1} chunks'
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(SoakFailure, 'no ongoing'):
                self.run_workload(folder, progress=progress)
            self.assertFalse(json.loads((Path(folder)/'soak.json').read_text())['passed'])

    def test_disk_reserve_and_rejected_start_do_not_pass(self):
        for kwargs in ({'low_disk': True}, {'rejected': True}):
            with self.subTest(kwargs=kwargs), tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(SoakFailure):
                    self.run_workload(folder, **kwargs)
                self.assertFalse(json.loads((Path(folder)/'soak.json').read_text())['passed'])
