"""Smoke and gate tests for the toy contest engine.

Tests:
a. Every job writes exactly one row and the keys are unique.
b. Gate G5, resume: start toy run, kill after ~half jobs, restart: no job repeated,
   final rows hash equals an uninterrupted run (hash without seconds, peak_mb, started, finished).
c. Editing one candidate's file reruns only that candidate's jobs.
d. The failing candidate is stored as failed and the run completes.
e. An injected low-disk condition stops the run cleanly with reason in _status.json.
m. Every run writes results/_runs/<run_id>.json with command, times, configs, packages, and machine.
"""

from __future__ import annotations

import copy
import hashlib
import json
import multiprocessing
import os
import signal
import sys
import time
from pathlib import Path
import pandas as pd
import pytest

from ew.contest.runner import ContestRunner
from ew.contest.store import ResultStore
from ew.core import config, disk, hashing, paths
from tests.toy_helper import (
    ToyDataProvider,
    ToyFailingCandidate,
    ToyLRCandidate,
    ToyRFCandidate,
    run_toy_worker,
)


def _compute_rows_hash(df: pd.DataFrame) -> str:
    """Compute deterministic hash over rows excluding non-deterministic runtime fields."""
    ignore_cols = {"seconds", "peak_mb", "started", "finished", "run_id"}
    cols = sorted([c for c in df.columns if c not in ignore_cols])
    df_sorted = df.sort_values("key")[cols].copy()
    payload = df_sorted.to_dict(orient="records")
    return hashing.sha256_str(hashing.canonical_json(payload))


def test_toy_contest_execution_and_schema(tmp_path, monkeypatch):
    """Tests a, d, and m: unique keys, failing candidate stored, run record created."""
    results_dir = tmp_path / "results"
    monkeypatch.setattr(paths, "get_results_dir", lambda c=None: results_dir / (c or ""))
    monkeypatch.setattr(paths, "get_runs_dir", lambda: results_dir / "_runs")
    monkeypatch.setattr(paths, "get_status_path", lambda: results_dir / "_status.json")
    monkeypatch.setattr(paths, "get_lock_path", lambda: results_dir / "_runner.lock")

    project_cfg = config.load_project_config()
    contest_cfg = config.load_contest_config("toy")
    provider = ToyDataProvider()
    candidates = {
        "toy_lr": ToyLRCandidate(),
        "toy_rf": ToyRFCandidate(),
        "toy_failing": ToyFailingCandidate(),
    }

    run_id = "test_run_smoke_01"
    runner = ContestRunner(
        contest="toy",
        provider=provider,
        candidates=candidates,
        project_cfg=project_cfg,
        contest_cfg=contest_cfg,
        run_id=run_id,
    )

    # Smoke scale: 1 fold, 1 seed, Tier 1 settings
    store = runner.run_stage(scale="smoke", tier=1, stage=1)
    df = store.load_rows()

    # a. Every job writes exactly one row and keys are unique
    assert len(df) > 0
    assert len(df) == len(df["key"].unique())

    # d. Failing candidate is stored as failed and run completed
    failed_rows = df[df["candidate"] == "toy_failing"]
    assert len(failed_rows) > 0
    for _, r in failed_rows.iterrows():
        assert r["status"] == "failed"
        assert "Simulated intentional failure" in r["reason_or_traceback"]

    # Verify ok candidates completed ok
    ok_rows = df[df["candidate"] == "toy_lr"]
    assert len(ok_rows) > 0
    for _, r in ok_rows.iterrows():
        assert r["status"] == "ok"

    # m. Run audit record written to results/_runs/<run_id>.json
    run_file = paths.get_run_path(run_id)
    assert run_file.is_file()
    run_meta = json.loads(run_file.read_text())
    assert run_meta["run_id"] == run_id
    assert run_meta["contest"] == "toy"
    assert run_meta["status"] == "completed"
    assert "command" in run_meta
    assert "started" in run_meta
    assert "finished" in run_meta
    assert "packages" in run_meta
    assert "machine" in run_meta
    assert "project_config" in run_meta
    assert "contest_config" in run_meta


def test_injected_low_disk_stops_run(tmp_path, monkeypatch):
    """e. An injected low-disk condition stops the run cleanly with reason in _status.json."""
    results_dir = tmp_path / "results"
    monkeypatch.setattr(paths, "get_results_dir", lambda c=None: results_dir / (c or ""))
    monkeypatch.setattr(paths, "get_runs_dir", lambda: results_dir / "_runs")
    monkeypatch.setattr(paths, "get_status_path", lambda: results_dir / "_status.json")
    monkeypatch.setattr(paths, "get_lock_path", lambda: results_dir / "_runner.lock")

    project_cfg = config.load_project_config()
    contest_cfg = config.load_contest_config("toy")
    provider = ToyDataProvider()
    candidates = {
        "toy_lr": ToyLRCandidate(),
        "toy_rf": ToyRFCandidate(),
        "toy_failing": ToyFailingCandidate(),
    }

    # Inject simulated 10.0 GB free (below 15.5 GB floor)
    runner = ContestRunner(
        contest="toy",
        provider=provider,
        candidates=candidates,
        project_cfg=project_cfg,
        contest_cfg=contest_cfg,
        run_id="disk_test_run",
        get_free_func=lambda: 10.0,
    )

    with pytest.raises(disk.DiskSpaceError, match="below floor"):
        runner.run_stage(scale="smoke", tier=1, stage=1)

    status_file = paths.get_status_path()
    assert status_file.is_file()
    status_data = json.loads(status_file.read_text())
    assert status_data["status"] == "stopped"
    assert "below floor" in status_data["reason"]


def test_editing_candidate_reruns_only_that_candidate(tmp_path, monkeypatch):
    """c. Editing one candidate's file reruns only that candidate's jobs."""
    results_dir = tmp_path / "results"
    monkeypatch.setattr(paths, "get_results_dir", lambda c=None: results_dir / (c or ""))
    monkeypatch.setattr(paths, "get_runs_dir", lambda: results_dir / "_runs")
    monkeypatch.setattr(paths, "get_status_path", lambda: results_dir / "_status.json")
    monkeypatch.setattr(paths, "get_lock_path", lambda: results_dir / "_runner.lock")

    # Create dummy candidate files
    cand_lr_file = tmp_path / "cand_lr.py"
    cand_rf_file = tmp_path / "cand_rf.py"
    cand_lr_file.write_text("# Candidate LR v1")
    cand_rf_file.write_text("# Candidate RF v1")

    lr_cand = ToyLRCandidate()
    lr_cand.source_file = cand_lr_file
    rf_cand = ToyRFCandidate()
    rf_cand.source_file = cand_rf_file

    project_cfg = config.load_project_config()
    contest_cfg = config.load_contest_config("toy")
    provider = ToyDataProvider()
    candidates = {"toy_lr": lr_cand, "toy_rf": rf_cand}

    # First run
    runner1 = ContestRunner(
        contest="toy",
        provider=provider,
        candidates=candidates,
        project_cfg=project_cfg,
        contest_cfg=contest_cfg,
        run_id="run_1",
    )
    store1 = runner1.run_stage(scale="smoke", tier=1, stage=1)
    df1 = store1.load_rows()
    lr_keys_1 = set(df1[df1["candidate"] == "toy_lr"]["key"])
    rf_keys_1 = set(df1[df1["candidate"] == "toy_rf"]["key"])

    # Now edit cand_lr_file ONLY
    cand_lr_file.write_text("# Candidate LR v2 modified!")

    # Second run
    runner2 = ContestRunner(
        contest="toy",
        provider=provider,
        candidates=candidates,
        project_cfg=project_cfg,
        contest_cfg=contest_cfg,
        run_id="run_2",
    )
    store2 = runner2.run_stage(scale="smoke", tier=1, stage=1)
    df2 = store2.load_rows()

    lr_keys_2 = set(df2[df2["candidate"] == "toy_lr"]["key"])
    rf_keys_2 = set(df2[df2["candidate"] == "toy_rf"]["key"])

    # LR jobs should have been rerun in run_2 with new keys
    run2_lr_rows = df2[(df2["candidate"] == "toy_lr") & (df2["run_id"] == "run_2")]
    run2_rf_rows = df2[(df2["candidate"] == "toy_rf") & (df2["run_id"] == "run_2")]

    assert len(run2_lr_rows) > 0, "Candidate LR should have been rerun"
    run2_lr_keys = set(run2_lr_rows["key"])
    assert lr_keys_1.isdisjoint(run2_lr_keys), "Rerun LR keys should differ from original keys"

    # RF was not edited, so runner_2 skipped all RF jobs
    assert len(run2_rf_rows) == 0, "Candidate RF jobs should have been skipped (not rerun)"


def test_gate_g5_resume(tmp_path):
    """b. Gate G5, resume: start toy run in subprocess, kill hard after half jobs,
    start again: no job is repeated, final rows hash equals uninterrupted run.
    """
    contest_dir_interrupted = tmp_path / "run_interrupted"
    contest_dir_clean = tmp_path / "run_clean"

    # 1. Complete uninterrupted run in child process
    p_clean = multiprocessing.Process(
        target=run_toy_worker, args=(str(contest_dir_clean), "smoke", 1, 1)
    )
    p_clean.start()
    p_clean.join(timeout=30)
    assert p_clean.exitcode == 0

    clean_store = ResultStore("toy")
    # Read rows from clean run
    from unittest.mock import patch
    with patch("ew.core.paths.get_results_dir", lambda c=None: contest_dir_clean / (c or "")):
        clean_df = ResultStore("toy").load_rows()
    clean_hash = _compute_rows_hash(clean_df)

    # 2. Interrupted run: start child process, wait until parts dir has >= 2 files, then SIGKILL
    p_interrupted = multiprocessing.Process(
        target=run_toy_worker, args=(str(contest_dir_interrupted), "smoke", 1, 1)
    )
    p_interrupted.start()

    parts_dir = contest_dir_interrupted / "toy" / "_rows"
    # Wait until at least 2 files appear
    for _ in range(50):
        time.sleep(0.1)
        if parts_dir.is_dir() and len(list(parts_dir.glob("*.json"))) >= 2:
            break

    # Hard kill
    if p_interrupted.is_alive():
        os.kill(p_interrupted.pid, signal.SIGKILL)
        p_interrupted.join()

    # Verify that parts_dir exists with partial results
    assert parts_dir.is_dir()
    part_count_before_resume = len(list(parts_dir.glob("*.json")))
    assert part_count_before_resume < len(clean_df)

    # 3. Resume the run
    p_resumed = multiprocessing.Process(
        target=run_toy_worker, args=(str(contest_dir_interrupted), "smoke", 1, 1)
    )
    p_resumed.start()
    p_resumed.join(timeout=30)
    assert p_resumed.exitcode == 0

    with patch("ew.core.paths.get_results_dir", lambda c=None: contest_dir_interrupted / (c or "")):
        resumed_df = ResultStore("toy").load_rows()

    # Ensure no duplicates
    assert len(resumed_df) == len(resumed_df["key"].unique())
    assert len(resumed_df) == len(clean_df)

    # Hashes must match exactly
    resumed_hash = _compute_rows_hash(resumed_df)
    assert resumed_hash == clean_hash, "Resumed run must yield identical rows hash to uninterrupted run (Gate G5)"
