# Rendered FTB Quests presentation review

Use the checks relevant to the changed presentation. They describe evidence and failure modes, not a required authoring workflow.

## Use the highest-fidelity evidence available

Prefer the actual installed FTB Quests client for selection panels, generated task names, tooltips, locked and completed states, icon rendering, zoom behavior, and optional markers. Use the repository renderer for repeatable full-graph comparison and geometry diagnostics, while recording every known simplification.

Do not infer client behavior from raw SNBT or an approximate HTML render when the distinction affects the finding.

## Capture comparable views

For every required locale, capture:

- the whole chapter at overview scale;
- the normal working zoom used to inspect adjacent quests;
- selected-node detail when title, subtitle, description, task, or reward text is under review;
- locked, unlocked, completed, or optional states when their styling matters.

Keep viewport, zoom, font, locale, and state comparable across revisions and benchmarks. If they differ, describe the difference rather than presenting the images as controlled evidence.

## Review overview perception

Inspect what can be perceived before reading every label:

- entry point and primary reading direction;
- main route, independent groups, optional branches, joins, and endpoint;
- shape and size hierarchy;
- spacing and alignment that imply grouping;
- long, reverse, crossing, or visually detached edges;
- clusters that are meaningful only in author notes;
- empty space that aids grouping versus unexplained fragmentation;
- whether added labels clarify a real ambiguity or compensate for weak placement.

A graph with zero overlaps and crossings can still lack a visible reading order or imply false groups. Geometry diagnostics are necessary evidence for specific defects, not approval of the composition.

## Review working zoom

Inspect:

- recognizable icons at normal size;
- title and label fit in each locale;
- distinction among nearby targets with similar icons;
- dependency origin and destination;
- locks, optional markers, completion state, and selection emphasis;
- whether the selected panel repeats or contradicts graph text;
- whether standard task and reward widgets already expose information repeated in prose;
- text wrapping, clipping, glyph fallback, and font substitution.

DOM bounds can establish overlap in an HTML renderer. They cannot establish client glyph metrics, tooltip behavior, or player comprehension.

## Compare intent with visible cues

For every documented group or hierarchy level, identify its visible cue:

- position or spacing;
- line connection;
- shape or size;
- icon family;
- label or image;
- client state.

If a distinction exists only in design notes, report it as an unexpressed intent. Do not automatically add a label; first determine whether the distinction is needed by the player and whether simpler spacing or ordering expresses it.

## Separate finding classes

Report each item as one of:

- **confirmed defect:** directly visible or established by exact source and client behavior;
- **confirmed constraint:** an installed-client or renderer limitation that the design must respect;
- **inferred risk:** plausible but not established without another state, client capture, or player observation;
- **not a presentation issue:** belongs to objective, progression, balance, reward, or prerequisite design.

Examples of bounded claims:

- “The Korean title overlaps the adjacent node at this viewport” is a rendered finding.
- “The graph has no detected edge crossings” is a geometry result.
- “Players will understand the branch” requires player evidence and cannot be concluded from either result.

## Repair order

Prefer repairs in this order when semantics remain unchanged:

1. remove unnecessary text or decoration;
2. correct spacing, alignment, and local ordering;
3. clarify existing shape, size, icon, or line grammar;
4. route unavoidable long or crossing edges;
5. add a concise label only when a necessary distinction remains invisible.

Return any proposed semantic edge change, optionality change, or objective split to the semantic-design stage of `develop-modpack-quests`.

## Recheck

After a change, repeat the affected locale, zoom, and state under comparable conditions. Record the exact defect that is no longer present. Do not convert that observation into a general claim of beauty, clarity, or usability.
