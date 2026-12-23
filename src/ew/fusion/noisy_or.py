"""Fusion: noisy-OR of the score percentiles (PLAN 5.4): 1 - product(1 - p) over the available percentiles. No weights, no label.

A missing score is skipped.
"""

from __future__ import annotations

import numpy as np

from ew.fusion.base import Combiner, FusionData


class NoisyOrFusion(Combiner):
    name = "noisy_or"

    def score(self, d: FusionData) -> np.ndarray:
        p = self.p(d)
        return 1.0 - np.prod(np.where(np.isnan(p), 0.0, 1.0 - np.where(np.isnan(p), 0.0, p)) + np.isnan(p), axis=1)
