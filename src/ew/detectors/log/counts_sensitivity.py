"""Sensitivity of the count-detector contest to rows without counts (AG7, AG6 decision 2).

The event-ID count detectors are normal numeric inputs with no missing-flag, and the contest scores only the rows that have counts (a row without counts
has a declared-missing score). This check reads the stored predictions of the contest and, for every setting and fold, computes the ROC-AUC on the rows with
counts only and on all rows, where a row without counts takes the lowest score of that fold's file (it is treated as the least risky). Per setting the
means over the folds are compared, and so are the two winners (highest mean, simpler setting on a tie within the margin). Saved to
results/eda/log_counts_sensitivity.csv. `stop` is True, and the caller must stop and report, if the winner changes or any setting's mean moves by more than
`tolerance` (0.006, about the seed noise). Settings: `selection.margin` of log_detectors.yaml and the `tolerance` argument.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from ew.contest import selector
from ew.core import paths
from ew.evaluation import metrics as M


def per_job(contest: str, rows: pd.DataFrame, scale: str) -> pd.DataFrame:
    """One line per ok job: setting, fold, AUC on rows with counts, AUC on all rows, row counts."""
    out = []
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")]
    for r in ok.itertuples():
        p = pd.read_parquet(paths.get_prediction_path(contest, r.key), columns=["label", "score"])
        y, s = p["label"].to_numpy(int), p["score"].to_numpy(float)
        has = ~np.isnan(s)
        filled = np.where(has, s, (np.nanmin(s) - 1.0) if has.any() else 0.0)
        two = lambda yy: 0 < yy.sum() < len(yy)                                   # noqa: E731
        out.append({"candidate": r.candidate, "setting": json.dumps(json.loads(r.params_json)["setting"], sort_keys=True), "fold": r.fold, "seed": r.seed,
                    "rows": int(len(s)), "rows_with_counts": int(has.sum()), "auc_counts_only": M.roc_auc(y[has], s[has]) if has.any() and two(y[has]) else float("nan"),
                    "auc_all_rows": M.roc_auc(y, filled) if two(y) else float("nan")})
    return pd.DataFrame(out)


def run(contest: str, rows: pd.DataFrame, scale: str, margin: float, tolerance: float = 0.006, simplicity: Optional[Dict[str, int]] = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """The sensitivity table (one line per setting), the verdict, and the file written."""
    jobs = per_job(contest, rows, scale)
    if jobs.empty:
        return jobs, {"stop": False, "reason": "no ok rows", "winner_counts_only": None, "winner_all_rows": None}
    t = jobs.groupby(["candidate", "setting"]).agg(folds=("fold", "nunique"), auc_counts_only=("auc_counts_only", "mean"), auc_all_rows=("auc_all_rows", "mean"),
                                                   rows=("rows", "sum"), rows_with_counts=("rows_with_counts", "sum")).reset_index()
    t["difference"] = t["auc_all_rows"] - t["auc_counts_only"]
    t["share_rows_with_counts"] = t["rows_with_counts"] / t["rows"]
    t["exceeds_tolerance"] = t["difference"].abs() > tolerance
    rank = simplicity or {}

    def winner(col: str) -> str:
        d = t.dropna(subset=[col])
        if d.empty:
            return ""
        best = d[col].max()
        near = d[best - d[col] < margin]
        pick = near.assign(r=near["candidate"].map(lambda c: rank.get(c, 1))).sort_values(["r", col], ascending=[True, False]).iloc[0]
        return f"{pick['candidate']}|{pick['setting']}"
    w1, w2 = winner("auc_counts_only"), winner("auc_all_rows")
    t["winner_counts_only"], t["winner_all_rows"] = w1, w2
    stop = bool(w1 != w2 or t["exceeds_tolerance"].any())
    reason = []
    if w1 != w2:
        reason.append("the winner changes between the two populations")
    if t["exceeds_tolerance"].any():
        reason.append(f"{int(t['exceeds_tolerance'].sum())} setting(s) move by more than {tolerance}")
    p = paths.get_log_counts_sensitivity_path(scale)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    t.to_csv(tmp, index=False)
    tmp.replace(p)
    return t, {"stop": stop, "reason": "; ".join(reason) or "winner unchanged, no setting moves by more than the tolerance",
               "winner_counts_only": w1, "winner_all_rows": w2, "max_abs_difference": float(t["difference"].abs().max()), "file": str(p)}
