#!/usr/bin/env python3
"""Prompt 11g step 1: setup rechecks on R1 (Prompts 11d / 11d2 chose these on frames with the label-window overlap).
Settings: label horizon 7 / 14 / 30 days; warning gap 1-7, 10, 14 days; healthy PCs per case 20 / 50 / 100; reference
day Saturday / Wednesday / Monday (ASSUMPTIONS 7.11). Each is tested two ways (v6 Random Forest, 45 / 7, seed 0):
  (a) on R1's folds (validate W36-W39, the v6-design rows): the setting changes the training rows of the Saturday part
      (and the window end of every row for the gap); scored on R1's validation rows (horizon, healthy per case,
      reference day: the same rows and labels for every setting) or on the variant's own validation rows (gap: the
      inputs end `gap` days before the reference day for every row);
  (b) on the all-Saturday frame (every week W05-W35 in the Saturday design with the setting, folds validate W32-W35:
      W35 is the last Saturday whose 30-day label window ends by the 27 Sep cut-off), so the setting defines training
      and validation alike.
Gains against the current setting (14 days, 3 days, 50, Saturday) with a paired bootstrap interval on the rows both
score (500 resamples inside each fold, each side with its own labels). A setting changes only by the switching rule
(mean gain >= +0.008 and better on >= 3 of 4 folds); the interval is reported beside it.
Writes runs/2026-10-25_11g/step1_setup.json and results rows.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402

STUDY = "11g step 1 setup rechecks"
SAT_VAL = ["2026-W32", "2026-W33", "2026-W34", "2026-W35"]
SETTINGS = ([("horizon", h) for h in (7, 14, 30)] + [("gap", g) for g in (1, 2, 3, 4, 5, 6, 7, 10, 14)]
            + [("per_case", k) for k in (20, 50, 100)] + [("dow", d) for d in (6, 3, 1)])
BASE = {"horizon": 14, "gap": 3, "per_case": 50, "dow": 6}
DOW = {6: "Saturday", 3: "Wednesday", 1: "Monday"}


def paired_common(study, a, b, ev, B=500, seed=0):
    d = R.PRED / study.replace(" ", "_")
    A_ = pd.read_parquet(d / f"{a}__s0.parquet")
    B_ = pd.read_parquet(d / f"{b}__s0.parquet")
    A_, B_ = A_[A_["eval"] == ev], B_[B_["eval"] == ev]
    m = A_.merge(B_, on=["pc_key", "ref_date", "week"], suffixes=("_a", "_b"))
    rng = np.random.default_rng(seed)
    point, gains = [], np.zeros(B)
    weeks = sorted(m["week"].unique())
    for v in weeks:
        q = m[m["week"] == v]
        ya, yb, sa, sb = (q["label_a"].to_numpy(int), q["label_b"].to_numpy(int), q["score_a"].to_numpy(), q["score_b"].to_numpy())
        point.append(roc_auc_score(ya, sa) - roc_auc_score(yb, sb))
        n = len(q)
        for i in range(B):
            idx = rng.integers(0, n, n)
            if ya[idx].sum() in (0, len(idx)) or yb[idx].sum() in (0, len(idx)):
                continue
            gains[i] += (roc_auc_score(ya[idx], sa[idx]) - roc_auc_score(yb[idx], sb[idx])) / len(weeks)
    return {"mean_gain": float(np.mean(point)), "fold_gains": [float(x) for x in point], "better_folds": int(sum(x > 0 for x in point)),
            "ci95": [float(np.quantile(gains, 0.025)), float(np.quantile(gains, 0.975))], "common_rows": int(len(m))}


def main():
    tm = G.Timer(STUDY)
    f0, x0, _ = R.build({}, "R1")
    ref = (f0, x0)
    res = {"a": {}, "b": {}}
    for kind, v in SETTINGS:
        o = {kind: v}
        tag = f"{kind}_{v}"
        # (a) on R1's folds
        fa, xa, sta = R.build(o, f"S1a_{tag}")
        ev = "own" if kind == "gap" else "ref"
        ra = R.run(f"S1a_{tag}", fa, xa, ref=ref, study=STUDY)
        R.log_variant(ra, STUDY, f"(a) R1 folds: {kind}", f"{kind} = {DOW.get(v, v) if kind == 'dow' else v}")
        res["a"][tag] = {"eval": ev, "auc": [fo[ev]["auc"] for fo in ra["folds"]], "rows": ra["rows"], "dh": ra["device_health"],
                         "cases_per_week_sat": {w: s["cases"] for w, s in sta["sat"].items()}}
        # (b) all-Saturday frame
        ob = {**o, "all_sat": True, "sat_last": 35, "val_weeks": SAT_VAL}
        fb, xb, stb = R.build(ob, f"S1b_{tag}")
        rb = R.run(f"S1b_{tag}", fb, xb, study=STUDY, val_weeks=SAT_VAL)
        R.log_variant(rb, STUDY, f"(b) all-Saturday frame, folds W32-W35: {kind}", f"{kind} = {DOW.get(v, v) if kind == 'dow' else v}", ev="own")
        res["b"][tag] = {"auc": [fo["own"]["auc"] for fo in rb["folds"]], "rows": rb["rows"], "dh": rb["device_health"],
                         "val_cases": [fo["own"]["dh"] for fo in rb["folds"]]}
    rows = []
    for kind, v in SETTINGS:
        tag, base = f"{kind}_{v}", f"{kind}_{BASE[kind]}"
        if v == BASE[kind]:
            continue
        for part, ev in (("a", "own" if kind == "gap" else "ref"), ("b", "own")):
            c = paired_common(STUDY, f"S1{part}_{tag}", f"S1{part}_{base}", ev)
            sw = c["mean_gain"] >= 0.008 and c["better_folds"] >= 3
            c["decision"] = "switch" if sw else "keep the current setting"
            res[part][tag]["vs_current"] = c
            what = f"({part}) {'R1 folds' if part == 'a' else 'all-Saturday folds W32-W35'}: {kind}"
            rows += [G.row(STUDY, what, f"{kind} {DOW.get(v, v) if kind == 'dow' else v} vs {DOW.get(BASE[kind], BASE[kind]) if kind == 'dow' else BASE[kind]}",
                           k, m, val, c["decision"], "runs/2026-10-25_11g/step1_setup.json")
                     for k, m, val in [("mean of 4 folds", "auc_gain", c["mean_gain"]), ("folds better", "count", c["better_folds"]),
                                       ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]]
            G.log(f"{part} {tag}: gain {c['mean_gain']:+.4f} {c['better_folds']}/4 CI {c['ci95'][0]:+.4f} {c['ci95'][1]:+.4f} -> {c['decision']}")
    G.add_rows(rows)
    G.save("step1_setup", res)
    tm.done()


if __name__ == "__main__":
    main()
