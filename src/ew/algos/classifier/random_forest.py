"""Random forest: median imputer, scikit-learn RandomForestClassifier, class weight balanced (the project's choice for every classifier), n_jobs -1."""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from ew.algos import register
from ew.algos.base import Classifier
from ew.algos.classifier import _sk


@register("classifier", "random_forest")
class RandomForestClassifierPlugin(Classifier):
    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "RandomForestClassifierPlugin":
        p = dict(self.params)
        self.model = Pipeline([("impute", _sk.imputer()), ("clf", RandomForestClassifier(random_state=self.seed, **p))])
        kw = {} if weights is None else {"clf__sample_weight": np.asarray(weights, float)}
        self.model.fit(np.asarray(X, float), np.asarray(y, int), **kw)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(np.asarray(X, float))[:, 1]

    def resolved_params(self) -> Dict[str, Any]:
        return {**_sk.plain(self.model.named_steps["clf"]), "imputer": "median", "seed": self.seed}

    def importance(self, columns: Sequence[str]) -> Dict[str, float]:
        imp = self.model.named_steps["clf"].feature_importances_
        return {c: float(v) for c, v in zip(columns, imp)}

    def library_versions(self) -> Dict[str, str]:
        return _sk.version("sklearn", "numpy")
