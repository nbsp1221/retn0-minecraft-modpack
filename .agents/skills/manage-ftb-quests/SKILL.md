---
name: manage-ftb-quests
description: Safely inspect, validate, visualize, author, and compile Java Edition FTB Quests SNBT for Minecraft modpacks. Use for FTB Quests chapters, quest graphs, tasks, rewards, localization, node coordinates, dependency lines, chapter images, SNBT migration, Unnamed quests, or quest UI/UX work. Do not hand-write or regex-edit generated SNBT.
---

# Manage FTB Quests

Treat quest intent and generated SNBT as separate layers. Author YAML intent, then use the bundled deterministic CLI to compile and validate it. Never generate, patch, or reformat FTB Quests SNBT by hand.

## Locate the pack

Read `pack.toml` and the exact FTB Quests `.pw.toml` before making compatibility claims. Locate the quest root, normally `config/ftbquests/quests`, under the selected pack root.

Run the profile check first:

```bash
uv run .agents/skills/manage-ftb-quests/scripts/quest_tool.py doctor <pack-root>
```

Stop if the installed FTB Quests version differs from the compiler profile. Update the profile from matching official source before authoring.

If `doctor` reports nested localization for the supported profile, migrate into a new staging root without touching the live pack:

```bash
uv run .agents/skills/manage-ftb-quests/scripts/quest_tool.py migrate-localization <current-quest-root> --output <new-staging-directory> --require-locale en_us --require-locale ko_kr
```

The migration must reject conflicting duplicate keys and validate the resulting flat files before returning success.

## Inspect existing quests

Run the parser and graph validator before reasoning about a chapter:

```bash
uv run .agents/skills/manage-ftb-quests/scripts/quest_tool.py inspect <quest-root-or-chapter>
uv run .agents/skills/manage-ftb-quests/scripts/quest_tool.py validate <quest-root-or-chapter> --require-locale en_us --require-locale ko_kr --localization-layout flat
uv run .agents/skills/manage-ftb-quests/scripts/quest_tool.py roundtrip <quest-root-or-chapter>
```

Use `--json-output <path>` with `inspect` when machine-readable graph data is needed. Use `render <chapter> --output <file.html>` before judging node spacing or dependency lines.

Read [schema.md](references/schema.md) when interpreting fields or adding a field not shown in the template. Read [quality-gates.md](references/quality-gates.md) before installing generated output.

Verify authored advancement and item references against the exact installed content JAR:

```bash
uv run .agents/skills/manage-ftb-quests/scripts/quest_tool.py verify-resources <chapter.yaml> --jar <exact-content-jar>
```

## Author and compile

Copy [chapter.example.yaml](assets/chapter.example.yaml) outside the skill directory and edit the copy. Keep stable semantic `key` values forever; they determine stable FTB IDs when explicit IDs are absent.

Compile only into a new staging directory:

```bash
uv run .agents/skills/manage-ftb-quests/scripts/quest_tool.py compile <chapter.yaml> --base <current-quest-root> --output <new-staging-directory>
```

The compiler copies `--base` into a new staging directory, replaces only a chapter with the same filename and ID, and merges localization keys without deleting unrelated translations. It must refuse unknown top-level schema fields, duplicate semantic keys, unresolved dependencies, cycles, duplicate positions, missing required localization, heterogeneous NBT lists, invalid explicit IDs, a changed existing chapter ID, and an existing output directory. Omit `--base` only when intentionally generating an isolated chapter fixture.

Inspect, validate, round-trip, and render the staged result. Compare the semantic report with the intent. Install files into the pack only after every gate passes. Run `packwiz refresh` after installation.

## Preserve existing work

Treat quest IDs as player-progress identifiers. Preserve explicit imported IDs and stable semantic keys. Never regenerate IDs randomly.

Do not round-trip an existing chapter through the YAML compiler unless it was originally generated from that YAML. The compiler intentionally models an authored subset and is not a lossless decompiler. Use `inspect` and `roundtrip` for arbitrary third-party or legacy SNBT.

If the in-game editor changes generated files, inspect the semantic diff and update YAML intent to match before rebuilding. Do not keep the UI-edited SNBT and YAML as competing sources of truth.

## Fail closed

Stop on parser errors, unknown references, unsupported authoring fields, or runtime reload errors. Never silently drop dependencies, replace invalid tasks with checkmarks, change shapes, remove unknown fields, or overwrite existing quest files.

Treat successful static validation as necessary but insufficient. The authoritative final check is loading the exact generated files with the installed FTB Quests version on a disposable server or client and reviewing the in-game quest screen.
