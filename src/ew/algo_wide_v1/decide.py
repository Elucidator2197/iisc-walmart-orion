"""The fixed decision rule, applied by the code at the end of a part: a challenger replaces the current choice only if (1) it beats it on the part's main measure by more than the noise band (range of the 5-seed
spread of the current choice), (2) the 95% interval of the paired difference (1,000 resamples of PCs) on the main measure is entirely above zero, and (3) on the guard measure its interval is not entirely
below zero. Several qualifying: the largest gain on B, then A (parts 1-2), or the largest gain on the main measure."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

MEAS = {"A": "h3", "B": "c1"}


def band(values: List[float]) -> float:
    return float(max(values) - min(values)) if len(values) > 1 else 0.0


def apply(rows: List[Dict[str, Any]], main: str, guard: Optional[str], noise_main: float, order_keys: List[str]) -> pd.DataFrame:
    """rows: one per challenger with {name, <m>_diff, <m>_lo, <m>_hi for m in (main, guard)}; returns the table with the three tests and the verdict."""
    out = []
    for r in rows:
        t1 = r[f"{main}_diff"] > noise_main
        t2 = r[f"{main}_lo"] > 0
        t3 = True if guard is None else (r[f"{guard}_hi"] >= 0)
        out.append({**r, "gain_over_noise_band": bool(t1), "interval_above_zero": bool(t2), "guard_not_below_zero": bool(t3), "qualifies": bool(t1 and t2 and t3)})
    df = pd.DataFrame(out)
    if len(df):
        q = df[df["qualifies"]]
        winner = None
        if len(q):
            winner = q.sort_values([f"{k}_diff" for k in order_keys], ascending=False).iloc[0]["name"]
        df["replaces_current"] = df["name"] == winner
    return df
