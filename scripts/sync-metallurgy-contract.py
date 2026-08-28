#!/usr/bin/env python3
"""Validate the metallurgy contract and render its fixed Markdown reference."""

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
STAGE_ORDER = ("furnace", "foundry", "bronze", "create")
PRIMARY_METALS = ("copper", "tin", "lead", "iron", "gold", "silver", "zinc")
FUTURE_METALS = ("nickel", "aluminum", "osmium", "uranium", "platinum", "iridium")
ALLOY_BOUNDARIES = ("brass", "steel", "electrum", "constantan")
FURNACE_METALS = {"copper", "tin", "lead"}
ATO_HAMMER_METALS = (
    "aluminum",
    "copper",
    "gold",
    "iridium",
    "iron",
    "lead",
    "nickel",
    "osmium",
    "platinum",
    "silver",
    "tin",
    "uranium",
    "zinc",
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Stage(StrictModel):
    id: str
    name: str
    input: str
    process: str
    output: str
    capability: str


class PrimaryMetal(StrictModel):
    id: str
    name: str
    furnace: Literal["implemented", "removed"]
    foundry: Literal["implemented"]
    create: Literal["implemented"]
    first_stage: str


class FoundryProcess(StrictModel):
    minimum_temperature: int = Field(gt=0)
    millibuckets_per_ingot: int = Field(gt=0)
    raw_material_mb: int = Field(gt=0)
    crushed_raw_mb: int = Field(gt=0)
    dust_mb: int = Field(gt=0)
    ore_blocks: Literal["removed"]
    raw_storage_blocks: Literal["removed"]


class OreHammerRoute(StrictModel):
    source: str
    metals: list[str]
    ie_duplicates_removed: list[str]
    input: str
    output: str
    foundry_equivalent: str
    status: str


class ExistingRoutes(StrictModel):
    ore_hammer: OreHammerRoute


class FutureMetal(StrictModel):
    id: str
    name: str
    first_stage: str


class BronzeProcess(StrictModel):
    status: Literal["implemented"]
    copper_ingots: int = Field(gt=0)
    tin_ingots: int = Field(gt=0)
    millibuckets_per_ingot: int = Field(gt=0)
    molten_bronze: int = Field(gt=0)
    bronze_ingots: int = Field(gt=0)
    consumed_molds: int = Field(gt=0)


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


class AlloyBoundary(StrictModel):
    id: str
    name: str
    first_stage: str


class Contract(StrictModel):
    schema_version: Literal[4] = Field(alias="schema")
    contract: Literal["basic-metallurgy"]
    title: str
    status: str
    scope: str
    stages: list[Stage]
    primary_metals: list[PrimaryMetal]
    foundry: FoundryProcess
    existing_routes: ExistingRoutes
    future_metals: list[FutureMetal]
    bronze: BronzeProcess
    create: CreateProcess
    entry_costs: list[EntryCost]
    alloy_boundaries: list[AlloyBoundary]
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
    if tuple(stage.id for stage in contract.stages) != STAGE_ORDER:
        errors.append("stages must use the fixed player-flow order")
    if tuple(metal.id for metal in contract.primary_metals) != PRIMARY_METALS:
        errors.append("primary metal coverage or order is invalid")
    if tuple(metal.id for metal in contract.future_metals) != FUTURE_METALS:
        errors.append("future metal coverage or order is invalid")
    if tuple(alloy.id for alloy in contract.alloy_boundaries) != ALLOY_BOUNDARIES:
        errors.append("alloy boundary coverage or order is invalid")
    ore_hammer = contract.existing_routes.ore_hammer
    if tuple(ore_hammer.metals) != ATO_HAMMER_METALS:
        errors.append("ATO ore hammer metal coverage or order is invalid")
    if tuple(ore_hammer.ie_duplicates_removed) != PRIMARY_METALS:
        errors.append("IE ore hammer duplicate removals must match the primary metals")

    furnace = {
        metal.id for metal in contract.primary_metals if metal.furnace == "implemented"
    }
    if furnace != FURNACE_METALS:
        errors.append(f"furnace metals must be {sorted(FURNACE_METALS)}")
    if any(metal.foundry != "implemented" for metal in contract.primary_metals):
        errors.append("all primary metals must support the foundry")

    foundry = contract.foundry
    if not (
        foundry.raw_material_mb < foundry.crushed_raw_mb < foundry.dust_mb
    ):
        errors.append("foundry yield must increase from raw material to crushed raw to dust")
    if foundry.dust_mb != foundry.millibuckets_per_ingot:
        errors.append("one dust must yield exactly one ingot")
    if foundry.raw_material_mb * 2 != foundry.millibuckets_per_ingot:
        errors.append("raw material must yield exactly half an ingot")
    if foundry.crushed_raw_mb * 3 != foundry.millibuckets_per_ingot * 2:
        errors.append("crushed raw must yield exactly two thirds of an ingot")

    bronze = contract.bronze
    source_ingots = bronze.copper_ingots + bronze.tin_ingots
    source_fluid = source_ingots * bronze.millibuckets_per_ingot
    output_fluid = bronze.bronze_ingots * bronze.millibuckets_per_ingot
    if (bronze.copper_ingots, bronze.tin_ingots) != (3, 1):
        errors.append("bronze alloy ratio must be three copper to one tin")
    if bronze.molten_bronze != source_fluid or bronze.molten_bronze != output_fluid:
        errors.append("bronze fluid and ingot quantities must conserve material")
    if bronze.consumed_molds != bronze.bronze_ingots:
        errors.append("one disposable mold must be consumed per bronze ingot")

    millstone = contract.create.millstone_ticks
    crushing = contract.create.crushing_wheels_ticks
    for field in ("raw", "raw_block", "ore"):
        if getattr(millstone, field) != getattr(crushing, field) * 2:
            errors.append(f"Crushing Wheels must be twice as fast for {field}")

    if abs(contract.create.wash_bonus - (1 / 3)) > 1e-12:
        errors.append("wash_bonus must be exactly one third")
    primary_ids = set(PRIMARY_METALS)
    unknown_byproducts = set(contract.create.byproducts) - primary_ids
    if unknown_byproducts:
        errors.append(f"byproducts reference unknown metals: {sorted(unknown_byproducts)}")
    if not contract.acceptance:
        errors.append("acceptance must not be empty")
    if not contract.playtest:
        errors.append("playtest must not be empty")
    if errors:
        raise ValueError("; ".join(errors))


def number(value: float, places: int = 2) -> str:
    return f"{value:.{places}f}".rstrip("0").rstrip(".")


def percentage(value: float) -> str:
    return f"{number(value * 100)}%"


def furnace_cell(metal: PrimaryMetal) -> str:
    if metal.furnace == "implemented":
        return "원석 1 → 주괴 1 (1x)"
    return "레시피 제거"


def render(contract: Contract) -> str:
    metal_names = {
        metal.id: metal.name
        for metal in [*contract.primary_metals, *contract.future_metals]
    }
    lines = [
        "<!-- Generated by scripts/sync-metallurgy-contract.py. Do not edit. -->",
        "",
        f"# {contract.title}",
        "",
        "| 범위 | 상태 | 원본 |",
        "|---|---|---|",
        f"| {contract.scope} | {contract.status} | `sources/progression/metallurgy.yaml` |",
        "",
        "## 한눈에 보는 플레이 흐름",
        "",
        "| 단계 | 시작 재료 | 플레이 공정 | 결과 | 새 능력 |",
        "|---:|---|---|---|---|",
    ]
    for index, stage in enumerate(contract.stages, start=1):
        lines.append(
            f"| {index}. {stage.name} | {stage.input} | {stage.process} | "
            f"{stage.output} | {stage.capability} |"
        )

    lines.extend(
        [
            "",
            "## 제련소 입력",
            "",
            "| 입력 1개 | 용융 금속 | 주괴 환산 |",
            "|---|---:|---:|",
        ]
    )
    foundry = contract.foundry
    lines.extend(
        [
            f"| 원석 | {foundry.raw_material_mb} mB | {number(foundry.raw_material_mb / foundry.millibuckets_per_ingot)}x |",
            f"| 분쇄된 원석 | {foundry.crushed_raw_mb} mB | {number(foundry.crushed_raw_mb / foundry.millibuckets_per_ingot)}x |",
            f"| 가루 | {foundry.dust_mb} mB | {number(foundry.dust_mb / foundry.millibuckets_per_ingot)}x |",
            "",
            "## 핵심 금속 커버리지",
            "",
            "| 금속 | 화로·용광로 | 제련소 | Create 습식 선광 | 최초 생산 |",
            "|---|---|---|---|---|",
        ]
    )
    for metal in contract.primary_metals:
        lines.append(
            f"| {metal.name} | {furnace_cell(metal)} | 원석·분쇄된 원석·가루 | "
            f"평균 원석 1 → 주괴 1.33 (1.33x) | {metal.first_stage} |"
        )

    ore_hammer = contract.existing_routes.ore_hammer
    lines.extend(
        [
            "",
            "## 현재 유지 중인 일반 경로",
            "",
            "| 경로 | 적용 금속 | 입력 | 출력 | 제련소 환산 | 현재 정책 |",
            "|---|---|---|---|---|---|",
            f"| {ore_hammer.source} | {len(ore_hammer.metals)}종 | {ore_hammer.input} | {ore_hammer.output} | "
            f"{ore_hammer.foundry_equivalent} | {ore_hammer.status} |",
            "",
            f"**적용 금속:** {', '.join(metal_names[metal] for metal in ore_hammer.metals)}",
            "",
            f"**IE 중복 제거:** {', '.join(metal_names[metal] for metal in ore_hammer.ie_duplicates_removed)}",
        ]
    )

    bronze = contract.bronze
    copper_fluid = bronze.copper_ingots * bronze.millibuckets_per_ingot
    tin_fluid = bronze.tin_ingots * bronze.millibuckets_per_ingot
    lines.extend(
        [
            "",
            "## 청동 생산",
            "",
            "| 입력 | 제련소 공정 | 출력 |",
            "|---|---|---:|",
            f"| 구리 주괴 {bronze.copper_ingots} | 용융 | 녹은 구리 {copper_fluid} mB |",
            f"| 주석 주괴 {bronze.tin_ingots} | 용융 | 녹은 주석 {tin_fluid} mB |",
            f"| 녹은 구리 {copper_fluid} mB + 녹은 주석 {tin_fluid} mB | 3:1 합금 | 녹은 청동 {bronze.molten_bronze} mB |",
            f"| 녹은 청동 {bronze.molten_bronze} mB + 내화 점토 주괴 주형 {bronze.consumed_molds}개 | {bronze.millibuckets_per_ingot} mB씩 주조 | 청동 주괴 {bronze.bronze_ingots} |",
            "",
            f"**총변환:** 구리 원석 {bronze.copper_ingots} + 주석 원석 {bronze.tin_ingots} → 청동 주괴 {bronze.bronze_ingots} (1x)",
        ]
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
    for metal, byproduct in create.byproducts.items():
        lines.append(f"| {metal_names[metal]} | {byproduct} |")

    lines.extend(
        [
            "",
            "## 다음 시대 경계",
            "",
            "### 금속",
            "",
            "| 금속 | 최초 생산 단계 | 현재 문서의 의미 |",
            "|---|---|---|",
        ]
    )
    for metal in contract.future_metals:
        lines.append(f"| {metal.name} | {metal.first_stage} | 후속 단계에서 상세 설계 |")

    lines.extend(
        [
            "",
            "### 합금",
            "",
            "| 합금 | 최초 생산 단계 | 현재 문서의 의미 |",
            "|---|---|---|",
        ]
    )
    for alloy in contract.alloy_boundaries:
        lines.append(f"| {alloy.name} | {alloy.first_stage} | 후속 단계에서 상세 설계 |")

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

    lines.extend(["", "## 기계 검증", ""])
    lines.extend(f"- {item}" for item in contract.acceptance)
    lines.extend(["", "## 실제 플레이 검증", ""])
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
