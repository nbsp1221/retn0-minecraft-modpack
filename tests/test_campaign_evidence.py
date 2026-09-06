"""A registry-proven chemical correction must not reinterpret real items."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ChemicalEvidenceTest(unittest.TestCase):
    def test_only_unambiguous_chemical_namespaces_change(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            registries = root / "runtime/registries"
            registries.mkdir(parents=True)
            (registries / "item.json").write_text(json.dumps({"example:shared": "Item"}))
            (registries / "chemical.json").write_text(json.dumps({"example:gas": {}, "example:shared": {}}))
            graph = {
                "schema": 2,
                "resources": ["item:example:gas", "item:example:shared", "item:example:unknown"],
                "resourceMetadata": {"item:example:gas": {"kind": "item", "value": "example:gas"}},
                "processes": [{"id": "example:reaction", "in": {"item:example:shared": 1}, "out": {"item:example:gas": 250, "item:example:unknown": 3}, "time": 80}],
            }
            original = root / "input.json"
            original.write_text(json.dumps(graph))
            output = root / "output.json"
            subprocess.run([sys.executable, str(ROOT / "scripts/repair-chemical-graph.py"), str(original), str(root / "runtime"), str(output)], check=True, capture_output=True)
            corrected = json.loads(output.read_text())
            self.assertEqual(corrected["processes"][0]["out"], {"chemical:example:gas": 250, "item:example:unknown": 3})
            self.assertEqual(corrected["processes"][0]["in"], graph["processes"][0]["in"])
            self.assertEqual(corrected["processes"][0]["time"], 80)
            self.assertEqual(corrected["resourceMetadata"]["chemical:example:gas"]["kind"], "chemical")
            self.assertEqual(json.loads(original.read_text()), graph)


if __name__ == "__main__":
    unittest.main()
