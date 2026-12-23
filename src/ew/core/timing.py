"""Execution timing and peak memory profiling for Orion Early Warning jobs.

Measures elapsed wall time (seconds) and peak memory consumption (MB).
"""

from __future__ import annotations

import resource
import sys
import time
import tracemalloc
from typing import Optional


class TimerResult:
    def __init__(self):
        self.seconds: float = 0.0
        self.peak_mb: float = 0.0


class JobTimer:
    """Context manager to measure execution wall time in seconds and peak memory in MB."""

    def __init__(self):
        self.result = TimerResult()
        self._start_time: float = 0.0
        self._tracemalloc_started: bool = False

    def __enter__(self) -> TimerResult:
        if not tracemalloc.is_tracing():
            tracemalloc.start()
            self._tracemalloc_started = True
        tracemalloc.reset_peak()
        self._start_time = time.perf_counter()
        return self.result

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        elapsed = time.perf_counter() - self._start_time
        self.result.seconds = round(elapsed, 4)

        peak_traced = 0
        if tracemalloc.is_tracing():
            _, peak_traced = tracemalloc.get_traced_memory()
            if self._tracemalloc_started:
                tracemalloc.stop()

        # OS process max RSS
        ru = resource.getrusage(resource.RUSAGE_SELF)
        # On macOS ru_maxrss is in bytes; on Linux it is in kilobytes.
        if sys.platform == "darwin":
            os_peak_mb = ru.ru_maxrss / (1024.0 * 1024.0)
        else:
            os_peak_mb = ru.ru_maxrss / 1024.0

        traced_mb = peak_traced / (1024.0 * 1024.0)
        self.result.peak_mb = round(max(os_peak_mb, traced_mb), 2)


def measure_job() -> JobTimer:
    """Return a new JobTimer instance for context management."""
    return JobTimer()

