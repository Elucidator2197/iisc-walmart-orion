"""Paths, constants and the disk guard of the dashboard. Imports nothing from the heavy parts of ew, so the app starts fast."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import List

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results"
REP = ROOT / "reports"
CACHE = RES / "dashboard"
FLOOR_GB = 22.0

ISSUES: List[str] = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power",
                     "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
SHORT: List[str] = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
K = len(ISSUES)

# validation Saturdays (train W22-W31, validation W32-W36); test W37-W41 and live W42-W43 are never read
SATURDAYS = [pd.Timestamp("2026-08-08") + pd.Timedelta(days=7 * k) for k in range(5)]
WEEK_OF = {s: 32 + k for k, s in enumerate(SATURDAYS)}
TRAIN_SATURDAYS = [pd.Timestamp("2026-05-30") + pd.Timedelta(days=7 * k) for k in range(10)]
TRAIN_FIRST = pd.Timestamp("2026-05-25")                      # alert day 0 of direct_daily_v1 (tier_alerts.pkl uses days since it)
STUDY_FIRST, STUDY_LAST = pd.Timestamp("2026-08-09"), pd.Timestamp("2026-09-06")    # ticket days of the alert measures (direct_daily_v1 U7)
END_VAL = pd.Timestamp("2026-09-07")                          # nothing resolved on or after it is read by the kg_v2 labels
BANDS = ["under 1 year", "1-2 years", "2-3 years", "3 years or more", "age unknown"]
AUTO_ISSUES = [4, 5]                                          # configs/alert_tiers.yaml: Disk space / storage, Driver reinstall (read again at build time)
TIER_NAMES = {"T": "Technician", "A": "Automatic fix", "W": "Watch list", "5": "Top 5% only"}


def free_gb() -> float:
    return shutil.disk_usage(ROOT).free / 1e9


def check_disk(what: str = "") -> float:
    f = free_gb()
    if f < FLOOR_GB:
        raise SystemExit(f"STOP: free disk {f:.1f} GB is under {FLOOR_GB:g} GB ({what})")
    return f


def mb(p: Path) -> float:
    return sum(x.stat().st_size for x in p.rglob("*") if x.is_file()) / 1e6 if p.is_dir() else p.stat().st_size / 1e6
