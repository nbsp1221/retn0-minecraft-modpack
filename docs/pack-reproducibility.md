# Pack reproducibility policy

## Purpose

The repository preserves independently installable Minecraft modpack definitions in managed pack roots. During the stack-layout migration, those roots are either `packs/<compatibility-line>/` or `stacks/<stack-name>/pack/`. A pack root is not a world backup, launcher-instance backup, binary mirror, or guarantee that every upstream download will remain available forever.

Each managed pack root represents one compatibility line. Its directory label is a human-facing key; `pack.toml` remains authoritative for Minecraft, loader, and pack versions. A pack release changes the `version` field and receives a Git tag rather than another nested copy of the same compatibility line. A stack may co-locate authored server deployment policy beside `pack/`, but runtime state never becomes part of the pack definition.

## What belongs in a pack

- `pack.toml`, generated `index.toml`, and `.packwizignore`
- one `.pw.toml` record for each remotely downloadable artifact
- authored configuration, quests, scripts, resource data, and deliberate client defaults
- a directly stored artifact only when redistribution is permitted and no durable upstream download exists

Worlds, player data, server backups, logs, crash reports, caches, launcher libraries, credentials, and generated runtime state belong in external backups. Server-generated configuration must not be promoted to a pack default without human review.

## Reproducibility limits

Packwiz records exact sources and hashes, but it does not escrow remote files. A project owner, distribution platform, or direct-download host can remove or restrict an artifact. Metadata generation, `packwiz refresh`, export, and successful startup each prove different things; none alone proves that a clean client and server can still be reconstructed later.

CurseForge fingerprint detection is a migration aid, not authoritative classification. Detected artifacts require review of project identity, exact file, loader, dependencies, licensing, and client/server side. Historical instance folders often contain duplicate client and server copies, generated libraries, obsolete configuration, and files that never belonged in a distributable pack.

The shared identity registry describes stable project identity, not release compatibility. Every compatibility line must revalidate exact files and dependencies. Content validators may also be version-specific; a validator must reject unsupported lines explicitly rather than silently applying modern assumptions to an older pack.

Removing JARs from the current tree does not remove their blobs from Git history. History rewriting is a separate destructive operation that requires coordinated force-push planning after a reproducible replacement has been proven.

## Human release gate

A reconstructed or changed compatibility line is usable only after a maintainer has:

1. Reviewed every artifact's official project and exact file identifier.
2. Verified loader, Minecraft version, required dependencies, and side metadata.
3. Distinguished authored defaults from generated client, server, and world state.
4. Installed a clean client using only the committed pack definition.
5. Installed and started a clean dedicated server using only the committed pack definition.
6. Compared downloaded artifact hashes with the retained source snapshot when one exists.
7. Recorded unresolved or intentionally embedded artifacts and their redistribution basis.
8. Kept the original cold backup until all preceding checks pass.

Startup proves technical loadability, not world compatibility, progression balance, multiplayer safety, or preservation of old saves. Those remain separate human playtest and migration decisions.

## Active server selection

The active stack's `server/compose.yaml` mounts its sibling `pack/` directory explicitly. Moving or creating a compatibility line does not make it active automatically. Changing the mounted pack also requires reviewing the Minecraft and loader environment values, running Compose validation, and performing an isolated fresh-volume server test.

Avoid a committed `current` symlink: launcher, Git, container, and Windows behavior can differ. Keep the selected directory explicit in operational configuration so a version switch is reviewable in one diff.
