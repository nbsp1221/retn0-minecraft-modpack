# Benchmarking questing modpacks

## Select by design role

Choose references that solve the same problem:

- Main industrial campaign: CABIN, Create: Above and Beyond, Statech Industry, Monifactory, or another verified staged technology pack.
- Horizontal mod handbook: All the Mods or another broad kitchen-sink pack.
- Exploration progression: a complete dimension or boss chapter such as All the Mods' Twilight Forest chapter.
- Onboarding or multiplayer operations: a pack with the same team and progression model.

Popularity is discovery evidence, not proof of design fitness.

## Required evidence

Inspect both:

1. **Data:** chapter files, localization, nodes, dependencies, task and reward types, visibility, shapes, sizes, images, and line control points.
2. **Rendered result:** the complete chapter at a comparable viewport and zoom, plus selected-node detail where necessary.

Also inspect recipes, advancements, and mod behavior when interpreting what a quest actually asks the player to do.

Do not infer quality from density, bounding boxes, screenshots, or successful parsing alone.

## Extraction record

For every adopted pattern, record:

- pack and chapter;
- exact artifact or repository revision when available;
- structural pattern observed;
- player-experience problem it solves;
- what is copied, adapted, or intentionally rejected;
- differences in mods, recipes, versions, team rules, or difficulty that affect transfer;
- rendered evidence used for comparison.

Keep facts separate from interpretation.

## Comparison method

Compare chapters on:

- purpose and player promise;
- entry and exit capability;
- learning and pacing structure;
- critical path, branches, joins, and optional content;
- task semantics and strength of completion proof;
- reward purpose and economic impact;
- visual grammar, hierarchy, clusters, and line routing;
- localization density and readability;
- relationship to recipes and actual progression gates.

Use counts only to locate differences. Never target a benchmark's node, edge, reward, or shape count as a quality metric.

## Storage policy

Keep downloaded packs, extracted JARs, screenshots, and large corpora in a disposable or ignored research area. Do not commit third-party datasets or make repository tests depend on `/tmp` or another undeclared local path.

Commit only original design artifacts, small lawful fixtures needed by deterministic tests, and source-attributed conclusions that remain useful without the corpus.
