"""Event triggers (Part 3 of mixed_v1): thresholds chosen on the training weeks only.

A PC raises an alert on a day when a family score (the current day's, for the whole fleet) passes the threshold of that family. The thresholds are chosen on the 70 training days (25 May .. 2 Aug), whole fleet:
the allowance of triggers is `share` (20%) of the weekly alert budget (1% or 5% of the scorable PCs of the Saturday), divided equally between the 12 families; for each family the lowest threshold is
taken whose mean number of NEW alerts per week over the 10 training weeks (an alert stays open 7 days; the PC's open tickets are not looked at here, which makes the count a little high) does not
exceed the family's allowance. The issue a trigger names is, per family, the issue with the highest weighted ROC-AUC of the family score on the training rows (among the issues the brief relates to the
family when it relates some, among all eight otherwise). Training labels are used for that choice and for nothing else; the detector itself uses no tickets.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.frame_v3b import measures as MS
from ew.frame_v3b import rows as RW
from ew.mixed import alerts as AL
from ew.mixed import features as FT
from ew.mixed import settings as S

QTAB_POINTS = 1001
N_TRAIN_WEEKS = 10


def training_auc(store: FT.Store) -> pd.DataFrame:
    """Weighted ROC-AUC of every family score for every issue and for any issue, on the training rows (frame, Saturdays W22-W31). Missing scores rank lowest."""
    rows = RW.load_rows(1, "train").reset_index(drop=True)
    X = store.lookup(rows["pc_key"], rows["ref_day"])
    w = rows["weight"].to_numpy(float)
    out = []
    for f, fam in enumerate(store.families):
        s = np.where(np.isnan(X[:, f]), -1.0, X[:, f])
        prep = MS.prep_scores(s)
        rec = {"family": fam, "rows_with_score": float(np.mean(~np.isnan(X[:, f])))}
        for i in range(S.K):
            rec[f"auc_issue{i}"] = MS.auc_ap(rows[f"t{i}"].to_numpy(float), w, prep)[0]
        rec["auc_any"] = MS.auc_ap(rows["label"].to_numpy(float), w, prep)[0]
        out.append(rec)
    return pd.DataFrame(out)


def family_issue(auc: pd.DataFrame) -> np.ndarray:
    cfg = S.families_config()["families"]
    iss = np.zeros(len(auc), dtype=np.int64)
    for f, fam in enumerate(auc["family"]):
        allowed = list(cfg[fam]["issues"]) or list(range(S.K))
        a = [auc.loc[f, f"auc_issue{i}"] for i in allowed]
        iss[f] = allowed[int(np.nanargmax(a))]
    return iss


def percentile_table(Ftr: np.ndarray) -> np.ndarray:
    """[family, 1001] quantiles of the finite training-day family scores (the reference for percentiles and for the "why")."""
    out = np.zeros((Ftr.shape[2], QTAB_POINTS))
    for f in range(Ftr.shape[2]):
        v = Ftr[:, :, f]
        v = v[np.isfinite(v)]
        out[f] = np.quantile(v, np.linspace(0.0, 1.0, QTAB_POINTS)) if len(v) else 0.0
    return out


def choose_thresholds(Ftr: np.ndarray, target: np.ndarray, log=S.log) -> Tuple[np.ndarray, np.ndarray]:
    """Per family the lowest theta whose mean weekly new alerts over the 10 training weeks is <= target[f]. Returns (theta, mean weekly alerts at theta)."""
    theta = np.zeros(Ftr.shape[2])
    got = np.zeros(Ftr.shape[2])
    for f in range(Ftr.shape[2]):
        X = np.ascontiguousarray(Ftr[:, :, f])
        v = X[np.isfinite(X)]
        sv = np.sort(v)[::-1]
        lo, hi = 0, len(sv) - 1                         # theta = sv[k]: k = 0 raises the fewest alerts
        if AL.weekly_new_alerts(X, float(sv[hi]), N_TRAIN_WEEKS).mean() <= target[f]:
            k = hi
        else:
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if AL.weekly_new_alerts(X, float(sv[mid]), N_TRAIN_WEEKS).mean() <= target[f]:
                    lo = mid
                else:
                    hi = mid
            k = lo
        theta[f] = sv[k]
        got[f] = AL.weekly_new_alerts(X, float(theta[f]), N_TRAIN_WEEKS).mean()
    return theta, got


def build(store: FT.Store, pct: float, share: float, log=S.log):
    """Triggers for a budget of `pct` % of the scorable PCs per week, using `share` of it. Returns (AL.Triggers, table of the choices)."""
    from ew.direct_daily import eligible as EL
    _, scor = EL.scorable()
    n_sat = np.array([int(scor[:, 5 + 7 * k].sum()) for k in range(N_TRAIN_WEEKS)])
    B = float(np.mean(np.rint(pct / 100.0 * n_sat)))
    nf = len(store.families)
    target = np.full(nf, share * B / nf)
    Ftr = store.day_slice(0, S.VAL_AD0 - 1)
    auc = training_auc(store)
    issue = family_issue(auc)
    qtab = percentile_table(Ftr)
    theta, got = choose_thresholds(Ftr, target)
    tab = pd.DataFrame({"family": store.families, "label": [S.families_config()["families"][f]["label"] for f in store.families], "issue_named": [S.ISSUES[i] for i in issue],
                        "training_auc_of_that_issue": [auc.loc[f, f"auc_issue{i}"] for f, i in enumerate(issue)], "threshold": theta, "training_percentile_of_threshold": [float(np.searchsorted(qtab[f], theta[f]) / QTAB_POINTS) for f in range(nf)],
                        "allowance_alerts_per_week": target, "training_alerts_per_week": got, "budget_pct": pct, "share_of_budget": share, "weekly_budget_training_mean": B})
    log(f"triggers {pct:g}% x {share:g}: weekly budget {B:,.0f}, allowance {share * B:,.0f} ({target[0]:,.0f} per family), training alerts per week {got.sum():,.0f}")
    return AL.Triggers(theta, issue, qtab, share), tab, auc
