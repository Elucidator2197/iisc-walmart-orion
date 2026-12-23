"""Builds docs/build_log/ALLPC_SPLIT_V1.md from reports/allpc_split_v1/*.csv (no value typed by hand).
Run: .venv/bin/python -I docs/build_log/ALLPC_SPLIT_V1_scripts/render_split.py"""
from pathlib import Path
import pandas as pd, numpy as np
ROOT = Path(__file__).resolve().parents[3]
O = ROOT / "reports" / "allpc_split_v1"
N = lambda v: "" if pd.isna(v) else f"{int(round(v)):,}"
def md(df):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "|".join("---" for _ in df.columns) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(str(v) for v in r) + " |")
    return "\n".join(out)
def typ(row):
    return ", ".join(f"{k} {N(row[k])}" for k in ["Windows", "Mac", "VM"])
pt = pd.read_csv(O / "pc_type_counts.csv").set_index("item")
L = []; add = L.append
add("# ALLPC_SPLIT_V1: counts for the new split, ALL PCs\n")
add("Written for the project owner. Read only: no model, no data change, no readings of W38 or later (tickets of W38-W43 are counted only; readings are read only to count PCs with 7+ reading days before the Saturdays W22-W37, days up to Fri 11 Sep). "
    "No PC name, serial, user name, ticket number or ticket text in this file or in `reports/allpc_split_v1/`. Script `docs/build_log/ALLPC_SPLIT_V1_scripts/split_counts.py` (counts) and `render_split.py` (this file); scratch deleted.\n")
add("**Definitions.** A ticket belongs to the ISO week of its opened date (W22 = Mon 25 May - Sun 31 May; the Saturday of week w is the reference day of its PC rows). Blocks: history W05-W21; development W22-W37; fold 1 train W22-W27 / check W28-W31; "
    "fold 2 train W22-W31 / check W32-W34; fold 3 train W22-W34 / check W35-W37; final train W22-W33, calibration W34-W37, test W38-W42; W43 and later (opened from Mon 19 Oct to 28 Oct, which includes ISO W44 = 26-28 Oct) dropped. "
    "**Hours** = resolved minus opened as recorded, summed, uncapped; a ticket with no resolved time is a ticket without hours (its count is given). **Population** = Windows + Mac + VM together. "
    "**Issues** = `issue_rules.py` with the proposed changes C1-C10 (read from `p3b_proposal.py`; counts equal ALLPC_EDA_V1: Network 2,140, Slow 6,408, Component failure 2,093, Freezing 1,390, Battery 638 before the short-name drop), short-name links dropped. "
    "The 10 predicted issues = the proposed set of `configs/issues_allpc_proposal.yaml`; fixed order = by tickets that fit the issue in development W22-W37, then Network (watch), then the rest (whole-unit replacement, Monitor, PC offline, Memory), by the same count. Each ticket is counted once, under its first issue in that order.\n")
add("## Table 1. Funnel (tickets and hours)\n")
F = pd.read_csv(O / "table1_funnel.csv")
rows = []
for r in F.itertuples():
    d = r._asdict()
    rows.append({"step": r.step, "tickets": N(F.loc[r.Index, "tickets whole period"]), "no resolved time": N(F.loc[r.Index, "no resolved whole period"]), "hours": N(F.loc[r.Index, "hours whole period"]),
                 "removed: tickets": N(F.loc[r.Index, "removed tickets whole period"]), "removed: no resolved": N(F.loc[r.Index, "removed no resolved whole period"]), "removed: hours": N(F.loc[r.Index, "removed hours whole period"])})
add("Whole period (31 Jan - 28 Oct):\n"); add(md(pd.DataFrame(rows)) + "\n")
for blk in ["development W22-W37", "test W38-W42"]:
    rows = [{"step": r.step, "tickets": N(F.loc[r.Index, f"tickets {blk}"]), "no resolved time": N(F.loc[r.Index, f"no resolved {blk}"]), "hours": N(F.loc[r.Index, f"hours {blk}"]),
             "removed: tickets": N(F.loc[r.Index, f"removed tickets {blk}"]), "removed: hours": N(F.loc[r.Index, f"removed hours {blk}"])} for r in F.itertuples()]
    add(f"{blk}:\n"); add(md(pd.DataFrame(rows)) + "\n")
add(f"PC types: step d (readings before the ticket, every registry group) - Windows 77,952, Mac 33,478, VM 10,408, retired 9,719, other 114, no profile 18; step e removes the retired, other and no-profile PCs; step f removes {N(pt.loc['P_before_short_name_drop_by_type','Mac']-pt.loc['P_used_by_type','Mac'])} Mac and {N(pt.loc['P_before_short_name_drop_by_type','Windows']-pt.loc['P_used_by_type','Windows'])} Windows tickets. P used: {typ(pt.loc['P_used_by_type'])}.\n")
add("## Table 2. P by kind (each ticket once; P used = short-name links dropped)\n")
K = pd.read_csv(O / "table2_p_by_kind.csv")
for what, lab in (("tickets", "tickets"), ("hours", "hours"), ("no resolved", "tickets with no resolved time")):
    cols = [c for c in K.columns if c.startswith(what + " ")]
    d = K[["kind"] + cols].copy()
    d.columns = ["kind"] + [c[len(what) + 1:] for c in cols]
    for c in d.columns[1:]:
        d[c] = d[c].map(N)
    add(f"{lab}:\n"); add(md(d) + "\n")
add(f"PC types (P used): {typ(pt.loc['P_used_by_type'])}.\n")
add("## Table 3. Per issue, each ticket once under its first issue (fixed order)\n")
T = pd.read_csv(O / "table3_per_issue_each_once.csv")
cols = ["whole period", "history W05-W21", "development W22-W37", "fold 1 check W28-W31", "fold 2 check W32-W34", "fold 3 check W35-W37", "final train W22-W33", "calibration W34-W37", "test W38-W42", "dropped W43+"]
order = list(dict.fromkeys(zip(T.group, T.issue)))
for v, lab in (("tickets", "tickets"), ("hours", "hours (uncapped)"), ("no_resolved_time", "tickets with no resolved time")):
    p = T.pivot_table(index=["group", "issue"], columns="block", values=v, aggfunc="first")[cols].loc[order].reset_index()
    for c in cols:
        p[c] = p[c].map(N)
    add(f"{lab}:\n"); add(md(p) + "\n")
add("Other blocks (fold train blocks) are in `table3_per_issue_each_once.csv`. Every ticket that fits an issue (not once), whole period / development / test: `table3b_per_issue_every_issue_it_fits.csv`.\n")
add(f"PC types: the 15 device issues each once - {typ(pt.loc['fifteen_device_issues_once_by_type'])}.\n")
add("## Table 4. The 10 predicted issues together (each ticket once)\n")
d = pd.read_csv(O / "table4_ten_predicted_together.csv")
d2 = pd.DataFrame({"block": d["block"], "tickets": d["tickets_10_predicted"].map(N), "no resolved time": d["no_resolved_time"].map(N), "hours": d["hours"].map(N), "P tickets in block": d["P_tickets_in_block"].map(N), "share of P tickets": (100 * d["share_of_P_tickets"]).map(lambda v: f"{v:.1f}%")})
add(md(d2) + "\n")
add(f"PC types: {typ(pt.loc['ten_by_type'])}.\n")
add("## Table 5. Cases per issue (PC-Saturdays with a ticket of the issue in the next 7 days; PCs with 7+ reading days in the 43 days before the Saturday)\n")
c = pd.read_csv(O / "table5_cases.csv")
sets = ["fold 1 train W22-W27", "fold 1 check W28-W31", "fold 2 train W22-W31", "fold 2 check W32-W34", "fold 3 train W22-W34", "fold 3 check W35-W37", "final train W22-W33", "calibration W34-W37"]
p = c.pivot_table(index=["group", "issue"], columns="set", values="cases", aggfunc="first")[sets]
u = c.pivot_table(index=["group", "issue"], columns="set", values="under_30", aggfunc="first")[sets]
ordr = [("rows", "(eligible PC-Saturday rows)")] + [o for o in order if o[0] != "total"] + [("total", "any of the 10 predicted")]
pp = p.loc[ordr].copy(); uu = u.loc[ordr]
out = pd.DataFrame({s: [N(v) + (" <30" if bool(f) else "") for v, f in zip(pp[s], uu[s])] for s in sets}); out.insert(0, "issue", [i for _, i in ordr])
add(md(out) + "\n")
add("'<30' = under 30 cases. A case is a PC-Saturday of the set with a ticket of the issue (counted under every issue it fits) opened from that Saturday to the next Friday; the label window of the last Saturday of a block runs into the next block (no purge applied). Tickets of W38 and later are used only as labels of the W37 Saturday (opened 12-18 Sep, W37-W38).\n")
add(f"PC types: eligible PCs at the Saturday of W37 - {typ(pt.loc['eligible_pcs_at_Saturday_W37_by_type'])}; cases of any of the 10 in the final train - {typ(pt.loc['cases_any_of_10_final_train_by_type'])}.\n")
(ROOT / "docs" / "build_log" / "ALLPC_SPLIT_V1.md").write_text("\n".join(L) + "\n")
(O / "README.md").write_text("# reports/allpc_split_v1\n\nAggregate tables of the ALLPC_SPLIT_V1 counts (no identifiers). Read docs/build_log/ALLPC_SPLIT_V1.md.\n\n" + "\n".join(f"- `{p.name}`" for p in sorted(O.glob('*.csv'))) + "\n")
print("ok")
