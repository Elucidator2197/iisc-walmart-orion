"""Constants, paths, log and disk guard of compare_v1. Sets EW_MIXED_CONTEST=mixed_v2 before anything of ew.mixed is imported."""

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

CONTEST = "compare_v1"
ISSUES: List[str] = list(FS.targets())
K = len(ISSUES)
SHORT = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
SEED = 0
FLOOR_GB = 20.0
N_SETTINGS = 8                    # the brief: 16, cut to 8 for every algorithm alike when the estimate is over 12 hours (it is: see docs/build_log/COMPARE_V1.md)
N_SETTINGS_BRIEF = 16
STAGES = [(0, 4), (4, 8)]         # settings 0-3 are run for every algorithm first, then 4-7 (the lists are nested: the first 4 are the first 4 of the 8)
TRAIN_WEEKS = (22, 31)
CAL_WEEKS = [28, 29, 30, 31]
END_VAL = pd.Timestamp("2026-09-07")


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
