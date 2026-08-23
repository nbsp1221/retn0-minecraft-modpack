# FTB Quests quality gates

## Static gates

Require all of the following before installation:

1. Every SNBT file parses with type preservation.
2. Parse-dump-parse produces an identical typed AST.
3. IDs are valid and unique across chapters, quests, tasks, rewards, images, and links.
4. Every dependency resolves and the quest graph is acyclic.
5. Every required locale contains a non-empty chapter title and quest title in the localization layout read by the exact installed FTB Quests release.
6. Quest coordinates are NBT doubles and do not overlap at the same point.
7. Tasks and rewards have valid IDs and non-empty types.
8. Every dependency control-point entry refers to an actual dependency and contains four doubles.
9. The rendered graph has no accidental overlaps, unreadable clusters, or misleading line crossings.
10. A semantic inspection report matches the authored intent.

Warnings such as a root with no tasks, a disconnected optional quest, or a dense crossing may be intentional. Record the reason instead of suppressing the entire class of warning.

## Resource gates

Check referenced item, entity, advancement, image, and structure resource IDs against the exact installed JARs and datapacks. File presence is evidence, not proof of runtime registration. Keep runtime verification mandatory.

## Runtime gates

Build into staging, install into a disposable pack instance, and run `/ftbquests reload`. Fail on parser errors, unknown task/reward types, missing registry objects, dropped dependencies, or changed object counts.

Open every changed chapter in the client and confirm titles, descriptions, icons, node geometry, branch direction, lock state, lines, and rewards. Client inspection is the final visual authority; static rendering is an earlier defect detector.

## Version-control gates

Review a semantic diff before the textual SNBT diff. Confirm that released IDs did not change. Run `packwiz refresh`, pack validation, `git diff --check`, and the project's server smoke test after installation.

Never overwrite the original source or quest directory during compilation. Keep benchmark packs outside the repository and do not commit third-party quest data.
