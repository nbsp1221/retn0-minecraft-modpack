---
name: develop-modpack-quests
description: Edit, compile and review the 1.21.1 quest book, its layout, translations and completion rules.
---

# Quest changes

## Compare before editing

Read a matching human-authored chapter and adjacent chapters from a shipped pack. Start with the full screen, then inspect the tasks, hidden dependencies, optional branches and payoff. Match the job the player is doing. Record the source version in local review notes.

Examples include CABIN for production chains, TerraFirmaGreg and Monifactory for storage, and ATM and Create Chronicles for exploration.

Use the reference's grouping and pacing where they fit. Write original text and compose a distinct layout. Check that the main flow and related goals are visible at a glance. Use alignment, spacing and scale to show relationships. Avoid extra labels, hidden connections or new dependencies added solely to make the drawing work.

## Build

Edit the [chapter YAML](../../../stacks/1.21.1/pack/sources/ftbquests/chapters/). Preserve progress IDs when the completion meaning is unchanged. Check the [compiler format](references/ftb-schema.md) and [example](../../../tests/ftb-quests/fixtures/ftb-chapter.example.yaml) for the installed version.

```sh
pack=stacks/1.21.1/pack
uv run --locked python scripts/quest_tool.py doctor "$pack"
uv run --locked python scripts/quest_tool.py compile --help
```

Compile to staging with the installed book as the base. Compare generated chapters, links and both language files before installing the changes. Refresh the index and run `tools/check`.

## Review

- Compare the previous and proposed chapter with the reference at overview and working zoom. Inspect curves, icon overlap and reading order in the client. Obtain an independent review without the author's rationale for visual and gameplay judgments.
- Read Korean and English separately, then compare actions, names and warnings. Check that a player can find the same names in the game.
- Distinguish a crafting prerequisite, quest credit and a suggested sequence. Verify the first credit, the last required task and the chapter event with fresh progress. Check that skipping optional work still allows completion.
- On automated routes, keep intermediates out of the player's inventory. Check both the next order and the final goal. Forced completion cannot verify detection.
