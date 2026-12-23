"""Metric detector: ECOD, empirical-cumulative-distribution outlier detection (PyOD; EXTENDED_GRIDS) on the 135 inputs. Parameter free: tail probabilities of each input from
the empirical distribution of the healthy rows, summed over inputs in the direction of each input's skew."""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews, ScaledInputs


class ECODDetector(Detector):
    name = "ecod"

    def fit(self, views: RowViews, seed: int):
        from pyod.models.ecod import ECOD
        self.prep = ScaledInputs().fit(views)
        self.model = ECOD(n_jobs=1).fit(self.prep.transform(views))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return np.asarray(self.model.decision_function(self.prep.transform(views)), dtype=float)

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
