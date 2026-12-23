"""Writes docs/build_log/ISSUE_B_MEASURE_V2.md from the tables of reports/issue_b_measure_v2/ (produced by src/ew/issue_b/measure_v2.py). Read only otherwise.
Run from the project root: python3 -I docs/eda/issues/scripts/measure_v2_doc.py"""
import json
import pandas as pd

R = "reports/issue_b_measure_v2/"
T = pd.read_csv(R + "all_metrics_by_set_and_budget.csv")
ci = pd.read_csv(R + "t8_intervals_B250.csv")
pk = pd.read_csv(R + "t3b_best_budget_net_hours.csv")
per = pd.read_csv(R + "t5_per_issue_B250.csv")
ap = pd.read_csv(R + "t5b_average_precision_per_issue.csv")
rep = pd.read_csv(R + "t7_reproduction.csv")
meta = json.load(open(R + "meta.json"))
SHORT = {"r1 own tickets of the previous 28 days, most recent first": "r1 own tickets, previous 28 days", "r2 random PCs, most common training issue": "r2 random PCs, Slow",
         "r3 random PCs, random issue": "r3 random PCs, random issue"}
nm = lambda s: SHORT.get(s, s.replace("per_training_rate", "per training rate"))


def md(df):
    return ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join("" if (isinstance(v, float) and v != v) else (f"{v:,.3f}" if isinstance(v, float) and abs(v) < 10 else (f"{v:,.1f}" if isinstance(v, float) else str(v))) for v in r) + " |" for r in df.itertuples(index=False)]


L = ["# Issue B, measure v2: alert-based success and time saved (validation W32-W36)", "",
     "Written for the project team. Everything is computed by `src/ew/issue_b/measure_v2.py` from the saved round 1 validation predictions of the best random forest, XGBoost and logistic regression settings "
     f"({'; '.join(f'{a}: {s}' for a, s in meta['best_settings'].items())}); nothing was retrained and no stored result, config or code was changed. Tables as CSV: reports/issue_b_measure_v2/ and docs/build_log/ISSUE_B_MEASURE_V2.csv (every set x budget). Only W32-W36 tickets and rows are used.", "",
     "## 1. How the numbers are made", "",
     "- **Windows.** Saturdays S of W32-W36 (8 Aug to 5 Sep 2026). Window of S = tickets opened from S 00:00 up to but not including S+7 days. This is exactly the round 1 assignment (latest Saturday on or before the opening), so each ticket is in one window. "
     f"Tickets = population P tickets of the 8 issues: **{meta['tickets']:,}** in the windows, **{meta['tickets_with_row']:,}** of them on a PC that has a row (eligible: registry population, 7 days with readings in the window); a ticket that fits two issues carries both. "
     f"Hours = resolved minus opened, capped at 7 days (168 h): **{meta['hours_capped_all']:,.1f} h** for all {meta['tickets']:,} tickets; {meta['missing_hours_all']} tickets (88 of those with a row) have no resolved time and count 0.",
     "- **Alerts.** Every PC with a row gets one candidate alert on S: its highest-scored issue. The B candidates with the highest score are the alerts of that week. Budgets B = 50, 100, 250, 500, 1000 a week (a finer grid is in the CSV); all alert counts below are for the **5 weeks together** (5 x B). "
     "Two score scales: **raw** (the model's probability) and **per training rate** (probability divided by the issue's rate in the training block: the weighted share of training PC-Saturdays with a ticket of the issue, from 0.00004 for Battery to 0.0011 for Slow).",
     "- **RIGHT / RIGHT-PC / CAUGHT** exactly as in the brief: RIGHT = the PC opens a ticket of the named issue in the window; RIGHT-PC = any of the 8 issues; a ticket is CAUGHT if the alert on its PC on its Saturday names one of its issues. Issue accuracy = RIGHT / RIGHT-PC.",
     "- **Fleet counts are estimates, not exact.** The saved rows hold every case row (weight 1) and, for healthy PCs, a weighted sample (weight = healthy PCs of the stratum / rows kept, 3.7 to 24.5). Alerts are therefore taken as the top rows until the **cumulative weight reaches B** (the last row taken in part), and RIGHT, caught and hours are weighted sums. "
     f"Limits: (a) the weights add up to about {min(meta['sum_weights_by_saturday'].values()):,.0f}-{max(meta['sum_weights_by_saturday'].values()):,.0f} PCs a Saturday, about 3% fewer than the eligible fleet, because healthy PCs whose number of days with readings had no case have no row (they cannot raise alerts here); "
     "(b) PCs with only an excluded-hardware ticket (about 0.3% of the PCs) have no row either; (c) with a weight of about 10 per healthy row the granularity at B = 50 is coarse. Because every case row is exact, caught tickets and hours are exact for a given alert set; precision depends on how many healthy PCs sit above the cut-off. "
     "The sampling error is given by **resampling PCs 1,000 times** (Poisson(1) multiplicity per PC, seed 7, the whole selection repeated in each resample): section 6.",
     "- **Reference rules**, information before S only: **r1** = eligible PCs with a ticket of the 8 issues in the 28 days before S, most recent first, naming the issue of that ticket (the first of its issues in training-block order if it has two); exact, no sample (1,051-1,293 candidates a Saturday). "
     "**r2** = random PCs naming the most common training issue (Slow / unresponsive); **r3** = random PCs with a random issue. For r2 and r3 the table gives the **expected** values (every PC is alerted with probability B / eligible PCs), which is what a random draw with seed 7 averages to.", "",
     "## 2. Reproduction check", ""] + md(rep) + [
     "", "The windows of this measure are the same as round 1's, so the ticket counts are identical (1,787 tickets, 1,345 with a row); the random forest top-3 rate 0.841 and 86,957 h (uncapped, scored tickets) are reproduced from the saved predictions. "
     "What is new is the cap at 7 days (44,969 h for the 1,345 scored tickets, 57,784 h for all 1,787) and the denominators 'all tickets' and 'tickets with a row'.", ""]
cols = ["set", "budget", "alerts", "right_alerts", "precision", "right_pc_share", "tickets_caught", "recall_all", "recall_with_row", "hours_caught", "hours_share", "net_hours_15min", "net_hours_30min", "net_hours_60min", "issue_accuracy"]
L += ["## 3. Main table: budgets 100, 250 and 1000 a week (5 weeks together)", "", f"Tickets in the windows {meta['tickets']:,} (with a row {meta['tickets_with_row']:,}); total hours (cap 7 days) {meta['hours_capped_all']:,.1f}. recall_all = caught / all tickets, recall_with_row = caught / tickets whose PC has a row; hours_share = hours caught / all hours; net hours = hours caught - alerts x minutes per alert (15, 30, 60).", ""]
m = T[T["budget"].isin([100, 250, 1000])][cols].copy()
m["set"] = m["set"].map(nm)
L += md(m.sort_values(["budget", "set"])) + ["", "The other budgets (50 and 500) and the finer grid are in `reports/issue_b_measure_v2/t1_alerts_precision.csv`, `t2_tickets_recall.csv`, `t3_hours.csv`, `t4_issue_accuracy.csv` and the full CSV.", ""]
p = pk.copy()
p["set"] = p["set"].map(nm)
L += ["## 4. Budget with the largest net hours", "", "Among the five budgets, and on the finer grid (25 to 5,000). Net hours at 15, 30 and 60 minutes per alert.", ""] + md(p.rename(columns={"best_budget_of_the_5": "best of the 5 budgets", "net_hours_there": "net hours there", "best_budget_of_the_finer_grid": "best on the finer grid", "net_hours_there_grid": "net hours there (grid)"})) + [""]
L += ["## 5. Per issue at B = 250 (5 weeks together)", ""]
for s in ("xgboost | raw", "random_forest | raw", "r1 own tickets of the previous 28 days, most recent first"):
    L += [f"**{nm(s)}**", ""] + md(per[per["set"] == s].drop(columns="set")) + [""]
L += ["Average precision per issue over all validation rows (weighted; the label is a ticket of the issue in the window of the row's Saturday; independent of the alert scale):", ""]
L += md(ap.pivot(index="issue", columns="algorithm", values="average_precision_weighted").reset_index()) + ["", "Per-issue tables of every other set are in `t5_per_issue_B250.csv`.", ""]
L += ["## 6. 95% intervals at B = 250 (resampling PCs, 1,000 resamples)", ""]
c = ci[ci["measure"].isin(["precision", "recall_with_row", "hours_share", "issue_accuracy"])].copy()
c["set"] = c["set"].map(nm)
L += md(c.drop(columns="resamples")) + [""]
open("docs/build_log/ISSUE_B_MEASURE_V2.md", "w").write("\n".join(L) + "\n")
print(len(L))
