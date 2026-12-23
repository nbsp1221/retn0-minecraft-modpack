---
name: query-modpack-facts
description: Verify a mod, recipe, dependency or resource against the exact version installed by a stack.
---

# Verify installed content

Start with the [stack listing](../../../tools/README.md#update-a-stack). Match provider, project ID, file or version ID, side and download hash in the packwiz metadata. Check direct downloads against their pinned URL and hash. Verify that alternate providers deliver the same bytes before treating their files as equivalent.

Inspect the exact JAR and effective configuration. Raw data can differ from the running game after scripts, tags and generated resources load. For runtime recipe evidence, add `--recipe-runtime-output .cache/recipes` to the [isolated test](../../../tools/README.md#test-the-server) with a new output path. Use `scripts/validate-campaign.py --help` for the runtime and resource checks.

Distinguish generated blocks from obtainable drops, recipes from measured throughput and observations from assumptions. Record unresolved evidence in the task result.
