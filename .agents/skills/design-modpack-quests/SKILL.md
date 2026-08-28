---
name: design-modpack-quests
description: Design and audit a platform-independent Minecraft modpack quest graph from an approved chapter-intent contract, coherent progression contract, verified pack facts, and role-matched benchmark evidence. Use after product intent is explicit to define quest purposes, learning and challenge sequence, semantic prerequisites, optionality, completion states, and reward intent. Return material intent gaps to define-modpack-quest-intent; do not infer product direction, select FTB presentation, or implement SNBT.
---

# Design Modpack Quests

Turn an approved chapter intent into a purposeful semantic quest graph. Preserve the contract; do not replace it with a generic theory of good quest design.

## Responsibility boundary

Own:

- coverage decisions that map relevant processes and capabilities into quests, merged teaching beats, optional content, references, or explicit exclusions;
- quest goals, purposes, roles, semantic prerequisites, optionality, guidance, completion states, and reward intent;
- causal consistency between approved rules, expected behavior, and intended experience;
- benchmark pattern adaptation inside the approved contract;
- design risks and playtest hypotheses.

Do not own:

- unresolved product intent; return it to `define-modpack-quest-intent`;
- campaign gates, recipe burden, process order, or bypass policy; obtain them from `design-modpack-progression`;
- unverified items, recipes, machines, or world facts; obtain them from `query-modpack-facts`;
- player-facing wording, localization, information hierarchy, shapes, coordinates, icons, clusters, or line routing;
- FTB task types, tracking primitives, SNBT, IDs, serialization, compilation, or runtime validation.

General game-design principles may reject or refine a candidate. They may not invent a new chapter purpose, required behavior, or scope boundary.

## Required inputs and stop conditions

Require:

1. An intent contract with `status: approved` and no unresolved material decision.
2. A coherent progression contract for a main-line chapter.
3. A fact dossier for every required capability, transformation, and candidate shortcut.
4. Current in-scope quest content as implementation or historical evidence.
5. At least one role-matched benchmark when a verified corpus or authorized research is available.
6. Known multiplayer and playtest constraints.

Stop and return to `define-modpack-quest-intent` when two reasonable semantic designs would express materially different product intent not resolved by the contract.

Stop and return to the fact or progression owner when a missing fact, route, burden, or gate could change the graph. Never represent an unresolved fact as a placeholder quest or prerequisite.

## Core workflow

### 1. Restate the contract without improving it

Summarize purpose, desired experience, entry, exit, required behavior, prescribed elements, legitimate freedom, exclusions, benchmark relationship, and failure conditions.

Flag contradictions. Do not silently choose among them.

### 2. Build a coverage ledger

List each relevant process, capability, learning beat, benchmark beat, and approved behavior. Assign exactly one disposition:

- `quest`: deserves an explicit goal;
- `merged`: represented by another named quest;
- `optional`: meaningful depth outside the required path;
- `reference`: information without progression credit;
- `excluded`: intentionally outside the chapter.

Record the target and rationale for every merge or exclusion. The ledger prevents meaningful production branches from disappearing inside a generic objective. Counts are diagnostic only; do not copy benchmark granularity mechanically.

Give every approved required behavior a stable key in `intent_contract.required_behaviors`, and reference at least one of those keys from the relevant coverage entries. This is traceability, not a requirement for one quest per behavior.

### 3. Analyze transferable benchmark patterns

Read [benchmarking.md](references/benchmarking.md). Compare actual goals, prerequisites, completion, rewards, and underlying game rules.

Adopt only patterns that solve the same approved player-experience problem. A famous pack cannot override the intent contract, and a generic heuristic cannot override either.

### 4. Model rule, behavior, and experience

Read [game-design.md](references/game-design.md). For the chapter and every uncertain design claim, connect:

- rule or constraint;
- expected player behavior;
- intended experience from the contract;
- observable falsifier.

If the underlying game does not motivate the required behavior, return a progression conflict instead of repairing it with quest text.

### 5. Design the player journey and semantic graph

Use orientation, teaching, guided practice, independent application, integration, milestone, optional depth, and reference as vocabulary, not a mandatory template.

Prescribe an exact method only when the contract says that interaction is the lesson. Otherwise preserve approved solution freedom. For automation-heavy chapters, read [automation-quest-patterns.md](references/automation-quest-patterns.md).

For every quest, define:

- player goal, purpose, and role;
- semantic prerequisites and the reason for every edge;
- prescribed, suggested, and open solution space;
- the in-game state that counts as completion;
- required or optional status;
- reward purpose and balance risk;
- factual and benchmark evidence;
- player-observation hypothesis.

Reject a node that exists only because an item, machine, or recipe exists.

### 6. Audit against the contract

Read [review-gates.md](references/review-gates.md). Specifically check:

- every required behavior appears in the coverage ledger and graph;
- no required goal introduces a purpose absent from the contract;
- merged and excluded beats retain explicit rationale;
- optional content cannot obscure or gate the main path;
- completion requirements describe real states without pretending the platform can observe them;
- rewards support rather than replace the next lesson.

Also answer these semantic review questions with evidence. Do not delegate them to the validator:

- Does every consequential entry capability have verified evidence or explicit approval?
- Can every required machine, tool, and catalyst be obtained from that entry state without a circular bootstrap?
- Did any merge erase an approved independent branch or learning beat? If merged, what player-experience reason justifies it?
- Are all required independent branches named by the intent contract? Return an unnamed grouping choice to the intent owner instead of choosing raw-input, intermediate-process, or final-input granularity yourself.
- Is benchmark absence being reported as absence rather than benchmark-level quality?
- Is mechanical validity being kept separate from evidence review, benchmark review, and playtesting?

### 7. Emit and validate the handoff artifact

Start from [chapter-design.example.yaml](assets/chapter-design.example.yaml). Keep the artifact platform-independent.

Run:

```bash
uv run python .agents/skills/design-modpack-quests/scripts/validate_design.py <chapter-design.yaml>
```

Do not report a mechanically valid semantic graph if parsing, schema, reference, cycle, coverage, or platform-neutrality validation fails. The validator proves only those mechanical properties. Fix design-owned defects; return intent, fact, or progression defects to their owner.

Record separate `quality_state` values for `evidence`, `benchmark`, and `playtest`. Use `unavailable` for a missing benchmark and `untested` before player observation; never convert either into a general pass.

### 8. Hand off without semantic mutation

Pass the validated artifact to `review-ftb-quest-presentation` and `manage-ftb-quests` when implementation is requested. Downstream skills may choose wording, geometry, tracking proxies, and serialization, but must return any proposed change to goals, dependencies, completion, optionality, or reward intent.

## Required report

Return:

1. approved intent reference;
2. coverage ledger;
3. benchmark evidence and transfer limits;
4. rule-behavior-experience model;
5. semantic quest graph and freedom decisions;
6. completion and reward review;
7. design-gate and deterministic validation results;
8. unresolved playtest hypotheses;
9. validated platform-independent artifact when implementation was requested.

Never claim that a chapter is fun, clear, or appropriately paced without player evidence.
