"""21-Q item 6: definitions and counts (a)-(i). Saved tables and scores only. Training weeks W22-W31 and validation W32-W36; tickets opened before 12 Sep.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q6_definitions.py"""
import json
import os
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
sys.path.insert(0, "src")
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
from q_common import *
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.kg import settings as KS
from ew.kg_v2 import evaluate as E2
from pathlib import Path

B = Base()
weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN, TO = ticket_table(B, weeks, "new"), ticket_table(B, weeks, "old")
HN, HO = hits(TN, weeks, infos), hits(TO, weeks, infos)
sc_n, sc_o = TN["scor"].to_numpy(), TO["scor"].to_numpy()
rows = []

# ---------------------------------------------------------------- (d), (e): 1,359 / 1,346, 1,158 / 1,143, 1,798 / 1,784
day_o, day_n = TO["opened"].dt.normalize(), TN["opened"].dt.normalize()
dd = [{"what": "tickets of the 8 issues opened 8 Aug .. 11 Sep, any PC (old window: Saturday S .. Friday S+6 of the five lists)", "tickets": len(TO), "scorable": int(sc_o.sum()), "direct_top3": int((HO["h3"] & sc_o).sum()), "direct_top1": int((HO["h1"] & sc_o).sum())},
      {"what": "tickets of the 8 issues opened 9 Aug .. 11 Sep, any PC (21-R window: Sunday S+1 .. Saturday S+7, cut before 12 Sep)", "tickets": len(TN), "scorable": int(sc_n.sum()), "direct_top3": int((HN["h3"] & sc_n).sum()), "direct_top1": int((HN["h1"] & sc_n).sum())}]
pd.DataFrame(dd).to_csv(OUT / "q6de_windows.csv", index=False)
sat_days = [pd.Timestamp(s) for s in SATS]
sat_rows = []
for s in sat_days:
    o = (day_o == s)
    sat_rows.append({"saturday": str(s.date()), "tickets_opened_that_day": int(o.sum()), "scorable": int((o & TO['scor']).sum()),
                     "in_old_window_as": "day 0 of its own list", "in_21R_window_as": "day 7 of the previous list" if s != sat_days[0] else "no list (first validation Saturday has no earlier list)"})
pd.DataFrame(sat_rows).to_csv(OUT / "q6e_saturday_tickets.csv", index=False)
old_only = TO[~TO["tk"].isin(TN["tk"])]
new_only = TN[~TN["tk"].isin(TO["tk"])]
pd.DataFrame([{"what": "in the old window, not in the 21-R window (all opened Sat 8 Aug: day 0 of the first list)", "tickets": len(old_only), "scorable": int(old_only["scor"].sum()), "opened": ", ".join(sorted(set(old_only['opened'].dt.strftime('%d %b'))))},
              {"what": "in the 21-R window, not in the old window", "tickets": len(new_only), "scorable": int(new_only["scor"].sum()), "opened": ", ".join(sorted(set(new_only['opened'].dt.strftime('%d %b'))) or ["-"])}]).to_csv(OUT / "q6e_difference.csv", index=False)
# the frame-world number
cal = np.load("results/improve_v2/runs/base/cal.npy")
print("frame-world calibrated chances", cal.shape)

# ---------------------------------------------------------------- (c): several issues per ticket
t8 = B.tt
tt_tr = t8[(t8["opened"] >= "2026-05-30") & (t8["opened"] < "2026-08-08")]
tt_va = t8[(t8["opened"] >= "2026-08-08") & (t8["opened"] < "2026-09-12")]
rows = []
for nm, g in (("training W22-W31 (opened 30 May .. 7 Aug)", tt_tr), ("validation W32-W36 (opened 8 Aug .. 11 Sep)", tt_va), ("all tickets of the 8 issues opened before 12 Sep", t8)):
    ni = g["n_issues"]
    rows.append({"block": nm, "tickets": len(g), "ticket_issue_links": int(ni.sum()), "tickets_with_1_issue": int((ni == 1).sum()), "with_2": int((ni == 2).sum()), "with_3_or_more": int((ni >= 3).sum()), "share_with_2_or_more_pct": 100 * (ni >= 2).mean()})
pd.DataFrame(rows).to_csv(OUT / "q6c_issues_per_ticket.csv", index=False)
# the graph at the last validation Saturday: tickets of the 8 issues resolved before 5 Sep (the 12,304 / 14,169 of KG_FACTS_V1)
res_before = t8[t8["resolved"] < "2026-09-05"]
pd.DataFrame([{"what": "tickets of the 8 issues resolved before Sat 5 Sep (the past tickets of the W36 graph)", "tickets": len(res_before), "ticket_issue_links": int(res_before["n_issues"].sum())}]).to_csv(OUT / "q6c_graph_w36.csv", index=False)
# pairs of pairs: which issues go together (validation)
FLv = B.FL[tt_va.index.to_numpy()] if False else None
pair_counts = {}
for fl in t8.loc[t8["n_issues"] >= 2, [f"t{i}" for i in range(K)]].to_numpy(bool):
    key = " + ".join(S.SHORT[i] for i in np.flatnonzero(fl))
    pair_counts[key] = pair_counts.get(key, 0) + 1
pd.Series(pair_counts).sort_values(ascending=False).rename("tickets").reset_index().rename(columns={"index": "issues_together"}).head(12).to_csv(OUT / "q6c_common_combinations.csv", index=False)

# ---------------------------------------------------------------- (b): mean hours, over which tickets
def table_hours(g, label):
    out = []
    for i in list(np.argsort([-1] * 0)) + list(B.order) + [-1]:
        m = (g["first"] == i) if i >= 0 else np.ones(len(g), bool)
        x = g[m]
        h = x["hours"]
        out.append({"block": label, "issue (first issue of the ticket)": S.ISSUES[i] if i >= 0 else "TOTAL", "tickets": len(x), "with_resolved_time": int(h.notna().sum()), "without_resolved_time": int(h.isna().sum()),
                    "mean_h_resolved_tickets": float(h.mean()), "mean_h_all_tickets_unresolved_as_0": float(h.fillna(0).sum() / max(len(x), 1)), "mean_h_cap30d_resolved": float(np.minimum(h.dropna(), 720).mean()), "median_h": float(h.median()), "total_h": float(h.sum())})
    return out
rows = table_hours(tt_tr, "training W22-W31") + table_hours(tt_va, "validation W32-W36")
pd.DataFrame(rows).to_csv(OUT / "q6b_mean_hours_by_issue.csv", index=False)
# by-issue version (a ticket in each of its issues)
rows = []
for lab, g in (("training W22-W31", tt_tr), ("validation W32-W36", tt_va)):
    for i in range(K):
        x = g[g[f"t{i}"].to_numpy(bool)]
        h = x["hours"]
        rows.append({"block": lab, "issue": S.ISSUES[i], "tickets_by_issue": len(x), "with_resolved_time": int(h.notna().sum()), "mean_h_resolved_tickets": float(h.mean()), "mean_h_all_tickets_unresolved_as_0": float(h.fillna(0).sum() / max(len(x), 1))})
pd.DataFrame(rows).to_csv(OUT / "q6b_mean_hours_by_issue_all_links.csv", index=False)

# ---------------------------------------------------------------- (f): always guessing the three most common issues, outside Slow
val_base = TN[TN["scor"]].reset_index(drop=True)
Fv = flags(val_base)
first_v = val_base["first"].to_numpy()
by_issue_tr = [int(tt_tr[f"t{i}"].sum()) for i in range(K)]
first_tr = [int((tt_tr["first"] == i).sum()) for i in range(K)]
by_issue_va = [int(Fv[:, i].sum()) for i in range(K)]
first_va = [int((first_v == i).sum()) for i in range(K)]
cnts = pd.DataFrame({"issue": S.ISSUES, "training_tickets_carrying_the_issue": by_issue_tr, "training_first_issue": first_tr, "validation_base_tickets_carrying_the_issue": by_issue_va, "validation_base_first_issue": first_va})
cnts.to_csv(OUT / "q6f_issue_counts.csv", index=False)
outside = first_v != 0
rows = []
for nm, cnt in (("3 most common by tickets carrying the issue in training", by_issue_tr), ("3 most common by first issue in training", first_tr), ("3 most common by tickets carrying the issue in validation (hindsight)", by_issue_va), ("3 most common by first issue in validation (hindsight)", first_va)):
    top = sorted(range(K), key=lambda i: (-cnt[i], i))[:3]
    hit = Fv[:, top].any(1)
    rows.append({"guess (always the same three issues)": nm, "issues": ", ".join(S.SHORT[i] for i in top), "right_outside_Slow": int((hit & outside).sum()), "of": int(outside.sum()), "pct": 100 * (hit & outside).sum() / outside.sum(),
                 "right_all_tickets": int(hit.sum()), "of_all": len(hit), "pct_all": 100 * hit.mean()})
pd.DataFrame(rows).to_csv(OUT / "q6f_guess_three_most_common.csv", index=False)
# where the 39.0% comes from: tickets outside Slow (first issue not Slow) that carry one of the guessed issues
top = sorted(range(K), key=lambda i: (-by_issue_tr[i], i))[:3]
bd = []
for i in range(K):
    m = outside & (first_v == i)
    bd.append({"first issue (outside Slow)": S.ISSUES[i], "tickets": int(m.sum()), "right": int((Fv[:, top].any(1) & m).sum()), "pct": 100 * (Fv[:, top].any(1) & m).sum() / max(m.sum(), 1)})
pd.DataFrame(bd).to_csv(OUT / "q6f_breakdown.csv", index=False)

# ---------------------------------------------------------------- (g): most common fix type per issue on the 41 fix types
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")
c50 = list(lab["name"])
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
a = pd.read_parquet("results/kg_v2/fixtypes/assignments.parquet")
a["code"] = a["fixtype"].map(lambda f: c50[int(f)])
kgt = pd.read_parquet("results/kg_v1/tickets/tickets.parquet", columns=["tk", "pc", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
kgt = kgt[kgt["any_target"]].merge(a[["tk", "code"]], on="tk", how="left")
kgt["opened"] = pd.to_datetime(kgt["opened"])
kgt = kgt[kgt["opened"] < CUT]
P_ = B.P[B.P["any_target"]][["tk", "pc"]]
fl_all = kgt[[f"t{i}" for i in range(K)]].to_numpy(bool)
kgt["first"] = BC.first_issue(fl_all, B.order)
rows = []
for blk, mask in (("training W22-W31", (kgt["opened"] >= "2026-05-30") & (kgt["opened"] < "2026-08-08")), ("validation W32-W36", (kgt["opened"] >= "2026-08-08") & (kgt["opened"] < "2026-09-12")),
                  ("all W22-W36", (kgt["opened"] >= "2026-05-30") & (kgt["opened"] < "2026-09-12"))):
    g = kgt[mask]
    for i in range(K):
        x = g[g["first"] == i]
        known = x[x["code"].notna()]
        k41 = known[~known["code"].isin(GENERIC)]
        for denom_name, y in (("41 fix types (generic types dropped)", k41), ("50 types (generic kept)", known), ("all tickets of the issue (no note = unknown counts)", x)):
            vc = y["code"].value_counts()
            rows.append({"block": blk, "issue": S.ISSUES[i], "denominator": denom_name, "tickets": len(y), "top_type": vc.index[0] if len(vc) else "", "top_type_words": lab.set_index("name")["words"].get(vc.index[0], "") if len(vc) else "",
                         "top_type_share_pct": 100 * vc.iloc[0] / len(y) if len(y) else np.nan, "second_type": vc.index[1] if len(vc) > 1 else "", "second_share_pct": 100 * vc.iloc[1] / len(y) if len(y) > 1 else np.nan})
pd.DataFrame(rows).to_csv(OUT / "q6g_top_fix_share_per_issue.csv", index=False)

# ---------------------------------------------------------------- (h), (i): inputs
inp = pd.read_csv("docs/build_log/FRAME_V3B_INPUTS.csv")
dr = inp[inp["decision"] == "dropped"].copy()
r = dr["reason"].fillna("")
flags_ = pd.DataFrame({"exact copy of an earlier column": r.str.contains("exact copy"), "over 90% empty": r.str.contains("over") & r.str.contains("empty"), "constant (or no value at all)": r.str.contains("constant"),
                       "source has no value in some weeks (W16-W36)": r.str.contains("the source has no value"), "no input value for any row of some Saturday weeks": r.str.contains("no input value for any row")})
nflag = flags_.sum(1)
rows = [{"reason": c, "columns_with_this_reason": int(flags_[c].sum())} for c in flags_.columns]
rows.append({"reason": "SUM of the counts above", "columns_with_this_reason": int(flags_.sum().sum())})
rows.append({"reason": "dropped columns (each once)", "columns_with_this_reason": len(dr)})
rows.append({"reason": "columns with more than one reason (overlap)", "columns_with_this_reason": int((nflag > 1).sum())})
rows.append({"reason": "extra counts from the overlap (sum minus columns)", "columns_with_this_reason": int(flags_.sum().sum() - len(dr))})
pd.DataFrame(rows).to_csv(OUT / "q6h_dropped_inputs.csv", index=False)
combo = flags_.apply(lambda row: " + ".join([c for c in flags_.columns if row[c]]), axis=1).value_counts().rename("columns").reset_index().rename(columns={"index": "reasons", "reason": "reasons"})
combo.to_csv(OUT / "q6h_dropped_by_reason_combination.csv", index=False)
kept = inp[inp["decision"] == "kept"]
rows = []
for g, x in inp.groupby("group"):
    k = kept[kept["group"] == g]
    sm = sorted(k["summary"].dropna().unique())
    rows.append({"group": g, "inputs_kept": len(k), "inputs_dropped": int((x["decision"] == "dropped").sum()), "summaries_used": ", ".join(sm) if sm else "(none: static flag or count, no summary)", "n_summaries_used": len(sm)})
allsum = sorted(kept["summary"].dropna().unique())
rows.append({"group": "ALL", "inputs_kept": len(kept), "inputs_dropped": len(dr), "summaries_used": ", ".join(allsum), "n_summaries_used": len(allsum)})
pd.DataFrame(rows).to_csv(OUT / "q6i_summaries_per_group.csv", index=False)
print(pd.DataFrame(rows).to_string())
print(pd.read_csv(OUT / "q6h_dropped_inputs.csv").to_string()); print(combo.to_string())
for f in ("q6de_windows", "q6e_difference", "q6c_issues_per_ticket", "q6c_graph_w36", "q6f_issue_counts", "q6f_guess_three_most_common", "q6f_breakdown"):
    print(f); print(pd.read_csv(OUT / f"{f}.csv").to_string())
print(pd.read_csv(OUT / "q6b_mean_hours_by_issue.csv").to_string())
g = pd.read_csv(OUT / "q6g_top_fix_share_per_issue.csv"); print(g[g.denominator.str.startswith("41") & (g.block == "all W22-W36")].to_string()); print(g[(g.block == "all W22-W36") & g.denominator.str.startswith("50")].to_string())

# ---------------------------------------------------------------- (a): B3 against B2 in group C (no past ticket of the 8 issues)
R_ = Path("results/compare_v1") if False else __import__("pathlib").Path("results/compare_v1")
SCD = R_ / "kg" / "scores"
ref = np.load(R_ / "kg" / "reference.npz", allow_pickle=True)
Pp = FS.load_population()
bva = TK.block_tickets(Pp, "validation", TK.train_order(Pp))
fl_ = bva[[f"t{i}" for i in range(K)]].to_numpy(bool)
ti, ii = np.nonzero(fl_)
t_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
okpc = set(t_.pc[t_.any_target])
keep = np.array([p_ in okpc for p_ in bva["pc"].to_numpy()[ti]])
ti, ii = ti[keep], ii[keep]
pairs = pd.DataFrame({"issue": ii, "pc": bva["pc"].to_numpy()[ti], "day": pd.to_datetime(bva["sat"]).to_numpy()[ti], "prim": bva["prim"].to_numpy()[ti], "qk": ref["pair_qk"], "true_fixtype": ref["pair_true_fixtype"], "true_team": ref["pair_true_team"]})
h = t_[t_.any_target & t_.resolved.notna()]
hfl, hpc, hres = h[[f"t{i}" for i in range(K)]].to_numpy(bool), h["pc"].to_numpy(), pd.to_datetime(h["resolved"]).to_numpy()
by_pc = {}
for r, p_ in enumerate(hpc):
    by_pc.setdefault(p_, []).append(r)
n_any = np.zeros(len(pairs), int)
for k, (p_, d_) in enumerate(zip(pairs.pc.to_numpy(), pairs.day.to_numpy())):
    rr = by_pc.get(p_)
    if rr:
        n_any[k] = int((hres[np.asarray(rr)] < d_).sum())
pairs["grp"] = np.where(n_any > 0, "past", "C")


def chosen(method, kind):
    recs = [json.loads(f.read_text()) for f in sorted((R_ / "store" / "kg" / method).glob(f"*_{kind}.json"))]
    best = max(recs, key=lambda r: (r["cv_top3_tickets"], -r["setting_index"]))
    return best["setting_index"], best["setting"]


rows = []
for kind, tcol in (("fixtype", "true_fixtype"), ("team", "true_team")):
    sel_ = ((pairs.issue == pairs.prim) & (pairs[tcol] > -2)).to_numpy()
    sub_ = pairs[sel_].reset_index(drop=True)
    tr_ = sub_[tcol].to_numpy()
    qk_ = sub_["qk"].to_numpy()
    si2, set2 = chosen("B2", kind)
    si3, set3 = chosen("B3", kind)
    sc2 = {j: np.load(SCD / f"B2_{j}_{kind}_V.npy") for j in range(3)}
    S3 = np.load(SCD / f"B3_{si3}_{kind}_V.npy")
    C_ = (sub_["grp"] == "C").to_numpy()
    def h3(Sc):
        return E2.hit_arrays(Sc[qk_], tr_)["h3"]
    for nm, hh in ((f"B2 as published (setting {si2}: {set2})", h3(sc2[si2])), ("B2 with minimum 10 tickets (setting 1)", h3(sc2[1])), (f"B3 as published (setting {si3}: {set3})", h3(S3))):
        rows.append({"target": kind, "method": nm, "group C tickets": int(C_.sum()), "right in top 3 (group C)": int(hh[C_].sum()), "pct_C": 100 * hh[C_].mean(), "all tickets": len(hh), "right in top 3 (all)": int(hh.sum()), "pct_all": 100 * hh.mean()})
    # are B3 and B2 (min 10) the same ranking for group C?
    same = (np.argsort(-S3[qk_][C_], axis=1, kind="stable")[:, :3] == np.argsort(-sc2[1][qk_][C_], axis=1, kind="stable")[:, :3]).all(1).mean()
    rows.append({"target": kind, "method": "share of group-C tickets whose top 3 is identical, B3 and B2 with minimum 10", "pct_C": 100 * same})
pd.DataFrame(rows).to_csv(OUT / "q6a_b3_vs_b2_group_c.csv", index=False)
print(pd.DataFrame(rows).to_string())
