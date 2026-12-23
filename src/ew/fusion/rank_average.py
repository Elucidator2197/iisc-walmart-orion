"""Fusion: rank average (Borda) of the scores (PLAN 5.4). Each score is replaced by its percentile rank inside the rows being scored
(no training distribution is used), then averaged. No weights, no label. A missing score is skipped."""

from __future__ import annotations

import numpy as np

from ew.fusion.base import Combiner, FusionData, within_set_ranks


class RankAverageFusion(Combiner):
    name = "rank_average"

    def score(self, d: FusionData) -> np.ndarray:
        x = np.column_stack([d.metric, d.log])
        with np.errstate(all="ignore"):
            return np.nanmean(within_set_ranks(x), axis=1)
