#!/usr/bin/env python3
"""Audit a Minecraft server log with a deterministic, conservative policy.

The audit intentionally does not treat a healthy container as proof that the
server is usable.  It requires a DedicatedServer ``Done`` marker and rejects
hard errors, data parsing failures, KubeJS failures, and unrecognised warning
patterns.  The only exempted diagnostics are documented in
ALLOWED_WARNING_RULES below and must be proven external, non-fatal, and exact.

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
COMPOSE_PREFIX = re.compile(r"^.*?\s\|\s?")
TIMESTAMP_LINE = re.compile(r"^\[[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?\]")
MESSAGE_TIMESTAMP = re.compile(r"^\[[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?\]\s*")
DONE = re.compile(
    r"\[minecraft/DedicatedServer\]: Done \([^)]*\)! For help, type \"help\""
)
WARNING = re.compile(r"\[(?:[^]]+/)?WARN\]")
ERROR = re.compile(r"\[(?:[^]]+/)?(?:ERROR|FATAL)\]")
VERSION_CHECK_CONTINUATION = re.compile(
    r"^(?:com\.google\.gson\.JsonSyntaxException:|"
    r"Caused by: java\.lang\.IllegalStateException:|"
    r"at (?:MC-BOOTSTRAP/|java\.base/)|"
    r"\.\.\. \d+ more)"
)


@dataclass(frozen=True)
class Finding:
    category: str
    line_number: int
    text: str


# These are deliberately specific.  Adding a new exception or warning here
# requires proving that it is external, non-fatal, and reproducible.  A broad
# "all mixin warnings" exemption would hide real compatibility failures.
ALLOWED_WARNING_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    # YUNG's API 5.1.8 sums float weights with a strict > 1 check. Better
    # Strongholds 5.1.3's stock ore palette totals 1 in decimal but can exceed
    # it after float addition in map iteration order. The last ore is skipped
    # and its share falls back to coal; this is a localized upstream palette
    # defect, not a failed datapack or quest load. Exact JAR evidence and the
    # rounding reproduction are recorded in the rc5 evidence manifest.
    (
        "YUNG stock stronghold ore palette float overflow",
        re.compile(
            r"\[[^]]+/WARN\] \[yungsapi/\]: WARNING: block Block\{minecraft:"
            r"(?:iron|gold|coal|lapis|redstone|emerald|diamond)_ore\}"
            r"(?:\[lit=false\])? added to BlockStateRandomizer exceeds max "
            r"probabiltiy of 1!$"
        ),
    ),
    (
        "Stellaris fluid recipe omitted from Zeta item recipe crawl",
        re.compile(
            r"\[zeta/\]: Failed to scan recipe "
            r"stellaris:(?:fuel_refining|water_separation)\. "
            r"This should be reported to stellaris!"
        ),
    ),
    (
        "external version-check",
        re.compile(
            r"\[NeoForge Version Check/WARN\].*Failed to process update information"
        ),
    ),
    (
        "mixin missing reference map",
        re.compile(
            r".*\[mixin/.*\]: Reference map .* for .* could not be read\. "
            r"If this is a development environment you can ignore this message"
        ),
    ),
    (
        "mixin optional target class",
        re.compile(
            r".*\[mixin/.*\]: Error loading class: .+ "
            r"\(java\.lang\.ClassNotFoundException: .+\)"
        ),
    ),
    (
        "mixin shift warning",
        re.compile(
            r".*\[mixin/.*\]: @Inject\(@At\(\"INVOKE_ASSIGN\"\)\) "
            r"Shift\.BY=\d+ .* exceeds the maximum allowed value: 0\. "
            r"Increase the value of maxShiftBy to suppress this warning\."
        ),
    ),
    (
        "upstream biome spawn category mismatch",
        re.compile(
            r"\[ne\.ne\.ne\.se\.ServerLifecycleHooks/\]: Detected .+ that was "
            r"registered with \w+ mob category but was added under \w+ mob category "
            r"for .+ biome! Mobs should be added to biomes under the same mob category "
            r"that the mob was registered as to prevent mob cap spawning issues\."
        ),
    ),
    (
        "Biolith duplicate GameTest overworld",
        re.compile(
            r"\[biolith/\]: More than one Overworld dimension world created; "
            r"cowardly ignoring 'minecraft:server_(?:faucet|projectile)_test_level' "
            r"in favor of 'minecraft:overworld'"
        ),
    ),
    (
        "container LAN broadcast unavailable",
        re.compile(
            r"\[minecraft/LanServerPinger\]: LanServerPinger: Network is unreachable"
        ),
    ),
    (
        "ModernFix startup timing",
        re.compile(
            r"\[ModernFix/\]: (?:Dedicated server took [0-9.]+ seconds to load|"
            r"Initial datapack load took [0-9.]+ s)"
        ),
    ),
    (
        "Create additions optional mixin target",
        re.compile(
            r"\[mixin/\]: @Mixin target "
            r"(?:dev\.ryanhcode\.sable\..+|dev\.simulated_team\.simulated\..+) "
            r"was not found createaddition\.mixins\.json:.+ from mod createaddition"
        ),
    ),
    (
        "known CorgiLib tree-generation overwrite conflict",
        re.compile(
            r"\[mixin/\]: Method overwrite conflict for "
            r"(?:getScheduledRandomTicks|scheduleRandomTick) in "
            r"corgilib-common\.mixins\.json:chunk\.MixinChunkAccess from mod corgilib, "
            r"previously written by dev\.corgitaco\.ohthetreesyoullgrow\.mixin\.chunk\."
            r"MixinChunkAccess\. Skipping method\."
        ),
    ),
    (
        "ModernFix mixin visibility upgrade",
        re.compile(
            r"\[mixin/\]: Static binding violation: PRIVATE @Overwrite method .+ in "
            r"modernfix-modernfix\.mixins\.json:.+ from mod modernfix cannot reduce "
            r"visibiliy of PUBLIC target method, visibility will be upgraded\."
        ),
    ),
    (
        "server-side client plugin skip",
        re.compile(
            r"\[KubeJS/\]: Plugin .+BuiltinKubeJSClientPlugin does not load on server side, skipping"
        ),
    ),
    (
        "NeoForge union resource URL",
        re.compile(
            r"\[minecraft/VanillaPackResourcesBuilder\]: Assets URL 'union:.+' uses unexpected schema"
        ),
    ),
    (
        "Supplementaries white dye diagnostic",
        re.compile(
            r"\[Supplementaries/\]: Dye color white produced diffuse color -1 \(white\), this should never happen"
        ),
    ),
    (
        "Every Compat conditional registration notice",
        re.compile(r"\[Every Compat/\]:\s*$"),
    ),
    (
        "Every Compat no-op salvaging recipe",
        re.compile(
            r"\[Every Compat/\]: SalvagingRecipe - Skipping due to no ingredients being modified for (?:architects_palette:twisted|cataclysm:chorus)"
        ),
    ),
    (
        "Almost Unified initial reconstruction",
        re.compile(r"\[AlmostUnified/\]: Reload detected\. Reconstructing runtime\."),
    ),
    (
        "known absent optional tags",
        re.compile(
            r"\[minecraft/MappedRegistry\]: Not all defined tags for registry "
            r"ResourceKey\[minecraft:root / minecraft:(?:block|item)\] are present in "
            r"data pack: (?:cataclysm:needs_black_steel_tool, "
            r"cataclysm:needs_monstrosity_tool|"
            r"oc:datacard1, oc:materialtransistor)"
        ),
    ),
    (
        "Almost Unified first-run config generation",
        re.compile(
            r"\[AlmostUnified/\]: Config '(?:startup|debug|materials|placeholders|tags|duplicates)\.json' "
            r"not found\. Creating default config\."
        ),
    ),
    (
        "NeoForge legacy entity attribute data",
        re.compile(
            r"\[minecraft/AttributeMap\]: Ignoring unknown attribute "
            r"'forge:(?:entity_gravity|step_height_addition)'"
        ),
    ),
    (
        "Every Compat first-run config normalization",
        re.compile(
            r"\[ne\.ne\.fm\.co\.ConfigTracker/CONFIG\]: Configuration file "
            r"/data/config/everycomp-hazardous\.toml is not correct\. Correcting"
        ),
    ),
    (
        "YUNG cave-biome ore randomizer",
        re.compile(
            r"\[yungsapi/\]: WARNING: block Block\{minecraft:(?:coal|gold)_ore\} added to "
            r"BlockStateRandomizer exceeds max probabiltiy of 1!"
        ),
    ),
    (
        "Immersive Railroading sub-100ms physics diagnostic",
        re.compile(
            r"\[ca\.mo\.ModCore/\]: Calculating Immersive Railroading Physics "
            r"Iteration took (?:[0-9]|[1-9][0-9])ms \(-?\d+, -?\d+, -?\d+\)"
        ),
    ),
)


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
    return line.strip()


def allowed_warning(text: str) -> str | None:
    for label, pattern in ALLOWED_WARNING_RULES:
        if pattern.search(text):
            return label
    return None


def is_version_check_continuation(text: str, in_version_check: bool) -> bool:
    """Allow only stack-trace continuation lines of an allowed warning.

    A version-check failure often prints a JSON exception on following lines.
    Continuation is bounded by the next timestamped log record and cannot
    suppress a line explicitly marked ERROR/FATAL.
    """

    if not in_version_check or TIMESTAMP_LINE.match(text):
        return False
    return not ERROR.search(text) and bool(VERSION_CHECK_CONTINUATION.match(text))


def classify(lines: Iterable[str]) -> tuple[list[Finding], Counter[str], int]:
    findings: list[Finding] = []
    allowed = Counter()
    done_count = 0
    in_version_check = False

    for line_number, raw in enumerate(lines, 1):
        text = normalise_line(raw)
        if not text:
            continue

        if DONE.search(text):
            done_count += 1

        if TIMESTAMP_LINE.match(text):
            in_version_check = False

        allowed_label = allowed_warning(text)
        if allowed_label is not None:
            allowed[allowed_label] += 1
            in_version_check = allowed_label == "external version-check"
            continue
        if is_version_check_continuation(text, in_version_check):
            allowed["external version-check continuation"] += 1
            continue
        in_version_check = False

        if any(pattern.search(text) for pattern in KUBEJS_ERROR_PATTERNS):
            findings.append(Finding("KubeJS error", line_number, text))
        elif any(pattern.search(text) for pattern in DATA_PARSE_PATTERNS):
            findings.append(Finding("data parse error", line_number, text))
        elif ERROR.search(text):
            findings.append(Finding("hard error", line_number, text))
        elif re.search(r"\b(?:Exception|Error|NoSuchMethodError|LinkageError)\b", text):
            findings.append(Finding("hard error", line_number, text))
        elif WARNING.search(text):
            findings.append(Finding("unexpected warning", line_number, text))

    return findings, allowed, done_count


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

    ordered = sorted(grouped.items())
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
            "the category counts above still include them",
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
        findings, allowed, done_count = classify(handle)
    finally:
        if handle is not sys.stdin:
            handle.close()

    finding_counts = Counter(finding.category for finding in findings)
    print(
        f"done_markers={done_count} allowed_warning_lines={sum(allowed.values())} "
        f"findings={len(findings)}"
    )
    for category, count in sorted(finding_counts.items()):
        print(f"findings[{category}]={count}")
    for label, count in sorted(allowed.items()):
        print(f"allowed[{label}]={count}")
    if done_count == 0:
        print("missing required DedicatedServer Done marker", file=sys.stderr)
    print_findings(findings, args.max_locations, args.max_groups)
    return 1 if done_count == 0 or findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
