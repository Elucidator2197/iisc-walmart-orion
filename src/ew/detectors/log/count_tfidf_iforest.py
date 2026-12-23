"""Log detector: Isolation Forest on the TF-IDF view of the 7-day event-ID counts (EXTENDED_GRIDS). Score = -score_samples; rows with no log data score NaN."""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.count_pca import counts_view
from ew.detectors.log.count_tfidf import TfidfCounts


class CountTfidfIsolationForestDetector(Detector):
    name = "count_tfidf_iforest"

    def fit(self, views: RowViews, seed: int):
        x, has = counts_view(views, self.params)
        self.tf = TfidfCounts(self.params.get("sublinear_tf", True), self.params.get("min_df", 1)).fit(x[has])
        self.model = IsolationForest(n_estimators=int(self.params["n_estimators"]), max_samples=self.params.get("max_samples", "auto"), random_state=seed, n_jobs=1).fit(self.tf.transform(x[has]))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        x, has = counts_view(views, self.params)
        out = np.full(len(x), np.nan)
        if has.any():
            out[has] = -self.model.score_samples(self.tf.transform(x[has]))
        return out

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}, "terms_kept": int(len(self.tf.keep_))}
