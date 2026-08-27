---
name: review-ftb-quest-presentation
description: Review and revise player-facing FTB Quests presentation without judging the underlying game design. Use for title, subtitle, description, Korean or English naturalness, translationese, information hierarchy, implementation-language leakage, text density, graph readability, visual grouping, shapes, icons, dependency-line presentation, or rendered UI review. Require evidence for added explanation and prefer the smallest sufficient presentation.
---

# Review FTB Quest Presentation

Review what the player reads and sees. Do not redesign what the player must do.

Use this skill twice for authored quest work:

1. review source copy and presentation intent before compilation;
2. review the compiled render before installation.

`design-modpack-quests` owns the game-system intent. `manage-ftb-quests` owns deterministic encoding and mechanical validation. This skill owns presentation review and returns defects to the appropriate owner.

## Responsibility boundary

Own:

- player-facing title, subtitle, description, terminology, tone, and information hierarchy;
- Korean and English naturalness, semantic correspondence, and official visible names;
- detection of translationese, implementation vocabulary, design notes, speculative warnings, and repeated boilerplate in player copy;
- rendered graph readability, visual grouping, reading direction, hierarchy, proximity, text fit, icon recognition, and dependency-line presentation;
- evidence-bounded presentation findings and the smallest justified revision.

Do not own:

- whether the quest objective is fun, necessary, or appropriate for the pack;
- progression, difficulty, repetition burden, target selection, rewards, balance, or prerequisite truth;
- task-proof strength except when the visible wording claims something the represented task does not show;
- SNBT parsing, IDs, localization-key encoding, schema validation, or runtime equivalence;
- arbitrary lore, product policy, terminology, or explanations absent from approved intent and observed player need.

Do not add or remove a gameplay dependency to improve appearance. You may report that its current presentation implies the wrong relationship and return the semantic question to `design-modpack-quests`.

## Core rule: additions carry the burden of proof

Start from the shortest established wording and visual grammar that communicates the approved intent. Preserve approved pack voice and existing player terminology.

Add explanatory copy or visual decoration only when evidence shows that it is needed for at least one of these reasons:

- the player must make a decision now;
- the normal task, reward, or dependency UI does not expose required information;
- omission risks a material or irreversible consequence;
- behavior differs from an established in-game expectation;
- observed play identifies a concrete misunderstanding;
- an approved, role-matched house or benchmark pattern solves the same presentation problem.

A verified implementation fact is not automatically player-facing information. Absence of evidence for confusion is not proof that wording is clear, but it is also not permission to invent preventive explanation.

Do not impose universal character limits, sentence limits, banned-word lists, shape counts, or graph-density targets. Counts locate differences and repetition; they do not establish quality.

Do not set per-quest `optional: true`, even in an optional chapter. It adds repeated UI noise without a needed progression effect; express optionality through chapter placement and dependencies.

## Required inputs

Obtain what exists from this list and name any missing evidence:

1. approved semantic quest design and presentation intent;
2. current or proposed localized source for every visible locale;
3. existing pack voice and terminology, preferably from the same chapter role;
4. exact task, reward, dependency, visibility, and optionality shown by the installed FTB Quests version;
5. complete rendered views in every required locale at overview and normal working zoom;
6. locked, unlocked, completed, and selected-node client states when they affect the claim under review;
7. exact benchmark revision and rendered evidence when a benchmark is used;
8. observed player behavior when making a comprehension claim.

Do not treat an approximate renderer as proof of client-only behavior. Use `manage-ftb-quests` for lossless inspection and rendering diagnostics, and use the actual client when auto-generated labels, tooltips, locks, selection panels, or state styling matter.

## Review workflow

### 1. Freeze game intent

Record the approved objective, tasks, rewards, prerequisites, optionality, and target audience without reevaluating them. If those inputs conflict, return the conflict to `design-modpack-quests` instead of hiding it with copy.

### 2. Establish the baseline

Identify the smallest approved existing wording and visual convention for the same role. Separate observed source text and layout from an interpretation of why they work. Do not replace an established concise baseline merely to make every authoring field non-empty.

### 3. Audit player-facing copy

Read [copy-and-localization.md](references/copy-and-localization.md) completely.

Inventory title, subtitle, description, task text, reward text, and visible labels. For each non-trivial phrase, identify:

- the player question it answers;
- the evidence that the answer must appear here;
- whether the UI already answers it;
- whether the phrase uses player vocabulary or internal implementation language.

Remove unsupported explanation before rewriting it. Prefer deletion over polishing a sentence that has no player-facing purpose.

### 4. Review Korean and English independently

Treat Korean as native player copy, not as a literal rendering of English. Verify semantic correspondence after each locale reads naturally on its own. Check official visible names against the exact installed resources or approved terminology.

Never avoid Korean particles by replacing a direct instruction with vague success language. Never preserve awkward source syntax merely to keep sentence structure parallel across locales.

### 5. Review field roles

Use visible fields deliberately:

- **title:** identifies the target, action, destination, or milestone;
- **subtitle:** adds a distinct orientation cue that the title and standard UI do not provide;
- **description:** supplies necessary context, instruction, consequence, or limitation that remains unavailable elsewhere.

Optional fields may remain absent. Repeating the same count, target, restriction, or reward policy across fields requires point-of-use evidence.

### 6. Review presentation intent

Inspect the authored reading direction, hierarchy, groups, shape and size semantics, icons, labels, and line routing before compilation. Flag visual distinctions that exist only in the author's explanation but have no visible cue.

### 7. Review compiled rendering

Read [rendered-ui-review.md](references/rendered-ui-review.md) completely. Review every required locale at overview and working zoom. Compare intended meaning with the actual rendered relationship; do not approve a graph from overlap and crossing counts alone.

### 8. Make the smallest justified repair

Preserve IDs and gameplay semantics. Change only presentation fields necessary to resolve evidenced defects. Do not add lore, categories, labels, warnings, or visual ornament as compensation for uncertainty.

Edit authored YAML or semantic design artifacts when implementation is requested. Never hand-write or regex-edit generated SNBT.

### 9. Re-review after compilation

A source-copy pass cannot approve text fit or graph perception. A rendered pass cannot prove comprehension. Repeat only the affected checks after revision and state what remains client- or playtest-dependent.

## Gates

### Copy gate

- Every visible field has a distinct player-facing job.
- Every explanatory sentence has a cited need or is removed.
- Standard task and reward UI is not redundantly narrated without evidence.
- Internal APIs, fake-player concepts, graph semantics, validation terminology, and negative assurances do not leak into copy unless they are established player-facing rules needed at that point.
- Repeated text is justified at each point of use rather than generated for template completeness.
- The copy does not claim stronger completion evidence than the visible task represents.

### Localization gate

- Korean and English convey the same approved goal and material limitation.
- Each locale is natural independently; literal structural correspondence is not required.
- Korean particles, spacing, register, imperatives, and noun phrases are natural.
- Official names and the policy for untranslated proper nouns are consistent.
- Mixed-language labels are intentional, not an artifact of source-language reuse.

### Visual gate

- Entry, reading direction, groups, branches, joins, and endpoints are perceptible at the relevant scale.
- Shape, size, spacing, labels, icons, and lines communicate the documented grammar consistently.
- Proximity and alignment do not imply false grouping or dependency.
- Titles, labels, icons, locks, and lines remain readable in every required locale and reviewed state.
- Confirmed defects, renderer limitations, and client-only risks remain separate.

### Evidence gate

- Exact strings and visible states support wording findings.
- Source data supports graph and field-role findings.
- Screenshots or DOM geometry support only what they visibly establish.
- Counts support only quantity and repetition findings.
- Player comprehension or preference is not claimed without player evidence.
- Benchmark patterns include an exact source and the presentation problem they address.

## Required report

Return:

1. scope and frozen game intent;
2. evidence reviewed and missing evidence;
3. exact confirmed defects, with quoted strings or visible locations;
4. inferred risks kept separate from confirmed defects;
5. Korean and English findings;
6. overview and working-zoom graph findings;
7. the minimal proposed or applied presentation changes;
8. checks repeated after revision;
9. anything that still requires the actual client or player observation.

Do not summarize a review as merely “clean,” “intuitive,” or “better.” State exactly what the evidence proves and what it does not.
