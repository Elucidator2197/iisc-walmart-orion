"""
evaluation.py - evaluation metrics for the Orion early-warning thesis (THESIS_GAPS T12).

Only needs numpy, pandas, scipy and scikit-learn. Every function takes plain arrays, so it does not
depend on column names inside the orion_ew package.

Quick start
-----------
1. Export the locked-week (W37) predictions (the pipeline writes artifacts/eval/w37_predictions.parquet):
       y          1 if the device filed a device-health ticket, else 0
       score      raw model score (Extra Trees vote)
       prob       calibrated probability (Platt)            [optional]
       base_*     any baseline scores, e.g. base_disk_pct     [optional]
       alt_*      competing models, e.g. alt_random_forest    [optional]
       ref_date   reference date (YYYY-MM-DD)                 [optional]
       issue_type issue type for positives, blank for controls [optional]

2. Run:
       python src/orion_ew/evaluation/evaluation.py report --pred artifacts/eval/w37_predictions.parquet \
              --neg-fraction 0.05 --days 7 --out thesis_report

   --neg-fraction = 10,000 / (number of Orion devices with no ticket in the
   period). Leave it out until you have the fleet count.

3. Or run every function on synthetic data to see the outputs:
       python src/orion_ew/evaluation/evaluation.py demo

Functions
---------
auc_with_ci, pr_auc_with_ci, bootstrap_ci, wilson_ci, precision_at_k,
fleet_adjusted_precision, prior_shift_adjust, precision_at_capacity,
tier_report, calibration_report, lead_time_table, compare_scores,
delong_test, paired_bootstrap, recall_by_group, weekday_leak_check,
agreement_report, per_class_report, topk_accuracy, frequency_baseline_topk,
mcnemar_test, retrieval_metrics, psi, psi_table
"""

from __future__ import annotations

import argparse
import math
import os
from typing import Callable, Dict, Iterable, List, Optional, Sequence

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    classification_report,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    log_loss,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.preprocessing import OneHotEncoder
from orion_ew.common.config import module_settings as _cfg

try:
    from orion_ew.common.config import RANDOM_STATE as SEED
except ImportError:  # run as a standalone script; same value as config.RANDOM_STATE
    SEED = 42

DEFAULT_KS = _cfg("evaluation", "evaluation")["DEFAULT_KS"]
DEFAULT_TIERS = _cfg("evaluation", "evaluation")["DEFAULT_TIERS"]


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _as_arrays(y, s=None):
    y = np.asarray(y).astype(int).ravel()
    if s is None:
        return y
    s = np.asarray(s, dtype=float).ravel()
    if len(y) != len(s):
        raise ValueError(f"y has {len(y)} rows but scores have {len(s)}")
    if np.isnan(s).any():
        raise ValueError("scores contain NaN; drop or impute them first")
    return y, s


def _class_weights(y, neg_fraction: Optional[float], pos_fraction: float = 1.0):
    """Per-row weights that turn the case-control sample back into the fleet.

    Each sampled negative stands for 1/neg_fraction fleet devices; each
    positive for 1/pos_fraction (1.0 when every positive device is included).
    neg_fraction may be per row (D11: other-ticket negatives are all included, fraction 1).
    """
    if neg_fraction is None:
        return np.ones(len(y))
    nf = np.asarray(neg_fraction, dtype=float)
    if not ((0 < nf) & (nf <= 1)).all() or not (0 < pos_fraction <= 1):
        raise ValueError("sampling fractions must be in (0, 1]")
    return np.where(np.asarray(y) == 1, 1.0 / pos_fraction, 1.0 / nf)


def effective_neg_fraction(y, neg_fraction):
    """One sampling fraction for all negatives (sampled / fleet devices they stand for), for prior shift."""
    neg = np.asarray(y) == 0
    nf = np.broadcast_to(np.asarray(neg_fraction, dtype=float), neg.shape)
    return float(neg.sum() / (1.0 / nf[neg]).sum())


# --------------------------------------------------------------------------
# Confidence intervals
# --------------------------------------------------------------------------

def wilson_ci(k: int, n: int, alpha: float = 0.05):
    """Wilson score interval for a proportion k/n (good for small n like P@25)."""
    if n == 0:
        return (float("nan"), float("nan"))
    z = stats.norm.ppf(1 - alpha / 2)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    lo, hi = max(0.0, centre - half), min(1.0, centre + half)
    return (float(round(lo, 12)), float(round(hi, 12)))


def bootstrap_ci(metric: Callable, y, s, n_boot: int = 2000, alpha: float = 0.05,
                 stratified: bool = True, seed: int = SEED, weights=None):
    """Percentile bootstrap CI for metric(y, s[, sample_weight]).

    Stratified resampling keeps the number of positives fixed, which matters
    when there are only a few hundred of them.
    """
    y, s = _as_arrays(y, s)
    rng = np.random.default_rng(seed)
    pos = np.flatnonzero(y == 1)
    neg = np.flatnonzero(y == 0)
    w = None if weights is None else np.asarray(weights, dtype=float)

    def call(idx):
        if w is None:
            return metric(y[idx], s[idx])
        return metric(y[idx], s[idx], sample_weight=w[idx])

    point = call(np.arange(len(y)))
    vals = []
    for _ in range(n_boot):
        if stratified:
            idx = np.concatenate([rng.choice(pos, len(pos), replace=True),
                                  rng.choice(neg, len(neg), replace=True)])
        else:
            idx = rng.integers(0, len(y), len(y))
            if y[idx].min() == y[idx].max():
                continue
        vals.append(call(idx))
    lo, hi = np.percentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"value": float(point), "ci_low": float(lo), "ci_high": float(hi),
            "n_boot": len(vals)}


def auc_with_ci(y, s, n_boot: int = 2000, seed: int = SEED):
    """ROC-AUC with a stratified bootstrap CI and the DeLong standard error."""
    y, s = _as_arrays(y, s)
    out = bootstrap_ci(roc_auc_score, y, s, n_boot=n_boot, seed=seed)
    aucs, cov = _fast_delong(s[None, :], y)
    se = float(np.sqrt(cov[0, 0]))
    out.update({"metric": "ROC-AUC", "delong_se": se,
                "delong_ci_low": float(max(0.0, aucs[0] - 1.96 * se)),
                "delong_ci_high": float(min(1.0, aucs[0] + 1.96 * se)),
                "n_pos": int(y.sum()), "n_neg": int((1 - y).sum())})
    return out


def pr_auc_with_ci(y, s, n_boot: int = 2000, seed: int = SEED, neg_fraction=None):
    """Average precision (PR-AUC) with CI. With neg_fraction, also the fleet view.

    The baseline for PR-AUC is the positive rate, not 0.5, so it is returned too.
    """
    y, s = _as_arrays(y, s)
    out = bootstrap_ci(average_precision_score, y, s, n_boot=n_boot, seed=seed)
    out.update({"metric": "PR-AUC", "base_rate": float(y.mean())})
    if neg_fraction is not None:
        w = _class_weights(y, neg_fraction)
        fleet = bootstrap_ci(average_precision_score, y, s, n_boot=n_boot,
                             seed=seed, weights=w)
        out.update({"fleet_value": fleet["value"], "fleet_ci_low": fleet["ci_low"],
                    "fleet_ci_high": fleet["ci_high"],
                    "fleet_base_rate": float((w * y).sum() / w.sum())})
    return out


# --------------------------------------------------------------------------
# DeLong test (Sun & Xu 2014 fast algorithm)
# --------------------------------------------------------------------------

def _fast_delong(scores_2d, y):
    """scores_2d: (n_models, n_samples). Returns AUCs and their covariance."""
    y = np.asarray(y).astype(int)
    order = np.argsort(-y, kind="mergesort")  # positives first
    preds = np.asarray(scores_2d, dtype=float)[:, order]
    m = int(y.sum())
    n = len(y) - m
    if m == 0 or n == 0:
        raise ValueError("need both classes for AUC")
    k = preds.shape[0]
    tx = np.empty((k, m))
    ty = np.empty((k, n))
    tz = np.empty((k, m + n))
    for r in range(k):
        tx[r] = stats.rankdata(preds[r, :m])
        ty[r] = stats.rankdata(preds[r, m:])
        tz[r] = stats.rankdata(preds[r])
    aucs = tz[:, :m].sum(axis=1) / m / n - (m + 1.0) / 2.0 / n
    v01 = (tz[:, :m] - tx) / n
    v10 = 1.0 - (tz[:, m:] - ty) / m
    sx = np.atleast_2d(np.cov(v01))
    sy = np.atleast_2d(np.cov(v10))
    return aucs, sx / m + sy / n


def delong_test(y, s1, s2):
    """Two-sided DeLong test that two correlated ROC-AUCs are equal."""
    y, s1 = _as_arrays(y, s1)
    _, s2 = _as_arrays(y, s2)
    aucs, cov = _fast_delong(np.vstack([s1, s2]), y)
    var = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
    diff = aucs[0] - aucs[1]
    if var > 1e-15:
        z = diff / math.sqrt(var)
        p = 2 * stats.norm.sf(abs(z))
    else:  # identical rankings: no difference to test
        z, p = 0.0, 1.0 if abs(diff) < 1e-12 else 0.0
    return {"auc_1": float(aucs[0]), "auc_2": float(aucs[1]),
            "diff": float(diff), "z": float(z), "p_value": float(p)}


def paired_bootstrap(metric: Callable, y, s1, s2, n_boot: int = 2000, seed: int = SEED):
    """CI and two-sided p-value for metric(y, s1) - metric(y, s2), same rows."""
    y, s1 = _as_arrays(y, s1)
    _, s2 = _as_arrays(y, s2)
    rng = np.random.default_rng(seed)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    point = metric(y, s1) - metric(y, s2)
    diffs = []
    for _ in range(n_boot):
        idx = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
        diffs.append(metric(y[idx], s1[idx]) - metric(y[idx], s2[idx]))
    diffs = np.asarray(diffs)
    p = 2 * min((diffs <= 0).mean(), (diffs >= 0).mean())
    return {"diff": float(point), "ci_low": float(np.percentile(diffs, 2.5)),
            "ci_high": float(np.percentile(diffs, 97.5)), "p_value": float(min(1.0, p))}


# --------------------------------------------------------------------------
# Ranking metrics, fleet adjustment, tiers, capacity
# --------------------------------------------------------------------------

def _desc_order(s, seed: int = SEED):
    """Indices by descending score; ties broken at random (fixed seed), never by row order (rows are often
    stored positives first, which would favour positives among tied scores)."""
    s = np.asarray(s)
    return np.lexsort((np.random.default_rng(seed).random(len(s)), -s))


def precision_at_k(y, s, ks: Iterable[int] = DEFAULT_KS):
    """P@k with Wilson CI, recall@k and lift@k on the sample as scored."""
    y, s = _as_arrays(y, s)
    order = _desc_order(s)
    ys = y[order]
    base = y.mean()
    rows = []
    for k in sorted({int(min(k, len(y))) for k in ks}):   # k > n collapses to n once (small samples)
        tp = int(ys[:k].sum())
        lo, hi = wilson_ci(tp, k)
        prec = tp / k
        rows.append({"k": k, "true_positives": tp, "precision": prec,
                     "ci_low": lo, "ci_high": hi,
                     "recall": tp / max(1, y.sum()), "lift": prec / base if base else np.nan})
    return pd.DataFrame(rows)


def prior_shift_adjust(p, neg_fraction: float, pos_fraction: float = 1.0):
    """Turn probabilities calibrated on the case-control sample into fleet terms.

    Sample odds = fleet odds * pos_fraction / neg_fraction, so
    fleet odds = sample odds * neg_fraction / pos_fraction (Saerens et al., 2002).
    Ranking is unchanged; only the probability values move.
    """
    p = np.clip(np.asarray(p, dtype=float), 1e-12, 1 - 1e-12)
    odds = p / (1 - p) * (neg_fraction / pos_fraction)
    return odds / (1 + odds)


def fleet_adjusted_precision(y, s, neg_fraction: float, ks: Iterable[int] = DEFAULT_KS,
                             thresholds: Optional[Iterable[float]] = None,
                             pos_fraction: float = 1.0):
    """Precision as it would look across the whole fleet.

    ks: precision among the top-k fleet devices (weighted walk down the ranking).
    thresholds: precision of everything scoring >= t, sample vs fleet.
    """
    y, s = _as_arrays(y, s)
    w = _class_weights(y, neg_fraction, pos_fraction)
    order = _desc_order(s)
    ys, ws = y[order], w[order]
    cw = np.cumsum(ws)
    cpos = np.cumsum(ws * ys)
    rows = []
    for k in ks:
        i = int(np.searchsorted(cw, k, side="left"))
        i = min(i, len(cw) - 1)
        rows.append({"view": "top-k fleet devices", "k_or_threshold": k,
                     "sample_rows_used": i + 1,
                     "fleet_precision": float(cpos[i] / cw[i]),
                     "sample_precision": float(ys[: i + 1].mean())})
    for t in (thresholds or []):
        mask = s >= t
        if mask.sum() == 0:
            continue
        rows.append({"view": "score >= threshold", "k_or_threshold": t,
                     "sample_rows_used": int(mask.sum()),
                     "fleet_precision": float((w * y)[mask].sum() / w[mask].sum()),
                     "sample_precision": float(y[mask].mean())})
    return pd.DataFrame(rows)


def _capacity_precision(y, s, w, budgets):
    order = _desc_order(s)
    cw, cpos = np.cumsum(w[order]), np.cumsum((w * y)[order])
    idx = np.minimum(np.searchsorted(cw, budgets, side="left"), len(cw) - 1)
    return cpos[idx] / cw[idx], cpos[idx]


def precision_at_capacity(y, s, n_days: int, alerts_per_day: Iterable[int] = (5, 10, 20, 50),
                          neg_fraction: Optional[float] = None, n_boot: int = 0, seed: int = SEED):
    """Precision if the support team can work N alerts a day for n_days.

    Uses the fleet weighting when neg_fraction is given, so 'N a day' means
    N real fleet devices, not N rows of the sample. n_boot > 0 adds a
    stratified-bootstrap 95% CI (needed at fleet scale, where each sampled
    negative stands for many devices).
    """
    y, s = _as_arrays(y, s)
    w = _class_weights(y, neg_fraction)
    alerts_per_day = list(alerts_per_day)
    budgets = np.array(alerts_per_day) * n_days
    prec, tp = _capacity_precision(y, s, w, budgets)
    total_pos = (w * y).sum()
    out = pd.DataFrame({"alerts_per_day": alerts_per_day, "alerts_total": budgets, "precision": prec,
                        "recall": tp / total_pos, "true_alerts_per_day": tp / n_days,
                        "fleet_weighted": neg_fraction is not None})
    if n_boot:
        rng = np.random.default_rng(seed)
        pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
        boots = np.array([_capacity_precision(y[i], s[i], w[i], budgets)[0] for i in (
            np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]) for _ in range(n_boot))])
        out["ci_low"], out["ci_high"] = np.percentile(boots, [2.5, 97.5], axis=0)
    return out


def tier_report(y, p, tiers: Dict[str, float] = DEFAULT_TIERS, n_days: int = 7,
                neg_fraction: Optional[float] = None):
    """Per tier: devices, precision (with Wilson CI), recall, alerts per day.

    A tier 'keeps its promise' if its precision lower bound is at or above
    the probability cut-off that defines it. With neg_fraction, the fleet
    precision and fleet alert volume are added.
    """
    y, p = _as_arrays(y, p)
    w = _class_weights(y, neg_fraction)
    cuts = sorted(tiers.items(), key=lambda kv: -kv[1])
    rows, upper = [], np.inf
    for name, cut in cuts:
        mask = (p >= cut) & (p < upper)
        n, tp = int(mask.sum()), int(y[mask].sum())
        lo, hi = wilson_ci(tp, n) if n else (np.nan, np.nan)
        row = {"tier": name, "cut_off": cut, "devices": n, "true_positives": tp,
               "precision": tp / n if n else np.nan, "ci_low": lo, "ci_high": hi,
               "recall": tp / max(1, y.sum()), "alerts_per_day": n / n_days,
               "keeps_promise": bool(n and lo >= cut)}
        if neg_fraction is not None and n:
            row["fleet_precision"] = float((w * y)[mask].sum() / w[mask].sum())
            row["fleet_alerts_per_day"] = float(w[mask].sum() / n_days)
        rows.append(row)
        upper = cut
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Calibration
# --------------------------------------------------------------------------

def calibration_report(y, p, n_bins: int = 10, strategy: str = "quantile"):
    """Brier score, log loss, ECE, MCE and the reliability table."""
    y, p = _as_arrays(y, p)
    p = np.clip(p, 1e-12, 1 - 1e-12)
    if strategy == "quantile":
        edges = np.unique(np.quantile(p, np.linspace(0, 1, n_bins + 1)))
    else:
        edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, len(edges) - 2)
    rows, ece, mce = [], 0.0, 0.0
    for b in range(len(edges) - 1):
        m = idx == b
        if not m.any():
            continue
        gap = abs(p[m].mean() - y[m].mean())
        ece += m.mean() * gap
        mce = max(mce, gap)
        rows.append({"bin": b, "lower": edges[b], "upper": edges[b + 1],
                     "count": int(m.sum()), "mean_predicted": float(p[m].mean()),
                     "observed_rate": float(y[m].mean()), "gap": float(gap)})
    summary = {"brier": float(brier_score_loss(y, p)), "log_loss": float(log_loss(y, p)),
               "ece": float(ece), "mce": float(mce),
               "mean_predicted": float(p.mean()), "observed_rate": float(y.mean())}
    return summary, pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Comparisons, groups, lead time, leak check
# --------------------------------------------------------------------------

def compare_scores(y, scores: Dict[str, Sequence[float]], reference: Optional[str] = None,
                   k: int = 25, n_boot: int = 1000, seed: int = SEED):
    """One table for many models or baselines: AUC, PR-AUC with CIs, P@k,
    and the DeLong p-value against the reference (default: best AUC)."""
    y = _as_arrays(y)
    rows = {}
    for name, s in scores.items():
        a = auc_with_ci(y, s, n_boot=n_boot, seed=seed)
        ap = pr_auc_with_ci(y, s, n_boot=n_boot, seed=seed)
        pk = precision_at_k(y, s, ks=[k]).iloc[0]
        rows[name] = {"model": name, "roc_auc": a["value"], "roc_ci_low": a["ci_low"],
                      "roc_ci_high": a["ci_high"], "pr_auc": ap["value"],
                      "pr_ci_low": ap["ci_low"], "pr_ci_high": ap["ci_high"],
                      f"p_at_{k}": pk["precision"]}
    ref = reference or max(rows, key=lambda n: rows[n]["roc_auc"])
    for name, s in scores.items():
        rows[name]["delong_p_vs_" + ref] = (
            np.nan if name == ref else delong_test(y, scores[ref], s)["p_value"])
    return pd.DataFrame(rows.values()).sort_values("roc_auc", ascending=False).reset_index(drop=True)


def recall_by_group(y, s, groups, top_k: Optional[int] = None, threshold: Optional[float] = None):
    """For each group of positives (e.g. issue type): count, recall at the
    operating point, and AUC of that group's positives against all negatives."""
    y, s = _as_arrays(y, s)
    g = pd.Series(groups).astype("object")
    g = g.where(g.notna(), None).to_numpy()   # pandas NA cannot be compared elementwise
    if top_k is not None:
        cut = np.sort(s)[::-1][min(top_k, len(s)) - 1]
        flagged = s >= cut
    elif threshold is not None:
        flagged = s >= threshold
    else:
        raise ValueError("give top_k or threshold")
    neg = y == 0
    rows = []
    for name in pd.unique(g[y == 1]):
        m = (y == 1) & (g == name)
        keep = m | neg
        rows.append({"group": name, "positives": int(m.sum()),
                     "recall": float(flagged[m].mean()),
                     "auc_vs_all_negatives": float(roc_auc_score(y[keep], s[keep]))
                     if m.sum() >= 5 else np.nan})
    return pd.DataFrame(rows).sort_values("positives", ascending=False).reset_index(drop=True)


def lead_time_table(df: pd.DataFrame, lead_col: str = "lead_days", y_col: str = "y",
                    score_col: str = "score", n_boot: int = 1000):
    """AUC and PR-AUC with CIs per lead time (one row per lead)."""
    rows = []
    for lead, part in df.groupby(lead_col):
        if part[y_col].nunique() < 2:
            continue
        a = auc_with_ci(part[y_col], part[score_col], n_boot=n_boot)
        ap = pr_auc_with_ci(part[y_col], part[score_col], n_boot=n_boot)
        rows.append({"lead_days": lead, "n_pos": a["n_pos"], "roc_auc": a["value"],
                     "roc_ci_low": a["ci_low"], "roc_ci_high": a["ci_high"],
                     "pr_auc": ap["value"], "pr_ci_low": ap["ci_low"], "pr_ci_high": ap["ci_high"]})
    return pd.DataFrame(rows)


def weekday_leak_check(y, ref_dates, n_splits: int = 5, seed: int = SEED):
    """Can the reference weekday alone predict the label? It should not.

    Cross-fitted logistic regression on one-hot weekday. An AUC CI that
    excludes 0.5 means the weekday is a hidden clue: match the controls'
    weekday distribution to the positives' and re-run.
    """
    y = _as_arrays(y)
    wd = pd.to_datetime(pd.Series(ref_dates)).dt.dayofweek.to_numpy().reshape(-1, 1)
    X = OneHotEncoder(handle_unknown="ignore").fit_transform(wd)
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    s = cross_val_predict(LogisticRegression(max_iter=1000), X, y, cv=cv,
                          method="predict_proba")[:, 1]
    out = auc_with_ci(y, s, n_boot=1000, seed=seed)
    share = pd.crosstab(wd.ravel(), y, normalize="columns")
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    share.index = [names[int(i)] for i in share.index]
    share.columns = ["controls" if c == 0 else "positives" for c in share.columns]
    share.index.name = "reference weekday"
    out["leak_suspected"] = bool(out["ci_low"] > 0.5)
    return out, share


# --------------------------------------------------------------------------
# Labels, classes, root cause
# --------------------------------------------------------------------------

def agreement_report(labels_a, labels_b):
    """Accuracy, Cohen's kappa and confusion matrix between two labellings
    (keyword rules vs human, or human vs human)."""
    a = pd.Series(labels_a).astype(str).to_numpy()
    b = pd.Series(labels_b).astype(str).to_numpy()
    classes = sorted(set(a) | set(b))
    cm = pd.DataFrame(confusion_matrix(a, b, labels=classes), index=classes, columns=classes)
    cm.index.name, cm.columns.name = "first", "second"
    return {"n": len(a), "accuracy": float((a == b).mean()),
            "cohen_kappa": float(cohen_kappa_score(a, b))}, cm


def per_class_report(y_true, y_pred):
    """Per-class precision, recall, F1 and support, plus macro and weighted F1."""
    t = pd.Series(y_true).astype(str)
    p = pd.Series(y_pred).astype(str)
    rep = pd.DataFrame(classification_report(t, p, output_dict=True, zero_division=0)).T
    summary = {"macro_f1": float(f1_score(t, p, average="macro", zero_division=0)),
               "weighted_f1": float(f1_score(t, p, average="weighted", zero_division=0)),
               "accuracy": float((t == p).mean())}
    return summary, rep


def topk_accuracy(y_true, proba, classes, ks: Iterable[int] = (1, 3)):
    """Top-k accuracy with Wilson CIs from a probability matrix (n x C)."""
    y = np.asarray(pd.Series(y_true).astype(str))
    classes = np.asarray([str(c) for c in classes])
    proba = np.asarray(proba, dtype=float)
    ranked = classes[np.argsort(-proba, axis=1)]
    out, hits = {}, {}
    for k in ks:
        h = np.array([y[i] in ranked[i, :k] for i in range(len(y))])
        lo, hi = wilson_ci(int(h.sum()), len(h))
        out[f"top{k}"] = {"value": float(h.mean()), "ci_low": float(lo), "ci_high": float(hi)}
        hits[k] = h
    return out, hits


def frequency_baseline_topk(y_true, train_labels, ks: Iterable[int] = (1, 3)):
    """The 'always guess the most common causes' baseline, ranked by
    frequency in the TRAINING labels (never the test labels)."""
    freq = pd.Series(train_labels).astype(str).value_counts()
    classes = freq.index.to_numpy()
    proba = np.tile(freq.to_numpy(dtype=float), (len(y_true), 1))
    return topk_accuracy(y_true, proba, classes, ks)


def mcnemar_test(correct_a, correct_b):
    """Exact McNemar test on paired right/wrong outcomes of two methods.

    Use it for 'model top-3 vs baseline top-3' on the same incidents.
    """
    a = np.asarray(correct_a).astype(bool)
    b = np.asarray(correct_b).astype(bool)
    only_a, only_b = int((a & ~b).sum()), int((~a & b).sum())
    n = only_a + only_b
    p = 1.0 if n == 0 else float(stats.binomtest(only_a, n, 0.5).pvalue)
    return {"a_right_b_wrong": only_a, "b_right_a_wrong": only_b,
            "accuracy_a": float(a.mean()), "accuracy_b": float(b.mean()), "p_value": p}


def retrieval_metrics(relevance: List[Sequence[bool]], ks: Iterable[int] = (1, 3, 5)):
    """Hit rate@k, precision@k, MRR and nDCG@k for ranked retrieval results.

    relevance[i] = [True/False per retrieved item, in rank order] for query i,
    e.g. True when the retrieved past incident has the same root cause.
    """
    out = {}
    rr = []
    for rel in relevance:
        rel = list(map(bool, rel))
        first = next((i for i, r in enumerate(rel) if r), None)
        rr.append(0.0 if first is None else 1.0 / (first + 1))
    out["mrr"] = float(np.mean(rr))
    for k in ks:
        hits, precs, ndcgs = [], [], []
        for rel in relevance:
            top = np.asarray(list(map(bool, rel))[:k], dtype=float)
            hits.append(float(top.any()))
            precs.append(top.sum() / k)
            dcg = (top / np.log2(np.arange(2, len(top) + 2))).sum()
            ideal = np.sort(np.asarray(list(map(bool, rel)), dtype=float))[::-1][:k]
            idcg = (ideal / np.log2(np.arange(2, len(ideal) + 2))).sum()
            ndcgs.append(dcg / idcg if idcg > 0 else 0.0)
        out[f"hit@{k}"] = float(np.mean(hits))
        out[f"precision@{k}"] = float(np.mean(precs))
        out[f"ndcg@{k}"] = float(np.mean(ndcgs))
    return out


# --------------------------------------------------------------------------
# Drift
# --------------------------------------------------------------------------

def psi(expected, actual, n_bins: int = 10, eps: float = 1e-4):
    """Population Stability Index of one feature, bins from expected quantiles.

    Conventional reading: < 0.1 stable, 0.1-0.25 moderate shift, > 0.25 shifted.
    """
    e = pd.Series(expected, dtype=float).dropna().to_numpy()
    a = pd.Series(actual, dtype=float).dropna().to_numpy()
    edges = np.unique(np.quantile(e, np.linspace(0, 1, n_bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    pe = np.histogram(e, edges)[0] / len(e) + eps
    pa = np.histogram(a, edges)[0] / len(a) + eps
    return float(((pa - pe) * np.log(pa / pe)).sum())


def psi_table(df_ref: pd.DataFrame, df_new: pd.DataFrame, features: Optional[Sequence[str]] = None):
    """PSI for every shared numeric feature, worst first."""
    feats = features or [c for c in df_ref.columns
                         if c in df_new.columns and pd.api.types.is_numeric_dtype(df_ref[c])]
    rows = [{"feature": f, "psi": psi(df_ref[f], df_new[f])} for f in feats]
    t = pd.DataFrame(rows).sort_values("psi", ascending=False).reset_index(drop=True)
    t["status"] = pd.cut(t["psi"], [-np.inf, 0.1, 0.25, np.inf],
                         labels=["stable", "moderate", "shifted"])
    return t


# --------------------------------------------------------------------------
# Report runner
# --------------------------------------------------------------------------

def _read(path: str) -> pd.DataFrame:
    if path.endswith(".parquet"):
        return pd.read_parquet(path)
    return pd.read_csv(path)


def _md(df, index=True, floatfmt=".3f", **kw) -> str:
    """Markdown table; uses `tabulate` when installed, otherwise a built-in writer."""
    try:
        return df.to_markdown(index=index, floatfmt=floatfmt, **kw)
    except ImportError:
        pass
    d = df.reset_index() if index else df

    def cell(v):
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else format(v, floatfmt)
        return str(v)
    head = "| " + " | ".join(map(str, d.columns)) + " |"
    sep = "|" + "|".join("---:" if pd.api.types.is_numeric_dtype(d[c]) else "---" for c in d.columns) + "|"
    rows = ["| " + " | ".join(cell(v) for v in r) + " |" for r in d.itertuples(index=False)]
    return "\n".join([head, sep, *rows])


def _fmt(d: dict) -> str:
    return ", ".join(f"{k} = {v:.4f}" if isinstance(v, float) else f"{k} = {v}"
                     for k, v in d.items())


def run_report(df: pd.DataFrame, out_dir: str, neg_fraction: Optional[float],
               n_days: int, n_boot: int = 2000) -> str:
    """Compute the core RQ1 tables from a predictions frame and write them out."""
    os.makedirs(out_dir, exist_ok=True)
    y = df["y"].astype(int).to_numpy()
    s = df["score"].to_numpy(dtype=float)
    lines = ["# Locked-week evaluation report", "",
             f"Rows: {len(y):,} | positives: {y.sum():,} | base rate: {y.mean():.4f}", ""]

    a = auc_with_ci(y, s, n_boot=n_boot)
    ap = pr_auc_with_ci(y, s, n_boot=n_boot, neg_fraction=neg_fraction)
    lines += ["## Ranking", "", f"- ROC-AUC: {_fmt(a)}", f"- PR-AUC: {_fmt(ap)}", ""]

    pk = precision_at_k(y, s)
    pk.to_csv(os.path.join(out_dir, "precision_at_k.csv"), index=False)
    lines += ["## Precision at k (sample)", "", _md(pk, index=False, floatfmt=".3f"), ""]

    if neg_fraction is not None:
        fp = fleet_adjusted_precision(y, s, neg_fraction)
        fp.to_csv(os.path.join(out_dir, "fleet_precision.csv"), index=False)
        cap = precision_at_capacity(y, s, n_days, neg_fraction=neg_fraction)
        cap.to_csv(os.path.join(out_dir, "capacity.csv"), index=False)
        lines += ["## Fleet-adjusted precision", "", _md(fp, index=False, floatfmt=".3f"), "",
                  "## Precision at team capacity (fleet)", "",
                  _md(cap, index=False, floatfmt=".3f"), ""]

    if "prob" in df.columns:
        p = df["prob"].to_numpy(dtype=float)
        summ, rel = calibration_report(y, p)
        rel.to_csv(os.path.join(out_dir, "reliability.csv"), index=False)
        tiers = tier_report(y, p, n_days=n_days, neg_fraction=neg_fraction)
        tiers.to_csv(os.path.join(out_dir, "tiers.csv"), index=False)
        lines += ["## Calibration", "", f"- {_fmt(summ)}", "",
                  _md(rel, index=False, floatfmt=".3f"), "",
                  "## Tiers", "", _md(tiers, index=False, floatfmt=".3f"), ""]
        if neg_fraction is not None:
            pf = prior_shift_adjust(p, neg_fraction)
            lines += [f"- Mean fleet probability after prior-shift correction: {pf.mean():.4f}", ""]

    others = {c: df[c].to_numpy(dtype=float) for c in df.columns
              if c.startswith("base_") or c.startswith("alt_")}
    if others:
        cmp = compare_scores(y, {"model": s, **others}, reference="model", n_boot=min(n_boot, 1000))
        cmp.to_csv(os.path.join(out_dir, "model_vs_baselines.csv"), index=False)
        lines += ["## Model vs baselines and alternatives", "",
                  _md(cmp, index=False, floatfmt=".3f"), ""]

    if "issue_type" in df.columns:
        grp = recall_by_group(y, s, df["issue_type"].where(df["y"] == 1), top_k=int(max(25, y.sum())))
        grp.to_csv(os.path.join(out_dir, "recall_by_issue_type.csv"), index=False)
        lines += ["## Recall by issue type (top-k = number of positives)", "",
                  _md(grp, index=False, floatfmt=".3f"), ""]

    if "ref_date" in df.columns:
        leak, share = weekday_leak_check(y, df["ref_date"])
        lines += ["## Weekday leak check", "", f"- {_fmt(leak)}", "",
                  _md(share, floatfmt=".3f"), ""]

    report = "\n".join(lines)
    with open(os.path.join(out_dir, "report.md"), "w") as f:
        f.write(report)
    return report


# --------------------------------------------------------------------------
# Synthetic demo
# --------------------------------------------------------------------------

def _synthetic(seed: int = 7):
    """A fake locked week shaped like W37: ~12,000 devices, 540 positives."""
    rng = np.random.default_rng(seed)
    n_pos, n_neg = 540, 11_401
    y = np.r_[np.ones(n_pos, int), np.zeros(n_neg, int)]
    latent = np.r_[rng.normal(0.80, 1, n_pos), rng.normal(0, 1, n_neg)]
    score = 1 / (1 + np.exp(-(latent - 2.6)))
    prob = 1 / (1 + np.exp(-(1.4 * latent - 3.6)))
    alt = 1 / (1 + np.exp(-(latent + rng.normal(0, 0.35, len(y)) - 2.6)))
    disk = np.clip(55 + 12 * latent + rng.normal(0, 15, len(y)), 0, 100)
    types = np.array(["Disk/Storage", "Performance/Slowness", "Crash/Freeze",
                      "Boot/Power", "Hardware Fault"])
    issue = np.r_[rng.choice(types, n_pos, p=[.3, .3, .2, .1, .1]), [None] * n_neg]
    dates = pd.date_range("2026-09-07", "2026-09-13")
    pos_dates = rng.choice(dates[:5], n_pos)            # tickets on weekdays
    neg_dates = rng.choice(dates, n_neg)                # controls any day
    df = pd.DataFrame({"y": y, "score": score, "prob": prob, "alt_random_forest": alt,
                       "base_disk_pct": disk, "base_random": rng.random(len(y)),
                       "issue_type": issue, "ref_date": np.r_[pos_dates, neg_dates]})
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


def run_demo(out_dir: str = "thesis_report_demo") -> None:
    df = _synthetic()
    print(run_report(df, out_dir, neg_fraction=0.05, n_days=7, n_boot=500))

    rng = np.random.default_rng(1)
    print("\n## Lead time (synthetic)")
    lt = pd.concat([df.assign(lead_days=d, score=df["score"] + rng.normal(0, 0.01 * d, len(df)))
                    for d in (1, 3, 7, 14)])
    print(_md(lead_time_table(lt, n_boot=200), index=False, floatfmt=".3f"))

    print("\n## Keyword rules vs hand labels (synthetic)")
    human = rng.choice(["Disk", "Perf", "Crash", "Other"], 400)
    rules = np.where(rng.random(400) < 0.8, human, rng.choice(["Disk", "Perf", "Crash", "Other"], 400))
    summ, cm = agreement_report(rules, human)
    print(_fmt(summ)); print(_md(cm))
    summ, rep = per_class_report(human, rules)
    print(_fmt(summ))

    print("\n## Root cause top-k vs frequency baseline (synthetic)")
    causes = np.array(["Restart", "Disk cleanup", "Hardware", "Software fix", "Driver"])
    train = rng.choice(causes, 2000, p=[.5, .2, .12, .1, .08])
    truth = rng.choice(causes, 300, p=[.5, .2, .12, .1, .08])
    proba = rng.dirichlet(np.ones(5), 300)
    for i, t in enumerate(truth):
        proba[i, list(causes).index(t)] += 0.4
    model, hits_m = topk_accuracy(truth, proba, causes)
    base, hits_b = frequency_baseline_topk(truth, train)
    print("model", model); print("baseline", base)
    print("McNemar top-3:", mcnemar_test(hits_m[3], hits_b[3]))

    print("\n## Similar-incident retrieval (synthetic)")
    rel = [list(rng.random(5) < 0.35) for _ in range(200)]
    print(retrieval_metrics(rel))

    print("\n## Drift W36 -> W37 (synthetic)")
    a = pd.DataFrame({"disk_used_mean": rng.normal(60, 10, 5000), "cpu_mean": rng.normal(30, 8, 5000)})
    b = pd.DataFrame({"disk_used_mean": rng.normal(64, 10, 5000), "cpu_mean": rng.normal(30, 8, 5000)})
    print(_md(psi_table(a, b), index=False, floatfmt=".3f"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report", help="evaluate a predictions file")
    r.add_argument("--pred", required=True, help="CSV or parquet with y, score[, prob, base_*, alt_*, ...]")
    r.add_argument("--out", default="thesis_report")
    r.add_argument("--neg-fraction", type=float, default=None,
                   help="10,000 / number of no-ticket Orion devices")
    r.add_argument("--days", type=int, default=7, help="days covered by the test period")
    r.add_argument("--n-boot", type=int, default=2000)
    d = sub.add_parser("demo", help="run every function on synthetic data")
    d.add_argument("--out", default="thesis_report_demo")
    args = ap.parse_args(argv)
    if args.cmd == "report":
        print(run_report(_read(args.pred), args.out, args.neg_fraction, args.days, args.n_boot))
    else:
        run_demo(args.out)


if __name__ == "__main__":
    main()
