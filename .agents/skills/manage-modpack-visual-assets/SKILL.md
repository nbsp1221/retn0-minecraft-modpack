---
name: manage-modpack-visual-assets
description: Inspect, create, derive, and validate Minecraft modpack client visual assets against exact installed references. Use for KubeJS or resource-pack models, textures, blockstates, GUI sprites, variants, recolors, material changes, alpha masks, display transforms, and mod-specific render contexts.
---

# Manage Modpack Visual Assets

Create visual assets that fit the approved product and the exact installed rendering context. Choose the authoring method and iteration process appropriate to the asset.

For reference-derived work, preserve observable properties outside the intended change. Inspect the exact installed model, texture, blockstate, parent chain, and custom renderer rather than relying on a similar item or generic convention. For novel work, derive the visual direction from the product contract and relevant references; keep subjective acceptance distinct from mechanical validity.

## Technical invariants

- Resolve model parents, texture paths, blockstates, and renderer behavior through exact pack artifacts.
- Validate JSON and PNG decoding, dimensions, alpha behavior, declared geometry or transform invariants, and every relevant render surface.
- Treat Minecraft tint as RGB multiplication, not a material replacement.
- Prefer runtime inheritance and references over copied third-party bytes. Establish provenance and redistribution rights for derivatives.
- Verify distribution paths, file permissions, and client resource-loading evidence.
- Do not claim real-client parity from JSON validity, server startup, or an approximate preview.

Read [validation-gates.md](references/validation-gates.md) for exact checks and renderer limitations. Use the bundled tool as useful:

```bash
uv run python .agents/skills/manage-modpack-visual-assets/scripts/visual_asset_tool.py --help
```

Report the references used, intended changes, preserved properties, deterministic and runtime evidence, and any render surface that remains unobserved.
