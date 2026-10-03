#!/usr/bin/env python3
"""Build a provenance-qualified graph directly from a schema-2 live capture.

The optional local workbench supplies normalization and historical support
helpers. No synthetic raw export is created, and no server is launched here.
A new output directory retains every live recipe's disposition, including
unsupported and explicitly dynamic recipes. Execution witnesses are a separate
qualification step, never inferred from successful normalization.
"""
from collections import Counter
from copy import deepcopy
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import tomllib

from effective_recipe_capture import MANIFEST_BYTES, WRAPPER_BYTES, parse_json, read_json, validate
from effective_recipe_normalization import normalize_effective_recipe

SHA256 = re.compile(r"[0-9a-f]{64}\Z")
TAG_KINDS = {"minecraft:item": ("item", "tag"), "minecraft:block": ("block", "block-tag"),
             "minecraft:fluid": ("fluid", "fluid-tag")}
STOPPED_CONFIGS = frozenset(("config/Mekanism/general.toml", "config/Mekanism/generators.toml",
                           "config/ae2-common.toml", "config/create-server.toml", "config/twilightforest-common.toml"))
FORMATTED_CONFIGS = frozenset(("config/everycomp-hazardous.toml", "config/fml.toml", "config/stellaris-config.json"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), f"not a nonsymlink file: {path}")
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def verify_file_pins(root, expected):
    """Authenticate relative paths against supplied hashes, never fresh baselines."""
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), f"invalid pinned root: {root}")
    require(isinstance(expected, dict) and bool(expected), "missing file pins")
    for relative, fingerprint in expected.items():
        require(isinstance(relative, str) and isinstance(fingerprint, str) and SHA256.fullmatch(fingerprint), "invalid file pin")
        name = Path(relative)
        require(not name.is_absolute() and relative == name.as_posix() and ".." not in name.parts, "unsafe pinned relative path")
        path = root / name
        require(not any(parent.is_symlink() for parent in (path, *path.parents)), f"symlink pinned path: {path}")
        require(digest(path) == fingerprint, f"pinned file drift: {relative}")
    return dict(expected)


def _pinned_document(pin):
    require(isinstance(pin, dict) and set(pin) == {"path", "sha256"}, "invalid document pin")
    path = Path(pin["path"])
    verify_file_pins(path.parent, {path.name: pin["sha256"]})
    return path, read_json(path, MANIFEST_BYTES)


def _row_proof(row, fingerprint):
    require(isinstance(row, dict) and type(row.get("ordinal")) is int and row["ordinal"] >= 0, "invalid payload ordinal")
    expected = f"kubejs/export/cold-effective-payloads/{row['ordinal']:05d}.json"
    require(row.get("payloadFile") == expected, "noncanonical payload reference")
    require(isinstance(fingerprint, str) and SHA256.fullmatch(fingerprint), "invalid payload digest")
    return {"id": row["id"], "ordinal": row["ordinal"], "payloadFile": expected, "payloadSha256": fingerprint}


def load_capture(folder, *, report_sha256, inventory_sha256, payload_inventory_sha256):
    """Validate and authenticate current capture, returning typed decoded rows."""
    folder = Path(folder)
    verify_file_pins(folder, {"cold-effective-result.json": report_sha256,
                              "cold-effective-inventory.json": inventory_sha256})
    validation = validate(folder)
    require(validation["payloadInventorySha256"] == payload_inventory_sha256, "payload inventory digest drift")
    report = read_json(folder / "cold-effective-result.json", MANIFEST_BYTES)
    recipes, tags, decoded_inventory = [], [], []
    for row in report["entries"]:
        path = folder / "cold-effective-payloads" / Path(row["payloadFile"]).name
        wrapper = read_json(path, WRAPPER_BYTES)
        fingerprint = hashlib.sha256(wrapper["jsonText"].encode("utf-8")).hexdigest()
        _row_proof(row, fingerprint)
        for key in ("ordinal", "kind", "id", "registryId", "byteCount"):
            require(wrapper.get(key) == row[key], "payload metadata changed after validation")
        require(len(wrapper["jsonText"].encode("utf-8")) == row["byteCount"], "payload byte count changed after validation")
        compact = {key: row[key] for key in ("ordinal", "kind", "id", "registryId", "byteCount")}
        compact["sha256"] = fingerprint
        if row["kind"] == "recipe":
            for key in ("representation", "type", "serializer"):
                require(wrapper.get(key) == row[key], "recipe metadata changed after validation")
            compact["representation"] = row["representation"]
        else:
            compact["memberCount"] = len(parse_json(wrapper["jsonText"]))
        decoded_inventory.append(compact)
        entry = (deepcopy(row), parse_json(wrapper["jsonText"]), fingerprint)
        (recipes if row["kind"] == "recipe" else tags).append(entry)
    require(hashlib.sha256(json.dumps(decoded_inventory, sort_keys=True).encode("utf-8")).hexdigest() == payload_inventory_sha256,
            "decoded payload inventory changed after validation")
    verify_file_pins(folder, {"cold-effective-result.json": report_sha256,
                              "cold-effective-inventory.json": inventory_sha256})
    return validation, recipes, tags


def _numeric_record(record):
    require(isinstance(record.get("id"), str) and bool(record["id"]), "missing process ID")
    for field in ("in", "out", "catalyst"):
        require(isinstance(record.get(field), dict), f"invalid process {field}")
        for resource, quantity in record[field].items():
            require(isinstance(resource, str) and ":" in resource, "invalid process resource")
            require(type(quantity) in (int, float) and math.isfinite(quantity) and quantity >= 0, "invalid process quantity")
    require(bool(record["out"]), "process has no output")
    for field in ("time", "energy"):
        if field in record:
            value = record[field]
            require(type(value) in (int, float) and math.isfinite(value) and value >= 0, f"invalid process {field}")


def _live_slab_relations(recipe_rows, catalog):
    """Apply the existing narrow Quark projection to current effective patterns."""
    mappings, proofs = {}, {}
    for row, payload, fingerprint in recipe_rows:
        if row["representation"] != "recipe_codec" or payload.get("type") != "minecraft:crafting_shaped":
            continue
        pattern, result = payload.get("pattern"), payload.get("result", {})
        slab = result.get("id") if isinstance(result, dict) else None
        if not (isinstance(slab, str) and slab.endswith("_slab") and not slab.endswith("_vertical_slab")
                and isinstance(pattern, list) and len(pattern) == 1 and isinstance(pattern[0], str)
                and len(pattern[0]) == 3 and len(set(pattern[0])) == 1 and pattern[0] != "   "
                and set(result) <= {"id", "count"}):
            continue
        ingredient = payload.get("key", {}).get(pattern[0][0], {})
        if not (isinstance(ingredient, dict) and set(ingredient) == {"item"}):
            continue
        material = ingredient["item"]
        mappings.setdefault(slab, set()).add(material)
        proofs.setdefault((slab, material), []).append(_row_proof(row, fingerprint))
    conflicts = {slab: sorted(values) for slab, values in mappings.items() if len(values) != 1}
    processes = []
    for slab, materials in sorted(mappings.items()):
        if len(materials) != 1:
            continue
        material, = materials
        processes.append({"id": "quark:derived/slab_to_block/" + slab.replace(":", "/"),
            "type": "quark:slab_to_block", "adapter": "effective-quark-slab-projection", "fidelity": "contextual",
            "processKind": "production", "time": 1.0,
            "in": {catalog.simple("item", slab): 2.0}, "out": {catalog.simple("item", material): 1.0}, "catalyst": {},
            "source": "derived:current-effective-shaped-slab",
            "requirements": {"cyclePolicy": "review", "effectiveSlabSources": proofs[(slab, material)],
                "scope": "Current effective pattern projection of the existing Quark rule; live internal map/execution not witnessed."}})
    return processes, conflicts


def ensure_historical_metadata(catalog, resources, lineage, *, processes=()):
    """Register direct support refs omitted by Workbench's runtime add helper.

    Physical identities require the authenticated historical registry's type.
    The one reviewed synthetic energy token is tied to its producing operation;
    no generic prefix-to-metadata fallback repairs unknown structured resources.
    """
    missing = set(resources) - set(catalog.metadata)
    require(not missing or bool(lineage), "historical metadata requires lineage")
    registry_kinds = getattr(catalog, "registry_kinds", {})
    added = {}
    for resource in sorted(missing):
        kind, separator, identity = resource.partition(":")
        require(separator and identity, "invalid historical resource: " + resource)
        if kind in {"item", "fluid", "chemical"}:
            require(kind in registry_kinds.get(identity, set()), "unregistered historical resource type: " + resource)
            require(catalog.simple(kind, identity) == resource, "catalog resource identity mismatch")
            origin = {"kind": kind, "value": identity, "origin": "authenticated-historical-registry"}
        elif resource == "energy:mekanismgenerators:fusion_heat":
            producer = "mekanismgenerators:runtime/fusion/burn"
            require(any(row.get("id") == producer and resource in row.get("out", {}) for row in processes),
                    "synthetic fusion heat lacks its reviewed support producer")
            origin = {"kind": "energy", "value": identity, "origin": "synthetic-installed-operation", "sourceProcess": producer}
            catalog.metadata[resource] = dict(origin)
        else:
            raise ValueError("unsupported historical resource metadata: " + resource)
        catalog.metadata[resource].update(origin, supportLineage=deepcopy(lineage))
        added[resource] = dict(origin)
    return added


def assemble_graph(recipe_rows, tag_rows, catalog, *, normalizer=normalize_effective_recipe,
                   dynamic_error=(), historical_processes=(), lineage=None, choice_relations=None, derive_slabs=False, historical_resources=()):
    """Pure assembly; caller supplies authenticated rows and optional support.

    Rows are ``(metadata, decoded_payload, inner_json_sha256)`` tuples. Catalog
    exposes ``simple(kind,id)`` and ``metadata``. The optional normalizer follows
    normalize_effective_recipe's keyword contract; dynamic_error is a class or
    tuple of exception classes with classification/reason attributes. Failures
    are retained as unsupported dispositions rather than dropped or guessed.
    """
    recipe_rows = list(recipe_rows)
    lineage = deepcopy(lineage or {})
    processes, dispositions, tag_inventory = [], [], []
    historical_resources = set(historical_resources)
    ids, resources, tag_ids, source_ordinals = set(), set(historical_resources), set(), set()
    for row, payload, fingerprint in recipe_rows:
        proof = _row_proof(row, fingerprint)
        require(row["ordinal"] not in source_ordinals, "duplicate source payload ordinal")
        source_ordinals.add(row["ordinal"])
        require(row.get("kind") == "recipe" and row["id"] not in ids, "duplicate/nonrecipe live ID")
        ids.add(row["id"])
        disposition = {**proof, "serializer": row["serializer"], "representation": row["representation"]}
        try:
            records = list(normalizer(row, payload, catalog, payload_sha256=fingerprint))
            require(bool(records), "normalizer returned no disposition")
            for record in records:
                _numeric_record(record)
                record.setdefault("requirements", {})["effectiveGraphSource"] = deepcopy(proof)
                record["requirements"]["graphEvidenceScope"] = "Current captured recipe parameters; normalization classification is not execution proof."
            processes.extend(records)
            disposition.update(status="normalized", processIds=[record["id"] for record in records])
        except dynamic_error as error:
            disposition.update(status="dynamic", classification=error.classification, reason=error.reason)
        except Exception as error:
            disposition.update(status="unsupported", reason=str(error), exceptionType=type(error).__name__)
        dispositions.append(disposition)
    for row, members, fingerprint in tag_rows:
        proof = _row_proof(row, fingerprint)
        require(row["ordinal"] not in source_ordinals, "duplicate source payload ordinal")
        source_ordinals.add(row["ordinal"])
        registry = row.get("registryId")
        require(row.get("kind") == "tag" and registry in TAG_KINDS, "unsupported tag registry")
        key = (registry, row["id"])
        require(key not in tag_ids and isinstance(members, list), "duplicate/invalid tag")
        tag_ids.add(key)
        resource_kind, tag_kind = TAG_KINDS[registry]
        target = catalog.simple(tag_kind, row["id"])
        resources.add(target)
        tag_inventory.append({**proof, "registryId": registry, "members": deepcopy(members)})
        for ordinal, member in enumerate(members):
            require(isinstance(member, str) and ":" in member, "invalid tag member")
            source = catalog.simple(resource_kind, member)
            processes.append({"id": f"{tag_kind}-membership:{row['id']}:{ordinal}", "type": registry + "_tag",
                "adapter": "effective-bound-tag-membership", "fidelity": "exact", "processKind": "relation", "time": 0.000001,
                "in": {source: 1.0}, "out": {target: 1.0}, "catalyst": {}, "source": row["payloadFile"],
                "requirements": {"effectiveTag": {**proof, "registryId": registry, "memberOrdinal": ordinal},
                    "scope": "Observed bound membership; order preserved separately in tag inventory."}})
    historical = list(historical_processes)
    require(not (historical or historical_resources) or bool(lineage), "historical processes/resources require explicit lineage")
    support_resources = set(historical_resources)
    for original in historical:
        _numeric_record(original)
        for field in ("in", "out", "catalyst"):
            support_resources.update(original[field])
    support_metadata = ensure_historical_metadata(catalog, support_resources, lineage, processes=historical)
    for original in historical:
        record = deepcopy(original)
        _numeric_record(record)
        record.setdefault("requirements", {})["supportLineage"] = deepcopy(lineage)
        record["source"] = "historical-support:" + record.get("source", "unspecified")
        processes.append(record)
    slab_conflicts = {}
    if derive_slabs:
        slabs, slab_conflicts = _live_slab_relations(recipe_rows, catalog)
        processes.extend(slabs)
    for record in processes:
        for field in ("in", "out", "catalyst"):
            resources.update(record[field])
    if choice_relations is not None:
        for record in choice_relations(catalog, resources):
            record = deepcopy(record)
            record.setdefault("requirements", {})["scope"] = "Normalizer ingredient alternatives; source payload provenance remains on the owning recipe."
            processes.append(record)
    process_ids = [record["id"] for record in processes]
    require(len(process_ids) == len(set(process_ids)), "duplicate graph process IDs")
    for record in processes:
        _numeric_record(record)
        for field in ("in", "out", "catalyst"):
            resources.update(record[field])
    require(resources <= set(catalog.metadata), "resource metadata missing: " + repr(sorted(resources - set(catalog.metadata))[:10]))
    status_counts = Counter(row["status"] for row in dispositions)
    graph = {"schema": 2, "resources": sorted(resources), "resourceMetadata": {key: deepcopy(catalog.metadata[key]) for key in sorted(resources)}, "processes": processes}
    report = {"schema": 1, "sourceRecipes": len(recipe_rows), "dispositionCounts": dict(status_counts),
        "accountedRecipes": len(dispositions), "normalizedRecipes": status_counts["normalized"],
        "dynamicRecipes": status_counts["dynamic"], "unsupportedRecipes": status_counts["unsupported"],
        "allLiveIdsAccounted": len(dispositions) == len(ids), "normalizationComplete": status_counts["unsupported"] == 0,
        "processCount": len(processes), "resourceCount": len(resources), "tagCount": len(tag_inventory),
        "historicalSupportProcessCount": len(historical), "quarkSlabConflicts": slab_conflicts,
        "scope": "Recipe disposition and typed graph integrity only; no generic codec fidelity, execution, balance or lifecycle claim."}
    return {"graph": graph, "report": report, "dispositions": dispositions, "tagInventory": tag_inventory,
            "qualification": {"schema": 1, "historicalSupport": lineage, "historicalResourceMetadataAdded": support_metadata, "executionWitnessesRefreshed": False}}


def correct_chemical_namespaces(graph, registry_kinds):
    """Retain the existing registry-backed chemical-only namespace correction."""
    corrections = {
        resource: "chemical:" + resource.removeprefix("item:")
        for resource in graph["resources"]
        if resource.startswith("item:")
        and "chemical" in registry_kinds.get(resource.removeprefix("item:"), set())
        and "item" not in registry_kinds.get(resource.removeprefix("item:"), set())
    }
    for process in graph["processes"]:
        changed = {}
        for field in ("in", "out", "catalyst"):
            rewritten = {}
            for resource, quantity in process[field].items():
                target = corrections.get(resource, resource)
                rewritten[target] = rewritten.get(target, 0) + quantity
                if target != resource:
                    changed[resource] = target
            process[field] = rewritten
        if changed:
            process.setdefault("requirements", {})["chemicalNamespaceCorrections"] = changed
    graph["resources"] = sorted({corrections.get(resource, resource) for resource in graph["resources"]})
    for old, new in corrections.items():
        metadata = graph["resourceMetadata"].pop(old)
        metadata["kind"] = "chemical"
        graph["resourceMetadata"].setdefault(new, metadata)
    for metadata in graph["resourceMetadata"].values():
        if metadata.get("kind") == "choice":
            metadata["alternatives"] = [corrections.get(value, value) for value in metadata["alternatives"]]
    return corrections


def authenticate_inputs(capture, support, pack, pins):
    """Authenticate current pack/capture and explicit historical applicability."""
    from quest_graph_lineage import verify_capture
    from runtime_capture import verify_pack
    require(pins.get("schema") == 1, "unsupported pins schema")
    verify_file_pins(pack, pins["pack"])
    verify_pack(pack, pins["pack"], lambda: None)
    verify_file_pins(support, {"workbench-manifest.json": pins["support"]["manifestSha256"],
                               "runtime-semantics.json": pins["support"]["runtimeSemanticsSha256"]})
    manifest = read_json(support / "workbench-manifest.json", MANIFEST_BYTES)
    verify_capture(support, manifest)
    _, provenance = _pinned_document(pins["capture"]["provenance"])
    _, artifacts = _pinned_document(pins["capture"]["artifacts"])
    require(provenance["packHashes"] == pins["pack"], "capture/current pack identity mismatch")
    require(artifacts == manifest["installedArtifacts"], "historical/current installed artifact drift")
    expected = pins["expectedCounts"]
    require(len(artifacts) == expected["artifacts"], "artifact count mismatch")
    config_path, config_proof = _pinned_document(pins["support"]["stoppedConfigs"])
    configs = config_proof["files"]
    require(len(configs) == expected["stoppedConfigs"] and {row["path"] for row in configs} == STOPPED_CONFIGS, "stopped config inventory mismatch")
    for row in configs:
        require(row["sha256"] == row["historicalSha256"] == manifest["serverInputFiles"][row["path"]], "stopped/historical config identity mismatch")
        verify_file_pins(config_path.parent, {row["path"]: row["sha256"]})
    kubejs = {name: fingerprint for name, fingerprint in manifest["serverInputFiles"].items() if name.startswith("kubejs/")}
    require(len(kubejs) == expected["kubejsInputs"], "KubeJS input count mismatch")
    verify_file_pins(pack, kubejs)
    for name, fingerprint in manifest["serverInputFiles"].items():
        if not name.startswith("config/") or name.startswith("config/ftbquests/") or name in STOPPED_CONFIGS:
            continue
        path = pack / name
        if name in FORMATTED_CONFIGS:
            parser = parse_json if name.endswith(".json") else tomllib.loads
            require(parser(path.read_text()) == parser((support / "server-inputs" / name).read_text()), "managed config value drift: " + name)
        else:
            verify_file_pins(pack, {name: fingerprint})
    lineage = {"scope": "Authenticated historical support with matching installed artifacts, managed scripts and saved stopped configs; not fresh execution witnesses.",
        "rawManifestSha256": pins["support"]["manifestSha256"], "runtimeSemanticsSha256": pins["support"]["runtimeSemanticsSha256"],
        "currentPackHashes": pins["pack"], "matchingArtifacts": len(artifacts), "matchingKubejsInputs": len(kubejs),
        "stoppedConfigProvenance": pins["support"]["stoppedConfigs"], "stoppedConfigTemporalScope": config_proof["scope"]}
    return manifest, lineage


def save_bundle(output, bundle):
    """Write once to a new directory; never replace an existing result."""
    output = Path(output)
    require(not any(path.is_symlink() for path in (output, *output.parents)), "symlink output directory")
    output.mkdir(parents=True, exist_ok=False)
    outputs = {"graph": "graph.json", "report": "report.json", "dispositions": "dispositions.json", "tagInventory": "ordered-tags.json",
               "qualification": "qualification.json", "provenance": "provenance.json"}
    for key, filename in outputs.items():
        if key in bundle:
            with (output / filename).open("x") as handle:
                json.dump(bundle[key], handle, sort_keys=True, ensure_ascii=False, allow_nan=False)
                handle.write("\n")
    hashes = {filename: digest(output / filename) for filename in outputs.values() if (output / filename).is_file()}
    with (output / "output-hashes.json").open("x") as handle:
        json.dump(hashes, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return hashes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("capture", "support", "pack", "workbench", "pins", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--pins-sha256", required=True)
    args = parser.parse_args(argv)
    require(not args.out.exists(), "output directory already exists")
    verify_file_pins(args.pins.parent, {args.pins.name: args.pins_sha256})
    pins = read_json(args.pins, MANIFEST_BYTES)
    repository = Path(__file__).resolve().parents[1]
    required_sources = {"scripts/" + name for name in (
        "effective_recipe_graph.py", "effective_recipe_capture.py", "effective_recipe_normalization.py",
        "quest_graph_lineage.py", "runtime_capture.py")}
    require(set(pins["repoSources"]) == required_sources, "repository source pin inventory mismatch")
    verify_file_pins(repository, pins["repoSources"])
    _, lineage = authenticate_inputs(args.capture, args.support, args.pack, pins)
    wb = args.workbench.resolve()
    verify_file_pins(wb, pins["workbenchSources"])
    require({path.relative_to(wb).as_posix() for path in (wb / "src").rglob("*.py")} == set(pins["workbenchSources"]),
            "workbench source pin inventory mismatch")
    sys.path.insert(0, str(wb / "src"))
    from modpack_workbench.recipe_normalizer import ResourceCatalog, DynamicRecipe
    from modpack_workbench.recipe_graph import runtime_registry_kinds, registry_tag_relations, choice_relations, material_boundary_audit
    from modpack_workbench.runtime_operations import installed_runtime_operations
    capture_pins = pins["capture"]
    validation, recipes, tags = load_capture(args.capture, report_sha256=capture_pins["reportSha256"],
        inventory_sha256=capture_pins["inventorySha256"], payload_inventory_sha256=capture_pins["payloadInventorySha256"])
    require(validation["recipeCount"] == pins["expectedCounts"]["recipes"], "live recipe count mismatch")
    catalog = ResourceCatalog(registry_kinds=runtime_registry_kinds(args.support))
    support_resources = set()
    historical = registry_tag_relations(args.support, catalog, support_resources,
        registry="mekanism:chemical", resource_kind="chemical", tag_kind="chemical-tag")
    runtime, warnings = installed_runtime_operations(args.support, catalog, support_resources)
    historical.extend(runtime)
    bundle = assemble_graph(recipes, tags, catalog, dynamic_error=DynamicRecipe, historical_processes=historical,
                            lineage=lineage, choice_relations=choice_relations, derive_slabs=True, historical_resources=support_resources)
    bundle["qualification"]["chemicalNamespaceCorrections"] = correct_chemical_namespaces(bundle["graph"], catalog.registry_kinds)
    bundle["report"]["resourceCount"] = len(bundle["graph"]["resources"])
    bundle["report"]["historicalRuntimeWarnings"] = warnings
    bundle["report"]["fluidChemicalBoundaryAudit"] = material_boundary_audit(bundle["graph"]["processes"])
    sources = dict(pins["repoSources"])
    verify_file_pins(repository, sources)
    authenticate_inputs(args.capture, args.support, args.pack, pins)
    verify_file_pins(args.capture, {"cold-effective-result.json": capture_pins["reportSha256"],
                                  "cold-effective-inventory.json": capture_pins["inventorySha256"]})
    require(validate(args.capture)["payloadInventorySha256"] == capture_pins["payloadInventorySha256"],
            "capture changed during graph build")
    verify_file_pins(wb, pins["workbenchSources"])
    require({path.relative_to(wb).as_posix() for path in (wb / "src").rglob("*.py")} == set(pins["workbenchSources"]),
            "workbench source inventory changed during graph build")
    bundle["provenance"] = {"schema": 1, "pinsSha256": args.pins_sha256, "pins": pins, "sourceHashes": sources,
        "captureValidation": validation, "supportLineage": lineage,
        "sourceRoots": {"capture": str(args.capture.resolve()), "historicalSupport": str(args.support.resolve()),
                        "pack": str(args.pack.resolve()), "workbench": str(wb)},
        "scope": "Effective recipe/tag graph with explicitly qualified historical support; subsequent state/container qualification still required."}
    save_bundle(args.out, bundle)
    print(json.dumps(bundle["report"], sort_keys=True))
    return 0 if bundle["report"]["normalizationComplete"] else 2


if __name__ == "__main__":
    sys.exit(main())
