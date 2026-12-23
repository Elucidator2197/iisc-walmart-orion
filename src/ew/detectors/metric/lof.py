"""Metric detector: Local Outlier Factor on the 135 inputs, novelty mode (PLAN 5.1, Tier 2). Score = -score_samples.

Fitted on a sample of the healthy rows (sample_rows from the contest YAML, chosen with the seed). Neighbours 5 to 100; `metric` (EXTENDED_GRIDS) is the library distance, default minkowski = euclidean.
"""

from __future__ import annotations

import numpy as np
from sklearn.neighbors import LocalOutlierFactor

from ew.detectors.base import Detector, RowViews, ScaledInputs


class LOFDetector(Detector):
    name = "lof"

    def fit(self, views: RowViews, seed: int):
        self.prep = ScaledInputs().fit(views)
        z = self.prep.transform(views)
        n = int(views.cfg["sample_rows"])
        if len(z) > n:
            z = z[np.sort(np.random.RandomState(seed).choice(len(z), n, replace=False))]
        self.model = LocalOutlierFactor(n_neighbors=int(self.params["n_neighbors"]), metric=self.params.get("metric", "minkowski"), novelty=True, n_jobs=1).fit(z)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return -self.model.score_samples(self.prep.transform(views))

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
