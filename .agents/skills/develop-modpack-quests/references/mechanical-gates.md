# FTB Quests mechanical gates

These gates validate representation and transformation. They do not judge progression, balance, layout, or UI/UX.

## Static integrity

Require all of the following before installation:

1. Every SNBT file passes parse-dump-parse and SNBT-to-typed-IR-to-SNBT equivalence.
2. Persistent IDs are valid positive signed Java-long hexadecimal values and unique across chapters, quests, tasks, rewards, images, and links.
3. Every dependency resolves and the quest graph is acyclic.
4. Every required locale contains non-empty chapter and quest titles in the localization layout read by the exact installed FTB Quests release.
5. Coordinates, sizes, image geometry, and dependency control points retain their required NBT types.
6. Tasks and rewards have valid IDs, non-empty types, and supported field encodings.
7. Every dependency control-point entry refers to an actual dependency and contains exactly four doubles.
8. A semantic inspection report matches the explicit caller-authored intent.
9. Every FTB quest key, dependency, and optional flag exactly matches the approved semantic design artifact.

Node overlaps, line crossings, edge lengths, clusters, visual hierarchy, and benchmark similarity are design concerns owned by the calling agent. The tool may report geometry and render an approximate preview, but those diagnostics are not mechanical pass/fail gates.

## Resource integrity

Check referenced item, entity, advancement, image, and structure resource IDs against the exact installed JARs and datapacks. File presence is evidence of a valid reference, not evidence that the quest is useful or balanced.

## Runtime integrity

Build into staging and install into a disposable pack instance. Start the exact server profile, confirm FTB Quests reports the expected object counts, stop it cleanly, copy its saved quest root, and run `runtime-diff`.

Fail on parser errors, unknown task or reward types, missing registry objects, changed IDs, dropped dependencies, changed localization, changed tasks or rewards, changed geometry, changed images, or changed object counts.

Runtime equivalence proves that FTB Quests preserved the authored data. It does not prove visual quality, progression quality, balance, or playability.

## Version-control integrity

Review a semantic diff before the textual SNBT diff. Confirm that released IDs did not change unintentionally. Run `packwiz refresh`, pack validation, `git diff --check`, and the project's server smoke test after installation.

Never overwrite the original source or quest directory during compilation. Keep benchmark packs outside the repository and do not commit third-party quest data.
