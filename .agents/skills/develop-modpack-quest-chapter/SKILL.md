---
name: develop-modpack-quest-chapter
description: Orchestrate an evidence-backed Minecraft modpack quest chapter from product-intent discovery through semantic design, FTB presentation, deterministic compilation, and QA. Use for end-to-end chapter creation or revision when multiple quest skills must cooperate. Route work in order, preserve each specialist's responsibility boundary, pause for unresolved material product intent, and avoid loading or executing downstream stages before their inputs are ready.
---

# Develop Modpack Quest Chapter

Coordinate the quest workflow. Do not duplicate specialist guidance or make their decisions centrally.

## Orchestration principles

- Load only the skill needed for the current stage.
- Treat every handoff artifact as a contract; downstream work may report conflicts but cannot silently mutate upstream intent.
- Ask no question that pack evidence can answer.
- Stop for a product decision only when `define-modpack-quest-intent` identifies a material intent gap.
- Do not confuse structural validation, server startup, rendered appearance, or playtesting with one another.
- Resume from the earliest failed owner instead of patching symptoms downstream.

## Stage order

### 1. Establish facts

Use `query-modpack-facts` for exact installed resources, recipes, processes, capabilities, and evidence gaps.

If facts are missing, obtain them or report the evidence blocker. Do not ask the user to supply discoverable technical data.

If the fact dossier contains a blocking unknown, stop at this stage. Do not reinterpret it as a limited non-blocking state downstream.

### 2. Establish progression

Read the relevant progression contract. Use `design-modpack-progression` only when campaign role, process order, capability gate, burden, or bypass policy is absent or contradictory.

Do not let quests define game progression retroactively.

### 3. Define chapter intent

Use `define-modpack-quest-intent` to recover existing approval and test intent readiness.

If it asks a material product question, present that question and stop the workflow. Resume here after the user decides. Do not preload a semantic design as a hidden default.

Exit only with an approved chapter-intent contract.

### 4. Design semantic quests

Use `design-modpack-quests` to build the coverage ledger, player journey, semantic graph, completion states, reward intent, and playtest hypotheses.

Run its deterministic validator. Return intent conflicts to stage 3, progression conflicts to stage 2, and fact gaps to stage 1.

Exit only with a mechanically valid platform-independent design artifact whose evidence, benchmark, and playtest states remain separately reported. Mechanical validation is not design approval.

### 5. Design FTB presentation

Use `review-ftb-quest-presentation` to create or review player-facing wording, localization, information hierarchy, shapes, coordinates, icons, grouping, and rendered graph readability.

Return semantic changes to stage 4. Presentation must express the graph rather than redesign it.

### 6. Compile and validate FTB data

Use `manage-ftb-quests` to compile explicit intent, preserve IDs, validate localization and references, round-trip SNBT, and render diagnostic output.

Compilation may choose platform primitives and report proxy limitations. It may not weaken completion intent without returning to stage 4.

### 7. Integrate and QA

When implementation is authorized:

1. Install generated output only after staging validation passes.
2. Run repository content validation and packwiz refresh.
3. Start the clean dedicated server and audit quest-loading errors.
4. Compare the rendered chapter against the approved presentation.
5. Record player-experience claims as playtest hypotheses until the user plays the client.

Mechanical QA can reject broken content. Only actual play can establish fun, comprehension, frustration, and pacing.

## Failure routing

| Failure | Owner |
| --- | --- |
| Unknown item, recipe, process, or capability | `query-modpack-facts` |
| Incoherent gate, route, burden, or bypass | `design-modpack-progression` |
| Missing purpose, experience, scope, or freedom decision | `define-modpack-quest-intent` |
| Missing or unjustified goal, dependency, completion, or reward intent | `design-modpack-quests` |
| Wording, localization, hierarchy, layout, or visual readability | `review-ftb-quest-presentation` |
| ID, schema, SNBT, reference, compilation, or runtime-equivalence defect | `manage-ftb-quests` |

Never fix an upstream defect by adding explanatory text, moving nodes, weakening a tracking task, or inventing a recipe.

## Status reporting

Report only:

- current stage and completed handoffs;
- blocking decision or evidence gap, if any;
- validation evidence for completed stages;
- next stage.

Keep detailed domain reasoning in the owning artifact rather than copying it into the orchestrator report.
