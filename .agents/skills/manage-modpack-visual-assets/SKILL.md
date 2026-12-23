---
name: manage-modpack-visual-assets
description: Check textures, item models and rendering changes against the installed client.
---

# Visual assets

Trace the asset through resource priority, generated textures, model parents and the renderer. Identify what must stay unchanged in the working item or block before editing. Check source terms before committing external assets.

Use `uv run --locked python scripts/visual_asset_tool.py --help` to inspect models, texture dimensions and alpha masks. Keep external reference files and captures local.

Compare before and after at the same GUI scale, lighting and camera position. Check the item beside its unchanged counterpart in inventory and in its actual machine or world context. Confirm the result in the client and get an independent visual review. Include a small regression test for reproducible transformations.
