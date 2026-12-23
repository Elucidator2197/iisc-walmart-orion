"""Gate G5 (test b): resume after a hard kill.

Start the toy run in a subprocess, kill it with SIGKILL after about half the jobs, start it again.
No job may be repeated and the final rows must equal an uninterrupted run (hash over the rows
without seconds, peak memory, finish time, start time and run id).
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

from ew.core import hashing

ROOT = Path(__file__).resolve().parents[2]
SMOKE_JOBS = 56
VOLATILE = {"seconds", "peak_mb", "started", "finished", "run_id"}


def _env(results_root: Path) -> dict:
    env = dict(os.environ)
    env["EW_RESULTS_ROOT"] = str(results_root)
    env["PYTHONPATH"] = f"{ROOT / 'src'}{os.pathsep}{ROOT}"
    return env


def _start(results_root: Path, run_id: str) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-m", "tests.toy.worker", "smoke", "1", run_id],
        cwd=str(ROOT), env=_env(results_root), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )


def rows_hash(parts_dir: Path) -> str:
    """Hash over every stored row without the volatile columns."""
    rows = [json.loads(p.read_text()) for p in sorted(parts_dir.glob("*.json"))]
    df = pd.DataFrame(rows)
    cols = sorted(c for c in df.columns if c not in VOLATILE)
    return hashing.sha256_str(hashing.canonical_json(df.sort_values("key")[cols].to_dict(orient="records")))


def _parts(root: Path) -> Path:
    return root / "toy" / "_rows"


def test_gate_g5_kill_and_resume_equals_uninterrupted_run(tmp_path):
    clean_root, int_root = tmp_path / "clean", tmp_path / "interrupted"

    p = _start(clean_root, "clean")
    assert p.wait(timeout=180) == 0, p.stderr.read().decode()
    clean_hash = rows_hash(_parts(clean_root))
    assert len(list(_parts(clean_root).glob("*.json"))) == SMOKE_JOBS

    # interrupted run: kill hard once about half the jobs are stored
    p = _start(int_root, "first")
    deadline = time.time() + 120
    while time.time() < deadline and p.poll() is None:
        if len(list(_parts(int_root).glob("*.json"))) >= SMOKE_JOBS // 2:
            break
        time.sleep(0.02)
    if p.poll() is None:
        os.kill(p.pid, signal.SIGKILL)
    p.wait()
    assert p.returncode == -signal.SIGKILL, "the run finished before it could be killed"
    before = {f.name: f.read_bytes() for f in _parts(int_root).glob("*.json")}
    assert SMOKE_JOBS // 2 <= len(before) < SMOKE_JOBS

    # resume
    p = _start(int_root, "second")
    assert p.wait(timeout=180) == 0, p.stderr.read().decode()
    after_files = list(_parts(int_root).glob("*.json"))
    assert len(after_files) == SMOKE_JOBS                                   # no job repeated or lost
    for name, content in before.items():                                    # finished rows untouched
        assert (_parts(int_root) / name).read_bytes() == content

    record = json.loads((int_root / "_runs" / "second.json").read_text())
    stage = record["stages"][0]
    assert stage["resumed"] == len(before)
    assert stage["ran"] + stage["failed"] == SMOKE_JOBS - len(before)

    assert rows_hash(_parts(int_root)) == clean_hash
    df = pd.read_parquet(int_root / "toy" / "rows.parquet")
    assert df["key"].is_unique and len(df) == SMOKE_JOBS
    assert len(list((int_root / "toy" / "predictions").glob("*.parquet"))) == int((df["status"] == "ok").sum())
