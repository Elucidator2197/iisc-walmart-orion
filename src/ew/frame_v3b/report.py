"""The measures stage of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits): Tables 1 to 3, the calibration tables, M1 to M5 and the comparison of gap 1 and gap 3, each written as one CSV under reports/frame_v3b/, plus the charts of M1 and M2.

Methods: for each arm (A1 profile, A2 history, A3 readings + profile, A4 = A3 + history, A3_noNEW) and each algorithm the best setting (selection.py: the validation top-3 tickets named correctly on
raw scores), with scores calibrated by isotonic regression fitted on the out-of-fold training predictions; the reference rules a, b, c. A PC never gets an issue it has open at S offered.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.frame_v3b import measures as MS
from ew.frame_v3b import run as RN
from ew.frame_v3b import scoring as SG
from ew.frame_v3b import settings as ST
from ew.frame_v3b import tickets as TK

SCOPES = ["all tickets", "without the 15 bulk-closed Freezing tickets"]
SCOPE_KEY = {"all tickets": "all tickets", "without the 15 bulk-closed Freezing tickets": "without the 15 bulk-closed Freezing tickets"}
CONTRASTS = [("A3", "A1"), ("A4", "A2"), ("A3", "A3_noNEW")]


def mname(arm: str, algo: str) -> str:
    return f"{arm} {RN.ALGO_TITLE[algo]}"


def write(name: str, df: pd.DataFrame) -> None:
    df.to_csv(ST.report_dir() / name, index=False)


def table1(world: RN.World) -> pd.DataFrame:
    """Per block (train, validation, test): tickets of the 8 issues in the Saturday windows, each ticket once under its first issue in the training order, and the total hours (no cap); and the
    tickets that fit each issue (a two-issue ticket in both). Test counts only: the test weeks are never scored."""
    out = []
    P = world.P
    for block in ("train", "validation", "test"):
        t = TK.block_tickets(P, block, world.order)
        H = t["res_hours"].to_numpy(float)
        for i in [-1] + list(range(len(ST.targets()))):
            m = (t["prim"] == i).to_numpy() if i >= 0 else np.ones(len(t), bool)
            s = MS.hours_stats(H, m)
            every = int(t[f"t{i}"].sum()) if i >= 0 else int(len(t))
            out.append({"block": block, "issue": ST.targets()[i] if i >= 0 else "TOTAL", "tickets_counted_once": s["tickets"], "tickets_fitting_the_issue": every, "no_resolved_time": s["no_time"],
                        "total_hours": s["hours"], "median_h_per_ticket": s["median_h"], "tickets_open_over_7_days": s["over7_n"], "hours_of_those": s["over7_hours"]})
    return pd.DataFrame(out)


def run_measures(gap: int = 1, log=ST.log) -> Dict[str, pd.DataFrame]:
    world = RN.World(gap)
    ctx = world.ctx
    sel = pd.read_csv(ST.report_dir() / "selection_all_settings.csv")
    best = sel[sel["is_best"]].copy()
    cals = RN.calibrated(world, best, gap)
    methods = {mname(a, g): {"arm": a, "algo": g, **v} for (a, g), v in cals.items()}
    rules = MS.rule_scores(ctx, world.L)
    out: Dict[str, List[Dict[str, Any]]] = {k: [] for k in ("t2", "t3", "m1", "m2", "m3", "m4", "rel", "bri", "follow")}
    hit: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    for name, m in methods.items():
        R = MS.rank_rows(m["cal"], world.open_v)
        hit[name] = MS.hits(ctx, R)
    for name, S in rules.items():
        hit[name] = MS.hits(ctx, MS.rank_rows(S, world.open_v))
    log(f"measures: {len(methods)} model methods, {len(rules)} rules, {int(ctx.has_row.sum())} scorable validation tickets of {len(ctx.t)}")
    # ---- Table 2
    for name, (h3, h1) in hit.items():
        meta = {"arm": methods[name]["arm"], "algo": methods[name]["algo"], "setting": methods[name]["setting"], "scaling": methods[name]["scaling"]} if name in methods else {"arm": "rule", "algo": "", "setting": "", "scaling": ""}
        for scope in SCOPES:
            out["t2"] += MS.table2_method(ctx, name, h3, h1, scope, meta)
    # ---- Table 3
    for algo in RN.ALGOS:
        for a, b in CONTRASTS:
            na, nb = mname(a, algo), mname(b, algo)
            if na in hit and nb in hit:
                for scope in SCOPES:
                    for r in MS.paired_difference(ctx, hit[na], hit[nb], scope):
                        out["t3"].append({"contrast": f"{a} minus {b}", "algo": RN.ALGO_TITLE[algo], **r})
    # ---- follow-up tickets reported separately
    Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    for name, (h3, h1) in hit.items():
        for lab, g in (("all", np.ones(len(ctx.t), bool)), ("NEW (not a follow-up)", ~ctx.follow), ("FOLLOW-UP (same issue open or opened in the previous 14 days)", ctx.follow)):
            sc = ctx.has_row & g
            out["follow"].append({"method": name, "tickets_group": lab, "scorable_tickets": int(sc.sum()), "scorable_hours": float(Hh[sc].sum()), "top3_named": int((sc & h3).sum()), "top3_hours": float(Hh[sc & h3].sum()),
                                  "top1_named": int((sc & h1).sum()), "top1_hours": float(Hh[sc & h1].sum())})
    # ---- calibration
    for name, m in methods.items():
        meta = {"arm": m["arm"], "algo": m["algo"]}
        rel, bri = MS.reliability(world.rows_v, m["cal"], name, {**meta, "scale": "calibrated"})
        rel_raw, bri_raw = MS.reliability(world.rows_v, m["raw"], name, {**meta, "scale": "raw"})
        out["rel"] += rel + rel_raw
        out["bri"] += bri + bri_raw
    # ---- M1, M2, M3
    pos_a = world.order[0]
    pa = np.zeros(ctx.k)
    pa[pos_a] = 1.0
    for name, m in methods.items():
        meta = {"arm": m["arm"], "algo": m["algo"]}
        for rk, vw in (("probability", None), ("value", world.mean_hours)):
            key, named = MS.flag_choice(ctx, m["cal"], vw)
            for sh in MS.SHARES_M1:
                out["m1"].append(MS.m1_row(ctx, name, key, named, sh, {**meta, "ranking": rk}))
        for i in range(ctx.k):
            for sh in MS.SHARES_M2:
                out["m2"].append(MS.watchlist_row(ctx, name, i, np.where(np.isnan(m["cal"][:, i]), -np.inf, m["cal"][:, i]), sh, meta))
    B = SG.mask_open(rules["rule b (own last 3)"], world.open_v)
    kb, jb = B.max(1), B.argmax(1)
    kb = np.where(kb >= 900, kb, -np.inf)
    for sh in MS.SHARES_M1:
        out["m1"].append(MS.m1_row(ctx, "rule b (own last 3)", kb, jb, sh, {"arm": "rule", "algo": "", "ranking": "recency"}))
        out["m1"].append(MS.m1_expect(ctx, "rule a (training top 3): random PCs name the first issue", pa, sh, {"arm": "rule", "algo": "", "ranking": "expected"}))
        out["m1"].append(MS.m1_expect(ctx, "rule c (random 3): random PCs, random issue", np.full(ctx.k, 1.0 / ctx.k), sh, {"arm": "rule", "algo": "", "ranking": "expected"}))
    top3 = set(world.order[:3])
    for i in range(ctx.k):
        Bi = np.where(rules["rule b (own last 3)"][:, i] >= 900, rules["rule b (own last 3)"][:, i], -np.inf)
        for sh in MS.SHARES_M2:
            out["m3"].append(MS.watchlist_row(ctx, "rule b (own last 3)", i, Bi, sh, {"arm": "rule"}))
            r = MS.watchlist_row(ctx, "rule a (training top 3)", i, np.zeros(len(ctx.rows)), sh, {"arm": "rule"}, random_expect=True)
            if i not in top3:
                r["tickets_caught"], r["hours_caught"], r["share_of_tickets"], r["share_of_hours"] = 0.0, 0.0, 0.0, 0.0
            out["m3"].append(r)
            out["m3"].append(MS.watchlist_row(ctx, "rule c (random 3)", i, np.zeros(len(ctx.rows)), sh, {"arm": "rule"}, random_expect=True))
    # ---- M4 (raw scores) with PC-resampled intervals
    codes, uniq = pd.factorize(world.rows_v["pc_key"])
    rng = np.random.RandomState(int(ST.fv()["reference_seed"]))
    mult = rng.poisson(1.0, size=(ctx.nboot, len(uniq))).astype(np.float32)
    for name, m in methods.items():
        out["m4"] += MS.m4_rows(world.rows_v, m["raw"], name, mult, codes, {"arm": m["arm"], "algo": m["algo"]})
    log("measures: M4 done")
    res = {k: pd.DataFrame(v) for k, v in out.items()}
    res["t1"] = table1(world)
    res["best"] = best
    return res
