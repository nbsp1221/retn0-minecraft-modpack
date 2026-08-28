# Minecraft 1.21.1 stack

This is the active multiplayer deployment stack.

- Minecraft: 1.21.1
- Mod loader: NeoForge 21.1.248
- Pack version: 0.1.0
- Packwiz root: `stacks/1.21.1/pack/`

The repository-root `compose.yaml` selects this pack for the `packwiz-server` and runs the current dedicated server. The Compose project keeps its existing server data under the repository-root ignored `runtime/server-data/`; moving live runtime data is intentionally outside this pack-path migration.

Treat `pack/pack.toml` as authoritative for pack metadata and loader versions. Keep worlds, player data, credentials, logs, caches, crash reports, and backups out of Git.
