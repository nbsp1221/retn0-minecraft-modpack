# Minecraft mod identity knowledge base

This directory identifies Minecraft projects without relying on a model's memory or guesses from display names. It is an entity registry and relationship graph, not an installation manifest, release database, popularity ranking, or exhaustive prose encyclopedia.

## Lookup workflow

1. Inspect the relevant `<pack-root>/mods/*.pw.toml` file when the project is part of a managed pack. Managed roots use `packs/<compatibility-line>/` or `stacks/<stack-name>/pack/` during the layout migration.
2. Look up the exact provider project ID in `entities/*.jsonl`; use names and aliases only when no ID is available.
3. Read the matching entity's stable identity, kind, ecosystems, disambiguation notes, review state, and evidence.
4. Read matching project-level relationships from `relations/*.jsonl` when relationships matter.
5. Treat `indexed` records as identity pointers, not fully reviewed domain claims. Treat `needs_review` and `unresolved` records as explicitly uncertain.
6. Verify release-specific Minecraft versions, loaders, files, sides, and dependencies from the exact official release at decision time.

Useful searches:

```bash
rg -i 'codechicken|242818|CCL' docs/mod-knowledge
rg -F '"from":"cf:project:242818"' docs/mod-knowledge/relations
rg -F '"to":"cf:project:242818"' docs/mod-knowledge/relations
```

## Data layout

- `schema.json` defines the record shapes and controlled values.
- `entities/*.jsonl` contains one resolved project entity per line. Files are alphabetic write shards, not ecosystem boundaries.
- `relations/*.jsonl` contains stable project-level relationships. A relation belongs to the shard containing its `from` entity.
- `unresolved.jsonl`, when present, records observations that cannot yet be mapped safely to one official project.
- The selected `<pack-root>/mods/*.pw.toml` records remain the source of truth for artifacts installed by a managed pack.

An entity may belong to any number of ecosystems. Ecosystem names are discovered from the projects and are not limited to a predetermined taxonomy.

## Growth policy

The registry grows outward from exact projects, not from a fixed category list or a per-category quota.

1. Identify artifacts already present in the pack by provider project ID.
2. Follow stable project-level links to add-ons, integrations, libraries, APIs, families, ports, forks, predecessors, and successors.
3. Add separate records for names that are commonly confused or reused by different provider projects.
4. Add established ecosystem anchors when they materially improve identification of nearby projects.
5. Repeat from the new records while official evidence exposes additional high-signal identity links.

A research wave ends when its reviewed high-signal frontier is exhausted. It does not imply that every Minecraft project has been cataloged.

## Evidence policy

- Prefer primary distribution pages, official documentation, and upstream source repositories.
- Never merge CurseForge and Modrinth records by name alone. Add `same_project_as` only when official cross-links, the same upstream repository, matching authorship, or equivalent strong evidence establishes identity.
- Keep `identity` to a stable one-sentence description. Do not include release numbers, Minecraft compatibility, file IDs, download counts, or claims about current maintenance.
- Record an alias only when it is actually used for the project. Similar names belong in a reviewed `often_confused_with` relation or a disambiguation note.
- Store exact-file dependencies outside this stable graph. A `requires` relation is allowed only when official project-level evidence establishes a structural dependency.
- `verified` requires official evidence for the identity and kind. Otherwise use `indexed` or `needs_review`.

## Validation

Run:

```bash
python scripts/validate-mod-knowledge.py stacks/1.21.1/pack
```

The validator checks JSONL syntax, IDs, controlled values, duplicate provider IDs, relation targets, evidence requirements, volatile identity text, deterministic ordering, and coverage of the current packwiz project IDs.
