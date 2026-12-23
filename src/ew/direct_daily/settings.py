"""Constants, paths and the log of direct_daily_v1."""

from __future__ import annotations

import shutil
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.frame_v3b import settings as FS

WINDOWS = (1, 3, 7)
SPAN = 43
MIN_DAYS = 7
TRAIN_FIRST = pd.Timestamp(date.fromisocalendar(2026, 22, 1))        # Monday of W22 (25 May)
TRAIN_LAST = pd.Timestamp(date.fromisocalendar(2026, 31, 7))         # Sunday of W31 (2 Aug)
VAL_FIRST = pd.Timestamp(date.fromisocalendar(2026, 32, 1))          # Monday of W32 (3 Aug)
VAL_LAST = pd.Timestamp(date.fromisocalendar(2026, 36, 7))           # Sunday of W36 (6 Sep); nothing dated after it is ever read
OOF_FOLDS = {"oof1": [22, 23], "oof2": [24, 25], "oof3": [26, 27], "oof4": [28, 29], "oof5": [30, 31]}
SALT = "direct-daily-v1-sample"
ISSUES: List[str] = list(FS.targets())
K = len(ISSUES)
SEED = 0
HEALTHY_PER_CASE = 5            # the brief says 20; see DIRECT_DAILY_V1.md (rows would be about four times as many for no information gain: consecutive days of one case are near copies)


def root() -> Path:
    p = paths.get_results_dir("direct_daily_v1")
    p.mkdir(parents=True, exist_ok=True)
    return p


def sub(name: str) -> Path:
    p = root() / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def report_dir() -> Path:
    p = paths.get_reports_dir() / "direct_daily_v1"
    p.mkdir(parents=True, exist_ok=True)
    return p


def days(first: pd.Timestamp, last: pd.Timestamp) -> pd.DatetimeIndex:
    return pd.date_range(first, last, freq="D")


def log_path() -> Path:
    p = paths.get_runs_dir() / "logs" / "direct_daily_v1.log"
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
    if g < 20.0:
        log(f"STOP: free disk {g:.1f} GB is under 20 GB {where}")
        sys.exit(2)
    return g


def week_of(d: pd.Series) -> np.ndarray:
    return pd.DatetimeIndex(d).isocalendar().week.to_numpy().astype(int)
