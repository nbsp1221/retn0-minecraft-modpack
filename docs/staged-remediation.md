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

## Next increment

Extend the guarded isolated lifecycle with a reproducible capture identity linking pack/index/JAR inputs, fresh runtime recipes and derived graph. The lifecycle itself now has current Minecraft evidence, but recipe capture must execute inside its monitoring/cleanup boundary rather than start a separate unguarded workload. Keep this separate from changes to gameplay. If capture or graph conversion fails under real load, repair and re-review that failure before trusting the result.

Only after exact evidence is available should IE-first alternate routes and yield-cycle decisions drive recipe changes. Send subjective route/quest/design judgments to fresh reviewers and bring any user-owned policy decision back asynchronously. Later increments still need final bilingual/native-client review, evidence-backed dispositions for remaining audit items and final archive/server qualification. The overall goal remains active.
