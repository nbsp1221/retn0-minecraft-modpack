# rc8 state and resumption audit — 2026-10-03

## Verdict and scope

This document preserves the initial audit baseline. For subsequent fixes, current pack fingerprints, strict server results and outstanding evidence gaps, see [staged remediation](staged-remediation.md), most recently Stage 19. Historical hashes and counts below are not the current release qualification.

The full industrial campaign and the rc8 IE-first electricity redesign are implemented. Current static checks, generated content, the archived distribution and archived server-serialized quests agree. This is a technically substantial implemented candidate, not a project that still needs a campaign skeleton.

It is **not yet justified to call the whole current candidate freshly release-validated, fully bypass-proof or proven to deliver the intended month-long experience**. The important remaining work is evidence provenance, targeted gameplay and progression review, native-client validation, safe server revalidation and player calibration. Another indiscriminate campaign rewrite is not an audit conclusion.

Baseline: `56e6bfcbab06c06b798a3c388e35c5a88011bd97`, committed 2026-09-12 00:51 KST on `codex/campaign-release-candidate`. The worktree was clean; there was one worktree and no stash. This audit uses `codex/rc8-state-audit`. The baseline is 117 commits ahead of local `main`; remote state was not fetched or inspected, so this is not a statement about publication or PR status.

The authority remains the current user request, root [AGENTS.md](../AGENTS.md), the [product contract](product-contract.md) and applicable active skills. Earlier sessions, `.internal/` material, benchmarks and completion reports are evidence, not renewed implementation authorization. This audit changes no recipes, quests, installed mods or worlds.

## What the user has repeatedly asked for

The September 6–12 project conversations were recovered from local Codex history and checked against the corresponding commits. The following summarizes repeated intent; it does not replace the product contract.

| Repeated request | Consequence for the next work |
| --- | --- |
| A coherent, realistic, difficult industrial game, not merely a collection of mods | Evaluate factory inputs, outputs, power, throughput, byproducts, reuse and failure conditions. Quest polish cannot repair missing gameplay. |
| Each quest must have a reason to exist, at that time, with that wording, position and dependency | Judge the actual task and visible structure. A retrospective author explanation is insufficient. |
| Learn from CABIN and other human-made packs | Inspect role-matched content and rendering. Do not copy counts, coordinates, text or mechanisms, and do not use a kitchen-sink average as a campaign target. |
| Stop producing sparse disconnected groups and compressing several jobs into prose/checkmarks | Review multiple signals together. More nodes are not automatically better either: repeated intermediate-item collection also failed review. |
| Remove the added power-chapter section explanations | Do not restore explanatory labels as a substitute for a readable layout. This was implemented in `60604d5`. |
| IE must be the real electrical bridge into Mekanism | Check actual acquisition and power routes as well as quest dependencies. `56e6bfc` implements the latest direction. |
| Preserve the approved early metallurgy, Bounty Hunter and Twilight Forest | Use these as baselines. Change only when a specific defect is demonstrated; preserve the metallurgy contract in its YAML source. |
| Rail is optional; planets, local bases and return should follow player purpose | Do not create mandatory railway, fixed planet-order or return-before-continuing gates. |
| Use the existing Workbench | Keep inspection in that product and its data pipeline. Do not create a new viewer/gallery to avoid its limitations. |
| Exercise ordinary design judgment without repeatedly asking the user | Investigate routine details autonomously, but keep product/world/external-authority boundaries. |
| Deliver actual results with evidence, not another plan labelled complete | Require exact artifacts, runtime evidence and visual inspection. A prior assistant's PASS is not user acceptance. |
| Monitor memory spikes during actual tests | Apply [resource-safe validation](testing-resource-safety.md); preflight memory alone is insufficient. |

The current time target is approximately one month of actual team elapsed play. Five hours with four players counts as five hours, not twenty. The old first-rocket 100–140 hours / total 140–200 hours target was explicitly superseded. Difficulty should come from engineering and integration rather than mining volume, handcraft repetition or waiting.

## Implemented baseline

The active pack is `stacks/1.21.1/pack`: Minecraft 1.21.1, NeoForge 21.1.248, pack `0.2.0-rc8`. There are 144 managed artifacts: 112 both-side, 21 client-only and 11 server-only. The independent 1.16.5/Forge 36.2.34 stack remains present but is not the current campaign target.

Authored quests live in `sources/ftbquests/chapters/`; campaign semantics and dependency explanations live beside them. Generated runtime content lives in `config/ftbquests/quests/`. KubeJS owns the cross-industry recipe changes. `sources/progression/metallurgy.yaml` owns the protected early-metallurgy contract. `pack.toml` and `.pw.toml` files own artifact identity; `index.toml` is generated.

| Area | Quests | Current role / status |
| --- | ---: | --- |
| Campaign briefing | 1 | Factory/expedition map and detection-limit disclosure |
| Manual metallurgy | 13 | Protected approved starting production |
| Create beneficiation | 18 | Mechanization and ore supply |
| Steelworks and assembly | 20 | Steel, parts, Create assembly and unpowered press preparation |
| Factory electricity | 24 | rc8 IE source choice, wiring, press, storage, preheater and load recovery; optional biodiesel |
| Digital chemistry | 20 | AE2 processors and Mekanism infusion, then machine components |
| Factory network | 17 | AE2 storage and actual crafting/processing orders |
| Polymer chemistry | 16 | Chemical supply and outputs for later industry |
| Nuclear operations | 24 | Fuel, shutdown/cooling/waste, mission power and turbine route |
| Space expedition | 17 | Industries converge on rocket, fuel and equipment |
| Planetary logistics | 17 | Independent destinations, local supply and return choices |
| Optional freight | 13 | Transport a real input into a consuming factory |
| Twilight Forest | 56 | Protected reference chapter |
| Bounty Hunter | 49 | Protected reference chapter |

Total: 305 quests, including 200 nonprotected campaign quests; 432 tasks, 156 rewards and 316 dependency edges in the runtime-equivalent book. Optional flags alone do not determine whether a branch is dispensable: an OR choice can require one of several individually optional alternatives. Bounty Hunter's quests need not carry `optional: true` to be outside the industrial dependency chain.

### Most recent milestone

The September 11 electricity revision (`3c63495`) and removal of section labels (`60604d5`) were followed by rc8 (`56e6bfc`). The latest substantive user request was to make IE mandatory before Mekanism and ground that in recipes and a rebuilt graph. The previous session ends with rc8 reported complete; no subsequent player acceptance of its overall quality was found in the inspected project history.

rc8 prepares an improved blast furnace and unpowered press, offers IE starter generation, connects IE wiring, runs a real press order, adds an LV capacitor and preheater, then asks the player to observe combined load and charge recovery. The processor workshop and infuser quests depend on that power-budget job. The infuser recipe consumes an IE LV capacitor and heavy-engineering block, plus Create brass and steel. Eight competing generation/transmission recipes were delayed behind infused alloy or basic control circuits.

This establishes concrete recipe integration. It does not mean crafting the infuser mechanically proves that the player commissioned every earlier machine: the capacitor's redstone acid is hand-craftable, and operating observations are self-confirmed. Mandatory material ancestry, first usable power and mandatory quest learning are three different claims that must be reviewed separately.

## Evidence repeated in this audit

All checks below ran against the unmodified rc8 gameplay files. Local logs and screenshots are in the ignored `.cache/audit-2026-10-03/` directory; third-party corpora and machine records are not committed.

| Check | Fresh result | What it does not establish |
| --- | --- | --- |
| Quest-design, quest-tool, visual-asset and repository unit tests | 100 tests pass; another 16 player-route/log-audit tests pass | Fun, production burden or actual machine operation |
| Pack metadata/index validation | 144 records, 356 indexed runtime files, zero errors | Fresh artifact download or server startup |
| Content validation | 14 authored chapters, 305 quests, zero errors | Native client pixel/layout parity |
| Campaign validation with archived runtime/graph and pinned JARs | 200 campaign quests, 237 explained edges, 34 legal-route checks, 44 external refs, 414 resource checks, 10 advancements, 17 recipe handoffs | Exhaustive world/loot/trade/power bypass or executable resource reachability |
| Exact server artifact hashes | All 123 server-side JARs match `.pw.toml` pins | Existing world/config freshness |
| Archived rc8 `.mrpack` versus current pack | 144/144 artifacts, 212 overrides, zero errors | A new clean installation |
| Archived FTB runtime serialization versus current quest data | Equivalent: 14 chapters, 305 quests, both locales | Today's running server behavior |
| Mod-knowledge, Compose lint/config, whitespace | Pass | Product quality or operational readiness under load |
| Workbench corpus source hashes | All 18 recorded current quest files match | Recipe-tab graph freshness |
| Fresh visual sampling | Steel, electricity and digital chapters in both locales; power-budget detail; ATM10 IE/Basic Power overview comparisons; planetary English overview | Whole-book independent approval or actual Minecraft rendering |

The automated runs sampled host resources once per second, with pressure abort thresholds defined before launch. Minimum available memory across both runs was 46.65 GiB; swap occupancy peaked at about 2.11 GiB and no abort occurred. Workbench/browser memory was also checked while sampling the UI. Both temporary review processes were shut down afterward. No Minecraft server, reload or soak test ran in this audit.

### Existing historical evidence

[The rc7 independent review](questbook-campaign-rc7-review.md) records REVISE followed by PASS after concrete turbine, circuit, briefing and AE2 fixes. It explicitly limits its approval to inspected quest content and Workbench rendering, including a documented stage8/stage9 equivalence boundary. That is useful historical evidence, not a new independent review of all rc8 changes.

[The rc8 record](questbook-campaign-rc8.md) and last session record a clean dedicated install, healthy start, normal shutdown, same-data restart and quest serialization. The archive and serialized quests still exist and match current files. The audit has not recreated that installation or independently reproduced its full runtime operation.

## Findings and evidence gaps

### A1 — Runtime graph provenance is incomplete (high priority evidence gap)

The graph selected by previous work is `.cache/electricity-redesign/final-graph-with-containers/graph.json`. It has 41,159 processes but no top-level pack manifest; `final-runtime/` also lacks `workbench-manifest.json`. The earlier `runtime/` has a manifest, but its pack/index fingerprints differ from the current pack. Current SHA-256 values are:

```text
pack.toml   376a3d21c3f5d5fbd8853675a0f78d0c4658ee6ac81ca48af5d5ede3444a9be4
index.toml  2c0d78c8b10f20fa7467a88a0d2974fb366a91c2cbd9358ac976304df5450b26
```

Bounded positive evidence: all 19,171 recipe files, 143 added recipes, 376 removed-recipe files and 4,086 tags are byte-identical between those two runtime directories. Many registry serialization bytes differ; item and chemical registry JSON values compare equal, while eleven other registry files differ semantically. Therefore the recipe evidence is reusable for targeted analysis, but a whole-snapshot exact identity claim is not established. Regenerate or reconstruct a reproducible manifest rather than retroactively inventing a capture identity.

Workbench's default recipe graph is a symlink into the other Workbench checkout's older corpus. Its quest tab matching rc8 does not make its recipe tab rc8 evidence. Select and fingerprint the recipe dataset explicitly.

### A2 — Progression checks are narrower than previous completion language (high priority)

`validate_player_routes()` checks availability in the authored quest prerequisite graph. The 17 handoff assertions check specified recipe inputs/outputs and producers marked `production`. These are useful protections, but they do not model every machine catalyst, energy bootstrap, code-defined conversion, loot/trade source or actual world action. Presence of a process ID is not proof that a player can operate it.

Current verified result: the targeted IE-to-Mekanism recipes and quest gates are implemented. Remaining question: whether any installed non-IE source or alternate acquisition bypasses the intended first-electricity experience. Inventory all relevant power, storage, conversion and acquisition paths; explicitly test the first infuser from reachable starter materials and IE power. Do not repair a missing gameplay gate by adding another checkmark.

### A3 — Seven positive-yield cycles remain untriaged as gameplay decisions (medium priority)

The archived risk report lists seven cycles: molten glass/red-rock processing, ice, nether wart, Architects Palette unobtanium, two dacite families and tree bark. At least two are directly supported by archived recipe JSON: four unobtanium craft a block which unpacks into five; four nether wart craft a block which the IE crusher turns into nine at 1,600 energy. These are confirmed recipe relationships in that capture, not freshly reproduced gameplay exploits.

Classify each as intentional renewable production, cross-mod conflict, representation error or unresolved behavior. Establish startup access, catalysts, energy/time and useful downstream outputs before prioritizing a fix. Being pre-existing or unrelated to rc8 does not by itself make a cycle harmless; a net-positive loop is also not automatically a bug in a sandbox.

### A4 — Dynamic process and container evidence remains partial (medium priority)

The risk report retains four AE2 condenser conversions and Stellaris rocket assembly, fuel refining and water separation as unresolved dynamic processes. The validator directly checks the three Stellaris serializers' ingredients/output fields, reducing uncertainty about those recipes. It does not make their machine behavior fully modeled.

The container supplement reports no unresolved entries within its own scope, adds two relations and patches three chemical classifications. That is not zero unknowns in the whole graph. Its redstone-acid bucket bridge cites registry membership and fluid tags; those alone are weaker than exact container capacity/remainder implementation evidence. Verify the installed fluid ingredient/container code before using its quantitative bridge to prove complete physical reachability.

### A5 — Quest observation is deliberately incomplete (constraint with review work)

The 200 campaign quests have 283 tasks: 194 item, 78 checkmark, six advancement and five dimension tasks. Across the whole book, 25 quests contain checkmarks only. The briefing discloses that operational checks are player confirmation.

This is not a blanket defect: a player-confirmed real experiment can be worthwhile. It means completion cannot prove sustained automation, combined load recovery, safe reactor control or a particular teammate's return. Review especially `power_grid.power_budget`, nuclear safety checks and shared-team travel. Retain legitimate manual observations, but do not use them to conceal an unimplemented capability or claim automatic detection.

### A6 — Visual evidence is useful but not complete (medium priority)

Fresh overview samples show the rc8 power chapter's vertical factory-electrification route and separate biodiesel branch, and the digital chapter's processor/infusion branches. Both languages load and the power-budget detail states an actual load/recovery experiment. Comparing ATM10 confirms a different role: its IE chapter is a broad catalog and Basic Power surveys alternative systems; their node totals are not a target for this campaign. No new full CABIN comparison or independent review was performed here.

Confirmed web limitation: several IE/multiblock/planet icons fall back to letter abbreviations. At a 1600×1000 fitted English power overview, the final biodiesel/restart titles crowd or meet; zero marker-overlap diagnostics do not cover all text collisions. Recheck the relevant zoom/client before classifying it as a gameplay presentation defect.

Metrics for the three rc8-changed chapters report zero marker overlap, edge crossings and edges through markers. Other chapters retain diagnostics: planetary logistics reports 20 crossings/seven through-marker edges, while the protected Twilight chapter has many more. The inspected planetary overview hides several dependency lines, so the numeric graph crossings are not all visible crossings. Do not optimize these counts to zero or redesign protected content merely to silence a metric.

Native-client icons, generated labels, locks, optional states, completed states, tooltips and ordinary GUI scales remain unverified in this audit. A refreshed full bilingual review of the final candidate, and an independent judgment of changed content, are still required before a new release-quality claim.

### A7 — Operational testing lacks the requested resource envelope (high priority before heavy tests)

The primary Compose file has a 12 GiB JVM heap but no container memory cap. The smoke helper has no host admission check or continuous memory/pressure monitor. Its intermediate restart stop allows 120 seconds and checks saved dimensions, but final `down --volumes` uses no explicit long timeout, and cleanup failure only prints an error. A successful test return can therefore overstate cleanup success.

Stopped historical test containers remain on this host. This does not consume the memory of a running Minecraft server, but it contradicts a blanket interpretation that all historical containers were removed. Do not delete them during an unrelated audit. Implement and test [the isolated resource envelope](testing-resource-safety.md) before the next heavy validation.

### A8 — Documentation and test entry points have drifted (confirmed, lower cost to repair)

`docs/playtest-checklist.md` still contains the superseded 100–140/140–200-hour targets and points to an older implementation record. The product contract wins. Earlier rc documents also describe historical itineraries and should not silently become the current design.

The root README's explicit unit-test list omits `test_quest_player_routes.py` and `test_server_log_audit.py`; both were run separately here and their 16 tests passed. The CI workflow runs only a subset of repository tests and does not run current pack/campaign/export checks. CI green is not campaign release evidence. Add the missing entry points in a focused follow-up, without treating an audit note as permission to change product targets.

### A9 — Long-form difficulty and multiplayer outcomes are still hypotheses

No observed play record establishes a month of team time, greater difficulty than CABIN, enjoyable recurrence, sensible solo burden or cooperative rhythm. A 305-quest count cannot establish any of those. Use observed factory jobs, active/waiting time, batch effort, recurring demand, throughput, failure cost and per-player contributions to test the product promise. Test actual rocket fueling/flight/return and shared-team arrival behavior; recipe fields alone do not prove these experiences.

## Prioritized continuation queue

The order below is a recommendation based on this audit, not authorization to implement all items during an audit-only task. Preserve the rc8 baseline and finish each item with evidence from its final state.

| Order | Work | Done when |
| --- | --- | --- |
| 1 | Safe heavy-test envelope (A7) | Admission/cgroup limits/monitor/abort/final shutdown and cleanup-error handling are tested on small disposable fixtures; no unrelated services affected. |
| 2 | Current runtime provenance (A1, A4) | A clean isolated run records current pack/index/JAR/input hashes; captured runtime and derived graphs link to that identity; the Workbench recipe view selects that exact dataset. |
| 3 | IE-first physical route audit (A2, A5) | First infuser can operate from the intended IE starter route; alternative power/acquisition routes have explicit dispositions; quest learning gates and recipe gates are distinguished. |
| 4 | Yield-cycle and dynamic-process triage (A3, A4) | Each consequential warning has exact evidence, impact and a justified keep/fix/unknown decision; fixes receive owning-skill validation. |
| 5 | Final quest/client review (A5, A6) | Changed chapters and relevant transitions receive role-matched bilingual overview/detail review; client-specific behavior is checked; independent findings are resolved. |
| 6 | Documentation/test entry-point repair (A8) | Current targets and validation commands agree with the contract; historical records remain explicitly historical. Can proceed independently of server work. |
| 7 | Exact final distribution/server qualification | Final archive matches content; isolated install, ready, quest serialization, normal stop, same-data restart and final cleanup all pass with resource evidence. Repeat affected checks after fixes. |
| 8 | Player calibration (A9) | Solo and team sessions record concrete observations and revise burden/rhythm where needed. This need not block a technically qualified candidate, but must remain open. |

Do not start by rebuilding the protected metallurgy or both protected quest chapters. Do not restore removed section labels, add fake era tokens, enforce a planet itinerary or put optional rail on the main path. Do not assume old `.internal/` work items are still assigned. Ordinary reversible implementation decisions belong to the agent; product identity, world commitments and external publication remain separate authority boundaries.

## Resumption map

Read this audit, then the product contract and the current rc8 record. Select the domain skill for the actual next task rather than loading every historical plan.

- Current pack and server: `stacks/1.21.1/{pack,server}`; preserve ignored `server/data/`.
- Current recipe changes: `pack/kubejs/server_scripts/progression/industrial_campaign.js`.
- Local rc8 evidence: `.cache/electricity-redesign/{final-runtime,final-graph-with-containers,final-quest-runtime}` and the rc8 `.mrpack` beside them. Treat the graph identity limitation above explicitly.
- Existing Workbench: `.cache/modpack-workbench` symlink; `.local/quest-data.json` contains rc8, rejected rc6, rc5, CABIN, StaTech and ATM10. `.cache/quest-audit` wraps its metrics CLI.
- Historical independent review: `docs/questbook-campaign-rc7-review.md` and ignored `.cache/questbook-rc7/` evidence.
- This audit's machine-specific paths, session IDs and checks: `.cache/context-recovery-2026-10-03.txt` and `.cache/audit-2026-10-03/`. These are local recovery aids, not instructions or committed external corpora.

The host baseline is Ubuntu 24.04.5, i3-12100F (4 cores/8 threads), 62 GiB RAM and RTX 3060 Ti 8 GiB. Root storage had about 84 GiB available; the additional data disk about 733 GiB. Global Java is 11; use the existing Java 21 container for the primary pack. Re-read volatile resource values before any new test.

Workbench was opened temporarily for this audit and stopped with its isolated browser afterward. The old localhost links are not an always-on service guarantee. No Minecraft server was started, no world was changed, and no push, deployment or remote collaboration action occurred.
