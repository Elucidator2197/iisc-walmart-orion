#!/usr/bin/env python3
"""Prompt 11g: the final settings from steps 3 and 4, by the rules fixed before the runs.
Window, coverage minimum, family and depth: step 3's choice (runs/2026-10-25_11g/step3_summary.json; switching rule
against the served 45 / 7 Random Forest). Algorithm: the best setting of each family in step 4's contest at that window
replaces step 3's choice only by the switching rule (mean gain >= +0.008, better on >= 3 of 4 folds, seed-averaged
scores); among several that pass, the highest seed-mean. Writes runs/2026-10-25_11g/final_settings.json, a decision
row and results rows.
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402
import p11g_step3_windows as W  # noqa: E402
import p11g_step4_contest as K  # noqa: E402

SEEDS = (0, 1, 2)
SRC = "runs/2026-10-25_11g/final_settings.json"


def main():
    s3 = json.loads((G.RUN / "step3_summary.json").read_text())["choice"]
    s4 = json.loads((G.RUN / "step4_contest.json").read_text())
    assert s4["lookback"] == s3["lookback"] and s4["mincov"] == s3["mincov"], "step 4 must run at step 3's window"
    cur_cfg = W.cfg(s3["algorithm"], s3["depth"])
    cur = {"study": W.STUDY, "name": s3["name"]}
    cur_mean = float(np.mean([np.mean(v) for v in json.loads((G.RUN / "step3_windows.json").read_text())[s3["setting"]].values()]))
    rows, cand = [], {}
    for alg, b in s4["best_per_family"].items():
        c = R.paired_ci(K.STUDY, b["setting"], cur["name"], seeds=SEEDS, study_b=cur["study"])
        better = int(sum(g > 0 for g in c["fold_gains"]))
        ok = c["mean_gain"] >= 0.008 and better >= 3
        cand[alg] = {"setting": b["setting"], "params": b["params"], "mean": b["mean"], **c, "better_folds": better, "passes": bool(ok)}
        rows += [G.row("11g final settings", f"step 4 best per family vs step 3's choice ({s3['setting'].replace('|', ' / ')})", f"{alg} {json.dumps(b['params'], sort_keys=True, default=str)}",
                       k, m, v, "switch" if ok else "keep step 3's choice", SRC)
                 for k, m, v in [("mean of 4 folds", "auc", b["mean"]), ("gain", "auc_gain", c["mean_gain"]), ("folds better", "count", better),
                                 ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]]
    passing = [a for a, v in cand.items() if v["passes"]]
    if passing:
        alg = max(passing, key=lambda a: cand[a]["mean"])
        model = {"algorithm": alg, "params": cand[alg]["params"], "missing": "donor"}
        pred = {"study": K.STUDY, "name": cand[alg]["setting"]}
        why = f"{alg} passes the switching rule against step 3's choice (gain {cand[alg]['mean_gain']:+.4f}, {cand[alg]['better_folds']}/4, CI {cand[alg]['ci95']}) with the highest seed-mean of those that pass"
    else:
        model, pred = cur_cfg, cur
        why = "no family's best setting passes the switching rule against step 3's choice"
    out = {"lookback": s3["lookback"], "mincov": s3["mincov"], "model": model, "predictions": pred, "reason": why, "step3_choice": s3,
           "step3_choice_mean": cur_mean, "contest_vs_step3_choice": cand}
    (G.RUN / "final_settings.json").write_text(json.dumps(out, indent=1, default=str))
    rows.append(G.row("11g final settings", "final Windows settings for Prompt 11c2", f"{s3['lookback']} days / >= {s3['mincov']} days / {model['algorithm']} {json.dumps(model['params'], sort_keys=True, default=str)}",
                      "", "decision", "", why, SRC))
    G.add_rows(rows)
    G.log("final settings", out["lookback"], out["mincov"], model, why)


if __name__ == "__main__":
    main()
