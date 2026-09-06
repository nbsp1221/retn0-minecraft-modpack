# Repository instructions

## Authority

- Treat [docs/product-contract.md](docs/product-contract.md) as the only repository-wide source for approved product intent.
- Treat `stacks/<stack-name>/pack/pack.toml` and `mods/*.pw.toml` as the exact installed-pack truth. Directory names and metadata filenames are not version or artifact authority.
- Treat `index.toml` as generated output; never edit it manually.
- Treat `stacks/1.21.1/pack/sources/progression/metallurgy.yaml` as the exact approved early-metallurgy contract. Regenerate its ignored review view with `uv run python scripts/sync-metallurgy-contract.py --write`.
- Treat `docs/mod-knowledge/` as stable project identity data only. Resolve current compatibility, files, dependencies, and sides from exact releases when needed.
- Treat plans, research, benchmarks, existing quests, and agent recommendations as evidence or proposals, not approval.

When sources conflict, use this order: current user instruction, this file, the product contract, an approved slice contract, exact installed/runtime evidence, then research or historical material. Report a material unresolved conflict instead of silently choosing.

## Domain workflows

Use the smallest applicable skill and follow its validation gates:

| Need | Skill |
| --- | --- |
| Installed resources, recipes, dependencies, or evidence gaps | `query-modpack-facts` |
| Campaign, capability, process, gate, burden, or bypass design | `design-modpack-progression` |
| Approved KubeJS or datapack recipe changes | `manage-modpack-recipes` |
| Complete semantic-to-FTB quest chapter delivery | `develop-modpack-quests` |
| Reference-derived models and textures | `manage-modpack-visual-assets` |

Do not repair an upstream problem in a downstream layer: quest text cannot fix an invalid route, and a recipe edit cannot invent unapproved campaign design. Preserve authored YAML and generated outputs separately; never hand-edit or regex-edit generated quest SNBT.

## Change policy

- Preserve unrelated worktree changes and generated server state.
- Use packwiz for downloadable artifacts and keep one `.pw.toml` per installed artifact.
- Mod recommendations do not authorize mod changes. Change the installed set only when the user has explicitly authorized that change or a bounded end-to-end scope that includes it; remain inside the limited-change rules in the product contract.
- Before a mod change, verify the exact artifact, official compatibility, dependencies, side, overlap, progression bypasses, world-generation impact, multiplayer behavior, and removal risk.
- Keep worlds, player data, credentials, logs, caches, backups, downloaded benchmark packs, JAR corpora, and one-time captures outside Git.
- Do not create a new `packs/` root. Current products live under `stacks/`, with authored deployment policy in `server/` and ignored runtime state in `server/data/`.

## Evidence and verification

Separate verified facts, bounded inferences, recommendations, approved decisions, and player-dependent hypotheses. Server startup proves loadability, not balance, client rendering, multiplayer quality, or fun.

Run checks in proportion to the changed surfaces. The repository-wide commands are in [README.md](README.md); each domain skill owns its additional gates. After pack changes, at minimum run `packwiz refresh` and `packwiz list` in the selected pack root, `validate-pack.py`, `validate-content.py`, and `git diff --check`. A release candidate also requires a clean dedicated-server install, shutdown, and restart. Human-only observations belong in [docs/playtest-checklist.md](docs/playtest-checklist.md).

Keep this file limited to repository-wide policy. Put stable product decisions in the product contract, exact gameplay routes in slice sources, procedures in skills, and operational commands in the owning README or script help.
