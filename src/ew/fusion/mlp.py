"""Fusion: a small multi-layer perceptron on the scores (EXTENDED_GRIDS). Inputs as for the logistic regression (percentiles, 0.5 for a missing score, optional
log-by-metric term); `hidden` is the list of layer widths, `alpha` the L2 penalty; Adam with early stopping on 10% of the out-of-fold training rows. Fitted on the
out-of-fold training rows only."""

from __future__ import annotations

import numpy as np
from sklearn.neural_network import MLPClassifier

from ew.fusion.base import Combiner, FusionData, design


class MLPFusion(Combiner):
    name = "mlp"

    def _x(self, d: FusionData) -> np.ndarray:
        return design(self.p(d), d.metric.shape[1], bool(self.params.get("interaction")))

    def fit(self, tr: FusionData, seed: int):
        super().fit(tr, seed)
        self.model = MLPClassifier(hidden_layer_sizes=tuple(int(h) for h in self.params["hidden"]), alpha=float(self.params["alpha"]), early_stopping=True,
                                   validation_fraction=0.1, n_iter_no_change=10, max_iter=300, random_state=seed).fit(self._x(tr), tr.y)
        return self

    def score(self, d: FusionData) -> np.ndarray:
        return self.model.predict_proba(self._x(d))[:, 1]

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
