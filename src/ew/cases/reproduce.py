"""Gate G3: reproduce the reference result on frame R1 with a random forest written directly with scikit-learn.

Random forest, 400 trees, depth none, leaf 5, max features sqrt, class weight balanced, seed 0, window 45 days with
7 minimum, the 135 inputs, rule C6 (donor fill, 5 draws, then the training median) on the 4 forward folds W36-W39.
Pass: mean ROC-AUC of the four folds equals the reference value within the tolerance (configs/frame.yaml
reproduction). This is the only training run allowed in AG3. It runs through the contest engine, so every fold
writes a full result row and its validation predictions (rule 11) under data/cases/g3_reproduction/.
Settings: configs/contests/g3_reproduction.yaml and configs/frame.yaml; nothing is tuned to make it pass.
"""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import Pipeline

from ew.cases import features as F
from ew.cases.provider import FrameProvider
from ew.contest.candidate import Candidate
from ew.contest.runner import ContestRunner
from ew.core import config, paths

CONTEST = "g3_reproduction"


def precision_at(y: np.ndarray, s: np.ndarray, k: int) -> float:
    o = np.argsort(-s, kind="mergesort")[:k]
    return float(y[o].mean())


def fleet_precision(y: np.ndarray, s: np.ndarray, w: np.ndarray, share: float) -> float:
    o = np.argsort(-s, kind="mergesort")
    cw = np.cumsum(w[o]) / w.sum()
    top = o[: max(1, int(np.searchsorted(cw, share)) + 1)]
    return float((y[top] * w[top]).sum() / w[top].sum())


class ReferenceForest(Candidate):
    """Random forest with rule C6, on the 135 inputs of the frame."""

    def __init__(self, thresholds: Dict[str, Any]):
        super().__init__(name="reference_forest", family="forest", simplicity_rank=1, requires=("sklearn",))
        self.thresholds = thresholds

    def fit_score(self, train, valid, params, seed):
        x_tr, y_tr = train[F.FEATURE_COLS].to_numpy(float), train["label"].to_numpy(int)
        x_va, y_va = valid[F.FEATURE_COLS].to_numpy(float), valid["label"].to_numpy(int)
        forest = RandomForestClassifier(n_jobs=-1, random_state=seed, **params)
        model = F.DonorFill(Pipeline([("impute", SimpleImputer(strategy="median")), ("clf", forest)]))
        model.fit(x_tr, y_tr)
        score = model.predict_proba(x_va)[:, 1]
        k_list = list(self.thresholds["top_k"])
        order = np.argsort(-score, kind="mergesort")
        cut = score[order[min(k_list[-1], len(score)) - 1]]
        pred = (score >= cut).astype(int)
        tp = int(((pred == 1) & (y_va == 1)).sum()); fp = int(((pred == 1) & (y_va == 0)).sum())
        fn = int(((pred == 0) & (y_va == 1)).sum()); tn = int(((pred == 0) & (y_va == 0)).sum())
        metrics = {"roc_auc": float(roc_auc_score(y_va, score)), "pr_auc": float(average_precision_score(y_va, score)),
                   **{f"p_at_{k}": precision_at(y_va, score, k) for k in k_list},
                   "fleet_p_top_share": fleet_precision(y_va, score, valid["weight"].to_numpy(float), float(self.thresholds["fleet_share"])),
                   "threshold": float(cut), "threshold_rule": f"score at rank {k_list[-1]}",
                   "confusion_matrix": [[tn, fp], [fn, tp]]}
        preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": valid["ref_day"].astype(str).to_numpy(),
                              "label": y_va, "score": score})
        return preds, metrics, model.get_params(deep=True)


@contextmanager
def _results_root(path: Path):
    old = os.environ.get(paths.RESULTS_ROOT_ENV)
    os.environ[paths.RESULTS_ROOT_ENV] = str(path)
    try:
        yield
    finally:
        if old is None:
            os.environ.pop(paths.RESULTS_ROOT_ENV, None)
        else:
            os.environ[paths.RESULTS_ROOT_ENV] = old


def summary_path() -> Path:
    return paths.get_cases_dir() / "g3_reproduction_summary.json"


def run_g3(run_id: str = "g3_run") -> Dict[str, Any]:
    """Run the four folds, write rows and predictions, and return (and save) the pass/fail summary."""
    project_cfg = config.load_project_config()
    contest_cfg = config.load_contest_config(CONTEST)
    target = config.load_section("frame")["reproduction"]
    root = paths.get_cases_dir() / CONTEST
    with _results_root(root):
        runner = ContestRunner(CONTEST, FrameProvider(), {"reference_forest": ReferenceForest(contest_cfg["thresholds"])},
                               project_cfg, contest_cfg, run_id=run_id)
        runner.run_stage(scale="full", tier=1, stage=1)
        rows = runner.store.load_rows()
    ok = rows[(rows["status"] == "ok") & (rows["scale"] == "full")].sort_values("fold")
    folds = {r.fold: json.loads(r.metrics_json)["roc_auc"] for r in ok.itertuples()}
    mean = float(np.mean(list(folds.values()))) if folds else float("nan")
    res = {"folds": folds, "mean_roc_auc": mean, "target_mean": target["mean_roc_auc"], "target_folds": target["folds"],
           "tolerance": target["tolerance"], "difference": mean - target["mean_roc_auc"],
           "passed": bool(len(folds) == 4 and abs(mean - target["mean_roc_auc"]) <= target["tolerance"]),
           "failed_jobs": int((rows["status"] == "failed").sum()), "results_dir": str(root),
           "seconds_per_fold": {r.fold: r.seconds for r in ok.itertuples()}}
    summary_path().write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res
