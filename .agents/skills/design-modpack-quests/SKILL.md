---
name: design-modpack-quests
description: Design and review Minecraft modpack quest campaigns as game systems before implementation. Use when Codex must define or audit chapter roles, player goals, progression, learning and automation proofs, optional content, rewards, FTB Quests task/dependency representation, graph layout, visual hierarchy, localization intent, or comparisons with established questing modpacks. Produce explicit semantic design intent and visual-review evidence for handoff to manage-ftb-quests; do not write or approve raw SNBT.
---

# Design Modpack Quests

Design the player experience first, express it as a semantic quest graph second, and hand explicit intent to `manage-ftb-quests` only after design review passes.

## Responsibility boundary

Own:

- chapter purpose, player promise, pacing, learning flow, and completion evidence inside an approved progression contract;
- quest roles, prerequisites, optionality, tasks, rewards, and balance rationale;
- FTB Quests feasibility decisions and any documented proxy for gameplay that FTB cannot observe directly;
- graph topology, visual grammar, relative placement, shapes, sizes, icons, line routing, and UI/UX review;
- benchmark selection, interpretation, and differences from the proposed design.

Do not own:

- raw SNBT parsing, serialization, IDs, numeric NBT types, or localization-key encoding;
- mechanical schema or runtime-equivalence approval;
- mod, recipe, registry, or item facts that have not been verified against the exact pack;
- campaign eras, capability gates, recipe burden, process ordering, or bypass policy; obtain these from `design-modpack-progression` for main-line content;
- new product policies that are absent from approved intent and established benchmark behavior.

Use `manage-ftb-quests` after this skill. Its compiler must preserve this skill's authored intent rather than reinterpret it.

## Required inputs

Read before designing:

1. Repository instructions and approved product intent.
2. Current pack metadata, installed mod records, recipes, and existing quest chapters involved.
3. Exact FTB Quests artifact and its supported representation.
4. At least one role-matched benchmark chapter from an established modpack when external research is authorized or a corpus is available.
5. Available rendered views or client screenshots for both the proposal and visual benchmark.

For a main-line chapter, also require an approved progression contract and its matching fact dossier. Stop if the requested quest flow would teach a recipe or capability that the current pack does not provide. Optional exploration or reference chapters may proceed without a recipe contract when they do not gate the industrial main line, but their content facts must still be verified.

Do not assume a temporary path, downloaded benchmark corpus, or web viewer exists. Discover task-provided and repository-owned tools. Keep large third-party corpora outside Git.

## Core workflow

### 1. Lock the chapter contract

State:

- target player and multiplayer context;
- chapter role in the whole pack;
- entry knowledge and available systems;
- player-facing promise;
- capability the player must possess at exit;
- relationship to the main line and optional content;
- facts that remain unknown.

Distinguish approved product intent from a design recommendation. Ask the user only when an unresolved choice would change product identity, scope, policy, or an irreversible world commitment. Resolve ordinary content and layout decisions from evidence.

### 2. Analyze role-matched benchmarks

Read [benchmarking.md](references/benchmarking.md) completely whenever creating or substantially restructuring a chapter. Compare actual quest data and rendered layout, not reputation, node count, or screenshots alone.

Extract reusable patterns and pack-specific choices separately. Do not import an RPG branching rule, reward economy, or visual convention merely because it appears in a popular generic skill.

### 3. Design the player journey

Read [game-design.md](references/game-design.md) completely for new campaigns, main-line eras, progression audits, or major redesigns.

Design from player capability rather than item catalog. For each beat, identify whether the player is being oriented, taught, allowed to practice, asked to prove competence, asked to integrate systems, shown a milestone, or offered optional depth.

Use acquisition only when possession itself is the meaningful evidence. Prefer observable batches, repeated delivery, advancements, locations, structures, or an explicit player confirmation when they better represent the intended action.

### 4. Author the semantic graph

Start from [chapter-design.example.yaml](assets/chapter-design.example.yaml). Keep this design artifact separate from compiler-ready authoring YAML.

For every quest, specify:

- player goal and why it exists;
- role in the learning or progression arc;
- prerequisites and what it unlocks;
- completion proof and why that proof is credible;
- required or optional status;
- reward intent and balance risk;
- visual role and benchmark evidence.

Every required edge must explain a real knowledge, resource, system, or narrative prerequisite. Never connect nodes only to make the page appear populated.

### 5. Project intent into FTB Quests

Read [ftb-expression.md](references/ftb-expression.md) completely before selecting tasks, rewards, dependency modes, visibility, or presentation primitives.

Classify each intended proof as:

- `direct`: FTB observes the intended player action or state;
- `proxy`: FTB observes a defensible consequence of that action;
- `confirmation`: the player explicitly confirms a construction or understanding that FTB cannot inspect reliably;
- `unsupported`: no honest representation exists with the installed pack.

Redesign unsupported critical goals. Document the limitation for non-critical goals. Never disguise item ownership as proof of automation without saying it is a proxy.

### 6. Apply visual information architecture

Read [visual-grammar.md](references/visual-grammar.md) completely before assigning coordinates, shapes, sizes, clusters, icons, or line control points.

Define one consistent visual grammar per chapter before placing nodes. Preserve a readable primary direction, distinguish the main path from optional depth, make milestones visible, and keep related goals spatially grouped.

### 7. Render and review

Render the complete chapter with the highest-fidelity available viewer. Compare it side by side with the chosen benchmark at comparable zoom and viewport.

Inspect at minimum:

- entry point and reading direction;
- main path, branches, joins, and completion point;
- hierarchy conveyed by shape and size;
- line crossings, overlaps, long reverse edges, and ambiguous proximity;
- icon validity and recognizability;
- locked-state readability and dependency meaning;
- Korean and English title density;
- reward visibility and optional-content signaling.

Separate observed defects from inferred risks. A valid graph is not necessarily readable; a good screenshot is not proof of sound progression.

### 8. Pass design gates

Read [review-gates.md](references/review-gates.md) completely before calling a chapter ready for implementation.

Do not hand off while a critical gate fails. Record accepted deviations with evidence and rationale rather than silently lowering the bar.

### 9. Hand off explicit intent

Transform the approved semantic design into the compiler authoring schema without dropping roles, proof rationales, topology, geometry, localization, tasks, or rewards. Then invoke `manage-ftb-quests` for deterministic compilation and mechanical validation.

After compilation, compare the semantic inspection report and rendered result with the approved design artifact. Mechanical success cannot override a design mismatch.

## Required report

Return:

1. chapter contract;
2. benchmark evidence and relevant differences;
3. player-journey summary;
4. semantic graph summary;
5. FTB representation decisions and proxies;
6. visual grammar and rendered-review findings;
7. reward and localization review;
8. gate results and unresolved risks;
9. exact handoff artifacts when implementation was requested.

State explicitly what still requires real player testing. Do not use that limitation to defer defects detectable from data, recipes, graph structure, localization, or rendered views.
