"""`make plan` (python -m ew plan): the timing probe, the estimate of the hours, and the trimming order (PLAN 12, decision 3).

PROBE. For every candidate (every family of the predictor contest, and every candidate of every other contest) the first and the most expensive Tier-1 setting are
run on one fold (`plan.probe_fold`) at the dev scale and at the full scale (contests without a dev scale: full only). The probe jobs are ordinary jobs (stage 0, seed
0), stored like any other, so `make run` finds them already done. Seconds and peak memory come from the stored rows.

MODEL. Inside a candidate the time of a setting is linear in its `units` (trees times the features tried per split for forests, iterations or epochs for boosting
and neural models, 1 for the rest; `plan.units` in project.yaml): t = a + b * units fitted on the two probes (a >= 0), or the mean of the probes when the units are
equal. The seconds of one fold are multiplied by the number of folds and seeds of the scale. Stage 1 = every Tier-1 setting at dev scale (contests with a dev scale).
Stage 2 = per candidate `plan.stage2_finalist_share` settings at full scale at the candidate's mean time, plus `plan.best_for_seeds` candidates x 2 extra seeds, for contests
with a dev scale; every Tier-1 setting at full scale for the others. The model text is written to results/_plan.json with every number it used.

BUDGET AND TRIM. The totals are compared with `time_budget_hours` (stage 1: 8, stage 2: 6). When over, `trim_order` is applied one item at a time, each moving
settings from Tier 1 to Tier 2 (written to results/_trim.json, which `make run` applies), until the estimate fits; what was dropped is printed.
"""

from __future__ import annotations

import copy
import json
import math
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ew.contest.grid import Setting, expand_grid
from ew.core import config, paths
from ew.orchestrate import guard

PROBE_MODE = "plan_probe"       # the mode part of the run id of every probe job (`<contest>_plan_probe_<time>`); the probe-row audit (AG8) finds the rows by it


# ---------------------------------------------------------------------------------------------- the time model (pure functions)
def features_per_split(max_features: Any, n_inputs: int) -> float:
    if max_features in (None, "None"):
        return float(n_inputs)
    if max_features == "sqrt":
        return math.sqrt(n_inputs)
    if max_features == "log2":
        return math.log2(n_inputs)
    return float(max_features) * n_inputs if float(max_features) <= 1 else float(max_features)


def units(plan_cfg: Dict[str, Any], candidate: str, params: Dict[str, Any]) -> float:
    """Relative cost of a setting inside its candidate (see the module text)."""
    spec = (plan_cfg["units"] or {}).get(candidate)
    if not spec:
        return 1.0
    u = 1.0
    if "trees" in spec:
        u *= float(params.get(spec["trees"], 1) or 1)
    if "features" in spec:
        n = int(plan_cfg["n_inputs"])
        u *= features_per_split(params.get(spec["features"], "sqrt"), n) / math.sqrt(n)
    if "iterations" in spec:
        u *= float(params.get(spec["iterations"], 1) or 1)
    return u


def fit_line(points: List[Tuple[float, float]]) -> Tuple[float, float]:
    """(a, b) of t = a + b * units through the probes; with equal units (or one probe) b = 0 and a = the mean time. a is not allowed below 0."""
    pts = sorted(points)
    if len(pts) < 2 or pts[0][0] == pts[-1][0]:
        return float(np.mean([t for _, t in pts])) if pts else 0.0, 0.0
    (u1, t1), (u2, t2) = pts[0], pts[-1]
    b = (t2 - t1) / (u2 - u1)
    a = t1 - b * u1
    if a < 0:                                  # no negative fixed cost: scale through the origin
        return 0.0, float(np.mean([t / u for u, t in pts if u]))
    return float(a), float(b)


def predict(line: Tuple[float, float], u: float) -> float:
    return max(0.0, line[0] + line[1] * u)


def most_expensive(settings: List[Setting], plan_cfg: Dict[str, Any]) -> Setting:
    return max(settings, key=lambda s: (units(plan_cfg, s.candidate_name, s.params), -settings.index(s)))


def estimate_contest(cfg: Dict[str, Any], tier: int, lines: Dict[str, Dict[str, Tuple[float, float]]], plan_cfg: Dict[str, Any], project: Dict[str, Any],
                     has_dev: bool, trimmed: Optional[set] = None) -> Dict[str, Any]:
    """Seconds of stage 1 and stage 2 from the fitted lines {candidate: {scale: (a, b)}}. `trimmed` = set of (candidate, json params) moved to Tier 2."""
    from ew.orchestrate import steps
    trimmed = trimmed or set()
    sett = [s for s in expand_grid(cfg) if s.tier <= tier and (s.candidate_name, json.dumps(s.params, sort_keys=True, default=str)) not in trimmed]
    fs = {sc: steps.folds_and_seeds(cfg, sc) for sc in ("dev", "full")}
    nf = {sc: len(fs[sc]["folds"]) * len(fs[sc]["seeds"]) for sc in fs}
    s1 = s2 = 0.0
    by_cand: Dict[str, List[Setting]] = {}
    for s in sett:
        by_cand.setdefault(s.candidate_name, []).append(s)
    mean_full: Dict[str, float] = {}
    for cand, ss in by_cand.items():
        ln = lines.get(cand, {})
        t_full = [predict(ln["full"], units(plan_cfg, cand, s.params)) for s in ss] if "full" in ln else []
        mean_full[cand] = float(np.mean(t_full)) if t_full else 0.0
        if has_dev and "dev" in ln:
            s1 += sum(predict(ln["dev"], units(plan_cfg, cand, s.params)) for s in ss) * nf["dev"]
        if not has_dev:
            s2 += sum(t_full) * nf["full"]
        else:
            s2 += min(len(ss), int(plan_cfg["stage2_finalist_share"])) * mean_full[cand] * nf["full"]
    if has_dev and mean_full:
        top = sorted(mean_full.values(), reverse=True)[: int(plan_cfg["best_for_seeds"])]
        s2 += sum(top) * 2 * len(fs["full"]["folds"])                 # two extra seeds of the best candidates
    return {"stage1_hours": s1 / 3600.0, "stage2_hours": s2 / 3600.0, "settings": len(sett)}


# ---------------------------------------------------------------------------------------------- the trimming order
def _is(item: str, contest: str, cand: str, params: Dict[str, Any], rank_in_cand: int, ref: bool) -> bool:
    if item in ("windows_180_days", "windows_90_days"):
        return contest == "window" and params.get("window_days") == int(item.split("_")[1])
    if item == "linear_svm_sgd_knn_tree_second_third_settings":
        return contest == "predictor" and cand in ("linear_svm", "sgd", "knn", "decision_tree") and rank_in_cand >= 1
    if item == "lstm_8_to_4":
        return contest == "seq_detectors" and cand == "lstm" and rank_in_cand >= 4
    if item == "random_forest_max_features_0_3":
        return contest == "predictor" and cand == "random_forest" and params.get("max_features") == 0.3
    if item == "qdrant_duplicate_sweeps_to_defaults_and_0_80":
        if contest == "vectordb":
            return cand == "hnsw" and not ref
        if contest == "duplicates":
            return cand == "leader" and not ref and params.get("threshold") not in (0.75, 0.8, 0.85)
    return False


def trim_set(order: List[str], upto: int, contests: Dict[str, Dict[str, Any]]) -> Dict[str, set]:
    """Settings moved to Tier 2 by the first `upto` items of the trim order: {contest: {(candidate, json params)}}."""
    out: Dict[str, set] = {c: set() for c in contests}
    for item in order[:upto]:
        for c, cfg in contests.items():
            rank: Dict[str, int] = {}
            for s in expand_grid(cfg):
                if s.tier != 1:
                    continue
                r = rank.get(s.candidate_name, 0)
                rank[s.candidate_name] = r + 1
                if _is(item, c, s.candidate_name, s.params, r, bool(s.reference)):
                    out[c].add((s.candidate_name, json.dumps(s.params, sort_keys=True, default=str)))
    return out


def totals(est: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
    return {"stage1_hours": sum(e["stage1_hours"] for e in est.values()), "stage2_hours": sum(e["stage2_hours"] for e in est.values())}


def trim_to_budget(contests: Dict[str, Dict[str, Any]], lines: Dict[str, Any], plan_cfg: Dict[str, Any], project: Dict[str, Any], dev_flags: Dict[str, bool],
                   tier: int = 1) -> Dict[str, Any]:
    """Apply the trim order item by item until the estimate fits the budget. Returns the estimate before and after, the items applied and what they dropped."""
    budget = project["time_budget_hours"]
    order = list(project["trim_order"])

    def estimate(upto: int):
        tr = trim_set(order, upto, contests)
        est = {c: estimate_contest(cfg, tier, lines.get(c, {}), plan_cfg, project, dev_flags[c], tr[c]) for c, cfg in contests.items()}
        return est, tr

    est0, _ = estimate(0)
    t0 = totals(est0)
    applied, est, tr = 0, est0, {c: set() for c in contests}
    while (totals(est)["stage1_hours"] > budget["stage1"] or totals(est)["stage2_hours"] > budget["stage2"]) and applied < len(order):
        applied += 1
        est, tr = estimate(applied)
    dropped = {c: [{"candidate": cand, "params": json.loads(p)} for cand, p in sorted(v)] for c, v in tr.items() if v}
    t1 = totals(est)
    return {"before": t0, "after": t1, "budget": budget, "items_applied": order[:applied], "dropped": dropped, "per_contest_before": est0, "per_contest_after": est,
            "fits": bool(t1["stage1_hours"] <= budget["stage1"] and t1["stage2_hours"] <= budget["stage2"])}


# ---------------------------------------------------------------------------------------------- the probe (runs jobs)
def probe_contest(name: str, plan_cfg: Dict[str, Any], log=print) -> Dict[str, Any]:
    """Run the first and the most expensive Tier-1 setting of every candidate on the probe fold at every scale the contest has; return the measures."""
    from ew.orchestrate import steps
    spec = steps.spec_of(name)
    cfg = config.load_contest_config(name)                 # the contest settings are not edited for the probe: the probe fold is passed to run_jobs
    scales = ["dev", "full"] if spec.get("dev") else ["full"]
    runner = steps.make(name, PROBE_MODE, contest_cfg=cfg)
    allv = [s for s in expand_grid(cfg) if s.tier == 1] or expand_grid(cfg)
    by: Dict[str, List[Setting]] = {}
    for s in allv:
        by.setdefault(s.candidate_name, []).append(s)
    picks: List[Setting] = []
    for cand, ss in by.items():
        picks += [ss[0]] + ([most_expensive(ss, plan_cfg)] if most_expensive(ss, plan_cfg) is not ss[0] else [])
    measures: Dict[str, Dict[str, List[Tuple[float, float, float]]]] = {}
    for sc in scales:
        log(f"plan probe {name} {sc}: {len(picks)} job(s)")
        runner.run_jobs(picks, sc, 0, seeds=[0], folds=[plan_cfg["probe_fold"]])
        rows = runner.store.compact()
        ok = rows[(rows["scale"] == sc) & (rows["status"] == "ok") & (rows["fold"] == plan_cfg["probe_fold"])]
        for r in ok.itertuples():
            p = json.loads(r.params_json)["setting"]
            if not any(r.candidate == s.candidate_name and p == s.params for s in picks):
                continue
            measures.setdefault(r.candidate, {}).setdefault(sc, []).append((units(plan_cfg, r.candidate, p), float(r.seconds), float(r.peak_mb)))
    return measures


def apply_trim(name: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """The contest config with the settings of results/_trim.json moved from Tier 1 to Tier 2 (a copy; the YAML file is not touched)."""
    tp = paths.get_trim_path()
    if not tp.is_file():
        return cfg
    drop = json.loads(tp.read_text(encoding="utf-8")).get(name)
    if not drop:
        return cfg
    keys = {(d["candidate"], json.dumps(d["params"], sort_keys=True, default=str)) for d in drop}
    out = copy.deepcopy(cfg)
    for c in out["candidates"]:
        for s in c["settings"]:
            if (c["name"], json.dumps(s["params"], sort_keys=True, default=str)) in keys:
                s["tier"] = 2
    return out


def run_order_lines() -> List[str]:
    """The run order as `make run` follows it, built from `run_order` in configs/project.yaml and the `population.label` of each contest YAML (AG8 decision 4).

    Tier 1 first (every contest with tier_min 1, `variants` last); then Tier 2, which starts only after Tier 1 has finished: the Tier-2 settings of the same contests,
    then the contests with tier_min 2, each with its population label when its YAML has one, and `variants` once more."""
    from ew.orchestrate import run_all
    one = [e["contest"] for e, _ in run_all.schedule(1)]
    late = []
    for e in config.load_project_config()["run_order"]:
        if int(e.get("tier_min", 1)) >= 2:
            label = (config.load_contest_config(e["contest"]).get("population") or {}).get("label")
            late.append(f'{e["contest"]} ("{label}")' if label else e["contest"])
    return ["run order, Tier 1 (make run TIER=1): " + ", ".join(one),
            "run order, Tier 2 (make run TIER=2) starts only after Tier 1 has finished: the Tier-2 settings of the same contests, then " + ", ".join(late) + "; variants last"]


def run(only: Optional[List[str]] = None, log=print) -> Dict[str, Any]:
    guard.require_temp_root("plan")                 # a test never runs the probe on the real data and results (AG8 decision 3)
    project = config.load_project_config()
    plan_cfg = project["plan"]
    order = [e for e in project["run_order"] if e["kind"] not in ("variants", "issue_b", "issue_b2", "frame_v3", "frame_v3b", "direct_v1", "direct_daily_v1", "mixed_v1", "mixed_v2", "kg_v1", "explain_v1", "tiers_v1", "seq_v1", "kg_v2", "compare_v1", "direct_mix_v1") and (not only or e["contest"] in only)]       # Issue B rounds 1 and 2 have their own plan: no probe job is stored for them
    measures: Dict[str, Any] = {}
    lines: Dict[str, Any] = {}
    contests: Dict[str, Dict[str, Any]] = {}
    dev_flags: Dict[str, bool] = {}
    for e in order:
        name = e["contest"]
        m = probe_contest(name, plan_cfg, log)
        measures[name] = m
        lines[name] = {cand: {sc: fit_line([(u, t) for u, t, _ in pts]) for sc, pts in per.items()} for cand, per in m.items()}
        contests[name] = config.load_contest_config(name)
        dev_flags[name] = bool(e.get("dev"))
    trim = trim_to_budget(contests, lines, plan_cfg, project, dev_flags)
    emb = paths.get_build_log_dir() / "AG6_counts" / "embedding_speed.json"
    rec = {"made": time.strftime("%Y-%m-%dT%H:%M:%S"), "probe_fold": plan_cfg["probe_fold"],
           "model": "t(setting) = a + b * units per candidate and scale, fitted on the first and the most expensive Tier-1 probe (a >= 0); stage 1 = every Tier-1 setting at dev "
                    "x folds x seeds; stage 2 = plan.stage2_finalist_share settings per candidate at full scale at the candidate's mean time x folds, plus the best "
                    "plan.best_for_seeds candidates x 2 extra seeds x folds (contests with a dev scale) or every Tier-1 setting at full scale x folds x seeds (the others)",
           "measures": measures, "lines": {c: {k: {s: list(v) for s, v in d.items()} for k, d in per.items()} for c, per in lines.items()},
           "peak_memory_mb_per_family": {c: {cand: max((p for pts in per.values() for _, _, p in pts), default=None) for cand, per in m.items()} for c, m in measures.items()},
           "embedding_speed": json.loads(emb.read_text()) if emb.is_file() else None, "run_order": run_order_lines(), **trim}
    pth = paths.get_plan_path()
    pth.parent.mkdir(parents=True, exist_ok=True)
    tmp = pth.with_name(pth.name + ".tmp")
    tmp.write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    tmp.replace(pth)
    tp = paths.get_trim_path()
    if trim["dropped"]:
        tp.write_text(json.dumps(trim["dropped"], indent=1), encoding="utf-8")
    return rec


def render(rec: Dict[str, Any]) -> str:
    b, a = rec["before"], rec["after"]
    lines = [f"estimate before trimming: stage 1 {b['stage1_hours']:.1f} h, stage 2 {b['stage2_hours']:.1f} h; budget {rec['budget']['stage1']} h and {rec['budget']['stage2']} h"]
    lines.append(f"{'contest':18s} {'stage1 h':>9s} {'stage2 h':>9s}")
    for c, e in rec["per_contest_after"].items():
        lines.append(f"{c:18s} {e['stage1_hours']:9.2f} {e['stage2_hours']:9.2f}")
    if rec["items_applied"]:
        lines.append("trim order applied: " + ", ".join(rec["items_applied"]))
        for c, d in rec["dropped"].items():
            lines.append(f"  moved to Tier 2 in {c}: {len(d)} setting(s)")
    lines.append(f"estimate after: stage 1 {a['stage1_hours']:.1f} h, stage 2 {a['stage2_hours']:.1f} h -> {'fits the budget' if rec['fits'] else 'STILL OVER the budget'}")
    if rec.get("embedding_speed"):
        e = rec["embedding_speed"]
        lines.append(f"embedding speed: {e['tickets_per_second']:.1f} tickets/s ({e['tickets']} tickets in {e['seconds']:.1f} s)")
    lines += rec.get("run_order") or run_order_lines()
    return "\n".join(lines)
