"""Fusion: weighted rank average (PLAN 5.4). score = w * (mean rank of the log scores) + (1 - w) * (mean rank of the metric scores).

The weight w on the log score is picked from 0.0, 0.1, ..., 1.0 by the ROC-AUC on the out-of-fold TRAINING rows only (the label is used
here and nowhere else); a row whose log score is missing uses w = 0.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score

from ew.fusion.base import Combiner, FusionData, within_set_ranks


def _parts(d: FusionData):
    rm = np.nanmean(within_set_ranks(d.metric), axis=1)
    rl = np.nanmean(within_set_ranks(d.log), axis=1) if d.log.shape[1] else np.full(d.n, np.nan)
    return rm, rl


class WeightedRankAverageFusion(Combiner):
    name = "weighted_rank_average"

    def fit(self, tr: FusionData, seed: int):
        super().fit(tr, seed)
        rm, rl = _parts(tr)
        step = float(self.params.get("weight_step", 0.1))              # EXTENDED_GRIDS: the step of the weight search (0.1 in the first plan)
        grid = [round(i * step, 6) for i in range(int(round(1.0 / step)) + 1)]
        best, self.w = -1.0, 0.0
        for w in grid:
            s = np.where(np.isnan(rl), rm, w * np.nan_to_num(rl) + (1 - w) * rm)
            a = roc_auc_score(tr.y, s) if 0 < tr.y.sum() < len(tr.y) else 0.5
            if a > best + 1e-12:
                best, self.w = a, w
        self.train_auc = best
        return self

    def score(self, d: FusionData) -> np.ndarray:
        rm, rl = _parts(d)
        return np.where(np.isnan(rl), rm, self.w * np.nan_to_num(rl) + (1 - self.w) * rm)

    def resolved_params(self):
        return {**self.params, "weight_on_log": self.w, "train_auc_at_weight": float(self.train_auc)}
