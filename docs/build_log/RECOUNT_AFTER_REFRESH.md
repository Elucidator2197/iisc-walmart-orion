# Recount of every number of the report on the refreshed data

Written for the project lead (Orion Early Warning, Issue B). Counts, hours and aggregates only: no PC names, serials, user names, ticket numbers or ticket text. Read-only on data/store and data/raw; the only files written are this report, RECOUNT_AFTER_REFRESH.csv and the scripts docs/build_log/scripts/recount_*.py.

**OLD** = the number in the report today (the saved reports of the 25 Oct store: docs/eda/*, docs/build_log/ISSUE_B_*.csv, results/issue_b). **NEW** = recomputed here on the active ticket store `data/store/tickets_refresh_vpn1` (the store configs/project.yaml points to; tickets up to 28 Oct 10:36) and the population results/issue_b_refresh/population/P.parquet (a resolved time from 29 Oct on is unusable). **NEW same period** = NEW cut at the OLD last opened time (24 Oct 22:23:00), to tell the effect of the refresh from the effect of the longer period. A cell reads `OLD → NEW (change)`; a change over 1% is in bold with its reason code(s) in brackets (legend below). `(=)` = identical.

Every number is recomputed from the data except OLD, which comes from the saved reports (the old ticket store was deleted in step 10h2). Checks that the recount reproduces the saved reports: the funnel ends at exactly 131,689 tickets in P and every P ticket is tied with no rule conflict; the issue flags recomputed from the rules equal the flags stored in P for all 8 target and 7 left-out issues; all 288 block cells of item 7 equal the step-10g refresh report; all 324 cells of round 1 validation (item 9) equal ISSUE_B_REPORT_TABLES.csv for OLD and ISSUE_B_REPORT_TABLES_refresh.csv for NEW.

## Reason codes

- **P – Longer period.** NEW holds 43,533 tickets more than OLD: 43,526 opened after 24 Oct 22:23 (the old store ended there: the rest of W43 and W44 up to 28 Oct) and 7 opened earlier that the old pull had missed. The 'NEW same period' column cuts NEW at the old last opened time; where it is within 1% of OLD the change is this extension only.
- **L – Ticket fields updated.** The refresh re-pulled W30-W44 and records changed after the old pull. Of 1,422,466 tickets in both versions, state changed on 155,831. For the tickets that entered or left population P (validation W32-W36 and test W37-W41, 66 tickets), the fields the rules read had changed: 21 left and 27 joined because the CI, serial, title or description changed, 18 joined because category, subcategory or CI class changed (table in 'What changed in the data'). Tickets can therefore be tied to another PC, no longer tied, or fit another issue. The absolute differences are small (tens of tickets).
- **T – Resolved times filled.** 55,499 tickets had no resolved time at the old pull and have one now, 781 changed and 264 were cleared (W30-W44, tickets in both versions). Tickets that were still open are the slow ones: they leave 'no resolved time', add hours (validation: +18,655 h from 52 tickets), and raise medians, percentiles and tickets open over 7 days.
- **S – Small base.** The percentage looks large because the count is small; the absolute difference is 5 or fewer.
- **R – Random rule.** Rule c names 3 issues at random with a fixed seed; its picks change when the ticket set changes, so its counts move without any change in the tickets of the issue.
- **X – Other.** Not covered by the codes above; see the row.

## First: the top-process re-pull

**(a) Day files with metric_max exactly 99999.0:** 0 PC-days in the 200 day files of data/raw/orion/backfill_vpn2/top_process_metric_daily_detail/ (was about 2.6 million, 3.95% of PC-days). Rows read: 66,909,810. Empty metric_max: 2,609,178 (3.90%). Values of 99,999 or more: 114 (8 are above 1e12, in the file as numbers that cannot be real). Text sentinel -99999: 0. Negative values: 0. So `repair_top_process` (which nulls rows with metric_max == 99999.0) finds nothing and is harmless; it stays.

**(b) Rebuild:** only the top-process table was rebuilt, by `build_aggregate_tables` (the table step of rebuild-orion; it skips week files that exist, and a check before running showed top processes was the only table with missing weeks, 30 of 30). Not run: rebuild-orion's history conversion and coverage step (they would rewrite the coverage reports). Result: data/features/backfill_vpn2_tables/top_process_metric_daily_detail/2026-W15 … W44 (30 week files, 327 MB). W15–W36 (the weeks the check reads): 49,580,110 PC-days, 1,953,195 with no metric (3.94%), 0 `sentinel_day`. Free disk stayed at 35–36 GB; one process at a time.

## What changed in the data (read this first)

- Ticket store: 3,998,450 tickets (OLD 3,954,917), no duplicate ticket numbers, no ticket lost. Weeks W05-W29 are identical; the refresh covers W30-W44.
- Tickets in both versions: 1,422,466; resolved_at newly filled 55,499, changed 781, cleared 264; state changed 155,831 (source: TICKET_REFRESH_COMPARE.csv).
- The train block (W22-W31) is unchanged to the last ticket and hour.

Tickets of the 8 issues, OLD against NEW population, ticket by ticket:

| block | tickets OLD | tickets NEW | only in OLD | only in NEW | of those opened after 24 Oct | resolved time newly filled | hours added by those | resolved changed | resolved cleared | hours OLD | hours NEW |
|---|---|---|---|---|---|---|---|---|---|---|---|
| train W22-W31 | 4,686 | 4,686 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 338,571.7 | 338,571.7 |
| validation W32-W36 | 1,787 | 1,798 | 17 | 28 | 0 | 52 | 18,654.7 | 0 | 0 | 104,998.9 | 131,373.7 |
| test W37-W41 | 1,696 | 1,709 | 4 | 17 | 0 | 29 | 12,706.7 | 0 | 1 | 64,917.7 | 81,717.3 |
| live W42-W43 | 288 | 444 | 1 | 157 | 143 | 22 | 2,189.8 | 1 | 0 | 2,212.1 | 5,824.6 |
| all four blocks | 8,457 | 8,637 | 22 | 202 | 143 | 103 | 33,551.1 | 1 | 1 | 510,700.4 | 557,487.4 |
| validation, with a saved row (scorable) | 1,345 | 1,335 | 14 | 4 |  | 41 | 14,257.1 | 0 |  | 86,957.2 | 102,310.0 |

Why the 66 tickets of validation and test entered or left the population (old raw pull against new store; counts):

| group | what changed | tickets |
|---|---|---|
| joined | link or title fields changed | 27 |
| left | link or title fields changed | 21 |
| joined | category / subcategory / CI class changed (issue rules) | 18 |

## 1. Tickets

| item | OLD → NEW | NEW same period | note |
|---|---|---|---|
| total tickets | 3,954,917 → **3,998,450** (+1.1%) [P] | 3,954,924 |  |
| first opened | 2026-01-31 23:32:13 → 2026-01-31 23:32:13 | 2026-01-31 23:32:13 |  |
| last opened | 2026-10-24 22:23:00 → 2026-10-28 10:36:51 | 2026-10-24 22:23:00 | last opened of NEW is 28 Oct 10:36; OLD ended 24 Oct 22:23 (P) |
| opened outside 2026 or no opened time | 0 (=) | – |  |
| duplicate ticket numbers | 0 (=) | – |  |

Tickets per ISO week of opening (week of `opened_at`):

| week | OLD | NEW | NEW same period | difference | change |
|---|---|---|---|---|---|
| 2026-W05 | 11,030 | 11,030 | 11,030 | +0 |  |
| 2026-W06 | 113,585 | 113,585 | 113,585 | +0 |  |
| 2026-W07 | 108,206 | 108,206 | 108,206 | +0 |  |
| 2026-W08 | 103,606 | 103,606 | 103,606 | +0 |  |
| 2026-W09 | 114,647 | 114,647 | 114,647 | +0 |  |
| 2026-W10 | 116,914 | 116,914 | 116,914 | +0 |  |
| 2026-W11 | 118,284 | 118,284 | 118,284 | +0 |  |
| 2026-W12 | 111,691 | 111,691 | 111,691 | +0 |  |
| 2026-W13 | 107,555 | 107,555 | 107,555 | +0 |  |
| 2026-W14 | 108,857 | 108,857 | 108,857 | +0 |  |
| 2026-W15 | 109,561 | 109,561 | 109,561 | +0 |  |
| 2026-W16 | 117,663 | 117,663 | 117,663 | +0 |  |
| 2026-W17 | 100,859 | 100,859 | 100,859 | +0 |  |
| 2026-W18 | 97,410 | 97,410 | 97,410 | +0 |  |
| 2026-W19 | 107,128 | 107,128 | 107,128 | +0 |  |
| 2026-W20 | 94,144 | 94,144 | 94,144 | +0 |  |
| 2026-W21 | 99,395 | 99,395 | 99,395 | +0 |  |
| 2026-W22 | 95,880 | 95,880 | 95,880 | +0 |  |
| 2026-W23 | 104,367 | 104,367 | 104,367 | +0 |  |
| 2026-W24 | 103,121 | 103,121 | 103,121 | +0 |  |
| 2026-W25 | 103,078 | 103,078 | 103,078 | +0 |  |
| 2026-W26 | 96,903 | 96,903 | 96,903 | +0 |  |
| 2026-W27 | 96,472 | 96,472 | 96,472 | +0 |  |
| 2026-W28 | 97,603 | 97,603 | 97,603 | +0 |  |
| 2026-W29 | 94,492 | 94,492 | 94,492 | +0 |  |
| 2026-W30 | 107,051 | 107,051 | 107,051 | +0 |  |
| 2026-W31 | 103,664 | 103,664 | 103,664 | +0 |  |
| 2026-W32 | 102,054 | 102,054 | 102,054 | +0 |  |
| 2026-W33 | 99,663 | 99,663 | 99,663 | +0 |  |
| 2026-W34 | 100,611 | 100,611 | 100,611 | +0 |  |
| 2026-W35 | 98,672 | 98,672 | 98,672 | +0 |  |
| 2026-W36 | 107,192 | 107,192 | 107,192 | +0 |  |
| 2026-W37 | 101,143 | 101,143 | 101,143 | +0 |  |
| 2026-W38 | 105,263 | 105,263 | 105,263 | +0 |  |
| 2026-W39 | 104,564 | 104,564 | 104,564 | +0 |  |
| 2026-W40 | 100,725 | 100,725 | 100,725 | +0 |  |
| 2026-W41 | 110,185 | 110,185 | 110,185 | +0 |  |
| 2026-W42 | 96,506 | 96,506 | 96,506 | +0 |  |
| 2026-W43 | 85,173 | 93,618 | 85,180 | +8,445 | +9.9% [P] |
| 2026-W44 | 0 | 35,088 | 0 | +35,088 | new week (not in OLD) [P] |

W43 gains 8,445 tickets: 7 opened before the old cut-off and missing from the old pull, the rest opened after 24 Oct 22:23. W44 (26-28 Oct) did not exist in OLD. Every other week is identical.

## 2. Linking

Rule per ticket as in docs/eda/linked/scripts (the first rule that fires is credited; every rule is also evaluated on its own). Cells: OLD → NEW.

| rule | tickets tied by this rule (first rule that fires) | rule fires on its own evaluation | fires and no other rule fires | fires and another rule fires too | points to a different PC than another rule |
|---|---|---|---|---|---|
| full name | 57,925 → **58,661** (+1.3%) [P] | 57,925 → **58,661** (+1.3%) [P] | 0 (=) | 57,925 → **58,661** (+1.3%) [P] | 1,239 → **1,274** (+2.8%) [L] |
| short name | 5,658 → 5,710 (+0.9%) | 63,583 → **64,371** (+1.2%) [P] | 5,656 → 5,708 (+0.9%) | 57,927 → **58,663** (+1.3%) [P] | 1,239 → **1,274** (+2.8%) [L] |
| serial | 35,986 → **36,507** (+1.4%) [P] | 84,566 → **85,760** (+1.4%) [P] | 26,928 → **27,345** (+1.5%) [P] | 57,638 → **58,415** (+1.3%) [P] | 1,381 → **1,402** (+1.5%) [P] |
| text name | 40,418 → **40,861** (+1.1%) [P] | 84,235 → **85,162** (+1.1%) [P] | 40,876 → **41,330** (+1.1%) [P] | 43,359 → **43,832** (+1.1%) [P] | 1,174 → **1,201** (+2.3%) [L] |

| total | OLD → NEW | NEW same period |
|---|---|---|
| tied to a PC (all four rules) | 139,987 → **141,739** (+1.3%) [P] | 140,033 |
| distinct PCs among tied tickets | 78,093 → 78,848 (+1.0%) | 78,122 |
| ambiguous: serial matches several machines | 1,525 → **1,545** (+1.3%) [P] | 1,524 |
| ambiguous: ambiguous machine (full name) | 2 (=) | 2 |
| ambiguous tickets, both kinds | 1,527 → **1,547** (+1.3%) [P] | 1,526 |
| conflicting tickets (two rules point at different PCs) | 1,668 → **1,707** (+2.3%) [L] | 1,692 |
| no rule fires | 3,813,403 → **3,855,164** (+1.1%) [P] | 3,813,365 |

## 3. Funnel

| step | tickets OLD → NEW | NEW same period | share of previous step OLD → NEW | share of all tickets OLD → NEW |
|---|---|---|---|---|
| all tickets | 3,954,917 → **3,998,450** (+1.1%) [P] | 3,954,924 | 100.00% → 100.00% | 100.000% → 100.000% |
| tied to a PC | 139,987 → **141,739** (+1.3%) [P] | 140,033 | 3.54% → 3.54% | 3.540% → 3.545% |
| conflicts removed | 138,319 → **140,032** (+1.2%) [P] | 138,341 | 98.81% → 98.80% | 3.497% → 3.502% |
| PC has Orion readings before the ticket (= P) | 129,987 → **131,689** (+1.3%) [P] | 129,998 | 93.98% → 94.04% | 3.287% → 3.294% |

The shares move by less than 0.1 percentage point. Funnel by ISO week (tied / conflicts removed / P):

| week | tied | conflicts removed | P |
|---|---|---|---|
| 2026-W05 | 134 (=) | 134 (=) | 99 (=) |
| 2026-W06 | 3,363 (=) | 3,308 (=) | 2,999 (=) |
| 2026-W07 | 3,251 (=) | 3,201 (=) | 2,927 (=) |
| 2026-W08 | 3,447 (=) | 3,365 (=) | 3,089 (=) |
| 2026-W09 | 3,531 (=) | 3,466 (=) | 3,222 (=) |
| 2026-W10 | 3,780 (=) | 3,732 (=) | 3,452 (=) |
| 2026-W11 | 3,493 (=) | 3,439 (=) | 3,173 (=) |
| 2026-W12 | 3,350 (=) | 3,297 (=) | 3,051 (=) |
| 2026-W13 | 3,183 (=) | 3,138 (=) | 2,885 (=) |
| 2026-W14 | 3,200 (=) | 3,149 (=) | 2,886 (=) |
| 2026-W15 | 3,504 (=) | 3,453 (=) | 3,164 (=) |
| 2026-W16 | 3,519 (=) | 3,461 (=) | 3,152 (=) |
| 2026-W17 | 3,527 (=) | 3,455 (=) | 3,213 (=) |
| 2026-W18 | 3,514 (=) | 3,469 (=) | 3,185 (=) |
| 2026-W19 | 3,957 (=) | 3,893 (=) | 3,667 (=) |
| 2026-W20 | 3,903 (=) | 3,849 (=) | 3,582 (=) |
| 2026-W21 | 3,674 (=) | 3,629 (=) | 3,314 (=) |
| 2026-W22 | 3,328 (=) | 3,286 (=) | 3,080 (=) |
| 2026-W23 | 3,853 (=) | 3,799 (=) | 3,503 (=) |
| 2026-W24 | 3,976 (=) | 3,921 (=) | 3,625 (=) |
| 2026-W25 | 4,103 (=) | 4,035 (=) | 3,711 (=) |
| 2026-W26 | 4,194 (=) | 4,134 (=) | 3,811 (=) |
| 2026-W27 | 3,477 (=) | 3,436 (=) | 3,156 (=) |
| 2026-W28 | 4,025 (=) | 3,982 (=) | 3,703 (=) |
| 2026-W29 | 4,277 (=) | 4,250 (=) | 3,958 (=) |
| 2026-W30 | 3,949 (=) | 3,915 (=) | 3,662 (=) |
| 2026-W31 | 4,112 (=) | 4,085 (=) | 3,855 (=) |
| 2026-W32 | 3,995 (=) | 3,958 (=) | 3,760 (=) |
| 2026-W33 | 3,751 (=) | 3,717 (=) | 3,512 (=) |
| 2026-W34 | 3,714 (=) | 3,686 (=) | 3,503 (=) |
| 2026-W35 | 3,643 → 3,647 | 3,613 → 3,607 | 3,472 → 3,464 |
| 2026-W36 | 3,949 → 3,950 | 3,926 → 3,924 | 3,881 → 3,877 |
| 2026-W37 | 3,394 → 3,403 | 3,363 → 3,370 | 3,326 → 3,331 |
| 2026-W38 | 3,452 → 3,456 | 3,432 → 3,436 | 3,383 → 3,386 |
| 2026-W39 | 4,013 → 4,014 | 3,976 → 3,973 | 3,915 → 3,910 |
| 2026-W40 | 3,706 → 3,707 | 3,681 (=) | 3,598 (=) |
| 2026-W41 | 3,622 → 3,624 | 3,591 → 3,592 | 3,520 (=) |
| 2026-W42 | 3,887 → 3,890 | 3,867 → 3,870 | 3,795 → 3,798 |
| 2026-W43 | 3,237 → 3,425 | 3,228 → 3,413 | 3,198 → 3,382 |
| 2026-W44 | 0 → 1,539 | 0 → 1,524 | 0 → 1,524 |

## 4. How long tied tickets take

Tied tickets = tied to a PC by ticket_links (OLD 139,987; docs/eda/linked_times G1). Resolution = resolved_at minus opened_at (not closed_at); pairs with an opened or resolved time outside 1 Jan 2026 - cut-off (OLD 26 Oct, NEW 29 Oct) or a negative duration are left out, as in the old study. Shares are of the tickets with a usable resolved time.

| measure | OLD → NEW | NEW same period |
|---|---|---|
| tied tickets | 139,987 → **141,739** (+1.3%) [P] | 140,033 |
| tied tickets with a resolved time and usable (counted below) | 133,587 → **136,340** (+2.1%) [T] | 135,059 |
| tied tickets with no resolved time | 6,400 → **5,399** (-15.6%) [T+P] | 4,974 |
| median resolution, hours | 1.12 → **1.15** (+3.0%) [T+P] | 1.18 |
| median resolution, days | 0.047 → **0.048** (+3.0%) [T+P] | 0.049 |
| 75th percentile, days | 1.473 → **1.713** (+16.3%) [T+P] | 1.776 |
| 90th percentile, days | 7.598 → **7.886** (+3.8%) [T] | 7.928 |
| share resolved within 1 day | 71.6% → 71.1% (-0.7%) | 70.8% |
| share resolved within 7 days | 88.5% → 88.0% (-0.5%) | 87.9% |
| share resolved within 30 days | 98.2% → 98.1% (-0.1%) | 98.1% |

The 75th percentile rises 16% because tickets that were open at the old pull are now resolved, and they are the long ones; the median moves 3%; the shares within 1, 7 and 30 days move by less than 1%.

## 5. Issues

Rules of docs/eda/issues/scripts/issue_rules.py (unchanged), applied to the tickets of P. 'Non-device' = family other than Hardware.

| measure | OLD → NEW | NEW same period |
|---|---|---|
| tickets in P | 129,987 → **131,689** (+1.3%) [P] | 129,998 |
| issues with 50 or more tickets | 88 (=) | 88 |
| tickets fitting 2 or more issues | 40,853 → **41,473** (+1.5%) [P] | 40,940 |
| share fitting 2 or more issues | 31.4% → 31.5% (+0.2%) | 31.5% |
| tickets fitting no issue | 14,099 → **14,256** (+1.1%) [P] | 14,067 |
| share fitting no issue | 10.8% → 10.8% (-0.2%) | 10.8% |

The 4 largest non-device issues (the same four in OLD and NEW):

| issue | tickets OLD → NEW | NEW same period |
|---|---|---|
| Password reset | 10,803 → **11,014** (+2.0%) [P] | 10,798 |
| Login / sign-in failure | 9,813 → **9,931** (+1.2%) [P] | 9,807 |
| 2-step verification / MFA | 6,505 → **6,611** (+1.6%) [P] | 6,504 |
| VPN | 6,162 → **6,262** (+1.6%) [P] | 6,162 |

## 6. The 8 issues, whole period W05-W43 (by ISO week of opening)

'Counted once' = under the first of its issues in training-block order (OLD order: Slow / unresponsive, Driver reinstall, Wi-Fi, Disk space / storage …; NEW order: Slow / unresponsive, Driver reinstall, Wi-Fi, Disk space / storage …). Hours = resolved_at minus opened_at.

| issue | tickets (under every issue they fit) | tickets counted once (first issue in training-block order) | distinct PCs | median hours to resolve | tickets with no usable resolved time |
|---|---|---|---|---|---|
| Slow / unresponsive | 7,267 → 7,308 (+0.6%) | 7,267 → 7,308 (+0.6%) | 6,163 → 6,196 (+0.5%) | 1.37 → **1.45** (+5.7%) [T] | 170 → **131** (-22.9%) [T] |
| Freezing / hanging | 1,688 → 1,685 (-0.2%) | 979 → 980 (+0.1%) | 1,550 → 1,546 (-0.3%) | 5.10 → **6.03** (+18.4%) [T] | 94 → **59** (-37.2%) [T+P] |
| Crash / blue screen / restart | 1,425 → 1,426 (+0.1%) | 1,005 → 1,006 (+0.1%) | 1,337 (=) | 23.4 → **24.2** (+3.6%) [T] | 75 → **55** (-26.7%) [T] |
| Boot / power | 1,280 → 1,281 (+0.1%) | 1,132 → 1,131 (-0.1%) | 1,095 → 1,094 (-0.1%) | 1.40 → **1.45** (+3.5%) [T] | 55 → **40** (-27.3%) [T] |
| Disk space / storage | 1,753 → 1,758 (+0.3%) | 1,504 → 1,509 (+0.3%) | 1,337 → 1,341 (+0.3%) | 8.64 → **8.86** (+2.6%) [T] | 23 → **16** (-30.4%) [T] |
| Driver reinstall | 2,159 → 2,161 (+0.1%) | 2,027 → 2,028 (+0.0%) | 1,894 → 1,895 (+0.1%) | 1.02 → 1.03 (+0.8%) | 60 → **51** (-15.0%) [T] |
| Wi-Fi | 1,293 (=) | 789 (=) | 1,178 (=) | 3.72 → **3.94** (+5.8%) [T] | 46 → **37** (-19.6%) [T] |
| Battery / charger | 333 (=) | 281 (=) | 294 (=) | 0.564 → 0.566 (+0.3%) | 23 → **21** (-8.7%) [T] |

| total | OLD → NEW | NEW same period |
|---|---|---|
| tickets in any of the 8 (each once) | 14,984 → 15,032 (+0.3%) | 15,021 |
| tickets with no usable resolved time | 454 → **346** (-23.8%) [T] | – |
| median hours to resolve, all 8 | 2.10 → **2.21** (+5.6%) [T] | 2.22 |

The 7 left-out device issues (a ticket counts under every issue it fits):

| issue | tickets (under every issue they fit) | distinct PCs | median hours to resolve |
|---|---|---|---|
| Windows OS issue | 1,722 → 1,730 (+0.5%) | 1,596 → 1,603 (+0.4%) | 18.1 → **18.6** (+2.8%) [T] |
| Component failure | 3,557 → 3,581 (+0.7%) | 3,281 → 3,302 (+0.6%) | 0.851 → **0.875** (+2.7%) [T] |
| PC offline | 2,978 → 2,989 (+0.4%) | 2,520 → 2,532 (+0.5%) | 6.65 → **6.76** (+1.6%) [T] |
| Network connectivity | 4,218 → 4,236 (+0.4%) | 3,834 → 3,850 (+0.4%) | 0.520 → **0.532** (+2.4%) [T] |
| PC whole-unit / hardware replacement | 6,131 → 6,157 (+0.4%) | 5,910 → 5,935 (+0.4%) | 151.7 → **155.3** (+2.3%) [T] |
| Monitor / display / screen | 4,780 → 4,782 (+0.0%) | 4,261 (=) | 2.51 → **2.57** (+2.3%) [T] |
| Memory (RAM) | 54 (=) | 53 (=) | 21.3 → **21.6** (+1.3%) [T] |

## 7. Blocks (Saturday windows, each ticket once)

Window of Saturday S = S up to S+7 days; blocks by the ISO week of S: train W22-W31, validation W32-W36, test W37-W41, live W42-W43. A ticket counts once, under its first issue in training-block order. Scorable = Windows registry PC with 7 or more days of readings in the 43-day window ending 3 days before S (registry and count of days with readings only; no reading values, no predictions). 'Tickets open over 7 days' = resolved time more than 168 h after opening. The W43 window runs 24-30 Oct, so it is cut at 28 Oct in NEW (and at 24 Oct in OLD).

**train W22-W31**

| issue | tickets | no resolved time | scorable | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|
| TOTAL | 4,686 (=) | 49 (=) | 3,550 (=) | 338,571.7 (=) | 1.52 (=) | 555 (=) | 264,195.4 (=) |
| Slow / unresponsive | 2,129 (=) | 14 (=) | 1,629 (=) | 156,639.6 (=) | 1.16 (=) | 278 (=) | 124,337.6 (=) |
| Freezing / hanging | 260 (=) | 2 (=) | 128 (=) | 21,912.7 (=) | 0.904 (=) | 34 (=) | 19,015.5 (=) |
| Crash / blue screen / restart | 263 (=) | 7 (=) | 182 (=) | 39,604.2 (=) | 30.0 (=) | 64 (=) | 32,961.1 (=) |
| Boot / power | 311 (=) | 10 (=) | 186 (=) | 24,681.7 (=) | 1.10 (=) | 33 (=) | 20,813.6 (=) |
| Disk space / storage | 451 (=) | 3 (=) | 363 (=) | 25,931.5 (=) | 6.10 (=) | 44 (=) | 19,066.2 (=) |
| Driver reinstall | 910 (=) | 5 (=) | 815 (=) | 45,151.4 (=) | 0.891 (=) | 63 (=) | 32,207.7 (=) |
| Wi-Fi | 278 (=) | 7 (=) | 195 (=) | 23,640.4 (=) | 8.56 (=) | 38 (=) | 15,613.8 (=) |
| Battery / charger | 84 (=) | 1 (=) | 52 (=) | 1,010.3 (=) | 0.567 (=) | 1 (=) | 179.9 (=) |

Not scorable, split (TOTAL row): not scorable: not a Windows registry PC: 923 (=); not scorable: under 7 days of readings: 213 (=)

**validation W32-W36**

| issue | tickets | no resolved time | scorable | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,787 → 1,798 (+0.6%) | 119 → **57** (-52.1%) [T] | 1,345 → 1,352 (+0.5%) | 104,998.9 → **131,373.7** (+25.1%) [T] | 1.10 → **1.42** (+29.3%) [T] | 190 → **243** (+27.9%) [T] | 79,134.8 → **102,570.0** (+29.6%) [T] |
| Slow / unresponsive | 787 → **799** (+1.5%) [L] | 41 → **16** (-61.0%) [T] | 624 → **632** (+1.3%) [L] | 32,194.2 → **45,311.1** (+40.7%) [T] | 0.679 → **0.802** (+18.1%) [T] | 62 → **90** (+45.2%) [T] | 20,862.4 → **32,515.8** (+55.9%) [T] |
| Freezing / hanging | 155 → 154 (-0.6%) | 11 → **2** (-81.8%) [T] | 102 → 101 (-1.0%) | 27,666.0 → **30,564.7** (+10.5%) [T] | 19.7 → **20.6** (+4.4%) [T] | 32 → **37** (+15.6%) [T] | 25,264.4 → **27,859.7** (+10.3%) [T] |
| Crash / blue screen / restart | 108 (=) | 12 → **5** (-58.3%) [T] | 74 → **75** (+1.4%) [L+S] | 16,574.7 → **18,997.6** (+14.6%) [T] | 56.9 → **72.0** (+26.5%) [T] | 37 → **41** (+10.8%) [T] | 14,921.2 → **16,930.4** (+13.5%) [T] |
| Boot / power | 160 → **158** (-1.2%) [L] | 16 → **10** (-37.5%) [T] | 78 → **76** (-2.6%) [L+S] | 7,945.0 → **9,287.6** (+16.9%) [T] | 1.89 → **2.09** (+10.3%) [T] | 13 → **16** (+23.1%) [T] | 4,829.3 → **5,927.6** (+22.7%) [T] |
| Disk space / storage | 195 → **198** (+1.5%) [L] | 5 → **4** (-20.0%) [T] | 164 → **166** (+1.2%) [L] | 9,727.0 → **10,427.8** (+7.2%) [T] | 16.9 → **18.5** (+9.8%) [T] | 22 → **23** (+4.5%) [T] | 5,308.9 → **5,677.7** (+6.9%) [T] |
| Driver reinstall | 252 → 251 (-0.4%) | 21 → **15** (-28.6%) [T] | 225 → 224 (-0.4%) | 4,655.5 → **6,722.3** (+44.4%) [T] | 0.317 → **0.323** (+2.1%) [T] | 10 → **15** (+50.0%) [T] | 3,837.1 → **5,788.3** (+50.9%) [T] |
| Wi-Fi | 95 (=) | 10 → **4** (-60.0%) [T] | 57 (=) | 5,670.9 → **8,807.4** (+55.3%) [T] | 19.4 → **21.2** (+9.6%) [T] | 13 → **18** (+38.5%) [T] | 3,897.7 → **6,967.0** (+78.7%) [T] |
| Battery / charger | 35 (=) | 3 → **1** (-66.7%) [T] | 21 (=) | 565.5 → **1,255.2** (+122.0%) [T] | 0.571 → **0.585** (+2.5%) [T] | 1 → **3** (+200.0%) [T] | 213.8 → **903.4** (+322.6%) [T] |

Validation, scorable AND a saved round 1 row (the 'scorable' of the step-10g refresh report and of item 9): TOTAL: 1,345 → 1,335; Slow / unresponsive: 624 → 618; Freezing / hanging: 102 → 101; Crash / blue screen / restart: 74 → 74; Boot / power: 78 → 76; Disk space / storage: 164 → 164; Driver reinstall: 225 → 224; Wi-Fi: 57 → 57; Battery / charger: 21 → 21

Not scorable, split (TOTAL row): not scorable: not a Windows registry PC: 369 → **373** (+1.1%) [L]; not scorable: under 7 days of readings: 73 (=)

**test W37-W41**

| issue | tickets | no resolved time | scorable | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,696 → 1,709 (+0.8%) | 113 → **87** (-23.0%) [T] | 1,273 → 1,281 (+0.6%) | 64,917.7 → **81,717.3** (+25.9%) [T] | 1.56 → **1.76** (+12.3%) [T] | 156 → **194** (+24.4%) [T] | 38,074.2 → **54,782.7** (+43.9%) [T] |
| Slow / unresponsive | 923 → **935** (+1.3%) [L] | 60 → **51** (-15.0%) [T] | 712 → **721** (+1.3%) [L] | 31,940.7 → **40,866.5** (+27.9%) [T] | 0.881 → **0.949** (+7.8%) [T] | 77 → **98** (+27.3%) [T] | 18,509.7 → **27,389.3** (+48.0%) [T] |
| Freezing / hanging | 121 → 122 (+0.8%) | 11 (=) | 76 (=) | 4,875.8 → **5,567.0** (+14.2%) [T] | 17.5 → **18.5** (+5.6%) [T] | 7 → **8** (+14.3%) [T] | 1,588.1 → **2,257.8** (+42.2%) [T] |
| Crash / blue screen / restart | 70 → **71** (+1.4%) [L+S] | 13 → **6** (-53.8%) [T] | 46 (=) | 4,396.5 → **7,557.1** (+71.9%) [T] | 24.5 → **30.0** (+22.5%) [T] | 15 → **22** (+46.7%) [T] | 3,321.5 → **6,458.6** (+94.4%) [T] |
| Boot / power | 132 → **130** (-1.5%) [L] | 12 → **7** (-41.7%) [T] | 69 → **67** (-2.9%) [L+S] | 5,884.5 → **7,493.6** (+27.3%) [T] | 3.34 → **3.49** (+4.6%) [T] | 16 → **19** (+18.8%) [T] | 4,036.7 → **5,645.7** (+39.9%) [T] |
| Disk space / storage | 204 → 205 (+0.5%) | 6 → **3** (-50.0%) [T] | 180 → 181 (+0.6%) | 8,796.9 → **10,201.9** (+16.0%) [T] | 9.97 → **12.4** (+24.5%) [T] | 16 → **20** (+25.0%) [T] | 4,264.0 → **5,669.1** (+33.0%) [T] |
| Driver reinstall | 140 (=) | 5 → **3** (-40.0%) [T] | 131 (=) | 4,215.1 → **5,223.0** (+23.9%) [T] | 0.807 → **0.826** (+2.4%) [T] | 13 → **15** (+15.4%) [T] | 3,169.5 → **4,177.4** (+31.8%) [T] |
| Wi-Fi | 77 (=) | 3 (=) | 40 (=) | 4,698.9 (=) | 4.78 (=) | 12 (=) | 3,184.7 (=) |
| Battery / charger | 29 (=) | 3 (=) | 19 (=) | 109.4 (=) | 0.588 (=) | 0 (=) | 0 (=) |

Not scorable, split (TOTAL row): not scorable: not a Windows registry PC: 368 → **372** (+1.1%) [L]; not scorable: under 7 days of readings: 55 → **56** (+1.8%) [T]

**live W42-W43**

| issue | tickets | no resolved time | scorable | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|
| TOTAL | 288 → **444** (+54.2%) [P] | 60 → **65** (+8.3%) [P+T] | 211 → **312** (+47.9%) [P] | 2,212.1 → **5,824.6** (+163.3%) [P+T] | 0.764 → **0.749** (-2.0%) [P+T] | 0 → 2 | 0 → 375.9 |
| Slow / unresponsive | 146 → **229** (+56.8%) [P] | 23 → **22** (-4.3%) [P+T] | 110 → **162** (+47.3%) [P] | 1,037.2 → **3,116.5** (+200.5%) [P+T] | 0.424 → **0.405** (-4.5%) [P+T] | 0 (=) | 0 (=) |
| Freezing / hanging | 18 → **29** (+61.1%) [P] | 8 → **9** (+12.5%) [P+T] | 11 → **15** (+36.4%) [P+S] | 88.1 → **183.6** (+108.4%) [P+T] | 4.04 → **1.42** (-64.8%) [P+T] | 0 (=) | 0 (=) |
| Crash / blue screen / restart | 14 → **17** (+21.4%) [P+S] | 5 (=) | 7 → **9** (+28.6%) [P+S] | 194.5 → **304.1** (+56.3%) [P+T] | 20.9 → **22.2** (+6.0%) [P+T] | 0 (=) | 0 (=) |
| Boot / power | 29 → **51** (+75.9%) [P] | 9 → **11** (+22.2%) [P+T] | 17 → **26** (+52.9%) [P] | 85.6 → **723.8** (+745.1%) [P+T] | 0.784 → **1.52** (+94.2%) [P+T] | 0 → 2 | 0 → 375.9 |
| Disk space / storage | 38 → **49** (+28.9%) [P] | 7 → **6** (-14.3%) [P+T] | 33 → **44** (+33.3%) [P] | 543.2 → **969.8** (+78.5%) [P+T] | 7.47 → **7.72** (+3.4%) [P+T] | 0 (=) | 0 (=) |
| Driver reinstall | 25 → **40** (+60.0%) [P] | 4 → **5** (+25.0%) [P+T] | 22 → **37** (+68.2%) [P] | 218.0 → **298.8** (+37.0%) [P+T] | 0.491 → **0.284** (-42.2%) [P+T] | 0 (=) | 0 (=) |
| Wi-Fi | 10 → **15** (+50.0%) [P+S] | 4 → **5** (+25.0%) [P+T] | 4 → **8** (+100.0%) [P+S] | 33.9 → **214.0** (+532.1%) [P+T] | 1.71 → **1.76** (+2.9%) [P+T] | 0 (=) | 0 (=) |
| Battery / charger | 8 → **14** (+75.0%) [P] | 0 → 2 | 7 → **11** (+57.1%) [P+S] | 11.5 → **14.1** (+23.0%) [P+T] | 0.485 → **0.426** (-12.1%) [P+T] | 0 (=) | 0 (=) |

Not scorable, split (TOTAL row): not scorable: not a Windows registry PC: 62 → **110** (+77.4%) [P]; not scorable: under 7 days of readings: 15 → **22** (+46.7%) [P+T]

**W44 so far** (tickets opened 26-28 Oct, ISO week 44; they also sit in the W43 Saturday window above; OLD has none):

| issue | tickets | no resolved time | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|
| TOTAL | – → 132 | – → 25 | – → 144.7 | – → 0.263 | – → 0 | – → 0 |
| Slow / unresponsive | – → 66 | – → 4 | – → 41.6 | – → 0.137 | – → 0 | – → 0 |
| Freezing / hanging | – → 10 | – → 5 | – → 1.84 | – → 0.061 | – → 0 | – → 0 |
| Crash / blue screen / restart | – → 3 | – → 2 | – → 1.27 | – → 1.27 | – → 0 | – → 0 |
| Boot / power | – → 19 | – → 5 | – → 21.9 | – → 1.61 | – → 0 | – → 0 |
| Disk space / storage | – → 10 | – → 2 | – → 71.4 | – → 5.42 | – → 0 | – → 0 |
| Driver reinstall | – → 13 | – → 2 | – → 2.72 | – → 0.186 | – → 0 | – → 0 |
| Wi-Fi | – → 5 | – → 3 | – → 1.32 | – → 0.661 | – → 0 | – → 0 |
| Battery / charger | – → 6 | – → 2 | – → 2.65 | – → 0.345 | – → 0 | – → 0 |

Check: 288 of 288 block cells equal the step-10g refresh report.

## 8. Time bands per block

Hours = resolved_at minus opened_at, no cap; band edges 1 h, 8 h, 24 h, 3 d, 7 d, 30 d; 'no resolved time' tickets have no hours. Cells: tickets / hours, OLD → NEW.

**train W22-W31**

| band | tickets | hours |
|---|---|---|
| under 1 hour | 2,031 (=) | 616.3 (=) |
| 1 to 8 hours | 978 (=) | 2,782.6 (=) |
| 8 to 24 hours | 272 (=) | 4,796.2 (=) |
| 1 to 3 days | 366 (=) | 15,131.1 (=) |
| 3 to 7 days | 435 (=) | 51,050.0 (=) |
| 7 to 30 days | 457 (=) | 144,839.1 (=) |
| over 30 days | 98 (=) | 119,356.2 (=) |
| no resolved time | 49 (=) | – |
| TOTAL | 4,686 (=) | 338,571.7 (=) |

**validation W32-W36**

| band | tickets | hours |
|---|---|---|
| under 1 hour | 815 → 811 (-0.5%) | 240.3 → 238.9 (-0.6%) |
| 1 to 8 hours | 246 (=) | 692.3 (=) |
| 8 to 24 hours | 120 (=) | 2,221.4 (=) |
| 1 to 3 days | 159 (=) | 6,711.3 → 6,747.4 (+0.5%) |
| 3 to 7 days | 138 → **162** (+17.4%) [T] | 15,998.9 → **18,903.8** (+18.2%) [T] |
| 7 to 30 days | 165 → **212** (+28.5%) [T] | 51,520.6 → **69,188.1** (+34.3%) [T] |
| over 30 days | 25 → **31** (+24.0%) [T] | 27,614.2 → **33,381.9** (+20.9%) [T] |
| no resolved time | 119 → **57** (-52.1%) [T] | – |
| TOTAL | 1,787 → 1,798 (+0.6%) | 104,998.9 → **131,373.7** (+25.1%) [T] |

**test W37-W41**

| band | tickets | hours |
|---|---|---|
| under 1 hour | 702 → 701 (-0.1%) | 216.5 → 216.4 (-0.0%) |
| 1 to 8 hours | 283 → 282 (-0.4%) | 771.1 → 769.5 (-0.2%) |
| 8 to 24 hours | 127 → **129** (+1.6%) [T] | 2,260.0 → **2,306.6** (+2.1%) [T] |
| 1 to 3 days | 175 → 176 (+0.6%) | 7,136.5 → 7,182.8 (+0.6%) |
| 3 to 7 days | 140 (=) | 16,459.3 (=) |
| 7 to 30 days | 155 → **190** (+22.6%) [T] | 37,183.4 → **51,524.9** (+38.6%) [T] |
| over 30 days | 1 → **4** (+300.0%) [T] | 890.9 → **3,257.7** (+265.7%) [T] |
| no resolved time | 113 → **87** (-23.0%) [T] | – |
| TOTAL | 1,696 → 1,709 (+0.8%) | 64,917.7 → **81,717.3** (+25.9%) [T] |

**live W42-W43**

| band | tickets | hours |
|---|---|---|
| under 1 hour | 129 → **209** (+62.0%) [P+T] | 39.9 → **57.2** (+43.3%) [P+T] |
| 1 to 8 hours | 50 → **82** (+64.0%) [P+T] | 145.1 → **234.9** (+61.9%) [P+T] |
| 8 to 24 hours | 19 → **24** (+26.3%) [P+T] | 334.7 → **445.0** (+32.9%) [P+T] |
| 1 to 3 days | 22 → **31** (+40.9%) [P+T] | 930.2 → **1,365.1** (+46.8%) [P+T] |
| 3 to 7 days | 8 → **31** (+287.5%) [P+T] | 762.2 → **3,346.5** (+339.1%) [P+T] |
| 7 to 30 days | 0 → 2 | 0 → 375.9 |
| over 30 days | 0 (=) | 0 (=) |
| no resolved time | 60 → **65** (+8.3%) [P+T] | – |
| TOTAL | 288 → **444** (+54.2%) [P+T] | 2,212.1 → **5,824.6** (+163.3%) [P+T] |

**W44 so far** (opened 26-28 Oct):

| band | tickets | hours |
|---|---|---|
| under 1 hour | – → 75 | – → 14.6 |
| 1 to 8 hours | – → 30 | – → 85.2 |
| 8 to 24 hours | – → 1 | – → 20.6 |
| 1 to 3 days | – → 1 | – → 24.3 |
| 3 to 7 days | – → 0 | – → 0 |
| 7 to 30 days | – → 0 | – → 0 |
| over 30 days | – → 0 | – → 0 |
| no resolved time | – → 25 | – |
| TOTAL | – → 132 | – → 144.7 |

## 9. Round 1 validation results on the refreshed tickets (saved round 1 predictions, no retraining)

Validation W32-W36. 'Scorable' = validation tickets of the 8 issues on a PC with a saved round 1 row (registry PC, 7+ days of readings, and a row for its (PC, Saturday)); each ticket counted once, under its first issue in training-block order. 'Top 3' / 'top 1' = the ticket's issue is among the model's three highest / its first choice. Forest = best random forest setting; rule b = own last 3. Cells: tickets, then hours, OLD → NEW. The saved predictions belong to the old tickets: of the NEW validation tickets, tickets on a (PC, Saturday) with no saved row are 'not computed' (the 17 of the refresh report are included in the 1,798 and are not scorable here).

**all scorable tickets**

| issue | scorable tickets | scorable hours | forest top 3 tickets | forest top 3 hours | forest top 1 tickets | forest top 1 hours | rule b top 3 tickets | rule b top 3 hours | rule b top 1 tickets | rule b top 1 hours |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,345 → 1,335 (-0.7%) | 86,957.2 → **102,310.0** (+17.7%) [T] | 1,131 → 1,122 (-0.8%) | 65,868.6 → **79,047.6** (+20.0%) [T] | 679 → **670** (-1.3%) [L] | 41,534.6 → **47,170.8** (+13.6%) [T] | 987 → 980 (-0.7%) | 35,420.6 → **44,736.9** (+26.3%) [T] | 708 → 702 (-0.8%) | 27,412.5 → **34,446.7** (+25.7%) [T] |
| Slow / unresponsive | 624 → 618 (-1.0%) | 24,246.8 → **30,822.1** (+27.1%) [T] | 622 → 616 (-1.0%) | 24,246.1 → **30,821.3** (+27.1%) [T] | 412 → **404** (-1.9%) [L] | 14,756.7 → **17,826.1** (+20.8%) [T] | 624 → 618 (-1.0%) | 24,246.8 → **30,822.1** (+27.1%) [T] | 585 → **579** (-1.0%) [L] | 23,287.8 → **29,863.0** (+28.2%) [T] |
| Freezing / hanging | 102 → 101 (-1.0%) | 26,270.1 → **28,971.5** (+10.3%) [T] | 84 → **83** (-1.2%) [L+S] | 25,767.2 → **28,468.5** (+10.5%) [T] | 62 → **61** (-1.6%) [L+S] | 20,222.3 → **21,541.9** (+6.5%) [T] | 6 (=) | 102.1 (=) | 6 (=) | 102.1 (=) |
| Crash / blue screen / restart | 74 (=) | 13,643.3 → **15,442.3** (+13.2%) [T] | 33 (=) | 3,694.7 → **5,324.6** (+44.1%) [T] | 3 (=) | 235.3 → **375.8** (+59.7%) [T] | 5 (=) | 630.3 → **799.4** (+26.8%) [T] | 3 (=) | 244.2 → **413.3** (+69.3%) [T] |
| Boot / power | 78 → **76** (-2.6%) [L+S] | 5,566.4 → **6,423.9** (+15.4%) [T] | 30 → **29** (-3.3%) [L+S] | 2,150.0 → 2,149.9 (-0.0%) | 4 (=) | 0.344 (=) | 5 (=) | 193.3 (=) | 5 (=) | 193.3 (=) |
| Disk space / storage | 164 (=) | 9,258.2 → **9,733.5** (+5.1%) [T] | 138 (=) | 7,094.5 → **7,569.8** (+6.7%) [T] | 126 (=) | 5,549.2 → **5,655.7** (+1.9%) [T] | 67 (=) | 2,678.6 → **2,785.1** (+4.0%) [T] | 65 (=) | 2,147.6 → **2,254.1** (+5.0%) [T] |
| Driver reinstall | 225 → 224 (-0.4%) | 3,453.6 → **5,250.8** (+52.0%) [T] | 206 → 205 (-0.5%) | 2,380.6 → **4,177.8** (+75.5%) [T] | 62 (=) | 553.1 → **1,553.2** (+180.8%) [T] | 224 → 223 (-0.4%) | 3,453.4 → **5,250.6** (+52.0%) [T] | 37 (=) | 191.8 → **307.9** (+60.5%) [T] |
| Wi-Fi | 57 (=) | 4,191.0 → **4,859.1** (+15.9%) [T] | 7 (=) | 316.0 (=) | 1 (=) | 0.378 (=) | 55 (=) | 4,114.9 → **4,783.0** (+16.2%) [T] | 6 (=) | 1,244.6 → **1,311.8** (+5.4%) [T] |
| Battery / charger | 21 (=) | 327.8 → **806.9** (+146.1%) [T] | 11 (=) | 219.6 (=) | 9 (=) | 217.3 (=) | 1 (=) | 1.29 (=) | 1 (=) | 1.29 (=) |

**without the bulk-closed Freezing tickets**

| issue | scorable tickets | scorable hours | forest top 3 tickets | forest top 3 hours | forest top 1 tickets | forest top 1 hours | rule b top 3 tickets | rule b top 3 hours | rule b top 1 tickets | rule b top 1 hours |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,330 → 1,320 (-0.8%) | 69,086.8 → **84,439.6** (+22.2%) [T] | 1,116 → 1,107 (-0.8%) | 47,998.2 → **61,177.2** (+27.5%) [T] | 666 → **657** (-1.4%) [L] | 26,038.8 → **31,675.0** (+21.6%) [T] | 987 → 980 (-0.7%) | 35,420.6 → **44,736.9** (+26.3%) [T] | 708 → 702 (-0.8%) | 27,412.5 → **34,446.7** (+25.7%) [T] |
| Slow / unresponsive | 624 → 618 (-1.0%) | 24,246.8 → **30,822.1** (+27.1%) [T] | 622 → 616 (-1.0%) | 24,246.1 → **30,821.3** (+27.1%) [T] | 412 → **404** (-1.9%) [L] | 14,756.7 → **17,826.1** (+20.8%) [T] | 624 → 618 (-1.0%) | 24,246.8 → **30,822.1** (+27.1%) [T] | 585 → **579** (-1.0%) [L] | 23,287.8 → **29,863.0** (+28.2%) [T] |
| Freezing / hanging | 87 → **86** (-1.1%) [L+S] | 8,399.7 → **11,101.0** (+32.2%) [T] | 69 → **68** (-1.4%) [L+S] | 7,896.7 → **10,598.1** (+34.2%) [T] | 49 → **48** (-2.0%) [L+S] | 4,726.5 → **6,046.2** (+27.9%) [T] | 6 (=) | 102.1 (=) | 6 (=) | 102.1 (=) |
| Crash / blue screen / restart | 74 (=) | 13,643.3 → **15,442.3** (+13.2%) [T] | 33 (=) | 3,694.7 → **5,324.6** (+44.1%) [T] | 3 (=) | 235.3 → **375.8** (+59.7%) [T] | 5 (=) | 630.3 → **799.4** (+26.8%) [T] | 3 (=) | 244.2 → **413.3** (+69.3%) [T] |
| Boot / power | 78 → **76** (-2.6%) [L+S] | 5,566.4 → **6,423.9** (+15.4%) [T] | 30 → **29** (-3.3%) [L+S] | 2,150.0 → 2,149.9 (-0.0%) | 4 (=) | 0.344 (=) | 5 (=) | 193.3 (=) | 5 (=) | 193.3 (=) |
| Disk space / storage | 164 (=) | 9,258.2 → **9,733.5** (+5.1%) [T] | 138 (=) | 7,094.5 → **7,569.8** (+6.7%) [T] | 126 (=) | 5,549.2 → **5,655.7** (+1.9%) [T] | 67 (=) | 2,678.6 → **2,785.1** (+4.0%) [T] | 65 (=) | 2,147.6 → **2,254.1** (+5.0%) [T] |
| Driver reinstall | 225 → 224 (-0.4%) | 3,453.6 → **5,250.8** (+52.0%) [T] | 206 → 205 (-0.5%) | 2,380.6 → **4,177.8** (+75.5%) [T] | 62 (=) | 553.1 → **1,553.2** (+180.8%) [T] | 224 → 223 (-0.4%) | 3,453.4 → **5,250.6** (+52.0%) [T] | 37 (=) | 191.8 → **307.9** (+60.5%) [T] |
| Wi-Fi | 57 (=) | 4,191.0 → **4,859.1** (+15.9%) [T] | 7 (=) | 316.0 (=) | 1 (=) | 0.378 (=) | 55 (=) | 4,114.9 → **4,783.0** (+16.2%) [T] | 6 (=) | 1,244.6 → **1,311.8** (+5.4%) [T] |
| Battery / charger | 21 (=) | 327.8 → **806.9** (+146.1%) [T] | 11 (=) | 219.6 (=) | 9 (=) | 217.3 (=) | 1 (=) | 1.29 (=) | 1 (=) | 1.29 (=) |

**The other methods' top 3 totals (all scorable tickets, then without the 15):**

| method | all: top 3 tickets | all: top 3 hours | without the 15: top 3 tickets | without the 15: top 3 hours |
|---|---|---|---|---|
| random forest | 1,131 → 1,122 (-0.8%) | 65,868.6 → **79,047.6** (+20.0%) [T] | 1,116 → 1,107 (-0.8%) | 47,998.2 → **61,177.2** (+27.5%) [T] |
| XGBoost | 1,125 → 1,116 (-0.8%) | 62,415.9 → **74,302.9** (+19.0%) [T] | 1,111 → 1,102 (-0.8%) | 45,739.1 → **57,626.1** (+26.0%) [T] |
| logistic regression | 1,044 → 1,035 (-0.9%) | 60,124.8 → **71,552.4** (+19.0%) [T] | 1,030 → 1,021 (-0.9%) | 43,280.9 → **54,708.5** (+26.4%) [T] |
| rule a (training top 3) | 906 → 899 (-0.8%) | 31,891.4 → **40,932.0** (+28.3%) [T] | 906 → 899 (-0.8%) | 31,891.4 → **40,932.0** (+28.3%) [T] |
| rule b (own last 3) | 987 → 980 (-0.7%) | 35,420.6 → **44,736.9** (+26.3%) [T] | 987 → 980 (-0.7%) | 35,420.6 → **44,736.9** (+26.3%) [T] |
| rule c (random 3) | 545 → 549 (+0.7%) | 39,421.9 → **42,375.4** (+7.5%) [T+R] | 537 → 542 (+0.9%) | 30,020.7 → **34,000.7** (+13.3%) [T+R] |

Top 1 totals, same layout:

| method | all: top 1 tickets | all: top 1 hours | without the 15: top 1 tickets | without the 15: top 1 hours |
|---|---|---|---|---|
| random forest | 679 → **670** (-1.3%) [L] | 41,534.6 → **47,170.8** (+13.6%) [T] | 666 → **657** (-1.4%) [L] | 26,038.8 → **31,675.0** (+21.6%) [T] |
| XGBoost | 660 → **653** (-1.1%) [L] | 36,857.2 → **41,641.7** (+13.0%) [T] | 653 → **646** (-1.1%) [L] | 28,565.6 → **33,350.1** (+16.7%) [T] |
| logistic regression | 502 → **495** (-1.4%) [L] | 30,666.5 → **36,150.9** (+17.9%) [T] | 492 → **485** (-1.4%) [L] | 18,670.3 → **24,154.8** (+29.4%) [T] |
| rule a (training top 3) | 624 → 618 (-1.0%) | 24,246.8 → **30,822.1** (+27.1%) [T] | 624 → 618 (-1.0%) | 24,246.8 → **30,822.1** (+27.1%) [T] |
| rule b (own last 3) | 708 → 702 (-0.8%) | 27,412.5 → **34,446.7** (+25.7%) [T] | 708 → 702 (-0.8%) | 27,412.5 → **34,446.7** (+25.7%) [T] |
| rule c (random 3) | 173 → **182** (+5.2%) [L+R] | 11,609.2 → **13,078.2** (+12.7%) [T+R] | 171 → **180** (+5.3%) [L+R] | 9,188.5 → **10,657.5** (+16.0%) [T+R] |

**The 15 bulk-closed Freezing tickets** (assignment group 'OPS - PS - Learning', opened 14-26 Aug, resolved 6-8 Oct): found 15 Freezing / hanging tickets in the NEW population and 15 in the OLD; all 15 have a saved round 1 row, so the 'without' variant removes 15 scorable tickets in both versions (scorable 1,345 → 1,335 in the all-tickets variant; 1,330 → 1,320 without them). Group, dates and issue select 191 tickets in the whole store, of which 17 are in the population (15 Freezing, 2 other).

**Did they change in the refresh?** No. For all 191 tickets of that group and date pattern, compared between the old raw pulls (data/raw/snow/incidents) and the new store: state unchanged 191 of 191 (all 'Closed'), resolved_at unchanged 191, closed_at unchanged 191, close_code unchanged 191 (Integration 116, Solved 68, Not Solved 7), close notes unchanged 191, last update time unchanged 191. The resolved time in the population is identical for all 17 in the population (17 equal). There is a close_code field; close notes are free text, so only 'unchanged / changed' is counted.

Effect of the 15 on the Freezing / hanging row, NEW: scorable hours 28,971 → 11,101 without them; forest top-3 hours 28,469 → 10,598; total scorable hours 102,310 → 84,440.

## 10. New Orion tables: signal check (no model)

**Design (NEW).** For each of the 8 issues and each Saturday S of W22-W36: cases = registry PCs (in_population) with a P ticket of the issue opened on a day in [S, S+14) and 7+ days with readings in [S-43, S-1]; controls = eligible PCs with no P ticket of any of the 8 issues in [S, S+14), matched on the exact number of days with readings in the same window (same Saturday), 5 per case, drawn without replacement with seed 7 (`match_healthy` of rebuild_orion; the eligible list is sorted first so the draw is reproducible). Features: mean, maximum and trend (least-squares slope per day) over the 43 days S-43 … S-1 (the window ends the day before the Saturday) of every numeric column of every table; a PC-Saturday is one unit (a PC can appear on several Saturdays). Cohen's d = (cases mean - controls mean) / pooled SD among units with a value, only with 30+ units with a value in each group. Only readings dated up to the day before a Saturday of W22-W36 were read (no reading from W37 on). Telemetry was read only for the count of days with readings.

**OLD** = docs/eda/orion item 9 (9_case_control_counts.csv, 9_top5_per_issue.csv, 'readings only') and the coverage report: a different design (29 Saturdays W13-W41, window S-45 … S-3, cases = ticket in (S, S+14], controls matched on hardware model, the old P, the old tables: telemetry and the D3 aggregates, none of the E back-fill tables). So OLD and NEW are not like for like; they are shown side by side as asked, and every difference of more than 1% has the same reason: **D – different design and tables** (plus code P/L for the case counts: fewer Saturdays, the refreshed population).

**Tables used** (numeric columns; the history tables use the number of names changed per PC-day):

| table | numeric columns | source (first file) | PC-Saturdays with a value (of 62,828) |
|---|---|---|---|
| battery | 2 | data/features/addon_tables/backfill_vpn1__battery_daily/*.parquet | 62642 |
| disk health / hygiene | 4 | data/features/addon_tables/backfill_vpn1__hygiene_daily/*.parquet | 62822 |
| performance summary | 6 | data/features/backfill_vpn1_tables/device_performance_daily/*.parquet | 62322 |
| Wi-Fi | 6 | data/features/backfill_vpn2_tables/wireless_daily/*.parquet | 62828 |
| network adapter (D3 aggregate, whole period) | 20 | data/store/fleet/extra/d3_netadapter__netadapter_daily/*.parquet | 62828 |
| network adapter (local tail from 27 Jul) | 5 | data/features/backfill_vpn2_tables/netadapter_daily/*.parquet | 19478 |
| DHCP | 3 | data/features/backfill_vpn2_tables/dhcp_daily/*.parquet | 62828 |
| app crashes | 4 | data/features/backfill_vpn2_tables/crash_daily/*.parquet | 62827 |
| top processes | 16 | data/features/backfill_vpn2_tables/top_process_metric_daily_detail/*.parquet | 62828 |
| app performance (D3 aggregate) | 11 | data/store/fleet/extra/d3_app_perf__app_perf_daily/*.parquet | 62828 |
| driver errors | 10 | data/features/backfill_vpn2_tables/driver_errors_daily/*.parquet | 62825 |
| GPU (D3 aggregate) | 12 | data/store/fleet/extra/d3_gpu_disk__gpu_daily/*.parquet | 62828 |
| performance events | 12 | data/features/backfill_vpn2_tables/perf_event_daily/*.parquet | 62817 |
| system events (D3 aggregate) | 46 | data/store/fleet/extra/d3_system_events__system_events_daily/*.parquet | 62828 |
| driver changes | 1 | data/features/backfill_vpn1_tables/drivers_changes.parquet | 35474 |
| driver changes (local tail) | 1 | data/features/backfill_vpn2_tables/drivers_ext_changes.parquet | 0 |
| app changes | 1 | data/features/backfill_vpn2_tables/apps_changes.parquet | 58987 |

**10a. Cases and controls per issue** (NEW, Saturdays W22-W36; OLD in brackets = W13-W41, matched on model):

| issue | cases NEW (OLD) | controls NEW (OLD) | controls per case | Saturdays with cases NEW (OLD) | cases with no healthy PC of the same day count |
|---|---|---|---|---|---|
| Battery / charger | 152 (275) | 760 (1,375) | 5.00 | 15 (29) | 0 |
| Boot / power | 615 (1,149) | 3,075 (5,745) | 5.00 | 15 (29) | 0 |
| Crash / blue screen / restart | 750 (1,515) | 3,750 (7,575) | 5.00 | 15 (29) | 0 |
| Disk space / storage | 1,056 (2,014) | 5,280 (10,070) | 5.00 | 15 (29) | 0 |
| Driver reinstall | 2,046 (3,295) | 10,230 (16,475) | 5.00 | 15 (29) | 0 |
| Freezing / hanging | 825 (1,765) | 4,125 (8,825) | 5.00 | 15 (29) | 0 |
| Slow / unresponsive | 4,301 (8,048) | 21,505 (40,240) | 5.00 | 15 (29) | 0 |
| Wi-Fi | 1,229 (1,751) | 6,145 (8,755) | 5.00 | 15 (29) | 0 |

**10b. Top processes: clipping and missing values.**

- Cap per column = 99.9th percentile of the PC-days of the training weeks W22-W31 (23,269,218 PC-days, 22,345,989 with a metric_max). Columns that are 0 on more than 99.9% of the PC-days (metric_top1 … top10 except top4/6/7) would be clipped to 0 and lose all signal, and their own positive values are dominated by the impossible ones, so they are clipped at the cap of metric_max (154.3). Mean, max and trend use the clipped values; the median is also reported (an outlier cannot move it).
- PC-days clipped in the training weeks W22-W31 (all PC-days, per column): n_rows 17,157, n_processes 13,363, metric_max 22,332, metric_mean 22,333, metric_sum 22,346, metric_top1 1, metric_top2 1, metric_top3 1, metric_top4 23,114, metric_top5 1, metric_top6 23,175, metric_top7 22,917, metric_top8 1, metric_top9 1, metric_top10 1. About 0.1% of PC-days by construction for the columns with their own cap; the sparse metric_top columns are clipped at the metric_max cap and almost nothing exceeds it (1 PC-day each: the impossible values).
- PC-days inside the check windows (distinct PC-days of the 2,328,989 read for the cases and controls): **11,741 clipped in at least one column (0.50%)**; per column: metric_max 1,772, metric_mean 2,122, metric_sum 1,851, metric_top4 2,896, metric_top6 3,238, metric_top7 2,770, n_rows 156, n_processes 468.
- Missing metric (PC-days with a row but no metric_max): in the whole re-pull **3.90%** (2,609,178 of 66,909,810); in the rebuilt table W15-W36 **3.94%** (1,953,195 of 49,580,110); in the check windows 3.94% (91,713 of 2,328,989). Before the re-pull: 3.95% of PC-days (about 2.6 million) carried the value 99999 for 'no reading' (the faulty pull was deleted in step 10h2, so this is the figure from the earlier check, not recomputed); the repair step turned them into missing. After: 0 sentinel values, the same PC-days are empty (3.90%).
- The constant flag column `sentinel_day` (always 0 now) is not a signal column and is left out; 16 numeric columns remain.

**10c. Top 5 signals per issue (largest |Cohen's d|, NEW), with the OLD top 5 ('readings only').** Share with a value = share of cases / controls with a value for that summary.

| issue | rank | NEW: table: column (summary) | NEW share with value cases / controls | NEW d | OLD: table: column (summary) | OLD d |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 1 | network adapter (local tail from 27 Jul): na_speed_unknown (max) | 34.6% / 34.0% | +0.853 | d3_app_perf__app_perf_daily: app_cpu_rows (max) | +0.238 |
|  | 2 | network adapter (local tail from 27 Jul): na_speed_unknown (mean) | 34.6% / 34.0% | +0.800 | d3_app_perf__app_perf_daily: app_mem_rows (max) | +0.234 |
|  | 3 | app performance (D3 aggregate): app_cpu_rows (max) | 100.0% / 100.0% | +0.758 | d3_perf_category__perf_category_daily: cat_app_crash_status (max) | +0.226 |
|  | 4 | app performance (D3 aggregate): app_mem_rows (max) | 100.0% / 100.0% | +0.735 | d3_netadapter__netadapter_daily: man_cisco (max) | +0.205 |
|  | 5 | app performance (D3 aggregate): app_cpu_rows (mean) | 100.0% / 100.0% | +0.625 | d3_perf_category__perf_category_daily: cat_app_crash_status (mean) | +0.201 |
| Freezing / hanging | 1 | performance events: pe_syscrash (max) | 10.2% / 8.0% | +0.396 | d3_app_perf_by_app__app_perf_by_app_daily: app_cisco_secure_client_cpu (mean) | +0.317 |
|  | 2 | performance events: pe_syscrash (mean) | 10.2% / 8.0% | +0.360 | d3_app_perf_by_app__app_perf_by_app_daily: app_cisco_secure_client_cpu (max) | +0.267 |
|  | 3 | top processes: metric_top7 (max) | 100.0% / 100.0% | +0.310 | d3_perf_extra__perf_extra_daily: max_cpu_queue_length (max) | +0.259 |
|  | 4 | system events (D3 aggregate): system_error (max) | 100.0% / 100.0% | +0.240 | d3_netadapter__netadapter_daily: man_cisco (mean) | +0.257 |
|  | 5 | system events (D3 aggregate): evid_20 (max) | 100.0% / 100.0% | +0.240 | d3_device_extra__device_extra_daily: managed_reboot_days_ago (max) | +0.235 |
| Crash / blue screen / restart | 1 | network adapter (local tail from 27 Jul): na_speed_unknown (max) | 32.8% / 32.0% | +1.099 | d3_perf_category__perf_category_daily: cat_system_crash_status (mean) | +0.417 |
|  | 2 | DHCP: dh_wifi (max) | 100.0% / 100.0% | +0.998 | d3_perf_category__perf_category_daily: cat_system_crash_score (mean) | -0.414 |
|  | 3 | network adapter (local tail from 27 Jul): na_speed_unknown (mean) | 32.8% / 32.0% | +0.981 | d3_perf_category__perf_category_daily: cat_system_crash_status (max) | +0.348 |
|  | 4 | app performance (D3 aggregate): app_cpu_rows (max) | 100.0% / 100.0% | +0.933 | d3_perf_category__perf_category_daily: cat_app_crash_status (max) | +0.287 |
|  | 5 | app performance (D3 aggregate): app_cpu_rows (mean) | 100.0% / 100.0% | +0.931 | d3_device_extra__device_extra_daily: last_reboot_days_ago (max) | -0.274 |
| Boot / power | 1 | network adapter (local tail from 27 Jul): na_speed_unknown (max) | 35.6% / 34.6% | +0.992 | d3_perf_category__perf_category_daily: cat_network_outage_status (max) | +0.284 |
|  | 2 | network adapter (local tail from 27 Jul): na_speed_unknown (mean) | 35.6% / 34.6% | +0.920 | d3_perf_category__perf_category_daily: cat_app_crash_status (max) | +0.255 |
|  | 3 | DHCP: dh_wifi (max) | 100.0% / 100.0% | +0.825 | d3_device_extra__device_extra_daily: last_reboot_days_ago (max) | -0.251 |
|  | 4 | app performance (D3 aggregate): app_cpu_rows (max) | 100.0% / 100.0% | +0.783 | d3_perf_category__perf_category_daily: cat_process_network_latency_status (max) | +0.247 |
|  | 5 | battery: bat_cycles (mean) | 99.7% / 99.6% | -0.775 | d3_device_extra__device_extra_daily: last_reboot_days_ago (mean) | -0.230 |
| Disk space / storage | 1 | top processes: metric_top4 (max) | 100.0% / 100.0% | +1.188 | d3_perf_category__perf_category_daily: cat_disk_capacity_status (max) | +1.221 |
|  | 2 | performance summary: avg_cpu_kernel_utilization (max) | 99.1% / 99.5% | +1.047 | d3_perf_category__perf_category_daily: cat_disk_capacity_status (mean) | +1.026 |
|  | 3 | performance summary: avg_cpu_utilization (max) | 99.1% / 99.5% | +1.046 | d3_perf_category__perf_category_daily: cat_disk_capacity_score (mean) | -1.025 |
|  | 4 | network adapter (D3 aggregate, whole period): man_intel (mean) | 100.0% / 100.0% | +1.037 | d3_perf_category__perf_category_daily: cat_logon_time_status (mean) | +0.929 |
|  | 5 | app changes: n_changed (sum) | 98.4% / 95.9% | +1.008 | telemetry: disk_pct (max) | +0.924 |
| Driver reinstall | 1 | network adapter (local tail from 27 Jul): na_speed_unknown (mean) | 24.2% / 23.6% | +1.100 | d3_device_extra__device_extra_daily: first_seen_days_ago (max) | -0.300 |
|  | 2 | network adapter (local tail from 27 Jul): na_speed_unknown (max) | 24.2% / 23.6% | +1.099 | d3_device_extra__device_extra_daily: first_seen_days_ago (mean) | -0.298 |
|  | 3 | DHCP: dh_wifi (max) | 100.0% / 100.0% | +0.860 | d3_perf_category__perf_category_daily: cat_network_outage_status (max) | +0.291 |
|  | 4 | DHCP: dh_interfaces (max) | 100.0% / 100.0% | +0.755 | telemetry: disk_free (trend) | -0.235 |
|  | 5 | app performance (D3 aggregate): app_cpu_rows (max) | 100.0% / 100.0% | +0.727 | d3_device_extra__device_extra_daily: primary_disk_free_space_gb (trend) | -0.230 |
| Wi-Fi | 1 | battery: bat_cycles (mean) | 100.0% / 99.7% | -1.242 | d3_perf_extra__perf_extra_daily: max_cpu_utilization (max) | +0.395 |
|  | 2 | battery: bat_cycles (max) | 100.0% / 99.7% | -1.144 | d3_perf_extra__perf_extra_daily: max_cpu_kernel_utilization (max) | +0.363 |
|  | 3 | driver errors: de_code_22 (max) | 100.0% / 100.0% | +1.114 | d3_perf_extra__perf_extra_daily: max_cpu_utilization (mean) | +0.363 |
|  | 4 | DHCP: dh_wifi (max) | 100.0% / 100.0% | +1.111 | d3_perf_extra__perf_extra_daily: max_cpu_kernel_utilization (mean) | +0.356 |
|  | 5 | DHCP: dh_wifi (mean) | 100.0% / 100.0% | +1.106 | telemetry: perf_score (mean) | -0.296 |
| Battery / charger | 1 | network adapter (D3 aggregate, whole period): man_cisco (max) | 100.0% / 100.0% | +1.696 | telemetry: event_netlat (max) | +0.716 |
|  | 2 | battery: bat_cycles (max) | 100.0% / 99.9% | -1.451 | telemetry: event_total (max) | +0.688 |
|  | 3 | battery: bat_cycles (mean) | 100.0% / 99.9% | -1.439 | telemetry: event_netlat (mean) | +0.679 |
|  | 4 | GPU (D3 aggregate): sample_count_max (mean) | 95.4% / 98.0% | -1.390 | telemetry: event_total (mean) | +0.660 |
|  | 5 | network adapter (D3 aggregate, whole period): man_cisco (mean) | 100.0% / 100.0% | +1.351 | d3_events__events_daily: ev_process_network_latency (max) | +0.649 |

**10d. Strongest single signal per table** (largest |d| over all issues and columns):

| table | issue | column (summary) | d | share with value cases / controls |
|---|---|---|---|---|
| DHCP | Battery / charger | dh_wifi (mean) | +1.287 | 100.0% / 100.0% |
| GPU (D3 aggregate) | Battery / charger | sample_count_max (mean) | -1.390 | 95.4% / 98.0% |
| Wi-Fi | Slow / unresponsive | wl_signal_min (max) | +0.334 | 4.6% / 3.4% |
| app changes | Disk space / storage | n_changed (sum) | +1.008 | 98.4% / 95.9% |
| app crashes | Disk space / storage | cr_processes (max) | +0.935 | 100.0% / 100.0% |
| app performance (D3 aggregate) | Battery / charger | app_cpu_rows (mean) | +0.961 | 100.0% / 100.0% |
| battery | Battery / charger | bat_cycles (max) | -1.451 | 100.0% / 99.9% |
| disk health / hygiene | Battery / charger | hyg_bad_block_pct (max) | -0.354 | 99.3% / 98.4% |
| driver changes | Driver reinstall | n_changed (days) | +0.551 | 82.2% / 51.9% |
| driver errors | Battery / charger | de_code_22 (max) | +1.235 | 100.0% / 100.0% |
| network adapter (D3 aggregate, whole period) | Battery / charger | man_cisco (max) | +1.696 | 100.0% / 100.0% |
| network adapter (local tail from 27 Jul) | Driver reinstall | na_speed_unknown (mean) | +1.100 | 24.2% / 23.6% |
| performance events | Battery / charger | pe_netlat (max) | +1.151 | 91.4% / 93.3% |
| performance summary | Disk space / storage | avg_cpu_kernel_utilization (max) | +1.047 | 99.1% / 99.5% |
| system events (D3 aggregate) | Wi-Fi | evid_219 (max) | +0.649 | 100.0% / 100.0% |
| top processes | Battery / charger | metric_mean (max) | +1.298 | 93.4% / 96.2% |

**10e. Availability gap per table** = share of case PC-Saturdays with any value in the window minus the same for the matched controls (points), pooled over the 8 issues; the largest gap of a single issue; the largest gap of a single Saturday (pooled over issues); number of Saturdays over 2 points; OLD largest gap for comparison. A gap over 2 points in any of the three is flagged: the table is then not neutral and cannot be used as an input without matching.

| table | cases with a value | controls with a value | gap pooled | largest gap, one issue | largest gap, one Saturday | Saturdays over 2 pts (of 15) | OLD largest gap | flag |
|---|---|---|---|---|---|---|---|---|
| DHCP | 100.00% | 100.00% | +0.00 | +0.00 | +0.00 | 0 | 0.02 (coverage report, all 8 issues pooled, 50 controls/case) |  |
| GPU (D3 aggregate) | 100.00% | 100.00% | +0.00 | +0.00 | +0.00 | 0 | 14.12 (EDA item 8, A minus C, all W13-W41) |  |
| Wi-Fi | 100.00% | 100.00% | +0.00 | +0.00 | +0.00 | 0 | 0.00 (coverage report, all 8 issues pooled, 50 controls/case) |  |
| app changes | 96.70% | 93.14% | +3.56 | +6.17 | +4.94 | 15 | 1.81 (coverage report, all 8 issues pooled, 50 controls/case) | **FLAG over 2 points** |
| app crashes | 100.00% | 100.00% | +0.00 | +0.00 | +0.02 | 0 | 0.02 (coverage report, all 8 issues pooled, 50 controls/case) |  |
| app performance (D3 aggregate) | 100.00% | 100.00% | +0.00 | +0.00 | +0.00 | 0 | 14.40 (EDA item 8, A minus C, all W13-W41) |  |
| battery | 99.69% | 99.70% | -0.01 | +0.43 | +0.96 | 0 | 2.39 (coverage report, all 8 issues pooled, 50 controls/case) |  |
| disk health / hygiene | 100.00% | 99.99% | +0.01 | +0.02 | +0.08 | 0 | 2.37 (coverage report, all 8 issues pooled, 50 controls/case) |  |
| driver changes | 78.45% | 52.60% | +25.85 | +30.28 | +29.92 | 15 | 2.37 (coverage report, all 8 issues pooled, 50 controls/case) | **FLAG over 2 points** |
| driver changes (local tail) | 0.00% | 0.00% | +0.00 | +0.00 | +0.00 | 0 | – |  |
| driver errors | 100.00% | 99.99% | +0.01 | +0.02 | +0.03 | 0 | 0.02 (coverage report, all 8 issues pooled, 50 controls/case) |  |
| network adapter (D3 aggregate, whole period) | 100.00% | 100.00% | +0.00 | +0.00 | +0.00 | 0 | 14.39 (EDA item 8, A minus C, all W13-W41) |  |
| network adapter (local tail from 27 Jul) | 31.00% | 30.44% | +0.56 | +1.01 | +3.19 | 3 | 4.09 (coverage report, all 8 issues pooled, 50 controls/case) | **FLAG over 2 points** |
| performance events | 100.00% | 99.98% | +0.02 | +0.13 | +0.07 | 0 | 0.07 (coverage report, all 8 issues pooled, 50 controls/case) |  |
| performance summary | 98.83% | 99.21% | -0.38 | -0.77 | -2.58 | 1 | 2.39 (coverage report, all 8 issues pooled, 50 controls/case) | **FLAG over 2 points** |
| system events (D3 aggregate) | 100.00% | 100.00% | +0.00 | +0.00 | +0.00 | 0 | 14.33 (EDA item 8, A minus C, all W13-W41) |  |
| top processes | 100.00% | 100.00% | +0.00 | +0.00 | +0.00 | 0 | 0.01 (coverage report, all 8 issues pooled, 50 controls/case) |  |

Flagged tables: app changes, driver changes, network adapter (local tail from 27 Jul), performance summary. The two history tables record only the days on which something changed, so 'a value' there means 'at least one change in the window'; their gap is signal (issue PCs get more driver and app changes), not missing data. 'driver changes (local tail)' covers 22-27 Oct only and has no value in any W22-W36 window. The OLD gaps of the D3 tables (14 points) come from EDA item 8, which compared PCs with a ticket against PCs without one **without matching on the number of days with readings**; matched, they are 0.00 for every D3 table, so the old gap was the days-with-readings difference, not missing data. The 'network adapter (local tail from 27 Jul)' table only exists from W31, so its values (and its strong `na_speed_unknown` signal in 10c) come from the Saturdays W31-W36 only; read that signal with its 31-35% share with a value in mind.

Availability gap by issue (points):

| table | Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|---|
| DHCP | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| GPU (D3 aggregate) | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Wi-Fi | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| app changes | +3.12 | +1.70 | +3.36 | +3.77 | +2.46 | +6.17 | +3.84 | -3.29 |
| app crashes | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| app performance (D3 aggregate) | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| battery | -0.02 | -0.10 | +0.43 | +0.10 | -0.27 | -0.19 | +0.26 | +0.13 |
| disk health / hygiene | +0.02 | +0.00 | +0.00 | +0.00 | +0.00 | +0.01 | +0.00 | +0.00 |
| driver changes | +26.84 | +7.15 | +29.89 | +24.52 | +23.48 | +30.28 | +27.39 | +29.34 |
| driver changes (local tail) | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| driver errors | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.02 | +0.00 | +0.00 |
| network adapter (D3 aggregate, whole period) | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| network adapter (local tail from 27 Jul) | +0.60 | +0.63 | +0.80 | +1.01 | +0.38 | +0.61 | +0.10 | +0.26 |
| performance events | +0.01 | +0.02 | +0.00 | +0.03 | +0.00 | +0.02 | +0.08 | +0.13 |
| performance summary | -0.40 | -0.44 | -0.77 | -0.46 | -0.49 | -0.37 | +0.05 | +0.26 |
| system events (D3 aggregate) | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| top processes | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |

## 11. Source files used

| what | path |
|---|---|
| Tickets (NEW) | data/store/tickets_refresh_vpn1/2026-W05.parquet … 2026-W44.parquet (40 files), ticket_links.parquet, _build.json |
| Population NEW / counts | results/issue_b_refresh/population/P.parquet, population_counts.json |
| Population OLD (read only) | results/issue_b/population/P.parquet, population_counts.csv |
| Registry, days with readings | data/store/fleet/pcs.parquet; data/store/fleet/telemetry/2026-W*.parquet (distinct days per PC only; for the blocks test and live nothing else; for item 10 only W15-W36) |
| Saved round 1 rows and predictions (validation only) | results/issue_b/frame/rows_validation.parquet, rows_train.parquet (training rates); results/issue_b/rows.parquet, results/issue_b/predictions/ (stored jobs); reports/issue_b/settings_ranked_with_reference_rules.csv |
| Issue rules | docs/eda/issues/scripts/issue_rules.py (unchanged); configs/contests/issue_b.yaml (8 target and 7 left-out issues) |
| OLD numbers | docs/eda/issues/T1_funnel.csv, T1b_funnel_by_week.csv, T2_issue_table.csv, T2f_overlap_summary.csv; docs/eda/linked/T1_rules.csv, T1c_ticket_links_rule_counts.csv; docs/eda/linked_times/T0, T2, T4, T5, T8; docs/build_log/ISSUE_B_REPORT_TABLES.csv, ISSUE_B_TIME_BANDS.csv (OLD), ISSUE_B_REPORT_TABLES_refresh.csv (check), TICKET_REFRESH_COMPARE.csv, ORION_BACKFILL_COVERAGE.csv; docs/eda/orion/9_case_control_counts.csv, 9_top5_per_issue.csv, 8_availability_A_minus_C_tables.csv |
| Old raw ticket pulls (item 9 and the 66 tickets) | data/raw/snow/incidents/2026-W32 … 2026-W43/*.jsonl.gz |
| Top-process re-pull | data/raw/orion/backfill_vpn2/top_process_metric_daily_detail/2026-04-11.csv.gz … (200 day files); rebuilt: data/features/backfill_vpn2_tables/top_process_metric_daily_detail/2026-W15.parquet … W44.parquet |
| Item 10: battery | data/features/addon_tables/backfill_vpn1__battery_daily/*.parquet, data/features/addon_tables/orion_raw__battery_daily/*.parquet |
| Item 10: disk health / hygiene | data/features/addon_tables/backfill_vpn1__hygiene_daily/*.parquet, data/features/addon_tables/orion_raw__hygiene_daily/*.parquet |
| Item 10: performance summary | data/features/backfill_vpn1_tables/device_performance_daily/*.parquet, data/features/backfill_vpn2_tables/device_performance_daily/*.parquet |
| Item 10: Wi-Fi | data/features/backfill_vpn2_tables/wireless_daily/*.parquet |
| Item 10: network adapter (D3 aggregate, whole period) | data/store/fleet/extra/d3_netadapter__netadapter_daily/*.parquet |
| Item 10: network adapter (local tail from 27 Jul) | data/features/backfill_vpn2_tables/netadapter_daily/*.parquet |
| Item 10: DHCP | data/features/backfill_vpn2_tables/dhcp_daily/*.parquet |
| Item 10: app crashes | data/features/backfill_vpn2_tables/crash_daily/*.parquet |
| Item 10: top processes | data/features/backfill_vpn2_tables/top_process_metric_daily_detail/*.parquet |
| Item 10: app performance (D3 aggregate) | data/store/fleet/extra/d3_app_perf__app_perf_daily/*.parquet |
| Item 10: driver errors | data/features/backfill_vpn2_tables/driver_errors_daily/*.parquet |
| Item 10: GPU (D3 aggregate) | data/store/fleet/extra/d3_gpu_disk__gpu_daily/*.parquet |
| Item 10: performance events | data/features/backfill_vpn2_tables/perf_event_daily/*.parquet |
| Item 10: system events (D3 aggregate) | data/store/fleet/extra/d3_system_events__system_events_daily/*.parquet |
| Item 10: driver changes | data/features/backfill_vpn1_tables/drivers_changes.parquet |
| Item 10: driver changes (local tail) | data/features/backfill_vpn2_tables/drivers_ext_changes.parquet |
| Item 10: app changes | data/features/backfill_vpn2_tables/apps_changes.parquet |

Scripts (new): docs/build_log/scripts/recount_a_count_99999.py, recount_1_rules.py, recount_2_items1to8.py, recount_3_validation.py, recount_4_signal.py, recount_5_compare.py, recount_6_decompose.py, recount_7_linkfields.py, recount_8_report.py. Intermediate files with salted keys are in the session scratch folder, not in docs/.

