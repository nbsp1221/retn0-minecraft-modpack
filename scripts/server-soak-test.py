#!/usr/bin/env python3
"""Run Chunky load only through the isolated, monitored fresh smoke lifecycle."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

from pack_paths import pack_root, server_root

ROOT = Path(__file__).resolve().parents[1]


def smoke_command(pack: Path, selected_server_root: Path, *, duration=1800,
                  radius=2048, poll=30, save_interval=300) -> list[str]:
    return [sys.executable, str(ROOT / 'scripts/server-smoke-test.py'),
            '--pack', str(pack), '--server-root', str(selected_server_root),
            '--fresh-volume', '--restart', '--timeout', '900',
            '--soak-duration', str(duration), '--soak-radius', str(radius),
            '--soak-poll', str(poll), '--soak-save-interval', str(save_interval)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack', type=pack_root, required=True)
    parser.add_argument('--server-root', type=server_root, required=True)
    parser.add_argument('--duration', type=int, default=1800)
    parser.add_argument('--radius', type=int, default=2048)
    parser.add_argument('--poll', type=int, default=30)
    parser.add_argument('--save-interval', type=int, default=300)
    parser.add_argument('--restart-after', action='store_true', help='compatibility flag; restart is always verified')
    parser.add_argument('--evidence-dir', type=Path)
    parser.add_argument('--container-memory-gib', type=int)
    parser.add_argument('--minimum-available-gib', type=float)
    parser.add_argument('--minimum-disk-gib', type=float)
    parser.add_argument('--destroy-fresh-volume', action='store_true')
    args = parser.parse_args()
    if min(args.duration, args.radius, args.poll, args.save_interval) <= 0:
        parser.error('duration, radius and intervals must be positive')
    command = smoke_command(args.pack, args.server_root, duration=args.duration,
                            radius=args.radius, poll=args.poll, save_interval=args.save_interval)
    for name in ('evidence_dir', 'container_memory_gib', 'minimum_available_gib', 'minimum_disk_gib'):
        if getattr(args, name) is not None:
            command.extend(['--' + name.replace('_', '-'), str(getattr(args, name))])
    if args.destroy_fresh_volume:
        command.append('--destroy-fresh-volume')
    # Replace this process so SIGINT/SIGTERM reach the guarded lifecycle directly.
    os.execv(sys.executable, command)
    return 1  # execv returns only when mocked by a test.


if __name__ == '__main__':
    raise SystemExit(main())
