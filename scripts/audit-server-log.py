#!/usr/bin/env python3
"""Audit a Minecraft server log with a deterministic, conservative policy.

Require a DedicatedServer Done marker. Report warnings separately so a new
diagnostic cannot mask the actual outcome of startup, scripts or world saves.

Usage:
    scripts/audit-server-log.py server.log
    docker compose --project-directory stacks/1.21.1/server -f stacks/1.21.1/server/compose.yaml logs --no-color minecraft-server | scripts/audit-server-log.py -
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, TextIO


ANSI_ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")
COMPOSE_PREFIX = re.compile(r"^[\w.-]+\s+\|\s?")
MESSAGE_TIMESTAMP = re.compile(r"^\[[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?\]\s*")
DONE = re.compile(
    r"\[minecraft/DedicatedServer\]: Done \([^)]*\)! For help, type \"help\""
)
WARNING = re.compile(r"\[(?:[^]]+/)?WARN\]")
ERROR = re.compile(r"\[(?:[^]]+/)?(?:ERROR|FATAL)\]")
# IV 24 logs its static version greeting at ERROR on every startup.
IV_BANNER = re.compile(
    r"\[modloading-worker-\d+/ERROR\] \[mts/\]: MTSERROR: Welcome to MTS VERSION: 24\.0\.0"
)
SAVE_FAILURE = re.compile(
    r"can't parse backups index|(?:failed to|unable to|couldn't|could not) "
    r"(?:save\b|write (?:chunk|level|world|player|backup)\b)"
    r"|\b(?:save|saving|backup) failed\b|\berror saving\b", re.IGNORECASE
)


@dataclass(frozen=True)
class Finding:
    category: str
    line_number: int
    text: str


DATA_PARSE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"Couldn't parse element", re.IGNORECASE),
    re.compile(r"Failed to parse", re.IGNORECASE),
    re.compile(
        r"(?:failed|unable|error).*(?:load|read).*(?:data|datapack|registry)",
        re.IGNORECASE,
    ),
    re.compile(r"Unknown registry key", re.IGNORECASE),
    re.compile(r"DataPackException", re.IGNORECASE),
)

KUBEJS_ERROR_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\[KubeJS[^]]*/(?:ERROR|FATAL)\]", re.IGNORECASE),
    re.compile(r"\[KubeJS[^]]*\].*\bexception\b", re.IGNORECASE),
    re.compile(r"\bwith\s+[1-9]\d*\s+errors?\b", re.IGNORECASE),
    re.compile(r"\bwith\s+[1-9]\d*\s+failed\s+recipes?\b", re.IGNORECASE),
)


def normalise_line(raw: str) -> str:
    """Remove transport decoration while retaining the server message."""

    line = ANSI_ESCAPE.sub("", raw).rstrip("\r\n")
    if " | " in line:
        line = COMPOSE_PREFIX.sub("", line, count=1)
    return line.removeprefix(">....\r").strip()


def classify(lines: Iterable[str]) -> tuple[list[Finding], list[Finding], int]:
    failures: list[Finding] = []
    warnings: list[Finding] = []
    done_count = 0
    for number, raw in enumerate(lines, 1):
        text = normalise_line(raw)
        if DONE.search(text):
            done_count += 1
        if IV_BANNER.fullmatch(MESSAGE_TIMESTAMP.sub("", text)):
            warnings.append(Finding("IV 24 startup banner", number, text))
        elif any(pattern.search(text) for pattern in KUBEJS_ERROR_PATTERNS):
            failures.append(Finding("KubeJS error", number, text))
        elif any(pattern.search(text) for pattern in DATA_PARSE_PATTERNS):
            failures.append(Finding("data parse error", number, text))
        elif SAVE_FAILURE.search(text):
            failures.append(Finding("save error", number, text))
        elif ERROR.search(text) or re.search(r"\b(?:NoSuchMethodError|LinkageError)\b", text):
            failures.append(Finding("hard error", number, text))
        elif WARNING.search(text):
            warnings.append(Finding("warning", number, text))
        elif re.search(r"\b(?:Exception|Error)\b", text):
            failures.append(Finding("hard error", number, text))
    return failures, warnings, done_count


def read_input(path: str) -> TextIO:
    if path == "-":
        return sys.stdin
    return Path(path).open("r", encoding="utf-8", errors="replace")


def print_findings(
    findings: list[Finding], location_limit: int, group_limit: int
) -> None:
    grouped: dict[tuple[str, str], list[int]] = {}
    for finding in findings:
        stable_text = MESSAGE_TIMESTAMP.sub("", finding.text)
        grouped.setdefault((finding.category, stable_text), []).append(
            finding.line_number
        )

    # Show recent groups first so startup noise cannot hide later warnings.
    ordered = sorted(grouped.items(), key=lambda group: group[1][-1], reverse=True)
    for (category, text), line_numbers in ordered[:group_limit]:
        locations = ",".join(str(value) for value in line_numbers[:location_limit])
        suffix = "..." if len(line_numbers) > location_limit else ""
        print(
            f"{category}: count={len(line_numbers)} lines={locations}{suffix}: {text}",
            file=sys.stderr,
        )
    if len(ordered) > group_limit:
        print(
            f"... omitted {len(ordered) - group_limit} additional finding groups; "
            "totals include all lines",
            file=sys.stderr,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", help="server log path, or '-' for stdin")
    parser.add_argument(
        "--max-locations",
        type=int,
        default=5,
        help="maximum line numbers printed per repeated finding (default: 5)",
    )
    parser.add_argument(
        "--max-groups",
        type=int,
        default=50,
        help="maximum distinct finding groups printed (default: 50)",
    )
    args = parser.parse_args()
    if args.max_locations < 1 or args.max_groups < 1:
        parser.error("--max-locations and --max-groups must be positive")

    handle = read_input(args.log)
    try:
        findings, warnings, done_count = classify(handle)
    finally:
        if handle is not sys.stdin:
            handle.close()

    finding_counts = Counter(finding.category for finding in findings)
    print(
        f"done_markers={done_count} diagnostics={len(warnings)} "
        f"findings={len(findings)}"
    )
    for category, count in sorted(finding_counts.items()):
        print(f"findings[{category}]={count}")
    print_findings(warnings, args.max_locations, args.max_groups)
    if done_count == 0:
        print("missing required DedicatedServer Done marker", file=sys.stderr)
    print_findings(findings, args.max_locations, args.max_groups)
    return 1 if done_count == 0 or findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
