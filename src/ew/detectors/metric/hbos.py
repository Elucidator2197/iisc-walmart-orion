"""Metric detector: histogram-based outlier score, HBOS (PyOD; EXTENDED_GRIDS) on the 135 inputs. Score = sum over inputs of the log inverse height of the histogram bin
the value falls in, fitted on the healthy rows. `n_bins` bins per input (an integer), `alpha` smooths the bin heights and `tol` is the share of a bin's width a value may lie
outside the range. The contamination of the library only sets its own threshold, not the score."""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews, ScaledInputs


class HBOSDetector(Detector):
    name = "hbos"

    def fit(self, views: RowViews, seed: int):
        from pyod.models.hbos import HBOS
        self.prep = ScaledInputs().fit(views)
        self.model = HBOS(n_bins=int(self.params["n_bins"]), alpha=float(self.params.get("alpha", 0.1)), tol=float(self.params.get("tol", 0.5))).fit(self.prep.transform(views))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return np.asarray(self.model.decision_function(self.prep.transform(views)), dtype=float)

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
