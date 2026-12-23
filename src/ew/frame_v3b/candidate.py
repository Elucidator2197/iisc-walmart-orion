"""Candidate of the contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits) contest: one model per issue, for the arm and scaling of the frame variant (see ew.frame_v3b.provider; logistic regression is fitted with L-BFGS, see ew.frame_v3b.models). A job is a setting with an `issue`; it fits on the
training rows of the fold and scores the validation rows of the fold (W32-W36, or two training weeks for an out-of-fold calibration fold)."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score

from ew.contest.candidate import Candidate, Skip
from ew.core import config
from ew.frame_v3b import models as MD
from ew.predictor import families


class FrameV3bCandidate(Candidate):
    def __init__(self, family: str, simplicity_rank: int):
        super().__init__(name=family, family=family, simplicity_rank=simplicity_rank, requires=("sklearn",) if family != "xgboost" else ("xgboost",))
        self.targets = list(config.load_contest_config("frame_v3b")["tickets"]["target_issues"])

    def fit_score(self, train: pd.DataFrame, valid: pd.DataFrame, params: Dict[str, Any], seed: int):
        i = self.targets.index(params["issue"])
        lab = f"t{i}"
        cols = MD.input_columns(train)
        y_tr, y_va = train[lab].to_numpy(int), valid[lab].to_numpy(int)
        if y_tr.sum() < 3 or (y_tr == 0).sum() < 3:
            raise Skip(f"the training rows hold {int((y_tr == 0).sum())} healthy and {int(y_tr.sum())} positive rows of {params['issue']}: both classes need at least 3")
        if len(y_va) == 0:
            raise Skip("no validation rows")
        model, (score,) = MD.fit_predict(train, cols, lab, self.family, params, seed, [valid])
        w = valid["weight"].to_numpy(float)
        has_pos = 0 < y_va.sum() < len(y_va)
        metrics = {"roc_auc": float(roc_auc_score(y_va, score)) if has_pos else 0.5,
                   "roc_auc_weighted": float(roc_auc_score(y_va, score, sample_weight=w)) if has_pos else 0.5,
                   "brier": float(brier_score_loss(y_va, np.clip(score, 0, 1))), "brier_weighted": float(brier_score_loss(y_va, np.clip(score, 0, 1), sample_weight=w)),
                   "issue": params["issue"], "positives_valid": int(y_va.sum()), "positives_train": int(y_tr.sum()), "rows_train": int(len(y_tr)), "rows_valid": int(len(y_va)),
                   "inputs": int(len(cols)), "flag_under_30_valid_positives": bool(y_va.sum() < 30), "auc_defined": bool(has_pos)}
        preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": valid["ref_day"].astype(str).to_numpy(), "label": y_va, "score": score, "weight": w})
        resolved = families.plain_params(model)
        resolved["train_rows_fitted"] = int(len(y_tr))
        return preds, metrics, resolved
