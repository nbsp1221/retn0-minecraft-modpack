"""Representation-aware projection of validated effective recipe payloads.

This module does not validate an entire capture or establish recipe execution
semantics. Callers authenticate schema-2 inventory/wrapper identity and bytes
first, then supply the inner jsonText UTF-8 SHA-256. The workbench remains an optional,
locally supplied dependency; tests can inject its normalize_recipe callable.
"""

from copy import deepcopy
import math
import re


SHAPED_ADAPTER = "vanilla_shaped_effective_v1"
SHAPED_CLASS = "net.minecraft.world.item.crafting.ShapedRecipe"
SHAPED_SERIALIZER = "minecraft:crafting_shaped"
SEQUENCE_SERIALIZER = "create:sequenced_assembly"
SEQUENCE_INPUT_COUNTS = {"create:deploying": 2, "create:filling": 2, "create:cutting": 1, "create:pressing": 1}
ADAPTER_IDS = frozenset(
    "immersiverailroading:" + suffix
    for suffix in (
        "item_conductor_whistle", "item_golden_spike", "item_paint_brush",
        "item_radio_control_card", "item_track_exchanger", "item_hook",
        "item_large_wrench", "item_manual", "item_switch_key", "item_rail",
    )
)
RESOURCE_ID = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+\Z")


class UnsupportedEffectiveRecipe(ValueError):
    """No supported semantic projection; callers must retain an incomplete row."""


def _require(condition, message):
    if not condition:
        raise UnsupportedEffectiveRecipe(message)


def _resource_id(value):
    return isinstance(value, str) and RESOURCE_ID.fullmatch(value) is not None


def _integer(value, minimum=1, maximum=None):
    return type(value) is int and value >= minimum and (maximum is None or value <= maximum)


def _vanilla_ingredient(value):
    """Only item/tag alternatives reviewed for these vanilla shaped recipes."""
    if isinstance(value, list):
        return bool(value) and all(isinstance(child, dict) and _vanilla_ingredient(child) for child in value)
    return isinstance(value, dict) and len(value) == 1 and any(
        key in value and _resource_id(value[key]) for key in ("item", "tag")
    )


def _stack(value):
    return (
        isinstance(value, dict)
        and set(value) <= {"id", "count", "components"}
        and _resource_id(value.get("id"))
        and _integer(value.get("count", 1))
        and ("components" not in value or isinstance(value["components"], dict))
    )


def _shaped_projection(row, payload):
    _require(row["id"] in ADAPTER_IDS, "unreviewed shaped adapter recipe ID")
    _require(
        set(payload) == {
            "type", "recipeType", "serializer", "adapterVersion", "originalCodecFailure",
            "exactClass", "width", "height", "ingredients", "result", "group", "category",
            "showNotification",
        },
        "unsupported shaped adapter fields",
    )
    _require(
        row["type"] == payload["recipeType"] == "minecraft:crafting"
        and row["serializer"] == payload["type"] == payload["serializer"] == SHAPED_SERIALIZER
        and payload["adapterVersion"] == SHAPED_ADAPTER
        and payload["exactClass"] == SHAPED_CLASS
        and payload["originalCodecFailure"] == "Cannot encode unpacked recipe",
        "shaped adapter identity/proof mismatch",
    )
    width, height, slots = payload["width"], payload["height"], payload["ingredients"]
    _require(_integer(width, maximum=3) and _integer(height, maximum=3), "invalid shaped dimensions")
    _require(isinstance(slots, list) and len(slots) == width * height, "shaped slot count mismatch")
    _require(all(slot == [] or _vanilla_ingredient(slot) for slot in slots), "unsupported shaped ingredient")
    materials = [deepcopy(slot) for slot in slots if slot != []]
    _require(bool(materials), "shaped recipe has no material slots")
    _require(_stack(payload["result"]), "unsupported shaped result stack")
    _require(
        isinstance(payload["group"], str)
        and payload["category"] in {"building", "redstone", "equipment", "misc"}
        and type(payload["showNotification"]) is bool,
        "invalid shaped presentation metadata",
    )
    # An internal accounting projection, never emitted as captured vanilla JSON.
    projection = {
        "type": SHAPED_SERIALIZER,
        "ingredients": materials,
        "result": deepcopy(payload["result"]),
        "group": payload["group"],
        "category": payload["category"],
        "show_notification": payload["showNotification"],
    }
    requirements = {
        "shapedGeometry": {"width": width, "height": height, "orderedIngredients": deepcopy(slots)},
        "materialAccounting": "Only actual empty grid slots [] are omitted; tag membership is not resolved here.",
        "executionCoverage": "Captured vanilla parameters; matching, remainder and external-hook execution not witnessed.",
    }
    return projection, requirements


def _first_step_alternatives(value):
    # The reviewed installed codec emits this array form. Object encodings need
    # their own installed-serializer evidence before entering this branch.
    return value if isinstance(value, list) else None


def _sequence_projection(payload):
    _require(
        set(payload) <= {"type", "ingredient", "transitional_item", "sequence", "results", "loops"}
        and {"ingredient", "transitional_item", "sequence", "results"} <= set(payload),
        "unsupported sequence fields",
    )
    parent = payload["ingredient"]
    transitional = payload["transitional_item"]
    _require(_vanilla_ingredient(parent), "unsupported sequence parent ingredient")
    _require(
        _stack(transitional) and set(transitional) <= {"id", "count"}
        and transitional.get("count", 1) == 1,
        "unsupported transitional stack state/count",
    )
    transitional_ingredient = {"item": transitional["id"]}
    _require(parent != transitional_ingredient, "parent and transitional ingredient must be distinct")
    _require(_integer(payload.get("loops", 1), maximum=10000), "invalid sequence loops")
    steps = payload["sequence"]
    _require(isinstance(steps, list) and 1 <= len(steps) <= 256, "invalid sequence steps")
    results = payload["results"]
    _require(isinstance(results, list) and bool(results), "missing sequence results")
    weights = []
    for result in results:
        _require(isinstance(result, dict), "unsupported sequence result")
        clean = {key: value for key, value in result.items() if key != "chance"}
        _require(_stack(clean), "unsupported sequence result stack")
        weight = result.get("chance", 1)
        _require(type(weight) in (int, float) and math.isfinite(weight) and weight >= 0, "invalid sequence weight")
        weights.append(weight)
    _require(sum(weights) > 0 and math.isfinite(sum(weights)), "invalid sequence weight sum")
    projection = deepcopy(payload)
    for ordinal, step in enumerate(steps):
        _require(
            isinstance(step, dict)
            and set(step) <= {"type", "ingredients", "results", "keep_held_item", "processing_time", "heat_requirement"}
            and step.get("type") in SEQUENCE_INPUT_COUNTS
            and step.get("keep_held_item", False) is False,
            "unsupported sequence step/held-item semantics",
        )
        _require(
            _integer(step.get("processing_time", 0), minimum=0)
            and step.get("heat_requirement", "none") == "none",
            "unsupported sequence duration/heat requirements",
        )
        ingredients = step.get("ingredients")
        _require(
            isinstance(ingredients, list) and len(ingredients) == SEQUENCE_INPUT_COUNTS[step["type"]],
            "unsupported sequence input slots",
        )
        if ordinal == 0:
            alternatives = _first_step_alternatives(ingredients[0])
            _require(
                alternatives == [transitional_ingredient, parent]
                or alternatives == [parent, transitional_ingredient],
                "first sequence slot is not the initialized transitional/parent alternative",
            )
        else:
            _require(ingredients[0] == transitional_ingredient, "later sequence slot is not transitional")
        if step["type"] == "create:deploying":
            _require(
                _vanilla_ingredient(ingredients[1]) and ingredients[1] != transitional_ingredient,
                "unsupported sequence side ingredient",
            )
        elif step["type"] == "create:filling":
            fluid = ingredients[1]
            _require(
                isinstance(fluid, dict) and set(fluid) == {"type", "fluid", "amount"}
                and fluid["type"] == "neoforge:single" and _resource_id(fluid["fluid"])
                and _integer(fluid["amount"]),
                "unsupported sequence fluid ingredient",
            )
        _require(
            step.get("results") in ([{"id": transitional["id"]}], [{"id": transitional["id"], "count": 1}]),
            "unsupported sequence step result",
        )
        projection["sequence"][ordinal]["ingredients"][0] = deepcopy(transitional_ingredient)
    return projection, {
        "sequenceContext": {
            "parentIngredient": deepcopy(parent),
            "transitionalItem": deepcopy(transitional),
            "orderedSteps": deepcopy(steps),
            "loops": payload.get("loops", 1),
            "accountingRule": "Parent consumed once; initialized slot zero carries sequence context; deploying items and filling fluid amounts consumed once per loop; cutting/pressing add no material.",
            "timingScope": "Ordered step processing_time retained; normalized time is not measured assembly throughput.",
            "scope": "Enclosing sequenced assembly only; nested deploying steps are not independent recipes.",
        },
        "executionCoverage": "Context-aware accounting projection; execution, hooks and probabilistic trials not witnessed.",
    }


def normalize_effective_recipe(row, payload, catalog, *, payload_sha256, normalize_recipe=None):
    """Return graph records for one previously validated schema-2 recipe row.

    ``payload_sha256`` authenticates the original inner jsonText UTF-8 bytes,
    not a reserialized payload; retain the wrapper digest separately. ``normalize_recipe`` may be injected with the workbench-compatible
    ``(decoded_payload, catalog) -> iterable[ProcessSpec]`` signature. Its specs
    must implement ``as_graph_record(id, serializer, source)``. Unsupported inputs
    raise UnsupportedEffectiveRecipe; callers must retain that incomplete
    disposition rather than omitting the live ID or fabricating numeric I/O.
    Neither argument nor its nested data is mutated by this helper.
    """
    _require(isinstance(row, dict) and isinstance(payload, dict), "expected row and payload objects")
    _require(
        row.get("kind") == "recipe"
        and all(_resource_id(row.get(key)) for key in ("id", "type", "serializer"))
        and _integer(row.get("ordinal"), minimum=0)
        and isinstance(row.get("payloadFile"), str) and bool(row["payloadFile"]),
        "invalid validated recipe row",
    )
    _require(isinstance(payload_sha256, str) and re.fullmatch(r"[0-9a-f]{64}", payload_sha256), "invalid payload SHA-256")
    representation = row.get("representation")
    _require(representation in {"recipe_codec", SHAPED_ADAPTER}, "unsupported recipe representation")
    _require(payload.get("type") == row["serializer"], "payload serializer mismatch")
    special = representation == SHAPED_ADAPTER or payload["type"] == SEQUENCE_SERIALIZER
    if representation == SHAPED_ADAPTER:
        projection, requirements = _shaped_projection(row, payload)
    elif payload["type"] == SEQUENCE_SERIALIZER:
        _require(row["type"] == SEQUENCE_SERIALIZER, "sequence recipe type mismatch")
        projection, requirements = _sequence_projection(payload)
    else:
        projection, requirements = deepcopy(payload), {}
    if normalize_recipe is None:
        from modpack_workbench.recipe_normalizer import normalize_recipe
    specs = normalize_recipe(projection, catalog)
    records = []
    for spec in specs:
        record = deepcopy(spec.as_graph_record(row["id"], row["serializer"], row["payloadFile"]))
        record_requirements = record.setdefault("requirements", {})
        _require(isinstance(record_requirements, dict), "normalizer returned invalid requirements")
        _require(not any(key in record_requirements for key in ("effectiveRecipe", "normalizationOnly", "effectiveEvidence")), "normalizer effective metadata collision")
        record_requirements.update(deepcopy(requirements))
        record_requirements["normalizationOnly"] = True
        record_requirements["effectiveEvidence"] = "Captured parameters and normalizer classification; not generic codec or execution fidelity proof."
        record_requirements["effectiveRecipe"] = {
            "id": row["id"], "representation": representation, "recipeType": row["type"],
            "serializer": row["serializer"], "ordinal": row["ordinal"], "payloadFile": row["payloadFile"],
            "payloadSha256": payload_sha256, "payload": deepcopy(payload),
        }
        if special:
            record_requirements["normalizerFidelity"] = record.get("fidelity")
            if record.get("fidelity") == "exact":
                record["fidelity"] = "structural"
            record_requirements["cyclePolicy"] = "review"
        records.append(record)
    _require(bool(records), "normalizer returned no recipe disposition")
    return records
