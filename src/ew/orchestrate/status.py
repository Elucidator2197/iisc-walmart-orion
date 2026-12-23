"""`make status`: where the run is. Reads results/_progress.json (per contest), the stored rows (done, failed, skipped, trimmed per contest), results/_status.json
(the job in progress) and the free disk, and estimates the finish from the mean seconds of the ok rows and the jobs still expected (for the contests whose
settings are known from the YAML). Nothing here starts a job.
"""

from __future__ import annotations

import json
import shutil
import time
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.core import config, paths
from ew.orchestrate import audit, progress


# the subcommands of `python -m ew` that run jobs: while one of them is alive, a "running" status is true
JOB_COMMANDS = ("run", "plan", "smoke", "screen", "round0", "round1", "round2", "round3", "round4", "rounds")


def live_runs() -> List[int]:
    """Process ids of the job-running `ew` commands alive now (this process excluded)."""
    import os
    import psutil
    me, out = os.getpid(), []
    for p in psutil.process_iter(["pid", "cmdline"]):
        try:
            c = p.info["cmdline"] or []
        except Exception:
            continue
        if p.info["pid"] == me or "-m" not in c:
            continue
        i = c.index("-m")
        if c[i + 1:i + 2] == ["ew"] and c[i + 2:i + 3] and c[i + 2] in JOB_COMMANDS:
            out.append(int(p.info["pid"]))
    return out


def effective_job(current: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The status record as it is true now: a record that says "running" while no run is alive was written by a run that was killed or crashed (the plan run stopped on
    26 Oct 2026 left "running" behind); it is shown as stopped, with the time of its last update."""
    if current and current.get("status") == "running" and not live_runs():
        return {**current, "status": "stopped", "reason": f"killed or crashed: the last update was {current.get('updated_at')} and no run is alive"}
    return current


def free_gb() -> float:
    return shutil.disk_usage(str(paths.get_root())).free / 1e9


def collect(names: Optional[List[str]] = None) -> Dict[str, Any]:
    order = [{"contest": n} for n in names] if names else config.load_project_config()["run_order"]
    prog = progress.read()
    sp = paths.get_status_path()
    current = effective_job(json.loads(sp.read_text(encoding="utf-8")) if sp.is_file() else None)
    out: Dict[str, Any] = {"contests": {}, "current_job": current, "free_gb": round(free_gb(), 1), "floor_gb": config.load_project_config()["disk_floor_gb"]}
    remaining_s = 0.0
    for e in order:
        name = e["contest"]
        p = prog.get(name, {})
        tier = int(p.get("tier", 1))
        state = p.get("state", "waiting")
        if state == "running" and current and current.get("status") == "stopped" and current.get("contest") == name:
            state = "stopped"
        rec: Dict[str, Any] = {"state": state, "mode": p.get("mode"), "tier": tier, "seconds": p.get("seconds")}
        if paths.get_results_dir(name).is_dir() and paths.get_rows_path(name).parent.is_dir():
            rows = audit.stored_rows(name)
            latest = audit.latest_status(rows) if len(rows) else {}
            expected = audit.expected_keys(name, tier, rows) if len(rows) else {}
            cur = {k: v for k, v in latest.items() if expected is None or k in expected.get(v["scale"], set())}      # jobs of the current plan, newest row each
            c = pd.Series([v["status"] for v in cur.values()], dtype=object).value_counts().to_dict() if cur else {}
            rec.update({"rows": int(len(rows)), "ok": int(c.get("ok", 0)), "failed": int(c.get("failed", 0)), "skipped": int(c.get("skipped", 0)),
                        "trimmed": int(c.get("trimmed", 0))})
            total = sum(len(v) for v in expected.values()) if expected else 0
            rec["expected"] = total or None
            if total and len(rows):
                mean_s = float(rows[rows["status"] == "ok"]["seconds"].mean())
                mean_s = 0.0 if mean_s != mean_s else mean_s
                remaining_s += max(0, total - len(cur)) * mean_s
        out["contests"][name] = rec
    out["estimated_remaining_hours"] = round(remaining_s / 3600.0, 2)
    out["estimated_finish"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(time.time() + remaining_s)) if remaining_s else None
    return out


def render(rec: Dict[str, Any]) -> str:
    lines = [f"free disk {rec['free_gb']} GB (the run stops below {rec['floor_gb']} GB)"]
    cj = rec["current_job"]
    if cj:
        lines.append(f"current: {cj.get('contest')} {cj.get('scale')} stage {cj.get('stage')} job {cj.get('current_job')}/{cj.get('total_jobs')} [{cj.get('status')}]"
                     + (f" - {cj['reason']}" if cj.get("reason") else ""))
    lines.append(f"{'contest':18s} {'state':8s} {'done':>6s} {'total':>6s} {'failed':>6s} {'skipped':>7s} {'trimmed':>7s}")
    for name, r in rec["contests"].items():
        lines.append(f"{name:18s} {r['state']:8s} {r.get('ok', 0):6d} {str(r.get('expected') or '-'):>6s} {r.get('failed', 0):6d} {r.get('skipped', 0):7d} {r.get('trimmed', 0):7d}")
    lines.append(f"estimated remaining: {rec['estimated_remaining_hours']} h" + (f", finish about {rec['estimated_finish']}" if rec["estimated_finish"] else ""))
    return "\n".join(lines)
