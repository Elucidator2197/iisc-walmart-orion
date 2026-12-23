"""How each kind of contest is run (AG7): the smoke recipe and the staged recipe of every entry of `run_order`.

A recipe builds the contest's runner (ew.predictor.contests.make_runner), runs the jobs, regenerates the report and writes the winner with the contest's own
decision function. Smoke: the first setting of every candidate (Tier 1 when there is one) at smoke scale, one fold (two for the predictor, because the calibration
and list contests learn from earlier weeks). Staged (`make run`): contests with a dev scale run every Tier-N setting at dev scale, then the finalists at full
scale with extra seeds (the predictor, through ContestRunner.run_two_stages) or every setting at full scale (the cheap contests); contests without a dev scale
run every Tier-N setting at full scale. Everything is saved by the engine; nothing here writes a result itself. `variants` (AG8) trains nothing: it scores the saved
predictions of the winners of the predictor, A+B and fusion contests at the same scale and applies decision 9 (ew.contest.variants); it runs last. Settings:
configs/project.yaml (run_order, scales), the contest YAMLs.
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from ew.contest import selector
from ew.contest.grid import Setting, expand_grid
from ew.core import config, paths
from ew.orchestrate import guard
from ew.predictor import contests

Log = Callable[[str], None]


# ---------------------------------------------------------------------------------------------- helpers
def spec_of(name: str) -> Dict[str, Any]:
    for e in config.load_project_config()["run_order"]:
        if e["contest"] == name:
            return e
    raise KeyError(f"'{name}' is not in run_order")


def first_settings(runner, tier: int = 1) -> List[Setting]:
    """The first setting of every candidate (the first Tier-1 setting when the candidate has one)."""
    out, seen = [], set()
    allv = expand_grid(runner.contest_cfg)
    for s in allv:
        if s.candidate_name in seen:
            continue
        pick = next((x for x in allv if x.candidate_name == s.candidate_name and x.tier <= tier), s)
        out.append(pick)
        seen.add(s.candidate_name)
    return out


def tier_settings(runner, tier: int) -> List[Setting]:
    return [s for s in expand_grid(runner.contest_cfg) if s.tier <= tier]


def summarize(rows: pd.DataFrame, scale: Optional[str] = None) -> Dict[str, Any]:
    r = rows if scale is None else rows[rows["scale"] == scale]
    c = r["status"].value_counts().to_dict() if len(r) else {}
    return {"rows": int(len(r)), **{k: int(c.get(k, 0)) for k in ("ok", "failed", "skipped", "trimmed")}}


def decide(name: str, runner, rows: pd.DataFrame, scale: str) -> Any:
    """The contest's own decision function, else the generic winner."""
    from ew.classifiers.fix_text import decide_fix
    from ew.contest.variants import decide_variants
    from ew.explain.retrieval import decide_retrieval
    from ew.explain.vector import decide_vector
    from ew.rounds import guard                                    # ROUNDS step 5: only rows without a screening tag, and only settings that have every fold the scale requires
    rows = guard.selectable_rows(rows, scale, list(runner.folds_and_seeds(scale)[0]))
    fn = {"fix_classifier": decide_fix, "vectordb": decide_vector, "retrieval": decide_retrieval, "variants": decide_variants}.get(name)
    return fn(name, rows, scale, runner.rules) if fn else selector.build_winner(name, rows, scale, runner.rules)


def make(name: str, mode: str, provider=None, contest_cfg=None):
    """A runner for the contest. In a `run` the settings that `make plan` moved to Tier 2 (results/_trim.json) are demoted in the config copy."""
    if contest_cfg is None and mode.startswith("run"):
        from ew.orchestrate import plan
        contest_cfg = plan.apply_trim(name, config.load_contest_config(name))
    return contests.make_runner(name, run_id=f"{name}_{mode}_{time.strftime('%Y%m%d_%H%M%S')}", provider=provider, contest_cfg=contest_cfg)


def jobs_then_decide(name: str, runner, settings: List[Setting], scale: str, stage: int, max_seconds: Optional[float] = None) -> Dict[str, Any]:
    stats = runner.run_jobs(settings, scale, stage, max_seconds=max_seconds)
    rows = runner._finish(scale, stage, stats["stopped"])
    if not stats["stopped"]:
        decide(name, runner, rows, scale)
    return {**stats, **summarize(rows, scale)}


# ---------------------------------------------------------------------------------------------- recipes
def study_smoke_settings(allv: List[Setting]) -> List[Setting]:
    """The first Tier-1 setting and the reference setting closest to it (fewest differing parameters): two frame variants at most, one of them the cached R1 smoke
    frame, so a cold smoke chain builds one new frame per study (a full set of variants would not fit the 30-minute chain)."""
    t1 = [s for s in allv if s.tier == 1]
    first = t1[0]
    refs = [s for s in allv if s.reference]
    if not refs or first.reference:
        return [first] + ([s for s in refs if s is not first][:1])
    near = min(refs, key=lambda r: sum(r.params.get(k) != v for k, v in first.params.items()))
    return [first, near]


def study(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    """gap, window, learning_curve: every Tier-N setting (frame variants are built on demand); smoke: the first and the reference setting."""
    from ew.predictor import studies
    out: Dict[str, Any] = {}
    scales = ["smoke"] if mode == "smoke" else (["dev", "full"] if spec_of(name).get("dev") else ["full"])
    for i, scale in enumerate(scales, 1):
        runner = make(name, f"{mode}_{scale}")
        if scale == "smoke":
            keys = runner.contest_cfg["study"]["frame_variant"]
            st = studies.run_by_variant(runner, study_smoke_settings(expand_grid(runner.contest_cfg)), "smoke", 1, keys)
            rows = runner._finish("smoke", 1, st["stopped"])
            studies.DECIDERS[name](name, rows, "smoke", runner.rules)
            out[scale] = {**st, **summarize(rows, "smoke")}
        else:
            out[scale] = studies.run_study(runner, scale, tier, i, max_seconds)
    return out


def detectors(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    from ew.detectors import run as DR
    runner = make(name, mode)
    scale = "smoke" if mode == "smoke" else "full"
    st = DR.run_detectors(runner, runner.provider, scale, tier, 2 if scale == "full" else 1, export=True, max_seconds=max_seconds, log=log,
                          settings=first_settings(runner) if mode == "smoke" else None)
    out = {scale: st}
    if name == "log_detectors" and not st["stopped"]:
        from ew.detectors.log import counts_sensitivity as CS
        rows = runner.store.compact()
        t, verdict = CS.run(name, rows, scale, float(runner.rules["margin"]), 0.006, {c["name"]: int(c["simplicity_rank"]) for c in runner.contest_cfg["candidates"]})
        out["counts_sensitivity"] = verdict
        log(f"counts sensitivity: {verdict['reason']}")
    return out


def fusion(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    from ew.detectors import run as DR
    out: Dict[str, Any] = {}
    scales = ["smoke"] if mode == "smoke" else ["dev", "full"]
    for i, scale in enumerate(scales, 1):
        runner = make(name, f"{mode}_{scale}")
        out[scale] = DR.run_fusion(runner, scale, tier, i, max_seconds, settings=first_settings(runner) if mode == "smoke" else None)
    return out


def predictor(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    runner = make(name, mode)
    if mode == "smoke":
        return {"smoke": jobs_then_decide(name, runner, first_settings(runner), "smoke", 1)}
    s = runner.run_two_stages(stage1_seconds=max_seconds, stage2_seconds=max_seconds)
    out = {"two_stages": s}
    if tier >= 2 and not s.get("stopped"):                       # the rest of the grid at full scale
        rest = [x for x in expand_grid(runner.contest_cfg) if x.tier == 2]
        out["tier2"] = jobs_then_decide(name, runner, rest, "full", 3, max_seconds)
    return out


def addons(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    from ew.predictor import addon_contest
    out: Dict[str, Any] = {}
    scales = ["smoke"] if mode == "smoke" else ["dev", "full"]
    for i, scale in enumerate(scales, 1):
        runner = make(name, f"{mode}_{scale}")
        if mode == "smoke":
            t1 = [s for s in expand_grid(runner.contest_cfg) if s.tier == 1]
            first_group = runner.contest_cfg["study"].get("smoke_group") or t1[0].params["group"]
            settings = [s for s in t1 if s.params["group"] == first_group]           # the pair with_group false / true of one group
            st = runner.run_jobs(settings, scale, i)
            rows = runner._finish(scale, i, st["stopped"])
            addon_contest.decide_addons(name, rows, scale, runner.rules)
            out[scale] = {**st, **summarize(rows, scale)}
        else:
            out[scale] = addon_contest.run_addons(runner, scale, tier, i, max_seconds)
    return out


def a_plus_b(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    """Part 1 (the test) needs the predictor winner and the saved detector scores; part 2 (the finalists rerun) only if part 1 passed."""
    from ew.predictor import a_plus_b as AB
    scale = "smoke" if mode == "smoke" else "full"
    runner = make(name, mode)
    win = AB.winner_setting(runner.contest_cfg["a_plus_b"]["source_contest"], scale)
    st1 = runner.run_jobs(AB.part1_settings(win, runner.contest_cfg), scale, 1, max_seconds=max_seconds)
    rows = runner._finish(scale, 1, st1["stopped"])
    p1 = AB.decide_part1(rows, scale, runner.rules)
    out = {"part1": {**st1, "passed": p1["passed"], "best": p1["best"]}}
    if p1["best"]:
        src = pd.read_parquet(paths.get_rows_path(runner.contest_cfg["a_plus_b"]["source_contest"]))
        s2 = src[(src["scale"] == scale) & (src["status"] == "ok") & (src["stage"] == (2 if scale == "full" else 1))]
        fins = []
        for e in selector.setting_table(s2, scale, runner.rules["metric"]):
            fins.append({"candidate": e["candidate"], "family": e["family"], "setting": e["setting"], "simplicity_rank": e["simplicity_rank"]})
        st2 = runner.run_jobs(AB.part2_settings(fins[: int(runner.project_cfg["finalists"]["max_per_family"]) * 12], p1["best"], win), scale, 2, max_seconds=max_seconds)
        rows = runner._finish(scale, 2, st2["stopped"])
        out["part2"] = st2
    AB.decide(name, rows, scale, runner.rules)
    out["rows"] = summarize(rows, scale)
    return out


def saved(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    """calibration and lists: no training; they read the saved predictions of the predictor winner at the same scale."""
    from ew.predictor import post
    from ew.predictor.saved import SavedPredictions
    scale = "smoke" if mode == "smoke" else "full"
    cfg = config.load_contest_config(name)
    runner = make(name, mode, provider=SavedPredictions(cfg["calibration" if name == "calibration" else "lists"]["source_contest"], source_scale=scale))
    st = (post.run_calibration if name == "calibration" else post.run_lists)(runner, scale, 1)
    return {scale: st}


def macs(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    from ew.predictor import macs as MC
    scale = "smoke" if mode == "smoke" else "full"
    runner = make(name, mode)
    return {scale: MC.run_macs(runner, scale, 1, max_seconds)}


def generic(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    """The contests that take tickets, text or saved rows and have no dev scale: label, fix, issue type, vector, retrieval, duplicates, extras."""
    scale = "smoke" if mode == "smoke" else "full"
    runner = make(name, mode)
    settings = first_settings(runner) if mode == "smoke" else tier_settings(runner, tier)
    return {scale: jobs_then_decide(name, runner, settings, scale, 1 if scale == "smoke" else 2, max_seconds)}


def kg(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    from ew.explain.kg import run as KR
    scale = "smoke" if mode == "smoke" else "full"
    runner = make(name, mode)
    settings = first_settings(runner, tier=2) if mode == "smoke" else None
    return {scale: KR.run_kg(runner, runner.provider, scale, tier, 1 if scale == "smoke" else 2, max_seconds, log=log, settings=settings)}


def variants(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    """B, A+B and A from the saved predictions of their winners (smoke: smoke winners, W39; full: full winners, four folds, seeds 0 to 2), then decision 9 -> winner.json."""
    scale = "smoke" if mode == "smoke" else "full"
    runner = make(name, mode)
    return {scale: jobs_then_decide(name, runner, expand_grid(runner.contest_cfg), scale, 1, max_seconds)}


def issue_b(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    """Issue B round 1. Smoke: the first setting of every candidate on a synthetic frame (ew.issue_b2.smoke). Run: no job is run: the 768 stored jobs of round 1 are checked by the
    audit of ew.issue_b (they are stored under the config hash of 28 Oct 05:00, so the engine would treat them as stale and recompute them; round 1 is finished and its rows are not touched)."""
    if mode == "smoke":
        from ew.issue_b2 import smoke
        return {"smoke": smoke.run(name)}
    from ew.issue_b import audit
    rec = audit.run()
    log(f"issue_b: stored jobs checked, not run: {rec}")
    return {"dev": {"checked_only": True, **rec}}


def issue_b2(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    """Issue B round 2. Smoke: as issue_b. Run: the grid of every arm at gap 1 (resumable; stored jobs are skipped); the later stages (selection, out-of-fold calibration, comparison gap,
    measures, report) are the commands of python -m ew.issue_b2."""
    if mode == "smoke":
        from ew.issue_b2 import smoke
        return {"smoke": smoke.run(name)}
    from ew.issue_b2 import run as R2
    return {"dev": R2.stage_grid(log=log)}


def frame_only(name: str, mode: str, tier: int, log: Log, max_seconds=None) -> Dict[str, Any]:
    """frame_v3, frame_v3b (frames, built by python -m ew.frame_v3 / ew.frame_v3b) and direct_v1 (python -m ew.run --experiment direct_v1_*): contests that run no engine job. Smoke: the first
    setting of every candidate on a synthetic frame (ew.frame_v3b.smoke). Run: nothing is run; the stored frame or results are read by their own commands."""
    if mode == "smoke":
        from ew.frame_v3b import smoke
        return {"smoke": smoke.run(name)}
    log(f"{name}: no engine job; build and run commands are python -m ew.frame_v3 / ew.frame_v3b / ew.run")
    return {"dev": {"checked_only": True}}


KINDS: Dict[str, Callable[..., Dict[str, Any]]] = {
    "issue_b": issue_b, "issue_b2": issue_b2, "frame_v3": frame_only, "frame_v3b": frame_only, "direct_v1": frame_only, "direct_daily_v1": frame_only, "mixed_v1": frame_only, "mixed_v2": frame_only, "kg_v1": frame_only, "explain_v1": frame_only, "tiers_v1": frame_only, "seq_v1": frame_only, "kg_v2": frame_only, "compare_v1": frame_only, "direct_mix_v1": frame_only,
    "study": study, "detectors": detectors, "fusion": fusion, "predictor": predictor, "addons": addons, "a_plus_b": a_plus_b,
    "calibration": saved, "lists": saved, "macs": macs, "extras": generic, "generic": generic, "kg": kg, "variants": variants}


def run_one(name: str, mode: str, tier: int = 1, log: Log = print, max_seconds: Optional[float] = None) -> Dict[str, Any]:
    """Run one contest of run_order in the given mode ('smoke' or 'run')."""
    guard.require_temp_root(f"{mode} {name}")
    spec = spec_of(name)
    if mode == "smoke":
        os.environ[paths.SCORES_SCOPE_ENV] = "smoke"
    else:
        os.environ.pop(paths.SCORES_SCOPE_ENV, None)
    return KINDS[spec["kind"]](name, mode, tier, log, max_seconds)


# ---------------------------------------------------------------------------------------------- what a run is expected to have stored
def folds_and_seeds(cfg: Dict[str, Any], scale: str) -> Dict[str, List]:
    """Folds and seeds of a scale for a contest (the same rule as ContestRunner.folds_and_seeds)."""
    project = config.load_project_config()
    sc = dict(project["scales"].get(scale, {}))
    sc.update((cfg.get("scales") or {}).get(scale, {}))
    folds = list(sc["fold_list"]) if sc.get("fold_list") else list(project["weeks"]["forward_folds"])[: int(sc.get("folds", 1))]
    return {"folds": folds, "seeds": list(project["seeds"])[: int(sc.get("seeds", 1))]}


def expected_settings(name: str, scale: str, tier: int) -> Optional[List[Setting]]:
    """The settings a recipe runs at a scale, or None when they cannot be known from the YAML alone (finalists, settings built at run time)."""
    spec, cfg = spec_of(name), config.load_contest_config(name)
    allv = expand_grid(cfg)
    kind = spec["kind"]
    if kind in ("a_plus_b", "macs"):
        return None
    if kind == "predictor" and scale == "full":
        return None
    if scale == "smoke":
        if kind == "study":
            return study_smoke_settings(allv)
        if kind in ("calibration", "lists"):
            return allv
        if kind == "addons":
            t1 = [s for s in allv if s.tier == 1]
            g = cfg["study"].get("smoke_group") or t1[0].params["group"]
            return [s for s in t1 if s.params["group"] == g]
        if kind == "kg":
            return _first_per_candidate(allv, 2)
        return _first_per_candidate(allv, 1)
    if kind in ("calibration", "lists"):
        return allv
    return [s for s in allv if s.tier <= tier]


def _first_per_candidate(allv: List[Setting], tier: int) -> List[Setting]:
    out, seen = [], set()
    for s in allv:
        if s.candidate_name not in seen:
            seen.add(s.candidate_name)
            out.append(next((x for x in allv if x.candidate_name == s.candidate_name and x.tier <= tier), s))
    return out
