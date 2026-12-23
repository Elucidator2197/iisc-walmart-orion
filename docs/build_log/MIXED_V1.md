# mixed_v1: the MIXED architecture, one detector algorithm and one fusion algorithm (build log)

Written 30 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file, in `reports/mixed_v1/` or in the run index. Test weeks W37-W41 and live weeks W42-W43 were never scored and no reading dated after 5 Sep 2026 was opened; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls (off VPN); one heavy process at a time; free disk never under 33 GB (floor 20 GB).

Companions: `FRAME_V3.md`, `DIRECT_V1.md`, `DIRECT_DAILY_V1.md` (the recommended alert setup), `ALGORITHMS.md/.csv`, `PLUGIN_GUIDE.md`, `reports/mixed_v1/*.csv` and `tables.md` (every table), `configs/mixed_families.yaml` (the 12 families), `configs/contests/mixed_v1.yaml`, `configs/experiments/mixed_v1_*.yaml`, `results/runs/index.csv` (5 new runs, architecture "mixed"), `results/mixed_v1/for_step19/`.

## 1. Answer in short

Setup used (the recommendation of `DIRECT_DAILY_V1.md`): weekly Saturday scoring, one fleet list (one issue per PC), 7-day window, calibration on the last four training weeks (W28-W31), no recent-change inputs, input sets as in the brief. Budget = new alerts per week, 1% or 5% of the scorable PCs of the Saturday (about 289,000), an alert open 7 days.

- **The detectors, as specified, are weak on their own.** Validation ROC-AUC of a family score for the issue it relates to: Battery 0.879 (largely the battery being present at all: only 35.7% of rows have a battery score and all 24 battery rows are among them; among the rows with a score the AUC is 0.652), Disk 0.649, Crash 0.597 (restarts and uptime), Wi-Fi 0.591, Driver reinstall 0.589, Freezing 0.549 and Slow 0.479 (CPU), Slow 0.513 and Freezing 0.516 (memory), Crash 0.521 and Boot 0.496 (events and system log), Boot 0.498 (restarts). For any issue the 12 scores run from 0.467 to 0.610. Main cause: the MAD floor of 1e-6. A column that is flat over the previous 28 days has a MAD of 0, so any change gives a distance of (change) / 1e-6; 35% of the CPU-family PC-days, 18% of memory, 86% of Orion-events and Windows-log, 80% of app-crash and 76% of network PC-days have a family score of 100,000 or more (section 6). The scores are kept as specified.
- **Fusion recovers part of it, not all.** F2 (family scores + PROFILE) names 1,127 of 1,359 tickets in the top 3 against 1,170 for direct A3r: **-43 (-68 to -17)**; F3 (+ HISTORY) 1,141 against 1,158 for direct A4: **-17 (-41 to +7)**. Top 1: 750 against 777 (-27, -60 to +8) and 765 against 786 (-21, -52 to +12). Mean ROC-AUC 0.831 against 0.864 (F2, A3r) and 0.837 against 0.868 (F3, A4). F1 (the 12 scores alone) names 1,100 in the top 3 (rule "own last 3": 991) and 685 in the top 1 (rule: 719).
- **By issue (top 3, mixed minus direct, intervals excluding zero):** F2 minus A3r: Freezing +12 (+6 to +20), Disk -10 (-18 to -2), Driver reinstall -18 (-29 to -7), Battery -11 (-18 to -5); F3 minus A4: Disk -12 (-21 to -4), Battery -9 (-15 to -4). The rest are inside the intervals. Battery is lost because the direct models read the battery-health day count and the battery flag directly (12 to 14 tickets) and the battery family score gives 3.
- **Early warning, whole fleet, against weekly direct A4 (210 at 1%, 338 at 5%, 188 split; reproduced to the ticket by the simulator of this step from the stored scores):** Saturday F3 list 190 at 1% (-20, -45 to +6), 312 at 5% (-26, -55 to 0), 175 split (-13, -34 to +8); F2 list 138 (-72), 264 (-74), 124 (-64); F1 list 48, 103, 39. Days of warning of the F3 list: median 3, mean 3.22 at 1% and 3.41 at 5% (weekly A4 3.25 and 3.43).
- **Event triggers catch nothing beyond chance.** Triggers alone (20% of the budget): 0 tickets from 2,777 alerts at 1% and 2 (0-5) from 12,736 alerts at 5%; with the whole budget as triggers 2 (0-5) from 12,736 and 12 (6-19) from 66,623 alerts, where 1.95 and 11.6 would be caught by the same alerts on random PCs. Saturday F3 list (80%) + daily triggers (20%): 171 at 1% (-39, -64 to -15) and 293 at 5% (-45, -74 to -17) against weekly A4, i.e. 19 and 19 fewer than the F3 list alone. Inside the combined setup the trigger alerts caught 0 tickets at 1% and 2 at 5%.
- **The "why" (top 2 unusual families) matches the ticket's issue in 34% (1%) and 32% (5%) of the tickets caught by the F3 list**, against 24% and 25% if two families were drawn at random; the top 1 family matches in 21% and 20%. For F2: 33% and 38%. Triggers name the issue of their own family, so their match is high by construction (not a test).
- **Quick check:** logistic regression at its default setting names 1,139 (F2) and 1,132 (F3) tickets in the top 3 against 1,127 and 1,141 for XGBoost: +1.06% and -0.79%. **Neither is more than 2% better; no switch is recommended.**
- **What to look at in the comparison step (not done here, one algorithm and fixed settings in this build):** the MAD floor and the way the current reading is taken (the grid in `configs/algorithms.yaml` lists `mad_floor`, `own_days`, `min_values`, `top_k`); and the family scores are not yet a better reading of the telemetry than the 600 summary inputs of the direct models.

## 2. Settings

**Frame and blocks.** frame_v3b, gap 1; train W22-W31 (25 May - 2 Aug), validation W32-W36 (3 Aug - 6 Sep). Hours = resolved minus opened, summed over tickets, no cap; a ticket with no resolved time counts as a ticket with no hours. Intervals: 95%, 1,000 resamples of PCs (paired for differences). An issue the PC already has open is not offered. Ticket worlds: the 1,359 scorable tickets of the frame (naming, as steps 16-17), and the 1,127 tickets opened 9 Aug - 6 Sep (the alert simulation, as step 17); 15 bulk-closed Freezing tickets left out in the second scope.

**Detector (Part 1)** `src/ew/algos/detector/robust_zscore.py`, registered as `detector: robust_zscore`; settings in `configs/algorithms.yaml` (`own_days` 28, `min_values` 7, `mad_floor` 1e-6, `top_k` 3); no tickets, nothing learned, no seed.
- Column = a daily source column that carries kept inputs of frame_v3b (147 columns of 13 daily tables) plus two change series (names changed per day, apps and drivers; 0 on a covered day without a change row; the driver table has no 27 Jul). Every column is in exactly one of the 12 families (`configs/mixed_families.yaml`; checked when loaded): CPU and kernel, Memory, Disk space, Disk health, Restarts and uptime, App crashes and app performance, Orion events and Windows system log, Battery, Network (adapters, DHCP, Wi-Fi: the Wi-Fi table is not in frame_v3b), Driver errors and driver changes, Graphics card, Top processes. The columns of each family are listed in the YAML.
- Distance of a column for a PC on alert day d: the current value is the reading of day d-1 (the window end of the frame); (a) own: |x - median| / max(MAD, 1e-6) over the PC's readings of days d-29 .. d-2 (28 days), missing with fewer than 7 values; (b) peers: the same against the median and MAD of the PCs of the same hardware model (the registry's model string; 473 models) with a reading on day d-1, missing with fewer than 7 PCs. MAD is the raw median absolute deviation (not multiplied by 1.4826). Column distance = the larger of (a) and (b) (the one that exists when only one exists). Family score = the mean of the 3 largest column distances of the family (all of them when the family has fewer: Battery has 2 columns). A family score exists only on a PC-day with 7 or more days with readings in the 43 days before the alert day (the weekly rule, every day).
- Computed once for the whole fleet (317,948 PCs scorable on at least one alert day) for the 105 alert days 25 May - 6 Sep, a table at a time with numba (11 min, 14 GB of memory): `results/mixed_v1/scores/family_scores.npy` [PC, day, 12] float32. The peer statistics use these 317,948 PCs.

**Fusion (Part 2)** XGBoost, the step-16 setting (learning rate 0.03, depth 3, 200 rounds, subsample 0.8, minimum child weight 1, `scale_pos_weight` = healthy / case rows of each fit, hist, logloss, seed 0, rows unweighted), one model per issue (8), one label window (7 days; step 17 recommended one). Inputs: F1 = 12 family scores, F2 = F1 + PROFILE (63) = 75, F3 = F2 + HISTORY (49) = 124. Family scores enter as log(1 + score) (a monotone change; XGBoost does not feel it); a missing family score stays missing and XGBoost handles it natively (`native_missing_prefixes: [fs_]`); PROFILE and HISTORY go through the median imputer as in step 16. Five out-of-fold fits per issue (two training weeks each); isotonic calibration per issue on the out-of-fold scores of W28-W31 with the training row weights (whole-fleet rate), applied to the validation scores. The same plug-ins run the quick check (`logistic_regression`, default C 1.0, class weight balanced, median imputer, standard scaler).

**Direct models for the comparison** are the registered runs `direct_v1_A3r` and `direct_v1_A4`, with their isotonic functions refitted on the out-of-fold scores of W28-W31 so that only the architecture differs (A3r then names 1,170 and A4 1,158 in the top 3; with the all-weeks calibration of step 16 they named 1,162 and 1,168). On the whole fleet the baseline is the stored weekly A4 of `direct_daily_v1` (`results/direct_daily_v1/recommended/`).

**Event triggers (Part 3)** `src/ew/mixed/triggers.py`, `alerts.py`. A PC raises an alert on a day when the day's score of a family is above the threshold of that family; the alert names the family's issue and stays open 7 days; a PC with an open alert gets no new alert. Allowance of triggers = 20% of the weekly budget (1% or 5% of the scorable PCs of the Saturday: 2,873 and 14,366 alerts a week on the training weeks), divided equally between the 12 families. The threshold of a family is the lowest raw score whose mean number of new alerts per week over the 10 training weeks (whole fleet, 7-day open rule; the PC's open tickets are not looked at, which makes the count a little high) does not exceed the allowance (bisection on the sorted training scores; thresholds at the 99.0th to 99.9th percentile of the training days, section 8). The issue a trigger names is, per family, the issue with the highest weighted training ROC-AUC among the issues the brief relates to the family (all eight when it relates none). Weekly cap: the triggers of an ISO week cannot exceed 20% of that week's budget (highest percentile first within a day). Combined: the Saturday list gets the rest of the budget (80%), the triggers up to 20%, both subject to the same open-alert rule (the list leaves out PCs with an open trigger alert). Checked every day, 3 Aug - 6 Sep. For reference the same was run with the whole budget as triggers.

**The "why".** For every alert the two families with the highest percentile of the PC's family score against the training distribution of each family (a trigger's own family first). A "match" = a family related to the ticket's first issue by the brief's mapping (Slow and Freezing: CPU and kernel, Memory; Crash and Boot: Restarts and uptime, Orion events and Windows log; Disk: Disk space; Driver reinstall: drivers; Wi-Fi: network; Battery: battery). Six families (Disk health, App crashes and app performance, Graphics card, Top processes, and the two above for the other issues) are related to no issue in this mapping.

## 3. Interpretation choices of this step (the brief left them open)

1. "Column of the family" = a daily source column, "current value" = the reading of the day before the alert day, "own previous 28 days" = the 28 days before it. The alternative reading (the summary inputs of the frame, each compared with its own values on the 28 previous alert days) would need 624 summary columns computed for 28 earlier alert days of every PC-day and compares smoothed 43-day statistics with each other. The frame summaries themselves (CORE 9, EVENTS 3, NEW 5 per reading) are not used by the detectors.
2. Column distance = the larger of the own and the peer distance; two-sided (a low disk-free value and a high one count the same).
3. A family score of a PC-day with no reading on day d-1 in any column of the family is missing; the fusion handles it natively. About 4.7% of the validation rows have no score in 9 of the 12 families (no telemetry reading on the day before the alert day; App crashes and Drivers have a change series and always have one); 64.3% have none for Battery (desktops).
4. Driver changes and app changes are daily series built from the change tables behind the frame's change counts.
5. The equal split of the trigger allowance between the families, and the issue named by the best training ROC-AUC, are choices of this step.
6. The quick check changes only the classifier; the family scores are fed as log(1 + score) to both.

## 4. What was built

| piece | where |
|---|---|
| detector plug-in (numba kernels, `score` for a batch of rows, `score_series` for the whole fleet) | `src/ew/algos/detector/robust_zscore.py`; entry `detector.robust_zscore` in `configs/algorithms.yaml` |
| families | `configs/mixed_families.yaml`; `src/ew/mixed/scores.py` (reading the tables, the pass, `python -m ew.mixed scores`) |
| fusion inputs | `src/ew/mixed/features.py` (family scores, PROFILE and HISTORY for the frame rows and for the whole fleet on the five Saturdays; `python -m ew.mixed saturday`); input sets F1, F2, F3 in `configs/input_sets.yaml` |
| fusion runs | `src/ew/mixed/run.py`; `python -m ew.run --experiment mixed_v1_F1` (also F2, F3, quick_lr_F2, quick_lr_F3); `ew.direct.run` now hands architecture "mixed" to `ew.mixed.run`; `ew.direct.pipeline.run_classifier` can keep the fitted models |
| alert simulation, triggers | `src/ew/mixed/alerts.py`, `triggers.py` |
| tables | `src/ew/mixed/report.py` (`report_frame`, `report_fleet`), `render.py`, `finalize.py` |
| contest registration | `configs/contests/mixed_v1.yaml` and the same registration points as steps 16 and 17 (originals in `_archive/registration_2026-10-30_before_mixed_v1/`) |
| record of the settings | `ALGORITHMS.md/.csv` (rows "detector", "fusion classifier", "event triggers" of mixed_v1) |

Function checks (not project tests): the numba kernel against a plain-numpy reference on 2,700 (PC, day, family) combinations (0 differences; `score` and `score_series` agree to 3e-7); the table readers against the raw parquet (900 cells, 0 differences); the family scores of 154 PC-days of a trial run against a reference computed from the same arrays (0 differences); the end-to-end family score of the Battery family for 129 validation rows against a pandas reference built from the raw battery table (0 differences when the peers are the same 317,948 PCs; 13 of 129 differ by up to 8% when the peers are all PCs of the table); PROFILE and HISTORY of the whole fleet rebuilt for the five Saturdays against the stored frame inputs of the 65,943 validation rows (112 columns, 0 differences); the alert simulator against the stored weekly A4 of step 17 (210, 338 and 188 tickets caught, to the ticket).

## 5. Results

Numbers in section 1; every table is in section 8 (and as CSV in `reports/mixed_v1/`). Tables, in order: detector checks; naming (totals, per issue, tickets and hours, top 3 and top 1, both scopes); mixed against direct (paired); ROC-AUC and average precision per issue; the quick check; early warning on the frame sample (fleet flag at 0.1% to 5%, split budget); early warning on the whole fleet (totals and per issue at 1%, 5% and the split budget; days of warning); the trigger thresholds, triggers by family and alerts per week; the "why" tables.

Reading notes.
- Naming and ROC-AUC are measured on the frame sample (65,943 validation rows, weights restore the fleet rate); average precision depends on that sampling, compare methods within an issue. The very wide average-precision intervals of F3 for Freezing and Wi-Fi come from a few rows with a high score.
- The whole-fleet tables use all PCs scorable on the Saturday, 1,127 tickets opened 9 Aug - 6 Sep, and the weekly direct A4 of step 17 as the base of every "change".
- F3's gain over F2 is in the top 3 (+14) and the fleet lists (+52 at 1%, +48 at 5%): the history helps the Saturday list as in the direct architecture.
- Triggers by family (section 8): at 5% (20% of the budget) two tickets were caught in all, one by CPU and kernel (Slow, 1,274 alerts) and one by Drivers (Driver reinstall, 852 alerts). The alerts raised in the validation weeks fall short of the allowance for some families (App crashes and app performance: 184 alerts against an allowance of about 1,200 over five weeks): the share of PC-days above the threshold is about the same as in training (ratio 0.7 to 1.0, Disk health 1.95), but 90% of the PC-days above the threshold of App crashes and 82% of those of Restarts and uptime are also above the threshold of another family, and a PC gets one alert a day (the highest percentile first). At the whole budget (12 families x 1,197 alerts a week at 5%) 12 tickets from 66,623 alerts; the same number of alerts on random PCs would catch 11.6.

## 6. The MAD floor and the size of the scores

Because the floor is 1e-6, a column that did not change over the previous 28 days (or among the peers) gives a distance of (change) / 1e-6. Share of the validation PC-days (3 Aug - 6 Sep, scorable) with a family score of 100,000 or more: CPU and kernel 35%, Memory 18%, Disk space 24%, Disk health 14%, Restarts and uptime 29%, App crashes and app performance 80%, Orion events and Windows log 86%, Battery 16%, Network 76%, Drivers 33%, Graphics 26%, Top processes 9%; the median score of a family is between 0 and 5 for nine families and 1.2 to 1.5 million for App crashes, Orion events and Network. The thresholds of the triggers (99.0th to 99.9th percentile of the training days) are therefore between 6 million and 9.5 billion, i.e. "a flat column changed". The ordering inside the saturated part of a family is the size of the change in raw units, which is not comparable between columns. This is the main thing to look at before judging the detector; it was kept as specified and is not tuned here.

## 7. Caveats

- One seed (0) for every model; the spread between seeds was not measured. The XGBoost setting was chosen in round 2 on these validation weeks (not independent). The test weeks, which would be, were not touched.
- Hours are dominated by a few long tickets; intervals of every hours cell are wide; read the ticket counts first.
- The detector is one fixed setting; "weak" here means this setting, not the mixed architecture in general.
- The trigger thresholds are chosen with the open-ticket rule ignored (a small over-count), equal allowance per family, and the issue named by the best training ROC-AUC (Slow for CPU and Memory, Disk for Disk health, App crashes, Graphics and Top processes, Crash for Restarts and Orion events); other choices were not tried.
- The "why" match uses a partial mapping (6 of 12 families are related to no issue) and is compared with the chance level of two random families; for triggers it is not informative (the alert names the issue of its own family).
- Peers are the 317,948 scorable registry PCs; a model with fewer than 7 PCs with a reading on a day gives no peer distance (473 models).
- Disclosure: the project's own key function reads its salt when a table is built or a ticket id is matched (the bulk-closed lookup of the validation world calls it, as in earlier steps); I did not open, list, count or copy anything in `.secrets/` myself; one of my shell commands near the end contained a listing of `.secrets/` by mistake, the permission layer blocked the whole command and nothing ran. No unit test, gate or audit was run.


## 8. Tables (validation W32-W36)

Company data only; counts, hours and shares. Intervals: 95%, 1,000 resamples of PCs.

### Detector checks: ROC-AUC of each family score on the validation rows (frame sample, 65,943 rows; weighted; 95% interval from 1,000 resamples of PCs)

| family | rows with a score | ROC-AUC for the related issue(s) | ROC-AUC for any issue | average precision, any issue |
|---|---|---|---|---|
| CPU and kernel | 95.3% | Slow 0.479 (0.459-0.498); Freezing 0.549 (0.504-0.595) | 0.484 (0.470-0.499) | 0.00087 |
| Memory | 95.3% | Slow 0.513 (0.491-0.535); Freezing 0.516 (0.470-0.560) | 0.506 (0.491-0.522) | 0.00092 |
| Disk space | 95.3% | Disk 0.649 (0.606-0.691) | 0.545 (0.530-0.560) | 0.00112 |
| Disk health | 95.3% | none named by the brief | 0.467 (0.457-0.476) | 0.00091 |
| Restarts and uptime | 95.3% | Crash 0.597 (0.538-0.656); Boot 0.498 (0.433-0.561) | 0.528 (0.510-0.545) | 0.00106 |
| App crashes and app performance | 100.0% | none named by the brief | 0.531 (0.514-0.547) | 0.00106 |
| Orion events and Windows system log | 95.4% | Crash 0.521 (0.469-0.572); Boot 0.496 (0.435-0.558) | 0.517 (0.502-0.533) | 0.00096 |
| Battery | 35.7% | Battery 0.879 (0.845-0.910) | 0.610 (0.594-0.625) | 0.00139 |
| Network (adapters, DHCP, Wi-Fi) | 95.3% | Wi-Fi 0.591 (0.524-0.656) | 0.551 (0.537-0.567) | 0.00110 |
| Driver errors and driver changes | 100.0% | Driver 0.589 (0.554-0.626) | 0.584 (0.569-0.599) | 0.00126 |
| Graphics card | 95.3% | none named by the brief | 0.508 (0.492-0.525) | 0.00102 |
| Top processes | 95.3% | none named by the brief | 0.497 (0.481-0.514) | 0.00097 |

ROC-AUC of every family score against every issue (point values; a PC with no reading of the family ranks lowest):

| family (validation ROC-AUC against each issue) | Slow | Freezing | Crash | Boot | Disk | Driver | Wi-Fi | Battery |
|---|---|---|---|---|---|---|---|---|
| cpu_kernel | 0.479 | 0.549 | 0.446 | 0.481 | 0.441 | 0.502 | 0.503 | 0.462 |
| memory | 0.513 | 0.516 | 0.499 | 0.497 | 0.511 | 0.481 | 0.477 | 0.519 |
| disk_space | 0.542 | 0.533 | 0.511 | 0.487 | 0.649 | 0.514 | 0.468 | 0.548 |
| disk_health | 0.455 | 0.468 | 0.45 | 0.5 | 0.535 | 0.444 | 0.432 | 0.502 |
| restarts_uptime | 0.521 | 0.555 | 0.597 | 0.498 | 0.584 | 0.502 | 0.516 | 0.44 |
| app_crash_perf | 0.515 | 0.502 | 0.57 | 0.509 | 0.717 | 0.479 | 0.519 | 0.446 |
| orion_winlog | 0.5 | 0.562 | 0.521 | 0.496 | 0.56 | 0.507 | 0.474 | 0.52 |
| battery | 0.642 | 0.473 | 0.651 | 0.684 | 0.454 | 0.587 | 0.789 | 0.879 |
| network | 0.57 | 0.497 | 0.58 | 0.554 | 0.498 | 0.54 | 0.591 | 0.627 |
| drivers | 0.593 | 0.53 | 0.56 | 0.638 | 0.509 | 0.589 | 0.701 | 0.696 |
| gpu | 0.508 | 0.504 | 0.466 | 0.484 | 0.603 | 0.486 | 0.451 | 0.453 |
| top_processes | 0.479 | 0.478 | 0.516 | 0.483 | 0.59 | 0.461 | 0.517 | 0.573 |

### Naming, totals (all tickets)

| method | scorable tickets | scorable hours | top-3 tickets | top-1 tickets | top-3 hours | top-1 hours |
|---|---|---|---|---|---|---|
| F1 | 1,359 | 108,181 | 1,100 (1,031-1,178) | 685 (631-744) | 72,606 (62,057-85,741) | 33,931 (27,443-41,723) |
| F2 | 1,359 | 108,181 | 1,127 (1,055-1,206) | 750 (693-808) | 85,697 (73,009-99,476) | 42,035 (34,542-50,393) |
| A3r | 1,359 | 108,181 | 1,170 (1,094-1,249) | 777 (716-837) | 89,500 (76,597-103,390) | 49,295 (39,688-59,728) |
| F3 | 1,359 | 108,181 | 1,141 (1,068-1,219) | 765 (708-828) | 86,439 (73,629-100,125) | 43,949 (36,124-53,476) |
| A4 | 1,359 | 108,181 | 1,158 (1,084-1,235) | 786 (725-850) | 88,965 (75,886-102,483) | 49,653 (39,867-60,811) |
| F2 logistic regression (default) | 1,359 | 108,181 | 1,139 (1,066-1,219) | 699 (643-759) | 85,703 (73,245-99,872) | 39,323 (32,038-48,197) |
| F3 logistic regression (default) | 1,359 | 108,181 | 1,132 (1,059-1,210) | 696 (637-760) | 84,970 (72,675-98,391) | 36,016 (29,251-44,564) |
| rule a (training top 3) | 1,359 | 108,181 | 914 (849-983) | 633 (582-688) | 45,855 (37,920-54,926) | 35,416 (28,444-43,813) |
| rule b (own last 3) | 1,359 | 108,181 | 991 (923-1,061) | 719 (666-778) | 49,248 (41,278-58,521) | 39,138 (31,841-47,614) |
| rule c (random 3) | 1,359 | 108,181 | 546 (501-598) | 200 (172-231) | 49,243 (39,459-58,746) | 21,570 (14,758-29,004) |

### Naming per issue, top-3 tickets (all tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 1,100 | 1,127 | 1,170 | 1,141 | 1,158 | 1,139 | 1,132 | 914 | 991 | 546 |
| Slow | 637 | 633 | 628 | 631 | 631 | 632 | 632 | 631 | 633 | 633 | 248 |
| Freezing | 101 | 63 | 85 | 73 | 79 | 75 | 79 | 79 | 0 | 5 | 52 |
| Crash | 75 | 28 | 47 | 55 | 47 | 50 | 38 | 39 | 0 | 4 | 26 |
| Boot | 77 | 23 | 35 | 41 | 44 | 37 | 51 | 42 | 0 | 3 | 30 |
| Disk | 166 | 121 | 128 | 138 | 127 | 139 | 124 | 123 | 0 | 67 | 68 |
| Driver | 225 | 224 | 192 | 210 | 198 | 202 | 201 | 198 | 225 | 224 | 88 |
| Wi-Fi | 57 | 7 | 9 | 8 | 12 | 11 | 12 | 17 | 56 | 54 | 22 |
| Battery | 21 | 1 | 3 | 14 | 3 | 12 | 2 | 3 | 0 | 1 | 12 |

### Naming per issue, top-1 tickets (all tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 685 | 750 | 777 | 765 | 786 | 699 | 696 | 633 | 719 | 200 |
| Slow | 637 | 553 | 522 | 506 | 539 | 520 | 515 | 526 | 633 | 593 | 96 |
| Freezing | 101 | 4 | 27 | 45 | 33 | 38 | 13 | 8 | 0 | 5 | 18 |
| Crash | 75 | 0 | 1 | 2 | 0 | 3 | 2 | 2 | 0 | 4 | 6 |
| Boot | 77 | 1 | 1 | 4 | 2 | 1 | 0 | 1 | 0 | 3 | 13 |
| Disk | 166 | 81 | 106 | 126 | 106 | 126 | 106 | 101 | 0 | 66 | 21 |
| Driver | 225 | 46 | 92 | 92 | 84 | 98 | 62 | 56 | 0 | 40 | 29 |
| Wi-Fi | 57 | 0 | 1 | 0 | 1 | 0 | 1 | 1 | 0 | 7 | 12 |
| Battery | 21 | 0 | 0 | 2 | 0 | 0 | 0 | 1 | 0 | 1 | 5 |

### Naming per issue, top-3 hours (all tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 72,606 | 85,697 | 89,500 | 86,439 | 88,965 | 85,703 | 84,970 | 45,855 | 49,248 | 49,243 |
| Slow | 35,618 | 35,416 | 34,906 | 35,246 | 35,339 | 35,398 | 35,409 | 35,314 | 35,416 | 35,416 | 15,165 |
| Freezing | 28,971 | 19,626 | 28,487 | 25,414 | 28,427 | 26,261 | 26,609 | 26,955 | 0 | 102 | 16,518 |
| Crash | 16,066 | 3,810 | 8,635 | 12,533 | 7,413 | 11,458 | 7,719 | 7,070 | 0 | 581 | 5,893 |
| Boot | 6,426 | 1,102 | 2,582 | 4,604 | 2,953 | 4,376 | 3,807 | 3,545 | 0 | 0 | 2,308 |
| Disk | 9,854 | 6,755 | 6,540 | 6,652 | 6,755 | 6,530 | 6,651 | 6,131 | 0 | 2,785 | 5,081 |
| Driver | 5,580 | 5,580 | 3,803 | 4,354 | 3,922 | 3,894 | 4,927 | 4,192 | 5,580 | 5,580 | 1,280 |
| Wi-Fi | 4,859 | 317 | 742 | 477 | 1,628 | 828 | 580 | 1,760 | 4,859 | 4,783 | 2,512 |
| Battery | 807 | 0 | 2 | 221 | 3 | 220 | 1 | 2 | 0 | 1 | 485 |

### Naming per issue, top-1 hours (all tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 33,931 | 42,035 | 49,295 | 43,949 | 49,653 | 39,323 | 36,016 | 35,416 | 39,138 | 21,570 |
| Slow | 35,618 | 29,074 | 28,095 | 25,817 | 29,122 | 27,938 | 27,511 | 27,333 | 35,416 | 33,897 | 6,667 |
| Freezing | 28,971 | 269 | 6,620 | 14,429 | 7,882 | 12,446 | 3,442 | 1,796 | 0 | 102 | 9,110 |
| Crash | 16,066 | 0 | 637 | 1,276 | 0 | 2,323 | 1,119 | 569 | 0 | 581 | 442 |
| Boot | 6,426 | 2 | 0 | 124 | 313 | 53 | 0 | 282 | 0 | 0 | 1,666 |
| Disk | 9,854 | 3,942 | 4,735 | 5,799 | 4,346 | 4,999 | 5,152 | 3,949 | 0 | 2,659 | 1,808 |
| Driver | 5,580 | 643 | 1,897 | 1,849 | 2,235 | 1,894 | 2,080 | 2,068 | 0 | 331 | 468 |
| Wi-Fi | 4,859 | 0 | 51 | 0 | 51 | 0 | 19 | 19 | 0 | 1,566 | 927 |
| Battery | 807 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 481 |

### Naming, totals (without the 15 bulk-closed Freezing tickets)

| method | scorable tickets | scorable hours | top-3 tickets | top-1 tickets | top-3 hours | top-1 hours |
|---|---|---|---|---|---|---|
| F1 | 1,344 | 90,311 | 1,090 (1,020-1,167) | 685 (631-744) | 60,751 (51,290-70,551) | 33,931 (27,443-41,723) |
| F2 | 1,344 | 90,311 | 1,112 (1,041-1,190) | 747 (691-806) | 67,826 (57,980-78,678) | 38,616 (31,997-46,365) |
| A3r | 1,344 | 90,311 | 1,156 (1,081-1,235) | 768 (708-828) | 72,831 (62,296-83,436) | 38,671 (31,930-46,671) |
| F3 | 1,344 | 90,311 | 1,126 (1,054-1,203) | 761 (704-825) | 68,569 (59,061-79,636) | 39,370 (32,311-47,689) |
| A4 | 1,344 | 90,311 | 1,144 (1,070-1,220) | 778 (717-841) | 72,312 (61,443-83,390) | 40,242 (32,826-49,041) |
| F2 logistic regression (default) | 1,344 | 90,311 | 1,125 (1,051-1,204) | 697 (641-757) | 69,035 (59,252-80,119) | 37,095 (30,173-45,340) |
| F3 logistic regression (default) | 1,344 | 90,311 | 1,118 (1,045-1,193) | 695 (636-758) | 68,301 (58,914-79,418) | 34,815 (28,417-42,755) |
| rule a (training top 3) | 1,344 | 90,311 | 914 (849-983) | 633 (582-688) | 45,855 (37,920-54,926) | 35,416 (28,444-43,813) |
| rule b (own last 3) | 1,344 | 90,311 | 991 (923-1,061) | 719 (666-778) | 49,248 (41,278-58,521) | 39,138 (31,841-47,614) |
| rule c (random 3) | 1,344 | 90,311 | 536 (489-588) | 194 (166-225) | 37,424 (30,200-45,047) | 14,351 (9,597-19,178) |

### Naming per issue, top-3 tickets (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 1,090 | 1,112 | 1,156 | 1,126 | 1,144 | 1,125 | 1,118 | 914 | 991 | 536 |
| Slow | 637 | 633 | 628 | 631 | 631 | 632 | 632 | 631 | 633 | 633 | 248 |
| Freezing | 86 | 53 | 70 | 59 | 64 | 61 | 65 | 65 | 0 | 5 | 42 |
| Crash | 75 | 28 | 47 | 55 | 47 | 50 | 38 | 39 | 0 | 4 | 26 |
| Boot | 77 | 23 | 35 | 41 | 44 | 37 | 51 | 42 | 0 | 3 | 30 |
| Disk | 166 | 121 | 128 | 138 | 127 | 139 | 124 | 123 | 0 | 67 | 68 |
| Driver | 225 | 224 | 192 | 210 | 198 | 202 | 201 | 198 | 225 | 224 | 88 |
| Wi-Fi | 57 | 7 | 9 | 8 | 12 | 11 | 12 | 17 | 56 | 54 | 22 |
| Battery | 21 | 1 | 3 | 14 | 3 | 12 | 2 | 3 | 0 | 1 | 12 |

### Naming per issue, top-1 tickets (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 685 | 747 | 768 | 761 | 778 | 697 | 695 | 633 | 719 | 194 |
| Slow | 637 | 553 | 522 | 506 | 539 | 520 | 515 | 526 | 633 | 593 | 96 |
| Freezing | 86 | 4 | 24 | 36 | 29 | 30 | 11 | 7 | 0 | 5 | 12 |
| Crash | 75 | 0 | 1 | 2 | 0 | 3 | 2 | 2 | 0 | 4 | 6 |
| Boot | 77 | 1 | 1 | 4 | 2 | 1 | 0 | 1 | 0 | 3 | 13 |
| Disk | 166 | 81 | 106 | 126 | 106 | 126 | 106 | 101 | 0 | 66 | 21 |
| Driver | 225 | 46 | 92 | 92 | 84 | 98 | 62 | 56 | 0 | 40 | 29 |
| Wi-Fi | 57 | 0 | 1 | 0 | 1 | 0 | 1 | 1 | 0 | 7 | 12 |
| Battery | 21 | 0 | 0 | 2 | 0 | 0 | 0 | 1 | 0 | 1 | 5 |

### Naming per issue, top-3 hours (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 90,311 | 60,751 | 67,826 | 72,831 | 68,569 | 72,312 | 69,035 | 68,301 | 45,855 | 49,248 | 37,424 |
| Slow | 35,618 | 35,416 | 34,906 | 35,246 | 35,339 | 35,398 | 35,409 | 35,314 | 35,416 | 35,416 | 15,165 |
| Freezing | 11,101 | 7,770 | 10,616 | 8,745 | 10,556 | 9,608 | 9,941 | 10,286 | 0 | 102 | 4,699 |
| Crash | 16,066 | 3,810 | 8,635 | 12,533 | 7,413 | 11,458 | 7,719 | 7,070 | 0 | 581 | 5,893 |
| Boot | 6,426 | 1,102 | 2,582 | 4,604 | 2,953 | 4,376 | 3,807 | 3,545 | 0 | 0 | 2,308 |
| Disk | 9,854 | 6,755 | 6,540 | 6,652 | 6,755 | 6,530 | 6,651 | 6,131 | 0 | 2,785 | 5,081 |
| Driver | 5,580 | 5,580 | 3,803 | 4,354 | 3,922 | 3,894 | 4,927 | 4,192 | 5,580 | 5,580 | 1,280 |
| Wi-Fi | 4,859 | 317 | 742 | 477 | 1,628 | 828 | 580 | 1,760 | 4,859 | 4,783 | 2,512 |
| Battery | 807 | 0 | 2 | 221 | 3 | 220 | 1 | 2 | 0 | 1 | 485 |

### Naming per issue, top-1 hours (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 90,311 | 33,931 | 38,616 | 38,671 | 39,370 | 40,242 | 37,095 | 34,815 | 35,416 | 39,138 | 14,351 |
| Slow | 35,618 | 29,074 | 28,095 | 25,817 | 29,122 | 27,938 | 27,511 | 27,333 | 35,416 | 33,897 | 6,667 |
| Freezing | 11,101 | 269 | 3,202 | 3,804 | 3,303 | 3,035 | 1,214 | 595 | 0 | 102 | 1,891 |
| Crash | 16,066 | 0 | 637 | 1,276 | 0 | 2,323 | 1,119 | 569 | 0 | 581 | 442 |
| Boot | 6,426 | 2 | 0 | 124 | 313 | 53 | 0 | 282 | 0 | 0 | 1,666 |
| Disk | 9,854 | 3,942 | 4,735 | 5,799 | 4,346 | 4,999 | 5,152 | 3,949 | 0 | 2,659 | 1,808 |
| Driver | 5,580 | 643 | 1,897 | 1,849 | 2,235 | 1,894 | 2,080 | 2,068 | 0 | 331 | 468 |
| Wi-Fi | 4,859 | 0 | 51 | 0 | 51 | 0 | 19 | 19 | 0 | 1,566 | 927 |
| Battery | 807 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 481 |

### Mixed against direct, paired difference: F2 minus A3r (all tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -43 (-68 to -17) | -3,803 (-9,862 to +2,928) | -27 (-60 to +8) | -7,260 (-15,405 to +1,034) |
| Slow | -3 (-9 to +2) | -340 (-1,367 to +425) | +16 (-6 to +41) | +2,277 (-2,207 to +6,845) |
| Freezing | +12 (+6 to +20) | +3,073 (+655 to +6,466) | -18 (-29 to -8) | -7,808 (-14,311 to -1,751) |
| Crash | -8 (-19 to +3) | -3,898 (-8,135 to +294) | -1 (-5 to +2) | -639 (-3,108 to +1,274) |
| Boot | -6 (-18 to +7) | -2,022 (-5,228 to -43) | -3 (-8 to +1) | -124 (-339 to +0) |
| Disk | -10 (-18 to -2) | -112 (-917 to +594) | -20 (-30 to -10) | -1,064 (-1,998 to -141) |
| Driver | -18 (-29 to -7) | -551 (-1,665 to +45) | +0 (-20 to +20) | +49 (-1,140 to +1,183) |
| Wi-Fi | +1 (-4 to +7) | +265 (-33 to +835) | +1 (+0 to +3) | +51 (+0 to +154) |
| Battery | -11 (-18 to -5) | -219 (-650 to -2) | -2 (-5 to +0) | -2 (-5 to +0) |

### Mixed against direct, paired difference: F3 minus A4 (all tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -17 (-41 to +7) | -2,526 (-8,269 to +3,708) | -21 (-52 to +12) | -5,705 (-12,948 to +1,647) |
| Slow | -1 (-5 to +2) | -59 (-230 to +52) | +19 (-4 to +41) | +1,183 (-2,197 to +4,659) |
| Freezing | +4 (-2 to +11) | +2,165 (+321 to +5,135) | -5 (-14 to +4) | -4,564 (-9,923 to +147) |
| Crash | -3 (-13 to +8) | -4,045 (-8,459 to -75) | -3 (-7 to +0) | -2,323 (-5,312 to +0) |
| Boot | +7 (-3 to +18) | -1,423 (-4,548 to +760) | +1 (-2 to +5) | +260 (-128 to +907) |
| Disk | -12 (-21 to -4) | +225 (-466 to +1,079) | -20 (-30 to -9) | -653 (-1,841 to +478) |
| Driver | -4 (-14 to +7) | +28 (-13 to +89) | -14 (-30 to +2) | +341 (-730 to +1,415) |
| Wi-Fi | +1 (-7 to +9) | +800 (-762 to +3,113) | +1 (+0 to +3) | +51 (+0 to +154) |
| Battery | -9 (-15 to -4) | -217 (-646 to -1) | +0 (+0 to +0) | +0 (+0 to +0) |

### Mixed against direct, paired difference: F2 logistic regression (default) minus F2 (all tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +12 (-13 to +36) | +7 (-4,723 to +4,764) | -51 (-83 to -18) | -2,712 (-8,916 to +3,454) |
| Slow | +4 (-1 to +10) | +503 (-10 to +1,369) | -7 (-32 to +18) | -583 (-3,380 to +3,225) |
| Freezing | -6 (-14 to +0) | -1,878 (-4,765 to -98) | -14 (-23 to -6) | -3,178 (-7,384 to +755) |
| Crash | -9 (-20 to +1) | -916 (-4,029 to +2,322) | +1 (-2 to +5) | +482 (-1,767 to +3,213) |
| Boot | +16 (+3 to +28) | +1,225 (-381 to +2,919) | -1 (-3 to +0) | +0 (+0 to +0) |
| Disk | -4 (-12 to +4) | +111 (-614 to +1,067) | +0 (-6 to +6) | +417 (-303 to +1,233) |
| Driver | +9 (-3 to +22) | +1,124 (-2 to +2,779) | -30 (-49 to -10) | +183 (-1,029 to +1,755) |
| Wi-Fi | +3 (-4 to +10) | -161 (-1,093 to +716) | +0 (-3 to +3) | -32 (-154 to +38) |
| Battery | -1 (-5 to +2) | -1 (-3 to +1) | +0 (+0 to +0) | +0 (+0 to +0) |

### Mixed against direct, paired difference: F3 logistic regression (default) minus F3 (all tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -9 (-32 to +14) | -1,469 (-6,425 to +3,374) | -69 (-102 to -36) | -7,933 (-13,831 to -2,881) |
| Slow | +0 (-5 to +5) | -24 (-237 to +206) | -13 (-37 to +13) | -1,789 (-4,279 to +669) |
| Freezing | +0 (-6 to +6) | -1,472 (-4,223 to +76) | -25 (-36 to -15) | -6,086 (-10,879 to -2,270) |
| Crash | -8 (-18 to +1) | -343 (-3,540 to +2,960) | +2 (+0 to +5) | +569 (+0 to +1,706) |
| Boot | -2 (-15 to +10) | +592 (-1,089 to +2,232) | -1 (-3 to +0) | -31 (-93 to +0) |
| Disk | -4 (-12 to +4) | -624 (-1,639 to +300) | -5 (-10 to -1) | -396 (-1,031 to -5) |
| Driver | +0 (-12 to +12) | +270 (-512 to +1,360) | -28 (-48 to -8) | -167 (-1,398 to +1,335) |
| Wi-Fi | +5 (-1 to +11) | +132 (+4 to +305) | +0 (-3 to +3) | -32 (-154 to +38) |
| Battery | +0 (-3 to +3) | -1 (-6 to +4) | +1 (+0 to +3) | +0 (+0 to +1) |

### Mixed against direct, paired difference: F2 minus A3r (without the 15 bulk-closed Freezing tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -44 (-69 to -18) | -5,005 (-10,539 to +531) | -21 (-52 to +14) | -54 (-6,236 to +5,572) |
| Slow | -3 (-9 to +2) | -340 (-1,367 to +425) | +16 (-6 to +41) | +2,277 (-2,207 to +6,845) |
| Freezing | +11 (+5 to +19) | +1,872 (+431 to +4,021) | -12 (-22 to -3) | -602 (-3,439 to +2,368) |
| Crash | -8 (-19 to +3) | -3,898 (-8,135 to +294) | -1 (-5 to +2) | -639 (-3,108 to +1,274) |
| Boot | -6 (-18 to +7) | -2,022 (-5,228 to -43) | -3 (-8 to +1) | -124 (-339 to +0) |
| Disk | -10 (-18 to -2) | -112 (-917 to +594) | -20 (-30 to -10) | -1,064 (-1,998 to -141) |
| Driver | -18 (-29 to -7) | -551 (-1,665 to +45) | +0 (-20 to +20) | +49 (-1,140 to +1,183) |
| Wi-Fi | +1 (-4 to +7) | +265 (-33 to +835) | +1 (+0 to +3) | +51 (+0 to +154) |
| Battery | -11 (-18 to -5) | -219 (-650 to -2) | -2 (-5 to +0) | -2 (-5 to +0) |

### Mixed against direct, paired difference: F3 minus A4 (without the 15 bulk-closed Freezing tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -18 (-42 to +5) | -3,743 (-9,099 to +2,018) | -17 (-48 to +15) | -873 (-5,829 to +4,493) |
| Slow | -1 (-5 to +2) | -59 (-230 to +52) | +19 (-4 to +41) | +1,183 (-2,197 to +4,659) |
| Freezing | +3 (-3 to +9) | +948 (+176 to +1,909) | -1 (-9 to +7) | +268 (-2,399 to +2,623) |
| Crash | -3 (-13 to +8) | -4,045 (-8,459 to -75) | -3 (-7 to +0) | -2,323 (-5,312 to +0) |
| Boot | +7 (-3 to +18) | -1,423 (-4,548 to +760) | +1 (-2 to +5) | +260 (-128 to +907) |
| Disk | -12 (-21 to -4) | +225 (-466 to +1,079) | -20 (-30 to -9) | -653 (-1,841 to +478) |
| Driver | -4 (-14 to +7) | +28 (-13 to +89) | -14 (-30 to +2) | +341 (-730 to +1,415) |
| Wi-Fi | +1 (-7 to +9) | +800 (-762 to +3,113) | +1 (+0 to +3) | +51 (+0 to +154) |
| Battery | -9 (-15 to -4) | -217 (-646 to -1) | +0 (+0 to +0) | +0 (+0 to +0) |

### Mixed against direct, paired difference: F2 logistic regression (default) minus F2 (without the 15 bulk-closed Freezing tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +13 (-11 to +37) | +1,208 (-2,963 to +5,693) | -50 (-81 to -18) | -1,521 (-5,852 to +3,360) |
| Slow | +4 (-1 to +10) | +503 (-10 to +1,369) | -7 (-32 to +18) | -583 (-3,380 to +3,225) |
| Freezing | -5 (-12 to +1) | -676 (-1,626 to +0) | -13 (-21 to -5) | -1,987 (-3,837 to -668) |
| Crash | -9 (-20 to +1) | -916 (-4,029 to +2,322) | +1 (-2 to +5) | +482 (-1,767 to +3,213) |
| Boot | +16 (+3 to +28) | +1,225 (-381 to +2,919) | -1 (-3 to +0) | +0 (+0 to +0) |
| Disk | -4 (-12 to +4) | +111 (-614 to +1,067) | +0 (-6 to +6) | +417 (-303 to +1,233) |
| Driver | +9 (-3 to +22) | +1,124 (-2 to +2,779) | -30 (-49 to -10) | +183 (-1,029 to +1,755) |
| Wi-Fi | +3 (-4 to +10) | -161 (-1,093 to +716) | +0 (-3 to +3) | -32 (-154 to +38) |
| Battery | -1 (-5 to +2) | -1 (-3 to +1) | +0 (+0 to +0) | +0 (+0 to +0) |

### Mixed against direct, paired difference: F3 logistic regression (default) minus F3 (without the 15 bulk-closed Freezing tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -8 (-31 to +15) | -268 (-4,243 to +3,777) | -66 (-100 to -33) | -4,555 (-8,091 to -862) |
| Slow | +0 (-5 to +5) | -24 (-237 to +206) | -13 (-37 to +13) | -1,789 (-4,279 to +669) |
| Freezing | +1 (-4 to +6) | -270 (-963 to +116) | -22 (-34 to -12) | -2,708 (-4,792 to -985) |
| Crash | -8 (-18 to +1) | -343 (-3,540 to +2,960) | +2 (+0 to +5) | +569 (+0 to +1,706) |
| Boot | -2 (-15 to +10) | +592 (-1,089 to +2,232) | -1 (-3 to +0) | -31 (-93 to +0) |
| Disk | -4 (-12 to +4) | -624 (-1,639 to +300) | -5 (-10 to -1) | -396 (-1,031 to -5) |
| Driver | +0 (-12 to +12) | +270 (-512 to +1,360) | -28 (-48 to -8) | -167 (-1,398 to +1,335) |
| Wi-Fi | +5 (-1 to +11) | +132 (+4 to +305) | +0 (-3 to +3) | -32 (-154 to +38) |
| Battery | +0 (-3 to +3) | -1 (-6 to +4) | +1 (+0 to +3) | +0 (+0 to +1) |

### ROC-AUC per issue on the validation rows (raw scores; weighted frame sample; 95% interval from 1,000 resamples of PCs)

| issue | F1 | F2 | A3r | F3 | A4 |
|---|---|---|---|---|---|
| Slow | 0.755 (0.737-0.772) | 0.854 (0.838-0.868) | 0.888 (0.874-0.901) | 0.869 (0.855-0.882) | 0.900 (0.887-0.913) |
| Freezing | 0.586 (0.540-0.628) | 0.680 (0.644-0.715) | 0.719 (0.687-0.749) | 0.687 (0.648-0.722) | 0.716 (0.683-0.749) |
| Crash | 0.706 (0.657-0.757) | 0.770 (0.720-0.816) | 0.829 (0.793-0.861) | 0.776 (0.726-0.824) | 0.833 (0.797-0.864) |
| Boot | 0.693 (0.636-0.746) | 0.810 (0.771-0.846) | 0.845 (0.811-0.874) | 0.820 (0.783-0.855) | 0.849 (0.817-0.877) |
| Disk | 0.786 (0.740-0.831) | 0.870 (0.833-0.901) | 0.909 (0.882-0.935) | 0.870 (0.835-0.903) | 0.910 (0.883-0.934) |
| Driver | 0.769 (0.739-0.799) | 0.917 (0.900-0.934) | 0.930 (0.917-0.943) | 0.923 (0.906-0.940) | 0.936 (0.923-0.949) |
| Wi-Fi | 0.840 (0.805-0.870) | 0.830 (0.794-0.862) | 0.858 (0.824-0.888) | 0.838 (0.801-0.872) | 0.868 (0.834-0.899) |
| Battery | 0.848 (0.807-0.890) | 0.915 (0.881-0.949) | 0.931 (0.885-0.970) | 0.913 (0.878-0.947) | 0.934 (0.888-0.971) |
| mean over the 8 issues | 0.748 | 0.831 | 0.864 | 0.837 | 0.868 |

### Average precision per issue on the validation rows (raw scores; weighted frame sample; 95% interval from 1,000 resamples of PCs)

| issue | F1 | F2 | A3r | F3 | A4 |
|---|---|---|---|---|---|
| Slow | 0.0018 (0.0014-0.0027) | 0.0057 (0.0044-0.0090) | 0.0096 (0.0074-0.0146) | 0.0122 (0.0074-0.0203) | 0.0106 (0.0084-0.0194) |
| Freezing | 0.0002 (0.0001-0.0002) | 0.0002 (0.0002-0.0003) | 0.0003 (0.0002-0.0006) | 0.0076 (0.0003-0.0310) | 0.0004 (0.0002-0.0009) |
| Crash | 0.0002 (0.0001-0.0004) | 0.0003 (0.0002-0.0005) | 0.0008 (0.0003-0.0096) | 0.0005 (0.0003-0.0012) | 0.0005 (0.0003-0.0009) |
| Boot | 0.0002 (0.0001-0.0003) | 0.0003 (0.0002-0.0005) | 0.0004 (0.0003-0.0006) | 0.0004 (0.0002-0.0007) | 0.0004 (0.0003-0.0006) |
| Disk | 0.0019 (0.0011-0.0170) | 0.0090 (0.0054-0.0303) | 0.0139 (0.0091-0.0382) | 0.0337 (0.0161-0.0755) | 0.0277 (0.0158-0.0625) |
| Driver | 0.0014 (0.0007-0.0156) | 0.0057 (0.0040-0.0217) | 0.0061 (0.0041-0.0097) | 0.0130 (0.0051-0.0375) | 0.0084 (0.0056-0.0190) |
| Wi-Fi | 0.0002 (0.0001-0.0004) | 0.0003 (0.0001-0.0012) | 0.0003 (0.0002-0.0005) | 0.0164 (0.0004-0.0503) | 0.0004 (0.0002-0.0008) |
| Battery | 0.0001 (0.0000-0.0007) | 0.0002 (0.0001-0.0004) | 0.0007 (0.0003-0.0017) | 0.0002 (0.0001-0.0004) | 0.0006 (0.0003-0.0015) |
| mean over the 8 issues | 0.0007 | 0.0027 | 0.0040 | 0.0105 | 0.0061 |

### Quick check: logistic regression (default) beside XGBoost on the same inputs (tickets named correctly in the top 3, 1,359 scorable tickets)

| input set | logistic regression top-3 | XGBoost top-3 | difference | relative | top-1 LR / XGBoost | top-3 hours LR / XGBoost | more than 2% better |
|---|---|---|---|---|---|---|---|
| F2 | 1,139 | 1,127 | +12 | +1.06% | 699 / 750 | 85,703 / 85,697 | no |
| F3 | 1,132 | 1,141 | -9 | -0.79% | 696 / 765 | 84,970 / 86,439 | no |

### Early warning on the frame sample: fleet flag each Saturday, 0.1% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 11 (5-19) | 0.8% | 339 | 59.0 | 3.6 |
| F2 | 25 (15-36) | 1.8% | 451 | 134.0 | 3.1 |
| F3 | 60 (43-79) | 4.4% | 1,514 | 321.7 | 3.8 |
| A3r | 33 (21-47) | 2.4% | 62 | 176.9 | 3.7 |
| A4 | 58 (41-76) | 4.3% | 606 | 311.4 | 3.8 |
| rule b (own last 3) | 20 (10-32) | 1.5% | 1,315 | 107.2 | 3.6 |

### Early warning on the frame sample: fleet flag each Saturday, 0.5% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 48 (33-64) | 3.5% | 803 | 51.5 | 3.9 |
| F2 | 115 (92-138) | 8.5% | 1,552 | 123.3 | 3.8 |
| F3 | 176 (145-206) | 13.0% | 3,856 | 188.7 | 3.8 |
| A3r | 178 (147-211) | 13.1% | 1,928 | 190.9 | 3.8 |
| A4 | 178 (147-214) | 13.1% | 2,556 | 190.9 | 3.8 |
| rule b (own last 3) | 67 (50-86) | 4.9% | 1,962 | 71.8 | 3.8 |

### Early warning on the frame sample: fleet flag each Saturday, 1% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 65 (47-83) | 4.8% | 1,301 | 34.9 | 3.9 |
| F2 | 169 (141-200) | 12.4% | 3,671 | 90.6 | 3.8 |
| F3 | 223 (191-256) | 16.4% | 5,732 | 119.6 | 3.8 |
| A3r | 240 (203-276) | 17.7% | 4,156 | 128.7 | 3.8 |
| A4 | 240 (203-280) | 17.7% | 4,240 | 128.7 | 3.8 |
| rule b (own last 3) | 132 (107-159) | 9.7% | 4,013 | 70.8 | 3.8 |

### Early warning on the frame sample: fleet flag each Saturday, 2% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 94 (72-114) | 6.9% | 2,203 | 25.2 | 3.9 |
| F2 | 249 (214-288) | 18.3% | 4,996 | 66.8 | 3.9 |
| F3 | 304 (266-345) | 22.4% | 7,694 | 81.5 | 3.9 |
| A3r | 289 (250-328) | 21.3% | 5,377 | 77.5 | 3.8 |
| A4 | 337 (295-382) | 24.8% | 10,560 | 90.3 | 3.9 |
| rule b (own last 3) | 246 (211-280) | 18.1% | 9,858 | 66.0 | 3.8 |

### Early warning on the frame sample: fleet flag each Saturday, 5% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 133 (109-156) | 9.8% | 2,739 | 14.3 | 3.9 |
| F2 | 329 (290-369) | 24.2% | 7,573 | 35.3 | 3.9 |
| F3 | 387 (345-431) | 28.5% | 11,684 | 41.5 | 3.9 |
| A3r | 378 (335-424) | 27.8% | 10,882 | 40.5 | 3.9 |
| A4 | 423 (377-473) | 31.1% | 13,318 | 45.4 | 3.9 |
| rule b (own last 3) | 265 (230-301) | 19.5% | 9,998 | 28.4 | 3.8 |

### Early warning on the frame sample: split budget (1% of the PCs in total shared by issue)

| method | tickets caught | share of tickets | hours caught | median days of warning |
|---|---|---|---|---|
| F1 | 54 (39-70) | 4.0% | 855 | 3.9 |
| F2 | 161 (132-190) | 11.8% | 1,290 | 3.8 |
| F3 | 205 (171-239) | 15.1% | 5,868 | 3.8 |
| A3r | 213 (179-253) | 15.7% | 2,404 | 3.8 |
| A4 | 221 (184-260) | 16.2% | 2,867 | 3.8 |

### Early warning, whole fleet, totals, 1% of the scorable PCs per week (fleet list)

| setup | alerts | tickets caught | share of tickets | weekly direct A4 | change | hours caught | hours change | caught per 1,000 alerts | expected if the alerts fell on random PCs |
|---|---|---|---|---|---|---|---|---|---|
| weekly direct A4 | 14,460 | 210 (177-244) | 18.6% |  |  | 4,296 |  | 14.5 | 4.2 |
| F1 list | 14,460 | 48 (34-63) | 4.3% | 210 | -162 (-194 to -130) | 1,029 | -3,266 (-5,324 to -1,584) | 3.3 | 2.7 |
| F2 list | 14,460 | 138 (112-167) | 12.2% | 210 | -72 (-103 to -42) | 2,985 | -1,311 (-3,720 to +1,372) | 9.5 | 2.8 |
| F3 list | 14,460 | 190 (160-222) | 16.9% | 210 | -20 (-45 to +6) | 5,118 | +823 (-1,219 to +2,801) | 13.1 | 4.5 |
| triggers alone (20% of the budget) | 2,777 | 0 (0-0) | 0.0% | 210 | -210 (-244 to -177) | 0 | -4,296 (-6,489 to -2,568) | 0.0 | 0.4 |
| F3 list (80%) + daily triggers (20%) | 14,338 | 171 (142-201) | 15.2% | 210 | -39 (-64 to -15) | 4,410 | +114 (-1,819 to +2,121) | 11.9 | 3.7 |
| F2 list (80%) + daily triggers (20%) | 14,331 | 118 (94-146) | 10.5% | 210 | -92 (-121 to -64) | 1,598 | -2,697 (-4,828 to -1,107) | 8.2 | 2.8 |
| triggers alone (whole budget) | 12,736 | 2 (0-5) | 0.2% | 210 | -208 (-242 to -175) | 167 | -4,129 (-6,281 to -2,375) | 0.2 | 2.0 |

### Early warning, whole fleet, totals, 5% of the scorable PCs per week (fleet list)

| setup | alerts | tickets caught | share of tickets | weekly direct A4 | change | hours caught | hours change | caught per 1,000 alerts | expected if the alerts fell on random PCs |
|---|---|---|---|---|---|---|---|---|---|
| weekly direct A4 | 72,305 | 338 (297-380) | 30.0% |  |  | 11,568 |  | 4.7 | 22.0 |
| F1 list | 72,305 | 103 (82-125) | 9.1% | 338 | -235 (-273 to -196) | 2,098 | -9,470 (-13,764 to -5,774) | 1.4 | 16.7 |
| F2 list | 72,305 | 264 (231-305) | 23.4% | 338 | -74 (-107 to -42) | 6,775 | -4,793 (-8,798 to -1,197) | 3.7 | 20.4 |
| F3 list | 72,305 | 312 (275-356) | 27.7% | 338 | -26 (-55 to +0) | 10,272 | -1,296 (-4,908 to +1,515) | 4.3 | 22.3 |
| triggers alone (20% of the budget) | 12,736 | 2 (0-5) | 0.2% | 338 | -336 (-378 to -295) | 167 | -11,401 (-15,820 to -7,760) | 0.2 | 2.0 |
| F3 list (80%) + daily triggers (20%) | 70,245 | 293 (257-333) | 26.0% | 338 | -45 (-74 to -17) | 10,425 | -1,144 (-4,875 to +1,627) | 4.2 | 20.7 |
| F2 list (80%) + daily triggers (20%) | 70,261 | 248 (216-286) | 22.0% | 338 | -90 (-123 to -56) | 6,344 | -5,225 (-9,199 to -1,682) | 3.5 | 17.1 |
| triggers alone (whole budget) | 66,623 | 12 (6-19) | 1.1% | 338 | -326 (-367 to -285) | 743 | -10,825 (-15,269 to -7,062) | 0.2 | 11.6 |

### Early warning, whole fleet, totals, split budget (1% in total, shared by issue)

| setup | alerts | tickets caught | share of tickets | weekly direct A4 | change | hours caught | hours change | caught per 1,000 alerts | expected if the alerts fell on random PCs |
|---|---|---|---|---|---|---|---|---|---|
| weekly direct A4 | 14,459 | 188 (153-224) | 16.7% |  |  | 2,417 |  | 13.0 |  |
| F1 list | 14,459 | 39 (27-52) | 3.5% | 188 | -149 (-184 to -115) | 538 | -1,879 (-3,500 to -591) | 2.7 |  |
| F2 list | 14,459 | 124 (100-152) | 11.0% | 188 | -64 (-89 to -37) | 1,038 | -1,379 (-2,923 to -263) | 8.6 |  |
| F3 list | 14,459 | 175 (143-208) | 15.5% | 188 | -13 (-34 to +8) | 5,447 | +3,030 (+917 to +5,946) | 12.1 |  |

### Early warning per issue, weekly direct A4, 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 210 (177-244) |  | 4,296 | 14,460 | 14.5 |
| Slow | 505 | 112 (90-135) |  | 1,971 | 7,724 | 14.5 |
| Freezing | 90 | 0 (0-0) |  | 0 | 55 | 0.0 |
| Crash | 62 | 0 (0-0) |  | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) |  | 0 | 0 | n/a |
| Disk | 143 | 66 (48-86) |  | 2,312 | 4,618 | 14.3 |
| Driver | 190 | 32 (20-45) |  | 13 | 2,063 | 15.5 |
| Wi-Fi | 45 | 0 (0-0) |  | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) |  | 0 | 0 | n/a |

### Early warning per issue, F1 list, 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 48 (34-63) | -162 (-194 to -130) | 1,029 | 14,460 | 3.3 |
| Slow | 505 | 18 (10-27) | -94 (-116 to -72) | 11 | 2,738 | 6.6 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 23 (13-34) | -43 (-59 to -29) | 1,015 | 10,724 | 2.1 |
| Driver | 190 | 7 (1-15) | -25 (-39 to -11) | 4 | 998 | 7.0 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, F2 list, 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 138 (112-167) | -72 (-103 to -42) | 2,985 | 14,460 | 9.5 |
| Slow | 505 | 37 (25-51) | -75 (-98 to -55) | 21 | 2,466 | 15.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 45 (31-61) | -21 (-33 to -10) | 1,525 | 4,726 | 9.5 |
| Driver | 190 | 56 (38-74) | +24 (+8 to +41) | 1,439 | 7,268 | 7.7 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, F3 list, 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 190 (160-222) | -20 (-45 to +6) | 5,118 | 14,460 | 13.1 |
| Slow | 505 | 97 (76-118) | -15 (-36 to +5) | 3,040 | 8,798 | 11.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 118 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 57 (40-74) | -9 (-19 to +1) | 1,863 | 2,910 | 19.6 |
| Driver | 190 | 36 (24-51) | +4 (-7 to +16) | 216 | 2,560 | 14.1 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 74 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, triggers alone (20% of the budget), 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 0 (0-0) | -210 (-244 to -177) | 0 | 2,777 | 0.0 |
| Slow | 505 | 0 (0-0) | -112 (-135 to -90) | 0 | 486 | 0.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 499 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 0 (0-0) | -66 (-86 to -48) | 0 | 1,045 | 0.0 |
| Driver | 190 | 0 (0-0) | -32 (-45 to -20) | 0 | 191 | 0.0 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 326 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 230 | 0.0 |

### Early warning per issue, F3 list (80%) + daily triggers (20%), 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 171 (142-201) | -39 (-64 to -15) | 4,410 | 14,338 | 11.9 |
| Slow | 505 | 78 (59-97) | -34 (-54 to -15) | 2,331 | 6,483 | 12.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 118 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 499 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 57 (40-74) | -9 (-19 to +1) | 1,863 | 3,862 | 14.8 |
| Driver | 190 | 36 (24-51) | +4 (-7 to +16) | 216 | 2,746 | 13.1 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 400 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 230 | 0.0 |

### Early warning per issue, F2 list (80%) + daily triggers (20%), 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 118 (94-146) | -92 (-121 to -64) | 1,598 | 14,331 | 8.2 |
| Slow | 505 | 37 (25-51) | -75 (-98 to -55) | 21 | 2,946 | 12.6 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 496 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 45 (31-61) | -21 (-33 to -10) | 1,525 | 5,756 | 7.8 |
| Driver | 190 | 36 (22-51) | +4 (-9 to +19) | 53 | 4,579 | 7.9 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 324 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 230 | 0.0 |

### Early warning per issue, triggers alone (whole budget), 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 2 (0-5) | -208 (-242 to -175) | 167 | 12,736 | 0.2 |
| Slow | 505 | 1 (0-3) | -111 (-134 to -89) | 167 | 2,270 | 0.4 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 2,034 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 0 (0-0) | -66 (-86 to -48) | 0 | 5,031 | 0.0 |
| Driver | 190 | 1 (0-3) | -31 (-44 to -19) | 0 | 852 | 1.2 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,309 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,240 | 0.0 |

### Early warning per issue, weekly direct A4, 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 338 (297-380) |  | 11,568 | 72,305 | 4.7 |
| Slow | 505 | 200 (171-234) |  | 6,947 | 42,413 | 4.7 |
| Freezing | 90 | 0 (0-0) |  | 0 | 367 | 0.0 |
| Crash | 62 | 0 (0-0) |  | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) |  | 0 | 1,129 | 0.0 |
| Disk | 143 | 91 (71-114) |  | 3,735 | 14,679 | 6.2 |
| Driver | 190 | 47 (33-64) |  | 886 | 12,819 | 3.7 |
| Wi-Fi | 45 | 0 (0-0) |  | 0 | 10 | 0.0 |
| Battery | 19 | 0 (0-0) |  | 0 | 888 | 0.0 |

### Early warning per issue, F1 list, 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 103 (82-125) | -235 (-273 to -196) | 2,098 | 72,305 | 1.4 |
| Slow | 505 | 41 (29-56) | -159 (-191 to -131) | 106 | 22,046 | 1.9 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 877 | 0.0 |
| Disk | 143 | 37 (24-51) | -54 (-70 to -39) | 1,956 | 20,478 | 1.8 |
| Driver | 190 | 25 (15-35) | -22 (-40 to -5) | 36 | 28,773 | 0.9 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 131 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, F2 list, 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 264 (231-305) | -74 (-107 to -42) | 6,775 | 72,305 | 3.7 |
| Slow | 505 | 118 (97-143) | -82 (-111 to -57) | 2,987 | 34,657 | 3.4 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 66 (49-84) | -25 (-35 to -15) | 2,314 | 9,916 | 6.7 |
| Driver | 190 | 80 (59-103) | +33 (+16 to +50) | 1,474 | 27,732 | 2.9 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, F3 list, 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 312 (275-356) | -26 (-55 to +0) | 10,272 | 72,305 | 4.3 |
| Slow | 505 | 175 (148-205) | -25 (-50 to -2) | 5,749 | 42,203 | 4.1 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 121 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 376 | 0.0 |
| Disk | 143 | 75 (57-95) | -16 (-25 to -8) | 2,873 | 10,686 | 7.0 |
| Driver | 190 | 62 (45-80) | +15 (+0 to +31) | 1,650 | 18,845 | 3.3 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 74 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, triggers alone (20% of the budget), 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 2 (0-5) | -336 (-378 to -295) | 167 | 12,736 | 0.2 |
| Slow | 505 | 1 (0-3) | -199 (-233 to -170) | 167 | 2,270 | 0.4 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 2,034 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 0 (0-0) | -91 (-114 to -71) | 0 | 5,031 | 0.0 |
| Driver | 190 | 1 (0-3) | -46 (-62 to -32) | 0 | 852 | 1.2 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,309 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,240 | 0.0 |

### Early warning per issue, F3 list (80%) + daily triggers (20%), 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 293 (257-333) | -45 (-74 to -17) | 10,425 | 70,245 | 4.2 |
| Slow | 505 | 167 (141-196) | -33 (-58 to -8) | 5,910 | 40,099 | 4.2 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 121 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,910 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 373 | 0.0 |
| Disk | 143 | 75 (57-95) | -16 (-25 to -8) | 2,873 | 15,531 | 4.8 |
| Driver | 190 | 51 (36-68) | +4 (-11 to +19) | 1,642 | 9,620 | 5.3 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,365 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,226 | 0.0 |

### Early warning per issue, F2 list (80%) + daily triggers (20%), 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 248 (216-286) | -90 (-123 to -56) | 6,344 | 70,261 | 3.5 |
| Slow | 505 | 103 (83-126) | -97 (-126 to -71) | 2,580 | 25,849 | 4.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,918 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 65 (48-83) | -26 (-37 to -16) | 2,289 | 14,433 | 4.5 |
| Driver | 190 | 80 (59-102) | +33 (+16 to +50) | 1,474 | 25,555 | 3.1 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,287 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,219 | 0.0 |

### Early warning per issue, triggers alone (whole budget), 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 12 (6-19) | -326 (-367 to -285) | 743 | 66,623 | 0.2 |
| Slow | 505 | 2 (0-5) | -198 (-232 to -170) | 263 | 16,180 | 0.1 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 9,803 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 6 (2-11) | -85 (-107 to -66) | 443 | 23,290 | 0.3 |
| Driver | 190 | 3 (0-6) | -44 (-61 to -29) | 37 | 4,482 | 0.7 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 7,034 | 0.0 |
| Battery | 19 | 1 (0-3) | +1 (+0 to +3) | 0 | 5,834 | 0.2 |

### Early warning per issue, weekly direct A4, split budget (1% in total, shared by issue)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 188 (153-224) |  | 2,417 | 14,459 | 13.0 |
| Slow | 505 | 100 (76-124) |  | 1,086 | 5,324 | 18.8 |
| Freezing | 90 | 0 (0-0) |  | 0 | 1,047 | 0.0 |
| Crash | 62 | 0 (0-0) |  | 0 | 967 | 0.0 |
| Boot | 73 | 1 (0-3) |  | 0 | 897 | 1.1 |
| Disk | 143 | 43 (28-59) |  | 1,314 | 1,351 | 31.8 |
| Driver | 190 | 44 (30-62) |  | 16 | 2,423 | 18.2 |
| Wi-Fi | 45 | 0 (0-0) |  | 0 | 1,726 | 0.0 |
| Battery | 19 | 0 (0-0) |  | 0 | 724 | 0.0 |

### Early warning per issue, F1 list, split budget (1% in total, shared by issue)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 39 (27-52) | -149 (-184 to -115) | 538 | 14,459 | 2.7 |
| Slow | 505 | 22 (13-31) | -78 (-102 to -56) | 14 | 5,324 | 4.1 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,047 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 967 | 0.0 |
| Boot | 73 | 0 (0-0) | -1 (-3 to +0) | 0 | 897 | 0.0 |
| Disk | 143 | 6 (1-12) | -37 (-52 to -23) | 518 | 1,351 | 4.4 |
| Driver | 190 | 11 (4-20) | -33 (-49 to -17) | 5 | 2,423 | 4.5 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,726 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 724 | 0.0 |

### Early warning per issue, F2 list, split budget (1% in total, shared by issue)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 124 (100-152) | -64 (-89 to -37) | 1,038 | 14,459 | 8.6 |
| Slow | 505 | 70 (51-93) | -30 (-47 to -13) | 37 | 5,324 | 13.1 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,047 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 967 | 0.0 |
| Boot | 73 | 0 (0-0) | -1 (-3 to +0) | 0 | 897 | 0.0 |
| Disk | 143 | 25 (15-37) | -18 (-30 to -7) | 953 | 1,351 | 18.5 |
| Driver | 190 | 29 (17-42) | -15 (-31 to +0) | 48 | 2,423 | 12.0 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,726 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 724 | 0.0 |

### Early warning per issue, F3 list, split budget (1% in total, shared by issue)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 175 (143-208) | -13 (-34 to +8) | 5,447 | 14,459 | 12.1 |
| Slow | 505 | 85 (65-106) | -15 (-30 to +1) | 2,315 | 5,324 | 16.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,047 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 967 | 0.0 |
| Boot | 73 | 0 (0-0) | -1 (-3 to +0) | 0 | 897 | 0.0 |
| Disk | 143 | 47 (32-63) | +4 (-6 to +13) | 1,570 | 1,351 | 34.8 |
| Driver | 190 | 38 (26-53) | -6 (-15 to +2) | 37 | 2,423 | 15.7 |
| Wi-Fi | 45 | 5 (1-10) | +5 (+1 to +10) | 1,525 | 1,726 | 2.9 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 724 | 0.0 |

### Days of warning, totals, 1% of the scorable PCs per week (fleet list)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 210 | 3.0 | 3.25 | 11 (5%) | 64 (30%) | 135 (64%) |
| F1 list | 48 | 3.0 | 2.79 | 7 (15%) | 13 (27%) | 28 (58%) |
| F2 list | 138 | 3.0 | 3.05 | 16 (12%) | 31 (22%) | 91 (66%) |
| F3 list | 190 | 3.0 | 3.22 | 14 (7%) | 57 (30%) | 119 (63%) |
| F3 list (80%) + daily triggers (20%) | 171 | 3.0 | 3.20 | 14 (8%) | 52 (30%) | 105 (61%) |
| F2 list (80%) + daily triggers (20%) | 118 | 3.0 | 3.14 | 13 (11%) | 26 (22%) | 79 (67%) |
| triggers alone (whole budget) | 2 | 3.5 | 3.50 | 0 (0%) | 0 (0%) | 2 (100%) |

### Days of warning, totals, 5% of the scorable PCs per week (fleet list)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 338 | 3.0 | 3.43 | 16 (5%) | 93 (28%) | 229 (68%) |
| F1 list | 103 | 3.0 | 3.17 | 9 (9%) | 27 (26%) | 67 (65%) |
| F2 list | 264 | 3.0 | 3.29 | 19 (7%) | 67 (25%) | 178 (67%) |
| F3 list | 312 | 3.0 | 3.41 | 19 (6%) | 86 (28%) | 207 (66%) |
| triggers alone (20% of the budget) | 2 | 3.5 | 3.50 | 0 (0%) | 0 (0%) | 2 (100%) |
| F3 list (80%) + daily triggers (20%) | 293 | 3.0 | 3.39 | 19 (6%) | 78 (27%) | 196 (67%) |
| F2 list (80%) + daily triggers (20%) | 248 | 3.0 | 3.27 | 19 (8%) | 61 (25%) | 168 (68%) |
| triggers alone (whole budget) | 12 | 1.0 | 2.00 | 4 (33%) | 4 (33%) | 4 (33%) |

### Days of warning, totals, split budget (1% in total, shared by issue)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 188 | 3.0 | 3.09 | 13 (7%) | 55 (29%) | 120 (64%) |
| F1 list | 39 | 3.0 | 3.18 | 3 (8%) | 9 (23%) | 27 (69%) |
| F2 list | 124 | 3.0 | 2.85 | 13 (10%) | 39 (31%) | 72 (58%) |
| F3 list | 175 | 3.0 | 3.15 | 14 (8%) | 55 (31%) | 106 (61%) |

### Days of warning per issue, weekly direct A4, 1% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 210 | 3.0 | 11 | 64 | 135 |
| Slow | 112 | 3.0 | 3 | 37 | 72 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 66 | 3.0 | 8 | 18 | 40 |
| Driver | 32 | 3.0 | 0 | 9 | 23 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, F3 list, 1% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 190 | 3.0 | 14 | 57 | 119 |
| Slow | 97 | 3.0 | 4 | 30 | 63 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 57 | 3.0 | 8 | 15 | 34 |
| Driver | 36 | 3.0 | 2 | 12 | 22 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, F3 list (80%) + daily triggers (20%), 1% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 171 | 3.0 | 14 | 52 | 105 |
| Slow | 78 | 3.0 | 4 | 25 | 49 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 57 | 3.0 | 8 | 15 | 34 |
| Driver | 36 | 3.0 | 2 | 12 | 22 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, weekly direct A4, 5% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 338 | 3.0 | 16 | 93 | 229 |
| Slow | 200 | 3.0 | 6 | 59 | 135 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 91 | 3.0 | 10 | 22 | 59 |
| Driver | 47 | 3.0 | 0 | 12 | 35 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, F3 list, 5% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 312 | 3.0 | 19 | 86 | 207 |
| Slow | 175 | 3.0 | 8 | 49 | 118 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 75 | 3.0 | 9 | 18 | 48 |
| Driver | 62 | 3.0 | 2 | 19 | 41 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, F3 list (80%) + daily triggers (20%), 5% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 293 | 3.0 | 19 | 78 | 196 |
| Slow | 167 | 3.0 | 8 | 45 | 114 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 75 | 3.0 | 9 | 18 | 48 |
| Driver | 51 | 3.0 | 2 | 15 | 34 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Trigger thresholds chosen on the training weeks: triggers, 20% of the budget, budget 1% (weekly budget 2,873 alerts)

| family | issue named | training ROC-AUC of that issue | threshold | percentile of the threshold (training days) | allowance (alerts/week) | training alerts/week |
|---|---|---|---|---|---|---|
| CPU and kernel | Slow | 0.503 | 45,666,672 | 99.90 | 47.9 | 47.8 |
| Memory | Slow | 0.507 | 220,166,672 | 99.90 | 47.9 | 47.8 |
| Disk space | Disk | 0.672 | 222,666,672 | 99.90 | 47.9 | 47.7 |
| Disk health | Disk | 0.543 | 163,333,328 | 99.90 | 47.9 | 47.8 |
| Restarts and uptime | Crash | 0.508 | 602,000,000 | 99.90 | 47.9 | 47.8 |
| App crashes and app performance | Disk | 0.687 | 1,412,999,936 | 99.90 | 47.9 | 47.8 |
| Orion events and Windows system log | Crash | 0.513 | 9,492,666,368 | 99.90 | 47.9 | 47.8 |
| Battery | Battery | 0.860 | 265,671,328 | 99.90 | 47.9 | 47.8 |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.618 | 602,166,656 | 99.90 | 47.9 | 47.7 |
| Driver errors and driver changes | Driver | 0.637 | 17,666,666 | 99.90 | 47.9 | 45.9 |
| Graphics card | Disk | 0.623 | 99,330,000 | 99.90 | 47.9 | 47.8 |
| Top processes | Disk | 0.600 | 99,413,336 | 99.90 | 47.9 | 47.8 |

### Trigger thresholds chosen on the training weeks: triggers, 20% of the budget, budget 5% (weekly budget 14,366 alerts)

| family | issue named | training ROC-AUC of that issue | threshold | percentile of the threshold (training days) | allowance (alerts/week) | training alerts/week |
|---|---|---|---|---|---|---|
| CPU and kernel | Slow | 0.503 | 32,333,334 | 99.90 | 239.4 | 236.2 |
| Memory | Slow | 0.507 | 166,166,688 | 99.90 | 239.4 | 239.1 |
| Disk space | Disk | 0.672 | 108,666,664 | 99.90 | 239.4 | 239.2 |
| Disk health | Disk | 0.543 | 38,000,000 | 99.90 | 239.4 | 238.9 |
| Restarts and uptime | Crash | 0.508 | 321,000,000 | 99.90 | 239.4 | 239.3 |
| App crashes and app performance | Disk | 0.687 | 876,000,000 | 99.90 | 239.4 | 239.4 |
| Orion events and Windows system log | Crash | 0.513 | 7,209,666,560 | 99.90 | 239.4 | 238.8 |
| Battery | Battery | 0.860 | 11,188,889 | 99.70 | 239.4 | 239.4 |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.618 | 520,833,344 | 99.90 | 239.4 | 239.0 |
| Driver errors and driver changes | Driver | 0.637 | 11,333,333 | 99.90 | 239.4 | 235.0 |
| Graphics card | Disk | 0.623 | 78,230,000 | 99.90 | 239.4 | 239.4 |
| Top processes | Disk | 0.600 | 60,626,664 | 99.90 | 239.4 | 239.3 |

### Trigger thresholds chosen on the training weeks: triggers, whole budget, budget 1% (weekly budget 2,873 alerts)

| family | issue named | training ROC-AUC of that issue | threshold | percentile of the threshold (training days) | allowance (alerts/week) | training alerts/week |
|---|---|---|---|---|---|---|
| CPU and kernel | Slow | 0.503 | 32,333,334 | 99.90 | 239.4 | 236.2 |
| Memory | Slow | 0.507 | 166,166,688 | 99.90 | 239.4 | 239.1 |
| Disk space | Disk | 0.672 | 108,666,664 | 99.90 | 239.4 | 239.2 |
| Disk health | Disk | 0.543 | 38,000,000 | 99.90 | 239.4 | 238.9 |
| Restarts and uptime | Crash | 0.508 | 321,000,000 | 99.90 | 239.4 | 239.3 |
| App crashes and app performance | Disk | 0.687 | 876,000,000 | 99.90 | 239.4 | 239.4 |
| Orion events and Windows system log | Crash | 0.513 | 7,209,666,560 | 99.90 | 239.4 | 238.8 |
| Battery | Battery | 0.860 | 11,188,889 | 99.70 | 239.4 | 239.4 |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.618 | 520,833,344 | 99.90 | 239.4 | 239.0 |
| Driver errors and driver changes | Driver | 0.637 | 11,333,333 | 99.90 | 239.4 | 235.0 |
| Graphics card | Disk | 0.623 | 78,230,000 | 99.90 | 239.4 | 239.4 |
| Top processes | Disk | 0.600 | 60,626,664 | 99.90 | 239.4 | 239.3 |

### Trigger thresholds chosen on the training weeks: triggers, whole budget, budget 5% (weekly budget 14,366 alerts)

| family | issue named | training ROC-AUC of that issue | threshold | percentile of the threshold (training days) | allowance (alerts/week) | training alerts/week |
|---|---|---|---|---|---|---|
| CPU and kernel | Slow | 0.503 | 19,000,000 | 99.70 | 1,197.1 | 1,188.7 |
| Memory | Slow | 0.507 | 107,500,008 | 99.80 | 1,197.1 | 1,194.3 |
| Disk space | Disk | 0.672 | 23,333,334 | 99.80 | 1,197.1 | 1,192.4 |
| Disk health | Disk | 0.543 | 32,666,666 | 99.60 | 1,197.1 | 1,174.5 |
| Restarts and uptime | Crash | 0.508 | 82,000,000 | 99.70 | 1,197.1 | 1,162.1 |
| App crashes and app performance | Disk | 0.687 | 247,500,000 | 99.80 | 1,197.1 | 1,191.3 |
| Orion events and Windows system log | Crash | 0.513 | 6,576,666,112 | 99.70 | 1,197.1 | 1,197.0 |
| Battery | Battery | 0.860 | 4,560,331 | 99.00 | 1,197.1 | 1,197.1 |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.618 | 312,833,344 | 99.70 | 1,197.1 | 1,197.0 |
| Driver errors and driver changes | Driver | 0.637 | 6,333,334 | 99.80 | 1,197.1 | 1,133.9 |
| Graphics card | Disk | 0.623 | 66,290,000 | 99.80 | 1,197.1 | 1,196.8 |
| Top processes | Disk | 0.600 | 34,413,332 | 99.70 | 1,197.1 | 1,196.9 |

### Triggers by family on the validation weeks: triggers alone (20% of the budget), budget 1%

| family | issue named | alerts raised | tickets caught | hours caught |
|---|---|---|---|---|
| cpu_kernel | Slow | 256 | 0 | 0 |
| memory | Slow | 230 | 0 | 0 |
| disk_space | Disk | 261 | 0 | 0 |
| disk_health | Disk | 393 | 0 | 0 |
| restarts_uptime | Crash | 257 | 0 | 0 |
| app_crash_perf | Disk | 45 | 0 | 0 |
| orion_winlog | Crash | 242 | 0 | 0 |
| battery | Battery | 230 | 0 | 0 |
| network | Wi-Fi | 326 | 0 | 0 |
| drivers | Driver | 191 | 0 | 0 |
| gpu | Disk | 131 | 0 | 0 |
| top_processes | Disk | 215 | 0 | 0 |

### Triggers by family on the validation weeks: F3 list (80%) + daily triggers (20%), budget 1%

| family | issue named | alerts raised | tickets caught | hours caught |
|---|---|---|---|---|
| cpu_kernel | Slow | 256 | 0 | 0 |
| memory | Slow | 229 | 0 | 0 |
| disk_space | Disk | 258 | 0 | 0 |
| disk_health | Disk | 393 | 0 | 0 |
| restarts_uptime | Crash | 256 | 0 | 0 |
| app_crash_perf | Disk | 43 | 0 | 0 |
| orion_winlog | Crash | 243 | 0 | 0 |
| battery | Battery | 230 | 0 | 0 |
| network | Wi-Fi | 326 | 0 | 0 |
| drivers | Driver | 191 | 0 | 0 |
| gpu | Disk | 131 | 0 | 0 |
| top_processes | Disk | 214 | 0 | 0 |

### Triggers by family on the validation weeks: triggers alone (20% of the budget), budget 5%

| family | issue named | alerts raised | tickets caught | hours caught |
|---|---|---|---|---|
| cpu_kernel | Slow | 1,274 | 1 | 167 |
| memory | Slow | 996 | 0 | 0 |
| disk_space | Disk | 982 | 0 | 0 |
| disk_health | Disk | 1,911 | 0 | 0 |
| restarts_uptime | Crash | 1,150 | 0 | 0 |
| app_crash_perf | Disk | 184 | 0 | 0 |
| orion_winlog | Crash | 884 | 0 | 0 |
| battery | Battery | 1,240 | 0 | 0 |
| network | Wi-Fi | 1,309 | 0 | 0 |
| drivers | Driver | 852 | 1 | 0 |
| gpu | Disk | 1,074 | 0 | 0 |
| top_processes | Disk | 880 | 0 | 0 |

### Triggers by family on the validation weeks: F3 list (80%) + daily triggers (20%), budget 5%

| family | issue named | alerts raised | tickets caught | hours caught |
|---|---|---|---|---|
| cpu_kernel | Slow | 1,262 | 1 | 167 |
| memory | Slow | 997 | 0 | 0 |
| disk_space | Disk | 952 | 0 | 0 |
| disk_health | Disk | 1,910 | 0 | 0 |
| restarts_uptime | Crash | 1,028 | 0 | 0 |
| app_crash_perf | Disk | 160 | 0 | 0 |
| orion_winlog | Crash | 882 | 0 | 0 |
| battery | Battery | 1,226 | 0 | 0 |
| network | Wi-Fi | 1,294 | 0 | 0 |
| drivers | Driver | 793 | 1 | 0 |
| gpu | Disk | 1,052 | 0 | 0 |
| top_processes | Disk | 844 | 0 | 0 |

### Alerts raised per validation week (W32-W36) by source

| setup | budget | source | week 1 | week 2 | week 3 | week 4 | week 5 |
|---|---|---|---|---|---|---|---|
| F1 list | 1 | Saturday list | 2898 | 2896 | 2890 | 2886 | 2890 |
| F1 list | 5 | Saturday list | 14491 | 14481 | 14450 | 14432 | 14451 |
| F2 list | 1 | Saturday list | 2898 | 2896 | 2890 | 2886 | 2890 |
| F2 list | 5 | Saturday list | 14491 | 14481 | 14450 | 14432 | 14451 |
| F2 list (80%) + daily triggers (20%) | 1 | Saturday list | 2318 | 2317 | 2312 | 2309 | 2312 |
| F2 list (80%) + daily triggers (20%) | 1 | trigger | 580 | 575 | 513 | 548 | 547 |
| F2 list (80%) + daily triggers (20%) | 5 | Saturday list | 11593 | 11585 | 11560 | 11546 | 11561 |
| F2 list (80%) + daily triggers (20%) | 5 | trigger | 2898 | 2687 | 2323 | 2233 | 2275 |
| F3 list | 1 | Saturday list | 2898 | 2896 | 2890 | 2886 | 2890 |
| F3 list | 5 | Saturday list | 14491 | 14481 | 14450 | 14432 | 14451 |
| F3 list (80%) + daily triggers (20%) | 1 | Saturday list | 2318 | 2317 | 2312 | 2309 | 2312 |
| F3 list (80%) + daily triggers (20%) | 1 | trigger | 580 | 578 | 513 | 548 | 551 |
| F3 list (80%) + daily triggers (20%) | 5 | Saturday list | 11593 | 11585 | 11560 | 11546 | 11561 |
| F3 list (80%) + daily triggers (20%) | 5 | trigger | 2898 | 2682 | 2318 | 2229 | 2273 |
| triggers alone (20% of the budget) | 1 | trigger | 580 | 579 | 515 | 550 | 553 |
| triggers alone (20% of the budget) | 5 | trigger | 2898 | 2771 | 2406 | 2300 | 2361 |
| triggers alone (whole budget) | 1 | trigger | 2898 | 2771 | 2406 | 2300 | 2361 |
| triggers alone (whole budget) | 5 | trigger | 14491 | 14235 | 12511 | 12299 | 13087 |

### The "why" families against the ticket's issue: F1 list @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 48 | 22 (46%) | 13 (27%) | 46% | 22% |
| Slow | 18 | 9 (50%) | 2 (11%) | 50% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 23 | 11 (48%) | 10 (43%) | 48% | 17% |
| Driver | 7 | 2 (29%) | 1 (14%) | 29% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F2 list @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 138 | 46 (33%) | 35 (25%) | 33% | 21% |
| Slow | 37 | 12 (32%) | 5 (14%) | 32% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 45 | 17 (38%) | 16 (36%) | 38% | 17% |
| Driver | 56 | 17 (30%) | 14 (25%) | 30% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F3 list @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 190 | 65 (34%) | 39 (21%) | 34% | 24% |
| Slow | 97 | 35 (36%) | 14 (14%) | 36% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 57 | 19 (33%) | 16 (28%) | 33% | 17% |
| Driver | 36 | 11 (31%) | 9 (25%) | 31% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F1 list @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 103 | 36 (35%) | 20 (19%) | 35% | 23% |
| Slow | 41 | 15 (37%) | 3 (7%) | 37% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 37 | 11 (30%) | 10 (27%) | 30% | 17% |
| Driver | 25 | 10 (40%) | 7 (28%) | 40% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F2 list @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 264 | 99 (38%) | 66 (25%) | 38% | 23% |
| Slow | 118 | 49 (42%) | 23 (19%) | 42% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 66 | 22 (33%) | 19 (29%) | 33% | 17% |
| Driver | 80 | 28 (35%) | 24 (30%) | 35% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F3 list @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 312 | 100 (32%) | 62 (20%) | 32% | 25% |
| Slow | 175 | 59 (34%) | 27 (15%) | 34% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 75 | 23 (31%) | 20 (27%) | 31% | 17% |
| Driver | 62 | 18 (29%) | 15 (24%) | 29% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: triggers alone (20% of the budget) @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 0 |  |  |  |  |
| Slow | 0 |  |  |  | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 0 |  |  |  | 17% |
| Driver | 0 |  |  |  | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F3 list (80%) + daily triggers (20%) @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 171 | 64 (37%) | 38 (22%) | 37% | 24% |
| Slow | 78 | 34 (44%) | 13 (17%) | 44% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 57 | 19 (33%) | 16 (28%) | 33% | 17% |
| Driver | 36 | 11 (31%) | 9 (25%) | 31% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F2 list (80%) + daily triggers (20%) @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 118 | 45 (38%) | 34 (29%) | 38% | 21% |
| Slow | 37 | 12 (32%) | 5 (14%) | 32% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 45 | 17 (38%) | 16 (36%) | 38% | 17% |
| Driver | 36 | 16 (44%) | 13 (36%) | 44% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: triggers alone (whole budget) @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 2 | 2 (100%) | 2 (100%) | 100% | 24% |
| Slow | 1 | 1 (100%) | 1 (100%) | 100% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 0 |  |  |  | 17% |
| Driver | 1 | 1 (100%) | 1 (100%) | 100% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: triggers alone (20% of the budget) @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 2 | 2 (100%) | 2 (100%) | 100% | 24% |
| Slow | 1 | 1 (100%) | 1 (100%) | 100% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 0 |  |  |  | 17% |
| Driver | 1 | 1 (100%) | 1 (100%) | 100% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F3 list (80%) + daily triggers (20%) @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 293 | 97 (33%) | 61 (21%) | 33% | 25% |
| Slow | 167 | 59 (35%) | 28 (17%) | 35% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 75 | 23 (31%) | 20 (27%) | 31% | 17% |
| Driver | 51 | 15 (29%) | 13 (25%) | 29% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F2 list (80%) + daily triggers (20%) @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 248 | 95 (38%) | 65 (26%) | 38% | 23% |
| Slow | 103 | 45 (44%) | 22 (21%) | 44% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 65 | 22 (34%) | 19 (29%) | 34% | 17% |
| Driver | 80 | 28 (35%) | 24 (30%) | 35% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: triggers alone (whole budget) @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 12 | 11 (92%) | 10 (83%) | 100% | 19% |
| Slow | 2 | 1 (50%) | 1 (50%) | 100% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 6 | 6 (100%) | 5 (83%) | 100% | 17% |
| Driver | 3 | 3 (100%) | 3 (100%) | 100% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 1 | 1 (100%) | 1 (100%) | 100% | 17% |

### The "why" families against the alert's own named issue (all alerts, caught or not)

| setup | alerts | top-2 why includes a family related to the alert's own issue |
|---|---|---|
| F1 list @ 1% | 14,460 | 34.9% |
| F2 list @ 1% | 14,460 | 28.3% |
| F3 list @ 1% | 14,460 | 32.1% |
| F1 list @ 5% | 72,305 | 34.1% |
| F2 list @ 5% | 72,305 | 28.8% |
| F3 list @ 5% | 72,305 | 27.5% |
| triggers alone (20% of the budget) @ 1% | 2,777 | 74.6% |
| F3 list (80%) + daily triggers (20%) @ 1% | 14,338 | 42.0% |
| F2 list (80%) + daily triggers (20%) @ 1% | 14,331 | 38.0% |
| triggers alone (whole budget) @ 1% | 12,736 | 70.6% |
| triggers alone (20% of the budget) @ 5% | 12,736 | 70.6% |
| F3 list (80%) + daily triggers (20%) @ 5% | 70,245 | 34.1% |
| F2 list (80%) + daily triggers (20%) @ 5% | 70,261 | 36.7% |
| triggers alone (whole budget) @ 5% | 66,623 | 75.8% |

## 9. Time and disk

Compute (about 17 min): family scores of the whole fleet 11 min (14 tables, 105 days, 317,948 PCs); PROFILE and HISTORY of the five Saturdays 12 s; the five fusion runs 21 + 35 + 47 + 26 + 48 s (48 fits each, including the whole-fleet scoring of 1.45 million PC-Saturdays, 3 s); frame tables 113 s; whole-fleet simulation and tables 66 s (twice: the second run added the random-chance column and the "why" for the lists alone); step-19 files 10 s. About 33 min of wall-clock from the first file written to the last table, plus the reading of the earlier steps before it. Disk: the family scores 1.6 GB (`results/mixed_v1/scores/`, kept: the training days are needed to choose the triggers again and take 11 min to rebuild), the whole-fleet Saturday scores 0.29 GB, the step-19 files 27 MB, the runs 40 MB. Free disk: 36.7 GB before the first run, 33.9 GB at the end (never under 33 GB; floor 20 GB).

## 10. Temp files deleted

Deleted: the DuckDB spill folder `results/mixed_v1/_tmp` (empty or nearly so; removed before the Saturday step), the numba cache files of the new detector (`src/ew/algos/detector/__pycache__/*.nbi, *.nbc`) and the `__pycache__` of `src/ew/mixed`, and the scratch scripts, the log of the family-score pass and the draft pieces of this file in the session scratchpad (39 files, 0.9 MB in all). Freed: 0.9 MB (0.001 GB), because the heavy steps wrote no large temp files; the family scores (1.6 GB) are a result, not a temp file, and are kept. Not deleted: the scratchpad of earlier sessions (not mine).
