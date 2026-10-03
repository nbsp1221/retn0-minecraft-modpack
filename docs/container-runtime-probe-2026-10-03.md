# Container crafting runtime probe

The final probe exercised the installed recipe manager on the dedicated server thread after reload. All fifteen captured recipes using `immersiveengineering:fluid_stack`, plus manual redstone-acid crafting, passed: sixteen positive matches, sixteen expected assembled outputs/remainder inventories and sixteen wrong-fluid rejections. This directly verifies the selected concrete bucket inputs; it does not generalize to every tank, custom container, player inventory interaction or automation integration.

The exact successful source is retained at `tests/runtime/container_crafting.js`, SHA-256 `f29f8b342b70622177dc8bc4ed763ded9ad8f94330e062b4d14bbd32873b9610`. It is a test-only fixture, not shipped pack content. The source contains explicit ingredient grids chosen from current raw recipes and concrete item IDs in the captured registry. It calls `matches`, `assemble` and `getRemainingItems` and records every returned slot. It creates only in-memory stacks/inputs and a JSON evidence file; it does not build machines or alter player inventories. It must run only through an isolated monitored lifecycle.

## Results and evidence

The successful report is `.cache/stage5-probe/result-static/result.json`, SHA-256 `f331921607b61b95bef8e920e37ee6a80166ae8474b8af4952d9a37952e3ab75`. Adjacent `provenance.json` binds the source container, source and current pack/index fingerprints; `intervention.json` records the debugging intervention and generator/driver/source hashes. The pack is unchanged from Stage 4.

- LV/MV/HV capacitors accept one acid bucket and return one empty bucket.
- Drill fortune consumes two acid-bucket slots and returns two empty buckets.
- Treated wood, torch, fiberboard, drill lubrication, reinforced concrete, hempcrete, concrete, lead white, fertilizer, radiator and sawdust paper return the expected empty buckets for their selected fluid slots.
- Manual acid crafting consumes four redstone dust and a water bucket and returns an acid bucket, with no additional empty bucket.
- Replacing a fluid slot with a wrong fluid makes every tested recipe fail matching.

The fifteen recipes include vanilla shaped/shapeless and IE fluid-aware serializers. These observations resolve the specific bucket remainder question across those selected recipes; larger or partly filled containers still require their own evidence. The graph currently lacks these concrete bucket witnesses and must not be treated as having acquired them merely because this report exists.

## Debugging and safety boundary

This was a debugged integration probe, not a clean first-attempt qualification. Failed attempts and their saved state remain under `.cache/stage5-probe/`. The initial two attempts hit Rhino local `const` declaration errors and missing/root-owned output-directory issues. The next installation failed while downloading artifacts with `Network is unreachable`; the resource monitor detected the exited cgroup and failed closed. A subsequent attempt exposed that `Ingredient.getItems()` was not callable through this KubeJS interface. None of those runs is counted as a recipe verification pass.

The final run initially selected unresolved optional tag text as a concrete item. The source generator was corrected to choose IDs present in the captured item registry; the corrected hook was copied and reloaded within the same still-monitored isolated server. The final source then produced all sixteen passing rows. The earlier failed source is preserved and its hash is recorded. Java class bindings use `var` in this Rhino callback; the output directory inherits ownership from the server's KubeJS directory.

The driver `.cache/stage5-probe/run-probe-static.py` temporarily uses the smoke tool's fresh-volume quest-hook point for this process probe. This invocation does not prove quest serialization, and no such claim is made. It uses the previously verified local NeoForge installer workaround; it does not establish default metadata-based installer availability. No failed test volume was deleted and no unrelated service was changed.

The final lifecycle passed initial readiness, hook removal, saved-world shutdown, same-volume restart and final saved-world shutdown. Its 322 resource samples recorded 11.95 GiB peak Minecraft cgroup memory and 32.17 GiB minimum host available memory, with no OOM or resource-monitor failure. The final server emitted an AllTheLeaks stuck-thread warning during shutdown but exited normally within the guarded stop window with code 0 and saved dimensions; this is not a warning-free shutdown claim. Docker inspection confirmed all ten services from the five attempts stopped. The network-failed server retained exit code 1; the four servers that reached Minecraft and all support services exited with code 0. Evidence and volumes remain preserved.

## Next step

Use these concrete input/output/remainder rows to add bucket-route witnesses to the qualified graph, while retaining alternate containers as partial coverage. Bind the report/source fingerprints, preserve per-slot consumption and returned buckets, and rerun campaign/graph/cycle checks. AE2/Stellaris state-model runtime probes, Twilight/extension coverage, quest/client quality and final distribution qualification remain separate work.
