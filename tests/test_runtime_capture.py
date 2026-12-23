"""Capture provenance, asynchronous completion, and failure evidence regressions."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import runtime_capture as capture


class RuntimeCaptureTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pack = self.root / "pack"
        self.data = self.root / "data"
        self.export = self.data / "local/kubejs/export"
        self.destination = self.root / "snapshot"
        self.pack.mkdir()
        self.export.mkdir(parents=True)
        (self.pack / "pack.toml").write_text('[versions]\nminecraft="1.21.1"\nneoforge="21.1.1"\n')
        self.put("mods/test.pw.toml", 'filename="test.jar"\nside="both"\n[download]\nhash-format="sha256"\nhash="' + hashlib.sha256(b"jar").hexdigest() + '"\n')
        self.put("mods/client.pw.toml", 'filename="client.jar"\nside="client"\n')
        self.put("kubejs/server_scripts/recipes.js", "ServerEvents.recipes(event => {})")
        self.put("config/ae2-common.toml", '[condenser]\nmatterBalls=256\n')
        (self.data / "mods").mkdir()
        (self.data / "mods/test.jar").write_bytes(b"jar")
        for name in ("kubejs/server_scripts/recipes.js", "config/ae2-common.toml"):
            output = self.data / name
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.pack / name, output)
        self.reindex()
        self.calls = []
        self.checks = 0
        self.export_mutation = lambda: None
        self.copy_mutation = lambda: None
        self.rcon_marker = True
        self.log_marker = False
        self.log_message = capture.COMPLETION_MARKER
        self.patches = [patch.object(capture, "EXPORT_TIMEOUT", 0.05), patch.object(capture, "POLL_INTERVAL", 0)]
        for mocked in self.patches:
            mocked.start()
            self.addCleanup(mocked.stop)

    def put(self, name, content):
        path = self.pack / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def reindex(self):
        entries = []
        for file in sorted(self.pack.rglob("*")):
            if file.is_file() and file.name not in {"pack.toml", "index.toml"}:
                entries.append(f'[[files]]\nfile={json.dumps(file.relative_to(self.pack).as_posix())}\nhash="{hashlib.sha256(file.read_bytes()).hexdigest()}"\n')
        (self.pack / "index.toml").write_text('hash-format="sha256"\n' + "\n".join(entries))
        self.hashes = {name: hashlib.sha256((self.pack / name).read_bytes()).hexdigest() for name in ("pack.toml", "index.toml")}

    def check(self):
        self.checks += 1

    def guarded_run(self, args, **kwargs):
        self.check()
        self.calls.append(args)
        result = subprocess.CompletedProcess(args, 0, "", "")
        if args[:2] == ["docker", "cp"]:
            remote = args[2].split(":", 1)[1]
            source = self.data / remote.removeprefix("/data/").removesuffix("/.")
            target = Path(args[3])
            if source.is_dir():
                shutil.copytree(source, target, dirs_exist_ok=True)
            else:
                shutil.copyfile(source, target)
            if source == self.export:
                self.copy_mutation()
        elif args[:2] == ["docker", "logs"]:
            result.stdout = self.log_message if self.log_marker else ""
        elif "ps" in args:
            result.stdout = "container123\n"
        elif "sh" in args:
            if "capture" in args:
                result.returncode = int(any(self.export.iterdir()))
        elif "test" in args:
            path = self.data / args[-1].removeprefix("/data/")
            result.returncode = int(not path.is_file() or ("-s" in args and not path.stat().st_size))
        elif "mkdir" not in args:
            self.fail(f"unexpected command {args}")
        return result

    def rcon(self, compose, command):
        self.assertEqual(command, "kubejs export debug")
        files = {"mods.json": [{"id": "minecraft", "version": "1.21.1"}, {"id": "neoforge", "version": "21.1.1"}],
                 "recipes/minecraft/test.json": {"type": "minecraft:crafting_shapeless"}}
        for name, value in files.items():
            file = self.export / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps(value))
        (self.export / "index.json").write_text(json.dumps(list(files)))
        self.export_mutation()
        return capture.COMPLETION_MARKER if self.rcon_marker else "Reloading server and exporting data..."

    def invoke(self):
        return capture.capture_runtime(["docker", "compose"], self.pack, self.destination, self.hashes,
                                       run=self.guarded_run, rcon=self.rcon, check_abort=self.check)

    def incomplete(self):
        self.assertFalse((self.destination / "workbench-manifest.json").exists())
        self.assertTrue((self.destination / "CAPTURE-INCOMPLETE").exists())

    def test_complete_capture_binds_all_files_and_installed_inputs(self):
        manifest = self.invoke()
        self.assertEqual(manifest["recipeFiles"], 1)
        self.assertEqual(manifest["pack"]["files"], self.hashes)
        self.assertIn("recipes/minecraft/test.json", manifest["exportFiles"])
        self.assertIn("config/ae2-common.toml", manifest["serverInputFiles"])
        self.assertEqual(set(manifest["installedArtifacts"]), {"test.jar"})
        self.assertTrue((self.destination / "index.json").is_file())
        self.assertFalse((self.destination / "CAPTURE-INCOMPLETE").exists())
        self.assertGreater(self.checks, 20)
        self.assertFalse(any("server.properties" in " ".join(call) for call in self.calls))

    def test_saved_capture_checks_export_and_server_inputs(self):
        manifest = self.invoke()
        capture.verify_capture(self.destination, manifest)
        for name in ("recipes/minecraft/test.json", "server-inputs/config/ae2-common.toml"):
            path = self.destination / name
            original = path.read_bytes()
            path.write_text("changed")
            with self.assertRaisesRegex(capture.CaptureFailure, "payload drift"):
                capture.verify_capture(self.destination, manifest)
            path.write_bytes(original)
        (self.destination / "server-inputs/extra.toml").touch()
        with self.assertRaisesRegex(capture.CaptureFailure, "server input payload drift"):
            capture.verify_capture(self.destination, manifest)

    def test_saved_capture_rejects_symlinks_and_incomplete_index(self):
        manifest = self.invoke()
        alias = self.root / "alias"
        alias.symlink_to(self.destination, target_is_directory=True)
        with self.assertRaisesRegex(capture.CaptureFailure, "symlink"):
            capture.verify_capture(alias, manifest)
        index = self.destination / "index.json"
        index.write_text('["mods.json"]')
        manifest["exportFiles"]["index.json"] = hashlib.sha256(index.read_bytes()).hexdigest()
        with self.assertRaisesRegex(capture.CaptureFailure, "index does not cover"):
            capture.verify_capture(self.destination, manifest)

    def test_eagerly_created_empty_export_directory_is_fresh(self):
        self.assertTrue(self.export.is_dir())
        self.assertEqual(list(self.export.iterdir()), [])
        self.invoke()

    def test_stale_export_rejected_without_deletion(self):
        (self.export / "old.json").write_text("{}")
        with self.assertRaisesRegex(capture.CaptureFailure, "stale"):
            self.invoke()
        self.assertTrue((self.export / "old.json").exists())
        self.incomplete()

    def test_partial_export_never_publishes_manifest(self):
        self.export_mutation = lambda: (self.export / "recipes/minecraft/test.json").unlink()
        with self.assertRaisesRegex(capture.CaptureFailure, "did not complete"):
            self.invoke()
        self.assertTrue((self.destination / ".export-reading/index.json").exists())
        self.incomplete()

    def test_unindexed_export_payload_rejected(self):
        self.export_mutation = lambda: (self.export / "unexpected.json").write_text("{}")
        with self.assertRaisesRegex(capture.CaptureFailure, "unexpected"):
            self.invoke()
        self.incomplete()

    def test_asynchronous_index_before_remaining_file_is_polled(self):
        self.export_mutation = lambda: (self.export / "recipes/minecraft/test.json").unlink()
        self.copy_mutation = lambda: (self.export / "recipes/minecraft/test.json").write_text('{"type":"test"}')
        self.assertEqual(self.invoke()["recipeFiles"], 1)

    def test_required_completion_marker_can_arrive_in_fresh_logs(self):
        self.rcon_marker = False
        self.log_marker = True
        self.assertFalse(self.invoke()["completion"]["rconCompletionMarker"])

    def test_post_join_reload_log_is_sufficient_with_complete_payload(self):
        self.rcon_marker = False
        self.log_marker = True
        self.log_message = capture.RELOAD_COMPLETION_MARKER
        self.assertEqual(self.invoke()["recipeFiles"], 1)

    def test_complete_files_without_completion_marker_fail_closed(self):
        self.rcon_marker = False
        with self.assertRaisesRegex(capture.CaptureFailure, "completion marker absent"):
            self.invoke()
        self.incomplete()

    def test_wrong_artifact_bytes_rejected(self):
        (self.data / "mods/test.jar").write_bytes(b"wrong")
        with self.assertRaisesRegex(capture.CaptureFailure, "artifact hash mismatch"):
            self.invoke()
        self.incomplete()

    def test_unexpected_installed_jar_including_client_only_is_rejected(self):
        (self.data / "mods/client.jar").write_bytes(b"client")
        with self.assertRaisesRegex(capture.CaptureFailure, "unexpected=.*client.jar"):
            self.invoke()
        self.incomplete()

    def test_indexed_pack_file_mutation_is_rejected(self):
        (self.pack / "kubejs/server_scripts/recipes.js").write_text("changed")
        with self.assertRaisesRegex(capture.CaptureFailure, "indexed pack input changed"):
            self.invoke()
        self.assertFalse(self.destination.exists())

    def test_pack_changes_during_capture_are_rejected(self):
        self.copy_mutation = lambda: (self.pack / "pack.toml").write_text("changed=true")
        with self.assertRaisesRegex(capture.CaptureFailure, "pack changed"):
            self.invoke()
        self.incomplete()

    def test_runtime_script_mismatch_is_rejected(self):
        (self.data / "kubejs/server_scripts/recipes.js").write_text("different")
        with self.assertRaisesRegex(capture.CaptureFailure, "managed runtime input mismatch"):
            self.invoke()
        self.incomplete()

    def test_runtime_loader_version_must_match_pack(self):
        self.export_mutation = lambda: (self.export / "mods.json").write_text('[{"id":"minecraft","version":"1.21.1"},{"id":"neoforge","version":"WRONG"}]')
        with self.assertRaisesRegex(capture.CaptureFailure, "neoforge version mismatch"):
            self.invoke()
        self.incomplete()

    def test_abort_during_copy_preserves_partial_evidence(self):
        def abort():
            raise RuntimeError("resource guard stopped capture")
        self.copy_mutation = abort
        with self.assertRaisesRegex(RuntimeError, "resource guard"):
            self.invoke()
        self.incomplete()

    def test_existing_snapshot_is_never_overwritten(self):
        self.destination.mkdir()
        with self.assertRaisesRegex(capture.CaptureFailure, "already exists"):
            self.invoke()
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
