"""Forward folds W36 to W39 with the purge, and the guard on the locked test and live check (PLAN 2.6, 2.9 test 7).

Every model trains only on weeks before the week it is scored on. A Saturday-design row whose label window
reaches the validation Monday is purged from that fold's training. The locked test (W40-W41) and the live check
(W42-W43) cannot be read until the freeze marker file exists: the loaders raise otherwise.
Settings: configs/frame.yaml (folds). Ported from the fold logic of _archive/scripts/p11g_frame.py (run, build).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, Iterable, List, Tuple

import numpy as np
import pandas as pd

from ew.core import config, paths

_FOLDS = config.load_section("frame")["folds"]


class LockedWeeksError(RuntimeError):
    """Raised when code asks for locked-test or live-check data before the freeze marker exists."""


def validation_weeks() -> List[str]:
    return list(_FOLDS["validation_weeks"])


def locked_weeks() -> List[str]:
    return list(_FOLDS["locked_test_weeks"]) + list(_FOLDS["live_check_weeks"])


def frozen() -> bool:
    """True once data/cases/freeze.marker exists."""
    return paths.get_freeze_marker().is_file()


def assert_readable(weeks: Iterable[str]) -> None:
    """Raise LockedWeeksError if any week is locked and the freeze marker does not exist."""
    bad = sorted(set(weeks) & set(locked_weeks()))
    if bad and not frozen():
        raise LockedWeeksError(
            f"week(s) {', '.join(bad)} are the locked test or live check and stay unreadable until "
            f"{paths.get_freeze_marker().name} exists")


def readable_files(files: Iterable) -> list:
    """The week files (named <year>-W<nn>.parquet) a tool may read the contents of: those of the locked test and live check are left out until the freeze marker exists. Reading only a file's
    footer (its row count) does not need this."""
    from pathlib import Path
    if frozen():
        return list(files)
    locked = set(locked_weeks())
    return [f for f in files if Path(str(f)).stem not in locked]


def assert_day_readable(last_day: pd.Timestamp) -> None:
    """Raise if a reading day falls in a locked week (the first locked day is Monday of the first locked week)."""
    first_locked = pd.Timestamp(date.fromisocalendar(2026, int(locked_weeks()[0][-2:]), 1))
    if pd.Timestamp(last_day) >= first_locked and not frozen():
        raise LockedWeeksError(f"day {pd.Timestamp(last_day).date()} is in a locked week; no freeze marker")


def monday_of(week: str) -> pd.Timestamp:
    return pd.Timestamp(date.fromisocalendar(int(week[:4]), int(week[-2:]), 1))


def fold_masks(frame: pd.DataFrame, validate: str) -> Tuple[np.ndarray, np.ndarray]:
    """(train mask, validation mask) of one fold: train = earlier weeks minus the purged rows; validate = that week."""
    wk = frame["week"].to_numpy()
    train = wk < validate
    col = f"purge_{validate}"
    if col in frame:
        train &= ~frame[col].fillna(False).to_numpy(bool)
    return train, wk == validate


def fold_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Rows and cases in train and validation for every fold, plus the purged rows."""
    out = []
    for v in validation_weeks():
        tr, va = fold_masks(frame, v)
        purged = int(frame[f"purge_{v}"].sum()) if f"purge_{v}" in frame else 0
        out.append({"fold": v, "train_rows": int(tr.sum()), "train_cases": int(frame.loc[tr, "label"].sum()),
                    "valid_rows": int(va.sum()), "valid_cases": int(frame.loc[va, "label"].sum()),
                    "purged_rows": purged})
    return pd.DataFrame(out)


def purged_by_week(frame: pd.DataFrame, validate: str) -> Dict[str, int]:
    """Rows purged from a fold's training, per week."""
    col = f"purge_{validate}"
    if col not in frame:
        return {}
    return {k: int(v) for k, v in frame[frame[col]].groupby("week").size().items()}


def write_folds_json(frame: pd.DataFrame, path) -> Dict[str, Any]:
    """Save folds.json: validation weeks, sizes, purge counts per week."""
    import json
    rec = {"folds": fold_table(frame).to_dict(orient="records"),
           "purged_by_week": {v: purged_by_week(frame, v) for v in validation_weeks()},
           "locked_test_weeks": list(_FOLDS["locked_test_weeks"]), "live_check_weeks": list(_FOLDS["live_check_weeks"])}
    path.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec
