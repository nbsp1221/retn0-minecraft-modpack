# Minecraft stacks

Each immediate child is one independently understandable Minecraft product and deployment stack. A stack co-locates the pack definition and any server deployment that belongs to the same compatibility line.

The packwiz root lives at `stacks/<stack-name>/pack/`. Its `pack.toml` remains authoritative for the Minecraft version, mod loader, and pack metadata; the stack directory name is only an organizational key.

An operated stack keeps its Compose application under `stacks/<stack-name>/server/`:

- commit `server/compose.yaml`, intentional deployment configuration, and operational documentation;
- keep the host directory mounted to the Minecraft container's `/data` at `server/data/`;
- exclude every stack's `server/data/`, local backups, credentials, and machine-specific overrides with the repository-root `.gitignore`; add a nested `.gitignore` only for rules unique to one stack;
- do not commit worlds, player data, credentials, logs, caches, crash reports, or backups;
- do not make one stack depend on files from another stack.

All current repository packs use the stack layout. Managed pack tooling still accepts `packs/<compatibility-line>/` for transitional compatibility, but new or migrated products belong under `stacks/` and must not add old-path symlinks.
