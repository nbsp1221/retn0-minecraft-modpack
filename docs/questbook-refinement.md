# Questbook refinement — 0.2.0-rc2

Historical release record. The [rc3 sandbox questbook](questbook-sandbox.md) and [product contract](product-contract.md) supersede its prescribed railway, return and planet sequence. Its original validation numbers and hashes describe that earlier state.

The nine industrial chapters now describe connected factory projects, repeatable production and a return journey supported by earlier infrastructure. The book contains 11 chapters, 205 quests, 318 tasks, 145 rewards and nine native FTB quest links. The count is an implementation result, not a design target.

The large progression, all recipes, installed mods, world generation and the metallurgy process contract remain unchanged from `61aca67`. Twilight Forest and Bounty Hunter chapter files are byte-identical to that baseline; their Korean and English translations are unchanged. Existing quest keys and IDs are retained. The [rc1 implementation record](campaign-implementation.md) describes the unchanged physical recipe handoffs; its artifact hashes and server results belong to rc1.

## Comparison that informed the changes

CABIN was the primary taste reference. Community recommendations were used to find candidates, including [this quest-pack discussion](https://www.reddit.com/r/feedthebeast/comments/1pjlubt/best_questingprogressionbased_modpacks/) and [this StaTech discussion](https://www.reddit.com/r/ModdedMinecraft/comments/1dz55e1/). Popularity was not treated as evidence that a particular quest or layout would fit this pack.

Actual source corpora were inspected and imported into the existing Modpack Workbench:

- [CABIN](https://github.com/ThePansmith/CABIN/tree/10bf2d88cc072851ebe45acaf5a56c879a601bb8/config/ftbquests/quests), revision `10bf2d88cc072851ebe45acaf5a56c879a601bb8`: 13 chapters and 486 quests, with its resource-pack Korean and English translations resolved.
- [StaTech Industry](https://github.com/TheStaticVoid/StaTech-Industry/tree/45057014b17f0bf884511f842e7dfdd051c94c4a/config/ftbquests/quests), revision `45057014b17f0bf884511f842e7dfdd051c94c4a`: 14 chapters and 1,389 quests. Its English text is the reviewed source; missing Korean falls back to English.
- The project's unchanged Twilight Forest and Bounty Hunter chapters remain available as internal comparisons. Monifactory was investigated as another candidate, but unresolved translation references in the available checkout prevented a comparable text review; no design claim relies on it.

| Actual reference evidence | Difference in the previous book | Application here |
| --- | --- | --- |
| CABIN overview, `75FB28B253B14876`, chapter milestones and Moon ending `4F7A70041B67A348` | The whole campaign was buried in one briefing node | Nine native links show the factory milestones and expedition route without duplicating completion tasks |
| CABIN stage 1 completion `3F45DFEF31838A00` asks the player to revisit production bottlenecks | Commissioning often ended at a generic confirmation | The first ore line asks for one observed bottleneck repair; later orders and refueling explicitly require replenishment |
| CABIN stage 3 `472FB03D0E5A38D6` controls stock; `194B973EAF17809C` reuses an existing forestry supply | Earlier factories had little continuing attention in the prose | Optional stock control, repeat orders and useful return cargo give earlier production an ongoing customer |
| CABIN stage 3 `286510750C333C1F` explains alternative routes | Some operating instructions sounded like a single prescribed build | Sulfur conversion remains a valid bootstrap, infusers can be dedicated or batched, and empty rail returns remain valid without a customer |
| StaTech `0B22FBBA7374A2E5` and `38F5AD2112FF7017` explain machine interaction at the moment it is needed | Late industrial nodes compressed important input/output behavior | Fuel chemistry is separated into oxide, acid, fluoride and blending work; refinery by-products, station docking and oxygen filling are explicit |
| StaTech `343127A42BA0B83C` makes a by-product useful downstream; `2121C4F2CF127435` connects component production to later orders | Coke production and electricity had no visible by-product workshop | Creosote becomes treated wood for the generating workshop; AE2 orders test the same supply path twice |
| CABIN's spaced project overview and StaTech's grouped industrial branches, rendered in the same workbench | Several later chapters repeated a narrow vertical ladder | Steel has alloy and heavy-industry lanes; digital chemistry pairs orders with material processing; nuclear joins fuel and safety work; space joins parallel launch preparations |

These are adaptations of observed functions. CABIN's fictional mechanisms, exact coordinates, thresholds, quantities and large component rewards were not copied. StaTech's Modern Industrialization recipes and chapter density do not describe this pack. Public CurseForge galleries for CABIN, Create: Above and Beyond and StaTech exposed no gallery entries during review. An image-search candidate for StaTech returned a broken image in the browser. No native benchmark-game capture is claimed; the controlled comparison uses the actual quest data in Workbench.

## What changes for the player

The briefing is a map to actual completed factories. Steel now gives coke's liquid by-product a workshop and offers stock control when repeated transfer becomes useful. Freight requires working station loading as well as a locomotive and route. Digital chemistry teaches recurring orders and infusion-material management. Nuclear fuel preparation exposes the acid and fluoride supply before the centrifuge, alongside cooling, waste handling, protective equipment and a tested stop control.

Launch preparation branches into oxygen and equipment, fuel with a separate return reserve, and spacecraft components. The reserve test uses containers before the rocket is assembled, avoiding a circular instruction. Lunar operations rehearse the return close to home. Mars expands fluid storage with local material; Venus tests redeployment of a proven supply kit alongside a geological sample; Mercury adds a solerium-based energy bank. The ending asks the player to return with the crew and samples and check that the factories still answer an order.

Item tasks detect possession, dimension tasks detect arrival, and explicitly labelled confirmation tasks record a player-performed test. The briefing explains the detection boundary once. Neither a checkbox nor a shared team quest proves a connected factory, a traveler's oxygen supply or sustained operation. Required operating tests remain explicit in the local objective; optional refinements do not block later chapters.

New rewards are small amounts of food, tea, lights, paintings and banners. No new reward supplies a core machine or skips a technical era. Existing early-metallurgy yields and task quantities are unchanged. Added requirements on an existing save may leave a previously completed quest already complete under FTB team progress; this release does not reset player progress or claim to retroactively enforce new checks.

## Visual review and local inspection

The existing `modpack-workbench` importer reads the final pack's `config/ftbquests/quests` directly and records each source-file hash. Its comparison selector includes `retn0 · 0.2.0-rc2`, the preserved `61aca67` book, CABIN and StaTech. Chapter selection, Korean/English switching, task/reward/dependency details and layout diagnostics operate on that projection. The product additions are native quest-link import/navigation/diagnostics, visible titles by default, and a minimum working zoom that retains neighboring context when a node is selected.

Every changed chapter was reviewed at 1600 × 1000 in both locales, at overview and a 12-unit working viewport with selected details. Captures are in the workbench's ignored `qa/refinement-{ko_kr,en_us}-{0..8}-{overview,working}.png`. Comparison captures include `refinement-before-cabin-overview.png` and `refinement-statech-steam.png`. The final views fixed hidden foundry dependency lines, an actual spacecraft edge crossing, overlapping spacecraft paths, and crowded English chemical titles. The nine main chapters have no detected node overlaps, edge crossings or unresolved dependencies/links in the enabled Workbench geometry diagnostics. Protected chapter diagnostics were not used as permission to edit them.

The overview shows the foundry component fan-in, the split factory lanes, optional side branches and the joined launch project. Selected text wraps inside the details panel; long content scrolls. This is web evidence, not Minecraft client parity. The reused atlas lacks some icons, which appear as abbreviations, and cannot reproduce all custom 3D items, generated Minecraft tooltips, FTB rich text or real team state. State previews are simulated. Missing atlas assets are informational diagnostics, not missing pack registry entries.

## Final-state verification

Verification outputs and the local distribution are retained outside Git under `.cache/questbook-refinement/`. The exact results and artifact fingerprints are recorded in [the evidence manifest](questbook-refinement-evidence.json). Pack integrity reports 144 artifacts and 353 indexed runtime files; content validation reports 11 compiled chapter sources and no errors. All 15 SNBT files pass typed round-trip checks. The distribution matches all 144 artifacts and 209 overrides.

A clean dedicated server installed successfully, loaded 11 chapters and 205 quests in two languages, serialized equivalent quest data, stopped with exit 0 and all dimensions saved, and restarted healthy with the same data. The saved data includes all nine native links. The development server is also healthy on rc2; its changed chapter files and both locale files match the final pack byte for byte, and its complete chapter/localization semantics pass the same comparison. Tests passed: 38 compiler, 17 design, 38 project regressions and 74 workbench tests; Compose lint and JavaScript syntax checks passed.

The first runtime comparison exposed FTB’s omission of explicit `count: 1` on three single-item rewards. Exact installed bytecode confirmed this default behavior. A focused normalization and a regression test for changed quantities resolved the comparison, after which the entire clean-server cycle passed again.

The existing server smoke tool's `--quest-runtime-output` option is restricted to a fresh volume with restart verification. It uses a temporary KubeJS reload hook to invoke the installed FTB `markDirty()` and `saveNow()`, copies the serialized quest root, and runs the existing compiler's semantic `runtime-diff`. The hook is removed even if reload or comparison fails and is never part of the pack or distribution. The same disposable data is then stopped normally and restarted without the hook.

```bash
uv run python scripts/server-smoke-test.py \
  --pack stacks/1.21.1/pack \
  --server-root stacks/1.21.1/server \
  --fresh-volume --restart --timeout 900 \
  --quest-runtime-output .cache/questbook-refinement/runtime-saved
```

## Playtest hypotheses

- Players recognize a recurring factory customer before expanding storage or repeating handcrafting; observe what they do after the first failed second order.
- Solo players can alternate the freight and chemistry branches without feeling forced to maintain both at once; observe abandoned projects and context switching.
- Nuclear chemistry and safety preparation add meaningful engineering decisions without excessive reading or setup fatigue; record where players leave the questbook for other help.
- Mars, Venus and Mercury feel like different supply projects rather than repeated arrivals; observe whether local storage, packed equipment and energy reserve actually change expedition preparation.
- The return reserve and ground rehearsal prevent avoidable stranding without making travel feel bureaucratic; observe packing mistakes and skipped optional checks.
- CABIN-relative difficulty and the contract's first-rocket and full-campaign time ranges remain calibration targets. Automated checks establish none of these player outcomes.
