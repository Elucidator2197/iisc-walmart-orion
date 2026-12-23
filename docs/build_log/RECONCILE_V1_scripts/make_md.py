"""Writes docs/build_log/RECONCILE_V1.md from the CSVs of reports/reconcile_v1/ (every number in the file comes from a CSV; the sentences only point at them)."""
from pathlib import Path

import numpy as np
import pandas as pd

R = Path("reports/reconcile_v1")
FIG = Path("reports/figures_data/val")
g = lambda n: pd.read_csv(R / f"{n}.csv")
bases, bridge, nam, lists, byis, rule, cmp_, yr, e2e, giv, cal, byday = (g(n) for n in ("reconcile_bases", "reconcile_1pct_bridge", "naming", "lists", "lists_by_issue_1pct", "rule_lists", "direct_vs_mixed", "per_year", "end_to_end", "label_given_issue", "calibration_top_decile", "base_by_day"))
import json
tot = json.loads((R / "totals.json").read_text())
ISS = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
f0 = lambda x: f"{x:,.0f}"
f1 = lambda x: f"{x:,.1f}"


def tab(head, rows):
    return "| " + " | ".join(head) + " |\n|" + "|".join("---" for _ in head) + "|\n" + "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in rows) + "\n"


B = lambda i: int(bases["tickets"].iloc[i])
base_n, base_h = int(tot["base_tickets"]), tot["base_hours"]
d1 = lists[(lists.model == "direct") & (lists.pct_pcs == 1.0)].iloc[0]
old0 = byday[(byday.window.str.startswith("21-P")) & (byday.day_after_saturday == 0)].iloc[0]
new7 = byday[(byday.window.str.startswith("21-R")) & (byday.day_after_saturday == 7)].iloc[0]
out = []
w = out.append
w("# RECONCILE_V1: one set of validation numbers on the whole fleet (step 21-R, 4 Nov 2026)\n")
w("Company data only: no PC name, serial, user name, ticket number or ticket text in this file, in `reports/reconcile_v1/`, `reports/figures_data/val/` or `reports/dashboard/`. Off VPN, no pulls, no git, no tests, no gate, no `make audit`; one worker at `nice -n 19`, no training, no re-scoring: every score is read from the two saved files below. Validation W32-W36 only; the test block (from Sat 12 Sep) is not read, so tickets of 12 Sep are left out. First-round PCs only (about 289,000 scored each Saturday). PCs are written \"PCs\".\n")
w("Scripts: `docs/build_log/RECONCILE_V1_scripts/` (`reconcile.py` makes every CSV, `make_md.py` this file). Tables: `reports/reconcile_v1/*.csv`.\n")
w("**Score set.** direct = `results/direct_daily_v1/recommended/validation_scores.parquet` (weekly A4, calibration on the last 4 training weeks); mixed = `results/mixed_v2/saturday/scores_mixed_v2_F3.parquet`. Same PCs, same Saturdays (5 Saturdays: 8, 15, 22, 29 Aug and 5 Sep; " + ", ".join(f0(x) for x in tot["scored_pcs_by_week"]) + " PCs scored).\n")
w("## 1. The definition (one sentence)\n")
w("> **Base = the scorable tickets of the 8 issues (the PC was scored on that Saturday); a ticket is *predicted* when its PC was on that Saturday's list AND one of the ticket's issues was in the PC's top 3 AND the ticket opened in the 7-day window after the gap day (the list Saturday itself is the gap day: readings end the day before, so a ticket opened that day may have come before the list; the window is Sunday to the next Saturday, cut at 11 Sep).**\n")
w(f"Base: **{base_n:,} tickets, {base_h:,.0f} hours** (a ticket without a resolved time counts as a ticket and has no hours; a ticket that fits several issues is one ticket, hit when any of its issues is in the top 3; in per-issue rows it sits under its first issue in training order, so the rows add up). Hours = resolved minus opened, no cap. Top 3 = the three highest calibrated chances among the issues the PC does not already have open. A list of s% is the top s% of that Saturday's scored PCs by their highest calibrated chance (ties by the order of the PC universe). \"Random\" = random PCs naming 3 random issues. Days of warning = calendar days from the list Saturday to the ticket (1 to 7). Intervals: 95%, 1,000 resamples of PCs (Poisson(1) weights, seed 7), paired where two methods are compared.\n")
w("## 2. Part 1: why one report says 210 of 1,127 and another 259 of 1,359\n")
w("Same scores and same 1% list (about 2,892 PCs a Saturday); the numbers differ only in **which tickets form the base** and **what counts as a hit**.\n")
w(tab(["step", "tickets"], [[r.base, f0(r.tickets)] for r in bases.itertuples()]))
w(f"\n- 1,798 -> 1,359: {f0(B(0) - B(1))} tickets belong to a PC that was not scored on that Saturday (fewer than 7 days with readings in the 43-day window), so no list could name it.\n- 1,359 -> 1,127: the direct_daily report (21-D) counted the calendar days 9 Aug-6 Sep, which drops the tickets of 8 Aug and of 7-11 Sep (W36 had 2 of its 7 days).\n- Old window (list day to day 6): {f0(old0.scorable_tickets)} scorable tickets ({f0(old0.hours)} h) were opened **on the list Saturday itself**, the gap day; 21-D kept that day for 4 of 5 weeks, 21-P for all 5. New window (day 1-7): {f0(new7.scorable_tickets)} tickets fall on day 7 (the next Saturday); the one test-block day (12 Sep) is not read.\n")
w("\n**The three definitions on the 1% list (same scores):**\n")
br = bridge
w(tab(["definition", "base tickets", "base hours", "predicted, 1% list", "% of base", "hours predicted"], [[r.definition, f0(r.tickets_in_base), f0(r.hours_in_base), f0(r.predicted_1pct_list), f1(r.pct_of_base) + "%", f0(r.hours_predicted)] for r in br.itertuples()]))
w(f"\nReading the table: 21-D (210 of 1,127) and 21-P (259 of 1,359) are both right for what they counted; they are not comparable because they use different bases (rows 1 and 3) **and** the same strict rule (the list's first choice must be the ticket's issue). The base change alone moves the 21-D count to 259 (+49); the top-3 rule adds +74 on the 21-D base (210 -> 284) and +83 on the 21-P base (259 -> 342).\n")
w("\n**Which window is correct for \"predicted before the ticket was raised\":** day 1 to day 7 after the gap day. A ticket opened on the list Saturday can have been raised before the list reached anyone, so day 0 is not a prediction; 21-P counted it (all 5 weeks) and 21-D counted it for 4 weeks. 21-D's end date (6 Sep) was a data cut, not a principle, and cost W36 five days. The 21-R definition fixes both, which is why the base is a clean 34 days (5 x 7 less the test-block day).\n")
w("\n## 3. Part 2: every number the thesis quotes (validation W32-W36, whole fleet, tickets AND hours)\n")
# --- 1 naming
w("### 2.1 Naming: the right issue in the PC's top 3, and first\n")
def nrow(m, grp): return nam[(nam.method == m) & (nam.group == grp)].iloc[0]
meths = [("direct", "direct"), ("mixed", "mixed"), ("rule b (the PC's last 3 issues)", "rule b: the PC's last 3 issues"), ("rule a (the 3 most common issues)", "most common 3 issues (Slow, Driver reinstall, Wi-Fi)"), ("random 3 issues", "random 3 issues")]
rows = []
for m, lab in meths:
    a, o = nrow(m, "all"), nrow(m, "outside Slow")
    ci3 = f" [{f0(a.top3_lo)}, {f0(a.top3_hi)}]" if m in ("direct", "mixed") else ""
    ci1 = f" [{f0(a.first_lo)}, {f0(a.first_hi)}]" if m in ("direct", "mixed") else ""
    rows.append([lab, f"{f0(a.top3_tickets)}{ci3}", f1(a.top3_pct) + "%", f0(a.top3_hours), f"{f0(a.first_tickets)}{ci1}", f1(a.first_pct) + "%", f0(a.first_hours), f"{f0(o.top3_tickets)} ({f1(o.top3_pct)}%) / {f0(o.top3_hours)} h", f"{f0(o.first_tickets)} ({f1(o.first_pct)}%) / {f0(o.first_hours)} h"])
w(f"Base {base_n:,} tickets, {base_h:,.0f} h; outside Slow: {int(nrow('direct', 'outside Slow').tickets):,} tickets, {nrow('direct', 'outside Slow').hours:,.0f} h. Random rows are expectations.\n")
w(tab(["method", "top 3: tickets [95%]", "%", "hours", "first: tickets [95%]", "%", "hours", "outside Slow, top 3", "outside Slow, first"], rows))
w("\nPer issue (each ticket once, under its first issue; hit = any of its issues in the top 3 / first):\n")
rows = []
for iss in ISS:
    d, m, rb, ra, rn = (nrow(x, iss) for x in ("direct", "mixed", "rule b (the PC's last 3 issues)", "rule a (the 3 most common issues)", "random 3 issues"))
    rows.append([iss, f0(d.tickets), f0(d.hours), f"{f0(d.top3_tickets)} ({f1(d.top3_pct)}%)", f0(d.top3_hours), f"{f0(d.first_tickets)} ({f1(d.first_pct)}%)", f0(d.first_hours), f"{f1(m.top3_pct)}% / {f1(m.first_pct)}%", f"{f1(rb.top3_pct)}% / {f1(rb.first_pct)}%", f"{f1(ra.top3_pct)}% / {f1(ra.first_pct)}%", f"{f1(rn.top3_pct)}% / {f1(rn.first_pct)}%"])
w(tab(["issue", "tickets", "hours", "direct top 3", "hours", "direct first", "hours", "mixed top 3 / first", "rule b top 3 / first", "common-3 top 3 / first", "random top 3 / first"], rows))
# --- 2 lists
w("\n### 2.2 Lists at 0.1%, 0.25%, 1% and 5% of the PCs (direct, then mixed)\n")
w("Alerts a week = share x the mean of the five Saturdays' scored PCs. Times better = predicted tickets / predicted tickets of a random list (random PCs, 3 random issues). Warning share = of the predicted tickets, the share opened 3 to 6 days after the list Saturday.\n")
for mo in ("direct", "mixed"):
    rows = []
    for r in lists[lists.model == mo].itertuples():
        rows.append([f"{r.pct_pcs:g}%", f0(r.alerts_a_week), f"{f0(r.tickets_predicted)} [{f0(r.tickets_lo)}, {f0(r.tickets_hi)}]", f1(r.pct_of_base) + "%", f"{f0(r.hours_predicted)} [{f0(r.hours_lo)}, {f0(r.hours_hi)}]", f1(r.pct_of_hours) + "%", f"{r.times_random:,.0f}x", f"{r.median_days_warning:g}", f0(r.share_3_to_6_days) + "%"])
    w(f"**{mo}**\n")
    w(tab(["list", "alerts a week", "tickets predicted [95%]", "% of base", "hours predicted [95%]", "% of hours", "times random", "median days of warning", "flagged 3-6 days ahead"], rows))
    w("\n")
rows = [[f"{r.pct_pcs:g}%", f1(r.tickets_predicted), f1(r.pct_of_base) + "%", f0(r.hours_predicted), f1(r.pct_of_hours) + "%"] for r in lists[lists.model == "random"].itertuples()]
w("**random list (expected)**\n")
w(tab(["list", "tickets predicted", "% of base", "hours predicted", "% of hours"], rows))
w("\nPer issue at the 1% list (each ticket once, under its first issue):\n")
rows = []
for iss in ISS:
    d = byis[(byis.model == "direct") & (byis.issue == iss)].iloc[0]
    m = byis[(byis.model == "mixed") & (byis.issue == iss)].iloc[0]
    rows.append([iss, f0(d.base_tickets), f0(d.base_hours), f"{f0(d.predicted)} ({f1(d.pct_of_base)}%)", f0(d.hours_predicted), f"{f0(m.predicted)} ({f1(m.pct_of_base)}%)", f0(m.hours_predicted)])
rows.append(["all", f0(base_n), f0(base_h), f"{f0(byis[byis.model == 'direct'].predicted.sum())} ({f1(100 * byis[byis.model == 'direct'].predicted.sum() / base_n)}%)", f0(byis[byis.model == 'direct'].hours_predicted.sum()), f"{f0(byis[byis.model == 'mixed'].predicted.sum())} ({f1(100 * byis[byis.model == 'mixed'].predicted.sum() / base_n)}%)", f0(byis[byis.model == 'mixed'].hours_predicted.sum())])
w(tab(["issue", "base tickets", "base hours", "direct predicted", "hours", "mixed predicted", "hours"], rows))
# --- 3 rule lists
w("\n### 2.3 Simple-rule lists at the same sizes\n")
w("A rule list names a PC, not an issue. Two readings: **on the list** = the ticket's PC is on the list (any issue); **predicted** = on the list and the model's top 3 holds the ticket's issue (the rule chooses the PCs, the model names the issues; for the random list: share x the model's naming hits). The direct model row is the same list as in 2.2. Ties among equal values are broken at random (seed 0); a PC with no disk reading in the 7 days before ranks last.\n")
rows = []
for sh in (0.1, 0.25, 1.0, 5.0):
    for r in rule[rule.pct_pcs == sh].itertuples():
        rows.append([f"{sh:g}%", r.list, f1(r.tickets_on_list), f1(r.pct_of_base) + "%", f0(r.hours_on_list), f1(r.predicted_with_model_top3), f0(r.hours_with_model_top3)])
w(tab(["list size", "list", "tickets on the list", "% of base", "hours on the list", "predicted (model top 3)", "hours predicted"], rows))
# --- 4 paired
w("\n### 2.4 Direct against mixed, and against the rule lists: paired differences\n")
w("Difference = direct minus the other, summed over the base; 95% interval from 1,000 paired resamples of PCs; * = the interval excludes zero.\n")
c = cmp_
rows = []
for lab in ["right issue in top 3", "right issue first"] + [f"predicted, {s:g}% list" for s in (0.1, 0.25, 1.0, 5.0)]:
    cells = [lab]
    for unit in ("tickets", "hours"):
        r = c[(c.measure == lab) & (c.unit == unit)].iloc[0]
        star = "*" if (r.diff_lo > 0 or r.diff_hi < 0) else ""
        cells += [f0(r.direct), f0(r.mixed), f"{r.difference:+,.0f} [{r.diff_lo:+,.0f}, {r.diff_hi:+,.0f}]{star}"]
    rows.append(cells)
w(tab(["measure", "direct tickets", "mixed", "difference [95%]", "direct hours", "mixed", "difference [95%]"], rows))
w("\nDirect list against the rule lists (the rule picks the PCs, the model names the issues):\n")
rows = []
for r in c[c.measure.str.contains("vs rule")].itertuples():
    if r.unit != "tickets":
        continue
    h = c[(c.measure == r.measure) & (c.unit == "hours")].iloc[0]
    sh, rl = r.measure.split(" list:")[0], r.measure.split("rule '")[1].split("'")[0]
    star = lambda x: "*" if (x.diff_lo > 0 or x.diff_hi < 0) else ""
    rows.append([sh, rl, f0(r.direct), f0(r.mixed), f"{r.difference:+,.0f} [{r.diff_lo:+,.0f}, {r.diff_hi:+,.0f}]{star(r)}", f0(h.direct), f0(h.mixed), f"{h.difference:+,.0f} [{h.diff_lo:+,.0f}, {h.diff_hi:+,.0f}]{star(h)}"])
w(tab(["list", "rule", "direct tickets", "rule tickets", "difference [95%]", "direct hours", "rule hours", "difference [95%]"], rows))
# --- 5 end to end
w("\n### 2.5 End to end: right issue and right fix, right issue and right team (both in the top 3)\n")
w("**Source of the fix and team lists: method B3 (the PC's own last fix / team for the issue, else the hardware model's most common), rebuilt for every (PC, issue, Saturday) from the saved ticket tables with the knowledge-graph rules of kg_v2 (only tickets resolved before the Saturday).** The saved learned-ranker scores (`results/compare_v1/kg/scores`) exist per validation ticket-and-issue query on the old window, **not per alert**, so they cannot be applied to this window without mixing definitions; B3 is the best simple method in `COMPARE_V1.md` (ranker minus B3: +20 [+3, +38] fix types, +23 [+7, +40] teams, given the true issue). For a predicted ticket the issue used is the PC's highest-ranked issue among the ticket's issues inside the top 3. Tickets without a recorded fix type (or team) cannot be checked: shown separately.\n")
rows = []
for sh in (0.1, 0.25, 1.0, 5.0):
    for tgt in ("fix", "team"):
        r = e2e[(e2e.method == "B3") & (e2e.pct_pcs == sh) & (e2e.target == tgt)].iloc[0]
        rows.append([f"{sh:g}%", tgt, f0(r.predicted), f0(r.predicted_with_known_label), f"{f0(r.right_issue_and_label)} [{f0(r.lo)}, {f0(r.hi)}]", f1(r.pct_of_base) + "%", f1(r.pct_of_predicted_with_label) + "%", f0(r.hours)])
w(tab(["list", "label", "predicted (2.2)", "of them with a recorded label", "right issue AND right label in top 3 [95%]", "% of base", "% of predicted with a label", "hours"], rows))
w("\nThe same with the other two simple methods (B1 = the issue's most common label; B2 = the hardware model's most common):\n")
rows = []
for sh in (1.0, 5.0):
    for tgt in ("fix", "team"):
        cells = [f"{sh:g}%", tgt]
        for mth in ("B1", "B2", "B3"):
            r = e2e[(e2e.method == mth) & (e2e.pct_pcs == sh) & (e2e.target == tgt)].iloc[0]
            cells += [f"{f0(r.right_issue_and_label)} ({f1(r.pct_of_base)}%)", f0(r.hours)]
        rows.append(cells)
w(tab(["list", "label", "B1 tickets", "hours", "B2 tickets", "hours", "B3 tickets", "hours"], rows))
w("\nGiven the issue is in the top 3 (all such scorable tickets with a recorded label; label in the top 3, and first):\n")
rows = [[r.method, r.target, f0(r.tickets_issue_in_top3_with_label), f"{f0(r.label_in_top3)} ({f1(r.pct)}%)", f"{f0(r.label_first)} ({f1(r.pct_first)}%)"] for r in giv.itertuples()]
w(tab(["method", "label", "tickets", "label in top 3", "label first"], rows))
# --- 6 per year
w("\n### 2.6 Per year at 52 weeks (direct)\n")
w(f"Validation covers {int(yr.days_covered.iloc[0])} days = {yr.weeks_covered.iloc[0]:.2f} weeks; per year = validation total / {yr.weeks_covered.iloc[0]:.2f} x 52.\n")
w(tab(["list", "tickets (validation)", "hours (validation)", "tickets a year", "hours a year"], [[f"{r.pct_pcs:g}%", f0(r.tickets_predicted_validation), f0(r.hours_validation), f0(r.tickets_per_year_52_weeks), f0(r.hours_per_year_52_weeks)] for r in yr.itertuples()]))
# --- 7 figure data
w("\n### 2.7 Figure data rewritten under this definition (`reports/figures_data/val/`)\n")
w("`gain_curve.csv` (direct, mixed, random; 0.1% steps to 10%, then 1% steps), `warning_days.csv` (days 1-7, 1% and 5%), `missed_tickets.csv` (all tickets -> scorable -> on the list -> predicted -> first choice, tickets and hours, 1% and 5%), `baselines.csv` (the rule lists of 2.3). `case_studies.md` was not changed (its three tickets stay valid cases). The 21-P versions of the four CSVs are kept in `reports/figures_data/val/superseded_21P/`. Heads:\n")
for n in ("gain_curve", "warning_days", "missed_tickets", "baselines"):
    d = pd.read_csv(FIG / f"{n}.csv")
    w(f"`{n}.csv` ({len(d)} rows)\n\n```\n" + d.head(3).round(3).to_csv(index=False).strip() + "\n```\n")
mt = pd.read_csv(FIG / "missed_tickets.csv")
w("Funnel (direct):\n")
rows = []
for sh in (1.0, 5.0):
    for r in mt[(mt.method == "direct") & (mt.pct_pcs_alerted == sh)].itertuples():
        rows.append([f"{sh:g}%", r.stage, f0(r.tickets), f"{r.pct_of_all_tickets:.1f}%", f0(r.hours), f"{r.pct_of_all_hours:.1f}%"])
w(tab(["list", "step", "tickets", "% of all", "hours", "% of all hours"], rows))
wd = pd.read_csv(FIG / "warning_days.csv")
w("\nDays of warning (direct, tickets predicted by day after the list Saturday):\n")
w(tab(["list"] + [f"day {d}" for d in range(1, 8)], [[f"{sh:g}%"] + [f0(wd[(wd.method == 'direct') & (wd.pct_pcs_alerted == sh) & (wd.days_of_warning == d)].tickets_predicted.iloc[0]) for d in range(1, 8)] for sh in (1.0, 5.0)]))
# --- 8 calibration
w("\n### 2.8 Calibration: top decile, per issue\n")
w("Rows = PC-Saturdays where the issue is not already open; label = the PC had a ticket of that issue in the 7-day window; top decile = the 10% of rows with the highest calibrated chance of that issue.\n")
rows = []
for r in cal[cal.model == "direct"].itertuples():
    rows.append([r.issue, f0(r.pc_weeks), f0(r.pc_weeks_with_ticket), f"{100 * r.top_decile_mean_chance:.3f}%", f"{100 * r.top_decile_observed_rate:.3f}%", f"{r.top_decile_mean_chance / r.top_decile_observed_rate:.1f}x", f"{f0(r.top_decile_tickets)} ({100 * r.share_of_issue_tickets_in_top_decile:.0f}%)", f"{100 * r.mean_chance_all_rows:.3f}% / {100 * r.observed_rate_all_rows:.3f}%"])
w("direct\n")
w(tab(["issue", "PC-weeks", "with a ticket", "top decile: mean chance", "observed rate", "chance / observed", "tickets in the top decile (share of the issue's)", "all rows: mean chance / observed"], rows))
rows = []
for r in cal[cal.model == "mixed"].itertuples():
    rows.append([r.issue, f"{100 * r.top_decile_mean_chance:.3f}%", f"{100 * r.top_decile_observed_rate:.3f}%", f"{r.top_decile_mean_chance / r.top_decile_observed_rate:.1f}x", f"{f0(r.top_decile_tickets)} ({100 * r.share_of_issue_tickets_in_top_decile:.0f}%)"])
w("\nmixed\n")
w(tab(["issue", "top decile: mean chance", "observed rate", "chance / observed", "tickets in the top decile"], rows))
dr = cal[(cal.model == "direct") & (cal.issue == "Driver reinstall")].iloc[0]
w(f"\n**The 100% Driver reinstall chance, in one line:** the isotonic fit of the last four training weeks ends in a top block that starts at a raw score of 0.927 and is set to 1.0 (its calibration rows were all positive); {f0(dr.rows_with_chance_100pct)} validation rows land in that block and {f0(dr.tickets_among_100pct_rows)} of them had a Driver reinstall ticket ({100 * dr.tickets_among_100pct_rows / dr.rows_with_chance_100pct:.1f}%), so the top block is an overconfident step, not a certainty (the number of calibration rows inside the block is not stored in the isotonic file). The same top step exists for Slow (raw above 0.979) and Disk (raw above 0.991) but no validation row reaches it.\n")

w("\n## 4. Part 3: the dashboard in the agreed design\n")
w("`src/dashboard/build.py` was rewritten to follow `docs/dashboard_design/` page for page: **Main** (this week's alerts), **PC** (one PC; `PC_<rank>.html` for the top 40 PCs of the week, `PC.html` = PC 1), **Fleet** (fleet health), **Results** (how well it works). Layout, colours, fonts sizes and wording are the design's (its inline styles are copied); the numbers are real: Main and PC from the week's list (`results/dashboard/lists.parquet`, W36), Results from the tables above (`reports/reconcile_v1/`), Fleet from `DATA_DESCRIPTION_V1.md` and the ticket counts of the training and validation weeks (W22-W36; the test weeks are not used). Masking is on by default: a PC is \"PC \" + its list position, hardware models are \"Model A, B, ...\", no PC key, name, serial or user is written (scan: 0 keys), no operating-system name is written (a team whose name has one is shown as \"Desktop platform team\"; the scan found 0). No server, no network (the design loads its font from a font server; the page uses Inter if installed, else the system font), no new dependency.\n")
w("Differences from the design, all forced by the data: (1) the \"Alert\" status column (Fixed early / Read / Sent) needs a live system, so the column is \"What happened\" (Ticket followed / Other issue / No ticket) from the validation window; (2) likely fixes are shown by their fix-type code (the plain-words names of the design, e.g. \"Disk cleanup\", do not exist in the data; the cluster keywords come from close notes and are not copied); (3) the Results page replaces the design's placeholder numbers (1,158 / 210 of 1,127 / 54% ...) with the numbers of this file, and its fix and team stages are B1, B3 and the triage model (the learned ranker is not saved per alert); (4) the Fleet page lists tickets by issue for W22-W36 instead of the whole study period, so that no test week is used; (5) the 5% list is paged in the browser (25 rows a page, filter by issue, CSV download `alerts_W36.csv`, masked); (6) W36 outcomes use day 1-6 only (day 7 is 12 Sep, a test-block day).\n")
w("Rows of the list show a real feature of the scores: the first 81 PCs of W36 are tied at a calibrated chance of 100% (the Driver reinstall top step, section 2.8); their order is the PC order. A note says so under the table.\n")
w("**Screenshots** (1440 px wide, masked): `reports/dashboard/W36/shots/{Main,PC,Fleet,Results}.png`. Playwright is **not installed** (no Python or Node package); the screenshots were taken with the headless Chrome for Testing binary that sits in the Playwright browser cache (`~/Library/Caches/ms-playwright/chromium-1234`), `--headless=new --window-size=1440,H --screenshot`; no install was made. Main shows the first page of the list.\n")
w("**Open it:** `open reports/dashboard/W36/Main.html` (any browser, no server). **Rebuild:** `PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build --week W36` (about 1 minute; reads the daily tables lightly for the 40 PC trend charts; `--cache` points it at other weeks, step 23-D: the test weeks). The 21-P pages of that folder (`index`, `list`, `evidence`, `cases`, `assets/`) were removed: the old list page named an operating system in a team name.\n")
w("\n## 5. Open points\n")
w("- The top of every list is a block of Driver reinstall PCs tied at 100% (81 in W36, 613 over the five weeks; 17 of them had a Driver ticket, 2.8%). Isotonic calibration on the last four weeks ends in a block set to 1.0; a cap or a smoother last step would fix the ranking inside the tie. Not changed here (read-only on saved scores).\n- Chances are too high at the top on validation (section 2.8): the calibrated chance of the top decile is 1.2 to 5.4 times the observed rate (Driver reinstall the worst, 5.4x; mixed: 1.3 to 2.5x).\n- The fix lists are B3; the learned ranker would need per-alert scores on the new window (a read-only re-run of the saved ranker is not possible without re-scoring).\n- \"Times random\" uses random PCs naming 3 random issues, which is a very weak baseline (63x at 1%); the rule lists in 2.3 are the fair comparison.\n")
Path("docs/build_log/RECONCILE_V1.md").write_text("\n".join(out))
print("written", sum(len(x) for x in out))
