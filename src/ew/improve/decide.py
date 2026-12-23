"""The decision rule of improve_v2 and the combination.

An improvement is KEPT when, on the MAIN list (per-issue budgets), at least one of its main measures (tickets named in the top 3, tickets caught at 1%, tickets caught at 5%) gains more than the largest single-seed shift of
BASE on that measure (measured here by I6 on the same list: seeds 1-4 against seed 0) AND the paired 95% interval of the gain is above zero AND no main measure loses by more than that shift with an interval below zero.
The 0.25% list (about 120 tickets) is shown but not used for the decision. I1 (a stage) is kept when its hit@3 gain over the step-21 ranker has an interval above zero for a target; I7 (a report) is kept as a report.
`together` runs the kept model improvements in one run and reports it against BASE and against each of them alone."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve import settings as S

MEASURES = [("h3", "top 3 named"), ("c1", "caught at 1%"), ("c5", "caught at 5%")]
ALERT_ONLY = {"I4"}          # I4 adds scorable tickets, which raises "top 3 named" by definition (more tickets in the denominator); its main measure is the alerts caught (1%, 5%)
SINGLES = ["I2", "I3", "I4", "I5", "I5_driver_w26_31", "I6"]


def result(label: str) -> Dict[str, Any]:
    return json.loads((PI.vdir(label) / "result.json").read_text())


def seed_noise() -> Dict[str, Dict[str, float]]:
    """Largest single-seed shift of BASE against seed 0 on the main list and on the fleet list, per measure (from the I6 table)."""
    t = pd.read_csv(PI.vdir("I6") / "i6_single_seeds_and_average.csv")
    out: Dict[str, Dict[str, float]] = {}
    for lst, key in (("main (per-issue)", "main"), ("fleet", "fleet")):
        d = t[(t["list"] == lst) & t["run"].str.startswith("seed") & (t["run"] != "seed 0")]
        out[key] = {}
        for k in ("h3", "h1", "c025", "c1", "c5"):
            v = d[f"{k}_vs_seed0"].to_numpy(float)
            out[key][k] = {"up": float(max(v.max(), 0.0)), "down": float(max(-v.min(), 0.0))}
    return out


def judge(label: str, noise: Dict) -> Dict[str, Any]:
    r = result(label)
    v = r["main_vs_base"]
    rec = {"improvement": label, "kept": False, "reason": "", "gains": {}}
    gains, losses = [], []
    for k, nm in MEASURES:
        if label in ALERT_ONLY and k == "h3":
            continue
        d, lo, hi = v[f"{k}_tickets_diff"], v[f"{k}_tickets_diff_lo"], v[f"{k}_tickets_diff_hi"]
        up, down = noise["main"][k]["up"], noise["main"][k]["down"]
        rec["gains"][k] = {"diff": d, "lo": lo, "hi": hi, "noise_up": up, "noise_down": down}
        if d > up and lo > 0:
            gains.append(nm)
        if -d > down and hi < 0:
            losses.append(nm)
    rec["kept"] = bool(gains) and not losses
    rec["reason"] = ("gains outside the seed noise with an interval above zero on: " + ", ".join(gains)) if gains else "no main measure gains more than the seed noise with an interval above zero"
    if losses:
        rec["reason"] += "; loses outside the noise on: " + ", ".join(losses)
    return rec


def run(log=S.log) -> Dict[str, Any]:
    noise = seed_noise()
    recs = [judge(l, noise) for l in SINGLES if (PI.vdir(l) / "result.json").exists()]
    kept = []
    for r in recs:
        iid = r["improvement"].replace("I5_driver_w26_31", "I5@driver_w26_31")
        if r["kept"] and iid.partition("@")[0] not in [k.partition("@")[0] for k in kept]:          # one entry per improvement (I5 and its Driver-only variant are two settings of one switch)
            kept.append(iid)
    out = {"noise": noise, "judgements": recs, "kept_model_improvements": kept}
    (S.report_dir() / "decision.json").write_text(json.dumps(out, indent=1, default=float))
    log("decision: kept " + (", ".join(kept) if kept else "none"))
    return out
