# Recipe implementation gates

## Baseline gate

- The selected pack root and loader are exact.
- Current KubeJS and datapack recipes in scope have been enumerated.
- Every default recipe being removed or changed exists in the matching runtime or exact JAR.
- The runtime graph matches the pre-change pack.

## Design-basis gate

- Every change maps to an authorized gameplay decision, whether that decision is recorded in a dedicated design artifact or derived during the current end-to-end task.
- Inputs, outputs, catalysts, tags, process type, and quantities are explicit.
- Proposed tuning values are identified as decisions rather than existing facts.
- Unchanged recipes and systems remain outside the edit scope.

## Static gate

- Referenced item, fluid, chemical, tag, and recipe IDs exist in the exact pack.
- Scripts parse and generated packwiz metadata is current.
- No duplicate output filename, missing dependency, or side regression is introduced.

## Runtime gate

- The selected scripts and recipes load without failures.
- The dedicated server reaches ready state without new data, registry, recipe, tag, or dependency errors.
- A fresh server is used when world state could hide registry or datapack failures.

## Graph gate

- The graph was regenerated from the changed runtime.
- Required outputs remain reachable from intended inputs.
- Removed shortcuts no longer appear as producers.
- Intended alternatives remain available.
- New cycles, positive-yield loops, recycling exploits, free conversions, and cross-mod bypasses were checked.
- Parameterized or partial processes are not presented as exact quantities.

## Handoff gate

- Quest design receives the final reachable process, not the proposed pre-runtime recipe.
- Real-play questions cover only feel, discoverability, collaboration, and behavior that static or runtime evidence cannot prove.
