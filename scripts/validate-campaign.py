#!/usr/bin/env python3
"""Validate campaign semantics and optionally exact runtime resources/recipes.

Large runtime inputs remain outside Git. The ordinary content validator proves
SNBT compilation and global graph integrity; this checks authored intent,
cross-chapter identity, legitimate player routes and physical recipe handoffs.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location(
    "campaign_quest_tool",
    ROOT / ".agents/skills/develop-modpack-quests/scripts/quest_tool.py",
)
assert spec and spec.loader
qt = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = qt
spec.loader.exec_module(qt)


def validate_player_routes(authored: dict) -> int:
    """Protect real alternatives; these scenarios are not a preferred itinerary."""
    quests = {
        f"{chapter}.{quest['key']}": quest
        for chapter, doc in authored.items()
        for quest in doc["chapter"]["quests"]
    }

    def parents(name):
        chapter = name.split(".")[0]
        return [edge["quest"] if "." in edge["quest"] else f"{chapter}.{edge['quest']}"
                for edge in quests[name].get("dependencies", [])]

    def available(name, excluded):
        if name in excluded:
            return False
        requirements = parents(name)
        if not requirements:
            return True
        result = [available(parent, excluded) for parent in requirements]
        mode = quests[name].get("fields", {}).get("dependency_requirement", "all_completed")
        return any(result) if mode == "one_completed" else all(result)

    iron_dust_requirements = {
        name for name, quest in quests.items()
        if any(
            task.get("type") == "item"
            and not task.get("fields", {}).get("optional", False)
            and task.get("fields", {}).get("item", {}).get("id") == "alltheores:iron_dust"
            for task in quest.get("tasks", [])
        )
    }
    cases = [
        ("steel_and_power.redstone_acid", {"steel_and_power.grid_load", "steel_and_power.wire", "steel_and_power.buffer"}, "prepare storage electrolyte before powered machinery"),
        ("digital_chemistry.infuser", {"power_grid.power_budget", "steel_and_power.preheater", "power_grid.squeezer", "power_grid.crusher"}, "single-load grid opens infusion without expansion machinery"),
        ("manual_metallurgy.cast_create_entry_iron", {"manual_metallurgy.make_bronze_pickaxe"} | iron_dust_requirements, "raw iron without bronze or mandatory iron dust"),
        ("manual_metallurgy.make_bronze_pickaxe", {"manual_metallurgy.cast_create_entry_iron"}, "bronze mining tool without an artificial first-iron gate"),
        ("steel_and_power.blast_furnace", {"steel_and_power.coke_oven"}, "charcoal steel"),
        ("digital_chemistry.processor_workshop", {"steel_and_power.preheater", "steel_and_power.improved_steel"}, "processor workshop without furnace upgrades"),
        ("digital_chemistry.processor_workshop", {"power_grid.power_budget"}, "first printing before the two-load recovery exercise"),
        ("digital_chemistry.infuser", {"steel_and_power.preheater", "steel_and_power.improved_steel"}, "infuser without furnace upgrades"),
        ("space_expedition.airframe", {"nuclear_operations.plutonium", "digital_chemistry.processor_workshop"}, "independent wing production"),
        ("digital_chemistry.machine_platform", {"digital_chemistry.infusion"}, "casing without infused alloy"),
        ("digital_chemistry.advanced_controls", {"digital_chemistry.machine_platform", "digital_chemistry.atomic_alloy", "digital_chemistry.enrichment_savings"}, "direct circuit infusion bootstrap"),
        ("nuclear_operations.fissile_fuel", {"polymer_chemistry.water_and_gases", "nuclear_operations.acid_line"}, "direct sulfur supply"),
        ("create_ore_beneficiation.wash_crushed_ore", {"create_ore_beneficiation.build_mechanical_press"}, "hammered sheets for the washing fan"),
        ("factory_network.network_power", {"factory_network.fluix"}, "acceptor without fluix"),
        ("factory_network.cpu", {"digital_chemistry.engineering_processor"}, "1k CPU without engineering processor"),
        ("factory_network.return_path", {"factory_network.autocrafting"}, "external processing without a molecular assembler"),
        ("factory_network.processor_patterns", {"factory_network.autocrafting", "factory_network.return_path"}, "processor orders without chest or plate practice"),
        ("freight_network.commission_train", {"freight_network.mainline"}, "rolling stock before a finished mainline"),
        ("space_expedition.fuel_reserve", {"space_expedition.diesel_outlet"}, "independent refinery outputs"),
        ("digital_chemistry.printed_silicon", {"digital_chemistry.silicon"}, "alternate silicon supply"),
        ("planetary_logistics.outpost_refuel", {"planetary_logistics.outpost_power", "planetary_logistics.home"}, "portable refuelling without a powered outpost"),
    ]
    optional = {name for name, quest in quests.items() if quest.get("optional", False)}
    # An individually skippable quest can still be one member of a required
    # OR choice. Keep those alternatives (and their prerequisites) available
    # when proving that the main campaign works without optional investments.
    required_choice_nodes = set()
    pending = [
        parent
        for name, quest in quests.items()
        if not quest.get("optional", False)
        and quest.get("fields", {}).get("dependency_requirement") == "one_completed"
        for parent in parents(name)
    ]
    while pending:
        name = pending.pop()
        if name in required_choice_nodes:
            continue
        required_choice_nodes.add(name)
        pending.extend(parents(name))
    optional_investments = optional - required_choice_nodes
    railway = {name for name in quests if name.startswith("freight_network.")}
    assert railway <= optional, "railway projects must remain optional"
    destinations = [f"planetary_logistics.{planet}" for planet in ("moon", "mars", "venus", "mercury")]
    cases.append(("space_expedition.rocket", optional_investments | railway, "rocket without optional investments"))
    for destination in destinations:
        cases.append((destination, (set(destinations) - {destination}) | optional_investments | railway, "independent arrival: " + destination))
        for target in ("planetary_logistics.home", "planetary_logistics.outpost_refuel", "planetary_logistics.habitat"):
            exclusions = (set(destinations) - {destination}) | railway
            if target != "planetary_logistics.home":
                exclusions.add("planetary_logistics.home")
            cases.append((target, exclusions, "choice after " + destination))
    for target, excluded, description in cases:
        assert available(target, excluded), f"blocked legal route: {description}"
    assert quests["power_grid.power_budget"].get("optional", False), "two-load trial must remain optional"
    for foundation in ("grid_load", "buffer"):
        assert not available("digital_chemistry.infuser", {"steel_and_power." + foundation}), f"infusion missing electrical foundation: {foundation}"
    home = quests["planetary_logistics.home"]
    assert home.get("fields", {}).get("dependency_requirement") == "one_completed"
    assert set(parents("planetary_logistics.home")) == set(destinations)
    assert not available("planetary_logistics.home", set(destinations)), "homecoming completes before departure"
    # The user-approved Twilight tour reaches all three bosses transitively.
    # Possession tasks remain proxies; this checks the guidance graph only.
    for boss in ("defeat_hydra", "defeat_ur_ghast", "defeat_snow_queen"):
        assert not available("twilight_expedition.find_giants", {"twilight_expedition." + boss}), f"Highlands missing branch: {boss}"
    assert available("twilight_expedition.find_giants", set()), "Highlands merge is unreachable"
    return len(cases) + 10

def validate(pack: Path, runtime: Path | None, graph: Path | None, mods: Path | None = None) -> dict:
    sources = pack / "sources/ftbquests"
    authored = {
        p.stem: yaml.safe_load(p.read_text())
        for p in sorted((sources / "chapters").glob("*.yaml"))
    }
    models = {key: qt.AuthoringSpec.model_validate(doc) for key, doc in authored.items()}
    ids = {
        f"{chapter}.{quest.key}": quest.id
        or qt.stable_id(model.namespace, "quest", f"{chapter}.{quest.key}")
        for chapter, model in models.items()
        for quest in model.chapter.quests
    }
    semantic_count = 0
    for p in sorted((sources / "campaign-designs").glob("*.yaml")):
        design = yaml.safe_load(p.read_text())
        chapter = design["chapter"]
        document = authored[chapter]
        implementation = {q["key"]: q for q in document["chapter"]["quests"]}
        assert set(implementation) == {q["key"] for q in design["quests"]}, p
        assert design["external_quests"] == document.get("external_quests", {}), p
        for q in design["quests"]:
            actual = implementation[q["key"]]
            assert q["prerequisites"] == [d["quest"] for d in actual.get("dependencies", [])], q["key"]
            assert q["optional"] == actual.get("optional", False), q["key"]
            assert q["goal"] == actual["description"]["en_us"][0], q["key"]
            assert all(q[field] for field in ("goal", "purpose", "proof", "reward_role")), q["key"]
            for task in actual["tasks"]:
                if task["type"] == "checkmark":
                    # Onboarding explains the detection boundary once. A
                    # visible checkmark title should name the observed state
                    # naturally instead of repeating a QA-style prefix.
                    assert task.get("title", {}).get("en_us", "").strip(), q["key"]
                    assert task.get("title", {}).get("ko_kr", "").strip(), q["key"]
        semantic_count += len(implementation)
    for chapter, model in models.items():
        for name, identifier in model.external_quests.items():
            assert ids.get(name) == identifier, f"{chapter}: external ID drift: {name}"
        for link in model.chapter.quest_links:
            assert link.quest in model.external_quests or any(q.key == link.quest for q in model.chapter.quests), f"{chapter}: undeclared quest link"
    briefing = authored["campaign_briefing"]["chapter"]["quests"][0]
    assert "cannot automatically verify" in " ".join(briefing["description"]["en_us"])

    # Arrival locations are independent; only return tasks need prior travel.
    destinations = {"stellaris:moon", "stellaris:mars", "stellaris:venus", "stellaris:mercury"}
    dimension_tasks = [(chapter, q, t) for chapter, doc in authored.items()
                       if chapter not in {"twilight_expedition", "bounty_hunter"}
                       for q in doc["chapter"]["quests"] for t in q["tasks"]
                       if t["type"] == "dimension"]
    assert {t["fields"]["dimension"] for _, _, t in dimension_tasks} == destinations | {"minecraft:overworld"}
    for chapter, quest, task in dimension_tasks:
        if task["fields"]["dimension"] == "minecraft:overworld":
            assert quest["fields"]["progression_mode"] == "linear", (chapter, quest["key"])

    route_checks = validate_player_routes(authored)
    reasons = yaml.safe_load((sources / "dependency-evidence.yaml").read_text())["dependencies"]
    actual_edges = {
        (f"{chapter}.{quest['key']}", edge["quest"])
        for chapter, doc in authored.items() if chapter not in {"twilight_expedition", "bounty_hunter"}
        for quest in doc["chapter"]["quests"] for edge in quest.get("dependencies", [])
    }
    recorded_edges = {(child, parent) for child, entries in reasons.items() for parent, reason in entries.items() if reason.strip()}
    assert actual_edges == recorded_edges, "dependency reasons must cover exactly the implemented main graph"

    # Formed IE multiblocks exist in the registry but are not inventory goals.
    # Exact IE advancements observe forming these structures with the hammer.
    formed_only = {"immersiveengineering:" + name for name in (
        "squeezer", "fermenter", "diesel_generator", "metal_press", "refinery")}
    for chapter, doc in authored.items():
        if chapter in {"twilight_expedition", "bounty_hunter"}:
            continue
        for quest in doc["chapter"]["quests"]:
            for task in quest["tasks"]:
                reference = task.get("fields", {}).get("item", {})
                assert not (task["type"] == "item" and isinstance(reference, dict)
                            and reference.get("id") in formed_only), f"unobtainable formed multiblock item task: {chapter}.{quest['key']}"

    advancement_checks = 0
    if mods:
        advancements = set()
        archives = [*mods.glob("*.jar"),
                    *mods.parent.glob("libraries/net/minecraft/server/**/*-extra.jar")]
        for jar in archives:
            with zipfile.ZipFile(jar) as archive:
                advancements.update(name for name in archive.namelist()
                                    if name.startswith("data/") and "/advancement/" in name and name.endswith(".json"))
        advancements.update(str(path.relative_to(pack / "kubejs"))
                            for path in (pack / "kubejs/data").glob("*/advancement/**/*.json"))
        for chapter, doc in authored.items():
            for quest in doc["chapter"]["quests"]:
                for task in quest["tasks"]:
                    if task["type"] == "advancement":
                        namespace, path = task["fields"]["advancement"].split(":", 1)
                        assert f"data/{namespace}/advancement/{path}.json" in advancements, f"unknown advancement: {chapter}.{quest['key']}"
                        advancement_checks += 1

    resource_checks = 0
    if runtime:
        registry = json.loads((runtime / "registries/item.json").read_text())
        for chapter, model in models.items():
            if not (sources / "campaign-designs" / f"{chapter}.yaml").exists():
                continue
            for quest in model.chapter.quests:
                references = [quest.icon]
                references += [t.fields.get("item") for t in [*quest.tasks, *quest.rewards] if t.type == "item"]
                for item in references:
                    if isinstance(item, dict):
                        assert item["id"] in registry, f"{chapter}.{quest.key}: unknown item {item}"
                        resource_checks += 1

    recipe_checks = 0
    if graph:
        data = json.loads(graph.read_text())
        processes = {p["id"]: p for p in data["processes"]}
        required = {
            "inscriber": ("ae2:inscriber", {"item:create:electron_tube": 1, "tag:c:ingots/steel": 4}),
            "metallurgic_infuser": ("mekanism:metallurgic_infuser", {"item:immersiveengineering:heavy_engineering": 1, "item:immersiveengineering:capacitor_lv": 1, "item:create:brass_casing": 1}),
            "steel_casing": ("mekanism:steel_casing", {"item:ae2:calculation_processor": 2, "item:immersiveengineering:component_steel": 4}),
            "rocket_nose_cone": ("stellaris:rocket_nose_cone", {"item:mekanism:pellet_plutonium": 1, "item:ae2:engineering_processor": 1}),
            "rocket_engine": ("stellaris:rocket_engine", {"item:mekanism:hdpe_sheet": 1, "item:mekanism:ultimate_control_circuit": 2}),
            "rocket_fin": ("stellaris:rocket_fin", {"tag:c:plates/steel": 4}),
        }
        for name, (output, inputs) in required.items():
            p = processes[f"kubejs:campaign/{name}"]
            assert p["out"].get(f"item:{output}") == 1, name
            assert all(p["in"].get(k) == v for k, v in inputs.items()), (name, p)
            producers = [p["id"] for p in processes.values() if f"item:{output}" in p.get("out", {}) and p.get("processKind") == "production"]
            assert producers == [f"kubejs:campaign/{name}"], (name, producers)
            recipe_checks += 1
        bootstrap_gates = {
            "electrum_amulet": ("createaddition:electrum_amulet", 1, {
                "item:mekanism:alloy_infused": 1, "tag:c:ingots/electrum": 2,
                "tag:c:dusts/diamond": 1, "tag:c:wires/electrum": 3, "tag:c:plates/zinc": 1,
            }),
            "heat_generator": ("mekanismgenerators:heat_generator", 1, {"item:mekanism:alloy_infused": 1}),
            "basic_universal_cable": ("mekanism:basic_universal_cable", 8, {"item:mekanism:alloy_infused": 1}),
            "alternator": ("createaddition:alternator", 1, {"item:mekanism:alloy_infused": 1}),
            "createaddition_connector": ("createaddition:connector", 3, {"item:mekanism:alloy_infused": 1}),
            "createaddition_large_connector": ("createaddition:large_connector", 2, {"item:mekanism:alloy_infused": 2}),
            "stellaris_coal_generator": ("stellaris:coal_generator", 1, {"item:mekanism:basic_control_circuit": 1}),
            "stellaris_radioactive_generator": ("stellaris:radioactive_generator", 1, {"item:mekanism:basic_control_circuit": 1}),
            "stellaris_solar_panel": ("stellaris:solar_panel", 1, {"item:mekanism:basic_control_circuit": 1}),
        }
        for name, (output, count, inputs) in bootstrap_gates.items():
            p = processes[f"kubejs:campaign/{name}"]
            assert p["out"].get(f"item:{output}") == count, (name, p)
            assert all(p["in"].get(k) == v for k, v in inputs.items()), (name, p)
            producers = [p["id"] for p in processes.values() if f"item:{output}" in p.get("out", {}) and p.get("processKind") == "production"]
            assert producers == [f"kubejs:campaign/{name}"], (name, producers)
            recipe_checks += 1
        for identifier in [
            "alltheores:arcfurnace/steel/ingot", "ae2:network/blocks/inscribers",
            "mekanism:metallurgic_infuser", "mekanism:steel_casing",
            "mekanism:energy_conversion/redstone", "mekanism:energy_conversion/redstone_block",
            "createaddition:crafting/electrum_amulet",
            "mekanismgenerators:generator/heat", "mekanism:transmitter/universal_cable/basic",
            "createaddition:mechanical_crafting/alternator", "createaddition:crafting/connector",
            "createaddition:crafting/large_connector", "stellaris:misc/coal_generator",
            "stellaris:misc/radioactive_generator", "stellaris:misc/solar_panel",
            "stellaris:misc/rocket_nose_cone", "stellaris:misc/rocket_engine", "stellaris:misc/rocket_fin",
        ]:
            assert identifier not in processes, f"shortcut remains: {identifier}"
        for identifier in [
            "immersiveengineering:blastfurnace/steel", "immersiveengineering:arcfurnace/steel",
            "mekanism:metallurgic_infusing/alloy/infused",
            "createaddition:crafting/capacitor_1", "createaddition:crafting/capacitor_2",
            "stellaris:rocket", "stellaris:fuel_refining", "stellaris:water_separation",
            "mekanism:processing/lategame/plutonium_pellet/from_reaction",
        ]:
            assert identifier in processes, f"required default route lost: {identifier}"
        for name in ("ender_chest", "ender_tank", "ender_pouch"):
            p = processes[f"enderstorage:{name}"]
            assert p["in"].get("item:mekanism:teleportation_core") == 1, p
            assert "tag:c:ender_pearls" not in p["in"], p
            assert p["type"] == "enderstorage:create_recipe", p
            recipe_checks += 1
        # The workbench leaves these serializers opaque. Check the actual
        # exported fields instead of pretending their predicate nodes are I/O.
        rocket = processes["stellaris:rocket"]["requirements"]["serializerFields"]
        parts = Counter(
            next(iter(ingredient.items())) for ingredient in rocket["ingredients"]
        )
        assert parts == {("item", "stellaris:rocket_nose_cone"): 1,
                         ("tag", "c:ingots/steel"): 8,
                         ("item", "stellaris:rocket_fin"): 4,
                         ("item", "stellaris:rocket_engine"): 1}, parts
        assert rocket["output"] == {"id": "stellaris:rocket", "count": 1}, rocket
        refinery = processes["stellaris:fuel_refining"]["requirements"]["serializerFields"]
        separator = processes["stellaris:water_separation"]["requirements"]["serializerFields"]
        for field, identifier, amount in [("ingredient", "stellaris:oil", 10),
                                          ("fuel", "stellaris:fuel", 5),
                                          ("diesel", "stellaris:diesel", 5)]:
            assert refinery[field]["id"] == identifier and refinery[field]["amount"] == amount
        assert separator["ingredient"]["id"] == "minecraft:water"
        assert separator["ingredient"]["amount"] == 5
        assert {r["id"]: r["amount"] for r in separator["results"]} == {
            "stellaris:hydrogen": 10, "stellaris:oxygen": 5}
    return {"campaign_quests": semantic_count, "explained_dependencies": len(actual_edges), "player_route_checks": route_checks, "external_references": sum(len(m.external_quests) for m in models.values()), "runtime_resource_checks": resource_checks, "advancement_resource_checks": advancement_checks, "runtime_recipe_handoffs": recipe_checks}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--graph", type=Path)
    parser.add_argument("--mods", type=Path, help="exact installed JAR directory for advancement references")
    args = parser.parse_args()
    print(json.dumps(validate(args.pack, args.runtime, args.graph, args.mods), indent=2))
