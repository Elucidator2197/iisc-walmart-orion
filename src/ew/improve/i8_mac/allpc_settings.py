"""Constants, paths, log and disk guard of allpc_v1 (step 22d: one model and one list for all PCs, floor 22 GB). The Mac-step constants of settings.py are reused."""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

from ew.core import paths
from ew.improve.i8_mac.settings import CAL_WEEKS, FLOOR_GB, ISSUES, K, SEED, SHORT, TICKET_CUTOFF  # noqa: F401

CONTEST = "allpc_v1"


def root() -> Path:
    p = paths.get_results_dir(CONTEST)
    p.mkdir(parents=True, exist_ok=True)
    return p


def sub(*names: str) -> Path:
    p = root().joinpath(*names)
    p.mkdir(parents=True, exist_ok=True)
    return p


def report_dir() -> Path:
    p = paths.get_reports_dir() / CONTEST
    p.mkdir(parents=True, exist_ok=True)
    return p


def log_path() -> Path:
    p = paths.get_runs_dir() / "logs" / f"{CONTEST}.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def log(msg: str) -> None:
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with log_path().open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def free_gb() -> float:
    return shutil.disk_usage(paths.get_results_dir()).free / 1e9


def check_disk(where: str = "") -> float:
    g = free_gb()
    if g < FLOOR_GB:
        log(f"STOP: free disk {g:.1f} GB is under {FLOOR_GB:.0f} GB {where}")
        sys.exit(2)
    return g
