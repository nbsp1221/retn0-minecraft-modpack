"""Export identity checks must reject correct filenames with different bytes."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
spec = importlib.util.spec_from_file_location('validate_export', ROOT / 'scripts/validate-export.py')
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


class ArtifactIdentityTest(unittest.TestCase):
    def test_download_in_config_matches_only_its_declared_path(self):
        path = "config/vehicles/cars.zip"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pack.toml").write_text("")
            record = (root / path).with_suffix(".pw.toml")
            record.parent.mkdir(parents=True)
            digest = hashlib.sha512(b"cars").hexdigest()
            record.write_text(
                'filename = "cars.zip"\nside = "both"\n[download]\n'
                f'hash-format = "sha512"\nhash = "{digest}"\n')
            expected = export.expected_artifacts(root)
            self.assertEqual(expected, {path: "both"})
            entry = {"path": path, "env": {"client": "required", "server": "required"},
                     "hashes": {"sha512": digest}}
            with zipfile.ZipFile(io.BytesIO(), "w") as archive:
                files = [entry, dict(entry, path="config/cars.zip")]
                archive.writestr("modrinth.index.json", json.dumps({"files": files}))
                errors = []
                self.assertEqual(export.exported_artifacts(root, archive, errors, expected), expected)
                export.validate_artifact_hashes(root, archive, errors)
                self.assertEqual(errors, ["unexpected manifest artifact path: 'config/cars.zip'"])

    def test_unlisted_local_files_are_not_installable_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.toml").write_text('files = [{file = "options.txt"}]')
            (root / "options.txt").write_bytes(b"ko")
            with zipfile.ZipFile(io.BytesIO(), "w") as archive:
                archive.writestr("modrinth.index.json", "{}")
                archive.writestr("overrides/options.txt", b"ko")
                archive.writestr("overrides/.env", b"example")
                errors = []
                self.assertEqual(export.validate_overrides(root, archive, errors, {}), 1)
                self.assertEqual(errors, ["unexpected or duplicate export file: overrides/.env"])

    def test_unpacked_font_keeps_its_relative_path_side_and_hash(self):
        font = 'resourcepacks/ui/assets/example/font/hangul.ttf'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'pack.toml').write_text('')
            record = (root / font).with_suffix('.pw.toml')
            record.parent.mkdir(parents=True)
            digest = 'a' * 128
            record.write_text(
                'filename = "hangul.ttf"\nside = "client"\n[download]\n'
                f'hash-format = "sha512"\nhash = "{digest}"\n')
            expected = export.expected_artifacts(root)
            self.assertEqual(expected, {font: 'client'})
            entry = {'path': font, 'env': {'client': 'required', 'server': 'unsupported'},
                     'hashes': {'sha512': 'b' * 128}}
            with zipfile.ZipFile(io.BytesIO(), 'w') as archive:
                archive.writestr('modrinth.index.json', json.dumps({'files': [entry]}))
                archive.writestr('overrides/resourcepacks/ui/pack.mcmeta', '{}')
                errors = []
                self.assertEqual(export.exported_artifacts(root, archive, errors, expected), expected)
                self.assertEqual(errors, [])
                export.validate_artifact_hashes(root, archive, errors)
                self.assertEqual(errors, [f'manifest artifact hash differs from pack: {font} (sha512)'])
                archive.writestr('client-overrides/' + font, b'duplicate')
                export.exported_artifacts(root, archive, errors, expected)
                self.assertIn('artifact exported more than once', errors[-1])

    def check_archive(self, *, embedded=None, hashes=None, side='both', algorithm='sha1', expected=None):
        if expected is None:
            expected = hashlib.sha1(b'approved release bytes').hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'mods').mkdir()
            (root / 'mods/example.pw.toml').write_text(
                f'filename = "example.jar"\nside = "{side}"\n'
                f'[download]\nhash-format = "{algorithm}"\nhash = "{expected}"\n')
            data = io.BytesIO()
            with zipfile.ZipFile(data, 'w') as archive:
                files = [] if embedded is not None else [{'path': 'mods/example.jar', 'hashes': hashes or {}}]
                archive.writestr('modrinth.index.json', json.dumps({'files': files}))
                if embedded is not None:
                    prefix = {'both': 'overrides', 'client': 'client-overrides', 'server': 'server-overrides'}[side]
                    archive.writestr(prefix + '/mods/example.jar', embedded)
            data.seek(0)
            errors = []
            with zipfile.ZipFile(data) as archive:
                export.validate_artifact_hashes(root, archive, errors)
            return errors

    def test_embedded_release_bytes_match_on_each_side(self):
        for side in ('both', 'client', 'server'):
            with self.subTest(side=side):
                self.assertEqual(self.check_archive(embedded=b'approved release bytes', side=side), [])

    def test_same_name_wrong_embedded_release_fails(self):
        self.assertIn('embedded artifact hash differs', self.check_archive(embedded=b'wrong release')[0])

    def test_remote_hash_must_match_pack(self):
        digest = hashlib.sha1(b'approved release bytes').hexdigest()
        self.assertEqual(self.check_archive(hashes={'sha1': digest}), [])
        self.assertIn('manifest artifact hash differs', self.check_archive(hashes={'sha1': '0' * 40})[0])

    def test_missing_remote_algorithm_cannot_pass(self):
        self.assertIn('manifest artifact hash differs', self.check_archive(hashes={'sha512': '0' * 128})[0])

    def test_unknown_algorithm_is_not_silently_skipped(self):
        self.assertIn('cannot verify artifact hash', self.check_archive(embedded=b'approved release bytes', algorithm='unknown')[0])

    def test_empty_expected_hash_cannot_match_empty_manifest_hash(self):
        self.assertIn('invalid expected artifact hash', self.check_archive(expected='', hashes={'sha1': ''})[0])

    def test_missing_manifest_reports_validation_error(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w'):
            pass
        data.seek(0)
        errors = []
        with zipfile.ZipFile(data) as archive:
            export.validate_artifact_hashes(Path('/unused'), archive, errors)
        self.assertIn('invalid manifest', errors[0])


if __name__ == '__main__':
    unittest.main()
