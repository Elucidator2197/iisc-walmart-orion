"""Writes docs/build_log/FINAL_V1.md part 1 (block 1 of step 22-W) from reports/final_v1/<period>/*.csv. Run: PYTHONPATH=src .venv/bin/python docs/build_log/FINAL_V1_scripts/make_md_block1.py"""
import json
from pathlib import Path

import pandas as pd

R = Path("reports/final_v1")
PER = [("validation", "Validation W32-W36 (reference)"), ("test", "Test W37-W41"), ("test_w38_w41", "Test W38-W41 alone")]
f0 = lambda x: f"{x:,.0f}"
f1 = lambda x: f"{x:,.1f}"
ci = lambda r, c="tickets_predicted": f"{r[c]:,.0f} [{r['lo']:,.0f}, {r['hi']:,.0f}]"


def md(df):
    cols = list(df.columns)
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for _, r in df.iterrows():
        s += "| " + " | ".join(str(r[c]) for c in cols) + " |\n"
    return s


out = []
w = out.append
w("# FINAL_V1: step 22-W, final score on test (part 1: direct model, lists, ROC, figure data)\n")
w("Written 5 Nov 2026. Off VPN, no new pulls, no git, no tests, no gate, no `make audit`. Company data only: no PC name, serial, user name, ticket number or ticket text; PCs are written \"PCs\". Contest `final_v1`; frozen setup `configs/final_setup.yaml` (written before any test row was read). Live weeks W42-W43 were not scored.\n")
w("**What was scored.** The saved direct A4 boosters and the last-4-weeks isotonic functions (`results/direct_daily_v1/models/weekly_A4/`), no refit. The same code path scored the five validation Saturdays first: all 1,446,092 PC-Saturday scores equal the saved ones (largest difference 0.0, `reports/final_v1/part0_direct_reproduction.json`). Then the five test Saturdays (12, 19, 26 Sep, 3, 10 Oct: 289,583 / 290,291 / 290,694 / 291,952 / 293,197 PCs) were scored once. The list rule decided on validation in Part 0(c): one fleet list ranked by each PC's highest calibrated chance.\n")
w("**Definition (RECONCILE_V1, reproduced exactly in Part 0(b)).** Base = scorable tickets of the 8 issues (the PC was scored on that Saturday) opened day 1 to day 7 after a Saturday; predicted = the PC is on that Saturday's list AND one of the ticket's issues is in the PC's top 3 (issues already open are never offered). Hours = resolved minus opened, no cap; a ticket with no resolved time counts as a ticket with no hours (their count is given). Intervals: 95%, 1,000 PC resamples, paired for differences. Validation keeps the RECONCILE cut (tickets opened before 12 Sep, so W36 has days 1-6); test has full days 1-7 for all five Saturdays (tickets opened up to 17 Oct; the ticket table was pulled up to 28 Oct, so recent tickets may still be open).\n")
w("**The scorer and ticket set of every number:** direct A4 weekly scores (isotonic last 4 training weeks), first-round PCs, tickets of the 8 issues opened day 1-7 after each Saturday. Comparable only within this file.\n")
base = {}
for p, lab in PER:
    l = pd.read_csv(R / p / "lists.csv")
    n = pd.read_csv(R / p / "naming.csv")
    base[p] = (l, n)
# headline
w("## Headline: validation against test\n")
rows = []
for p, lab in PER:
    l, n = base[p]
    d = n[(n.method == "direct") & (n.scope == "all")].iloc[0]
    row = {"period": lab, "base tickets": f0(d.tickets), "right issue in top 3": f"{d.top3_tickets:,.0f} ({d.top3_pct:.1f}%)", "right issue first": f"{d.first_tickets:,.0f} ({d.first_pct:.1f}%)"}
    for s in (0.25, 1.0, 5.0):
        r = l[(l.list_pct == s) & (l.method.str.startswith("frozen"))].iloc[0]
        row[f"predicted {s:g}% list"] = f"{r.tickets_predicted:,.0f} ({r.pct_of_base_tickets:.1f}%)"
    rows.append(row)
w(md(pd.DataFrame(rows)))
# 1 naming
w("## Item 1: naming, the right issue in the PC's top 3 and first (direct and the best simple rule: the PC's last 3 issues)\n")
for p, lab in PER:
    n = pd.read_csv(R / p / "naming.csv")
    t = pd.DataFrame({"method": n.method, "scope": n.scope, "tickets": n.tickets.map(f0), "hours": n.hours.map(f0), "no resolved time": n.tickets_without_resolved_time,
                      "top 3: tickets [95%]": [f"{r.top3_tickets:,.0f} [{r.top3_lo:,.0f}, {r.top3_hi:,.0f}]" for r in n.itertuples()], "top 3 %": n.top3_pct.map(f1), "top 3 hours": n.top3_hours.map(f0),
                      "first: tickets [95%]": [f"{r.first_tickets:,.0f} [{r.first_lo:,.0f}, {r.first_hi:,.0f}]" for r in n.itertuples()], "first %": n.first_pct.map(f1), "first hours": n.first_hours.map(f0)})
    w(f"### {lab}\n")
    w(md(t))
    q = pd.read_csv(R / p / "naming_per_issue.csv")
    q = pd.DataFrame({"issue": q.issue, "tickets": q.tickets, "hours": q.hours.map(f0), "direct top 3": q.direct_top3, "hours of correct": q.direct_top3_hours.map(f0), "direct first": q.direct_first, "hours of correct (first)": q.direct_first_hours.map(f0),
                      "rule top 3": q.rule_top3, "rule hours": q.rule_top3_hours.map(f0), "rule first": q.rule_first})
    w("Per issue (each ticket once, under its first issue in training order):\n")
    w(md(q))
# 3 lists
w("## Item 3: alerts, every PC scored each Saturday\n")
w("Rule lists: \"most tickets\" = PCs ranked by the number of tickets of the 8 issues in the last 90 days, \"lowest free disk\" = highest used disk share in the 7 days before; each list names the issues by its own rule (the PC's last 3 issues; the disk list names Disk space / storage first, then the PC's last issues). Ties: random (seed 0). Random = random PCs naming 3 random issues (expected value). Precision = share of alerts (PC-Saturdays on the list) that were followed by a ticket whose issue was in the PC's top 3; the last column counts any ticket of the 8 issues.\n")
for p, lab in PER:
    l = base[p][0]
    t = pd.DataFrame({"list": l.list_pct.map(lambda x: f"{x:g}%"), "method": l.method, "alerts a week": l.alerts_per_week.map(f0),
                      "tickets predicted [95%]": [f"{r.tickets_predicted:,.0f} [{r.lo:,.0f}, {r.hi:,.0f}]" if pd.notna(r.lo) else f"{r.tickets_predicted:,.1f}" for r in l.itertuples()],
                      "% of tickets": l.pct_of_base_tickets.map(f1), "hours": l.hours_predicted.map(f0), "median days of warning": l.median_days_of_warning.map(lambda x: "" if pd.isna(x) else f"{x:g}"),
                      "precision": l.precision_alerts_with_predicted_ticket.map(lambda x: f"{100*x:.2f}%"), "any-ticket share": l.precision_alerts_with_any_ticket.map(lambda x: "" if pd.isna(x) else f"{100*x:.2f}%"),
                      "direct minus this [95%]": [f"{r.direct_minus_this:+,.0f} [{r.diff_lo:+,.0f}, {r.diff_hi:+,.0f}]" if pd.notna(getattr(r, 'direct_minus_this', float('nan'))) else "" for r in l.itertuples()]})
    w(f"### {lab}\n")
    w(md(t))
    li = pd.read_csv(R / p / "lists_per_issue.csv")
    pv = li.pivot(index="issue", columns="list_pct", values=["base_tickets", "predicted", "predicted_hours"])
    t2 = pd.DataFrame({"issue": [DSN for DSN in li[li.list_pct == 1.0].issue], "base tickets": li[li.list_pct == 1.0].base_tickets.to_numpy(), "base hours": li[li.list_pct == 1.0].base_hours.map(f0).to_numpy()})
    for s in (0.1, 0.25, 1.0, 5.0):
        x = li[li.list_pct == s]
        t2[f"{s:g}%: predicted (hours)"] = [f"{a:,.0f} ({b:,.0f})" for a, b in zip(x.predicted, x.predicted_hours)]
    w("Per issue (frozen list, each ticket once under its first issue):\n")
    w(md(t2))
    e = pd.read_csv(R / p / "lists_without_tower_repeats.csv")
    t3 = pd.DataFrame({"list": e.list_pct.map(lambda x: f"{x:g}%"), "scope": e.scope, "base tickets": e.base_tickets, "predicted [95%]": [f"{r.tickets_predicted:,.0f} [{r.lo:,.0f}, {r.hi:,.0f}]" for r in e.itertuples()], "% of base": e.pct_of_base.map(f1),
                       "hours predicted": e.hours_predicted.map(f0)})
    w("Without the tower model's PCs and without repeat tickets (tickets removed from the base and the predicted; the list is not refilled):\n")
    w(md(t3))
# 5 ROC
w("## Item 5: ROC-AUC and average precision per issue\n")
w("Rows = PC-Saturdays where the issue is not already open; label = the PC had a ticket with that issue day 1-7 after the Saturday; score = the calibrated chance.\n")
rr = {}
for p, lab in PER:
    rr[p] = pd.read_csv(R / p / "roc_ap.csv")
t = pd.DataFrame({"issue": rr["validation"].issue})
for p, lab in PER:
    t[f"{lab}: tickets"] = rr[p].with_ticket.to_numpy()
    t[f"{lab}: ROC-AUC"] = rr[p].roc_auc.map(lambda x: f"{x:.3f}").to_numpy()
    t[f"{lab}: AP"] = rr[p].average_precision.map(lambda x: f"{x:.4f}").to_numpy()
w(md(t))
w("## Item 6: figure data (aggregates only)\n")
w("`reports/figures_data/final_v1/<period>/` with `gain_curve.csv` (direct, the two rule lists, random; 0.1% steps to 10%, then 1% steps), `warning_days.csv` (days 1-7 at 1% and 5%), `calibration.csv` (10 equal-count bins by calibrated chance per issue and pooled) and `missed_tickets.csv` (all -> scorable -> on the list -> predicted -> first choice at 1% and 5%), for `validation`, `test` and `test_w38_w41`.\n")
for p, lab in PER:
    m = pd.read_csv(Path("reports/figures_data/final_v1") / p / "missed_tickets.csv")
    t = pd.DataFrame({"list": m.pct_pcs_alerted.map(lambda x: f"{x:g}%"), "stage": m.stage, "tickets": m.tickets, "% of all": m.pct_of_all_tickets.map(f1), "hours": m.hours.map(f0), "no resolved time": m.tickets_without_resolved_time})
    w(f"### Funnel, {lab}\n")
    w(md(t))
    wd = pd.read_csv(Path("reports/figures_data/final_v1") / p / "warning_days.csv")
    t = wd.pivot(index="days_of_warning", columns="pct_pcs_alerted", values="tickets_predicted").reset_index()
    t.columns = ["days of warning", "1% list", "5% list"]
    w(f"Days of warning (tickets predicted by day after the Saturday), {lab}:\n")
    w(md(t))
    c = pd.read_csv(Path("reports/figures_data/final_v1") / p / "calibration.csv")
    c = c[c.scope == "all issues pooled"]
    t = pd.DataFrame({"bin": c.bin, "rows": c.rows.map(f0), "mean chance": c.mean_chance.map(lambda x: f"{100*x:.4f}%"), "observed rate": c.observed_rate.map(lambda x: f"{100*x:.4f}%"), "rows with a ticket": c.rows_with_ticket})
    w(f"Calibration, pooled over issues (10 equal-count bins), {lab}:\n")
    w(md(t))
Path("docs/build_log/FINAL_V1.md").write_text("\n".join(out))
print("written", len("\n".join(out)))
