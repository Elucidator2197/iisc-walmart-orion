"""Round 0: the frame studies first (they change the rows), then the learning curve and the reference reproduction.

1. window and warning gap: every setting at dev scale on the four folds; then their finalists and the setting in use (gap 3, look-back 45 days at 7 minimum days) at full scale.
2. The frame is only changed by the switching rule (+0.008 mean ROC-AUC and better on 3 of 4 folds against the setting in use). If a setting passes it, R0 STOPS: nothing is
   rebuilt and the learning curve does not run; the user decides (`frame_choice` writes docs/build_log/R0_frame_choice.md).
3. learning curve (3 weeks .. all weeks, four folds, dev scale) and the reference reproduction (full scale, four folds): the reproduction must give 0.7832 within 0.006 or R0 stops.
4. K = the smallest number of training weeks whose mean ROC-AUC is within 0.006 of the mean with all weeks (`choose_k`, docs/build_log/R0_choice.md).
Everything is screening output under results/<contest>/rounds/R0/. No time limit.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.contest import selector
from ew.contest.grid import expand_grid
from ew.contest.store import read_rows
from ew.core import config, paths
from ew.predictor import studies
from ew.rounds import context, spec as S
from ew.rounds.runner import make_round_runner

Log = Callable[[str], None]
FRAME_STUDIES = ("gap", "window")


def _docs() -> Any:
    return paths.get_docs_dir() / "build_log"


def study_rows(contest: str, scale: str) -> pd.DataFrame:
    with context.activate(S.for_round("R0")):
        rows = read_rows(contest)
    return rows[(rows["scale"] == scale)] if len(rows) else rows


def run_frame_study(name: str, spec: S.RoundSpec, log: Log) -> Dict[str, Any]:
    """Every setting at dev on the four folds, then the finalists and the setting in use at full."""
    runner = make_round_runner(name, spec)
    keys = runner.contest_cfg["study"]["frame_variant"]
    allv = expand_grid(runner.contest_cfg)
    log(f"R0 {name}: {len(allv)} settings at dev scale, four folds")
    st = studies.run_by_variant(runner, allv, "dev", 1, keys)
    rows = runner._finish("dev", 1, st["stopped"])
    if st["stopped"]:
        return {"stopped": True}
    studies.DECIDERS[name](name, rows, "dev", runner.rules)
    fin_cfg = runner.rules["finalists"]
    by_id = {S.setting_id(s.candidate_name, s.params): s for s in allv}
    chosen = selector.select_finalists(selector.setting_table(rows, "dev", runner.rules["metric"]), fin_cfg["per_family"], fin_cfg["within_noise"], fin_cfg["max_per_family"], True)
    fin = [by_id[e["setting_id"]] for fam in chosen.values() for e in fam]
    log(f"R0 {name}: {len(fin)} finalists and settings in use at full scale")
    st2 = studies.run_by_variant(runner, fin, "full", 2, keys)
    rows = runner._finish("full", 2, st2["stopped"])
    if not st2["stopped"]:
        studies.DECIDERS[name](name, rows, "full", runner.rules)
    return {"dev": st, "full": st2, "finalists": len(fin)}


def scores_table(contest: str, scale: str, metric: str = "roc_auc") -> List[Dict[str, Any]]:
    return selector.setting_table(study_rows(contest, scale), scale, metric)


def frame_choice(log: Log = print) -> Dict[str, Any]:
    """docs/build_log/R0_frame_choice.md: every window and gap setting, its mean ROC-AUC per fold at dev and full, the margin over the setting in use and whether the switching
    rule (+0.008 and better on 3 of 4 folds) is met. Returns {'switch': [...], 'frame_stays': bool}."""
    rules = selector.rules_from_config(config.load_project_config(), config.load_contest_config("window"))["switching"]
    lines = ["# R0 frame choice: window and warning gap", "",
             f"Screening results (R0). The setting in use is 43 days of readings (look-back 45 days, 7 minimum days) and a 3-day gap (on each frame design). A different setting replaces it only by the "
             f"switching rule: +{rules['min_gain']} mean ROC-AUC and better on {rules['folds_better']} of 4 folds. Margin = mean ROC-AUC of the setting minus that of the setting in use, on the same scale and design.", ""]
    switch: List[Dict[str, Any]] = []
    for contest, group_key in (("gap", "design"), ("window", None)):
        for scale in ("dev", "full"):
            tab = scores_table(contest, scale)
            lines += [f"## {contest}, {scale} scale", "", "| setting | " + " | ".join(f"fold {f[-3:]}" for f in S.forward_folds()) + " | mean | margin over in use | folds better | rule met |", "|---|" + "---|" * (len(S.forward_folds()) + 4)]
            if not tab:
                lines += ["| (no ok rows) |", ""]
                continue
            for e in selector.rank(tab):
                group = [x for x in tab if group_key is None or x["setting"][group_key] == e["setting"][group_key]]
                ref = next((x for x in group if x["reference"]), None)
                if ref is None:
                    margin, better, met = None, None, False
                elif e is ref:
                    margin, better, met = 0.0, 0, False
                else:
                    margin = e["mean_metric"] - ref["mean_metric"]
                    better = sum(1 for f in S.forward_folds() if f in e["fold_scores"] and f in ref["fold_scores"] and e["fold_scores"][f] > ref["fold_scores"][f] + 1e-12)
                    met = bool(margin >= rules["min_gain"] - 1e-12 and better >= rules["folds_better"])
                if met:
                    switch.append({"contest": contest, "scale": scale, "setting": e["setting"], "margin": margin, "folds_better": better})
                fs = " | ".join(f"{e['fold_scores'][f]:.4f}" if f in e["fold_scores"] else "-" for f in S.forward_folds())
                lines.append(f"| {json.dumps(e['setting'], sort_keys=True)}{' (in use)' if e['reference'] else ''} | {fs} | {e['mean_metric']:.4f} | "
                             f"{'-' if margin is None else format(margin, '+.4f')} | {'-' if better is None else better} | {'YES' if met else 'no'} |")
            lines.append("")
    stays = not switch
    lines += ["## Decision", "", ("The frame stays: no setting passes the switching rule on either scale." if stays else
                                  "**A different window or gap passes the switching rule. STOP: the frame is not rebuilt and the learning curve is not run; the user decides.** Passing settings: "
                                  + "; ".join(f"{s['contest']} {s['scale']} {json.dumps(s['setting'], sort_keys=True)} (margin {s['margin']:+.4f}, better on {s['folds_better']} folds)" for s in switch)), ""]
    out = _docs() / "R0_frame_choice.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    return {"switch": switch, "frame_stays": stays, "file": str(out)}


def run_curve(spec: S.RoundSpec, log: Log) -> Dict[str, Any]:
    runner = make_round_runner("learning_curve", spec)
    allv = expand_grid(runner.contest_cfg)
    log(f"R0 learning_curve: {len(allv)} settings at dev scale, four folds")
    st = studies.run_by_variant(runner, allv, "dev", 1, runner.contest_cfg["study"]["frame_variant"])
    rows = runner._finish("dev", 1, st["stopped"])
    if not st["stopped"]:
        studies.DECIDERS["learning_curve"]("learning_curve", rows, "dev", runner.rules)
    return st


def curve_table() -> pd.DataFrame:
    tab = scores_table("learning_curve", "dev")
    out = pd.DataFrame([{"train_weeks": e["setting"]["train_weeks"], "mean_roc_auc": e["mean_metric"], **{f"fold_{f[-3:]}": e["fold_scores"].get(f) for f in S.forward_folds()}} for e in tab])
    if out.empty:
        return out
    out["_o"] = out["train_weeks"].map(lambda w: 10 ** 6 if w is None or (isinstance(w, float) and np.isnan(w)) else w)
    return out.sort_values("_o").drop(columns="_o").reset_index(drop=True)


def choose_k(table: Optional[pd.DataFrame] = None, within: Optional[float] = None) -> Dict[str, Any]:
    """K = the smallest number of training weeks whose mean ROC-AUC is within `within` (0.006) of the mean ROC-AUC with all weeks."""
    t = curve_table() if table is None else table
    within = float(S.cfg()["learning_curve"]["within"]) if within is None else within
    if t.empty:
        return {"K": None, "reason": "no learning curve rows"}
    all_row = t[t["train_weeks"].isna()]
    if all_row.empty:
        return {"K": None, "reason": "no all-weeks row"}
    ref = float(all_row["mean_roc_auc"].iloc[0])
    cand = t[t["train_weeks"].notna()].sort_values("train_weeks")
    ok = cand[cand["mean_roc_auc"] >= ref - within - 1e-12]
    k = int(ok["train_weeks"].iloc[0]) if len(ok) else None
    return {"K": k, "all_weeks_mean": ref, "within": within, "reason": (f"K = {k}: the smallest number of training weeks with mean ROC-AUC {float(ok['mean_roc_auc'].iloc[0]):.4f}, within {within} of {ref:.4f} (all weeks)"
                                                                          if k is not None else f"no number of weeks is within {within} of all weeks ({ref:.4f}): K = all weeks")}


def write_choice(res: Dict[str, Any], table: pd.DataFrame) -> str:
    lines = ["# R0 choice of K (training weeks)", "", f"Screening: learning curve, dev scale, four folds, random forest reference setting (R0).", "",
             "Rule (docs/PLAN.md section 12): K = the smallest number of training weeks whose mean ROC-AUC is within 0.006 of the mean ROC-AUC with all weeks.", "",
             "| training weeks | " + " | ".join(f"fold {f[-3:]}" for f in S.forward_folds()) + " | mean ROC-AUC | within 0.006 of all weeks |", "|---|" + "---|" * (len(S.forward_folds()) + 2)]
    for r in table.itertuples(index=False):
        d = r._asdict()
        w = "all" if pd.isna(d["train_weeks"]) else int(d["train_weeks"])
        folds = " | ".join(f"{d.get('fold_' + f[-3:], float('nan')):.4f}" for f in S.forward_folds())
        near = "" if pd.isna(d["train_weeks"]) else ("yes" if res.get("all_weeks_mean") is not None and d["mean_roc_auc"] >= res["all_weeks_mean"] - res["within"] - 1e-12 else "no")
        lines.append(f"| {w} | {folds} | {d['mean_roc_auc']:.4f} | {near} |")
    lines += ["", f"**K = {res['K'] if res['K'] is not None else 'all weeks'}.** {res['reason']}", "", "R1 trains on K weeks, R2 on 2K weeks (all weeks when 2K covers every week before the fold)."]
    out = _docs() / "R0_choice.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    return str(out)


def run_reference(spec: S.RoundSpec, log: Log) -> Dict[str, Any]:
    """The reference setting of the predictor contest at full scale on the four folds; the target is 0.7832 within 0.006 (configs/frame.yaml reproduction)."""
    target = config.load_section("frame")["reproduction"]
    runner = make_round_runner("predictor", spec)
    ref = [s for s in expand_grid(runner.contest_cfg) if s.reference]
    log(f"R0 reference reproduction: {len(ref)} setting, full scale, four folds")
    st = runner.run_jobs(ref, "full", 1)
    rows = runner._finish("full", 1, st["stopped"])
    ok = rows[(rows["status"] == "ok") & (rows["scale"] == "full")].sort_values("fold")
    folds = {r.fold: json.loads(r.metrics_json)["roc_auc"] for r in ok.itertuples()}
    mean = float(np.mean(list(folds.values()))) if folds else float("nan")
    res = {"folds": folds, "mean_roc_auc": mean, "target_mean": target["mean_roc_auc"], "target_folds": target["folds"], "tolerance": target["tolerance"],
           "difference": mean - target["mean_roc_auc"], "passed": bool(len(folds) == 4 and abs(mean - target["mean_roc_auc"]) <= target["tolerance"]), "stopped": bool(st["stopped"])}
    out = _docs() / "R0_reference.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


def run_r0(log: Log = print, only: Optional[List[str]] = None) -> Dict[str, Any]:
    from ew.orchestrate import guard
    guard.require_temp_root("round R0")
    spec = S.for_round("R0")
    out: Dict[str, Any] = {"round": "R0", "label": spec.label()}
    log(f"R0: {spec.label()}; window and gap first, then the learning curve and the reference; no time limit")
    with context.activate(spec):
        for name in FRAME_STUDIES:
            if only and name not in only:
                continue
            out[name] = run_frame_study(name, spec, log)
            if out[name].get("stopped"):
                return {**out, "stopped": True}
        fc = frame_choice(log)
        out["frame_choice"] = fc
        if not fc["frame_stays"]:
            log("R0 STOP: a different window or gap passes the switching rule. See " + fc["file"])
            return {**out, "stopped": True, "stop_reason": "frame switch"}
        if not only or "learning_curve" in only:
            out["learning_curve"] = run_curve(spec, log)
            res = choose_k()
            out["K"] = res
            write_choice(res, curve_table())
        out["reference"] = run_reference(spec, log)
        if not out["reference"]["passed"]:
            log("R0 STOP: the reference does not reproduce 0.7832 within 0.006: " + json.dumps(out["reference"]["folds"]))
            return {**out, "stopped": True, "stop_reason": "reference"}
    return out
