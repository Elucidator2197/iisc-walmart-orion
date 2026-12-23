"""Write the detector scores that fusion and A+B read, in the format of ew/predictor/a_plus_b.py (AG5 decision 4):

  data/features/detector_scores/<contest>/<detector id>/<fold>.parquet   columns pc_key, ref_day, score, role
  data/features/detector_scores/<contest>/index.json                      id -> candidate, setting, mean validation ROC-AUC, rank
  data/features/detector_scores/ranking.json                              {contest: [detector ids, best first]}

role 'valid': the score of a validation row from a detector fitted on all healthy rows of the fold's training weeks.
role 'train': the OUT-OF-FOLD score of a training row. The PCs of the training weeks are split into 5 groups by a salted hash of the PC
key (ew.detectors.base.oof_group); group g is scored by a detector fitted on the healthy rows of the OTHER four groups, so a detector never
scores a PC with a model fitted on that PC's group. Only the top `oof_top_n` settings of a contest (3 in the first plan, 5 since EXTENDED_GRIDS) (by mean validation ROC-AUC over the folds) get
out-of-fold scores; the other settings are scored on validation rows only (the engine's predictions). A declared-missing score is not written
(a row absent from the file has no score). Paths come from ew.core.paths.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.contest import selector
from ew.contest.candidate import Skip
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_str
from ew.detectors.base import OOF_GROUPS, RowViews, oof_groups

ROW_BASED = {"iforest", "pca", "unusual_count", "lof", "ocsvm", "autoencoder", "elliptic_envelope", "knn_distance", "hbos", "copod", "ecod", "half_space_trees", "deep_svdd"}
DAILY = {"cusum", "zscore", "ewma"}
COUNTS = {"count_pca", "count_iforest", "count_lof", "simple_rule_volume", "simple_rule_any_critical", "count_tfidf_pca", "count_tfidf_iforest", "count_tfidf_lof", "count_rarity"}


def detector_id(candidate: str, setting: Dict[str, Any]) -> str:
    """<candidate>__<8 hex of the setting>: a directory name that identifies one setting."""
    return f"{candidate}__{sha256_str(canonical_json(setting))[:8]}"


def report_only(contest: str, setting: Dict[str, Any]) -> bool:
    """True for a setting that is scored, saved and reported but never served: it has a truthy value for a parameter listed in `detectors.report_only_params` of the contest YAML
    (log_detectors: `events_source`, the d3_events second source failed the label-neutrality check of STEP 3C, results/eda/d3_events_counts_matched.csv). Such a setting
    never wins, never enters the top lists, and gets no score files, so it cannot reach fusion, A or A+B."""
    keys = (config.load_contest_config(contest).get("detectors") or {}).get("report_only_params") or []
    return any(bool(setting.get(k)) for k in keys)


def top_settings(rows: pd.DataFrame, scale: str, n: int = 3, metric: str = "roc_auc", contest: Optional[str] = None) -> List[Dict[str, Any]]:
    """The n best settings by mean validation ROC-AUC over the folds (plain ranking; ties are the winner rule's business). With `contest`, report-only settings are left out."""
    table = selector.rank(selector.setting_table(rows, scale, metric))
    if contest is not None:
        table = [e for e in table if not report_only(contest, e["setting"])]
    return table[:n]


def warm(det_name: str, views: RowViews) -> None:
    """Build the expensive view once on the full table so subsets reuse it."""
    if det_name in ROW_BASED:
        views.x135()
    elif det_name in DAILY:
        views.daily(int(views.cfg["span"]))
    elif det_name in COUNTS:
        from ew.detectors.log.count_pca import counts_view
        counts_view(views)
        views.cached("volume", lambda t: __import__("ew.detectors.log.rule_volume", fromlist=["x"])._volume(t, views.cfg))
        views.cached("critical", lambda t: __import__("ew.detectors.log.rule_any_critical", fromlist=["x"])._critical(t, views.cfg))


def oof_train_scores(candidate, setting: Dict[str, Any], train: pd.DataFrame, seed: int, views: RowViews,
                     spy: Optional[Callable] = None) -> Tuple[List[pd.DataFrame], List[str]]:
    """The out-of-fold score of every training row (role 'train'), group by group: group g is scored by a detector fitted on the healthy rows of the other groups.

    `views` are the row views of `train` (the caller builds them once and may have fitted other detectors on slices of them). Returns the score frames (one per group
    that could be fitted) and the reasons of the groups that could not (a detector that cannot be fitted scores nothing: those rows have no score). Used by the score
    files of the contests (`export_fold`) and by the freeze (ew.freeze.detector_fit), so both score training rows the same way."""
    healthy = (train["label"].to_numpy() == 0)
    groups = oof_groups(train["pc_key"])
    out: List[pd.DataFrame] = []
    skipped: List[str] = []
    for g in range(OOF_GROUPS):
        fit_mask = healthy & (groups != g)
        score_mask = groups == g
        if spy:
            spy(group=g, fit_pcs=set(train.loc[fit_mask, "pc_key"]), scored_pcs=set(train.loc[score_mask, "pc_key"]))
        det_g = candidate.make(setting)
        try:
            det_g.fit(views.subset(fit_mask), seed)
            out.append(_frame(train[score_mask], det_g.score(views.subset(score_mask)), "train"))
        except Skip as e:
            skipped.append(f"train group {g}: {e}")
    return out, skipped


def export_fold(contest: str, candidate, setting: Dict[str, Any], train: pd.DataFrame, valid: pd.DataFrame, fold: str, seed: int,
                spy: Optional[Callable] = None) -> pd.DataFrame:
    """The score file of one detector setting and fold: validation scores plus out-of-fold training scores."""
    dcfg = candidate.dcfg
    views = RowViews(train, dcfg)
    warm(candidate.name, views)
    healthy = (train["label"].to_numpy() == 0)
    out = []
    # validation rows: a detector fitted on all healthy training rows
    skipped: List[str] = []
    det = candidate.make(setting)
    try:
        det.fit(views.subset(healthy), seed)
        out.append(_frame(valid, det.score(RowViews(valid, dcfg)), "valid"))
    except Skip as e:                                        # a detector that cannot be fitted here scores nothing (the rows have no score file entry)
        skipped.append(f"valid: {e}")
    # training rows: out-of-fold
    frames, train_skipped = oof_train_scores(candidate, setting, train, seed, views, spy)
    out.extend(frames)
    skipped.extend(train_skipped)
    res = pd.concat(out, ignore_index=True) if out else pd.DataFrame({"pc_key": [], "ref_day": [], "score": [], "role": []})
    res.attrs["skipped_fits"] = skipped
    p = paths.get_detector_score_path(contest, detector_id(candidate.name, setting), fold)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    res.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(p)
    return res


def _frame(table: pd.DataFrame, score: np.ndarray, role: str) -> pd.DataFrame:
    ok = ~np.isnan(score)
    return pd.DataFrame({"pc_key": table["pc_key"].to_numpy()[ok], "ref_day": pd.to_datetime(table["ref_day"]).to_numpy()[ok],
                         "score": score[ok], "role": role})


def oof_top_n(contest: str) -> int:
    """How many settings of a detector contest get out-of-fold scores: `detectors.oof_top_n` of its YAML (3 in the first plan, 5 since EXTENDED_GRIDS so that the fusion
    contest can take the top 5 of each contest)."""
    return int((config.load_contest_config(contest).get("detectors") or {}).get("oof_top_n", 3))


def export_top3(contest: str, provider, candidates: Dict[str, Any], rows: pd.DataFrame, scale: str, folds: List[str], seed: int = 0,
                n: Optional[int] = None, log=print) -> Dict[str, Any]:
    """Write the score files of the top n settings of a contest (default `oof_top_n`) and update index.json and ranking.json."""
    n = oof_top_n(contest) if n is None else n
    top = top_settings(rows, scale, n, contest=contest)
    index = {}
    ranking = []
    for rank, e in enumerate(top, 1):
        det_id = detector_id(e["candidate"], e["setting"])
        index[det_id] = {"candidate": e["candidate"], "setting": e["setting"], "mean_roc_auc": e["mean_metric"], "rank": rank, "folds": folds}
        ranking.append(det_id)
        for fold in folds:
            train, valid = provider.get(scale, fold)
            export_fold(contest, candidates[e["candidate"]], e["setting"], train, valid, fold, seed)
            log(f"{contest}: wrote scores of {det_id} for {fold}")
    ip = paths.get_detector_scores_dir() / contest / "index.json"
    ip.parent.mkdir(parents=True, exist_ok=True)
    ip.write_text(json.dumps(index, indent=1, default=str), encoding="utf-8")
    rp = paths.get_detector_ranking_path()
    cur = json.loads(rp.read_text()) if rp.is_file() else {}
    cur[contest] = ranking
    rp.write_text(json.dumps(cur, indent=1), encoding="utf-8")
    return {"ranking": ranking, "index": index}


def decide_detectors(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """winner.json of a detector contest: the winner (tie rule: a gap under the margin goes to the simpler setting), the top 1 and the
    top 3 by mean ROC-AUC, with the numbers of the other measures and labels."""
    from ew.predictor import studies
    full = selector.rank(selector.setting_table(rows, scale, rules["metric"]))
    table = [e for e in full if not report_only(contest, e["setting"])]
    if not table:
        return None
    winner, rule, tie, runner_up = selector.pick_winner(table, rules["margin"], rules["switching"])
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")]

    def extra(e):
        keep = {}
        for r in ok.itertuples():
            if json.loads(r.params_json)["setting"] == e["setting"] and r.candidate == e["candidate"]:
                for k, v in json.loads(r.metrics_json).items():
                    if isinstance(v, (int, float)) and not isinstance(v, bool) and k not in ("confusion_matrix",):
                        keep.setdefault(k, []).append(v)
        return {k: float(np.nanmean(v)) for k, v in keep.items() if len(v) and not np.all(np.isnan(v))}

    top = [dict(studies._brief(e), detector_id=detector_id(e["candidate"], e["setting"]), candidate=e["candidate"], means=extra(e)) for e in table[:max(3, oof_top_n(contest))]]
    return studies.write_outcome(contest, scale, {
        "winner": dict(studies._brief(winner), candidate=winner["candidate"], detector_id=detector_id(winner["candidate"], winner["setting"]),
                       means=extra(winner)), "rule": rule, "tie_flag": tie,
        "runner_up": dict(studies._brief(runner_up), candidate=runner_up["candidate"]) if runner_up else None,
        "top1": top[:1], "top3": top[:3], "top5": top[:5], "metric": rules["metric"],
        "report_only": [dict(studies._brief(e), candidate=e["candidate"]) for e in full if report_only(contest, e["setting"])][:5]})
