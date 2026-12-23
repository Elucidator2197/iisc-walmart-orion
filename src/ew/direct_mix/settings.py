"""Constants, paths and the log of direct_mix_v1. Importing `redirect()` points the step-17 scoring code (ew.direct_daily) at this step's folders, so that nothing is written under results/direct_daily_v1/."""

from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct_daily import settings as DS

ISSUES = DS.ISSUES
K = DS.K
WINDOWS = DS.WINDOWS
FLOOR_GB = 22.0
TRAIN_FIRST = DS.TRAIN_FIRST                                       # 25 May 2026, alert day 0
CHOICE_FIRST = pd.Timestamp("2026-07-06")                          # Monday of W28
CHOICE_LAST = pd.Timestamp("2026-08-02")                           # Sunday of W31
CHOICE_AD0 = (CHOICE_FIRST - TRAIN_FIRST).days                     # 42
CHOICE_DAYS = pd.date_range(CHOICE_FIRST, CHOICE_LAST, freq="D")   # 28 days, 4 blocks of Monday to Sunday
CHOICE_T_FIRST, CHOICE_T_LAST = pd.Timestamp("2026-07-12"), pd.Timestamp("2026-08-02")      # tickets of the choice weeks: the Sunday after the first Saturday to the last Sunday (as 9 Aug - 6 Sep in step 17)
FOLD_OF_WEEK = {28: "oof4", 29: "oof4", 30: "oof5", 31: "oof5"}
X_GRID = (60, 70, 80, 90)
BUDGETS = ("1", "5")
SALT = "direct-mix-v1"


def root() -> Path:
    p = paths.get_results_dir("direct_mix_v1")
    p.mkdir(parents=True, exist_ok=True)
    return p


def sub(name: str) -> Path:
    p = root() / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def report_dir() -> Path:
    p = paths.get_reports_dir() / "direct_mix_v1"
    p.mkdir(parents=True, exist_ok=True)
    return p


def log_path() -> Path:
    return sub("logs") / "direct_mix_v1.log"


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


def redirect() -> None:
    """Make ew.direct_daily write its scores, spill files and log under results/direct_mix_v1/ and use this step's disk floor; only A4 is scored for the weekly Saturday models."""
    from ew.direct_daily import features as F
    from ew.direct_daily import score as SCR
    DS.log_path = log_path
    DS.check_disk = check_disk
    SCR.sdir = lambda: sub("scores")
    SCR.WEEKLY_SETS = {"A4": SCR.WEEKLY_SETS["A4"]}

    def connect():
        import duckdb
        tmp = sub("_tmp")
        con = duckdb.connect()
        con.execute(f"SET memory_limit='12GB'; SET threads=8; SET temp_directory='{tmp}'; SET max_temp_directory_size='4GB'; SET preserve_insertion_order=false")
        return con

    F.connect = connect


def block_of(j: int) -> tuple:
    return divmod(j, 7)


def is_saturday(d: pd.Timestamp) -> bool:
    return pd.Timestamp(d).weekday() == 5
