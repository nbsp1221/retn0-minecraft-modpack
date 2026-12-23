"""Client exports must preserve exact file references and exclude server mods."""

import hashlib
import json
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from nbt import nbt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from export_client import local_server_list, verify_client


class LocalServerTest(unittest.TestCase):
    def test_unconfigured_export(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            self.assertIsNone(local_server_list(path))
            path.write_text("MINECRAFT_SERVER_ADDRESS=\n")
            self.assertIsNone(local_server_list(path))

    def test_one_visible_server_and_no_other_settings(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text("OTHER=private\nMINECRAFT_SERVER_ADDRESS=mc.example.org:25570\n")
            data = local_server_list(path)
            self.assertNotIn(b"private", data)
            servers = nbt.NBTFile(buffer=BytesIO(data))["servers"]
            self.assertEqual(len(servers), 1)
            self.assertEqual(servers[0]["ip"].value, "mc.example.org:25570")
            self.assertEqual(servers[0]["hidden"].value, 0)

    def test_invalid_address_is_not_echoed(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            for value in ("https://mc.example.org", "mc.example.org:65536", "${OTHER}"):
                with self.subTest(value=value), self.assertRaises(ValueError) as error:
                    path.write_text(f"OTHER=mc.example.org\nMINECRAFT_SERVER_ADDRESS={value}\n")
                    local_server_list(path)
                self.assertNotIn(value, str(error.exception))


class ClientExportTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pack = Path(tmp.name)
        (self.pack / "pack.toml").write_text(
            'name="Example"\nversion="1"\n[versions]\nminecraft="1.21.1"\nneoforge="21.1.268"'
        )
        (self.pack / "mods").mkdir()
        (self.pack / "index.toml").write_text(
            'hash-format="sha256"\n'
            '[[files]]\nfile="options.txt"\nhash="' + hashlib.sha256(b"ko").hexdigest() + '"\n'
            + "".join(f'[[files]]\nfile="mods/{side}.pw.toml"\nmetafile=true\nhash=""\n'
                      for side in ("server", "client", "both"))
        )
        for side in ("server", "client"):
            (self.pack / f"mods/{side}.pw.toml").write_text(
                f'side="{side}"\n[update.curseforge]\nproject-id={9 if side == "server" else 1}\nfile-id=2'
            )
        (self.pack / "mods/both.pw.toml").write_text(
            'side="both"\nfilename="local.jar"\n[download]\nhash-format="sha512"\nhash="'
            + hashlib.sha512(b"original").hexdigest() + '"'
        )
        self.manifest = {
            "name": "Example", "version": "1",
            "minecraft": {"version": "1.21.1", "modLoaders": [{"id": "neoforge-21.1.268", "primary": True}]},
            "files": [{"projectID": 1, "fileID": 2, "required": True}],
        }
        self.files = {"modlist.html": b"", "overrides/options.txt": b"ko",
                      "overrides/mods/local.jar": b"original"}

    def check(self):
        with ZipFile(BytesIO(), "w") as archive:
            archive.writestr("manifest.json", json.dumps(self.manifest))
            for path, data in self.files.items():
                archive.writestr(path, data)
            verify_client(self.pack, archive)

    def test_client_and_shared_content(self):
        self.check()

    def test_wrong_file_id(self):
        self.manifest["files"][0]["fileID"] = 3
        with self.assertRaisesRegex(ValueError, "references"):
            self.check()

    def test_changed_jar(self):
        self.files["overrides/mods/local.jar"] = b"other"
        with self.assertRaisesRegex(ValueError, "local.jar"):
            self.check()

    def test_unexpected_file(self):
        self.files["overrides/mods/server.jar"] = b"server"
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            self.check()
