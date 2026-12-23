"""Export the active stack as a local CurseForge client ZIP for Prism."""

import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZipFile

from dotenv import dotenv_values
from nbt import nbt

from pack_paths import REPO_ROOT
from quest_tool import validate_target


def local_server_list(path: Path) -> bytes | None:
    """Build a single uncompressed Java Edition servers.dat for this ZIP only."""
    address = dotenv_values(path, interpolate=False).get("MINECRAFT_SERVER_ADDRESS")
    if not address:
        return None
    match = re.fullmatch(r"([a-zA-Z0-9.-]+|\[[0-9a-fA-F:]+\])(?::([0-9]{1,5}))?", address)
    if not match or len(address) > 255 or not 1 <= int(match[2] or 25565) <= 65535:
        raise ValueError("Expected MINECRAFT_SERVER_ADDRESS=host or host:port in .env")

    server = nbt.TAG_Compound()
    server["hidden"] = nbt.TAG_Byte(value=0)
    server["ip"] = nbt.TAG_String(value=address)
    server["name"] = nbt.TAG_String(value="retn0 Minecraft Server")
    data = nbt.NBTFile()
    data["servers"] = nbt.TAG_List(type=nbt.TAG_Compound)
    data["servers"].append(server)
    buffer = BytesIO()
    data.write_file(buffer=buffer)
    return buffer.getvalue()


def verify_client(pack: Path, archive: ZipFile) -> None:
    """Check remote IDs and the actual bytes of every bundled file."""
    metadata = tomllib.loads((pack / "pack.toml").read_text())
    versions = metadata["versions"]
    manifest = json.loads(archive.read("manifest.json"))
    game = manifest["minecraft"]
    loader = {"id": "neoforge-" + versions["neoforge"], "primary": True}
    if (
        game["version"] != versions["minecraft"]
        or game["modLoaders"] != [loader]
        or manifest["version"] != metadata["version"]
        or manifest["name"] != metadata["name"]
    ):
        raise ValueError("Client game, loader or pack identity differs from pack.toml")

    index = tomllib.loads((pack / "index.toml").read_text())
    references = []
    members = ["manifest.json", "modlist.html"]
    for item in index["files"]:
        relative = Path(item["file"])
        algorithm, digest = index["hash-format"], item["hash"]
        if item.get("metafile"):
            mod = tomllib.loads((pack / relative).read_text())
            if mod["side"] == "server":
                continue
            cf = mod.get("update", {}).get("curseforge")
            if cf:
                references.append((cf["project-id"], cf["file-id"], True))
                continue
            relative = relative.with_name(mod["filename"])
            algorithm, digest = mod["download"]["hash-format"], mod["download"]["hash"]
        name = "overrides/" + relative.as_posix()
        members.append(name)
        with archive.open(name) as stream:
            if hashlib.file_digest(stream, algorithm).hexdigest() != digest:
                raise ValueError(f"Client file differs from index or download hash: {name}")

    actual = [(f["projectID"], f["fileID"], f["required"]) for f in manifest["files"]]
    if sorted(actual) != sorted(references):
        raise ValueError("CurseForge client references differ from pack metadata")
    if sorted(f.filename for f in archive.infolist() if not f.is_dir()) != sorted(members):
        raise ValueError("Unexpected or duplicate files in client export")


def main() -> None:
    pack = REPO_ROOT / "stacks/1.21.1/pack"
    servers = local_server_list(REPO_ROOT / ".env")
    subprocess.run([sys.executable, REPO_ROOT / "scripts/validate-pack.py", pack], check=True)
    dist = REPO_ROOT / "dist"
    dist.mkdir(exist_ok=True)
    # packwiz refreshes the index during export. Never change the source checkout.
    with TemporaryDirectory(dir=dist) as tmp:
        staging = Path(tmp) / "pack"
        staging.mkdir()
        index = tomllib.loads((pack / "index.toml").read_text())
        paths = ["pack.toml", "index.toml", ".packwizignore"]
        paths.extend(f["file"] for f in index["files"])
        for name in paths:
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError(f"Path outside the pack: {name}")
            target = staging / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pack / name, target)
        errors, _, _ = validate_target(
            staging / "config/ftbquests/quests", ["en_us", "ko_kr"], "flat"
        )
        if errors:
            raise SystemExit("FTB Quests validation failed:\n" + "\n".join(errors))
        output = Path(tmp) / "client.zip"
        subprocess.run(
            ["packwiz", "--cache", REPO_ROOT / ".cache/packwiz-export",
             "curseforge", "export", "--side", "client", "-o", output],
            cwd=staging, check=True,
        )
        for name in ("index.toml", "pack.toml"):
            if (staging / name).read_bytes() != (pack / name).read_bytes():
                raise ValueError(f"packwiz changed {name} during export. Check the pack index.")
        with ZipFile(output, "a") as archive:
            verify_client(pack, archive)
            archive.write(REPO_ROOT / "LICENSE", "overrides/LICENSE.txt")
            archive.write(pack.parent / "MOD_NOTICES.txt", "overrides/MOD_NOTICES.txt")
            if servers is not None:
                archive.writestr("overrides/servers.dat", servers)
        target = dist / "retn0-1.21.1-client.zip"
        output.replace(target)
        if servers is not None:
            print("Included one local server address in servers.dat")
        print(target)


if __name__ == "__main__":
    main()
