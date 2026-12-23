"""Toy candidate: scikit-learn RandomForestClassifier (tests only)."""

from __future__ import annotations

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, roc_auc_score

from ew.contest.candidate import Candidate


class ToyRFCandidate(Candidate):
    def __init__(self, threshold: float):
        super().__init__(name="toy_rf", family="forest", simplicity_rank=2, requires=("sklearn",))
        self.threshold = threshold

    def fit_score(self, train, valid, params, seed):
        cols = [c for c in train.columns if c.startswith("feat_")]
        model = RandomForestClassifier(random_state=seed, **params).fit(train[cols], train["label"])
        score = model.predict_proba(valid[cols])[:, 1]
        cm = confusion_matrix(valid["label"], (score >= self.threshold).astype(int), labels=[0, 1])
        preds = pd.DataFrame({"pc_key": valid["pc_key"], "ref_day": valid["ref_day"],
                              "label": valid["label"], "score": score})
        metrics = {"roc_auc": float(roc_auc_score(valid["label"], score)),
                   "threshold": self.threshold, "confusion_matrix": cm.tolist()}
        return preds, metrics, model.get_params(deep=True)
