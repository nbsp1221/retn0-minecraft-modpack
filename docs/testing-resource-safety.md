# Resource-safe validation

This procedure implements the user's 2026-10-03 request to monitor transient memory spikes during testing. It governs test execution, not gameplay. Host readings and example budgets below are starting points for this machine, not portable hardware requirements.

## Current environment and scope

The inspected host has 62 GiB of RAM, eight logical CPUs and many unrelated Docker services. During the audit, roughly 47 GiB was available. The primary Minecraft Compose file sets `MEMORY: 12G` and uses Java 21, but does not set a container memory limit. JVM heap size is not a limit on the whole container: native allocations, threads, direct buffers and filesystem cache also consume memory.

Keep existing worlds and unrelated services untouched. Run one heavy Minecraft validation at a time. Use the selected stack's isolated fresh-volume mode; never run a soak test on a play world. Start a client, another server, a large graph conversion or chunk generation only after explicitly adding its peak allocation to the current budget.

## Before a heavy test

1. Read `MemAvailable`, swap usage and activity, memory PSI, CPU load, free disk space and running containers. Use `/proc/meminfo`, `/proc/vmstat`, `/proc/pressure/memory`, `vmstat`, `df` and Docker inspection. Low `MemFree` alone is not exhaustion; reclaimable caches matter. Existing swap occupancy alone is not proof of current pressure.
2. Record the exact pack/index hashes, test command, project name, container IDs, volume identity, output directory and existing world paths. The monitor must target only this test. Do not stop containers by broad name patterns.
3. Choose a heap, a hard container budget and host reserve together. The smoke helper defaults to an 18 GiB Minecraft ceiling, a 512 MiB pack server ceiling and at least 29 GiB host `MemAvailable` before launch, covering both containers plus a 10 GiB reserve. Re-evaluate these against observed native overhead and other workloads. Do not lower the heap to manufacture a passing result.
4. Apply the budget in a disposable test-only Compose override or equivalent isolated invocation, not the deployment configuration. Set both memory and combined memory-plus-swap limits deliberately. For example, equal 18 GiB limits prevent this test from expanding into swap. Verify effective Docker `HostConfig.Memory` and `HostConfig.MemorySwap` before relying on them. A cap can cause a test-local OOM; it is containment, not a successful test.
5. Establish the monitor, stop procedure and exact cleanup ownership before launching. Confirm enough disk for downloads, the disposable world, exported recipes and logs. If the envelope cannot be enforced, finish static work and leave the heavy test unrun.

## During startup, reload, capture and restart

Sample host memory approximately once per second. Capture timestamp, phase, `MemAvailable`, swap used, deltas of `pswpin`/`pswpout`, memory PSI, CPU/load and the test's cgroup memory/current events. Sample Docker stats at a bounded cadence or use a persistent stats stream; do not spawn an unbounded sequence of Docker processes. Preserve measurements under an ignored evidence directory and summarize minimum available memory and peak test memory.

Use these initial host thresholds on this machine:

| Condition | Response |
| --- | --- |
| Available memory below 20 GiB or sustained swap/PSI pressure | Warn, stop adding work and inspect the trend. |
| Available memory below 16 GiB for three consecutive one-second samples | Abort the test workload through its normal-shutdown path. |
| Available memory below 12 GiB, or test cgroup OOM event | Act immediately; mark the run aborted/failed. Do not wait for the three-sample rule. |
| Monitor fails or stops reporting | Stop the heavy workload safely; do not continue unobserved. |

These thresholds preserve time to shut down and must be raised if other workloads grow. A sudden allocation can occur between samples; the test-specific hard limit is necessary in addition to monitoring. Also bound readiness, export and shutdown duration. Do not infer safety from an average CPU reading or a successful first startup.

## Abort and cleanup

Stop the test orchestrator from starting another phase before stopping its server. Send the owned server a normal stop, or use `docker stop --time 120 <exact-test-container-id>`, and continue monitoring during shutdown. Capture the exit code, `OOMKilled`, final logs and saved-dimensions evidence. A timeout or forced kill is an aborted test, never a pass.

Once owned containers have stopped, verify no test process is running and that memory has returned toward the preflight baseline. Preserve existing worlds and all failure evidence. Remove only disposable containers, networks and volumes created by this run and explicitly designated for removal. On abort, preserve the disposable volume when needed to investigate; it must still be stopped. Do not run broad Docker prune commands, disable swap, drop host caches or change host services.

Keep cleanup errors distinct from gameplay errors, but make either prevent a clean-pass claim. After a restart test, verify the final shutdown too, not only the intermediate stop. Stop test-only browsers and Workbench instances unless the user asks to keep them available.

## Implemented smoke-test envelope

`scripts/server-smoke-test.py --fresh-volume` now creates containers without starting them, verifies effective memory/swap limits, ownership, no host ports and the disposable `/data` volume, then starts the workload. It requires a local Linux Docker daemon with identifiable cgroup v2 files; unsupported or unavailable monitoring fails closed. A per-user host lock spans the fresh lifecycle across worktrees. The configured heap must retain at least 25% headroom below the container cap; the helper does not change the heap.

`scripts/server_resources.py` samples once per second in a background thread and latches pressure, OOM, read/write, thread and stale-heartbeat failures. Main command waits check that latch and signals at a bounded cadence. Admission is repeated immediately before start, reload and restart using a recent worker observation; it never blocks the orchestrator on monitor I/O. Cgroup monitoring continues through intentional shutdown until the cgroup disappears, while host monitoring continues through cleanup. Fresh attachments reject existing OOM counters; read-only inspection can baseline historical counters. Sustained swap/PSI and low-memory warnings are recorded in `resources.jsonl`; the orchestrator checks the admission budget before adding another heavy phase.

Both intermediate and final ready-server shutdowns require normal exit, no OOM and saved dimensions. Cleanup attempts both owned services even if one stop fails. Signal/monitor failure during cleanup prevents volume deletion; cleanup failure and monitor failure during finalization prevent a pass. Failed-run volumes and recovery Compose arguments are preserved. `--destroy-fresh-volume` deletes state only after success and verifies that owned containers, volumes and networks are gone. Normal CLI inspection never starts, stops or restarts an existing deployment.

Use `--evidence-dir` for a new output directory, `--container-memory-gib` for the fresh Minecraft cap, `--minimum-available-gib` for admission and `--minimum-disk-gib` for repository/Docker filesystem headroom. The admission value must cover the cap, pack server and host reserve. Evidence includes pack/index hashes, exact container identities, resource samples, startup/restart/shutdown logs and final status. Default lifecycle evidence does not by itself establish recipe-export provenance. Add `--recipe-runtime-output <new-directory>` in fresh mode to capture and verify recipes, installed artifacts and configuration within the same monitored lifecycle; capture runs before optional quest serialization. Downstream graph transformations must preserve their own input/tool/output hash chain and run with an explicit resource envelope.

The guarded smoke lifecycle has fixture, small-container and full Minecraft validation. The 2026-10-03 isolated rc8 run passed startup, quest serialization, same-volume restart and both shutdowns, with 11.48 GiB peak container memory and 34.84 GiB minimum host available memory; see [Stage 2 evidence](staged-remediation.md#stage-2--reproduce-the-guarded-minecraft-lifecycle). Host pressure warnings were recorded and no additional heavy work was admitted. The soak helper now delegates to this same fresh lifecycle, with periodic disk-reserve checks and observed Chunky progress through its deadline. It cannot operate on an existing deployment. Native-client and independent large graph workloads still need their own envelope. Do not run those unguarded or assume the smoke helper's lock covers independent commands. Establish equivalent isolation, budget ownership, monitoring and abort handling before using them. The guard cannot guarantee recovery from a wedged Docker daemon or uninterruptible kernel I/O; bounded command failures prevent a pass and leave explicit recovery evidence.

The 2026-10-03 audit ran only lightweight checks and a temporary Workbench/browser review. Its ignored Python runner sampled host resources once per second and could terminate its own static-check process group below the thresholds. It is not a Minecraft shutdown controller and must not be reused unchanged for a server run. Across both static runs, minimum available memory was 46.65 GiB; no pressure abort occurred. No Minecraft server was started.
