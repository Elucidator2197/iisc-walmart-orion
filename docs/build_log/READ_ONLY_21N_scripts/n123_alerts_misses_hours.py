"""Step 21-N items 1, 2 and 3: alert outcome, why tickets are missed, ticket hours at 0.1% and 0.25% (direct A4 against mixed F3), from the SAVED whole-fleet validation scores (W32-W36).
No training, no re-scoring, no pull. Same definition and same bootstrap as reconcile.py and hours_direct_mixed.py (21-R / 21-S2): a ticket is PREDICTED when its PC was on that Saturday's list, one of its
issues was in the PC's top 3, and it opened on day 1 to 7 after the list Saturday (cut at 11 Sep). Intervals: 95%, 1,000 resamples of PCs (Poisson(1) weights, seed 7), paired.

Run (project folder):  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/READ_ONLY_21N_scripts/n123_alerts_misses_hours.py
Writes reports/read_only_21n/*.csv (counts, hours and shares only: no PC key, ticket number or text).
"""
from __future__ import annotations

import json
import shutil
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from ew.dashboard import build_cache as BC
from ew.dashboard import settings as S

K, SATS = S.K, S.SATURDAYS
OUT = S.REP / "read_only_21n"
OUT.mkdir(parents=True, exist_ok=True)
CUT = pd.Timestamp("2026-09-12")                        # first day of the test block: never read
assert shutil.disk_usage(S.ROOT).free / 1e9 >= 14.0, "free disk under 14 GB"
t0 = time.time()
log = lambda m: print(f"[{time.time() - t0:5.0f} s] {m}", flush=True)

uni = pd.read_parquet(BC.UNIVERSE)["pc_key"].to_numpy()
pos_of = pd.Series(np.arange(len(uni)), index=uni)
P, order = BC.load_population()
forever = set(json.loads(BC.FOREVER.read_text()))
tt = P[P["any_target"]].copy().reset_index(drop=True)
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
        W.model[name] = dict(rank=rank, top3=np.argsort(-M, axis=1, kind="stable")[:, :3], named=M.argmax(1))
    return W


WEEKS = [make_week(s) for s in SATS]
NSC = np.array([W.n for W in WEEKS])
log(f"weeks loaded, scored PCs {NSC.tolist()} (sum {int(NSC.sum()):,})")

# tickets opened day 1-7 after a Saturday (the 21-R base) and the 8 Aug tickets (day 0 of the first list: no earlier list in the validation block)
day = tt["opened"].dt.normalize()
sat = (day - pd.Timedelta(days=1)) - pd.to_timedelta(((day - pd.Timedelta(days=1)).dt.weekday - 5) % 7, unit="D")
keep = sat.isin(SATS) & (tt["opened"] < CUT)
T = tt[keep].copy()
T["s"] = sat[keep]
T["wi"] = T["s"].map({x: i for i, x in enumerate(SATS)}).astype(int)
n_8aug = int(((day == SATS[0]) & (tt["opened"] < CUT)).sum())
assert len(T) + n_8aug == 1798, (len(T), n_8aug)                 # the 1,798 validation tickets of the frame (windows [S, S+7), 8 Aug - 11 Sep)
row = np.full(len(T), -1)
for i, W in enumerate(WEEKS):
    m = (T["wi"] == i).to_numpy()
    row[m] = pd.Series(np.arange(W.n), index=W.keys).reindex(T.loc[m, "pc"]).fillna(-1).to_numpy().astype(int)
T["row"] = row
T = T.reset_index(drop=True)
scor = T["row"].to_numpy() >= 0
Fl = T[[f"t{i}" for i in range(K)]].to_numpy(bool)
dayidx = ((T["opened"].dt.normalize() - T["s"]).dt.days).to_numpy()       # 1 .. 7
for name in ("direct", "mixed"):
    rk, hit3, hit1 = np.full(len(T), -1), np.zeros(len(T), bool), np.zeros(len(T), bool)
    for i, W in enumerate(WEEKS):
        m = ((T["wi"] == i) & scor).to_numpy()
        rr = T.loc[m, "row"].to_numpy()
        rk[m] = W.model[name]["rank"][rr]
        hit3[m] = np.take_along_axis(Fl[m], W.model[name]["top3"][rr], axis=1).any(1)
        hit1[m] = Fl[m][np.arange(m.sum()), W.model[name]["named"][rr]]
    T[f"rk_{name}"], T[f"hit3_{name}"], T[f"hit1_{name}"] = rk, hit3, hit1
log(f"tickets day 1-7: {len(T):,} (+ {n_8aug} on 8 Aug = 1,798); scorable {int(scor.sum()):,} (reconcile_v1 base 1,346)")

codes, pcs_u = pd.factorize(T["pc"])
BW = np.random.RandomState(7).poisson(1.0, size=(1000, len(pcs_u))).astype(np.float32)
hours = T["hours"].to_numpy(float)
hz = np.nan_to_num(hours)


def ci(v):
    b = BW[:, codes] @ np.asarray(v, np.float32)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def budget(share):
    return np.array([int(round(share / 100.0 * n)) for n in NSC])


def on_list(model, share):
    rk = T[f"rk_{model}"].to_numpy()
    return scor & (rk >= 0) & (rk < budget(share)[T["wi"].to_numpy()])


def pred(model, share):
    return on_list(model, share) & T[f"hit3_{model}"].to_numpy()


# ------------------------------------------------------------------------------------------------ item 1: alert outcome (PC-Saturdays)
rows1 = []
pcsat = pd.DataFrame({"wi": T["wi"].to_numpy(), "row": T["row"].to_numpy(), "scor": scor, "hit3": T["hit3_direct"].to_numpy(), "hit1": T["hit1_direct"].to_numpy(), "rk": T["rk_direct"].to_numpy()})
ps = pcsat[pcsat["scor"]].groupby(["wi", "row"]).agg(n_tickets=("hit3", "size"), hit3=("hit3", "max"), hit1=("hit1", "max"), rk=("rk", "first")).reset_index()
for share in (1.0, 5.0):
    b = budget(share)
    n_alert = int(b.sum())
    al = ps[ps["rk"] < b[ps["wi"].to_numpy()]]
    tk = on_list("direct", share)
    rec = {"list": f"{share:g}%", "alerted_pc_saturdays": n_alert, "alerts_per_saturday": " / ".join(str(int(x)) for x in b),
           "with_a_ticket_any_of_8_issues_day_1_7": len(al), "issue_named_first_is_a_ticket_issue": int(al["hit1"].sum()), "a_ticket_issue_in_top_3": int(al["hit3"].sum()),
           "tickets_on_alerted_pcs": int(tk.sum()), "tickets_named_first": int((tk & T["hit1_direct"].to_numpy()).sum()), "tickets_issue_in_top_3": int((tk & T["hit3_direct"].to_numpy()).sum())}
    for c in ("with_a_ticket_any_of_8_issues_day_1_7", "issue_named_first_is_a_ticket_issue", "a_ticket_issue_in_top_3"):
        rec["share_of_alerted_" + c] = rec[c] / n_alert
    rows1.append(rec)
pd.DataFrame(rows1).to_csv(OUT / "item1_alert_outcome.csv", index=False)
log("item 1 done")

# ------------------------------------------------------------------------------------------------ item 2: why tickets are missed (all 1,798)
# registry and reading days for the tickets whose PC was not scored (explain_checks.py C5, window of gap 1 = the 43 days ending the day before the list Saturday)
import duckdb
from ew.core import paths
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST

ns = T[~scor][["pc", "s"]].drop_duplicates().reset_index(drop=True)
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population", "operating_system", "exclusion"])
ns = ns.merge(reg, left_on="pc", right_on="pc_key", how="left")
ns["in_population"] = ns["in_population"].fillna(False).astype(bool)
ns["win_a"] = [ST.window(pd.Timestamp(s), 1)[0].date() for s in ns["s"]]
ns["win_b"] = [ST.window(pd.Timestamp(s), 1)[1].date() for s in ns["s"]]
con = duckdb.connect()
con.execute("PRAGMA threads=1")
con.register("nsdf", ns[["pc", "s", "win_a", "win_b"]])
files = RW.telemetry_files()
log(f"reading-day counts for {len(ns):,} not-scored PC-Saturdays")
cov = con.execute(f"SELECT n.pc, n.s, count(DISTINCT CAST(t.date AS DATE)) AS days FROM nsdf n LEFT JOIN read_parquet({files}) t ON t.pc_key = n.pc AND CAST(t.date AS DATE) BETWEEN n.win_a AND n.win_b GROUP BY 1, 2").df()
ns = ns.merge(cov, on=["pc", "s"], how="left")
ns["days"] = ns["days"].fillna(0).astype(int)
ns["reason"] = np.where(~ns["in_population"], "A. PC not in the registry population (never scored)", np.where(ns["days"] == 0, "B. in the registry, no reading day in the 43 days", np.where(ns["days"] < 7, "C. in the registry, 1 to 6 reading days (7 needed)", "D. in the registry, 7 or more reading days (unexpected)")))
os_ = ns["operating_system"].fillna("").str.lower()
ns["kind"] = np.where(os_.str.startswith("mac"), "Mac", np.where(ns["exclusion"].fillna("").str.contains("virtual"), "virtual machine", "other / not in registry"))
Tn = T[~scor].merge(ns[["pc", "s", "reason", "kind", "days"]], on=["pc", "s"], how="left")
assert len(Tn) == int((~scor).sum())
Tn[["reason", "kind"]].value_counts().rename("tickets").reset_index().sort_values(["reason", "kind"]).to_csv(OUT / "item2_not_scored_split.csv", index=False)

PRED = "3. PREDICTED: on the list, a ticket issue in the top 3, opened day 1-7"
h_8aug = float(np.nansum(tt.loc[(day == SATS[0]) & (tt["opened"] < CUT), "hours"]))


def partition(share):
    on = on_list("direct", share)
    h3 = T["hit3_direct"].to_numpy()
    cat = np.empty(len(T), dtype=object)
    cat[np.flatnonzero(~scor)] = Tn["reason"].to_numpy()                 # Tn keeps the order of T[~scor]
    cat[scor & ~on] = "5. scored, PC not on the list"
    cat[scor & on & ~h3] = "4. on the list, no ticket issue in the PC's top 3"
    cat[scor & on & h3] = PRED
    return cat


rows2 = []
for share in (5.0, 1.0):
    cat = partition(share)
    n_pred = int((cat == PRED).sum())
    n_miss = 1798 - n_pred
    for name in sorted(set(cat)):
        m = cat == name
        rows2.append({"list": f"{share:g}%", "category": name, "tickets": int(m.sum()), "share_of_1798": m.sum() / 1798, "share_of_misses": (m.sum() / n_miss) if name != PRED else np.nan, "hours": float(hz[m].sum())})
    rows2.append({"list": f"{share:g}%", "category": "0. opened on 8 Aug (day 0 of the first list: no earlier list exists)", "tickets": n_8aug, "share_of_1798": n_8aug / 1798, "share_of_misses": n_8aug / n_miss, "hours": h_8aug})
pd.DataFrame(rows2).sort_values(["list", "category"]).to_csv(OUT / "item2_why_missed.csv", index=False)
log("item 2 done")

# ------------------------------------------------------------------------------------------------ item 3: ticket hours at 0.1% and 0.25% (and 1%, 5% as a reproduction check)
rows3 = []
for sh in (0.1, 0.25, 1.0, 5.0):
    md, mm = pred("direct", sh), pred("mixed", sh)
    d = md * hz - mm * hz
    lo, hi = ci(d)
    dt = md.astype(float) - mm.astype(float)
    tlo, thi = ci(dt)
    rec = {"list_pct": sh, "alerts_per_saturday": " / ".join(str(int(x)) for x in budget(sh)), "tickets_direct": int(md.sum()), "tickets_mixed": int(mm.sum()), "tickets_direct_minus_mixed": int(dt.sum()), "tickets_diff_lo": tlo, "tickets_diff_hi": thi,
           "hours_direct": float(hz[md].sum()), "hours_mixed": float(hz[mm].sum()), "hours_direct_minus_mixed": float(d.sum()), "hours_diff_lo": lo, "hours_diff_hi": hi}
    for nm, m in (("direct", md), ("mixed", mm)):
        known = m & ~np.isnan(hours)
        rec[f"known_hours_tickets_{nm}"] = int(known.sum())
        rec[f"median_hours_{nm}"] = float(np.median(hours[known])) if known.any() else np.nan
        rec[f"mean_hours_{nm}"] = float(hz[m].sum() / m.sum()) if m.any() else np.nan
        rec[f"max_ticket_hours_{nm}"] = float(hz[m].max()) if m.any() else np.nan
        rec[f"top3_tickets_share_of_hours_{nm}"] = float(np.sort(hz[m])[::-1][:3].sum() / hz[m].sum()) if m.any() and hz[m].sum() else np.nan
    rec["pcs_in_both_lists_tickets"] = int((md & mm).sum())
    rows3.append(rec)
pd.DataFrame(rows3).to_csv(OUT / "item3_hours_direct_vs_mixed.csv", index=False)
log("item 3 done")
print(pd.DataFrame(rows1).T.to_string(), flush=True)
print(pd.DataFrame(rows2).sort_values(["list", "category"]).to_string(), flush=True)
print(pd.DataFrame(rows3).T.to_string(), flush=True)
