# Visual asset validation gates

## Evidence order

Use the narrowest exact source that answers the visual question:

1. Exact installed JAR assets and matching renderer classes.
2. Matching upstream source for the installed artifact.
3. Runtime screenshots or captures from the exact client.
4. Official NeoForge, Minecraft, or authoring-tool documentation for format semantics.
5. A role-matched benchmark selected by the caller.

Do not use a similarly named item, a newer release, memory, or a generic Minecraft convention as proof of the installed behavior.

## Task classes

### Reference-derived

Examples include another material, color, state, tier, filled form, pressed form, or damaged form of an installed asset.

Default rule: preserve every observable property except the declared delta. Reuse the same parent, abstraction, dimensions, alpha silhouette, orientation, and renderer path unless evidence requires a difference.

### Novel

Examples include a new mechanism icon or machine casing with no authoritative counterpart.

The result should make its style references, pixel resolution, render surfaces, intended hierarchy, and acceptance evidence clear. This need not be a separate visual-brief document. Mechanical validation can prove integrity but cannot prove that a novel design is attractive or appropriate.

## Visual contract

The intended change and preserved properties must be recoverable from the task's design source, implementation, or working report. The following is an optional compact representation:

```yaml
authority:
  artifact: exact selected mod file
  model: asset path or none
  texture: asset path or none
  renderer: class or vanilla path
surfaces:
  - inventory
  - world-machine-slot
preserve:
  - model parent
  - texture dimensions
  - alpha mask
  - orientation
change:
  - RGB material
unknown: []
transitions:
  blank-to-pressed:
    preserve:
      - material identity
      - perceived brightness range
      - scale and anchor
    change:
      - alpha silhouette
```

“Same design” is not a usable contract until it is decomposed into observable properties.

## Mechanical gates

Run only gates relevant to the asset, but every declared invariant needs one:

- Resolve every parent and texture reference through the pack and exact dependency JARs.
- Validate JSON and PNG decoding.
- Compare dimensions, alpha bounds, corner occupancy, and alpha-mask hash for pixel-derived items.
- Compare selected raw model fields when parent, elements, display transforms, lighting, or render type must remain equal.
- Check blockstate coverage when a block has variants or multipart conditions.
- Inspect custom block-entity or item renderers for additional translation, rotation, scale, tint, lighting, fluid, and state behavior.
- For related states, compare the declared transition invariants directly. Inspect opaque RGB or luminance statistics when material continuity matters, and compare scale, bounds, anchor, and orientation when geometry changes.
- Treat Minecraft tint as RGB multiplication. A light tint over a dark texture remains dark; a material swap therefore needs a matching RGB source, not merely a tint declaration.
- Confirm packwiz includes runtime assets and excludes design-only sources.
- Confirm generated runtime files have normal read permissions and can be fetched through the same distribution path used by clients and servers.
- Check client resource-loading logs for missing models, textures, atlases, or shader errors.

Exact equality is preferable to thresholds for reference-derived assets. Image-difference thresholds are appropriate only when the contract explicitly allows raster variation.

## Preview gates

Use nearest-neighbor scaling for pixel-art inspection. Label the reference, candidate, and difference. Keep camera, viewport, lighting, renderer version, and host environment fixed for snapshot comparisons.

A generic item preview does not prove behavior inside a mod's custom renderer. A web or Blockbench preview is diagnostic evidence only unless it reproduces the exact relevant transform and rendering path.

Preview related states side by side. An individually plausible asset fails when a transition introduces an undeclared jump in material, brightness, scale, anchor, or orientation.

## Provenance gate

Record the source artifact, asset paths, and transformation. Prefer model inheritance, texture references, or generated output over vendoring an upstream binary. Before committing copied or derivative third-party pixels, inspect the upstream license and the intended repository/distribution scope.

## Regression layout

Keep deterministic tooling in the skill and lightweight tests under `tests/modpack-visual-assets/`. Use small synthetic fixtures in Git. Keep downloaded modpacks, dependency JAR corpora, full client installations, and one-time screenshot QA outside Git. Tests must create their own temporary inputs and must not assume `/tmp` artifacts already exist.
