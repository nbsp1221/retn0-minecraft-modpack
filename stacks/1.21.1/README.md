# Minecraft 1.21.1 stack

This is the active multiplayer product and deployment stack.

- Minecraft: 1.21.1
- Mod loader: NeoForge 21.1.248
- Pack version: 0.1.0
- Packwiz root: `stacks/1.21.1/pack/`
- Server deployment: `stacks/1.21.1/server/compose.yaml`

The Compose project serves its sibling `pack/` through the internal `packwiz-server` and mounts `server/data/` at the Minecraft container's `/data`. The repository-root `.gitignore` excludes every stack's generated server state, local backups, credentials, and local Compose overrides.

Run the deployment from the repository root with an explicit Compose file:

```bash
docker compose --project-directory stacks/1.21.1/server -f stacks/1.21.1/server/compose.yaml up -d
python scripts/server-smoke-test.py --pack stacks/1.21.1/pack
```

Treat `pack/pack.toml` as authoritative for pack metadata and loader versions. Keep worlds, player data, credentials, logs, caches, crash reports, and backups out of Git.
