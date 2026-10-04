# Modpack repository

This repository develops a Korean-first industrial progression modpack for two to four players, with a solo-completable campaign from early metallurgy to space exploration. The stable gameplay direction and decision boundaries are defined in the [product contract](docs/product-contract.md); the checked-in pack files describe what is implemented today.

Start each task with the [product contract](docs/product-contract.md), [current game and implementation map](docs/campaign-implementation.md), and [open issues and evidence](docs/staged-remediation.md). Together they distinguish the game we intend to make, the actual custom processes, and what has or has not been demonstrated. Read the source for the affected stage before designing its quests; reference packs and layout metrics do not replace that understanding.

The main flow is foundry → Create → Immersive Engineering → Mekanism → space, with AE2 supplying processors and optional factory automation. Rail freight is optional. Physical handoffs exist, but first-resource/fuel acquisition and some industrial teaching transitions remain under audit; historical server or candidate passes are not whole-campaign playability approval. Older release narratives are retained in Git rather than parallel current documents.

For quest work, reuse the [human-reference authoring guide](docs/quest-authoring-guide.md) and the [UI/UX measurement design](docs/quest-ui-metrics-design.md). They retain concrete quest examples and define geometry metrics as investigation signals, not quality scores or replacements for gameplay review.

Each supported Minecraft line is an independent stack under `stacks/<stack-name>/`. Its managed packwiz root lives under `pack/`, and an authored server deployment lives under `server/` when that line is operated. The `pack.toml` in each pack root is the source of truth for its version, mod loader, and pack metadata. Read the [stack layout](stacks/README.md) and [pack reproducibility policy](docs/pack-reproducibility.md) first for the repository structure and its limits.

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

Export validation checks artifact sides, ordinary override contents and metadata-pinned hashes. Embedded artifact bytes are hashed directly; remote entries must declare the matching metadata hash. This does not download remote entries to prove current availability.

## Dedicated server

Each operated stack owns an independent Compose application under its `server/` directory. The 1.21.1 deployment remains the active primary server; the 1.16.5 compatibility deployment uses its own project, host port, and generated state. Select sibling pack and server roots explicitly for all operations.

```bash
PACK_ROOT=stacks/1.21.1/pack
SERVER_ROOT=stacks/1.21.1/server
docker compose --project-directory "$SERVER_ROOT" -f "$SERVER_ROOT/compose.yaml" up -d
python scripts/server-smoke-test.py --pack "$PACK_ROOT" --server-root "$SERVER_ROOT"
```

Minecraft Java TCP ports are bound on all host interfaces: `25565` for 1.21.1 and `21165` for 1.16.5. RCON and the internal packwiz distribution servers do not publish host ports. Configure router port forwarding, DNS, backup retention, and the host firewall at the host or network layer outside the Compose projects.

## Verification

Before starting memory-intensive validation, follow the [resource-safety procedure](docs/testing-resource-safety.md). Fresh smoke tests now enforce admission, isolated memory/swap limits, continuous monitoring and verified cleanup. The default smoke mode only inspects an already running deployment; it does not start or stop it. The soak helper now delegates to that same fresh lifecycle and never targets an existing play world.

```bash
PACK_ROOT=stacks/1.21.1/pack
SERVER_ROOT=stacks/1.21.1/server
uv sync --frozen
uv run python tests/quest-design/test_validate_design.py
uv run python tests/ftb-quests/test_quest_tool.py
uv run python tests/modpack-visual-assets/test_visual_asset_tool.py
uv run python -m unittest discover -s tests -p 'test_*.py'
(cd "$PACK_ROOT" && packwiz refresh && packwiz list)
python scripts/validate-pack.py "$PACK_ROOT"
python scripts/validate-content.py "$PACK_ROOT"
uv run python scripts/validate-campaign.py --pack "$PACK_ROOT"
python scripts/validate-mod-knowledge.py "$PACK_ROOT"
pnpm lint
docker compose --project-directory "$SERVER_ROOT" -f "$SERVER_ROOT/compose.yaml" config --quiet
git diff --check
python scripts/server-smoke-test.py \
  --pack "$PACK_ROOT" \
  --server-root "$SERVER_ROOT" \
  --fresh-volume \
  --restart \
  --destroy-fresh-volume
```

`server-smoke-test.py` rejects pack and server roots from different stacks. Use its isolated `--fresh-volume` mode to verify a clean installation without publishing the stack's host port or modifying its bind-mounted `server/data/`.

Add `--restart` to require a normal shutdown with saved dimensions and a healthy restart using the same data. Run large modded server checks sequentially when the host also runs the development server.

Saved shutdowns also require an unambiguous stop record and a strict audit of the following log segment. A zero exit code does not excuse shutdown warnings. Earlier pre-generation performance records retain their separate policy; the complete raw log is preserved on failure, and cleanup still attempts both owned services.

Restart validation requires `--fresh-volume`. Fresh runs always stop their servers, retain resource/lifecycle evidence under `.cache/server-checks/`, and preserve failed-run volumes for investigation. `--destroy-fresh-volume` removes disposable state only after a successful run and verified final shutdown. Defaults reserve 18 GiB for Minecraft, 512 MiB for pack distribution and require at least 29 GiB of host available memory. A per-user host lock prevents concurrent fresh validations across worktrees.

Add `--recipe-runtime-output <new-directory>` to a fresh run to capture KubeJS recipe data and its installed-input provenance under the same resource monitor and cleanup procedure. Capture precedes the optional quest serialization reload. A capture manifest identifies the selected pack and installed artifacts; it does not establish complete recipe coverage, balance or the correctness of downstream graph adapters. Derive graphs separately with equivalent resource monitoring and retain their source-manifest and tool fingerprints.

Validate an existing schema-2 effective RecipeManager snapshot with `python scripts/effective_recipe_capture.py <snapshot-directory> --raw-export <raw-export-directory>`. This checks complete live ID coverage, bounded codec/adapter payloads and ordered tags; the optional raw comparison concerns IDs only. It neither starts a server nor proves recipe execution or graph fidelity. `scripts/effective_recipe_normalization.py` provides guarded projections for the reviewed shaped adapters and initialized Create sequence context while retaining the original payload and evidence scope. Its Workbench normalizer dependency is supplied separately; a successful projection alone does not qualify a complete current graph.

The soak helper runs Chunky generation in a new isolated world under the same memory cap, host lock, monitor and verified cleanup as fresh smoke tests. It always validates a same-volume restart. It never cancels an existing Chunky task or sends a confirmation command. Ongoing generation must be observed through the requested duration, with increasing processed chunks, a confirmed pause, and structurally valid workload logs; early completion or a stalled counter fails the run. Disk headroom is also checked during polling. Exact Minecraft lag warnings emitted during isolated pre-generation are retained in `soak-performance.json` as a separate performance result; they do not qualify actual player performance. Startup/restart warnings and all other workload findings remain subject to the strict audit.

```sh
python scripts/server-soak-test.py --pack stacks/1.21.1/pack --server-root stacks/1.21.1/server --duration 1800 --radius 2048
```

Use `--poll`, `--save-interval`, `--evidence-dir` and the same memory/disk budget options to tune a bounded run. The duration must exceed the poll interval. The smoke entry point also accepts `--soak-duration`, `--soak-radius`, `--soak-poll` and `--soak-save-interval` with `--fresh-volume --restart`. Failed state is preserved; successful state is removed only with `--destroy-fresh-volume`. A short integration run does not qualify the default 30-minute workload or multiplayer behavior.

Use the domain skill that owns a changed surface for its additional checks. Items that require hands-on play are kept in the [playtest checklist](docs/playtest-checklist.md).
