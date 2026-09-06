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
    """Prevent optional projects or a recommended itinerary becoming permits."""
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

    railway = {name for name in quests if name.startswith("freight_network.")}
    refinements = railway | {
        "steel_and_power.works_online", "steel_and_power.improved_steel",
        "factory_network.channels", "factory_network.autocrafting",
        "factory_network.shared_orders", "nuclear_operations.turbine",
        "nuclear_operations.nuclear_online", "space_expedition.fuel_reserve",
    }
    assert available("space_expedition.rocket", refinements), "optional industrial project gates rocket"
    assert available("manual_metallurgy.cast_create_entry_iron", {
        "manual_metallurgy.cast_first_bronze", "manual_metallurgy.hammer_iron_to_dust",
    }), "bronze or hammer gates raw-iron casting"
    assert available("steel_and_power.blast_furnace", {"steel_and_power.coke_oven"}), "coke gates legal charcoal steel"
    assert available("space_expedition.airframe", {"nuclear_operations.plutonium", "digital_chemistry.processor_workshop"}), "nose materials gate independent fin production"
    assert available("digital_chemistry.machine_platform", {"digital_chemistry.infusion"}), "infusion gates a casing recipe that does not consume infused alloy"
    assert available("digital_chemistry.advanced_controls", {"digital_chemistry.machine_platform"}), "optional processing equipment gates circuit bootstrap"
    assert available("nuclear_operations.fissile_fuel", {"polymer_chemistry.water_and_gases"}), "oxygen production gates the direct sulfur-to-acid route"
    assert available("create_ore_beneficiation.wash_crushed_ore", {
        "create_ore_beneficiation.build_mechanical_press", "create_ore_beneficiation.build_millstone",
        "create_ore_beneficiation.build_water_wheel",
    }), "specific equipment gates legal plate/crushing/power alternatives"
    destinations = ["planetary_logistics.moon", *[f"planetary_logistics.{planet}" for planet in ("mars", "venus", "mercury")]]
    stays_and_returns = {name for name in quests if name.startswith(("space_expedition.", "planetary_logistics."))
                         and name.endswith(("_materials", "_return", "_depot", "desh_tank", ".home"))}
    for destination in destinations:
        assert available(destination, (set(destinations) - {destination}) | stays_and_returns | refinements), f"itinerary gates {destination}"
    assert available("planetary_logistics.moon_return", stays_and_returns - {"planetary_logistics.moon_return"}), "base or upgrade gates lunar return"
    home = quests["planetary_logistics.home"]
    assert home.get("fields", {}).get("dependency_requirement") == "one_completed", "homecoming must accept any visited world"
    assert set(parents("planetary_logistics.home")) == set(destinations), "homecoming must require a prior off-world visit"
    for destination in destinations:
        assert available("planetary_logistics.home", set(destinations) - {destination}), f"homecoming rejects {destination} alone"
        assert available("planetary_logistics.supply_cycle", (set(destinations) - {destination}) | stays_and_returns), f"outpost supply requires an itinerary or return after {destination}"
    optional = {name for name, quest in quests.items() if quest.get("optional", False)}
    assert available("space_expedition.rocket", optional | railway), "optional project gates rocket"
    assert available("digital_chemistry.advanced_controls", {
        "digital_chemistry.reinforced_alloy", "digital_chemistry.atomic_alloy",
        "digital_chemistry.enrichment_savings",
    }), "alloy checklist gates direct circuit infusion"
    assert available("factory_network.network_power", {"factory_network.fluix"}), "fluix gates the metal-and-quartz-glass energy acceptor"
    assert available("factory_network.cpu", {"digital_chemistry.engineering_processor"}), "engineering processor gates the 1k crafting CPU"
    return 25


def validate(pack: Path, runtime: Path | None, graph: Path | None) -> dict:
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
                    # Explain the detection boundary once in onboarding; each
                    # check must still identify its own manual test or reading.
                    assert task.get("title", {}).get("en_us", "").startswith(("Confirm:", "Read:")), q["key"]
                    assert task.get("title", {}).get("ko_kr", "").startswith(("직접 확인:", "읽음:")), q["key"]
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
            "metallurgic_infuser": ("mekanism:metallurgic_infuser", {"item:immersiveengineering:heavy_engineering": 1, "item:create:brass_casing": 1}),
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
        for identifier in [
            "alltheores:arcfurnace/steel/ingot", "ae2:network/blocks/inscribers",
            "mekanism:metallurgic_infuser", "mekanism:steel_casing",
            "stellaris:misc/rocket_nose_cone", "stellaris:misc/rocket_engine", "stellaris:misc/rocket_fin",
        ]:
            assert identifier not in processes, f"shortcut remains: {identifier}"
        for identifier in [
            "immersiveengineering:blastfurnace/steel", "immersiveengineering:arcfurnace/steel",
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
    return {"campaign_quests": semantic_count, "explained_dependencies": len(actual_edges), "player_route_checks": route_checks, "external_references": sum(len(m.external_quests) for m in models.values()), "runtime_resource_checks": resource_checks, "runtime_recipe_handoffs": recipe_checks}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--graph", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.pack, args.runtime, args.graph), indent=2))
