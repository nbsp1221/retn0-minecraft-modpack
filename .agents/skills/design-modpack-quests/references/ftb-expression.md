# FTB Quests expression model

## Establish exact capabilities

Treat the installed FTB Quests artifact, matching official source, and same-version editor output as authority. Task types, reward fields, visibility behavior, localization layout, and addon integrations are version-sensitive.

Before design projection:

1. Read the exact FTB Quests `.pw.toml` and installed JAR.
2. Read `.agents/skills/manage-ftb-quests/references/schema.md` from the repository root.
3. Run `manage-ftb-quests` doctor and inspection commands when implementation is in scope.
4. Inspect addon-defined task and reward types before using them.

Do not hardcode a capability merely because an older pack used it.

## Representation layers

FTB Quests normally offers four relevant layers.

### Graph and gating

- dependencies and dependency-requirement modes;
- minimum required dependencies and mutually exclusive branches when supported;
- optional, hidden, and visibility behavior;
- sequential tasks;
- hidden dependency or dependent lines;
- routed dependency lines and chapter links where supported.

Use a dependency only for a real prerequisite. Visual grouping must not create false progression semantics.

### Completion tasks

Typical built-in categories include item or fluid possession/submission, energy or XP, dimensions, biomes, structures, locations, statistics, entity kills, advancements, observations, and manual checkmarks. The exact installed set is authoritative.

Choose by semantic fit, not authoring convenience.

### Rewards

Typical categories include items, experience, choice or random tables, loot, commands, toasts, currencies, and stages. Verify availability and multiplayer behavior in the installed version.

Rewards are game-economy decisions. Mechanical support does not imply balance safety.

### Presentation

Use coordinates, built-in or pack-provided shapes, size, icon and icon scaling, chapter images, localized title/subtitle/description, and dependency-line routing to express hierarchy.

Presentation cannot repair a false dependency or weak completion proof.

## Proof classification

For each quest, classify the task design:

| Class | Meaning | Required handling |
| --- | --- | --- |
| `direct` | The task observes the intended action or state | Explain why the semantics match |
| `proxy` | The task observes a consequence correlated with the intent | State what it cannot prove |
| `confirmation` | The player confirms an otherwise unobservable build or understanding | Phrase the confirmation precisely |
| `unsupported` | No honest representation exists | Redesign critical goals or document the limitation |

Examples:

- Owning a Mechanical Press is direct evidence of acquisition but not of using it.
- Submitting a useful batch of sheets is a proxy for a working pressing process unless recipe-origin tracking exists.
- A checkmark can honestly confirm that a rail route connects two named sites when the task system cannot inspect the route.
- A quest claiming to prove automatic throughput from a single retained item is unsupported as written.

## Handoff requirement

The semantic design must state desired topology, geometry, localization, task and reward intent explicitly. `manage-ftb-quests` may encode and validate these decisions but must not choose or reinterpret them.
