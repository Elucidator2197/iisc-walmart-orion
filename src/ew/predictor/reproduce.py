"""Reproduce the reference result through the predictor contest (AG4, the second and last training run of the prompt).

Runs only the setting marked reference in configs/contests/predictor.yaml (random forest, 400 trees, depth none, leaf 5, max
features sqrt, balanced, no profile codes) on frame R1: 4 forward folds, full scale, seed 0, through the contest engine
and the family candidate. Pass: mean ROC-AUC 0.7832 within 0.006 (configs/frame.yaml reproduction). Rows and predictions are
saved under data/cases/g4_reproduction/ (never under the real results/ folder). Nothing is tuned to make it pass.
"""

from __future__ import annotations

import json
from typing import Any, Dict

import numpy as np

from ew.cases.reproduce import _results_root
from ew.contest.grid import expand_grid
from ew.core import config, paths
from ew.predictor import contests

CONTEST = "predictor"
RUN_FOLDER = "g4_reproduction"


def summary_path():
    return paths.get_cases_dir() / f"{RUN_FOLDER}_summary.json"


def run_reference(run_id: str = "g4_run") -> Dict[str, Any]:
    """Run the reference setting and return (and save) the pass/fail summary."""
    target = config.load_section("frame")["reproduction"]
    root = paths.get_cases_dir() / RUN_FOLDER
    with _results_root(root):
        runner = contests.make_runner(CONTEST, run_id)
        settings = [s for s in expand_grid(runner.contest_cfg) if s.reference]
        stats = runner.run_jobs(settings, "full", 1)
        runner._finish("full", 1, stats["stopped"])
        rows = runner.store.load_rows()
    ok = rows[(rows["status"] == "ok") & (rows["scale"] == "full")].sort_values("fold")
    folds = {r.fold: json.loads(r.metrics_json)["roc_auc"] for r in ok.itertuples()}
    mean = float(np.mean(list(folds.values()))) if folds else float("nan")
    res = {"folds": folds, "mean_roc_auc": mean, "target_mean": target["mean_roc_auc"], "target_folds": target["folds"],
           "tolerance": target["tolerance"], "difference": mean - target["mean_roc_auc"],
           "passed": bool(len(folds) == 4 and abs(mean - target["mean_roc_auc"]) <= target["tolerance"]),
           "failed_jobs": int((rows["status"] == "failed").sum()), "settings_run": len(settings), "results_dir": str(root),
           "seconds_per_fold": {r.fold: r.seconds for r in ok.itertuples()}}
    summary_path().write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res
