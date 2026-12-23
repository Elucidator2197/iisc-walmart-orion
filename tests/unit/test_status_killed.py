"""ROUNDS step 0c: `ew status` shows a run that was killed as stopped, not running (the killed plan run of 26 Oct 2026 left "running" in results/_status.json)."""

from __future__ import annotations

from ew.orchestrate import status

RUNNING = {"contest": "a_plus_b", "run_id": "x", "scale": "full", "stage": 0, "status": "running", "reason": None, "current_job": 12, "total_jobs": 26,
           "last_key": "k", "updated_at": "2026-10-26T20:38:27"}


def test_a_running_record_with_no_live_run_is_shown_as_stopped(monkeypatch):
    monkeypatch.setattr(status, "live_runs", lambda: [])
    out = status.effective_job(dict(RUNNING))
    assert out["status"] == "stopped" and "2026-10-26T20:38:27" in out["reason"] and RUNNING["status"] == "running"


def test_a_running_record_with_a_live_run_stays_running(monkeypatch):
    monkeypatch.setattr(status, "live_runs", lambda: [123])
    assert status.effective_job(dict(RUNNING))["status"] == "running"


def test_other_states_and_no_record_are_left_alone(monkeypatch):
    monkeypatch.setattr(status, "live_runs", lambda: [])
    assert status.effective_job({**RUNNING, "status": "completed"})["status"] == "completed"
    assert status.effective_job({**RUNNING, "status": "idle"})["status"] == "idle"
    assert status.effective_job(None) is None


def test_live_runs_finds_only_job_commands_of_ew(monkeypatch):
    class P:
        def __init__(self, pid, cmd):
            self.info = {"pid": pid, "cmdline": cmd}
    procs = [P(1, ["python", "-m", "ew", "plan", "--only", "gap"]), P(2, ["python", "-m", "ew", "status"]), P(3, ["python", "-m", "pytest"]),
             P(4, ["caffeinate", "-i", ".venv/bin/python", "-m", "ew", "run", "--tier", "1"]), P(5, ["python", "-m", "ew", "round1"])]
    import psutil
    monkeypatch.setattr(psutil, "process_iter", lambda attrs=None: iter(procs))
    assert status.live_runs() == [1, 4, 5]
