"""Keep the proven stock-palette warning separate from real load failures."""
import importlib.util
from pathlib import Path
import sys
import unittest

spec = importlib.util.spec_from_file_location('server_log_audit', Path(__file__).resolve().parents[1] / 'scripts/audit-server-log.py')
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class StockPaletteWarningTest(unittest.TestCase):
    def test_exact_upstream_palette_warning_is_classified(self):
        line = '[Server thread/WARN] [yungsapi/]: WARNING: block Block{minecraft:iron_ore} added to BlockStateRandomizer exceeds max probabiltiy of 1!'
        self.assertEqual(audit.allowed_warning(line), 'YUNG stock stronghold ore palette float overflow')
        self.assertIsNone(audit.allowed_warning(line.replace('minecraft:iron_ore', 'mod:critical_resource')))
        self.assertIsNone(audit.allowed_warning(line.replace('[yungsapi/]', '[kubejs/]')))

    def test_hard_error_is_not_hidden_by_warning_text(self):
        line = '[Server thread/ERROR] [yungsapi/]: WARNING: block Block{minecraft:iron_ore} added to BlockStateRandomizer exceeds max probabiltiy of 1!'
        findings, _, _ = audit.classify([line])
        self.assertTrue(findings)


if __name__ == '__main__':
    unittest.main()
