"""Step 21-P part 2: figure data from VALIDATION ONLY (Saturdays W32-W36), from predictions already saved on disk. One process, no training, no re-scoring.

Run (from the project folder):  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/PARALLEL_V1_scripts/figures_val.py

Reads (saved): results/direct_daily_v1/recommended/validation_scores.parquet (direct A4, weekly rows = Saturdays), results/mixed_v2/saturday/scores_mixed_v2_F3.parquet (mixed F3),
results/direct_daily_v1/eligible/universe.parquet, the ticket population P (ticket flags, opened, hours), one telemetry column (disk) for the baseline. Writes aggregates only to reports/figures_data/val/.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from ew.dashboard import build_cache as BC
from ew.dashboard import settings as S

OUT = S.REP / "figures_data" / "val"
K = S.K
SATS = S.SATURDAYS
SHARES_REF = [0.1, 0.25, 1.0, 5.0]
t0 = time.time()


def log(m):
    print(f"[{time.time() - t0:5.0f} s] {m}", flush=True)


def free():
    return shutil.disk_usage(S.ROOT).free / 1e9


assert free() >= 5.0, f"free disk {free():.1f} GB under 5 GB"
OUT.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------------------------- inputs
uni = pd.read_parquet(BC.UNIVERSE)["pc_key"].to_numpy()
pos_of = pd.Series(np.arange(len(uni)), index=uni)
P, order = BC.load_population()
forever = set(json.loads(BC.FOREVER.read_text()))
tt = P[P["any_target"]].copy()
FL = tt[[f"t{i}" for i in range(K)]].to_numpy(bool)
tt["hours"] = tt["res_hours"].astype(float)
log(f"tickets of the 8 issues in P: {len(tt):,}")


def direct_scores(s):
    d = pq.read_table(BC.SCORES, columns=["pc_key", "day"] + [f"p7d_issue{i}" for i in range(K)], filters=[("day", "==", s)]).to_pandas()
    return d["pc_key"].to_numpy(), d[[f"p7d_issue{i}" for i in range(K)]].to_numpy(np.float64)


MIX = S.RES / "mixed_v2" / "saturday" / "scores_mixed_v2_F3.parquet"


def mixed_scores(s, keys):
    ad = int((s - S.TRAIN_FIRST).days)
    d = pq.read_table(MIX, columns=["pos", "ad"] + [f"cal_{i}" for i in range(K)], filters=[("ad", "==", ad)]).to_pandas()
    k = uni[d["pos"].to_numpy()]
    ix = pd.Series(np.arange(len(k)), index=k).reindex(keys).to_numpy()
    assert not np.isnan(ix).any(), "mixed F3 does not cover the PCs of the direct Saturday"
    return d[[f"cal_{i}" for i in range(K)]].to_numpy(np.float64)[ix.astype(int)], len(k)


# ----------------------------------------------------------------------------------------------- the disk baseline input: last reading of disk_pct in the 7 days before the Saturday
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
        log(f"disk reading {s.date()}: {len(df):,} PCs with a reading in the 7 days before")
    return out


# ----------------------------------------------------------------------------------------------- per Saturday: ranks, named issue, ticket facts
class Week:
    pass


def prepare(s, C, keys, n_all):
    W = Week()
    W.s, W.keys, W.n = s, keys, len(keys)
    W.pos = pos_of.reindex(keys).to_numpy()
    O = BC.open_matrix(P, forever, s, keys)
    M = np.where(O, -np.inf, C)
    W.C, W.O = C, O
    W.key = M.max(1)
    W.named = M.argmax(1)
    t3 = np.argsort(-M, axis=1, kind="stable")[:, :3]
    W.in3 = np.zeros((W.n, K), bool)
    np.put_along_axis(W.in3, t3, True, axis=1)
    o = np.lexsort((W.pos, -W.key))                         # score high first, ties by the order of the PC universe
    W.rank = np.empty(W.n, int)
    W.rank[o] = np.arange(W.n)
    tw = tt[tt["sat"] == s]
    W.t_all = tw
    ridx = pd.Series(np.arange(W.n), index=keys).reindex(tw["pc"]).to_numpy()
    W.scor = ~np.isnan(ridx)
    r = np.where(W.scor, ridx, 0).astype(int)
    fl = tw[[f"t{i}" for i in range(K)]].to_numpy(bool)
    W.r, W.fl = r, fl
    W.hours = np.nan_to_num(tw["hours"].to_numpy(float))
    W.days = np.clip(np.floor((tw["opened"] - s).dt.total_seconds().to_numpy() / 86400), 0, 7).astype(int)
    W.named_ok = W.scor & fl[np.arange(len(tw)), W.named[r]]
    W.top3_ok = W.scor & (fl & W.in3[r]).any(1)
    W.rk = W.rank[r]
    W.study = ((tw["day"] >= S.STUDY_FIRST) & (tw["day"] <= S.STUDY_LAST)).to_numpy()
    # row labels for calibration: the PC had a ticket of the issue in the window
    Y = np.zeros((W.n, K), bool)
    for i in range(K):
        Y[r[W.scor & fl[:, i]], i] = True
    W.Y = Y
    return W


def nlist(W, share):
    return int(round(share / 100.0 * W.n))


def cat(ws, f):
    return np.concatenate([f(w) for w in ws])


# ----------------------------------------------------------------------------------------------- run
log(f"free disk {free():.1f} GB")
weeks = {"direct": [], "mixed": []}
for s in SATS:
    keys, C = direct_scores(s)
    weeks["direct"].append(prepare(s, C, keys, len(keys)))
    Cm, nm = mixed_scores(s, keys)
    weeks["mixed"].append(prepare(s, Cm, keys, nm))
    log(f"{s.date()}: {len(keys):,} scored PCs; tickets {len(weeks['direct'][-1].t_all)}, scorable {int(weeks['direct'][-1].scor.sum())}")
D, Mx = weeks["direct"], weeks["mixed"]

# --- reproduction check (before anything is written)
chk = {}
for name, ws in weeks.items():
    sc = int(cat(ws, lambda w: w.scor).sum())
    chk[name] = {"tickets_all_windows": int(cat(ws, lambda w: np.ones(len(w.t_all), bool)).sum()), "scorable_full_window": sc,
                 "top3_full_window": int(cat(ws, lambda w: w.top3_ok).sum())}
    stud = cat(ws, lambda w: w.scor & w.study)
    chk[name]["scorable_study_window"] = int(stud.sum())
    for sh in (0.25, 1.0, 5.0):
        c = cat(ws, lambda w: w.named_ok & w.study & (w.rk < nlist(w, sh)))
        chk[name][f"caught_study_{sh}"] = int(c.sum())
        c2 = cat(ws, lambda w: w.named_ok & (w.rk < nlist(w, sh)))
        chk[name][f"caught_full_{sh}"] = int(c2.sum())
saved = pd.read_parquet(S.CACHE / "saturdays.parquet")
chk["dashboard_cache"] = {"naming_tickets": int(saved["naming_tickets"].sum()), "naming_top3": int(saved["naming_top3"].sum()), "study_tickets": int(saved["study_tickets"].sum()),
                          "caught_W_1pct": int(saved["caught_W"].sum()), "caught_5pct": int(saved["caught_5"].sum())}
log("reproduction check: " + json.dumps(chk))
(S.ROOT / "docs" / "build_log" / "PARALLEL_V1_scripts" / "check_reproduction.json").write_text(json.dumps(chk, indent=1))

# --- gain curve
grid = [round(x, 1) for x in np.arange(0.1, 10.0 + 1e-9, 0.1)] + [float(x) for x in range(11, 101)]
tot_t = int(cat(D, lambda w: w.scor).sum())
tot_h = float(cat(D, lambda w: np.where(w.scor, w.hours, 0)).sum())
rand_t = float(cat(D, lambda w: np.where(w.scor, w.fl.sum(1) / K, 0)).sum())
rand_h = float(cat(D, lambda w: np.where(w.scor, w.hours * w.fl.sum(1) / K, 0)).sum())
rows = []
for name, ws in (("direct", D), ("mixed", Mx)):
    rk, ok, hh, nl_by = cat(ws, lambda w: w.rk), cat(ws, lambda w: w.named_ok), cat(ws, lambda w: w.hours), None
    sat_i = cat(ws, lambda w: np.full(len(w.t_all), SATS.index(w.s)))
    for sh in grid:
        nl = np.array([nlist(w, sh) for w in ws])[sat_i.astype(int)]
        c = ok & (rk < nl)
        rows.append({"method": name, "pct_pcs_alerted": sh, "pcs_alerted": int(sum(nlist(w, sh) for w in ws)), "tickets_predicted": int(c.sum()), "pct_tickets_predicted": 100 * c.sum() / tot_t,
                     "hours_predicted": float(hh[c].sum()), "pct_hours_predicted": 100 * hh[c].sum() / tot_h})
for sh in grid:
    rows.append({"method": "random", "pct_pcs_alerted": sh, "pcs_alerted": int(sum(nlist(w, sh) for w in D)), "tickets_predicted": sh / 100 * rand_t, "pct_tickets_predicted": 100 * sh / 100 * rand_t / tot_t,
                 "hours_predicted": sh / 100 * rand_h, "pct_hours_predicted": 100 * sh / 100 * rand_h / tot_h})
pd.DataFrame(rows).to_csv(OUT / "gain_curve.csv", index=False)
log("gain_curve.csv")

# --- warning days
rows = []
for name, ws in (("direct", D), ("mixed", Mx)):
    for sh in (1.0, 5.0):
        c = cat(ws, lambda w: w.named_ok & (w.rk < nlist(w, sh)))
        dy, hh = cat(ws, lambda w: w.days), cat(ws, lambda w: w.hours)
        for d in range(8):
            m = c & (dy == d)
            rows.append({"method": name, "pct_pcs_alerted": sh, "days_of_warning": d, "tickets_predicted": int(m.sum()), "hours_predicted": float(hh[m].sum())})
pd.DataFrame(rows).to_csv(OUT / "warning_days.csv", index=False)
log("warning_days.csv")

# --- calibration
rows = []
for name, ws in (("direct", D), ("mixed", Mx)):
    Pm = np.concatenate([np.where(w.O, np.nan, w.C) for w in ws])
    Ym = np.concatenate([w.Y for w in ws])
    for label, cols in [("all issues (pooled)", list(range(K)))] + [(S.ISSUES[i], [i]) for i in range(K)]:
        p = Pm[:, cols].ravel()
        y = Ym[:, cols].ravel().astype(float)
        ok = ~np.isnan(p)
        p, y = p[ok], y[ok]
        o = np.argsort(p, kind="mergesort")
        b = np.minimum((np.arange(len(p)) * 10) // len(p), 9)
        for k in range(10):
            sel = o[b == k]
            rows.append({"method": name, "issue": label, "bin": k + 1, "pc_weeks": int(len(sel)), "chance_min": float(p[sel].min()), "chance_max": float(p[sel].max()), "mean_chance": float(p[sel].mean()),
                         "observed_ticket_rate": float(y[sel].mean()), "pc_weeks_with_ticket": int(y[sel].sum())})
pd.DataFrame(rows).to_csv(OUT / "calibration.csv", index=False)
log("calibration.csv")

# --- missed tickets (funnel)
rows = []
n_all = int(cat(D, lambda w: np.ones(len(w.t_all), bool)).sum())
h_all = float(cat(D, lambda w: np.nan_to_num(w.hours)).sum())
for name, ws in (("direct", D), ("mixed", Mx)):
    scor, hh, ok, top3, rk = cat(ws, lambda w: w.scor), cat(ws, lambda w: w.hours), cat(ws, lambda w: w.named_ok), cat(ws, lambda w: w.top3_ok), cat(ws, lambda w: w.rk)
    sat_i = cat(ws, lambda w: np.full(len(w.t_all), SATS.index(w.s))).astype(int)
    for sh in (1.0, 5.0):
        nl = np.array([nlist(w, sh) for w in ws])[sat_i]
        onl = scor & (rk < nl)
        stages = [("1 all tickets of the 8 issues", np.ones(len(scor), bool)), ("2 PC was scorable that Saturday", scor), ("3 PC is on the list", onl),
                  ("4 on the list and the right issue is in its top 3", onl & top3), ("5 predicted (the list names the right issue)", onl & ok),
                  ("(reference) scorable and the right issue in the top 3, whole fleet", scor & top3)]
        for st, m in stages:
            rows.append({"method": name, "pct_pcs_alerted": sh, "stage": st, "tickets": int(m.sum()), "pct_of_all_tickets": 100 * m.sum() / n_all, "hours": float(hh[m].sum()), "pct_of_all_hours": 100 * hh[m].sum() / h_all})
pd.DataFrame(rows).to_csv(OUT / "missed_tickets.csv", index=False)
log("missed_tickets.csv")

# --- baselines
all_keys = np.unique(np.concatenate([w.keys for w in D]))
disk = disk_used(all_keys)
rng = np.random.RandomState(0)
Pn = P[["pc", "opened"]]
rule_rank = {"a": [], "b": []}
for w in D:
    x = Pn[(Pn["opened"] >= w.s - pd.Timedelta(days=90)) & (Pn["opened"] < w.s)]
    cnt = x.groupby("pc").size().reindex(w.keys).fillna(0).to_numpy()
    tie = rng.permutation(w.n)
    o = np.lexsort((tie, -cnt))
    r = np.empty(w.n, int)
    r[o] = np.arange(w.n)
    rule_rank["a"].append(r)
    used = disk[w.s].reindex(w.keys).to_numpy()
    key = np.where(np.isnan(used), -np.inf, used)                  # highest used share = lowest free share; no reading goes last
    o = np.lexsort((tie, -key))
    r = np.empty(w.n, int)
    r[o] = np.arange(w.n)
    rule_rank["b"].append(r)
rows = []
for sh in [0.1, 0.25, 1.0, 5.0]:
    nl = [nlist(w, sh) for w in D]
    base = dict(pct_pcs_alerted=sh, pcs_alerted=int(sum(nl)))
    def tally(onl_list):
        m = np.concatenate([np.where(w.scor, onl_list[j][w.r] < nl[j], False) for j, w in enumerate(D)])
        hh = cat(D, lambda w: w.hours)
        return int(m.sum()), float(hh[m].sum())
    for tag, label in (("a", "(a) most tickets in the last 90 days"), ("b", "(b) lowest free disk share")):
        t, h = tally(rule_rank[tag])
        rows.append({"method": label, **base, "tickets_on_list": t, "hours_on_list": h, "pct_tickets_on_list": 100 * t / tot_t, "pct_hours_on_list": 100 * h / tot_h, "tickets_right_issue": np.nan, "hours_right_issue": np.nan})
    t, h = tally([w.rank for w in D])
    ok, hh = cat(D, lambda w: w.named_ok), cat(D, lambda w: w.hours)
    nlv = np.array(nl)[cat(D, lambda w: np.full(len(w.t_all), SATS.index(w.s))).astype(int)]
    cr = ok & (cat(D, lambda w: w.rk) < nlv)
    rows.append({"method": "direct model", **base, "tickets_on_list": t, "hours_on_list": h, "pct_tickets_on_list": 100 * t / tot_t, "pct_hours_on_list": 100 * h / tot_h, "tickets_right_issue": int(cr.sum()), "hours_right_issue": float(hh[cr].sum())})
    rows.append({"method": "(c) random", **base, "tickets_on_list": sh / 100 * tot_t, "hours_on_list": sh / 100 * tot_h, "pct_tickets_on_list": sh, "pct_hours_on_list": sh, "tickets_right_issue": sh / 100 * rand_t, "hours_right_issue": sh / 100 * rand_h})
pd.DataFrame(rows).to_csv(OUT / "baselines.csv", index=False)
log("baselines.csv")

json.dump({"scorable_tickets": tot_t, "scorable_hours": tot_h, "all_tickets": n_all, "all_hours": h_all}, open(S.ROOT / "docs" / "build_log" / "PARALLEL_V1_scripts" / "totals.json", "w"))
log(f"done; free disk {free():.1f} GB")
