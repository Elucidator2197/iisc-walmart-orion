"""XGBoost, one binary model per issue: the round-2 pipeline of contest issue_b2 (median imputer, XGBClassifier with scale_pos_weight = healthy rows / case rows of the fit, hist trees, logloss,
n_jobs -1, random_state = the run seed). Parameters that are not listed in the YAML keep the library defaults (recorded in the run as `resolved`).

Missing values: by default the median imputer fills every missing value. `native_missing_columns` (column positions; the pipeline builds them from `native_missing_prefixes`, input-name prefixes) lists
inputs that keep their NaN after the imputer, so that XGBoost handles them itself (direct_daily_v1: the Wi-Fi inputs and the recent-change inputs, whose missing values mean "no wireless reading" and
"fewer than 7 days of values", which a median would hide).
`prepare(X)` / `predict_prepared(Xp)` / `booster()` let a caller that scores millions of rows impute once and give the same matrix to many models.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

import numpy as np

from ew.algos import register
from ew.algos.base import Classifier
from ew.algos.classifier import _sk

NOT_LIBRARY = {"imputer", "balance", "native_missing_prefixes", "native_missing_columns"}           # entries of the YAML that are choices of this class, not XGBClassifier parameters


@register("classifier", "xgboost")
class XGBoostClassifier(Classifier):
    def _native(self):
        idx = self.params.get("native_missing_columns") or []
        return np.asarray(idx, int) if len(idx) else None

    def _make(self, y: np.ndarray):
        from xgboost import XGBClassifier
        p = {k: v for k, v in self.params.items() if k not in NOT_LIBRARY}
        if self.params.get("balance", "scale_pos_weight") == "scale_pos_weight":
            p["scale_pos_weight"] = float((y == 0).sum() / max(1, (y == 1).sum()))
        return XGBClassifier(random_state=self.seed, **p)

    def prepare(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, float)
        Xi = self.imp.transform(X)
        nat = self._native()
        if nat is not None:
            Xi[:, nat] = X[:, nat]
        return Xi

    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "XGBoostClassifier":
        X, y = np.asarray(X, float), np.asarray(y, int)
        self.imp = _sk.imputer().fit(X)
        self.clf = self._make(y)
        self.model = self.clf
        kw = {} if weights is None else {"sample_weight": np.asarray(weights, float)}
        self.clf.fit(self.prepare(X), y, **kw)
        return self

    def predict_prepared(self, Xp: np.ndarray) -> np.ndarray:
        return self.clf.predict_proba(Xp)[:, 1]

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.predict_prepared(self.prepare(X))

    def booster(self):
        return self.clf.get_booster()

    def resolved_params(self) -> Dict[str, Any]:
        return {**_sk.plain(self.clf), "imputer": "median", "seed": self.seed, "native_missing_columns": int(len(self._native())) if self._native() is not None else 0}

    def importance(self, columns: Sequence[str]) -> Dict[str, float]:
        score = self.clf.get_booster().get_score(importance_type="gain")
        return {columns[int(k[1:])]: float(v) for k, v in score.items()}

    def library_versions(self) -> Dict[str, str]:
        return _sk.version("xgboost", "sklearn", "numpy")
