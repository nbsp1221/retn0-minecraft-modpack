"""Exercise the same packwiz checks used before a client export."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PackIndexTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pack = self.root / "stacks/1.16.5/pack"
        shutil.copytree(ROOT / "stacks/1.16.5/pack", self.pack)
        (self.root / "scripts").mkdir()
        for name in ("validate-pack.py", "pack_paths.py"):
            shutil.copyfile(ROOT / "scripts" / name, self.root / "scripts" / name)

    def validate(self):
        return subprocess.run(
            [sys.executable, "scripts/validate-pack.py", self.pack],
            cwd=self.root, text=True, capture_output=True,
        )

    def check_error(self, message):
        result = self.validate()
        self.assertEqual(result.returncode, 1)
        self.assertIn(message, result.stderr)

    def test_stale_index_digest(self):
        with (self.pack / "index.toml").open("a") as index:
            index.write("\n")
        self.check_error("current SHA-256")

    def test_missing_crafttweaker_index_entry(self):
        (self.pack / "scripts/new.zs").write_text("// recipe")
        self.check_error("runtime file missing from index: scripts/new.zs")

    def test_packwiz_ignore_controls_selection_without_editing_index(self):
        (self.pack / "scripts/local.zs").write_text("// local")
        with (self.pack / ".packwizignore").open("a") as rules:
            rules.write("\n/scripts/local.zs\n")
        index = self.pack / "index.toml"
        before = index.read_bytes()
        result = self.validate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(index.read_bytes(), before)

    def test_changed_recipe_requires_refresh(self):
        with next((self.pack / "scripts").glob("*.zs")).open("a") as recipe:
            recipe.write("// changed")
        self.check_error("stale index entry")
