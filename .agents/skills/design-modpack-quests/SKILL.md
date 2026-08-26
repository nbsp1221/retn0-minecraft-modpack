---
name: design-modpack-quests
description: Design Minecraft modpack quest campaigns as game systems before implementation. Use when Codex must define or audit chapter roles, player goals, progression, learning and automation proofs, optional content, rewards, FTB Quests task/dependency representation, graph topology, presentation intent, or comparisons with established questing modpacks. Produce explicit semantic design intent for presentation review and handoff to manage-ftb-quests; do not write or approve raw SNBT.
---

# Design Modpack Quests

Design the player experience first and express it as a semantic quest graph second. Require `review-ftb-quest-presentation` to approve player-facing copy and visual presentation before installation, and hand explicit approved intent to `manage-ftb-quests` for deterministic implementation.

## Responsibility boundary

Own:

- chapter purpose, player promise, pacing, learning flow, and completion evidence inside an approved progression contract;
- quest roles, prerequisites, optionality, tasks, rewards, and balance rationale;
- FTB Quests feasibility decisions and any documented proxy for gameplay that FTB cannot observe directly;
- graph topology and authored presentation intent, including relative placement, shapes, sizes, icons, and line routing;
- benchmark selection, interpretation, and differences from the proposed design.

Do not own:

- final player-facing wording, localization naturalness, text information hierarchy, rendered graph readability, or presentation acceptance; obtain these from `review-ftb-quest-presentation`;
- raw SNBT parsing, serialization, IDs, numeric NBT types, or localization-key encoding;
- mechanical schema or runtime-equivalence approval;
- mod, recipe, registry, or item facts that have not been verified against the exact pack;
- campaign eras, capability gates, recipe burden, process ordering, or bypass policy; obtain these from `design-modpack-progression` for main-line content;
- new product policies that are absent from approved intent and established benchmark behavior.

Use `review-ftb-quest-presentation` on the source draft before compilation and on compiled rendered output before installation. Use `manage-ftb-quests` between those reviews. Neither downstream skill may silently reinterpret the approved gameplay intent.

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

### 7. Pass draft presentation review

Invoke `review-ftb-quest-presentation` before compilation. Provide the semantic design, localized source, exact visible task and reward behavior, established pack voice, and the highest-fidelity draft render available.

The review must apply the burden of proof to added explanation, distinguish player vocabulary from implementation language, review Korean and English independently, and inspect the graph at overview and working zoom. Resolve confirmed presentation defects without changing gameplay intent. Return semantic conflicts to this skill rather than hiding them with wording or layout.

### 8. Pass design gates

Read [review-gates.md](references/review-gates.md) completely before calling a chapter ready for implementation.

Do not hand off while a critical gate fails. Record accepted deviations with evidence and rationale rather than silently lowering the bar.

### 9. Hand off explicit intent

Transform the approved semantic design and presentation draft into the compiler authoring schema without dropping roles, proof rationales, topology, geometry, localization, tasks, or rewards. Then invoke `manage-ftb-quests` for deterministic compilation and mechanical validation.

### 10. Pass compiled presentation review

Invoke `review-ftb-quest-presentation` again on the compiled output. Review every required locale at overview and working zoom, plus actual-client states when generated labels, tooltips, locks, optional markers, or selected-node panels affect the result.

Compare the semantic inspection report and rendered output with the approved design artifact. Mechanical success cannot override a design mismatch or presentation defect. Do not install while a confirmed critical presentation defect remains unresolved; record renderer limitations and client- or playtest-dependent risks separately.

## Required report

Return:

1. chapter contract;
2. benchmark evidence and relevant differences;
3. player-journey summary;
4. semantic graph summary;
5. FTB representation decisions and proxies;
6. authored visual grammar and presentation intent;
7. source-draft and compiled-render presentation review findings;
8. reward review, design-gate results, and unresolved risks;
9. exact handoff artifacts when implementation was requested.

State explicitly what still requires the actual client or real player observation. Do not use that limitation to defer defects detectable from data, recipes, graph structure, localization, or rendered views. Do not claim comprehension, preference, or improved UX from string counts, geometry diagnostics, or screenshots alone.
