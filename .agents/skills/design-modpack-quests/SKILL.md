---
name: design-modpack-quests
description: Design and audit Minecraft modpack quest content as a platform-independent game system. Use when defining chapter purposes, player goals, learning and challenge sequences, semantic prerequisites, optional content, completion requirements, reward intent, or comparisons with established questing modpacks. Produce implementation-neutral quest intent; do not select FTB Quests task types, player-facing copy, localization, shapes, coordinates, icons, line routing, or serialization.
---

# Design Modpack Quests

Turn an approved progression slice into purposeful player goals. Define what the player experiences and in what meaningful order without deciding how a particular quest UI represents it.

## Responsibility boundary

Own:

- chapter purpose, player promise, entry state, exit capability, and campaign role;
- the causal chain from game rules through expected player behavior to intended experience;
- quest goals, roles, semantic prerequisites, optionality, guidance level, completion requirements, and reward intent;
- the learning sequence from orientation through independent application and integration;
- benchmark selection, interpretation, and transfer limits;
- playtest hypotheses and design risks.

Do not own:

- campaign eras, capability gates, recipe burden, process ordering, or bypass policy; obtain these from `design-modpack-progression`;
- unverified item, recipe, machine, advancement, or world facts; obtain these from `query-modpack-facts`;
- player-facing wording, localization, information hierarchy, shapes, sizes, coordinates, icons, clusters, dependency-line routing, or rendered UI acceptance;
- platform-specific task, reward, dependency, visibility, or tracking types;
- SNBT, IDs, schema, serialization, compilation, or runtime validation.

Keep semantic prerequisites here: they explain why one goal must precede another. Leave their visual routing and platform encoding to downstream skills.

## Required inputs

Read before designing:

1. Repository instructions and approved product intent.
2. The approved progression contract for a main-line chapter.
3. A matching fact dossier for every required capability, process, and candidate shortcut.
4. Current quest content in scope, treated as implementation evidence rather than approved truth.
5. At least one role-matched benchmark chapter when a verified corpus or authorized research is available.
6. Known multiplayer, session-length, and playtest constraints.

Stop if a required capability, burden, or prerequisite is unknown and could change the chapter. Do not repair missing game progression by inventing a quest.

## Core workflow

### 1. Lock the chapter contract

State the target players, campaign role, entry knowledge and capability, player promise, exit capability, main or optional status, and unresolved facts.

Separate approved intent from recommendations. Ask the user only when a choice changes product identity, scope, policy, or a persistent-world commitment.

### 2. Analyze role-matched benchmarks

Read [benchmarking.md](references/benchmarking.md). Compare the actual quest sequence and underlying game rules, not reputation, node count, or visual polish.

Record the problem each adopted pattern solves and why it transfers. Reject patterns whose game context, progression, burden, or player freedom differs materially.

### 3. Build the experience model

Read [game-design.md](references/game-design.md). Define:

- the rule or constraint the player encounters;
- the behavior that rule is expected to produce;
- the intended player experience;
- the evidence that would falsify that expectation.

If the rule does not plausibly produce the experience, change the proposed quest structure rather than adding explanatory text.

### 4. Design the player journey

Order concepts, not recipe clicks. Use orientation, teaching, guided practice, independent application, integration, milestone, optional depth, and reference as roles rather than a mandatory template.

Give exact instructions only while introducing an unfamiliar or pack-specific rule. Once the player has the required vocabulary, state the outcome and preserve legitimate freedom in how to achieve it.

For automation-heavy chapters, read [automation-quest-patterns.md](references/automation-quest-patterns.md).

### 5. Author the semantic quest graph

Start from [chapter-design.example.yaml](assets/chapter-design.example.yaml). Keep this artifact independent of any quest platform or compiler schema.

For every quest, specify:

- working label, player goal, role, and reason to exist;
- prerequisites and the knowledge, resource, system, or narrative relationship each edge represents;
- what methods are prescribed, suggested, or deliberately left open;
- the real-world or in-game state that counts as completion;
- required or optional status;
- reward purpose and balance risk;
- benchmark evidence and factual dependencies;
- player-observation hypothesis.

Reject a quest whose only rationale is that an item or machine exists. Acquisition is a valid goal only when possession itself changes capability or is necessary evidence for the next meaningful action.

### 6. Audit challenge and rewards

Ensure the challenge exercises the chapter's intended skill rather than an unrelated burden. Do not use repetition, quantity, waiting, or scarcity without recipe evidence, benchmark context, and a stated design purpose.

No reward is preferable to a reward without a useful role. Reject rewards that skip the next lesson, replace a core machine, distort shared multiplayer progression, or invalidate infrastructure.

### 7. Pass design gates

Read [review-gates.md](references/review-gates.md). Do not hand off while a critical gate fails. Record uncertain player-experience claims as hypotheses for real play rather than approving them from data alone.

### 8. Hand off semantic intent

Provide the approved platform-independent artifact to the downstream presentation and implementation workflows. They may choose wording, geometry, tracking primitives, and serialization, but must not change goals, semantic dependencies, completion requirements, optionality, or reward intent without returning the conflict here.

## Required report

Return:

1. chapter contract;
2. benchmark evidence and transfer limits;
3. rule-behavior-experience model;
4. player journey and semantic quest graph;
5. guidance and player-freedom decisions;
6. completion requirements and reward review;
7. design-gate results;
8. unresolved facts and explicit playtest hypotheses;
9. platform-independent handoff artifact when implementation was requested.

Do not claim that a chapter is fun, clear, or appropriately paced without player evidence. State what the design intends, what existing evidence supports, and what must still be observed.
