"""Architecture A+B: B with the detector scores of A as extra input columns (PLAN 6). No fusion step.

Score files (written by the detector contests, AG5), under data/features/detector_scores/:
  ranking.json                                {"metric_detectors": [id, ...], "log_detectors": [id, ...]}   best first
  <contest>/<detector id>/<fold>.parquet      columns pc_key, ref_day, score, role  (role 'train' = out-of-fold score of a
                                              training-week row; 'valid' = score from the detector fitted on the training weeks)
Score sets: none; top1 = the best detector of each of the two contests (2 columns); top3 = the best three of each (6 columns).
Only whole-fleet sources are served (AG6 decision 2): the metric detectors and the event-ID count detectors. No flag is built from
the availability of log data; a missing score stays NaN and is filled by the median imputer of the model.
Part 1 (stage 1, 'test'): B's winning setting with and without each set on the 4 forward folds, add-on rule.
Part 2 (stage 2, 'finalists'): only if a set passed, B's finalists rerun with the better set; the best 3 get seeds 1 and 2;
the setting is chosen by the tie and switching rules. Both parts write to results/a_plus_b/rows.parquet, told apart by the
'part' setting (and the stage).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.contest import selector
from ew.contest.candidate import Candidate, Skip
from ew.contest.grid import Setting
from ew.core import paths
from ew.evaluation import metrics as M
from ew.predictor import families, studies

KEY = ["pc_key", "ref_day"]


def ranking(root: Optional[Path] = None) -> Dict[str, List[str]]:
    p = (root or paths.get_detector_scores_dir()) / "ranking.json"
    if not p.is_file():
        raise FileNotFoundError(f"{p} is missing: the detector contests (AG5) write the detector scores and their ranking")
    return json.loads(p.read_text())


def score_columns(set_name: str, cfg: Dict[str, Any], rank: Optional[Dict[str, List[str]]] = None) -> List[Tuple[str, str]]:
    """[(contest, detector id)] of a score set, in column order."""
    n = int(cfg["score_sets"][set_name])
    if n == 0:
        return []
    rank = rank or ranking()
    return [(c, d) for c in cfg["detector_contests"] for d in rank[c][:n]]


def col_name(contest: str, det: str) -> str:
    return f"ab_{contest}__{det}"


def load_scores(fold: str, cols: List[Tuple[str, str]], role: str, root: Optional[Path] = None) -> pd.DataFrame:
    """Score columns of one fold and role, keyed by (pc_key, ref_day)."""
    base = root or paths.get_detector_scores_dir()
    out: Optional[pd.DataFrame] = None
    for c, d in cols:
        p = pd.read_parquet(base / c / d / f"{fold}.parquet")
        p = p[p["role"] == role][KEY + ["score"]].rename(columns={"score": col_name(c, d)})
        p["ref_day"] = pd.to_datetime(p["ref_day"])
        out = p if out is None else out.merge(p, on=KEY, how="outer")
    return out if out is not None else pd.DataFrame(columns=KEY)


def attach_scores(df: pd.DataFrame, fold: str, set_name: str, cfg: Dict[str, Any], role: str, root: Optional[Path] = None,
                  rank: Optional[Dict[str, List[str]]] = None) -> Tuple[pd.DataFrame, List[str]]:
    """df with the set's score columns (column names returned in model order). No availability flag is added."""
    cols = score_columns(set_name, cfg, rank)
    if not cols:
        return df, []
    sc = load_scores(fold, cols, role, root)
    m = df.assign(ref_day=pd.to_datetime(df["ref_day"])).merge(sc, on=KEY, how="left")
    names = [col_name(c, d) for c, d in cols]
    m.attrs.update(df.attrs)
    return m, names


class APlusBCandidate(families.FamilyCandidate):
    """A family of B with the detector scores of a set (setting score_set) as extra inputs."""

    def __init__(self, family: str, simplicity_rank: int, cfg: Dict[str, Any], scores_root: Optional[Path] = None,
                 ranking_override: Optional[Dict[str, List[str]]] = None):
        super().__init__(family, simplicity_rank, cfg["thresholds"])
        self.ab, self.root, self.rank = cfg["a_plus_b"], scores_root, ranking_override

    def fit_score(self, train, valid, params, seed):
        if len(train) == 0:
            raise Skip("no training rows in this fold")
        fold = str(valid["week"].iloc[0])
        mparams = {k: v for k, v in params.items() if k not in ("score_set", "part")}
        if not mparams:                                       # the YAML entries of this contest carry only score_set and part: they are placeholders for the candidates, never settings
            raise ValueError(f"a_plus_b setting {params} has no model parameters: a placeholder. The settings of this contest are B's winning setting (part 1) and B's finalists (part 2), "
                             f"built by part1_settings and part2_settings")
        train, valid = self.prepare(train, valid, mparams, seed)
        tr, cols = attach_scores(train, fold, params["score_set"], self.ab, "train", self.root, self.rank)
        va, _ = attach_scores(valid, fold, params["score_set"], self.ab, "valid", self.root, self.rank)
        profile = bool(mparams.get("profile_codes"))
        base = F.FEATURE_COLS + (families.PR.COLS if profile else [])
        x_tr, x_va = tr[base + cols].to_numpy(float), va[base + cols].to_numpy(float)
        model = families.build_model(self.family, mparams, seed)
        model.fit(x_tr, tr["label"].to_numpy(int))
        preds, metrics = families.score_with_metrics(model, tr, va, x_tr, x_va, self.thresholds, seed)
        metrics["score_columns"] = cols
        return preds, metrics, families.plain_params(model)


def make_a_plus_b_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: APlusBCandidate(c["name"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}


def winner_setting(source_contest: str, scale: str = "full") -> Dict[str, Any]:
    """B's winning setting {candidate, family, params} from the predictor contest's winner.json."""
    w = json.loads(paths.get_winner_path(source_contest, scale).read_text())
    return w["setting"]


def part1_settings(win: Dict[str, Any], cfg: Dict[str, Any]) -> List[Setting]:
    """B's winning setting with each score set (none is the reference)."""
    out = []
    for name in cfg["a_plus_b"]["score_sets"]:
        p = {**win["params"], "score_set": name, "part": "test"}
        out.append(Setting(win["candidate"], win["family"], p, tier=1, reference=(name == "none"), simplicity_rank=1))
    return out


def decide_part1(rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Dict[str, Any]:
    """Add-on rule of each score set against none. Returns {set: {passed, gain, better_folds, ...}, best}."""
    table = [e for e in selector.setting_table(rows, scale, rules["metric"]) if e["setting"].get("part") == "test"]
    by = {e["setting"]["score_set"]: e for e in table}
    out: Dict[str, Any] = {}
    if "none" not in by:
        return {"sets": {}, "passed": [], "best": None}
    for name, e in by.items():
        if name == "none":
            continue
        ok, gain, better = selector.evaluate_addon_rule(by["none"], e, rules["addon"]["min_gain"], rules["addon"]["folds_better"])
        out[name] = {"passed": bool(ok), "gain": gain, "better_folds": better, "with_mean": e["mean_metric"], "none_mean": by["none"]["mean_metric"]}
    passed = [n for n, v in out.items() if v["passed"]]
    best = max(passed, key=lambda n: out[n]["with_mean"]) if passed else None
    return {"sets": out, "passed": passed, "best": best}


def part2_settings(finalists: List[Dict[str, Any]], set_name: str, win: Dict[str, Any]) -> List[Setting]:
    """B's finalists with the chosen score set; the winning setting with the set is the reference."""
    out = []
    for f in finalists:
        p = {**f["setting"], "score_set": set_name, "part": "finalists"}
        is_ref = f["candidate"] == win["candidate"] and f["setting"] == win["params"]
        out.append(Setting(f["candidate"], f["family"], p, tier=1, reference=is_ref, simplicity_rank=int(f.get("simplicity_rank", 1))))
    return out


def decide(runner_contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """winner.json: adopted or not adopted, with the numbers of both parts."""
    p1 = decide_part1(rows, scale, rules)
    body: Dict[str, Any] = {"part1": p1, "adopted": bool(p1["best"]), "rule": rules["addon"]}
    if p1["best"]:
        t2 = [e for e in selector.setting_table(rows, scale, rules["metric"]) if e["setting"].get("part") == "finalists"]
        if t2:
            winner, rule, tie, runner_up = selector.pick_winner(t2, rules["margin"], rules["switching"])
            body["part2"] = {"winner": studies._brief(winner), "rule": rule, "tie_flag": tie,
                             "runner_up": studies._brief(runner_up) if runner_up else None, "family": winner["family"]}
    else:
        body["note"] = "not adopted: no score set passed the add-on rule; B stays"
    return studies.write_outcome(runner_contest, scale, body)
