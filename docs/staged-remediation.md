# Staged rc8 remediation

## Active goal

Resolve the [2026-10-03 audit](project-audit-2026-10-03.md) in coherent implementation-and-review increments. Preserve the approved product contract and protected content. Each increment needs a concrete result, verification of its actual final state and a review of residual risks before the next area is treated as solved.

The active goal includes safe test execution, exact runtime/graph provenance, IE-first progression and bypass analysis, yield-cycle/dynamic-process triage, quest observation and presentation, documentation/test-entry-point repair, and qualification of the final distribution/server. It does not authorize automatic publication or changing the protected systems. Player-only claims remain hypotheses until observed.

Mechanically testable correctness is checked through appropriate automated tests. Subjective game design, quest selection/copy and visual quality require an independent subagent with `fork_turns=none`. Its initial packet contains the actual candidate, product contract, exact mechanics, role-matched references, protected baselines and rejected candidates, but not the author's rationale or self-assessment. Require findings with specific evidence and an ACCEPT/REVISE/INSUFFICIENT-EVIDENCE verdict; resolve findings and re-review changed results. Numerical geometry or quest counts are not quality scores.

Ask asynchronously only when a decision genuinely belongs to the user: product identity, protected content without a demonstrated defect, persistent-world/migration promises, consequential policy or external authority. Do not proceed with the dependent action before the answer, and do not stop independent work. No such user-owned choice was needed for the first technical increment.

## Stage 1 — Guard isolated smoke tests

Implemented on `codex/safe-server-validation`, starting from audit commit `421cc84`. Gameplay, mods, deployment Compose files and worlds are unchanged.

### Result

- Fresh smoke tests enforce a per-user host lock, host-memory/disk admission, test-only memory/swap caps and no published ports. Containers are created and their effective limits and `/data` ownership verified before launch.
- A background Linux monitor records host memory, swap activity, PSI, CPU/load and cgroup memory/events. Main command waits react to pressure, OOM, stale/missing observations and signals without waiting for a hung monitor read.
- Start, reload and restart recheck admission from recent observations. Monitoring continues through shutdown; cgroup disappearance is expected only during intentional stop.
- Both intermediate and final ready-server stops verify normal exit, no OOM and saved dimensions. Cleanup errors prevent success. Aborted runs preserve their evidence and disposable volume while stopping the owned workload.
- Default deployed-server inspection no longer starts or stops it; restart tests require a fresh volume.
- README and CI now discover all root unit tests, including the previously omitted route/log checks and new resource tests. This repairs the test-entry-point part of audit A8, not all release-validation CI coverage or stale gameplay documentation.

### Independent review and corrections

A fresh technical reviewer received only the changed implementation, tests and resource-safety requirements. Its first pass identified gaps in shutdown monitoring, late admission, late-abort volume preservation and final monitor-failure propagation. Further review found pre-attachment OOM baselining, concurrent admission and a readmission deadlock under blocked monitor I/O.

All seven findings were corrected and covered by regression scenarios. The final read-only review found no further concrete safety blocker. This is a technical code review, not an independent approval of gameplay or visual quality. Those fresh-context reviews belong to later stages when those surfaces are evaluated or changed.

### Validation and limits

The dedicated resource/tooling suites pass 36 tests, covering pressure thresholds, monitor failure and staleness, shutdown disappearance, identity races, pre-attachment OOM, blocked readmission, effective isolation, signals, cleanup failure and concurrency. The full regression run passes 146 tests (84 root, 39 quest-tool, 17 design and six visual-asset tests), plus Compose lint and whitespace checks. Both stack Compose configurations resolve the intended isolated limits and ports. Regression resource evidence is retained in ignored `.cache/safe-server-validation/regressions/`.

A real 64 MiB disposable container exercised the effective memory/swap limit, local cgroup attachment, a SIGTERM during a blocked command, normal container shutdown and preservation of the aborted volume. After verifying preservation, the fixture explicitly removed only its own container and volume. Its successful unattended run used five resource samples, about 4.73 MiB peak cgroup memory and approximately 45.86 GiB minimum host available memory, with no OOM/monitor failure. Evidence is in `.cache/safe-server-validation/probe-6169aa84a7/`.

An earlier fixture inherited nginx's SIGQUIT stop signal while its test shell trapped SIGTERM. A normal TERM was sent manually to finish that first fixture. The repeat explicitly selected SIGTERM and needed no intervention; the first run is not the autonomous-cleanup proof. No Minecraft server was started for this increment.

The smoke guard is implemented and reviewed, but full Minecraft startup/reload/restart under it remains the next-stage runtime check. The soak helper, native clients and large independent graph jobs are not automatically guarded by it. A wedged Docker daemon or uninterruptible kernel I/O cannot be made recoverable by a Python wrapper; failures must remain failures, with evidence and ownership preserved.

## Stage 2 — Reproduce the guarded Minecraft lifecycle

On 2026-10-03, the unchanged rc8 gameplay candidate passed a fresh isolated install, health/Done checks, RCON diagnostics, FTB runtime serialization comparison, normal shutdown, same-volume restart and final shutdown under the Stage 1 guard. The exact command was:

```bash
python3 scripts/server-smoke-test.py --pack stacks/1.21.1/pack --server-root stacks/1.21.1/server --fresh-volume --restart --evidence-dir .cache/stage2-runtime/smoke --quest-runtime-output .cache/stage2-runtime/quests
```

The run manifest records pack SHA-256 `376a3d21c3f5d5fbd8853675a0f78d0c4658ee6ac81ca48af5d5ede3444a9be4` and index SHA-256 `2c0d78c8b10f20fa7467a88a0d2974fb366a91c2cbd9358ac976304df5450b26`. Reading the stopped container's installed mods through a streaming archive verified all 123 expected server artifacts against their exact packwiz download hashes, with no missing or extra files. Reproduction code and the per-artifact inventory are in `.cache/stage2-runtime/verify-installed.py` and `installed-artifacts.json`.

Both startup log audits reported zero unclassified findings; known allowed warnings remain. The installed FTB runtime saved data equivalent to all 14 chapters, 305 quests, 432 tasks, 156 rewards and 316 edges in both `ko_kr` and `en_us`. This proves serialization compatibility, not client rendering or meaningful completion detection.

Across 253 one-second resource samples, peak Minecraft cgroup memory was 11.48 GiB, minimum host available memory was 34.84 GiB, and available memory returned to 47.02 GiB after cleanup. No OOM or monitor failure occurred. There were 96 pressure-warning samples and 9,875 host swap-out pages, with no swap-in pages; these host-wide observations are not all attributable to Minecraft. No extra heavy workload was added during the warning interval. The 18 GiB container ceiling and 29 GiB admission threshold were retained.

Shutdown was slower than saving the world: AllTheLeaks reported five remaining `pool-3-thread-*` workers. A diagnostic SIGQUIT during final shutdown captured them in timed waits on `SynchronousQueue`/`ThreadPoolExecutor.getTask`; both shutdowns subsequently exited with code 0, saved all dimensions and had no OOM or runner forced-kill message. Final stop took about 50 seconds, below the runner's configured 60-second deadline and Docker's 120-second grace. Keep this latency as a diagnostic follow-up rather than assuming world-save messages alone prove process termination. The diagnostic command and thread dump do not establish which mod owns the executor.

The project `minecraft-server-check-1777004-a21754f0492f` has both containers stopped. Its disposable volume and stopped containers are deliberately retained because this command did not request destruction; they are not deployed worlds. Exact identities, Compose recovery arguments, startup/restart/shutdown logs, resource samples and the passing result are in `.cache/stage2-runtime/smoke/`. The final thread capture is `.cache/stage2-runtime/final-thread-dump.log`. No pack content or deployment settings changed.

This closes the pending real-Minecraft validation of the guarded smoke path. It does not close A1: no fresh recipe export or derived graph was captured by this run, so the old graph must still not be called an exact current snapshot.

## Stage 3 — Capture exact runtime inputs and derive a traceable graph

Implemented `--recipe-runtime-output` inside the guarded fresh smoke lifecycle, before any optional quest serialization hook. Capture rejects old export payloads, requires a fresh completion signal, validates every indexed export file, checks installed server JARs and Minecraft/loader identities, and rechecks the indexed pack inputs. It retains managed and relevant generated gameplay configuration separately from the raw export. Interrupted or incomplete captures retain a marker and do not publish a completed manifest. Deployment worlds and settings are unchanged.

Fresh technical review identified the missing runtime loader equality check and the asynchronous completion boundary. Both were resolved. Exact installed KubeJS bytecode establishes that `Server resource reload complete!` follows the export writer-future join; a newly created `index.json` alone does not. The final reviewed helper hash is `c4a33464374a458ef483006eb0db6111334cce9ed5a351d9126b66b21f6d166e`. The new module's 17 tests and three integration tests cover partial/stale data, missing completion, input drift, incorrect/extra artifacts, mismatched runtime versions, aborts and cleanup integration. All 166 repository regression tests plus lint/whitespace checks pass; evidence is in `.cache/stage3-runtime/regressions/`.

### Installation exception and runtime result

The first attempt failed before Minecraft started because the NeoForge Maven metadata endpoint returned HTTP 404. The image's supported installer override was then tried with a URL, which failed because this image helper requires a local ZIP file. Both failures were recorded, their containers stopped and their volumes preserved. Neither is a successful default-installation test.

The successful third attempt mounted the exact official `21.1.248` installer read-only into a new isolated project. Its bytes matched the official SHA-1 `e818014b2ef9cdaa76dc9fedddaf17f46ade8fce`; SHA-256 is `68eeab77059ba53df1812f1afa5bf530ab2566a3cdcd5f924aa6e71be42e410c`. The supported override and its scope were independently reviewed. The wrapper `.cache/stage3-runtime/run-local-installer.py`, generated Compose override, installer/checksum and all three run directories (`smoke`, `smoke-pinned`, `smoke-local`) are retained. This workaround establishes the captured runtime identity; it does not repair or prove current availability of the default metadata-based installer.

The successful run passed health/Done and strict log classification, recipe capture, bilingual quest serialization equivalence, same-volume restart and both saved-world shutdowns. All 123 server artifacts match packwiz metadata. It recorded 288 resource samples, 12.05 GiB peak Minecraft cgroup memory and 34.88 GiB minimum available host memory, with no OOM or monitor failure. Every test container is stopped; disposable state is retained. Pack and index fingerprints remain the Stage 2 values.

### Evidence chain and consumer

The new `.cache/stage3-runtime/runtime/workbench-manifest.json` identifies Minecraft `1.21.1`, NeoForge `21.1.248`, KubeJS `2101.7.2-build.368`, the source container, exact pack/index fingerprints, all 32,459 raw export file hashes, 123 installed artifact hashes and 328 server input file hashes. Its SHA-256 is `bf5330bde4e03d51651549c617951f887c2f4fe60e2af98d7817591a705caa5d`. It contains 19,171 recipes, 143 added recipes and 376 removed recipes. The RCON completion response was absent in the real run; the newly emitted post-export reload log provided the verified completion signal.

After the server stopped, `.cache/stage3-runtime/derive-graph.py` revalidated capture inventories and ran configuration-semantic extraction, normalization, registry-verified chemical namespace repair and graph audit sequentially. Each subprocess had an 8 GiB address-space ceiling; the same host lock, admission checks, pressure monitor and bounded abortable command runner covered the job. Host available memory stayed above 46.89 GiB. This one-off graph job has an explicit envelope; unrelated graph or client commands do not inherit it.

The selected graph is `.cache/stage3-runtime/graph/graph.json`, SHA-256 `3ca2d406ea532341f3f78fd87e1feaf3235516fc688dbf78d4e2aa2048a89578`. Its `provenance.json` links the raw manifest, captured-config adapter output, tool source/dependency fingerprints, repair report, container image and installer evidence. Workbench source commit was `8f26e51291688e02849ce929d3e43bbdfb1300f6`. The actual Workbench recipe handler loaded this graph via `MODPACK_WORKBENCH_RECIPE_GRAPH`; localhost status and metallurgic-infuser search returned its data. The temporary HTTP server was closed and its thread joined. Consumer evidence and the reproduction probe are in `.cache/stage3-runtime/derivation/workbench-consumer.log` and `probe-workbench.py`. The Workbench's unrelated default graph was not silently substituted or changed.

Normalization accounted for 19,171 recipes: 19,146 converted, 25 explicitly excluded and zero conversion failures. The repaired graph has 41,157 processes and 15,450 resources and passes its structural audit. Eight item-to-chemical namespace corrections are recorded. No old fluid-container supplement was reused.

This resolves A1's missing provenance for the newly selected dataset. It does not retroactively authenticate the old graph or establish complete process semantics. Adapter fidelity labels are tool classifications, not independent proof; dynamic AE2/Stellaris behavior, fluid-container quantities, world/loot/trade bypasses and Twilight reverse-crafting coverage remain separate evidence work under A2/A4. The next increment uses this current dataset to investigate IE-first alternatives and the seven reported positive-yield cycles, then submits design judgments and any candidate changes to fresh independent reviewers. Subjective quest/visual review, stale pacing documentation, remaining resource-tool coverage and final candidate qualification remain in scope.

## Stage 4 — Repair two physical power bypasses and triage material cycles

See [the progression audit](progression-audit-2026-10-03.md) for exact mechanics, independent design judgments, unchanged alternatives and remaining coverage limits. Separate investigators checked installed code/recipes/configuration; independent design reviewers received the candidate, neutral facts, product contract, actual role-matched benchmarks and protected/rejected baselines before any author resolution. The cycle review accepted preservation of the seven material-positive witnesses. The power review initially returned REVISE, then accepted the specific correction and finally inspected the post-change evidence.

The infuser could consume redstone directly as energy, or accept energy from a portable capacitor charged by Create Addition's passive electrum amulet. Either route supplied the first infused alloy and unlocked alternative generators without IE generation. The correction removes the two redstone energy-conversion recipes and adds one infused alloy to the amulet's previously empty upper-left crafting slot, preserving every other amulet ingredient and its output. Infusion chemistry, portable capacitors, legitimate IE sources, manual parts, protected metallurgy and all quests remain unchanged. Packwiz regenerated the index and pack fingerprint.

### Verification

- Static pack/content/campaign checks and all 166 regression tests passed. The extended campaign validator checks the complete amulet material counts, both removed energy recipes, the native amulet recipe's absence and retained infusion/capacitor routes.
- A fresh guarded server run using the previously checksum-verified local installer passed health/Done, strict log classification, recipe export, bilingual quest serialization, same-world restart and both saved-world shutdowns. The external metadata-based installation issue from Stage 3 is not claimed fixed.
- The run recorded 282 resource samples, 12.14 GiB peak Minecraft cgroup memory and 34.74 GiB minimum host available memory, with no OOM or monitor failure. Both owned services are stopped normally. Evidence/world state remains preserved under project `minecraft-server-check-2113294-ee036cc5b52f`.
- The new export has 19,169 recipes, 144 added recipes and 379 removed recipes. Complete before/after recipe comparison found exactly three removals and the amended amulet addition, with no other semantic recipe changes. Fifteen existing KubeJS recipes changed only their source-line debug marker by the 13 inserted lines. An initial strict diff failed on those markers; that failed result was retained, and the subsequent comparison permits only that explicitly verified metadata shift.
- Post-shutdown monitored graph derivation, structural audit, actual Workbench recipe-handler consumption and campaign validation passed. Campaign validation checked 414 runtime resource references and 18 recipe handoffs in addition to the 34 quest-route scenarios. Advancement-JAR checks were not rerun in this increment and are not included in those counts.
- Independent final review verified current fingerprints and exact raw recipes, and found all 1,068 IE recipe file hashes unchanged from Stage 3. The amended amulet is not an ingredient in another current graph process; the added alloy requirement therefore does not gate IE equipment behind Mekanism.
- The monitored cycle solver reproduced the exact same seven witnesses and seven unresolved dynamic IDs after the change. This is not an exhaustive no-exploit proof. The retained-cycle design judgment is bounded to the reviewed witnesses and their evidenced consequences.

### Current evidence selection

Current pack SHA-256 is `a4ea4251941b985d6117905173d6dd0f3651630be374a06655fd41d73e676f7e`; index SHA-256 is `bb9a27b0a19917868911c73442344d5e51d5df8bd233cc171212b24ec569b7cd`. The current runtime is `.cache/stage4-fix/runtime/`, with capture manifest SHA-256 `ef90ad6a93625c652012e0fab9582e17f75a0057e42dfda3604c96623b09ed14`.

Select `.cache/stage4-fix/graph/graph.json`, SHA-256 `a7e5a1263e51ace5195adfffcda1cf8e4af61dcc0d2c7f4e97ebdf11bf5f180b`, for subsequent work. It has 41,155 processes and 15,449 resources. Its `provenance.json` links source manifests, configuration, tool fingerprints and the lifecycle result. `.cache/stage4-fix/derivation-verified/` holds successful conversion, exact recipe comparison, campaign checks and consumer evidence; `derivation/` retains the initial debug-marker comparison failure. The newly copied Create Addition config is byte-identical to the pre-change captured config, SHA-256 `a9ac73605dc02f11a5e5a059f44e15e389d5e16d98b6bfbebaac22cff42891d4`.

This closes the two demonstrated A2 power-source counterexamples and supplies an evidence-backed A3 disposition for the seven listed witnesses. It does not assert that every possible world/trade/energy-provider bypass is closed. The next evidence increment addresses dynamic process and fluid-container semantics before those graph quantities guide further design. Quest completion quality, full bilingual/native-client independent review, stale pacing documentation, remaining workload guards and final distribution qualification remain required. The overall goal is active.

## Stage 5a — Establish dynamic process and container semantics

[The process semantics audit](process-semantics-audit-2026-10-03.md) records exact installed-code findings from separate AE2/Stellaris investigators and the IE/NeoForge container investigation. Pack/index fingerprints still match Stage 4. No gameplay files changed, no server was started, and bytecode inspection used a 512 MiB JVM heap ceiling per invocation.

The four AE2 ratios are attainable loss-free costs, but ME fluid transfers round down per call and all transfers clamp credit before generating outputs. Storage requirements need explicit units and output-mode/state constraints. Stellaris rocket assembly has recoverable positional inputs; both fluid machines have recoverable quantities but independently discard blocked coproducts while still consuming full inputs/energy. The IE acid bucket's 1,000 mB capacity and empty-bucket result now have installed implementation evidence; broader fluid-container equivalence does not follow. Fifteen custom-fluid-ingredient recipes require container-aware representation.

This completes a factual investigation increment, not A4 as a whole. The current selected graph is unchanged and retains the documented omissions. Next: represent these conditions reproducibly, test boundary cases, and use guarded runtime probes for integration behavior not established by code inspection. The historical rc8 report now links to these limitations so it is not mistaken for current qualification. Other audit work remains in scope.

## Stage 5b — Qualify the graph and test conditional transitions

The new `scripts/process_semantics.py` applies the installed-code findings reproducibly to the exact audited graph/capture. It authenticates pack, recipes, relevant JARs/config and the pinned bytecode evidence inventories before writing a new graph. It preserves the seven dynamic processes as review-required, replaces Stellaris opaque I/O with conditional quantities, states AE2 units/loss constraints, and makes fifteen fluid-container omissions explicit. See [implementation and consumer limits](process-semantics-audit-2026-10-03.md#stage-5b-implementation).

The selected qualified graph is `.cache/stage5-graph/graph-final.json`, SHA-256 `42b759a8af12d08eb7416b47108cfc7b992c0f9424af4ab2c30b55e4e22326d5`; the base graph/capture remain unchanged. Structural audit, 18 campaign handoffs/414 runtime references, actual Workbench loading and the cycle solver passed. All seven previous positive-cycle witnesses are identical. The 22 review entries reflect seven conditional dynamic processes and fifteen newly acknowledged container limitations; they are not 22 newly introduced game defects.

Ten new boundary/provenance/overlay tests and all existing regressions pass (176 tests total), with lint and whitespace checks. Independent technical review identified an empty-direct-insertion model edge case and incomplete evidence binding; both were fixed and reviewed again. Evidence is under `.cache/stage5-graph/`; host resource monitoring covered tests and derivation, and graph subprocesses had an 8 GiB address-space ceiling. No Minecraft server was started; the temporary Workbench HTTP probe closed normally.

Remaining A4 work is substantive: container/remainder-aware routes and focused guarded runtime integration probes, plus Twilight/extension coverage. The generic cycle solver does not execute the state models, and its fluid-recipe coefficients still omit containers; no stronger cycle-completeness claim follows from passing structural audit. Quest/client quality, other resource-tool coverage, documentation and final distribution qualification remain in scope. The overall goal stays active.

## Stage 5c — Verify bucket crafting through the installed runtime

All fifteen custom-fluid-ingredient recipes and the manual acid recipe passed concrete positive-input, assembled-output/remainder and wrong-fluid checks in the exact dedicated-server runtime. `tests/runtime/container_crafting.js` retains the successful test-only source. [The runtime probe report](container-runtime-probe-2026-10-03.md) records exact hashes, scope, failed attempts and the live debugging intervention. These are concrete bucket witnesses, not proof that every fluid container behaves equivalently.

The final guarded lifecycle passed hook removal, same-world restart and both saved-world normal shutdowns. It recorded 322 resource samples, 11.95 GiB peak cgroup memory and 32.17 GiB minimum host available memory. All ten services from five attempts are stopped; worlds/evidence remain preserved. Four earlier attempts exposed probe interoperability issues or a network installation failure and are not counted as recipe passes. The final run's initial optional-tag selection error was corrected and reloaded under the same resource guard before all sixteen rows passed. No game recipe or pack fingerprint changed.

Next, materialize these report-bound bucket routes in the graph, including empty-bucket returns, and check the resulting campaign/cycle behavior. The qualified Stage 5b graph remains selected until that derivation passes. AE2/Stellaris runtime state probes and other remaining audit work are still open; this is not completion of A4 or the overall goal.

## Stage 5d — Materialize concrete bucket routes

`scripts/container_witnesses.py` adds sixteen report-bound crafting witnesses and changes the fifteen optimistic fluid-only originals to dynamic review records, excluding them from the actual numeric cycle consumer. Repeated filled buckets are consumed separately, returned buckets are counted exactly, manual acid crafting suppresses the extra empty bucket, and observed trailing-air grid trimming preserves all material inputs. Alternate containers remain partial coverage. See [graph integration evidence](container-runtime-probe-2026-10-03.md#stage-5d-graph-integration).

Select `.cache/stage5-witnesses/graph-final.json`, SHA-256 `401d452a0e6d87faefb66ee652ed8714d7a9d7a109d5b7077f183b83316ddd8d` (41,171 processes, 15,458 resources). All 180 regression tests, lint, structural/campaign checks and actual Workbench consumption pass. Independent technical review accepted the bounded implementation. The seven cycle witness equations and weights remain the same, but the largest strongly connected component is larger; no exhaustive exploit-free claim is made. The 22 review entries preserve unresolved dynamic/alternate-container coverage.

Final resource-monitored evidence and correct selected-graph fingerprints are under `.cache/stage5-witnesses/verified/`. Host available memory remained at least 40.92 GiB with no monitor failure. No Minecraft server was started, and the temporary HTTP probe closed. Game recipes and pack fingerprints are unchanged. Bucket capacity/remainder evidence is now carried into the selected graph; other A4 domains, subjective quest/client review, remaining workload guards and final qualification remain open.

## Stage 6a — Independent quest semantics review

A fresh isolated reviewer inspected all eleven nonprotected campaign chapters against the product contract, role-matched actual CABIN/StaTech nodes, protected baselines and rejected rc5/rc6 data before receiving author rationale. The verdict is REVISE: remove the forced preheater investment from digital entry while retaining useful electrical learning; align polymer recovery task/prose; remove the nonexistent rod-project promise; and resolve the shutdown task's broader fault-testing requirement versus its narrower instructions. Additional relay optionality and confirmation-label refinements are recorded in [the semantic audit](quest-semantic-audit-2026-10-03.md).

The root audit verified the 432-task inventory and installed FTB detection semantics. The existing briefing correctly discloses possession/manual confirmation limits; checkmark count alone is not a defect. Visual verdict remains INSUFFICIENT EVIDENCE because this reviewer did not inspect actual screens. No candidate quest files were changed or installed in this increment. Next is a concrete semantic correction candidate, independent re-review and staged bilingual visual validation.

The playtest checklist now follows the approved actual-team-play month target instead of the obsolete numeric-hour assumptions. This resolves that A8 documentation discrepancy only. Other audit requirements remain open, including A4's outstanding domains and final qualification. No server or heavy test workload was started during the source/bytecode review.

## Stage 6b — Correct quest gates and confirmation scope, then re-review

The four required Stage 6a semantic findings and relay optionality are implemented and independently accepted; see [the updated semantic audit](quest-semantic-audit-2026-10-03.md#stage-6b--implemented-corrections-and-independent-re-review). The first independent bilingual Workbench review returned REVISE for two colliding English endpoint titles. The shorter titles were captured again and accepted. This closes the observed collision and scoped correction review, not the remaining whole-book/native-client review. Protected metallurgy, Bounty Hunter and Twilight sources remain byte-identical; all quest/task IDs are preserved.

Staging compiled successfully with bilingual localization, schema and typed round-trip checks. The installed files match reviewed `compiled-final-v2`. All 182 regression tests pass (120 root, 39 quest, 17 design, six visual), as do content/pack validation, lint and whitespace checks. Campaign validation passes 36 player routes, 414 item references, ten advancement references, 44 external quest references and 18 recipe handoffs. Its initial advancement check lacked the vanilla server extra JAR; after copying that exact installed JAR into the ignored evidence tree, the complete check passed. The campaign-design schema is validated by the repository's campaign validator; it is not the specialist skill's separate platform-independent design schema. Evidence is under `.cache/stage6-candidate/installed-checks/` and `verified/installed-campaign-*`.

### Exact runtime and resource result

The guarded fresh run `minecraft-server-check-2857144-ba29fae1d2e6` passed startup/log classification, exact artifact capture, bilingual FTB serialization equivalence, saved-world shutdown, same-volume restart and final cleanup. Minecraft container `693738f617d3fa6d656f15f0b08ce24aae49e8a08fc5b5c611f2b6b948a88e1e` and its pack server both exited with code zero and no OOM. The world volume is preserved; no user deployment was started. This run used the previously documented exact local NeoForge installer override, so default installer metadata availability remains unproven. Known shutdown worker warnings occurred again, followed by normal termination within the configured grace period.

The 284 samples recorded 11.87 GiB peak Minecraft cgroup memory and 30.20 GiB minimum host available memory, with no resource-monitor failure. Browser review runs peaked at 1.96 GiB owned process RSS and retained at least 43.20 GiB available memory; all owned browser/server processes were stopped and verified. Full evidence is in `.cache/stage6-runtime/`, `.cache/stage6-visual/` and `.cache/stage6-visual-v2/`.

Final pack SHA-256: `e003bfb1875deb97465331d273c4aebbf2983c352aaeebc50dc4326d3a1e1e55`; index SHA-256: `32f98454ca51d0b6ea0f92f9a4e3f5f1455c638c566db21757c4f8bcf4b2a57b`. Fresh capture manifest SHA-256: `d0abe16a463e0ca68178cf3d66df579019e03d268aaf60c89a612fa6af0b69cb`.

### Provenance boundary and next increment

The new capture has byte-identical 19,169 recipes, 144 added recipes, 379 removed recipes and 4,086 tag exports compared with Stage 4. Among 328 captured server inputs, only the power chapter and the two quest localization files changed; installed JARs and gameplay configuration/scripts did not. Registry JSON ordering changed, and 17 registry exports additionally contain process-specific lambda addresses; parsed values match after narrowly normalizing those addresses. Raw captures and differences remain preserved.

The Stage 5 qualified graph remains historical evidence bound to its original pack/manifest. Its strict qualification commands intentionally reject the new pack fingerprint; recipe equality is not a silent requalification. Establish an explicit, checked quest-only provenance bridge or requalify the graph before calling it a current full process dataset. Current campaign handoff checks use the recipe-identical historical graph with fresh registry/JAR evidence; they do not establish new dynamic-process coverage.

Next work remains bounded: resolve remaining confirmation-label and kelp capability findings; complete native-client/whole-book presentation evidence; extend AE2/Stellaris runtime-state and other A4 coverage; cover remaining heavy-workload safety paths; and qualify the final distribution. Player pacing, comprehension, multiplayer experience and fun remain unmeasured hypotheses. The overall goal stays active.

## Stage 6c — Explicit quest-only graph reuse evidence

`scripts/quest_graph_lineage.py` now verifies the Stage 4 → Stage 6 boundary without changing the historical qualification or bucket-witness tools. It pins the graph, witness sidecar and referenced inputs, both capture manifests, and the successful Stage 6 lifecycle. It rehashes every captured export and server input, checks the current pack/index and all indexed payloads, and verifies the exact installed server artifacts against packwiz metadata. Any change outside the three reviewed quest input paths rejects this bridge.

The successful comparison establishes 32,303 byte-identical export files and 158 registry JSON files differing only in key order or terminal JVM lambda addresses. All installed artifacts and active gameplay inputs are byte-identical across captures. Three shipped configuration files are rewritten by their loaders: `everycomp-hazardous.toml`, `fml.toml` and `stellaris-config.json`. The bridge permits only those three files to differ from their shipped bytes, and only when parsed TOML/JSON values are equal; the old/new active configuration comparison still requires exact bytes. Recipe/tag changes, registry identity changes, loader/JAR drift, unexpected inputs, payload tampering and configuration value changes remain failures.

The current report is `.cache/stage6-lineage/graph.lineage.json`, paired with the unchanged selected `.cache/stage5-witnesses/graph-final.json`. It explicitly labels reuse as a **partial, bounded inference**, preserves historical evidence identities, and does not claim fresh dynamic-machine execution or expanded graph coverage. A later pack/capture change requires a new audit; this is not a blanket quest-directory exception. Workbench consumes the selected graph successfully with 41,171 processes and 15,458 resources; its temporary HTTP probe shuts down normally. Workbench does not itself enforce the lineage sidecar, so selection must retain this accompanying evidence.

Independent technical review accepted the final implementation after the first real execution exposed loader formatting differences. Nine focused regressions exercise rejection boundaries, and the actual pinned-data command passes. The review's optional follow-up is mocked-main failure-injection coverage for trust-chain orchestration; current positive integration and helper rejection tests do not claim that additional coverage. Existing raw semantic evidence is historical authority, not recursively requalified by this bridge.

To reproduce against this exact installed state, use a fresh output path:

```sh
uv run python scripts/quest_graph_lineage.py \
  .cache/stage5-witnesses/graph-final.json \
  .cache/stage4-fix/runtime \
  .cache/stage6-runtime/runtime \
  .cache/stage6-runtime/smoke/result.json \
  stacks/1.21.1/pack \
  .cache/stage6-lineage/rechecked.lineage.json
```

Resource-monitored command, regression and consumer evidence is under `.cache/stage6-lineage/`. All 129 root tests, lint and whitespace checks pass; available host memory remained above 42.40 GiB. The lineage report SHA-256 is `ee4a74830877ee606b12406326b51f4cb3d0a5b175260523ec14c92e2a929338`. No Minecraft server, browser or gameplay change was needed. This resolves the immediate Stage 6b provenance-bridge follow-up; it does not close A4's outstanding process domains, native-client/whole-book review, remaining workload guards or final distribution qualification.

## Stage 7 — Put the soak workload inside the guarded fresh lifecycle

The old soak entry point targeted an already running deployment, cancelled its Chunky work and restarted it. It now replaces its own process with the guarded smoke runner, always requiring a fresh isolated project and same-volume restart. It inherits admission, the per-user host lock, memory/swap ceilings, one-second host/cgroup monitoring, abort-aware commands, verified normal shutdown and preserved failed worlds. Existing deployments and Chunky jobs are untouched. The workload does not send `chunky cancel` or `chunky confirm`.

The new `server_soak.py` workload checks command acknowledgements against the installed Chunky 1.4.23 messages, observes increasing processed chunks, checks health/container identity and disk reserve, periodically saves, and requires active generation at the duration endpoint followed by an acknowledged pause. Early completion, stagnant progress and rejected setup commands fail. Partial workload evidence survives exceptions. The first-lifecycle log is preserved and audited after generation before restart under the scoped performance policy below; a healthy RCON response cannot hide a generation error.

Independent technical review initially found two false-pass possibilities: an early-finished task between the last poll and deadline, and unexamined generation errors before restart. Both were repaired and covered by regressions, then accepted for a bounded live run. All 137 root tests, lint and whitespace checks pass. Evidence is under `.cache/stage7-soak/`; this does not claim the default 30-minute workload or player/multiplayer performance has been qualified.

### First live attempt: startup failure, safely retained

The first fresh project, `minecraft-server-check-3108234-68b8c491d0b0`, exited before startup completion or any soak commands. Minecraft exited 1 with Docker `OOMKilled=false`; no crash report or fatal cause was found in the retained latest/debug logs. The guard detected the disappearing cgroup, refused a pass, and stopped the pack server. Both containers are verified stopped and the volume is retained. The 121 samples reached 13.51 GiB peak cgroup memory and 29.13 GiB minimum available host memory. An absent OOM flag is not a diagnosed root cause. Do not describe this first run as passing or the unexplained exit as fixed.

A second fresh project uses the same pack, heap and container limits with bounded GC/error-file logging added solely for diagnosis. Its outcome is recorded separately below.

### Native-client preparation boundary

The initial environment check found Xvfb and xdotool, system Java 11, and the already-used Java 21 test container, but no Prism/MultiMC launcher or instance in the checked standard locations. No account-cache contents were read. An optional asynchronous question requests an existing instance path; absent one, a project-local isolated client remains the next preparation route. Native-client captures and their workload guard remain open; this soak change does not substitute for them.

### Diagnostic retry: observed load and normal cleanup under the original strict policy

Fresh project `minecraft-server-check-3141705-395e5c35ba18` completed the requested workload. At the 60-second endpoint the task was still active and its processed count had advanced from 0 to 952; pause/save completed at 62.54 seconds. Both services then exited normally with code zero and no OOM flag. The 161 resource samples recorded 12.38 GiB peak cgroup memory and 30.12 GiB minimum host available memory, without a monitor failure.

The overall run correctly remains **failed**: the post-workload audit found two `Can't keep up` warnings, 6,368 ms/127 ticks and 2,121 ms/42 ticks. The strict audit prevented the planned restart; this run therefore does not prove soak-plus-restart success. The result is evidence that load execution, warning detection and normal failed-run cleanup work, not a release-performance pass. The first unexplained startup exit remains separate and unresolved; an independent log review also found no established cause.

The user subsequently approved recording player-free pre-generation lag separately from actual play performance. This decision is recorded in the product contract. The helper now extracts only exact MinecraftServer lag warnings after an intact pre-soak log snapshot into `soak-performance.json`; it keeps the raw log and snapshot hashes. Startup/restart warnings, other errors and changed/truncated log boundaries still fail. Both historical failures retain their original results. A new fresh run is required to establish success under this policy; readiness-only mode is not used. The final 140 root regressions, lint and whitespace checks pass.


### Final bounded run under the approved performance policy

Fresh project `minecraft-server-check-3224239-5d67389d4e39` passed startup, 60 seconds of observed generation (0 → 790 processed chunks), acknowledged pause/save, same-volume restart, strict restart log audit and final saved-world shutdown. Both owned containers exited zero without OOM and are verified stopped. The 265 samples recorded 12.02 GiB peak cgroup memory and 30.39 GiB minimum available host memory; no monitor failure occurred. Evidence is preserved in `.cache/stage7-soak/live-final/`.

Two workload-local lag warnings, 6,916 ms/138 ticks and 6,594 ms/131 ticks, remain in the raw logs and separate performance report. Actual player performance is explicitly unmeasured. This proves the bounded lifecycle integration, not the default 30-minute soak or long-term performance. The exact local NeoForge installer override and bounded GC diagnostic flags were used again; default installer metadata availability remains unproven.

Independent review found and corrected two narrow log-classification defects: arbitrary pipe splitting could hide an ERROR quoting the lag message, and an incomplete trailing record could be extracted. Regression tests now preserve both cases. The live process had loaded the earlier partition function; final-source replay against its preserved snapshots produces exactly the same structural audit input and full performance report, and the strict audit passes again. `final-partition-equivalence.json` pins the final source and log hashes. The independent reviewer accepted this bounded equivalence verification. Earlier failed attempts and the unexplained first startup exit remain preserved; neither is retroactively declared fixed.

## Stage 8 — Replace six metaphorical confirmation labels

The installed factory/freight changes replace six checkmark slogans with the actual terminal, channel, cargo-selection, train-commissioning, route-test and delivery-use actions already specified in their descriptions. Only task labels and matching design proof text changed; task/quest identities, completion conditions, graph, geometry, rewards and protected chapters are preserved. The compiler changes only the two localization files; packwiz regenerated the index and pack hash. See [the scoped semantic audit and newly found follow-ups](quest-semantic-audit-2026-10-03.md#stage-8--concrete-confirmation-labels-and-remaining-supply-line-findings).

Independent semantic review accepted the exact six-label candidate after its own first verdict. Independent visual review inspected all 40 bilingual Workbench candidate/original/reference captures and accepted this limited change. Native FTB label wrapping, icons, widgets and quest states remain unverified. Browser capture stayed within its 4 GiB owned-process budget: 1.87 GiB peak identifiable RSS and 39.21 GiB minimum host available memory, with owned processes stopped and the temporary port closed.

Staging schema, bilingual localization and typed round-trip validation pass. Installed verification passes 202 tests (140 root, 39 quest, 17 design, six visual), pack/content validation, campaign checks, lint and whitespace checks. Static verification retained at least 39.76 GiB available memory. Fresh project `minecraft-server-check-3350855-64a223b38155` passed strict startup/restart audit, runtime serialization equivalence for both locales (14 chapters, 305 quests, 432 tasks, 156 rewards, 316 edges), saved-world stop, same-volume restart and verified final cleanup. Both owned containers exited zero without OOM. The 252 samples recorded 11.49 GiB peak cgroup memory and 28.67 GiB minimum available host memory, with no monitor failure. The world and logs are preserved under `.cache/stage8-quests/`; the exact local installer override and bounded diagnostic JVM flags were used again.

Current pack SHA-256 is `18d9df551b3f0a488ab503a17c7a3a3bb179d6568f48d4b90b2e99af5e6fcb85`; index SHA-256 is `80cd9370fb2da1cafd844055b4a0f6dbc11e39ed7abbc2ff711119283a59abcb`. No recipe/runtime capture was regenerated in this text-only increment. Stage 6's lineage report remains pinned to its earlier pack and is now historical: do not present it as a verified bridge to these new hashes. Campaign checks reused the exact earlier recipe graph and registry/JAR evidence with unchanged gameplay inputs; they do not expand dynamic-process coverage or refresh graph provenance. Final qualification still needs an explicit current capture/bridge.

The next substantive quest correction is the optional automatic kelp/collection/blend/firing supply branch, with its manual bootstrap and legitimate mechanism choices preserved. Newly observed processing-pattern installation wording and steel-casing order title also remain open. Native-client/whole-book review, remaining dynamic-state/world/acquisition witnesses and final artifact qualification are still required. Actual player performance, comprehension, pacing and fun remain unmeasured.
