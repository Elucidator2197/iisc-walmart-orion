"""Constants, paths, log and disk guard of algo_wide_v1. EW_MIXED_CONTEST=mixed_v2 is set before anything of ew.mixed is imported."""

from __future__ import annotations

import os

os.environ.setdefault("EW_MIXED_CONTEST", "mixed_v2")

import shutil
import sys
import time
from pathlib import Path
from typing import List

import pandas as pd

from ew.core import paths
from ew.frame_v3b import settings as FS

CONTEST = "algo_wide_v1"
ISSUES: List[str] = list(FS.targets())
K = len(ISSUES)
SHORT = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
SEED = 0
FLOOR_GB = 5.0                        # lowered from 12 to 5 GB by the owner on 4 Nov 2026
WORKERS = int(os.environ.get("AW_WORKERS", "11"))      # raised from 4 to 11 by the owner on 4 Nov 2026; `bench` picks the number that finishes soonest
N_SETTINGS = 15                      # owner's cut of 4 Nov 2026 (brief: 60): 15 settings per family, 8 for CatBoost and logistic regression
SCREEN_FOLDS = (1, 3)               # 2 of the 5 folds (weeks 24-25 and 28-29)
CAL_WEEKS = [28, 29, 30, 31]
TRAIN_WEEKS = (22, 31)
A4_GROUPS = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]
L3_TOTALS = (0.25, 1.0, 5.0)
SMOKE = os.environ.get("AW_SMOKE") == "1"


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
