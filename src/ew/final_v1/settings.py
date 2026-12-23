"""Constants, paths, log and disk guard of final_v1 (free disk floor 5 GB)."""

from __future__ import annotations

import shutil
import sys
import time
from datetime import date
from pathlib import Path
from typing import List

import pandas as pd

from ew.core import paths

CONTEST = "final_v1"
K = 8
SPAN = 43
MIN_DAYS = 7
MIN_FREE_GB = 5.0


def sat_of_week(w: int) -> pd.Timestamp:
    return pd.Timestamp(date.fromisocalendar(2026, w, 6))


VALIDATION: List[pd.Timestamp] = [sat_of_week(w) for w in range(32, 37)]
TEST: List[pd.Timestamp] = [sat_of_week(w) for w in range(37, 42)]        # 12, 19, 26 Sep, 3, 10 Oct
LIVE_NOT_SCORED = (42, 43)


def root() -> Path:
    p = paths.get_results_dir(CONTEST)
    p.mkdir(parents=True, exist_ok=True)
    return p


def sub(*a: str) -> Path:
    p = root().joinpath(*a)
    p.mkdir(parents=True, exist_ok=True)
    return p


def report_dir() -> Path:
    p = paths.get_reports_dir() / CONTEST
    p.mkdir(parents=True, exist_ok=True)
    return p


def log(msg: str) -> None:
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    p = paths.get_runs_dir() / "logs" / f"{CONTEST}.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def free_gb() -> float:
    return shutil.disk_usage(paths.get_results_dir()).free / 1e9


def check_disk(where: str = "") -> float:
    g = free_gb()
    if g < MIN_FREE_GB:
        log(f"STOP: free disk {g:.1f} GB is under {MIN_FREE_GB:.0f} GB {where}")
        sys.exit(2)
    return g
