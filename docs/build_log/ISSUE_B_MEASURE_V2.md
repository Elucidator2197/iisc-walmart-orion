# Issue B, measure v2: alert-based success and time saved (validation W32-W36)

Written for the project team. Everything is computed by `src/ew/issue_b/measure_v2.py` from the saved round 1 validation predictions of the best random forest, XGBoost and logistic regression settings (random_forest: max_depth=8, min_samples_leaf=5, n_estimators=500 | core_events | week; xgboost: learning_rate=0.03, max_depth=3, n_estimators=500 | core_events | week; logistic_regression: C=1 | core_events | week); nothing was retrained and no stored result, config or code was changed. Tables as CSV: reports/issue_b_measure_v2/ and docs/build_log/ISSUE_B_MEASURE_V2.csv (every set x budget). Only W32-W36 tickets and rows are used.

## 1. How the numbers are made

- **Windows.** Saturdays S of W32-W36 (8 Aug to 5 Sep 2026). Window of S = tickets opened from S 00:00 up to but not including S+7 days. This is exactly the round 1 assignment (latest Saturday on or before the opening), so each ticket is in one window. Tickets = population P tickets of the 8 issues: **1,787** in the windows, **1,345** of them on a PC that has a row (eligible: registry population, 7 days with readings in the window); a ticket that fits two issues carries both. Hours = resolved minus opened, capped at 7 days (168 h): **57,784.1 h** for all 1,787 tickets; 119 tickets (88 of those with a row) have no resolved time and count 0.
- **Alerts.** Every PC with a row gets one candidate alert on S: its highest-scored issue. The B candidates with the highest score are the alerts of that week. Budgets B = 50, 100, 250, 500, 1000 a week (a finer grid is in the CSV); all alert counts below are for the **5 weeks together** (5 x B). Two score scales: **raw** (the model's probability) and **per training rate** (probability divided by the issue's rate in the training block: the weighted share of training PC-Saturdays with a ticket of the issue, from 0.00004 for Battery to 0.0011 for Slow).
- **RIGHT / RIGHT-PC / CAUGHT** exactly as in the brief: RIGHT = the PC opens a ticket of the named issue in the window; RIGHT-PC = any of the 8 issues; a ticket is CAUGHT if the alert on its PC on its Saturday names one of its issues. Issue accuracy = RIGHT / RIGHT-PC.
- **Fleet counts are estimates, not exact.** The saved rows hold every case row (weight 1) and, for healthy PCs, a weighted sample (weight = healthy PCs of the stratum / rows kept, 3.7 to 24.5). Alerts are therefore taken as the top rows until the **cumulative weight reaches B** (the last row taken in part), and RIGHT, caught and hours are weighted sums. Limits: (a) the weights add up to about 280,278-281,041 PCs a Saturday, about 3% fewer than the eligible fleet, because healthy PCs whose number of days with readings had no case have no row (they cannot raise alerts here); (b) PCs with only an excluded-hardware ticket (about 0.3% of the PCs) have no row either; (c) with a weight of about 10 per healthy row the granularity at B = 50 is coarse. Because every case row is exact, caught tickets and hours are exact for a given alert set; precision depends on how many healthy PCs sit above the cut-off. The sampling error is given by **resampling PCs 1,000 times** (Poisson(1) multiplicity per PC, seed 7, the whole selection repeated in each resample): section 6.
- **Reference rules**, information before S only: **r1** = eligible PCs with a ticket of the 8 issues in the 28 days before S, most recent first, naming the issue of that ticket (the first of its issues in training-block order if it has two); exact, no sample (1,051-1,293 candidates a Saturday). **r2** = random PCs naming the most common training issue (Slow / unresponsive); **r3** = random PCs with a random issue. For r2 and r3 the table gives the **expected** values (every PC is alerted with probability B / eligible PCs), which is what a random draw with seed 7 averages to.

## 2. Reproduction check

| item | value |
|---|---|
| tickets in the windows (P, 8 issues, opened from the first Saturday to before the last Saturday + 7 days) | 1787 |
| of them with a row (PC eligible) | 1345 |
| round 1 validation tickets / with a row | 1787 / 1345 |
| top-3 right-issue rate, random forest, rebuilt from the saved predictions | 0.8409 |
| round 1 total resolution hours of the scored tickets (uncapped) | 86957.2 |
| same tickets, hours capped at 7 days | 44969.1 |
| all window tickets, hours capped at 7 days | 57784.1 |
| all window tickets, hours uncapped | 104998.9 |
| tickets without a resolved time (all / with a row) | 119 / 88 |

The windows of this measure are the same as round 1's, so the ticket counts are identical (1,787 tickets, 1,345 with a row); the random forest top-3 rate 0.841 and 86,957 h (uncapped, scored tickets) are reproduced from the saved predictions. What is new is the cap at 7 days (44,969 h for the 1,345 scored tickets, 57,784 h for all 1,787) and the denominators 'all tickets' and 'tickets with a row'.

## 3. Main table: budgets 100, 250 and 1000 a week (5 weeks together)

Tickets in the windows 1,787 (with a row 1,345); total hours (cap 7 days) 57,784.1. recall_all = caught / all tickets, recall_with_row = caught / tickets whose PC has a row; hours_share = hours caught / all hours; net hours = hours caught - alerts x minutes per alert (15, 30, 60).

| set | budget | alerts | right_alerts | precision | right_pc_share | tickets_caught | recall_all | recall_with_row | hours_caught | hours_share | net_hours_15min | net_hours_30min | net_hours_60min | issue_accuracy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| logistic_regression | per training rate | 100 | 500.0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | -125.0 | -250.0 | -500.0 |  |
| logistic_regression | raw | 100 | 500.0 | 0.000 | 0.000 | 0.002 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | -125.0 | -250.0 | -500.0 | 0.000 |
| r1 own tickets, previous 28 days | 100 | 500.0 | 14.0 | 0.028 | 0.034 | 16.0 | 0.009 | 0.012 | 350.7 | 0.006 | 225.7 | 100.7 | -149.3 | 0.824 |
| r2 random PCs, Slow | 100 | 500.0 | 0.214 | 0.000 | 0.001 | 0.222 | 0.000 | 0.000 | 5.888 | 0.000 | -119.1 | -244.1 | -494.1 | 0.471 |
| r3 random PCs, random issue | 100 | 500.0 | 0.064 | 0.000 | 0.001 | 0.066 | 0.000 | 0.000 | 2.225 | 0.000 | -122.8 | -247.8 | -497.8 | 0.140 |
| random_forest | per training rate | 100 | 500.0 | 0.000 | 0.000 | 0.004 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | -125.0 | -250.0 | -500.0 | 0.000 |
| random_forest | raw | 100 | 500.0 | 8.817 | 0.018 | 0.022 | 9.817 | 0.005 | 0.007 | 167.1 | 0.003 | 42.1 | -82.9 | -332.9 | 0.815 |
| xgboost | per training rate | 100 | 500.0 | 0.000 | 0.000 | 0.002 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | -125.0 | -250.0 | -500.0 | 0.000 |
| xgboost | raw | 100 | 500.0 | 14.5 | 0.029 | 0.031 | 18.0 | 0.010 | 0.013 | 371.5 | 0.006 | 246.5 | 121.5 | -128.5 | 0.936 |
| logistic_regression | per training rate | 250 | 1,250.0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | -312.5 | -625.0 | -1,250.0 |  |
| logistic_regression | raw | 250 | 1,250.0 | 0.000 | 0.000 | 0.002 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | -312.5 | -625.0 | -1,250.0 | 0.000 |
| r1 own tickets, previous 28 days | 250 | 1,250.0 | 29.0 | 0.023 | 0.031 | 32.0 | 0.018 | 0.024 | 458.3 | 0.008 | 145.8 | -166.7 | -791.7 | 0.744 |
| r2 random PCs, Slow | 250 | 1,250.0 | 0.536 | 0.000 | 0.001 | 0.556 | 0.000 | 0.000 | 14.7 | 0.000 | -297.8 | -610.3 | -1,235.3 | 0.471 |
| r3 random PCs, random issue | 250 | 1,250.0 | 0.159 | 0.000 | 0.001 | 0.165 | 0.000 | 0.000 | 5.563 | 0.000 | -306.9 | -619.4 | -1,244.4 | 0.140 |
| random_forest | per training rate | 250 | 1,250.0 | 0.000 | 0.000 | 0.006 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | -312.5 | -625.0 | -1,250.0 | 0.000 |
| random_forest | raw | 250 | 1,250.0 | 16.0 | 0.013 | 0.014 | 17.0 | 0.010 | 0.013 | 493.5 | 0.009 | 181.0 | -131.5 | -756.5 | 0.889 |
| xgboost | per training rate | 250 | 1,250.0 | 0.000 | 0.000 | 0.005 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | -312.5 | -625.0 | -1,250.0 | 0.000 |
| xgboost | raw | 250 | 1,250.0 | 33.0 | 0.026 | 0.033 | 38.0 | 0.021 | 0.028 | 580.3 | 0.010 | 267.8 | -44.7 | -669.7 | 0.805 |
| logistic_regression | per training rate | 1000 | 5,000.0 | 1.000 | 0.000 | 0.002 | 1.000 | 0.001 | 0.001 | 101.2 | 0.002 | -1,148.8 | -2,398.8 | -4,898.8 | 0.111 |
| logistic_regression | raw | 1000 | 5,000.0 | 1.000 | 0.000 | 0.002 | 1.000 | 0.001 | 0.001 | 101.2 | 0.002 | -1,148.8 | -2,398.8 | -4,898.8 | 0.111 |
| r1 own tickets, previous 28 days | 1000 | 5,000.0 | 80.0 | 0.016 | 0.021 | 85.0 | 0.048 | 0.063 | 1,741.9 | 0.030 | 491.9 | -758.1 | -3,258.1 | 0.755 |
| r2 random PCs, Slow | 1000 | 5,000.0 | 2.144 | 0.000 | 0.001 | 2.223 | 0.001 | 0.002 | 58.9 | 0.001 | -1,191.1 | -2,441.1 | -4,941.1 | 0.471 |
| r3 random PCs, random issue | 1000 | 5,000.0 | 0.637 | 0.000 | 0.001 | 0.660 | 0.000 | 0.000 | 22.3 | 0.000 | -1,227.7 | -2,477.7 | -4,977.7 | 0.140 |
| random_forest | per training rate | 1000 | 5,000.0 | 2.000 | 0.000 | 0.006 | 2.000 | 0.001 | 0.001 | 0.999 | 0.000 | -1,249.0 | -2,499.0 | -4,999.0 | 0.065 |
| random_forest | raw | 1000 | 5,000.0 | 64.0 | 0.013 | 0.019 | 67.0 | 0.037 | 0.050 | 1,478.6 | 0.026 | 228.6 | -1,021.4 | -3,521.4 | 0.688 |
| xgboost | per training rate | 1000 | 5,000.0 | 1.000 | 0.000 | 0.006 | 1.000 | 0.001 | 0.001 | 0.134 | 0.000 | -1,249.9 | -2,499.9 | -4,999.9 | 0.031 |
| xgboost | raw | 1000 | 5,000.0 | 87.0 | 0.017 | 0.024 | 93.0 | 0.052 | 0.069 | 1,342.1 | 0.023 | 92.1 | -1,157.9 | -3,657.9 | 0.729 |

The other budgets (50 and 500) and the finer grid are in `reports/issue_b_measure_v2/t1_alerts_precision.csv`, `t2_tickets_recall.csv`, `t3_hours.csv`, `t4_issue_accuracy.csv` and the full CSV.

## 4. Budget with the largest net hours

Among the five budgets, and on the finer grid (25 to 5,000). Net hours at 15, 30 and 60 minutes per alert.

| set | minutes_per_alert | best of the 5 budgets | net hours there | best on the finer grid | net hours there (grid) |
|---|---|---|---|---|---|
| random_forest | raw | 15 | 1000 | 228.6 | 350 | 250.8 |
| random_forest | raw | 30 | 50 | 6.856 | 25 | 69.4 |
| random_forest | raw | 60 | 50 | -118.1 | 25 | 6.856 |
| random_forest | per training rate | 15 | 50 | -62.5 | 25 | -31.2 |
| random_forest | per training rate | 30 | 50 | -125.0 | 25 | -62.5 |
| random_forest | per training rate | 60 | 50 | -250.0 | 25 | -125.0 |
| xgboost | raw | 15 | 250 | 267.8 | 150 | 376.0 |
| xgboost | raw | 30 | 100 | 121.5 | 150 | 188.5 |
| xgboost | raw | 60 | 50 | -107.8 | 25 | -22.6 |
| xgboost | per training rate | 15 | 50 | -62.5 | 25 | -31.2 |
| xgboost | per training rate | 30 | 50 | -125.0 | 25 | -62.5 |
| xgboost | per training rate | 60 | 50 | -250.0 | 25 | -125.0 |
| logistic_regression | raw | 15 | 50 | -62.5 | 25 | -31.2 |
| logistic_regression | raw | 30 | 50 | -125.0 | 25 | -62.5 |
| logistic_regression | raw | 60 | 50 | -250.0 | 25 | -125.0 |
| logistic_regression | per training rate | 15 | 50 | -62.5 | 25 | -31.2 |
| logistic_regression | per training rate | 30 | 50 | -125.0 | 25 | -62.5 |
| logistic_regression | per training rate | 60 | 50 | -250.0 | 25 | -125.0 |
| r1 own tickets, previous 28 days | 15 | 500 | 608.6 | 500 | 608.6 |
| r1 own tickets, previous 28 days | 30 | 100 | 100.7 | 100 | 100.7 |
| r1 own tickets, previous 28 days | 60 | 100 | -149.3 | 25 | -125.0 |
| r2 random PCs, Slow | 15 | 50 | -59.6 | 25 | -29.8 |
| r2 random PCs, Slow | 30 | 50 | -122.1 | 25 | -61.0 |
| r2 random PCs, Slow | 60 | 50 | -247.1 | 25 | -123.5 |
| r3 random PCs, random issue | 15 | 50 | -61.4 | 25 | -30.7 |
| r3 random PCs, random issue | 30 | 50 | -123.9 | 25 | -61.9 |
| r3 random PCs, random issue | 60 | 50 | -248.9 | 25 | -124.4 |

## 5. Per issue at B = 250 (5 weeks together)

**xgboost | raw**

| issue | alerts_naming_it | right_alerts | tickets_of_issue_in_windows | tickets_caught | hours_total | hours_caught |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 350.6 | 17.0 | 787.0 | 20.0 | 21,747.8 | 8.221 |
| Freezing / hanging | 0.000 | 0.000 | 227.0 | 0.000 | 11,437.3 | 0.000 |
| Crash / blue screen / restart | 0.000 | 0.000 | 143.0 | 0.000 | 8,929.7 | 0.000 |
| Boot / power | 0.000 | 0.000 | 180.0 | 0.000 | 5,714.7 | 0.000 |
| Disk space / storage | 864.6 | 16.0 | 204.0 | 18.0 | 8,544.1 | 572.1 |
| Driver reinstall | 11.9 | 0.000 | 261.0 | 0.000 | 2,503.1 | 0.000 |
| Wi-Fi | 0.000 | 0.000 | 112.0 | 0.000 | 4,418.5 | 0.000 |
| Battery / charger | 22.9 | 0.000 | 39.0 | 0.000 | 890.2 | 0.000 |

**random_forest | raw**

| issue | alerts_naming_it | right_alerts | tickets_of_issue_in_windows | tickets_caught | hours_total | hours_caught |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 0.000 | 0.000 | 787.0 | 0.000 | 21,747.8 | 0.000 |
| Freezing / hanging | 0.000 | 0.000 | 227.0 | 0.000 | 11,437.3 | 0.000 |
| Crash / blue screen / restart | 0.000 | 0.000 | 143.0 | 0.000 | 8,929.7 | 0.000 |
| Boot / power | 0.000 | 0.000 | 180.0 | 0.000 | 5,714.7 | 0.000 |
| Disk space / storage | 1,235.7 | 16.0 | 204.0 | 17.0 | 8,544.1 | 493.5 |
| Driver reinstall | 0.000 | 0.000 | 261.0 | 0.000 | 2,503.1 | 0.000 |
| Wi-Fi | 0.000 | 0.000 | 112.0 | 0.000 | 4,418.5 | 0.000 |
| Battery / charger | 14.3 | 0.000 | 39.0 | 0.000 | 890.2 | 0.000 |

**r1 own tickets, previous 28 days**

| issue | alerts_naming_it | right_alerts | tickets_of_issue_in_windows | tickets_caught | hours_total | hours_caught |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 577.0 | 18.0 | 787.0 | 20.0 | 21,747.8 | 252.1 |
| Freezing / hanging | 94.0 | 1.000 | 227.0 | 1.000 | 11,437.3 | 0.242 |
| Crash / blue screen / restart | 75.0 | 0.000 | 143.0 | 0.000 | 8,929.7 | 0.000 |
| Boot / power | 74.0 | 2.000 | 180.0 | 2.000 | 5,714.7 | 168.1 |
| Disk space / storage | 153.0 | 3.000 | 204.0 | 3.000 | 8,544.1 | 35.5 |
| Driver reinstall | 211.0 | 5.000 | 261.0 | 6.000 | 2,503.1 | 2.376 |
| Wi-Fi | 46.0 | 0.000 | 112.0 | 0.000 | 4,418.5 | 0.000 |
| Battery / charger | 20.0 | 0.000 | 39.0 | 0.000 | 890.2 | 0.000 |

Average precision per issue over all validation rows (weighted; the label is a ticket of the issue in the window of the row's Saturday; independent of the alert scale):

| issue | logistic_regression | random_forest | xgboost |
|---|---|---|---|
| Battery / charger | 0.000 | 0.000 | 0.000 |
| Boot / power | 0.000 | 0.000 | 0.000 |
| Crash / blue screen / restart | 0.000 | 0.000 | 0.000 |
| Disk space / storage | 0.003 | 0.009 | 0.015 |
| Driver reinstall | 0.001 | 0.003 | 0.004 |
| Freezing / hanging | 0.000 | 0.000 | 0.000 |
| Slow / unresponsive | 0.002 | 0.007 | 0.007 |
| Wi-Fi | 0.000 | 0.000 | 0.000 |

Per-issue tables of every other set are in `t5_per_issue_B250.csv`.

## 6. 95% intervals at B = 250 (resampling PCs, 1,000 resamples)

| set | measure | point | ci_low | ci_high |
|---|---|---|---|---|
| random_forest | raw | precision | 0.013 | 0.006 | 0.021 |
| random_forest | raw | recall_with_row | 0.013 | 0.006 | 0.020 |
| random_forest | raw | hours_share | 0.009 | 0.002 | 0.017 |
| random_forest | raw | issue_accuracy | 0.889 | 0.667 | 1.000 |
| random_forest | per training rate | precision | 0.000 | 0.000 | 0.000 |
| random_forest | per training rate | recall_with_row | 0.000 | 0.000 | 0.000 |
| random_forest | per training rate | hours_share | 0.000 | 0.000 | 0.000 |
| random_forest | per training rate | issue_accuracy | 0.000 | 0.000 | 0.000 |
| xgboost | raw | precision | 0.026 | 0.017 | 0.036 |
| xgboost | raw | recall_with_row | 0.028 | 0.018 | 0.039 |
| xgboost | raw | hours_share | 0.010 | 0.004 | 0.019 |
| xgboost | raw | issue_accuracy | 0.805 | 0.643 | 0.917 |
| xgboost | per training rate | precision | 0.000 | 0.000 | 0.000 |
| xgboost | per training rate | recall_with_row | 0.000 | 0.000 | 0.000 |
| xgboost | per training rate | hours_share | 0.000 | 0.000 | 0.000 |
| xgboost | per training rate | issue_accuracy | 0.000 | 0.000 | 0.000 |
| logistic_regression | raw | precision | 0.000 | 0.000 | 0.000 |
| logistic_regression | raw | recall_with_row | 0.000 | 0.000 | 0.000 |
| logistic_regression | raw | hours_share | 0.000 | 0.000 | 0.000 |
| logistic_regression | raw | issue_accuracy | 0.000 | 0.000 | 0.000 |
| logistic_regression | per training rate | precision | 0.000 | 0.000 | 0.001 |
| logistic_regression | per training rate | recall_with_row | 0.000 | 0.000 | 0.001 |
| logistic_regression | per training rate | hours_share | 0.000 | 0.000 | 0.002 |
| logistic_regression | per training rate | issue_accuracy |  | 0.000 | 1.000 |
| r1 own tickets, previous 28 days | precision | 0.023 | 0.015 | 0.033 |
| r1 own tickets, previous 28 days | recall_with_row | 0.024 | 0.015 | 0.034 |
| r1 own tickets, previous 28 days | hours_share | 0.008 | 0.001 | 0.019 |
| r1 own tickets, previous 28 days | issue_accuracy | 0.744 | 0.605 | 0.870 |
| r2 random PCs, Slow | precision | 0.000 | 0.000 | 0.000 |
| r2 random PCs, Slow | recall_with_row | 0.000 | 0.000 | 0.000 |
| r2 random PCs, Slow | hours_share | 0.000 | 0.000 | 0.000 |
| r2 random PCs, Slow | issue_accuracy | 0.471 | 0.443 | 0.499 |
| r3 random PCs, random issue | precision | 0.000 | 0.000 | 0.000 |
| r3 random PCs, random issue | recall_with_row | 0.000 | 0.000 | 0.000 |
| r3 random PCs, random issue | hours_share | 0.000 | 0.000 | 0.000 |
| r3 random PCs, random issue | issue_accuracy | 0.140 | 0.138 | 0.142 |

