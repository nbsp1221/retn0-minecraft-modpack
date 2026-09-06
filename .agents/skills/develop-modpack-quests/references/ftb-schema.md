# FTB Quests authoring schema

## Authority

Use the exact installed FTB Quests artifact and its matching official source as the schema authority. Distribution descriptions and old examples are not sufficient. FTB Quests serializes one SNBT file per chapter plus shared data, group, reward-table, and localization files.

The bundled compiler targets chapter authoring. It deliberately does not rewrite arbitrary shared files or losslessly decompile third-party chapters.

## Identity

For FTB Quests `2101.1.33`, persistent object IDs are uppercase 16-digit hexadecimal strings in the positive signed Java `long` range. The first digit must be `0` through `7`, and `0000000000000000` and `0000000000000001` are reserved. Values beginning with `8` through `F` match an unsigned 64-bit regex but fail the runtime's `Long.parseLong(value, 16)` call and may be regenerated, breaking localization and dependencies. Quest IDs and task/reward IDs are persistent player-progress identities. The compiler derives IDs from `namespace`, object kind, and stable semantic `key` using BLAKE2b with the high bit cleared unless an explicit valid ID is supplied.

Never change a semantic key after release merely to rename visible text. Visible titles belong in localization.

## Chapter fields

Required authoring fields:

- `schema_version`: must be `1`.
- `namespace`: stable pack-level ID namespace.
- `chapter.key`: stable semantic key.
- `chapter.filename`: safe output basename.
- `chapter.group`: existing FTB chapter-group ID.
- `chapter.order_index`: integer chapter order.
- `chapter.title`: locale-to-string map.
- `chapter.quests`: non-empty list.

Optional chapter fields include `id`, `icon`, `default_quest_shape`, `default_hide_dependency_lines`, `description`, and `images`.

## Quest fields

Every quest requires `key`, `position: [x, y]`, localized `title`, and at least one task. Optional fields include explicit `id`, localized `subtitle` and `description`, `shape`, `size`, `icon`, `optional`, `hide`, `visibility`, `tasks`, `rewards`, and `dependencies`.

`position`, `size`, image geometry, and Bézier control points compile as NBT doubles. Booleans compile as NBT booleans. Ordering and count values inferred from YAML integers compile as NBT integers unless an explicit typed wrapper is used.

## Dependencies and lines

Write each dependency as an object with `quest`, referring to another semantic quest key. Optional line fields are:

- `control_points`: exactly two `[x, y]` points. FTB stores these as four doubles under `dep_control_pts`, keyed by the resolved dependency quest ID.

The installed release stores dependency-line visibility at quest scope through `hide_dependency_lines`; it does not provide a per-edge hide flag. Put the verified quest-level field under quest `fields` when needed.

In `2101.1.33`, quest `fields.dependency_requirement: one_completed` accepts any listed prerequisite; the default is `all_completed`. Quest-level `fields.progression_mode: linear` can gate a return dimension task until a previous off-world quest completes without making an entire space chapter linear. These fields express actual prerequisites, not a recommended itinerary. `optional_task: true` marks an individual task as non-blocking; it is distinct from an optional quest.

Native chapter captions can use `images` with a localized title, `text_on_image: true` and transparent image alpha. The exact `ChapterImage` serializer writes `text_on_image` and `text_shadow` through `putBoolean`, producing NBT bytes in runtime-saved SNBT. `QuestLink` omits `size: 1` and reads absent size as 1. The runtime comparison normalizes these verified representations, while typed authoring round trips still preserve original types and semantic tests reject changed visibility or size.

The graph must be acyclic. Local references resolve within the compiled chapter. Cross-chapter references require an explicit top-level `external_quests` map from a qualified semantic key (`chapter.quest`) to an existing persistent quest ID. External keys cannot shadow local keys, and external IDs cannot alias generated objects. Compile against a staging base containing those targets, then validate the assembled global graph. The campaign validator checks external IDs against the owning authored source so a syntactically valid but stale ID cannot silently change the dependency.

## Tasks and rewards

Every task or reward requires a stable `key`, a `type`, and optional localized `title` and `fields`. The compiler supplies its stable `id` and `type`, then converts `fields` mechanically to SNBT.

Use ordinary YAML values for common data:

```yaml
fields:
  item:
    id: twilightforest:naga_trophy
    count: 1
```

Use an explicit wrapper when the exact NBT numeric type matters:

```yaml
fields:
  value: { $long: 1000 }
  chance: { $float: 0.5 }
  exact: { $double: 0.5 }
  enabled: { $bool: true }
```

Supported wrappers are `$byte`, `$short`, `$int`, `$long`, `$float`, `$double`, `$bool`, and `$string`. A wrapper object must contain exactly one key.

The compiler contains an exact `2101.1.33` scalar-type profile for built-in tasks and rewards. For example, an item task's top-level `count` becomes an NBT long while an item reward's `count` becomes an NBT integer. Unknown numeric fields on built-in types fail as likely typos. Numeric fields on addon-defined types require an explicit wrapper.

Task and reward `fields` remain version-sensitive. Verify addon fields and future built-in changes against the installed mod's Java implementation or a same-version in-game editor export. Never infer a field solely from an older modpack.

## Localization

For the installed FTB Quests `2101.1.33`, the compiler emits one flat file per locale:

- `lang/<locale>.snbt` containing chapter and quest translations.

Do not use `lang/<locale>/...` directories for this release. `TranslationManager` scans only direct `lang/*.snbt` files, so nested files parse successfully but are ignored at runtime and produce `Unnamed` UI entries. Other FTB Quests versions may use a different layout; inspect their matching official source before migrating.

For `2101.1.33`, `runtime-diff` normalizes known empty collections, an omitted item-task count of one, an omitted item-reward count of one for a one-item saved stack, and the runtime's contiguous chapter indices within each group. It still compares the actual chapter order, group membership, nondefault counts, dependencies, IDs, localization and other typed fields. Compare against files actually serialized with `ServerQuestFile.markDirty()` and `saveNow()`, not merely copied into the server directory.

Use the bundled `migrate-localization` command to flatten legacy shards. It copies the entire quest root into a new staging directory, preserves equal duplicate keys, rejects conflicting duplicate values, writes one file per locale, removes nested shards only in staging, and runs strict flat-layout validation.

Quest keys follow FTB Quests conventions:

- `quest.<quest-id>.title`
- `quest.<quest-id>.quest_subtitle`
- `quest.<quest-id>.quest_desc`

Require every locale listed in top-level `locales`. Missing or blank titles are build errors; descriptions may be omitted.

## Chapter images

Images require `key`, `position`, `size`, and `image`. Optional fields include explicit `id`, localized `title`, `rotation`, `color`, `alpha`, `order`, `dependency`, `position_locked`, and `text` settings. Dependency references use semantic quest keys and compile to FTB IDs.

Use chapter images as visual structure, labels, or decoration. Keep them separate from quest graph semantics.

## Native quest links

`chapter.quest_links` accepts `key`, `quest`, `position`, optional `id`, `shape` and positive `size`. The target is a local semantic quest key or an explicitly declared `external_quests` key. These compile to native `quest_links` records with `linked_quest` and double geometry. Links are navigation objects, not duplicate quests or tasks. The installed `2101.1.33` QuestLink serializer defines these fields.
