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
