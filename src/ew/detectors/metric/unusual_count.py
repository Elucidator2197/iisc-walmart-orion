"""Metric detector: unusual-readings count (PLAN 5.1). Score = how many of the 135 inputs lie beyond the healthy percentile.

For every input the healthy rows give a percentile (80, 90 or 95). An input is beyond it in its WORSE direction: above the percentile
where a higher value is worse, below the mirror percentile (100 - pct) where a lower value is worse (performance score and free disk
space; levels, deltas and slopes of those readings). std and cusum are always worse when high. Ported from the dashboard's notion of
symptoms (_archive/old_src/orion_ew/explain/graph.py, symptoms_frame).
"""

from __future__ import annotations

import numpy as np

from ew.detectors.base import C6Filler, Detector, RowViews, input_signs


class UnusualCountDetector(Detector):
    name = "unusual_count"

    def fit(self, views: RowViews, seed: int):
        pct = float(self.params["percentile"])
        self.filler = C6Filler().fit(views.x135())
        z = self.filler.transform(views.x135(), views.keys)
        self.sign = input_signs()
        self.hi = np.percentile(z, pct, axis=0)
        self.lo = np.percentile(z, 100.0 - pct, axis=0)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        z = self.filler.transform(views.x135(), views.keys)
        beyond = np.where(self.sign[None, :] > 0, z > self.hi[None, :], z < self.lo[None, :])
        return beyond.sum(axis=1).astype(float)
