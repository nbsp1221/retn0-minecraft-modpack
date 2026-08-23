---
name: manage-ftb-quests
description: Deterministically parse, normalize, validate, migrate, and compile Java Edition FTB Quests SNBT while preserving caller-authored graph intent. Use for FTB Quests chapters, tasks, rewards, localization, persistent IDs, dependencies, coordinates, shapes, control points, SNBT migration, Unnamed quests, or runtime equivalence. This skill does not choose quest content, progression, layout, rewards, or UI/UX.
---

# Manage FTB Quests

Use the bundled deterministic tool at `scripts/quest_tool.py` through the repository's locked Python environment:

```bash
uv sync --frozen
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py --help
```

## Responsibility boundary

Treat the calling agent's authored intent as input, not something this skill may invent or approve.

The calling agent owns:

- quest content, progression, tasks, rewards, and balance;
- benchmark selection and interpretation;
- graph topology, node coordinates, shapes, sizes, visibility, and dependency routing;
- UI/UX judgment and final acceptance.

This skill and its tools own:

- exact SNBT parsing and typed round trips;
- lossless graph inspection and intermediate representations;
- deterministic IDs, references, localization keys, and numeric types;
- mechanical schema, resource, graph-integrity, and runtime-equivalence checks;
- deterministic compilation of explicit intent into staging output.

Never infer that a graph is well designed because parsing, compilation, startup, rendering, or layout statistics succeed. `render` and `compare-layout` produce diagnostic evidence only. They neither emulate the complete client UI nor approve a layout.

## Inspect without reinterpretation

Read `pack.toml`, the exact FTB Quests `.pw.toml`, and [schema.md](references/schema.md). Stop if `doctor` reports an unsupported FTB Quests version.

```bash
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py doctor <pack-root>
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py inspect <quest-root-or-chapter> --locale en_us --locale ko_kr
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py roundtrip <quest-root-or-chapter>
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py export-ir <source.snbt> --output <typed-ir.json>
```

When a task names a benchmark, expose its actual nodes, edges, coordinates, shapes, sizes, visibility flags, and control points to the calling agent. Do not replace structural comparison with density, bounding-box, popularity, or other proxy metrics.

## Compile explicit intent

Keep YAML intent and generated SNBT separate. Never hand-write or regex-edit generated SNBT.

```bash
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py compile <chapter.yaml> --base <current-quest-root> --output <new-staging-root>
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py verify-resources <chapter.yaml> --jar <exact-content-jar>
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py validate <new-staging-root> --require-locale en_us --require-locale ko_kr --localization-layout flat
```

Compile only into a new staging directory. Stop on parser errors, unsupported fields, invalid or duplicate IDs, unresolved references, cycles, localization failures, resource failures, or typed round-trip failures.

Read [mechanical-gates.md](references/mechanical-gates.md) before installing output. Run `packwiz refresh` after installation.

## Preserve existing work

Treat quest IDs as player-progress identifiers. Preserve explicit imported IDs and stable semantic keys. Never regenerate released IDs merely to rename or reposition content.

Do not pass arbitrary third-party or UI-edited chapters through the authored YAML subset. Use `inspect`, `roundtrip`, `export-ir`, and `import-ir` for lossless inspection or transformation. Never silently drop unknown fields, dependencies, tasks, rewards, images, links, or localization.

Use `migrate-localization` and `migrate-ids` only in staging and only for the mechanical defects they name. Validate the entire staged quest root before replacement.

Runtime startup proves loadability, not design quality. Require `runtime-diff` when runtime preservation matters; it proves semantic equivalence only.
