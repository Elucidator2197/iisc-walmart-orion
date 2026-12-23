"""21-Q3 items 2, 7 and 8(c), 8(d): saved scores and the ticket tables only; nothing is trained or scored. Validation W32-W36 and training W22-W31; test and live weeks are not read.
Item 2: right fix in the top 3 without the 9 note-only fix types (FT02, FT33, FT39, FT06, FT38, FT32, FT35, FT12, FT21), the graph gain with its paired interval.
Item 7: B3 against B2 by history group (A past ticket on the issue, B past tickets only on other issues, C no past ticket): does B3 take the PC's own last fix of ANOTHER issue?
Item 8(c), (d): the tickets without a known team, and what the 3,606 / 4,617 training tickets are against the 3,550 scorable ones.
Run:  EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q2_q7_q8.py"""
import json
import os
import sys

sys.path.insert(0, "src")
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
from pathlib import Path

import numpy as np
import pandas as pd

from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.kg import settings as KS
from ew.kg_v2 import evaluate as E2

OUT = Path("reports/examiner_21q3")
OUT.mkdir(parents=True, exist_ok=True)
K = 8
R = Path("results/compare_v1")
SC = R / "kg" / "scores"
END_VAL = pd.Timestamp("2026-09-07")
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")
c50 = list(lab["name"])
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
c41 = [c for c in c50 if c not in GENERIC]
NOTE_ONLY = ["FT02", "FT33", "FT39", "FT06", "FT38", "FT32", "FT35", "FT12", "FT21"]
pd.set_option("display.width", 250)

# ---- the validation pairs (as q5_fix_labels of 21-Q) with the Saturday, the resolved date and the team label
ref = np.load(R / "kg" / "reference.npz", allow_pickle=True)
P = FS.load_population()
order = TK.train_order(P)
bva = TK.block_tickets(P, "validation", order)
fl = bva[[f"t{i}" for i in range(K)]].to_numpy(bool)
ti, ii = np.nonzero(fl)
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target", "assignment_group", "resolved", "opened", "close_code"] + [f"t{i}" for i in range(K)])
okpc = set(t0_.pc[t0_.any_target])
keep = np.array([p_ in okpc for p_ in bva["pc"].to_numpy()[ti]])
ti, ii = ti[keep], ii[keep]
assert len(ti) == len(ref["pair_ticket"]) and (ti == ref["pair_ticket"]).all() and (ii == ref["pair_issue"]).all()
pairs = pd.DataFrame({"ticket": ti, "issue": ii, "tk": bva["tk"].to_numpy()[ti], "pc": bva["pc"].to_numpy()[ti], "prim": bva["prim"].to_numpy()[ti], "sat": bva["sat"].to_numpy()[ti], "resolved": bva["resolved"].to_numpy()[ti],
                      "qk": ref["pair_qk"], "true_fixtype": ref["pair_true_fixtype"], "true_team": ref["pair_true_team"]})
prim = (pairs.issue == pairs.prim).to_numpy()


def chosen(method, kind):
    recs = [json.loads(f.read_text()) for f in sorted((R / "store" / "kg" / method).glob(f"*_{kind}.json"))]
    return max(recs, key=lambda r: (r["cv_top3_tickets"], -r["setting_index"]))["setting_index"]


def rate(mult, g, h):
    return E2.interval(mult, g, h.astype(float))


def hit3(S_, tr, drop_cols=()):
    S2 = S_.copy()
    if len(drop_cols):
        S2[:, list(drop_cols)] = -np.inf
    return E2.hit_arrays(S2, tr)["h3"]


# =============================================================================================== item 2
sel = prim & (pairs.true_fixtype > -2).to_numpy()
sub = pairs[sel].reset_index(drop=True)
true = sub["true_fixtype"].to_numpy()
code = np.array([c41[t] for t in true])
qk = sub["qk"].to_numpy()
mult = E2.mult_for(sub["pc"].to_numpy())
S_ = {"B1 issue popularity": np.load(SC / "B1_0_fixtype_V.npy")[qk]}
for m, nm in (("B2", "B2 issue + hardware model"), ("B3", "B3 the PC's own last fix")):
    S_[nm] = np.load(SC / f"{m}_{chosen(m, 'fixtype')}_fixtype_V.npy")[qk]
S_["walk alone (PageRank, history-only graph)"] = np.load("results/kgh_v1/scores/PRH_fixtype_V.npy")[qk]
S_["ranker without graph"] = np.load("results/improve_v1/kg/LTRNOPR_fixtype_V.npy")[qk]
S_["ranker with graph (GraphH)"] = np.load("results/kgh_v1/scores/LTRH_fixtype_V.npy")[qk]
drop = np.isin(code, NOTE_ONLY)
keepm = ~drop
print("item 2: tickets", len(sub), "note-only", int(drop.sum()), "kept", int(keepm.sum()))
rows = []
H = {m: hit3(s, true) for m, s in S_.items()}
for m, h in H.items():
    for setn, g in (("all tickets with a known fix type", np.ones(len(h), bool)), ("real fixes only (9 note-only types out)", keepm), ("the 9 note-only types only", drop)):
        v, lo, hi = rate(mult, g, h)
        rows.append({"method": m, "set": setn, "tickets": int(g.sum()), "right_in_top3": int(h[g].sum()), "pct": 100 * v, "lo": 100 * lo, "hi": 100 * hi})
# triage (opening text): its own score file, the same 970 tickets
tk_i1 = pd.read_parquet("results/improve_v2/i1/tickets.parquet", columns=["tk", "pc", "opened", "any_target", "fix_idx", "open_wk"])
z = np.load("results/improve_v2/i1/stack_fix.npz")["val"]
val_rows = np.flatnonzero(((tk_i1["open_wk"] >= 32) & (tk_i1["open_wk"] <= 36) & (tk_i1["fix_idx"] >= 0)).to_numpy())
assert len(val_rows) == len(z)
tv = tk_i1.iloc[val_rows].reset_index(drop=True)
tv["pos"] = np.arange(len(tv))
tv8 = tv[tv["any_target"] & tv["tk"].isin(set(sub["tk"]))]
assert len(tv8) == len(sub), (len(tv8), len(sub))
tri_true = tv8["fix_idx"].to_numpy(int)
tri_code = np.array([c41[t] for t in tri_true])
tri_h = hit3(z[tv8["pos"].to_numpy()], tri_true)
tri_pc = tv8["pc"].to_numpy()
tri_mult = E2.mult_for(tri_pc)
tri_drop = np.isin(tri_code, NOTE_ONLY)
for setn, g in (("all tickets with a known fix type", np.ones(len(tri_h), bool)), ("real fixes only (9 note-only types out)", ~tri_drop), ("the 9 note-only types only", tri_drop)):
    v, lo, hi = rate(tri_mult, g, tri_h)
    rows.append({"method": "triage (opening text)", "set": setn, "tickets": int(g.sum()), "right_in_top3": int(tri_h[g].sum()), "pct": 100 * v, "lo": 100 * lo, "hi": 100 * hi})
pd.DataFrame(rows).to_csv(OUT / "q2_right_fix_real_fixes_only.csv", index=False)
# paired differences on the real-fixes-only set (and on all tickets): graph gain, ranker over baselines, real-only against all (same PC resamples)
drows = []
for setn, g in (("all tickets with a known fix type", np.ones(len(keepm), bool)), ("real fixes only (9 note-only types out)", keepm)):
    for a, b, nm in (("ranker with graph (GraphH)", "ranker without graph", "graph gain: ranker with graph minus ranker without graph"),
                     ("ranker with graph (GraphH)", "B3 the PC's own last fix", "ranker with graph minus B3"), ("ranker with graph (GraphH)", "B2 issue + hardware model", "ranker with graph minus B2"),
                     ("walk alone (PageRank, history-only graph)", "B3 the PC's own last fix", "walk alone minus B3"), ("ranker without graph", "B3 the PC's own last fix", "ranker without graph minus B3")):
        d = H[a].astype(float) - H[b].astype(float)
        v, lo, hi = E2.interval(mult, g, d)
        drows.append({"set": setn, "comparison": nm, "tickets": int(g.sum()), "difference_points": 100 * v, "lo": 100 * lo, "hi": 100 * hi, "tickets_difference": int(round(d[g].sum()))})
for m in list(H):
    h = H[m].astype(float)
    b1 = (mult * (h * keepm)).sum(1) / np.maximum((mult * keepm).sum(1), 1)
    b0 = (mult * h).sum(1) / mult.sum(1)
    d = b1 - b0
    drows.append({"set": "real fixes only minus all tickets (same method; subset against whole set, same PC resamples)", "comparison": m, "tickets": int(keepm.sum()), "difference_points": 100 * (h[keepm].mean() - h.mean()),
                  "lo": 100 * float(np.percentile(d, 2.5)), "hi": 100 * float(np.percentile(d, 97.5)), "tickets_difference": np.nan})
# graph gain by true-issue-free reading: the same with the 9 types also taken out of the choices
dc = [c41.index(c) for c in NOTE_ONLY]
Hc = {m: hit3(s, true, dc) for m, s in S_.items()}
for a, b, nm in (("ranker with graph (GraphH)", "ranker without graph", "graph gain, note-only types also removed from the choices"), ("ranker with graph (GraphH)", "B3 the PC's own last fix", "ranker with graph minus B3, note-only types also removed from the choices")):
    d = Hc[a].astype(float) - Hc[b].astype(float)
    v, lo, hi = E2.interval(mult, keepm, d)
    drows.append({"set": "real fixes only, the 9 types removed from the choices too", "comparison": nm, "tickets": int(keepm.sum()), "difference_points": 100 * v, "lo": 100 * lo, "hi": 100 * hi, "tickets_difference": int(round(d[keepm].sum()))})
for m, h in Hc.items():
    v, lo, hi = rate(mult, keepm, h)
    rows.append({"method": m, "set": "real fixes only, the 9 types removed from the choices too", "tickets": int(keepm.sum()), "right_in_top3": int(h[keepm].sum()), "pct": 100 * v, "lo": 100 * lo, "hi": 100 * hi})
pd.DataFrame(rows).to_csv(OUT / "q2_right_fix_real_fixes_only.csv", index=False)
pd.DataFrame(drows).to_csv(OUT / "q2_differences.csv", index=False)
cnt = pd.Series(code[drop]).value_counts().rename("validation_tickets").reset_index().rename(columns={"index": "fixtype", "code": "fixtype"})
cnt["words"] = cnt["fixtype"].map(dict(zip(lab["name"], lab["words"])))
cnt.to_csv(OUT / "q2_note_only_types_counts.csv", index=False)
print(pd.DataFrame(rows).round(1).to_string())
print(pd.DataFrame(drows).round(1).to_string())
print(cnt.to_string())

# =============================================================================================== item 7
tt = t0_[t0_.any_target & t0_.resolved.notna()]
hfl, hpc, hres = tt[[f"t{i}" for i in range(K)]].to_numpy(bool), tt["pc"].to_numpy(), pd.to_datetime(tt["resolved"]).to_numpy()
by_pc = {}
for r, p_ in enumerate(hpc):
    by_pc.setdefault(p_, []).append(r)
grp, other_issue_resolved = np.empty(len(pairs), dtype="U1"), np.zeros(len(pairs), int)
for k, (p_, d_, i_) in enumerate(zip(pairs.pc.to_numpy(), pairs.sat.to_numpy(), pairs.issue.to_numpy())):
    rows_ = by_pc.get(p_)
    past = np.asarray(rows_)[hres[np.asarray(rows_)] < d_] if rows_ else np.zeros(0, int)
    grp[k] = "A" if (len(past) and hfl[past, i_].any()) else ("B" if len(past) else "C")
    other_issue_resolved[k] = len(past)
pairs["group"] = grp
GN = {"A": "A. past ticket, same issue", "B": "B. past tickets, none about this issue", "C": "C. no past ticket"}
rows7 = []
for kind in ("fixtype", "team"):
    s_ = prim & (pairs[f"true_{kind}"] > -2).to_numpy()
    sb = pairs[s_].reset_index(drop=True)
    tr = sb[f"true_{kind}"].to_numpy()
    q = sb["qk"].to_numpy()
    m_ = E2.mult_for(sb["pc"].to_numpy())
    b2c, b3c = chosen("B2", kind), chosen("B3", kind)
    sc2 = np.load(SC / f"B2_{b2c}_{kind}_V.npy")[q]
    sc2_10 = np.load(SC / f"B2_1_{kind}_V.npy")[q]
    sc3 = np.load(SC / f"B3_{b3c}_{kind}_V.npy")[q]
    own = sc3.max(1) >= 5e5
    top = lambda s: np.argsort(-np.where(s >= 5e5, s - 1e6, s), axis=1, kind="stable")[:, :3]
    t3, t2_10 = top(sc3), top(sc2_10)
    h2, h2_10, h3 = hit3(sc2, tr), hit3(sc2_10, tr), hit3(sc3, tr)
    gr = sb["group"].to_numpy()
    for g_, gname in list(GN.items()) + [("ALL", "All validation tickets")]:
        g = np.ones(len(sb), bool) if g_ == "ALL" else gr == g_
        noown = g & ~own
        rows7.append({"target": kind, "group": gname, "tickets": int(g.sum()), "B2_min5_chosen_right": int(h2[g].sum()), "B2_min10_right": int(h2_10[g].sum()), "B3_right": int(h3[g].sum()),
                      "B3_has_an_own_last_fix": int((g & own).sum()), "B3_without_own_fix_top3_equal_to_B2_min10": f"{int(((t3 == t2_10).all(1))[noown].sum())} of {int(noown.sum())}",
                      "B3_minus_B2_min5": int(h3[g].sum() - h2[g].sum()), "B3_minus_B2_min10": int(h3[g].sum() - h2_10[g].sum())})
    print(kind, "B2 chosen", b2c, "B3 chosen", b3c)
R7 = pd.DataFrame(rows7)
R7.to_csv(OUT / "q7_b3_vs_b2_by_group.csv", index=False)
print(R7.to_string())
# the own-fix rule itself: of the tickets where B3 has an own fix (fix type), how many have a past ticket on the SAME issue with a known fix type
s_ = prim & (pairs["true_fixtype"] > -2).to_numpy()
sb = pairs[s_].reset_index(drop=True)
own = np.load(SC / f"B3_{chosen('B3', 'fixtype')}_fixtype_V.npy")[sb["qk"].to_numpy()].max(1) >= 5e5
print("B3 own flag by group (fix type):", pd.crosstab(sb["group"], own).to_string())
pd.crosstab(sb["group"], own).rename(columns={False: "no own fix used", True: "own fix used"}).reset_index().to_csv(OUT / "q7_b3_own_flag_by_group.csv", index=False)

# =============================================================================================== item 8 (c): no known team
rows8 = []
for nm, m in (("validation pairs, first issue (the 1,305-ticket target set is a part of these)", prim),):
    sb = pairs[m]
    kt = sb["true_team"] > -2
    unk = sb[~kt]
    res = pd.to_datetime(unk["resolved"])
    rows8.append({"set": nm, "tickets": len(sb), "team known": int(kt.sum()), "team not known": int((~kt).sum()), "of them never resolved in the store (28 Oct pull)": int(res.isna().sum()),
                  "of them resolved on or after 7 Sep (label cut)": int((res >= END_VAL).sum()), "of them resolved before 7 Sep (should not happen)": int((res < END_VAL).sum()),
                  "of them opened Sat 5 to Fri 11 Sep (week 15)": int((pd.to_datetime(unk["sat"]) == pd.Timestamp("2026-09-05")).sum())})
    ku = sb["true_fixtype"] > -2
    rows8.append({"set": "same tickets, fix type", "tickets": len(sb), "team known": int(ku.sum()), "team not known": int((~ku).sum())})
R8 = pd.DataFrame(rows8).rename(columns={"team known": "label known", "team not known": "label not known"})
R8.to_csv(OUT / "q8c_unknown_team.csv", index=False)
print(R8.T.to_string())
# by week and resolved status for the unknown-team tickets
unk = pairs[prim & (pairs["true_team"] <= -2)].copy()
unk["status"] = np.where(pd.to_datetime(unk["resolved"]).isna(), "not resolved in the store", "resolved on or after 7 Sep")
unk.groupby([pd.to_datetime(unk["sat"]).dt.strftime("%d %b"), "status"]).size().rename("tickets").reset_index().to_csv(OUT / "q8c_unknown_team_by_week.csv", index=False)

# item 8 (d) is in q8d_scorable.py (same scorable rule as ISSUE_B_TICKET_HOURS)
