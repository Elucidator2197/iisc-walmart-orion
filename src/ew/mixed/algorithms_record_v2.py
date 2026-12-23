"""Adds the detector, grid and fusion settings of mixed_v2 to docs/build_log/ALGORITHMS.csv and ALGORITHMS.md. The rows of earlier steps (including mixed_v1) are kept; the new rows have parts that end in
"mixed_v2". Read from configs/algorithms.yaml, the grid table of the training-weeks cross-validation and the registered runs."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import pandas as pd

from ew import algos
from ew.core import paths
from ew.direct import registry as RG
from ew.mixed import settings as S
from ew.mixed.report import latest_run

MARK = "<!-- mixed_v2 -->"


def rows() -> List[Dict[str, Any]]:
    spec = algos.spec("detector", "robust_zscore_capped")
    run = json.loads((RG.runs_root() / latest_run("mixed_v2_F3")["run_id"] / "run.json").read_text())
    ver = run["library_versions"]
    grid = pd.read_csv(S.report_dir() / "grid_training_weeks_cv.csv")
    best = grid.sort_values("rank").iloc[0]
    det = {"part": "detector (MIXED architecture, mixed_v2)", "algorithm": "robust_zscore_capped", "library": spec["library"], "library_version": f"numpy {ver.get('numpy', '')}, numba {ver.get('numba', '')}",
           "seed": "none (no randomness)", "experiment_example": "mixed_v2_F3"}
    out: List[Dict[str, Any]] = []
    for k, v in spec["fixed"].items():
        out.append({**det, "parameter": k, "value": json.dumps(v), "source": "fixed (configs/algorithms.yaml)"})
    for k, v in spec["default"].items():
        out.append({**det, "parameter": k, "value": json.dumps(v), "source": f"chosen on the training weeks (5-fold-by-week cross-validation of F3; rank 1 of 8: {int(best.cv_top3_tickets)} of {int(best.cv_scorable_tickets)} tickets in the top 3)"})
    choices = [
        ("count columns", "92 columns that count events, crashes, log entries, driver/app errors or changes work on log(1 + value) (configs/mixed_v2_columns.yaml); the rest are used as they are", "mixed_v2 brief"),
        ("scale", "the largest of the PC's own MAD (when it exists), the peer MAD (when it exists; same hardware model that day) and the column minimum; the same scale in both distance modes", "mixed_v2 brief (reading of this step)"),
        ("column minimum", "the 25th percentile of the NON-ZERO own MADs of the column over the scorable PC-days of the 70 training alert days (25 May - 2 Aug), whole fleet; 1.0 when the column has no non-zero MAD in training (columns listed in results/mixed_v2/scores_top/col_min_full.json)", "mixed_v2 brief"),
        ("distance", "own: |x - own median| / scale; own_and_peer: the larger of |x - own median| and |x - peer median|, over the centres that exist, / scale", "mixed_v2 brief"),
        ("cap and top_k", "column distance = min(distance, cap); family score = mean of the top_k largest capped distances (all of them when the family has fewer; missing when none)", "mixed_v2 brief"),
        ("current value, own days, peers, scorable", "as mixed_v1: the reading of the day before the alert day; the previous 28 days (at least 7 values); hardware model of the registry (at least 7 PCs); a family score exists only on a scorable PC-day", "mixed_v1"),
        ("grid", "cap {5, 10} x top_k {1, 3} x distance {own, own_and_peer} = 8 settings, scored by 5-fold-by-week cross-validation of the F3 fusion on the training weeks (W22-W31); rule: most top-3 tickets named, then top-1, then mean out-of-fold ROC-AUC; "
                 "all 8 are rows of the run index with kind 'detector_grid' ('not used for choosing' for validation)", "mixed_v2 brief"),
    ]
    for k, v, src in choices:
        out.append({**det, "parameter": k, "value": json.dumps(v), "source": src})
    fus = {"part": "fusion classifier (MIXED architecture, mixed_v2)", "algorithm": "xgboost", "library": "xgboost", "library_version": ver.get("xgboost", ""), "seed": 0, "experiment_example": "mixed_v2_F3"}
    for k, v, src in [("setting", "the step-16 setting: learning_rate 0.03, max_depth 3, n_estimators 200, subsample 0.8, min_child_weight 1, scale_pos_weight = healthy / case rows of each fit, hist, logloss, seed 0, rows unweighted", "configs/algorithms.yaml"),
                      ("input sets", "F1 = 12 family scores; F2 = F1 + PROFILE (63) = 75 inputs; F3 = F2 + HISTORY (49) = 124 inputs", "configs/input_sets.yaml"),
                      ("family score transform", "none (the scores are capped distances, 0 to 10); mixed_v1 used log(1 + score)", "choice of this step (no effect on trees)"),
                      ("missing family score", "kept missing; XGBoost handles it natively (native_missing_prefixes: [fs_])", "as mixed_v1"),
                      ("calibration", "isotonic regression per issue on the out-of-fold training predictions of the last four training weeks (W28-W31), weights restore the whole-fleet rate", "docs/build_log/DIRECT_DAILY_V1.md")]:
        out.append({**fus, "parameter": k, "value": json.dumps(v), "source": src})
    trg = {"part": "event triggers (MIXED architecture, mixed_v2)", "algorithm": "family-score threshold", "library": "numpy + numba", "library_version": ver.get("numpy", ""), "seed": "none", "experiment_example": "report_fleet"}
    for k, v, src in [("rule", "as mixed_v1: a PC raises an alert on a day when a family score is above the threshold of the family; 20% of the weekly budget, equal share per family, thresholds from the 10 training weeks, open 7 days", "mixed_v2 brief (same as step 18)")]:
        out.append({**trg, "parameter": k, "value": json.dumps(v), "source": src})
    return out


def write() -> None:
    d = paths.get_build_log_dir()
    old = pd.read_csv(d / "ALGORITHMS.csv", keep_default_na=False)
    old = old[~old["part"].astype(str).str.contains("mixed_v2")]
    new = pd.DataFrame(rows())
    pd.concat([old, new], ignore_index=True).to_csv(d / "ALGORITHMS.csv", index=False)
    md = (d / "ALGORITHMS.md").read_text(encoding="utf-8")
    if MARK in md:
        md = md[:md.index(MARK)].rstrip() + "\n"
    grid = pd.read_csv(S.report_dir() / "grid_training_weeks_cv.csv")
    best = grid.sort_values("rank").iloc[0]
    spec = algos.spec("detector", "robust_zscore_capped")
    md += f"""
{MARK}
## Added by mixed_v2 (30 Oct 2026): the MIXED architecture with the detector scaling fixed

Rows of the CSV have parts ending in "mixed_v2" (detector, fusion classifier, event triggers). The rows of mixed_v1 above are unchanged.

| part | algorithm | setting |
|---|---|---|
| detector | robust z-score with a sane scale (`src/ew/algos/detector/robust_zscore_capped.py`, numba) | own_days 28, min_values 7; count columns on log(1 + value); scale = largest of own MAD, peer MAD and a column minimum (25th percentile of the non-zero own MADs of the column over the training weeks); chosen setting **cap {spec['default']['cap']}, top_k {spec['default']['top_k']}, distance {spec['default']['distance']}** (rank 1 of 8 in the 5-fold-by-week cross-validation of F3 on the training weeks: {int(best.cv_top3_tickets)} of {int(best.cv_scorable_tickets)} tickets in the top 3). No tickets, nothing learned except the column minimums, no seed |
| fusion | XGBoost, the step-16 setting | inputs F1, F2, F3 as mixed_v1; family scores enter as they are (0 to 10); seed 0 |
| event triggers | threshold on the day's family score | as mixed_v1 |
"""
    (d / "ALGORITHMS.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    write()
    print("ALGORITHMS record written")
