#!/usr/bin/env python3
"""Check quest data consistency, book routes and optional runtime evidence.

The route cases exercise quest credit. They cannot establish crafting access,
fidelity to a reference chapter or the quality of a player's experience.
"""

from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

import yaml

import quest_tool as qt

PROTECTED_CHAPTERS = {"bounty_hunter"}


def require(condition: bool, message: object) -> None:
    if not condition:
        raise ValueError(message)


def validate_player_routes(authored: dict) -> int:
    """Check reachability in the current quest book, including alternative branches."""
    quests = {
        f"{chapter}.{quest['key']}": quest
        for chapter, doc in authored.items()
        for quest in doc["chapter"]["quests"]
    }

    def parents(name):
        chapter = name.split(".")[0]
        return [edge["quest"] if "." in edge["quest"] else f"{chapter}.{edge['quest']}"
                for edge in quests[name].get("dependencies", [])]

    def available(name, excluded, path=frozenset()):
        # A cycle cannot prove its own prerequisite. Other OR branches can
        # still be reachable; the global graph check reports any cycle.
        if name in excluded or name in path:
            return False
        requirements = parents(name)
        if not requirements:
            return True
        result = (available(parent, excluded, path | {name}) for parent in requirements)
        mode = quests[name].get("fields", {}).get("dependency_requirement", "all_completed")
        return any(result) if mode == "one_completed" else all(result)

    iron_dust_requirements = {
        name for name, quest in quests.items()
        if any(
            task.get("type") == "item"
            and not task.get("fields", {}).get("optional_task", False)
            and task.get("fields", {}).get("item", {}).get("id") == "alltheores:iron_dust"
            for task in quest.get("tasks", [])
        )
    }
    cases = [
        ("manual_metallurgy.fire_clay", {"manual_metallurgy.build_furnace"}, "mix fire clay at the river"),
        ("manual_metallurgy.hot_foundry", {"manual_metallurgy.stamp_consumable_mold"}, "melt while a teammate stamps"),
        ("manual_metallurgy.stamp_consumable_mold", {"manual_metallurgy.hot_foundry"}, "stamp before heating"),
        ("manual_metallurgy.make_bronze_pickaxe", {"manual_metallurgy.hot_foundry"}, "bronze as the first melt"),
        ("create_ore_beneficiation.make_andesite_alloy", {"manual_metallurgy.cast_create_entry_iron", "alloy_workshop.mixer"}, "handmade alloy before iron"),
        ("create_ore_beneficiation.feed_line", {"create_ore_beneficiation.wash_crushed_ore"}, "feed the mill while building the fan"),
        ("steel_and_power.blast_furnace", {"create_ore_beneficiation.return_to_foundry", "alloy_workshop.alloy_supply"}, "steel from hand-cast iron"),
        ("steel_and_power.redstone_acid", {"steel_and_power.grid_load", "steel_and_power.wire", "steel_and_power.buffer"}, "prepare storage electrolyte before powered machinery"),
        ("digital_chemistry.infuser", {"power_grid.power_budget", "steel_and_power.preheater", "power_grid.squeezer", "power_grid.crusher"}, "single-load grid opens infusion without expansion machinery"),
        ("manual_metallurgy.cast_create_entry_iron", {"manual_metallurgy.make_bronze_pickaxe"} | iron_dust_requirements, "raw iron without bronze or mandatory iron dust"),
        ("manual_metallurgy.make_bronze_pickaxe", {"manual_metallurgy.cast_create_entry_iron"}, "bronze mining tool without an artificial first-iron gate"),
        ("steel_and_power.blast_furnace", {"steel_and_power.coke_oven"}, "charcoal steel"),
        ("digital_chemistry.processor_workshop", {"steel_and_power.preheater", "steel_and_power.improved_steel"}, "processor workshop without furnace upgrades"),
        ("digital_chemistry.processor_workshop", {"power_grid.power_budget"}, "first printing before the two-load recovery exercise"),
        ("digital_chemistry.infuser", {"steel_and_power.preheater", "steel_and_power.improved_steel"}, "infuser without furnace upgrades"),
        ("space_expedition.airframe", {"nuclear_operations.plutonium", "digital_chemistry.processor_workshop"}, "independent wing production"),
        ("steel_and_power.first_fin", {"nuclear_operations.plutonium", "digital_chemistry.processor_workshop"}, "first fin before electronics"),
        ("digital_chemistry.infuser", {"steel_and_power.first_fin"}, "infusion before flight orders"),
        ("digital_chemistry.silicon_press", {"digital_chemistry.processor_workshop"}, "press search while building the inscriber"),
        ("polymer_chemistry.polymer", {"digital_chemistry.infuser_ports"}, "first sheet without automated infusion"),
        ("digital_chemistry.machine_platform", {"digital_chemistry.infusion"}, "casing without infused alloy"),
        ("digital_chemistry.advanced_controls", {"digital_chemistry.machine_platform", "digital_chemistry.atomic_alloy", "digital_chemistry.enrichment_savings"}, "direct circuit infusion bootstrap"),
        ("nuclear_operations.fissile_fuel", {"polymer_chemistry.water_and_gases", "nuclear_operations.acid_line"}, "direct sulfur supply"),
        ("create_ore_beneficiation.wash_crushed_ore", {"create_ore_beneficiation.build_mechanical_press"}, "hammered sheets for the washing fan"),
        ("factory_network.network_power", {"factory_network.fluix"}, "acceptor without fluix"),
        ("factory_network.cpu", {"digital_chemistry.engineering_processor"}, "crafting CPU without engineering processor"),
        ("factory_network.provider", {"digital_chemistry.engineering_processor"}, "pattern provider without engineering processor"),
        ("factory_network.return_path", {"factory_network.autocrafting"}, "external processing without a molecular assembler"),
        ("factory_network.processor_patterns", {"factory_network.autocrafting", "factory_network.return_path"}, "processor orders without chest or plate practice"),
        ("factory_network.order_trial", {"factory_network.blueprint", "factory_network.autocrafting"}, "casing without blueprint or practice chest"),
        ("factory_network.first_network", {"factory_network.drive"}, "external storage without a drive"),
        ("factory_network.first_network", {"factory_network.storage_bus"}, "cell storage without an external bus"),
        ("freight_network.commission_train", {"freight_network.mainline"}, "rolling stock before a finished mainline"),
        ("freight_network.scenic_run", {name for name, quest in quests.items()
                                        if name.startswith("freight_network.") and quest.get("optional")},
         "drive without freight or station automation, surveys or extra tools"),
        ("freight_network.cargo_customer", {"freight_network.wrench", "freight_network.blueprint",
                                            "freight_network.signals", "freight_network.observer"},
         "single Create shuttle without IR or traffic control"),
        ("digital_chemistry.printed_silicon", {"digital_chemistry.silicon"}, "alternate silicon supply"),
        ("planetary_logistics.outpost_refuel", {"planetary_logistics.outpost_power", "planetary_logistics.home"}, "portable refuelling without a powered outpost"),
    ]
    # Exclude every competing fuel. A newly added OR branch must not mask a
    # broken original path, even when the generator and rocket share a sample.
    biodiesel = "power_grid.biodiesel"
    diesel = "petroleum.diesels"
    fuels = {biodiesel, diesel, "space_expedition.refined", "space_expedition.cryo"}
    for fuel, description in (
        (biodiesel, "biodiesel without oil or cryo fuel"),
        ("space_expedition.refined", "refined oil without biodiesel"),
        ("space_expedition.cryo", "cryo fuel without a refinery"),
        (diesel, "petroleum diesel without a second fuel"),
    ):
        excluded = fuels - {fuel}
        if fuel != "space_expedition.refined":
            excluded.add("space_expedition.oil_feed")
        cases.append(("space_expedition.departure", excluded, description))
    require(not available("space_expedition.fuel_reserve", fuels), "reserve requires a fuel")
    for fuel in (biodiesel, diesel):
        cases.append(("power_grid.diesel_option", fuels - {fuel}, "generator on " + fuel))
    require(not available("power_grid.diesel_option", {diesel, biodiesel}), "generator requires a diesel")
    samples = quests[diesel]["tasks"]
    require(all(t["type"] == "item" and t["fields"].get("optional_task") for t in samples) and {
        t["fields"]["item"]["id"] for t in samples
    } == {"immersivepetroleum:diesel_bucket", "immersivepetroleum:diesel_sulfur_bucket"}, "either diesel sample")

    flights = {"airfield.cessna", "airfield.helicopter", "airfield.airliner"}
    for flight in sorted(flights):
        other = flights - {flight}
        excluded = other | {name + "_build" for name in other}
        excluded.add("airfield.jet" if flight == "airfield.cessna" else "airfield.avgas")
        cases.append((flight, excluded, "independent flight: " + flight))
        aircraft = flight + "_build"
        cases.append(("airfield.apron", {name for name in quests if name.startswith("airfield.")
                                         and name not in {aircraft, "airfield.apron"}},
                      "first aircraft without flight logs: " + flight))
    require(not available("airfield.apron", {f + "_build" for f in flights}), "airfield needs an aircraft")
    forest = "twilight_expedition."
    branches = {forest + name for name in ("hydra", "tempest", "winter")}
    for boss in sorted(branches):
        cases.append((boss, branches - {boss}, "independent forest route: " + boss))
        require(not available(forest + "crossroads", {boss}), f"Highlands missing branch: {boss}")
    for bow in ("frost", "ender"):
        cases.append((forest + bow, {forest + "winter"}, "palace loot before the Snow Queen: " + bow))
    cases.append((forest + "summit", {name for name, q in quests.items()
                                      if name.startswith(forest) and q.get("optional")},
                  "plateau without optional collections"))
    require(not available(forest + "summit", {forest + "crossroads"}), "plateau before Highlands")
    cases.append(("freight_network.passenger", {"freight_network.freight_service", "freight_network.tanker"}, "passengers without freight"))
    cases.append(("freight_network.tanker", {"freight_network.passenger", "freight_network.cargo_customer"}, "tanker without passengers or Create"))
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
    # Regression from 9.5: these chapters reported 100% on first credit.
    # FTB excludes optional quests from the percentage. Which work marks
    # completion is a separate decision for the chapter author.
    industrial_goals = {
        "fieldworks": "delivery",
        "mineral_works": "load",
        "ore_refining": "trial",
        "fusion_power": "burn",
    }
    projects = {"alloy_workshop", "power_grid", "factory_network", "freight_network",
                "petroleum", "airfield", *industrial_goals}
    for chapter, goal in industrial_goals.items():
        target = f"{chapter}.{goal}"
        require(target not in optional, f"missing chapter milestone: {target}")
        cases.append((target, optional_investments, f"{target} without optional branches"))
    for chapter in projects:
        local = authored[chapter]["chapter"]["quests"]
        require(any(not q.get("optional") for q in local), f"missing chapter milestone: {chapter}")
    # QuestLink inherits its target's optional flag for chapter completion.
    for chapter, doc in authored.items():
        if chapter not in projects:
            for link in doc["chapter"].get("quest_links", []):
                target = link["quest"]
                if target.split(".")[0] in projects:
                    require(target in optional, f"project link counts toward {chapter}: {target}")

    # Arrival depends on the ship, not on who visited the mine or made the plates.
    ships = {
        "moon": "space_expedition.rocket",
        "mars": "planetary_logistics.tier_two",
        "venus": "planetary_logistics.tier_three",
        "mercury": "planetary_logistics.tier_three",
        "glacio": "planetary_logistics.tier_four",
    }
    arrivals = {planet: f"planetary_logistics.{planet}" for planet in ships if planet != "moon"}
    arrivals["moon"] = "space_expedition.moon"
    destinations = set(arrivals.values())
    finale = arrivals["moon"]
    overview = authored["campaign_briefing"]["chapter"]
    outside_campaign = {
        name for name in quests
        if authored[name.split(".")[0]]["chapter"]["group"] != overview["group"]
    }
    expeditions = {name for name in quests if name.startswith("planetary_logistics.")}
    side_projects = outside_campaign - expeditions
    cases.append(("space_expedition.rocket", optional_investments | outside_campaign, "rocket without optional investments"))
    cases.append((finale, outside_campaign | optional_investments, "campaign ends on first lunar arrival"))
    # A link can display a destination without affecting the map's percentage.
    map_goals = {f"campaign_briefing.{q['key']}" for q in overview["quests"]}
    milestones = {link["quest"] for link in overview.get("quest_links", [])}
    milestones.update(parent for goal in map_goals for parent in parents(goal))
    require(milestones.isdisjoint(expeditions) and any(
        not available(goal, {finale}) for goal in map_goals - optional
    ), "overview must end at the Moon")
    for goal in sorted(map_goals - optional):
        cases.append((goal, outside_campaign | optional_investments, "main map without side projects"))
    require(overview["group"] == authored["space_expedition"]["chapter"]["group"], "overview and Moon landing must share the main group")
    for chapter in projects | {"planetary_logistics", "twilight_expedition"}:
        require(authored[chapter]["chapter"]["group"] != overview["group"], f"side chapter in main group: {chapter}")
    require(any(t["type"] == "dimension" and t["fields"]["dimension"] == "ad_astra:moon"
               for t in quests[finale]["tasks"]), "lunar arrival must observe the Moon dimension")
    for planet, ship in ships.items():
        destination = arrivals[planet]
        # Intervening launch or navigation lessons are fine. A path that
        # bypasses the ship, including through an OR branch, is not.
        require(not available(destination, {ship}), f"arrival missing ship: {planet}")
        excluded = (destinations | optional_investments | side_projects | {"planetary_logistics.home"}) - {destination}
        cases.append((destination, excluded, "independent arrival: " + destination))
        for target in ("planetary_logistics.home", "planetary_logistics.outpost_refuel", "planetary_logistics.habitat"):
            exclusions = (destinations - {destination}) | side_projects
            if target != "planetary_logistics.home":
                exclusions.add("planetary_logistics.home")
            cases.append((target, exclusions, "choice after " + destination))
    for target, excluded, description in cases:
        # A stale exclusion would turn a scenario into a false pass after a move.
        missing = (excluded | {target}) - quests.keys()
        require(not missing, f"remap route endpoints for {description}: {sorted(missing)}")
        require(available(target, excluded), f"blocked legal route: {description}")
    require(quests["power_grid.power_budget"].get("optional", False), "two-load trial must remain optional")
    for step in ("component", "processor_patterns", "assembler"):
        require(not available("factory_network.order_trial", {"factory_network." + step}), f"casing order missing {step}")
    for foundation in ("grid_load", "buffer"):
        require(not available("digital_chemistry.infuser", {"steel_and_power." + foundation}), f"infusion missing electrical foundation: {foundation}")
    # The cases above require a way home from each destination separately.
    require(not available("planetary_logistics.home", set(destinations)), "homecoming completes before departure")
    # Count only the reachability scenarios actually exercised in the loop.
    return len(cases)


def validate_localization(authored: dict) -> None:
    for chapter, document in authored.items():
        if chapter in PROTECTED_CHAPTERS:
            continue
        for quest in document["chapter"]["quests"]:
            description = quest.get("description", {})
            for locale in ("ko_kr", "en_us"):
                if description and not any(line.strip() for line in description.get(locale, [])):
                    raise ValueError(f"{chapter}.{quest['key']}: missing {locale} description")
                for task in quest["tasks"]:
                    if task["type"] == "checkmark" and not task.get("title", {}).get(locale, "").strip():
                        raise ValueError(f"{chapter}.{quest['key']}: missing {locale} checkmark title")


def validate(pack: Path, runtime: Path | None, mods: Path | None = None) -> dict:
    sources = pack / "sources/ftbquests"
    authored = {
        p.stem: yaml.safe_load(p.read_text())
        for p in sorted((sources / "chapters").glob("*.yaml"))
    }
    models = {key: qt.AuthoringSpec.model_validate(doc) for key, doc in authored.items()}
    installed = {path.stem for path in (pack / "config/ftbquests/quests/chapters").glob("*.snbt")}
    declared = {model.chapter.filename for model in models.values()}
    require(len(declared) == len(models), "duplicate chapter filename")
    require(declared == installed, f"chapter source and installed files differ: {sorted(declared ^ installed)}")
    ids = {
        f"{chapter}.{quest.key}": quest.id
        or qt.stable_id(model.namespace, "quest", f"{chapter}.{quest.key}")
        for chapter, model in models.items()
        for quest in model.chapter.quests
    }
    validate_localization(authored)
    for chapter, model in models.items():
        require(model.chapter.key == chapter, f"{chapter}: source filename differs from chapter key")
        for name, identifier in model.external_quests.items():
            require(ids.get(name) == identifier, f"{chapter}: external ID drift: {name}")
        for link in model.chapter.quest_links:
            require(link.quest in model.external_quests or any(q.key == link.quest for q in model.chapter.quests), f"{chapter}: undeclared quest link")

    # A team may share metal and ships. Only homecoming needs a prior landing.
    destinations = {"ad_astra:moon", "ad_astra:mars", "ad_astra:venus", "ad_astra:mercury", "ad_astra:glacio"}
    dimension_tasks = [(chapter, q, t) for chapter, doc in authored.items()
                       if chapter not in PROTECTED_CHAPTERS
                       for q in doc["chapter"]["quests"] for t in q["tasks"]
                       if t["type"] == "dimension"]
    actual = {t["fields"]["dimension"] for _, _, t in dimension_tasks}
    expected = destinations | {"minecraft:overworld", "twilightforest:twilight_forest"}
    require(actual == expected, f"unexpected or missing quest dimensions: {sorted(actual ^ expected)}")
    for chapter, quest, task in dimension_tasks:
        if task["fields"]["dimension"] == "minecraft:overworld":
            require(quest["fields"]["progression_mode"] == "linear", (chapter, quest["key"]))

    route_checks = validate_player_routes(authored)
    # Formed IE multiblocks exist in the registry but are not inventory goals.
    # Exact IE advancements observe forming these structures with the hammer.
    formed_only = {"immersiveengineering:" + name for name in (
        "squeezer", "fermenter", "diesel_generator", "metal_press", "refinery")}
    for chapter, doc in authored.items():
        if chapter in PROTECTED_CHAPTERS:
            continue
        for quest in doc["chapter"]["quests"]:
            for task in quest["tasks"]:
                reference = task.get("fields", {}).get("item", {})
                require(not (task["type"] == "item" and isinstance(reference, dict)
                            and reference.get("id") in formed_only), f"unobtainable formed multiblock item task: {chapter}.{quest['key']}")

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
                        require(f"data/{namespace}/advancement/{path}.json" in advancements, f"unknown advancement: {chapter}.{quest['key']}")
                        advancement_checks += 1

    resource_checks = 0
    if runtime:
        registry = json.loads((runtime / "registries/item.json").read_text())
        # Server tag exports suffix optional references with a question mark.
        def tag_members(kind, path):
            raw = json.loads((runtime / "tags/minecraft" / kind / f"{path}.json").read_text())
            return {entry.removesuffix("?") for entry in raw}

        def fluid_tag(path):
            return tag_members("fluid", path)

        require("alltheores:uranium_dust" in tag_members("item", "c/dusts/uranium"), "missing uranium dust tag entry")
        require("alltheores:aluminum_ingot" in tag_members("item", "c/ingots/aluminum"), "missing aluminum ingot tag entry")
        ban = "twilightforest/tags/item/banned_uncraftables.json"
        protected = json.loads((pack / "kubejs/data" / ban).read_text())["values"]
        require({"immersiveengineering:component_steel", "immersiveengineering:component_iron",
                "alltheores:steel_plate", "alltheores:iron_plate"} <= set(protected), "missing Twilight uncrafting protections")
        require(set(protected) <= tag_members("item", "twilightforest/banned_uncraftables"), "Twilight uncrafting exclusions absent from runtime")
        for tier in range(1, 5):
            require("#ad_astra:fuel" in fluid_tag(f"ad_astra/tier_{tier}_rocket_fuel"), f"tier {tier} does not accept the rocket fuel tag")
        require({"#c:biodiesel", "ad_astra:cryo_fuel", "ad_astra:fuel"} <= fluid_tag("ad_astra/fuel"), "missing rocket fuel alternatives")
        require("immersiveengineering:biodiesel" in fluid_tag("c/biodiesel"), "IE biodiesel missing from common tag")
        require(fluid_tag("ad_astra/efficient_fuel") == {"ad_astra:cryo_fuel"}, "unexpected efficient rocket fuel")
        for chapter, model in models.items():
            if chapter in PROTECTED_CHAPTERS:
                continue
            for quest in model.chapter.quests:
                references = [quest.icon]
                references += [t.fields.get("item") for t in [*quest.tasks, *quest.rewards] if t.type == "item"]
                for item in references:
                    if isinstance(item, dict):
                        require(item["id"] in registry, f"{chapter}.{quest.key}: unknown item {item}")
                        resource_checks += 1

    return {
        "quests": len(ids),
        "dependencies": sum(len(q.get("dependencies", [])) for doc in authored.values()
                            for q in doc["chapter"]["quests"]),
        "player_route_checks": route_checks,
        "external_references": sum(len(m.external_quests) for m in models.values()),
        "runtime_resource_checks": resource_checks,
        "advancement_resource_checks": advancement_checks,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--mods", type=Path, help="exact installed JAR directory for advancement references")
    args = parser.parse_args()
    print(json.dumps(validate(args.pack, args.runtime, args.mods), indent=2))
