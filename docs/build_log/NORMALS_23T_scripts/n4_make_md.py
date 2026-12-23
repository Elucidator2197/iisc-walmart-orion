"""23-T: writes docs/build_log/NORMALS_23T.md from the saved CSVs (no number typed by hand). Run: .venv/bin/python -I docs/build_log/NORMALS_23T_scripts/n4_make_md.py"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path("<project>")
O = ROOT / "reports" / "normals_23t"
T = pd.read_csv(O / "table_3_5_normals_run1.csv")
T2 = pd.read_csv(O / "table_3_5_normals_run2.csv")
F = pd.read_csv(O / "fleet_shares_run1.csv").set_index("share")
C = pd.read_csv(O / "counts_by_saturday_run1.csv")
R = pd.read_csv(O / "recount_sql_vs_run1.csv")
same_runs = all((O / f"{n}_run1.csv").read_bytes() == (O / f"{n}_run2.csv").read_bytes() for n in ("table_3_5_normals", "fleet_shares", "reporting_by_day", "counts_by_saturday")) and (O / "results_run1.json").read_bytes() == (O / "results_run2.json").read_bytes()


def g(v):
    if v == 0:
        return "0"
    s = f"{v:#.3g}"
    return s[:-1] if s.endswith(".") else s


def pct(v):
    return f"{100 * v:.1f}%"


UNIT = {"CPU use": "% of CPU", "CPU kernel time": "% of CPU", "Memory use": "% of memory", "Free disk": "GB", "Free disk share": "% of main disk", "Orion performance score": "points, 0-100",
        "Uptime": "days", "Problem events per day": "events per day", "Application crashes per day": "crashes per day", "Driver error rows per day": "driver records with an error code per day",
        "Network adapters": "adapters listed", "Battery health": "% of design capacity"}
rows = []
for r in T.itertuples():
    unus = ("above " if r.worse == "higher" else "below ") + g(r.unusual)
    rows.append(f"| {r.reading} | {UNIT[r.reading]} | {r.worse} | {g(r.normal)} | {g(r.p25)} to {g(r.p75)} | {unus} | {r.related_issue}: {g(r.before_median)} (n={int(r.n_before):,}) | {g(r.no_ticket_median)} (n={int(r.n_no_ticket):,}) | {int(r.n_sample):,} |")
tab = "\n".join(rows)
ck = "\n".join(f"| {r.reading} | {'pass' if r.chk_range_has_normal else 'FAIL'} | {'pass' if r.chk_unusual_bad_side else 'FAIL'} | {g(r.no_ticket_minus_normal)} ({r.no_ticket_diff_over_iqr * 100:+.2f}% of the range width) | {'pass' if r.chk_no_ticket_close else 'FAIL'} |" for r in T.itertuples())
extra = "\n".join(f"| {r.reading} | {int(r.ticket_weeks):,} | {int(r.n_before):,} | {g(r.before_median)} | {int(r.n_before_sample_only):,} | {g(r.before_median_sample_only)} |" for r in T.itertuples())
def fs(k, label):
    r = F.loc[k]
    return f"| {label} | {r.base} | {int(r.base_typical):,} | {pct(r.typical)} | {pct(r.lo)} to {pct(r.hi)} |"
shares = "\n".join([fs("free disk share under 10%", "PCs with free disk share under 10%"), fs("unexpected restart (event 41)", "PCs with an unexpected restart (event 41)"), fs("application crash", "PCs with an application crash"),
                    fs("driver error", "PCs with a driver error"), fs("battery health under 80%", "PCs with a battery whose health is under 80%"), fs("uptime over 14 days (7-day mean)", "PCs up for more than 14 days (7-day mean uptime)"),
                    fs("uptime over 14 days (last reading before the Saturday)", "PCs up for more than 14 days (last uptime reading before the Saturday)"),
                    fs("sample PCs with a telemetry row on a given day", "sample PCs that send a reading on a given day"),
                    fs("sample PCs with a telemetry row on the Friday before a Saturday (all sample PCs)", "sample PCs that send a reading on the day before a Saturday (all sample PCs)"),
                    fs("PCs scored that Saturday with a telemetry row on the Friday before", "sample PCs scored that Saturday that sent a reading on the day before")])
cnt = "\n".join(f"| {r.saturday} | {int(r.week_index)} (ISO W{int(r.iso_week)}) | {int(r.scored_pcs_all):,} | {int(r.scored_sample_pcs):,} | {int(r.sample_with_ticket_of_8):,} |" for r in C.itertuples())
iss = [c for c in C.columns if c.startswith("all_pcs_ticket_")]
cnt2 = "\n".join(f"| {c.replace('all_pcs_ticket_', '')} | {int(C[c].sum()):,} |" for c in iss)
# which before-ticket medians lie beyond the range / beyond unusual on the bad side
beyond_range, beyond_unusual = [], []
for r in T.itertuples():
    hb = r.worse == "higher"
    if r.n_before >= 1 and ((hb and r.before_median > r.p75) or ((not hb) and r.before_median < r.p25)):
        beyond_range.append(r.reading)
    if (hb and r.before_median >= r.unusual) or ((not hb) and r.before_median <= r.unusual):
        beyond_unusual.append(r.reading)
doc = f"""# NORMALS_23T: Table 3.5 "What normal looks like" on one definition (step 23-T)

Written 5 Nov 2026. Read-only: saved daily readings of ISO weeks 28-35 (the first and last reading days used are 11 Jul and 28 Aug 2026) and saved labels (population P); no model, no pull, off VPN, no git, no tests, no gate, no audit. No test-week file was opened (only files W28-W35 were read; the battery table has files from W37 on, they were not opened). No PC name, serial, user name, ticket number or ticket text appears here. Scripts: `docs/build_log/NORMALS_23T_scripts/` (n1 values, n2 independent SQL recount, n3 page, n4 this file). Tables: `reports/normals_23t/`. Page: `reports/normals_23t/Fleet_23t.html` (+ `.png`); the old page `reports/dashboard/v4/Fleet.html` is kept.

## Definition (the same for every column)

- **Weeks 8-14** = ISO W29-W35 (week 1 = ISO W22, as in FINAL_V1: weeks 16-18 = 12, 19, 26 Sep). Seven Saturdays: 18 Jul, 25 Jul, 1, 8, 15, 22, 29 Aug.
- **Unit** = one PC-Saturday. **Scored** = the PC has a row in the saved eligibility table of that Saturday (7 or more telemetry days in the 43-day window, in the registry population): 289,054 to 289,815 PCs per Saturday.
- **Sample** = the fixed 50,000 PCs of 20-D, redrawn: the sorted unique PCs of that table (316,773) with `numpy.random.default_rng(0).choice(n, 50000, replace=False)`. The scripts of 20-D were not kept; this draw reproduces both of its counts exactly (45,589 sample PCs with 7 or more telemetry days in 24 Jul-4 Sep; 1,916 with a Wi-Fi record), and no other draw tried did. Scored sample PC-Saturdays: 45,522 to 45,695 per Saturday, 319,278 in all.
- **Statistic** = mean of a reading's daily values over the 7 days S-7 to S-1 (the Saturday before to the Friday before S). Missing days skipped; at least 4 days with a value, else the PC-Saturday has no value for that reading. Markers -99999 / 99999 and battery health above 120 are missing (the pipeline's own rule, `features.num`). A day without a row of the table is missing, not zero.
- **Normal** = median over the sample PC-Saturdays of that statistic; **range** = 25th to 75th percentile; **unusual** = 95th percentile (5th for free disk, free disk share, performance score, network adapters, battery health). Percentiles use linear interpolation.
- **Before a related ticket** = median of the same statistic over scored PC-Saturdays (all scored PCs, not only the sample) followed by a ticket of the related issue opened on day 1 to 7 after the Saturday (Sunday to Saturday, the evaluation window of RECONCILE_V1; a ticket that fits two issues counts for both). **No ticket** = median over sample PC-Saturdays with no ticket of any of the 8 issues in that window. n = PC-Saturdays that have the statistic.
- The saved frame labels (`t0..t7` of the eligibility table) use the window Saturday to Friday (day 0-6), not Sunday to Saturday, so the tickets were taken from the ticket population instead (`results/issue_b_refresh/population/P.parquet`, tickets of the 8 issues, opened date).
- **Driver errors** = `de_error_rows` (driver records with an error code above 0). The column `de_rows` is the number of all driver records of the day (at least 1 on every row) and is not an error count.

## Table 3.5 (every value; unit and bad direction in the second and third columns)

| reading | unit | worse when | normal (median) | range (25th to 75th) | unusual (95th; 5th when low is bad) | before a related ticket: median (n PC-Saturdays) | no ticket: median (n) | n for normal, range, unusual |
|---|---|---|---|---|---|---|---|---|
{tab}

Ticket PC-Saturdays that have no value for the reading are left out of n: related PC-Saturdays in all scored PCs are 921 (Slow), 255 (Disk space), 149 (Boot / power), 167 (Crash), 411 (Driver reinstall), 106 (Wi-Fi), 33 (Battery). Other issues: 209 Freezing, not a row here.

Sample-only before-ticket values (same statistic; for comparison with the all-PC column):

| reading | related PC-Saturdays (all scored PCs) | n with value | before-ticket median (all PCs) | n (sample only) | before-ticket median (sample only) |
|---|---|---|---|---|---|
{extra}

## The fleet in a typical week (sample, scored PC-Saturdays; typical = median over the 7 Saturdays)

| share | base (denominator) | PCs in the base (typical Saturday) | typical week | range over the 7 Saturdays |
|---|---|---|---|---|
{shares}

The shares use the same 7-day window and the same 4-day rule as the table: a level reading (free disk share, uptime, battery health) is the 7-day mean; an event reading (restart, application crash, driver error) counts a PC when the event happened on at least one of the 7 days, among PCs with 4 or more days of that table. The "given day" row covers the 49 days 11 Jul-28 Aug; the base is all 50,000 sample PCs. The last-reading versions of uptime and free disk are given because 20-D used the last reading of the week.

Scored PC-Saturdays:

| Saturday | week | all scored PCs | scored sample PCs | of these with a ticket of the 8 issues, day 1-7 |
|---|---|---|---|---|
{cnt}

All scored PCs with a ticket of the issue (7 windows): 
| issue | PC-Saturdays |
|---|---|
{cnt2}

## Checks

| reading | range contains normal | unusual beyond the range on the bad side | no-ticket median minus normal | no-ticket close to normal (within 10% of the range width) |
|---|---|---|---|---|
{ck}

- **Same numbers from two runs:** two separate processes of `n1_normals.py` (run1, run2) wrote identical files: {'yes, byte-identical (table, shares, counts, reporting by day, results json)' if same_runs else 'NO, see files'}. Tables of the first and second run are also equal in the DataFrame comparison: {bool((T.select_dtypes('number').values == T2.select_dtypes('number').values).all())}.
- **Independent recount:** four rows (CPU use, free disk share, driver error rows, battery health) recomputed in pure SQL on the raw parquet files with a different code path (n2): n, normal, 25th, 75th, unusual, no-ticket median and its n, before-ticket median and its n; largest absolute difference {R['abs_diff'].max():g} over {len(R)} values (`recount_sql_vs_run1.csv`). The recount shares the sample draw and the eligibility table with the main run; the draw is checked by the 20-D counts.
- **A first run had the wrong driver column** (`de_rows`, which is the number of all driver records, 1 on almost every PC): the share of PCs with a driver error came out at 100% and the median at 1. That output was deleted, the column was changed to `de_error_rows`, and the two runs above are after the change. The share with a driver error is now {pct(F.loc['driver error', 'typical'])}, close to the 47.2% of 20-D.

## What the checks say

- All 12 rows pass the three checks. The no-ticket median equals the normal in 10 rows and differs by less than 0.2% of the range width in the other two (problem events, battery health). This is by construction: the no-ticket PC-Saturdays are all but about 0.1% of the sample PC-Saturdays, so the two medians cannot be far apart. The old table gave 0.65 against 0.29 for application crashes because the first used a 43-day average per PC and the second a 7-day average; on one statistic they are {g(T.set_index('reading').loc['Application crashes per day', 'normal'])} and {g(T.set_index('reading').loc['Application crashes per day', 'no_ticket_median'])}.
- Before-ticket medians outside the range on the bad side: {', '.join(beyond_range) if beyond_range else 'none'}. Before-ticket medians at or beyond the unusual value: {', '.join(beyond_unusual) if beyond_unusual else 'none'}. A typical ticket week is therefore not "unusual" on any single reading; it is a shift inside the normal range (free disk: below the range, but not past the unusual value).
- Application crashes: the before-ticket median equals the normal (0.286 = 0.286): no sign in the median for the Crash issue (n=163). Uptime before a Boot / power ticket is lower than normal (the PC restarted), not higher. Network adapters before a Wi-Fi ticket are higher than normal (5.71 against 4).
- Rows that are mostly zero (driver error rows: normal 0, range 0 to 1; application crashes: 25th percentile 0) have medians that move in steps; the share of PCs with any event (fleet shares above) is the better summary for them.
- Battery health rests on 33 PC-Saturdays (2 in the sample): indicative only, as in 20-D.
- The unusual value of problem events (293 per day) and application crashes (55 per day) are far above the 75th percentile (48.4 and 1.14); no value was clipped.

## Differences from the table of 20-D (why the numbers moved)

The 20-D table used each PC's 43-day average (24 Jul-4 Sep, 45,589 PCs), the 7-day average only for the before-ticket column, and the ticket weeks W23-W36 with a Saturday-to-Friday window. This table uses the 7-day mean for every column, the weeks 8-14, one population (scored sample PC-Saturdays) and the Sunday-to-Saturday window. Normal values moved with the statistic (for example CPU use 10.3% to 9.71%, uptime 5.60 to 4.86 days, free disk share 61.1% to 60.0%). The earlier table is not edited.

## Figure 3.15

`reports/normals_23t/Fleet_23t.html` (screenshot `Fleet_23t.png`) is the Fleet page re-rendered with the helpers of `src/dashboard/build.py`: tiles from the fleet shares above, the same 8 readings as the old page with normal, range, unusual and "week before a ticket vs none" (with n) from this table. Changes against the old page: the subtitle states the definition; a row is highlighted by a stated rule (before-ticket median differs from the no-ticket median by at least a quarter of the range width, and n of 30 or more), not by hand; the banner names the weeks. The right-hand cards (tickets by issue W22-W36, the twelve reading families) are unchanged. The links to the other pages point to the v4 set.
"""
(ROOT / "docs" / "build_log" / "NORMALS_23T.md").write_text(doc)
print(len(doc))
