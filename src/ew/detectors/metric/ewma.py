"""Metric detector: EWMA control chart on the daily values of the window (PLAN 5.1).

Each reading's series is standardised by the row's own first 7 days and made positive in the worse direction; the EWMA
e_t = lambda * z_t + (1 - lambda) * e_(t-1) (e = 0 before day 8) runs over days 8 to 43. The control limit is L standard deviations of the
EWMA, L * sqrt(lambda / (2 - lambda)) (the asymptotic form; z has unit variance). Score = the number of (reading, day) pairs above the
limit. lambda in {0.1, 0.2, 0.3}, L in {2.5, 3.0}. A reading missing for the whole window follows rule C6.
"""

from __future__ import annotations

import numpy as np

from ew.detectors.base import DailySeries, Detector, RowViews, standardise_by_base

BASE_DAYS = 7


def ewma_score(series: np.ndarray, lam: float, limit_l: float, base_days: int = BASE_DAYS) -> np.ndarray:
    mu, sd = standardise_by_base(series, base_days)
    z = (series[:, base_days:, :] - mu[:, None, :]) / sd[:, None, :]
    e = np.zeros((z.shape[0], z.shape[2]))
    limit = limit_l * np.sqrt(lam / (2.0 - lam))
    alarms = np.zeros(z.shape[0])
    for i in range(z.shape[1]):
        e = lam * z[:, i, :] + (1.0 - lam) * e
        alarms += (e > limit).sum(axis=1)
    return alarms


class EWMADetector(Detector):
    name = "ewma"

    def fit(self, views: RowViews, seed: int):
        self.span = int(views.cfg["span"])
        self.series = DailySeries().fit(views, self.span)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return ewma_score(self.series.transform(views, self.span), float(self.params["lambda"]), float(self.params["limit"]), int(self.params.get("base_days", BASE_DAYS)))
