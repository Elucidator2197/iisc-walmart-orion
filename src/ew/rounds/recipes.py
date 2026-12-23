"""How each kind of contest runs in a round (the round counterpart of ew.orchestrate.steps).

Screening rounds (R1, R2): every setting that enters the round, the round's folds and training weeks, rows and a report in results/<contest>/rounds/<round>/. The detector
contests also write their score files (into data/features/detector_scores/_<round>/) so that fusion can be screened the same way.
R3 (all weeks, all four folds, dev scale where the contest has one): the survivors; then the plan's finalist rule writes results/<contest>/finalists_R3.json. Contests with
a dev scale also write their dev winner (A+B reads the predictor's). R4 (full scale): the finalists; the winner by the contest's own rules among the finalists only; the
predictor adds seeds 1 and 2 for its best three. A job of R3 and R4 is the job a plain run has (same key); an earlier plain row is reused.
No time limit is passed anywhere: `max_seconds` appears in no call below.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List

import pandas as pd

from ew.contest import selector
from ew.core import paths
from ew.rounds import guard, plan as PL, screen as SCR, spec as S
from ew.rounds.runner import RoundRunner, has_dev_scale, make_round_runner, scale_for

Log = Callable[[str], None]


def _finalist_ids(runner: RoundRunner) -> set:
    return runner._survivor_ids or set()


def restrict(rows: pd.DataFrame, ids: set) -> pd.DataFrame:
    """The rows of the settings in `ids` (all rows when ids is empty)."""
    if not ids or rows is None or rows.empty:
        return rows
    import json
    keep = rows.apply(lambda r: S.setting_id(r["candidate"], json.loads(r["params_json"])["setting"]) in ids, axis=1)
    return rows[keep].reset_index(drop=True)


def decide_for(kind: str, name: str, runner: RoundRunner, rows: pd.DataFrame, scale: str) -> Any:
    """The contest's own decision function (the same as the plain recipe's)."""
    if kind == "study":
        from ew.predictor import studies
        return studies.DECIDERS[name](name, rows, scale, runner.rules)
    if kind == "detectors":
        from ew.detectors import scores as SC
        return SC.decide_detectors(name, rows, scale, runner.rules)
    if kind == "fusion":
        from ew.fusion import contest as FC
        return FC.decide_fusion(name, rows, scale, runner.rules)
    if kind == "addons":
        from ew.predictor import addon_contest
        return addon_contest.decide_addons(name, rows, scale, runner.rules)
    if kind == "macs":
        from ew.predictor import macs
        return macs.decide_macs(name, rows, scale, runner.rules)
    if kind == "kg":
        from ew.explain.kg.run import decide_kg
        return decide_kg(name, rows, scale, runner.rules)
    if kind == "a_plus_b":
        from ew.predictor import a_plus_b as AB
        return AB.decide(name, rows, scale, runner.rules)
    from ew.orchestrate import steps
    return steps.decide(name, runner, rows, scale)                   # predictor, generic contests, extras, variants


def _required_folds(runner: RoundRunner, scale: str) -> List[str]:
    return list(runner.folds_and_seeds(scale)[0])


# ---------------------------------------------------------------------------------------------- screening rounds
def screening(name: str, kind: str, runner: RoundRunner, spec: S.RoundSpec, log: Log) -> Dict[str, Any]:
    scale = scale_for(name, spec)
    settings = PL.all_settings(runner.contest_cfg)                         # one pool: every setting whatever its Tier; the survivors file narrows it
    if kind == "detectors":
        from ew.detectors import run as DR
        return DR.run_detectors(runner, runner.provider, scale, tier=9, stage=1, settings=settings, export=True, log=log)
    if kind == "fusion":
        from ew.detectors import run as DR
        return DR.run_fusion(runner, scale, tier=9, stage=1, settings=settings)
    stats = runner.run_jobs(settings, scale, 1)
    runner._finish(scale, 1, stats["stopped"])
    return stats


# ---------------------------------------------------------------------------------------------- R3
def r3(name: str, kind: str, runner: RoundRunner, spec: S.RoundSpec, log: Log) -> Dict[str, Any]:
    if kind == "a_plus_b":
        return a_plus_b(name, runner, "dev", log)
    scale = scale_for(name, spec)
    stage = 1 if scale == "dev" else 2
    settings = PL.all_settings(runner.contest_cfg)
    stats = runner.run_jobs(settings, scale, stage)
    rows = runner._finish(scale, stage, stats["stopped"])
    if stats["stopped"]:
        return stats
    sel = guard.selectable_rows(rows, scale, _required_folds(runner, scale))
    if name in PL.ALL_SURVIVE:                                          # pairs of settings: every survivor moves on, the add-on rule compares the pair
        fin = SCR.finalists(name, sel, scale)
        for e in fin["settings"]:
            e["decision"], e["reason"] = "advanced", "every survivor moves on (the add-on rule needs both settings of a group)"
        fin["counts"] = {"entered": len(fin["settings"]), "advanced": len(fin["settings"]), "dropped": 0}
        import json
        (paths.get_results_dir(name) / "finalists_R3.json").write_text(json.dumps(fin, indent=1, default=str), encoding="utf-8")
    else:
        SCR.finalists(name, sel, scale)
    if scale == "dev" or kind == "detectors":                           # the dev winner (A+B reads the predictor's); the detectors' score files feed fusion and A+B
        decide_for(kind, name, runner, sel, scale)
    if kind == "detectors":
        from ew.detectors import scores as SC
        stats["exported"] = SC.export_top3(name, runner.provider, runner.candidates, sel, scale, _required_folds(runner, scale), log=log)["ranking"]
    return stats


# ---------------------------------------------------------------------------------------------- R4
def r4(name: str, kind: str, runner: RoundRunner, spec: S.RoundSpec, log: Log) -> Dict[str, Any]:
    if kind == "a_plus_b":
        return a_plus_b(name, runner, "full", log)
    scale = "full"
    settings = PL.all_settings(runner.contest_cfg)
    stats = runner.run_jobs(settings, scale, 2)
    if kind == "predictor" and not stats["stopped"]:                    # seeds 1 and 2 for the best three, as the plan says
        cur = runner.current()
        table = selector.setting_table(runner.store.compact(), scale, runner.rules["metric"], cur)
        top = selector.rank(table)[: runner.rules["finalists"]["top_for_seeds"]]
        extra = runner.extra_seeds(scale)
        by_id = {S.setting_id(s.candidate_name, s.params): s for s in settings}
        if extra and top:
            stats["extra_seeds"] = runner.run_jobs([by_id[t["setting_id"]] for t in top], scale, 2, seeds=extra)
    rows = runner._finish(scale, 2, stats["stopped"])
    if stats["stopped"]:
        return stats
    sel = restrict(guard.selectable_rows(rows, scale, _required_folds(runner, scale)), _finalist_ids(runner))
    decide_for(kind, name, runner, sel, scale)
    if kind == "detectors":
        from ew.detectors import scores as SC
        stats["exported"] = SC.export_top3(name, runner.provider, runner.candidates, sel, scale, _required_folds(runner, scale), log=log)["ranking"]
    if kind == "kg":
        from ew.explain.kg import run as KR
        stats["kg"] = KR.run_kg(runner, runner.provider, scale, 9, 2, settings=settings, log=log)
        decide_for(kind, name, runner, sel, scale)                       # the artifacts step decided on every row: decide again on the finalists only
    if scale == "full" and has_dev_scale(name):
        dev = guard.selectable_rows(runner.store.compact(), "dev", _required_folds(runner, "dev"))
        if len(dev):
            selector.build_winner(name, dev, "dev", runner.rules, runner.current()) if kind == "predictor" else decide_for(kind, name, runner, dev, "dev")
    return stats


# ---------------------------------------------------------------------------------------------- A+B at dev (R3) and full (R4)
def a_plus_b(name: str, runner: RoundRunner, scale: str, log: Log) -> Dict[str, Any]:
    """The plain recipe with the scale as a parameter: part 1 = B's winning setting at that scale with each score set; part 2 = B's finalists with the better set.
    Only the settings built from the winner are run; the 26 YAML entries are placeholders (ew.predictor.a_plus_b)."""
    from ew.predictor import a_plus_b as AB
    src = runner.contest_cfg["a_plus_b"]["source_contest"]
    win = AB.winner_setting(src, scale)
    st1 = runner.run_jobs(AB.part1_settings(win, runner.contest_cfg), scale, 1)
    rows = runner._finish(scale, 1, st1["stopped"])
    p1 = AB.decide_part1(rows, scale, runner.rules)
    out: Dict[str, Any] = {"part1": {**st1, "passed": p1["passed"], "best": p1["best"]}}
    if p1["best"] and not st1["stopped"]:
        rows_src = pd.read_parquet(paths.get_rows_path(src))
        s2 = rows_src[(rows_src["scale"] == scale) & (rows_src["status"] == "ok") & (rows_src["stage"] == (2 if scale == "full" else 1))]
        fins = [{"candidate": e["candidate"], "family": e["family"], "setting": e["setting"], "simplicity_rank": e["simplicity_rank"]}
                for e in selector.setting_table(s2, scale, runner.rules["metric"])]
        st2 = runner.run_jobs(AB.part2_settings(fins[: int(runner.project_cfg["finalists"]["max_per_family"]) * 12], p1["best"], win), scale, 2)
        rows = runner._finish(scale, 2, st2["stopped"])
        out["part2"] = st2
    AB.decide(name, rows, scale, runner.rules)
    return out


# ---------------------------------------------------------------------------------------------- entry
def run_contest(name: str, spec: S.RoundSpec, log: Log = print) -> Dict[str, Any]:
    """Run one contest in the round of `spec`. Call it inside ew.rounds.context.activate(spec)."""
    kind = PL.kind_of(name)
    if spec.round == "R4" and name in PL.R4_ONLY:                       # their inputs exist only now: the plain recipe, every setting (one pool)
        from ew.orchestrate import steps
        return steps.run_one(name, "run", tier=2, log=log)
    runner = make_round_runner(name, spec)
    if spec.screening:
        return screening(name, kind, runner, spec, log)
    return (r3 if spec.round == "R3" else r4)(name, kind, runner, spec, log)
