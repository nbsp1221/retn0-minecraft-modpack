# Resource-safe validation

This procedure implements the user's 2026-10-03 request to monitor transient memory spikes during testing. It governs test execution, not gameplay. Host readings and example budgets below are starting points for this machine, not portable hardware requirements.

## Current environment and scope

The inspected host has 62 GiB of RAM, eight logical CPUs and many unrelated Docker services. During the audit, roughly 47 GiB was available. The primary Minecraft Compose file sets `MEMORY: 12G` and uses Java 21, but does not set a container memory limit. JVM heap size is not a limit on the whole container: native allocations, threads, direct buffers and filesystem cache also consume memory.

Keep existing worlds and unrelated services untouched. Run one heavy Minecraft validation at a time. Use the selected stack's isolated fresh-volume mode; never run a soak test on a play world. Start a client, another server, a large graph conversion or chunk generation only after explicitly adding its peak allocation to the current budget.

## Before a heavy test

1. Read `MemAvailable`, swap usage and activity, memory PSI, CPU load, free disk space and running containers. Use `/proc/meminfo`, `/proc/vmstat`, `/proc/pressure/memory`, `vmstat`, `df` and Docker inspection. Low `MemFree` alone is not exhaustion; reclaimable caches matter. Existing swap occupancy alone is not proof of current pressure.
2. Record the exact pack/index hashes, test command, project name, container IDs, volume identity, output directory and existing world paths. The monitor must target only this test. Do not stop containers by broad name patterns.
3. Choose a heap, a hard container budget and host reserve together. For the current 12 GiB heap, an initial isolated container ceiling of 18 GiB and at least 28 GiB host `MemAvailable` before launch are conservative starting values: 18 GiB test budget plus 10 GiB reserve. Re-evaluate these against observed native overhead and other workloads. Do not lower the heap to manufacture a passing result.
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

## Current tooling gap

`scripts/server-smoke-test.py` currently creates an isolated project and supports a 120-second intermediate stop/restart check. It does **not** yet implement the memory admission check, continuous resource monitor, test container cap, coordinated pressure abort or monitor-failure handling above. Its final cleanup calls `down --volumes` without an explicit long stop timeout, and cleanup failure is printed without changing the already selected return status. The final post-restart shutdown is not separately audited.

Before the next heavy run, add and verify an isolated execution envelope or improve the existing helper to implement these requirements. Test pressure abort, monitoring failure, signal handling and cleanup failure with small fake processes/containers before spending 12 GiB on a Minecraft test. Do not present this document as an already implemented automatic server guard.

The 2026-10-03 audit ran only lightweight checks and a temporary Workbench/browser review. Its ignored Python runner sampled host resources once per second and could terminate its own static-check process group below the thresholds. It is not a Minecraft shutdown controller and must not be reused unchanged for a server run. Across both static runs, minimum available memory was 46.65 GiB; no pressure abort occurred. No Minecraft server was started.
