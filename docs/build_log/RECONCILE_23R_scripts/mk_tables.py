"""23-R: write markdown fragments (pipe tables) from the saved CSVs so the document copies numbers instead of retyping them."""
import pandas as pd, numpy as np
from pathlib import Path
R = Path("reports/reconcile_23r"); F = Path("reports/reconcile_23r/_md"); F.mkdir(exist_ok=True)
def tbl(df):
    h = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "|".join("---" for _ in df.columns) + "|\n"
    return h + "\n".join("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r) + " |" for r in df.itertuples(index=False)) + "\n"
f1 = lambda x: f"{x:,.1f}"
# fix types
t = pd.read_csv(R / "fix_types_50_groups.csv")
t["top issue (first issue, training-week tickets)"] = [f"{a} ({b:.0%})" if isinstance(a, str) and a else "" for a, b in zip(t.top_issue_first_issue, t.top_issue_share)]
o = t[["id", "generic_name", "category", "notes_used_to_form_groups_training_weeks", "all_assigned_notes_W05_W36", "top issue (first issue, training-week tickets)"]]
o.columns = ["id", "generic name", "category", "training-week notes (groups formed on)", "all assigned notes W05-W36", "top issue"]
(F / "fix_types.md").write_text(tbl(o))
# end to end
e = pd.read_csv(R / "e2e_ranker_vs_b3.csv"); d = pd.read_csv(R / "e2e_ranker_minus_b3.csv")
def e2e(target, choices, tset):
    x = e[(e.target == target) & (e.choices == choices) & (e.ticket_set == tset)]
    dd = d[(d.target == target) & (d.choices == choices) & (d.ticket_set == tset)].set_index("list_pct")
    rows = []
    for s in sorted(x.list_pct.unique()):
        b = x[(x.list_pct == s) & (x.method == "B3")].iloc[0]; r = x[(x.list_pct == s) & (x.method != "B3")].iloc[0]; df = dd.loc[s]
        rows.append({"list": f"{s:g}%", "predicted in set": int(b.predicted_in_set), "B3: tickets [95%]": f"{int(b.right_issue_and_label_in_top3)} [{b.lo:.0f}, {b.hi:.0f}]", "B3: hours": f"{b.hours:,.0f}",
                     "ranker: tickets [95%]": f"{int(r.right_issue_and_label_in_top3)} [{r.lo:.0f}, {r.hi:.0f}]", "ranker: hours": f"{r.hours:,.0f}",
                     "ranker minus B3, tickets [95%]": f"{int(df.ranker_minus_B3_tickets):+d} [{df.lo:+.0f}, {df.hi:+.0f}]", "ranker minus B3, hours [95%]": f"{df.hours_diff:+,.0f} [{df.hours_lo:+,.0f}, {df.hours_hi:+,.0f}]"})
    return tbl(pd.DataFrame(rows))
(F / "e2e_fix_skip9_all.md").write_text(e2e("fix type", "skip the 9 note-only types", "all tickets with a known label"))
(F / "e2e_fix_all41_all.md").write_text(e2e("fix type", "all 41 types", "all tickets with a known label"))
(F / "e2e_fix_all41_real.md").write_text(e2e("fix type", "all 41 types", "tickets whose own fix type is a real fix"))
(F / "e2e_team_all.md").write_text(e2e("team", "all 205 teams", "all tickets with a known label"))
(F / "e2e_team_real.md").write_text(e2e("team", "all 205 teams", "tickets whose own fix type is a real fix"))
# rq3
r = pd.read_csv(R / "rq3_real_fix_headline.csv"); dd = pd.read_csv(R / "rq3_real_fix_differences.csv")
def rq(target, tset, group):
    x = r[(r.target == target) & (r.ticket_set == tset) & (r.group == group)]
    rows = []
    for m in x.method.unique():
        a = x[(x.method == m) & (x.measure == "in top 3")].iloc[0]; b = x[(x.method == m) & (x.measure == "first")].iloc[0]
        rows.append({"method": m, "right in top 3": f"{int(a.right)} = {a.pct:.1f}% [{a.lo:.1f}, {a.hi:.1f}]", "right first": f"{int(b.right)} = {b.pct:.1f}% [{b.lo:.1f}, {b.hi:.1f}]"})
    return tbl(pd.DataFrame(rows))
def rqd(target, tset, group):
    x = dd[(dd.target == target) & (dd.ticket_set == tset) & (dd.group == group)]
    rows = [{"paired difference": c, "in top 3 (points)": "{:+.1f} [{:+.1f}, {:+.1f}] ({:+.0f} tickets)".format(*x[(x.comparison == c) & (x.measure == "in top 3")][["difference_points", "lo", "hi", "tickets_difference"]].iloc[0]),
             "first (points)": "{:+.1f} [{:+.1f}, {:+.1f}] ({:+.0f} tickets)".format(*x[(x.comparison == c) & (x.measure == "first")][["difference_points", "lo", "hi", "tickets_difference"]].iloc[0])} for c in x.comparison.unique()]
    return tbl(pd.DataFrame(rows))
for gname, g in (("all", "all"), ("A", "group A (past ticket, same issue)"), ("B", "group B (past tickets, none on this issue)"), ("C", "group C (no past ticket)")):
    n = int(r[(r.target == "fixtype") & (r.ticket_set == "real fixes only") & (r.group == g)].tickets.iloc[0])
    (F / f"rq3_{gname}.md").write_text(f"**{g}: {n} tickets**\n\n" + rq("fixtype", "real fixes only", g) + "\n" + rqd("fixtype", "real fixes only", g))
(F / "rq3_all970.md").write_text(rq("fixtype", "all with known fix type", "all") + "\n" + rqd("fixtype", "all with known fix type", "all"))
(F / "rq3_team.md").write_text(rq("team", "all with known team", "all") + "\n" + rqd("team", "all with known team", "all"))
# model A
m = pd.read_csv(R / "modelA_populations.csv"); m["pct"] = m.pct.map(lambda x: f"{x:.3g}%"); m["model_A"] = m.model_A.map("{:,}".format); m["of"] = m.of.map("{:,}".format)
(F / "modelA.md").write_text(tbl(m[["population", "measure", "model_A", "of", "pct"]]))
y = pd.read_csv(R / "modelA_yearly_hours.csv")
yy = pd.DataFrame({"list": [f"{s:g}%" for s in y.list_pct], "set": y.set, "predicted tickets": y.predicted, "hours in 34 days [95%]": [f"{a:,.0f} [{b:,.0f}, {c:,.0f}]" for a, b, c in zip(y.hours_34_days, y.hours_lo, y.hours_hi)],
                   "hours per year (x 52 / 4.857) [95%]": [f"{a:,.0f} [{b:,.0f}, {c:,.0f}]" for a, b, c in zip(y.hours_per_year_52_weeks, y.per_year_lo, y.per_year_hi)]})
(F / "modelA_yearly.md").write_text(tbl(yy))
ft = pd.read_csv(R / "fix_type_top_share_per_issue.csv"); ft["top_share"] = ft.top_share.map("{:.1%}".format); ft["second_share"] = ft.second_share.map("{:.1%}".format); ft["share_FT02_FT33_FT39"] = ft.share_FT02_FT33_FT39.map("{:.1%}".format)
(F / "toptypes.md").write_text(tbl(ft[["population", "issue", "tickets_with_type", "top_type", "top_count", "top_share", "second", "second_share", "share_FT02_FT33_FT39"]]))
dr = pd.read_csv(R / "modelA_driver_validation_by_fix_type.csv").head(5); dr["share"] = dr.share.map("{:.1%}".format)
(F / "modelA_driver_types.md").write_text(tbl(dr))
print(sorted(p.name for p in F.glob("*.md")))
