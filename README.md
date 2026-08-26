# Modpack repository

This industrial progression modpack is designed for two to four players. It provides fixed-recipe progression from Create through Immersive Engineering, Mekanism, nuclear power, and space exploration, supported by Korean-first FTB Quests.

Each supported Minecraft line is managed as an independent packwiz pack under `packs/<minecraft-version>/`. The `pack.toml` in each directory is the source of truth for its version, mod loader, and pack metadata. Read the [pack reproducibility policy](docs/pack-reproducibility.md) first for the repository structure and the limits of reproducibility.

## Installation

Import the `.mrpack` distributed with a release into Prism Launcher. Clients and the server must use the same pack version. Follow the selected packwiz root's metadata for the required Java and loader versions.

To export from a development checkout, install `packwiz` first and run:

```bash
PACK_ROOT=/absolute/path/to/selected/pack
(cd "$PACK_ROOT" && packwiz refresh)
(cd "$PACK_ROOT" && packwiz modrinth export -o /tmp/modpack.mrpack)
python scripts/validate-export.py "$PACK_ROOT" /tmp/modpack.mrpack
```

The selected pack's `mods/*.pw.toml` files are the source of truth for downloadable artifacts. Do not edit `index.toml` manually.

## Dedicated server

`compose.yaml` defines the small dedicated server used both for development validation and for play with invited players.

```bash
docker compose up -d
python scripts/server-smoke-test.py --pack "$PACK_ROOT"
```

Minecraft Java's default TCP port, `25565`, is bound on all host interfaces.
The server name, address, game rules, and access policy are defined only in their respective configuration files.
RCON and the internal packwiz distribution server do not publish host ports.
Configure router port forwarding, DNS, backup retention, and the host firewall at the host or network layer outside this Compose project.

## Verification

```bash
uv sync --frozen
uv run python tests/ftb-quests/test_quest_tool.py
uv run python tests/modpack-visual-assets/test_visual_asset_tool.py
(cd "$PACK_ROOT" && packwiz refresh && packwiz list)
python scripts/validate-pack.py "$PACK_ROOT"
python scripts/validate-content.py "$PACK_ROOT"
python scripts/validate-mod-knowledge.py "$PACK_ROOT"
pnpm lint
docker compose config --quiet
git diff --check
python scripts/server-smoke-test.py --pack "$PACK_ROOT" --fresh-volume --destroy-fresh-volume
```

`server-smoke-test.py` checks the selected pack and the current server and world. Test a pack not selected by Compose only on an isolated server with `--fresh-volume`. Use an isolated disposable server with `--fresh-volume` to verify a completely clean installation after changing a pack.
Run `python scripts/server-soak-test.py` against an already healthy server to test sustained world-generation load and a restart. Its default duration is 30 minutes.
The soak test replaces any existing Chunky task and restarts the server at the end, so never run it against a live play world.
Items that require hands-on play are kept in the [playtest checklist](docs/playtest-checklist.md).
