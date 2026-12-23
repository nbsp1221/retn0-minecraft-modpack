"""Fail-closed Linux resource observations; workload ownership stays with the caller."""

from __future__ import annotations

import json
from pathlib import Path
import threading
import time
from typing import Callable

GIB = 1024**3


class ResourceFailure(RuntimeError):
    """Admission, resource pressure, or observation failure."""


def _counters(path: Path) -> dict[str, int]:
    return {parts[0]: int(parts[1]) for line in path.read_text().splitlines()
            if (parts := line.split())}


def _memory_psi(path: Path) -> dict:
    psi = {}
    for line in path.read_text().splitlines():
        name, *fields = line.split()
        psi[name] = {key: int(value) if key == "total" else float(value)
                     for key, value in (field.split("=", 1) for field in fields)}
    for name in ("some", "full"):
        for key in ("avg10", "avg60", "avg300", "total"):
            if key not in psi[name]:
                raise ValueError(f"Incomplete memory PSI: {name}/{key}")
    return psi


class ResourceGuard:
    """Sample continuously, latch the first failure, and let the owner stop safely.

    ``check`` is the only asynchronous-failure raising boundary. The worker keeps
    observing after an abort, including while the caller performs blocking cleanup.
    """

    def __init__(self, log_path: str | Path, *, proc_root: str | Path = "/proc",
                 interval: float = 1.0, admission_gib: float = 28,
                 warn_gib: float = 20, abort_gib: float = 16,
                 immediate_gib: float = 12, abort_samples: int = 3,
                 stale_seconds: float = 5, clock: Callable[[], float] = time.monotonic):
        if not (admission_gib >= warn_gib >= abort_gib >= immediate_gib > 0):
            raise ValueError("Memory thresholds must be positive and descending")
        if interval <= 0 or stale_seconds <= interval or abort_samples < 1:
            raise ValueError("Invalid sampling interval, stale timeout, or sample count")
        self.log_path = Path(log_path)
        self.proc_root = Path(proc_root)
        self.interval = interval
        self.admission_bytes = admission_gib * GIB
        self.warn_bytes = warn_gib * GIB
        self.abort_bytes = abort_gib * GIB
        self.immediate_bytes = immediate_gib * GIB
        self.abort_samples = abort_samples
        self.stale_seconds = stale_seconds
        self.clock = clock
        self._lock = threading.RLock()
        self._sample_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._failure: ResourceFailure | None = None
        self._phase = "admission"
        self._cgroup: Path | None = None
        self._events: dict[str, int] | None = None
        self._cgroup_generation = 0
        self._expect_cgroup_exit = False
        self._previous_swap: tuple[int, int] | None = None
        self._previous_stalls: dict[str, int] = {}
        self._previous_cpu: tuple[int, int] | None = None
        self._low_samples = 0
        self._pressure_samples = 0
        self._last_sample: float | None = None
        self._last_observation: dict | None = None
        self._samples = 0
        self._minimum: int | None = None
        self._peak = 0

    @property
    def failure(self) -> ResourceFailure | None:
        with self._lock:
            return self._failure

    def _fail(self, message: str) -> None:
        with self._lock:
            if self._failure is None:
                self._failure = ResourceFailure(message)

    def set_phase(self, phase: str) -> None:
        with self._lock:
            self._phase = phase

    def attach_cgroup(self, path: str | Path | None, *, allow_existing_oom: bool = True) -> None:
        if path is None:
            self.detach_cgroup()
            return
        cgroup = Path(path)
        try:
            events = _counters(cgroup / "memory.events")
            for name in ("oom", "oom_kill"):
                if name not in events:
                    raise ValueError(f"memory.events missing {name}")
        except Exception as exc:
            self._fail(f"Cannot attach cgroup monitor: {exc}")
            self.check()
            return
        with self._lock:
            self._cgroup = cgroup
            self._events = events
            self._cgroup_generation += 1
            self._expect_cgroup_exit = False
            if not allow_existing_oom and any(events[name] for name in ("oom", "oom_kill")):
                self._fail("Test cgroup already recorded an OOM event before attachment")
        self.check()

    def expect_cgroup_exit(self) -> None:
        """Keep observing shutdown, allowing only the expected cgroup removal.

        The owner must still inspect Docker's final OOM/exit state: an OOM can
        occur between the last cgroup observation and removal.
        """
        with self._lock:
            self._expect_cgroup_exit = True

    def detach_cgroup(self) -> None:
        # Cleanup must be able to detach even when an earlier abort is latched.
        with self._lock:
            self._cgroup = None
            self._events = None
            self._cgroup_generation += 1
            self._expect_cgroup_exit = False

    def _sample_cgroup(self) -> dict | None:
        with self._lock:
            cgroup, baseline = self._cgroup, self._events
            generation = self._cgroup_generation
        if cgroup is None:
            return None
        try:
            current = int((cgroup / "memory.current").read_text())
            peak = int((cgroup / "memory.peak").read_text())
            # Some kernels expose host PSI without per-cgroup accounting.
            pressure = cgroup / "memory.pressure"
            swap = cgroup / "memory.swap.current"
            group_psi = _memory_psi(pressure) if pressure.exists() else None
            swap_bytes = int(swap.read_text()) if swap.exists() else None
            events = _counters(cgroup / "memory.events")
            if baseline is None:
                raise ValueError("Missing cgroup event baseline")
            oom_events = [name for name in ("oom", "oom_kill") if events[name] > baseline[name]]
        except Exception as exc:
            with self._lock:
                if generation != self._cgroup_generation:
                    return None  # An obsolete identity cannot fail the new one.
                if isinstance(exc, FileNotFoundError) and self._expect_cgroup_exit:
                    self.detach_cgroup()
                    return None
                self._fail(f"Resource monitor observation failed: {exc}")
                raise ResourceFailure(str(self._failure)) from exc
        with self._lock:
            if generation != self._cgroup_generation:
                return None
            for name in oom_events:
                self._fail(f"Test cgroup {name} event")
            self._peak = max(self._peak, current, peak)
            return {"path": str(cgroup), "current_bytes": current,
                    "peak_bytes": peak, "events": events,
                    "memory_psi": group_psi, "swap_current_bytes": swap_bytes}

    def sample(self) -> dict:
        """Take and persist one observation; exposed for deterministic testing."""
        with self._sample_lock:
            try:
                observed_at = self.clock()
                mem = _counters(self.proc_root / "meminfo")
                available = mem["MemAvailable:"] * 1024
                swap_used = (mem["SwapTotal:"] - mem["SwapFree:"]) * 1024
                vm = _counters(self.proc_root / "vmstat")
                swap = (vm["pswpin"], vm["pswpout"])
                delta = [0, 0] if self._previous_swap is None else [
                    max(0, current - previous) for current, previous in zip(swap, self._previous_swap)]
                psi = _memory_psi(self.proc_root / "pressure/memory")
                stalls = {name: psi[name]["total"] for name in ("some", "full")}
                # A decaying avg10 can outlast a single stall by a minute.
                stall_delta = {name: max(0, total - self._previous_stalls.get(name, total))
                               for name, total in stalls.items()}
                cpu_line = (self.proc_root / "stat").read_text().splitlines()[0].split()
                if cpu_line[0] != "cpu" or len(cpu_line) < 6:
                    raise ValueError("Missing aggregate CPU counters")
                cpu_values = [int(value) for value in cpu_line[1:9]]
                cpu = (sum(cpu_values), cpu_values[3] + cpu_values[4])
                utilization = None
                if self._previous_cpu and cpu[0] > self._previous_cpu[0]:
                    utilization = 100 * (1 - (cpu[1] - self._previous_cpu[1]) /
                                         (cpu[0] - self._previous_cpu[0]))
                load = [float(value) for value in (self.proc_root / "loadavg").read_text().split()[:3]]
                if len(load) != 3:
                    raise ValueError("Missing load averages")
                observation = {"timestamp": time.time(), "monotonic": observed_at,
                               "phase": self._phase, "available_bytes": available,
                               "swap_used_bytes": swap_used, "swap_in_pages_delta": delta[0],
                               "swap_out_pages_delta": delta[1], "memory_psi": psi,
                               "memory_stall_us_delta": stall_delta,
                               "cpu_percent": utilization, "load_average": load,
                               "cgroup": None, "warnings": []}
                observation["cgroup"] = self._sample_cgroup()
                self._low_samples = self._low_samples + 1 if available < self.abort_bytes else 0
                if available < self.immediate_bytes:
                    self._fail("Host available memory below immediate abort threshold")
                elif self._low_samples >= self.abort_samples:
                    self._fail("Host available memory below sustained abort threshold")
                pressure = any(delta) or any(stall_delta.values())
                self._pressure_samples = self._pressure_samples + 1 if pressure else 0
                if available < self.warn_bytes:
                    observation["warnings"].append("Host available memory below warning threshold")
                if self._pressure_samples >= 3:
                    observation["warnings"].append("Sustained swap or memory PSI pressure")
                observation["failure"] = str(self._failure) if self._failure else None
                with self.log_path.open("a", encoding="utf-8") as output:
                    output.write(json.dumps(observation, allow_nan=False) + "\n")
                    output.flush()
                self._previous_swap = swap
                self._previous_stalls = stalls
                self._previous_cpu = cpu
                with self._lock:
                    self._minimum = available if self._minimum is None else min(self._minimum, available)
                    self._samples += 1
                    self._last_sample = self.clock()
                    self._last_observation = observation.copy()
                return observation
            except Exception as exc:
                self._fail(f"Resource monitor observation failed: {exc}")
                raise ResourceFailure(str(self._failure)) from exc

    def admit(self) -> dict:
        if self._thread is None:
            observation = self.sample()  # No workload exists before initial admission.
        else:
            # Never wait on sampler I/O while the caller owns a running workload.
            # The caller must remain able to handle signals and begin cleanup.
            with self._lock:
                self.check()
                if self._stop_event.is_set() or not self._thread.is_alive():
                    self._fail("Resource monitor is not running for test admission")
                if (self._last_observation is None or self._last_sample is None or
                        self.clock() - self._last_observation["monotonic"] >
                        min(self.stale_seconds, 2 * self.interval)):
                    self._fail("No recent resource observation for test admission")
                self.check()
                observation = self._last_observation.copy()
        with self._lock:
            if observation["available_bytes"] < self.admission_bytes:
                self._fail("Insufficient host available memory for test admission")
            self.check()
        return observation

    def start(self) -> ResourceGuard:
        if self._thread is not None:
            raise RuntimeError("Resource guard may only be started once")
        self.admit()
        self._thread = threading.Thread(target=self._run, name="server-resource-monitor", daemon=True)
        try:
            self._thread.start()
        except Exception as exc:
            self._fail(f"Resource monitor thread failed to start: {exc}")
            raise ResourceFailure(str(self._failure)) from exc
        return self

    def _run(self) -> None:
        try:
            while not self._stop_event.wait(self.interval):
                try:
                    self.sample()
                except ResourceFailure:
                    pass  # Retry observations through the caller's normal shutdown.
        except BaseException as exc:
            self._fail(f"Resource monitor thread failed: {exc}")

    def check(self) -> None:
        with self._lock:
            if self._last_sample is not None and self.clock() - self._last_sample > self.stale_seconds:
                self._fail("Resource monitor heartbeat is stale")
            if self._thread is not None and not self._stop_event.is_set() and not self._thread.is_alive():
                self._fail("Resource monitor thread stopped unexpectedly")
            if self._failure is not None:
                raise self._failure

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.ident is not None:
            self._thread.join(timeout=self.stale_seconds)
            if self._thread.is_alive():
                self._fail("Resource monitor thread did not stop")

    def summary(self) -> dict:
        with self._lock:
            return {"samples": self._samples, "min_available_bytes": self._minimum,
                    "peak_cgroup_bytes": self._peak,
                    "last_sample_age_seconds": None if self._last_sample is None else self.clock() - self._last_sample,
                    "failure": str(self._failure) if self._failure else None}

    def __enter__(self) -> ResourceGuard:
        return self.start()

    def __exit__(self, *_exc) -> None:
        self.stop()
