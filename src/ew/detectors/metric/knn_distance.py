"""Metric detector: distance to the k-th nearest healthy row (EXTENDED_GRIDS). Score = the mean distance to the k nearest rows of a sample of the healthy rows (`sample_rows`,
chosen with the seed); `aggregate` is "kth" (distance to the k-th neighbour) or "mean" (mean of the k distances); `metric` is the library distance."""

from __future__ import annotations

import numpy as np
from sklearn.neighbors import NearestNeighbors

from ew.detectors.base import Detector, RowViews, ScaledInputs


class KNNDistanceDetector(Detector):
    name = "knn_distance"

    def fit(self, views: RowViews, seed: int):
        self.prep = ScaledInputs().fit(views)
        z = self.prep.transform(views)
        n = int(views.cfg["sample_rows"])
        if len(z) > n:
            z = z[np.sort(np.random.RandomState(seed).choice(len(z), n, replace=False))]
        self.k = min(int(self.params["n_neighbors"]), max(1, len(z) - 1))
        self.model = NearestNeighbors(n_neighbors=self.k, metric=self.params.get("metric", "euclidean"), n_jobs=1).fit(z)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        d, _ = self.model.kneighbors(self.prep.transform(views))
        return d[:, -1] if self.params.get("aggregate", "kth") == "kth" else d.mean(axis=1)

    def resolved_params(self):
        return {**self.params, "k_used": int(self.k), **{f"model__{k}": v for k, v in self.model.get_params().items()}}
