---
name: query-modpack-facts
description: Inspect the exact installed Minecraft modpack for resources, recipes, process paths, mod identities, dependencies, and evidence gaps. Use when a design or implementation decision depends on what the selected pack, exact JARs, runtime exports, or upstream sources actually provide.
---

# Query Modpack Facts

Produce read-only evidence about the selected pack without turning missing data into remembered mechanics or design recommendations.

## Evidence boundary

Use the selected `pack.toml` and exact `.pw.toml` records for pack and artifact identity. Use `docs/mod-knowledge/` only for stable identity lookup. Read [evidence-contract.md](references/evidence-contract.md) when judging runtime graphs, quantities, tags, catalysts, dynamic processes, or evidence grades.

Verify consequential claims with a matching runtime export, exact installed JAR, matching upstream source, or official documentation. A graph audit establishes internal integrity, not freshness or complete domain coverage. Parameterized records establish topology only when their equations and variables do not establish quantities.

Report `exact`, `structural`, `partial`, or `unknown` evidence. An unknown is consequential when it can change reachability, a prerequisite, burden, output quantity, renewability, or bypass judgment.

## Available workbench

Discover the actual workbench and graph paths rather than committing local paths:

```bash
uv --directory <workbench-root> run modpack-recipes <graph> audit
uv --directory <workbench-root> run modpack-recipes <graph> search <term>
uv --directory <workbench-root> run modpack-recipes <graph> resource <resource-id>
uv --directory <workbench-root> run modpack-recipes <graph> upstream <resource-id> --depth 4 --max-nodes 500
```

Use bounded queries for large records. Include enough provenance and selection detail that another agent can reproduce every consequential fact. Keep facts, inferences, recommendations, and approved decisions visibly separate.
