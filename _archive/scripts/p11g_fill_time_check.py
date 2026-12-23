#!/usr/bin/env python3
"""Prompt 11g (step 6 add-on, user request): does the donor fill of an empty reading mark time?

cpu_queue is empty at the source before W31 (G0.11), so in R1 its 9 summaries are missing for the whole window on the
W05-W30 rows and the v5.3 MissingAsMissing fill copies them from a random row that has them. If the filled values still
told the model which weeks a row comes from, the fill would carry time (and through the case rate per week, label)
information. Check: a Hist Gradient Boosting classifier (library defaults, random_state 0) predicts 'row from W05-W30'
vs 'row from W31-W39' from the reading's 9 summaries alone, as the model sees them (filled once with donors from every
row that has the reading, seed C.RANDOM_STATE as in the served fill); ROC-AUC by 5-fold stratified cross-validation
(seed 0). The same for cpu_util, cpu_kernel and mem_util, whose data start in Feb 2026: target 'the row's window
contains days before 1 Feb 2026'. Rows filled per reading are counted; for contrast the AUC on the unfilled rows only.
Writes runs/2026-10-25_11g/fill_time_check.json and results rows.
"""

import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402
from orion_ew.common import config as C  # noqa: E402

STUDY = "11g step 6 add-ons: does the cpu_queue fill mark time"
SRC = "runs/2026-10-25_11g/fill_time_check.json"


def auc_cv(X, y):
    if y.sum() in (0, len(y)):
        return None
    p = cross_val_predict(HistGradientBoostingClassifier(random_state=0), X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    return float(roc_auc_score(y, p))


def main():
    tm = G.Timer(STUDY)
    f, x, _ = R.build({}, "R1")
    n = len(C.STATS)
    rng = np.random.default_rng(C.RANDOM_STATE)
    start = (f["end_day"] - 42).to_numpy()                          # window [E - 42, E]
    feb1 = R.to_day("2026-02-01")
    res, rows = {}, []
    for m in ("cpu_queue", "cpu_util", "cpu_kernel", "mem_util"):
        b = list(range(list(C.METRICS).index(m) * n, (list(C.METRICS).index(m) + 1) * n))
        xb = x[:, b].copy()
        miss = np.isnan(xb).all(axis=1)
        donors = xb[~miss]
        xb[miss] = donors[rng.integers(0, len(donors), miss.sum())]
        if m == "cpu_queue":
            y = (f["week"] <= "2026-W30").to_numpy(int)
            target = "row from W05-W30 (vs W31-W39)"
        else:
            y = (start < feb1).astype(int)
            target = "window contains days before 1 Feb 2026"
        r = {"target": target, "rows": int(len(y)), "rows_target": int(y.sum()), "rows_filled": int(miss.sum()),
             "rows_filled_in_target": int((miss & (y == 1)).sum()),
             "auc_filled_inputs": auc_cv(xb, y),
             "auc_unfilled_rows_only": auc_cv(x[~miss][:, b], y[~miss]) if (~miss).sum() > 1000 else None}
        res[m] = r
        for k in ("rows_filled", "rows_filled_in_target", "auc_filled_inputs", "auc_unfilled_rows_only"):
            rows.append(G.row(STUDY, f"predict '{target}' from the {m} summaries alone (5-fold CV)", m, "R1 W05-W39", k, r[k], "information", SRC))
        G.log(m, r)
    G.add_rows(rows)
    G.save("fill_time_check", res)
    tm.done()


if __name__ == "__main__":
    main()
