"""Cache of the Orion Early Warning dashboard: small tables in results/dashboard/, built from saved results only (no model is trained, fitted or scored).

    python -m ew.dashboard.build_cache            part A: the lists of the five validation Saturdays W32-W36 (light, minutes)
    python -m ew.dashboard.build_cache --series   part B: the 43 daily values behind the top reasons (reads the DAILY tables: run it only when no other heavy process runs, e.g. after step 21)

Part A, per validation Saturday: the top 5% of the weekly fleet list of direct A4 (the step-16 setting; weekly_A4 scores with the last-4-weeks calibration, one issue per PC, open issues left out),
ranked by the calibrated chance of the alert issue (ties: the order of the PC universe, as in direct_daily_v1); the 8 chances; the tiers of configs/alert_tiers.yaml (as saved in
results/tiers_v1/alerts/tier_alerts.pkl: technician = top 0.25%, automatic = top 5% with an AUTO issue not in technician, watch list = top 1%); hardware model, chassis, age band (registry and
device table, the only two places outside results/ that are read, three columns each); tickets in the 90 days before; the top-3 SHAP reasons (results/explain_v1/why_direct.parquet); the fix
type and team suggestions of step 19e (saved scores of results/kg_v2/eval where they exist, else B2/B3 counted from the saved ticket tables and checked against the saved scores); the
hard-failure score of step 20 (where the PC is in the study sample); and the outcome (tickets of the 8 issues opened 9 Aug - 6 Sep, the days the alert measures of the steps use).
Only salted PC keys are written, never names, serials, users, ticket numbers or ticket text.
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as pds
import pyarrow.parquet as pq

from ew.dashboard import settings as S

SCORES = S.RES / "direct_daily_v1" / "recommended" / "validation_scores.parquet"
UNIVERSE = S.RES / "direct_daily_v1" / "eligible" / "universe.parquet"
WHY = S.RES / "explain_v1" / "why_direct.parquet"
TIER_PKL = S.RES / "tiers_v1" / "alerts" / "tier_alerts.pkl"
POP = S.RES / "issue_b_refresh" / "population" / "P.parquet"
FOREVER = S.RES / "frame_v3b" / "tickets" / "open_forever_tk.json"
KG_TICKETS = S.RES / "kg_v1" / "tickets" / "tickets.parquet"
KG_ASSIGN = S.RES / "kg_v2" / "fixtypes" / "assignments.parquet"
KG_LABELS = S.RES / "kg_v2" / "fixtypes" / "labels.csv"
KG_QUERIES = S.RES / "kg_v2" / "eval" / "queries.parquet"
KG_SCORES = S.RES / "kg_v2" / "eval" / "scores.npz"
HF_SCORE = S.RES / "link_v2" / "failures" / "hf_score_validation.npy"
A4_VAL = S.RES / "direct_v1" / "scores" / "validation_scores_A4.parquet"
TIER_KEY = ("direct", "default", 0.25, 0.1)
MIN_MODEL_TICKETS = 10                                         # configs/algorithms.yaml popularity_model.min_tickets
REASON_FIELDS = ["input", "meaning", "group", "value", "fleet", "is_yes_no", "push"]

_t0 = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - _t0:6.0f} s] {msg}", flush=True)


def sat_of(day: pd.Series) -> pd.Series:
    """Saturday on or before the (normalised) day."""
    return day - pd.to_timedelta((day.dt.weekday - 5) % 7, unit="D")


def top3(score: np.ndarray) -> np.ndarray:
    return np.argsort(-score, axis=1, kind="stable")[:, :3]


# ---------------------------------------------------------------------------------------------------------------- inputs
def load_population() -> Tuple[pd.DataFrame, np.ndarray]:
    P = pd.read_parquet(POP, columns=["tk", "pc", "opened", "resolved", "any_target", "res_hours"] + [f"t{i}" for i in range(S.K)])
    P["opened"] = pd.to_datetime(P["opened"])
    P["resolved"] = pd.to_datetime(P["resolved"])
    P["day"] = P["opened"].dt.normalize()
    P["sat"] = sat_of(P["day"])
    tt = P[P["any_target"]]
    tsat = tt[tt["sat"].isin(S.TRAIN_SATURDAYS)]
    n = [int(tsat[f"t{i}"].sum()) for i in range(S.K)]
    order = sorted(range(S.K), key=lambda i: (-n[i], i))      # training order of the issues (tickets W22-W31): the "first issue" of a ticket
    return P, np.array(order)


def first_issue(flags: np.ndarray, order: np.ndarray) -> np.ndarray:
    pos = np.empty(S.K, int)
    pos[order] = np.arange(S.K)
    big = np.where(flags, pos[None, :], 99)
    return big.argmin(1)


def open_pairs(P: pd.DataFrame, forever: set, sat: pd.Timestamp, pcs: np.ndarray) -> pd.DataFrame:
    """(pc, issue) lines open at the Saturday: opened before it and (resolved after it, or never resolved and open by state)."""
    t = P[P["any_target"] & P["pc"].isin(pcs) & (P["opened"] < sat)]
    op = (t["resolved"] > sat) | (t["resolved"].isna() & t["tk"].isin(forever))
    t = t[op]
    parts = [pd.DataFrame({"pc": t.loc[t[f"t{i}"].astype(bool), "pc"].to_numpy(), "issue": i}) for i in range(S.K)]
    return pd.concat(parts, ignore_index=True).drop_duplicates()


def open_matrix(P, forever, sat, pcs: np.ndarray) -> np.ndarray:
    """bool [len(pcs), 8]: the issue is open on the PC at the Saturday."""
    op = open_pairs(P, forever, sat, np.unique(pcs))
    ix = pd.Series(np.arange(len(pcs)), index=pcs)
    M = np.zeros((len(pcs), S.K), bool)
    if len(op):
        # pcs may repeat only if the caller passes duplicates; the dashboard passes unique keys
        r = ix.reindex(op["pc"]).to_numpy()
        ok = ~np.isnan(r)
        M[r[ok].astype(int), op["issue"].to_numpy()[ok]] = True
    return M


def registry(keys: np.ndarray) -> pd.DataFrame:
    from ew.core import paths
    t = pq.read_table(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "chassis_type"]).to_pandas()
    t = t.drop_duplicates("pc_key").set_index("pc_key")
    out = t.reindex(keys)
    out["model"] = out["model"].astype("object").fillna("(no model recorded)")
    out["chassis_type"] = out["chassis_type"].astype("object").fillna("(none)")
    return out


def age_bands(keys: np.ndarray, sats: List[pd.Timestamp]) -> pd.DataFrame:
    """Age band at each Saturday from the first-seen date of the device table (as tiers_v1: date of the last non-empty reading minus first_seen_days_ago), files W36 back to W30."""
    from ew.core import paths
    d3 = paths.get_fleet_store() / "extra" / "d3_device_extra__device_extra_daily"
    first = pd.Series(pd.NaT, index=pd.Index(keys), dtype="datetime64[ns]")
    for w in range(36, 29, -1):
        f = d3 / f"2026-W{w:02d}.parquet"
        if not f.exists() or not first.isna().any():
            continue
        need = first.index[first.isna()]
        d = pds.dataset(str(f), format="parquet")
        if "first_seen_days_ago" not in d.schema.names:
            continue
        t = d.to_table(columns=["pc_key", "date", "first_seen_days_ago"], filter=pds.field("pc_key").isin(pa.array(need.to_numpy(dtype=object)))).to_pandas()
        t = t[t["first_seen_days_ago"].notna()]
        if not len(t):
            continue
        t["d"] = pd.to_datetime(t["date"].astype("object"), errors="coerce")
        t = t.sort_values("d").drop_duplicates("pc_key", keep="last")
        fs = t["d"] - pd.to_timedelta(t["first_seen_days_ago"].astype(float), unit="D")
        first.loc[t["pc_key"].to_numpy()] = fs.to_numpy()
        log(f"age: W{w} gave {len(t):,} first-seen dates; {int(first.isna().sum()):,} PCs still without")
    out = {}
    for s in sats:
        age = (s - first).dt.days.to_numpy(dtype=float)
        b = np.where(np.isnan(age), 4, np.clip(age // 365, 0, 3)).astype(int)
        out[s] = np.array(S.BANDS, dtype=object)[b]
    return pd.DataFrame(out, index=first.index)


# ---------------------------------------------------------------------------------------------------------------- fix suggestions
class FixBuilder:
    """B2 (issue + hardware model popularity) and B3 (the PC's own last label, then B2) of kg_v2, counted from the saved ticket tables for any (PC, issue, Saturday); same rules as ew.algos.kg."""

    def __init__(self, model_of_pc: pd.Series):
        t = pd.read_parquet(KG_TICKETS, columns=["tk", "pc", "resolved", "any_target", "assignment_group"] + [f"t{i}" for i in range(S.K)])
        t["resolved"] = pd.to_datetime(t["resolved"])
        t = t[t["any_target"] & t["resolved"].notna() & (t["resolved"] < S.END_VAL)].reset_index(drop=True)
        a = pd.read_parquet(KG_ASSIGN, columns=["tk", "fixtype"])
        lab = pd.read_csv(KG_LABELS)
        self.fix_ids = sorted(int(i) for i in lab["fixtype"])
        self.fix_labels = [{"id": int(r.fixtype), "name": str(r.name), "words": ("" if pd.isna(r.words) else str(r.words))} for r in lab.itertuples()]
        self.teams = sorted(set(x for x in t["assignment_group"].dropna()))
        t["fix"] = t["tk"].map(dict(zip(a["tk"], a["fixtype"]))).fillna(-1).astype(int)
        tm = {n: j for j, n in enumerate(self.teams)}
        t["team"] = t["assignment_group"].map(tm).fillna(-1).astype(int)
        t["model"] = model_of_pc.reindex(t["pc"].to_numpy()).to_numpy()
        self.t = t.sort_values("resolved", kind="stable").reset_index(drop=True)
        self.n = {"fix": len(self.fix_ids), "team": len(self.teams)}
        log(f"fix builder: {len(t):,} resolved tickets of the 8 issues; {int((t['fix'] >= 0).sum()):,} with a fix type; {len(self.teams)} teams")

    def scores(self, target: str, day: pd.Timestamp, pcs: np.ndarray, issue: int, models: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """(B2, B3) score matrices [queries, labels] for the queries of one issue on one day."""
        n = self.n[target]
        col = "fix" if target == "fix" else "team"
        past = self.t[(self.t["resolved"] < day) & self.t[f"t{issue}"].astype(bool) & (self.t[col] >= 0)]
        base = np.bincount(past[col].to_numpy(), minlength=n).astype(float)
        mc = {m: np.bincount(g.to_numpy(), minlength=n).astype(float) for m, g in past.groupby("model")[col]}
        own = dict(zip(past["pc"].to_numpy(), past[col].to_numpy()))          # sorted by resolved: later tickets overwrite
        tie = 1e-6 * base / max(base.sum(), 1.0) + 1e-9 * np.arange(n)[::-1]
        B2 = np.tile(base, (len(pcs), 1))
        for k, m in enumerate(models):
            c = mc.get(m)
            if c is not None and c.sum() >= MIN_MODEL_TICKETS:
                B2[k] = c
        B2 = B2 + tie[None, :]
        B3 = B2.copy()
        for k, p in enumerate(pcs):
            j = own.get(p, -1)
            if j >= 0:
                B3[k, j] += 1e6
        return B2, B3


def fix_columns(L: pd.DataFrame, fb: FixBuilder, model_of_pc: pd.Series) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Top-3 label ids per alert for B3, B2 and G1 and both targets; saved scores where the alert is one of the saved queries, else B2/B3 rebuilt; G1 only from the saved scores."""
    q = pd.read_parquet(KG_QUERIES).rename(columns={"pc": "pc_key"})
    z = np.load(KG_SCORES)
    qix = pd.Series(np.arange(len(q)), index=pd.MultiIndex.from_arrays([q["pc_key"], q["issue"], pd.to_datetime(q["day"])]))
    qix = qix[~qix.index.duplicated()]
    out = {f"{tg}_{m}_{r}": np.full(len(L), -1, np.int16) for tg in ("fx", "tm") for m in ("b3", "b2", "g1") for r in (1, 2, 3)}
    src = np.zeros(len(L), np.int8)                                    # 0 none, 1 rebuilt (B2, B3), 2 saved scores
    names = {"fx": "fixtype", "tm": "team"}
    # saved scores
    key = pd.MultiIndex.from_arrays([L["pc_key"], L["issue"], L["day"]])
    qi = qix.reindex(key).to_numpy()
    has = ~np.isnan(qi)
    qi = np.where(has, qi, 0).astype(int)
    for tg in ("fx", "tm"):
        for m in ("B3", "B2", "G1"):
            M = z[f"{names[tg]}__{m}"][qi[has]]
            t3 = top3(M)
            for r in range(3):
                out[f"{tg}_{m.lower()}_{r + 1}"][has] = t3[:, r]
    src[has] = 2
    # rebuilt B2 / B3 for all alerts, kept for those without saved scores; the saved ones are the check
    agree = {}
    for tg, target in (("fx", "fix"), ("tm", "team")):
        reb = {m: np.full((len(L), 3), -1, np.int16) for m in ("b3", "b2")}
        for (day, issue), g in L.groupby(["day", "issue"]):
            B2, B3 = fb.scores(target, day, g["pc_key"].to_numpy(), int(issue), g["model"].to_numpy())
            reb["b2"][g.index.to_numpy()] = top3(B2)
            reb["b3"][g.index.to_numpy()] = top3(B3)
        for m in ("b3", "b2"):
            sv = np.column_stack([out[f"{tg}_{m}_{r}"] for r in (1, 2, 3)])
            agree[f"{target}_{m.upper()}_top1"] = float((sv[has, 0] == reb[m][has, 0]).mean())
            agree[f"{target}_{m.upper()}_top3_same_set"] = float(np.mean([set(a) == set(b) for a, b in zip(sv[has], reb[m][has])]))
            agree[f"{target}_{m.upper()}_top3_same_order"] = float((sv[has] == reb[m][has]).all(1).mean())
            for r in range(3):
                col = out[f"{tg}_{m}_{r + 1}"]
                col[~has] = reb[m][~has, r]
    src[~has] = 1
    agree["queries_with_saved_scores"] = int(has.sum())
    agree["alerts"] = int(len(L))
    for k, v in out.items():
        L[k] = v
    L["fix_source"] = src
    return L, {"agreement_rebuilt_vs_saved": agree, "fix_labels": fb.fix_labels, "teams": fb.teams}


# ---------------------------------------------------------------------------------------------------------------- part A
def build(log=log) -> None:
    free0 = S.check_disk("start")
    S.CACHE.mkdir(parents=True, exist_ok=True)
    log(f"free disk {free0:.1f} GB (floor {S.FLOOR_GB:g})")
    uni = pd.read_parquet(UNIVERSE)["pc_key"].to_numpy()
    pos = pd.Series(np.arange(len(uni)), index=uni)
    P, order = load_population()
    forever = set(json.loads(FOREVER.read_text()))
    log(f"population {len(P):,} tickets; issue order by training tickets {[S.SHORT[i] for i in order]}")

    # 1. the lists: the alerts of the 5% list (one issue per PC) with their reasons, ranked
    w = pq.read_table(WHY, filters=[("source", "==", "alert")]).to_pandas()
    w["day"] = pd.to_datetime(w["day"])
    w = w[w["day"].isin(S.SATURDAYS)].copy()
    w["pos"] = pos.reindex(w["pc_key"]).to_numpy()
    w = w.sort_values(["day", "score", "pos"], ascending=[True, False, True], kind="stable").reset_index(drop=True)
    w["rank"] = w.groupby("day").cumcount() + 1
    log(f"5% lists: {len(w):,} alerts on {w['day'].nunique()} Saturdays")

    # tiers as saved by tiers_v1
    d = pickle.load(open(TIER_PKL, "rb"))[TIER_KEY]
    tier_sets = {}
    for t in ("T", "A"):
        x = d[t].copy()
        x["pc_key"] = uni[x["pc"].to_numpy()]
        x["day"] = S.TRAIN_FIRST + pd.to_timedelta(x["ad"], unit="D")
        tier_sets[t] = pd.MultiIndex.from_arrays([x["pc_key"], x["issue"], x["day"]])
    key = pd.MultiIndex.from_arrays([w["pc_key"], w["issue"], w["day"]])
    w["in_T"], w["in_A"] = key.isin(tier_sets["T"]), key.isin(tier_sets["A"])
    w["in_W"] = w["in_1pct"].astype(bool)
    chk = {"T_alerts_saved": int(len(tier_sets["T"])), "T_alerts_found_in_list": int(w["in_T"].sum()), "A_alerts_saved": int(len(tier_sets["A"])), "A_alerts_found_in_list": int(w["in_A"].sum())}
    log(f"tier check: {chk}")
    w["tier"] = np.where(w["in_T"], "T", np.where(w["in_A"], "A", np.where(w["in_W"], "W", "5")))

    # 2. weekly chances, naming of the tickets, outcomes, per Saturday
    rows_L, sat_rows, issue_rows = [], [], []
    tt = P[P["any_target"]].copy()
    flags = tt[[f"t{i}" for i in range(S.K)]].to_numpy(bool)
    tt["prim"] = first_issue(flags, order)
    tt["hours"] = tt["res_hours"].astype(float)
    sat_scored: Dict[pd.Timestamp, int] = {}
    best_closed: Dict[str, float] = {}
    all_alert_long = []
    for s in S.SATURDAYS:
        sc = pq.read_table(SCORES, columns=["pc_key", "day"] + [f"p7d_issue{i}" for i in range(S.K)], filters=[("day", "==", s)]).to_pandas()
        keys = sc["pc_key"].to_numpy()
        C = sc[[f"p7d_issue{i}" for i in range(S.K)]].to_numpy(np.float32)
        ridx = pd.Series(np.arange(len(keys)), index=keys)
        sat_scored[s] = len(keys)
        L = w[w["day"] == s].copy()
        r = ridx.reindex(L["pc_key"]).to_numpy().astype(int)
        for i in range(S.K):
            L[f"p{i}"] = C[r, i]
        L["open_mask"] = (open_matrix(P, forever, s, L["pc_key"].to_numpy()) * (1 << np.arange(S.K))[None, :]).sum(1).astype(np.uint8)
        # sanity: the alert issue is the best non-open chance
        Cm = np.where(((L["open_mask"].to_numpy()[:, None] >> np.arange(S.K)[None, :]) & 1) == 1, -np.inf, L[[f"p{i}" for i in range(S.K)]].to_numpy())
        best_closed[str(s.date())] = float((Cm.argmax(1) == L["issue"].to_numpy()).mean())
        log(f"{s.date()}: {len(keys):,} scored PCs, list {len(L):,}; alert issue = best chance among non-open issues for {best_closed[str(s.date())]:.4f}")
        # naming of tickets (the validation block tickets of this Saturday window, PC scored): top 3 of the non-open chances
        tw = tt[(tt["sat"] == s) & tt["pc"].isin(keys)]
        upc = np.unique(tw["pc"].to_numpy())                       # open_matrix takes unique keys: tickets of one PC repeat, so build it on the unique PCs and index back
        omu = open_matrix(P, forever, s, upc)
        om = omu[pd.Series(np.arange(len(upc)), index=upc).reindex(tw["pc"].to_numpy()).to_numpy().astype(int)] if len(tw) else np.zeros((0, S.K), bool)
        Ct = np.where(om, -np.inf, C[ridx.reindex(tw["pc"]).to_numpy().astype(int)]) if len(tw) else np.zeros((0, S.K))
        t3 = top3(Ct) if len(tw) else np.zeros((0, 3), int)
        named3 = (t3 == tw["prim"].to_numpy()[:, None]).any(1) if len(tw) else np.zeros(0, bool)
        named1 = (t3[:, 0] == tw["prim"].to_numpy()) if len(tw) else np.zeros(0, bool)
        # study tickets (alert measures): opened 9 Aug - 6 Sep, PC scored on the Saturday
        st = tw[(tw["day"] >= S.STUDY_FIRST) & (tw["day"] <= S.STUDY_LAST)]
        parts = []
        for i in range(S.K):
            y = st[st[f"t{i}"].astype(bool)]
            parts.append(pd.DataFrame({"tk": y["tk"].to_numpy(), "pc_key": y["pc"].to_numpy(), "issue": i, "opened": y["opened"].to_numpy(), "hours": y["hours"].to_numpy(), "prim": y["prim"].to_numpy()}))
        tl = pd.concat(parts, ignore_index=True)
        tl["day"] = s
        all_alert_long.append((s, st, tl, L))
        sat_rows.append({"day": s, "week": S.WEEK_OF[s], "scored_pcs": len(keys), **{f"mean_p{i}": float(C[:, i].mean()) for i in range(S.K)}, "list_5pct": len(L), "list_T": int(L["in_T"].sum()), "list_A": int(L["in_A"].sum()), "list_W": int(L["in_W"].sum()),
                         "naming_tickets": int(len(tw)), "naming_top3": int(named3.sum()), "naming_top1": int(named1.sum()), "study_tickets": int(len(st)),
                         "study_hours": float(np.nansum(st["hours"])), "study_days": int(((min(s + pd.Timedelta(days=7), S.STUDY_LAST + pd.Timedelta(days=1)) - max(s, S.STUDY_FIRST)).days))})
        rows_L.append(L)
        del sc, C
    L = pd.concat(rows_L, ignore_index=True)

    # 3. outcomes of the list PCs and caught tickets per list
    long_all = pd.concat([x[2] for x in all_alert_long], ignore_index=True)
    st_all = pd.concat([x[1] for x in all_alert_long], ignore_index=True)
    m = long_all.merge(L[["pc_key", "day", "issue", "in_T", "in_A", "in_W"]], on=["pc_key", "day", "issue"], how="inner")
    m["in_5"] = True
    c = m.groupby("tk")[["in_T", "in_A", "in_W", "in_5"]].any()
    c["in_TA"] = c["in_T"] | c["in_A"]
    st_all = st_all.join(c, on="tk")
    for k in c.columns:
        st_all[k] = st_all[k].astype("boolean").fillna(False).astype(bool)
    for row in sat_rows:
        x = st_all[st_all["sat"] == row["day"]]
        for k in ("T", "A", "TA", "W", "5"):
            row[f"caught_{k}"] = int(x[f"in_{k}"].sum())
            row[f"caught_{k}_hours"] = float(np.nansum(x.loc[x[f"in_{k}"], "hours"]))
        row["caught_hours_unknown_TA"] = int((x["in_TA"] & x["hours"].isna()).sum())
    # per list PC: tickets of the 8 issues in the study window
    st_all["day_s"] = st_all["sat"]
    g = st_all.sort_values("opened").groupby(["pc", "sat"])
    first = g.first()
    cnt = g.size().rename("o_n")
    o = pd.concat([cnt, first[["prim", "hours", "opened"]]], axis=1).reset_index().rename(columns={"pc": "pc_key", "sat": "day", "prim": "o_issue", "hours": "o_hours"})
    o["o_days"] = ((o["opened"].dt.normalize() - o["day"]).dt.days).astype(np.int8)
    L = L.merge(o.drop(columns="opened"), on=["pc_key", "day"], how="left")
    L["o_n"] = L["o_n"].fillna(0).astype(np.int16)
    caught_pairs = m[["pc_key", "day", "issue"]].drop_duplicates().assign(o_caught=True)
    L = L.merge(caught_pairs, on=["pc_key", "day", "issue"], how="left")
    L["o_caught"] = L["o_caught"].astype("boolean").fillna(False).astype(bool)
    L["o_issue"] = L["o_issue"].fillna(-1).astype(np.int8)
    # tickets by issue per Saturday (all scored PCs; each ticket once, under its first issue)
    for row in sat_rows:
        x = st_all[st_all["sat"] == row["day"]]
        for i in range(S.K):
            y = x[x["prim"] == i]
            issue_rows.append({"day": row["day"], "issue": i, "tickets": int(len(y)), "hours": float(np.nansum(y["hours"])), "tickets_with_hours": int(y["hours"].notna().sum()),
                               "caught_TA": int(y["in_TA"].sum()), "caught_W": int(y["in_W"].sum()), "caught_5": int(y["in_5"].sum())})

    # 4. registry, age, tickets in 90 days, hard-failure score
    keys = L["pc_key"].unique()
    reg = registry(keys)
    L["model"] = reg["model"].reindex(L["pc_key"]).to_numpy()
    L["chassis"] = reg["chassis_type"].reindex(L["pc_key"]).to_numpy()
    ab = age_bands(keys, S.SATURDAYS)
    L["age_band"] = [ab.at[k, s] for k, s in zip(L["pc_key"], L["day"])]
    pt = P[P["pc"].isin(keys)][["pc", "opened", "any_target"]]
    tk90, tk90_8 = np.zeros(len(L), np.int16), np.zeros(len(L), np.int16)
    for s in S.SATURDAYS:
        x = pt[(pt["opened"] >= s - pd.Timedelta(days=90)) & (pt["opened"] < s)]
        n_all, n_8 = x.groupby("pc").size(), x[x["any_target"]].groupby("pc").size()
        mk = (L["day"] == s).to_numpy()
        tk90[mk] = n_all.reindex(L.loc[mk, "pc_key"]).fillna(0).to_numpy()
        tk90_8[mk] = n_8.reindex(L.loc[mk, "pc_key"]).fillna(0).to_numpy()
    L["tickets_90d"], L["tickets_90d_8"] = tk90, tk90_8
    a4 = pd.read_parquet(A4_VAL, columns=["pc_key", "ref_day"])
    a4["hf_score"] = np.load(HF_SCORE).astype(np.float32)
    a4["ref_day"] = pd.to_datetime(a4["ref_day"])
    L = L.merge(a4.rename(columns={"ref_day": "day"}), on=["pc_key", "day"], how="left")
    log(f"hard-failure score found for {int(L['hf_score'].notna().sum()):,} of {len(L):,} list rows")

    # 5. fix suggestions
    model_of_pc = registry(np.unique(np.concatenate([keys, pd.read_parquet(KG_TICKETS, columns=['pc'])['pc'].unique()])))["model"]
    fb = FixBuilder(model_of_pc.where(model_of_pc != "(no model recorded)", None))
    L, kginfo = fix_columns(L.reset_index(drop=True), fb, model_of_pc)
    log(f"fix agreement rebuilt vs saved: {json.dumps(kginfo['agreement_rebuilt_vs_saved'])}")

    # 6. write
    for k in (1, 2, 3):
        for f in REASON_FIELDS:
            L[f"r{k}_{f}"] = L[f"reason{k}_{f}"]
    keep = (["day", "rank", "pc_key", "issue", "score", "tier", "in_T", "in_A", "in_W", "open_mask", "model", "chassis", "age_band", "tickets_90d", "tickets_90d_8", "hf_score"]
            + [f"p{i}" for i in range(S.K)] + [f"r{k}_{f}" for k in (1, 2, 3) for f in REASON_FIELDS] + ["top_group_by_push"]
            + [c for c in L.columns if c[:3] in ("fx_", "tm_")] + ["fix_source", "o_n", "o_caught", "o_issue", "o_hours", "o_days"])
    out = L[keep].copy()
    for c in out.columns:
        if out[c].dtype == np.float64 and c not in ("o_hours",):
            out[c] = out[c].astype(np.float32)
    out = out.sort_values(["day", "rank"]).reset_index(drop=True)
    out.to_parquet(S.CACHE / "lists.parquet", index=False, compression="zstd")
    sat = pd.DataFrame(sat_rows)
    sat.to_parquet(S.CACHE / "saturdays.parquet", index=False)
    pd.DataFrame(issue_rows).to_parquet(S.CACHE / "by_issue.parquet", index=False)

    # 7. history of the list PCs (past tickets: issue and fix type only)
    h = P[P["any_target"] & P["pc"].isin(keys) & (P["day"] <= S.STUDY_LAST)].copy()
    fl = h[[f"t{i}" for i in range(S.K)]].to_numpy(bool)
    h["issue"] = first_issue(fl, order)
    h["issues_mask"] = (fl * (1 << np.arange(S.K))[None, :]).sum(1).astype(np.uint8)
    a = pd.read_parquet(KG_ASSIGN, columns=["tk", "fixtype"])
    h["fixtype"] = h["tk"].map(dict(zip(a["tk"], a["fixtype"]))).fillna(-1).astype(np.int16)
    h[["pc", "day", "issue", "issues_mask", "fixtype"]].rename(columns={"pc": "pc_key"}).sort_values(["pc_key", "day"]).to_parquet(S.CACHE / "pc_history.parquet", index=False, compression="zstd")

    # 8. labels and the build record
    cfg = json.loads(json.dumps({"issues": S.ISSUES, "short": S.SHORT, "saturdays": [str(s.date()) for s in S.SATURDAYS], "weeks": [S.WEEK_OF[s] for s in S.SATURDAYS], "issue_order_training": [int(i) for i in order],
                                 "fix_labels": kginfo["fix_labels"], "teams": kginfo["teams"], "tier_check": chk, "agreement_rebuilt_vs_saved": kginfo["agreement_rebuilt_vs_saved"],
                                 "alert_issue_is_best_closed_chance": best_closed,
                                 "built_at": time.strftime("%Y-%m-%d %H:%M:%S"), "study_window": [str(S.STUDY_FIRST.date()), str(S.STUDY_LAST.date())],
                                 "hf_score_rows": int(out["hf_score"].notna().sum()), "list_rows": int(len(out))}, default=str))
    (S.CACHE / "labels.json").write_text(json.dumps(cfg, indent=1))
    free1 = S.free_gb()
    sizes = {p.name: round(S.mb(p), 2) for p in sorted(S.CACHE.glob("*"))}
    log(f"cache written: {sizes} MB; total {sum(sizes.values()):.1f} MB; free disk {free1:.1f} GB")
    (S.CACHE / "build_log.json").write_text(json.dumps({"sizes_mb": sizes, "free_disk_gb_start": round(free0, 1), "free_disk_gb_end": round(free1, 1), "seconds": round(time.time() - _t0)}, indent=1))


# ---------------------------------------------------------------------------------------------------------------- part B
def build_series(log=log) -> None:
    """The 43 daily values ending S-1 of up to 6 channels named by the top reasons of each PC in the cache. READS THE DAILY TABLES: run after step 21 has finished, one heavy process only."""
    free0 = S.check_disk("series start")
    from ew.direct_daily import features as F
    lists = pd.read_parquet(S.CACHE / "lists.parquet", columns=["day", "rank", "pc_key"] + [f"r{k}_{f}" for k in (1, 2, 3) for f in ("input", "group")])
    plan = F.Plan(gap=1)
    con = F.connect()
    rows = []
    for s in S.SATURDAYS:
        x = lists[lists["day"] == s].reset_index(drop=True)
        chans = []                                                           # per list row: up to 6 (spec, column, input) from the reasons that are reading inputs
        for k in (1, 2, 3):
            inp = x[f"r{k}_input"].to_numpy(dtype=object)
            for j, name in enumerate(inp):
                if name in plan.src:
                    sn, col, _ = plan.src[name]
                    chans.append((j, sn, col, name))
        first, last = s - pd.Timedelta(days=43), s - pd.Timedelta(days=1)
        pcs = np.array(sorted({x.at[j, "pc_key"] for j, *_ in chans}), dtype=object)
        log(f"{s.date()}: {len(pcs):,} PCs with reading reasons, {len({(a, b) for _, a, b, _ in chans})} distinct channels; loading daily arrays")
        arrays = F.load_arrays(con, plan, pcs, first, last)
        pix = pd.Series(np.arange(len(pcs)), index=pcs)
        for j, sn, col, name in chans:
            A = arrays[sn][pix[x.at[j, "pc_key"]], :, plan.cols[sn].index(col)]
            for d in range(A.shape[0]):
                rows.append((s, x.at[j, "pc_key"], name, d, float(A[d]) if np.isfinite(A[d]) else np.nan))
        del arrays
        S.check_disk("series")
    df = pd.DataFrame(rows, columns=["day", "pc_key", "input", "offset", "value"])
    df["offset"] = df["offset"].astype(np.int8)
    df["value"] = df["value"].astype(np.float32)
    df.drop_duplicates(["day", "pc_key", "input", "offset"]).to_parquet(S.CACHE / "series.parquet", index=False, compression="zstd")
    log(f"series written: {S.mb(S.CACHE / 'series.parquet'):.1f} MB; free disk {S.free_gb():.1f} GB (start {free0:.1f})")


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--series", action="store_true", help="part B: the 43-day series (reads the daily tables; run after step 21)")
    a = ap.parse_args(argv)
    build_series() if a.series else build()


if __name__ == "__main__":
    main()
