"""What a round will run, and the printed plan every round target shows before it starts.

One pool: every setting of a contest enters R1 whatever its Tier label (`expand_grid` lists all of them). The contests of a round are in the dependency order of
configs/project.yaml run_order (detectors before fusion, fusion before A+B, the predictor before add-ons and A+B). The studies gap, window and learning_curve run in R0
only. Contests that read saved results of other contests run later (configs/rounds.yaml r3_r4_only, with the reason read from the code).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from ew.contest.grid import expand_grid
from ew.core import config, paths
from ew.rounds import spec as S

R0_ONLY = ("gap", "window", "learning_curve")
OWN_PLAN = ("issue_b", "issue_b2", "frame_v3", "frame_v3b", "direct_v1", "direct_daily_v1", "mixed_v1", "mixed_v2", "kg_v1", "explain_v1", "tiers_v1", "seq_v1", "kg_v2", "compare_v1", "direct_mix_v1")                                # Issue B rounds 1 and 2 run their own plan (python -m ew.issue_b, python -m ew.issue_b2) on the W22-W36 frame: they are in no screening round
R4_ONLY = ("calibration", "lists", "macs", "ticket_triage", "variants")          # their inputs (the predictor's full-scale winner and rows; ticket_triage also the label classifier's winner) exist only after R4; a_plus_b also runs in R3 at dev scale
PAIRED = {"addons": "group"}                                    # settings that come in pairs: the add-on rule compares with_group true against false of one group
ALL_SURVIVE = ("addons",)                                       # R3 keeps every survivor for R4: the add-on decision needs both settings of a group


def order() -> List[Dict[str, Any]]:
    return list(config.load_project_config()["run_order"])


def kind_of(contest: str) -> str:
    return next(e["kind"] for e in order() if e["contest"] == contest)


def contests_for(round_id: str, only: Optional[List[str]] = None) -> List[str]:
    names = [e["contest"] for e in order() if e["contest"] not in OWN_PLAN]
    if round_id == "R0":
        names = [n for n in names if n in R0_ONLY]
    elif round_id in ("R1", "R2"):
        r34 = set(config.load_section("rounds")["r3_r4_only"])
        names = [n for n in names if n not in R0_ONLY and n not in r34]
    elif round_id == "R3":
        names = [n for n in names if n not in R0_ONLY and n not in R4_ONLY]
    else:
        names = [n for n in names if n not in R0_ONLY]
    return [n for n in names if not only or n in only]


def all_settings(contest_cfg: Dict[str, Any]):
    """Every setting of a contest YAML, whatever its Tier label (one pool): what R1 plans and what the round recipes pass to the runner."""
    return expand_grid(contest_cfg)


def grid_settings(contest: str):
    return all_settings(config.load_contest_config(contest))


def input_file(contest: str, round_id: str) -> Optional[Path]:
    """The survivors file a round starts from: R1 none (every setting), R2 the survivors of R1, R3 the survivors of R2, R4 the finalists of R3."""
    name = {"R2": "survivors_R1.json", "R3": "survivors_R2.json", "R4": "finalists_R3.json"}.get(round_id)
    return paths.get_results_dir(contest) / name if name else None


def entering(contest: str, round_id: str) -> Optional[int]:
    """Number of settings that enter the round: the grid for R0/R1, the advanced entries of the previous round's file otherwise (None when that file does not exist yet)."""
    if contest == "a_plus_b" and round_id in ("R3", "R4"):
        return None                                              # built at run time from B's winner (part 1: the score sets; part 2: B's finalists)
    f = input_file(contest, round_id)
    if f is None:
        return len(grid_settings(contest))
    if not f.is_file():
        return None
    return len(S.load_survivors(str(f)))


def describe(round_id: str, spec: S.RoundSpec, only: Optional[List[str]] = None) -> List[str]:
    from ew.rounds.runner import has_dev_scale
    cfg = S.cfg()
    lines = [f"{round_id}: {spec.label()}", f"  training weeks: {'all weeks before the fold' if not spec.train_weeks else str(spec.train_weeks) + ' most recent weeks before the fold (after the purge)'}",
             f"  validation folds: {', '.join(spec.folds) if spec.folds else 'all four (' + ', '.join(S.forward_folds()) + ')'}",
             f"  scale: {spec.scale or 'dev (contests without a dev scale: full)'}", "  time limit: none", "  contests, in order (settings in the grid -> entering this round):"]
    total_in = total_enter = 0
    for n in contests_for(round_id, only):
        g = len(grid_settings(n))
        e = entering(n, round_id)
        sc = "dev" if (spec.scale in (None, "dev") and has_dev_scale(n)) else ("full" if round_id == "R4" or not has_dev_scale(n) else spec.scale)
        note = ""
        if n == "a_plus_b":
            note = "  (settings built from B's winner and finalists at run time: part 1 score sets, part 2 finalists)"
        if n in PAIRED:
            note += f"  (pairs of settings stay together: {PAIRED[n]})"
        if n in config.load_section("rounds")["no_training_weeks"]:
            note += "  (no training rows: K does not apply)"
        lines.append(f"    {n:18s} grid {g:5d} -> {('?' if e is None else str(e)):>5s}  at {sc}{note}")
        total_in += g
        total_enter += e or 0
    if round_id in ("R2", "R3"):
        lines.append(f"  (a contest whose survivors file is missing is listed with '?': run `make screen{ {'R2': '1', 'R3': '2'}.get(round_id, '') }` first)")
    skipped = [n for n in R4_ONLY if round_id == "R3" and (not only or n in only)]
    if skipped:
        lines.append(f"  not in R3, run in R4: {', '.join(skipped)} (their inputs, the predictor's full-scale winner, exist only after R4)")
    lines.append(f"  settings in the grids of these contests: {total_in}; entering this round: {total_enter}{' (+ contests not yet known)' if any(entering(n, round_id) is None for n in contests_for(round_id, only)) else ''}")
    return lines
