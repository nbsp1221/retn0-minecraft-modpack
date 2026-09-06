# Quest copy and localization review

Use these as review lenses. They do not require every field, question, or revision step for every quest.

## Review information before prose

For every title, subtitle, description sentence, and custom visible label, write down:

1. the player question it answers;
2. why that answer is needed at this location;
3. what source establishes the answer;
4. whether standard FTB Quests UI already communicates it;
5. what happens if it is omitted.

Delete a phrase when it has no defensible player question. Do not improve its grammar first.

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
