"""Metric detector: PCA reconstruction error on the scaled 135 inputs (PLAN 5.1). Score = sum of squared reconstruction errors.

The number of components is set either directly (mode n_components: 5, 10, 20) or by the kept variance (mode variance: 0.8, 0.9, 0.95).
Fitted on the healthy rows of the training weeks. Ported from _archive/research/rq2_fusion/metric_anomaly.py.
"""

from __future__ import annotations

import numpy as np
from sklearn.decomposition import PCA

from ew.detectors.base import Detector, RowViews, ScaledInputs


class PCADetector(Detector):
    name = "pca"

    def fit(self, views: RowViews, seed: int):
        self.prep = ScaledInputs().fit(views)
        z = self.prep.transform(views)
        mode, value = self.params["mode"], self.params["value"]
        k = int(value) if mode == "n_components" else float(value)
        self.model = PCA(n_components=k, svd_solver="full", random_state=seed).fit(z)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        z = self.prep.transform(views)
        return ((z - self.model.inverse_transform(self.model.transform(z))) ** 2).sum(axis=1)

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()},
                "components_kept": int(self.model.n_components_)}
