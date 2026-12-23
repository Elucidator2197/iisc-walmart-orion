"""Frame studies of architecture B: warning gap, window (look-back) and learning curve (PLAN 4.3, 4.4).

These contests change the rows (the gap, the look-back, the minimum days, the frame design) or the training weeks, so a
job's frame variant comes from its setting (study.frame_variant in the contest YAML) and the runner is called once per
variant (run_by_variant). Every study fits the random forest reference setting (or extra trees) with seed 0.
Decisions: gap and window use the switching rule against the setting in use (gap 3 on the same design; look-back 45 with
7 days); the learning curve is reported as a curve. The agent never changes a default: the outcome goes to winner.json,
with default_changed: false, and the user decides. Variant frames are built on demand and cached under
data/cases/variants/<frame hash>/ by the frame provider.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from ew.contest import selector
from ew.contest.candidate import Candidate
from ew.contest.grid import Setting, expand_grid
from ew.contest.runner import ContestRunner
from ew.core import paths
from ew.core.hashing import canonical_json
from ew.predictor import families
from ew.predictor.families import matrix, plain_params, score_with_metrics


class StudyCandidate(Candidate):
    """The model of a study setting: study.models[setting.model] fitted on (a trimmed set of) the training weeks."""

    def __init__(self, name: str, simplicity_rank: int, study_cfg: Dict[str, Any], thresholds: Dict[str, Any]):
        super().__init__(name=name, family=name, simplicity_rank=simplicity_rank, requires=("sklearn",))
        self.models, self.thresholds = study_cfg["models"], thresholds

    def fit_score(self, train, valid, params, seed):
        spec = self.models[params.get("model", "reference")]
        family, mparams = spec["family"], dict(spec["params"])
        weeks = params.get("train_weeks")
        if weeks:
            keep = sorted(train["week"].unique())[-int(weeks):]
            train = train[train["week"].isin(keep)].reset_index(drop=True)
        profile = bool(mparams.get("profile_codes"))
        x_tr, x_va = matrix(train, profile), matrix(valid, profile)
        model = families.build_model(family, mparams, seed)
        model.fit(x_tr, train["label"].to_numpy(int))
        preds, metrics = score_with_metrics(model, train, valid, x_tr, x_va, self.thresholds, seed)
        metrics["train_weeks_used"] = int(train["week"].nunique())
        return preds, metrics, plain_params(model)


def make_study_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: StudyCandidate(c["name"], int(c.get("simplicity_rank", 1)), cfg["study"], cfg["thresholds"])
            for c in cfg["candidates"]}


def variant_of(setting: Setting, keys: Sequence[str]) -> Dict[str, Any]:
    """The frame variant of a setting: the values of the listed setting keys."""
    return {k: setting.params[k] for k in keys}


def run_by_variant(runner: ContestRunner, settings: List[Setting], scale: str, stage: int, keys: Sequence[str],
                   seeds: Optional[List[int]] = None, max_seconds: Optional[float] = None) -> Dict[str, Any]:
    """Run the settings, one runner call per distinct frame variant. Returns the summed counts."""
    groups: Dict[str, List[Setting]] = {}
    for s in settings:
        groups.setdefault(canonical_json(variant_of(s, keys)), []).append(s)
    total: Dict[str, Any] = {"total": 0, "ran": 0, "resumed": 0, "failed": 0, "skipped": 0, "trimmed": 0, "stopped": False}
    for vkey, group in groups.items():
        st = runner.run_jobs(group, scale, stage, seeds=seeds, variant=json.loads(vkey), max_seconds=max_seconds)
        for k in ("total", "ran", "resumed", "failed", "skipped", "trimmed"):
            total[k] += st[k]
        if st["stopped"]:
            total["stopped"] = True
            break
    return total


# ---------------------------------------------------------------------------------------------- outcomes
def write_outcome(contest: str, scale: str, data: Dict[str, Any]) -> Any:
    """Write winner.json (full scale) or winner_<scale>.json (smoke, dev; not for freeze) for a study outcome."""
    target = paths.get_winner_path(contest, scale=scale)
    target.parent.mkdir(parents=True, exist_ok=True)
    body = {"contest": contest, "scale": scale, "not_for_freeze": scale != "full", **data}
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(body, indent=2, default=str), encoding="utf-8")
    tmp.replace(target)
    return target


def _brief(e: Dict[str, Any]) -> Dict[str, Any]:
    return {"setting": e["setting"], "mean_metric": e["mean_metric"], "fold_scores": e["fold_scores"], "seeds": e["seeds"],
            "reference": e["reference"]}


def decide_gap(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any], group_key: str = "design") -> Any:
    """Switching rule of each gap against gap 3, inside each frame design. The default gap is never changed."""
    table = selector.setting_table(rows, scale, rules["metric"])
    designs: Dict[str, Any] = {}
    for d in sorted({e["setting"][group_key] for e in table}):
        sub = [e for e in table if e["setting"][group_key] == d]
        winner, rule, tie, runner_up = selector.pick_winner(sub, rules["margin"], rules["switching"])
        ref = next((e for e in sub if e["reference"]), None)
        designs[d] = {"winner": _brief(winner), "rule": rule, "tie_flag": tie, "runner_up": _brief(runner_up) if runner_up else None,
                      "reference": _brief(ref) if ref else None, "all": [_brief(e) for e in selector.rank(sub)],
                      "gain_of_winner_over_reference": (winner["mean_metric"] - ref["mean_metric"]) if ref else None}
    return write_outcome(contest, scale, {"designs": designs, "default_changed": False,
                                          "note": "the agent never changes the default; the user decides"})


def decide_window(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """Switching rule against the look-back in use (reference); one outcome over all settings."""
    table = selector.setting_table(rows, scale, rules["metric"])
    if not table:
        return None
    winner, rule, tie, runner_up = selector.pick_winner(table, rules["margin"], rules["switching"])
    ref = next((e for e in table if e["reference"]), None)
    return write_outcome(contest, scale, {"winner": _brief(winner), "rule": rule, "tie_flag": tie,
                                          "runner_up": _brief(runner_up) if runner_up else None,
                                          "reference": _brief(ref) if ref else None, "all": [_brief(e) for e in selector.rank(table)],
                                          "default_changed": False, "note": "the agent never changes the default; the user decides"})


def decide_curve(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """The learning curve: mean metric against the number of training weeks. No setting changes."""
    table = selector.setting_table(rows, scale, rules["metric"])
    if not table:
        return None
    curve = sorted(({"train_weeks": e["setting"]["train_weeks"], "mean_metric": e["mean_metric"], "fold_scores": e["fold_scores"]}
                    for e in table), key=lambda c: (c["train_weeks"] is None, c["train_weeks"] or 0))
    return write_outcome(contest, scale, {"curve": curve, "changes_setting": False})


DECIDERS = {"gap": decide_gap, "window": decide_window, "learning_curve": decide_curve}


def run_study(runner: ContestRunner, scale: str = "dev", tier: int = 1, stage: int = 1, max_seconds: Optional[float] = None) -> Dict[str, Any]:
    """Run a frame study (gap, window or learning_curve) and write its report and outcome."""
    contest = runner.contest
    keys = runner.contest_cfg["study"]["frame_variant"]
    settings = [s for s in expand_grid(runner.contest_cfg) if s.tier <= tier]
    stats = run_by_variant(runner, settings, scale, stage, keys, max_seconds=max_seconds)
    rows = runner._finish(scale, stage, stats["stopped"])
    DECIDERS[contest](contest, rows, scale, runner.rules)
    return stats
