"""Logistic regression (L2, L-BFGS as in round 2): median imputer, standard scaler, class weight balanced (the project's choice for every classifier)."""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ew.algos import register
from ew.algos.base import Classifier
from ew.algos.classifier import _sk


@register("classifier", "logistic_regression")
class LogisticRegressionClassifier(Classifier):
    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "LogisticRegressionClassifier":
        p = dict(self.params)
        self.model = Pipeline([("impute", _sk.imputer()), ("scale", StandardScaler()), ("clf", LogisticRegression(random_state=self.seed, **p))])
        kw = {} if weights is None else {"clf__sample_weight": np.asarray(weights, float)}
        self.model.fit(np.asarray(X, float), np.asarray(y, int), **kw)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(np.asarray(X, float))[:, 1]

    def resolved_params(self) -> Dict[str, Any]:
        return {**_sk.plain(self.model.named_steps["clf"]), "imputer": "median", "scaler": "standard", "seed": self.seed}

    def library_versions(self) -> Dict[str, str]:
        return _sk.version("sklearn", "numpy")
