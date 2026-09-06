#!/usr/bin/env python3
"""Resolve chemical outputs misclassified as items by an older workbench.

Only an ID present in the exact runtime chemical registry and absent from its
item registry is eligible. This changes graph namespaces, never pack recipes,
amounts, time, or energy. Keep the input graph and output report as provenance.
"""

import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("graph", type=Path)
parser.add_argument("runtime", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
data = json.loads(args.graph.read_text())
items = json.loads((args.runtime / "registries/item.json").read_text())
chemicals = json.loads((args.runtime / "registries/chemical.json").read_text())
corrections = {
    key: "chemical:" + key.removeprefix("item:")
    for key in data["resources"]
    if key.startswith("item:")
    and key.removeprefix("item:") in chemicals
    and key.removeprefix("item:") not in items
}
for process in data["processes"]:
    for field in ("in", "out", "catalyst"):
        rewritten = {}
        for resource, amount in process.get(field, {}).items():
            key = corrections.get(resource, resource)
            rewritten[key] = rewritten.get(key, 0) + amount
        process[field] = rewritten
data["resources"] = sorted({corrections.get(key, key) for key in data["resources"]})
for old, new in corrections.items():
    if old in data.get("resourceMetadata", {}):
        metadata = data["resourceMetadata"].pop(old)
        metadata["kind"] = "chemical"
        data["resourceMetadata"].setdefault(new, metadata)
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True) + "\n")
report = {
    "input_sha256": hashlib.sha256(args.graph.read_bytes()).hexdigest(),
    "item_registry_sha256": hashlib.sha256((args.runtime / "registries/item.json").read_bytes()).hexdigest(),
    "chemical_registry_sha256": hashlib.sha256((args.runtime / "registries/chemical.json").read_bytes()).hexdigest(),
    "output_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
    "namespace_corrections": corrections,
}
args.output.with_suffix(".corrections.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({"corrected_resources": len(corrections), "output": str(args.output)}))
