---
name: query-modpack-facts
description: Query the exact installed Minecraft modpack for resources, recipes, process paths, mod identities, dependencies, and evidence gaps without making design decisions. Use before progression, recipe, balance, or quest work; when tracing how an item, fluid, gas, chemical, machine, or rocket is produced or consumed; or when another skill needs a fact dossier grounded in packwiz metadata, runtime recipe graphs, exact JARs, or upstream sources.
---

# Query Modpack Facts

Build a read-only fact dossier. Never turn missing evidence into a remembered recipe or a design recommendation.

## Responsibility boundary

Own:

- exact pack, loader, artifact, resource, recipe, process, and dependency observations;
- upstream and downstream process tracing across items, fluids, gases, chemicals, tags, catalysts, and parameterized processes;
- evidence provenance, graph coverage, ambiguity, and explicit unknowns.

Do not own:

- progression, difficulty, realism abstraction, gates, rewards, or quest design;
- recipe, mod, configuration, or quest changes;
- claims that possession proves automation or that graph reachability proves good gameplay.

## Required workflow

1. Read the repository instructions and the exact selected managed pack root's `pack.toml`.
2. Inspect relevant `mods/*.pw.toml` records. Use `docs/mod-knowledge/` only for stable identity and relationship lookup, never as current compatibility evidence.
3. Locate the separate `modpack-workbench` checkout and a runtime graph whose manifest matches the selected pack. Read [evidence-contract.md](references/evidence-contract.md) completely before accepting a graph.
4. Audit the graph before querying it. Search for a resource ID first, then inspect its producers, consumers, catalysts, and bounded upstream projection.
5. For every chapter-critical machine, tool, and catalyst, trace its first obtainable producer from the declared entry state. Report a circular or unsupported bootstrap instead of summarizing it as “early components are available.”
6. Verify surprising or uncovered process families against the exact installed JAR, runtime export, official documentation, or upstream source. Do not silently repair the graph while answering.
7. Classify each result as `exact`, `structural`, `partial`, or `unknown` and cite the evidence artifact.
8. Stop the consuming design workflow when an unknown can change a gate, required material, process order, output quantity, or bypass judgment.

## Workbench commands

Discover paths; do not encode `.local` data paths into Git-tracked files.

```bash
WORKBENCH_ROOT=/absolute/path/to/modpack-workbench
GRAPH=/absolute/path/to/matching/graph.json
uv --directory "$WORKBENCH_ROOT" run modpack-recipes "$GRAPH" audit
uv --directory "$WORKBENCH_ROOT" run modpack-recipes "$GRAPH" summary
uv --directory "$WORKBENCH_ROOT" run modpack-recipes "$GRAPH" search <term>
uv --directory "$WORKBENCH_ROOT" run modpack-recipes "$GRAPH" resource <resource-id>
uv --directory "$WORKBENCH_ROOT" run modpack-recipes "$GRAPH" upstream <resource-id> --depth 4 --max-nodes 500
```

In a read-only environment where `uv` cannot create its cache lock, use the workbench's existing `.venv/bin/modpack-recipes` executable without modifying the environment. Never assume that virtual environment exists in a fresh clone.

Do not dump an unbounded resource record when it has many producers or consumers. First count and group matches by process type and namespace, then inspect only the families relevant to the question. Use a short read-only query against the documented graph schema when the CLI lacks a bounded filter, and include that query or its selection rule in the dossier.

An audit pass proves graph integrity, not snapshot freshness or domain completeness. Parameterized records prove topology unless their equations and variables establish quantities.

## Required output

Return a compact dossier containing:

1. selected pack and matching-evidence status;
2. exact resource identities queried;
3. producers, inputs, catalysts, outputs, and consumers relevant to the question;
4. viable alternate paths and possible bypasses;
5. evidence grade and source for every consequential claim;
6. first-acquisition evidence for chapter-critical machines, tools, and catalysts;
7. unknowns that block design separately from non-blocking coverage gaps.

Keep facts, inferences, recommendations, and user-approved decisions visibly separate. This skill normally emits facts and bounded inferences only.
