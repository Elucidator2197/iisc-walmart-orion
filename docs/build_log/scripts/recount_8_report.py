"""Recount stage 8: writes docs/build_log/RECOUNT_AFTER_REFRESH.md and .csv from the scratch files of stages 2-7 (items 1-9, 10) and the saved reports (OLD numbers).
Counts, hours and aggregates only: no PC names, serials, user names, ticket numbers or ticket text.
Run: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/recount_8_report.py <scratch_dir>"""
import glob, json, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, "src")
SCR = sys.argv[1].rstrip("/") + "/"
BL = "docs/build_log/"
cmp_ = pd.read_csv(SCR + "cmp_long.csv")
dec = pd.read_csv(SCR + "decompose.csv").set_index("block")
lf = pd.read_csv(SCR + "linkfields_change.csv")
b15 = json.load(open(SCR + "item9_bulk15.json"))
meta = json.load(open(SCR + "signal_meta.json"))
refc = pd.read_csv(BL + "TICKET_REFRESH_COMPARE.csv")
fld = refc[refc["table"] == "field changes (tickets in both)"].set_index("item")["tickets"]
OUT_ROWS = []


# ---------------------------------------------------------------------------------------------------------------- formatting
def num(v, name=""):
    if v is None or (isinstance(v, float) and v != v) or v == "":
        return "–"
    if isinstance(v, str):
        return v
    n = name.lower()
    if "share" in n or "within" in n:
        return f"{100 * v:.1f}%"
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v)):,}"
    if "days" in n and abs(v) < 50:
        return f"{v:.3f}"
    if abs(v) < 1:
        return f"{v:.3f}"
    if abs(v) < 10:
        return f"{v:.2f}"
    return f"{v:,.1f}"


def pct(old, new):
    if old is None or new is None or old != old or new != new or old == 0:
        return None
    return 100 * (new - old) / abs(old)


def code_for(item, table, row, col, old, new, same):
    """Reason codes of a change over 1 %: P longer period, L ticket fields updated (link, title, category), T resolved times filled, S small base."""
    c = []
    cl = col.lower()
    timey = any(k in cl for k in ("hour", "median", "percentile", "no resolved", "no usable", "open over", "over 7", "named hours", "days", "within", "no time", "resolved time")) or "time bands" in table
    sp = pct(old, same) if same is not None and same == same else None
    if item in (1, 2, 3, 5) and not timey:
        if sp is None or abs(sp) <= 1:
            c.append("P")
        else:
            c.append("L")
            if abs(pct(same, new) or 0) > 1:
                c.append("P")
    elif item in (4, 6, 7, 8) and "live" not in table and timey:
        c.append("T")
        if sp is not None and same is not None and abs(pct(same, new) or 0) > 1:
            c.append("P")
    elif item in (4, 6) and not timey:
        c.append("P" if (sp is None or abs(sp) <= 1) else "L")
    elif item in (7, 8):
        if "live" in table or "W44" in table:
            c.append("P")
            if timey:
                c.append("T")
            if not timey and sp is not None and abs(sp) > 1 and abs(pct(same, new) or 0) <= 1:
                c = ["L"] if abs(sp) > 1 else c
        elif timey:
            c.append("T")
        else:
            c.append("L")
    elif item == 9:
        c.append("T" if timey or "hours" in cl else "L")
        if "rule c" in table:
            c.append("R")
    if (not timey) and old is not None and old == old and abs(new - old) <= 5 and abs(old) < 100:
        c.append("S")
    return "+".join(dict.fromkeys(c)) if c else "X"


LEGEND = {
    "P": ("Longer period", f"NEW holds {int(cmp_[(cmp_['item'] == 1) & (cmp_['row'] == 'total tickets')]['new_num'].iloc[0] - 3954917):,} tickets more than OLD: 43,526 opened after 24 Oct 22:23 (the old store ended there: the rest of W43 and W44 up to 28 Oct) and 7 opened earlier that the old pull had missed. The 'NEW same period' column cuts NEW at the old last opened time; where it is within 1% of OLD the change is this extension only."),
    "L": ("Ticket fields updated", f"The refresh re-pulled W30-W44 and records changed after the old pull. Of {int(fld['resolved_at unchanged'] + fld['resolved_at newly filled'] + fld['resolved_at changed'] + fld['resolved_at cleared']):,} tickets in both versions, state changed on {int(fld['state changed']):,}. For the tickets that entered or left population P (validation W32-W36 and test W37-W41, 66 tickets), the fields the rules read had changed: 21 left and 27 joined because the CI, serial, title or description changed, 18 joined because category, subcategory or CI class changed (table in 'What changed in the data'). Tickets can therefore be tied to another PC, no longer tied, or fit another issue. The absolute differences are small (tens of tickets)."),
    "T": ("Resolved times filled", f"{int(fld['resolved_at newly filled']):,} tickets had no resolved time at the old pull and have one now, {int(fld['resolved_at changed'])} changed and {int(fld['resolved_at cleared'])} were cleared (W30-W44, tickets in both versions). Tickets that were still open are the slow ones: they leave 'no resolved time', add hours (validation: +{dec.loc['validation W32-W36', 'hours_added_by_newly_filled']:,.0f} h from {int(dec.loc['validation W32-W36', 'both_resolved_newly_filled'])} tickets), and raise medians, percentiles and tickets open over 7 days."),
    "S": ("Small base", "The percentage looks large because the count is small; the absolute difference is 5 or fewer."),
    "R": ("Random rule", "Rule c names 3 issues at random with a fixed seed; its picks change when the ticket set changes, so its counts move without any change in the tickets of the issue."),
    "X": ("Other", "Not covered by the codes above; see the row."),
}


def why_text(code):
    return "; ".join(f"{k}: {LEGEND[k][0]}" for k in code.split("+") if k in LEGEND)


def cellx(old, new, same, name="", item=0, table="", row="", record=True):
    p = pct(old, new)
    s = num(old, name) if old is not None and old == old else "–"
    t = num(new, name)
    if old is not None and new is not None and old == new:
        return f"{t} (=)"
    if old is None or old != old:
        return f"– → {t}"
    if p is None:
        return f"{s} → {t}"
    if abs(p) > 1:
        code = code_for(item, table, row, name, old, new, same)
        return f"{s} → **{t}** ({p:+.1f}%) [{code}]"
    return f"{s} → {t} ({p:+.1f}%)"


def mdtable(header, rows):
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]


L = []
for r in cmp_.itertuples(index=False):
    pass

# ---------------------------------------------------------------------------------------------------------------- header
L += ["# Recount of every number of the report on the refreshed data", "",
      "Written for the project lead (Orion Early Warning, Issue B). Counts, hours and aggregates only: no PC names, serials, user names, ticket numbers or ticket text. Read-only on data/store and data/raw; "
      "the only files written are this report, RECOUNT_AFTER_REFRESH.csv and the scripts docs/build_log/scripts/recount_*.py.", "",
      "**OLD** = the number in the report today (the saved reports of the 25 Oct store: docs/eda/*, docs/build_log/ISSUE_B_*.csv, results/issue_b). **NEW** = recomputed here on the active ticket store "
      "`data/store/tickets_refresh_vpn1` (the store configs/project.yaml points to; tickets up to 28 Oct 10:36) and the population results/issue_b_refresh/population/P.parquet (a resolved time from 29 Oct on is unusable). "
      "**NEW same period** = NEW cut at the OLD last opened time (24 Oct 22:23:00), to tell the effect of the refresh from the effect of the longer period. A cell reads `OLD → NEW (change)`; "
      "a change over 1% is in bold with its reason code(s) in brackets (legend below). `(=)` = identical.", "",
      "Every number is recomputed from the data except OLD, which comes from the saved reports (the old ticket store was deleted in step 10h2). Checks that the recount reproduces the saved reports: "
      "the funnel ends at exactly 131,689 tickets in P and every P ticket is tied with no rule conflict; the issue flags recomputed from the rules equal the flags stored in P for all 8 target and 7 left-out issues; "
      "all 288 block cells of item 7 equal the step-10g refresh report; all 324 cells of round 1 validation (item 9) equal ISSUE_B_REPORT_TABLES.csv for OLD and ISSUE_B_REPORT_TABLES_refresh.csv for NEW.", "",
      "## Reason codes", ""]
for k, (a, b) in LEGEND.items():
    L.append(f"- **{k} – {a}.** {b}")
L.append("")

# ---------------------------------------------------------------------------------------------------------------- FIRST
L += ["## First: the top-process re-pull", "",
      "**(a) Day files with metric_max exactly 99999.0:** 0 PC-days in the 200 day files of data/raw/orion/backfill_vpn2/top_process_metric_daily_detail/ (was about 2.6 million, 3.95% of PC-days). "
      "Rows read: 66,909,810. Empty metric_max: 2,609,178 (3.90%). Values of 99,999 or more: 114 (8 are above 1e12, in the file as numbers that cannot be real). Text sentinel -99999: 0. Negative values: 0. "
      "So `repair_top_process` (which nulls rows with metric_max == 99999.0) finds nothing and is harmless; it stays.", "",
      "**(b) Rebuild:** only the top-process table was rebuilt, by `build_aggregate_tables` (the table step of rebuild-orion; it skips week files that exist, and a check before running showed top processes was the only table with missing weeks, 30 of 30). "
      "Not run: rebuild-orion's history conversion and coverage step (they would rewrite the coverage reports). Result: data/features/backfill_vpn2_tables/top_process_metric_daily_detail/2026-W15 … W44 (30 week files, 327 MB). "
      "W15–W36 (the weeks the check reads): 49,580,110 PC-days, 1,953,195 with no metric (3.94%), 0 `sentinel_day`. Free disk stayed at 35–36 GB; one process at a time.", ""]

# ---------------------------------------------------------------------------------------------------------------- what changed
d = dec
L += ["## What changed in the data (read this first)", "",
      f"- Ticket store: {int(cmp_[(cmp_['item'] == 1) & (cmp_['row'] == 'total tickets')]['new_num'].iloc[0]):,} tickets (OLD 3,954,917), no duplicate ticket numbers, no ticket lost. Weeks W05-W29 are identical; the refresh covers W30-W44.",
      f"- Tickets in both versions: {int(fld['resolved_at unchanged'] + fld['resolved_at newly filled'] + fld['resolved_at changed'] + fld['resolved_at cleared']):,}; resolved_at newly filled {int(fld['resolved_at newly filled']):,}, changed {int(fld['resolved_at changed'])}, cleared {int(fld['resolved_at cleared'])}; state changed {int(fld['state changed']):,} (source: TICKET_REFRESH_COMPARE.csv).",
      "- The train block (W22-W31) is unchanged to the last ticket and hour.", "",
      "Tickets of the 8 issues, OLD against NEW population, ticket by ticket:", ""]
L += mdtable(["block", "tickets OLD", "tickets NEW", "only in OLD", "only in NEW", "of those opened after 24 Oct", "resolved time newly filled", "hours added by those", "resolved changed", "resolved cleared", "hours OLD", "hours NEW"],
             [[b, f"{int(r.old_tickets):,}", f"{int(r.new_tickets):,}", int(r.only_old), int(r.only_new), "" if r.only_new_opened_after_24oct != r.only_new_opened_after_24oct else int(r.only_new_opened_after_24oct), int(r.both_resolved_newly_filled),
               f"{r.hours_added_by_newly_filled:,.1f}", "" if r.both_resolved_changed != r.both_resolved_changed else int(r.both_resolved_changed), "" if r.both_resolved_cleared != r.both_resolved_cleared else int(r.both_resolved_cleared), f"{r.old_hours:,.1f}", f"{r.new_hours:,.1f}"]
              for b, r in d.iterrows()])
L += ["", "Why the 66 tickets of validation and test entered or left the population (old raw pull against new store; counts):", ""]
L += mdtable(["group", "what changed", "tickets"], [[r.group, r.what, int(r.tickets)] for r in lf.itertuples()])
L.append("")

# ---------------------------------------------------------------------------------------------------------------- items 1-8 helpers
def sel(item, table=None, tprefix=None):
    x = cmp_[cmp_["item"] == item]
    if table is not None:
        x = x[x["table"] == table]
    if tprefix is not None:
        x = x[x["table"].str.startswith(tprefix)]
    return x


def csvadd(x):
    for r in x.itertuples(index=False):
        col = str(r.column)
        code = code_for(r.item, r.table, r.row, col, r.old_num, r.new_num, r.same_num) if (r.over_1pct and r.old_num == r.old_num) else ""
        OUT_ROWS.append(dict(item=r.item, table=r.table, row=r.row, column=col, old=r.old, new=r.new, new_same_period=r.new_same_period, change_pct=r.change_pct, over_1pct=bool(r.over_1pct), why_code=code, why=why_text(code) if code else ""))


def cellrow(x, row, col):
    q = x[(x["row"] == row) & (x["column"] == col)]
    if q.empty:
        return "–"
    r = q.iloc[0]
    return cellx(r.old_num if r.old_num == r.old_num else None, r.new_num, r.same_num if r.same_num == r.same_num else None, col, int(r["item"]), r["table"], row)


# ---------------------------------------------------------------------------------------------------------------- item 1
x1 = sel(1)
csvadd(x1)
L += ["## 1. Tickets", ""]
tt = x1[x1["table"] == "totals"]
rows = []
for r in tt.itertuples(index=False):
    if r.row in ("first opened", "last opened"):
        rows.append([r.row, r.old, r.new, r.new_same_period, "last opened of NEW is 28 Oct 10:36; OLD ended 24 Oct 22:23 (P)" if r.row == "last opened" else ""])
    else:
        rows.append([r.row, cellx(r.old_num, r.new_num, r.same_num, "tickets", 1, "totals", r.row), "", num(r.same_num), ""])
L += mdtable(["item", "OLD → NEW", "NEW same period", "note"], [[a, (f"{b} → {c}" if a in ("first opened", "last opened") else b), d_, e] for a, b, c, d_, e in rows]) + [""]
w = x1[x1["table"] == "tickets per ISO week of opening"]
L += ["Tickets per ISO week of opening (week of `opened_at`):", ""]
L += mdtable(["week", "OLD", "NEW", "NEW same period", "difference", "change"], [[r.row, f"{int(r.old_num):,}", f"{int(r.new_num):,}", f"{int(r.same_num):,}", f"{int(r.new_num - r.old_num):+,}", "" if r.new_num == r.old_num else ("new week (not in OLD) [P]" if r.old_num == 0 else (f"{r.change_pct:+.1f}% [{'P' if abs(r.same_vs_old_pct) <= 1 else 'L'}]" if r.over_1pct else f"{r.change_pct:+.1f}%"))] for r in w.itertuples(index=False)])
L += ["", "W43 gains 8,445 tickets: 7 opened before the old cut-off and missing from the old pull, the rest opened after 24 Oct 22:23. W44 (26-28 Oct) did not exist in OLD. Every other week is identical.", ""]

# ---------------------------------------------------------------------------------------------------------------- item 2
x2 = sel(2)
csvadd(x2)
L += ["## 2. Linking", "", "Rule per ticket as in docs/eda/linked/scripts (the first rule that fires is credited; every rule is also evaluated on its own). Cells: OLD → NEW.", ""]
pr = x2[x2["table"] == "per rule"]
cols2 = ["tickets tied by this rule (first rule that fires)", "rule fires on its own evaluation", "fires and no other rule fires", "fires and another rule fires too", "points to a different PC than another rule"]
L += mdtable(["rule"] + cols2, [[rn] + [cellrow(pr, rn, c) for c in cols2] for rn in ("full name", "short name", "serial", "text name")]) + [""]
tt = x2[x2["table"] == "totals"]
L += mdtable(["total", "OLD → NEW", "NEW same period"], [[r.row, cellx(r.old_num, r.new_num, r.same_num, "tickets", 2, "totals", r.row), num(r.same_num)] for r in tt.itertuples(index=False)]) + [""]

# ---------------------------------------------------------------------------------------------------------------- item 3
x3 = sel(3)
csvadd(x3)
L += ["## 3. Funnel", ""]
f1 = x3[x3["table"] == "funnel"]
fs1 = x3[x3["table"] == "funnel share of previous step"].set_index("row")
fs2 = x3[x3["table"] == "funnel share of all tickets"].set_index("row")
L += mdtable(["step", "tickets OLD → NEW", "NEW same period", "share of previous step OLD → NEW", "share of all tickets OLD → NEW"],
             [[r.row, cellx(r.old_num, r.new_num, r.same_num, "tickets", 3, "funnel", r.row), num(r.same_num), f"{100 * fs1.loc[r.row, 'old_num']:.2f}% → {100 * fs1.loc[r.row, 'new_num']:.2f}%", f"{100 * fs2.loc[r.row, 'old_num']:.3f}% → {100 * fs2.loc[r.row, 'new_num']:.3f}%"] for r in f1.itertuples(index=False)]) + [""]
L += ["The shares move by less than 0.1 percentage point. Funnel by ISO week (tied / conflicts removed / P):", ""]
wk = []
for k in sorted(set(x3[x3["table"].str.startswith("funnel by week")]["row"])):
    cells = []
    for lab in ("tied to a PC", "after conflicts removed", "P"):
        q = x3[(x3["table"] == "funnel by week: " + lab) & (x3["row"] == k)].iloc[0]
        cells.append(f"{int(q.old_num):,} → {int(q.new_num):,}" if q.old_num != q.new_num else f"{int(q.new_num):,} (=)")
    wk.append([k] + cells)
L += mdtable(["week", "tied", "conflicts removed", "P"], wk) + [""]

# ---------------------------------------------------------------------------------------------------------------- item 4
x4 = sel(4)
csvadd(x4)
L += ["## 4. How long tied tickets take", "",
      "Tied tickets = tied to a PC by ticket_links (OLD 139,987; docs/eda/linked_times G1). Resolution = resolved_at minus opened_at (not closed_at); pairs with an opened or resolved time outside 1 Jan 2026 - cut-off (OLD 26 Oct, NEW 29 Oct) or a negative duration are left out, as in the old study. Shares are of the tickets with a usable resolved time.", ""]
L += mdtable(["measure", "OLD → NEW", "NEW same period"], [[r.row, cellx(r.old_num, r.new_num, r.same_num, "days" if "day" in r.row and "share" not in r.row else r.row, 4, "resolution", r.row) if "day" in r.row or "hour" in r.row or "share" in r.row else cellx(r.old_num, r.new_num, r.same_num, r.row, 4, "resolution", r.row), num(r.same_num, r.row)] for r in x4.itertuples(index=False)]) + [""]
L += ["The 75th percentile rises 16% because tickets that were open at the old pull are now resolved, and they are the long ones; the median moves 3%; the shares within 1, 7 and 30 days move by less than 1%.", ""]

# ---------------------------------------------------------------------------------------------------------------- item 5
x5 = sel(5)
csvadd(x5)
L += ["## 5. Issues", "", "Rules of docs/eda/issues/scripts/issue_rules.py (unchanged), applied to the tickets of P. 'Non-device' = family other than Hardware.", ""]
a5 = x5[x5["table"] == "issues in P"]
L += mdtable(["measure", "OLD → NEW", "NEW same period"], [[r.row, cellx(r.old_num, r.new_num, r.same_num, "share" if "share" in r.row else r.row, 5, "issues in P", r.row), num(r.same_num, "share" if "share" in r.row else r.row)] for r in a5.itertuples(index=False)]) + [""]
b5 = x5[x5["table"].str.startswith("4 largest non-device issues (")]
L += ["The 4 largest non-device issues (the same four in OLD and NEW):", ""]
L += mdtable(["issue", "tickets OLD → NEW", "NEW same period"], [[r.row.split(": ", 1)[1], cellx(r.old_num, r.new_num, r.same_num, "tickets", 5, "issues in P", r.row), num(r.same_num)] for r in b5.itertuples(index=False)]) + [""]

# ---------------------------------------------------------------------------------------------------------------- item 6
x6 = sel(6)
csvadd(x6)
ex = json.load(open(SCR + "items_1_8_extra.json"))
tg = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
a6 = x6[x6["table"] == "the 8 issues, W05-W43"]
cols6 = ["tickets (under every issue they fit)", "tickets counted once (first issue in training-block order)", "distinct PCs", "median hours to resolve", "tickets with no usable resolved time"]
L += ["## 6. The 8 issues, whole period W05-W43 (by ISO week of opening)", "",
      f"'Counted once' = under the first of its issues in training-block order (OLD order: {', '.join(ex['order_old'][:4])} …; NEW order: {', '.join(ex['order_new'][:4])} …). Hours = resolved_at minus opened_at.", ""]
L += mdtable(["issue"] + cols6, [[t_] + [cellrow(a6, t_, c) for c in cols6] for t_ in tg]) + [""]
tot = a6[a6["row"] == "TOTAL"]
L += mdtable(["total", "OLD → NEW", "NEW same period"], [[r.column, cellx(r.old_num, r.new_num, r.same_num, r.column, 6, "the 8 issues", "TOTAL"), num(r.same_num, r.column)] for r in tot.itertuples(index=False)]) + [""]
b6 = x6[x6["table"] == "the 7 left-out device issues, W05-W43"]
L += ["The 7 left-out device issues (a ticket counts under every issue it fits):", ""]
c6 = ["tickets (under every issue they fit)", "distinct PCs", "median hours to resolve"]
L += mdtable(["issue"] + c6, [[n_] + [cellrow(b6, n_, c) for c in c6] for n_ in dict.fromkeys(b6["row"])]) + [""]

# ---------------------------------------------------------------------------------------------------------------- item 7
x7 = sel(7)
csvadd(x7)
L += ["## 7. Blocks (Saturday windows, each ticket once)", "",
      "Window of Saturday S = S up to S+7 days; blocks by the ISO week of S: train W22-W31, validation W32-W36, test W37-W41, live W42-W43. A ticket counts once, under its first issue in training-block order. "
      "Scorable = Windows registry PC with 7 or more days of readings in the 43-day window ending 3 days before S (registry and count of days with readings only; no reading values, no predictions). "
      "'Tickets open over 7 days' = resolved time more than 168 h after opening. The W43 window runs 24-30 Oct, so it is cut at 28 Oct in NEW (and at 24 Oct in OLD).", ""]
m7 = ["tickets", "no resolved time", "scorable", "total hours", "median h per ticket", "tickets open over 7 days", "hours of those"]
for block in ("train W22-W31", "validation W32-W36", "test W37-W41", "live W42-W43"):
    tb = "blocks (Saturday windows, each ticket once): " + block
    q = x7[x7["table"] == tb]
    L += [f"**{block}**", ""]
    L += mdtable(["issue"] + m7, [[i_] + [cellrow(q, i_, m) for m in m7] for i_ in ["TOTAL"] + tg]) + [""]
    if block.startswith("validation"):
        qq = q[q["column"].str.startswith("scorable AND")]
        L += ["Validation, scorable AND a saved round 1 row (the 'scorable' of the step-10g refresh report and of item 9): " + "; ".join(f"{r.row}: {num(r.old_num)} → {num(r.new_num)}" for r in qq.itertuples(index=False)), ""]
    nsp = ["not scorable: not a Windows registry PC", "not scorable: under 7 days of readings"]
    L += ["Not scorable, split (TOTAL row): " + "; ".join(f"{m}: " + cellrow(q, "TOTAL", m) for m in nsp), ""]
q = x7[x7["table"].str.startswith("W44 so far")]
L += ["**W44 so far** (tickets opened 26-28 Oct, ISO week 44; they also sit in the W43 Saturday window above; OLD has none):", ""]
L += mdtable(["issue", "tickets", "no resolved time", "total hours", "median h per ticket", "tickets open over 7 days", "hours of those"], [[i_] + [cellrow(q, i_, m) for m in ["tickets", "no resolved time", "total hours", "median h per ticket", "tickets open over 7 days", "hours of those"]] for i_ in ["TOTAL"] + tg]) + [""]
L += [f"Check: {ex['block_check_vs_refresh_csv_equal'][0]} of {ex['block_check_vs_refresh_csv_equal'][1]} block cells equal the step-10g refresh report.", ""]

# ---------------------------------------------------------------------------------------------------------------- item 8
x8 = sel(8)
csvadd(x8)
L += ["## 8. Time bands per block", "", "Hours = resolved_at minus opened_at, no cap; band edges 1 h, 8 h, 24 h, 3 d, 7 d, 30 d; 'no resolved time' tickets have no hours. Cells: tickets / hours, OLD → NEW.", ""]
bands = ["under 1 hour", "1 to 8 hours", "8 to 24 hours", "1 to 3 days", "3 to 7 days", "7 to 30 days", "over 30 days", "no resolved time", "TOTAL"]
for block in ("train W22-W31", "validation W32-W36", "test W37-W41", "live W42-W43"):
    q = x8[x8["table"] == "time bands: " + block]
    L += [f"**{block}**", ""]
    L += mdtable(["band", "tickets", "hours"], [[b_, cellrow(q, b_, "tickets"), cellrow(q, b_, "total hours") if b_ != "no resolved time" else "–"] for b_ in bands]) + [""]
q = x8[x8["table"].str.startswith("time bands: W44")]
L += ["**W44 so far** (opened 26-28 Oct):", ""] + mdtable(["band", "tickets", "hours"], [[b_, cellrow(q, b_, "tickets"), cellrow(q, b_, "total hours") if b_ != "no resolved time" else "–"] for b_ in bands]) + [""]

# ---------------------------------------------------------------------------------------------------------------- item 9
n9 = pd.read_csv(SCR + "item9.csv")
piv = n9.pivot_table(index=["variant", "rule", "issue", "metric"], columns="version", values="value", aggfunc="first")


def g9(variant, rule, issue, metric):
    try:
        r_ = piv.loc[(variant, rule, issue, metric)]
    except KeyError:
        return None, None
    return float(r_["OLD"]), float(r_["NEW"])


def c9(variant, rule, issue, metric, label):
    o, n_ = g9(variant, rule, issue, metric)
    if o is None:
        return "–"
    p = pct(o, n_)
    code = ""
    if p is not None and abs(p) > 1:
        code = code_for(9, rule, issue, label, o, n_, None)
    return cellx(o, n_, None, label, 9, rule, issue) if o != n_ else f"{num(n_, label)} (=)"


VAR = ["all scorable tickets", "without the bulk-closed Freezing tickets"]
for variant in VAR:
    for rule in piv.index.get_level_values("rule").unique():
        for issue in piv.index.get_level_values("issue").unique():
            for metric in piv.index.get_level_values("metric").unique():
                o, n_ = g9(variant, rule, issue, metric)
                if o is None:
                    continue
                p = pct(o, n_)
                code = code_for(9, rule, issue, metric, o, n_, None) if (p is not None and abs(p) > 1) else ""
                OUT_ROWS.append(dict(item=9, table=f"validation round 1: {variant}, {rule}", row=issue, column=metric, old=o, new=n_, new_same_period="", change_pct=p, over_1pct=bool(p is not None and abs(p) > 1), why_code=code, why=why_text(code) if code else ""))
L += ["## 9. Round 1 validation results on the refreshed tickets (saved round 1 predictions, no retraining)", "",
      "Validation W32-W36. 'Scorable' = validation tickets of the 8 issues on a PC with a saved round 1 row (registry PC, 7+ days of readings, and a row for its (PC, Saturday)); each ticket counted once, under its first issue in training-block order. "
      "'Top 3' / 'top 1' = the ticket's issue is among the model's three highest / its first choice. Forest = best random forest setting; rule b = own last 3. Cells: tickets, then hours, OLD → NEW. "
      "The saved predictions belong to the old tickets: of the NEW validation tickets, tickets on a (PC, Saturday) with no saved row are 'not computed' (the 17 of the refresh report are included in the 1,798 and are not scorable here).", ""]
cols9 = [("scorable", "scorable tickets"), ("scorable hours", "scorable hours")]
for variant in VAR:
    L += [f"**{variant}**", ""]
    hdr = ["issue", "scorable tickets", "scorable hours", "forest top 3 tickets", "forest top 3 hours", "forest top 1 tickets", "forest top 1 hours", "rule b top 3 tickets", "rule b top 3 hours", "rule b top 1 tickets", "rule b top 1 hours"]
    rows = []
    for issue in ["TOTAL"] + tg:
        rf, rb = "random forest", "rule b (own last 3)"
        rows.append([issue, c9(variant, rf, issue, "scorable", "scorable tickets"), c9(variant, rf, issue, "scorable hours", "scorable hours"),
                     c9(variant, rf, issue, "top3 named", "tickets"), c9(variant, rf, issue, "top3 hours", "hours"), c9(variant, rf, issue, "top1 named", "tickets"), c9(variant, rf, issue, "top1 hours", "hours"),
                     c9(variant, rb, issue, "top3 named", "tickets"), c9(variant, rb, issue, "top3 hours", "hours"), c9(variant, rb, issue, "top1 named", "tickets"), c9(variant, rb, issue, "top1 hours", "hours")])
    L += mdtable(hdr, rows) + [""]
L += ["**The other methods' top 3 totals (all scorable tickets, then without the 15):**", ""]
rows = []
for rule in ["random forest", "XGBoost", "logistic regression", "rule a (training top 3)", "rule b (own last 3)", "rule c (random 3)"]:
    rows.append([rule] + [c9(v, rule, "TOTAL", m, l) for v in VAR for m, l in (("top3 named", "tickets"), ("top3 hours", "hours"))])
L += mdtable(["method", "all: top 3 tickets", "all: top 3 hours", "without the 15: top 3 tickets", "without the 15: top 3 hours"], rows) + [""]
L += ["Top 1 totals, same layout:", ""]
rows = []
for rule in ["random forest", "XGBoost", "logistic regression", "rule a (training top 3)", "rule b (own last 3)", "rule c (random 3)"]:
    rows.append([rule] + [c9(v, rule, "TOTAL", m, l) for v in VAR for m, l in (("top1 named", "tickets"), ("top1 hours", "hours"))])
L += mdtable(["method", "all: top 1 tickets", "all: top 1 hours", "without the 15: top 1 tickets", "without the 15: top 1 hours"], rows) + [""]
o_sc, n_sc = g9(VAR[0], "random forest", "TOTAL", "scorable")
L += [f"**The 15 bulk-closed Freezing tickets** (assignment group 'OPS - PS - Learning', opened 14-26 Aug, resolved 6-8 Oct): found {b15['in_population_new_freezing']} Freezing / hanging tickets in the NEW population and {b15['in_population_old_freezing']} in the OLD; all {b15['NEW_dropped_with_a_saved_row']} have a saved round 1 row, so the 'without' variant removes 15 scorable tickets in both versions "
      f"(scorable {int(o_sc):,} → {int(n_sc):,} in the all-tickets variant; {int(g9(VAR[1], 'random forest', 'TOTAL', 'scorable')[0]):,} → {int(g9(VAR[1], 'random forest', 'TOTAL', 'scorable')[1]):,} without them). Group, dates and issue select {b15['tickets_group_opened_14_26_aug_resolved_6_8_oct_new_store']} tickets in the whole store, of which {b15['in_population_new']} are in the population (15 Freezing, 2 other).", "",
      f"**Did they change in the refresh?** No. For all {b15['tickets_group_opened_14_26_aug_resolved_6_8_oct_new_store']} tickets of that group and date pattern, compared between the old raw pulls (data/raw/snow/incidents) and the new store: state unchanged {b15['unchanged_state']} of {b15['found_in_old_raw_pulls']} (all 'Closed'), resolved_at unchanged {b15['unchanged_resolved_at']}, closed_at unchanged {b15['unchanged_closed_at']}, "
      f"close_code unchanged {b15['unchanged_close_code']} (Integration {b15['close_code_new'].get('Integration', 0)}, Solved {b15['close_code_new'].get('Solved', 0)}, Not Solved {b15['close_code_new'].get('Not Solved', 0)}), close notes unchanged {b15['unchanged_close_notes']}, last update time unchanged {b15['unchanged_upd']}. "
      f"The resolved time in the population is identical for all {b15['population_in_both']} in the population ({b15['population_resolved_time_same_old_vs_new']} equal). There is a close_code field; close notes are free text, so only 'unchanged / changed' is counted.", ""]
tf = lambda v, r, m: g9(VAR[v], r, "Freezing / hanging", m)
L += [f"Effect of the 15 on the Freezing / hanging row, NEW: scorable hours {tf(0, 'random forest', 'scorable hours')[1]:,.0f} → {tf(1, 'random forest', 'scorable hours')[1]:,.0f} without them; forest top-3 hours {tf(0, 'random forest', 'top3 hours')[1]:,.0f} → {tf(1, 'random forest', 'top3 hours')[1]:,.0f}; "
      f"total scorable hours {g9(VAR[0], 'random forest', 'TOTAL', 'scorable hours')[1]:,.0f} → {g9(VAR[1], 'random forest', 'TOTAL', 'scorable hours')[1]:,.0f}.", ""]

# ---------------------------------------------------------------------------------------------------------------- item 10
S9 = pd.read_csv(SCR + "signal_case_control_by_issue.csv")
old_cc = pd.read_csv("docs/eda/orion/9_case_control_counts.csv").set_index("issue")
R = pd.read_csv(SCR + "signal_all_columns.csv")
A = pd.read_csv(SCR + "signal_availability_raw.csv")
old_top = pd.read_csv("docs/eda/orion/9_top5_per_issue.csv")
old_top = old_top[old_top["set"].str.startswith("readings only")]
cov = pd.read_csv(BL + "ORION_BACKFILL_COVERAGE.csv")
cov = cov[cov["table"] == "summary per table"].set_index("data table")
old_av = pd.read_csv("docs/eda/orion/8_availability_A_minus_C_tables.csv").set_index("table")
L += ["## 10. New Orion tables: signal check (no model)", "",
      "**Design (NEW).** For each of the 8 issues and each Saturday S of W22-W36: cases = registry PCs (in_population) with a P ticket of the issue opened on a day in [S, S+14) and 7+ days with readings in [S-43, S-1]; "
      "controls = eligible PCs with no P ticket of any of the 8 issues in [S, S+14), matched on the exact number of days with readings in the same window (same Saturday), 5 per case, drawn without replacement with seed 7 "
      "(`match_healthy` of rebuild_orion; the eligible list is sorted first so the draw is reproducible). Features: mean, maximum and trend (least-squares slope per day) over the 43 days S-43 … S-1 (the window ends the day before the Saturday) of every numeric column of every table; "
      "a PC-Saturday is one unit (a PC can appear on several Saturdays). Cohen's d = (cases mean - controls mean) / pooled SD among units with a value, only with 30+ units with a value in each group. Only readings dated up to the day before a Saturday of W22-W36 were read (no reading from W37 on). "
      "Telemetry was read only for the count of days with readings.", "",
      "**OLD** = docs/eda/orion item 9 (9_case_control_counts.csv, 9_top5_per_issue.csv, 'readings only') and the coverage report: a different design (29 Saturdays W13-W41, window S-45 … S-3, cases = ticket in (S, S+14], controls matched on hardware model, the old P, the old tables: telemetry and the D3 aggregates, none of the E back-fill tables). "
      "So OLD and NEW are not like for like; they are shown side by side as asked, and every difference of more than 1% has the same reason: **D – different design and tables** (plus code P/L for the case counts: fewer Saturdays, the refreshed population).", ""]
tabs = list(meta["tables"])
L += ["**Tables used** (numeric columns; the history tables use the number of names changed per PC-day):", ""]
L += mdtable(["table", "numeric columns", "source (first file)", "PC-Saturdays with a value (of 62,828)"], [[t_, v.get("columns"), v.get("globs", [""])[0] if isinstance(v.get("globs"), list) else "", v.get("pairs_with_value", v.get("failed"))] for t_, v in meta["tables"].items()]) + [""]
L += ["**10a. Cases and controls per issue** (NEW, Saturdays W22-W36; OLD in brackets = W13-W41, matched on model):", ""]
L += mdtable(["issue", "cases NEW (OLD)", "controls NEW (OLD)", "controls per case", "Saturdays with cases NEW (OLD)", "cases with no healthy PC of the same day count"],
             [[r.issue, f"{int(r.cases):,} ({int(old_cc.loc[r.issue, 'cases']):,})", f"{int(r.controls):,} ({int(old_cc.loc[r.issue, 'controls']):,})", f"{r.controls_per_case:.2f}", f"{int(r.saturdays_with_cases)} ({int(old_cc.loc[r.issue, 'saturdays_with_cases'])})", int(r.cases_with_no_healthy)] for r in S9.itertuples()]) + [""]
tw = meta["top_windows"]
L += ["**10b. Top processes: clipping and missing values.**", "",
      f"- Cap per column = 99.9th percentile of the PC-days of the training weeks W22-W31 ({meta['top_train_pcdays']:,} PC-days, {meta['top_train_pcdays_metric_max_present']:,} with a metric_max). Columns that are 0 on more than 99.9% of the PC-days (metric_top1 … top10 except top4/6/7) would be clipped to 0 and lose all signal, and their own positive values are dominated by the impossible ones, so they are clipped at the cap of metric_max ({meta['top_cap_all_values']['metric_max']}). Mean, max and trend use the clipped values; the median is also reported (an outlier cannot move it).",
      "- PC-days clipped in the training weeks W22-W31 (all PC-days, per column): " + ", ".join(f"{k} {v:,}" for k, v in meta["top_clipped_in_training_weeks"].items() if v) + ". About 0.1% of PC-days by construction for the columns with their own cap; the sparse metric_top columns are clipped at the metric_max cap and almost nothing exceeds it (1 PC-day each: the impossible values).",
      f"- PC-days inside the check windows (distinct PC-days of the {tw['windows_pcdays']:,} read for the cases and controls): **{tw['clipped_any']:,} clipped in at least one column ({100 * tw['clipped_any'] / tw['windows_pcdays']:.2f}%)**; per column: metric_max {tw['metric_max']:,}, metric_mean {tw['metric_mean']:,}, metric_sum {tw['metric_sum']:,}, metric_top4 {tw['metric_top4']:,}, metric_top6 {tw['metric_top6']:,}, metric_top7 {tw['metric_top7']:,}, n_rows {tw['n_rows']:,}, n_processes {tw['n_processes']:,}.",
      f"- Missing metric (PC-days with a row but no metric_max): in the whole re-pull **3.90%** (2,609,178 of 66,909,810); in the rebuilt table W15-W36 **3.94%** (1,953,195 of 49,580,110); in the check windows {100 * tw['metric_max_missing'] / tw['windows_pcdays']:.2f}% ({tw['metric_max_missing']:,} of {tw['windows_pcdays']:,}). "
      "Before the re-pull: 3.95% of PC-days (about 2.6 million) carried the value 99999 for 'no reading' (the faulty pull was deleted in step 10h2, so this is the figure from the earlier check, not recomputed); the repair step turned them into missing. After: 0 sentinel values, the same PC-days are empty (3.90%).",
      "- The constant flag column `sentinel_day` (always 0 now) is not a signal column and is left out; 16 numeric columns remain.", ""]
# top 5 per issue
Rv = R.dropna(subset=["cohens_d"]).assign(a=lambda x: x["cohens_d"].abs())
L += ["**10c. Top 5 signals per issue (largest |Cohen's d|, NEW), with the OLD top 5 ('readings only').** Share with a value = share of cases / controls with a value for that summary.", ""]
t5 = []
for i_ in tg:
    g = Rv[Rv["issue"] == i_].sort_values("a", ascending=False).head(5)
    go = old_top[old_top["issue"] == i_].sort_values("rank").head(5)
    for k, (r, ro) in enumerate(zip(g.itertuples(), go.itertuples()), 1):
        t5.append([i_ if k == 1 else "", k, f"{r.table}: {r.column} ({r.summary})", f"{100 * r.share_cases_with_value:.1f}% / {100 * r.share_controls_with_value:.1f}%", f"{r.cohens_d:+.3f}",
                   f"{ro.table}: {ro.column} ({ro.summary})", f"{ro.cohens_d:+.3f}"])
L += mdtable(["issue", "rank", "NEW: table: column (summary)", "NEW share with value cases / controls", "NEW d", "OLD: table: column (summary)", "OLD d"], t5) + [""]
for r in g.itertuples():
    pass
# top 5 by table kind and per-table maximum
mx = Rv.groupby("table").apply(lambda g: g.loc[g["a"].idxmax()], include_groups=False)
L += ["**10d. Strongest single signal per table** (largest |d| over all issues and columns):", ""]
L += mdtable(["table", "issue", "column (summary)", "d", "share with value cases / controls"], [[t_, r.issue, f"{r.column} ({r.summary})", f"{r.cohens_d:+.3f}", f"{100 * r.share_cases_with_value:.1f}% / {100 * r.share_controls_with_value:.1f}%"] for t_, r in mx.iterrows()]) + [""]
# availability
tot = A[A["week"] == 0].groupby("table")[["cases", "controls", "cases_with_value", "controls_with_value", "cases_with_row", "controls_with_row"]].sum()
tot["gap"] = 100 * (tot["cases_with_value"] / tot["cases"] - tot["controls_with_value"] / tot["controls"])
tot["share_c"], tot["share_k"] = 100 * tot["cases_with_value"] / tot["cases"], 100 * tot["controls_with_value"] / tot["controls"]
per_issue = A[A["week"] == 0].assign(g=lambda x: 100 * (x["cases_with_value"] / x["cases"] - x["controls_with_value"] / x["controls"]))
tot["issue_max"] = per_issue.groupby("table")["g"].apply(lambda s: s.loc[s.abs().idxmax()])
perwk = A[A["week"] > 0].groupby(["table", "week"])[["cases", "controls", "cases_with_value", "controls_with_value"]].sum()
perwk["g"] = 100 * (perwk["cases_with_value"] / perwk["cases"] - perwk["controls_with_value"] / perwk["controls"])
tot["sat_max"] = perwk.groupby("table")["g"].apply(lambda s: s.loc[s.abs().idxmax()])
tot["sat_over2"] = perwk.groupby("table")["g"].apply(lambda s: int((s.abs() > 2).sum()))
oldmap = {"battery": "battery_daily", "disk health / hygiene": "hygiene_daily", "performance summary": "device_performance_daily", "Wi-Fi": "E wireless_daily", "network adapter (local tail from 27 Jul)": "E netadapter_daily", "DHCP": "E dhcp_daily",
          "app crashes": "E crash_daily", "top processes": "E top_process_metric_daily_detail", "driver errors": "E driver_errors_daily", "performance events": "E perf_event_daily", "driver changes": "history drivers (session 1)", "app changes": "history apps"}
oldmap_d3 = {"network adapter (D3 aggregate, whole period)": "d3_netadapter__netadapter_daily", "app performance (D3 aggregate)": "d3_app_perf__app_perf_daily", "GPU (D3 aggregate)": "d3_gpu_disk__gpu_daily", "system events (D3 aggregate)": "d3_system_events__system_events_daily"}
rows = []
for t_, r in tot.iterrows():
    if t_ in oldmap and oldmap[t_] in cov.index:
        o = f"{float(cov.loc[oldmap[t_], 'largest gap, points']):.2f} (coverage report, all 8 issues pooled, 50 controls/case)"
    elif t_ in oldmap_d3 and oldmap_d3[t_] in old_av.index:
        o = f"{abs(float(old_av.loc[oldmap_d3[t_], 'share_any_row_A_minus_C_pp'])):.2f} (EDA item 8, A minus C, all W13-W41)"
    else:
        o = "–"
    flag = "**FLAG over 2 points**" if (abs(r["gap"]) > 2 or abs(r["issue_max"]) > 2 or abs(r["sat_max"]) > 2) else ""
    rows.append([t_, f"{r.share_c:.2f}%", f"{r.share_k:.2f}%", f"{r.gap:+.2f}", f"{r.issue_max:+.2f}", f"{r.sat_max:+.2f}", int(r.sat_over2), o, flag])
L += ["**10e. Availability gap per table** = share of case PC-Saturdays with any value in the window minus the same for the matched controls (points), pooled over the 8 issues; the largest gap of a single issue; the largest gap of a single Saturday (pooled over issues); number of Saturdays over 2 points; OLD largest gap for comparison. "
      "A gap over 2 points in any of the three is flagged: the table is then not neutral and cannot be used as an input without matching.", ""]
L += mdtable(["table", "cases with a value", "controls with a value", "gap pooled", "largest gap, one issue", "largest gap, one Saturday", "Saturdays over 2 pts (of 15)", "OLD largest gap", "flag"], rows) + [""]
flagged = [r[0] for r in rows if r[-1]]
L += ["Flagged tables: " + (", ".join(flagged) if flagged else "none") + ". The two history tables record only the days on which something changed, so 'a value' there means 'at least one change in the window'; their gap is signal (issue PCs get more driver and app changes), not missing data. "
      "'driver changes (local tail)' covers 22-27 Oct only and has no value in any W22-W36 window. The OLD gaps of the D3 tables (14 points) come from EDA item 8, which compared PCs with a ticket against PCs without one **without matching on the number of days with readings**; matched, they are 0.00 for every D3 table, so the old gap was the days-with-readings difference, not missing data. "
      "The 'network adapter (local tail from 27 Jul)' table only exists from W31, so its values (and its strong `na_speed_unknown` signal in 10c) come from the Saturdays W31-W36 only; read that signal with its 31-35% share with a value in mind.", ""]
# per issue gaps
pi = per_issue.pivot_table(index="table", columns="issue", values="g")
L += ["Availability gap by issue (points):", ""]
L += mdtable(["table"] + tg, [[t_] + [f"{pi.loc[t_, i_]:+.2f}" if i_ in pi.columns else "" for i_ in tg] for t_ in pi.index]) + [""]
tcsv = []
for r in R.itertuples():
    tcsv.append(dict(item=10, table=f"signal: {r.table}", row=r.issue, column=f"{r.column} ({r.summary})", old="", new=r.cohens_d, new_same_period="", change_pct="", over_1pct="", why_code="D", why="OLD uses a different design and different tables (see item 10)", share_cases=r.share_cases_with_value, share_controls=r.share_controls_with_value))
for t_, r in tot.iterrows():
    tcsv.append(dict(item=10, table="availability gap", row=t_, column="gap pooled / one issue / one Saturday (points)", old="", new=f"{r.gap:.3f} / {r.issue_max:.3f} / {r.sat_max:.3f}", why_code="", why=""))

# ---------------------------------------------------------------------------------------------------------------- item 11
from ew.issue_b import frame as FR
L += ["## 11. Source files used", ""]
src = [
    ("Tickets (NEW)", "data/store/tickets_refresh_vpn1/2026-W05.parquet … 2026-W44.parquet (40 files), ticket_links.parquet, _build.json"),
    ("Population NEW / counts", "results/issue_b_refresh/population/P.parquet, population_counts.json"),
    ("Population OLD (read only)", "results/issue_b/population/P.parquet, population_counts.csv"),
    ("Registry, days with readings", "data/store/fleet/pcs.parquet; data/store/fleet/telemetry/2026-W*.parquet (distinct days per PC only; for the blocks test and live nothing else; for item 10 only W15-W36)"),
    ("Saved round 1 rows and predictions (validation only)", f"results/issue_b/frame/rows_validation.parquet, rows_train.parquet (training rates); results/issue_b/rows.parquet, results/issue_b/predictions/ (stored jobs); reports/issue_b/settings_ranked_with_reference_rules.csv"),
    ("Issue rules", "docs/eda/issues/scripts/issue_rules.py (unchanged); configs/contests/issue_b.yaml (8 target and 7 left-out issues)"),
    ("OLD numbers", "docs/eda/issues/T1_funnel.csv, T1b_funnel_by_week.csv, T2_issue_table.csv, T2f_overlap_summary.csv; docs/eda/linked/T1_rules.csv, T1c_ticket_links_rule_counts.csv; docs/eda/linked_times/T0, T2, T4, T5, T8; "
                    "docs/build_log/ISSUE_B_REPORT_TABLES.csv, ISSUE_B_TIME_BANDS.csv (OLD), ISSUE_B_REPORT_TABLES_refresh.csv (check), TICKET_REFRESH_COMPARE.csv, ORION_BACKFILL_COVERAGE.csv; docs/eda/orion/9_case_control_counts.csv, 9_top5_per_issue.csv, 8_availability_A_minus_C_tables.csv"),
    ("Old raw ticket pulls (item 9 and the 66 tickets)", "data/raw/snow/incidents/2026-W32 … 2026-W43/*.jsonl.gz"),
    ("Top-process re-pull", "data/raw/orion/backfill_vpn2/top_process_metric_daily_detail/2026-04-11.csv.gz … (200 day files); rebuilt: data/features/backfill_vpn2_tables/top_process_metric_daily_detail/2026-W15.parquet … W44.parquet"),
]
for t_, v in meta["tables"].items():
    src.append((f"Item 10: {t_}", ", ".join(v["globs"]) if isinstance(v.get("globs"), list) else str(v)))
L += mdtable(["what", "path"], src) + [""]
L += ["Scripts (new): docs/build_log/scripts/recount_a_count_99999.py, recount_1_rules.py, recount_2_items1to8.py, recount_3_validation.py, recount_4_signal.py, recount_5_compare.py, recount_6_decompose.py, recount_7_linkfields.py, recount_8_report.py. "
      "Intermediate files with salted keys are in the session scratch folder, not in docs/.", ""]

# ---------------------------------------------------------------------------------------------------------------- write
pd.DataFrame(OUT_ROWS + tcsv).to_csv(BL + "RECOUNT_AFTER_REFRESH.csv", index=False)
open(BL + "RECOUNT_AFTER_REFRESH.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print(len(L), "lines;", len(OUT_ROWS) + len(tcsv), "csv rows;", sum(1 for r in OUT_ROWS if r["over_1pct"]), "changes over 1% with codes;", sum(1 for r in OUT_ROWS if r["over_1pct"] and r["why_code"] == "X"), "coded X")
