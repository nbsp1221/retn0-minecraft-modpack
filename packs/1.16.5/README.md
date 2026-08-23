# Minecraft 1.16.5 legacy pack

This directory contains an independent packwiz pack recovered from the CurseForge export `modpack.zip`, preserved on 2026-08-23.
The original ZIP has SHA-256 `d82c89e9fd6c4607f71419179d101540a6b7caee573b49de1868ba25264e74dc`. Its manifest specifies Minecraft 1.16.5, Forge 36.2.34, and 91 CurseForge files.

## Recovery scope

- Of the 91 downloads in the original manifest, 89 retain the same project and file IDs.
- Corail Tombstone 6.9.7 uses a Modrinth distribution source whose file has the same SHA-1 as the original CurseForge file.
- The NaraeChat 0.7.1 JAR from the original overrides is now a client-only packwiz entry pinned to its GitHub release URL and SHA-256.
- The Smooth Font resource pack is excluded because its author blocks third-party downloads from CurseForge and no official alternative source for the same file was found. Do not bypass its distribution restriction or commit the archive to Git.
- The original values in `config/immersiveengineering-server.toml` are preserved; only trailing whitespace was normalized.

Worlds, player data, server settings, per-user options, and key bindings were absent from the original CurseForge export and are therefore outside the recovery scope.

## Known limitations

The original Immersive Engineering file contains non-default values, but Forge 1.16.5 stores per-world server configuration under `world/serverconfig/` and supplies defaults for new worlds from `defaultconfigs/`. The recovered file under `config/` did not affect the actual world settings on a clean dedicated server. Moving it to `defaultconfigs/` could change pack balance, so do not move it without a user decision.

A clean Java 8 dedicated server downloaded 70 server-side artifacts, became healthy, and passed both the `Done` marker and RCON `list` checks. The following four existing data definitions nevertheless fail to load:

- Twilight Forest's Tinkers' Construct compatibility advancement references the missing `tconstruct:book` item.
- Thermal's Applied Energistics 2 compatibility recipe references the missing `thermal:ender_pearl_dust` tag.
- The Traffic Control + Roads guardrail recipe references the missing `pole_for_sign` item.
- Supplementaries' Farmer's Delight compatibility block tag references the missing `planter_rich` block.

These failures do not prevent the server from starting, but the affected compatibility advancement, recipes, and tag are unavailable. To prioritize an accurate recovery, they were not automatically corrected by updating or removing mods, patching JARs, or adding another data loader. The strict log audit also fails because its allowlist does not yet cover the thousands of configuration default-correction warnings produced during the first Forge 1.16.5 startup. Do not hide real errors behind a broad exception.

The knowledge registry does not yet contain 38 of this legacy pack's 90 platform projects. As a result, `validate-mod-knowledge.py` fails. Do not treat this pack as a fully reviewed new release until each missing project has been researched against official sources.

Automated validation does not cover launching a graphical client, joining multiplayer, generating a world, or compatibility with an existing world. In particular, the 21 client-only entries and NaraeChat input behavior require direct testing on a Java 8 client.

## Verification

```bash
(cd packs/1.16.5 && packwiz refresh && packwiz list)
(cd packs/1.16.5 && packwiz modrinth export -o /tmp/retn0-1.16.5.mrpack)
python scripts/validate-pack.py packs/1.16.5
python scripts/validate-content.py packs/1.16.5
python scripts/validate-export.py packs/1.16.5 /tmp/retn0-1.16.5.mrpack
python scripts/validate-mod-knowledge.py packs/1.16.5
python scripts/server-smoke-test.py --pack packs/1.16.5 --fresh-volume --destroy-fresh-volume
```

The final two commands are expected to fail until the knowledge-registry gaps, legacy data errors, and unclassified first-start warnings described above are resolved. Do not suppress these failures with exceptions.
