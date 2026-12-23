"""Settings and paths of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits) (configs/contests/frame_v3b.yaml `frame_variant`, read once) and the small helpers every module shares."""

from __future__ import annotations

import hashlib
import shutil
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from ew.core import config, paths

SPAN = 43                      # input window length in days
ARMS = ["A1", "A2", "A3", "A4", "A3_noNEW", "A3_noPRES", "A4_noPRES"]
GROUPS = {"A1": ["PROFILE"], "A2": ["HISTORY"], "A3": ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE"], "A4": ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"],
          "A3_noNEW": ["CORE", "EVENTS", "PROFILE"], "A3_noPRES": ["CORE", "EVENTS", "NEW", "PROFILE"], "A4_noPRES": ["CORE", "EVENTS", "NEW", "PROFILE", "HISTORY"]}
STATIC_GROUPS = ("PROFILE", "HISTORY", "PRESENCE")           # the same file for both scalings
ARM_TITLE = {"A1": "A1 profile only", "A2": "A2 history only", "A3": "A3 readings (core+events+new) + profile", "A4": "A4 = A3 + history", "A3_noNEW": "A3 without NEW (round-1 inputs + profile)",
             "A3_noPRES": "A3 without the PRESENCE flags", "A4_noPRES": "A4 without the PRESENCE flags"}
LAST_READ_DAY = pd.Timestamp("2026-09-06")      # last day of W36: no reading dated after it is ever read
LAST_READ_WEEK = 36                              # last ISO week of the files that are opened (final_v1 raises both, see ew.final_v1.lift)
_CFG: Dict[str, Any] = {}


def cfg() -> Dict[str, Any]:
    """The whole contest YAML of frame_v3b (read once)."""
    if not _CFG:
        _CFG.update(config.load_contest_config("frame_v3b"))
    return _CFG


def fv() -> Dict[str, Any]:
    """The `frame_variant` section."""
    return cfg()["frame_variant"]


def targets() -> List[str]:
    return list(cfg()["tickets"]["target_issues"])


def result_dir() -> Path:
    p = paths.get_results_dir("frame_v3b")
    p.mkdir(parents=True, exist_ok=True)
    return p


def frame_dir() -> Path:
    p = result_dir() / "frame"
    p.mkdir(parents=True, exist_ok=True)
    return p


def report_dir() -> Path:
    p = paths.get_reports_dir() / "frame_v3b"
    p.mkdir(parents=True, exist_ok=True)
    return p


def build_log_dir() -> Path:
    return paths.get_build_log_dir()


def ref_day(week: int) -> pd.Timestamp:
    """Saturday of ISO week `week` of 2026."""
    return pd.Timestamp(date.fromisocalendar(2026, week, 6))


def week_label(week: int) -> str:
    return f"2026-W{week:02d}"


def block_of(week: int) -> str:
    for name, (a, b) in fv()["blocks"].items():
        if a <= week <= b:
            return name
    raise ValueError(f"week {week} is in no block")


def weeks(block: str) -> List[int]:
    a, b = fv()["blocks"][block]
    return list(range(a, b + 1))


def window(S: pd.Timestamp, gap: int):
    """(first day, last day) of the 43-day input window of the Saturday S for a gap in days (gap 1 = the window ends the day before S)."""
    end = S - timedelta(days=int(gap))
    return end - timedelta(days=SPAN - 1), end


def salted_u(pc: str, salt: str) -> float:
    return int(hashlib.md5(f"{salt}|{pc}".encode("utf-8")).hexdigest()[:8], 16) / 2 ** 32


def population_path() -> Path:
    return paths.get_root() / cfg()["population"]["path"]


def load_population() -> pd.DataFrame:
    return pd.read_parquet(population_path())


# ------------------------------------------------------------------------------------------------ log and disk
def log_path() -> Path:
    p = paths.get_runs_dir() / "logs" / "frame_v3b.log"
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
    """Stop (exit 2) when free disk is under the 20 GB of the round-2 brief."""
    g = free_gb()
    if g < float(fv().get("disk_floor_gb", 20.0)):
        log(f"STOP: free disk {g:.1f} GB is under {fv().get('disk_floor_gb', 20.0)} GB {where}")
        sys.exit(2)
    return g


def stop(reason: str) -> None:
    log("STOP: " + reason)
    sys.exit(2)
