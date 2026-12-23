"""Symptoms of a case or an alerted PC (PLAN 9.4).

Each of the 15 readings gives two symptoms: its level (the window's mean) and its trend (the window's slope), 30 symptom types in all, named
`<reading>:level` and `<reading>:trend`. A symptom is ON when the PC is worse than the healthy cut-off: above the healthy `percentile`th percentile for
most readings, below the (100 - percentile)th for the two where low is bad (performance score, free disk). The cut-offs come only from healthy rows of
the training weeks (cutoffs()); symptom_flags() applies them to any rows. Percentiles tried: 80, 90, 95. Settings: the `kg` block of configs/contests/kg.yaml.
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd

from ew.cases import features as F

KINDS = {"level": "mean", "trend": "slope"}


def symptom_names() -> List[str]:
    return [f"{m}:{k}" for m in F.METRICS for k in KINDS]


def column_of(symptom: str) -> str:
    m, k = symptom.split(":")
    return f"{m}_{KINDS[k]}"


def cutoffs(healthy: pd.DataFrame, percentile: float) -> Dict[str, float]:
    """Healthy cut-off of every symptom: the percentile (or 100 - percentile for readings where low is bad) of the healthy training rows."""
    out = {}
    for s in symptom_names():
        col = healthy[column_of(s)].to_numpy(dtype=float)
        low_bad = s.split(":")[0] in F.BAD_LOW
        out[s] = float(np.nanpercentile(col, 100.0 - percentile if low_bad else percentile)) if np.isfinite(col).any() else float("nan")
    return out


def symptom_flags(rows: pd.DataFrame, cuts: Dict[str, float]) -> pd.DataFrame:
    """Boolean table [rows x 30]: True where the reading is worse than the cut-off (NaN counts as not on)."""
    flags = {}
    for s in symptom_names():
        x = rows[column_of(s)].to_numpy(dtype=float)
        cut = cuts[s]
        low_bad = s.split(":")[0] in F.BAD_LOW
        with np.errstate(invalid="ignore"):
            flags[s] = (x < cut) if low_bad else (x > cut)
        flags[s] = np.where(np.isnan(x) | np.isnan(cut), False, flags[s])
    return pd.DataFrame(flags, index=rows.index)


def on_sets(flags: pd.DataFrame) -> List[frozenset]:
    """The set of symptoms that are on, for every row."""
    names = np.array(flags.columns)
    return [frozenset(names[r]) for r in flags.to_numpy(dtype=bool)]
