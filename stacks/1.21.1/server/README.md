# Dedicated server

Use Docker Compose and the same Git commit as the [client](../). Review [compose.yaml](compose.yaml) before starting. It accepts the Minecraft EULA, assigns a 12 GiB heap and publishes TCP port 25565 on all interfaces. Allow additional memory for the JVM and the host.

## Start and stop

From the repository root, check for an existing server using the same project name, port or data directory. Changing the project name still mounts the same `./data` directory.

```sh
cd stacks/1.21.1/server
docker compose config
docker compose ls
```

When the port and data directory are available, build and start the server.

```sh
docker compose up -d --build
docker compose logs -f minecraft-server
```

Wait for `Done`. Press Ctrl+C to leave the log viewer. Use the server console to add players to the allowlist. To shut down, run `docker compose stop` and check the save logs and `docker compose ps -a`.

## Back up and restore

1. Pause player activity. Run `save-all flush` and `ftbbackups3 start <unique-name>` in the server console. Verify the completed archive against `data/ftbbackups3/backups.json`.
2. Copy the archive off the server before rotation and verify its checksum. Record the Git commit and pack index hash alongside it. Before upgrading, also back up the entire stopped data directory, including configuration and permissions.
3. Restore a copy into an isolated, stopped installation with no public ports. Check that `data/world/level.dat` exists. Restore the matching permissions and private `data/config/mtsconfig.json` before anyone joins. That file contains player identifiers and prevents duplicate starter items.
4. Check the logs, inventory, team progress and saved structures. Verify a clean shutdown and restart before using the restored world. Keep the original backup intact.

[Startup and save issues](../troubleshooting.md)
