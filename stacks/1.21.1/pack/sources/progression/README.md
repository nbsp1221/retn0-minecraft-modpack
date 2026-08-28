# Progression sources

`metallurgy.yaml` is the only source of truth for the approved early-metal process matrix.

From the repository root, edit the YAML and regenerate the fixed review document:

```bash
uv run python scripts/sync-metallurgy-contract.py --write
uv run python scripts/sync-metallurgy-contract.py --check
```

The generated `.internal/design/basic-metallurgy-contract.md` must not be edited directly. `python scripts/validate-content.py stacks/1.21.1/pack` rejects an invalid source or a stale local generated document.
