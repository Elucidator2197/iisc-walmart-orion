"""Constants, paths, log and disk guard of the MIXED architecture (mixed_v1; mixed_v2 when the environment variable EW_MIXED_CONTEST=mixed_v2 is set)."""

from __future__ import annotations

import os
import shutil
import sys
import time
from datetime import timedelta
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
import yaml

from ew.core import paths
from ew.direct_daily import settings as DS
from ew.frame_v3b import settings as FS

CONTEST = os.environ.get("EW_MIXED_CONTEST", "mixed_v1")          # results/<contest>/, reports/<contest>/ and the experiment names <contest>_F1 ..
ISSUES: List[str] = list(FS.targets())
K = len(ISSUES)
SEED = 0
TRAIN_FIRST, TRAIN_LAST, VAL_FIRST, VAL_LAST = DS.TRAIN_FIRST, DS.TRAIN_LAST, DS.VAL_FIRST, DS.VAL_LAST      # 25 May, 2 Aug, 3 Aug, 6 Sep
N_AD = (VAL_LAST - TRAIN_FIRST).days + 1                                  # alert days 25 May .. 6 Sep = 105
VAL_AD0 = (VAL_FIRST - TRAIN_FIRST).days                                  # 70
GAP = 1                                                                   # the current reading is the one of the day before the alert day (window end of the frame)
OWN_DAYS = 28
READ_FIRST = TRAIN_FIRST - timedelta(days=GAP + OWN_DAYS)                 # first reading day needed: 26 Apr
READ_LAST = VAL_LAST - timedelta(days=GAP)                                # 5 Sep: nothing dated after 6 Sep is read
N_READ = (READ_LAST - READ_FIRST).days + 1
FLOOR_GB = 20.0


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


def families_config() -> dict:
    return yaml.safe_load((paths.get_root() / "configs" / "mixed_families.yaml").read_text(encoding="utf-8"))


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


def days(first: pd.Timestamp, last: pd.Timestamp) -> pd.DatetimeIndex:
    return pd.date_range(first, last, freq="D")


def ad_index(day) -> np.ndarray:
    """Alert-day index (days since 25 May) of dates."""
    return (pd.to_datetime(day) - TRAIN_FIRST).dt.days.to_numpy() if isinstance(day, pd.Series) else (pd.DatetimeIndex(day) - TRAIN_FIRST).days.to_numpy()
