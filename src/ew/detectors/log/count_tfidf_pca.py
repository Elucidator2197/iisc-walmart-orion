"""Log detector: PCA reconstruction error on the TF-IDF view of the 7-day event-ID counts (EXTENDED_GRIDS). Score = squared reconstruction error; rows with no log data score NaN."""

from __future__ import annotations

import numpy as np
from sklearn.decomposition import PCA

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.count_pca import counts_view
from ew.detectors.log.count_tfidf import TfidfCounts


class CountTfidfPCADetector(Detector):
    name = "count_tfidf_pca"

    def fit(self, views: RowViews, seed: int):
        x, has = counts_view(views, self.params)
        self.tf = TfidfCounts(self.params.get("sublinear_tf", True), self.params.get("min_df", 1)).fit(x[has])
        z = self.tf.transform(x[has])
        k = min(int(self.params["n_components"]), z.shape[1] - 1, max(1, len(z) - 1))
        self.model = PCA(n_components=k, random_state=seed).fit(z)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        x, has = counts_view(views, self.params)
        out = np.full(len(x), np.nan)
        if has.any():
            z = self.tf.transform(x[has])
            out[has] = ((z - self.model.inverse_transform(self.model.transform(z))) ** 2).sum(axis=1)
        return out

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}, "terms_kept": int(len(self.tf.keep_))}
