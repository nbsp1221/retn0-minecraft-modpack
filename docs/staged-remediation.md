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

## Next increment

Use the guarded isolated smoke path to validate the current Minecraft candidate and establish a reproducible capture identity linking pack/index/JAR inputs, runtime recipes and derived graph. Keep this separate from changes to gameplay. If the guard or server fails under real load, repair and re-review that failure before trusting the captured result.

Only after exact evidence is available should IE-first alternate routes and yield-cycle decisions drive recipe changes. Send subjective route/quest/design judgments to fresh reviewers and bring any user-owned policy decision back asynchronously. Later increments still need final bilingual/native-client review, evidence-backed dispositions for remaining audit items and final archive/server qualification. The overall goal remains active.
