# Repository instructions

Keep each Minecraft stack reproducible from a clean checkout. Write repository documentation in English. Preserve both Korean and English in the game.

## What belongs in Git

- Track shared configuration, editable sources, installed pack files, build tools, tests and required notices.
- Keep setup and recovery instructions with the relevant stack. Document recurring problems by symptom, affected version, corrective action and how to verify it. Link to the setting or upstream fix when useful.
- Keep private settings, worlds, player data, third-party binaries, exports, logs, research and one-off reports outside Git. No required workflow may depend on local notes or a sibling checkout.

## Changes

- Work within the requested version under [stacks/](stacks/). Use packwiz for downloads and regenerate the index with `packwiz refresh` from the pack directory.
- Preserve the long-running cooperative campaign. Moon landing completes the main path. Exploration and transport are optional. Quests guide play without gating crafting.
- Follow comparable published packs and player reports when making design decisions. Reproduce failures and check upstream fixes before adding overrides. Record what allows a workaround to be retired.
- Use the relevant [project skill](.agents/skills/) for progression, quests, recipes, visuals or artifact verification. Ask before changing the intended experience, migrating a persistent world or publishing.

## Verification

Follow [the maintenance guide](tools/README.md) for checks and isolated server tests. Verify changed behavior in the game when a static check cannot establish it. Report gaps.

Use disposable copies for tests. Check disk and memory budgets before launch, monitor pressure during the run and stop test services normally. Verify shutdown before removing only test-owned data. Protect original saves and backups.
