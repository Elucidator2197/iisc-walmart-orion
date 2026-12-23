"""Log detector: Isolation Forest on 7-day event-ID counts (PLAN 5.3). Score = -score_samples; n_estimators 100, 300 or 500.

Counts are log1p-transformed and standardised on the healthy rows that have log data. Rows with no log data score NaN.
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.count_pca import counts_view


class CountIsolationForestDetector(Detector):
    name = "count_iforest"

    def fit(self, views: RowViews, seed: int):
        x, has = counts_view(views, self.params)
        z = np.log1p(np.nan_to_num(x[has]))
        self.scaler = StandardScaler().fit(z)
        self.model = IsolationForest(n_estimators=int(self.params["n_estimators"]), max_samples=self.params.get("max_samples", "auto"), max_features=float(self.params.get("max_features", 1.0)), random_state=seed, n_jobs=1).fit(self.scaler.transform(z))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        x, has = counts_view(views, self.params)
        out = np.full(len(x), np.nan)
        if has.any():
            out[has] = -self.model.score_samples(self.scaler.transform(np.log1p(np.nan_to_num(x[has]))))
        return out

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
