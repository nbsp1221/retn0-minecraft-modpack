---
name: develop-modpack-quests
description: Create, revise, audit, compile, and validate complete Minecraft modpack quest content, including semantic goals, dependencies, tasks, rewards, Korean and English copy, FTB Quests presentation, deterministic data, rendering, and runtime behavior. Use for any end-to-end quest chapter outcome or quest-quality repair.
---

# Develop Modpack Quests

Create quest content that fulfills the product contract and accurately represents the playable pack. Choose the quest count, decomposition, design process, dependencies, wording, rewards, layout, and implementation sequence. Do not require a separate approval step for ordinary quest decisions already delegated by the user.

## Outcome constraints

- Give required quests a useful player goal and a defensible role in learning, application, integration, exploration, or capability change. Avoid item catalogs and nodes justified only by installed content.
- Preserve legitimate solution freedom unless learning one exact interaction is the point.
- Represent the real completion state honestly. If FTB Quests can observe only a proxy, disclose the gap rather than silently weakening the goal.
- Keep dependencies consistent with actual production, new capabilities, essential learning, or verified game-mechanic prerequisites. Narrative and recommended order alone never justify mandatory dependencies.
- Write natural Korean and English with equivalent material meaning. Use layout, icons, shapes, and lines to make the semantic relationships readable.
- Treat fun, comprehension, pacing, and clarity as player-dependent hypotheses.

Obtain exact mechanics from current pack evidence. Resolve progression or recipe defects in the owning gameplay files rather than hiding them with quest text. Keep authored source separate from generated SNBT. Design the right campaign structure first; existing main chapters, keys and IDs must not constrain an authorized redesign. Afterward preserve identities where the completion meaning remains equivalent, and document intentional splits, replacements and progress implications.

For substantive content revisions, read [copy-and-localization.md](references/copy-and-localization.md) before choosing how to repair a guidance gap. Missing knowledge does not automatically call for more prose: compare removal, existing UI/in-game help, placement and wording changes. Review the revised player journey against the previous version and role-matched references, including burdens introduced by the repair. Closing the initial findings is not sufficient for acceptance.

For chapter restructuring, use the existing Workbench comparison signals as well as individual metrics. Investigate flagged changes before acceptance: map removed or merged goals to actual player actions, locate those actions in the candidate or later chapters, and verify claimed scope differences against the reference. Give the independent reviewer the signals and evidence, not a presumed justification. Report the triggering numbers, investigated cause, resulting change or evidence-backed reason to retain it, and unresolved uncertainty to the user. A clean geometry result or fewer words does not close a content-compression signal.

## Available knowledge and tools

Use only the references relevant to the current problem:

- [game-design.md](references/game-design.md), [intent-lenses.md](references/intent-lenses.md), and [automation-quest-patterns.md](references/automation-quest-patterns.md) offer optional design lenses, not a mandatory template.
- [benchmarking.md](references/benchmarking.md), [copy-and-localization.md](references/copy-and-localization.md), and [rendered-ui-review.md](references/rendered-ui-review.md) define evidence and review considerations.
- [ftb-schema.md](references/ftb-schema.md) and [mechanical-gates.md](references/mechanical-gates.md) define exact representation and integrity constraints for the installed FTB Quests format.
- [semantic-gates.md](references/semantic-gates.md) is a reviewer checklist, not a required work sequence.
- [chapter-intent.example.yaml](assets/chapter-intent.example.yaml), [chapter-design.example.yaml](assets/chapter-design.example.yaml), and [ftb-chapter.example.yaml](assets/ftb-chapter.example.yaml) are optional starting points.

The bundled tools validate semantic and generated content:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/validate_design.py <design.yaml>
uv run python .agents/skills/develop-modpack-quests/scripts/validate_design.py <design.yaml> --implementation <chapter.yaml>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_tool.py --help
python .agents/skills/develop-modpack-quests/scripts/copy_diagnostics.py --help
```

Compile to staging rather than overwriting source. Before installing changed quests, establish semantic alignment, schema and resource validity, localization completeness, typed round-trip integrity, and visual review in both locales. After installation, verify the exact server loads the intended data. Report renderer and client limitations instead of claiming unobserved parity.
