# NORMALS_23T: Table 3.5 "What normal looks like" on one definition (step 23-T)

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
| CPU use | % of CPU | higher | 9.71 | 4.86 to 19.4 | above 35.1 | Slow / unresponsive: 15.6 (n=887) | 9.71 (n=293,227) | 293,495 |
| CPU kernel time | % of CPU | higher | 4.86 | 2.86 to 10.4 | above 19.0 | Slow / unresponsive: 8.86 (n=888) | 4.86 (n=293,226) | 293,494 |
| Memory use | % of memory | higher | 61.0 | 51.9 to 74.1 | above 85.0 | Slow / unresponsive: 57.0 (n=887) | 61.0 (n=293,140) | 293,408 |
| Free disk | GB | lower | 153 | 99.7 to 298 | below 23.3 | Disk space / storage: 39.0 (n=254) | 153 (n=304,076) | 304,356 |
| Free disk share | % of main disk | lower | 60.0 | 40.3 to 69.7 | below 8.57 | Disk space / storage: 11.3 (n=254) | 60.0 (n=304,048) | 304,328 |
| Orion performance score | points, 0-100 | lower | 92.3 | 85.1 to 96.6 | below 72.3 | Slow / unresponsive: 90.7 (n=884) | 92.3 (n=292,857) | 293,125 |
| Uptime | days | higher | 4.86 | 2.50 to 9.50 | above 20.6 | Boot / power: 2.79 (n=146) | 4.86 (n=304,088) | 304,368 |
| Problem events per day | events per day | higher | 8.00 | 2.14 to 48.4 | above 293 | Slow / unresponsive: 16.5 (n=917) | 7.93 (n=304,164) | 304,444 |
| Application crashes per day | crashes per day | higher | 0.286 | 0 to 1.14 | above 55.1 | Crash / blue screen / restart: 0.286 (n=163) | 0.286 (n=304,164) | 304,444 |
| Driver error rows per day | driver records with an error code per day | higher | 0 | 0 to 1.00 | above 2.00 | Driver reinstall: 0.429 (n=402) | 0 (n=304,151) | 304,431 |
| Network adapters | adapters listed | lower | 4.00 | 3.00 to 6.00 | below 1.00 | Wi-Fi: 5.71 (n=101) | 4.00 (n=304,154) | 304,434 |
| Battery health | % of design capacity | lower | 81.8 | 71.3 to 97.7 | below 44.4 | Battery / charger: 80.6 (n=33) | 81.8 (n=111,166) | 111,313 |

Ticket PC-Saturdays that have no value for the reading are left out of n: related PC-Saturdays in all scored PCs are 921 (Slow), 255 (Disk space), 149 (Boot / power), 167 (Crash), 411 (Driver reinstall), 106 (Wi-Fi), 33 (Battery). Other issues: 209 Freezing, not a row here.

Sample-only before-ticket values (same statistic; for comparison with the all-PC column):

| reading | related PC-Saturdays (all scored PCs) | n with value | before-ticket median (all PCs) | n (sample only) | before-ticket median (sample only) |
|---|---|---|---|---|---|
| CPU use | 921 | 887 | 15.6 | 123 | 15.3 |
| CPU kernel time | 921 | 888 | 8.86 | 123 | 8.57 |
| Memory use | 921 | 887 | 57.0 | 123 | 59.4 |
| Free disk | 255 | 254 | 39.0 | 28 | 43.8 |
| Free disk share | 255 | 254 | 11.3 | 28 | 11.7 |
| Orion performance score | 921 | 884 | 90.7 | 123 | 90.4 |
| Uptime | 149 | 146 | 2.79 | 22 | 2.04 |
| Problem events per day | 921 | 917 | 16.5 | 127 | 14.7 |
| Application crashes per day | 167 | 163 | 0.286 | 20 | 0.500 |
| Driver error rows per day | 411 | 402 | 0.429 | 59 | 0 |
| Network adapters | 106 | 101 | 5.71 | 15 | 5.29 |
| Battery health | 33 | 33 | 80.6 | 2 | 72.3 |

## The fleet in a typical week (sample, scored PC-Saturdays; typical = median over the 7 Saturdays)

| share | base (denominator) | PCs in the base (typical Saturday) | typical week | range over the 7 Saturdays |
|---|---|---|---|---|
| PCs with free disk share under 10% | scored sample PC-Saturdays with a 7-day mean of free disk share | 43,461 | 5.8% | 5.4% to 6.0% |
| PCs with an unexpected restart (event 41) | scored sample PC-Saturdays with >= 4 days of system-event rows; any restart in the 7 days | 43,483 | 18.5% | 17.1% to 19.3% |
| PCs with an application crash | scored sample PC-Saturdays with >= 4 days of crash-count values; any crash in the 7 days | 43,481 | 59.7% | 56.6% to 74.1% |
| PCs with a driver error | scored sample PC-Saturdays with >= 4 days of driver-error rows; any error row in the 7 days | 43,478 | 46.7% | 46.5% to 47.3% |
| PCs with a battery whose health is under 80% | scored sample PC-Saturdays with a 7-day mean of battery health (PCs with a battery) | 15,911 | 46.2% | 45.8% to 46.5% |
| PCs up for more than 14 days (7-day mean uptime) | scored sample PC-Saturdays with a 7-day mean of uptime | 43,468 | 10.2% | 8.4% to 20.5% |
| PCs up for more than 14 days (last uptime reading before the Saturday) | scored sample PC-Saturdays with >= 4 uptime days; last value of S-7..S-1 | 43,468 | 14.6% | 9.7% to 17.9% |
| sample PCs that send a reading on a given day | all 50,000 sample PCs; 49 days 11 Jul - 28 Aug | 50,000 | 87.2% | 86.9% to 87.6% |
| sample PCs that send a reading on the day before a Saturday (all sample PCs) | all 50,000 sample PCs; 7 Fridays | 50,000 | 87.3% | 87.3% to 87.6% |
| sample PCs scored that Saturday that sent a reading on the day before | sample PCs scored that Saturday; 7 Fridays | 45,607 | 95.0% | 94.8% to 95.4% |

The shares use the same 7-day window and the same 4-day rule as the table: a level reading (free disk share, uptime, battery health) is the 7-day mean; an event reading (restart, application crash, driver error) counts a PC when the event happened on at least one of the 7 days, among PCs with 4 or more days of that table. The "given day" row covers the 49 days 11 Jul-28 Aug; the base is all 50,000 sample PCs. The last-reading versions of uptime and free disk are given because 20-D used the last reading of the week.

Scored PC-Saturdays:

| Saturday | week | all scored PCs | scored sample PCs | of these with a ticket of the 8 issues, day 1-7 |
|---|---|---|---|---|
| 2026-07-18 | 8 (ISO W29) | 289,054 | 45,522 | 46 |
| 2026-07-25 | 9 (ISO W30) | 289,359 | 45,607 | 53 |
| 2026-08-01 | 10 (ISO W31) | 289,664 | 45,695 | 37 |
| 2026-08-08 | 11 (ISO W32) | 289,815 | 45,680 | 31 |
| 2026-08-15 | 12 (ISO W33) | 289,620 | 45,645 | 40 |
| 2026-08-22 | 13 (ISO W34) | 289,009 | 45,572 | 38 |
| 2026-08-29 | 14 (ISO W35) | 288,630 | 45,557 | 37 |

All scored PCs with a ticket of the issue (7 windows): 
| issue | PC-Saturdays |
|---|---|
| Slow / unresponsive | 921 |
| Freezing / hanging | 209 |
| Crash / blue screen / restart | 167 |
| Boot / power | 149 |
| Disk space / storage | 255 |
| Driver reinstall | 411 |
| Wi-Fi | 106 |
| Battery / charger | 33 |

## Checks

| reading | range contains normal | unusual beyond the range on the bad side | no-ticket median minus normal | no-ticket close to normal (within 10% of the range width) |
|---|---|---|---|---|
| CPU use | pass | pass | 0 (+0.00% of the range width) | pass |
| CPU kernel time | pass | pass | 0 (+0.00% of the range width) | pass |
| Memory use | pass | pass | 0 (+0.00% of the range width) | pass |
| Free disk | pass | pass | 0 (+0.00% of the range width) | pass |
| Free disk share | pass | pass | 0 (+0.00% of the range width) | pass |
| Orion performance score | pass | pass | 0 (+0.00% of the range width) | pass |
| Uptime | pass | pass | 0 (+0.00% of the range width) | pass |
| Problem events per day | pass | pass | -0.0714 (-0.15% of the range width) | pass |
| Application crashes per day | pass | pass | 0 (+0.00% of the range width) | pass |
| Driver error rows per day | pass | pass | 0 (+0.00% of the range width) | pass |
| Network adapters | pass | pass | 0 (+0.00% of the range width) | pass |
| Battery health | pass | pass | -0.0196 (-0.07% of the range width) | pass |

- **Same numbers from two runs:** two separate processes of `n1_normals.py` (run1, run2) wrote identical files: yes, byte-identical (table, shares, counts, reporting by day, results json). Tables of the first and second run are also equal in the DataFrame comparison: True.
- **Independent recount:** four rows (CPU use, free disk share, driver error rows, battery health) recomputed in pure SQL on the raw parquet files with a different code path (n2): n, normal, 25th, 75th, unusual, no-ticket median and its n, before-ticket median and its n; largest absolute difference 0 over 36 values (`recount_sql_vs_run1.csv`). The recount shares the sample draw and the eligibility table with the main run; the draw is checked by the 20-D counts.
- **A first run had the wrong driver column** (`de_rows`, which is the number of all driver records, 1 on almost every PC): the share of PCs with a driver error came out at 100% and the median at 1. That output was deleted, the column was changed to `de_error_rows`, and the two runs above are after the change. The share with a driver error is now 46.7%, close to the 47.2% of 20-D.

## What the checks say

- All 12 rows pass the three checks. The no-ticket median equals the normal in 10 rows and differs by less than 0.2% of the range width in the other two (problem events, battery health). This is by construction: the no-ticket PC-Saturdays are all but about 0.1% of the sample PC-Saturdays, so the two medians cannot be far apart. The old table gave 0.65 against 0.29 for application crashes because the first used a 43-day average per PC and the second a 7-day average; on one statistic they are 0.286 and 0.286.
- Before-ticket medians outside the range on the bad side: Free disk, Free disk share. Before-ticket medians at or beyond the unusual value: none. A typical ticket week is therefore not "unusual" on any single reading; it is a shift inside the normal range (free disk: below the range, but not past the unusual value).
- Application crashes: the before-ticket median equals the normal (0.286 = 0.286): no sign in the median for the Crash issue (n=163). Uptime before a Boot / power ticket is lower than normal (the PC restarted), not higher. Network adapters before a Wi-Fi ticket are higher than normal (5.71 against 4).
- Rows that are mostly zero (driver error rows: normal 0, range 0 to 1; application crashes: 25th percentile 0) have medians that move in steps; the share of PCs with any event (fleet shares above) is the better summary for them.
- Battery health rests on 33 PC-Saturdays (2 in the sample): indicative only, as in 20-D.
- The unusual value of problem events (293 per day) and application crashes (55 per day) are far above the 75th percentile (48.4 and 1.14); no value was clipped.

## Differences from the table of 20-D (why the numbers moved)

The 20-D table used each PC's 43-day average (24 Jul-4 Sep, 45,589 PCs), the 7-day average only for the before-ticket column, and the ticket weeks W23-W36 with a Saturday-to-Friday window. This table uses the 7-day mean for every column, the weeks 8-14, one population (scored sample PC-Saturdays) and the Sunday-to-Saturday window. Normal values moved with the statistic (for example CPU use 10.3% to 9.71%, uptime 5.60 to 4.86 days, free disk share 61.1% to 60.0%). The earlier table is not edited.

## Figure 3.15

`reports/normals_23t/Fleet_23t.html` (screenshot `Fleet_23t.png`) is the Fleet page re-rendered with the helpers of `src/dashboard/build.py`: tiles from the fleet shares above, the same 8 readings as the old page with normal, range, unusual and "week before a ticket vs none" (with n) from this table. Changes against the old page: the subtitle states the definition; a row is highlighted by a stated rule (before-ticket median differs from the no-ticket median by at least a quarter of the range width, and n of 30 or more), not by hand; the banner names the weeks. The right-hand cards (tickets by issue W22-W36, the twelve reading families) are unchanged. The links to the other pages point to the v4 set.
