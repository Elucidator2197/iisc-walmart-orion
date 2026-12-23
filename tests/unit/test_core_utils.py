"""Unit tests for seeds, timing, and privacy utilities."""

import os
import time
from ew.core import seeds, timing, privacy


def test_seeds_deterministic():
    seeds.set_seed(42)
    import random
    val1 = random.random()
    seeds.set_seed(42)
    val2 = random.random()
    assert val1 == val2


def test_timing_and_memory():
    timer = timing.measure_job()
    with timer:
        time.sleep(0.02)
        # Allocate small chunk
        _ = [i for i in range(100000)]
    assert timer.result.seconds >= 0.01
    assert timer.result.peak_mb > 0.0


def test_privacy_key():
    k1 = privacy.key("WMT-PC-12345", prefix="pc")
    k2 = privacy.key("wmt-pc-12345 ", prefix="pc")
    assert k1.startswith("pc_")
    assert len(k1) == 15  # "pc_" + 12 chars
    assert k1 == k2, "Case-insensitive and trimmed normalization required"

    k3 = privacy.key("WMT-PC-99999", prefix="pc")
    assert k1 != k3

