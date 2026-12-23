"""Log detector: Local Outlier Factor (novelty mode) on the TF-IDF view of the 7-day event-ID counts (EXTENDED_GRIDS). Score = -score_samples; rows with no log data score NaN.
`metric` is the library distance (cosine suits unit-length rows)."""

from __future__ import annotations

import numpy as np
from sklearn.neighbors import LocalOutlierFactor

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.count_pca import counts_view
from ew.detectors.log.count_tfidf import TfidfCounts


class CountTfidfLOFDetector(Detector):
    name = "count_tfidf_lof"

    def fit(self, views: RowViews, seed: int):
        x, has = counts_view(views, self.params)
        self.tf = TfidfCounts(self.params.get("sublinear_tf", True), self.params.get("min_df", 1)).fit(x[has])
        z = self.tf.transform(x[has])
        n = int(views.cfg["sample_rows"])
        if len(z) > n:
            z = z[np.sort(np.random.RandomState(seed).choice(len(z), n, replace=False))]
        k = min(int(self.params["n_neighbors"]), max(1, len(z) - 1))
        self.model = LocalOutlierFactor(n_neighbors=k, metric=self.params.get("metric", "cosine"), novelty=True, n_jobs=1).fit(z)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        x, has = counts_view(views, self.params)
        out = np.full(len(x), np.nan)
        if has.any():
            out[has] = -self.model.score_samples(self.tf.transform(x[has]))
        return out

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
