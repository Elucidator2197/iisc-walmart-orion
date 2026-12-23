# direct_mix_v1: mixing Saturday and daily alerts in the direct architecture (build log)

Written 31 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file, in `reports/direct_mix_v1/` or in the run index. Test weeks W37-W41 and live weeks W42-W43 were never scored and no reading dated after 6 Sep 2026 was opened; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls; one heavy process at a time; free disk never under 30.8 GB (floor 22 GB for this run, 20 GB in the step rules).

Companions: `DIRECT_DAILY_V1.md` (step 17, whose trained models are used and not changed), `reports/direct_mix_v1/*.csv` (every table), `reports/direct_mix_v1/tables.md` (all tables, copied at the end of this file), `configs/contests/direct_mix_v1.yaml`, `configs/experiments/direct_mix_v1_M{1,2,3}.yaml`, `results/runs/index.csv` (3 new rows), `results/direct_mix_v1/recommended/` (validation scores of the recommended setup), code in `src/ew/direct_mix/`.

## 1. Answer in short

At the same total number of alerts (14,460 at 1%, 72,305 at 5% of the scorable PCs of the five validation Saturdays; every mix raised exactly that many), **no mix catches more tickets than weekly A4 with an interval above zero.**
- 1%: weekly A4 210 (177-244) of 1,127 tickets; M1 203 (-7, -24 to +11); M2 204 (-6, -19 to +6); M3 201 (-9, -21 to +1). The best daily setup of step 17 at 1% (A4, 7-day) catches 207 (-3, -22 to +15 against weekly).
- 5%: weekly A4 338 (297-380); M1 346 (+8, -15 to +30); M2 340 (+2, -17 to +21); M3 334 (-4, -17 to +8). The best daily setup of step 17 at 5% (A4 + recent-change inputs, soonest of 1/3/7) catches 358 (+20, -5 to +43 against weekly).
- Against the best daily setup no mix is higher either; M3 at 5% is lower (-24, -47 to -1).
- By issue the mixes keep part of what each cadence does best, but not all of it: at 1% M1 gets Slow / unresponsive +13 (+1 to +25) against weekly, Driver reinstall -15 (-26 to -5); M2 at 5% gets Slow +22 (+9 to +35), Driver -21 (-33 to -10); the two nearly cancel again. Only M3 at 5% keeps Driver reinstall close to weekly (40 against 47, -7, -14 to -1) and it loses the Slow gain (203 against 200).
- Hours: M1 and M2 move hours by amounts that are small against their intervals (all intervals contain zero except M3 at 1%: -780, -2,033 to -26).
- Warning (Table 2): the median is 3 days for every setup. M3 warns as early as weekly on average and M1 and M2 sit between weekly and daily: at 1% weekly 3.25, M3 3.35, M2 3.14, M1 2.87, daily 2.79; at 5% weekly 3.43, M3 3.41, M2 2.94, M1 2.95, daily 2.72. Tickets caught on the same day as the alert: weekly 11 (5%) at 1%, M3 16, M2 25, M1 45, daily 41.
**Recommendation: keep the weekly Saturday list (A4, fleet list, 7-day horizon, calibration on the last four training weeks) as the alert setup for the next steps.** Section 6.

## 2. What was done

The step-17 models are not changed. The daily 7-day A4 models (family A4_base) and the weekly Saturday A4 models are those of `results/direct_daily_v1/models/`; their validation scores for the 35 days of 3 Aug - 6 Sep were regenerated (the score store of step 17 had been deleted), together with the A4 + recent-change family (needed for the "best daily setup of step 17" at 5%). Check: the weekly Saturday scores regenerated here equal the file saved by step 17 to the last digit (largest difference 0.0), and the step-17 alert simulator run on them gives the step-17 totals again (weekly A4 210 and 338, daily A4 7-day 207 and 348, A4 + recent-change soonest 204 and 358).

**Choices on training weeks only.** The choice weeks are W28-W31 (6 Jul - 2 Aug, four Monday-to-Sunday blocks, Saturdays 11, 18, 25 Jul and 1 Aug). Every PC-day of those weeks was scored out of fold: weeks 28-29 by the models of fold oof4 (fitted without weeks 28-29), weeks 30-31 by those of fold oof5, for the daily 7-day A4 models and the weekly Saturday A4 models. The fold models of step 17 were not kept, so the 16 daily and 16 weekly fits were repeated with the same code, rows, setting and seed; they reproduce step 17 exactly (daily: largest difference to the saved out-of-fold predictions 0.0; weekly: the isotonic functions of the last four training weeks differ from the saved ones by 0.0). Calibration is the step-17 one (isotonic fitted on the out-of-fold scores of W28-W31). The choice weeks have 297,259 scorable PCs, 8.1 million PC-days, and 1,074 tickets of the 8 issues opened 12 Jul - 2 Aug (58,628 hours) whose PC is scorable on the ticket's Saturday (the same construction as 9 Aug - 6 Sep in step 17, with the daily scorable rule instead of the frame rows, because the frame rows of the training block are a sample). The validation weeks were scored once for each mix.

**Alert rules** (as step 17): an alert is a (PC, issue, day), open for 7 days, a PC with an open alert is not a candidate again (fleet list: one issue per PC), a PC is never offered an issue it has a ticket open for, budget = 1% or 5% of the PCs scorable on the Saturday of the Monday-to-Sunday block, ties go to the PC with the lower position in the universe, a ticket is caught when an alert of the same PC and one of its issues is open the day it is opened, hours = resolved minus opened, no cap, intervals from 1,000 resamples of PCs paired for differences.

**The three mixes (and how the brief was read):**
- **M1 per-issue cadence.** For each issue and each budget, the cadence (Saturday with the weekly scores, or daily with the daily 7-day scores) that caught more of that issue's tickets in the choice weeks (ties: Saturday). Budget share of an issue = its share of the alerts of the weekly fleet list in the choice weeks; quotas per block by largest remainder. A Saturday issue spends its quota on Saturday; a daily issue spreads it over Monday to Sunday. Within a day the issues are served in the order of their quota and a PC alerted for one issue is not offered to the next. The cadence picked for an issue with a zero share changes nothing.
- **M2 Saturday + daily top-up.** The Saturday list (weekly scores, fleet list) uses X% of the block budget, X in {60, 70, 80, 90}; the rest is spent Monday to Friday of the same block, evenly (cumulative rounding over 5 days), on the highest daily scores (best issue per PC) of PCs not already alerted. The days Monday to Friday of a block follow the Saturday of the block before, so the PCs of that Saturday list are still open and left out; the Saturday list of the block leaves out PCs the top-up has already alerted. This reading keeps the total and the timing of every block inside the scored days (a top-up after the Saturday would fall outside 6 Sep in the last block).
- **M3 Saturday + daily jumps.** As M2, but the Monday-to-Friday alerts go to the PCs with the largest rise of the daily score of an issue over the Saturday (weekly) score of the same issue on the Saturday before; the issue with the largest rise is the alert issue. The first block has no Saturday before it in the scored days (the scored days start on a Monday and the Saturday before is a training day whose models have seen it): its top-up is chosen as in M2 (in both the choice weeks and the validation weeks).
- Sanity controls on the choice weeks only (not candidates): M1 with every issue on Saturday (167 at 1%, 280 at 5%) and every issue daily (171, 302) show what the quota structure alone does.

## 3. Choices made on the training weeks

| choice | 1% of the PCs | 5% of the PCs |
|---|---|---|
| M1 cadence | daily for Slow, Freezing, Crash, Boot, Disk, Battery; Saturday for Driver reinstall, Wi-Fi | daily for Slow, Crash, Boot, Wi-Fi, Battery; Saturday for Freezing, Disk, Driver reinstall |
| M1 budget shares | Slow 60.0%, Freezing 0.4%, Disk 27.1%, Driver 12.5%, others 0 | Slow 62.6%, Freezing 0.4%, Boot 1.0%, Disk 14.9%, Driver 20.3%, Wi-Fi 0.1%, Battery 0.6%, Crash 0 |
| M2 X (tickets caught on W28-W31 at X = 60 / 70 / 80 / 90) | 60 (181 / 178 / 177 / 174) | 60 (295 / 290 / 288 / 294) |
| M3 X | 80 (170 / 168 / 172 / 170) | 90 (278 / 268 / 280 / 287) |

On the choice weeks weekly A4 caught 178 (1%) and 296 (5%), daily A4 7-day 182 and 299. Every difference between setups in that table is within a few tickets: the choices are a ranking of nearly equal setups on four weeks and 1,074 tickets, not a finding. The full choice-week tables are at the top of the tables below.

## 4. Caveats

- Six mix runs were scored on validation (three mixes, two budgets) against two baselines; with an interval-above-zero rule a single lucky run would have counted, and none did.
- The choice weeks are four weeks (1,074 tickets); the cadence of an issue is decided by differences of 1 to 14 tickets. X is decided by differences of 1 to 10 tickets.
- The calibration of the choice-week scores is fitted on the same out-of-fold scores (it is the step-17 calibration), which is the usual out-of-fold practice but makes the choice-week calibration slightly optimistic.
- M3 compares a daily-model score with a weekly-model score; the two models are calibrated separately, so a "rise" includes the difference between the models. A rise of the daily model against its own Saturday score was not run (a second variant would have needed a second validation run).
- The last Saturday's tickets (5-6 Sep) and the first block's top-up are edge cases shared with step 17.
- Disclosure: the project's key function reads its salt when a ticket id or a PC name is matched (the bulk-closed lookup of the validation world); I did not open, list, count or copy anything in `.secrets/` myself. One recursive text search of the project root that I started while looking for the registration points was refused by the permission layer before it ran and I repeated the search on named folders only. The index `results/runs/index.csv` received 3 rows in one append (63 lines before and unchanged, 66 after); its parquet copy `index.parquet` was not touched, so `ew.direct.registry.read_index()` does not see the new rows until the parquet is rebuilt from the CSV.
- Registration: the contest was added to `configs/project.yaml`, `configs/studies.yaml`, `src/ew/rounds/plan.py`, `src/ew/orchestrate/{plan,steps}.py` and `src/ew/predictor/contests.py` (one name each; originals in `_archive/registration_2026-10-31_before_direct_mix_v1/`). The parameter-document builders under `docs/parameters/` were not changed.

## 5. Time and disk

Compute about 54 min: fold models 5.7 min (16 daily fits 1.2 min, weekly training inputs 2.8 min, 16 weekly fits 1.6 min), scoring of the 28 choice days 19.5 min (10 chunks of about 115 s), choices 11 s, scoring of the 35 validation days 28.5 min (11 chunks of about 160 s, two daily families and the weekly set), validation tables 31 s. Disk: score store 1.9 GB, choice-week scores and spill files about 0.5 GB, all deleted with the temp files (freed 2.42 GB); kept: fold models and choices 7 MB, recommended scores 16 MB. Free disk at the end 33.2 GB (python, decimal GB; `df` 30 GiB).

## 6. Recommendation

**Keep the weekly Saturday list: A4 inputs, fleet list (one issue per PC), 7-day horizon, calibration on the last four training weeks, 1% / 5% of the scorable PCs per week.** The rule fixed before the run was to keep weekly unless a mix gains with an interval above zero at 1% or 5%. No mix does: the lower ends of the six intervals for tickets against weekly run from -24 to -15 (the best is M1 at 5%: +8, -15 to +30). The mixes move the mean days of warning between weekly and daily and move catches between Slow / unresponsive and Driver reinstall, at no net gain in tickets or hours. The validation scores of the recommended setup (the weekly Saturday scores, equal to those of step 17) are in `results/direct_mix_v1/recommended/`. If a later step needs fewer tickets caught on the same day as the alert (no warning), M3 is the mix closest to weekly in that respect (same day 16 against 11 at 1%); it does not catch more.


## 7. Tables (copied from reports/direct_mix_v1/tables.md)

## Choices made on the training weeks W28-W31

### M1: cadence and budget share per issue (choice weeks W28-W31, out of fold)

| budget | issue | tickets | caught by the weekly list | caught by the daily list | cadence picked | alerts of the weekly list | budget share |
|---|---|---|---|---|---|---|---|
| 1% | Slow / unresponsive | 501 | 110 | 112 | daily | 6,939 | 60.0% |
| 1% | Freezing / hanging | 32 | 0 | 1 | daily | 46 | 0.4% |
| 1% | Crash / blue screen / restart | 55 | 0 | 2 | daily | 0 | 0.0% |
| 1% | Boot / power | 74 | 0 | 2 | daily | 0 | 0.0% |
| 1% | Disk space / storage | 107 | 49 | 52 | daily | 3,135 | 27.1% |
| 1% | Driver reinstall | 251 | 19 | 11 | Saturday | 1,443 | 12.5% |
| 1% | Wi-Fi | 35 | 0 | 0 | Saturday | 0 | 0.0% |
| 1% | Battery / charger | 19 | 0 | 2 | daily | 0 | 0.0% |
| 5% | Slow / unresponsive | 501 | 187 | 189 | daily | 36,178 | 62.6% |
| 5% | Freezing / hanging | 32 | 0 | 0 | Saturday | 259 | 0.4% |
| 5% | Crash / blue screen / restart | 55 | 0 | 2 | daily | 0 | 0.0% |
| 5% | Boot / power | 74 | 1 | 10 | daily | 573 | 1.0% |
| 5% | Disk space / storage | 107 | 66 | 66 | Saturday | 8,627 | 14.9% |
| 5% | Driver reinstall | 251 | 41 | 28 | Saturday | 11,760 | 20.3% |
| 5% | Wi-Fi | 35 | 0 | 1 | daily | 62 | 0.1% |
| 5% | Battery / charger | 19 | 1 | 3 | daily | 351 | 0.6% |

### All setups on the choice weeks (out of fold)

| setup | budget | alerts | tickets caught | hours caught | chosen |
|---|---|---|---|---|---|
| weekly|1 | 1% | 11,563 | 178 | 2,696 |  |
| weekly|5 | 5% | 57,810 | 296 | 10,889 |  |
| daily|1 | 1% | 11,563 | 182 | 4,695 |  |
| daily|5 | 5% | 57,810 | 299 | 11,873 |  |
| m1|1 | 1% | 11,563 | 170 | 3,996 |  |
| m1_allSaturday|1 | 1% | 11,563 | 167 | 2,500 |  |
| m1_allDaily|1 | 1% | 11,563 | 171 | 4,681 |  |
| m2|1|60 | 1% | 11,563 | 181 | 3,641 | yes |
| m3|1|60 | 1% | 11,563 | 170 | 3,693 |  |
| m2|1|70 | 1% | 11,563 | 178 | 3,624 |  |
| m3|1|70 | 1% | 11,563 | 168 | 3,560 |  |
| m2|1|80 | 1% | 11,563 | 177 | 3,716 |  |
| m3|1|80 | 1% | 11,563 | 172 | 3,789 | yes |
| m2|1|90 | 1% | 11,563 | 174 | 3,311 |  |
| m3|1|90 | 1% | 11,563 | 170 | 3,291 |  |
| m1|5 | 5% | 57,810 | 298 | 11,393 |  |
| m1_allSaturday|5 | 5% | 57,810 | 280 | 9,951 |  |
| m1_allDaily|5 | 5% | 57,810 | 302 | 10,980 |  |
| m2|5|60 | 5% | 57,810 | 295 | 13,527 | yes |
| m3|5|60 | 5% | 57,810 | 278 | 10,205 |  |
| m2|5|70 | 5% | 57,810 | 290 | 11,618 |  |
| m3|5|70 | 5% | 57,810 | 268 | 10,523 |  |
| m2|5|80 | 5% | 57,810 | 288 | 11,434 |  |
| m3|5|80 | 5% | 57,810 | 280 | 10,732 |  |
| m2|5|90 | 5% | 57,810 | 294 | 10,936 |  |
| m3|5|90 | 5% | 57,810 | 287 | 10,702 | yes |

## Table 1, totals, 1% of the scorable PCs per week (validation W32-W36, 1,127 tickets)

| setup | alerts | tickets caught | share of tickets | hours caught | caught per 1,000 alerts | change in tickets vs weekly A4 | change in hours vs weekly A4 | change in tickets vs best daily | change in hours vs best daily |
|---|---|---|---|---|---|---|---|---|---|
| weekly A4 (step 17) | 14,460 | 210 (177-244) | 18.6% | 4,296 (2,568-6,489) | 14.5 |  |  | +3 (-15 to +22) | +244 (-150 to +738) |
| best daily of step 17: A4, 7-day | 14,460 | 207 (174-239) | 18.4% | 4,051 (2,323-6,232) | 14.3 | -3 (-22 to +15) | -244 (-738 to +150) |  |  |
| M1 per-issue cadence (Slow:D, Freez:D, Crash:D, Boot:D, Disk:D, Driver:S, Wi-Fi:S, Batt:D) | 14,460 | 203 (170-236) | 18.0% | 3,985 (2,239-6,147) | 14.0 | -7 (-24 to +11) | -310 (-800 to +90) | -4 (-15 to +6) | -66 (-160 to -2) |
| M2 Saturday 60% + daily top-up | 14,460 | 204 (172-237) | 18.1% | 4,064 (2,344-6,289) | 14.1 | -6 (-19 to +6) | -231 (-676 to +79) | -3 (-18 to +12) | +13 (-336 to +376) |
| M3 Saturday 80% + daily jumps | 14,460 | 201 (169-233) | 17.8% | 3,516 (2,129-5,261) | 13.9 | -9 (-21 to +1) | -780 (-2,033 to -26) | -6 (-23 to +11) | -536 (-1,773 to +225) |

## Table 1, totals, 5% of the scorable PCs per week (validation W32-W36, 1,127 tickets)

| setup | alerts | tickets caught | share of tickets | hours caught | caught per 1,000 alerts | change in tickets vs weekly A4 | change in hours vs weekly A4 | change in tickets vs best daily | change in hours vs best daily |
|---|---|---|---|---|---|---|---|---|---|
| weekly A4 (step 17) | 72,305 | 338 (297-380) | 30.0% | 11,568 (7,947-16,072) | 4.7 |  |  | -20 (-43 to +5) | -595 (-3,551 to +2,979) |
| daily A4, 7-day (step 17) | 72,305 | 348 (307-392) | 30.9% | 11,339 (8,236-14,971) | 4.8 | +10 (-14 to +35) | -229 (-3,027 to +1,614) | -10 (-27 to +7) | -824 (-3,374 to +1,756) |
| best daily of step 17: A4 + recent-change, soonest of 1/3/7 | 72,305 | 358 (316-403) | 31.8% | 12,163 (8,769-16,226) | 5.0 | +20 (-5 to +43) | +595 (-2,979 to +3,551) |  |  |
| M1 per-issue cadence (Slow:D, Freez:S, Crash:D, Boot:D, Disk:S, Driver:S, Wi-Fi:D, Batt:D) | 72,305 | 346 (305-392) | 30.7% | 11,755 (8,371-15,788) | 4.8 | +8 (-15 to +30) | +187 (-2,872 to +2,515) | -12 (-30 to +6) | -408 (-2,561 to +1,878) |
| M2 Saturday 60% + daily top-up | 72,305 | 340 (299-379) | 30.2% | 11,148 (7,888-15,288) | 4.7 | +2 (-17 to +21) | -421 (-2,330 to +595) | -18 (-36 to +1) | -1,016 (-3,732 to +2,042) |
| M3 Saturday 90% + daily jumps | 72,305 | 334 (296-373) | 29.6% | 11,682 (8,058-16,219) | 4.6 | -4 (-17 to +8) | +114 (-153 to +444) | -24 (-47 to -1) | -481 (-3,400 to +3,116) |

## Table 1 per issue, 1% of the scorable PCs per week

**weekly A4 (step 17)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 210 (177-244) |  | +3 (-15 to +22) | 4,296 |  | 14,460 | 14.5 |
| Slow / unresponsive | 505 | 112 (90-135) |  | -20 (-33 to -8) | 1,971 |  | 7,724 | 14.5 |
| Freezing / hanging | 90 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 55 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 0 | n/a |
| Boot / power | 73 | 0 (0-0) |  | -1 (-3 to +0) | 0 |  | 0 | n/a |
| Disk space / storage | 143 | 66 (48-86) |  | +0 (-6 to +6) | 2,312 |  | 4,618 | 14.3 |
| Driver reinstall | 190 | 32 (20-45) |  | +24 (+12 to +37) | 13 |  | 2,063 | 15.5 |
| Wi-Fi | 45 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 0 | n/a |

**best daily of step 17: A4, 7-day**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 207 (174-239) | -3 (-22 to +15) |  | 4,051 | -244 (-738 to +150) | 14,460 | 14.3 |
| Slow / unresponsive | 505 | 132 (106-159) | +20 (+8 to +33) |  | 1,845 | -125 (-562 to +207) | 8,544 | 15.4 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 222 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 209 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) |  | 0 | +0 (+0 to +0) | 448 | 2.2 |
| Disk space / storage | 143 | 66 (49-85) | +0 (-6 to +6) |  | 2,203 | -109 (-356 to +58) | 4,172 | 15.8 |
| Driver reinstall | 190 | 8 (3-15) | -24 (-37 to -12) |  | 3 | -10 (-15 to -5) | 670 | 11.9 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 195 | 0.0 |

**M1 per-issue cadence (Slow:D, Freez:D, Crash:D, Boot:D, Disk:D, Driver:S, Wi-Fi:S, Batt:D)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 203 (170-236) | -7 (-24 to +11) | -4 (-15 to +6) | 3,985 | -310 (-800 to +90) | 14,460 | 14.0 |
| Slow / unresponsive | 505 | 125 (99-152) | +13 (+1 to +25) | -7 (-14 to -1) | 1,813 | -158 (-615 to +164) | 8,677 | 14.4 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 57 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Boot / power | 73 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Disk space / storage | 143 | 61 (44-80) | -5 (-12 to +2) | -5 (-9 to -1) | 2,166 | -147 (-392 to +35) | 3,921 | 15.6 |
| Driver reinstall | 190 | 17 (9-25) | -15 (-26 to -5) | +9 (+2 to +16) | 7 | -6 (-11 to -2) | 1,805 | 9.4 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |

**M2 Saturday 60% + daily top-up**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 204 (172-237) | -6 (-19 to +6) | -3 (-18 to +12) | 4,064 | -231 (-676 to +79) | 14,460 | 14.1 |
| Slow / unresponsive | 505 | 116 (92-141) | +4 (-5 to +13) | -16 (-27 to -6) | 1,721 | -249 (-674 to +56) | 7,138 | 16.3 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 209 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 139 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 393 | 2.5 |
| Disk space / storage | 143 | 66 (49-86) | +0 (-3 to +3) | +0 (-6 to +5) | 2,335 | +23 (-6 to +75) | 4,702 | 14.0 |
| Driver reinstall | 190 | 21 (12-31) | -11 (-20 to -4) | +13 (+4 to +23) | 8 | -5 (-9 to -2) | 1,742 | 12.1 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 137 | 0.0 |

**M3 Saturday 80% + daily jumps**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 201 (169-233) | -9 (-21 to +1) | -6 (-23 to +11) | 3,516 | -780 (-2,033 to -26) | 14,460 | 13.9 |
| Slow / unresponsive | 505 | 105 (82-129) | -7 (-16 to +1) | -27 (-40 to -14) | 1,186 | -785 (-2,033 to -22) | 6,915 | 15.2 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 211 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 154 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 369 | 2.7 |
| Disk space / storage | 143 | 67 (50-86) | +1 (-2 to +5) | +1 (-5 to +6) | 2,320 | +8 (-61 to +75) | 4,708 | 14.2 |
| Driver reinstall | 190 | 28 (17-40) | -4 (-10 to +0) | +20 (+9 to +32) | 10 | -3 (-6 to +0) | 1,962 | 14.3 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 141 | 0.0 |

## Table 1 per issue, 5% of the scorable PCs per week

**weekly A4 (step 17)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 338 (297-380) |  | -20 (-43 to +5) | 11,568 |  | 72,305 | 4.7 |
| Slow / unresponsive | 505 | 200 (171-234) |  | -41 (-58 to -23) | 6,947 |  | 42,413 | 4.7 |
| Freezing / hanging | 90 | 0 (0-0) |  | -1 (-3 to +0) | 0 |  | 367 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) |  | -1 (-3 to +0) | 0 |  | 0 | n/a |
| Boot / power | 73 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 1,129 | 0.0 |
| Disk space / storage | 143 | 91 (71-114) |  | +1 (-4 to +7) | 3,735 |  | 14,679 | 6.2 |
| Driver reinstall | 190 | 47 (33-64) |  | +22 (+8 to +37) | 886 |  | 12,819 | 3.7 |
| Wi-Fi | 45 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 10 | 0.0 |
| Battery / charger | 19 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 888 | 0.0 |

**daily A4, 7-day (step 17)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 348 (307-392) | +10 (-14 to +35) | -10 (-27 to +7) | 11,339 | -229 (-3,027 to +1,614) | 72,305 | 4.8 |
| Slow / unresponsive | 505 | 232 (199-268) | +32 (+12 to +50) | -9 (-21 to +3) | 6,550 | -397 (-3,142 to +1,336) | 43,899 | 5.3 |
| Freezing / hanging | 90 | 2 (0-5) | +2 (+0 to +5) | +1 (+0 to +3) | 80 | +80 (+0 to +225) | 1,363 | 1.5 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 267 | 0.0 |
| Boot / power | 73 | 7 (2-13) | +7 (+2 to +13) | +7 (+2 to +13) | 276 | +276 (+0 to +700) | 8,458 | 0.8 |
| Disk space / storage | 143 | 88 (68-110) | -3 (-8 to +2) | -2 (-7 to +2) | 3,738 | +2 (-275 to +298) | 12,628 | 7.0 |
| Driver reinstall | 190 | 17 (8-27) | -30 (-44 to -16) | -8 (-17 to +2) | 694 | -192 (-551 to -8) | 4,249 | 4.0 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 153 | 0.0 |
| Battery / charger | 19 | 2 (0-5) | +2 (+0 to +5) | +2 (+0 to +5) | 1 | +1 (+0 to +4) | 1,288 | 1.6 |

**best daily of step 17: A4 + recent-change, soonest of 1/3/7**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 358 (316-403) | +20 (-5 to +43) |  | 12,163 | +595 (-2,979 to +3,551) | 72,305 | 5.0 |
| Slow / unresponsive | 505 | 241 (206-279) | +41 (+23 to +58) |  | 8,081 | +1,134 (-1,889 to +3,845) | 43,911 | 5.5 |
| Freezing / hanging | 90 | 1 (0-3) | +1 (+0 to +3) |  | 15 | +15 (+0 to +45) | 1,132 | 0.9 |
| Crash / blue screen / restart | 62 | 1 (0-3) | +1 (+0 to +3) |  | 46 | +46 (+0 to +139) | 1,437 | 0.7 |
| Boot / power | 73 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 597 | 0.0 |
| Disk space / storage | 143 | 90 (70-112) | -1 (-7 to +4) |  | 3,808 | +73 (-238 to +389) | 17,044 | 5.3 |
| Driver reinstall | 190 | 25 (16-36) | -22 (-37 to -8) |  | 213 | -673 (-2,699 to +52) | 7,800 | 3.2 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 100 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 284 | 0.0 |

**M1 per-issue cadence (Slow:D, Freez:S, Crash:D, Boot:D, Disk:S, Driver:S, Wi-Fi:D, Batt:D)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 346 (305-392) | +8 (-15 to +30) | -12 (-30 to +6) | 11,755 | +187 (-2,872 to +2,515) | 72,305 | 4.8 |
| Slow / unresponsive | 505 | 234 (199-271) | +34 (+16 to +52) | -7 (-19 to +5) | 7,426 | +479 (-2,489 to +2,774) | 45,250 | 5.2 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 325 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Boot / power | 73 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 717 | 0.0 |
| Disk space / storage | 143 | 86 (67-108) | -5 (-10 to -1) | -4 (-11 to +3) | 3,428 | -307 (-832 to -16) | 10,789 | 8.0 |
| Driver reinstall | 190 | 25 (15-36) | -22 (-35 to -11) | +0 (-10 to +10) | 900 | +14 (-13 to +62) | 14,709 | 1.7 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 76 | 0.0 |
| Battery / charger | 19 | 1 (0-3) | +1 (+0 to +3) | +1 (+0 to +3) | 1 | +1 (+0 to +4) | 439 | 2.3 |

**M2 Saturday 60% + daily top-up**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 340 (299-379) | +2 (-17 to +21) | -18 (-36 to +1) | 11,148 | -421 (-2,330 to +595) | 72,305 | 4.7 |
| Slow / unresponsive | 505 | 222 (191-257) | +22 (+9 to +35) | -19 (-33 to -5) | 7,229 | +282 (-43 to +724) | 41,823 | 5.3 |
| Freezing / hanging | 90 | 2 (0-5) | +2 (+0 to +5) | +1 (+0 to +3) | 80 | +80 (+0 to +225) | 1,264 | 1.6 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 189 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) | +1 (+0 to +3) | 0 | +0 (+0 to +0) | 1,356 | 0.7 |
| Disk space / storage | 143 | 89 (69-111) | -2 (-6 to +2) | -1 (-5 to +3) | 3,649 | -86 (-311 to +54) | 14,802 | 6.0 |
| Driver reinstall | 190 | 26 (17-37) | -21 (-33 to -10) | +1 (-8 to +10) | 190 | -697 (-2,760 to -4) | 12,030 | 2.2 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 27 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 814 | 0.0 |

**M3 Saturday 90% + daily jumps**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 334 (296-373) | -4 (-17 to +8) | -24 (-47 to -1) | 11,682 | +114 (-153 to +444) | 72,305 | 4.6 |
| Slow / unresponsive | 505 | 203 (173-237) | +3 (-7 to +14) | -38 (-55 to -21) | 7,066 | +119 (-97 to +384) | 40,613 | 5.0 |
| Freezing / hanging | 90 | 2 (0-5) | +2 (+0 to +5) | +1 (+0 to +3) | 80 | +80 (+0 to +225) | 1,066 | 1.9 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 150 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) | +1 (+0 to +3) | 0 | +0 (+0 to +0) | 2,197 | 0.5 |
| Disk space / storage | 143 | 88 (70-108) | -3 (-8 to +1) | -2 (-8 to +4) | 3,653 | -83 (-205 to +21) | 14,807 | 5.9 |
| Driver reinstall | 190 | 40 (27-55) | -7 (-14 to -1) | +15 (+2 to +29) | 883 | -3 (-7 to -0) | 12,509 | 3.2 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 30 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 933 | 0.0 |

## Table 2, days of warning, totals, 1% of the scorable PCs per week

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|---|
| weekly A4 (step 17) | 210 | 3.0 | 3.25 | 11 (5%) | 64 (30%) | 135 (64%) | 0 |
| best daily of step 17: A4, 7-day | 207 | 3.0 | 2.79 | 41 (20%) | 61 (29%) | 105 (51%) | 0 |
| M1 per-issue cadence (Slow:D, Freez:D, Crash:D, Boot:D, Disk:D, Driver:S, Wi-Fi:S, Batt:D) | 203 | 3.0 | 2.87 | 45 (22%) | 45 (22%) | 113 (56%) | 0 |
| M2 Saturday 60% + daily top-up | 204 | 3.0 | 3.14 | 25 (12%) | 53 (26%) | 126 (62%) | 0 |
| M3 Saturday 80% + daily jumps | 201 | 3.0 | 3.35 | 16 (8%) | 53 (26%) | 132 (66%) | 0 |

## Table 2, days of warning, totals, 5% of the scorable PCs per week

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|---|
| weekly A4 (step 17) | 338 | 3.0 | 3.43 | 16 (5%) | 93 (28%) | 229 (68%) | 0 |
| daily A4, 7-day (step 17) | 348 | 3.0 | 2.72 | 70 (20%) | 102 (29%) | 176 (51%) | 0 |
| best daily of step 17: A4 + recent-change, soonest of 1/3/7 | 358 | 3.0 | 2.76 | 64 (18%) | 114 (32%) | 180 (50%) | 0 |
| M1 per-issue cadence (Slow:D, Freez:S, Crash:D, Boot:D, Disk:S, Driver:S, Wi-Fi:D, Batt:D) | 346 | 3.0 | 2.95 | 53 (15%) | 100 (29%) | 193 (56%) | 0 |
| M2 Saturday 60% + daily top-up | 340 | 3.0 | 2.94 | 54 (16%) | 98 (29%) | 188 (55%) | 0 |
| M3 Saturday 90% + daily jumps | 334 | 3.0 | 3.41 | 29 (9%) | 90 (27%) | 215 (64%) | 0 |

## Table 2 per issue, 1% of the scorable PCs per week

**weekly A4 (step 17)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 210 | 3.0 | 11 | 64 | 135 | 0 |
| Slow / unresponsive | 112 | 3.0 | 3 | 37 | 72 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 66 | 3.0 | 8 | 18 | 40 | 0 |
| Driver reinstall | 32 | 3.0 | 0 | 9 | 23 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**best daily of step 17: A4, 7-day**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 207 | 3.0 | 41 | 61 | 105 | 0 |
| Slow / unresponsive | 132 | 3.0 | 27 | 37 | 68 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 3.0 | 0 | 0 | 1 | 0 |
| Disk space / storage | 66 | 2.0 | 12 | 22 | 32 | 0 |
| Driver reinstall | 8 | 2.0 | 2 | 2 | 4 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M1 per-issue cadence (Slow:D, Freez:D, Crash:D, Boot:D, Disk:D, Driver:S, Wi-Fi:S, Batt:D)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 203 | 3.0 | 45 | 45 | 113 | 0 |
| Slow / unresponsive | 125 | 3.0 | 34 | 23 | 68 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 61 | 3.0 | 9 | 19 | 33 | 0 |
| Driver reinstall | 17 | 4.0 | 2 | 3 | 12 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M2 Saturday 60% + daily top-up**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 204 | 3.0 | 25 | 53 | 126 | 0 |
| Slow / unresponsive | 116 | 4.0 | 12 | 29 | 75 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 2.0 | 0 | 1 | 0 | 0 |
| Disk space / storage | 66 | 3.0 | 13 | 17 | 36 | 0 |
| Driver reinstall | 21 | 3.0 | 0 | 6 | 15 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M3 Saturday 80% + daily jumps**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 201 | 3.0 | 16 | 53 | 132 | 0 |
| Slow / unresponsive | 105 | 3.0 | 7 | 30 | 68 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 2.0 | 0 | 1 | 0 | 0 |
| Disk space / storage | 67 | 3.0 | 9 | 15 | 43 | 0 |
| Driver reinstall | 28 | 3.0 | 0 | 7 | 21 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

## Table 2 per issue, 5% of the scorable PCs per week

**weekly A4 (step 17)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 338 | 3.0 | 16 | 93 | 229 | 0 |
| Slow / unresponsive | 200 | 3.0 | 6 | 59 | 135 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 91 | 3.0 | 10 | 22 | 59 | 0 |
| Driver reinstall | 47 | 3.0 | 0 | 12 | 35 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**daily A4, 7-day (step 17)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 348 | 3.0 | 70 | 102 | 176 | 0 |
| Slow / unresponsive | 232 | 3.0 | 43 | 72 | 117 | 0 |
| Freezing / hanging | 2 | 4.5 | 0 | 0 | 2 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 7 | 4.0 | 1 | 2 | 4 | 0 |
| Disk space / storage | 88 | 2.0 | 20 | 26 | 42 | 0 |
| Driver reinstall | 17 | 3.0 | 6 | 2 | 9 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 2 | 3.5 | 0 | 0 | 2 | 0 |

**best daily of step 17: A4 + recent-change, soonest of 1/3/7**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 358 | 3.0 | 64 | 114 | 180 | 0 |
| Slow / unresponsive | 241 | 2.0 | 47 | 79 | 115 | 0 |
| Freezing / hanging | 1 | 0.0 | 1 | 0 | 0 | 0 |
| Crash / blue screen / restart | 1 | 2.0 | 0 | 1 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 90 | 2.5 | 14 | 31 | 45 | 0 |
| Driver reinstall | 25 | 4.0 | 2 | 3 | 20 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M1 per-issue cadence (Slow:D, Freez:S, Crash:D, Boot:D, Disk:S, Driver:S, Wi-Fi:D, Batt:D)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 346 | 3.0 | 53 | 100 | 193 | 0 |
| Slow / unresponsive | 234 | 2.5 | 43 | 74 | 117 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 86 | 3.0 | 10 | 21 | 55 | 0 |
| Driver reinstall | 25 | 4.0 | 0 | 5 | 20 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 1 | 3.0 | 0 | 0 | 1 | 0 |

**M2 Saturday 60% + daily top-up**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 340 | 3.0 | 54 | 98 | 188 | 0 |
| Slow / unresponsive | 222 | 3.0 | 38 | 66 | 118 | 0 |
| Freezing / hanging | 2 | 4.0 | 0 | 0 | 2 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 1.0 | 0 | 1 | 0 | 0 |
| Disk space / storage | 89 | 3.0 | 15 | 27 | 47 | 0 |
| Driver reinstall | 26 | 4.0 | 1 | 4 | 21 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M3 Saturday 90% + daily jumps**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 334 | 3.0 | 29 | 90 | 215 | 0 |
| Slow / unresponsive | 203 | 3.0 | 18 | 58 | 127 | 0 |
| Freezing / hanging | 2 | 3.0 | 1 | 0 | 1 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 5.0 | 0 | 0 | 1 | 0 |
| Disk space / storage | 88 | 3.0 | 10 | 21 | 57 | 0 |
| Driver reinstall | 40 | 3.0 | 0 | 11 | 29 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |