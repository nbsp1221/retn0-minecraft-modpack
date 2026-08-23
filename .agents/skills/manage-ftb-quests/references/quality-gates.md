# FTB Quests quality gates

## Static gates

Require all of the following before installation:

1. Every SNBT file passes both parse-dump-parse and SNBT-to-typed-IR-to-SNBT equivalence.
2. IDs are valid positive signed Java-long hex values and unique across chapters, quests, tasks, rewards, images, and links.
3. Every dependency resolves and the quest graph is acyclic.
4. Every required locale contains a non-empty chapter title and quest title in the localization layout read by the exact installed FTB Quests release.
5. Quest coordinates are NBT doubles and do not overlap at the same point.
6. Tasks and rewards have valid IDs and non-empty types.
7. Every dependency control-point entry refers to an actual dependency and contains four doubles.
8. The rendered graph has no accidental overlaps, unreadable clusters, or misleading line crossings.
9. A semantic inspection report matches the authored intent.

When the design intent names a benchmark chapter, run `compare-layout` against that exact chapter. Review node count, edge count, footprint per node, and nearest-neighbor spacing. These values detect major structural drift, but they are comparative evidence rather than universal pass/fail constants.

Warnings such as a root with no tasks, a disconnected optional quest, or a dense crossing may be intentional. Record the reason instead of suppressing the entire class of warning.

## Resource gates

Check referenced item, entity, advancement, image, and structure resource IDs against the exact installed JARs and datapacks. File presence is evidence, not proof of runtime registration. Keep runtime verification mandatory.

## Runtime gates

Build into staging and install into a disposable pack instance. Start the exact server profile, confirm FTB Quests reports the expected chapter and quest counts, stop the server cleanly, copy its saved quest root, and run `runtime-diff`. Fail on parser errors, unknown task/reward types, missing registry objects, changed IDs, dropped dependencies, changed localization, changed tasks or rewards, changed geometry, changed images, or changed object counts.

Open every changed chapter in the client and confirm titles, descriptions, icons, node geometry, branch direction, lock state, lines, and rewards. Client inspection is the final visual authority; static rendering is an earlier defect detector.

## Version-control gates

Review a semantic diff before the textual SNBT diff. Confirm that released IDs did not change. Run `packwiz refresh`, pack validation, `git diff --check`, and the project's server smoke test after installation.

Never overwrite the original source or quest directory during compilation. Keep benchmark packs outside the repository and do not commit third-party quest data.
