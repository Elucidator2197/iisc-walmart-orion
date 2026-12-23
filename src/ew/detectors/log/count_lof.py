"""Log detector: Local Outlier Factor on 7-day event-ID counts, novelty mode (PLAN 5.3). Score = -score_samples; n_neighbors 20, 35 or 50.

Fitted on a sample (sample_rows) of the healthy rows that have log data. Rows with no log data score NaN.
"""

from __future__ import annotations

import numpy as np
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.count_pca import counts_view


class CountLOFDetector(Detector):
    name = "count_lof"

    def fit(self, views: RowViews, seed: int):
        x, has = counts_view(views, self.params)
        z = np.log1p(np.nan_to_num(x[has]))
        self.scaler = StandardScaler().fit(z)
        z = self.scaler.transform(z)
        n = int(views.cfg["sample_rows"])
        if len(z) > n:
            z = z[np.sort(np.random.RandomState(seed).choice(len(z), n, replace=False))]
        self.model = LocalOutlierFactor(n_neighbors=min(int(self.params["n_neighbors"]), max(1, len(z) - 1)), metric=self.params.get("metric", "minkowski"), novelty=True, n_jobs=1).fit(z)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        x, has = counts_view(views, self.params)
        out = np.full(len(x), np.nan)
        if has.any():
            out[has] = -self.model.score_samples(self.scaler.transform(np.log1p(np.nan_to_num(x[has]))))
        return out

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
