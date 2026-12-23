"""Step 21-R parts 1-2: ONE definition, every thesis number, from SAVED whole-fleet validation scores (direct A4 and mixed F3, Saturdays W32-W36). No training, no re-scoring. One process, one thread.

Definition (one sentence): base = scorable tickets of the 8 issues; a ticket is PREDICTED when its PC was on that Saturday's list AND one of the ticket's issues was in the PC's top 3 AND the ticket opened in the
7-day window after the gap day (the list Saturday; readings end the day before): Sunday to the next Saturday, i.e. day 1 to day 7, cut at 11 Sep because 12 Sep is the first day of the test block.

Run (project folder):  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/RECONCILE_V1_scripts/reconcile.py
"""
from __future__ import annotations

import json
import math
import shutil
import time
from itertools import combinations

import duckdb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from ew.dashboard import build_cache as BC
from ew.dashboard import settings as S

K, SATS = S.K, S.SATURDAYS
OUT = S.REP / "final_v1" / "part0_reproduce"
FIG = S.REP / "final_v1" / "part0_reproduce" / "figures"
CUT = pd.Timestamp("2026-09-12")                        # first day of the test block: never read
SHARES = [0.1, 0.25, 1.0, 5.0]
GRID = [round(x, 1) for x in np.arange(0.1, 10.0 + 1e-9, 0.1)] + [float(x) for x in range(11, 101)]
t0 = time.time()
log = lambda m: print(f"[{time.time() - t0:5.0f} s] {m}", flush=True)
assert shutil.disk_usage(S.ROOT).free / 1e9 >= 14.0, "free disk under 14 GB"
OUT.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------------------------------------ inputs
uni = pd.read_parquet(BC.UNIVERSE)["pc_key"].to_numpy()
pos_of = pd.Series(np.arange(len(uni)), index=uni)
P, order = BC.load_population()                          # order = issues in training order
forever = set(json.loads(BC.FOREVER.read_text()))
tt = P[P["any_target"]].copy().reset_index(drop=True)
FL = tt[[f"t{i}" for i in range(K)]].to_numpy(bool)
tt["hours"] = tt["res_hours"].astype(float)
tt["n_issues"] = FL.sum(1)
tt["first"] = BC.first_issue(FL, order)
POSA = np.empty(K)
POSA[order] = np.arange(K)


def direct_scores(s):
    d = pq.read_table(BC.SCORES, columns=["pc_key", "day"] + [f"p7d_issue{i}" for i in range(K)], filters=[("day", "==", s)]).to_pandas()
    return d["pc_key"].to_numpy(), d[[f"p7d_issue{i}" for i in range(K)]].to_numpy(np.float64)


MIX = S.RES / "mixed_v2" / "saturday" / "scores_mixed_v2_F3.parquet"


def mixed_scores(s, keys):
    d = pq.read_table(MIX, columns=["pos", "ad"] + [f"cal_{i}" for i in range(K)], filters=[("ad", "==", int((s - S.TRAIN_FIRST).days))]).to_pandas()
    ix = pd.Series(np.arange(len(d)), index=uni[d["pos"].to_numpy()]).reindex(keys).to_numpy()
    assert not np.isnan(ix).any()
    return d[[f"cal_{i}" for i in range(K)]].to_numpy(np.float64)[ix.astype(int)]


class Wk:
    pass


def make_week(s):
    keys, C = direct_scores(s)
    W = Wk()
    W.s, W.keys, W.n = s, keys, len(keys)
    W.pos = pos_of.reindex(keys).to_numpy()
    W.O = BC.open_matrix(P, forever, s, keys)
    W.model = {}
    for name, Cm in (("direct", C), ("mixed", mixed_scores(s, keys))):
        M = np.where(W.O, -np.inf, Cm)
        key = M.max(1)
        o = np.lexsort((W.pos, -key))
        rank = np.empty(W.n, int)
        rank[o] = np.arange(W.n)
        o3 = np.argsort(-M, axis=1, kind="stable")[:, :3]
        W.model[name] = dict(C=Cm, rank=rank, named=M.argmax(1), top3=o3)
    return W


log("loading weeks")
WEEKS = [make_week(s) for s in SATS]
for W in WEEKS:
    log(f"{W.s.date()} {W.n:,} scored PCs")
NSC = np.array([W.n for W in WEEKS])


# ------------------------------------------------------------------------------------------------ rule features (PC's earlier tickets, tickets in the last 90 days, disk)
def disk_used(all_keys):
    from ew.frame_v3b import features as FE
    spec = FE.specs()["telemetry"]
    con = duckdb.connect()
    con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{S.RES / 'direct_daily_v1' / '_tmp'}'")
    con.register("pcs_df", pd.DataFrame({"pc_key": all_keys}))
    con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT * FROM pcs_df")
    out = {}
    for s in SATS:
        df = FE.read_days(con, spec, ["disk_pct"], s - pd.Timedelta(days=7), s - pd.Timedelta(days=1), "pcs")
        df["day"] = pd.to_datetime(df["day"])
        df = df[df["disk_pct"].notna()].sort_values("day").drop_duplicates("pc_key", keep="last")
        out[s] = df.set_index("pc_key")["disk_pct"]
    return out


DISK = disk_used(np.unique(np.concatenate([W.keys for W in WEEKS])))
log("disk readings loaded")
rng = np.random.RandomState(0)
Pn = P[["pc", "opened"]]
for W, s in zip(WEEKS, SATS):
    x = Pn[(Pn["opened"] >= s - pd.Timedelta(days=90)) & (Pn["opened"] < s)]
    cnt = x.groupby("pc").size().reindex(W.keys).fillna(0).to_numpy()
    tie = rng.permutation(W.n)
    r = np.empty(W.n, int); r[np.lexsort((tie, -cnt))] = np.arange(W.n); W.rank_a = r
    used = DISK[s].reindex(W.keys).to_numpy()
    r = np.empty(W.n, int); r[np.lexsort((tie, -np.where(np.isnan(used), -np.inf, used)))] = np.arange(W.n); W.rank_b = r
    # rule b of naming: the PC's own earlier tickets, distinct issues, most recent first, then the training order
    A = np.tile(8.0 - POSA, (W.n, 1))
    B = A.copy()
    before = tt[(tt["opened"] < s)].sort_values("opened", ascending=False)
    ix = pd.Series(np.arange(W.n), index=W.keys)
    before = before[before["pc"].isin(ix.index)]
    seen, per = set(), {}
    for pc, fl in zip(before["pc"].to_numpy(), before[[f"t{i}" for i in range(K)]].to_numpy(bool)):
        for i in np.flatnonzero(fl):
            if (pc, i) in seen:
                continue
            seen.add((pc, i))
            n = per.get(pc, 0)
            per[pc] = n + 1
            B[ix[pc], i] = 1000.0 - n
    W.ruleA, W.ruleB = np.where(W.O, -np.inf, A), np.where(W.O, -np.inf, B)
log("rules built")


# ------------------------------------------------------------------------------------------------ ticket tables
def sat_of(day):
    return day - pd.to_timedelta((day.dt.weekday - 5) % 7, unit="D")


def ticket_table(rule):
    """rule 'new': window day 1-7 after the Saturday (cut at 11 Sep); 'old': day 0-6 (21-P and the frame)."""
    day = tt["opened"].dt.normalize()
    s = sat_of(day - pd.Timedelta(days=1)) if rule == "new" else sat_of(day)
    d = (day - s).dt.days
    keep = s.isin(SATS) & (tt["opened"] < CUT)
    T = tt[keep].copy()
    T["s"], T["d"] = s[keep], d[keep]
    T["wi"] = T["s"].map({x: i for i, x in enumerate(SATS)}).astype(int)
    r = np.full(len(T), -1)
    for i, W in enumerate(WEEKS):
        m = (T["wi"] == i).to_numpy()
        r[m] = pd.Series(np.arange(W.n), index=W.keys).reindex(T.loc[m, "pc"]).fillna(-1).to_numpy().astype(int)
    T["row"] = r
    T["scor"] = r >= 0
    T = T.reset_index(drop=True)
    for name in ("direct", "mixed"):
        rk, named, hit3, hit1, matched = (np.full(len(T), -1) for _ in range(5))
        for i, W in enumerate(WEEKS):
            m = ((T["wi"] == i) & T["scor"]).to_numpy()
            if not m.any():
                continue
            rr, f = T.loc[m, "row"].to_numpy(), FL_of(T.loc[m])
            md = W.model[name]
            rk[m] = md["rank"][rr]
            o3 = md["top3"][rr]
            ok = np.take_along_axis(f, o3, axis=1)                       # [t, 3] the ticket fits the issue at that place
            hit3[m] = ok.any(1)
            hit1[m] = ok[:, 0]
            matched[m] = np.where(ok.any(1), o3[np.arange(len(rr)), ok.argmax(1)], -1)
        T[f"rk_{name}"], T[f"hit3_{name}"], T[f"hit1_{name}"], T[f"matched_{name}"] = rk, hit3.astype(bool), hit1.astype(bool), matched
    for nm, attr in (("a", "ruleA"), ("b", "ruleB")):
        h3, h1 = np.zeros(len(T), bool), np.zeros(len(T), bool)
        for i, W in enumerate(WEEKS):
            m = ((T["wi"] == i) & T["scor"]).to_numpy()
            rr, f = T.loc[m, "row"].to_numpy(), FL_of(T.loc[m])
            o3 = np.argsort(-getattr(W, attr)[rr], axis=1, kind="stable")[:, :3]
            ok = np.take_along_axis(f, o3, axis=1)
            h3[m], h1[m] = ok.any(1), ok[:, 0]
        T[f"hit3_rule{nm}"], T[f"hit1_rule{nm}"] = h3, h1
    for nm in ("a", "b"):
        T[f"rk_list_{nm}"] = np.array([getattr(WEEKS[w], f"rank_{nm}")[r] if r >= 0 else -1 for w, r in zip(T["wi"], T["row"])])
    m_ = T["n_issues"].to_numpy()
    T["rand3"] = 1 - np.array([math.comb(8 - m, 3) / 56 for m in m_])           # random 3 issues
    T["rand1"] = m_ / 8.0
    return T


def FL_of(T):
    return T[[f"t{i}" for i in range(K)]].to_numpy(bool)


def nl(share):
    return np.array([int(round(share / 100.0 * n)) for n in NSC])


def hrs(T):
    return np.nan_to_num(T["hours"].to_numpy(float))


def onlist(T, model, share, which="model"):
    rk = T[f"rk_{model}"].to_numpy() if which == "model" else T[f"rk_list_{which}"].to_numpy()
    return T["scor"].to_numpy() & (rk >= 0) & (rk < nl(share)[T["wi"].to_numpy()])


TN, TO = ticket_table("new"), ticket_table("old")
log(f"tickets: new {len(TN):,} (scorable {int(TN['scor'].sum()):,}); old {len(TO):,} (scorable {int(TO['scor'].sum()):,})")

# ------------------------------------------------------------------------------------------------ bootstrap
codes, pcs_u = pd.factorize(TN["pc"])
BW = np.random.RandomState(7).poisson(1.0, size=(1000, len(pcs_u))).astype(np.float32)


def ci(v):
    b = BW[:, codes] @ np.asarray(v, np.float32)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def f0(x):
    return f"{x:,.0f}"


# ------------------------------------------------------------------------------------------------ part 1: reconcile
sc = TN["scor"].to_numpy()
T21D = TO[TO["scor"] & (TO["opened"].dt.normalize() >= pd.Timestamp("2026-08-09")) & (TO["opened"].dt.normalize() <= pd.Timestamp("2026-09-06"))]


def caught_named_first(T, share, model="direct"):
    return T["scor"].to_numpy() & (T[f"rk_{model}"].to_numpy() < nl(share)[T["wi"].to_numpy()]) & T[f"hit1_{model}"].to_numpy()


def caught_top3(T, share, model="direct"):
    m = T["scor"].to_numpy() & (T[f"rk_{model}"].to_numpy() >= 0) & (T[f"rk_{model}"].to_numpy() < nl(share)[T["wi"].to_numpy()])
    return m & T[f"hit3_{model}"].to_numpy()


rows = []
for label, T, base_mask, rule in [
        ("21-D (direct_daily_v1): tickets 9 Aug-6 Sep, list names the ticket's issue (first choice)", TO, TO["scor"] & (TO["opened"].dt.normalize() >= pd.Timestamp("2026-08-09")) & (TO["opened"].dt.normalize() <= pd.Timestamp("2026-09-06")), "first"),
        ("21-D window, issue in the PC's top 3", TO, TO["scor"] & (TO["opened"].dt.normalize() >= pd.Timestamp("2026-08-09")) & (TO["opened"].dt.normalize() <= pd.Timestamp("2026-09-06")), "top3"),
        ("21-P: gap day to day 6 of each week, list names the ticket's issue (first choice)", TO, TO["scor"], "first"),
        ("21-P window, issue in the PC's top 3", TO, TO["scor"], "top3"),
        ("21-R (new): day 1 to day 7 after the gap day, issue in the PC's top 3", TN, TN["scor"], "top3")]:
    bm = np.asarray(base_mask)
    c = (caught_named_first(T, 1.0) if rule == "first" else caught_top3(T, 1.0)) & bm
    h = hrs(T)
    rows.append({"definition": label, "tickets_in_base": int(bm.sum()), "hours_in_base": float(h[bm].sum()), "predicted_1pct_list": int(c.sum()), "pct_of_base": 100 * c.sum() / bm.sum(), "hours_predicted": float(h[c].sum())})
pd.DataFrame(rows).to_csv(OUT / "reconcile_1pct_bridge.csv", index=False)

d_old_all = int(len(TO))
base_rows = [
    ("all tickets of the 8 issues opened gap day to day 6 (W32-W36, any PC)", d_old_all),
    ("of them, the PC was scored on that Saturday (21-P base)", int(TO["scor"].sum())),
    ("of them, opened 9 Aug-6 Sep (21-D base)", int(len(T21D))),
    ("tickets opened day 1-7 after a Saturday, 9 Aug-11 Sep, any PC", int(len(TN))),
    ("of them, the PC was scored on that Saturday (21-R base)", int(TN["scor"].sum())),
]
pd.DataFrame(base_rows, columns=["base", "tickets"]).to_csv(OUT / "reconcile_bases.csv", index=False)
log("part 1 done")

# ------------------------------------------------------------------------------------------------ part 2.1 naming
base = TN[TN["scor"]].reset_index(drop=True)
Hb = hrs(base)
name_rows = []


def naming_row(label, mask, h3, h1, r3=None, r1=None):
    n = int(mask.sum())
    a, b = h3 & mask, h1 & mask
    row = {"group": label, "tickets": n, "hours": float(Hb[mask].sum()), "top3_tickets": float(a.sum()), "top3_pct": 100 * a.sum() / n if n else np.nan, "top3_hours": float(Hb[a].sum()),
           "first_tickets": float(b.sum()), "first_pct": 100 * b.sum() / n if n else np.nan, "first_hours": float(Hb[b].sum())}
    if r3 is None:
        lo, hi = ci(np.where(sc, 0, 0)[:0]) if False else (np.nan, np.nan)
    return row


def full_vec(v):
    """expand a vector over base tickets to the TN length (0 for unscorable) for the bootstrap"""
    out = np.zeros(len(TN)); out[TN["scor"].to_numpy()] = v; return out


first_issue = base["first"].to_numpy()
for meth, h3, h1 in [("direct", base["hit3_direct"].to_numpy(), base["hit1_direct"].to_numpy()), ("mixed", base["hit3_mixed"].to_numpy(), base["hit1_mixed"].to_numpy()),
                     ("rule b (the PC's last 3 issues)", base["hit3_ruleb"].to_numpy(), base["hit1_ruleb"].to_numpy()), ("rule a (the 3 most common issues)", base["hit3_rulea"].to_numpy(), base["hit1_rulea"].to_numpy())]:
    allm = np.ones(len(base), bool)
    for lab, m in [("all", allm), ("outside Slow", first_issue != 0)] + [(S.ISSUES[i], first_issue == i) for i in range(K)]:
        r = naming_row(lab, m, h3, h1)
        r["method"] = meth
        if meth in ("direct", "mixed") and lab == "all":
            r["top3_lo"], r["top3_hi"] = ci(full_vec(h3)); r["first_lo"], r["first_hi"] = ci(full_vec(h1))
        name_rows.append(r)
for lab, m in [("all", np.ones(len(base), bool)), ("outside Slow", first_issue != 0)] + [(S.ISSUES[i], first_issue == i) for i in range(K)]:
    r3, r1 = base["rand3"].to_numpy(), base["rand1"].to_numpy()
    n = int(m.sum())
    name_rows.append({"method": "random 3 issues", "group": lab, "tickets": n, "hours": float(Hb[m].sum()), "top3_tickets": float(r3[m].sum()), "top3_pct": 100 * r3[m].sum() / n, "top3_hours": float((r3 * Hb)[m].sum()),
                      "first_tickets": float(r1[m].sum()), "first_pct": 100 * r1[m].sum() / n, "first_hours": float((r1 * Hb)[m].sum())})
pd.DataFrame(name_rows).to_csv(OUT / "naming.csv", index=False)
log("naming done")

# ------------------------------------------------------------------------------------------------ part 2.2 lists
mean_scored = float(NSC.mean())
rand3_all, rand3_h = float(base["rand3"].sum()), float((base["rand3"].to_numpy() * Hb).sum())


def pred_mask(model, share):
    return caught_top3(TN, share, model)


def list_row(model, share):
    m = pred_mask(model, share)
    h = hrs(TN)
    d = TN["d"].to_numpy()
    n = int(m.sum())
    rand = share / 100.0 * rand3_all
    lo, hi = ci(m.astype(float)); hlo, hhi = ci(m * h)
    return {"model": model, "pct_pcs": share, "alerts_a_week": share / 100.0 * mean_scored, "tickets_predicted": n, "tickets_lo": lo, "tickets_hi": hi, "pct_of_base": 100 * n / len(base),
            "hours_predicted": float(h[m].sum()), "hours_lo": hlo, "hours_hi": hhi, "pct_of_hours": 100 * h[m].sum() / Hb.sum(), "times_random": n / rand if rand else np.nan,
            "median_days_warning": float(np.median(d[m])) if n else np.nan, "share_3_to_6_days": float(100 * ((d[m] >= 3) & (d[m] <= 6)).mean()) if n else np.nan}


list_rows = [list_row(mo, sh) for mo in ("direct", "mixed") for sh in SHARES]
for sh in SHARES:
    list_rows.append({"model": "random", "pct_pcs": sh, "alerts_a_week": sh / 100.0 * mean_scored, "tickets_predicted": sh / 100.0 * rand3_all, "pct_of_base": sh / 100.0 * rand3_all / len(base) * 100, "hours_predicted": sh / 100.0 * rand3_h,
                      "pct_of_hours": sh / 100.0 * rand3_h / Hb.sum() * 100, "times_random": 1.0})
pd.DataFrame(list_rows).to_csv(OUT / "lists.csv", index=False)

by = []
for mo in ("direct", "mixed"):
    m = pred_mask(mo, 1.0)
    h = hrs(TN)
    fi = TN["first"].to_numpy()
    for i in range(K):
        sel = sc & (fi == i)
        by.append({"model": mo, "issue": S.ISSUES[i], "base_tickets": int(sel.sum()), "base_hours": float(h[sel].sum()), "predicted": int((m & sel).sum()), "pct_of_base": 100 * (m & sel).sum() / max(sel.sum(), 1),
                   "hours_predicted": float(h[m & sel].sum())})
pd.DataFrame(by).to_csv(OUT / "lists_by_issue_1pct.csv", index=False)
log("lists done")

# ------------------------------------------------------------------------------------------------ part 2.3 simple-rule lists
rule_rows = []
h = hrs(TN)
top3d = TN["hit3_direct"].to_numpy()
for sh in SHARES:
    for nm, label in (("a", "most tickets in the last 90 days"), ("b", "lowest free disk share")):
        on = onlist(TN, None, sh, nm)
        rule_rows.append({"list": label, "pct_pcs": sh, "tickets_on_list": int(on.sum()), "hours_on_list": float(h[on].sum()), "pct_of_base": 100 * on.sum() / len(base),
                          "predicted_with_model_top3": int((on & top3d).sum()), "hours_with_model_top3": float(h[on & top3d].sum())})
    on = pred_mask("direct", sh)
    ond = onlist(TN, "direct", sh)
    rule_rows.append({"list": "direct model", "pct_pcs": sh, "tickets_on_list": int(ond.sum()), "hours_on_list": float(h[ond].sum()), "pct_of_base": 100 * ond.sum() / len(base), "predicted_with_model_top3": int(on.sum()), "hours_with_model_top3": float(h[on].sum())})
    rule_rows.append({"list": "random", "pct_pcs": sh, "tickets_on_list": sh / 100 * len(base), "hours_on_list": sh / 100 * Hb.sum(), "pct_of_base": sh, "predicted_with_model_top3": sh / 100 * int(top3d.sum()),
                      "hours_with_model_top3": sh / 100 * float(h[top3d].sum())})
pd.DataFrame(rule_rows).to_csv(OUT / "rule_lists.csv", index=False)
log("rule lists done")

# ------------------------------------------------------------------------------------------------ part 2.4 direct against mixed, paired
cmp_rows = []


def paired(label, vd, vm, unit):
    d = np.asarray(vd, float) - np.asarray(vm, float)
    lo, hi = ci(d)
    cmp_rows.append({"measure": label, "unit": unit, "direct": float(np.sum(vd)), "mixed": float(np.sum(vm)), "difference": float(d.sum()), "diff_lo": lo, "diff_hi": hi})


for lab, k in (("right issue in top 3", "hit3"), ("right issue first", "hit1")):
    for unit, mult in (("tickets", 1.0), ("hours", h)):
        paired(lab, TN[f"{k}_direct"].to_numpy() * sc * mult, TN[f"{k}_mixed"].to_numpy() * sc * mult, unit)
for sh in SHARES:
    for unit, mult in (("tickets", 1.0), ("hours", h)):
        paired(f"predicted, {sh:g}% list", pred_mask("direct", sh) * mult, pred_mask("mixed", sh) * mult, unit)
for sh in SHARES:
    for nm, label in (("a", "most tickets in the last 90 days"), ("b", "lowest free disk share")):
        on = onlist(TN, None, sh, nm)
        for unit, mult in (("tickets", 1.0), ("hours", h)):
            paired(f"{sh:g}% list: model top 3 vs rule '{label}' (rule list, model naming)", pred_mask("direct", sh) * mult, (on & top3d) * mult, unit)
pd.DataFrame(cmp_rows).to_csv(OUT / "direct_vs_mixed.csv", index=False)
log("paired done")

# ------------------------------------------------------------------------------------------------ part 2.6 per year
wk = len(set(TN["opened"].dt.normalize())) / 7.0
yr = []
for sh in (0.25, 1.0, 5.0):
    m = pred_mask("direct", sh)
    yr.append({"pct_pcs": sh, "days_covered": int(len(set(TN['opened'].dt.normalize()))), "weeks_covered": wk, "tickets_predicted_validation": int(m.sum()), "hours_validation": float(h[m].sum()),
               "tickets_per_year_52_weeks": m.sum() / wk * 52, "hours_per_year_52_weeks": h[m].sum() / wk * 52})
pd.DataFrame(yr).to_csv(OUT / "per_year.csv", index=False)

# ------------------------------------------------------------------------------------------------ part 2.5 end to end (B3 fix and team)
log("fix and team (B3)")
kgt = pd.read_parquet(BC.KG_TICKETS, columns=["tk", "pc", "assignment_group"])
asg = pd.read_parquet(BC.KG_ASSIGN, columns=["tk", "fixtype"])
fix_of, grp_of = dict(zip(asg["tk"], asg["fixtype"])), dict(zip(kgt["tk"], kgt["assignment_group"]))
reg = BC.registry(np.unique(np.concatenate([np.concatenate([W.keys for W in WEEKS]), kgt["pc"].unique()])))["model"]
fb = BC.FixBuilder(reg.where(reg != "(no model recorded)", None))
team_ix = {t: i for i, t in enumerate(fb.teams)}
TN["rec_fix"] = [int(fix_of[k]) if k in fix_of and not pd.isna(fix_of[k]) else -1 for k in TN["tk"]]
TN["rec_team"] = [team_ix.get(grp_of.get(k), -1) for k in TN["tk"]]
sel = sc & TN["hit3_direct"].to_numpy()
top = {m: {t: np.full((len(TN), 3), -1) for t in ("fix", "team")} for m in ("B1", "B2", "B3")}
mm = reg.reindex(TN["pc"]).to_numpy()
for (wi, iss), g in TN[sel].groupby(["wi", "matched_direct"]):
    s = SATS[int(wi)]
    for target in ("fix", "team"):
        B2, B3 = fb.scores(target, s, g["pc"].to_numpy(), int(iss), np.array([x if x != "(no model recorded)" else None for x in mm[g.index]], dtype=object))
        col = "fix" if target == "fix" else "team"
        past = fb.t[(fb.t["resolved"] < s) & fb.t[f"t{int(iss)}"].astype(bool) & (fb.t[col] >= 0)]
        base1 = np.bincount(past[col].to_numpy(), minlength=fb.n[target]).astype(float)
        B1 = np.tile(base1 + 1e-9 * np.arange(fb.n[target])[::-1], (len(g), 1))
        for nm, M in (("B1", B1), ("B2", B2), ("B3", B3)):
            top[nm][target][g.index.to_numpy()] = np.argsort(-M, axis=1, kind="stable")[:, :3]
e2e = []
for nm in ("B1", "B2", "B3"):
    okf = (TN["rec_fix"].to_numpy()[:, None] == top[nm]["fix"]).any(1) & (TN["rec_fix"].to_numpy() >= 0)
    okt = (TN["rec_team"].to_numpy()[:, None] == top[nm]["team"]).any(1) & (TN["rec_team"].to_numpy() >= 0)
    for sh in SHARES:
        pm = pred_mask("direct", sh)
        for tgt, ok, known in (("fix", okf, TN["rec_fix"].to_numpy() >= 0), ("team", okt, TN["rec_team"].to_numpy() >= 0)):
            c = pm & ok
            e2e.append({"method": nm, "pct_pcs": sh, "target": tgt, "base_tickets": len(base), "predicted": int(pm.sum()), "predicted_with_known_label": int((pm & known).sum()), "right_issue_and_label": int(c.sum()),
                        "pct_of_base": 100 * c.sum() / len(base), "pct_of_predicted_with_label": 100 * c.sum() / max((pm & known).sum(), 1), "hours": float(h[c].sum()),
                        "lo": ci(c.astype(float))[0], "hi": ci(c.astype(float))[1]})
pd.DataFrame(e2e).to_csv(OUT / "end_to_end.csv", index=False)
# given the right issue (all scorable tickets with the issue in the top 3): label in top 3
giv = []
for nm in ("B1", "B2", "B3"):
    for tgt, key in (("fix", "rec_fix"), ("team", "rec_team")):
        rec = TN[key].to_numpy()
        ok = (rec[:, None] == top[nm][tgt]).any(1) & (rec >= 0)
        known = sel & (rec >= 0)
        first = (rec == top[nm][tgt][:, 0]) & (rec >= 0)
        giv.append({"method": nm, "target": tgt, "tickets_issue_in_top3_with_label": int(known.sum()), "label_in_top3": int((ok & sel).sum()), "pct": 100 * (ok & sel).sum() / max(known.sum(), 1),
                    "label_first": int((first & sel).sum()), "pct_first": 100 * (first & sel).sum() / max(known.sum(), 1)})
pd.DataFrame(giv).to_csv(OUT / "label_given_issue.csv", index=False)
log("end to end done")

# ------------------------------------------------------------------------------------------------ part 2.8 calibration
cal = []
for mo in ("direct", "mixed"):
    for iss in range(K):
        p_all, y_all = [], []
        for i, W in enumerate(WEEKS):
            y = np.zeros(W.n, bool)
            m = ((TN["wi"] == i) & TN["scor"] & TN[f"t{iss}"].astype(bool)).to_numpy()
            y[TN.loc[m, "row"].to_numpy()] = True
            ok = ~W.O[:, iss]
            p_all.append(W.model[mo]["C"][ok, iss]); y_all.append(y[ok])
        p, y = np.concatenate(p_all), np.concatenate(y_all)
        o = np.argsort(p, kind="mergesort")
        top10 = o[int(0.9 * len(p)):]
        cal.append({"model": mo, "issue": S.ISSUES[iss], "pc_weeks": len(p), "pc_weeks_with_ticket": int(y.sum()), "top_decile_rows": len(top10), "top_decile_mean_chance": float(p[top10].mean()),
                    "top_decile_observed_rate": float(y[top10].mean()), "top_decile_tickets": int(y[top10].sum()), "share_of_issue_tickets_in_top_decile": float(y[top10].sum() / max(y.sum(), 1)),
                    "rows_with_chance_100pct": int((p >= 0.9999).sum()), "tickets_among_100pct_rows": int(y[p >= 0.9999].sum()), "mean_chance_all_rows": float(p.mean()), "observed_rate_all_rows": float(y.mean())})
pd.DataFrame(cal).to_csv(OUT / "calibration_top_decile.csv", index=False)
log("calibration done")

# ------------------------------------------------------------------------------------------------ part 2.7 figure data rewritten under the definition
sup = FIG / "superseded_21P"
sup.mkdir(exist_ok=True)
for n in ("gain_curve", "warning_days", "missed_tickets", "baselines"):
    if (FIG / f"{n}.csv").exists() and not (sup / f"{n}.csv").exists():
        shutil.copy2(FIG / f"{n}.csv", sup / f"{n}.csv")
wi = TN["wi"].to_numpy()
tot_t, tot_h = len(base), float(Hb.sum())
rows = []
for mo in ("direct", "mixed"):
    rk = TN[f"rk_{mo}"].to_numpy()
    for sh in GRID:
        c = sc & (rk < nl(sh)[wi]) & TN[f"hit3_{mo}"].to_numpy()
        rows.append({"method": mo, "pct_pcs_alerted": sh, "pcs_alerted": int(nl(sh).sum()), "tickets_predicted": int(c.sum()), "pct_tickets_predicted": 100 * c.sum() / tot_t, "hours_predicted": float(h[c].sum()), "pct_hours_predicted": 100 * h[c].sum() / tot_h})
for sh in GRID:
    rows.append({"method": "random", "pct_pcs_alerted": sh, "pcs_alerted": int(nl(sh).sum()), "tickets_predicted": sh / 100 * rand3_all, "pct_tickets_predicted": 100 * sh / 100 * rand3_all / tot_t, "hours_predicted": sh / 100 * rand3_h, "pct_hours_predicted": 100 * sh / 100 * rand3_h / tot_h})
pd.DataFrame(rows).to_csv(FIG / "gain_curve.csv", index=False)
rows = []
for mo in ("direct", "mixed"):
    for sh in (1.0, 5.0):
        c = pred_mask(mo, sh)
        for d in range(1, 8):
            rows.append({"method": mo, "pct_pcs_alerted": sh, "days_of_warning": d, "tickets_predicted": int((c & (TN["d"].to_numpy() == d)).sum()), "hours_predicted": float(h[c & (TN["d"].to_numpy() == d)].sum())})
pd.DataFrame(rows).to_csv(FIG / "warning_days.csv", index=False)
rows = []
for mo in ("direct", "mixed"):
    for sh in (1.0, 5.0):
        on = onlist(TN, mo, sh)
        st = [("1 all tickets of the 8 issues (day 1-7 after the Saturday)", np.ones(len(TN), bool)), ("2 scorable: the PC was scored that Saturday (the base)", sc), ("3 the PC is on the list", on),
              ("4 predicted: on the list and the issue is in the PC's top 3", on & TN[f"hit3_{mo}"].to_numpy()), ("5 of those, the issue is the first choice", on & TN[f"hit1_{mo}"].to_numpy()),
              ("(reference) scorable and the issue is in the top 3, any list", sc & TN[f"hit3_{mo}"].to_numpy())]
        for nme, m in st:
            rows.append({"method": mo, "pct_pcs_alerted": sh, "stage": nme, "tickets": int(m.sum()), "pct_of_all_tickets": 100 * m.sum() / len(TN), "hours": float(h[m].sum()), "pct_of_all_hours": 100 * h[m].sum() / h.sum()})
pd.DataFrame(rows).to_csv(FIG / "missed_tickets.csv", index=False)
rl = pd.read_csv(OUT / "rule_lists.csv")
rl2 = rl.rename(columns={"list": "method", "pct_pcs": "pct_pcs_alerted"})
rl2["pcs_alerted"] = rl2["pct_pcs_alerted"].map({sh: int(nl(sh).sum()) for sh in SHARES})
rl2["pct_tickets_on_list"] = rl2["pct_of_base"]
rl2["pct_hours_on_list"] = 100 * rl2["hours_on_list"] / tot_h
rl2["tickets_right_issue"] = rl2["predicted_with_model_top3"]
rl2["hours_right_issue"] = rl2["hours_with_model_top3"]
rl2[["method", "pct_pcs_alerted", "pcs_alerted", "tickets_on_list", "hours_on_list", "pct_tickets_on_list", "pct_hours_on_list", "tickets_right_issue", "hours_right_issue"]].to_csv(FIG / "baselines.csv", index=False)
json.dump({"base_tickets": tot_t, "base_hours": tot_h, "all_tickets_new": int(len(TN)), "weeks_covered": wk, "scored_pcs_by_week": NSC.tolist()}, open(OUT / "totals.json", "w"))
log("done")

# list outcomes of the 5% list for the dashboard (list position and numbers only: no PC key, no ticket number)
lo = TN[sc & (TN["rk_direct"] < nl(5.0)[wi])]
pd.DataFrame({"week": 32 + lo["wi"].to_numpy(), "list_position": lo["rk_direct"].to_numpy() + 1, "day_after_saturday": lo["d"].to_numpy(), "hours": lo["hours"].to_numpy(), "issue_in_top3": lo["hit3_direct"].to_numpy(),
              "issue_first": lo["hit1_direct"].to_numpy(), "matched_issue": lo["matched_direct"].to_numpy(), "first_issue": lo["first"].to_numpy()}).to_csv(OUT / "list_outcomes.csv", index=False)
log("list outcomes written")

# tickets by day after the list Saturday (old window: day 0-6 including the list day; new window: day 1-7)
rows = []
for nm_, T_ in (("21-P window (day 0-6)", TO), ("21-R window (day 1-7)", TN)):
    for d_, g_ in T_[T_["scor"]].groupby("d"):
        rows.append({"window": nm_, "day_after_saturday": int(d_), "scorable_tickets": len(g_), "hours": float(np.nan_to_num(g_["hours"].to_numpy(float)).sum())})
pd.DataFrame(rows).to_csv(OUT / "base_by_day.csv", index=False)
log("base by day written")
