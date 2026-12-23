"""The measures of one scored locked set (PLAN 7.4): what a validation fold gets (ew.evaluation.metrics.fold_metrics) on the whole set and on each of its weeks, the
ROC-AUC and PR-AUC on the PCs the models had seen in training and on those they had not, and the Brier scores of the calibrated probability.

Rows with no score (A declares a row missing when none of its detectors can score it) are left out of every measure and counted in `rows_scored` and `rows_missing`.
The thresholds block is the one of the contest named in configs/freeze.yaml (locked.thresholds_from), so every number is worked out the way the validation rows were.
Nothing is fitted or chosen here.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.evaluation import metrics as M


def subset_measures(y, s) -> Dict[str, Any]:
    """Rows, cases, ROC-AUC and PR-AUC of a subset of rows (NaN when the subset holds one class only)."""
    y = np.asarray(y).astype(int)
    return {"rows": int(len(y)), "cases": int(y.sum()), "roc_auc": M.roc_auc(y, s) if len(y) else float("nan"), "pr_auc": M.pr_auc(y, s) if len(y) else float("nan")}


def calibrated_measures(y, risk, w) -> Dict[str, Any]:
    """Brier score (plain and weighted) of the calibrated probability, and its mean beside the share of cases (weighted: the fleet's)."""
    y, risk, w = np.asarray(y, dtype=float), np.asarray(risk, dtype=float), np.asarray(w, dtype=float)
    if not len(y):
        return {}
    return {"brier": float(np.mean((risk - y) ** 2)), "brier_weighted": float(np.average((risk - y) ** 2, weights=w)), "mean_risk": float(np.mean(risk)),
            "mean_risk_weighted": float(np.average(risk, weights=w)), "case_share": float(np.mean(y)), "case_share_weighted": float(np.average(y, weights=w))}


def measures(table: pd.DataFrame, raw, risk, thresholds: Dict[str, Any], weeks: List[str]) -> Dict[str, Any]:
    """All measures of one set for one model: the fold measures of the scored rows, then per_week, seen, unseen, calibrated and known_problem blocks."""
    raw, risk = np.asarray(raw, dtype=float), np.asarray(risk, dtype=float)
    ok = ~np.isnan(raw)
    if not ok.any():
        raise ValueError("no row of the set has a score: the model cannot judge this set")
    sub = table[ok].reset_index(drop=True)
    s, r = raw[ok], risk[ok]
    out: Dict[str, Any] = M.fold_metrics(sub, s, thresholds)
    out["rows_scored"], out["rows_missing"] = int(ok.sum()), int((~ok).sum())
    out["per_week"] = {}
    for wk in weeks:
        m = (sub["week"] == wk).to_numpy()
        out["per_week"][wk] = M.fold_metrics(sub[m].reset_index(drop=True), s[m], thresholds) if m.any() else {"rows": 0, "cases": 0}
    seen = sub["seen"].to_numpy(bool)
    out["seen"], out["unseen"] = subset_measures(sub["label"][seen], s[seen]), subset_measures(sub["label"][~seen], s[~seen])
    out["calibrated"] = calibrated_measures(sub["label"], r, sub["weight"])
    known = sub["known_problem"].to_numpy(bool)
    out["known_problem"] = {"rows": int(known.sum()), "cases": int(sub["label"][known].sum())}
    return out
