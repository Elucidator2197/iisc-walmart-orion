"""Step 21-N items 4 (saved rows), 5, 6 and 7: tables read from saved CSVs and the saved KG ticket tables. Nothing is scored or trained.

Run:  PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/READ_ONLY_21N_scripts/n4567_lookups.py
Writes reports/read_only_21n/item4_saved_rows.csv, item5_input_pruning_overlap.csv, item6_fix_type_bases.csv, item7_ticket_sets.csv
"""
from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd

R = Path("reports")
OUT = R / "read_only_21n"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------------------------- item 4: the saved rows behind the three statements
rows = []
t1 = pd.read_csv(R / "direct_v1/table1_named_correctly.csv")
t1 = t1[(t1.issue == "TOTAL") & (t1.scope == "all tickets")].set_index("method")
d1 = pd.read_csv(R / "direct_v1/table2_paired_differences.csv")
d1 = d1[(d1.issue == "TOTAL") & (d1.group == "top3") & (d1.measure == "tickets") & (d1.scope == "all tickets")].set_index("contrast")
for a, b in (("A3r", "A1"), ("A3", "A1")):
    c = f"{a} minus {b}"
    rows.append({"statement": "readings add tickets named right (top 3)", "source": "reports/direct_v1 (frame_v3b, direct_v1)", "after": a, "before": b, "before_count": t1.loc[b, "top3_tickets"], "before_lo": t1.loc[b, "top3_tickets_lo"],
                 "before_hi": t1.loc[b, "top3_tickets_hi"], "after_count": t1.loc[a, "top3_tickets"], "after_lo": t1.loc[a, "top3_tickets_lo"], "after_hi": t1.loc[a, "top3_tickets_hi"], "difference": d1.loc[c, "a_minus_b"],
                 "diff_lo": d1.loc[c, "lo"], "diff_hi": d1.loc[c, "hi"], "out_of": int(t1.loc[a, "scorable_tickets"])})
t2 = pd.read_csv(R / "issue_b2/table2_named_correctly.csv")
t2 = t2[(t2.issue == "TOTAL") & (t2.group == "top3") & (t2.scope == "all tickets")].set_index("method")
d2 = pd.read_csv(R / "issue_b2/table3_differences.csv")
d2 = d2[(d2.issue == "TOTAL") & (d2.group == "top3") & (d2.measure == "tickets") & (d2.scope == "all tickets") & (d2.algo == "XGBoost") & (d2.contrast == "A3 minus A1")].iloc[0]
rows.append({"statement": "readings add tickets named right (top 3)", "source": "reports/issue_b2 (frame_v3, XGBoost, week-scaled A3)", "after": "A3 XGBoost", "before": "A1 XGBoost", "before_count": t2.loc["A1 XGBoost", "tickets"],
             "before_lo": t2.loc["A1 XGBoost", "tickets_lo"], "before_hi": t2.loc["A1 XGBoost", "tickets_hi"], "after_count": t2.loc["A3 XGBoost", "tickets"], "after_lo": t2.loc["A3 XGBoost", "tickets_lo"],
             "after_hi": t2.loc["A3 XGBoost", "tickets_hi"], "difference": d2["a_minus_b"], "diff_lo": d2["lo"], "diff_hi": d2["hi"], "out_of": 1359})
m1 = pd.read_csv(R / "issue_b2/m1_fleet_flag_curve.csv")
m1 = m1[(m1.flag_share_pct == 5.0) & (m1.ranking == "probability")].set_index("method")
m6 = pd.read_csv(R / "issue_b2/m6_full_fleet_check.csv")
m6 = m6[(m6.flag_share_pct == 5.0) & (m6.ranking == "probability")].drop_duplicates("method").set_index("method")
e1 = pd.read_csv(R / "direct_v1/early_warning_fleet_flag.csv")
e1 = e1[(e1.flag_share_pct == 5.0) & (e1.ranking == "probability")].set_index("method")
for src, tab, a, b in (("reports/issue_b2 M1 (frame sample, frame_v3, XGBoost)", m1, "A4 XGBoost", "A3 XGBoost"), ("reports/issue_b2 M6 (whole fleet, frame_v3, XGBoost)", m6, "A4 xgboost", "A3 xgboost"),
                       ("reports/direct_v1 early warning (frame sample, frame_v3b)", e1, "A4", "A3"), ("reports/direct_v1 early warning (frame sample, frame_v3b)", e1, "A4", "A3r")):
    rows.append({"statement": "ticket history adds tickets at 5% (fleet flag)", "source": src, "after": a, "before": b, "before_count": tab.loc[b, "tickets_caught"], "before_lo": tab.loc[b, "tickets_caught_lo"],
                 "before_hi": tab.loc[b, "tickets_caught_hi"], "after_count": tab.loc[a, "tickets_caught"], "after_lo": tab.loc[a, "tickets_caught_lo"], "after_hi": tab.loc[a, "tickets_caught_hi"],
                 "difference": tab.loc[a, "tickets_caught"] - tab.loc[b, "tickets_caught"], "diff_lo": np.nan, "diff_hi": np.nan, "out_of": int(tab.loc[a, "tickets_scorable"])})
pd.DataFrame(rows).to_csv(OUT / "item4_saved_rows.csv", index=False)

# ---------------------------------------------------------------------------------------------- item 5: input pruning rules and their overlap (frame_v3b)
d = pd.read_csv("docs/build_log/FRAME_V3B_INPUTS.csv")
x = d[d.decision == "dropped"].copy()
r = x["reason"].fillna("")
rules = {"exact copy of another input": r.str.contains("exact copy"), "over 90% empty (training or validation)": r.str.contains("over 90%"), "constant (or no value at all)": r.str.contains("constant"),
         "source has no value in 6 or more weeks of W16-W36": r.str.contains("source has no value"), "no input value for any row of some Saturday weeks": r.str.contains("no input value for any row")}
M = pd.DataFrame(rules)
out5 = [{"rule": k, "inputs_hit": int(M[k].sum())} for k in M]
four = list(M.columns[:4])
out5.append({"rule": "SUM of the four rules (74+55+46+30)", "inputs_hit": int(M[four].sum().sum())})
out5.append({"rule": "SUM of all five rules", "inputs_hit": int(M.sum().sum())})
out5.append({"rule": "inputs dropped (union of the rules)", "inputs_hit": len(x)})
out5.append({"rule": "inputs hit by 2 or more of the four rules", "inputs_hit": int((M[four].sum(1) >= 2).sum())})
out5.append({"rule": "overlap = sum of the four minus union (extra hits)", "inputs_hit": int(M[four].sum().sum() - len(x))})
out5.append({"rule": "inputs dropped by the fifth rule only", "inputs_hit": int((M.iloc[:, 4] & ~M[four].any(axis=1)).sum())})
pd.DataFrame(out5).to_csv(OUT / "item5_input_pruning_overlap.csv", index=False)
combo = M.apply(lambda s: " + ".join(k for k in M.columns if s[k]), axis=1).value_counts().rename("inputs").reset_index().rename(columns={"index": "rules_that_fired", 0: "rules_that_fired"})
combo.columns = ["rules_that_fired", "inputs"]
combo.to_csv(OUT / "item5_input_pruning_combinations.csv", index=False)

# ---------------------------------------------------------------------------------------------- item 6: fix-type bases of Driver reinstall
t = pd.read_parquet("results/kg_v1/tickets/tickets.parquet", columns=["tk", "resolved", "t5"])
a = pd.read_parquet("results/kg_v2/fixtypes/assignments.parquet", columns=["tk", "fixtype"])
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv")
nm, words = dict(zip(lab.fixtype, lab.name)), dict(zip(lab.name, lab.words))
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
x = t[t.t5.astype(bool)].merge(a, on="tk")
x["ft"] = x.fixtype.map(nm)
x["resolved"] = pd.to_datetime(x["resolved"])
sets = [("A. kg_v2 fix-type table: all Driver reinstall tickets with a fix type (50 types, resolved up to " + str(x.resolved.max().date()) + ")", x),
        ("B. A without the 9 generic types (41 types)", x[~x.ft.isin(GENERIC)]),
        ("C. B and resolved before 29 Aug 00:00 = the worked-example base (GraphH, 41 types)", x[(~x.ft.isin(GENERIC)) & (x.resolved < pd.Timestamp("2026-08-29"))])]
out6 = []
for name, s in sets:
    vc = s.ft.value_counts()
    out6.append({"base": name, "tickets": len(s), "FT25_tickets": int((s.ft == "FT25").sum()), "FT25_share": (s.ft == "FT25").sum() / len(s), "FT25_rank": int(vc.index.get_loc("FT25") + 1),
                 "top_fix_type": vc.index[0], "top_fix_type_words": words[vc.index[0]], "top_tickets": int(vc.iloc[0]), "top_share": vc.iloc[0] / len(s), "second": vc.index[1], "second_share": vc.iloc[1] / len(s)})
pd.DataFrame(out6).to_csv(OUT / "item6_fix_type_bases.csv", index=False)
xs = sets[0][1]
gen = xs[xs.ft.isin(GENERIC)].ft.value_counts()
pd.DataFrame({"generic_fix_type": gen.index, "driver_reinstall_tickets": gen.to_numpy()}).to_csv(OUT / "item6_generic_types_dropped.csv", index=False)
late = xs[(~xs.ft.isin(GENERIC)) & (xs.resolved >= pd.Timestamp("2026-08-29"))].ft.value_counts().head(6)
pd.DataFrame({"fix_type_resolved_29Aug_or_later": late.index, "tickets": late.to_numpy()}).to_csv(OUT / "item6_resolved_after_29aug.csv", index=False)

# ---------------------------------------------------------------------------------------------- item 7: the two ticket sets
g = pd.read_csv(R / "reconcile_v1/label_given_issue.csv")
k = pd.read_csv(R / "kg_final/table_4_5_given_true_issue.csv")
k = k[(k.issue == "TOTAL") & (k.measure == "hit_at_3") & k.method.isin(["B1", "B3"])]
out7 = []
for _, r_ in g[(g.method.isin(["B1", "B3"]))].iterrows():
    out7.append({"where": "dashboard Results page (reports/reconcile_v1/label_given_issue.csv)", "method": r_.method, "target": r_.target, "tickets": int(r_.tickets_issue_in_top3_with_label), "label_in_top3": int(r_.label_in_top3), "percent": r_.pct})
for _, r_ in k.iterrows():
    out7.append({"where": "thesis Table 4.5 (reports/kg_final/table_4_5_given_true_issue.csv, GraphH)", "method": r_.method, "target": "fix" if "fix" in r_.target else "team", "tickets": int(r_.tickets), "label_in_top3": int(r_.tickets_with_right_label_in_top3),
                 "percent": 100 * r_.value})
pd.DataFrame(out7).to_csv(OUT / "item7_ticket_sets.csv", index=False)
print("done")
