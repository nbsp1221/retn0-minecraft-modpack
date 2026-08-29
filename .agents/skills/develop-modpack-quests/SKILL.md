---
name: develop-modpack-quests
description: Design, implement, and audit a complete Minecraft modpack quest chapter from verified pack facts and approved progression through product-intent clarification, platform-independent quest design, FTB Quests presentation, deterministic compilation, and QA. Use when creating or revising a quest chapter, repairing broken quest content, reviewing chapter quality, or translating an approved gameplay slice into player-facing FTB Quests. Own the end-to-end chapter outcome while pausing for unresolved material product choices; do not use for campaign progression design, recipe implementation, or unrelated visual assets.
---

# Develop Modpack Quests

Own one user-visible outcome: a coherent, evidence-backed, mechanically valid quest chapter. Keep intent, semantic design, presentation, and encoding as internal stages of this workflow rather than separate user-facing skills.

## Responsibility boundary

Own:

- recovering and clarifying chapter product intent;
- designing the platform-independent quest journey and semantic graph;
- mapping approved semantics to FTB Quests tasks, rewards, wording, localization, layout, and icons;
- deterministic IDs, SNBT compilation, structural validation, rendering diagnostics, and runtime QA;
- routing defects back to the earliest stage that owns them.

Do not own:

- installed-pack facts; obtain them with `query-modpack-facts`;
- campaign gates, process order, burden, or bypass policy; obtain them with `design-modpack-progression`;
- recipe changes; implement approved deltas with `manage-modpack-recipes` and refresh the fact dossier before quest design;
- gameplay models or textures; use `manage-modpack-visual-assets`;
- claiming fun, comprehension, pacing, or clarity without player evidence.

## Core rules

- Treat the chapter as one product, but complete it through separately locked stages.
- Work on the current stage only. Never preload downstream nodes, tasks, wording, or layout before their owning stage begins.
- Ask no question that repository evidence can answer.
- Ask the user only when at least two reasonable answers would materially change the player experience, scope, or semantic graph.
- Preserve approved upstream intent. Never repair an upstream defect with explanatory text, node placement, a weaker tracking task, or an invented recipe.
- Keep semantic completion truth separate from the FTB primitive used to observe it. Report proxy limitations instead of silently weakening the goal.
- Let scripts fail only on deterministic contract or integrity violations. Treat geometry, repetition, density, proxy strength, and similar measurements as neutral evidence rather than quality verdicts.
- Interpret evidence against approved intent as an assessment. Record a product direction as a decision only after explicit approval or existing delegated authority.
- Keep authored YAML and generated SNBT separate. Never hand-write or regex-edit generated SNBT.
- Load only the references needed for the current stage.

## Workflow

### 1. Establish technical truth before the staged workflow

Use `query-modpack-facts` to verify every required item, resource, process, capability, shortcut, and entry-state assumption. Stop on a blocking unknown; do not turn it into a placeholder quest.

Read the approved progression contract. Use `design-modpack-progression` when campaign role, process order, burden, gate, or bypass policy is absent or contradictory.

If the progression contract contains approved but unimplemented recipe deltas, use `manage-modpack-recipes`, regenerate the runtime recipe graph, and refresh the fact dossier before continuing. Quests must describe the implemented game, not a planned rule set.

### 2. Initialize and obey the stage machine

Read [staged-workflow.md](references/staged-workflow.md) completely. Initialize one chapter directory and inspect its current state:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py init <chapter-dir> --key <chapter-key>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py status <chapter-dir>
```

Advance through `intent → graph → tracking → copy → layout → ready`. For the current stage only:

1. author its artifact from fresh locked upstream artifacts;
2. run structural validation;
3. generate neutral evidence;
4. interpret that evidence against approved intent;
5. resolve only material product decisions with the user;
6. advance exactly one stage.

Do not create the next artifact in the same stage transaction. An autonomous goal loop may begin the next transaction immediately after a successful transition, but it must reload the new current stage and its allowed inputs.

If an upstream decision changes, use `reopen`. Preserve downstream files for comparison, but treat them as stale until revisited and locked again.

### 3. Lock chapter intent

Read [intent-lenses.md](references/intent-lenses.md). Recover approved direction before asking anything. Separate:

- `approved`: explicit user decisions and tracked contracts;
- `verified`: discoverable technical facts;
- `recommended`: evidence-backed proposals awaiting approval;
- `unresolved`: only material product decisions.

Require an explicit chapter purpose, player promise, entry capability, exit capability, required behavior, scope boundary, legitimate freedom, benchmark relationship, failure conditions, and playtest hypotheses when they materially affect the graph.

When a blocking choice remains, present one decision-ready question with two or three consequences and a recommendation, then stop. Do not preload a quest design as a hidden default.

Record the result using [chapter-intent.example.yaml](assets/chapter-intent.example.yaml). Set `status: approved` only after all blocking product decisions are resolved.

Validate and inspect evidence, then advance only to `graph`:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py validate <chapter-dir> --stage intent
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py evidence <chapter-dir> --stage intent
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py advance <chapter-dir> --to graph
```

### 4. Design the semantic graph

Require an approved intent contract, coherent implemented progression, verified facts, and role-matched benchmark evidence when available.

Read:

- [game-design.md](references/game-design.md) for the rule–behavior–experience model and learning journey;
- [benchmarking.md](references/benchmarking.md) when adapting another pack;
- [automation-quest-patterns.md](references/automation-quest-patterns.md) for automation chapters;
- [semantic-gates.md](references/semantic-gates.md) before approval.

Build a coverage ledger. Give every relevant process, capability, learning beat, benchmark beat, and approved behavior exactly one disposition: `quest`, `merged`, `optional`, `reference`, or `excluded`. Record the target and rationale for every merge or exclusion.

For every quest, define its player goal, purpose, role, semantic prerequisites, solution freedom, real completion state, required or optional status, reward intent, evidence, and player-observation hypothesis. Reject nodes that exist only because an item, recipe, machine, or mod exists.

Keep this artifact platform-independent. Start from [chapter-design.example.yaml](assets/chapter-design.example.yaml), then run:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py validate <chapter-dir> --stage graph
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py evidence <chapter-dir> --stage graph
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py advance <chapter-dir> --to tracking
```

Mechanical validity does not establish design quality. Report evidence, benchmark, and playtest states separately.

### 5. Map semantic completion to FTB tracking

Freeze the approved objectives, prerequisites, optionality, real completion states, and reward intent before choosing tasks and rewards. Start from [chapter-tracking.example.yaml](assets/chapter-tracking.example.yaml).

Record every quest's exact task and reward representation. Classify its completion proxy as `exact`, `partial`, `manual`, or `untracked`, and state the limitation of every non-exact proxy. If accepting the limitation materially changes the challenge, reopen `graph` instead of weakening it.

Validate, inspect proxy evidence, and advance only to `copy`.

### 6. Author player-facing copy

Read [copy-and-localization.md](references/copy-and-localization.md) completely. Start from [chapter-copy.example.yaml](assets/chapter-copy.example.yaml).

Write chapter and quest titles, subtitles, and descriptions in Korean and English without changing objectives, dependencies, completion, tasks, or rewards. Use repetition and character counts as evidence only; judge necessity and naturalness in context.

Validate, inspect copy evidence, and advance only to `layout`.

### 7. Design FTB layout

Read:

- [rendered-ui-review.md](references/rendered-ui-review.md) for layout and visual review;
- [ftb-schema.md](references/ftb-schema.md) for the exact supported authoring representation.

Start from [chapter-layout.example.yaml](assets/chapter-layout.example.yaml). Design coordinates, shapes, sizes, icons, grouping, and line routing to express the locked semantic graph and copy. These fields may clarify meaning but may not create or remove gameplay dependencies.

Generate coordinate, alignment, spacing, duplicate-center, and straight-edge-crossing evidence. The script does not decide whether any observation is intentional or defective. Make that assessment from the approved presentation intent and rendered comparison, then advance only to `ready`.

### 8. Build, compile, and validate FTB data

Build the locked staged artifacts into the deterministic FTB authoring YAML:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py build <chapter-dir> --output <chapter.yaml>
```

Use the bundled deterministic tool:

```bash
uv sync --frozen
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py --help
```

Inspect exact installed support before authoring:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py doctor <pack-root>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py inspect <quest-root-or-chapter> --locale en_us --locale ko_kr
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py roundtrip <quest-root-or-chapter>
```

Compile only into a new staging root:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py compile <chapter.yaml> --base <current-quest-root> --output <new-staging-root>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py verify-resources <chapter.yaml> --jar <exact-content-jar>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py validate <new-staging-root> --require-locale en_us --require-locale ko_kr --localization-layout flat
```

Read [mechanical-gates.md](references/mechanical-gates.md). Stop on parser errors, unsupported fields, invalid or duplicate IDs, unresolved references, cycles, localization failures, resource failures, or typed round-trip failures.

### 9. Review and integrate

Before installation:

1. Review source copy and presentation intent in both locales.
2. Render overview and working-zoom diagnostics in both locales.
3. Compare intended groups, reading direction, hierarchy, and dependencies with the rendered result.
4. Fix only confirmed presentation defects without changing semantic intent.
5. Recompile and repeat affected checks.

When implementation is authorized:

1. Install staged output.
2. Run repository content validation and `packwiz refresh`.
3. Start the clean dedicated server and audit FTB Quests loading.
4. Compare runtime output with staged intent where preservation matters.
5. Leave client-only rendering and player-experience claims explicitly unverified until observed.

## Failure routing

| Failure | Return to |
| --- | --- |
| Unknown item, recipe, process, or capability | Technical truth |
| Incoherent gate, route, burden, or bypass | Progression design |
| Missing purpose, experience, scope, or freedom choice | Intent |
| Missing or unjustified goal, dependency, completion, or reward intent | Semantic design |
| Wording, localization, hierarchy, layout, or visual readability | Presentation |
| ID, schema, SNBT, reference, compilation, or runtime-equivalence defect | Mechanical implementation |

Resume from the earliest failed stage. Do not patch symptoms downstream.

## Required report

Report:

1. completed stage and evidence;
2. blocking decision or technical gap, if any;
3. approved intent and semantic artifact references;
4. presentation and mechanical validation results;
5. player-dependent hypotheses still requiring play;
6. next action.

Keep the report compact. Store detailed reasoning in the owning artifact rather than duplicating it in status prose.
