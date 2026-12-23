---
name: manage-modpack-recipes
description: Change crafting or machine recipes and verify the loaded production route.
---

# Recipe changes

Identify the exact stack, recipe ID, inputs, tags and machine behavior. Compare with a shipped pack before changing intended progression. Check alternate routes, loops, first-use requirements, reusable tools and byproducts.

For early metallurgy, compare the [authored constraints](../../../stacks/1.21.1/pack/sources/progression/metallurgy.yaml) with the [loaded recipe source](../../../stacks/1.21.1/pack/kubejs/server_scripts/progression/basic_metallurgy.js). Keep the existing industrial handoffs unless a redesign is authorized.

Run `tools/check`. Use an [isolated server](../../../tools/README.md#test-the-server) to verify actual consumption, output and the next order on the same equipment. Check a manual or alternate route. Separate one-time construction costs from repeat batches. Report untested paths.
