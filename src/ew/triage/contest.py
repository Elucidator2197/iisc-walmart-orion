"""The ticket-triage contest (PLAN 8.6, Tier 2): the 16 earlier ways of fusing the ticket text score with the telemetry risk, each a setting, decided by ROC-AUC.

One candidate per family of ways (single_signal, weighted_average, rank_average, calibrated_average, stacking, rule); one setting per way (ew.triage.fusions.METHODS lists the 16).
A job fits the fusion on the training tickets of a fold (their text score and telemetry risk are out of fold, ew.triage.data) and scores the validation tickets of the week.
The reference is `text_only` (the plan: text alone tied for first). Reported per fold: ROC-AUC (selection), PR-AUC, Brier score, precision in the top `list_size` and the ROC-AUC of
each single signal on the same tickets. The decision is the generic selector (tie rule by the simplicity rank of the family, then the switching rule against the reference).
Differences from the earlier study (docs/build_log/STEP3B_item2_notes.md): its folds were 5 x 5 repeated device-grouped cross-validation and its choice the one-standard-error rule;
here the folds are the four forward weeks and the choice is the project's tie and switching rules. The code hash of a row covers this file; ew/triage/data.py and fusions.py are part of
the frame hash of the provider, so a change in either makes every stored row stale.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from ew.evaluation import metrics as M
from ew.contest.candidate import Candidate, Skip
from ew.triage import fusions as FU

NEEDS_BOTH_CLASSES = {"weighted_average", "rank_average", "calibrated_average", "stacking"}


def precision_at(y: np.ndarray, score: np.ndarray, k: int) -> float:
    order = np.argsort(-score, kind="mergesort")[:k]
    return float(y[order].mean()) if len(order) else float("nan")


class TriageCandidate(Candidate):
    """One family of fusion ways; the setting names the way."""

    def __init__(self, family: str, simplicity_rank: int, cfg: Dict[str, Any]):
        super().__init__(name=family, family=family, simplicity_rank=simplicity_rank, requires=("sklearn",))
        self.cfg, self.list_size = cfg, int(cfg["tickets"]["list_size"])

    def fit_score(self, train, valid, params, seed):
        ok_tr = train[["text", "telemetry"]].notna().all(axis=1).to_numpy()
        ok_va = valid[["text", "telemetry"]].notna().all(axis=1).to_numpy()
        tr, va = train[ok_tr].reset_index(drop=True), valid[ok_va].reset_index(drop=True)
        if len(va) == 0:
            raise Skip("no validation ticket with both scores in this fold (nothing to score)")
        y_va = va["label"].to_numpy(int)
        if len(np.unique(y_va)) < 2:
            raise Skip(f"the {len(va)} validation tickets are all of one fix kind: ROC-AUC is undefined")
        y_tr = tr["label"].to_numpy(int)
        if self.name in NEEDS_BOTH_CLASSES and len(np.unique(y_tr)) < 2:
            raise Skip(f"the {len(tr)} training tickets are all of one fix kind: {self.name} cannot be fitted")
        fus = FU.build(self.name, params, seed)
        fus.fit(tr["text"].to_numpy(float), tr["telemetry"].to_numpy(float), y_tr)
        a, b = va["text"].to_numpy(float), va["telemetry"].to_numpy(float)
        score = np.clip(fus.score(a, b), 0.0, 1.0)
        m: Dict[str, Any] = {"roc_auc": float(roc_auc_score(y_va, score)), "pr_auc": float(average_precision_score(y_va, score)), "brier": float(np.mean((score - y_va) ** 2)),
                             "precision_at_list": precision_at(y_va, score, self.list_size), "list_size": self.list_size,
                             "text_roc_auc": float(roc_auc_score(y_va, a)), "telemetry_roc_auc": float(roc_auc_score(y_va, b)),
                             "n_valid_tickets": int(len(va)), "n_train_tickets": int(len(tr)), "valid_positive_share": float(y_va.mean()),
                             "n_valid_without_score": int((~ok_va).sum()), "n_train_without_score": int((~ok_tr).sum())}
        thr = M.best_f1_threshold(y_tr, np.clip(fus.score(tr["text"].to_numpy(float), tr["telemetry"].to_numpy(float)), 0.0, 1.0))["threshold"]      # STEP 3C: the alarm threshold comes from the training tickets only
        pred = (score >= thr).astype(int) if np.isfinite(thr) else np.zeros(len(score), int)
        m.update({"threshold": float(thr), "threshold_rule": "best F1 on the training tickets (score >= threshold is a triage alert)", "confusion_matrix": M.confusion(y_va, pred),
                  **M.f1_scores(y_va, pred), "rows": int(len(va)), "cases": int(y_va.sum())})
        preds = pd.DataFrame({"pc_key": va["pc_key"].to_numpy(), "ref_day": pd.to_datetime(va["ref_day"]).astype(str).to_numpy(), "label": y_va, "score": score})
        return preds, m, fus.resolved_params()


def make_triage_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: TriageCandidate(c["name"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}
