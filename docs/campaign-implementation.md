# Industrial space campaign — 0.2.0-rc1

Historical release record. The [rc3 sandbox questbook](questbook-sandbox.md) and [product contract](product-contract.md) supersede its prescribed railway, return and planet sequence. Its original validation numbers and hashes describe that earlier state.

This is the historical rc1 implementation and validation snapshot. The [rc2 questbook refinement](questbook-refinement.md) records the current quest content and evidence.

At rc1, the 1.21.1 NeoForge pack contained a continuous campaign from the approved foundry through reusable off-world outposts and Earth return. Seven new chapters add 60 quests in Korean and English; the full book contains 11 chapters and 194 quests. The existing foundry, beneficiation, Twilight Forest and Bounty Hunter chapter files retain their persistent IDs and content. No downloadable mod, world-generation setting or early-metallurgy process was changed.

This record describes the implementation and evidence. The [product contract](product-contract.md) remains the authority for product intent.

## What the player builds

| Chapter | Completed operating capability | Connection to the next work |
| --- | --- | --- |
| Campaign briefing | Understand the expedition and the book's confirmation limits | Begin the existing casting and beneficiation chapters |
| Steel and power | Brass production, coke-fired steel, structural components, distribution and a metal press | Supply railway works, processor fabrication and machine construction |
| Freight network | A local Create transfer and an Immersive Railroading bulk route between producing and consuming sites | Deliver supplies to the industrial and launch sites |
| Digital chemistry | AE2 production orders, Mekanism material treatment, gas handling, ethylene, HDPE and control circuits | Supply repeated machinery and the nuclear fuel plant |
| Nuclear operations | Fuel chemistry, cooling reserve, external shutdown, waste management, useful power and plutonium processing | Supply the spacecraft's encapsulated power source |
| First rocket and lunar base | A complete Stellaris rocket, suit, oxygen, fuel and a reusable lunar outpost with a return test | Obtain desh and install the larger fuel tank |
| Planetary logistics | Mars, Venus and Mercury outposts, local material samples and Earth return | Keep the Earth supply factories and the outposts reusable |

Freight and digital chemistry can develop alongside each other after the steelworks. The rocket work order joins freight operation with nuclear readiness. Polonium processing is optional; the rocket uses plutonium and does not require the optional solar-neutron route. Food, building, magic and exploration remain parallel activities.

Each authored quest has a goal, a reason, completion evidence and a next capability. Sources live in `stacks/1.21.1/pack/sources/ftbquests/chapters/`; the matching `campaign-designs/` records retain the semantic rationale. The compiler generates chapter SNBT and both localization files. Explicit cross-chapter semantic keys resolve to checked persistent IDs; `validate-campaign.py` rejects drift against the owning source.

Item tasks detect possession and normally do not consume stock. Operating objectives include an explicit player confirmation because the book cannot inspect a connected factory, sustained throughput, railway delivery or cooling reserve. Dimension tasks detect arrival. Linear chapter progression prevents the Earth return task from completing at the start of the campaign, but shared team state cannot prove which traveler returned; the final confirmation explicitly belongs to the player.

## Physical recipe changes

The recipe changes are concentrated in `kubejs/server_scripts/progression/industrial_campaign.js`. They use installed items and machines. There are no new campaign tokens or custom intermediate items.

| Output or removed route | Implemented change | Reason |
| --- | --- | --- |
| AE2 inscriber | Steel, copper plates, pistons and a Create electron tube | Connect processor fabrication to the steelworks and mechanical workshop |
| Mekanism metallurgic infuser | IE heavy engineering and a Create brass casing, with steel, osmium, furnaces and redstone | Make chemical machinery a development of the established factory |
| Mekanism steel casing | Four IE steel components and two calculation processors, with osmium and glass | Keep steel and processor production useful for recurring machine demand |
| Rocket nose cone | An engineering processor and plutonium pellet, with steel and lead plates | Represent guidance and shielded onboard power following nuclear operations |
| Rocket engine | Two ultimate control circuits, HDPE, two steel components, a heavy-metal block and steel plates | Bring chemical, digital and structural production together |
| Rocket fin | Four steel plates in the IE metal press, plate mold retained, 2,400 energy | Use a real production machine for the four repeated fins |
| Ender Storage chest, tank and pouch | Replace the one ender-pearl ingredient with one Mekanism teleportation core | Close the early automated cross-world bulk-transfer shortcut while retaining later convenience |
| AllTheOres steel arc alloy | Remove the compatibility route producing five steel from four iron/nickel without carbon | Preserve IE's coke blast furnace and carbon-fed electric arc route |

The native rocket station and complete rocket assembly remain: one nose, eight steel ingots, four fins and one engine. The first rocket has no lunar-material input. The native refinery, separator, suit filling, flight mechanics and tank upgrades remain in use. A second rocket repeats demand for Earth industrial outputs; replacement machines and off-world equipment continue consuming the same component and processor lines.

The nose recipe is an abstraction of encapsulated radioisotope power, not a claim that plutonium is chemical rocket propellant. Similarly, the installed game's distance and fuel model is a travel mechanic, not orbital mechanics. Coke steelmaking, pressing, electrolysis, polymer production, isotope separation, cooling and waste handling retain recognizable causes and outputs without introducing a simulated industrial certification procedure.

## Exact mechanics and costs checked

The selected metadata and exact installed artifacts include Create 6.0.10, Immersive Engineering 12.4.2-194, Immersive Railroading 1.11.0, Mekanism 10.7.19.85, AE2 19.2.17, Stellaris 1.4.25 and FTB Quests 2101.1.33 on NeoForge 21.1.248. Runtime exports, installed serializers and matching source were used for consequential details.

Stellaris source was checked at [commit b5f723c](https://github.com/st0x0ef/stellaris/tree/b5f723ce1de6dadfa1f35599a31f89a2758aa609), whose project declares version 1.4.25. The benchmark corpus is [CABIN at 10bf2d8](https://github.com/ThePansmith/CABIN/tree/10bf2d88cc072851ebe45acaf5a56c879a601bb8). Installed JARs and the current runtime take precedence over those source references.

- Mekanism's uranium ingot is enriched into yellowcake before oxidation. Hydrofluoric acid and uranium oxide produce uranium hexafluoride for centrifuging. Plutonium-pellet production consumes 1,000 units each of plutonium and water plus fluorite dust, and produces spent waste. The quests explicitly account for disposal and do not treat a spent-waste outlet as free storage.
- Stellaris refines 10 oil into 5 fuel and 5 diesel; its water separator turns 5 water into 10 hydrogen and 5 oxygen. Both outputs must remain available. Stellaris fluid oxygen and Mekanism chemical oxygen are different resource domains; the suit guidance uses the native Stellaris separator.
- The native rocket tank holds 3,000 mB; the desh upgrade holds 5,000 mB. With standard fuel's 19.22 distance factor, reserve at least 2,899 mB for Earth–Mars and 4,787 mB for Earth–Mercury. The game rounds consumption after checking range; these planning amounts round the range requirement upward. A Mars landing is not proof that the remaining tank can return home.
- Immersive Railroading vehicles and parts depend on selected stock and gauge. Exact installed recipes, component definitions and manuals establish the route; fixed whole-locomotive material quantities are not claimed by the normalized graph. The quests require a working route and a real delivery rather than an arbitrary rail count.

## Benchmark and difficulty decisions

CABIN's actual quest and recipe corpus was inspected at commit `10bf2d88cc072851ebe45acaf5a56c879a601bb8`. Relevant examples include passive forestry (`2CB570195DA7E106`), a repeated induction-coil supply (`397232F676CB621B`), alternate light sources (`3025B5861FE17ADF`), optional silicon chemistry (`05446225038D260A`) and the concluding production/rocket work (`5D0454F977C4F080`, `47965C310D9847DC`). The useful patterns were practical project goals, recurring supply, meaningful alternatives and a visible campaign destination. Text, coordinates, quantities, alchemy and fictional mechanism gates were not copied.

This campaign adds a controlled nuclear plant, working bulk transport and four reusable off-world sites to its integration burden. That supports the intended difficulty direction, but does not measure difficulty relative to CABIN. No new optional chapter was added. The existing protected optional chapters remain intact. First rocket at 100–140 team hours and completion at 140–200 remain playtest calibration targets; neither a recipe graph nor server startup establishes them.

## Verification and evidence limits

The final-state results and artifact fingerprints are recorded below. Large runtime exports, screenshots, server data, JARs and the local distribution remain outside Git under `.cache/campaign/` or the existing ignored server data directory.

Quest visual review covers all seven new chapters in both locales at a 1,440 × 1,000 viewport, at overview and working scale, plus selected detail and the lower working area. The diagnostic renderer embeds Korean fonts, uses captured atlas icons where available and exact-JAR 2D textures as fallbacks. It simplifies client states and lacks some IR 3D item rendering and the dynamic compass icon. It does not establish native Minecraft font metrics, generated tooltip layout, lock styling or player comprehension. Those specific checks remain in the [playtest checklist](playtest-checklist.md).

Visual repairs included splitting the overlong space chapter into first-flight/lunar work and planetary logistics, repositioning the fuel branch to remove a crossing, and shortening the English briefing title to fit its node. The resulting new graphs have no diagnosed node overlap, label overlap or edge crossing. This is a bounded presentation result, not evidence that every player will understand the campaign.

The older workbench misclassified some chemical-only registry IDs as item outputs. `scripts/repair-chemical-graph.py` corrects only IDs present in the captured chemical registry and absent from its item registry, preserves quantities/time/energy and retains input/output hashes. It changes analysis evidence, never pack recipes. Parameterized IR operations remain structural evidence.

Technical validation does not establish sustained factory throughput, radiation recovery, multiplayer passenger behavior, fatigue, fun or target playtime. The release candidate is ready for those concrete observations without requiring a completed human campaign as a prerequisite.

## Final-state results — 2026-09-06

| Check | Result |
| --- | --- |
| Pack and content | 144 artifact records; 353 indexed runtime files; 8 scripts; 11 source chapters; zero errors |
| Quest integrity | 194 quests, 298 tasks, 142 rewards; 15 SNBT files passed typed round trip; both locales complete |
| Campaign contract | 60 new quests, 7 external references and 127 runtime item references checked; 9 changed recipe handoffs passed |
| Actual FTB serialization | 11 chapters remained semantically equivalent after the installed server called `markDirty()` and `saveNow()`; chapter ordering and item-count defaults normalized only as described in the compiler profile |
| Runtime recipe capture | 2026-09-06 09:16:23 UTC; 19,171 recipes, 19,146 converted, 25 metadata/generated-list exclusions, zero failed conversions |
| Corrected graph | 41,157 processes, 15,450 resources; integrity audit passed; 8 chemical namespace corrections, zero unresolved consumed fluid/chemical resources |
| Bootstrap check | 22 selected machines/components reachable from explicit established-foundry, Earth, Nether and meteor roots; AE2 and Mekanism recipe-machine prerequisites included; nose unreachable with fission operations removed |
| Visual review | 14 chapter/locale pairs; 56 standard overview, working, lower-working and detail captures, plus two final chemistry details; source and image fingerprints retained |
| Clean dedicated server | Project `minecraft-server-check-1461551`: new volume, no published ports, healthy start, RCON, zero unclassified log findings, normal saved shutdown and healthy restart with the same data |
| Existing development server | Final pack installed; normal saved shutdown and healthy restart passed; left running after the isolated server was stopped |
| Tests and lint | 17 quest-design, 35 quest-tool, 6 visual-tool and 37 repository unit tests passed; strict Compose lint passed |
| Distribution | Local `.mrpack`: all 144 artifacts and 209 overrides matched; client/server sides validated; zero errors |

The bootstrap check establishes material topology and machine availability, not multiblock assembly, power capacity or elapsed production time. A direct scan of 7,089 installed JAR loot tables found only ordinary block self-drops for the selected critical machines, with no direct exploration-loot producer for the new rocket parts or plutonium pellet. It does not model arbitrary code-driven drops or every tag-based loot condition.

The cycle scan reported seven existing material-gain cycles involving decorative stone/glass, ice, nether wart, decorative unobtanium and tree bark. None included the nine changed recipe handoffs or produced their critical metal, processor, polymer or nuclear intermediates. They were left at installed defaults under the limited-change policy: this is not a claim of a globally cycle-free pack. Seven dynamic operations remain outside that numeric cycle scan. The Stellaris rocket/refinery/separator fields are checked directly against their exported serializers; generic AE2 condenser consumption and Twilight reverse crafting are not treated as complete numeric models.

An earlier simultaneous run caused the development server's watchdog to stop a tick after 65 seconds while host load exceeded 300. That run was not counted as a pass. Subsequent server runs were serialized; host configuration and watchdog limits were not changed.

The local distribution is `.cache/campaign/retn0-1.21.1-0.2.0-rc1.mrpack` (approximately 437 MiB). It has not been published or pushed. Exact fingerprints and local evidence paths are in [the evidence manifest](evidence/campaign-0.2.0-rc1.json).

| Fingerprint | SHA-256 |
| --- | --- |
| `pack.toml` | `4266b9398b32f32dd5f5a00c33b6cd99ebb3d16ed38a5e78ff3ee0eb42d0f889` |
| `index.toml` | `1deb21ffdcdf85e9ebbede8d1b426aad74024936c3fff5cfab75dbaefff11fc2` |
| Corrected runtime graph | `cbc7ce0176409e56f3a5264763d3ad928042af629463ab50cb032080e4b792be` |
| `.mrpack` | `443debaa33b95c3d41184aeba6c15cee64b3f0b3eb8aca33bcf187bb00b86b61` |

To repeat static checks, use the commands in the root README. After a fresh runtime capture with `modpack-capture-recipes`, run the namespace correction and campaign check against that same snapshot:

```bash
uv run python scripts/repair-chemical-graph.py "$GRAPH_ROOT/graph.json" "$RUNTIME_ROOT" "$GRAPH_ROOT/graph-chemical.json"
uv run python scripts/validate-campaign.py --pack "$PACK_ROOT" --runtime "$RUNTIME_ROOT" --graph "$GRAPH_ROOT/graph-chemical.json"
```

The ignored `rc-clean-server.log`, `rc-runtime/`, `rc-graph/`, `rc-reachability.json`, `rc-recipe-risks.json`, `final-runtime-quest-diff.json` and `visual/review-manifest.json` retain the detailed evidence for this result.
