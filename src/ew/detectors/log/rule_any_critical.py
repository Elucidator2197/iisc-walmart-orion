"""Simple rule (reference): any Critical event in the 7-day window. Score = 1 if the PC had a Critical-level event, else 0. No fitting.

Rows with no log data score NaN. For Macs (no system event levels) the rule is not defined and every row scores NaN.
"""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.counts import count_matrix


class AnyCriticalRule(Detector):
    name = "simple_rule_any_critical"

    def fit(self, views: RowViews, seed: int):
        return self

    def score(self, views: RowViews) -> np.ndarray:
        c, has = views.cached("critical", lambda t: _critical(t, views.cfg))
        return np.where(has, c, np.nan)


def _critical(table, cfg):
    counts, has = count_matrix(table, cfg)
    col = cfg["critical_column"]
    if col not in counts.columns:
        return np.full(len(table), np.nan), np.zeros(len(table), bool)
    return (counts[col].fillna(0).to_numpy(dtype=float) > 0).astype(float), has
