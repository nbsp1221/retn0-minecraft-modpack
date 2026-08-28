# Minecraft 1.21.1 stack

This is the active multiplayer product and deployment stack.

- Minecraft: 1.21.1
- Mod loader: NeoForge 21.1.248
- Pack version: 0.1.0
- Packwiz root: `stacks/1.21.1/pack/`
- Server deployment: `stacks/1.21.1/server/compose.yaml`
- Host Minecraft port: `25565/tcp`

The Compose project serves its sibling `pack/` through the internal `packwiz-server` and mounts `server/data/` at the Minecraft container's `/data`. The repository-root `.gitignore` excludes every stack's generated server state, local backups, credentials, and local Compose overrides.

Run and validate the deployment from the repository root with explicit sibling roots:

```bash
PACK_ROOT=stacks/1.21.1/pack
SERVER_ROOT=stacks/1.21.1/server
docker compose --project-directory "$SERVER_ROOT" -f "$SERVER_ROOT/compose.yaml" up -d
python scripts/server-smoke-test.py --pack "$PACK_ROOT" --server-root "$SERVER_ROOT"
```

Treat `pack/pack.toml` as authoritative for pack metadata and loader versions. Keep worlds, player data, credentials, logs, caches, crash reports, and backups out of Git.
