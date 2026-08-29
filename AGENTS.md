# AGENTS.md

## Project purpose

This repository manages a Minecraft modpack, not Minecraft mod source code. The goal is a long-lived multiplayer pack where technology and automation drive progression, while exploration, building, atmosphere, and daily-life content support that core.

The intended technology pillars are Create, Immersive Engineering, Mekanism, and Immersive Railroading. Magic should remain optional and must not bypass or trivialize the technology progression. Quests should provide clear staged goals and may gate major systems.

## Recovery principle

- Optimize for practical recovery with minimal complexity, not bit-for-bit reproduction or proof that a restored environment is identical.
- Keep the packwiz definition and intentionally managed configuration in Git; keep worlds and runtime backups outside Git. A normal recovery is checking out the pack, downloading it with existing tools, restoring the world, and continuing play.
- Verify only what protects the existing world from material data loss, such as missing required mods or destructive registry removal. Do not add provenance systems, duplicate lock data, or bespoke reproducibility checks unless the user explicitly requests them.

## Source of truth

- Treat `stacks/<stack-name>/pack/` as the current managed packwiz-root layout. Tooling retains `packs/<minecraft-version>/` only for transitional input compatibility; do not create new roots there. An operated stack co-locates its Compose application under `server/` and keeps generated Minecraft state under ignored `server/data/`. Read each pack root's `pack.toml` for the Minecraft version, mod loader, and pack metadata; directory labels are organizational keys, not metadata authority.
- Treat each pack's `mods/*.pw.toml` file as the exact source of truth for one downloadable artifact. The metadata filename is not authoritative; inspect its `name`, `filename`, source project, version/file identifier, hash, and `side`.
- Treat each pack's `index.toml` as generated output. Never edit it manually.
- Treat `stacks/1.21.1/pack/sources/progression/metallurgy.yaml` as the only source of truth for the approved early-metal progression reference. Keep primary production, alloying, later-era boundaries, machine-verifiable acceptance, and subjective playtest questions distinct. Generate `.internal/design/basic-metallurgy-contract.md` with `uv run python scripts/sync-metallurgy-contract.py --write`; never hand-edit the generated document or duplicate its exact routes in another document.
- Treat `docs/mod-knowledge/` as the stable project-identity registry, not as evidence that a mod is installed or compatible with the current target.
- Treat `.agents/skills/develop-modpack-quests/` as the single end-to-end quest workflow. Give it approved gameplay intent as fixed upstream input; it designs how quests express that intent but does not reopen progression, recipes, burden, or gates. Keep semantic design, FTB presentation, deterministic compilation, and QA as internal stages of this user-facing task. Scripts reject deterministic integrity defects and report subjective presentation measurements as neutral evidence for agent and human judgment. Keep lightweight regression tests and fixtures under `tests/quest-design/` and `tests/ftb-quests/`; keep downloaded benchmark packs and one-time corpus QA outside Git. Do not hand-write or regex-edit generated quest SNBT.
- Treat `.agents/skills/manage-modpack-visual-assets/` as the required workflow for reference-derived models and textures. Keep its deterministic tool in the skill and lightweight tests under `tests/modpack-visual-assets/`; keep installed JAR corpora, client captures, and one-time visual QA outside Git.
- Recommendations, research notes, and agent opinions are not user approval. Do not add, remove, replace, or update mods without explicit user authorization.

## Required domain workflow

Before evaluating, adding, removing, replacing, or balancing a mod:

1. Inspect the exact current `.pw.toml` records involved.
2. Search `docs/mod-knowledge/entities/*.jsonl` by exact provider project ID. Fall back to canonical name, observed name, and aliases only when no ID is available.
3. Read matching records in `docs/mod-knowledge/relations/*.jsonl` and preserve their confidence and review state.
4. Verify current loader and Minecraft compatibility on the official project page. Stable documentation intentionally omits version availability.
5. Verify required and optional dependencies from the exact selected file or release, not only from the project description.
6. Check side requirements for a dedicated multiplayer server.
7. Evaluate overlap, progression bypasses, world-generation impact, multiplayer behavior, and removal consequences.
8. Separate facts, inferences, recommendations, and user-approved decisions in the report.

Prefer official project pages, official documentation, and upstream repositories. CurseForge and Modrinth project pages are acceptable primary distribution sources. Use third-party summaries only to discover leads, never as the sole basis for a compatibility or dependency decision.

## Do

- Use packwiz commands to manage downloadable artifacts.
- Keep one `.pw.toml` per downloaded JAR or external file.
- Preserve exact project and file/version identifiers so a recommendation maps to a concrete artifact.
- Explain what a mod adds, why it matters to this pack, what it overlaps, and what depends on it.
- Distinguish an intentional alternative from accidental duplication. For example, two storage networks compete for progression, while a storage network and bulk drawers may complement each other.
- Treat world-generation choices as long-term commitments because removing them from an existing world can create seams or inaccessible content.
- Treat cross-dimensional wireless item, fluid, and energy transfer as a possible bypass of railways, Create logistics, and Immersive Engineering infrastructure.
- Keep `docs/mod-knowledge/` stable: update identities, relationships, aliases, and official links, but resolve versions and loader support at decision time.
- Run `python scripts/validate-mod-knowledge.py <pack-root>` after changing the identity registry.
- Run the verification commands below after changing pack files.

## Don't

- Do not infer a mod's function from its name, filename, category tag, popularity, or an older version.
- Do not confuse Forge, NeoForge, Fabric, or separate loader-specific projects.
- Do not assume that a similarly named fork, port, continuation, or addon is the same project.
- Do not remove a library because it has no visible gameplay. First prove that no retained client or server artifact requires it.
- Do not describe an addon as standalone content or silently count transitive libraries as user-selected features.
- Do not treat successful startup as proof of balanced progression, client compatibility, world-generation quality, or multiplayer stability.
- Do not add old configs, quests, scripts, resource packs, or options from another Minecraft version as defaults.
- Do not run bulk updates or accept packwiz's first search result without checking the exact artifact.
- Do not use download counts as a substitute for technical or design evaluation.
- Do not put volatile release numbers, file IDs, loader availability, or current compatibility tables in the stable knowledge document.

## Pack editing

Add projects with an exact official URL or project identifier when possible:

```bash
PACK_ROOT=stacks/1.21.1/pack
(cd "$PACK_ROOT" && packwiz curseforge add <project-or-url>)
(cd "$PACK_ROOT" && packwiz modrinth add <project-or-url>)
```

After any pack change, run:

```bash
PACK_ROOT=stacks/1.21.1/pack
(cd "$PACK_ROOT" && packwiz refresh && packwiz list)
python scripts/validate-pack.py "$PACK_ROOT"
python scripts/validate-content.py "$PACK_ROOT"
git diff --check
```

After changing the early metallurgy contract, regenerate its fixed review document before validation:

```bash
uv run python scripts/sync-metallurgy-contract.py --write
uv run python scripts/sync-metallurgy-contract.py --check
```

For FTB Quests changes, use `develop-modpack-quests`. Obtain an approved chapter-intent contract before semantic design, validate the semantic design YAML, then build it into a new staging quest root and run validation, typed round-trip, and HTML rendering gates before installing generated files. Preserve released IDs and verify the localization layout against the matching official FTB Quests source.

Also verify:

- every selected pack's `mods/*.pw.toml` appears exactly once in that pack's `index.toml`;
- no two metadata files install the same output filename;
- excluded or superseded project identifiers have not returned;
- client-only artifacts are not installed on the server;
- all required dependencies are represented or embedded as declared by upstream;
- the resulting client and a clean dedicated server can start before calling a release usable.

## Documentation maintenance

- `AGENTS.md` contains repository-wide operating policy only.
- `stacks/` co-locates each managed pack with its related deployment policy; an operated stack keeps Compose under `server/` and ignored generated state under `server/data/`. Do not make one pack root depend on files from another root or stack.
- `docs/mod-knowledge/` contains normalized Minecraft project identities and relationships. Its `README.md` defines the lookup and evidence rules.
- Add a nested `AGENTS.md` only if a future subdirectory needs genuinely different rules.
- Keep instructions concise and state each rule once. Put lengthy explanations and catalogs in `docs/`.
- When a factual error is found in the knowledge map, correct it and cite the official project page. Do not record temporary compatibility findings as permanent identity.
