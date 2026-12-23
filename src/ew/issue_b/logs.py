"""The log of the Issue B build: one line per step to results/_runs/logs/issue_b.log and to the screen; a stop writes the reason and exits with code 2."""

from __future__ import annotations

import shutil
import sys
import time

from ew.core import config, paths


def log_path():
    """results/_runs/logs/issue_b.log."""
    p = paths.get_runs_dir() / "logs" / "issue_b.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def log(msg: str) -> None:
    """Append a time-stamped line to the log and print it."""
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with log_path().open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def free_gb() -> float:
    """Free disk space of the results folder, GB."""
    return shutil.disk_usage(paths.get_results_dir()).free / 1e9


def check_disk(where: str = "") -> float:
    """Stop (exit 2, reason logged) when free disk is under the project's floor of 15 GB."""
    floor = 15.0
    g = free_gb()
    if g < floor:
        log(f"STOP: free disk {g:.1f} GB is under {floor:.0f} GB {where}")
        sys.exit(2)
    return g


def stop(reason: str) -> None:
    """Log a stop reason (a count that differs from the EDA, or a failure of unknown cause) and exit with code 2."""
    log("STOP: " + reason)
    sys.exit(2)


def project_floor() -> float:
    """The disk floor of configs/project.yaml (reported next to the 15 GB of the brief)."""
    return float(config.load_project_config()["disk_floor_gb"])
