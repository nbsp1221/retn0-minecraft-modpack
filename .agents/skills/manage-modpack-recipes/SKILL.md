---
name: manage-modpack-recipes
description: Implement, inspect, and validate Minecraft modpack recipe or process changes in KubeJS or datapacks. Use when adding, removing, replacing, tuning, or auditing recipes, including resource IDs, reachability, alternate routes, cycles, duplication exploits, runtime loading, and regenerated recipe graphs.
---

# Manage Modpack Recipes

Implement recipe and process behavior consistent with the product contract and the user's authorized scope. Choose the implementation plan and file organization that best fit the actual pack.

An explicit recipe decision may come from a tracked design artifact or may be derived during an authorized end-to-end task. Do not demand a separate progression contract or user approval for ordinary recipe decisions already delegated by the task. Do not use recipe edits to change protected product intent.

## Technical invariants

- Verify exact inputs, outputs, catalysts, tags, serializers, machines, quantities, and existing defaults before changing them.
- Keep changes as narrow as the intended gameplay result permits and use stable, auditable recipe IDs.
- Validate referenced resources and script loading against the exact selected pack.
- Regenerate runtime recipe evidence after changes; do not validate a changed pack against an older graph.
- Check required reachability, intended alternatives, removed shortcuts, cycles, free conversions, positive-yield loops, and obvious cross-mod bypasses.
- Treat parameterized or incomplete processes as such and keep player-experience claims separate from mechanical evidence.

Read [implementation-gates.md](references/implementation-gates.md) for the exact integrity conditions. Use the repository validators, server tools, packwiz commands, and `modpack-workbench` as relevant to the change; their help and the root README provide current command syntax.

Report what behavior changed, what defaults remain, the evidence and final graph used, validation results, unresolved risks, and observations that still require players. A recipe change is mechanically unverified when the final runtime did not load it or matching post-change graph evidence is unavailable.
