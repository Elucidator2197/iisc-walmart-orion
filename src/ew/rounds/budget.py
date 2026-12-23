"""The time table of the rounds (docs/build_log/ROUNDS_BUDGET.csv): estimated hours per contest and round for K = 8, K = 12 and K = all weeks.

Inputs: the stored probe rows of the stopped timing run (results/<contest>/_rows, run ids `*_plan_probe_*` from 26 Oct 17:48: the first and the most expensive Tier-1 setting of
every candidate on fold W36, seed 0, at dev and at full scale), the weekly row counts of the dev and full frames, and the grids. MEASURED = seconds of a stored probe row.
ESTIMATED = a measured time moved to another number of training rows (linear in the rows; capped families by the capped rows; liblinear L1 logistic regression by rows^1.3, a
guess) or to a setting of the same family that was not probed. GUESSED = the share of settings that move on (R1 keeps the top 20% of each family and everything within 0.01; R2
the top 30% and within 0.008; the low value counts the top share only, the high value adds a third more for the margin) and the predictor's dev-to-full factors (measured:
2.2 to 2.9 for most families, 7.2 for L1 logistic regression on one job; 1.0 to 1.5 for the capped KNN and RBF SVM; others 2.2 to 3.5). NOT TIMED = no probe job ran: jobs are
counted, hours are not, and the totals are lower bounds. No time limit is set in any round.
"""

from __future__ import annotations

import glob
import json
import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.predictor import families as FAM
from ew.rounds import plan as PL, spec as S

PROBE_START = "2026-10-26T17:48"
REF_FOLD = "2026-W36"
SCENARIOS = {"K=8": 8, "K=12": 12, "K=all": None}
KEEP = {"R1": (0.20, 1.0 + 1 / 3), "R2": (0.30, 1.0 + 1 / 3)}          # (fraction, high multiplier for the within-margin extras: a guess)
LIN = (2.2, 2.9)
FACTORS = {"logistic_regression:l1": (5.0, 12.0), "logistic_regression:l2": (2.5, 6.0), "logistic_regression:elasticnet": (4.0, 15.0), "knn": (1.0, 1.5), "rbf_svm": (1.0, 1.5)}
DEFAULT_FACTOR = (2.2, 3.5)
MEASURED_LIN = {"dummy_prior", "gaussian_nb", "decision_tree", "random_forest", "linear_svm", "sgd"}


def week_rows(scale: str) -> Dict[str, int]:
    t = pd.read_csv(paths.get_cases_dir() / ("frame_rows_per_week_R1_dev.csv" if scale == "dev" else "frame_rows_per_week_R1.csv"))
    return t.groupby("week")["rows"].sum().to_dict()


def train_rows(fold: str, k: Optional[int], scale: str) -> int:
    """Training rows of a fold on its K most recent weeks (all weeks when K is None); the W34 rows are purged from the W36 fold."""
    rows = week_rows(scale)
    first, f = int(S.cfg()["first_week"][-2:]), int(fold[-2:])
    weeks = [f"2026-W{w:02d}" for w in range(first, f)]
    if fold == "2026-W36":
        weeks = [w for w in weeks if w != "2026-W34"]
    weeks = weeks[-k:] if k else weeks
    return int(sum(rows.get(w, 0) for w in weeks))


def rows_factor(family: str, params_kind: str, fold: str, k: Optional[int], scale: str) -> float:
    """Time at (fold, K) relative to the probe (fold W36, all weeks, same scale)."""
    ref, now = train_rows(REF_FOLD, None, scale), train_rows(fold, k, scale)
    caps = FAM.family_sample_caps()
    if family in caps:
        return min(now, caps[family]) / min(ref, caps[family])
    x = now / ref
    return x ** 1.3 if params_kind == "l1" else x


def probe_rows(contest: str) -> pd.DataFrame:
    rows = []
    for f in glob.glob(str(paths.get_results_dir(contest) / "_rows" / "*.json")):
        try:
            rows.append(json.load(open(f)))
        except Exception:
            pass
    d = pd.DataFrame(rows)
    if d.empty:
        return d
    return d[d["run_id"].str.contains("plan_probe") & (d["started"] >= PROBE_START) & (d["fold"] == REF_FOLD) & (d["status"] == "ok")]


def probe_seconds(contest: str) -> Dict[str, Dict[str, float]]:
    """{scale: {candidate: mean seconds of its ok probe rows}}"""
    d = probe_rows(contest)
    out: Dict[str, Dict[str, float]] = {}
    for sc, g in (d.groupby("scale") if len(d) else []):
        out[sc] = g.groupby("candidate")["seconds"].mean().to_dict()
    return out


def predictor_seconds() -> pd.DataFrame:
    """Per setting of the predictor grid: dev seconds (low, high) from the dev probes (the plan's line on units, plus the extra multipliers of the settings the units miss) and
    full seconds = dev x the family's factor. The method of docs/build_log/PREPLAN_predictor_estimate.py."""
    from ew.contest.grid import expand_grid
    from ew.orchestrate import plan as OP
    pc = config.load_project_config()["plan"]
    d = probe_rows("predictor")
    d = d[d["scale"] == "dev"]
    d = d.assign(setting=d["params_json"].map(lambda s: json.loads(s)["setting"]))
    lines = {c: OP.fit_line([(OP.units(pc, c, r.setting), float(r.seconds)) for r in g.itertuples()]) for c, g in d.groupby("candidate")}
    out = []
    for s in expand_grid(config.load_contest_config("predictor")):
        if s.candidate_name not in lines:
            out.append((s.candidate_name, s.family, None, None, None, None, "l2"))
            continue
        b = OP.predict(lines[s.candidate_name], OP.units(pc, s.candidate_name, s.params))
        lo, hi = _extra(s.candidate_name, s.params)
        kind = s.params.get("penalty", "l2") if s.candidate_name == "logistic_regression" else "l2"
        fk = f"logistic_regression:{kind}" if s.candidate_name == "logistic_regression" else s.candidate_name
        fl, fh = FACTORS.get(fk, LIN if s.candidate_name in MEASURED_LIN else DEFAULT_FACTOR)
        out.append((s.candidate_name, s.family, b * lo, b * hi, b * lo * fl, b * hi * fh, kind))
    return pd.DataFrame(out, columns=["candidate", "family", "dev_lo", "dev_hi", "full_lo", "full_hi", "penalty"])


def _extra(cand: str, p: Dict[str, Any]) -> Tuple[float, float]:
    if cand == "logistic_regression":
        pen = p.get("penalty")
        if pen == "l1":
            c = float(p["C"])
            return (1.0, 1.0) if c <= 0.1 else ((1.0, max(1.0, min(8.0, c / 0.1 * 0.5))) if c <= 100 else (2.0, 10.0))
        return (0.05, 0.3) if pen == "l2" else (0.5, 4.0)
    if cand == "rbf_svm":
        ts = float(p.get("train_sample", 20000)) / 20000.0
        return (ts ** 2, ts ** 3) if ts != 1 else (1.0, 1.0)
    return (1.0, 1.0)


def survivors(n: int, rid: str, high: bool) -> int:
    frac, mult = KEEP[rid]
    return min(n, max(1, math.ceil(frac * n * (mult if high else 1.0))))


def finalists(n: int, high: bool) -> int:
    return min(n, 5 if high else 3)                       # per family: 2 + the reference (low) .. 4 + the reference (high)


def contest_hours(contest: str, k: Optional[int], high: bool) -> Dict[str, Any]:
    """Settings and hours per round for one contest at one K. hours None = not timed."""
    from ew.contest.grid import expand_grid
    from ew.rounds.runner import has_dev_scale
    grid = expand_grid(config.load_contest_config(contest))
    fams: Dict[str, int] = {}
    for s in grid:
        fams[s.family] = fams.get(s.family, 0) + 1
    dev = has_dev_scale(contest)
    sc1 = "dev" if dev else "full"
    probes = probe_seconds(contest)
    if contest == "predictor":
        tab = predictor_seconds()
        t_dev = {f: float(tab[tab.family == f]["dev_hi" if high else "dev_lo"].mean()) for f in fams if tab[tab.family == f]["dev_lo"].notna().any()}
        t_full = {f: float(tab[tab.family == f]["full_hi" if high else "full_lo"].mean()) for f in fams if tab[tab.family == f]["full_lo"].notna().any()}
        l1 = {f: False for f in fams}
    else:
        cand_of = {}
        for s in grid:
            cand_of.setdefault(s.family, s.candidate_name)
        t_dev = {f: probes.get("dev", {}).get(cand_of[f]) for f in fams if probes.get("dev", {}).get(cand_of[f]) is not None}
        t_full = {f: probes.get("full", {}).get(cand_of[f]) for f in fams if probes.get("full", {}).get(cand_of[f]) is not None}
        l1 = {f: False for f in fams}
    t1 = t_dev if dev else t_full
    out: Dict[str, Any] = {"grid": len(grid), "families": len(fams), "timed_families": len(t1)}
    ff = S.forward_folds()
    f1, f2 = ff[2], [ff[1], ff[3]]
    s1 = {f: survivors(n, "R1", high) for f, n in fams.items()}
    s2 = {f: survivors(s1[f], "R2", high) for f in fams}
    fin = {f: finalists(s2[f], high) for f in fams}
    k2 = None if (k and 2 * k >= 34) else (2 * k if k else None)

    def hours(counts: Dict[str, int], folds: List[str], kk: Optional[int], scale: str, t: Dict[str, float]) -> Optional[float]:
        if not t:
            return None
        tot = 0.0
        for f, n in counts.items():
            if f not in t:
                continue                                         # a family without a probe is left out (the total is a lower bound)
            kind = "l1" if f == "logistic_regression" else "l2"
            tot += n * sum(t[f] * rows_factor(f, kind, fold, kk, "dev" if dev and scale == "dev" else "full") for fold in folds)
        return tot / 3600.0

    out["R1"] = {"settings": sum(fams.values()), "jobs": sum(fams.values()), "hours": hours(fams, [f1], k, sc1, t1)}
    out["R2"] = {"settings": sum(s1.values()), "jobs": 2 * sum(s1.values()), "hours": hours(s1, f2, k2, sc1, t1)}
    out["R3"] = {"settings": sum(s2.values()), "jobs": 4 * sum(s2.values()), "hours": hours(s2, ff, None, sc1, t1)}
    if dev:
        h4 = hours(fin, ff, None, "full", t_full)
        extra = 0.0
        if contest == "predictor" and t_full:
            top3 = sorted(t_full.values(), reverse=True)[:3]
            extra = 2 * 4 * sum(top3) / 3600.0
        out["R4"] = {"settings": sum(fin.values()), "jobs": 4 * sum(fin.values()) + (24 if contest == "predictor" else 0), "hours": None if h4 is None else h4 + extra}
    else:
        out["R4"] = {"settings": sum(fin.values()), "jobs": 0, "hours": 0.0 if t_full else None, "note": "the same jobs as R3 (no dev scale): finished in R3"}
    return out


def r0_rows() -> List[Dict[str, Any]]:
    """R0 does not depend on K: gap and window (every setting at dev on 4 folds, then the finalists and the setting in use at full scale), the learning curve (dev, 4 folds) and
    the reference (full, 4 folds). Seconds per job = the stored probe (it includes the frame variant the job reads); finalists: about 2 to 4 per frame design / per window group."""
    from ew.contest.grid import expand_grid
    out = []
    for name, fin_lo, fin_hi in (("gap", 8, 12), ("window", 6, 12)):
        grid = len(expand_grid(config.load_contest_config(name)))
        pr = probe_seconds(name)
        td, tf = np.mean(list(pr.get("dev", {}).values())), np.mean(list(pr.get("full", {}).values()))
        for sc_name in SCENARIOS:
            out.append({"scenario": sc_name, "round": "R0", "contest": name, "settings_in_grid": grid, "settings_entering_low": grid, "settings_entering_high": grid, "jobs_low": 4 * grid + 4 * fin_lo,
                        "jobs_high": 4 * grid + 4 * fin_hi, "hours_low": round((4 * grid * td + 4 * fin_lo * tf) / 3600, 3), "hours_high": round((4 * grid * td + 4 * fin_hi * tf) / 3600, 3),
                        "basis": "measured probe seconds (dev and full) x settings x 4 folds; finalist counts guessed", "note": "R0 does not depend on K"})
    grid = len(expand_grid(config.load_contest_config("learning_curve")))
    pr = probe_seconds("learning_curve")
    tf = float(np.mean(list(pr.get("full", {}).values())))
    for sc_name in SCENARIOS:
        out.append({"scenario": sc_name, "round": "R0", "contest": "learning_curve", "settings_in_grid": grid, "settings_entering_low": grid, "settings_entering_high": grid, "jobs_low": 4 * grid,
                    "jobs_high": 4 * grid, "hours_low": round(4 * grid * tf * 0.5 / 3600, 3), "hours_high": round(4 * grid * tf * 1.5 / 3600, 3),
                    "basis": "the full-scale probe (13.9 s) x 0.5 to 1.5 for the dev scale (guessed: dev was not probed); 4 folds", "note": "R0 does not depend on K"})
        ref_t = [r for r in [probe_seconds("predictor").get("full", {}).get("random_forest")] if r]
        out.append({"scenario": sc_name, "round": "R0", "contest": "reference reproduction", "settings_in_grid": 1, "settings_entering_low": 1, "settings_entering_high": 1, "jobs_low": 4, "jobs_high": 4,
                    "hours_low": round(4 * 100 / 3600, 3), "hours_high": round(4 * 110 / 3600, 3), "basis": "measured: 102.8 to 105.9 s a fold (docs/PLAN.md section 12)", "note": "R0 does not depend on K"})
    return out


def build(path: Optional[str] = None) -> pd.DataFrame:
    recs = []
    for name in PL.contests_for("R4") + [c for c in PL.R0_ONLY if c != "learning_curve"]:
        if name == "a_plus_b":                       # its settings are built from B's winner at run time: part 1 = 3 score sets, part 2 = B's finalists (at most 4 x 12 = 48)
            for sc_name in SCENARIOS:
                for rid in ("R3", "R4"):
                    recs.append({"scenario": sc_name, "round": rid, "contest": name, "settings_in_grid": 3, "settings_entering_low": 3, "settings_entering_high": 3 + 48, "jobs_low": 12, "jobs_high": 4 * 51,
                                 "hours_low": None, "hours_high": None, "basis": "NOT TIMED: the settings are built at run time from the predictor winner (part 1: 3 score sets; part 2: up to 48 finalists); "
                                 "the stored A+B probes ran YAML placeholders and are not a time for them", "note": "dev scale in R3, full scale in R4"})
            continue
        for sc_name, k in SCENARIOS.items():
            lo, hi = contest_hours(name, k, False), contest_hours(name, k, True)
            for rid in ("R1", "R2", "R3", "R4"):
                if name in PL.R4_ONLY and rid != "R4":
                    continue
                if name in config.load_section("rounds")["r3_r4_only"] and name not in PL.R4_ONLY and rid in ("R1", "R2"):
                    continue
                if name in PL.R0_ONLY:
                    continue
                a, b = lo[rid], hi[rid]
                timed = a["hours"] is not None
                full_timed = lo["timed_families"] == lo["families"]
                recs.append({"scenario": sc_name, "round": rid, "contest": name, "settings_in_grid": lo["grid"], "settings_entering_low": a["settings"], "settings_entering_high": b["settings"],
                             "jobs_low": a["jobs"], "jobs_high": b["jobs"], "hours_low": None if not timed else round(a["hours"], 3), "hours_high": None if not timed else round(b["hours"], 3),
                             "basis": ("NOT TIMED: no probe job ran (jobs counted, hours not)" if not timed else
                                       ("measured probes moved to this K by rows (estimated); survivor shares guessed" + ("" if full_timed else f"; only {lo['timed_families']} of {lo['families']} families timed: a lower bound")) if name != "predictor"
                                       else "estimated from dev timings and 9 full-scale jobs, not probed; survivor shares guessed; dev-to-full factors measured for 7 families, guessed for the rest"),
                             "note": a.get("note", "")})
    recs += r0_rows()
    df = pd.DataFrame(recs)
    tot = []
    for (sc_name, rid), g in df.groupby(["scenario", "round"]):
        tot.append({"scenario": sc_name, "round": rid, "contest": "TOTAL (timed contests only)", "settings_in_grid": int(g["settings_in_grid"].sum()), "settings_entering_low": int(g["settings_entering_low"].sum()),
                    "settings_entering_high": int(g["settings_entering_high"].sum()), "jobs_low": int(g["jobs_low"].sum()), "jobs_high": int(g["jobs_high"].sum()),
                    "hours_low": round(float(g["hours_low"].fillna(0).sum()), 2), "hours_high": round(float(g["hours_high"].fillna(0).sum()), 2),
                    "basis": f"sum of the timed contests; {int(g['hours_low'].isna().sum())} contest(s) not timed are left out: a lower bound", "note": ""})
    for sc_name, g in df.groupby("scenario"):
        tot.append({"scenario": sc_name, "round": "ALL ROUNDS", "contest": "TOTAL (timed contests only)", "settings_in_grid": "", "settings_entering_low": "", "settings_entering_high": "", "jobs_low": int(g["jobs_low"].sum()),
                    "jobs_high": int(g["jobs_high"].sum()), "hours_low": round(float(g["hours_low"].fillna(0).sum()), 2), "hours_high": round(float(g["hours_high"].fillna(0).sum()), 2),
                    "basis": "sum over R0 to R4 of the timed contests; a lower bound", "note": ""})
    out = pd.concat([df, pd.DataFrame(tot)], ignore_index=True)
    out = out.sort_values(["scenario", "round", "contest"], key=lambda s: s.map(lambda v: (v.startswith("TOTAL"), v) if isinstance(v, str) else v) if s.name == "contest" else s, kind="stable")
    if path:
        out.to_csv(path, index=False)
    return out
