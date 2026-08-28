#!/usr/bin/env python3
"""Run a timed chunk-generation, save, health, and restart soak test."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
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
SERVICE = "minecraft-server"
ANSI_ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")


class SoakFailure(RuntimeError):
    pass


def run(command: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    if check and result.returncode:
        detail = ANSI_ESCAPE.sub("", result.stderr or result.stdout).strip()
        raise SoakFailure(f"command failed ({result.returncode}): {' '.join(command)}\n{detail}")
    return result


def compose(
    selected_server_root: Path, *args: str, check: bool = True
) -> subprocess.CompletedProcess[str]:
    return run(
        [
            "docker",
            "compose",
            "--project-directory",
            str(selected_server_root),
            "-f",
            str(selected_server_root / "compose.yaml"),
            *args,
        ],
        check=check,
    )


def container_id(selected_server_root: Path) -> str:
    value = compose(selected_server_root, "ps", "-q", SERVICE).stdout.strip()
    if not value:
        raise SoakFailure(f"{SERVICE} is not running")
    return value


def health(identifier: str) -> str:
    return run(
        [
            "docker",
            "inspect",
            "--format",
            "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}",
            identifier,
        ]
    ).stdout.strip()


def rcon(selected_server_root: Path, command: str, *, check: bool = True) -> str:
    result = compose(
        selected_server_root,
        "exec",
        "-T",
        SERVICE,
        "rcon-cli",
        *command.split(),
        check=check,
    )
    output = ANSI_ESCAPE.sub("", f"{result.stdout}\n{result.stderr}").strip()
    if check and result.returncode:
        raise SoakFailure(f"RCON failed: {command}\n{output}")
    return output


def stats(identifier: str) -> str:
    result = run(
        [
            "docker",
            "stats",
            "--no-stream",
            "--format",
            "cpu={{.CPUPerc}} memory={{.MemUsage}} net={{.NetIO}} block={{.BlockIO}} pids={{.PIDs}}",
            identifier,
        ]
    )
    return result.stdout.strip()


def smoke_command(pack: Path, selected_server_root: Path) -> list[str]:
    return [
        sys.executable,
        str(ROOT / "scripts" / "server-smoke-test.py"),
        "--pack",
        str(pack),
        "--server-root",
        str(selected_server_root),
        "--timeout",
        "900",
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=pack_root, required=True, help="managed pack root")
    parser.add_argument(
        "--server-root",
        type=server_root,
        required=True,
        help="stack server root containing compose.yaml",
    )
    parser.add_argument("--duration", type=int, default=1800, help="soak duration in seconds (default: 1800)")
    parser.add_argument("--radius", type=int, default=2048, help="Chunky square radius in blocks (default: 2048)")
    parser.add_argument("--poll", type=int, default=30, help="health polling interval in seconds (default: 30)")
    parser.add_argument("--save-interval", type=int, default=300, help="save-all interval in seconds (default: 300)")
    parser.add_argument(
        "--restart-after",
        action="store_true",
        help="retained for command compatibility; restart and smoke audit are always performed",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if min(args.duration, args.radius, args.poll, args.save_interval) <= 0:
        raise SystemExit("duration, radius, poll, and save-interval must be positive")
    try:
        require_stack_pair(args.pack, args.server_root)
    except argparse.ArgumentTypeError as error:
        raise SystemExit(str(error)) from error
    if not pack_has_curseforge_project(args.pack, 485681):
        raise SystemExit("the selected pack does not provide Chunky for soak testing")

    identifier = container_id(args.server_root)
    if health(identifier) != "healthy":
        raise SystemExit(f"{SERVICE} must be healthy before the soak test")

    print(f"pack_root={args.pack}")
    print(f"server_root={args.server_root}")
    print(f"soak_duration={args.duration}s chunky_radius={args.radius} blocks", flush=True)
    for command in (
        "chunky cancel",
        "chunky confirm",
        "chunky world minecraft:overworld",
        "chunky spawn",
        f"chunky radius {args.radius}",
        "chunky shape square",
        "chunky start",
    ):
        output = rcon(args.server_root, command)
        print(f"rcon[{command}]={output or 'ok'}", flush=True)

    started = time.monotonic()
    next_save = started + args.save_interval
    try:
        while True:
            elapsed = int(time.monotonic() - started)
            if elapsed >= args.duration:
                break
            current_id = container_id(args.server_root)
            current_health = health(current_id)
            if current_id != identifier:
                raise SoakFailure("Minecraft container was replaced during the soak test")
            if current_health != "healthy":
                raise SoakFailure(f"Minecraft health changed to {current_health}")
            progress = rcon(args.server_root, "chunky progress", check=False) or "no active task output"
            print(
                f"elapsed={elapsed}s health={current_health} {stats(identifier)} chunky={progress}",
                flush=True,
            )
            now = time.monotonic()
            if now >= next_save:
                saved = rcon(args.server_root, "save-all flush") or "ok"
                print(f"rcon[save-all flush]={saved}", flush=True)
                next_save = now + args.save_interval
            time.sleep(min(args.poll, max(1, args.duration - elapsed)))
    except (KeyboardInterrupt, SoakFailure) as error:
        rcon(args.server_root, "chunky pause", check=False)
        rcon(args.server_root, "save-all flush", check=False)
        if isinstance(error, KeyboardInterrupt):
            print("soak interrupted; Chunky task paused", file=sys.stderr)
        else:
            print(f"soak failed: {error}", file=sys.stderr)
        return 1

    paused = rcon(args.server_root, "chunky pause", check=False) or "no active task"
    saved = rcon(args.server_root, "save-all flush") or "ok"
    print(f"rcon[chunky pause]={paused}", flush=True)
    print(f"rcon[save-all flush]={saved}", flush=True)
    print(f"final_stats={stats(identifier)}", flush=True)
    compose(args.server_root, "restart", SERVICE)
    smoke = run(smoke_command(args.pack, args.server_root), check=False)
    print(smoke.stdout, end="")
    if smoke.returncode:
        print(smoke.stderr, end="", file=sys.stderr)
        return smoke.returncode

    print("server-soak-test=passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
