"""Candidate of the Issue B contest: one model per issue (one versus rest) for logistic regression, random forest and XGBoost.

A job is a setting with an `issue`: the model is fitted on the training block (purged rows left out) with the label of that issue and scores the validation block. The classifier
objects come from ew.predictor.families.make_classifier (the project's own implementations); the pipeline is a median imputer, a scaler for logistic regression and the classifier.
Class weights are the current frame's: 'balanced' (XGBoost: scale_pos_weight = healthy rows / case rows of the issue). Rule C6 is not used (it is written for the 135 inputs of the
old frame). Metrics per job: ROC-AUC (unweighted, the selection metric) and weighted, Brier (unweighted and weighted), counts.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ew.contest.candidate import Candidate, Skip
from ew.core import config
from ew.issue_b import provider as PV
from ew.predictor import families


class IssueBCandidate(Candidate):
    """One-versus-rest model of one issue."""

    def __init__(self, family: str, simplicity_rank: int):
        super().__init__(name=family, family=family, simplicity_rank=simplicity_rank, requires=("sklearn",) if family != "xgboost" else ("xgboost",))
        self.targets = list(config.load_contest_config("issue_b")["tickets"]["target_issues"])

    def build(self, params: Dict[str, Any], y: np.ndarray, seed: int):
        """The pipeline for the estimator parameters (issue left out)."""
        p = {k: v for k, v in params.items() if k != "issue"}
        if self.family == "xgboost":
            p.pop("class_weight", None)
            p["scale_pos_weight"] = float((y == 0).sum() / max(1, (y == 1).sum()))
        steps = [("impute", SimpleImputer(strategy="median"))]
        if self.family == "logistic_regression":
            steps.append(("scale", StandardScaler()))
        steps.append(("clf", families.make_classifier(self.family, p, seed)))
        return Pipeline(steps)

    def fit_score(self, train: pd.DataFrame, valid: pd.DataFrame, params: Dict[str, Any], seed: int):
        i = self.targets.index(params["issue"])
        lab = f"t{i}"
        cols = PV.input_columns(train)
        y_tr, y_va = train[lab].to_numpy(int), valid[lab].to_numpy(int)
        if y_tr.sum() < 3 or (y_tr == 0).sum() < 3:
            raise Skip(f"the training rows hold {int((y_tr == 0).sum())} healthy and {int(y_tr.sum())} positive rows of {params['issue']}: both classes need at least 3")
        if y_va.sum() == 0:
            raise Skip(f"the validation rows hold no positive row of {params['issue']}")
        model = self.build(params, y_tr, seed)
        model.fit(train[cols].to_numpy(float), y_tr)
        score = model.predict_proba(valid[cols].to_numpy(float))[:, 1]
        w = valid["weight"].to_numpy(float)
        metrics = {"roc_auc": float(roc_auc_score(y_va, score)), "roc_auc_weighted": float(roc_auc_score(y_va, score, sample_weight=w)),
                   "brier": float(brier_score_loss(y_va, np.clip(score, 0, 1))), "brier_weighted": float(brier_score_loss(y_va, np.clip(score, 0, 1), sample_weight=w)),
                   "issue": params["issue"], "positives_valid": int(y_va.sum()), "positives_train": int(y_tr.sum()), "rows_train": int(len(y_tr)), "rows_valid": int(len(y_va)),
                   "inputs": int(len(cols)), "flag_under_30_valid_positives": bool(y_va.sum() < 30)}
        preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": valid["ref_day"].astype(str).to_numpy(), "label": y_va, "score": score})
        resolved = families.plain_params(model)
        resolved["train_rows_fitted"] = int(len(y_tr))
        return preds, metrics, resolved
