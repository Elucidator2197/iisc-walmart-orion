#!/usr/bin/env python3
"""Prompt 11g step 4: algorithm contest on R1 at the best window of step 3 (look-back and coverage minimum passed in).
Every family of the shared registry (src/orion_ew/models/estimators.py) with the full v6 grid Prompt 11c used
(runs/2026-10-24_11c/v6_grid.json: 393 settings, 12 families; Prompt 11c capped trees at 200 for its search - not here:
every setting is trained as listed), each with the MissingAsMissing donor fill, seeds 0, 1 and 2 (Gaussian NB and KNN
take no seed: the three runs are identical by construction and are still run and recorded). Scored on R1's
validation rows W36-W39. Per family the best setting by the seed-mean of the 4-fold mean AUC; the winner against the
served v6 Random Forest at the same window with a paired bootstrap interval (seed-averaged scores).
Writes runs/2026-10-25_11g/step4_contest.json and results rows.
  p11g_step4_contest.py --lookback 45 --mincov 7 [--only "Random Forest,XGBoost"]   (runs; one part file per family)
  p11g_step4_contest.py --lookback 45 --mincov 7 --summary                            (merges the parts, compares)
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402
import p11g_step3_windows as W  # noqa: E402

STUDY = "11g step 4 algorithm contest"
SEEDS = (0, 1, 2)
PARTS = G.RUN / "step4_parts"
GRID = json.loads((ROOT / "runs/2026-10-24_11c/v6_grid.json").read_text())


def tag(alg, p):
    return f"{alg.replace(' ', '_')}__{hashlib.sha1(json.dumps(p, sort_keys=True, default=str).encode()).hexdigest()[:10]}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lookback", type=int, required=True)
    ap.add_argument("--mincov", type=int, required=True)
    ap.add_argument("--only", default=",".join(GRID))
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    if a.summary:
        return summary(a)
    fams = a.only.split(",")
    f, x, _ = W.frame_at(a.lookback, a.mincov)
    PARTS.mkdir(exist_ok=True)
    for alg in fams:
        tm = G.Timer(f"{STUDY} {alg}")
        out = PARTS / f"{alg.replace(' ', '_')}.json"
        res = json.loads(out.read_text()) if out.exists() else {"lookback": a.lookback, "mincov": a.mincov, "settings": {}}
        for p in GRID[alg]:
            nm = tag(alg, p)
            cfg = {"algorithm": alg, "params": p, "missing": "donor"}
            for sd in SEEDS:
                r = R.run(nm, f, x, ref=(f, x), study=STUDY, cfg=cfg, seed=sd)
                R.log_variant(r, STUDY, f"algorithm contest at {a.lookback} days / >= {a.mincov} days: {alg}",
                              f"{alg} {json.dumps(p, sort_keys=True, default=str)}")
                res["settings"].setdefault(nm, {"algorithm": alg, "params": p, "auc": {}, "seconds": {}})
                res["settings"][nm]["auc"][str(sd)] = [fo["ref"]["auc"] for fo in r["folds"]]
                res["settings"][nm]["seconds"][str(sd)] = sum(fo["seconds"] for fo in r["folds"])
            out.write_text(json.dumps(res, indent=1, default=str))
        tm.done({"settings": len(GRID[alg]), "seeds": len(SEEDS)})


def summary(a):
    res = {"lookback": a.lookback, "mincov": a.mincov, "settings": {}}
    for p in sorted(PARTS.glob("*.json")):
        part = json.loads(p.read_text())
        assert part["lookback"] == a.lookback and part["mincov"] == a.mincov
        res["settings"].update(part["settings"])
    out = G.RUN / "step4_contest.json"
    rows = []
    for nm, s in res["settings"].items():
        if len(s["auc"]) == len(SEEDS):
            rows.append(G.row(STUDY, f"algorithm contest at {a.lookback} days / >= {a.mincov} days (mean over seeds 0-2)",
                              f"{s['algorithm']} {json.dumps(s['params'], sort_keys=True, default=str)}", "mean of 4 folds", "auc",
                              float(np.mean([np.mean(v) for v in s["auc"].values()])), "", "runs/2026-10-25_11g/step4_contest.json"))
    missing = {alg: len([p for p in GRID[alg] if tag(alg, p) not in res["settings"] or len(res["settings"][tag(alg, p)]["auc"]) < len(SEEDS)]) for alg in GRID}
    res["settings_not_finished"] = missing
    # per family: best setting by the seed-mean
    best = {}
    for nm, s in res["settings"].items():
        if len(s["auc"]) < len(SEEDS):
            continue
        s["mean"] = float(np.mean([np.mean(v) for v in s["auc"].values()]))
        s["fold_mean"] = [float(np.mean([s["auc"][str(sd)][i] for sd in SEEDS])) for i in range(4)]
        if s["algorithm"] not in best or s["mean"] > res["settings"][best[s["algorithm"]]]["mean"]:
            best[s["algorithm"]] = nm
    res["best_per_family"] = {alg: {"setting": nm, **res["settings"][nm]} for alg, nm in best.items()}
    served = tag("Random Forest", R.RF["params"])
    if served in res["settings"] and len(res["settings"][served]["auc"]) == len(SEEDS):
        for alg, nm in best.items():
            if nm == served:
                continue
            c = R.paired_ci(STUDY, nm, served, seeds=SEEDS)
            res["best_per_family"][alg]["vs_served_rf"] = c
            better = sum(g > 0 for g in c["fold_gains"])
            dec = "switch" if c["mean_gain"] >= 0.008 and better >= 3 else "keep the served Random Forest"
            res["best_per_family"][alg]["decision"] = dec
            rows += [G.row(STUDY, "best setting per family vs the served v6 Random Forest (seed-averaged)", f"{alg} best",
                           k, m, v, dec, "runs/2026-10-25_11g/step4_contest.json")
                     for k, m, v in [("mean of 4 folds", "auc_gain", c["mean_gain"]), ("folds better", "count", better),
                                     ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]]
    G.add_rows(rows)
    out.write_text(json.dumps(res, indent=1, default=str))
    for alg, nm in sorted(best.items(), key=lambda t: -res["settings"][t[1]]["mean"]):
        G.log(f"{alg}: {res['settings'][nm]['mean']:.4f} {res['settings'][nm]['params']}")


if __name__ == "__main__":
    main()
