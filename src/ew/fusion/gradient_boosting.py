"""Fusion: gradient boosting on the scores (PLAN 5.4, Tier 2). max_depth 1 to 5 x n_estimators 50 to 400 x learning_rate 0.01 to 0.2, optional subsample and min_samples_leaf (EXTENDED_GRIDS).

Inputs as for the logistic regression (percentiles, 0.5 for a missing score). Fitted on the out-of-fold training rows only."""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier

from ew.fusion.base import Combiner, FusionData, design


class GradientBoostingFusion(Combiner):
    name = "gradient_boosting"

    def _x(self, d: FusionData) -> np.ndarray:
        return design(self.p(d), d.metric.shape[1])

    def fit(self, tr: FusionData, seed: int):
        super().fit(tr, seed)
        self.model = GradientBoostingClassifier(max_depth=int(self.params["max_depth"]), n_estimators=int(self.params["n_estimators"]),
                                                learning_rate=float(self.params["learning_rate"]), subsample=float(self.params.get("subsample", 1.0)),
                                                min_samples_leaf=int(self.params.get("min_samples_leaf", 1)), random_state=seed).fit(self._x(tr), tr.y)
        return self

    def score(self, d: FusionData) -> np.ndarray:
        return self.model.predict_proba(self._x(d))[:, 1]

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
