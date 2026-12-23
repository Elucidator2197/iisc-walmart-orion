"""Constants, paths, log and disk guard of link_v2. Sets EW_MIXED_CONTEST=mixed_v2 before anything of ew.mixed is imported."""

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

CONTEST = "link_v2"
ISSUES: List[str] = list(FS.targets())
K = len(ISSUES)
SHORT = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
SEED = 0
FLOOR_GB = 20.0
MAP_FIRST = pd.Timestamp("2026-01-31")               # first and last day of the user map (job F)
MAP_LAST = pd.Timestamp("2026-10-27")
ACCURACY_BAR = 0.85
BLOCKS = {"train": (22, 31), "validation": (32, 36)}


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


def saturday_of(day: pd.Series) -> pd.Series:
    """The Saturday on or before each day (the start of the ticket window S .. S+7)."""
    d = pd.to_datetime(day).dt.normalize()
    return d - pd.to_timedelta((d.dt.weekday - 5) % 7, unit="D")


def week_of_saturday(sat: pd.Series) -> pd.Series:
    return pd.to_datetime(sat).dt.isocalendar().week.astype(int)


def block_of_week(w: int) -> str:
    for n, (a, b) in BLOCKS.items():
        if a <= w <= b:
            return n
    return "other"
