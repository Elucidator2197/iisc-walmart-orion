"""Fusion: stacking (PLAN 5.4, Tier 2). A logistic regression over the out-of-fold scores of EVERY detector that has them (the top 3 of
each contest, whatever the input set of the setting), with C picked from {0.01, 0.1, 1, 10} by 5-fold cross-validation on the training rows.

The regularisation is chosen inside the training weeks, so the validation rows play no part. Percentiles, 0.5 for a missing score, as for the
logistic regression."""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegressionCV

from ew.fusion.base import Combiner, FusionData, design


class StackingFusion(Combiner):
    name = "stacking"

    def _x(self, d: FusionData) -> np.ndarray:
        return design(self.p(d), d.metric.shape[1])

    def fit(self, tr: FusionData, seed: int):
        super().fit(tr, seed)
        self.model = LogisticRegressionCV(Cs=list(self.params.get("Cs", [0.01, 0.1, 1.0, 10.0])), cv=int(self.params.get("cv", 5)), max_iter=2000, random_state=seed, scoring="roc_auc").fit(self._x(tr), tr.y)
        return self

    def score(self, d: FusionData) -> np.ndarray:
        return self.model.predict_proba(self._x(d))[:, 1]

    def resolved_params(self):
        return {**self.params, "C_chosen": float(self.model.C_[0]), "coef": self.model.coef_.ravel().tolist()}
