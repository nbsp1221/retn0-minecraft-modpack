# Quest graph visual grammar

## Define the grammar first

Assign meaning consistently within a chapter. Define:

- primary reading direction;
- entry and completion landmarks;
- main-path, optional, reference, and challenge treatments;
- shape semantics;
- size tiers;
- cluster boundaries;
- icon selection rules;
- dependency-line routing policy.

Do not use every available shape. A smaller consistent vocabulary is easier to learn than decorative variety.

## Layout process

1. Place entry, major milestones, and completion node.
2. Lay out the critical path with a stable reading direction.
3. Add teach-practice-proof clusters near the capability they explain.
4. Place optional branches visibly off the main path without resembling required detours.
5. Add joins only where systems truly integrate.
6. Route long or crossing edges with control points after node placement stabilizes.
7. Add chapter images or labels only when they improve structure or orientation.

Prefer short forward edges and visible local grouping. Avoid long diagonal lines across unrelated clusters, backtracking edges, accidental alignment that implies dependency, and nodes whose icons or borders overlap.

## Hierarchy

Use size and shape to communicate role before the player reads text. A useful hierarchy commonly distinguishes:

- small supporting or optional detail;
- ordinary actionable quest;
- system hub or integration point;
- chapter milestone or final destination.

The exact mapping belongs to the chapter's grammar and benchmark evidence. Do not impose a global mapping without checking existing pack conventions.

Icons should identify the goal at normal zoom. Avoid visually similar icons for adjacent nodes when they represent different actions. Verify missing textures, invalid resource IDs, misleading auto-selected task icons, and localization-dependent text images.

## Rendered review

Review at two scales:

- **Overview:** the full chapter or primary route is visible.
- **Working zoom:** icons, locks, shapes, and nearby dependencies are readable as during normal use.

Compare the proposal and benchmark under equivalent rendering conditions. Inspect unlocked and locked states when available.

Record:

- confirmed strengths;
- confirmed defects;
- inferred risks that require the client;
- repairs in priority order.

## Objective diagnostics

Automated checks may report overlaps, edge crossings, excessive edge length, reverse edges, disconnected nodes, unreadable icon resources, missing localization, and inconsistent role styling. Treat thresholds as chapter-specific evidence, not universal aesthetics.

Passing diagnostics does not approve UI/UX. Failing a sound structural invariant is actionable before client playtesting.
