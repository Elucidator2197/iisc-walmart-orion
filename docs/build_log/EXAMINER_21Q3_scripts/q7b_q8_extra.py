"""21-Q3 items 7 and 8 extras (saved scores and tables only): (7) paired interval of B3 minus B2 (published, minimum 5) by history group; (8b) the rows the isotonic functions are fitted on: sampled rows of training
weeks 7-10 (W28-W31) with their weights; (8c) team label status of the 1,346 base tickets under the 21-R rule (KG ticket table) and under the 'resolved before 7 Sep' rule.
Run:  EW_MIXED_CONTEST=mixed_v2 OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q3_scripts/q7b_q8_extra.py"""
import sys
sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
sys.path.insert(0, "docs/build_log/EXAMINER_21Q3_scripts")
import q_common as QC
from q_common import *
from q3_graph_common import validation_pairs, chosen, RC, SC as KSC, E2, KS
OUT3 = ROOT / "reports" / "examiner_21q3"

# ---------------------------------------------------------------- 7: B3 - B2 by group, paired
pairs = validation_pairs()
prim = (pairs.issue == pairs.prim).to_numpy()
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target", "resolved"] + [f"t{i}" for i in range(8)])
tt = t0_[t0_.any_target & t0_.resolved.notna()]
hfl, hpc, hres = tt[[f"t{i}" for i in range(8)]].to_numpy(bool), tt["pc"].to_numpy(), pd.to_datetime(tt["resolved"]).to_numpy()
by_pc = {}
for r, p_ in enumerate(hpc):
    by_pc.setdefault(p_, []).append(r)
grp = np.empty(len(pairs), dtype="U1")
for k, (p_, d_, i_) in enumerate(zip(pairs.pc.to_numpy(), pairs.day.to_numpy(), pairs.issue.to_numpy())):
    rr = by_pc.get(p_)
    past = np.asarray(rr)[hres[np.asarray(rr)] < d_] if rr else np.zeros(0, int)
    grp[k] = "A" if (len(past) and hfl[past, i_].any()) else ("B" if len(past) else "C")
pairs["group"] = grp
rows = []
for kind in ("fixtype", "team"):
    s_ = prim & (pairs[f"true_{kind}"] > -2).to_numpy()
    sb = pairs[s_].reset_index(drop=True)
    tr, q = sb[f"true_{kind}"].to_numpy(), sb["qk"].to_numpy()
    mult = E2.mult_for(sb["pc"].to_numpy())
    h5 = E2.hit_arrays(np.load(KSC / f"B2_{chosen('B2', kind)}_{kind}_V.npy")[q], tr)["h3"].astype(float)
    h10 = E2.hit_arrays(np.load(KSC / f"B2_1_{kind}_V.npy")[q], tr)["h3"].astype(float)
    h3 = E2.hit_arrays(np.load(KSC / f"B3_{chosen('B3', kind)}_{kind}_V.npy")[q], tr)["h3"].astype(float)
    for g_, nm in (("A", "A. past ticket, same issue"), ("B", "B. past tickets, none about this issue"), ("C", "C. no past ticket")):
        g = sb["group"].to_numpy() == g_
        for a, b, lab in ((h3, h5, "B3 minus B2 (published, minimum 5)"), (h3, h10, "B3 minus B2 with minimum 10"), (h10, h5, "B2 minimum 10 minus B2 minimum 5")):
            v, lo, hi = E2.interval(mult, g, a - b)
            rows.append({"target": kind, "group": nm, "tickets": int(g.sum()), "comparison": lab, "points": 100 * v, "lo": 100 * lo, "hi": 100 * hi, "tickets_difference": int(round((a - b)[g].sum()))})
R = pd.DataFrame(rows)
R.to_csv(OUT3 / "q7_b3_minus_b2_paired.csv", index=False)
print(R.round(1).to_string())

# ---------------------------------------------------------------- 8b: the rows of the isotonic fit
tr = pd.read_parquet(ROOT / "results" / "examiner_21q" / "train_rows.parquet", columns=["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(8)])
tr["any"] = tr[[f"t{i}" for i in range(8)]].any(axis=1)
rows = []
for nm, m in (("training weeks 7-10 (W28-W31): the rows the isotonic functions are fitted on", tr["wk"].isin([28, 29, 30, 31])), ("all ten training weeks (W22-W31)", tr["wk"].between(22, 31))):
    d = tr[m]
    rows.append({"rows": nm, "sampled_rows": len(d), "rows_with_a_ticket_of_the_8_issues_in_the_window": int(d["any"].sum()), "sum_of_weights": float(d["weight"].sum()), "weight_of_rows_with_a_ticket_min": float(d.loc[d["any"], "weight"].min()),
                 "weight_of_rows_with_a_ticket_max": float(d.loc[d["any"], "weight"].max()), "weight_of_rows_without_a_ticket_median": float(d.loc[~d["any"], "weight"].median()),
                 "weighted_share_with_a_ticket_pct": 100 * float(d.loc[d["any"], "weight"].sum() / d["weight"].sum()), "unweighted_share_with_a_ticket_pct": 100 * float(d["any"].mean())})
per = tr.groupby("wk").agg(sampled_rows=("weight", "size"), sum_of_weights=("weight", "sum")).reset_index()
per.to_csv(OUT3 / "q8b_rows_and_weights_per_training_week.csv", index=False)
pd.DataFrame(rows).to_csv(OUT3 / "q8b_isotonic_fit_rows.csv", index=False)
print(pd.DataFrame(rows).T.to_string()); print(per.to_string())
print("scored PCs per validation Saturday:", [W_.n for W_ in make_weeks(Base())])

# ---------------------------------------------------------------- 8c: team label status of the 1,346 base tickets
B = Base()
weeks = make_weeks(B)
TN = ticket_table(B, weeks, "new")
Tb = TN[TN["scor"]].reset_index(drop=True)
kgt = pd.read_parquet(BC.KG_TICKETS, columns=["tk", "assignment_group", "resolved"])
cls_f = json.loads((ROOT / "results" / "kgh_v1" / "alerts_w15" / "alerts_w15_all_classes.json").read_text()) if False else None
inkg = Tb["tk"].isin(set(kgt["tk"])).to_numpy()
res = pd.to_datetime(Tb["resolved"]) if "resolved" in Tb.columns else pd.Series(pd.NaT, index=Tb.index)
CUTV = pd.Timestamp("2026-09-07")
opened = pd.to_datetime(Tb["opened"])
rows = [{"set": "base tickets (21-R)", "tickets": len(Tb)},
        {"set": "in the KG ticket table (opened before 7 Sep): a team can be read", "tickets": int(inkg.sum())},
        {"set": "not in the KG ticket table (opened Mon 7 to Fri 11 Sep): no team read", "tickets": int((~inkg).sum())},
        {"set": "   of them opened 7-11 Sep", "tickets": int((opened >= CUTV).sum())},
        {"set": "resolved before 7 Sep (team label allowed by the label cut)", "tickets": int((res < CUTV).sum())},
        {"set": "resolved on or after 7 Sep", "tickets": int((res >= CUTV).sum())},
        {"set": "never resolved in the store", "tickets": int(res.isna().sum())}]
pd.DataFrame(rows).to_csv(OUT3 / "q8c_base_team_label_status.csv", index=False)
print(pd.DataFrame(rows).to_string())
