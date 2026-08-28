# Minecraft 1.16.5 stack

This is an operated legacy multiplayer compatibility stack.

- Minecraft: 1.16.5
- Mod loader: Forge 36.2.34
- Pack version: 1.0.0
- Packwiz root: `stacks/1.16.5/pack/`
- Server deployment: `stacks/1.16.5/server/compose.yaml`
- Host Minecraft port: `21165/tcp`

The Compose project serves its sibling `pack/` through an internal `packwiz-server`, runs Forge on the pinned Java 8 image required by this compatibility line, and mounts `server/data/` at `/data`. The repository-root `.gitignore` excludes generated server state, local backups, credentials, and local Compose overrides.

Run and validate the deployment from the repository root:

```bash
PACK_ROOT=stacks/1.16.5/pack
SERVER_ROOT=stacks/1.16.5/server
docker compose --project-directory "$SERVER_ROOT" -f "$SERVER_ROOT/compose.yaml" up -d
python scripts/server-smoke-test.py \
  --pack "$PACK_ROOT" \
  --server-root "$SERVER_ROOT"
```

The deployment enables online authentication and enforces a whitelist. Add invited Java profiles through the server console or internal RCON after first startup; do not commit player names, UUIDs, or generated access-control files. RCON and the packwiz distribution server do not publish host ports. Configure router forwarding and the host firewall for `21165/tcp` outside this Compose project.

## Clean installation

Validate a disposable clean installation without binding the public port or modifying `server/data/`:

```bash
python scripts/server-smoke-test.py \
  --pack stacks/1.16.5/pack \
  --server-root stacks/1.16.5/server \
  --fresh-volume \
  --destroy-fresh-volume \
  --readiness-only
```

`--readiness-only` still requires healthy services, the dedicated-server `Done` marker, RCON, and spark, but it deliberately does not classify log findings and is not release evidence. Run the same command without that flag to apply the strict audit; the strict mode currently rejects four persistent legacy data-loading errors and additional legacy warnings.

## Historical world boundary

The committed deployment always starts from generated state under `server/data/`. Do not copy a historical Forge installation, libraries, downloaded mods, logs, caches, crash reports, `server.properties`, or access-control JSON into this directory.

If continuity with the historical world is required, first validate the clean deployment, stop both servers, make a cold backup of the source and target, and then copy only the complete historical `world/` directory into `server/data/world/`. Keep the world's own `serverconfig/` and mod dimensions intact. Review registry-removal warnings and verify player data, inventories, machines, and mod dimensions before accepting the imported world.

The shared mod-knowledge registry still lacks coverage for 40 legacy project identities. That pre-existing documentation gap does not change the exact pack artifacts selected by `pack/`.
