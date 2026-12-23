"""Fix method 4: mined patterns (plan 9.5, 9.7).

The alerted PC's symptoms (at the setting's percentile) are matched against the patterns mined from the training PCs (support at least `min_support`).
The matched patterns are ranked by the setting's score (lift, lift x log support, or the Wilson bound of the ticket rate); the best one gives the usual fix
(its fix distribution is the class score), the second best a tiny extra, and the training class frequencies break the rest. A PC with no matched pattern gets
the training frequencies (the reference's answer).
"""

from __future__ import annotations

from typing import Tuple

import json
import numpy as np
import pandas as pd

from ew.explain.kg import patterns as PT
from ew.explain.kg.context import KGData


def _dist(row, classes) -> np.ndarray:
    d = json.loads(row.fix_counts) if row.fix_counts else {}
    v = np.array([d.get(c, 0) for c in classes], dtype=float)
    return v / v.sum() if v.sum() else v


def scores(ctx: KGData, percentile: int, min_support: int, scoring: str) -> Tuple[np.ndarray, np.ndarray]:
    """(class scores [n, c], the score of the best matched pattern [n], NaN where none matched)."""
    pats = ctx.patterns(percentile, min_support)
    pats = pats[pats["cases"] > 0]
    sym = ctx.sym_valid(percentile)
    prior = ctx.prior()
    out = np.tile(prior * 1e-6, (len(sym), 1))
    best = np.full(len(sym), np.nan)
    for i, on in enumerate(sym):
        m = PT.matched(pats, on)
        if m.empty:
            out[i] = prior
            continue
        m = m.sort_values([scoring, "support"], ascending=False)
        rows = list(m.head(2).itertuples())
        out[i] = _dist(rows[0], ctx.classes) + (1e-3 * _dist(rows[1], ctx.classes) if len(rows) > 1 else 0.0) + 1e-6 * prior
        best[i] = float(getattr(rows[0], scoring))
    return out, best
