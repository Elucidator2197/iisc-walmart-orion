"""Tables built from saved results only (skeleton; AG8 finishes it).

Every function reads results/<contest>/rows.parquet (through ew.core.paths) and returns a DataFrame; no number is
typed by hand, nothing is computed from anything but saved rows. Settings: none.
"""

from __future__ import annotations

import json
from typing import Optional

import pandas as pd

from ew.core import paths


def load_rows(contest: str) -> pd.DataFrame:
    """All stored rows of a contest (empty frame if the contest has not run)."""
    p = paths.get_rows_path(contest)
    return pd.read_parquet(p) if p.is_file() else pd.DataFrame()


def metric_by_setting(contest: str, metric: str = "roc_auc", scale: Optional[str] = "full") -> pd.DataFrame:
    """Mean of one metric over folds (and seeds) for every candidate and setting of a contest."""
    df = load_rows(contest)
    if df.empty:
        return df
    df = df[df["status"] == "ok"]
    if scale:
        df = df[df["scale"] == scale]
    df = df.assign(value=df["metrics_json"].map(lambda m: json.loads(m).get(metric)),
                   setting=df["params_json"].map(lambda p: json.dumps(json.loads(p)["setting"], sort_keys=True)))
    return df.groupby(["candidate", "setting"], as_index=False).agg(mean=("value", "mean"), folds=("fold", "nunique"),
                                                                   seeds=("seed", "nunique")).sort_values("mean", ascending=False)


def winner(contest: str, scale: str = "full") -> dict:
    """The saved winner file of a contest, or {} if there is none."""
    p = paths.get_winner_path(contest, scale)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
