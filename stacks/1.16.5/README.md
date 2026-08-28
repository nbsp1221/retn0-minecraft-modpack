# Minecraft 1.16.5 stack

Status: inactive legacy compatibility line.

The packwiz root is [`pack/`](pack/). Its `pack.toml` defines Minecraft 1.16.5, Forge 36.2.34, and pack version 1.0.0.

This stack currently preserves the reconstructed client and dedicated-server pack definition only. It has no canonical committed server deployment profile and is not selected by the repository's active root Compose project. Historical worlds, backups, credentials, logs, and generated server state remain outside Git.

Validate the pack with:

```bash
PACK_ROOT=stacks/1.16.5/pack
(cd "$PACK_ROOT" && packwiz refresh && packwiz list)
python scripts/validate-pack.py "$PACK_ROOT"
python scripts/validate-content.py "$PACK_ROOT"
python scripts/server-smoke-test.py \
  --pack "$PACK_ROOT" \
  --fresh-volume \
  --destroy-fresh-volume
```

The clean-server smoke test is an isolated reconstruction check, not an active deployment declaration.

## Known validation gaps

At this migration baseline, pack metadata, content validation, and client export pass. An isolated server also installs successfully, reaches healthy state, reports the ready marker, and passes RCON and spark checks. The repository's current strict log audit still rejects four historical 1.16.5 data-loading errors and numerous first-run legacy configuration-correction warnings, so this inactive stack is not release-ready without a separate remediation review.

The shared mod-knowledge registry also does not cover 40 legacy project identities. That pre-existing coverage gap is intentionally outside this path-only migration.
