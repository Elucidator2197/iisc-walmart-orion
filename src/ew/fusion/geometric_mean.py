"""Fusion: geometric mean of the score percentiles (PLAN 5.4). No weights, no label. A missing score is skipped.

exp(mean(log(p + eps))) over the available percentiles, with eps = 1e-6 so that a percentile of 0 does not zero the product.
"""

from __future__ import annotations

import numpy as np

from ew.fusion.base import Combiner, FusionData

EPS = 1e-6


class GeometricMeanFusion(Combiner):
    name = "geometric_mean"

    def score(self, d: FusionData) -> np.ndarray:
        with np.errstate(all="ignore"):
            return np.exp(np.nanmean(np.log(self.p(d) + EPS), axis=1))
