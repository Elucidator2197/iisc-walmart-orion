"""Fusion: equal-weight average of the score percentiles (PLAN 5.4). No weights, no label. A missing score is skipped."""

from __future__ import annotations

import numpy as np

from ew.fusion.base import Combiner, FusionData


class AverageFusion(Combiner):
    name = "average"

    def score(self, d: FusionData) -> np.ndarray:
        with np.errstate(all="ignore"):
            return np.nanmean(self.p(d), axis=1)
