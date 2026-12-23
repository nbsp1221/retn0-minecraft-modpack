#!/usr/bin/env python3
"""Run safe Docker Compose server smoke tests for a selected stack.

The caller must explicitly select sibling ``pack/`` and ``server/`` roots.
The default mode inspects an already running deployment without starting,
stopping or restarting it. ``--fresh-volume`` starts a resource-limited Compose
project with a new named volume and without published ports. Only
``--destroy-fresh-volume`` removes that isolated project and volume afterward.

The script requires healthy pack and Minecraft services, audits the log from
the current container start, and checks RCON ``list`` plus diagnostics provided
by the selected pack. It does not generate chunks or alter server rules.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import math
import os
import re
import runpy
import shutil
import signal
import subprocess
import sys
import tomllib
import tempfile
import time
import uuid
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

from pack_paths import (  # noqa: E402
    pack_has_curseforge_project,
    pack_root,
    require_stack_pair,
    server_root,
)
from server_resources import ResourceFailure, ResourceGuard  # noqa: E402
from runtime_capture import capture_runtime  # noqa: E402
from server_soak import exercise as exercise_soak, partition_soak_log  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]
AUDIT_SCRIPT = ROOT / "scripts" / "audit-server-log.py"
DONE_MARKER = re.compile(
    r'\[minecraft/DedicatedServer\]: Done \([^)]*\)! For help, type "help"'
)
ANSI_ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")
GUARD: ResourceGuard | None = None
CLEANING_UP = False
ABORT_REQUESTED: str | None = None


class SmokeFailure(RuntimeError):
    pass


def check_abort() -> None:
    if CLEANING_UP:
        return
    if ABORT_REQUESTED:
        raise SmokeFailure(ABORT_REQUESTED)
    if GUARD:
        GUARD.check()


def request_abort(signum: int, _frame: object) -> None:
    global ABORT_REQUESTED
    ABORT_REQUESTED = f"interrupted by {signal.Signals(signum).name}"


def terminate_command(process: subprocess.Popen) -> None:
    """Stop only our CLI process group; container shutdown belongs to cleanup."""
    if process.poll() is not None:
        return
    os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=5)


def clean_output(value: str) -> str:
    return ANSI_ESCAPE.sub("", value).strip()


def run(
    command: list[str], *, check: bool = True, input_text: str | None = None,
    timeout: float = 180,
) -> subprocess.CompletedProcess[str]:
    check_abort()
    deadline = time.monotonic() + timeout
    # A communicate() timeout can leave bytes in a pipe that subsequent
    # polls with input=None never send. Keep the whole log available even
    # when the reader starts later than our first abort check.
    with (tempfile.TemporaryFile(mode="w+", encoding="utf-8")
          if input_text is not None else nullcontext()) as source:
        if input_text is not None:
            source.write(input_text)
            source.seek(0)
        process = subprocess.Popen(command, cwd=ROOT, stdin=source or subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, start_new_session=True)
    try:
        while True:
            check_abort()
            if time.monotonic() >= deadline:
                raise SmokeFailure(f"command timed out after {timeout}s: {command[0]}")
            try:
                stdout, stderr = process.communicate(timeout=0.25)
                break
            except subprocess.TimeoutExpired:
                continue
        result = subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
    finally:
        terminate_command(process)
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream:
                stream.close()
    check_abort()
    if check and result.returncode:
        detail = clean_output(result.stderr or result.stdout)
        raise SmokeFailure(
            f"command failed ({result.returncode}): {' '.join(command)}\n{detail}"
        )
    return result


def compose_args(
    selected_server_root: Path,
    project: str | None,
    override: Path | None = None,
) -> list[str]:
    compose_file = selected_server_root / "compose.yaml"
    args = [
        "docker",
        "compose",
        "--project-directory",
        str(selected_server_root),
        "-f",
        str(compose_file),
    ]
    if override is not None:
        args += ["-f", str(override)]
    if project is not None:
        args += ["-p", project]
    return args


def container_id(compose: list[str], service: str) -> str:
    result = run([*compose, "ps", "--all", "-q", service], check=False)
    identifier = result.stdout.strip().splitlines()
    if result.returncode or not identifier or not identifier[0]:
        raise SmokeFailure(f"Compose did not create service {service!r}")
    return identifier[0]


def inspect_value(identifier: str, template: str) -> str:
    result = run(["docker", "inspect", "--format", template, identifier])
    return result.stdout.strip()


def wait_for_health(
    compose: list[str], service: str, timeout: float, started: float
) -> str:
    last = "not-created"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        identifier = container_id(compose, service)
        state = inspect_value(identifier, "{{.State.Status}}")
        if state in {"dead", "exited"}:
            logs = run(
                [*compose, "logs", "--no-color", "--tail", "80", service],
                check=False,
            )
            raise SmokeFailure(
                f"{service} became {state}; recent logs:\n"
                f"{clean_output(logs.stdout)}"
            )
        health = inspect_value(
            identifier,
            "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}",
        )
        last = health or "unknown"
        if health == "healthy":
            return identifier
        if (
            time.monotonic() - started >= 10
            and int(time.monotonic() - started) % 10 < 1
        ):
            print(f"waiting for {service}: {last}", file=sys.stderr, flush=True)
        time.sleep(1)
    raise SmokeFailure(f"timed out waiting for {service} health (last={last})")


def started_at(identifier: str) -> str:
    value = inspect_value(identifier, "{{.State.StartedAt}}")
    if not value or value.startswith("0001-"):
        raise SmokeFailure(f"could not determine container start time for {identifier}")
    return value


def current_log(compose: list[str], service: str, since: str) -> str:
    result = run([*compose, "logs", "--no-color", "--since", since, service])
    return result.stdout


def rcon(compose: list[str], command: str) -> str:
    result = run(
        [*compose, "exec", "-T", "minecraft-server", "rcon-cli", "--", *command.split()],
        check=False,
    )
    output = clean_output(f"{result.stdout}\n{result.stderr}")
    if result.returncode:
        raise SmokeFailure(f"RCON command failed: {command}\n{output}")
    return output


def verify_quest_serialization(compose: list[str], pack: Path, destination: Path) -> None:
    """Ask the installed FTB runtime to save, then use the project semantic diff.

    Only called in a fresh volume. The temporary KubeJS reload hook bridges the
    runtime API; no test script is shipped in the pack or left on the server.
    """
    if destination.exists():
        raise SmokeFailure(f"quest runtime output already exists: {destination}")
    hook = "/data/kubejs/server_scripts/quest_runtime_serialization_check.js"
    marker = "QUEST_RUNTIME_SERIALIZATION_SAVED"
    source = """ServerEvents.recipes(event => {
  const file = Java.loadClass('dev.ftb.mods.ftbquests.quest.ServerQuestFile').INSTANCE;
  if (!file) throw new Error('FTB Quests server file is not loaded');
  file.markDirty();
  file.saveNow();
  console.info('QUEST_RUNTIME_SERIALIZATION_SAVED');
});
"""
    identifier = run([*compose, "ps", "-q", "minecraft-server"]).stdout.strip()
    since = started_at(identifier)
    run([*compose, "exec", "-T", "minecraft-server", "sh", "-c",
         'test ! -e "$1" && cat > "$1"', "quest-runtime", hook], input_text=source)
    try:
        rcon(compose, "reload")
        deadline = time.monotonic() + 180
        while marker not in current_log(compose, "minecraft-server", since):
            if time.monotonic() >= deadline:
                raise SmokeFailure("FTB runtime serialization marker was not observed")
            time.sleep(1)
        destination.parent.mkdir(parents=True, exist_ok=True)
        run(["docker", "cp", f"{identifier}:/data/config/ftbquests/quests", str(destination)])
        tool = ROOT / "scripts/quest_tool.py"
        result = run(["uv", "run", "python", str(tool), "runtime-diff",
                      str(pack / "config/ftbquests/quests"), str(destination)])
        print(clean_output(result.stdout))
        print("quest_runtime_serialization=equivalent")
    finally:
        run([*compose, "exec", "-T", "minecraft-server", "rm", "-f", hook])


def rcon_smoke(compose: list[str], pack: Path) -> None:
    checks = {
        "status": (
            "list",
            re.compile(r"There are \d+ of a max of \d+ players online:"),
        ),
    }
    if pack_has_curseforge_project(pack, 485681):
        checks["Chunky availability"] = ("help chunky", re.compile(r"/chunky\b"))
    if pack_has_curseforge_project(pack, 361579):
        checks["spark availability"] = ("help spark", re.compile(r"/spark\b"))
    # A damaged rule registry can still reach Done. Query live values on both
    # starts without writing defaults into the world.
    versions = tomllib.loads((pack / "pack.toml").read_text())["versions"]
    if versions["minecraft"] == "1.21.1" and (pack / "mods/the-twilight-forest.pw.toml").is_file():
        for rule, value in (
            ("playersSleepingPercentage", r"-?\d+"),
            ("randomTickSpeed", r"\d+"),
            ("tfEnforcedProgression", "true|false"),
            ("playersTfPortalDefaultDelay", r"\d+"),
            ("playersTfPortalCreativeDelay", r"\d+"),
        ):
            checks[rule] = (
                f"gamerule {rule}",
                re.compile(rf"Gamerule {rule} is currently set to: (?:{value})\b"),
            )
    for label, (command, expected) in checks.items():
        output = rcon(compose, command)
        if not expected.search(output):
            raise SmokeFailure(
                f"RCON {label} check did not match expected output: {output!r}"
            )
        print(f"rcon[{label}]=ok")


def require_done_marker(log: str) -> None:
    if not DONE_MARKER.search(log):
        raise SmokeFailure("server log is missing the DedicatedServer Done marker")
    print("done_marker=present")


def require_clean_shutdown(log: str, exit_code: str, oom_killed: str) -> None:
    if exit_code != "0" or oom_killed != "false":
        raise SmokeFailure(f"unclean shutdown: exit={exit_code}, oom={oom_killed}")
    # Use the audit's classification policy without its startup-only Done gate.
    # Earlier workload records may have their own scoped performance audit.
    log_audit = runpy.run_path(str(AUDIT_SCRIPT))
    lines = log.splitlines(keepends=True)
    record = r"\[\d{2}:\d{2}:\d{2}(?:\.\d+)?\] \[Server thread/INFO\] \[minecraft/MinecraftServer\]: "
    normalised = []
    for raw in lines:
        text = ANSI_ESCAPE.sub("", raw).strip()
        # Only a transport prefix, never arbitrary quoted text in a log message.
        text = re.sub(r"^[A-Za-z0-9][A-Za-z0-9_.-]*\s+\|\s?", "", text)
        normalised.append(text)
    markers = [i for i, text in enumerate(normalised)
               if re.fullmatch(record + r"Stopping server.*", text)]
    if len(markers) != 1:
        raise SmokeFailure("shutdown log requires exactly one MinecraftServer Stopping server record")
    start = markers[0]
    if (not re.fullmatch(record + "Stopping server", normalised[start])
            or not lines[start].endswith("\n")):
        raise SmokeFailure("shutdown log has a malformed Stopping server record")
    if not any(re.fullmatch(record + "ThreadedAnvilChunkStorage: All dimensions are saved", text)
               and lines[i].endswith("\n")
               for i, text in enumerate(normalised) if i > start):
        raise SmokeFailure("shutdown log is missing the all-dimensions-saved marker")
    findings, warnings, _ = log_audit["classify"](lines[start:])
    log_audit["print_findings"](warnings, 5, 50)
    if findings:
        log_audit["print_findings"](findings, 5, 50)
        raise SmokeFailure("server shutdown log audit failed")
    print("shutdown=normal; all dimensions saved")


def fresh_backup_log(log: str, compose: list[str]) -> str:
    """FTB Backups 3 21.1.5 also reports a parse failure for an absent first index."""
    lines = log.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if "can't parse backups index" in line]
    if len(matches) != 1 or not re.fullmatch(
        r"(?:minecraft-server-1\s+\|\s*)?\[\d\d:\d\d:\d\d\] \[Server thread/WARN\] "
        r"\[de\.ft\.mo\.ft\.Backups/\]: can't parse backups index /data/ftbbackups3/backups\.json",
        clean_output(lines[matches[0]]),
    ):
        return log
    listing = run([*compose, "exec", "-T", "minecraft-server", "ls", "-A", "/data/ftbbackups3"])
    if listing.stdout:
        return log
    print("ftbbackups3=verified empty directory before first backup")
    lines[matches[0]] = "\n"
    return "".join(lines)


def audit(log: str) -> None:
    result = run([sys.executable, str(AUDIT_SCRIPT), "-"],
                 input_text=log, check=False, timeout=30)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode:
        raise SmokeFailure("server log audit failed")


def fresh_override(memory_gib: int = 18, directory: Path | None = None) -> Path:
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        prefix="minecraft-server-check-",
        suffix=".compose.yaml",
        dir=directory,
        delete=False,
    )
    handle.write(
        "services:\n"
        "  packwiz-server:\n"
        "    mem_limit: 512m\n"
        "    memswap_limit: 512m\n"
        "  minecraft-server:\n"
        f"    mem_limit: {memory_gib}g\n"
        f"    memswap_limit: {memory_gib}g\n"
        "    stop_grace_period: 120s\n"
        "    ports: !reset []\n"
        "    volumes: !override\n"
        "      - qa-server-data:/data\n"
        "volumes:\n"
        "  qa-server-data:\n"
    )
    handle.close()
    return Path(handle.name)


def inspect_container(identifier: str) -> dict:
    return json.loads(run(["docker", "inspect", identifier], timeout=15).stdout)[0]


def require_owned(container: dict, project: str, service: str) -> None:
    labels = container["Config"].get("Labels", {})
    if (labels.get("com.docker.compose.project") != project
            or labels.get("com.docker.compose.service") != service):
        raise SmokeFailure("refusing to mutate a container outside this test project")


def verify_isolation(container: dict, project: str, service: str, limit: int) -> None:
    require_owned(container, project, service)
    host = container["HostConfig"]
    if host.get("Memory") != limit or host.get("MemorySwap") != limit:
        raise SmokeFailure(f"{service}: effective memory/swap limits do not match test budget")
    if host.get("PortBindings"):
        raise SmokeFailure(f"{service}: test unexpectedly publishes host ports")
    if service == "minecraft-server":
        data = [m for m in container["Mounts"] if m["Destination"] == "/data"]
        if (len(data) != 1 or data[0]["Type"] != "volume"
                or data[0].get("Name") != f"{project}_qa-server-data"):
            raise SmokeFailure("test server /data is not its disposable volume")


def attach_monitor(identifier: str, *, fresh: bool = False) -> None:
    assert GUARD is not None
    container = inspect_container(identifier)
    pid = container["State"].get("Pid", 0)
    if not container["State"].get("Running") or pid <= 0:
        raise SmokeFailure("cannot attach memory monitor to a stopped test server")
    entries = Path(f"/proc/{pid}/cgroup").read_text().splitlines()
    path = next((line[3:] for line in entries if line.startswith("0::")), None)
    if path is None or container["Id"] not in path:
        raise SmokeFailure("local Docker cgroup v2 identity could not be established")
    GUARD.attach_cgroup(Path("/sys/fs/cgroup") / path.lstrip("/"), allow_existing_oom=not fresh)


def stop_owned(identifier: str, project: str, service: str, evidence: Path,
               *, require_saved: bool) -> None:
    """Normal shutdown with proof before any deletion, including the final stop."""
    container = inspect_container(identifier)
    require_owned(container, project, service)
    if service == "minecraft-server" and GUARD:
        GUARD.expect_cgroup_exit()
    since = container["State"]["StartedAt"]
    if container["State"].get("Running"):
        run(["docker", "stop", "--time", "120", identifier], timeout=140)
    final = inspect_container(identifier)
    if final["State"].get("Running"):
        raise SmokeFailure(f"{service} is still running after stop")
    if service == "minecraft-server" and GUARD:
        GUARD.attach_cgroup(None)
    log = run(["docker", "logs", "--since", since, identifier], check=False, timeout=30)
    # Docker writes some container logs to stderr even when collection succeeds.
    text = log.stdout + log.stderr
    (evidence / f"{service}-shutdown.log").write_text(text)
    if log.returncode:
        raise SmokeFailure(f"could not preserve {service} shutdown logs")
    state = final["State"]
    if require_saved:
        require_clean_shutdown(text, str(state["ExitCode"]), str(state["OOMKilled"]).lower())
    elif state.get("OOMKilled") or state["ExitCode"] not in (0,):
        raise SmokeFailure(f"{service} exited abnormally: {state['ExitCode']}")


def cleanup_owned(compose: list[str], project: str, evidence: Path,
                  *, destroy: bool, ready: bool) -> list[str]:
    """Always attempt both stops. Keep volumes on failure and surface every error."""
    errors: list[str] = []
    for service in ("minecraft-server", "packwiz-server"):
        try:
            result = run(["docker", "ps", "--all", "--quiet", "--no-trunc",
                          "--filter", f"label=com.docker.compose.project={project}",
                          "--filter", f"label=com.docker.compose.service={service}"], timeout=15)
            ids = result.stdout.split()
            if len(ids) > 1:
                raise SmokeFailure(f"ambiguous test ownership for {service}")
            if ids:
                stop_owned(ids[0], project, service, evidence,
                           require_saved=ready and service == "minecraft-server")
        except Exception as error:
            errors.append(f"cleanup {service}: {error}")
    # Never remove a failed test's forensic state, even with --destroy-fresh-volume.
    if ABORT_REQUESTED:
        errors.append(ABORT_REQUESTED)
    if GUARD:
        try:
            GUARD.check()
        except ResourceFailure as error:
            errors.append(str(error))
    if destroy and not errors:
        try:
            run([*compose, "down", "--timeout", "120", "--volumes"], timeout=160)
            remaining = run(["docker", "ps", "--all", "--quiet", "--filter",
                             f"label=com.docker.compose.project={project}"], timeout=15)
            if remaining.stdout.strip():
                raise SmokeFailure("test containers remain after down")
            volumes = run(["docker", "volume", "ls", "--quiet", "--filter",
                           f"label=com.docker.compose.project={project}"], timeout=15)
            networks = run(["docker", "network", "ls", "--quiet", "--filter",
                            f"label=com.docker.compose.project={project}"], timeout=15)
            if volumes.stdout.strip() or networks.stdout.strip():
                raise SmokeFailure("test volumes/networks remain after down")
        except Exception as error:
            errors.append(f"cleanup removal: {error}")
    return errors


def acquire_test_lock() -> int:
    """One heavy run per user/host, including across separate Git worktrees."""
    path = Path(tempfile.gettempdir()) / f"retn0-minecraft-validation-{os.getuid()}.lock"
    descriptor = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        if os.fstat(descriptor).st_uid != os.getuid():
            raise SmokeFailure("validation lock belongs to another user")
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as error:
        os.close(descriptor)
        raise SmokeFailure("another heavy Minecraft validation owns the host budget") from error
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def validate_heap_budget(compose: list[str], memory_gib: int) -> None:
    config = json.loads(run([*compose, "config", "--format", "json"], timeout=20).stdout)
    env = config["services"]["minecraft-server"].get("environment", {})
    value = str(env.get("MAX_MEMORY") or env.get("MEMORY") or "")
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([kmg])(?:i?b)?", value, re.I)
    if not match:
        raise SmokeFailure("cannot determine configured Java heap budget")
    heap = float(match[1]) * {"k": 1024, "m": 1024**2, "g": 1024**3}[match[2].lower()]
    if memory_gib * 1024**3 < heap * 1.25:
        raise SmokeFailure("container budget must leave at least 25% headroom above Java heap")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--soak-duration", type=int, default=0, help="seconds of observed Chunky load; fresh restart mode only")
    parser.add_argument("--soak-radius", type=int, default=2048)
    parser.add_argument("--soak-poll", type=int, default=30)
    parser.add_argument("--soak-save-interval", type=int, default=300)
    parser.add_argument("--evidence-dir", type=Path, help="new directory for resource and lifecycle evidence")
    parser.add_argument("--container-memory-gib", type=int, default=18,
                        help="fresh server container ceiling, without swap (default: 18)")
    parser.add_argument("--minimum-available-gib", type=float, default=29,
                        help="host admission minimum (default: 29 GiB)")
    parser.add_argument("--minimum-disk-gib", type=float, default=8,
                        help="free space required on repository and Docker filesystems (default: 8 GiB)")
    parser.add_argument("--quest-runtime-output", type=Path,
                        help="Save and compare FTB Quests through installed KubeJS; fresh restart mode only")
    parser.add_argument("--recipe-runtime-output", type=Path,
                        help="Capture fresh KubeJS recipes and installed-input provenance; fresh mode only")
    parser.add_argument("--pack", type=pack_root, required=True, help="managed pack root")
    parser.add_argument(
        "--server-root",
        type=server_root,
        required=True,
        help="stack server root containing compose.yaml",
    )
    parser.add_argument(
        "--fresh-volume",
        action="store_true",
        help="use an isolated project and new named volume without published ports",
    )
    parser.add_argument(
        "--destroy-fresh-volume",
        action="store_true",
        help="remove the isolated project only after a successful run and verified stops",
    )
    parser.add_argument(
        "--restart",
        action="store_true",
        help="verify a normal stop and restart with the same world and volume",
    )
    parser.add_argument(
        "--readiness-only",
        action="store_true",
        help="require health, Done, and RCON but skip strict finding classification",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=900,
        help="healthcheck timeout in seconds (default: 900)",
    )
    return parser.parse_args()


def main() -> int:
    global GUARD, CLEANING_UP, ABORT_REQUESTED
    GUARD = None
    CLEANING_UP = False
    ABORT_REQUESTED = None
    args = parse_args()
    if args.soak_duration < 0 or min(args.soak_radius, args.soak_poll, args.soak_save_interval) <= 0:
        raise SystemExit("soak duration must be nonnegative; radius and intervals must be positive")
    if args.soak_duration:
        if not args.fresh_volume or not args.restart:
            raise SystemExit("soak requires --fresh-volume and --restart")
        if args.soak_duration <= args.soak_poll:
            raise SystemExit("soak duration must exceed its poll interval")
        if not pack_has_curseforge_project(args.pack, 485681):
            raise SystemExit("the selected pack does not provide Chunky")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise SystemExit("--timeout must be positive")
    if args.quest_runtime_output and (not args.fresh_volume or not args.restart):
        raise SystemExit("--quest-runtime-output requires --fresh-volume and --restart")
    if args.quest_runtime_output and args.quest_runtime_output.exists():
        raise SystemExit("--quest-runtime-output must be a new directory")
    if args.recipe_runtime_output and not args.fresh_volume:
        raise SystemExit("--recipe-runtime-output requires --fresh-volume")
    if args.recipe_runtime_output and args.recipe_runtime_output.exists():
        raise SystemExit("--recipe-runtime-output must be a new directory")
    if args.destroy_fresh_volume and not args.fresh_volume:
        raise SystemExit("--destroy-fresh-volume requires --fresh-volume")
    if args.restart and not args.fresh_volume:
        raise SystemExit("--restart requires --fresh-volume; existing deployments are inspection-only")
    if (args.container_memory_gib <= 0 or not math.isfinite(args.minimum_disk_gib)
            or args.minimum_disk_gib <= 0 or not math.isfinite(args.minimum_available_gib)):
        raise SystemExit("memory and disk budgets must be positive")
    if args.minimum_available_gib < max(20, args.container_memory_gib + 10.5):
        raise SystemExit("admission must cover the server cap, 0.5 GiB pack server and 10 GiB host reserve (at least 20 GiB)")
    try:
        require_stack_pair(args.pack, args.server_root)
    except argparse.ArgumentTypeError as error:
        raise SystemExit(str(error)) from error

    token = uuid.uuid4().hex[:12]
    evidence = (args.evidence_dir or ROOT / ".cache/server-checks" /
                f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{token}").resolve()
    evidence.mkdir(parents=True, exist_ok=False)
    project = f"minecraft-server-check-{os.getpid()}-{token}" if args.fresh_volume else None
    override: Path | None = None
    compose: list[str] = []
    created = False
    ready = False
    failures: list[str] = []
    lock_fd: int | None = None
    manifest = {"pack_root": str(args.pack), "server_root": str(args.server_root),
                "project": project, "evidence": str(evidence), "containers": {},
                "pack_hashes": {name: hashlib.sha256((args.pack / name).read_bytes()).hexdigest()
                                for name in ("pack.toml", "index.toml")}}
    handlers = {sig: signal.signal(sig, request_abort) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        if project:
            lock_fd = acquire_test_lock()
        GUARD = ResourceGuard(evidence / "resources.jsonl", admission_gib=args.minimum_available_gib)
        GUARD.start()
        GUARD.set_phase("preflight")
        docker_root = Path(run(["docker", "info", "--format", "{{.DockerRootDir}}"], timeout=20).stdout.strip())
        for directory in (ROOT, docker_root):
            if shutil.disk_usage(directory).free < args.minimum_disk_gib * 1024**3:
                raise SmokeFailure(f"insufficient free disk space for validation: {directory}")
        if project:
            override = fresh_override(args.container_memory_gib, evidence)
        compose = compose_args(args.server_root, project, override)
        manifest["compose_command"] = compose
        (evidence / "manifest.json").write_text(json.dumps(manifest, indent=2))
        print(f"evidence_dir={evidence}", flush=True)
        if project:
            validate_heap_budget(compose, args.container_memory_gib)
            print(f"fresh_project={project}", flush=True)
            GUARD.set_phase("create")
            # Creation cannot run the workload. Check effective limits before start.
            created = True  # partial creation must also reach the cleanup path
            run([*compose, "create", "packwiz-server", "minecraft-server"], timeout=args.timeout)
            for service, limit in (("minecraft-server", args.container_memory_gib * 1024**3),
                                   ("packwiz-server", 512 * 1024**2)):
                identifier = container_id(compose, service)
                container = inspect_container(identifier)
                verify_isolation(container, project, service, limit)
                manifest["containers"][service] = identifier
            (evidence / "manifest.json").write_text(json.dumps(manifest, indent=2))
            GUARD.set_phase("start-pack-server")
            run([*compose, "start", "packwiz-server"])
            wait_for_health(compose, "packwiz-server", args.timeout, time.monotonic())
            GUARD.set_phase("start-minecraft")
            GUARD.admit()
            run([*compose, "start", "minecraft-server"])
        else:
            # Never bring up or alter the deployed project during an inspection.
            for service in ("packwiz-server", "minecraft-server"):
                container = inspect_container(container_id(compose, service))
                if not container["State"].get("Running"):
                    raise SmokeFailure(f"{service} is not running; use --fresh-volume for a test")
        minecraft_id = container_id(compose, "minecraft-server")
        attach_monitor(minecraft_id, fresh=bool(project))
        GUARD.set_phase("startup")
        wait_for_health(compose, "packwiz-server", args.timeout, time.monotonic())
        wait_for_health(compose, "minecraft-server", args.timeout, time.monotonic())
        ready = True
        since = started_at(minecraft_id)
        print("health[packwiz-server]=healthy")
        print("health[minecraft-server]=healthy")
        log = current_log(compose, "minecraft-server", since)
        (evidence / "startup.log").write_text(log)
        try:
            require_done_marker(log)
            if args.readiness_only:
                print("log_audit=readiness-only; strict findings were not classified")
            else:
                audit(fresh_backup_log(log, compose) if args.fresh_volume else log)
        except SmokeFailure as error:
            failures.append(str(error))
        try:
            rcon_smoke(compose, args.pack)
        except SmokeFailure as error:
            failures.append(str(error))
        if failures:
            raise SmokeFailure("\n".join(failures))
        if args.soak_duration:
            GUARD.set_phase("soak")
            pre_soak_log = current_log(compose, "minecraft-server", started_at(minecraft_id))
            (evidence / "pre-soak.log").write_text(pre_soak_log)
            def check_soak_alive():
                if container_id(compose, "minecraft-server") != minecraft_id:
                    raise SmokeFailure("soak container was replaced")
                state = inspect_container(minecraft_id)["State"]
                if not state["Running"] or state.get("Health", {}).get("Status") != "healthy":
                    raise SmokeFailure("soak server is no longer healthy")
            manifest["soak"] = exercise_soak(
                duration=args.soak_duration, radius=args.soak_radius,
                poll=args.soak_poll, save_interval=args.soak_save_interval,
                evidence=evidence / "soak.json", command=lambda text: rcon(compose, text),
                check_alive=check_soak_alive, check_abort=check_abort,
                disk_roots=(ROOT, docker_root), minimum_disk_gib=args.minimum_disk_gib,
            )
            soak_log = current_log(compose, "minecraft-server", started_at(minecraft_id))
            (evidence / "soak.log").write_text(soak_log)
            structural_log, performance = partition_soak_log(pre_soak_log, soak_log)
            manifest["soak_performance"] = performance
            (evidence / "soak-performance.json").write_text(json.dumps(performance, indent=2) + "\n")
            if not args.readiness_only:
                audit(fresh_backup_log(structural_log, compose) if args.fresh_volume else structural_log)
        if args.recipe_runtime_output:
            GUARD.set_phase("recipe-capture")
            GUARD.admit()
            capture = capture_runtime(
                compose, args.pack, args.recipe_runtime_output.resolve(), manifest["pack_hashes"],
                run=run, rcon=rcon, check_abort=check_abort,
            )
            manifest["recipe_capture"] = {"path": str(args.recipe_runtime_output.resolve()),
                                          "manifest": capture}
            print("recipe_runtime_capture=verified", flush=True)
        if args.quest_runtime_output:
            GUARD.set_phase("quest-reload")
            GUARD.admit()
            verify_quest_serialization(compose, args.pack, args.quest_runtime_output.resolve())
        if args.restart:
            GUARD.set_phase("intermediate-stop")
            rcon(compose, "save-all flush")
            stop_owned(minecraft_id, project, "minecraft-server", evidence, require_saved=True)
            (evidence / "minecraft-server-shutdown.log").rename(evidence / "intermediate-shutdown.log")
            GUARD.set_phase("restart")
            GUARD.admit()
            run([*compose, "start", "minecraft-server"])
            attach_monitor(minecraft_id, fresh=True)
            wait_for_health(compose, "minecraft-server", args.timeout, time.monotonic())
            log = current_log(compose, "minecraft-server", started_at(minecraft_id))
            (evidence / "restart.log").write_text(log)
            require_done_marker(log)
            if not args.readiness_only:
                audit(fresh_backup_log(log, compose) if args.fresh_volume else log)
            rcon_smoke(compose, args.pack)
            print("restart=same data; healthy")
        check_abort()
    except (SmokeFailure, ResourceFailure, OSError, ValueError, KeyError) as error:
        failures.append(str(error))
    finally:
        CLEANING_UP = True
        if GUARD:
            GUARD.set_phase("final-cleanup")
        if created and project:
            failures.extend(cleanup_owned(compose, project, evidence,
                                         destroy=args.destroy_fresh_volume and not failures
                                         and not ABORT_REQUESTED and not (GUARD and GUARD.failure),
                                         ready=ready))
        if GUARD:
            try:
                GUARD.check()
            except ResourceFailure as error:
                failures.append(str(error))
            GUARD.stop()
            manifest["resources"] = GUARD.summary()
            if manifest["resources"].get("failure"):
                failures.append(manifest["resources"]["failure"])
        if ABORT_REQUESTED and ABORT_REQUESTED not in failures:
            failures.append(ABORT_REQUESTED)
        manifest["failures"] = list(dict.fromkeys(failures))
        manifest["passed"] = not failures
        (evidence / "result.json").write_text(json.dumps(manifest, indent=2))
        for sig, handler in handlers.items():
            signal.signal(sig, handler)
        if lock_fd is not None:
            os.close(lock_fd)
        GUARD = None
        CLEANING_UP = False
    if failures:
        print("server-smoke-test=failed: " + "; ".join(dict.fromkeys(failures)), file=sys.stderr)
        if project:
            print(f"preserved test state; recovery Compose invocation in {evidence / 'manifest.json'}", file=sys.stderr)
        return 1
    print("server-smoke-test=passed; final cleanup verified" if project else "server-inspection=passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
