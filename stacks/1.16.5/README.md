# Minecraft 1.16.5

[Forge](pack/pack.toml) · Java 8

[Build the client](../README.md#build-an-mrpack) with `version=1.16.5`. Open **Add Instance → Import** in Prism Launcher, select the generated `.mrpack` and use Java 8.

## Server

Review the [Compose file](server/compose.yaml) before starting. It accepts the Minecraft EULA, publishes TCP port 21165 on all interfaces and mounts `server/data/`. Check for an existing server using the same project name, port or data directory.

```sh
cd stacks/1.16.5/server
docker compose config
docker compose up -d
docker compose logs -f minecraft-server
```

Press Ctrl+C to leave the log viewer. Add players to the allowlist from the server console. Run `docker compose stop` before copying data.

To restore a world, keep the original backup offline. Start with a separate, stopped installation and restore a copy under `data/world/` including `level.dat`, world configuration and dimensions. Restore permissions separately. Stop if the logs report missing registry entries. Verify player inventories and a save and restart before switching over.
