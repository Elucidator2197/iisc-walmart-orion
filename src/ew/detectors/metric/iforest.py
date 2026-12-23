"""Metric detector: Isolation Forest on the 135 inputs (PLAN 5.1). Score = -score_samples (higher = more unusual).

Fitted on the healthy rows of the training weeks; inputs filled by rule C6, standardised and clipped. Parameters: n_estimators,
max_samples (256, 0.5 or auto), max_features (1.0 or 0.5), seed. Ported from _archive/research/rq2_fusion/metric_anomaly.py.
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from ew.detectors.base import Detector, RowViews, ScaledInputs


class IsolationForestDetector(Detector):
    name = "iforest"

    def fit(self, views: RowViews, seed: int):
        self.prep = ScaledInputs().fit(views)
        self.model = IsolationForest(n_estimators=int(self.params["n_estimators"]), max_samples=self.params["max_samples"],
                                     max_features=float(self.params["max_features"]), bootstrap=bool(self.params.get("bootstrap", False)), random_state=seed, n_jobs=1)
        self.model.fit(self.prep.transform(views))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return -self.model.score_samples(self.prep.transform(views))

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
