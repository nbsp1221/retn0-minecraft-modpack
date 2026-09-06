---
name: develop-modpack-quests
description: Translate verified pack facts and approved gameplay intent into a complete Minecraft modpack quest chapter through platform-independent quest design, FTB Quests presentation, deterministic compilation, and QA. Use when creating or revising a quest chapter, repairing broken quest content, reviewing chapter quality, or expressing an approved gameplay slice as player-facing FTB Quests. Own the end-to-end chapter outcome without reopening campaign progression, recipes, burden, or gates; do not use for gameplay design, recipe implementation, or unrelated visual assets.
---

# Develop Modpack Quests

Deliver one coherent quest chapter from approved gameplay intent through verified FTB Quests output. Keep semantic design, presentation, encoding, and QA as stages of one workflow.

## Boundary

Own the quest journey, semantic graph, tasks, rewards, copy, localization, layout, icons, deterministic IDs, compilation, rendering review, and runtime QA.

Obtain instead of inventing:

- installed facts from `query-modpack-facts`;
- campaign order, gates, burden, and bypass policy from `design-modpack-progression`;
- approved recipe changes from `manage-modpack-recipes`;
- gameplay models or textures from `manage-modpack-visual-assets`.

Treat approved progression and implemented recipes as fixed inputs. A quest may teach or observe them; it may not repair them with copy, a weaker task, or a visual dependency. Keep authored YAML separate from generated SNBT and never hand-edit generated SNBT.

Ask the user only when approved upstream sources conflict or omit a material product decision. Decide quest granularity, wording, dependency shape, rewards, and layout inside the approved intent. Treat fun, comprehension, pacing, and clarity as playtest hypotheses until observed.

## 1. Establish the chapter contract

Verify every required item, process, capability, shortcut, and entry-state assumption. If an approved recipe delta is not implemented, implement it and refresh the runtime graph and fact dossier before quest work.

Bind the chapter to the product and progression contracts with [intent-lenses.md](references/intent-lenses.md). Record its purpose, player promise, entry and exit capabilities, required behavior, scope, legitimate freedom, benchmark relationship, failure conditions, and playtest hypotheses in [chapter-intent.example.yaml](assets/chapter-intent.example.yaml). Mark it `approved` only when its material sources are approved and consistent.

## 2. Design the semantic journey

Read the references needed for this chapter:

- [game-design.md](references/game-design.md) for purpose, learning, and completion;
- [benchmarking.md](references/benchmarking.md) when transferring a benchmark pattern;
- [automation-quest-patterns.md](references/automation-quest-patterns.md) for production automation;
- [semantic-gates.md](references/semantic-gates.md) for approval.

Build a coverage ledger that gives every relevant process, capability, learning beat, benchmark beat, and approved behavior one disposition: `quest`, `merged`, `optional`, `reference`, or `excluded`. Record the target and rationale for merges and exclusions.

Split a beat when it introduces an unfamiliar interaction, can fail independently, produces a reusable input, is learned at a different time, needs a distinct completion signal, or becomes a reusable capability. Merge only actions that share one interaction and completion state with no independently valuable intermediate. Do not target a quest count.

For each quest, define the player goal, purpose, role, prerequisites, solution freedom, real completion state, required or optional status, reward intent, evidence, and observation hypothesis. Record exact artifact, revision, chapter, inspected quest IDs, transferred pattern, and transfer limits for a reviewed benchmark.

Author from [chapter-design.example.yaml](assets/chapter-design.example.yaml), then validate:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/validate_design.py <chapter-design.yaml>
```

## 3. Map semantics to FTB Quests

Freeze semantic objectives, prerequisites, optionality, completion states, and reward intent before presentation. Keep one semantic key per FTB quest; make every semantic change in the design artifact first.

Read [copy-and-localization.md](references/copy-and-localization.md), [rendered-ui-review.md](references/rendered-ui-review.md), and [ftb-schema.md](references/ftb-schema.md). Use the strongest task that observes the real completion state; record any unavoidable proxy and its gap. Trace required player-facing claims to a task, dependency, exact in-game reference, or disclosed proxy.

Use wording, coordinates, shapes, sizes, icons, grouping, and line routing to express the semantic graph without changing it. Preserve released keys and IDs. Author from [ftb-chapter.example.yaml](assets/ftb-chapter.example.yaml), then require exact alignment:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/validate_design.py \
  <chapter-design.yaml> --implementation <ftb-chapter.yaml>
```

## 4. Compile, review, and integrate

Use the bundled deterministic tool and inspect the exact installed support:

```bash
uv sync --frozen
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py doctor <pack-root>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py inspect <quest-root-or-chapter> --locale en_us --locale ko_kr
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py roundtrip <quest-root-or-chapter>
```

Compile only to a new staging root:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py compile <chapter.yaml> --base <current-quest-root> --output <new-staging-root>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py verify-resources <chapter.yaml> --jar <exact-content-jar>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py validate <new-staging-root> --require-locale en_us --require-locale ko_kr --localization-layout flat
```

Apply [mechanical-gates.md](references/mechanical-gates.md). Parser errors, unsupported fields, invalid or duplicate IDs, unresolved references, cycles, localization failures, resource failures, semantic drift, and typed round-trip failures block installation.

Before installation, review both locales in source, overview renders, and working zoom. Compare intended groups, reading direction, hierarchy, and dependencies with the render. Treat geometry and density measurements as review evidence, not automatic quality scores. Fix confirmed presentation defects, then recompile and repeat affected checks.

When implementation is authorized, install staged output, refresh packwiz metadata, run repository content validation, start a clean dedicated server, and audit FTB Quests loading. Compare runtime output with staged intent where preservation matters. Leave client-only rendering and player-experience claims open unless directly observed.

## Failure routing and report

Return a failure to the earliest owning stage: unknown mechanics to facts, incoherent routes to progression, missing quest purpose or completion to semantic design, wording or layout to presentation, and schema or runtime drift to implementation. Repeat only affected downstream checks.

Report the completed stage, evidence, blocking gap, intent and semantic artifacts, presentation and mechanical results, remaining player-dependent hypotheses, and next action. Store detailed reasoning in its owning artifact instead of duplicating it in status prose.
