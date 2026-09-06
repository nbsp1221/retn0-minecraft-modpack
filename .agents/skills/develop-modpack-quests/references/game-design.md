# Platform-independent quest design

Use this as advisory design vocabulary and evidence, not as a fixed quest formula, required sequence, or prescribed node structure.

## Start with context and purpose

There is no single quest formula that fits every game. Industry interviews identify recurring purposes such as guiding the player, teaching rules, providing engagement, giving gameplay context, and structuring progression, while emphasizing that the useful definition depends on the game and use case.

A coherent chapter has a legible context and primary purpose, and each required quest has one defensible reason to exist. Do not require branching, narrative, rewards, or a particular objective type merely because a generic design guide recommends it.

Source: [Yu, Guzdial, and Sturtevant, “The Definition-Context-Purpose Paradigm”](https://arxiv.org/abs/2110.04148).

## Trace rules to experience

Use a causal model inspired by Mechanics–Dynamics–Aesthetics:

1. **Rule or constraint:** what the game permits, requires, rewards, or makes costly.
2. **Expected behavior:** what the player is likely to do in response.
3. **Intended experience:** what the player should learn, feel, or become capable of.
4. **Falsifier:** what observed behavior would show the model is wrong.

Do not treat a quest objective as the cause of an experience when the underlying game rules reward a different behavior. Text cannot create an automation incentive when manual production remains cheaper and easier at the required scale.

Source: [Hunicke, LeBlanc, and Zubek, “MDA: A Formal Approach to Game Design and Game Research”](https://aaai.org/papers/ws04-04-001-mda-a-formal-approach-to-game-design-and-game-research/).

## Maintain nested goal horizons

Connect four horizons:

- **Action:** the meaningful thing the player does now.
- **Project:** the useful system or result produced during the current play session.
- **Chapter:** the new capability that changes future play.
- **Campaign:** the long-term fantasy the chapter advances.

A chapter that lists recipes or machines without connecting these horizons is documentation. A chapter with only distant projects creates goal drought; one with every intermediate component as a quest creates goal smog.

## Choose granularity from player-visible state changes

Quest count is an observation, not a target. Decompose the approved journey by player-visible state changes:

- split when a step can fail independently;
- split when its output is the input to a later transformation;
- split when it introduces a new interaction or mental model;
- split when completion needs a separate observable signal;
- split when the result becomes a reusable capability;
- merge repeated variants of an already learned interaction;
- merge ingredients that have no meaning outside one immediate assembly.

A paragraph that names several required machines, interactions, and outcomes is evidence that the semantic design may have compressed distinct beats, not permission to replace them with one checkbox.

## Order concepts, not operations

Teach the mental model required for independent play, not merely the click sequence that completes the tutorial.

Use these roles as a vocabulary:

- `orientation`: reveal the purpose, changed rule, and visible destination;
- `teach`: introduce one unfamiliar interaction with low failure cost;
- `guided_practice`: apply it once with bounded help;
- `independent_application`: state an outcome after the player has the necessary vocabulary;
- `integrate`: combine previously learned systems into a useful project;
- `milestone`: mark a durable change in capability;
- `optional`: offer mastery, expression, exploration, or convenience without obscuring the main path;
- `reference`: explain a rule without pretending that reading is progression.

Do not force every chapter through every role. Require only the roles needed to deliver and test its promise.

Factorio's tutorial postmortem distinguishes teaching production as a concept from making the player obey an order of operations. It introduces components separately, then asks the player to use them in a representative environment. It also removes challenges that test the wrong game experience.

Sources: [Factorio Friday Facts #284](https://www.factorio.com/blog/post/fff-284), [Factorio Friday Facts #306](https://www.factorio.com/blog/post/fff-306).

## Calibrate guidance to player knowledge

Choose the narrowest useful guidance level:

| Player state | Appropriate guidance |
| --- | --- |
| The rule is new or differs from normal Minecraft | Explain the changed rule and demonstrate one valid interaction |
| The player knows the parts but not their relationship | Give a bounded practice problem and relevant constraints |
| The player has already used the system | State the production or construction outcome and leave legitimate methods open |
| The information is reference material | Keep it outside required progression |

Provide help when it becomes actionable. Do not front-load a wall of information or repeat what an established in-game guide already teaches unless the pack changes that behavior.

Factorio uses contextual tutorials when the relevant system first appears instead of presenting every tip at the beginning. Source: [Factorio Friday Facts #160](https://www.factorio.com/blog/post/fff-160).

## Define honest completion requirements

Describe the state that should be true, independent of platform tracking:

- a resource was acquired;
- an interaction was performed;
- a useful batch was produced;
- a construction operates;
- several systems work together;
- a location or challenge was reached;
- the player can explain or demonstrate a concept.

Do not weaken “operate a sustained production line” into “own one machine” merely because the latter is easier to track. Record the required state first; downstream implementation must report if it can only observe a proxy.

## Treat fun claims as hypotheses

Data and graph analysis can establish reachability, burden, alternatives, and structure. They cannot prove interest, comprehension, frustration, or satisfaction.

For each chapter, state what player behavior should be observed and what result would trigger redesign. Prefer observation of what players do over asking whether they liked the author's intent.
