"""Issue-type head: which kind of device-health problem an alerted PC has (PLAN 8.3), 5 classes, trained on the cases only.

Random forest and logistic regression on the 135 inputs (with or without the profile codes of the side file, target-encoded);
decided by macro-F1. The frame has no issue-type column: it is joined from the ticket store through the salted ticket key
(only the key is kept in the frame). Reported: macro and micro F1, confusion matrix, top-1 and top-3 accuracy, MRR, against the
frequency reference (always rank the classes by their training frequency). Ported from
_archive/old_src/orion_ew/models/issue_type.py. Settings: configs/contests/issue_type.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ew.cases import features as F
from ew.cases import frame as FR
from ew.contest.candidate import Candidate, Skip
from ew.core.privacy import key as salted_key
from ew.evaluation import metrics as M
from ew.predictor import families, profile as PR


def issue_types_by_ticket_key() -> Dict[str, str]:
    """{salted ticket key: v5 issue type} for the device-health tickets of W05 to W39."""
    t = FR.load_tickets()
    t = t[t["dh_v5"]]
    return {salted_key(n, "tk"): it for n, it in zip(t["number"], t["issue_v5"])}


class IssueTypeCandidate(Candidate):
    def __init__(self, name: str, simplicity_rank: int, cfg: Dict[str, Any], issue_map: Dict[str, str] = None):
        super().__init__(name=name, family=name, simplicity_rank=simplicity_rank, requires=("sklearn",))
        self.cfg, self.issue_map = cfg, issue_map

    def _cases(self, table: pd.DataFrame) -> pd.DataFrame:
        m = self.issue_map if self.issue_map is not None else issue_types_by_ticket_key()
        t = table[table["label"] == 1].copy()
        t["issue_type"] = t["ticket_key"].map(m)
        t = t[t["issue_type"].isin(self.cfg["study"]["classes"])]
        t.attrs.update(table.attrs)
        return t.reset_index(drop=True)

    def fit_score(self, train, valid, params, seed):
        classes = list(self.cfg["study"]["classes"])
        tr, va = self._cases(train), self._cases(valid)
        if len(tr) == 0 or len(va) == 0:
            raise Skip(f"no case with an issue type to {'train on' if len(tr) == 0 else 'score'} in this fold (train {len(tr)}, validation {len(va)})")
        profile = bool(params.get("profile_codes"))
        if profile:
            tr, va = PR.attach(tr), PR.attach(va)
        spec = self.cfg["study"]["models"][params["model"]]
        steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
        if spec["family"] in families.SCALED:
            steps.append(("scale", StandardScaler()))
        steps.append(("clf", families.make_classifier(spec["family"], dict(spec["params"]), seed)))
        model = Pipeline(steps)
        if profile:
            model = families.with_profile(model, "multiclass")
        x_tr, x_va = families.matrix(tr, profile), families.matrix(va, profile)
        base = model.fit(x_tr, tr["issue_type"].astype(str).to_numpy())
        proba_raw = base.predict_proba(x_va)
        classes_fit = base.classes_
        proba = np.zeros((len(va), len(classes)))
        for j, c in enumerate(classes_fit):
            proba[:, classes.index(str(c))] = proba_raw[:, j]
        m = M.classification_metrics(va["issue_type"].to_numpy(), proba, classes)
        freq = tr["issue_type"].value_counts()
        ref = np.tile([freq.get(c, 0) for c in classes], (len(va), 1)).astype(float)
        m["reference_top1"] = M.topk_accuracy(va["issue_type"], ref, classes)["top1"]
        m["reference_top3"] = M.topk_accuracy(va["issue_type"], ref, classes)["top3"]
        m["threshold"] = None
        m["cases_scored"] = int(len(va))
        preds = pd.DataFrame({"pc_key": va["pc_key"].to_numpy(), "ref_day": pd.to_datetime(va["ref_day"]).astype(str).to_numpy(),
                              "label": 1, "score": proba.max(axis=1), "true_class": va["issue_type"].to_numpy(),
                              "pred_class": np.asarray(classes)[proba.argmax(1)]})
        return preds, m, families.plain_params(model)


def make_issue_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: IssueTypeCandidate(c["name"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}
