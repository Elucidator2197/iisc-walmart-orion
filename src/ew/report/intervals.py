"""Intervals and tests worked out from the saved validation predictions of the layer winners (PLAN 7.5): the 95 percent bootstrap interval of the ROC-AUC of a fold, the interval of
the mean over folds (the draws of the folds averaged resample by resample), the DeLong test of two layers on the same rows, and the interval of the mean gain of one layer over
another. The settings (500 resamples, seed, alpha) are those of configs/evaluation.yaml, read by ew.evaluation.significance. Predictions of one seed are used, the one named by
`curve_seed` (the lowest seed present when it has no row), so that an interval belongs to the number beside it. A fold that holds one class only has no ROC-AUC and is left out.
Rows of two layers are matched on (pc_key, ref_day); rows without a score are dropped.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from ew.evaluation import significance as SG
from ew.report import aggregate as AG
from ew.report.context import Ctx
from ew.report.layers import Group


@dataclass
class FoldScores:
    """The saved predictions of one group in one fold."""
    fold: str
    cite: str
    key: str
    contest: str
    y: np.ndarray
    s: np.ndarray
    ids: pd.Index
    draws: Optional[np.ndarray] = None

    @property
    def auc(self) -> float:
        return float(roc_auc_score(self.y, self.s))

    @property
    def cases(self) -> int:
        return int(self.y.sum())


def fold_scores(ctx: Ctx, group: Group) -> Dict[str, FoldScores]:
    """{fold: FoldScores} of a group at the curve seed; folds with one class only or no score are left out."""
    k = ("fold_scores", group.id)
    if k in ctx.memo:
        return ctx.memo[k]
    out: Dict[str, FoldScores] = {}
    if group.has_rows:
        rows = AG.first_seed(group.rows, int(ctx.rep["curve_seed"]))
        for r in rows.itertuples(index=False):
            p = ctx.src.predictions(group.contest, str(r.key))
            p = p[np.isfinite(p["score"].to_numpy(dtype=float))]
            y = p["label"].to_numpy(int)
            if len(y) == 0 or y.sum() == 0 or y.sum() == len(y):
                continue
            ids = pd.MultiIndex.from_arrays([p["pc_key"].astype(str).to_numpy(), p["ref_day"].astype(str).to_numpy()])
            out[str(r.fold)] = FoldScores(str(r.fold), r.cite, str(r.key), group.contest, y, p["score"].to_numpy(dtype=float), ids)
    ctx.memo[k] = dict(sorted(out.items()))
    return ctx.memo[k]


def with_draws(fs: FoldScores) -> FoldScores:
    if fs.draws is None:
        fs.draws = SG.bootstrap_auc_samples(fs.y, fs.s)
    return fs


def fold_interval(fs: FoldScores) -> Dict[str, float]:
    """The ROC-AUC of the fold and its 95 percent bootstrap interval."""
    return {"auc": fs.auc, **SG.interval(with_draws(fs).draws)}


def mean_interval(folds: Dict[str, FoldScores]) -> Optional[Dict[str, Any]]:
    """The mean over folds of the ROC-AUC with the interval of that mean: the folds' resample draws averaged resample by resample."""
    if not folds:
        return None
    for f in folds.values():
        with_draws(f)
    mean_draws = np.mean([f.draws for f in folds.values()], axis=0)
    return {"auc": float(np.mean([f.auc for f in folds.values()])), **SG.interval(mean_draws), "folds": len(folds), "cites": [f.cite for f in folds.values()]}


def _aligned(a: FoldScores, b: FoldScores) -> Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """(label, score a, score b) on the rows both groups scored in the fold; None when they share no row or the shared rows hold one class only."""
    da = pd.DataFrame({"y": a.y, "a": a.s}, index=a.ids)
    db = pd.DataFrame({"b": b.s}, index=b.ids)
    da = da[~da.index.duplicated(keep="first")]
    db = db[~db.index.duplicated(keep="first")]
    j = da.join(db, how="inner")
    if len(j) == 0 or j["y"].sum() == 0 or j["y"].sum() == len(j):
        return None
    return j["y"].to_numpy(int), j["a"].to_numpy(float), j["b"].to_numpy(float)


def paired(a_folds: Dict[str, FoldScores], b_folds: Dict[str, FoldScores]) -> Dict[str, Any]:
    """Per fold both groups scored: the two ROC-AUCs on the shared rows, their difference and the DeLong p-value; over those folds: the mean gain with its bootstrap
    interval and the number of folds where a is ahead."""
    per: List[Dict[str, Any]] = []
    sets: List[Dict[str, np.ndarray]] = []
    for fold in sorted(set(a_folds) & set(b_folds)):
        al = _aligned(a_folds[fold], b_folds[fold])
        if al is None:
            continue
        y, sa, sb = al
        d = SG.delong_test(y, sa, sb)
        per.append({"fold": fold, "rows": int(len(y)), "cases": int(y.sum()), "auc_a": d["auc_1"], "auc_b": d["auc_2"], "diff": d["diff"], "p_value": d["p_value"],
                    "cites": [a_folds[fold].cite, b_folds[fold].cite]})
        sets.append({"y": y, "a": sa, "b": sb})
    out: Dict[str, Any] = {"folds": per, "overall": None}
    if per:
        g = SG.paired_gain_ci(sets)
        out["overall"] = {"mean_gain": g["mean_gain"], "ci_low": g["ci_low"], "ci_high": g["ci_high"], "better_folds": g["better_folds"], "folds": len(per),
                          "cites": [c for p in per for c in p["cites"]]}
    return out
