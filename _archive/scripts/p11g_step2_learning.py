#!/usr/bin/env python3
"""Prompt 11g step 2: learning curve on R1 - each fold trained on only the last 5, 9, 13, 17, 25 or all training weeks
before its validation week (W36-W39), so the curve shows whether the Feb-May weeks help (Prompt 11f: removing W23-W34
cost 0.026). v6 Random Forest at 45 / 7; seeds 0, 1, 2 (the curve is read from the mean over seeds); scored on R1's
validation rows; paired bootstrap interval of each point against 'all' (seed-averaged scores).
Writes runs/2026-10-25_11g/step2_learning.json and results rows."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402

STUDY = "11g step 2 learning curve"
KS = [5, 9, 13, 17, 25, "all"]
SEEDS = (0, 1, 2)


def last_k(k):
    def fn(f, v):
        weeks = sorted(w for w in f["week"].unique() if w < v)
        keep = set(weeks if k == "all" else weeks[-k:])
        return f["week"].isin(keep).to_numpy()
    return fn


def main():
    tm = G.Timer(STUDY)
    f, x, _ = R.build({}, "R1")
    res = {}
    for k in KS:
        for sd in SEEDS:
            r = R.run(f"last_{k}", f, x, ref=(f, x), study=STUDY, seed=sd, train_filter=last_k(k))
            R.log_variant(r, STUDY, "training weeks before the validation week", f"last {k} weeks")
            res.setdefault(str(k), {})[sd] = {"auc": [fo["ref"]["auc"] for fo in r["folds"]], "train_weeks": [fo["train_weeks"] for fo in r["folds"]],
                                              "train_rows": [fo["train_rows"] for fo in r["folds"]]}
        res[str(k)]["mean_over_seeds"] = float(np.mean([np.mean(res[str(k)][s]["auc"]) for s in SEEDS]))
    rows = []
    for k in KS[:-1]:
        c = R.paired_ci(STUDY, f"last_{k}", "last_all", seeds=SEEDS)
        res[str(k)]["vs_all"] = c
        rows += [G.row(STUDY, "learning curve: last k weeks vs all", f"last {k} vs all", "mean of 4 folds (seed-averaged)", "auc_gain", c["mean_gain"], "information",
                       "runs/2026-10-25_11g/step2_learning.json"),
                 G.row(STUDY, "learning curve: last k weeks vs all", f"last {k} vs all", "bootstrap 95% low", "auc_gain", c["ci95"][0], "information", "runs/2026-10-25_11g/step2_learning.json"),
                 G.row(STUDY, "learning curve: last k weeks vs all", f"last {k} vs all", "bootstrap 95% high", "auc_gain", c["ci95"][1], "information", "runs/2026-10-25_11g/step2_learning.json")]
        G.log(f"last {k}: mean {res[str(k)]['mean_over_seeds']:.4f} vs all {c['mean_gain']:+.4f} CI {c['ci95']}")
    G.add_rows(rows)
    G.save("step2_learning", res)
    tm.done()


if __name__ == "__main__":
    main()
