"""Candidates of the two contests that train nothing: calibration (8 methods) and lists (18 designs).

Both read the saved predictions of the predictor contest through ew.predictor.saved.SavedPredictions. A calibration
candidate fits its calibrator on the saved scores of earlier validation weeks and applies it to the fold's saved scores;
a list candidate scores one list design on the fold's saved scores. Nothing here fits a risk model.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.contest.candidate import Candidate, Skip
from ew.evaluation import metrics as M
from ew.predictor import calibration as CAL
from ew.predictor import lists as LI
from ew.predictor.saved import SavedPredictions


class CalibrationCandidate(Candidate):
    """One calibration method; the setting is {method}."""

    def __init__(self, name: str, simplicity_rank: int, cal_cfg: Dict[str, Any], thresholds: Dict[str, Any]):
        super().__init__(name=name, family=name, simplicity_rank=simplicity_rank, requires=("sklearn",))
        self.cfg, self.thresholds = cal_cfg, thresholds

    def fit_score(self, train, valid, params, seed):
        if len(train) == 0:
            raise Skip("no earlier saved predictions to fit the calibrator on (the first fold cannot be calibrated)")
        method = params["method"]
        options = {k: v for k, v in params.items() if k != "method"}
        folds = int(options.get("inner_folds", CAL.INNER_FOLDS))
        ytr = train["label"].to_numpy(int)
        if len(set(ytr)) < 2 or (method.startswith("cv_") and int(ytr.sum()) < folds):
            raise Skip(f"the earlier saved predictions hold {int(ytr.sum())} case(s) of {len(ytr)} rows: {method} needs both classes"
                       + (f" and at least {folds} cases for its inner folds" if method.startswith("cv_") else ""))
        cal = CAL.make(method, **options).fit(train["score"].to_numpy(float), train["label"].to_numpy(int))
        p = np.clip(cal.transform(valid["score"].to_numpy(float)), 0.0, 1.0)
        y = valid["label"].to_numpy(int)
        m = CAL.cal_metrics(y, p)
        m["neg_brier"] = -m["brier"]
        m["raw_brier"] = CAL.cal_metrics(y, valid["score"].to_numpy(float))["brier"]
        m["brier_weighted"] = float(np.average((p - y) ** 2, weights=valid["weight"].to_numpy(float)))
        m["calibration_rows"] = int(len(train))
        p_train = np.clip(cal.transform(train["score"].to_numpy(float)), 0.0, 1.0)
        m["tier_cutoffs"] = {cm: CAL.cutoffs(cm, train["label"].to_numpy(int), p_train, p) for cm in self.cfg["cutoff_methods"]}
        m["threshold"] = None
        m["confusion_matrix"] = M.confusion(y, p >= 0.5)
        preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": pd.to_datetime(valid["ref_day"]).astype(str).to_numpy(),
                              "label": y, "score": p})
        resolved = {"method": method, "eps": CAL.EPS, "inner_folds": folds, "bins": int(options.get("bins", CAL.BINS)), "C": float(options.get("C", 1e6)), "seed": CAL.SEED,
                    "calibration_rows": int(len(train)), "calibrator": type(cal).__name__}
        return preds, m, resolved


class ListCandidate(Candidate):
    """One list design; the setting is {cadence, size, horizon}."""

    def __init__(self, name: str, simplicity_rank: int, thresholds: Dict[str, Any]):
        super().__init__(name=name, family="list", simplicity_rank=simplicity_rank, requires=())
        self.thresholds = thresholds

    def fit_score(self, train, valid, params, seed):
        m = LI.evaluate_design(valid, valid["score"], params["cadence"], int(params["size"]), int(params["horizon"]))
        m["threshold"] = None
        m["confusion_matrix"] = M.confusion(valid["label"].to_numpy(int), np.zeros(len(valid), int))
        preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": pd.to_datetime(valid["ref_day"]).astype(str).to_numpy(),
                              "label": valid["label"].to_numpy(int), "score": valid["score"].to_numpy(float)})
        return preds, m, dict(params)


def make_calibration_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: CalibrationCandidate(c["name"], int(c["simplicity_rank"]), cfg["calibration"], cfg["thresholds"])
            for c in cfg["candidates"]}


def make_list_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: ListCandidate(c["name"], int(c["simplicity_rank"]), cfg["thresholds"]) for c in cfg["candidates"]}


def saved_provider(contest: str):
    from ew.core import config
    cfg = config.load_contest_config(contest)
    key = "calibration" if contest == "calibration" else "lists"
    return lambda: SavedPredictions(cfg[key]["source_contest"])


# ---------------------------------------------------------------------------------------------- running
def run_calibration(runner, scale: str = "full", stage: int = 1) -> Dict[str, Any]:
    """Fit the 8 calibrators on earlier saved weeks, score each fold, write rows, report and the winner (simpler within 0.01)."""
    from ew.contest import selector
    from ew.contest.grid import expand_grid
    stats = runner.run_jobs(list(expand_grid(runner.contest_cfg)), scale, stage)
    rows = runner._finish(scale, stage, stats["stopped"])
    selector.build_winner(runner.contest, rows, scale, runner.rules)
    return stats


def tied_groups(table, margin: float):
    """Group ranked settings: designs with identical per-fold metrics cannot be told apart; designs within `margin` of the best are tied
    with it. Returns a list of groups (each a list of settings), best first."""
    groups = []
    for e in table:
        key = tuple(round(v, 12) for _, v in sorted(e["fold_scores"].items()))
        for g in groups:
            if g["key"] == key:
                g["members"].append(e)
                break
        else:
            groups.append({"key": key, "members": [e], "mean": e["mean_metric"]})
    best = groups[0]["mean"] if groups else 0.0
    for g in groups:
        g["within_margin_of_best"] = bool(best - g["mean"] <= margin + 1e-12)
    return groups


def decide_lists(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any], in_use: Dict[str, Any], reason: str = ""):
    """Report the 18 designs. Designs that cannot be told apart are reported as tied (no winner is claimed between them); the
    design in use stays. The reason is added to report.md."""
    from ew.contest import selector
    from ew.core import paths
    from ew.predictor import studies
    table = selector.rank(selector.setting_table(rows, scale, rules["metric"]))
    if not table:
        return None
    groups = tied_groups(table, rules["margin"])
    used = next((e for e in table if e["setting"].get("cadence") == in_use["cadence"] and e["setting"].get("size") == in_use["size"]
                 and e["setting"].get("horizon") == in_use["horizon"]), None)
    top = groups[0]
    claims = len(top["members"]) == 1 and not any(g["within_margin_of_best"] for g in groups[1:])
    out = {
        "design_in_use": in_use, "design_in_use_result": studies._brief(used) if used else None,
        "tied_groups": [{"designs": [m["setting"] for m in g["members"]], "mean_metric": g["mean"], "identical_on_every_fold": len(g["members"]) > 1,
                         "within_margin_of_best": g["within_margin_of_best"]} for g in groups],
        "best_by_precision": {"claimed": bool(claims), "designs": [m["setting"] for m in top["members"]], "mean_metric": top["mean"],
                              "tied": not claims},
        "designs": [studies._brief(e) for e in table], "changed": False, "tie_reason": reason,
        "note": "the design in use stays unless the user changes it; no winner is claimed between designs that cannot be told apart"}
    path = studies.write_outcome(contest, scale, out)
    report = paths.get_report_path(contest)
    if report.is_file():
        lines = ["", "## Designs that cannot be told apart", "", reason.strip() if reason else "", ""]
        for i, g in enumerate(groups, 1):
            if len(g["members"]) > 1:
                names = ", ".join(f"{m['setting']['cadence']} {m['setting']['size']} / {m['setting']['horizon']} days" for m in g["members"])
                lines.append(f"- Tied group {i} (mean {rules['metric']} {g['mean']:.4f}, identical on every fold): {names}.")
        lines.append(f"- Best design: {'one design' if claims else 'tied between ' + str(len(top['members'])) + ' designs; no winner claimed'}.")
        with report.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    return path


def run_lists(runner, scale: str = "full", stage: int = 1) -> Dict[str, Any]:
    """Score the 18 list designs on the saved validation predictions (no training)."""
    from ew.contest.grid import expand_grid
    stats = runner.run_jobs(list(expand_grid(runner.contest_cfg)), scale, stage)
    rows = runner._finish(scale, stage, stats["stopped"])
    decide_lists(runner.contest, rows, scale, runner.rules, runner.contest_cfg["lists"]["design_in_use"], runner.contest_cfg["lists"].get("tie_reason", ""))
    return stats
