"""Adds the detector, fusion and trigger settings of mixed_v1 to docs/build_log/ALGORITHMS.csv and ALGORITHMS.md (the earlier rows are kept; the placeholder rows of the detector and fusion
parts are replaced). Read from configs/algorithms.yaml and the registered runs."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List

import pandas as pd

from ew import algos
from ew.core import paths
from ew.direct import registry as RG
from ew.mixed import features as FT
from ew.mixed.report import latest_run

MARK = "<!-- mixed_v1 -->"


def rows() -> List[Dict[str, Any]]:
    spec = algos.spec("detector", "robust_zscore")
    run = json.loads((RG.runs_root() / latest_run("mixed_v1_F3")["run_id"] / "run.json").read_text())
    ver = run["library_versions"]
    det = {"part": "detector (MIXED architecture)", "algorithm": "robust_zscore", "library": spec["library"], "library_version": f"numpy {ver.get('numpy', '')}, numba {ver.get('numba', '')}", "seed": "none (no randomness)", "experiment_example": "mixed_v1_F3"}
    out: List[Dict[str, Any]] = []
    for k, v in spec["fixed"].items():
        out.append({**det, "parameter": k, "value": json.dumps(v), "source": "fixed (configs/algorithms.yaml)"})
    fixed_choices = [
        ("current value", "the reading of the day before the alert day (window end of the frame, gap 1)", "mixed_v1 brief + frame gap"),
        ("own distance", "|x - median| / max(MAD, floor) over the PC's previous own_days daily values; missing with fewer than min_values values", "mixed_v1 brief"),
        ("peer distance", "|x - median| / max(MAD, floor) over the PCs of the same hardware model (registry model string) with a value that day; missing with fewer than min_values PCs; peers = the 317,948 registry-population PCs scorable on at least one alert day", "mixed_v1 brief"),
        ("MAD", "median absolute deviation, not multiplied by 1.4826", "mixed_v1 brief (MAD units)"),
        ("distance direction", "two-sided (absolute value), no 'worse direction'", "mixed_v1 brief (distance)"),
        ("column distance", "the larger of the own and the peer distance (the one that exists when only one exists)", "choice of this step (the brief gives two references and one column distance)"),
        ("family score", "mean of the top_k column distances of the family (all of them when fewer; missing when none)", "mixed_v1 brief"),
        ("family columns", "the 147 daily source columns that carry kept inputs of frame_v3b (13 tables) + 2 change series (names changed per day, apps and drivers), each in exactly one of 12 families (configs/mixed_families.yaml)", "choice of this step"),
        ("scorable", "a family score exists only for a PC-day with 7 or more days with readings in the 43 days before the alert day (the weekly rule applied every day)", "frame rule"),
        ("top-process columns", "clipped at the training 99.9th percentile (top_process_caps.json of the frame)", "frame rule"),
    ]
    for k, v, src in fixed_choices:
        out.append({**det, "parameter": k, "value": json.dumps(v), "source": src})
    fus = {"part": "fusion classifier (MIXED architecture)", "algorithm": "xgboost", "library": "xgboost", "library_version": ver.get("xgboost", ""), "seed": 0, "experiment_example": "mixed_v1_F3"}
    for k, v, src in [("setting", "the step-16 setting: learning_rate 0.03, max_depth 3, n_estimators 200, subsample 0.8, min_child_weight 1, scale_pos_weight = healthy / case rows of each fit, hist, logloss, seed 0, rows unweighted; every other parameter the library default (see the classifier rows)", "configs/algorithms.yaml"),
                      ("models", "one per issue (8), label window 7 days only (step 17 recommended one window), 5 out-of-fold fits per issue for the calibration", "mixed_v1 brief"),
                      ("input sets", "F1 = 12 family scores; F2 = F1 + PROFILE (63) = 75 inputs; F3 = F2 + HISTORY (49) = 124 inputs", "configs/input_sets.yaml"),
                      ("family score transform", "log(1 + score) before the model (monotone: no effect on trees; keeps logistic regression from being ruled by values up to 10^10)", "choice of this step"),
                      ("missing family score", "kept missing; XGBoost handles it natively (native_missing_prefixes: [fs_]); PROFILE and HISTORY: median imputer as in step 16", "choice of this step"),
                      ("calibration", "isotonic regression per issue on the out-of-fold training predictions of the last four training weeks (W28-W31), weights restore the whole-fleet rate", "docs/build_log/DIRECT_DAILY_V1.md recommendation")]:
        out.append({**fus, "parameter": k, "value": json.dumps(v), "source": src})
    lr = {"part": "fusion classifier (quick check)", "algorithm": "logistic_regression", "library": "scikit-learn", "library_version": ver.get("sklearn", ""), "seed": 0, "experiment_example": "mixed_v1_quick_lr_F3"}
    for k, v in (("C", 1.0), ("penalty", "l2"), ("solver", "lbfgs"), ("max_iter", 3000), ("class_weight", "balanced"), ("imputer", "median"), ("scaler", "standard")):
        out.append({**lr, "parameter": k, "value": json.dumps(v), "source": "library default / project choice (docs/build_log/ALGORITHMS.md)"})
    trg = {"part": "event triggers (MIXED architecture, Part 3)", "algorithm": "family-score threshold", "library": "numpy + numba", "library_version": ver.get("numpy", ""), "seed": "none", "experiment_example": "report_fleet"}
    for k, v, src in [("rule", "a PC raises an alert on a day when a family score (the day's) is above the threshold of the family; the alert names the issue of the family and stays open 7 days", "mixed_v1 brief"),
                      ("share of the budget", 0.2, "mixed_v1 brief (at most 20% of the weekly alert budget); also run with 1.0 for reference"),
                      ("allocation", "the allowance divided equally between the 12 families", "choice of this step"),
                      ("threshold", "per family the lowest raw score threshold whose mean weekly new alerts over the 10 training weeks (7-day open rule, PC's open tickets ignored) does not exceed the family's allowance; bisection on the sorted training scores", "chosen on training weeks only"),
                      ("issue named", "per family the issue with the highest weighted ROC-AUC on the training rows, among the issues the brief relates to the family, or among all eight when it relates none", "chosen on training rows"),
                      ("weekly cap", "triggers of a week are capped at 20% of that week's budget (highest percentile first within a day, nothing after the cap); the Saturday list gets the rest", "mixed_v1 brief (same total budget)")]:
        out.append({**trg, "parameter": k, "value": json.dumps(v), "source": src})
    return out


def write() -> None:
    d = paths.get_build_log_dir()
    old = pd.read_csv(d / "ALGORITHMS.csv", keep_default_na=False)
    old = old[~((old["algorithm"] == "(none yet)") & old["part"].isin(["detector"]))]
    old = old[~old["part"].astype(str).str.contains("MIXED architecture|quick check|Part 3", regex=True)]
    new = pd.DataFrame(rows())
    pd.concat([old, new], ignore_index=True).to_csv(d / "ALGORITHMS.csv", index=False)
    md = (d / "ALGORITHMS.md").read_text(encoding="utf-8")
    md = re.sub(r"\| detector \(MIXED architecture\) \| none yet \|[^\n]*\n", "| detector (MIXED architecture) | robust z-score (own past and same-model peers) | numpy, numba | own_days 28, min_values 7, mad_floor 1e-6, top_k 3; fixed, no learning | none |\n", md)
    md = re.sub(r"\| fusion classifier \(MIXED architecture\) \| none yet \|[^\n]*\n", "| fusion classifier (MIXED architecture) | XGBoost, the step-16 setting, one model per issue on the 12 family scores (F1), + PROFILE (F2), + HISTORY (F3) | xgboost 3.4.1 | as the classifier row | 0 |\n", md)
    if MARK in md:
        md = md[:md.index(MARK)].rstrip() + "\n"
    md += f"""
{MARK}
## Added by mixed_v1 (30 Oct 2026): the MIXED architecture

One algorithm per part, fixed settings; the rows of the CSV have part "detector (MIXED architecture)", "fusion classifier (MIXED architecture)", "fusion classifier (quick check)" and "event triggers (MIXED architecture, Part 3)".

| part | algorithm | setting |
|---|---|---|
| detector | robust z-score (`src/ew/algos/detector/robust_zscore.py`, numba) | per column: distance of the current reading (the day before the alert day) from (a) the PC's own previous 28 days and (b) the median of the PCs of the same hardware model that day, in raw median-absolute-deviation units, MAD floor 1e-6, missing with fewer than 7 values; two-sided; the column distance is the larger of (a) and (b); family score = mean of the 3 largest column distances. No tickets, nothing learned, no seed. 12 families, 147 daily source columns + 2 change series |
| fusion | XGBoost (same class and setting as the DIRECT classifier) | inputs F1 = 12 family scores, F2 = F1 + PROFILE, F3 = F2 + HISTORY; log(1 + score) for the family scores; missing family scores kept missing (native); one model per issue, 7-day window; seed 0 |
| calibration | isotonic regression per issue | out-of-fold training predictions of the last four training weeks (W28-W31), weights restore the whole-fleet rate |
| quick check | logistic regression, C 1.0, L2, L-BFGS, max_iter 3000, class weight balanced, median imputer, standard scaler | on F2 and F3, beside XGBoost |
| event triggers | threshold on the day's family score | 20% of the weekly budget shared equally by the 12 families; thresholds from the 10 training weeks; the alert names the family's issue (training ROC-AUC); open 7 days |
"""
    (d / "ALGORITHMS.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    write()
    print("ALGORITHMS record written")
