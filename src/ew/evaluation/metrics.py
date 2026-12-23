"""Every measure of PLAN 7.4 that applies to predictions, from a score per row.

Inputs are plain arrays (or the validation table of a fold: label, weight, known_problem, ticket_opened, ref_day).
Measures: ROC-AUC, PR-AUC, precision at the top fraction (5%), macro and micro F1 with the confusion matrix at the
best-F1 threshold, the High and Elevated tier confusion matrices (true and false positives and negatives), Recall@k
and Precision@k on the weekly list, Brier score, lead time, false alarms per 1,000 PC-days at three operating points
(top 5%, best F1, the weekly list), top-1 and top-3 accuracy and MRR for classifiers and retrieval.
Ties are broken by a fixed-seed random order, never by row order (rows are often stored cases first).
The weekly list: the rows of one validation week, known-problem rows removed, the 50 highest scores; High = the first
10, Elevated = the next 40. Rows stand for PC-days; a row's weight is the number of fleet PC-days it represents
(1 / sampling rate), so false alarms per 1,000 PC-days use weights. Settings: the `thresholds` block of the contest YAML.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, f1_score, precision_recall_curve, roc_auc_score

SEED = 0


def desc_order(s: np.ndarray, seed: int = SEED) -> np.ndarray:
    """Indices by descending score; ties broken at random with a fixed seed."""
    s = np.asarray(s, dtype=float)
    return np.lexsort((np.random.default_rng(seed).random(len(s)), -s))


def _arr(y, s=None, w=None):
    y = np.asarray(y).astype(int)
    out = [y]
    if s is not None:
        out.append(np.asarray(s, dtype=float))
    if w is not None:
        out.append(np.asarray(w, dtype=float))
    return out


def roc_auc(y, s) -> float:
    y, s = _arr(y, s)
    return float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else float("nan")


def pr_auc(y, s) -> float:
    y, s = _arr(y, s)
    return float(average_precision_score(y, s)) if y.sum() > 0 else float("nan")


def precision_at_fraction(y, s, fraction: float) -> float:
    """Precision among the top `fraction` of rows by score (at least one row)."""
    y, s = _arr(y, s)
    k = max(1, int(round(fraction * len(y))))
    return float(y[desc_order(s)[:k]].mean())


def precision_at_k(y, s, k: int) -> float:
    y, s = _arr(y, s)
    k = min(k, len(y))
    return float(y[desc_order(s)[:k]].mean())


def recall_at_k(y, s, k: int) -> float:
    y, s = _arr(y, s)
    return float(y[desc_order(s)[:min(k, len(y))]].sum() / max(1, y.sum()))


def confusion(y, pred) -> List[List[int]]:
    """[[tn, fp], [fn, tp]]"""
    y, pred = np.asarray(y).astype(int), np.asarray(pred).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    return [[tn, fp], [fn, tp]]


def best_f1_threshold(y, s) -> Dict[str, float]:
    """Threshold that maximises the F1 of the positive class (score >= threshold is an alert)."""
    y, s = _arr(y, s)
    if y.sum() == 0:
        return {"threshold": float("inf"), "f1": 0.0}
    p, r, thr = precision_recall_curve(y, s)
    f1 = 2 * p[:-1] * r[:-1] / np.maximum(p[:-1] + r[:-1], 1e-12)
    i = int(np.argmax(f1))
    return {"threshold": float(thr[i]), "f1": float(f1[i])}


def f1_scores(y, pred) -> Dict[str, float]:
    y, pred = np.asarray(y).astype(int), np.asarray(pred).astype(int)
    return {"f1_macro": float(f1_score(y, pred, average="macro", labels=[0, 1], zero_division=0)),
            "f1_micro": float(f1_score(y, pred, average="micro", labels=[0, 1], zero_division=0))}


def weekly_list(score: np.ndarray, known: Optional[np.ndarray], size: int) -> np.ndarray:
    """Row indices of the weekly list: known-problem rows removed, then the `size` highest scores."""
    score = np.asarray(score, dtype=float)
    order = desc_order(score)
    if known is not None:
        order = order[~np.asarray(known, dtype=bool)[order]]
    return order[:size]


def tier_confusion(y, order: np.ndarray, start: int, stop: int, n: int) -> Dict[str, int]:
    """Confusion counts of one tier: alerted = list positions start..stop-1 of the weekly list."""
    y = np.asarray(y).astype(int)
    alerted = np.zeros(n, bool)
    alerted[order[start:stop]] = True
    c = confusion(y, alerted)
    return {"tn": c[0][0], "fp": c[0][1], "fn": c[1][0], "tp": c[1][1]}


def lead_time_days(ref_day, ticket_opened, mask) -> Dict[str, float]:
    """Days from the reference day (alert) to the ticket for the cases that were alerted."""
    r = pd.to_datetime(pd.Series(ref_day)).dt.normalize()
    t = pd.to_datetime(pd.Series(ticket_opened)).dt.normalize()
    d = (t - r).dt.days.to_numpy(dtype=float)[np.asarray(mask, dtype=bool)]
    d = d[~np.isnan(d)]
    return {"lead_time_median_days": float(np.median(d)) if len(d) else float("nan"),
            "lead_time_mean_days": float(np.mean(d)) if len(d) else float("nan"), "lead_time_n": int(len(d))}


def false_alarms_per_1000_pc_days(y, alerted, w, days: float = 1.0) -> float:
    """Alerts on rows that are not cases, weighted, per 1,000 PC-days (the weighted rows stand for the fleet)."""
    y, alerted, w = np.asarray(y).astype(int), np.asarray(alerted, dtype=bool), np.asarray(w, dtype=float)
    return float(1000.0 * w[alerted & (y == 0)].sum() / (w.sum() * days)) if w.sum() > 0 else float("nan")


def fleet_precision(y, s, w, share: float) -> float:
    """Weighted precision in the top `share` of the fleet (weights = fleet PC-days each row stands for)."""
    y, s, w = _arr(y, s, w)
    o = desc_order(s)
    cw = np.cumsum(w[o]) / w.sum()
    top = o[: max(1, int(np.searchsorted(cw, share)) + 1)]
    return float((y[top] * w[top]).sum() / w[top].sum())


def fold_metrics(valid: pd.DataFrame, score, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """All prediction measures of one validation week / fold, JSON-ready, with the thresholds used.

    valid needs label and weight; known_problem, ticket_opened and ref_day are used when present.
    cfg is the contest `thresholds` block.
    """
    y = valid["label"].to_numpy(int)
    s = np.asarray(score, dtype=float)
    w = valid["weight"].to_numpy(float) if "weight" in valid else np.ones(len(y))
    known = valid["known_problem"].to_numpy(bool) if "known_problem" in valid else None
    n = len(y)
    frac = float(cfg["top_fraction"])
    size, hi, el = int(cfg["list_size"]), int(cfg["high_size"]), int(cfg["elevated_size"])

    best = best_f1_threshold(y, s)
    pred_best = s >= best["threshold"]
    k5 = max(1, int(round(frac * n)))
    order = desc_order(s)
    top5 = np.zeros(n, bool)
    top5[order[:k5]] = True
    lst = weekly_list(s, known, size)
    in_list = np.zeros(n, bool)
    in_list[lst] = True

    m: Dict[str, Any] = {
        "roc_auc": roc_auc(y, s), "pr_auc": pr_auc(y, s),
        "precision_at_top_fraction": precision_at_fraction(y, s, frac), "top_fraction": frac,
        "threshold": best["threshold"], "threshold_rule": "best F1 of the positive class",
        "f1_best": best["f1"], **f1_scores(y, pred_best), "confusion_matrix": confusion(y, pred_best),
        "top_fraction_threshold": float(s[order[k5 - 1]]), "confusion_matrix_top_fraction": confusion(y, top5),
        "tier_high": tier_confusion(y, lst, 0, hi, n), "tier_elevated": tier_confusion(y, lst, hi, hi + el, n),
        "brier": float(brier_score_loss(y, np.clip(s, 0, 1))) if 0 <= s.min() and s.max() <= 1 else float("nan"),
        "fleet_precision_top_share": fleet_precision(y, s, w, float(cfg["fleet_share"])),
        "cases": int(y.sum()), "rows": int(n), "list_known_problem_rows_removed": int(known.sum()) if known is not None else 0,
    }
    for k in cfg["recall_ks"]:
        kk = min(int(k), len(lst))
        tp = int(y[lst[:kk]].sum())
        m[f"recall_at_{k}"] = float(tp / max(1, y.sum()))
        m[f"precision_at_{k}"] = float(tp / max(1, kk))
    if s.min() >= 0 and s.max() <= 1:
        m["brier_weighted"] = float(np.average((s - y) ** 2, weights=w))
    m["false_alarms_per_1000_pc_days_top_fraction"] = false_alarms_per_1000_pc_days(y, top5, w)
    m["false_alarms_per_1000_pc_days_best_f1"] = false_alarms_per_1000_pc_days(y, pred_best, w)
    m["false_alarms_per_1000_pc_days_list"] = false_alarms_per_1000_pc_days(y, in_list, w, days=7.0)
    if "ticket_opened" in valid and "ref_day" in valid:
        m.update(lead_time_days(valid["ref_day"], valid["ticket_opened"], top5 & (y == 1)))
    return m


# ---------------------------------------------------------------------------------------------- classifiers
def topk_accuracy(y_true: Sequence, proba: np.ndarray, classes: Sequence, ks: Iterable[int] = (1, 3)) -> Dict[str, float]:
    """Share of rows whose true class is among the k highest probabilities."""
    y = np.asarray([str(v) for v in y_true])
    classes = np.asarray([str(c) for c in classes])
    ranked = classes[np.argsort(-np.asarray(proba, dtype=float), axis=1, kind="mergesort")]
    return {f"top{k}": float(np.mean([y[i] in ranked[i, :k] for i in range(len(y))])) for k in ks}


def mrr(ranked_relevance: Sequence[Sequence[bool]]) -> float:
    """Mean reciprocal rank of the first relevant item per query (0 when none)."""
    rr = []
    for rel in ranked_relevance:
        first = next((i for i, r in enumerate(rel) if r), None)
        rr.append(0.0 if first is None else 1.0 / (first + 1))
    return float(np.mean(rr)) if rr else float("nan")


def classification_metrics(y_true: Sequence, proba: np.ndarray, classes: Sequence) -> Dict[str, Any]:
    """Macro and micro F1, confusion matrix, top-1 and top-3 accuracy, MRR of the true class's rank."""
    classes = [str(c) for c in classes]
    y = np.asarray([str(v) for v in y_true])
    pred = np.asarray(classes)[np.argmax(proba, axis=1)]
    ranks = []
    order = np.argsort(-np.asarray(proba, dtype=float), axis=1, kind="mergesort")
    for i in range(len(y)):
        ranked = [classes[j] for j in order[i]]
        ranks.append([c == y[i] for c in ranked])
    from sklearn.metrics import confusion_matrix
    return {"f1_macro": float(f1_score(y, pred, average="macro", labels=classes, zero_division=0)),
            "f1_micro": float(f1_score(y, pred, average="micro", labels=classes, zero_division=0)),
            **topk_accuracy(y, proba, classes), "mrr": mrr(ranks), "classes": classes,
            "confusion_matrix": confusion_matrix(y, pred, labels=classes).tolist()}
