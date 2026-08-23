---
name: manage-ftb-quests
description: Safely inspect, validate, visualize, author, and compile Java Edition FTB Quests SNBT for Minecraft modpacks. Use for FTB Quests chapters, quest graphs, tasks, rewards, localization, node coordinates, dependency lines, chapter images, SNBT migration, Unnamed quests, or quest UI/UX work. Do not hand-write or regex-edit generated SNBT.
---

# Manage FTB Quests

Use the bundled deterministic tool at `scripts/quest_tool.py`. Run it through the repository's locked Python environment:

```bash
uv sync --frozen
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py --help
```

Treat YAML intent and generated SNBT as separate layers. Never hand-write, regex-edit, or silently normalize generated SNBT.

Stop if `doctor` reports an unsupported FTB Quests version. If it reports nested localization for the supported profile, migrate into a new staging root and validate the result before replacing anything:

```bash
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py migrate-localization <current-quest-root> --output <new-staging-root> --require-locale en_us --require-locale ko_kr
```

## Inspect and validate

Read `pack.toml` and the exact FTB Quests `.pw.toml`, then run:

```bash
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py doctor <pack-root>
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py inspect <quest-root-or-chapter> --locale en_us --locale ko_kr
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py validate <quest-root-or-chapter> --require-locale en_us --require-locale ko_kr --localization-layout flat
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py roundtrip <quest-root-or-chapter>
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py compare-layout <changed-chapter> <approved-benchmark-chapter>
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py render <chapter> --output <preview.html>
```

Stop on an unsupported FTB Quests version, parser error, invalid signed-long ID, unresolved dependency, cycle, localization mismatch, or typed round-trip failure. Use `export-ir` and `import-ir` for lossless machine transformations of arbitrary SNBT. Do not pass third-party chapters through the authored YAML subset.

Read [schema.md](references/schema.md) before adding fields. Read [quality-gates.md](references/quality-gates.md) before installing output.

## Author and compile

Copy [chapter.example.yaml](assets/chapter.example.yaml) to the pack's authored source area. Preserve semantic keys and released IDs. Compile only into a new staging directory:

```bash
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py compile <chapter.yaml> --base <current-quest-root> --output <new-staging-root>
uv run python .agents/skills/manage-ftb-quests/scripts/quest_tool.py verify-resources <chapter.yaml> --jar <exact-content-jar>
```

Inspect, validate, round-trip, compare against an approved benchmark, render, and verify exact JAR resources before installation. Treat layout ratios as evidence for review, not as universal design thresholds. Run `packwiz refresh` afterward.

## Preserve existing work

Treat quest IDs as player-progress identifiers. Preserve explicit imported IDs and stable semantic keys. Never regenerate released IDs randomly.

Do not pass an arbitrary third-party or legacy chapter through the authored YAML subset. Use `inspect`, `roundtrip`, `export-ir`, and `import-ir` for lossless inspection and transformation. Keep UI-edited SNBT and YAML from becoming competing sources of truth.

Stop on parser errors, unknown references, unsupported fields, or runtime reload errors. Never silently drop dependencies, replace invalid tasks, remove unknown fields, or overwrite the original quest directory.

Static validation is necessary but not sufficient. Load staged quests with the exact disposable server, stop it cleanly, copy the saved quest root, and require `runtime-diff` to pass. Review the real client UI last; server and static checks cannot prove visual quality.
