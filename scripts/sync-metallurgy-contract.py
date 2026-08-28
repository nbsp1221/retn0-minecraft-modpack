#!/usr/bin/env python3
"""Validate the metallurgy contract and render its fixed Markdown view."""

from __future__ import annotations

import argparse
import difflib
import sys
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

sys.dont_write_bytecode = True


REPOSITORY = Path(__file__).resolve().parents[1]
DEFAULT_PACK = REPOSITORY / "stacks" / "1.21.1" / "pack"
DEFAULT_OUTPUT = REPOSITORY / ".internal" / "design" / "basic-metallurgy-contract.md"
PROCESS_ORDER = (
    "furnace",
    "manual",
    "create_millstone",
    "create_crushing",
    "immersive_engineering",
    "mekanism",
)
EXPECTED_FURNACE = {"copper", "tin", "lead"}
EXPECTED_MANUAL = {"iron", "gold", "silver", "zinc"}
EXPECTED_CREATE = EXPECTED_FURNACE | EXPECTED_MANUAL
EXPECTED_METALS = EXPECTED_CREATE | {
    "nickel",
    "aluminum",
    "osmium",
    "uranium",
    "platinum",
    "iridium",
}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Process(StrictModel):
    label: str
    route: str
    yield_: str = Field(alias="yield")
    outcome: str


class Metal(StrictModel):
    id: str
    name: str
    furnace: Literal["one_x", "blocked"]
    manual: Literal["hammer_foundry", "ie_crusher_foundry", "blocked"]
    create: Literal["wet_concentration", "blocked"]
    first_stage: str


class TickTimes(StrictModel):
    raw: int = Field(gt=0)
    raw_block: int = Field(gt=0)
    ore: int = Field(gt=0)


class CopperOre(StrictModel):
    guaranteed_crushed_raw: int = Field(gt=0)
    bonus_crushed_raw_chance: float = Field(gt=0, lt=1)


class CreateProcess(StrictModel):
    wash_bonus: float = Field(gt=0, lt=1)
    millstone_ticks: TickTimes
    crushing_wheels_ticks: TickTimes
    copper_ore: CopperOre
    byproducts: dict[str, str]


class EntryCost(StrictModel):
    facility: str
    cost: str


class Alloy(StrictModel):
    alloy: str
    first_facility: str
    foundry: Literal["허용", "불가"]


class Contract(StrictModel):
    schema_version: Literal[1] = Field(alias="schema")
    contract: Literal["basic-metallurgy"]
    title: str
    status: str
    scope: str
    processes: dict[str, Process]
    metals: list[Metal]
    create: CreateProcess
    entry_costs: list[EntryCost]
    alloys: list[Alloy]
    acceptance: list[str]
    playtest: list[str]


def load_contract(path: Path) -> Contract:
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"cannot read contract: {exc}") from exc
    try:
        contract = Contract.model_validate(document)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc
    validate_semantics(contract)
    return contract


def validate_semantics(contract: Contract) -> None:
    errors: list[str] = []
    if tuple(contract.processes) != PROCESS_ORDER:
        errors.append("processes must use the fixed order: " + ", ".join(PROCESS_ORDER))

    metal_ids = [metal.id for metal in contract.metals]
    if len(metal_ids) != len(set(metal_ids)):
        errors.append("metal IDs must be unique")
    if set(metal_ids) != EXPECTED_METALS:
        errors.append(f"metal coverage must be {sorted(EXPECTED_METALS)}")

    furnace = {metal.id for metal in contract.metals if metal.furnace == "one_x"}
    manual = {
        metal.id for metal in contract.metals if metal.manual == "hammer_foundry"
    }
    create = {
        metal.id for metal in contract.metals if metal.create == "wet_concentration"
    }
    if furnace != EXPECTED_FURNACE:
        errors.append(f"furnace metals must be {sorted(EXPECTED_FURNACE)}")
    if manual != EXPECTED_MANUAL:
        errors.append(f"manual metals must be {sorted(EXPECTED_MANUAL)}")
    if create != EXPECTED_CREATE:
        errors.append(f"Create metals must be {sorted(EXPECTED_CREATE)}")
    unknown_byproducts = set(contract.create.byproducts) - set(metal_ids)
    if unknown_byproducts:
        errors.append(f"byproducts reference unknown metals: {sorted(unknown_byproducts)}")

    millstone = contract.create.millstone_ticks
    crushing = contract.create.crushing_wheels_ticks
    for field in ("raw", "raw_block", "ore"):
        if getattr(millstone, field) != getattr(crushing, field) * 2:
            errors.append(f"Crushing Wheels must be twice as fast for {field}")

    if abs(contract.create.wash_bonus - (1 / 3)) > 1e-12:
        errors.append("wash_bonus must be exactly one third")
    if not contract.acceptance:
        errors.append("acceptance must not be empty")
    if not contract.playtest:
        errors.append("playtest must not be empty")
    if errors:
        raise ValueError("; ".join(errors))


def metal_cell(kind: str, metal: Metal) -> str:
    value = getattr(metal, kind)
    cells = {
        ("furnace", "one_x"): "원석 1 → 주괴 1 (1x)",
        ("furnace", "blocked"): "불가",
        ("manual", "hammer_foundry"): "원석 1 → 가루 1 → 주괴 1 (1x)",
        ("manual", "ie_crusher_foundry"): "IE 분쇄기 가루 1 → 주괴 1 (1x)",
        ("manual", "blocked"): "불가",
        ("create", "wet_concentration"): "평균 원석 1 → 주괴 1.33 (1.33x)",
        ("create", "blocked"): "불가",
    }
    return cells[(kind, value)]


def number(value: float, places: int = 2) -> str:
    return f"{value:.{places}f}".rstrip("0").rstrip(".")


def percentage(value: float) -> str:
    return f"{number(value * 100)}%"


def render(contract: Contract) -> str:
    lines = [
        "<!-- Generated by scripts/sync-metallurgy-contract.py. Do not edit. -->",
        "",
        f"# {contract.title}",
        "",
        "## 기준",
        "",
        "| 항목 | 값 |",
        "|---|---|",
        f"| 범위 | {contract.scope} |",
        f"| 상태 | {contract.status} |",
        "| 원본 | `sources/progression/metallurgy.yaml` |",
        "",
        "## 전체 진행",
        "",
        "| 단계 | 원료 → 주괴 공정 | 수율 | 새 능력 |",
        "|---|---|---:|---|",
    ]
    for process_id in PROCESS_ORDER:
        process = contract.processes[process_id]
        lines.append(
            f"| {process.label} | {process.route} | {process.yield_} | {process.outcome} |"
        )

    lines.extend(
        [
            "",
            "## 핵심 금속 커버리지",
            "",
            "| 금속 | 화로·용광로 | 수동 전처리 → 제련소 | Create → 제련소 | 최초 생산 단계 |",
            "|---|---|---|---|---|",
        ]
    )
    for metal in contract.metals:
        lines.append(
            f"| {metal.name} | {metal_cell('furnace', metal)} | "
            f"{metal_cell('manual', metal)} | {metal_cell('create', metal)} | "
            f"{metal.first_stage} |"
        )

    create = contract.create
    average_yield = 1 + create.wash_bonus
    raw_block_yield = 9 * average_yield
    copper_ore_yield = (
        create.copper_ore.guaranteed_crushed_raw
        + create.copper_ore.bonus_crushed_raw_chance
    ) * average_yield
    wash_bonus = percentage(create.wash_bonus)
    copper_bonus = percentage(create.copper_ore.bonus_crushed_raw_chance)
    lines.extend(
        [
            "",
            "## Create 습식 선광",
            "",
            "| 입력 | 맷돌 | 분쇄 휠 | 선풍기 세척 | 최종 기대 수율 |",
            "|---|---:|---:|---:|---:|",
            f"| 원석 1 | 분쇄된 원석 1 · {create.millstone_ticks.raw}틱 | 분쇄된 원석 1 · {create.crushing_wheels_ticks.raw}틱 | 가루 1 + 가루 {wash_bonus} | 평균 주괴 {number(average_yield)} ({number(average_yield)}x) |",
            f"| 원석 블록 1 | 분쇄된 원석 9 · {create.millstone_ticks.raw_block}틱 | 분쇄된 원석 9 · {create.crushing_wheels_ticks.raw_block}틱 | 각 분쇄된 원석에 동일 적용 | 평균 주괴 {number(raw_block_yield)} ({number(average_yield)}x) |",
            f"| 광석 1 | 분쇄된 원석 1 · {create.millstone_ticks.ore}틱 | 분쇄된 원석 1 · {create.crushing_wheels_ticks.ore}틱 | 각 분쇄된 원석에 동일 적용 | 평균 주괴 {number(average_yield)} ({number(average_yield)}x) |",
            f"| 구리 광석 1 | 분쇄된 원석 {create.copper_ore.guaranteed_crushed_raw} + {copper_bonus} | 동일 | 각 분쇄된 원석에 동일 적용 | 평균 주괴 {number(copper_ore_yield)} |",
            "",
            "## 부산물",
            "",
            "| 금속 | 선풍기 세척 부산물 |",
            "|---|---|",
        ]
    )
    metal_names = {metal.id: metal.name for metal in contract.metals}
    for metal, byproduct in create.byproducts.items():
        lines.append(f"| {metal_names[metal]} | {byproduct} |")

    lines.extend(
        [
            "",
            "## 진입 비용",
            "",
            "| 설비 | 핵심 금속 부담 |",
            "|---|---:|",
        ]
    )
    for entry in contract.entry_costs:
        lines.append(f"| {entry.facility} | {entry.cost} |")

    lines.extend(
        [
            "",
            "## 합금 경계",
            "",
            "| 합금 | 최초 생산 설비 | 제련소 신규 합금 |",
            "|---|---|---:|",
        ]
    )
    for alloy in contract.alloys:
        lines.append(
            f"| {alloy.alloy} | {alloy.first_facility} | {alloy.foundry} |"
        )

    lines.extend(["", "## 기계 검증 계약", ""])
    lines.extend(f"- {item}" for item in contract.acceptance)
    lines.extend(["", "## 실전 플레이 확인", ""])
    lines.extend(f"- {item}" for item in contract.playtest)
    return "\n".join(lines) + "\n"


def check_output(output: Path, expected: str, allow_missing: bool) -> int:
    if not output.exists():
        if allow_missing:
            print(f"contract=valid output=absent path={output}")
            return 0
        print(f"error: generated document is missing: {output}", file=sys.stderr)
        return 1
    actual = output.read_text(encoding="utf-8")
    if actual == expected:
        print(f"contract=valid output=current path={output}")
        return 0
    print(f"error: generated document is stale: {output}", file=sys.stderr)
    diff = difflib.unified_diff(
        actual.splitlines(),
        expected.splitlines(),
        fromfile=str(output),
        tofile="expected",
        lineterm="",
    )
    print("\n".join(diff), file=sys.stderr)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--allow-missing-output", action="store_true")
    args = parser.parse_args()

    source = args.pack / "sources" / "progression" / "metallurgy.yaml"
    try:
        contract = load_contract(source)
    except ValueError as exc:
        print(f"error: {source}: {exc}", file=sys.stderr)
        return 1
    expected = render(contract)
    if args.write:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(expected, encoding="utf-8")
        print(f"contract=valid output=written path={args.output}")
        return 0
    return check_output(args.output, expected, args.allow_missing_output)


if __name__ == "__main__":
    raise SystemExit(main())
