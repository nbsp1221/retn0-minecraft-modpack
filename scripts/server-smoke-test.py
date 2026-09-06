#!/usr/bin/env python3
"""Run safe Docker Compose server smoke tests for a selected stack.

The caller must explicitly select sibling ``pack/`` and ``server/`` roots.
The default mode checks that deployment and never removes its container,
network, or bind-mounted state. ``--fresh-volume`` starts an isolated Compose
project with a new named volume and without published ports. Only
``--destroy-fresh-volume`` removes that isolated project and volume afterward.

The script requires healthy pack and Minecraft services, audits the log from
the current container start, and checks RCON ``list`` plus diagnostics provided
by the selected pack. It does not generate chunks or alter server rules.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True

from pack_paths import (  # noqa: E402
    pack_has_curseforge_project,
    pack_root,
    require_stack_pair,
    server_root,
)


ROOT = Path(__file__).resolve().parents[1]
AUDIT_SCRIPT = ROOT / "scripts" / "audit-server-log.py"
DONE_MARKER = re.compile(
    r'\[minecraft/DedicatedServer\]: Done \([^)]*\)! For help, type "help"'
)
ANSI_ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")


class SmokeFailure(RuntimeError):
    pass


def clean_output(value: str) -> str:
    return ANSI_ESCAPE.sub("", value).strip()


def run(
    command: list[str], *, check: bool = True, input_text: str | None = None
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        cwd=ROOT,
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
    )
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
        [*compose, "exec", "-T", "minecraft-server", "rcon-cli", *command.split()],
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
        tool = ROOT / ".agents/skills/develop-modpack-quests/scripts/quest_tool.py"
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
    if "All dimensions are saved" not in log:
        raise SmokeFailure("shutdown log is missing the all-dimensions-saved marker")
    print("shutdown=normal; all dimensions saved")


def audit(log: str) -> None:
    result = subprocess.run(
        [sys.executable, str(AUDIT_SCRIPT), "-"],
        cwd=ROOT,
        input=log,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode:
        raise SmokeFailure("server log audit failed")


def fresh_override() -> Path:
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        prefix="minecraft-server-check-",
        suffix=".compose.yaml",
        delete=False,
    )
    handle.write(
        "services:\n"
        "  minecraft-server:\n"
        "    ports: !reset []\n"
        "    volumes: !override\n"
        "      - qa-server-data:/data\n"
        "volumes:\n"
        "  qa-server-data:\n"
    )
    handle.close()
    return Path(handle.name)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quest-runtime-output", type=Path,
                        help="Save and compare FTB Quests through installed KubeJS; fresh restart mode only")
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
        help="remove only the isolated fresh-volume project after the run",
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
    args = parse_args()
    if args.timeout <= 0:
        raise SystemExit("--timeout must be positive")
    if args.quest_runtime_output and (not args.fresh_volume or not args.restart):
        raise SystemExit("--quest-runtime-output requires --fresh-volume and --restart")
    if args.quest_runtime_output and args.quest_runtime_output.exists():
        raise SystemExit("--quest-runtime-output must be a new directory")
    if args.destroy_fresh_volume and not args.fresh_volume:
        raise SystemExit("--destroy-fresh-volume requires --fresh-volume")
    try:
        require_stack_pair(args.pack, args.server_root)
    except argparse.ArgumentTypeError as error:
        raise SystemExit(str(error)) from error

    project: str | None = None
    override: Path | None = None
    destroy_project = False
    if args.fresh_volume:
        project = f"minecraft-server-check-{os.getpid()}"
        override = fresh_override()
        destroy_project = args.destroy_fresh_volume
        print(f"fresh_project={project}")
        print(
            f"fresh_volume_policy={'destroy-after-run' if destroy_project else 'preserve-after-run'}"
        )

    print(f"pack_root={args.pack}")
    print(f"server_root={args.server_root}")
    compose = compose_args(args.server_root, project, override)
    started = time.monotonic()
    try:
        run([*compose, "up", "-d", "packwiz-server", "minecraft-server"])
        wait_for_health(compose, "packwiz-server", args.timeout, started)
        minecraft_id = wait_for_health(
            compose, "minecraft-server", args.timeout, started
        )
        since = started_at(minecraft_id)
        print("health[packwiz-server]=healthy")
        print("health[minecraft-server]=healthy")
        log = current_log(compose, "minecraft-server", since)
        failures: list[str] = []
        try:
            require_done_marker(log)
            if args.readiness_only:
                print("log_audit=readiness-only; strict findings were not classified")
            else:
                audit(log)
        except SmokeFailure as error:
            failures.append(str(error))
        try:
            rcon_smoke(compose, args.pack)
        except SmokeFailure as error:
            failures.append(str(error))
        if failures:
            raise SmokeFailure("\n".join(failures))
        if args.quest_runtime_output:
            verify_quest_serialization(compose, args.pack, args.quest_runtime_output.resolve())
        if args.restart:
            rcon(compose, "save-all flush")
            run([*compose, "stop", "--timeout", "120", "minecraft-server"])
            require_clean_shutdown(
                current_log(compose, "minecraft-server", since),
                inspect_value(minecraft_id, "{{.State.ExitCode}}"),
                inspect_value(minecraft_id, "{{.State.OOMKilled}}"),
            )
            run([*compose, "start", "minecraft-server"])
            minecraft_id = wait_for_health(
                compose, "minecraft-server", args.timeout, time.monotonic()
            )
            log = current_log(compose, "minecraft-server", started_at(minecraft_id))
            require_done_marker(log)
            if not args.readiness_only:
                audit(log)
            rcon_smoke(compose, args.pack)
            print("restart=same data; healthy")
        print("server-smoke-test=passed")
        return 0
    except SmokeFailure as error:
        print(f"server-smoke-test=failed: {error}", file=sys.stderr)
        return 1
    finally:
        if destroy_project:
            cleanup = run([*compose, "down", "--volumes"], check=False)
            if cleanup.returncode:
                print(clean_output(cleanup.stderr or cleanup.stdout), file=sys.stderr)
        if override is not None:
            override.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
