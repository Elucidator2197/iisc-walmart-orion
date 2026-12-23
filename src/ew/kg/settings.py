"""Constants, paths, log and disk guard of kg_v1."""

from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path
from typing import List

import pandas as pd

from ew.core import paths
from ew.frame_v3b import settings as FS

CONTEST = "kg_v1"
ISSUES: List[str] = list(FS.targets())
K = len(ISSUES)
SEED = 0
FLOOR_GB = 20.0
END_VAL = pd.Timestamp("2026-09-07")                  # first day after the validation weeks: nothing resolved on or after it is read
TRAIN_WEEKS = (22, 31)
VAL_WEEKS = (32, 36)
VAL_SATURDAYS = [pd.Timestamp("2026-08-08") + pd.Timedelta(days=7 * k) for k in range(5)]        # alert days of the validation Saturdays W32-W36
SHORT = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]


def root() -> Path:
    p = paths.get_results_dir(CONTEST)
    p.mkdir(parents=True, exist_ok=True)
    return p


def sub(name: str) -> Path:
    p = root() / name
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
