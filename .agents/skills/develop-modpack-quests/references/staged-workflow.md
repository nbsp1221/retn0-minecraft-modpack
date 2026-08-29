# Staged quest workflow

Use one authored artifact per design responsibility. Complete and lock only the current stage; never draft a downstream artifact to compensate for uncertainty upstream.

## Stage contract

| Stage | Owns | Must not own |
| --- | --- | --- |
| `intent` | purpose, player promise, entry and exit capability, required behavior, scope, freedom, failure conditions | quest nodes, FTB fields, copy, geometry |
| `graph` | quest goals, roles, semantic prerequisites, optionality, real completion states, reward intent | task types, localized wording, coordinates, shapes, icons |
| `tracking` | FTB tasks and rewards, completion proxies, platform limitations | semantic completion truth, player copy, geometry |
| `copy` | chapter and quest wording in every required locale | objectives, dependencies, tracking, geometry |
| `layout` | coordinates, shapes, sizes, icons, visual groups, dependency-line routing | semantic dependencies, completion, rewards, wording |

Store a chapter under one directory:

```text
<chapter>/
├── intent.yaml
├── graph.yaml
├── tracking.yaml
├── copy.yaml
├── layout.yaml
└── workflow.yaml
```

`workflow.yaml` is machine-managed. Do not hand-edit its hashes or statuses.

## Transaction rule

For the current stage only:

1. Read locked upstream artifacts.
2. Author the current artifact without drafting downstream choices.
3. Run structural validation.
4. Generate neutral evidence.
5. Interpret the evidence against approved intent.
6. Resolve any material product decision with the user.
7. Advance exactly one stage.

An autonomous goal loop may continue after a successful transition, but it must begin a new stage transaction and may not preload downstream output before the transition.

If an upstream artifact changes, reopen it. The workflow marks every locked downstream artifact stale. Preserve the files for review, but do not build from them until each affected stage is revisited and locked again.

## Result classes

- `error`: deterministic contract, schema, reference, or integrity violation. Block transition and build.
- `evidence`: neutral measurement such as coordinates, alignment groups, spacing, crossings, text repetition, or proxy strength. Never fail solely because of this evidence.
- `assessment`: LLM interpretation that connects evidence to approved intent and states uncertainty. Never present it as a script result.
- `decision`: approved product direction or an autonomous choice already authorized by the product contract. Record it in the owning artifact.

Do not create quality scores or thresholds for fun, clarity, beauty, pacing, natural language, or difficulty. A script may report that three nodes have different Y coordinates; it may not conclude that the layout is wrong.

## Tool

Use the machine workflow through the locked repository environment:

```bash
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py init <chapter-dir> --key <chapter-key>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py status <chapter-dir>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py validate <chapter-dir> --stage <stage>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py evidence <chapter-dir> --stage <stage>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py advance <chapter-dir> --to <next-stage>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py reopen <chapter-dir> --stage <stage>
uv run python .agents/skills/develop-modpack-quests/scripts/quest_workflow.py build <chapter-dir> --output <chapter.yaml>
```

`advance` accepts only the immediately following stage. `build` accepts only a workflow whose layout has been locked and whose upstream hashes remain current.
