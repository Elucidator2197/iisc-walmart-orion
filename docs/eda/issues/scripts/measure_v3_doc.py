"""Writes docs/build_log/ISSUE_B_MEASURE_V3.md from the tables of reports/issue_b_measure_v3/ (produced by src/ew/issue_b/measure_v3.py). Read only otherwise.
Run from the project root: python3 -I docs/eda/issues/scripts/measure_v3_doc.py"""
import json
import numpy as np
import pandas as pd

R = "reports/issue_b_measure_v3/"
A = pd.read_csv(R + "a_work_time_columns.csv")
T = pd.read_csv(R + "c_d_all_rules_by_flag_share.csv")
H = pd.read_csv(R + "h_intervals_1pct_5pct.csv")
FP = pd.read_csv(R + "b_follow_up_share_by_issue.csv")
FC = pd.read_csv(R + "b_follow_up_share_of_caught_tickets.csv")
FD = pd.read_csv(R + "b_follow_up_definition_counts.csv")
BR = pd.read_csv(R + "e_brier.csv")
BI = pd.read_csv(R + "e_brier_intervals.csv")
RP = pd.read_csv(R + "e_reliability_pooled.csv")
WT = pd.read_csv(R + "f_measure5_warning_time.csv")
NM = pd.read_csv(R + "g_measure6_issue_naming.csv")
PI = pd.read_csv(R + "i_per_issue_alerts_and_caught.csv")
meta = json.load(open(R + "meta.json"))
RULES = ["RF raw", "RF value", "XGB raw", "XGB value", "r1", "r1-new", "r2", "r3"]
ISS = list(meta["mean_hours_per_issue_training"])


def f(v, d=3):
    if isinstance(v, (bool, np.bool_)):
        return "yes" if v else "no"
    if isinstance(v, str):
        return v
    if v is None or (isinstance(v, float) and v != v):
        return ""
    if isinstance(v, (int, np.integer)):
        return f"{v:,}"
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    if abs(v) >= 100:
        return f"{v:,.1f}"
    if abs(v) >= 10:
        return f"{v:,.2f}"
    return f"{v:.{d}f}"


def pc(v, d=1):
    return "" if v != v else f"{100 * v:.{d}f}%"


def md(df):
    return ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)]


def share(p):
    return f"{p:g}%"


def tab_c(sub):
    x = T[T["subset"] == sub]
    o = []
    for r in RULES:
        for _, z in x[x["rule"] == r].sort_values("flag_share_pct").iterrows():
            o.append({"rule": r, "flag share": share(z["flag_share_pct"]), "alerts (5 weeks)": z["alerts"], "RIGHT alerts": z["right_alerts"], "tickets caught": z["tickets_caught"],
                      "recall of all": pc(z["recall_all"]), "recall of with-row": pc(z["recall_with_row"]), "hours caught": z["hours_caught"], "hours share": pc(z["hours_share"]), "lift tickets": z["lift_tickets_over_r3"], "lift hours": z["lift_hours_over_r3"]})
    return pd.DataFrame(o)


def tab_d(sub):
    x = T[T["subset"] == sub]
    o = []
    for r in RULES:
        for _, z in x[x["rule"] == r].sort_values("flag_share_pct").iterrows():
            d = {"rule": r, "flag share": share(z["flag_share_pct"]), "alerts": z["alerts"], "precision (RIGHT/alerts)": pc(z["precision"], 2), "tickets caught per alert": pc(z["caught_per_alert"], 2),
                 "mean h per caught ticket": z["mean_hours_per_caught_ticket"]}
            for mi in (15, 30, 60):
                d[f"break-even {mi}"] = pc(z[f"break_even_precision_{mi}min"], 2)
            for mi in (15, 30, 60):
                v = z[f"net_hours_{mi}min"]
                d[f"net h {mi}"] = f(v) + (" +" if v > 0 else "") + (" ▲" if z[f"largest_net_hours_{mi}min"] else "")
            o.append(d)
    return pd.DataFrame(o)


def ci(rule, sub, p, m, pct=False, d=3):
    z = H[(H["rule"] == rule) & (H["subset"] == sub) & (H["flag_share_pct"] == p) & (H["measure"] == m)].iloc[0]
    g = (lambda v: pc(v, 1)) if pct else (lambda v: f(v, d))
    return f"{g(z['point'])} ({g(z['ci_low'])} to {g(z['ci_high'])})"


L = ["# Issue B, measure v3: the technician-review use case (validation W32-W36)", "",
     "Written for the project team. Computed by `src/ew/issue_b/measure_v3.py` (tables: reports/issue_b_measure_v3/, long table of every rule x ticket subset x flag share: docs/build_log/ISSUE_B_MEASURE_V3.csv, this text: `docs/eda/issues/scripts/measure_v3_doc.py`) "
     "from the same saved round 1 validation predictions as measure v2 (best random forest and XGBoost settings: " + "; ".join(f"{a}: {s}" for a, s in meta["best_settings"].items() if a != "logistic_regression") + "). "
     "Nothing was retrained; no code, config or stored result was changed. Only W32-W36 rows and tickets are used (the W37 ticket file is read only for the validation tickets opened on 7-11 Sep, which belong to the W36 window; no W37 prediction, row or reading is touched).", "",
     "## 0. How the numbers are made", "",
     f"- **Tickets, window, hours:** as in measure v2. Tickets of the 8 issues in the windows of the five Saturdays (tickets opened from S 00:00 up to but not including S+7 days, each ticket once): **{meta['tickets']:,}**, of which **{meta['tickets_with_row']:,}** are on a PC that has a row. "
     f"Hours = resolved minus opened, capped at 7 days, no resolved time = 0 h: **{meta['hours_capped_all']:,.1f} h** for all tickets, {meta['hours_capped_with_row']:,.1f} h for those with a row.",
     "- **Flag budget = a share of the fleet.** Each Saturday every PC with a row is ranked; the PCs with the highest score are flagged until the cumulative weight reaches the share (0.1%, 0.25%, 0.5%, 1%, 2%, 5%, 10%) of that Saturday's fleet. "
     f"The fleet is the weight total of the saved rows ({min(meta['fleet_weight_by_saturday'].values()):,.0f}-{max(meta['fleet_weight_by_saturday'].values()):,.0f} PCs a Saturday, about 3% fewer than the eligible fleet: healthy PCs of strata without a case have no row). "
     "1% of the fleet is about 2,800 alerts a Saturday, 14,040 over the five weeks; **all alert counts, tickets and hours below are for the 5 weeks together.** Healthy rows carry a weight (4-25); the last row taken is taken in part, so counts of alerts and RIGHT alerts are weighted estimates; caught tickets and hours of tickets are exact for a given alert set.",
     "- **One alert per flagged PC, naming one issue; CAUGHT = right PC and right issue named** (a ticket that fits two issues is caught if either is named). Rankings of the best random forest (RF) and XGBoost (XGB): **raw** = the PC's highest raw issue score, naming that issue; "
     "**value** = the highest of score x the issue's mean capped hours in the training block (Saturdays W22-W29, after the purge; " + ", ".join(f"{k} {v:.1f} h" for k, v in meta["mean_hours_per_issue_training"].items()) + "), naming that issue.",
     "- **Reference rules** (information before S only). **r1**: eligible PCs (registry population, 7 days with readings in the window) with a ticket of the 8 issues in the 28 days before S, most recent first, naming the issue of that ticket; it only has "
     f"{sum(v[0] for v in meta['r1_candidates'].values()):,} candidates in the five weeks, so from about 0.5% of the fleet on it flags all of them and its numbers stop changing. **r1-new**: r1 skipping PCs that have an open ticket of the named issue at S "
     f"({sum(v[1] for v in meta['r1_candidates'].values()):,} candidates skipped). **r2**: random PCs naming the most common training issue (Slow / unresponsive). **r3**: random PCs naming a random issue. r2 and r3 are expected values over all random draws (each PC flagged with probability = flag share), which is what a draw with seed 7 averages to; seed 7 governs the resampling.",
     "- **FOLLOW-UP / NEW.** A ticket is a FOLLOW-UP if the same PC had an earlier ticket of an issue the ticket shares that was still open when it opened, or was opened in the previous 14 days; otherwise NEW. "
     "Open = opened earlier and resolved after, or never resolved and its state is still Assigned / Pending / Work in Progress (Canceled tickets count as closed). 'NEW only' tables keep the same alerts and count only NEW tickets as targets (precision, recall and hours are against NEW tickets).",
     "- **Lift over random** = tickets (or hours) caught by the rule / tickets (hours) caught by r3 (random PCs, random issue) at the same flag share. "
     "**Break-even** (section D): net hours = hours caught - alerts x minutes / 60 is positive exactly when tickets caught per alert exceeds break-even precision = (minutes / 60) / mean capped hours per caught ticket; the table gives both that rate and the alert precision (RIGHT alerts / alerts; a PC with two tickets makes caught tickets exceed RIGHT alerts a little).",
     "- **Intervals** (section H): PCs resampled 1,000 times (Poisson(1) multiplicity per PC, seed 7); the whole selection (fleet total, ranking cut-off, weights) is repeated in every resample. Hours of W36 tickets are lower bounds (stale pull).", "",
     "## A. Is there a technician work-time field?", "",
     "**No.** The tickets table has 117 columns. None is named duration, time worked, business duration, calendar duration or effort. The 20 columns whose names mention time, business or work are listed below (share non-empty over the 1,787 validation tickets; median and mean in hours where the column is a number or a time; correlation with opened-to-resolved hours over the tickets where both exist; the columns that are 100% empty or labels have no median):", ""]
a = A.copy()
a["share_non_empty"] = a["share_non_empty"].map(lambda v: pc(v, 1))
a = a[["column", "kind", "share_non_empty", "non_empty_tickets", "unit_of_median_mean", "median", "mean", "n_pairs_vs_opened_to_resolved", "pearson_vs_opened_to_resolved", "spearman_vs_opened_to_resolved"]]
a.columns = ["column", "kind", "non-empty", "tickets", "unit", "median", "mean", "pairs", "Pearson", "Spearman"]
L += md(a) + [""]
L += ["Reading it: 16 of the 20 columns are empty (13) or hold labels (3: business_service, u_workaround and the yes/no flag u_workaround_provided_ind); the major-incident time metrics u_time_to_* and u_mitigation_time are empty for these tickets, and u_service_restored_time exists for 11 tickets (0.6%) only. "
      "work_notes (88% filled) is a free text trail: the median ticket has **one** time-stamped entry and the span from the first to the last entry is 0 h for the typical ticket, so it does not record work; the time from opening to the last entry (correlation 0.90 with opened-to-resolved) is the resolution note, i.e. the same clock as the hours used everywhere. "
      "The alternatives beside the hours definition are `closed_at - opened_at` (median 169 h, about 7 days after opening) and the last update; both are calendar time, not work. "
      "**So opened-to-resolved (capped at 7 days) stays the hours definition, and it is elapsed time, not technician work time**; time saved in the net-hours tables is therefore an upper-bound reading of what a technician could save, and the minutes per alert are an assumption, not a measurement.", "",
      "## B. Follow-up tickets", ""]
fp = FP[FP["scope"] == "all window tickets"][["issue", "tickets", "follow_up_tickets", "follow_up_share_of_tickets", "hours", "follow_up_hours", "follow_up_share_of_hours"]].copy()
fp["follow_up_share_of_tickets"] = fp["follow_up_share_of_tickets"].map(pc)
fp["follow_up_share_of_hours"] = fp["follow_up_share_of_hours"].map(pc)
fp.columns = ["issue (all 1,787 tickets)", "tickets", "follow-ups", "share of tickets", "hours", "follow-up hours", "share of hours"]
L += md(fp) + ["", f"Of {FD.iloc[0]['value']:,} tickets, {FD.iloc[1]['value']:,} are follow-ups ({pc(FD.iloc[1]['value'] / FD.iloc[0]['value'])}). Almost all follow-ups come from a same-issue ticket of the previous 14 days: only {FD.iloc[3]['value']} are follow-ups through a ticket opened earlier that was still open (of these, {FD.iloc[4]['value']} through one never resolved); {FD.iloc[5]['value']} never-resolved tickets of the population count as open. "
                                  "For the 1,345 tickets with a row the shares are in b_follow_up_share_by_issue.csv (7.3% of tickets, 3.7% of hours).", "",
      "Follow-up share of the tickets each rule catches (caught tickets with a follow-up flag / caught tickets):", ""]
fc = FC[FC["rule"].isin(["r1", "r1-new", "RF raw", "XGB raw", "XGB value", "r3"]) & FC["flag_share_pct"].isin([0.1, 0.25, 0.5, 1.0, 5.0, 10.0])]
fc = fc[["rule", "flag_share_pct", "alerts", "tickets_caught", "tickets_caught_new", "follow_up_share_of_caught", "hours_caught", "follow_up_share_of_caught_hours"]].copy()
fc["flag_share_pct"] = fc["flag_share_pct"].map(share)
fc["follow_up_share_of_caught"] = fc["follow_up_share_of_caught"].map(pc)
fc["follow_up_share_of_caught_hours"] = fc["follow_up_share_of_caught_hours"].map(pc)
fc.columns = ["rule", "flag share", "alerts", "caught", "caught, NEW only", "follow-up share of caught", "hours caught", "follow-up share of caught hours"]
L += md(fc) + ["",
               f"r1 catches {pc(FC[(FC['rule']=='r1')&(FC['flag_share_pct']==1.0)]['follow_up_share_of_caught'].iloc[0],0)} follow-ups when it flags every candidate (95% interval {ci('r1','all',1.0,'follow_up_share_of_caught_tickets',True).split('(')[1].rstrip(')')}), against a follow-up share of 7.5% of all tickets and 10-18% of what the models catch: "
               "half of what r1 'predicts' is a PC that is still being worked on. r1-new, which skips PCs with an open ticket of the issue, removes only a few candidates (the follow-ups are mostly tickets of the last 14 days that were already resolved), so it is still about 50% follow-ups; "
               "its NEW-only catch (46 tickets) equals r1's. The models' catch is less follow-up-heavy (10-18%), yet their recall of NEW tickets is only slightly lower than for all tickets (section C).", "",
               "## C. Measure 1: hours captured in the top k% of PCs", "", "All tickets (1,787 in the windows, 1,345 with a row; hours total " + f"{meta['hours_capped_all']:,.1f} h). 'recall of all' divides by 1,787, 'recall of with-row' by 1,345. Lift is over r3.", ""]
L += md(tab_c("all")) + ["", "NEW tickets only (alerts as above; targets = NEW tickets):", ""]
L += md(tab_c("new")) + [""]
L += ["Reading it: ranking by the **raw** score is the working ranking; the **value** ranking (score x mean hours) does worse for both models. For the random forest it names Crash / blue screen / restart for every PC (all 14,038 alerts at 1%) because its Crash scores times 60 h beat the other issues' scores for almost every PC, so the flag order collapses to a single issue and 5 of 14,038 alerts are right. "
      "For XGBoost the value ranking names Crash for 83% of the alerts at 1% (5 right) and loses the Disk space catches of the raw ranking (0 against 78) and most of the Slow catches (42 against 101). The raw scores are not on a common scale across the eight one-versus-rest models (section E), so multiplying them by hours does not give an expected value.", "",
      "## D. Measure 2: break-even", "", "All tickets. Net hours at 15 / 30 / 60 minutes per alert; `+` = positive, `▲` = the flag share where that rule's net hours is largest. Break-even = precision needed to break even (tickets caught per alert must exceed it).", ""]
L += md(tab_d("all")) + ["", "The same table for NEW tickets only is in d_measure2_break_even.csv (subset = new).", ""]
bests = []
for r in RULES:
    row = {"rule": r}
    for mi in (15, 30, 60):
        z = T[(T["rule"] == r) & (T["subset"] == "all") & T[f"largest_net_hours_{mi}min"]].iloc[0]
        row[f"{mi} min"] = f"{share(z['flag_share_pct'])}: {f(z[f'net_hours_{mi}min'])} h"
    bests.append(row)
L += ["Flag share with the largest net hours (all tickets):", ""] + md(pd.DataFrame(bests)) + [""]
L += ["", "## E. Measure 4: calibration (best random forest and XGBoost, weighted validation rows)", ""]
b = BR[BR["outcome"].str.startswith("ticket")][["algorithm", "issue", "brier", "brier_of_constant_prevalence", "mean_predicted", "observed_rate"]].copy()
b.columns = ["algorithm", "issue", "Brier (7-day window)", "Brier of constant prevalence", "mean predicted", "observed rate"]
L += md(b) + [""]
b14 = BR[(BR["issue"].str.startswith("overall"))][["algorithm", "outcome", "brier", "brier_of_constant_prevalence", "mean_predicted", "observed_rate"]]
L += ["Overall (average of the 8 issues), both outcomes: the 7-day window of this measure, and the frame's own 14-day label that the models were trained on:", ""] + md(b14) + [""]
L += ["95% interval of the overall Brier score (7-day window): " + "; ".join(f"{r.algorithm} {r.point:.4f} ({r.ci_low:.4f} to {r.ci_high:.4f})" for r in BI.itertuples()) + ".", "",
      "Reliability, 10 bins of predicted risk (weighted deciles of the predicted score, the 8 issues pooled; weighted count = fleet PC-Saturday-issue cells):", ""]
rp = RP.copy()
rp.columns = ["algorithm", "bin", "mean predicted", "observed rate, 7-day window", "observed rate, 14-day label", "weighted count", "rows"]
L += md(rp) + ["", "Per-issue reliability tables: e_reliability_per_issue.csv.", "",
               "**The scores are not calibrated probabilities.** The mean predicted risk is 0.13-0.16 against an observed rate of 0.00013 (7-day window) or 0.00025 (14-day label): the models were trained on a frame with matched healthy rows (20 or 50 per case) and class-weighted losses, so their scores are inflated by roughly three orders of magnitude, and every Brier score is far worse than predicting the constant prevalence (skill about -190 to -390 in the table). "
               "The ordering is informative (the observed rate for the 7-day window rises from under 0.00001 in the lowest bin to about 0.0008 in the highest, six times the average rate), but the raw numbers cannot be read as risks or compared across issues; turning them into probabilities needs a recalibration on the fleet-weighted rows (not done: the models and stored results are unchanged).", "",
               "## F. Measure 5: warning time", "",
               "Tickets caught at the 1% and 5% flag shares by the day of the window they open (day 0 = the Saturday itself, 6 = the following Friday; all tickets). The alert is made on Saturday S from readings up to S-3, so the lead time is the day number plus 3 days.", ""]
w = WT[WT["subset"] == "all"].copy()
w["flag_share_pct"] = w["flag_share_pct"].map(share)
w["warning_share_3d_plus"] = w["warning_share_3d_plus"].map(pc)
w["warning_hours_share_3d_plus"] = w["warning_hours_share_3d_plus"].map(pc)
w = w[["rule", "flag_share_pct", "tickets_caught"] + [f"caught_day{j}" for j in range(7)] + ["warning_share_3d_plus", "hours_caught", "warning_hours_3d_plus", "warning_hours_share_3d_plus"]]
w.columns = ["rule", "flag share", "caught"] + [f"day {j}" for j in range(7)] + ["share with 3+ days", "hours caught", "hours with 3+ days", "share of hours with 3+ days"]
L += md(w) + ["", "About 62-67% of the models' caught tickets, and 58-66% of their caught hours, open three or more days after the Saturday. This is no better than random PCs (r3: 72% of tickets): tickets open mostly on weekdays, so days 3-6 (Tuesday to Friday) hold most of any ticket set, and Saturday and Sunday (days 0 and 1) hold the fewest.", "",
               "## G. Measure 6: issue naming", "",
               "Top-1 / top-3 right-issue rate of the issue ranking at the PC's row (the ranking's own scores), for the tickets whose PC is in the flagged top 1% / 5% of the fleet (the 'caught PCs') and for all 1,345 tickets with a row (the round 1 measure). "
               "A ticket of a two-issue pair counts if either issue is named. r1 and r1-new name one issue (top-1 only; their tickets are those on candidate PCs). The average over 8 issues gives each issue the same weight.", ""]
n = NM[["rule", "ticket_group", "tickets", "top1_right_issue", "top3_right_issue", "top1_average_over_8_issues", "top3_average_over_8_issues"]].copy()
for c in ("top1_right_issue", "top3_right_issue", "top1_average_over_8_issues", "top3_average_over_8_issues"):
    n[c] = n[c].map(pc)
n.columns = ["ranking", "tickets", "n", "top-1", "top-3", "top-1 average of 8 issues", "top-3 average of 8 issues"]
L += md(n) + [""]
for name in ("RF raw", "XGB raw"):
    z = NM[NM["rule"] == name]
    rows = []
    for _, r in z.iterrows():
        for i in ISS:
            rows.append({"ranking": name, "tickets": r["ticket_group"].replace("tickets whose PC is in the top ", "PC in top ").replace(" of the fleet", ""), "issue": i, "n tickets": r[f"n_{i}"], "top-1": pc(r[f"top1_{i}"]), "top-3": pc(r[f"top3_{i}"])})
    d_ = pd.DataFrame(rows)
    wide = d_.pivot_table(index="issue", columns="tickets", values=["n tickets"], aggfunc="first")
    L += [f"Per issue, {name} (number of tickets, top-1, top-3):", ""]
    pv = d_.assign(v=d_.apply(lambda r: f"{f(r['n tickets'])} / {r['top-1']} / {r['top-3']}", axis=1)).pivot(index="issue", columns="tickets", values="v").reindex(ISS).reset_index()
    L += md(pv) + [""]
L += ["Reading it: on all 1,345 tickets the top-3 rate (84%) reproduces round 1 but the top-1 rate is 50% and the average over issues only 33% (top-1) / 62% (top-3): the overall rate is carried by Slow / unresponsive, 46% of the tickets. "
      "On the flagged PCs the rates are higher (top-1 62-67%, top-3 96-98% at 1%) but this is selection: a PC is flagged because one issue scored high, and the tickets on those PCs are then mostly that issue (Disk space / storage, Slow); the average over issues (24-32% top-1) shows the picture without that effect.", "",
      "## H. Intervals at the 1% and 5% flag shares (point and 95% interval from 1,000 PC resamples)", "",
      "Every headline figure of every rule and subset is in h_intervals_1pct_5pct.csv (1,200 rows). Headline figures for all tickets:", ""]
ih = []
for r in ["RF raw", "XGB raw", "XGB value", "r1", "r1-new"]:
    for p in (1.0, 5.0):
        ih.append({"rule": r, "flag share": share(p), "precision": ci(r, "all", p, "precision", True), "recall of 1,787": ci(r, "all", p, "recall_all", True), "recall of 1,345": ci(r, "all", p, "recall_with_row", True),
                   "hours share": ci(r, "all", p, "hours_share", True), "lift tickets": ci(r, "all", p, "lift_tickets_over_r3"), "net h at 30 min": ci(r, "all", p, "net_hours_30min"),
                   "follow-up share of caught": ci(r, "all", p, "follow_up_share_of_caught_tickets", True), "3+ days": ci(r, "all", p, "warning_share_3d_plus", True)})
L += md(pd.DataFrame(ih)) + [""]
ih2 = []
for r in ["RF raw", "XGB raw", "XGB value", "r1", "r1-new"]:
    for p in (1.0, 5.0):
        ih2.append({"rule": r, "flag share": share(p), "break-even 15 min": ci(r, "all", p, "break_even_precision_15min", True), "break-even 30 min": ci(r, "all", p, "break_even_precision_30min", True),
                    "break-even 60 min": ci(r, "all", p, "break_even_precision_60min", True), "tickets caught per alert": ci(r, "all", p, "caught_per_alert", True), "top-1 caught PCs": ci(r, "all", p, "named_top1_caught_pcs", True),
                    "top-3 caught PCs": ci(r, "all", p, "named_top3_caught_pcs", True)})
L += md(pd.DataFrame(ih2)) + [""]
L += ["## I. Which issues are caught (1% flag share, all tickets)", ""]
pi = PI[(PI["flag_share_pct"] == 1.0) & PI["rule"].isin(["RF raw", "XGB raw", "XGB value", "r1"])][["rule", "issue", "alerts_naming_it", "right_alerts", "tickets_caught", "tickets_of_issue_in_windows", "hours_caught"]]
pi.columns = ["rule", "issue", "alerts naming it", "RIGHT alerts", "tickets caught", "tickets in windows", "hours caught"]
L += md(pi) + ["", "Slow / unresponsive tickets are the bulk of what the models catch but are short (about 0.6 h each in these windows); the 78 Disk space tickets that XGBoost catches carry 3,145 h (40 h each), which is where its hours come from. Freezing, Crash, Wi-Fi are never named by either raw ranking.", "",
               "## J. What did not match, and limits", "",
               "- **No work-time column** exists (section A); the hours are elapsed time capped at 7 days, as in measure v2.",
               "- **Scores are not probabilities** (section E); the value ranking is therefore not an expected-hours ranking and collapses onto one issue (section C).",
               "- **Fleet counts are weighted estimates**: about 3% of the eligible PCs are not represented, alerts and RIGHT alerts are weighted, and the last flagged row is taken in part. r2 and r3 are expected values, not a drawn sample.",
               "- **r1 cannot use a large budget**: it has about 1,170 candidates a Saturday, so beyond 0.5% of the fleet it is a fixed list and its lift falls only because the budget grows.",
               "- **Net hours at 30 and 60 minutes per alert are negative for both models at every flag share** (r1 at 0.1% at 30 minutes is +14 h, inside its interval of zero). At 15 minutes only the 0.1% and 0.25% shares are positive for the models, and r1 is positive at every share (+374 h when it flags all its candidates). The break-even precision at 30 minutes (2-4% for the models at those shares) is above the tickets caught per alert (XGB raw at 0.1%: 3.1% against 3.7%).",
               "- **Warning time** counts days from the Saturday, not from the last reading used (S-3).",
               "- Follow-up uses only tickets of the population P (tickets tied to a PC with a prior reading, rule conflicts removed); earlier tickets outside P cannot be seen."]
open("docs/build_log/ISSUE_B_MEASURE_V3.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("written", len(L))
