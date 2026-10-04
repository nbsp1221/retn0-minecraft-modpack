# Quest copy and localization review

Use these as review lenses. They do not require every field, question, or revision step for every quest.

## Review information before prose

When adding or reorganizing player-facing information, check:

1. the player question it answers;
2. why that answer is needed at this location;
3. what source establishes the answer;
4. whether standard FTB Quests UI already communicates it;
5. what happens if it is omitted.

Delete a phrase when it has no defensible player question. Do not improve its grammar first.

For a reported guidance gap, identify the action the player cannot take and where the answer already exists before adding text. Distinguish an absent answer from an answer that is hard to find, arrives too early, contradicts a task, or requires an in-game demonstration. Consider deleting redundant expectations, using standard UI or a verified in-game guide, relocating information, and changing the task itself. When relocating help, check that players taking other permitted branches can still find it before its first use. Add prose when it supplies the missing decision or action at that point; do not require an essay documenting every alternative.

Facts commonly kept outside player copy include serializer behavior, internal team objects, fake-player classes, event attribution, graph independence, ID preservation, validation status, reward-economy rationale, and statements about systems the quest does not unlock. These can be necessary in exceptional cases, but verification alone does not make them necessary.

## Use progressive disclosure

Put information where it becomes actionable:

- chapter title and introduction: player promise and immediate orientation;
- quest title: target, action, destination, or milestone;
- subtitle: one distinct qualifier when it changes interpretation;
- description: context or limitation unavailable from the title and standard UI;
- task and reward widgets: counts, tracked objects, progress, and rewards they already display;
- design documentation: implementation semantics, proof limits, balance rationale, and validation evidence.

Do not make an introduction enumerate every downstream rule. Do not repeat a chapter-wide rule on every node unless the player must see it independently at that point and the UI provides no reliable shared location.

## Detect implementation leakage

Flag a phrase when understanding it requires knowledge of code, authoring schema, quest graph internals, server administration, or validation work rather than normal play.

Ask:

- Is this a term the installed game actually shows to players?
- Does the player act differently because of it now?
- Is it describing what the quest does, or how the implementation detects it?
- Is it assuring the player that an unadvertised feature does not exist?
- Was it added because the author verified the fact rather than because the player needs it?

Do not use a global banned-word list. Terms such as “team,” “contract,” or “automatic” can be valid when they are established by the game and necessary in context. Judge the information source and function, not the token.

## Keep field roles distinct

A title should normally stand on its own in the graph. A subtitle is not a second title or a compact implementation note. A description is not a prose duplicate of task count, dependency order, reward amount, and optional marker.

Look for:

- the same target and number in title, subtitle, description, and task widget;
- a description template repeated across many nodes with only a noun changed;
- global reward or progression policy repeated on each quest;
- negative statements about unrelated features;
- labels created solely to explain a layout that lacks visible grouping;
- every optional authoring field populated for symmetry.

Use repetition counts to locate templates. Read representative occurrences and their contexts before deciding whether repetition is necessary.

## Review Korean as original copy

Check:

- correct particles for the actual noun rather than particle-avoiding paraphrases;
- direct verbs instead of vague phrases such as succeeding at an action when the action itself is intended;
- natural spacing, counters, punctuation, and register;
- unnecessary nominalization and stacked noun modifiers;
- translated passive constructions and explicit subjects that Korean does not need;
- English technical nouns retained where the visible game uses a Korean term;
- inconsistent transliteration of mod, entity, item, dimension, and machine names;
- instructions that sound like developer documentation or server policy.

Read the Korean without looking at the English. If its meaning or tone is unclear alone, matching the English does not rescue it.

## Review English as original copy

Check:

- articles, number, capitalization, and idiomatic imperatives;
- noun strings copied from implementation identifiers;
- repeated policy clauses and defensive qualifications;
- false precision about task semantics;
- inconsistent official names;
- source-language structure preserved at the cost of natural English.

Read the English without looking at the Korean, then compare material meaning across locales.

## Distinguish material meaning from syntax

Locales must agree on:

- target and action;
- quantities when copy must state them;
- meaningful constraints and consequences;
- optional or required status when not otherwise visible;
- intended tone and role.

They do not need matching word order, sentence count, punctuation, honorific structure, or literal metaphors. Record an intentional adaptation when it changes imagery or tone significantly.

## Make evidence-bounded revisions

Prefer, in order:

1. remove unsupported information;
2. rely on standard visible UI;
3. reuse approved concise terminology;
4. move necessary information to its point of use;
5. rewrite only what remains.

After revision, report mechanical differences such as removed repetition or reduced fields only as differences. Do not claim improved comprehension, preference, or fun without observing players.

## Review the cost of a repair

Compare the whole changed chapter before and after, not only the nodes selected because they received fixes. Inspect ordinary objectives as well as the longest passages: individually defensible additions can collectively turn a production chapter into a manual. Use the actual reference's distribution of information, not one long reference help quest as permission to expand every objective. Keep necessary controls, hazards and independent process steps even when they increase length.

The reviewer needs the previous artifact, final candidate, role-matched reference text and the relevant operating facts. Ask for a verdict on the resulting player journey and newly introduced burdens before asking whether the author's finding list is closed. In the verdict, distinguish factual completeness, ability to find the next action, reading/repetition burden and visual fit. “It fits in the panel” or “each paragraph is useful” does not settle the other questions. A valid result can retain a long, reusable help passage and shorten ordinary goals; adding help nodes or relocating all text into subtitles is not an automatic solution.

When description volume changes substantially or length is questioned, inspect distributions and individual passages. The existing Workbench Metrics view includes per-locale description statistics; `scripts/copy_diagnostics.py` adds inspectable quest rows and explicit reference cohorts without a quality score:

```bash
python .agents/skills/develop-modpack-quests/scripts/copy_diagnostics.py <quest-data.json> --cohort retn0:02_create_ore_beneficiation.snbt --cohort cabin:stage_1.snbt --cohort statech:2__steam_age.snbt
```

Use the same locale and counting method across comparisons, retain the before result, and inspect a second locale independently. Missing translations are not empty descriptions; empty descriptions are not missing data. Report both separately. Compare chapter median/tail/total and the actual role of unusually long passages. An internal IQR outlier rule misses uniform chapter-wide growth, and a whole-pack average mixes different roles. Differences trigger judgment; neither a percentile nor a word limit automatically accepts, rejects or shortens a quest. Do not infer reading time or comprehension from character counts, or require new runtime launches merely to collect copy statistics.
