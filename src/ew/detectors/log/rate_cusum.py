"""Log detector: event-rate change by CUSUM on the DAILY event counts (EXTENDED_GRIDS). The row's own first `base_days` days set the mean and spread; a one-sided CUSUM with
slack k alarms above h (the same score as the metric CUSUM detector). `series` is the total event count or the Critical-level count. Rows with no log data score NaN."""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.daily_counts import prepared
from ew.detectors.metric.cusum import cusum_score


class RateCUSUMDetector(Detector):
    name = "rate_cusum"

    def fit(self, views: RowViews, seed: int):
        return self

    def score(self, views: RowViews) -> np.ndarray:
        a, has = prepared(views, int(views.cfg["rate_span"]), self.params.get("series", "total"))
        s = cusum_score(a, int(self.params.get("base_days", 7)), float(self.params["k"]), float(self.params["h"]))
        return np.where(has, s, np.nan)
