# Quest semantics and observation audit

The first independent semantic verdict is **REVISE**. This audit does not approve visual quality, claim that gameplay is fun, or establish campaign duration. The candidate is the eleven nonprotected campaign chapters at commit `80cd440`; protected metallurgy, Bounty Hunter and Twilight remain calibration baselines. No quest source or generated pack content changed during this review.

## Evidence and independence

The reviewer started with `fork_turns=none` and received the product contract, actual candidate sources, exact current runtime/qualified graph, role-matched CABIN/StaTech data, protected baselines and rejected rc5/rc6 data. Author rationale, campaign design proposals and prior verdicts were withheld before the initial verdict. The full report is `.cache/stage6-quests/independent-semantic-review.md`; it records concrete benchmark quest IDs and CABIN chapter hashes. Actual source comparisons included automatic supply/transport/transformation in CABIN stages 1, 2 and 4 and process-specific configuration in StaTech advanced electronics and nuclear content. Their recipe burden, custom mechanisms and nuclear risk model are not imported into this pack.

The root investigation separately inventoried all 432 tasks: 291 item, 78 checkmark, 48 kill, 10 advancement and 5 dimension tasks. The 78 checkmarks include three in protected metallurgy. Counts locate observation boundaries; they are not pass/fail quotas. `.cache/stage6-quests/observation-inventory.json` contains the per-chapter/per-task inventory; `observation-provenance.json` binds sources, captured config, exact FTB JAR and bytecode extracts.

FTB Quests `2101.1.33` matches the exact runtime manifest. Current and captured quest data set `default_consume_items: false`; no authored item-task override changes consumption or requires crafting provenance. Installed `ItemTask.submitTask` uses matching inventory counts for the nonconsuming/default route and raises stored progress when a higher count is observed. This proves possession, not a specific machine, new batch, automatic flow or sustained throughput. `CheckmarkTask.canSubmit` returns true rather than checking machinery. `DimensionTask.canSubmit` checks the submitting nonspectator player's dimension, not a complete expedition history. Shared team progress requires care when interpreting arrival and return.

The briefing already discloses item-possession detection and manual confirmation of plumbing/operation/yield in both languages. Therefore manual confirmations are not categorically dishonest, and setup acquisition can be meaningful when followed by a real commissioning task. Refinement should address the actual goal and proof gap instead of replacing every item task with another checkmark.

## Accepted findings and correction direction

| Priority | Candidate keys | Finding and disposition |
| --- | --- | --- |
| P1 | `power_grid.preheater`, `power_grid.power_budget`, `digital_chemistry.processor_workshop`, `digital_chemistry.infuser` | Digital-era quest entry necessarily traverses improved-furnace preheating, although the steel chapter offers parallel furnaces as an alternative. The actual machine recipes do not require preheating. Preserve useful grid/load learning, but remove the mandatory choice of this particular throughput investment. The exact revised learning task/dependencies need candidate review. |
| P2 | `polymer_chemistry.polymer_supply` | Both task labels require clearing a backed-up output; both descriptions instead ask for replenishing a starved feed. These are different failure conditions. Align the actual recovery exercise, task labels and descriptions; do not claim one demonstrates the other. |
| P2 | `polymer_chemistry.polymer` | Both locales advertise a neighboring rod order that does not exist. Remove the false navigation promise rather than inventing an otherwise unjustified quest to preserve the sentence. |
| P2 | `nuclear_operations.scram` | Both task labels require external and fault-condition shutdown testing, but both descriptions explain only external stop-signal testing. This is an instruction/task mismatch, not a localization mismatch. Establish exact supported control modes and a safe commissioning procedure before deciding the final requirement; preserve the prohibition on deliberately removing coolant from a running reactor. |

Additional refinements: `power_grid.wire` requires a relay even though its text permits direct point-to-point wiring; task optionality should match the valid route. `create_ore_beneficiation.kelp_crop` demonstrates regrowth/harvesting, not automatic harvesting; do not count it as evidence of an automated supply branch. Several factory/freight checkmark labels are metaphors rather than the actions to confirm; their descriptions supply the missing actions, so revise labels for clarity without claiming the machinery is automatically detected.

The reviewer also identified strengths worth preserving: the factory steel-casing order joins real press and processor work; the return-path task distinguishes returned output from a manually inserted matching item; polymer branches expose separate transformation/recovery duties; nuclear cooling/waste/startup responsibilities are separated; turbine and both rail systems remain optional; and independent planetary destinations avoid a fictitious visit/return gate. These are bounded source/design judgments, not observed player outcomes.

## Remaining work and documentation correction

Implement and re-review the concrete semantic corrections, then compile to staging and obtain comparable Korean/English overview, working-zoom and selected-task views against actual references. The reviewer saw no candidate/reference screenshots and correctly returned **INSUFFICIENT EVIDENCE** for presentation. Source coordinates and zero-overlap metrics cannot substitute for that review. Native-client task widgets, generated labels and team behavior remain separate verification concerns.

The playtest checklist's old 100–140/140–200-hour targets contradicted the product contract and have been corrected to approximately one month of actual team elapsed play. This is an unmeasured product target, not a calendar schedule, sum of person-hours or justification for inflated waits/deliveries. No new user policy decision was needed: the contract already states the replacement.

This closes the stale-target documentation discrepancy and supplies actionable independent findings for A5/A6. It does not close quest quality, visual review, remaining dynamic-process evidence, resource-tool coverage or final candidate qualification.
