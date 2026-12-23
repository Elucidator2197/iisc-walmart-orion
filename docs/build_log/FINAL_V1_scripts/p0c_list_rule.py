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
OUT = S.REP / "final_v1" / "part0_list_rule"
FIG = S.REP / "final_v1" / "part0_list_rule" / "tmp"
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



# ------------------------------------------------------------------------------------------------ PART 0(c): list rule on the whole-fleet validation lists
L3 = pd.read_csv(S.REP / "improve_v1" / "l3_allocation_by_issue.csv")
ISS = ["Slow", "Freezing", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Battery"]      # training order is `order`; the table is in issue-number order of the study
def shares_for(total):
    if total in (0.25, 1.0, 5.0):
        d = L3[L3["total_budget_pct"] == total].set_index("issue")["budget_pct_of_PCs"]
    else:                                                    # 0.1%: the 1% shares scaled by 0.1 (no yield table exists for 0.1%)
        d = L3[L3["total_budget_pct"] == 1.0].set_index("issue")["budget_pct_of_PCs"] * (total / 1.0)
    return np.array([float(d[i]) for i in ISS])

def issue_lists(W, total):
    """Per issue the top n_i PCs by calibrated chance of that issue (issue not open); union = one PC set."""
    sh = shares_for(total)
    inlist = np.zeros(W.n, bool)
    C = W.model["direct"]["C"]
    for ci_, name in enumerate(ISS):
        n_i = int(round(sh[ci_] / 100.0 * W.n))
        if n_i <= 0:
            continue
        ii = ci_          # issue index = position in the study order of issues (same as the columns of the scores)
        v = np.where(W.O[:, ii], -np.inf, C[:, ii])
        o = np.lexsort((W.pos, -v))[:n_i]
        inlist[o] = True
    return inlist

def predicted(T, listmask_by_week):
    """tickets predicted: PC on the list, the ticket's issue in the PC's top 3, day 1-7 (the 21-R definition)."""
    res = np.zeros(len(T), bool)
    for i, W in enumerate(WEEKS):
        m = ((T["wi"] == i) & T["scor"]).to_numpy()
        rr = T.loc[m, "row"].to_numpy()
        res[m] = listmask_by_week[i][rr] & T.loc[m, "hit3_direct"].to_numpy()
    return res

rows = []
for total in (0.1, 0.25, 1.0, 5.0):
    fleet = [(W.model["direct"]["rank"] < nl(total)[i]) for i, W in enumerate(WEEKS)]
    per = [issue_lists(W, total) for W in WEEKS]
    pf, pi = predicted(TN, fleet), predicted(TN, per)
    h = hrs(TN)
    d = pf.astype(float) - pi.astype(float)               # (i) minus (ii)
    lo, hi = ci(d)
    dn = pi.astype(float) - pf.astype(float)
    rows.append({"list_pct": total, "alerts_fleet_per_week": float(np.mean([m.sum() for m in fleet])), "alerts_per_issue_distinct_per_week": float(np.mean([m.sum() for m in per])),
                 "tickets_fleet_list_i": int(pf.sum()), "tickets_issue_lists_ii": int(pi.sum()), "diff_ii_minus_i": int(dn.sum()), "lo": ci(dn)[0], "hi": ci(dn)[1],
                 "hours_fleet_list_i": float(h[pf].sum()), "hours_issue_lists_ii": float(h[pi].sum())})
    log(f"{total}%: fleet list {pf.sum()}, per-issue shares {pi.sum()}, diff {dn.sum():+.0f} [{ci(dn)[0]:+.0f}, {ci(dn)[1]:+.0f}]")
R = pd.DataFrame(rows)
R.to_csv(OUT / "list_rule_comparison.csv", index=False)
r1 = R[R["list_pct"] == 1.0].iloc[0]
choice = "ii" if (r1["diff_ii_minus_i"] > 16 and r1["lo"] > 0) else "i"
json.dump({"choice": choice, "diff_at_1pct": float(r1["diff_ii_minus_i"]), "lo": float(r1["lo"]), "hi": float(r1["hi"]), "rule": "use (ii) only if it beats (i) at 1% by more than 16 tickets AND its interval excludes 0"}, open(OUT / "list_rule_choice.json", "w"))
log(f"CHOICE: {choice}")
print(R.to_string())
