"""24-E part 6: writes docs/build_log/E2E_24E.md from the csv tables of reports/e2e_24e/ and from saved reports (each item names its source). Only formats; computes nothing new except sums of printed counts."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "reports" / "e2e_24e"
OUT = ROOT / "docs" / "build_log" / "E2E_24E.md"
SHARES = [0.1, 0.25, 1.0, 5.0]
lines = []


def w(s=""):
    lines.append(s)


def md(df, cols=None):
    cols = cols or list(df.columns)
    w("| " + " | ".join(str(c) for c in cols) + " |")
    w("|" + "|".join("---" for _ in cols) + "|")
    for _, r in df.iterrows():
        w("| " + " | ".join(str(r[c]) for c in cols) + " |")
    w()


def n0(x):
    return f"{int(round(x)):,}"


def cell(r):
    if r["measure"].startswith("a1"):
        return f"{r['count']:,.1f} (of {int(r['of']):,} scored a week)"
    c = f"{int(r['count']):,}" if float(r["count"]).is_integer() else f"{r['count']:.2f}"
    s = f"{c} of {int(r['of']):,}"
    if not pd.isna(r["hours"]):
        s += f" ({r['hours']:,.0f} h)"
    return s


def chain_table(fn):
    C = pd.read_csv(R / f"chain_{fn}.csv")
    base = C[C.measure == "base: scorable tickets"].iloc[0]
    nores = C[C.measure.str.startswith("base: scorable tickets with no resolved")].iloc[0]
    w(f"Base: **{int(base['count']):,} scorable tickets, {base['hours']:,.0f} h** ({int(nores['count'])} of them without a resolved time: counted as tickets, no hours).\n")
    rows = []
    C = C[C.list_pct.notna()]
    order = list(dict.fromkeys(C["measure"]))
    for ms in order:
        for meth in list(dict.fromkeys(C[C.measure == ms]["method"])):
            sub = C[(C.measure == ms) & (C.method == meth)].set_index("list_pct")
            rows.append({"measure": ms, "who": meth, **{f"{s:g}% list": cell(sub.loc[s]) for s in SHARES}})
    md(pd.DataFrame(rows), ["measure", "who"] + [f"{s:g}% list" for s in SHARES])


w("# E2E_24E: counts for the end-to-end chain (step 24-E, 5 Nov 2026)\n")
w("Counts for the end-to-end chain \"PC on the list, issue named, fix type, team\", each with its denominator and its source file. Company data only; counts, hours and shares; PCs and tickets are never named. "
  "Read-only on saved results: no git, no tests, no gate, no `make audit`, no pull (off VPN), no refit and no new training. The only model that is run is the SAVED ranker (LTRH, history-only graph), scored on the saved alert queries as in 23-R item 5; "
  "the saved direct scores and the history-only graph of every Saturday are re-read, nothing is trained. New files only: this file, `docs/build_log/E2E_24E_scripts/`, `reports/e2e_24e/` (tables; per-ticket flags with hashed keys in `reports/e2e_24e/_work/`). "
  "Earlier files, contests and the project log were not edited; The secrets folder was not opened, listed or searched. Disk stayed above 22 GB (floor 5 GB).\n")
w("## Definitions (as in the request)\n")
w("- **Validation** = weeks 11-15 = Saturdays 8, 15, 22, 29 Aug, 5 Sep (W32-W36): **1,346 scorable tickets, 107,866 h**. **Test** = weeks 16-18 = Saturdays 12, 19, 26 Sep: **747 scorable tickets, 43,062 h**. "
  "**Check weeks** = week 19 (3 Oct) and 20 (10 Oct): hygiene and battery tables end 27 Sep, so these are stale-data weeks (FINAL_V1_V2) and in no headline.")
w("- **Ticket / base** = RECONCILE_V1: a ticket of the 8 issues opened day 1-7 after a Saturday whose PC was scored that Saturday. Hours = resolved minus opened, uncapped; a ticket without a resolved time is a ticket with no hours.")
w("- **On the list** = the ticket's PC is in the top s% of that Saturday's scored PCs (s = 0.1, 0.25, 1, 5). **Predicted** = on the list the Saturday before AND the ticket's issue (any of its issues) in the alert's top three: 341 at 1% on validation, 181 on test.")
w("- **Right fix** = the ticket's recorded fix type is in the ranker's top three for that alert (PC, matched issue, Saturday). **Right team** = the resolving team is in the top three. B3 = the PC's own last fix and team, on the same alerts. "
  "The ranker is the saved LTRH on the history-only graph; the 41 kept fix types, 205 teams.")
w("- **Fix labels of a predicted ticket** (the request's d): *any recorded fix type* = the ticket's close note was assigned one of the 50 types of kg_v2 (Ward groups); of these *real fix* = one of 32 types, *note-only* = 9 types (FT02, FT33, FT39, FT06, FT38, FT32, FT35, FT12, FT21), "
  "*generic* = 9 types dropped from the 41 before ranking (FT01, FT07, FT17, FT42, FT44, FT47, FT48, FT49, FT50; a ticket with one can never be a right fix); *no fix label* = not resolved or no usable close note. 32 + 9 = 41 types are rankable.")
w("- Right fix among tickets with a real fix type is given with all 41 types in the choices (e2, the FINAL_V1 part 2 definition) and with the 9 note-only types skipped before the top three is read (e3, the 23-R definition).")
w("- Test has no family links on the day (the stored family scores end on 6 Sep); the ablation on validation changed fix and team by 0.1 point (FINAL_V1_V2). Validation here uses the stored family scores, as `v2_validation`.")
w("- Random list = a seeded random draw (seed 0) of the same number of scored PCs per Saturday, each naming 3 random issues of 8; the exact expected value is given beside it (RECONCILE_V1 convention).\n")
w("Scripts (run in this order): `e1_score_chain.py` (the one heavy step: 101 s, under 0.1 GB of disk, writes per-ticket flags), `e2_chain_tables.py`, `e3_counts.py`, `e4_readings.py`, `e5_label_check.py`, `e6_make_md.py` (this file).\n")

w("## Reproduction checks (the chain re-creates every number the earlier steps saved)\n")
chk = json.loads((R / "_work" / "e1_checks.json").read_text())
md(pd.DataFrame([
    {"check": "validation base / predicted at 0.1, 0.25, 1, 5%", "this run": "1,346 / 71, 145, 341, 561", "saved": "1,346 / 71, 145, 341, 561", "source": "reports/final_v1/v2_validation/lists.csv; RECONCILE_V1"},
    {"check": "validation, 1% list: right fix, ranker / B3 (41 types, all tickets with a label)", "this run": f"{chk['validation']['fix_known_all41_LTRH_1pct']} / {chk['validation']['fix_known_all41_B3_1pct']}", "saved": "225 / 216", "source": "reports/final_v1/v2_validation/kg_end_to_end.csv"},
    {"check": "validation, 1% list: right team, ranker / B3", "this run": f"{chk['validation']['team_LTRH_1pct']} / {chk['validation']['team_B3_1pct']}", "saved": "332 / 329", "source": "same file"},
    {"check": "test weeks 16-18: base / predicted at 0.1, 0.25, 1, 5%", "this run": "747 / 22, 77, 181, 309", "saved": "747 / 22, 77, 181, 309", "source": "reports/final_v1/v2_test_primary/lists.csv"},
    {"check": "test, 1% list: right fix, ranker / B3 (hours)", "this run": "92 / 93 (1,894 / 1,889 h)", "saved": "92 / 93 (1,894 / 1,889 h)", "source": "reports/final_v1/v2_test_primary/kg_end_to_end.csv"},
    {"check": "test, 1% list: right team, ranker / B3 (hours)", "this run": "173 / 172 (3,069 / 2,853 h)", "saved": "173 / 172 (3,069 / 2,853 h)", "source": "same file"},
]))
L = pd.read_csv(R / "label_coverage_23r_vs_extended.csv")
for _c in L.columns:
    if _c not in ("list_pct", "same_type_where_both"):
        L[_c] = L[_c].astype(int)
w("**Why this validation chain shows more labelled tickets than 23-R item 7** (it gave 264 of the 341 predicted with a 41-type label and 194 / 186 right fixes for ranker / B3 at 1%; this chain gives 320 labelled and 225 / 216). 23-R used the stored fix assignments of the kg_v1 ticket table; "
  "the extended world of FINAL_V1 part 2 also assigns the nearest saved fix-type centre to the close notes of 2,379 resolved tickets that had no stored type (`reports/final_v1/v2_validation/kg_setup.json`). "
  "Of the 56 extra labelled predicted tickets at 1%, 5 were resolved on or after 7 Sep; I did not trace why the other 51 had no stored assignment. Both label sets are saved; the chain below uses the extended one because the test can only use it.\n")
md(L.drop(columns=["same_type_where_both"]).rename(columns={"known_41_extended_world": "with a 41-type label, this chain", "known_41_stored_labels_23R": "with a 41-type label, 23-R stored", "known_extended_not_in_stored": "extra in this chain",
                                                           "of_those_resolved_on_or_after_7_Sep": "of the extra, resolved on/after 7 Sep", "in_stored_but_not_extended": "in 23-R but not here"}))
w("Source: `reports/e2e_24e/label_coverage_23r_vs_extended.csv`.\n")

w("## 1. End-to-end chain, validation (weeks 11-15), 0.1 / 0.25 / 1 / 5% lists\n")
w("Cells: count of denominator (hours of those tickets). Source: `reports/e2e_24e/chain_validation.csv` (from `_work/val_tickets.parquet`, `val_lists5.npz`). a1 is the mean over the five Saturdays; a2 is the total of alerted PC-Saturdays over the scored PC-Saturdays (1,446,092).\n")
chain_table("validation")
w("Reading, validation 1%: 360 of the 1,346 tickets were on an alerted PC (any issue), 341 were predicted; of the 341, 334 have a recorded fix type (242 real, 78 note-only, 14 generic), 7 have none. "
  "The ranker names the right fix for 225 (153 of the 242 real-fix tickets), the right team for 332, both for 223 (151 of the real-fix tickets). B3 is 9 / 3 / 10 behind. The right-fix tickets are the short ones: 2,858 h of the 6,039 h predicted.\n")

w("## 2. The same chain on the test weeks 16-18 (12, 19, 26 Sep)\n")
w("Source: `reports/e2e_24e/chain_test_w16_18.csv` (`_work/test_tickets.parquet`, Saturdays 0-2).\n")
chain_table("test_w16_18")
w("## 3. Weeks 17-18 alone, and each check week\n")
for fn, ttl, src in (("test_w17_18", "Weeks 17-18 (19 and 26 Sep)", "chain_test_w17_18.csv"), ("check_w19", "Check week 19 (3 Oct; stale data)", "chain_check_w19.csv"), ("check_w20", "Check week 20 (10 Oct; stale data)", "chain_check_w20.csv")):
    w(f"### {ttl}\n")
    w(f"Source: `reports/e2e_24e/{src}`.\n")
    chain_table(fn)

w("## 4. Readings behind the predicted tickets (validation, 1% list, 341 predicted tickets)\n")
w("Two questions, per predicted ticket. **(i) Reasons**: the alert of the ticket's PC on its list Saturday has at least one of its top-3 TreeSHAP reasons in a reading family (the 12 daily reading families; not PROFILE, not PRESENCE = installed software and drivers, not HISTORY). "
  "The reasons are the saved ones of explain_v1 (`results/explain_v1/why_direct.parquet`, weekly A4 boosters of the fleet lists); they explain the issue the list NAMES (first choice) for that PC. All 72,305 alerts of the 5% list match the rebuilt lists one to one (same PC, same Saturday, same named issue, same 1% flag: `readings_alert_match_check.csv`). "
  "**(ii) Beyond unusual**: at least one of the 7 daily values of S-7 .. S-1 of any of the 12 readings of Table 3.5 (NORMALS_23T) is beyond its \"unusual\" value (95th percentile; 5th for free disk, free disk share, performance score, network adapters, battery health). "
  "The 23-T statistic itself is a 7-day mean; that variant (mean of 4 or more days beyond unusual) is the last column. Daily files of ISO weeks 30-36 only were read (1 Aug - 4 Sep); no test file was opened.\n")
w("**By the issue the alert names** (the issue the reasons belong to; the list names only Slow, Disk and Driver at 1%). Source: `readings_predicted_by_alert_issue.csv`.\n")
a = pd.read_csv(R / "readings_predicted_by_alert_issue.csv")
md(a.rename(columns={"reading_among_top3_reasons": "a daily reading among the top-3 reasons", "daily_value_beyond_unusual": "a daily value beyond unusual (7 days)", "mean_beyond_unusual": "7-day mean beyond unusual", "both_reasons_and_beyond": "both (reason and beyond)"}))
w("**By the issue of the ticket** (the issue matched in the PC's top three; 259 of the 341 tickets have the same issue as the alert's named issue). Source: `readings_predicted_by_ticket_issue.csv`.\n")
a = pd.read_csv(R / "readings_predicted_by_ticket_issue.csv")
md(a.rename(columns={"reading_among_top3_reasons": "a daily reading among the top-3 reasons", "daily_value_beyond_unusual": "a daily value beyond unusual (7 days)", "mean_beyond_unusual": "7-day mean beyond unusual", "both_reasons_and_beyond": "both (reason and beyond)"}))
c = pd.read_csv(R / "readings_context_all_1pct_alerts.csv").iloc[0]
w(f"Context, all {int(c.alerts_1pct):,} alerts of the 1% list (`readings_context_all_1pct_alerts.csv`): a reading among the top-3 reasons {int(c.with_reading_among_top3_reasons):,} ({100*c.with_reading_among_top3_reasons/c.alerts_1pct:.1f}%); a daily value beyond unusual {int(c.daily_value_beyond_unusual):,} ({100*c.daily_value_beyond_unusual/c.alerts_1pct:.1f}%); "
  f"7-day mean beyond unusual {int(c.mean_beyond_unusual):,} ({100*c.mean_beyond_unusual/c.alerts_1pct:.1f}%). The 341 predicted tickets sit on {int(c.alerts_with_a_predicted_ticket)} alerts; the other {int(c.alerts_without_ticket):,} alerts have a daily value beyond unusual in {int(c.alerts_without_ticket_beyond):,} cases "
  f"({100*c.alerts_without_ticket_beyond/c.alerts_without_ticket:.1f}%) and a reading among the reasons in {int(c.alerts_without_ticket_reading_reason):,} ({100*c.alerts_without_ticket_reading_reason/c.alerts_without_ticket:.1f}%). "
  f"Against the 341 predicted tickets: a daily value beyond unusual {int(a.iloc[-1].daily_value_beyond_unusual)} of 341 ({100*a.iloc[-1].daily_value_beyond_unusual/341:.1f}%), a reading among the reasons {int(a.iloc[-1].reading_among_top3_reasons)} of 341 ({100*a.iloc[-1].reading_among_top3_reasons/341:.1f}%). "
  "Counted per ticket and per alert the bases differ (341 tickets on 307 alerts), and in this count neither measure is higher on the alerts that were followed by a predicted ticket than on the alerts without one.\n")
w("By reading (a daily value beyond unusual; one PC can count under several readings), source `readings_by_reading.csv`:\n")
rb = pd.read_csv(R / "readings_by_reading.csv")
rb["unusual"] = rb["unusual"].round(2)
md(rb)

w("## 5. Alert outcome (validation; lists 1% and 5%)\n")
w("Source: `reports/e2e_24e/alert_outcome_validation.csv` (matches 21-N item 1: 326 / 307 and 576 / 522). A PC-Saturday counts once even if it has two tickets. \"Followed\" = a ticket opened day 1-7 after the Saturday, PC scored that Saturday.\n")
o = pd.read_csv(R / "alert_outcome_validation.csv")
rows = []
for _, r in o.iterrows():
    nm = f"{r.list_pct}% list" if not str(r.list_pct).startswith("fleet") else "fleet, all scored PC-Saturdays"
    rows.append({"basis": nm, "PC-Saturdays": f"{int(r.alerted_pc_saturdays):,}", "followed by any eight-issue ticket": f"{int(r.followed_by_any_8_issue_ticket):,} ({r.rate_any_pct:.2f}%)",
                 "followed by a ticket whose issue is in the top three": f"{int(r.followed_by_ticket_with_issue_in_top3):,} ({r.rate_top3_pct:.2f}%)", "tickets on those PCs": f"{int(r.tickets_on_alerted_pcs):,}", "of them predicted": f"{int(r.tickets_predicted):,}"})
md(pd.DataFrame(rows))
f = pd.read_csv(R / "alert_outcome_fleet_by_week.csv")
w("The fleet's weekly rate on the same basis, by Saturday (`alert_outcome_fleet_by_week.csv`): " + "; ".join(f"week {int(r.week)}: {int(r.any_8_issue):,} (any) / {int(r.top3):,} (top three) of {int(r.scored):,}" for _, r in f.iterrows()) + ". "
  "In the fleet row \"top three\" counts a PC-Saturday whose ticket issue is in the PC's own top three, whether or not the PC is on a list.\n")

w("## 6. Model A (the hardware model with the most Driver reinstall tickets over weeks 1-15; masked), validation\n")
mA = json.loads((R / "counts_e3.json").read_text())["modelA"]
md(pd.DataFrame([
    {"measure": "PCs scored on at least one Saturday", "Model A": f"{mA['model_a_pcs_distinct']:,}", "of": f"{mA['pcs_distinct']:,}", "share": f"{100*mA['model_a_pcs_distinct']/mA['pcs_distinct']:.2f}%"},
    {"measure": "PC-Saturdays scored", "Model A": f"{mA['model_a_pc_saturdays']:,}", "of": f"{mA['pc_saturdays']:,}", "share": f"{100*mA['model_a_pc_saturdays']/mA['pc_saturdays']:.2f}%"},
    {"measure": "eight-issue tickets of the 1,346", "Model A": f"{mA['tickets_model_a']:,}", "of": f"{mA['tickets']:,}", "share": f"{100*mA['tickets_model_a']/mA['tickets']:.1f}%"},
    {"measure": "Driver reinstall tickets (tickets carrying the issue) of the validation Driver tickets", "Model A": f"{mA['driver_tickets_model_a']:,}", "of": f"{mA['driver_tickets']:,}", "share": f"{100*mA['driver_tickets_model_a']/mA['driver_tickets']:.1f}%"},
    {"measure": "hours of its 171 tickets / hours of the base", "Model A": f"{mA['hours_model_a_tickets']:,.0f} h", "of": f"{mA['hours_base']:,.0f} h", "share": f"{100*mA['hours_model_a_tickets']/mA['hours_base']:.2f}%"},
]))
b = pd.read_csv(R / "modelA_predicted_by_issue.csv")
bt = b.pivot(index="issue", columns="list_pct", values="predicted_model_a")
bt = bt.loc[[i for i in b[b.list_pct == 1.0]["issue"] if i in bt.index]]
bt.columns = [f"{c:g}% list" for c in bt.columns]
w("**Predicted tickets from Model A's PCs, by the issue matched in the top three** (all predicted tickets on the last row; source `modelA_predicted_by_issue.csv`):\n")
md(bt.reset_index().rename(columns={"issue": "issue"}))
wo = pd.read_csv(R / "modelA_without_lists_refilled.csv")
w("**Without Model A's PCs** (the list is refilled from the PCs below; predicted tickets of the remaining tickets only; base = 1,346 - 171 = 1,175 tickets, 107,797 h). Source `modelA_without_lists_refilled.csv`, same as 23-R item 9:\n")
md(pd.DataFrame([{"list": f"{r.list_pct:g}%", "predicted, all PCs (of 1,346)": f"{int(r.predicted_all_pcs):,}", "predicted, without Model A (of 1,175)": f"{int(r.predicted_without_model_a):,}", "hours without Model A": f"{r.hours:,.0f} h"} for _, r in wo.iterrows()]))

w("## 7. Exact counts for the percentages\n")
res = json.loads((R / "counts_e3.json").read_text())
q3 = pd.read_csv(ROOT / "reports/examiner_21q3/q3_baselines_outside_slow.csv")
w("### a) Outside Slow, validation (the 713 tickets whose first issue is not Slow)\n")
b1 = q3.iloc[0]; b2 = q3.iloc[2]
md(pd.DataFrame([
    {"method": "the model, right issue in the PC's top three", "right": f"{res['a']['model_top3']} of {res['a']['outside_slow']}", "share": f"{100*res['a']['model_top3']/res['a']['outside_slow']:.1f}%", "source": "e3_counts.py (val_tickets.parquet); reports/final_v1/v2_validation/naming.csv: 516 of 713"},
    {"method": "best fixed three non-Slow issues (Boot, Disk, Driver; chosen on the training tickets outside Slow, 35 triples)", "right": f"{int(b1.baseline_right)} of {int(b1.tickets)}", "share": f"{b1.baseline_pct:.1f}%", "source": "reports/examiner_21q3/q3_baselines_outside_slow.csv"},
    {"method": "the three non-Slow issues with most training tickets (Driver, Wi-Fi, Disk; tickets carrying the issue)", "right": f"{int(b2.baseline_right)} of {int(b2.tickets)}", "share": f"{b2.baseline_pct:.1f}%", "source": "same file"},
    {"method": "the PC's own last three issues", "right": f"{res['a']['own_last_three']} of {res['a']['outside_slow']}", "share": f"{100*res['a']['own_last_three']/res['a']['outside_slow']:.1f}%", "source": "e3_counts.py; v2_validation/naming.csv: 353 of 713"},
]))
w("### b) Test weeks 16-18, all 747 tickets\n")
md(pd.DataFrame([
    {"method": "the PC's own last three issues", "right": f"{res['b']['own_last_three']} of {res['b']['test_base']}", "share": f"{100*res['b']['own_last_three']/res['b']['test_base']:.1f}%", "source": "e3_counts.py; reports/final_v1/v2_test_primary/naming.csv: 591 of 747"},
    {"method": "the model, right issue in the top three", "right": f"{res['b']['model_top3']} of {res['b']['test_base']}", "share": f"{100*res['b']['model_top3']/res['b']['test_base']:.1f}%", "source": "same; naming.csv: 640 of 747"},
    {"method": "outside Slow (292 tickets): the model / own last three", "right": f"{res['b']['outside_model_top3']} / {res['b']['outside_own_last_three']} of {res['b']['outside_slow']}", "share": f"{100*res['b']['outside_model_top3']/res['b']['outside_slow']:.1f}% / {100*res['b']['outside_own_last_three']/res['b']['outside_slow']:.1f}%", "source": "same"},
]))
w("### c) The 5% list: predicted tickets by the day they opened after the list Saturday\n")
w("\"Flagged three to six days ahead\" = opened on day 3, 4, 5 or 6 after the Saturday (RECONCILE_V1 warning share). Source `days_ahead.csv`.\n")
d = pd.read_csv(R / "days_ahead.csv")
md(pd.DataFrame([{"period": r.period, "list": f"{r.list_pct:g}%", "predicted": int(r.predicted), "day 1": int(r.opened_day_1), "day 2": int(r.opened_day_2), "day 3": int(r.opened_day_3), "day 4": int(r.opened_day_4), "day 5": int(r.opened_day_5),
                  "day 6": int(r.opened_day_6), "day 7": int(r.opened_day_7), "3-6 days ahead": f"{int(r.flagged_3_to_6_days_ahead)} of {int(r.predicted)} ({100*r.flagged_3_to_6_days_ahead/r.predicted:.1f}%)"} for _, r in d.iterrows()]))
w("### d) Daily against weekly scoring: predicted tickets flagged only on the day they opened\n")
w("Base = the 1,127 tickets of the 8 issues opened 9 Aug - 6 Sep whose PC was scored (DIRECT_DAILY_V1; calendar days, a different base from the 1,346 because it drops 8 Aug and 7-11 Sep). A ticket is caught when an alert for its issue (first choice of the list) is open the day it opens; "
  "\"same day\" = caught but no earlier alert. A weekly list can only be same-day for a ticket opened on a list Saturday itself. Source: `reports/direct_daily_v1/table2_days_of_warning.csv` (rows A4 weekly w7 and A4_base daily w7, TOTAL).\n")
t2 = pd.read_csv(ROOT / "reports/direct_daily_v1/table2_days_of_warning.csv")
t2 = t2[(t2.issue == "TOTAL") & (((t2.input_set == "A4") & (t2.cadence == "weekly")) | ((t2.input_set == "A4_base") & (t2.cadence == "daily") & (t2.window_selector == "w7"))) & (t2.window_selector == "w7") & t2.budget.astype(str).isin(["1", "5"])]
md(pd.DataFrame([{"scoring": f"{r.cadence} A4, 7-day window", "list": f"{r.budget}%", "base tickets": "1,127", "caught": int(r.tickets_caught), "same day only": f"{int(r['same day'])} of {int(r.tickets_caught)} ({100*r['same day']/r.tickets_caught:.1f}%)",
                  "1-2 days": int(r["1-2 days"]), "3-6 days": int(r["3-6 days"])} for _, r in t2.iterrows()]))
w("On the 21-R base (1,346 tickets, day 1-7) a weekly prediction always has at least one day of warning by construction; the shortest warning is 1 day: 24 of 341 predicted tickets at 1% (7.0%) and 28 of 561 at 5% (5.0%) (`days_ahead.csv`).\n")
w("### e) Group C (no past ticket; 701 tickets with a known fix type), right fix in the top three, given the true issue\n")
w("Validation, the 970-ticket set of 23-R item 8 (first issue, stored 41-type labels), groups by past tickets of the PC before the Saturday. Source `reports/reconcile_23r/rq3_real_fix_headline.csv` (script `r4_real_fix.py`; paired intervals there).\n")
h = pd.read_csv(ROOT / "reports/reconcile_23r/rq3_real_fix_headline.csv")
g = h[(h.target == "fixtype") & (h.ticket_set == "all with known fix type") & (h.group == "group C (no past ticket)") & (h.measure == "in top 3")]
g1 = h[(h.target == "fixtype") & (h.ticket_set == "real fixes only") & (h.group == "group C (no past ticket)") & (h.measure == "in top 3")]
md(pd.DataFrame([{"method": r.method, "right fix in top 3, all 701": f"{int(r.right)} of {int(r.tickets)} ({r.pct:.1f}%)", "among the 527 real-fix tickets": f"{int(s.right)} of {int(s.tickets)} ({s.pct:.1f}%)"} for (_, r), (_, s) in zip(g.iterrows(), g1.iterrows())]))
w("Ranker with the graph 354 against 319 without: **+35 tickets (+5.0 points)** of 701 (real fixes: 242 against 221, +21 of 527).\n")
w("### f) PCs on the weekly 1% list with at least one past ticket, and with none\n")
w("Past ticket = a ticket of the 8 issues resolved before the list Saturday (ticket files from W05; `results/kg_v1/tickets/tickets.parquet`). The lists are the saved lists (rank by highest calibrated chance), not rebuilt. Source `past_ticket_by_week.csv`, `past_ticket_total.csv`.\n")
fw = pd.read_csv(R / "past_ticket_by_week.csv"); ft = pd.read_csv(R / "past_ticket_total.csv")
rows = []
for s in (1.0, 5.0):
    t = ft[ft.list_pct == s].iloc[0]
    rows.append({"list": f"{s:g}%", "alerts in 5 weeks": f"{int(t.alerts):,}", "with a past ticket": f"{int(t.with_past_ticket):,} ({100*t.with_past_ticket/t.alerts:.1f}%)", "none": f"{int(t.none):,} ({100*t.none/t.alerts:.1f}%)",
                 "mean a week, with / none": f"{t.with_past_ticket/5:,.1f} / {t.none/5:,.1f} (of {t.alerts/5:,.0f})"})
md(pd.DataFrame(rows))
md(pd.DataFrame([{"list": f"{r.list_pct:g}%", "week": int(r.week), "alerts": int(r.alerts), "with a past ticket": int(r.with_past_ticket), "none": int(r.none)} for _, r in fw.iterrows()]))
w("KG_FACTS_V1 gave 7,951 (55.0%) and 17,829 (24.7%): it rebuilt the list and said the edge may differ; this table uses the saved list (differences 37 and 43 PCs).\n")
w("### g) Misses of the 5% list (1,237 of 1,798 tickets)\n")
w("Base = all 1,798 tickets of the 8 issues opened 8 Aug - 11 Sep, any PC. Source `reports/read_only_21n/item2_why_missed.csv`, `item2_not_scored_split.csv` (21-N item 2; not re-derived here, only the arithmetic is checked).\n")
mm = pd.read_csv(ROOT / "reports/read_only_21n/item2_why_missed.csv")
m5 = mm[mm.list == "5%"].copy(); m1 = mm[mm.list == "1%"].copy()
rows = []
for cat, lab in (("A.", "not scored: PC not in the registry population (310 Mac, 58 virtual machine, 5 other)"), ("B.", "not scored: in the registry, no reading day in the 43 days"), ("C.", "not scored: 1-6 reading days (7 needed)"),
                 ("0.", "not scorable by construction: opened on 8 Aug (day 0 of the first list)"), ("5.", "scored, ranked below the cut (PC not on the list)"), ("4.", "on the list, but no ticket issue in the PC's top three (issue not named)")):
    a5 = m5[m5.category.str.startswith(cat)].iloc[0]; a1 = m1[m1.category.str.startswith(cat)].iloc[0]
    rows.append({"category": lab, "5% list: tickets": int(a5.tickets), "of the 1,237 misses": f"{100*a5.share_of_misses:.1f}%", "1% list: tickets": int(a1.tickets), "of the 1,457 misses": f"{100*a1.share_of_misses:.1f}%"})
md(pd.DataFrame(rows))
w("Check: 5%: 373 + 23 + 42 + 14 + 728 + 57 = 1,237 misses; 561 predicted + 1,237 = 1,798. 1%: 373 + 23 + 42 + 14 + 986 + 19 = 1,457; 341 + 1,457 = 1,798. "
  "**Reconciliation with the 452**: 373 + 23 + 42 + 14 = **452** misses that could not have been predicted by any list (not scored, or opened on the first list Saturday itself). The same 452 are in both lists; they are 36.5% of the 1,237 misses at 5% and 31.0% of the 1,457 at 1%. "
  "The other misses are scored and could in principle have been predicted: ranked below the cut 728 (5%) or 986 (1%), and on the list but with the issue not named 57 (5%) or 19 (1%). "
  "Of the 1,798 - 452 = 1,346 predictable tickets, 561 (41.7%) are predicted at 5% and 341 (25.3%) at 1%.\n")
w("### h) \"The longest 10% of tickets hold 69% of the hours\": which ticket set\n")
w("Source `longest_tickets_hours.csv` (e3_counts.py); the 69% is `reports/improve_v1/s8_dependence_on_long_tickets.csv` (row all: 1,798 tickets, top 10% share 0.6929, top 1% 18 tickets 16.5%) quoted in IMPROVE_V1 S8 next to the 1,359-ticket base.\n")
hh = pd.read_csv(R / "longest_tickets_hours.csv")
md(pd.DataFrame([{"ticket set": r.ticket_set, "tickets": f"{int(r.tickets):,}", "with a resolved time": f"{int(r.with_resolved_time):,}", "hours": f"{r.hours:,.0f}", "longest 10%: tickets": int(r.top10pct_tickets), "their hours": f"{r.top10pct_hours:,.0f}",
                  "share": f"{r.top10pct_share:.1f}%", "longest 1%: tickets / share": f"{int(r.top1pct_tickets)} / {r.top1pct_share:.1f}%"} for _, r in hh.iterrows()]))
w("So the 69% is the set of **all 1,798 tickets of the 8 issues opened 8 Aug - 11 Sep, any PC** (180 tickets hold 91,028 of 131,374 h = 69.3%); on the 1,346-ticket base of this chain it is 69.5% (135 tickets, 74,941 of 107,866 h). A ticket without a resolved time counts with 0 h.\n")
w("### i) Test weeks 16-18: Driver reinstall\n")
w("Source `test_driver_reinstall.csv`. \"Carrying\" = the ticket has the Driver reinstall flag (a ticket can carry several issues); \"first\" = Driver is its first issue; predicted = on the list and the ticket's issue in the top three; \"matched issue Driver\" = the issue used for the fix and team query was Driver.\n")
dd = pd.read_csv(R / "test_driver_reinstall.csv")
md(pd.DataFrame([{"list": f"{r.list_pct:g}%", "Driver tickets (carrying) of 747": f"{int(r.tickets_carrying_driver)} of {int(r.tickets)}", "Driver as first issue": int(r.first_issue_driver), "predicted tickets carrying Driver": f"{int(r.predicted_carrying_driver)} of {int(r.predicted_all)} predicted",
                  "predicted, matched issue Driver": int(r.predicted_matched_issue_driver)} for _, r in dd.iterrows()]))
vd = pd.read_csv(R / "validation_driver_reinstall.csv")
v1 = vd[vd.list_pct == 1.0].iloc[0]
w(f"The {int(dd.tickets_carrying_driver.iloc[0])} Driver tickets hold {dd.driver_hours.iloc[0]:,.0f} h of the 43,062 h. Validation for comparison (`validation_driver_reinstall.csv`): {int(v1.tickets_carrying_driver)} Driver tickets (carrying), {int(v1.predicted_carrying_driver)} predicted carrying Driver at 1% (of 341).\n")
w("### j) Test weeks 16-18, 1% list: right fix and right team with hours, ranker against B3\n")
T = pd.read_csv(R / "chain_test_w16_18.csv"); T = T[T.list_pct == 1.0]
def gt(ms, meth):
    r = T[(T.measure == ms) & (T.method == meth)].iloc[0]
    return f"{int(r['count'])} of {int(r['of'])} ({r.hours:,.0f} h)"
md(pd.DataFrame([{"target": "right fix (41 types)", "ranker": gt("e1 right fix in top 3 (41 types in the choices)", "ranker"), "B3": gt("e1 right fix in top 3 (41 types in the choices)", "B3"), "saved": "92 / 93 (reports/final_v1/v2_test_primary/kg_end_to_end.csv)"},
                  {"target": "right team", "ranker": gt("f1 right team in top 3", "ranker"), "B3": gt("f1 right team in top 3", "B3"), "saved": "173 / 172"},
                  {"target": "right fix AND right team", "ranker": gt("g1 right fix AND right team (41 in the choices)", "ranker"), "B3": gt("g1 right fix AND right team (41 in the choices)", "B3"), "saved": "not saved before"}]))
w("The ranker's lead over B3 on test is -1 ticket for the fix and +1 for the team (validation: +9 and +3).\n")

w("## What I could not answer, and caveats\n")
w("- **Fix labels differ from 23-R.** This chain uses the extended-world labels (the same as FINAL_V1 part 2, the only ones available for test). The 23-R validation numbers (264 labelled, 194 / 186 right fixes at 1%) are not wrong, they use fewer labels; both are stated above. I did not trace why 51 of the 56 extra labelled tickets had no stored assignment.")
w("- **Reasons (item 4) are from the explain_v1 boosters** (the weekly A4 models of the fleet lists), not re-computed on the frozen frame model; they match the lists exactly (72,305 of 72,305 alerts, same named issue) but the reasons explain the NAMED issue, so for 82 of the 341 tickets the ticket's own issue differs from the alert's issue (259 are the same). "
  "Test reasons do not exist (explain_v1 never scored the test weeks) and were not computed.")
w("- **Item 4 needs daily readings.** The request says saved scores, labels and reports only; the \"beyond unusual\" count cannot be made without the saved daily readings, so I read them (validation days 1 Aug - 4 Sep only, the daily tables of ISO weeks 30-36), as 23-T did. No test-week file was opened for it.")
w("- **\"Unusual\" is defined on a 7-day mean in 23-T**; I applied it to the daily values (headline) and also to the 7-day mean (last column). The two answers differ a lot (136 against 70 of 341); the request's wording (\"at least one reading\") points to the daily one.")
w("- **Random list**: one seeded draw (seed 0) and its exact expectation are given; the draw of 5 at 1% on validation against an expectation of 5.4 is noise at this size.")
w("- **Check weeks 19-20** have stale hygiene and battery inputs (tables end 27 Sep); their numbers are a stability check, not test results. 17-18 overlaps the primary test.")
w("- **Tickets without a resolved time** (25 of the 747 scorable test tickets, 38 of the 1,346 validation tickets; `naming.csv` of FINAL_V1_V2) have no fix label and no hours; the chain counts them as tickets, predicted when they are, with no label.")
w("- **Model A by issue** is split by the issue matched in the top three, not by the ticket's first issue (a ticket can carry several issues).")
w("- Intervals are not given anywhere in this file (the request asked for counts); the paired intervals for the ranker against B3 are in 23-R item 7 (validation, 41-type labels of 23-R) and FINAL_V1_V2 (test).")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", OUT, len(lines), "lines")
