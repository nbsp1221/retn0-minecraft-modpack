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

## Stage 6b — Implemented corrections and independent re-review

The installed candidate removes the mandatory preheater/improved-furnace investment from digital entry while retaining the electrical load-and-recovery lesson. The second load can be a useful machine selected for the player's factory. Preheating is now an optional throughput investment; branch isolation depends on the buffered grid, and a relay is optional when the wiring route does not need it. Two route regressions reject reintroducing a furnace-upgrade gate before the inscriber or infuser.

Both localized polymer recovery task labels now match replenishing a short feed and refilling the same store. The nonexistent neighboring rod project is no longer advertised. Both reactor shutdown task labels now require the described external stop-signal test before operation; they do not claim automatic fault-sensor testing. Cooling, waste handling, supervised low-rate observation, normal shutdown and the prohibition on draining a running reactor remain intact. Quest/task identities are preserved: these changes relax an overly specific route or align the stated confirmation with the existing practical objective; they do not invalidate previous completion.

Independent semantic review accepted these scoped corrections and the relay change. A separate reviewer inspected 35 bilingual Workbench images with actual CABIN, StaTech, protected and rejected-rc6 references. Its initial REVISE identified two English power-chapter endpoint titles colliding. Shortening them to “Net Power” and “Black Start” resolved that observed defect in four new captures, independently re-reviewed as ACCEPT. Source and compiled hashes bind both rounds; the second compilation differs from the first only in those two English titles. Reports and captures are retained under `.cache/stage6-candidate/`, `.cache/stage6-visual/` and `.cache/stage6-visual-v2/`.

This is scoped Workbench presentation acceptance, not native-client parity. Missing atlas icons, raw task JSON widgets, approximate fonts and selected-state styling limit the evidence. Native optional markers, generated task labels, locked/completed states and team behavior remain unverified. The kelp automatic-harvesting distinction, metaphorical factory/freight confirmation labels, whole-book visual coverage and player-experience hypotheses remain open.

## Stage 8 — Concrete confirmation labels and remaining supply-line findings

Six factory/freight checkmarks now name the actions already described by their quests: terminal stock insertion/retrieval, controller/channel inspection, cargo/customer selection, coupled train movement/braking, an empty-stock route test and use of delivered materials. The candidate changes only their Korean/English task titles and the corresponding design proof text. IDs, actual completion requirements, dependencies, optionality, rewards, layout and protected chapters remain unchanged; generated quest differences are confined to the two localization files.

An independent reviewer reached its initial verdict without reading previous semantic findings or the staged proposal, then accepted these six exact changes. A separate visual reviewer accepted the scoped candidate after inspecting 40 actual Workbench screenshots: bilingual candidate/original overviews and task panels, plus CABIN, StaTech, protected and rejected-rc6 comparisons. All twelve changed localized headings fit in the captured task panels. Longer train/route headings remain a native-client fit risk, not a confirmed Workbench defect. Raw JSON task widgets, font approximations and absent native states prevent a native FTB parity claim. Reports and pinned captures are under `.cache/stage8-quests/`.

The independent review also found additional work. The optional kelp branch truthfully permits hand harvesting, but does not fulfill its role as an automatic crop supply feeding the blend line. Strengthen automatic harvesting/collection and the actual transfer into mixing while preserving manual first-alloy bootstrap, optionality and mechanism choice. The blend/firing tasks must state their automatic feed/collection boundaries consistently; manually stocked sand is not automatically generated sand. Verify a concrete installed farm route rather than treating the Create harvester's bytecode and Ponder strings as an executed farm witness.

Adjacent remaining corrections include the English processing-pattern label saying only “encode” while its prose requires installation in the press provider, and “Order a Machine” naming a steel-casing order as a complete machine. The existing separate pattern setup, automatic return and processor-order jobs should remain separate. These are open findings, not covered by the six-label acceptance. Whole-book/native-client review and player-experience hypotheses remain open.

## Stage 11 — Installed supply-line and casing corrections

The optional supply branch now explicitly requires automatic kelp harvest/collection, automatic feeding of stocked sand through washing, automatic transfer of both ingredients to the mixer, and automatic firing/collection. Manual first-alloy bootstrap, manual stocking of sand, mechanism choice and optionality remain. Final alloy crafting is still allowed to be manual. Pattern setup explicitly includes installation, and the factory title and chapter promise identify a steel casing rather than a complete machine.

Independent semantic review found the obsolete chapter promise in the first candidate; it was corrected before the final compilation. Independent bilingual Workbench review accepted the six changed presentations against actual candidate/original/reference images. The reviewed compiled fixture was installed without further content changes. This resolves the specific source-level findings above, not whole-book presentation or player-experience questions.

Three confirmation meanings deliberately became stronger, so their identities were replaced:

| Retired key / quest ID | Replacement key / quest ID |
| --- | --- |
| `kelp_crop` / `30C7375E49AF7207` | `kelp_automation` / `5B8C432C4BF008F0` |
| `clay_washing` / `6146E52AE15C1720` | `clay_automation` / `6A1A155EBFBDD05C` |
| `blend_supply` / `03865F3319BEE762` | `blend_automation` / `78E865A9EDC9345D` |

Their item and confirmation task IDs also change. Existing completion of these retired goals does not satisfy the stronger goals. A detached test using the exact installed FTB implementation confirmed preservation of historical, unrelated and already-completed downstream records while requiring new explicit confirmation on all three replacements. No player save is rewritten. Actual player login, item detection, UI interaction and arbitrary existing-world migration remain untested.

A guarded fresh-world farm witness demonstrated three controlled regrowth/automatic harvest/collection cycles with a disconnected control, followed by strict log checks and same-world restart. It proves one feasible vanilla mechanism under the stated test conditions, not natural growth rate, survival acquisition, a complete crop-to-mixer production line or player comprehension. See [Stage 11 execution evidence and shutdown limitation](staged-remediation.md#stage-11--bound-farm-setup-and-install-the-reviewed-supply-goals). The inherited shutdown-tail warning is retained separately; native-client/full-book review and player-dependent hypotheses remain open.
