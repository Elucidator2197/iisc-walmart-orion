"""Fusion: logistic regression on the scores (PLAN 5.4). C 0.001 to 100, penalty l2 (default) or l1 (EXTENDED_GRIDS), with or without a log-by-metric term.

Inputs: the percentiles of the metric and log scores (0.5 in place of a missing score), and optionally the product of
the mean log percentile and the mean metric percentile. Fitted on the out-of-fold training rows only.
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression

from ew.fusion.base import Combiner, FusionData, design


class LogisticFusion(Combiner):
    name = "logistic"

    def _x(self, d: FusionData) -> np.ndarray:
        return design(self.p(d), d.metric.shape[1], bool(self.params.get("interaction")))

    def fit(self, tr: FusionData, seed: int):
        super().fit(tr, seed)
        self.model = LogisticRegression(C=float(self.params["C"]), penalty=self.params.get("penalty", "l2"), solver="liblinear" if self.params.get("penalty") == "l1" else "lbfgs",
                                      max_iter=2000, random_state=seed).fit(self._x(tr), tr.y)
        return self

    def score(self, d: FusionData) -> np.ndarray:
        return self.model.predict_proba(self._x(d))[:, 1]

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}, "coef": self.model.coef_.ravel().tolist()}
