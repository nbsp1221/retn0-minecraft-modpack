"""Keep proven upstream messages separate from real load failures."""
import importlib.util
from pathlib import Path
import sys
import unittest

spec = importlib.util.spec_from_file_location('server_log_audit', Path(__file__).resolve().parents[1] / 'scripts/audit-server-log.py')
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class VehicleStartupTest(unittest.TestCase):
    def test_only_pinned_loader_banner_is_informational(self):
        prefix = '[modloading-worker-0/ERROR] [mts/]: MTSERROR: '
        banner = prefix + 'Welcome to MTS VERSION: 24.0.0'
        failures = [
            prefix + 'Could not do model-based legacy compats on mtsofficialpack:engineamci4.',
            prefix + 'For input string: "roller2"',
            banner.replace('24.0.0', '25.0.0'),
            banner.replace('[mts/]', '[kubejs/]'),
            banner.replace('/ERROR]', '/FATAL]'),
            banner + ' failed',
        ]
        findings, warnings, _ = audit.classify([banner, '[12:00:00] ' + banner, *failures])
        self.assertEqual([finding.text for finding in findings], failures)
        self.assertEqual([w.category for w in warnings], ['IV 24 startup banner'] * 2)


class WarningTest(unittest.TestCase):
    def test_physics_diagnostics_remain_visible_together(self):
        prefix = '[Server thread/WARN] [ca.mo.ModCore/]: Calculating Immersive Railroading Physics '
        lines = [prefix + 'Iteration took 60ms (0, 0, 0)', prefix + 'took 61ms (0, 0, 0)']
        findings, warnings, _ = audit.classify(lines)
        self.assertFalse(findings)
        self.assertEqual([(w.line_number, w.text) for w in warnings], list(enumerate(lines, 1)))

    def test_failures_are_not_demoted_by_warn_level(self):
        for msg in ["Couldn't parse element", "Unknown registry key", "Loaded with 1 errors",
                    "Loaded with 2 failed recipes", "can't parse backups index", "Failed to save chunk",
                    "java.lang.NoSuchMethodError", "[KubeJS Server/ERROR] script failed"]:
            with self.subTest(msg=msg):
                failures, warnings, _ = audit.classify(['[Server thread/WARN] ' + msg])
                self.assertEqual(len(failures), 1)
                self.assertFalse(warnings)

    def test_hard_error_is_not_hidden_by_warning_text(self):
        line = '[Server thread/ERROR] [yungsapi/]: WARNING: block Block{minecraft:iron_ore} added to BlockStateRandomizer exceeds max probabiltiy of 1!'
        findings, _, _ = audit.classify([line, 'server-1 | ' + line + ' | details'])
        self.assertEqual(len(findings), 2)


if __name__ == '__main__':
    unittest.main()
