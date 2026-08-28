---
name: manage-modpack-recipes
description: Deterministically implement, inspect, and validate approved Minecraft modpack recipe and process changes in KubeJS or datapacks. Use after a progression contract specifies exact deltas; when adding, removing, replacing, or tuning recipes; or when verifying resource IDs, recipe reachability, alternate routes, cycles, duplication exploits, runtime loading, and regenerated recipe-graph behavior.
---

# Manage Modpack Recipes

Translate an approved recipe delta into the smallest deterministic implementation. Do not invent progression while editing scripts.

## Responsibility boundary

Own:

- exact recipe IDs, resource IDs, tags, quantities, serializers, and implementation syntax;
- staged KubeJS or datapack changes;
- static validation, runtime loading, graph regeneration, and contract queries;
- detection of missing resources, duplicate outputs, cycles, unintended producers, and obvious conversion exploits.

Do not own:

- campaign flow, gate rationale, difficulty target, realism policy, or quest design;
- mod additions or removals absent explicit authorization;
- replacing unknown values with plausible guesses;
- declaring fun, clarity, or final balance from mechanical tests.

## Required inputs

Require:

1. an approved progression contract with an explicit recipe delta;
2. a matching fact dossier for all changed inputs, outputs, catalysts, machines, and candidate bypasses;
3. exact selected pack root and current custom recipe baseline;
4. acceptance queries defining required reachability and forbidden shortcuts.

Stop if the contract names a resource that is absent, a quantity without evidence or an explicit tuning decision, or a process unsupported by the installed integration surface.

## Core workflow

1. Read [implementation-gates.md](references/implementation-gates.md).
2. Inspect every existing custom recipe source and exact default recipe being changed. Never assume the baseline is pristine.
3. Implement only the contract delta in a minimal, named script or datapack namespace. Prefer recipe IDs that remain stable and auditable.
4. Verify syntax and referenced resources before starting the server.
5. Refresh packwiz-generated metadata and run repository validators.
6. Start or restart the disposable/current test server as allowed by repository policy. Treat KubeJS errors, failed recipes, missing registry entries, and data parse failures as blocking.
7. Regenerate a matching runtime recipe export and graph. Never validate changed recipes against the pre-change graph.
8. Run graph audit, required upstream paths, producer and consumer checks, bypass checks, cycle or risk analysis, and the progression contract's acceptance queries.
9. Run the repository server smoke test. Report hands-on play checks separately.

## Minimum commands

Use the repository's exact commands when they differ, but preserve this order:

```bash
PACK_ROOT=stacks/1.21.1/pack
SERVER_ROOT=stacks/1.21.1/server
(cd "$PACK_ROOT" && packwiz refresh && packwiz list)
python scripts/validate-pack.py "$PACK_ROOT"
python scripts/validate-content.py "$PACK_ROOT"
git diff --check
docker compose --project-directory "$SERVER_ROOT" -f "$SERVER_ROOT/compose.yaml" config --quiet
python scripts/server-smoke-test.py --pack "$PACK_ROOT" --server-root "$SERVER_ROOT"
```

Graph export is owned by the separate `modpack-workbench`. Heavy runtime snapshots remain outside Git; source code, light fixtures, and repeatable tests remain tracked in their owning repository.

## Required output

Return:

1. contract delta implemented and files changed;
2. defaults preserved and exact recipes added, removed, or replaced;
3. static and runtime validation results;
4. post-change graph fingerprint and acceptance-query results;
5. remaining bypass, coverage, or multiplayer risks;
6. checks that require real play.

Do not call implementation complete if the post-change graph was not regenerated. Report that state as mechanically unverified and explain the missing environment.
