"""XGBoost variants of improve_v1 (step 22), same pipeline as `xgboost` (median imputer, hist trees, scale_pos_weight = healthy rows / case rows of the fit) with two options:
  spw_mult  multiplies scale_pos_weight (positives weigh `spw_mult` times more than in BASE: the focal-style weighting of lever L2),
  rank      true: the pairwise ranking objective rank:pairwise (XGBRanker, one query = all training rows of the fit); the score is not a probability, the isotonic calibration on the out-of-fold scores maps it."""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np

from ew.algos import register
from ew.algos.classifier import _sk
from ew.algos.classifier.xgboost import NOT_LIBRARY, XGBoostClassifier

EXTRA = {"spw_mult", "rank"}


@register("classifier", "xgboost_improve")
class XGBoostImprove(XGBoostClassifier):
    def _make(self, y: np.ndarray):
        p = {k: v for k, v in self.params.items() if k not in NOT_LIBRARY | EXTRA}
        if self.params.get("rank"):
            from xgboost import XGBRanker
            p.pop("eval_metric", None)
            return XGBRanker(objective="rank:pairwise", random_state=self.seed, **p)
        from xgboost import XGBClassifier
        if self.params.get("balance", "scale_pos_weight") == "scale_pos_weight":
            p["scale_pos_weight"] = float((y == 0).sum() / max(1, (y == 1).sum())) * float(self.params.get("spw_mult", 1.0))
        return XGBClassifier(random_state=self.seed, **p)

    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "XGBoostImprove":
        X, y = np.asarray(X, float), np.asarray(y, int)
        self.imp = _sk.imputer().fit(X)
        self.clf = self._make(y)
        self.model = self.clf
        Xp = self.prepare(X)
        if self.params.get("rank"):
            self.clf.fit(Xp, y, qid=np.zeros(len(y), dtype=int))
        else:
            kw = {} if weights is None else {"sample_weight": np.asarray(weights, float)}
            self.clf.fit(Xp, y, **kw)
        return self

    def predict_prepared(self, Xp: np.ndarray) -> np.ndarray:
        if self.params.get("rank"):
            return np.asarray(self.clf.predict(Xp), float)
        return self.clf.predict_proba(Xp)[:, 1]

    def resolved_params(self) -> Dict[str, Any]:
        return {**_sk.plain(self.clf), "imputer": "median", "seed": self.seed, "spw_mult": float(self.params.get("spw_mult", 1.0)), "rank": bool(self.params.get("rank", False))}
