#!/usr/bin/env python3
"""Prompt 11g step 3: windows on R1 - look-back 30, 45, 60, 90, 120 and 180 days (readings from 8 Sep 2025), at least
7 and 14 days of data, for Random Forest, Extra Trees and XGBoost with the same depth grid {6, 10, 20, unlimited}
(every other setting at the family's v6-tuned best: RF balanced / sqrt / leaf 5 / 400 trees; ET balanced / leaf 5 /
400 trees; XGBoost learning rate 0.03, 200 rounds, min child weight 5, subsample 0.8; XGBoost 'unlimited' = loss-guided
growth with no depth or leaf cap), seeds 0, 1 and 2. The look-back is extended (240, 300, 360 days) while the best
score still rises. Rows: R1; a row needs >= 7 days of data in the 45-day window to be in the frame (the same rows for
every setting); the coverage minimum of the setting is applied on top (rows below it score at the frame's prior).
Scored on R1's validation rows; per window the best setting by the seed-mean, with a paired bootstrap interval
(seed-averaged scores) against the 45-day Random Forest of the served settings.
Writes runs/2026-10-25_11g/step3_windows.json and results rows.
  p11g_step3_windows.py [--only RF|ET|XGB] [--lookbacks 30,45,...]
"""

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402

STUDY = "11g step 3 windows"
SEEDS = (0, 1, 2)
DEPTHS = [6, 10, 20, None]
LOOKBACKS = [30, 45, 60, 90, 120, 180]
MORE = [240, 300, 360]
MINCOV = [7, 14]


def cfg(alg, depth):
    if alg == "RF":
        return {"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": depth, "clf__max_features": "sqrt",
                                                         "clf__min_samples_leaf": 5, "clf__n_estimators": 400}, "missing": "donor"}
    if alg == "ET":
        return {"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced", "clf__max_depth": depth, "clf__min_samples_leaf": 5,
                                                       "clf__n_estimators": 400}, "missing": "donor"}
    p = {"clf__learning_rate": 0.03, "clf__n_estimators": 200, "clf__min_child_weight": 5, "clf__subsample": 0.8}
    if depth is None:
        p.update({"clf__grow_policy": "lossguide", "clf__max_depth": 0, "clf__max_leaves": 0})
    else:
        p["clf__max_depth"] = depth
    return {"algorithm": "XGBoost", "params": p, "missing": "donor"}


def frame_at(lookback, mincov):
    """R1 rows (>= 7 days in 45) with the inputs at this look-back; rows below `mincov` days get NaN inputs."""
    f, x, _ = R.build_at({}, "R1", lookback, mincov)
    return f, x, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="RF,ET,XGB")
    ap.add_argument("--lookbacks", default=",".join(map(str, LOOKBACKS)))
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    tm = G.Timer(STUDY + " " + a.only)
    algs = a.only.split(",")
    lbs = [int(x) for x in a.lookbacks.split(",")]
    res = json.loads((G.RUN / "step3_windows.json").read_text()) if (G.RUN / "step3_windows.json").exists() else {}

    def do(lb):
        for mc in MINCOV:
            f, x, cov = frame_at(lb, mc)
            ref = (f, x)
            for alg, d, sd in itertools.product(algs, DEPTHS, SEEDS):
                name = f"L{lb}_c{mc}_{alg}_d{d}"
                r = R.run(name, f, x, ref=ref, study=STUDY, cfg=cfg(alg, d), seed=sd)
                key = f"{lb}|{mc}|{alg}|{d}"
                res.setdefault(key, {})[str(sd)] = [fo["ref"]["auc"] for fo in r["folds"]]
                R.log_variant(r, STUDY, "window x coverage x family x depth", f"look-back {lb} d, >= {mc} d, {alg}, depth {d}")
            (G.RUN / "step3_windows.json").write_text(json.dumps(res, indent=1))
    for lb in lbs:
        do(lb)
    # extend while the best score still rises
    best = lambda lb: max((np.mean([np.mean(v) for v in s.values()]) for k, s in res.items() if k.startswith(f"{lb}|")), default=-1)  # noqa: E731
    seq = sorted({int(k.split("|")[0]) for k in res})
    for lb in MORE:
        if lb in seq:
            continue
        done = sorted({int(k.split("|")[0]) for k in res})
        if len(done) >= 2 and best(done[-1]) > best(done[-2]):
            G.log(f"best still rising ({done[-2]}: {best(done[-2]):.4f} -> {done[-1]}: {best(done[-1]):.4f}): trying {lb} days")
            do(lb)
        else:
            break
    (G.RUN / "step3_windows.json").write_text(json.dumps(res, indent=1))
    if a.only == "RF,ET,XGB" or a.summary:
        summarise(res)
    tm.done()


SERVED = "L45_c7_RF_dNone"


def summarise(res):
    """Per look-back the best setting (seed-mean of the 4-fold mean), its paired bootstrap interval against the served
    45-day / >= 7 days Random Forest (seed-averaged scores), and the window choice by the switching rule (+0.008 and
    better on >= 3 of 4 folds) - the curve with intervals."""
    full = {k: v for k, v in res.items() if isinstance(v, dict) and len(v) == len(SEEDS)}
    mean = {k: float(np.mean([np.mean(f) for f in v.values()])) for k, v in full.items()}
    name = lambda k: "L{}_c{}_{}_d{}".format(*k.split("|"))  # noqa: E731
    out, rows = {"settings": {k: {"mean": mean[k], "folds_seed_mean": [float(np.mean([full[k][s][i] for s in full[k]])) for i in range(4)]} for k in mean}}, []
    for k, v in out["settings"].items():
        rows.append(G.row(STUDY, "window x coverage x family x depth (mean over seeds 0-2)", k.replace("|", " / "), "mean of 4 folds", "auc", v["mean"], "", "runs/2026-10-25_11g/step3_windows.json"))
    curve = {}
    for lb in sorted({int(k.split("|")[0]) for k in mean}):
        ks = [k for k in mean if int(k.split("|")[0]) == lb]
        b = max(ks, key=lambda k: mean[k])
        c = R.paired_ci(STUDY, name(b), SERVED, seeds=SEEDS) if name(b) != SERVED else {"mean_gain": 0.0, "fold_gains": [0.0] * 4, "ci95": [0.0, 0.0]}
        better = int(sum(g > 0 for g in c["fold_gains"]))
        curve[lb] = {"best": b, "mean": mean[b], **c, "better_folds": better,
                     "passes_switching_rule": bool(c["mean_gain"] >= 0.008 and better >= 3)}
        rows += [G.row(STUDY, "window curve: best setting per look-back vs the served 45-day Random Forest (seed-averaged)", f"look-back {lb}: {b.replace('|', ' / ')}",
                       kk, m, vv, "", "runs/2026-10-25_11g/step3_summary.json")
                 for kk, m, vv in [("mean of 4 folds", "auc", mean[b]), ("gain vs served", "auc_gain", c["mean_gain"]), ("folds better", "count", better),
                                   ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]]
    out["curve"] = curve
    ok = [lb for lb, v in curve.items() if v["passes_switching_rule"]]
    if ok:
        lb = max(ok, key=lambda lb: curve[lb]["mean"])
        ch = curve[lb]["best"]
        why = f"best by the seed-mean among the look-backs that pass the switching rule against the served 45 / 7 Random Forest (gain {curve[lb]['mean_gain']:+.4f}, {curve[lb]['better_folds']}/4, CI {curve[lb]['ci95']})"
    else:
        ch = "45|7|RF|None"
        why = "no setting passes the switching rule against the served 45 / 7 Random Forest: the served window stays"
    lbc, mcc, alg, d = ch.split("|")
    out["choice"] = {"setting": ch, "lookback": int(lbc), "mincov": int(mcc), "algorithm": alg, "depth": None if d == "None" else int(d), "reason": why,
                     "study": STUDY, "name": name(ch)}
    rows.append(G.row(STUDY, "window choice (switching rule against the served 45 / 7 Random Forest)", ch.replace("|", " / "), "", "auc", mean.get(ch), why,
                      "runs/2026-10-25_11g/step3_summary.json"))
    G.add_rows(rows)
    G.save("step3_summary", out)
    G.log("step 3 choice", out["choice"])


if __name__ == "__main__":
    main()
