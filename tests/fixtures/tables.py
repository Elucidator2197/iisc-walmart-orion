"""Synthetic fold tables (train, valid) shaped like provider output, for candidate tests that need no store."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ew.cases import features as F


def synthetic_table(n: int, seed: int = 0, week: str = "2026-W20", signal: float = 1.5, pos: float = 0.2) -> pd.DataFrame:
    """n rows: 135 inputs where input 0 carries the signal, label, weight, week, ref_day, known_problem, ticket_opened."""
    rng = np.random.RandomState(seed)
    y = (rng.rand(n) < pos).astype(int)
    x = rng.randn(n, len(F.FEATURE_COLS))
    x[:, 0] += signal * y
    x[rng.rand(n, len(F.FEATURE_COLS)) < 0.02] = np.nan
    df = pd.DataFrame(x, columns=F.FEATURE_COLS)
    ref = pd.Timestamp("2026-08-01") + pd.to_timedelta(rng.randint(0, 28, n), unit="D")
    df["pc_key"] = [f"pc_{seed}_{i:06d}" for i in range(n)]
    df["ref_day"] = ref
    df["end_day"] = [F.to_day(r) - 3 for r in ref]
    df["label"] = y
    df["weight"] = np.where(y == 1, 1.0, 5.0)
    df["week"] = week
    df["known_problem"] = rng.rand(n) < 0.05
    df["ticket_opened"] = pd.NaT
    df.loc[y == 1, "ticket_opened"] = ref[y == 1] + pd.to_timedelta(rng.randint(0, 7, int(y.sum())), unit="D")
    df["part"] = "v6"
    df["ticket_key"] = ""
    df["coverage"] = 43
    return df


def fold_pair(n_train: int = 600, n_valid: int = 300, seed: int = 0):
    return synthetic_table(n_train, seed, "2026-W30"), synthetic_table(n_valid, seed + 1, "2026-W36")
