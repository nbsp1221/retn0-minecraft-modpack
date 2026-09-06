---
name: design-modpack-progression
description: Design and audit evidence-backed Minecraft modpack progression at the campaign, era, capability, process, and gate level. Use when defining the main industrial flow, deciding how installed mods connect, applying recognizable real-world process logic, calibrating difficulty from benchmark packs, identifying bypasses, or producing an approved progression contract before recipes and quests are implemented.
---

# Design Modpack Progression

Design the game loop above recipes and quests. Convert approved product intent plus verified pack facts into a progression contract that implementation skills can execute.

## Responsibility boundary

Own:

- campaign and era roles, entry states, exit capabilities, and milestone projects;
- how installed systems form one progression rather than isolated mod checklists;
- gate rationale, process sequencing, automation incentives, throughput and yield targets;
- recognizable industrial realism as a gameplay abstraction;
- benchmark-based difficulty calibration and bypass analysis;
- the smallest justified recipe-change set and quest-teaching requirements.

Do not own:

- pack facts not established by `query-modpack-facts`;
- KubeJS, datapack, SNBT, coordinates, localization encoding, or runtime implementation;
- arbitrary product policy, mod-list changes, or new restrictions outside approved intent;
- exact numeric tuning unsupported by recipes, process data, or role-matched benchmarks.

Treat realism and difficulty as review lenses on the same progression decision. Do not produce separate contradictory designs and merge them afterward.

## Required inputs

Read before designing:

1. repository instructions and [the product contract](../../../docs/product-contract.md);
2. current installed mod set and existing custom recipes or quests in scope;
3. a fact dossier from `query-modpack-facts` for every required capability and candidate bypass;
4. actual recipe and quest data from role-matched benchmark packs;
5. known multiplayer, world-lifetime, and playtest constraints.

If approved intent exists only in stale or contradictory notes, stop and report the conflict. Historical implementation claims do not override current files.

## Reference integrity

Make the contract usable without memory-based correction:

- lead with the player capability flow, then provide exact process reference;
- give one transformation family per field or table: primary production, recycling, alloying, and later-era boundaries are distinct;
- distinguish `implemented`, `removed`, `not provided`, `future design`, and `unknown`; never collapse them into `blocked`, `unavailable`, or an empty cell;
- keep verified mechanics, design rationale, machine acceptance, and subjective playtest questions in separate sections;
- keep exact quantities in one source and generate repeated views from it;
- stop design work when the reference contradicts current pack evidence or cannot explain a required route end to end.

Use game-design theory as a lens for deriving hypotheses, not as proof that a mechanic is fun. Use runtime evidence to prove reachability and quantities, benchmark practice to justify candidate patterns, and player observation to judge experience.

## Core workflow

1. Lock one vertical slice: current player capability, desired new capability, and why it matters to the campaign.
2. Build a capability map from verified processes and machines, including acquisition, manual fallback, automation, scale, logistics, and byproducts.
3. Prove bootstrap reachability from the exact entry capability to the milestone. Trace the first producer of every required machine, tool, and catalyst; reject vague placeholders such as “enough early components.” Return circular or unsupported acquisition to the fact owner.
4. Read [design-lenses.md](references/design-lenses.md) and apply experience, realism, difficulty, multiplayer, and bypass lenses to the same candidates.
5. Compare role-matched benchmark implementations. Copy no recipe or burden merely because a famous pack uses it; identify the design problem it solves.
6. Select the least invasive gate that creates the intended learning and automation pressure. Preserve mod defaults when they already produce the desired flow.
7. Trace all required and obvious alternate routes in the fact graph. Separate intended alternatives from progression bypasses.
8. Define measurable acceptance criteria and unresolved evidence gaps.
9. Write the contract using [progression-contract.md](references/progression-contract.md) and verify that a reader can answer the current route, removed alternatives, next capability, and unresolved decisions without consulting another document.

## Decision rule

Decide ordinary process ordering, gate placement, and benchmark-backed tuning autonomously inside approved product intent. Ask the user only when a choice changes product identity, scope, mod pillars, persistent world commitments, or an explicit policy.

Stop instead of guessing when facts are insufficient to establish reachability, burden, a key dependency, or a bypass. State the missing evidence and the cheapest way to obtain it.

Treat existing quests as observations of the current implementation, not approved progression truth. They may reveal prior intent or defects, but they cannot establish the new contract unless tracked product intent or the user explicitly approves them.

Do not claim that a proposal is easier, harder, faster, slower, or equally demanding relative to a benchmark from one quest task, one recipe, node count, or visual complexity. A relative difficulty claim requires comparable evidence for material burden, manual repetitions, machine and infrastructure prerequisites, time or throughput, failure cost, and multiplayer sharing across the relevant slice. Otherwise report the comparison as unknown and use the benchmark only for the specific pattern actually observed.

## Handoff

Pass approved recipe deltas to `manage-modpack-recipes`. Pass player-facing learning and proof requirements to `develop-modpack-quests` only after the progression contract is coherent. That workflow obtains explicit chapter intent before semantic quest design.

Do not let quest structure define the game progression retroactively. A quest may teach or expose a gate; it cannot make an unsupported recipe path real.
