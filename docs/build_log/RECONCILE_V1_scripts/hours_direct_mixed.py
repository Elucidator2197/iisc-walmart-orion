"""Step 21-S2 item 5: hours of tickets predicted on the 1% and 5% lists, direct A4 against mixed F3, from the SAVED whole-fleet validation scores (W32-W36). No training, no re-scoring.
Same definition and same bootstrap as reconcile.py (21-R): a ticket is predicted when its PC was on that Saturday's list, one of its issues was in the PC's top 3, and it opened on day 1 to 7 after the Saturday
(cut at 11 Sep); intervals: 95%, 1,000 resamples of PCs (Poisson(1) weights, seed 7), paired. Hours = resolved minus opened; a ticket without a resolved time counts as a ticket and has no hours.

Run (project folder):  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/RECONCILE_V1_scripts/hours_direct_mixed.py
Writes reports/reconcile_v1/hours_direct_vs_mixed.csv
"""
from __future__ import annotations

import json
import shutil

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from ew.dashboard import build_cache as BC
from ew.dashboard import settings as S

K, SATS = S.K, S.SATURDAYS
OUT = S.REP / "reconcile_v1"
CUT = pd.Timestamp("2026-09-12")                        # first day of the test block: never read
SHARES = [1.0, 5.0]
assert shutil.disk_usage(S.ROOT).free / 1e9 >= 14.0, "free disk under 14 GB"

uni = pd.read_parquet(BC.UNIVERSE)["pc_key"].to_numpy()
pos_of = pd.Series(np.arange(len(uni)), index=uni)
P, order = BC.load_population()
forever = set(json.loads(BC.FOREVER.read_text()))
tt = P[P["any_target"]].copy().reset_index(drop=True)
FL = tt[[f"t{i}" for i in range(K)]].to_numpy(bool)
tt["hours"] = tt["res_hours"].astype(float)
MIX = S.RES / "mixed_v2" / "saturday" / "scores_mixed_v2_F3.parquet"


class Wk:
    pass


def make_week(s):
    d = pq.read_table(BC.SCORES, columns=["pc_key", "day"] + [f"p7d_issue{i}" for i in range(K)], filters=[("day", "==", s)]).to_pandas()
    keys, C = d["pc_key"].to_numpy(), d[[f"p7d_issue{i}" for i in range(K)]].to_numpy(np.float64)
    W = Wk()
    W.s, W.keys, W.n = s, keys, len(keys)
    W.pos = pos_of.reindex(keys).to_numpy()
    W.O = BC.open_matrix(P, forever, s, keys)
    m = pq.read_table(MIX, columns=["pos", "ad"] + [f"cal_{i}" for i in range(K)], filters=[("ad", "==", int((s - S.TRAIN_FIRST).days))]).to_pandas()
    ix = pd.Series(np.arange(len(m)), index=uni[m["pos"].to_numpy()]).reindex(keys).to_numpy()
    assert not np.isnan(ix).any()
    Cmix = m[[f"cal_{i}" for i in range(K)]].to_numpy(np.float64)[ix.astype(int)]
    W.model = {}
    for name, Cm in (("direct", C), ("mixed", Cmix)):
        M = np.where(W.O, -np.inf, Cm)
        o = np.lexsort((W.pos, -M.max(1)))
        rank = np.empty(W.n, int)
        rank[o] = np.arange(W.n)
        W.model[name] = dict(rank=rank, top3=np.argsort(-M, axis=1, kind="stable")[:, :3])
    return W


WEEKS = [make_week(s) for s in SATS]
NSC = np.array([W.n for W in WEEKS])

# tickets opened day 1-7 after a Saturday (the 21-R base), with the PC's row in that week's scores
day = tt["opened"].dt.normalize()
sat = (day - pd.Timedelta(days=1)) - pd.to_timedelta(((day - pd.Timedelta(days=1)).dt.weekday - 5) % 7, unit="D")
keep = sat.isin(SATS) & (tt["opened"] < CUT)
T = tt[keep].copy()
T["s"] = sat[keep]
T["wi"] = T["s"].map({x: i for i, x in enumerate(SATS)}).astype(int)
row = np.full(len(T), -1)
for i, W in enumerate(WEEKS):
    m = (T["wi"] == i).to_numpy()
    row[m] = pd.Series(np.arange(W.n), index=W.keys).reindex(T.loc[m, "pc"]).fillna(-1).to_numpy().astype(int)
T["row"] = row
T = T.reset_index(drop=True)
scor = T["row"].to_numpy() >= 0
Fl = T[[f"t{i}" for i in range(K)]].to_numpy(bool)
for name in ("direct", "mixed"):
    rk, hit3 = np.full(len(T), -1), np.zeros(len(T), bool)
    for i, W in enumerate(WEEKS):
        m = ((T["wi"] == i) & scor).to_numpy()
        rr = T.loc[m, "row"].to_numpy()
        rk[m] = W.model[name]["rank"][rr]
        hit3[m] = np.take_along_axis(Fl[m], W.model[name]["top3"][rr], axis=1).any(1)
    T[f"rk_{name}"], T[f"hit3_{name}"] = rk, hit3
print(f"tickets: {len(T):,} opened day 1-7, scorable {int(scor.sum()):,} (reconcile_v1 base: 1,346)", flush=True)

codes, pcs_u = pd.factorize(T["pc"])
BW = np.random.RandomState(7).poisson(1.0, size=(1000, len(pcs_u))).astype(np.float32)
hours = T["hours"].to_numpy(float)
hz = np.nan_to_num(hours)


def ci(v):
    b = BW[:, codes] @ np.asarray(v, np.float32)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def pred(model, share):
    return scor & (T[f"rk_{model}"].to_numpy() >= 0) & (T[f"rk_{model}"].to_numpy() < np.array([int(round(share / 100.0 * n)) for n in NSC])[T["wi"].to_numpy()]) & T[f"hit3_{model}"].to_numpy()


rows = []
for sh in SHARES:
    md, mm = pred("direct", sh), pred("mixed", sh)
    d = md * hz - mm * hz
    lo, hi = ci(d)
    row_ = {"list_pct": sh, "tickets_direct": int(md.sum()), "tickets_mixed": int(mm.sum()), "hours_direct": float(hz[md].sum()), "hours_mixed": float(hz[mm].sum()),
            "direct_minus_mixed_hours": float(d.sum()), "diff_lo": lo, "diff_hi": hi}
    for nm, m in (("direct", md), ("mixed", mm)):
        known = m & ~np.isnan(hours)
        row_[f"known_hours_tickets_{nm}"] = int(known.sum())
        row_[f"median_hours_per_ticket_{nm}"] = float(np.median(hours[known]))        # over predicted tickets with a resolved time
        row_[f"median_hours_per_ticket_{nm}_all"] = float(np.median(hz[m]))           # a ticket without a resolved time counted as 0 h
        row_[f"mean_hours_per_ticket_{nm}"] = float(hz[m].sum() / m.sum())
    rows.append(row_)
pd.DataFrame(rows).to_csv(OUT / "hours_direct_vs_mixed.csv", index=False)
print(pd.DataFrame(rows).T.to_string(), flush=True)
