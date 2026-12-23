"""The round targets: print the plan, then run the contests of a round in order; and the screening step between rounds.

`run_round('R1', k=8)` is `make round1 K=8`; `screen_round('R1')` is `make screen1`. A run that was stopped (power, crash, Ctrl-C) continues when the same target is run again: the
engine skips every stored job. NO time limit exists in any target. Nothing here trains by itself: recipes.py does, one contest at a time, one heavy job at a time.
"""

from __future__ import annotations

import time
from dataclasses import replace
from typing import Any, Callable, Dict, List, Optional

from ew.core import paths
from ew.core.privacy import scrub_text
from ew.orchestrate import guard, progress
from ew.rounds import context, plan as PL, recipes, screen as SCR, spec as S

Log = Callable[[str], None]


def prepare(round_id: str, k: Optional[int] = None, scale: Optional[str] = None, folds: Optional[List[str]] = None, train_weeks: Optional[int] = None,
            only: Optional[List[str]] = None) -> S.RoundSpec:
    """The spec of a round (flags override the table) and a check that every contest has the file it starts from."""
    spec = S.for_round(round_id, k=k, scale=scale, folds=folds, train_weeks=train_weeks)
    missing = []
    for n in PL.contests_for(round_id, only):
        f = PL.input_file(n, round_id)
        if f is not None and not f.is_file() and not (n == "a_plus_b" or n in PL.R4_ONLY):
            missing.append(f"{n}: {f.name}")
    if missing:
        prev = {"R2": "make screen1", "R3": "make screen2", "R4": "make round3"}[round_id]
        raise FileNotFoundError(f"{round_id} starts from the settings that moved on in the previous round; missing: {', '.join(missing)}. Run `{prev}` first.")
    return spec


def plan_only(round_id: str, k: Optional[int] = None, scale: Optional[str] = None, folds: Optional[List[str]] = None, train_weeks: Optional[int] = None,
              only: Optional[List[str]] = None, log: Log = print) -> List[str]:
    """`make roundN DRY=1`: print the plan of a round (contests, settings, data, folds, scale) and run nothing. A file the round starts from that does not exist yet is
    shown as '?' (the real target refuses to start without it)."""
    spec = S.for_round(round_id, k=k, scale=scale, folds=folds, train_weeks=train_weeks)
    if round_id == "R0":
        lines = [f"R0: {spec.label()}", "  training weeks: all weeks before the fold", f"  validation folds: all four ({', '.join(S.forward_folds())})", "  scale: dev for every setting; the finalists and the setting in use run again at full scale",
                 "  time limit: none", "  steps: window and warning gap (every setting) -> stop if a different window or gap passes the switching rule -> learning curve -> reference reproduction (0.7832 within 0.006)",
                 "  contests, in order (settings in the grid):"]
        for n in PL.contests_for("R0", only):
            lines.append(f"    {n:18s} grid {len(PL.grid_settings(n)):5d}")
    else:
        lines = PL.describe(round_id, spec, only)
    for line in lines:
        log(line)
    return lines


def run_round(round_id: str, k: Optional[int] = None, scale: Optional[str] = None, folds: Optional[List[str]] = None, train_weeks: Optional[int] = None,
              only: Optional[List[str]] = None, log: Log = print, dry_run: bool = False) -> Dict[str, Any]:
    if dry_run:
        return {"round": round_id, "dry_run": True, "lines": plan_only(round_id, k, scale, folds, train_weeks, only, log)}
    guard.require_temp_root(f"round {round_id}")
    if round_id == "R0":
        from ew.rounds import r0
        return r0.run_r0(log=log, only=only)
    spec = prepare(round_id, k, scale, folds, train_weeks, only)
    for line in PL.describe(round_id, spec, only):
        log(line)
    out: Dict[str, Any] = {}
    for name in PL.contests_for(round_id, only):
        f = PL.input_file(name, round_id)
        cspec = replace(spec, survivors=str(f) if f is not None and f.is_file() and name != "a_plus_b" else None)
        progress.update(name, state="running", mode=round_id, tier=0)
        t0 = time.time()
        try:
            with context.activate(cspec):
                res = recipes.run_contest(name, cspec, log)
            state = "stopped" if res.get("stopped") else "done"
            out[name] = {"state": state, "seconds": round(time.time() - t0, 1)}
        except Exception:
            import traceback
            out[name] = {"state": "failed", "seconds": round(time.time() - t0, 1), "traceback": scrub_text(traceback.format_exc())}
        progress.update(name, state=out[name]["state"], mode=round_id, tier=0, seconds=out[name]["seconds"])
        log(f"{round_id} {name}: {out[name]['state']} in {out[name]['seconds']} s")
        if out[name]["state"] == "stopped":
            log(f"stopped at {name} (see results/_status.json); run the same target again to continue")
            break
    return {"round": round_id, "label": spec.label(), "contests": out}


def screen_round(from_round: str, only: Optional[List[str]] = None, log: Log = print) -> Dict[str, Any]:
    """`make screen1` / `make screen2`: the survivors of every contest of the round, with the fractions and margins of configs/rounds.yaml."""
    r = S.cfg()["rounds"][from_round]
    log(f"screen {from_round}: per family the top {float(r['keep_fraction']):.0%} of the settings that were run, plus every setting within {r['margin']} of the family's best, plus the reference; "
        f"reads results/<contest>/rounds/{from_round}/, writes results/<contest>/survivors_{from_round}.json for: {', '.join(PL.contests_for(from_round, only))}")
    out: Dict[str, Any] = {}
    for name in PL.contests_for(from_round, only):
        prev = PL.input_file(name, from_round)
        body = SCR.screen(name, from_round, float(r["keep_fraction"]), float(r["margin"]), str(prev) if prev is not None and prev.is_file() else None)
        out[name] = body["counts"]
        log(f"screen {from_round} {name}: entered {body['counts']['entered']}, advanced {body['counts']['advanced']}, dropped {body['counts']['dropped']} "
            f"-> {paths.get_results_dir(name) / ('survivors_' + from_round + '.json')}")
    return out
