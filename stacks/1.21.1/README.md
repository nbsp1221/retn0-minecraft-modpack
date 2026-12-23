# Minecraft 1.21.1

[NeoForge](pack/pack.toml) · Java 21 · [Dedicated server](server/) · [Troubleshooting](troubleshooting.md)

## Build the client

Use the [build requirements](../README.md#requirements), Node.js 24 and the [pinned pnpm version](../../package.json). From a clean checkout, run this command at the repository root.

```sh
pnpm run export
```

In Prism Launcher, select **Add Instance → Import** and open `dist/retn0-1.21.1-client.zip` without extracting it. Choose a new instance and Java 21. Prism downloads the remaining files. New instances start in Korean at GUI scale 2.

To include one multiplayer entry, set `MINECRAFT_SERVER_ADDRESS=mc.example.org` in the root `.env` before exporting. Append a port if required. Anyone with the ZIP can read the address. Omit the setting for an empty server list. Each successful export replaces the previous ZIP.
