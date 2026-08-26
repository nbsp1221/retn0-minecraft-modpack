---
name: manage-modpack-visual-assets
description: Deterministically inspect, derive, implement, and validate Minecraft modpack client visual assets against exact installed references. Use for KubeJS or resource-pack item and block models, textures, blockstates, GUI sprites, state variants, recolors, material swaps, silhouettes, alpha masks, display transforms, or mod-specific render contexts where visual fidelity must be preserved. Do not use for gameplay behavior, recipe design, quest layout, or unconstrained concept art.
---

# Manage Modpack Visual Assets

Preserve the visual language of the exact installed pack. Treat an existing asset as an oracle when the request asks for a variant, adaptation, or faithful reproduction.

## Responsibility boundary

Own:

- exact model, texture, blockstate, renderer, and asset-path observations;
- explicit visual contracts that separate preserved properties from intended changes;
- the smallest model or texture implementation that satisfies the contract;
- deterministic path, PNG, mask, bounds, parent, geometry, and transform checks;
- preview evidence and an honest account of render surfaces not reproduced outside the client.

Do not own:

- gameplay behavior, recipes, progression, balance, or quest graph design;
- new art direction when no approved reference or visual brief exists;
- third-party asset redistribution rights that have not been established;
- final client parity based only on JSON validity, server startup, or an approximate external renderer.

## Required workflow

1. Read the selected pack's `pack.toml` and exact `.pw.toml` records for every referenced mod. Locate the exact installed JAR by filename and verify its recorded hash when practical.
2. Read [validation-gates.md](references/validation-gates.md) completely.
3. Classify the task as reference-derived or novel. For a reference-derived asset, inspect the exact JAR asset and any custom renderer before authoring output. For a novel asset, require an approved visual brief or benchmark and keep subjective acceptance separate from mechanical validation.
4. Write a compact visual contract before editing. Name the authority, render surfaces, properties to preserve, properties allowed to change, and evidence for each claim. For related variants or successive states, also declare a transition contract covering material identity, value or brightness, scale, anchor, and orientation.
5. Preserve the reference's representation unless the contract requires otherwise. Do not replace `minecraft:item/generated` with hand-authored cuboids, change parent chains, or invent display transforms merely because the result parses.
6. Prefer runtime references and inheritance over copying third-party bytes. If generating a derivative texture is necessary, record provenance and confirm that repository and distribution use are permitted.
7. Implement only the declared delta. Use `scripts/visual_asset_tool.py` for exact PNG and raw-model comparisons rather than judging pixel geometry from memory.
8. Validate every declared render surface in proportion to its implementation. Inspect mod source or bytecode for custom renderers. Compare related states side by side as well as independently. Use a fixed preview only as evidence for the surfaces it reproduces.
9. Run pack validators, refresh packwiz metadata, verify generated assets are readable through the pack distribution path, and inspect client resource-loading logs. Keep actual client visual acceptance open when the real renderer has not been exercised.

## Deterministic commands

Sources accept a filesystem path or a quoted `archive.jar!entry/path` reference.

```bash
uv run python .agents/skills/manage-modpack-visual-assets/scripts/visual_asset_tool.py png-inspect <texture>
uv run python .agents/skills/manage-modpack-visual-assets/scripts/visual_asset_tool.py png-compare-mask <reference> <candidate>
uv run python .agents/skills/manage-modpack-visual-assets/scripts/visual_asset_tool.py png-compose-mask <material> <mask> <output>
uv run python .agents/skills/manage-modpack-visual-assets/scripts/visual_asset_tool.py model-inspect <model-json>
uv run python .agents/skills/manage-modpack-visual-assets/scripts/visual_asset_tool.py model-compare <reference> <candidate> --field parent --field display
```

`png-compose-mask` changes RGB material while preserving the reference alpha channel exactly. Do not use it unless that is the declared transformation.

Minecraft tint multiplies a texture's existing RGB values. It does not replace the material color and cannot brighten a dark source texture. Never use tint as a material swap without measuring or previewing the multiplied result.

## Stop conditions

Stop and report instead of guessing when:

- the authoritative artifact or render path cannot be identified;
- the request says “same” or “similar” but the preserved properties are unresolved;
- an installed renderer changes scale, rotation, lighting, tint, animation, or state outside the JSON model and its behavior is unknown;
- a related state changes undeclared material, brightness, scale, anchor, or orientation;
- a generated runtime asset cannot be read through the actual pack distribution path;
- the proposed output requires copying an asset without a clear redistribution basis;
- a preview differs from the contract or covers fewer surfaces than the final claim.

## Required report

Report the authority used, declared invariants and deltas, deterministic checks, runtime/client evidence, and any surface still requiring real-client inspection. Never summarize “valid JSON” as “looks correct.”
