# FTB Quests authoring schema

## Authority

The compiler profile targets [FTB Quests 2101.1.41](https://maven.ftb.dev/releases/dev/ftb/mods/ftb-quests/2101.1.41/ftb-quests-2101.1.41-sources.jar). Run `quest_tool.py doctor <pack-root>` against the selected packwiz metadata. On a version mismatch, check the matching JAR and official serializers before updating the profile. FTB Quests serializes one SNBT file per chapter plus shared data, group, reward-table, and localization files.

The bundled compiler targets chapter authoring. It deliberately does not rewrite arbitrary shared files or losslessly decompile third-party chapters.

## Identity

Persistent object IDs are uppercase 16-digit hexadecimal strings in the positive signed Java `long` range. The first digit must be `0` through `7`, and `0000000000000000` and `0000000000000001` are reserved. Values beginning with `8` through `F` match an unsigned 64-bit regex but fail the runtime's `Long.parseLong(value, 16)` call and may be regenerated, breaking localization and dependencies. Quest IDs and task/reward IDs are persistent player-progress identities. The compiler derives IDs from `namespace`, object kind, and stable semantic `key` using BLAKE2b with the high bit cleared unless an explicit valid ID is supplied.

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

Chapter and quest `icon` and task and reward `fields.icon` accept an item ID or an item mapping in YAML. FTB reads the compiled icon as a single-item compound and drops a bare string on save. Omit `count` on icons. Keep quantities on the actual task or reward.

## Quest fields

Every quest requires `key`, `position: [x, y]`, localized `title`, and at least one task under `tasks`. Optional fields include explicit `id`, localized `subtitle` and `description`, `shape`, `size`, `icon`, `optional`, `rewards`, `dependencies` and `fields`.

`position`, `size`, image geometry, and Bézier control points compile as NBT doubles. The authoring model preserves booleans and defaults YAML integers to NBT integers unless the scalar profile or a typed wrapper specifies another type.

## Dependencies and lines

Write each dependency as an object with `quest`, referring to another semantic quest key. Optional line fields are:

- `control_points`: exactly two `[x, y]` points. FTB stores these as four doubles under `dep_control_pts`, keyed by the resolved dependency quest ID.

The quest's `fields.hide_dependency_lines` sets the default for incoming lines. The native `dep_line_visibility` compound on quests and links overrides individual lines by prerequisite ID. A true value shows the line and a false value hides it. Neither changes the prerequisite. Under quest `fields.dep_line_visibility`, use quoted persistent IDs as keys and booleans as values. The runtime saves these as NBT bytes. Link authoring exposes only the fields listed below.

Quest `fields.dependency_requirement: one_completed` accepts any listed prerequisite. The default is `all_completed`. Quest-level `fields.progression_mode: linear` can gate a return dimension task until a previous off-world quest completes without making an entire space chapter linear. Use these fields only for actual prerequisites. Task `fields.optional_task: true` marks an individual task as non-blocking.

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

The scalar profile encodes an item task's top-level `count` as an NBT long and an item reward's `count` as an NBT integer. Currency reward `amount` and table reward `table_id` use longs. Unknown unwrapped numeric fields on profiled types fail as likely typos. Numeric fields on addon-defined types require an explicit wrapper.

An `interaction` task stores strings `interaction_type` and `to_interact`. The types are `block`, `block_tag`, `block_state`, `entity_type` and `entity_type_tag`. Matching an interaction alone cannot confirm a machine's output or sustained operation.

Task and reward `fields` remain version-sensitive. Verify addon fields and future built-in changes against the installed mod's Java implementation or a same-version in-game editor export. Never infer a field solely from an older modpack.

## Localization

The compiler emits one flat `lang/<locale>.snbt` per declared locale. When replacing a chapter with `compile --base`, it removes obsolete translations for that chapter's quests, tasks, rewards and images, including objects removed entirely. External references do not confer ownership of translations.

Do not use `lang/<locale>/...` directories for this release. `TranslationManager` scans only direct `lang/*.snbt` files, so nested files parse successfully but are ignored at runtime and produce `Unnamed` UI entries. Other FTB Quests versions may use a different layout; inspect their matching official source before migrating.

`runtime-diff` normalizes known empty collections, an omitted item-task count of one, an omitted item-reward count of one for a one-item saved stack, and the runtime's contiguous chapter indices within each group. It still compares the actual chapter order, group membership, nondefault counts, dependencies, IDs, localization and other typed fields. Compare against files actually serialized with `ServerQuestFile.markDirty()` and `saveNow()`.

Quest keys follow FTB Quests conventions:

- `quest.<quest-id>.title`
- `quest.<quest-id>.quest_subtitle`
- `quest.<quest-id>.quest_desc`

Require every locale listed in top-level `locales`. Missing or blank titles are build errors; descriptions may be omitted.

## Chapter images

Images require `key`, `position`, `size`, and `image`. Optional fields include explicit `id`, localized `title`, `rotation`, `dependency` and `fields`. Put native image settings such as `text_on_image` under `fields`. Dependency references use semantic quest keys and compile to FTB IDs.

Use chapter images as visual structure, labels, or decoration. Keep them separate from quest graph semantics.

## Native quest links

`chapter.quest_links` accepts `key`, `quest`, `position`, optional `id`, `shape` and positive `size`. The target is a local semantic quest key or an explicitly declared `external_quests` key. These compile to native `quest_links` records with `linked_quest` and double geometry. Links navigate to existing quests without duplicating their tasks.
