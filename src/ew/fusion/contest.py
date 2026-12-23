"""The fusion contest on the engine: ten ways of combining the detector scores (PLAN 5.4), two input sets, one population (all R1 rows).

Inputs of a setting: top1 = the best detector of each of the two detector contests, top3 = the best three of each (columns of the score
files that ew.detectors.scores wrote: out-of-fold scores for the training rows, scores of detectors fitted on the training weeks for the
validation rows). Only whole-fleet sources are served (AG6 decision 2): no flag or population is built from the availability of log
data; a missing score is skipped by the weight-free methods and counts as the median percentile in the learning ones. Decision (PLAN 5.5): a fusion beats the best single detector only with +0.02 mean ROC-AUC and better on 3 of 4 folds.
The label is used only to fit the learning combiners (on out-of-fold training scores) and to score.
A combiner stores what its fit settled (`resolved_params`): the weight of the weighted rank average, the C stacking chose, the calibrators of the calibrated average (PREPLAN). The code hash of a
fusion row covers this file, not the combiner modules it imports (OQ-77), so a change in a combiner module is followed by an edit of this note to make the stored rows stale.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.contest import selector
from ew.contest.candidate import Candidate
from ew.evaluation import metrics as M
from ew.fusion.base import Combiner, FusionData
from ew.predictor import a_plus_b as AB
from ew.predictor import studies


def registry() -> Dict[str, type]:
    from ew.fusion.average import AverageFusion
    from ew.fusion.calibrated_average import CalibratedAverageFusion
    from ew.fusion.geometric_mean import GeometricMeanFusion
    from ew.fusion.gradient_boosting import GradientBoostingFusion
    from ew.fusion.logistic import LogisticFusion
    from ew.fusion.maximum import MaximumFusion
    from ew.fusion.mlp import MLPFusion
    from ew.fusion.noisy_or import NoisyOrFusion
    from ew.fusion.rank_average import RankAverageFusion
    from ew.fusion.stacking import StackingFusion
    from ew.fusion.weighted_rank_average import WeightedRankAverageFusion
    return {"average": AverageFusion, "maximum": MaximumFusion, "geometric_mean": GeometricMeanFusion, "noisy_or": NoisyOrFusion,
            "rank_average": RankAverageFusion, "weighted_rank_average": WeightedRankAverageFusion,
            "calibrated_average": CalibratedAverageFusion, "logistic": LogisticFusion, "gradient_boosting": GradientBoostingFusion,
            "stacking": StackingFusion, "mlp": MLPFusion}


def input_columns(inputs: str, fcfg: Dict[str, Any], rank: Dict[str, List[str]]) -> Dict[str, List[Tuple[str, str]]]:
    """{'metric': [(contest, id)...], 'log': [...]} for top1, top3 or top5 (top5 since EXTENDED_GRIDS)."""
    n = {"top1": 1, "top3": 3, "top5": 5}[inputs]
    return {"metric": [(fcfg["metric_contest"], d) for d in rank[fcfg["metric_contest"]][:n]],
            "log": [(fcfg["log_contest"], d) for d in rank[fcfg["log_contest"]][:n]]}


def build_data(table: pd.DataFrame, fold: str, role: str, cols: Dict[str, List[Tuple[str, str]]], root: Optional[Path]) -> FusionData:
    keys = table[["pc_key", "ref_day"]].assign(ref_day=pd.to_datetime(table["ref_day"]))
    base = keys.copy()
    arrays = {}
    for kind in ("metric", "log"):
        mat = []
        for c, d in cols[kind]:
            sc = AB.load_scores(fold, [(c, d)], role, root)
            m = base.merge(sc, on=["pc_key", "ref_day"], how="left")
            mat.append(m[AB.col_name(c, d)].to_numpy(dtype=float))
        arrays[kind] = np.column_stack(mat) if mat else np.zeros((len(table), 0))
    return FusionData(keys.reset_index(drop=True), table["label"].to_numpy(int), arrays["metric"], arrays["log"],
                      [AB.col_name(*c) for c in cols["metric"]], [AB.col_name(*c) for c in cols["log"]])


class FusionCandidate(Candidate):
    """One fusion method; settings carry inputs (top1 or top3) and the method's own parameters."""

    def __init__(self, name: str, simplicity_rank: int, cfg: Dict[str, Any], scores_root: Optional[Path] = None,
                 ranking_override: Optional[Dict[str, List[str]]] = None):
        super().__init__(name=name, family=name, simplicity_rank=simplicity_rank, requires=("sklearn",))
        self.cfg, self.f, self.thresholds = cfg, cfg["fusion"], cfg["thresholds"]
        self.root, self.rank = scores_root, ranking_override

    def fit_score(self, train, valid, params, seed):
        fold = str(valid["week"].iloc[0])
        inputs = "top3" if self.name == "stacking" else params["inputs"]
        rank = self.rank or AB.ranking(self.root)
        cols = input_columns(inputs, self.f, rank)
        tr = build_data(train, fold, "train", cols, self.root)
        va = build_data(valid, fold, "valid", cols, self.root)
        comb: Combiner = registry()[self.name]({k: v for k, v in params.items() if k != "inputs"})
        comb.fit(tr, seed)
        score = comb.score(va)
        ok = ~np.isnan(score)
        m: Dict[str, Any] = M.fold_metrics(valid[ok].reset_index(drop=True), score[ok], self.thresholds)
        singles_all = {}
        for j, name in enumerate(va.names_metric + va.names_log):
            col = np.column_stack([va.metric, va.log])[:, j]
            present = ~np.isnan(col)
            filled = np.where(present, col, np.nanmin(col) if present.any() else 0.0)       # a missing score counts as the lowest
            singles_all[name] = M.roc_auc(va.y, filled)
        m["single_auc_all_rows"] = singles_all
        m["best_single_auc_all_rows"] = max(singles_all.values()) if singles_all else float("nan")
        m["input_set"], m["input_columns"] = inputs, va.names_metric + va.names_log
        preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": pd.to_datetime(valid["ref_day"]).astype(str).to_numpy(),
                              "label": valid["label"].to_numpy(int), "score": score})
        return preds, m, comb.resolved_params()


def make_fusion_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: FusionCandidate(c["name"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}


def decide_fusion(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """Each fusion setting against the best single detector on all R1 rows: +0.02 mean and better on 3 of 4 folds."""
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")]
    by: Dict[str, Dict[str, Any]] = {}
    for r in ok.itertuples():
        p = json.loads(r.params_json)["setting"]
        key = json.dumps({"method": r.candidate, **p}, sort_keys=True)
        m = json.loads(r.metrics_json)
        by.setdefault(key, {})[r.fold] = m
    gain_rule, better_rule = rules["addon"]["min_gain"], rules["addon"]["folds_better"]
    table = []
    for key, folds in by.items():
        row = {"setting": json.loads(key)}
        for pop, mk, sk in (("all_rows", "roc_auc", "best_single_auc_all_rows"),):
            f_auc = {f: m.get(mk, float("nan")) for f, m in folds.items()}
            f_single = {f: m.get(sk, float("nan")) for f, m in folds.items()}
            valid_folds = [f for f in folds if not (np.isnan(f_auc[f]) or np.isnan(f_single[f]))]
            gain = float(np.mean([f_auc[f] - f_single[f] for f in valid_folds])) if valid_folds else float("nan")
            better = int(sum(f_auc[f] > f_single[f] for f in valid_folds))
            row[pop] = {"mean_auc": float(np.mean([f_auc[f] for f in valid_folds])) if valid_folds else float("nan"),
                        "mean_best_single_auc": float(np.mean([f_single[f] for f in valid_folds])) if valid_folds else float("nan"),
                        "gain": gain, "better_folds": better, "folds": len(valid_folds),
                        "passed": bool(valid_folds and gain >= gain_rule - 1e-12 and better >= better_rule)}
        table.append(row)
    best_all = max((t for t in table if not np.isnan(t["all_rows"]["mean_auc"])), key=lambda t: t["all_rows"]["mean_auc"], default=None)
    return studies.write_outcome(contest, scale, {
        "best_fusion_all_rows": best_all, "passed_all_rows": bool(best_all and best_all["all_rows"]["passed"]),
        "rule": {"min_gain": gain_rule, "folds_better": better_rule}, "settings": table,
        "note": "a fusion beats the best single detector only with +0.02 mean ROC-AUC and better on 3 of 4 folds; one population (all R1 rows)"})
