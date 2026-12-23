"""Validate the authored early-metallurgy reference."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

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
