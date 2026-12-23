"""Log detector: event-rate change by own-normal robust z-score on the DAILY event counts (EXTENDED_GRIDS). The days after the first `base_days` are compared with the row's own
first days (median and MAD, the same score as the metric z-score detector); the score is the number of days whose z is above k. `series` is the total event count or the
Critical-level count. Rows with no log data score NaN. Needs no fitting."""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.daily_counts import prepared
from ew.detectors.metric.zscore import zscore_score


class RateZScoreDetector(Detector):
    name = "rate_zscore"

    def fit(self, views: RowViews, seed: int):
        return self

    def score(self, views: RowViews) -> np.ndarray:
        a, has = prepared(views, int(views.cfg["rate_span"]), self.params.get("series", "total"))
        s = zscore_score(a, float(self.params["k"]), "max", int(self.params.get("base_days", 7)))
        return np.where(has, s, np.nan)
