---
name: define-modpack-quest-intent
description: Elicit, distinguish, and lock the product intent for a Minecraft modpack quest chapter before semantic quest design begins. Use when a chapter purpose, desired player experience, entry or exit capability, required behavior, scope boundary, freedom, benchmark relationship, or failure condition is missing, inferred, disputed, or likely to change the resulting quest graph. Facilitate the smallest decision-ready conversation and produce an approved platform-independent chapter-intent contract; do not design quests, choose FTB presentation, or implement content.
---

# Define Modpack Quest Intent

Turn incomplete product direction into an explicit chapter contract. Act as a design facilitator: investigate facts, expose consequential choices, recommend a direction, and let the user own product intent.

## Responsibility boundary

Own:

- recovering existing approved intent before asking questions;
- distinguishing discoverable facts from product choices;
- identifying missing choices that would materially change the player experience or quest graph;
- presenting decision-ready alternatives with consequences and a recommendation;
- recording explicit approval, unresolved decisions, and design boundaries;
- producing or auditing a chapter-intent contract.

Do not own:

- pack facts that `query-modpack-facts` can establish;
- campaign gates or process order that `design-modpack-progression` must establish;
- quest nodes, semantic dependencies, completion requirements, or rewards;
- FTB task types, wording, layout, localization, SNBT, or runtime implementation;
- deciding that a recommendation or historical artifact is user approval.

Design heuristics are questions and rejection criteria, not substitutes for product intent.

## Authority order

Resolve conflicts in this order:

1. Explicit current user decisions.
2. Tracked approved product intent and progression contracts.
3. Verified current pack facts.
4. Role-matched benchmark evidence.
5. General game-design heuristics.

Never let a lower authority silently replace a higher one. Report a material conflict instead of recording both positions as if they were compatible.

## Required context

Inspect, without redesigning:

1. Repository instructions and current approved intent.
2. The relevant progression contract and its unresolved decisions.
3. A verified fact dossier for the chapter's required capabilities and candidate shortcuts.
4. Existing quest content as implementation or historical evidence, not automatic approval.
5. Role-matched benchmarks when the user named one or comparison would clarify a real decision.

Ask no question whose answer can be recovered reliably from these sources.

## Intent-readiness gate

Read [intent-lenses.md](references/intent-lenses.md). Determine whether the contract establishes:

- context and campaign role;
- target players and play context;
- primary purpose;
- player promise;
- desired player experience;
- entry knowledge and capability;
- exit capability;
- required player behavior or project;
- motivation or pressure that makes that behavior rational;
- prescribed elements and legitimate freedom;
- included and excluded scope;
- benchmark relationship;
- failure conditions and playtest hypotheses.

A blank field is not automatically blocking. It is blocking only when all are true:

1. At least two reasonable answers exist.
2. The choice would materially change the experience, scope, or semantic quest graph.
3. Evidence and existing approval do not resolve it.
4. Choosing provisionally would conceal a product decision as agent judgment.

Do not proceed to quest design while a blocking intent decision remains.

Treat every entry capability that affects reachability as consequential. Cite verified pack evidence or explicit approval for it. Do not approve a contract containing convenience assumptions such as “the team has enough early components.” Ask one decision-ready question when the missing capability has multiple materially different bootstrap solutions.

When the intent requires independent or visible branches, name the branch boundaries explicitly. If raw inputs, intermediate processes, and final assembly inputs yield multiple reasonable groupings that would change the quest graph, ask which grouping the player must perceive; do not choose the granularity implicitly.

## Collaborative decision workflow

### 1. Recover and separate

Produce a compact readiness view containing:

- `approved`: explicit decisions and their source;
- `verified`: discoverable facts relevant to the choice;
- `recommended`: agent proposals with rationale;
- `unresolved`: only material product decisions.

Do not repeat settled questions.

### 2. Ask the smallest useful question

Ask one decision at a time unless tightly coupled decisions are easier to understand together. Provide two or three materially distinct options, their player-experience consequences, and a recommendation grounded in the approved direction.

Bad: `How should this chapter work?`

Good: `Should this chapter prove continuous Kinetic Mechanism supply or broad Create competence? The first preserves CABIN's converging production-line experience but is longer; the second is shorter but shifts the chapter toward a tutorial. The approved factory-design fantasy favors the first.`

Do not ask the user to choose resource IDs, recipes, platform fields, or other discoverable implementation details.

### 3. Record the decision

Update the contract after each answer. Replace superseded text; do not accumulate a decision log inside the contract. Keep recommendations distinct until the user explicitly approves them.

### 4. Close the contract

Start from [chapter-intent.example.yaml](assets/chapter-intent.example.yaml). Templates and new contracts default to `status: draft`. Set `status: approved` only when every blocking decision is resolved by explicit user approval or an already tracked approved source.

Give each required behavior a stable `key` and a player-facing `statement`. Downstream quest coverage references the key; the statement preserves the approved intent.

Before handoff, verify that a reader can answer:

- why the chapter exists;
- what the player should experience and do;
- what changes between entry and exit;
- what is deliberately forced or left open;
- what the chapter must not become;
- what evidence would show the design failed.

## Output behavior

When blocked, return:

1. the established context in no more than a few lines;
2. one decision with options, consequences, and recommendation;
3. the fact that quest design is intentionally paused.

When ready, return the approved intent contract and hand it to `design-modpack-quests`. Do not create quest nodes in this skill.
