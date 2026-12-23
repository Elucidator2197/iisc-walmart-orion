"""Metric detector: CUSUM per PC on the daily values of the window (PLAN 5.1).

Each reading's daily series is standardised by the row's OWN first `base_days` days (7 or 14), made positive in the worse direction, and a
one-sided CUSUM S_t = max(0, S_(t-1) + z_t - k) runs on the remaining days; a reading alarms when S_t exceeds h. Score = the number of
readings that alarm + 1 / (1 + days since the latest alarm) (0 if none). k in {0.25, 0.5, 1.0}, h in {3, 4, 5}. The window is the
43 daily values ending 3 days before the reference day. A reading missing for the whole window follows rule C6 (donor series).
Ported from _archive/research/rq2_fusion/metric_anomaly.py (cusum_scores).
"""

from __future__ import annotations

import numpy as np

from ew.detectors.base import DailySeries, Detector, RowViews, standardise_by_base


def cusum_score(series: np.ndarray, base_days: int, k: float, h: float) -> np.ndarray:
    """series: [n, days, readings] already positive-when-worse. Returns one score per row."""
    mu, sd = standardise_by_base(series, base_days)
    z = (series[:, base_days:, :] - mu[:, None, :]) / sd[:, None, :]
    n, t, r = z.shape
    s = np.zeros((n, r))
    alarm = np.zeros((n, r), dtype=bool)
    last = np.full(n, -1)
    for i in range(t):
        s = np.maximum(0.0, s + z[:, i, :] - k)
        hit = s > h
        last = np.where(hit.any(axis=1), i, last)
        alarm |= hit
    recency = np.where(last >= 0, 1.0 / (1.0 + (t - 1 - last)), 0.0)
    return alarm.sum(axis=1) + recency


class CUSUMDetector(Detector):
    name = "cusum"

    def fit(self, views: RowViews, seed: int):
        self.span = int(views.cfg["span"])
        self.series = DailySeries().fit(views, self.span)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        s = self.series.transform(views, self.span)
        return cusum_score(s, int(self.params["base_days"]), float(self.params["k"]), float(self.params["h"]))
