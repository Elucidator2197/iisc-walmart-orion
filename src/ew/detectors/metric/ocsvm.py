"""Metric detector: one-class SVM on the 135 inputs (PLAN 5.1, Tier 2). Score = -decision_function.

nu 0.001 to 0.5, gamma scale, auto or a number (EXTENDED_GRIDS), RBF kernel; fitted on a 20,000-row sample of the healthy rows (sample_rows in the contest YAML).
"""

from __future__ import annotations

import numpy as np
from sklearn.svm import OneClassSVM

from ew.detectors.base import Detector, RowViews, ScaledInputs


class OneClassSVMDetector(Detector):
    name = "ocsvm"

    def fit(self, views: RowViews, seed: int):
        self.prep = ScaledInputs().fit(views)
        z = self.prep.transform(views)
        n = int(views.cfg["sample_rows"])
        if len(z) > n:
            z = z[np.sort(np.random.RandomState(seed).choice(len(z), n, replace=False))]
        g = self.params["gamma"]
        self.model = OneClassSVM(kernel="rbf", nu=float(self.params["nu"]), gamma=g if g in ("scale", "auto") else float(g)).fit(z)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return -self.model.decision_function(self.prep.transform(views))

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
