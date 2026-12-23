"""Constants, paths, log and disk guard of improve_v2 (step 22b, floor 22 GB). Sets EW_MIXED_CONTEST=mixed_v2 before anything of ew.mixed is imported."""

from __future__ import annotations

import os

os.environ.setdefault("EW_MIXED_CONTEST", "mixed_v2")

import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List

import pandas as pd

from ew.core import paths
from ew.frame_v3b import settings as FS

CONTEST = "improve_v2"
ISSUES: List[str] = list(FS.targets())
K = len(ISSUES)
SHORT = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]
SEED = 0
FLOOR_GB = 22.0
CAL_WEEKS = [28, 29, 30, 31]
SHARES = [0.25, 1.0, 5.0]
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


class Store:
    """Small resumable store: results/improve_v2/store/<parts>/<key>.json (a rerun skips what is saved)."""

    def __init__(self, *parts: str):
        self.dir = sub("store", *parts)

    def path(self, key: str) -> Path:
        return self.dir / f"{key}.json"

    def has(self, key: str) -> bool:
        return self.path(key).exists()

    def get(self, key: str) -> Dict[str, Any]:
        return json.loads(self.path(key).read_text())

    def put(self, key: str, obj: Dict[str, Any]) -> None:
        tmp = self.path(key).with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, default=float, indent=1))
        tmp.replace(self.path(key))
