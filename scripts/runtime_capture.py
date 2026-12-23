"""Capture recipe evidence through the smoke test's guarded command runner.

KubeJS 2101.7.2-build.368 DataExport (inspected from the installed JAR) writes
index.json concurrently with its payload, replacing ':' with '/' in names.
Only after joining all writer futures does it emit ``Done! Export in
local/kubejs/export``. Its KubeJSPaths initializer eagerly creates the export
folder, so a fresh server has an empty folder, not necessarily an absent one.
MinecraftServerKJS.kjs$afterResourcesLoaded calls DataExport.exportData before
logging "Server resource reload complete!", giving an observable post-join
completion marker even when the asynchronous RCON response is already closed.
We require an empty source, that completion signal, and the entire indexed
payload; mere index existence or an RCON acknowledgement is insufficient.
"""
from __future__ import annotations

import hashlib
import json
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


EXPORT = "/data/local/kubejs/export"
EXPORT_TIMEOUT = 180.0
POLL_INTERVAL = 0.5
COMPLETION_MARKER = "Done! Export in local/kubejs/export"
RELOAD_COMPLETION_MARKER = "Server resource reload complete!"
SEMANTIC_CONFIGS = (
    "config/Mekanism/general.toml", "config/Mekanism/generators.toml",
    "config/ae2-common.toml", "config/create-server.toml",
    "config/twilightforest-common.toml",
)


class CaptureFailure(ValueError):
    """A snapshot cannot establish complete, matching runtime evidence."""


def digest(path: Path, algorithm: str, check_abort) -> str:
    check_abort()
    if path.is_symlink() or not path.is_file():
        raise CaptureFailure(f"not a regular evidence file: {path}")
    try:
        result = hashlib.new(algorithm)
    except ValueError as error:
        raise CaptureFailure(f"unsupported artifact hash: {algorithm}") from error
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            check_abort()
            result.update(chunk)
    return result.hexdigest()


def relative_name(value: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise CaptureFailure(f"unsafe evidence path: {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or str(path) != value:
        raise CaptureFailure(f"unsafe evidence path: {value!r}")
    return value


def inventory(root: Path, check_abort) -> dict[str, str]:
    result = {}
    for path in sorted(root.rglob("*")):
        check_abort()
        if path.is_symlink():
            raise CaptureFailure(f"symlink in evidence: {path}")
        if path.is_file():
            result[path.relative_to(root).as_posix()] = digest(path, "sha256", check_abort)
        elif not path.is_dir():
            raise CaptureFailure(f"special file in evidence: {path}")
    return result


def validate_export(root: Path, check_abort) -> dict[str, str]:
    files = inventory(root, check_abort)
    try:
        index = json.loads((root / "index.json").read_text())
        mods = json.loads((root / "mods.json").read_text())
        if not isinstance(index, list) or not index or not isinstance(mods, list) or not mods:
            raise CaptureFailure("empty or malformed export index/mods")
        names = [relative_name(name.replace(":", "/")) for name in index if isinstance(name, str)]
        if len(names) != len(index) or len(names) != len(set(names)):
            raise CaptureFailure("invalid or duplicate export index entries")
        if set(files) != set(names) | {"index.json"}:
            raise CaptureFailure("export inventory differs from index (partial or unexpected files)")
        if not any(name.startswith("recipes/") and name.endswith(".json") for name in names):
            raise CaptureFailure("export contains no recipes")
        if "errors.log" in files and (root / "errors.log").stat().st_size:
            raise CaptureFailure("KubeJS export contains script errors")
        for name in files:
            check_abort()
            if name.endswith(".json"):
                json.loads((root / name).read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise CaptureFailure(f"incomplete export: {error}") from error
    return files


def verify_capture(root: Path, manifest: dict) -> None:
    """Recheck a saved KubeJS export and its server inputs against a pinned manifest."""
    if any(path.is_symlink() for path in (root, *root.parents)):
        raise CaptureFailure("symlink in capture path")
    expected = manifest["exportFiles"]
    # The capture adds server inputs and provenance alongside the raw export.
    sidecars = {"server-inputs", "workbench-manifest.json", "runtime-semantics.json"}
    files = inventory(root, lambda: None)
    actual = {name: sha for name, sha in files.items() if name.split("/")[0] not in sidecars}
    if actual != expected:
        raise CaptureFailure("export payload drift or unexpected file")
    tops = {name.split("/")[0] for name in expected}
    if {p.name for p in root.iterdir()} - tops - sidecars:
        raise CaptureFailure("unexpected capture root entry")
    inputs = {name.removeprefix("server-inputs/"): sha for name, sha in files.items()
              if name.startswith("server-inputs/")}
    if inputs != manifest["serverInputFiles"]:
        raise CaptureFailure("server input payload drift")
    names = json.loads((root / "index.json").read_text())
    indexed = [relative_name(name.replace(":", "/")) for name in names]
    if len(indexed) != len(set(indexed)) or set(indexed) | {"index.json"} != set(expected):
        raise CaptureFailure("export index does not cover payload")


def verify_pack(pack: Path, expected: dict[str, str], check_abort) -> list[dict]:
    if set(expected) != {"pack.toml", "index.toml"}:
        raise CaptureFailure("capture requires starting pack.toml and index.toml SHA256 hashes")
    for name, fingerprint in expected.items():
        if digest(pack / name, "sha256", check_abort) != fingerprint:
            raise CaptureFailure(f"pack changed during validation: {name}")
    index = tomllib.loads((pack / "index.toml").read_text())
    entries = index.get("files", [])
    for entry in entries:
        name = relative_name(entry["file"])
        if digest(pack / name, entry.get("hash-format", index["hash-format"]), check_abort) != entry["hash"]:
            raise CaptureFailure(f"indexed pack input changed: {name}")
    return entries


def verify_artifacts(pack: Path, installed: Path, entries: list[dict], check_abort) -> dict:
    expected = {}
    for entry in entries:
        name = entry["file"]
        if not name.startswith("mods/") or not name.endswith(".pw.toml"):
            continue
        record = tomllib.loads((pack / name).read_text())
        if record.get("side", "both") == "client":
            continue
        if record.get("side", "both") not in {"both", "server"}:
            raise CaptureFailure(f"unknown artifact side: {name}")
        filename = relative_name(record["filename"])
        if "/" in filename or not filename.endswith(".jar") or filename in expected:
            raise CaptureFailure(f"invalid or duplicate mod filename: {filename}")
        download = record["download"]
        expected[filename] = {"metadata": name, "hashFormat": download["hash-format"], "hash": download["hash"]}
    actual = inventory(installed, check_abort)
    if not expected or set(actual) != set(expected):
        raise CaptureFailure(f"installed artifacts differ from server pack: missing={sorted(set(expected)-set(actual))}, unexpected={sorted(set(actual)-set(expected))}")
    for filename, record in expected.items():
        if digest(installed / filename, record["hashFormat"], check_abort) != record["hash"]:
            raise CaptureFailure(f"installed artifact hash mismatch: {filename}")
        record["sha256"] = actual[filename]
    return expected


def capture_runtime(compose: list[str], pack: Path, destination: Path,
                    expected_pack_hashes: dict[str, str], *, run, rcon, check_abort) -> dict:
    """Capture on a guarded fresh server; retain failures without a valid manifest."""
    check_abort()
    if destination.exists():
        raise CaptureFailure(f"capture destination already exists: {destination}")
    entries = verify_pack(pack, expected_pack_hashes, check_abort)
    destination.mkdir(parents=True)
    marker = destination / "CAPTURE-INCOMPLETE"
    marker.write_text("Capture is incomplete; do not use as runtime evidence.\n")
    exec_args = [*compose, "exec", "-T", "minecraft-server"]
    container = run([*compose, "ps", "-q", "minecraft-server"]).stdout.strip()
    if not container or len(container.splitlines()) != 1:
        raise CaptureFailure("capture requires exactly one running server container")
    # Refuse all old payloads, including partial exports and symlinks. Do not
    # delete old evidence. An eagerly-created empty directory is acceptable.
    fresh = run([*exec_args, "sh", "-c",
                 'test ! -L "$1" && { test ! -e "$1" || { test -d "$1" && test -z "$(find "$1" -mindepth 1 -print -quit)"; }; }',
                 "capture", EXPORT], check=False)
    if fresh.returncode:
        raise CaptureFailure("KubeJS export source is not empty; refusing stale evidence")
    run([*exec_args, "mkdir", "-p", EXPORT])
    started = datetime.now(timezone.utc).isoformat()
    response = rcon(compose, "kubejs export debug")
    completed = COMPLETION_MARKER in response
    reading = destination / ".export-reading"
    reading.mkdir()
    deadline = time.monotonic() + EXPORT_TIMEOUT
    previous = None
    last_problem = "export index has not appeared"
    while time.monotonic() < deadline:
        check_abort()
        if not completed:
            logs = run(["docker", "logs", "--since", started, container],
                       timeout=max(0.1, min(30, deadline - time.monotonic())))
            completed = any(marker in logs.stdout + logs.stderr
                            for marker in (COMPLETION_MARKER, RELOAD_COMPLETION_MARKER))
        exists = run([*exec_args, "test", "-s", f"{EXPORT}/index.json"], check=False,
                     timeout=max(0.1, min(30, deadline - time.monotonic())))
        if exists.returncode == 0 and not completed:
            last_problem = "export completion marker absent"
        if exists.returncode == 0 and completed:
            run(["docker", "cp", f"{container}:{EXPORT}/.", str(reading)],
                timeout=max(0.1, deadline - time.monotonic()))
            try:
                current = validate_export(reading, check_abort)
            except CaptureFailure as error:
                last_problem = str(error)
                previous = None
            else:
                if current == previous and completed:
                    export_files = current
                    break
                previous = current
                if not completed:
                    last_problem = "complete indexed payload found, but export completion marker absent"
        time.sleep(POLL_INTERVAL)
    else:
        raise CaptureFailure(f"KubeJS export did not complete within {EXPORT_TIMEOUT}s: {last_problem}")
    inputs = destination / "server-inputs"
    inputs.mkdir()
    run(["docker", "cp", f"{container}:/data/mods", str(inputs / "mods")])
    artifacts = verify_artifacts(pack, inputs / "mods", entries, check_abort)
    # Copy only managed gameplay inputs and explicit semantic adapter configs.
    # Never copy /data wholesale: server.properties and RCON credentials live there.
    managed = [entry["file"] for entry in entries
               if entry["file"].startswith(("config/", "defaultconfigs/", "kubejs/server_scripts/", "kubejs/startup_scripts/", "kubejs/data/"))
               and not entry.get("metafile", False)]
    requested = set(managed) | set(SEMANTIC_CONFIGS)
    # NeoForge per-world configs are the active values for server config specs.
    world_list = run([*exec_args, "sh", "-c",
                      'if test -d /data/world/serverconfig; then find /data/world/serverconfig -type f -name "*.toml"; fi'])
    requested.update(path.removeprefix("/data/") for path in world_list.stdout.splitlines())
    for name in sorted(requested):
        check_abort()
        relative_name(name)
        if any(word in name.lower() for word in ("rcon", "credential", "secret", "password", "token", "server.properties")):
            raise CaptureFailure(f"refusing potentially sensitive config: {name}")
        exists = run([*exec_args, "test", "-f", f"/data/{name}"], check=False)
        if exists.returncode:
            if name in managed:
                raise CaptureFailure(f"managed runtime input missing: {name}")
            continue
        output = inputs / name
        output.parent.mkdir(parents=True, exist_ok=True)
        run(["docker", "cp", f"{container}:/data/{name}", str(output)])
        if name.startswith(("kubejs/", "defaultconfigs/")) and digest(output, "sha256", check_abort) != digest(pack / name, "sha256", check_abort):
            raise CaptureFailure(f"managed runtime input mismatch: {name}")
    server_files = inventory(inputs, check_abort)
    verify_pack(pack, expected_pack_hashes, check_abort)
    mods = json.loads((reading / "mods.json").read_text())
    identities = {record["id"]: record.get("version", "unknown") for record in mods
                  if isinstance(record, dict) and isinstance(record.get("id"), str)}
    versions = tomllib.loads((pack / "pack.toml").read_text()).get("versions", {})
    for identity in ("minecraft", "neoforge", "forge"):
        if identity in versions and identities.get(identity) != versions[identity]:
            raise CaptureFailure(f"runtime {identity} version mismatch: expected {versions[identity]}, got {identities.get(identity)}")
    manifest = {
        "schema": 1, "capturedAt": datetime.now(timezone.utc).isoformat(),
        "producer": "kubejs export debug", "captureStartedAt": started,
        "source": {"container": container, "service": "minecraft-server", "path": EXPORT},
        "recipeFiles": sum(name.startswith("recipes/") and name.endswith(".json") for name in export_files),
        "addedRecipeFiles": sum(name.startswith("added_recipes/") and name.endswith(".json") for name in export_files),
        "removedRecipeFiles": sum(name.startswith("removed_recipes/") and name.endswith(".json") for name in export_files),
        "exportFiles": export_files, "pack": {"path": str(pack.resolve()), "files": expected_pack_hashes},
        "installedArtifacts": artifacts, "serverInputFiles": server_files,
        "runtimeMods": identities,
        "completion": {"emptySource": True, "indexedPayloadComplete": True, "identicalCopies": 2,
                       "completionMarkers": [COMPLETION_MARKER, RELOAD_COMPLETION_MARKER],
                       "rconCompletionMarker": COMPLETION_MARKER in response},
    }
    for path in reading.iterdir():
        check_abort()
        if (destination / path.name).exists():
            raise CaptureFailure(f"export collides with capture metadata: {path.name}")
        path.rename(destination / path.name)
    reading.rmdir()
    check_abort()
    pending = destination / ".workbench-manifest.json.pending"
    pending.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    check_abort()
    marker.unlink()
    pending.rename(destination / "workbench-manifest.json")
    return manifest
