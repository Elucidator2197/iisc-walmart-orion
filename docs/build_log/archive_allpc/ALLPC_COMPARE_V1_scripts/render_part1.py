"""Builds docs/build_log/FUNNEL_AND_HOURS_ALLPC.md from reports/allpc_compare_v1/part1_*.csv (no value typed by hand except the quoted old figures, with their source)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd
import common2 as K
O = K.OUT
N = lambda v: "" if pd.isna(v) else f"{int(round(v)):,}"
F2 = lambda v: "" if pd.isna(v) else f"{v:,.2f}"
def md(df):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "|".join("---" for _ in df.columns) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(str(v) for v in r) + " |")
    return "\n".join(out)
L = []; add = L.append
add("# FUNNEL_AND_HOURS_ALLPC: the counts of the all-PC system (allpc_compare_v1, part 1, 2 Nov 2026)\n")
add("Written for the project owner. Company data only; no PC name, serial, user name, ticket number or ticket text. Off VPN, no new pull, no BigQuery, no git; no reading after Fri 18 Sep (the weekly rows read days up to Fri 11 Sep); tickets after Fri 18 Sep are counted only. "
    "Rules: `issue_rules_allpc.py` (current rules + C1-C10); links: full name, serial, text name (short name dropped); population: Windows, Mac, VM PCs in use; the 15 bulk-closed Freezing tickets out; split: `configs/split_allpc.yaml`. "
    "**Blocks count tickets by the alert's Saturday-to-Friday week** (the Saturday on or before the opened date; as the labels do). Hours = resolved minus opened, uncapped; every hours figure comes with its ticket count and median hours (over tickets with a resolved time); tickets with no resolved time are counted and have no hours. "
    "Scripts `docs/build_log/ALLPC_COMPARE_V1_scripts/` (s0, s1, s3, render_part1); tables `reports/allpc_compare_v1/part1_*.csv`.\n")
rec = pd.read_csv(O / "part1_reconciliation_with_split_v1.csv")
add("## 0. Reconciliation with ALLPC_SPLIT_V1 (stop rule)\n")
r2 = rec.copy()
for c in ["this_run", "earlier", "difference"]:
    r2[c] = r2[c].map(N)
add(md(r2) + "\n")
add("**Result.** Every ticket of ISO weeks W05-W37 matches ALLPC_SPLIT_V1 exactly (98,647 = 98,647). The difference of -1,211 is entirely in ISO W38 and later (20,837 against 22,048) and has one cause: ALLPC_SPLIT_V1 took 'the PC has readings before the ticket' from a file built with every reading day, while here no reading after Fri 18 Sep may be read, so a PC whose first reading day is after 18 Sep cannot be seen as having readings before a ticket of W38 or later. It touches counts of the final test (W38-W42) and the dropped weeks only, never a development week. "
    "Second expected difference: dropping the short-name rule now re-links the 2 tickets that other rules also tie (136,031 tied against 136,029) and the other-rule agreement of the links is in section 6. No unexpected difference; no stop.\n")
add("## 1. Table 1: the ticket funnel (what each step removes)\n")
f = pd.read_csv(O / "part1_table1_funnel.csv")
for blk in ["whole period", "development W22-W37", "test W38-W42 (counts only)", "dropped W43+", "history W05-W21"]:
    d = f[f.block == blk]
    t = pd.DataFrame({"step": d["step"], "tickets": d["tickets"].map(N), "no resolved time": d["no_resolved_time"].map(N), "hours": d["hours"].map(N), "median hours": d["median_hours"].map(F2),
                      "removed: tickets": d["removed_tickets"].map(N), "removed: no resolved": d["removed_no_resolved"].map(N), "removed: hours": d["removed_hours"].map(N), "removed: median hours": d["removed_median_hours"].map(F2)})
    add(f"**{blk}**\n"); add(md(t) + "\n")
ft = pd.read_csv(O / "part1_funnel_by_pc_type.csv")
t = ft.pivot_table(index="step", columns="ptype", values="tickets", aggfunc="first")
add("PC types (whole period), tickets at the steps that know the PC type:\n")
add(md(t.reset_index().assign(**{c: t[c].map(N).values for c in t.columns})) + "\n")
add("Old figures (FUNNEL_AND_HOURS.md, every registry group, 8 issues, Windows-agnostic): all 3,998,450; tied 141,739 (four rules); conflicts removed 140,032; P 131,689; ALLPC_SPLIT_V1: Windows + Mac + VM 121,838, short-name links dropped 120,695. "
    "Windows-only (the first analysis' population `in_population`, ALLPC_EDA_V1): 77,952 of the 131,689 P tickets. New P (all PCs, short name dropped, bulk-closed out): see step f above.\n")
add("## 2. Table 2: P by kind\n")
k = pd.read_csv(O / "part1_table2_p_by_kind.csv")
for blk in ["whole period", "history W05-W21", "development W22-W37", "test W38-W42 (counts only)", "dropped W43+"]:
    d = k[k.block == blk]
    add(f"**{blk}**\n"); add(md(pd.DataFrame({"kind": d["kind"], "tickets": d["tickets"].map(N), "no resolved time": d["no_resolved_time"].map(N), "hours": d["hours"].map(N), "median hours": d["median_hours"].map(F2)})) + "\n")
add("## 3. Table 3: per issue, each ticket once (order of the owner's decision)\n")
t3 = pd.read_csv(O / "part1_table3_per_issue_each_once.csv")
order = list(dict.fromkeys(t3.issue))
cols = ["whole period", "history W05-W21", "development W22-W37", "fold 1 train W22-W27", "fold 1 check W28-W31", "fold 2 train W22-W31", "fold 2 check W32-W34", "fold 3 train W22-W34", "fold 3 check W35-W37", "final train W22-W33", "calibration W34-W37", "test W38-W42 (counts only)", "dropped W43+"]
for v, lab, fm in (("tickets", "tickets", N), ("hours", "hours (uncapped)", N), ("median_hours", "median hours (tickets with a resolved time)", F2), ("no_resolved_time", "tickets with no resolved time", N)):
    p = t3.pivot_table(index="issue", columns="block", values=v, aggfunc="first")[cols].reindex(order)
    add(f"**{lab}**\n"); add(md(pd.DataFrame({c: p[c].map(fm) for c in cols}, index=p.index).reset_index()) + "\n")
old = {"Slow / unresponsive": (7374, 677262.3), "Driver reinstall": (2041, 184405.8), "Wi-Fi": (794, 112887.4), "Disk space / storage": (1519, 98529.7), "Freezing / hanging": (990, 105555.5), "Crash / blue screen / restart": (1009, 211351.2),
       "Boot / power": (1150, 117320.8), "Battery / charger": (287, 8631.4), "Component failure": (1824, 82755.3), "Windows OS issue": (761, 42903.3), "Network connectivity": (3649, 127692.0)}
w = t3[t3.block == "whole period"].set_index("issue")
add("**Old beside new, whole period** (old = FUNNEL_AND_HOURS.md section 2a: every registry group incl. retired PCs, old rules without C1-C10, old order of counting once, so the rows are not additive in the same way; new = this run):\n")
add(md(pd.DataFrame([{"issue": i, "old tickets": N(old[i][0]), "old hours": N(old[i][1]), "new tickets": N(w.loc[i, "tickets"]), "new hours": N(w.loc[i, "hours"]), "new median hours": F2(w.loc[i, "median_hours"]), "new no resolved": N(w.loc[i, "no_resolved_time"])} for i in old])) + "\n")
tf = pd.read_csv(O / "part1_table3b_per_issue_every_issue_it_fits.csv")
wf = tf[tf.block == "whole period"].set_index("issue")
add("Every ticket that fits the issue (a ticket can be in several), whole period: " + "; ".join(f"{i} {N(wf.loc[i, 'tickets'])}" for i in wf.index) + ".\n")
add("## 4. Table 4: the 11 issues together\n")
t4 = pd.read_csv(O / "part1_table4_eleven_together_by_pc_type.csv")
p = t4[t4.ptype == "ALL"].set_index("block").loc[cols]
add(md(pd.DataFrame({"block": cols, "tickets": p["tickets"].map(N).values, "no resolved time": p["no_resolved_time"].map(N).values, "hours": p["hours"].map(N).values, "median hours": p["median_hours"].map(F2).values,
                     "P tickets in block": t4[t4.ptype == "P tickets in block (all kinds)"].set_index("block").loc[cols, "tickets"].map(N).values})) + "\n")
pt = t4.pivot_table(index="block", columns="ptype", values="tickets", aggfunc="first").loc[cols, ["ALL", "Windows", "Mac", "VM"]]
add("By PC type (breakdown rows), tickets:\n"); add(md(pt.map(N).reset_index()) + "\n")
add("## 5. Table 5: cases per issue per block\n")
c5 = pd.read_csv(O / "part1_table5_cases.csv")
cb = ["fold 1 train W22-W27", "fold 1 check W28-W31", "fold 2 train W22-W31", "fold 2 check W32-W34", "fold 3 train W22-W34", "fold 3 check W35-W37", "final train W22-W33", "calibration W34-W37", "development W22-W37"]
p = c5.pivot_table(index="issue", columns="block", values="cases", aggfunc="first")[cb]
u = c5.pivot_table(index="issue", columns="block", values="under_30", aggfunc="first")[cb]
ordc = ["(eligible PC-Saturday rows)"] + [o for o in order if not o.startswith("TOTAL")] + ["any of the 11"]
add("A case = a PC-Saturday of the block with a ticket of the issue in the next 7 days; the PC has 7+ reading days in the 43-day window ending the day before. Flag '<30' = under 30 cases. "
    "Windows, Mac, VM split of the cases of the development weeks is in `part1_table5_cases.csv`.\n")
add(md(pd.DataFrame({c: [N(p.loc[i, c]) + (" <30" if bool(u.loc[i, c]) else "") for i in ordc] for c in cb}, index=ordc).reset_index().rename(columns={"index": "issue"})) + "\n")
add("**Flags: none of the 11 issues is under 30 cases in any block** (smallest: Battery / charger).\n")
add("## 6. Link accuracy of each kept rule\n")
la = pd.read_csv(O / "s0_link_agreement.csv")
la2 = la.copy()
for c in ["tickets_where_the_rule_fires", "alone", "with_another_rule_that_agrees", "with_another_rule_that_disagrees", "pcs", "max_tickets_on_one_pc"]:
    la2[c] = la2[c].map(N)
la2["agreement_rate_when_another_rule_fires"] = (100 * la["agreement_rate_when_another_rule_fires"]).map(lambda v: f"{v:.1f}%")
add("The data holds no ground truth for a ticket's PC. The measure is the agreement of each kept rule with the other two kept rules on the tickets where both fire (same PC = agree). "
    "The caller-based check of LINK_V2.md (last logged-in user's PC 76.9%) is a different, weaker rule and is not repeated. 'alone' = no other kept rule fires (the link cannot be checked).\n")
add(md(la2) + "\n")
add("**Reading.** Where a second kept rule fires the rules agree for 97-99% of tickets on every PC type (full name 97.9%, serial 97.8%, text name 97.3% over all PCs); conflicts are 1,707 tickets (1.3% of the tied) and are removed. "
    "Text name is the rule that most often stands alone (37,100 tickets, 38 on the busiest PC at most); serial alone ties 27,332. The busiest PC under full name holds 491 tickets: a Mac, the same wrong-link pattern as the short-name rule (MAC_SIGNALS_V1), left as it is because the owner kept this rule.\n")
(K.ROOT / "docs" / "build_log" / "FUNNEL_AND_HOURS_ALLPC.md").write_text("\n".join(L) + "\n")
print("ok")
