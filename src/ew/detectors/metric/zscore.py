"""Metric detector: own-normal robust z-score on the daily values of the window (PLAN 5.1).

Days 8 to 43 are compared with the row's OWN days 1 to 7: robust z = (x - median_base) / (1.4826 * MAD_base) in the worse direction
(the scale has a floor of 0.1 * |median| + 0.001). For each reading the number of days 8 to 43 with z above the threshold k (2, 3 or 4)
is counted; the readings are combined by the maximum or by the mean of the three largest counts. A reading missing for the whole window
follows rule C6. The plan gives no formula for turning the threshold into a score: this count is the choice of AG5 (OPEN_QUESTIONS).
"""

from __future__ import annotations

import numpy as np

from ew.detectors.base import DailySeries, Detector, RowViews

BASE_DAYS = 7
MAD_SCALE = 1.4826


def zscore_score(series: np.ndarray, k: float, combine: str, base_days: int = BASE_DAYS) -> np.ndarray:
    base = series[:, :base_days, :]
    med = np.median(base, axis=1)
    mad = MAD_SCALE * np.median(np.abs(base - med[:, None, :]), axis=1)
    scale = np.maximum(mad, 0.1 * np.abs(med) + 1e-3)
    z = (series[:, base_days:, :] - med[:, None, :]) / scale[:, None, :]
    counts = (z > k).sum(axis=1).astype(float)                      # [n, readings]
    if combine == "max":
        return counts.max(axis=1)
    if combine == "mean_top3":
        return np.sort(counts, axis=1)[:, -3:].mean(axis=1)
    if combine == "mean_top5":                                      # EXTENDED_GRIDS
        return np.sort(counts, axis=1)[:, -5:].mean(axis=1)
    if combine == "mean":
        return counts.mean(axis=1)
    if combine == "median":
        return np.median(counts, axis=1)
    raise ValueError(f"unknown combine '{combine}'")


class ZScoreDetector(Detector):
    name = "zscore"

    def fit(self, views: RowViews, seed: int):
        self.span = int(views.cfg["span"])
        self.series = DailySeries().fit(views, self.span)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return zscore_score(self.series.transform(views, self.span), float(self.params["k"]), self.params["combine"])
