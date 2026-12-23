"""Metric detector: COPOD, copula-based outlier detection (PyOD; EXTENDED_GRIDS) on the 135 inputs. Parameter free: the empirical copula of the healthy rows gives the tail
probability of each input; the score is the largest of the left, right and skew-corrected tail sums. The library contamination only sets its own threshold."""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews, ScaledInputs


class COPODDetector(Detector):
    name = "copod"

    def fit(self, views: RowViews, seed: int):
        from pyod.models.copod import COPOD
        self.prep = ScaledInputs().fit(views)
        self.model = COPOD(n_jobs=1).fit(self.prep.transform(views))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return np.asarray(self.model.decision_function(self.prep.transform(views)), dtype=float)

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
