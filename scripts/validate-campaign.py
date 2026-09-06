#!/usr/bin/env python3
"""Validate campaign semantics and optionally exact runtime resources/recipes.

Large runtime inputs remain outside Git. The ordinary content validator proves
SNBT compilation and global graph integrity; this checks authored intent,
cross-chapter identity, arrival order and the physical recipe handoffs.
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

    # A locked return must not complete merely because the player starts on Earth.
    for chapter, expected in {
        "space_expedition": ["stellaris:moon", "minecraft:overworld"],
        "planetary_logistics": ["stellaris:mars", "stellaris:venus", "stellaris:mercury", "minecraft:overworld"],
    }.items():
        document = authored[chapter]["chapter"]
        assert document["fields"]["progression_mode"] == "linear", chapter
        arrivals = [t["fields"]["dimension"] for q in document["quests"] for t in q["tasks"] if t["type"] == "dimension"]
        assert arrivals == expected, chapter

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
    return {"campaign_quests": semantic_count, "external_references": sum(len(m.external_quests) for m in models.values()), "runtime_resource_checks": resource_checks, "runtime_recipe_handoffs": recipe_checks}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--graph", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.pack, args.runtime, args.graph), indent=2))
