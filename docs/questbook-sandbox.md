# Sandbox campaign questbook — 0.2.0-rc3

Historical rc3 evidence. The [rc4 campaign questbook](questbook-campaign.md) describes the current pack.

The main questbook now separates production prerequisites from suggested routes and optional industrial projects. Rail freight does not gate rockets. Lunar homecoming does not gate other destinations. Landing, building locally and continuing an expedition can coexist within Stellaris's actual fuel and equipment limits. The [product contract](product-contract.md) records this user-approved intent; rc1 and rc2 records are historical evidence, not a requirement to restore their itinerary.

The pack contains 11 chapters, 205 quests, 317 tasks, 145 rewards, 19 native quest links and nine native chapter captions. These counts are implementation results. The nine main chapters were revised; Twilight Forest and Bounty Hunter, including their translations, are preserved. Recipes, installed artifacts, world generation and the metallurgy process/yield contract are unchanged from rc2 (`4c55afa`).

## Decisions grounded in actual comparisons

CABIN is the primary reference. Community discussions such as [questbooks players recommend](https://www.reddit.com/r/feedthebeast/comments/1fuu28j/modpack_with_the_best_questing_you_have_seen/) and [questing pack candidates](https://www.reddit.com/r/feedthebeast/comments/17eg5c7/what_are_the_best_questing_modpacks/) were discovery evidence only. Design decisions use actual quest data and its rendering in the existing Modpack Workbench:

- [CABIN](https://github.com/ThePansmith/CABIN/tree/10bf2d88cc072851ebe45acaf5a56c879a601bb8/config/ftbquests/quests): revision `10bf2d88cc072851ebe45acaf5a56c879a601bb8`, 13 chapters and 486 quests. Both supplied locales were resolved, including resource-pack translation keys.
- [StaTech Industry](https://github.com/TheStaticVoid/StaTech-Industry/tree/45057014b17f0bf884511f842e7dfdd051c94c4a/config/ftbquests/quests): revision `45057014b17f0bf884511f842e7dfdd051c94c4a`, 14 chapters and 1,389 quests. English is the reviewed source; unavailable Korean falls back to English.
- [All the Mods 10](https://github.com/AllTheMods/ATM-10/tree/2aa4377517a1c55b87790566e564ec08e3a8b96f/config/ftbquests/quests): revision `2aa4377517a1c55b87790566e564ec08e3a8b96f`, 65 chapters and 4,770 quests. Basic Logistics is the main additional choice-design comparison; the protected chapters also have comparable upstream layouts.

| Observed design and why it works | Difference found in rc2 | Applied decision |
| --- | --- | --- |
| CABIN Overview (`75FB28B253B14876`) shows the player's longer project and useful side capabilities in one view | A campaign map could read as an obligatory journey through every factory and planet | Three labelled rows distinguish recommended industrial milestones, optional factory projects and destinations; map entries are native navigation links, with no invented prerequisite edges |
| CABIN stage 3 (`286510750C333C1F`) explains three ways to obtain Refined Radiance; `59D2104DB6AE93FD` distinguishes stocked components from a fully automated supply | Owning one particular machine, finishing AE2 orders and reserving a second fuel load could become permits for unrelated progress | Preserve alternative power, crushing and plate-making methods; separate processor production from network automation; make replenishment and reserves demand-driven projects |
| CABIN stock control (`472FB03D0E5A38D6`) responds to actual dropped-item overflow; Lifesavers includes independently useful roots such as `1127129CBA2B5E6F` | Optional equipment and selected technologies were mixed into the main chain | Stock controls, railways, turbine generation and local bases have concrete uses without becoming universal gates; their circular shapes consistently mark optional main-book projects |
| CABIN stage 1 brings parallel material feeds into a working production goal and asks the player to revisit bottlenecks | Merely removing edges would leave disconnected equipment lists | Keep foundry assembly, washing, actual freight delivery and factory orders as concrete integration goals; explain where input or output can stop the system |
| StaTech's space chain (`53E67D11D3D273B1`, `11825C288F04BC30`, `0B55848F472EC20D`, `41C6121EB29BDCD0`) has material-dependent probe tiers | A visually similar planet ladder in this pack lacked that mechanic | Do not transfer StaTech's tier order to Stellaris. Its useful lesson is to expose the actual input dependency; here flight range, engine fuel and equipment determine reachable legs |
| ATM10 Basic Logistics (`3DEB33F78398EAD6`) offers separate transport families, including Pipez `2329AA0AFBEF1E13`, Mekanism `34CFE1439262AA72` and Integrated Dynamics `6E05B62A40D5A891` | Create trains had become a prerequisite for the separate IR railway project | Two labelled rail projects can be pursued separately. Neither is mandatory for space; real customers give either railway a purpose |

The controlled rendering comparison uses imported SNBT, not a recreation of the reference layouts. No native Minecraft benchmark capture is claimed. CABIN's fictional mechanisms, exact coordinates and quantities, StaTech's Modern Industrialization recipes and ATM10's broad mod catalog were not copied. Reference density is not a required quest count.

## What the campaign now allows

The opening foundry joins actual structural components and a working installation. Iron can be cast before bronze, and raw iron remains a lower-yield alternative to hand-ground dust. The Create chapter teaches transmission and a working washing line while allowing different power sources, millstones or crushing wheels, and iron sheets made by the IE hammer or Create press.

Steelmaking can start on charcoal. Coke's creosote, a generating workshop and wiring form their own useful project; they are not permits to make steel. Metal pressing accepts a compatible power source. Brass assembly, steel parts and optional controls occupy distinct lanes. The railway chapter offers a factory shuttle and an IR bulk-freight project independently, with an actual delivered load as the goal and return cargo only when it has a customer.

The processor workshop unlocks the inscriber capability; the three processor types are optional tasks to make for current orders. Mekanism casing production consumes calculation processors, while rocket noses consume engineering processors. Neither requires completing an AE2 autocrafting installation. Chemistry retains real oxide, acid, fluoride and fuel-blending relationships. Cooling, waste handling and a tested stop control remain essential learning before the first reactor burn because the installed reactor can fail and release radiation. Hazmat equipment is recommended, not an inventory prerequisite for a remotely operated sealed system. A turbine is an optional electricity project; fission waste can feed mission pellets without one.

Spacecraft parts converge on assembly. Oxygen equipment, fuel preparation and optional rehearsal remain visible beside it. Text distinguishes possessing a rocket from being ready to launch. The Moon is recommended for a short first flight, while links expose other destinations without requiring lunar return. The expedition chapter presents four destinations across one row, optional local projects beneath them, and a separate homecoming below. Homecoming requires **one** visited destination, not all four. Its universal OR lines are intentionally hidden to avoid implying a chain through the local projects; the caption and dependency details state the actual rule.

Both return quests use per-quest `progression_mode: linear` so starting on Earth does not satisfy a return before a qualifying journey. The space chapters themselves remain flexible. Dimension tasks detect arrival, inventory tasks detect possession, and labelled manual confirmations record player-performed tests. None automatically proves a connected factory, sustained production or every teammate's equipment. Existing task completion is not reset on upgrade.

All 205 quest IDs are retained. Two old tasks are intentionally retired: treated wood inside the coke-oven objective, and mandatory replenishment inside the first-engine objective. The inscriber task is new; the three processor task IDs are retained as optional tasks. Rewards are unchanged from rc2 and continue to emphasize small food, light and decoration rewards instead of technical shortcuts.

## Exact mechanics and dependency evidence

[The per-edge record](../stacks/1.21.1/pack/sources/ftbquests/dependency-evidence.yaml) explains all 106 main-book dependencies, including those inside optional projects. The validator checks exact coverage and 13 alternate-route scenarios. Those scenarios establish graph availability, not that a player has fuel or a working machine.

Installed IE `12.4.2-194` includes charcoal and coke blast-furnace fuel definitions. Installed Stellaris `1.4.25` uses distance difference and fuel range in `RocketEntity.canGoTo`; the inspected predicate does not depend on visit history or quest completion. Its standard fuel range is 19.22 distance units per mB and the basic tank holds 3,000 mB. Planet data and the decoded values give these minimum standard-fuel quantities, rounded up:

| Leg | Minimum fuel | Consequence |
| --- | ---: | --- |
| Earth → Mars | 2,899 mB | A basic tank can make the outward leg; onward travel needs a resupply plan |
| Earth → Venus | 2,134 mB | A first visit need not pass through the Moon |
| Earth → Mercury | 4,787 mB | Standard fuel in a basic tank cannot make this direct leg |
| Mars → Mercury | 1,889 mB | A refuelled intermediate stop is an alternative to increasing direct-flight capacity |
| Venus → Mercury | 2,654 mB | Another valid intermediate route; a fixed planet itinerary is unnecessary |

These are per-leg calculations for the specified fuel, not suggested packing quantities or proof of a complete expedition. Engine compatibility, oxygen, suits and landing supplies still matter. Exact JAR bytecode and planet JSON were inspected alongside the current runtime recipe graph. The unchanged nine custom recipe handoffs were rechecked against that graph; `149` campaign item/icon references resolve in the exact runtime registry.

## Visual review and inspection product

The existing Modpack Workbench imports the installed pack's `config/ftbquests/quests` through `modpack-import-quests`, with source-file fingerprints. It also provides rc2, CABIN, StaTech and ATM10 comparisons. All 11 chapters can be selected, both locales work, nodes expose title, description, tasks, rewards and prerequisites, and native links navigate to the real target quest. Layout observations remain available in the diagnostics tab.

All 11 chapter overviews and a selected working view of each of the nine main chapters were reviewed in Korean and English at 1600 × 1000. Every chapter was also reviewed beside a reference: CABIN Overview, Metallurgy, stages 1, 2 and 5; ATM10 Basic Logistics; StaTech Nuclear and Space; and the protected chapters beside their ATM10 counterparts. The changed processor objective received an additional final review in both languages.

Review found and repaired an ambiguous mixture of required and optional circles, a steel edge passing through an unrelated upgrade, a caption touching the Moon route, a return node above the destinations that visually suggested a gate, and clipped curves and titles in comparison view. The main layouts now use process convergence, separated optional projects and destination columns. Protected chapter crowding was observed but not changed.

Workbench itself received only native caption/localization/alpha support, a prerequisite-mode detail field and fitting to rendered labels and curved paths. Its existing importer, graph view, comparison and diagnostics are reused. The web font, single-line captions, abbreviated missing atlas icons and incomplete custom 3D/rich-text rendering remain limitations; web review is not Minecraft client parity. Simulated lock states are not live team state. Geometry diagnostics are observations, not quality scores; hidden OR lines and unavailable atlas icons must be interpreted accordingly.

## Verification and playtest boundary

The [final-state evidence manifest](questbook-sandbox-evidence.json) records pack hashes, protection checks, artifact validation, test results, Workbench revision and server evidence. Large captures, reference corpora, exact JARs, runtime exports and the `.mrpack` remain in ignored local storage. The first server comparison exposed FTB's Boolean-to-byte caption serialization and omission of quest-link `size: 1`. Exact installed bytecode confirmed both defaults; targeted normalization accepts them while regression tests still reject changed label visibility or link size.

The final rc3 pack passed a fresh dedicated-server installation, readiness checks, normal shutdown and restart with the same saved data. Its saved quest data is semantically equivalent to all 15 installed SNBT files. The disposable server was then stopped normally with exit code 0. The development server also passed normal shutdown/restart and exact quest equivalence with rc3 loaded. Its first check encountered an earlier connection error in accumulated logs; the final check used a fresh execution log and passed the unchanged strict log audit.

Validation passed 39 quest compiler tests, 17 quest design tests, 43 project tests and 74 Workbench tests, plus the applicable lint and JavaScript syntax checks. Pack validation found 144 artifacts and 353 indexed runtime files with no errors; the exported rc3 `.mrpack` validated all 144 artifacts and 209 overrides. Browser checks exercised all 205 nodes in both languages and all 19 native links in both languages. The 53 final captures cover bilingual chapter/working views, all 11 reference comparisons, the preview and diagnostics. All nine main chapters have zero reported node overlaps, edge crossings and edges through unrelated nodes; this is a geometry observation, not evidence of fun or readability by itself.

The remaining player-dependent questions are concrete:

- Do players recognize circles as optional projects and map links as navigation, especially when switching from the protected chapters' older visual grammar?
- Does demand for parts make automation attractive without forcing every factory project before launch? Observe the first decision to automate a repeated order.
- Can players who skip railways still understand the intended large industrial flow? Observe whether optional freight finds real customers in solo and team play.
- Do players choose a destination and refuelling plan without interpreting the Moon recommendation as a lock? Observe the first non-lunar departure and preparation mistakes.
- Does separate nuclear safety learning prevent avoidable failures without becoming reading fatigue? Observe skipped explanations and actual shutdown tests.
- Do local bases and returning factories sustain interest over the contract's target duration? CABIN-relative difficulty, fun, comprehension, pacing, fatigue, completion time and multiplayer coordination remain unproven until playtesting.
