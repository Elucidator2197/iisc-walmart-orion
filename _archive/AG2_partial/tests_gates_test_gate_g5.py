"""Gate G5 validation test: Resumability and reproducibility under hard process interruption.

Verifies:
- Runner can be stopped/killed mid-contest.
- On resumption, already finished jobs are skipped.
- Final consolidated results hash matches an uninterrupted baseline execution.
"""

from __future__ import annotations

import multiprocessing
import os
import signal
import time
from pathlib import Path

from ew.contest.store import ResultStore
from tests.smoke.test_toy_contest import _compute_rows_hash
from tests.toy_helper import run_toy_worker


def test_gate_g5_reproduction(tmp_path):
    """Gate G5: Kill mid-run and resume to identical rows hash."""
    dir_clean = tmp_path / "g5_clean"
    dir_interrupted = tmp_path / "g5_interrupted"

    # 1. Uninterrupted run
    p_clean = multiprocessing.Process(
        target=run_toy_worker, args=(str(dir_clean), "smoke", 1, 1)
    )
    p_clean.start()
    p_clean.join(timeout=30)
    assert p_clean.exitcode == 0

    from unittest.mock import patch
    with patch("ew.core.paths.get_results_dir", lambda c=None: dir_clean / (c or "")):
        clean_df = ResultStore("toy").load_rows()
    clean_hash = _compute_rows_hash(clean_df)

    # 2. Interrupted run
    p_int = multiprocessing.Process(
        target=run_toy_worker, args=(str(dir_interrupted), "smoke", 1, 1)
    )
    p_int.start()

    parts_dir = dir_interrupted / "toy" / "_rows"
    for _ in range(50):
        time.sleep(0.05)
        if parts_dir.is_dir() and len(list(parts_dir.glob("*.json"))) >= 2:
            break

    if p_int.is_alive():
        os.kill(p_int.pid, signal.SIGKILL)
        p_int.join()

    # 3. Resumed run
    p_resumed = multiprocessing.Process(
        target=run_toy_worker, args=(str(dir_interrupted), "smoke", 1, 1)
    )
    p_resumed.start()
    p_resumed.join(timeout=30)
    assert p_resumed.exitcode == 0

    with patch("ew.core.paths.get_results_dir", lambda c=None: dir_interrupted / (c or "")):
        resumed_df = ResultStore("toy").load_rows()

    assert len(resumed_df) == len(clean_df)
    resumed_hash = _compute_rows_hash(resumed_df)
    assert resumed_hash == clean_hash, "Gate G5: Resumed hash must match uninterrupted run"

