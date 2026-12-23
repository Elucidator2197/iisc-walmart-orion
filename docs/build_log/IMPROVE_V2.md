# IMPROVE_V2: improvements as switchable plug-ins (step 22b)

Company data only. No PC names, serial numbers, user names, ticket numbers or ticket text are in this file or in `reports/improve_v2/` (ticket text was used inside the I1 models on this Mac, in memory, and is never written). Written 1 Nov 2026. Companion: `docs/build_log/IMPROVEMENTS.md` (one section per improvement, how to switch one off). Switch file: `configs/improvements.yaml`. Code: `src/ew/improve/`. Contest `improve_v2`, results `results/improve_v2/`, log `results/_runs/logs/improve_v2.log`.

## Rules kept

No git. No test weeks (W37-W41) and no live weeks (W42-W43) read or scored; no freeze, no score-locked. No new data pulls (off VPN). New files and a new contest; no stored row of an earlier contest edited. One heavy process at a time. No tests, gates or `make audit` were run. Nothing dated after 6 Sep 2026 was read. Free disk never fell under 31 GB (floor 22 GB). Every run is an experiment config (`configs/experiments/improve_v2_*.yaml`) and a registry row (10 rows; `results/runs/index.csv` and `index.parquet` agree at 135 rows). Settings of any improvement were chosen on the training weeks only; the validation weeks were scored once per improvement.

## 1. Switches-off check (first)

With every improvement off, a full refit through the new pipeline gives BASE exactly. Maximum difference 0 for every output:

| output | max_abs_difference | same_missing_pattern | values |
|---|---|---|---|
| validation raw chances (8 issues) | 0.000 | True | 527544 |
| out-of-fold training chances | 0.000 | True | 573048 |
| validation calibrated chances | 0.000 | True | 527544 |
| fleet list, ticket vector h3 | 0.000 | True | 1798 |
| fleet list, ticket vector h1 | 0.000 | True | 1798 |
| fleet list, ticket vector c025 | 0.000 | True | 1798 |
| fleet list, ticket vector c1 | 0.000 | True | 1798 |
| fleet list, ticket vector c5 | 0.000 | True | 1798 |
| per-issue list, ticket vector c025 | 0.000 | True | 1798 |
| per-issue list, ticket vector c1 | 0.000 | True | 1798 |
| per-issue list, ticket vector c5 | 0.000 | True | 1798 |
| per-issue list, h3 and h1 (same as the fleet naming) | 0.000 | True | 3596 |
| ranker scores fixtype (learned ranker with PageRank, validation queries) | 0.000 | True | 67281 |
| ranker scores team (learned ranker with PageRank, validation queries) | 0.000 | True | 336405 |

PASSED (314 s). The reference is independent of the new code (registered step-16 scores; improve_v1 calibration, fleet list and per-issue list code; saved step-21 ranker scores). Run through `python -m ew.run --experiment improve_v2_base` the same code gives BASE's lists (118 / 264 / 462 on the main list, 123 / 240 / 423 on the fleet list); with the delivered file (I1 and I7 on) the list vectors and calibrated chances are identical to BASE (difference 0).

## 2. Summary of the decisions

Seed noise yardsticks. 21b (two seeds, fleet list): top 3 -10 to +7; 1% +5 to +17; 5% +18 to +21. Measured here with five seeds (I6): main list top 3 -13 to +7, 1% -20 to +13, 5% +19 to +32; fleet list top 3 -13 to +7, 1% +5 to +17, 5% +15 to +24. The decision rule used the main list (the real BASE list) with the measured five-seed spread.

| improvement | main measure | gain against BASE [95% interval] | kept |
|---|---|---|---|
| I1 triage at ticket time | team / fix hit@3, 8-issue tickets | +0.166 [+0.144, +0.190] / +0.279 [+0.243, +0.317] | yes (stage) |
| I2 cleaner healthy examples | caught at 1% / 5% | +1 [-15, +16] / +13 [-3, +30] | no |
| I3 any-ticket first, then the issue | caught at 1% | -46 [-75, -19] | no |
| I4 low-reading PCs | caught at 1% / 5% | 0 [0, 0] / -2 [-14, +9] | no |
| I5 calibration weeks (per issue; Driver only) | top 3 / 5% | -10 [-23, +4] / -5 [-10, 0]; -3 [-10, +4] / -1 [-3, 0] | no |
| I6 seed averaging | caught at 5% | +24 [+9, +41] (seed 0 is a low draw; +3 against the seed mean) | no (inside the seed noise) |
| I7 problems-fixed measure | report | n/a | yes (report) |

**The combination.** No model improvement (I2-I6) meets the rule, so the combination is empty and equals BASE (checked: the delivered file reproduces BASE's lists with difference 0). I1 and I7 are separate stages and are reported on their own. The nearest to qualifying are I6 and I2; their combination was not run because neither meets the rule alone.

## 3. Every improvement against BASE

For each improvement: the main list (per-issue budgets) and the fleet list (reference), tickets with the paired 95% interval, hours (resolved minus opened, no cap), median days of warning (BASE / improvement), and the per-issue table.


### I2: cleaner healthy examples

| list | measure | BASE tickets | I2 tickets | difference tickets [95% interval] | BASE hours | I2 hours | difference hours [95% interval] | median days of warning |
|---|---|---|---|---|---|---|---|---|
| main list (per-issue budgets) | top 3 named | 1,158 | 1,160 | +2 [-12, +16] | 88,965 | 88,489 | -476 [-4133, +2796] |  |
| main list (per-issue budgets) | top 1 named | 786 | 771 | -15 [-40, +9] | 49,653 | 47,390 | -2264 [-6658, +1807] |  |
| main list (per-issue budgets) | caught at 0.25% | 118 | 122 | +4 [-7, +15] | 1,628 | 1,556 | -72 [-309, +193] | 3.79 / 3.78 |
| main list (per-issue budgets) | caught at 1% | 264 | 265 | +1 [-15, +16] | 6,246 | 5,406 | -840 [-2965, +616] | 3.81 / 3.76 |
| main list (per-issue budgets) | caught at 5% | 462 | 475 | +13 [-3, +30] | 14,009 | 13,096 | -913 [-4634, +2402] | 3.90 / 3.88 |
| fleet list (reference) | top 3 named | 1,158 | 1,160 | +2 [-12, +16] | 88,965 | 88,489 | -476 [-4133, +2796] |  |
| fleet list (reference) | top 1 named | 786 | 771 | -15 [-40, +9] | 49,653 | 47,390 | -2264 [-6658, +1807] |  |
| fleet list (reference) | caught at 0.25% | 123 | 123 | +0 [-15, +14] | 1,397 | 2,213 | +816 [-357, +2478] | 3.79 / 3.81 |
| fleet list (reference) | caught at 1% | 240 | 259 | +19 [+0, +39] | 4,240 | 4,916 | +675 [-704, +2455] | 3.80 / 3.79 |
| fleet list (reference) | caught at 5% | 423 | 431 | +8 [-14, +30] | 13,318 | 11,860 | -1458 [-4851, +1340] | 3.93 / 3.90 |

Per issue (main list):

| issue | tickets | BASE top-3 | I2 top-3 | BASE 1% | I2 1% | BASE 5% | I2 5% |
|---|---|---|---|---|---|---|---|
| Slow | 637 | 632 | 633 | 176 | 158 | 320 | 303 |
| Freezing | 101 | 75 | 75 | 0 | 0 | 0 | 0 |
| Crash | 75 | 50 | 54 | 0 | 0 | 0 | 1 |
| Boot | 77 | 37 | 36 | 0 | 0 | 0 | 0 |
| Disk | 166 | 139 | 139 | 70 | 82 | 70 | 87 |
| Driver | 225 | 202 | 200 | 18 | 25 | 69 | 80 |
| Wi-Fi | 57 | 11 | 9 | 0 | 0 | 3 | 3 |
| Battery | 21 | 12 | 14 | 0 | 0 | 0 | 1 |

Notes: `{"I2_unlinked_8issue_tickets_with_unique_last_user_pc": 35557, "I2_healthy_training_rows_dropped": 148, "I2_healthy_training_rows": 68220, "I2_dropped_share_of_healthy": 0.0021694517736734094, "I2_dropped_weight_share": 0.0021901082000373878, "I2_case_rows_with_this_match": 28}`


### I3: any-ticket first, then the issue

| list | measure | BASE tickets | I3 tickets | difference tickets [95% interval] | BASE hours | I3 hours | difference hours [95% interval] | median days of warning |
|---|---|---|---|---|---|---|---|---|
| main list (per-issue budgets) | top 3 named | 1,158 | 1,161 | +3 [-15, +22] | 88,965 | 86,892 | -2073 [-7376, +2744] |  |
| main list (per-issue budgets) | top 1 named | 786 | 781 | -5 [-34, +25] | 49,653 | 51,449 | +1795 [-3666, +7350] |  |
| main list (per-issue budgets) | caught at 0.25% | 118 | 111 | -7 [-25, +9] | 1,628 | 1,657 | +29 [-432, +534] | 3.79 / 3.82 |
| main list (per-issue budgets) | caught at 1% | 264 | 218 | -46 [-75, -19] | 6,246 | 6,086 | -160 [-2725, +2710] | 3.81 / 3.86 |
| main list (per-issue budgets) | caught at 5% | 462 | 453 | -9 [-37, +18] | 14,009 | 14,697 | +688 [-2968, +4175] | 3.90 / 3.87 |
| fleet list (reference) | top 3 named | 1,158 | 1,161 | +3 [-15, +22] | 88,965 | 86,892 | -2073 [-7376, +2744] |  |
| fleet list (reference) | top 1 named | 786 | 781 | -5 [-34, +25] | 49,653 | 51,449 | +1795 [-3666, +7350] |  |
| fleet list (reference) | caught at 0.25% | 123 | 124 | +1 [-17, +18] | 1,397 | 1,492 | +95 [-258, +440] | 3.79 / 3.81 |
| fleet list (reference) | caught at 1% | 240 | 236 | -4 [-28, +22] | 4,240 | 5,410 | +1170 [-757, +3930] | 3.80 / 3.87 |
| fleet list (reference) | caught at 5% | 423 | 424 | +1 [-27, +30] | 13,318 | 14,523 | +1205 [-1938, +3810] | 3.93 / 3.90 |

Per issue (main list):

| issue | tickets | BASE top-3 | I3 top-3 | BASE 1% | I3 1% | BASE 5% | I3 5% |
|---|---|---|---|---|---|---|---|
| Slow | 637 | 632 | 631 | 176 | 111 | 320 | 264 |
| Freezing | 101 | 75 | 74 | 0 | 2 | 0 | 2 |
| Crash | 75 | 50 | 56 | 0 | 0 | 0 | 1 |
| Boot | 77 | 37 | 45 | 0 | 0 | 0 | 1 |
| Disk | 166 | 139 | 135 | 70 | 79 | 70 | 96 |
| Driver | 225 | 202 | 198 | 18 | 24 | 69 | 86 |
| Wi-Fi | 57 | 11 | 8 | 0 | 2 | 3 | 2 |
| Battery | 21 | 12 | 14 | 0 | 0 | 0 | 1 |

Notes: `{"I3_issue_model_training_top3_share": {"renormalised_BASE_chances": 0.8334799179126355, "multiclass_xgboost": 0.8522427440633246}, "I3_issue_model_used": "multiclass_xgboost"}`


### I4: low-reading PCs

| list | measure | BASE tickets | I4 tickets | difference tickets [95% interval] | BASE hours | I4 hours | difference hours [95% interval] | median days of warning |
|---|---|---|---|---|---|---|---|---|
| main list (per-issue budgets) | top 3 named | 1,158 | 1,203 | +45 [+31, +60] | 88,965 | 92,634 | +3668 [+1321, +6749] |  |
| main list (per-issue budgets) | top 1 named | 786 | 814 | +28 [+17, +40] | 49,653 | 50,868 | +1215 [+296, +2600] |  |
| main list (per-issue budgets) | caught at 0.25% | 118 | 118 | +0 [+0, +0] | 1,628 | 1,628 | +0 [+0, +0] | 3.79 / 3.79 |
| main list (per-issue budgets) | caught at 1% | 264 | 264 | +0 [+0, +0] | 6,246 | 6,246 | +0 [+0, +0] | 3.81 / 3.81 |
| main list (per-issue budgets) | caught at 5% | 462 | 460 | -2 [-14, +9] | 14,009 | 14,320 | +311 [-1, +742] | 3.90 / 3.88 |
| fleet list (reference) | top 3 named | 1,158 | 1,203 | +45 [+31, +60] | 88,965 | 92,634 | +3668 [+1321, +6749] |  |
| fleet list (reference) | top 1 named | 786 | 814 | +28 [+17, +40] | 49,653 | 50,868 | +1215 [+296, +2600] |  |
| fleet list (reference) | caught at 0.25% | 123 | 123 | +0 [+0, +0] | 1,397 | 1,397 | +0 [+0, +0] | 3.79 / 3.79 |
| fleet list (reference) | caught at 1% | 240 | 242 | +2 [+0, +5] | 4,240 | 4,240 | +0 [+0, +0] | 3.80 / 3.80 |
| fleet list (reference) | caught at 5% | 423 | 435 | +12 [+2, +23] | 13,318 | 13,451 | +133 [-82, +405] | 3.93 / 3.90 |

Per issue (main list):

| issue | tickets | BASE top-3 | I4 top-3 | BASE 1% | I4 1% | BASE 5% | I4 5% |
|---|---|---|---|---|---|---|---|
| Slow | 637 | 632 | 648 | 176 | 176 | 320 | 330 |
| Freezing | 101 | 75 | 76 | 0 | 0 | 0 | 0 |
| Crash | 75 | 50 | 53 | 0 | 0 | 0 | 1 |
| Boot | 77 | 37 | 38 | 0 | 0 | 0 | 0 |
| Disk | 166 | 139 | 139 | 70 | 70 | 70 | 70 |
| Driver | 225 | 202 | 221 | 18 | 18 | 69 | 56 |
| Wi-Fi | 57 | 11 | 16 | 0 | 0 | 3 | 3 |
| Battery | 21 | 12 | 12 | 0 | 0 | 0 | 0 |

Notes: `{"I4_shares": {"0.25": [0.1, 0.0, 0.0, 0.0, 0.125, 0.025, 0.0, 0.0], "1.0": [0.7000000000000001, 0.025, 0.0, 0.0, 0.225, 0.05, 0.0, 0.0], "5.0": [4.275, 0.025, 0.025, 0.025, 0.225, 0.2, 0.17500000000000002, 0.05]}, "I4_low_rows_train": 3024, "I4_low_cases_train": 144, "I4_low_rows_validation": 2754, "I4_low_cases_validation": 54, "I4_tickets_with_a_low_row": 58, "I4_tickets_without_any_row": 381, "I4_low_model_weighted_roc_auc_validation": {"Slow": 0.8751517603870205, "Freezing": 0.7851402583232188, "Crash": 0.9714703095992576, "Boot": 0.7551444412967349, "Disk": 0.6191078088785866, "Driver": 0.9283954994784279, "Wi-Fi": 0.7952646376653898}}`


### I5: calibration weeks per issue (per-issue choice)

| list | measure | BASE tickets | I5 tickets | difference tickets [95% interval] | BASE hours | I5 hours | difference hours [95% interval] | median days of warning |
|---|---|---|---|---|---|---|---|---|
| main list (per-issue budgets) | top 3 named | 1,158 | 1,148 | -10 [-23, +4] | 88,965 | 87,288 | -1677 [-5704, +2181] |  |
| main list (per-issue budgets) | top 1 named | 786 | 799 | +13 [-6, +34] | 49,653 | 53,110 | +3457 [+1060, +6225] |  |
| main list (per-issue budgets) | caught at 0.25% | 118 | 119 | +1 [+0, +3] | 1,628 | 1,637 | +9 [+0, +28] | 3.79 / 3.79 |
| main list (per-issue budgets) | caught at 1% | 264 | 263 | -1 [-3, +0] | 6,246 | 5,798 | -447 [-1342, +0] | 3.81 / 3.81 |
| main list (per-issue budgets) | caught at 5% | 462 | 457 | -5 [-10, +0] | 14,009 | 14,364 | +355 [-1471, +2833] | 3.90 / 3.88 |
| fleet list (reference) | top 3 named | 1,158 | 1,148 | -10 [-23, +4] | 88,965 | 87,288 | -1677 [-5704, +2181] |  |
| fleet list (reference) | top 1 named | 786 | 799 | +13 [-6, +34] | 49,653 | 53,110 | +3457 [+1060, +6225] |  |
| fleet list (reference) | caught at 0.25% | 123 | 107 | -16 [-28, -3] | 1,397 | 1,591 | +193 [+35, +411] | 3.79 / 3.81 |
| fleet list (reference) | caught at 1% | 240 | 254 | +14 [-2, +30] | 4,240 | 3,983 | -258 [-1064, +478] | 3.80 / 3.83 |
| fleet list (reference) | caught at 5% | 423 | 427 | +4 [-8, +16] | 13,318 | 13,538 | +220 [-43, +610] | 3.93 / 3.92 |

Per issue (main list):

| issue | tickets | BASE top-3 | I5 top-3 | BASE 1% | I5 1% | BASE 5% | I5 5% |
|---|---|---|---|---|---|---|---|
| Slow | 637 | 632 | 632 | 176 | 175 | 320 | 319 |
| Freezing | 101 | 75 | 74 | 0 | 0 | 0 | 0 |
| Crash | 75 | 50 | 48 | 0 | 0 | 0 | 0 |
| Boot | 77 | 37 | 23 | 0 | 0 | 0 | 0 |
| Disk | 166 | 139 | 137 | 70 | 70 | 70 | 70 |
| Driver | 225 | 202 | 198 | 18 | 18 | 69 | 67 |
| Wi-Fi | 57 | 11 | 24 | 0 | 0 | 3 | 1 |
| Battery | 21 | 12 | 12 | 0 | 0 | 0 | 0 |

Notes: `{"I5_mode": "per_issue_cv", "I5_calibration_weeks": {"Slow": "W28-W31", "Freezing": "W24-W31", "Crash": "W24-W31", "Boot": "W22-W31", "Disk": "W30-W31", "Driver": "W26-W31", "Wi-Fi": "W30-W31", "Battery": "W28-W31"}}`


### I5_driver_w26_31: calibration: Driver on W26-W31

| list | measure | BASE tickets | I5_driver_w26_31 tickets | difference tickets [95% interval] | BASE hours | I5_driver_w26_31 hours | difference hours [95% interval] | median days of warning |
|---|---|---|---|---|---|---|---|---|
| main list (per-issue budgets) | top 3 named | 1,158 | 1,155 | -3 [-10, +4] | 88,965 | 87,766 | -1199 [-4421, +845] |  |
| main list (per-issue budgets) | top 1 named | 786 | 796 | +10 [-8, +29] | 49,653 | 51,428 | +1775 [+441, +3383] |  |
| main list (per-issue budgets) | caught at 0.25% | 118 | 118 | +0 [+0, +0] | 1,628 | 1,628 | +0 [+0, +0] | 3.79 / 3.79 |
| main list (per-issue budgets) | caught at 1% | 264 | 264 | +0 [+0, +0] | 6,246 | 6,246 | +0 [+0, +0] | 3.81 / 3.81 |
| main list (per-issue budgets) | caught at 5% | 462 | 461 | -1 [-3, +0] | 14,009 | 14,009 | -0 [-1, +0] | 3.90 / 3.89 |
| fleet list (reference) | top 3 named | 1,158 | 1,155 | -3 [-10, +4] | 88,965 | 87,766 | -1199 [-4421, +845] |  |
| fleet list (reference) | top 1 named | 786 | 796 | +10 [-8, +29] | 49,653 | 51,428 | +1775 [+441, +3383] |  |
| fleet list (reference) | caught at 0.25% | 123 | 126 | +3 [-5, +11] | 1,397 | 1,398 | +1 [-2, +4] | 3.79 / 3.80 |
| fleet list (reference) | caught at 1% | 240 | 248 | +8 [-3, +19] | 4,240 | 4,680 | +440 [+62, +957] | 3.80 / 3.80 |
| fleet list (reference) | caught at 5% | 423 | 425 | +2 [-10, +13] | 13,318 | 13,367 | +49 [-48, +211] | 3.93 / 3.92 |

Per issue (main list):

| issue | tickets | BASE top-3 | I5_driver_w26_31 top-3 | BASE 1% | I5_driver_w26_31 1% | BASE 5% | I5_driver_w26_31 5% |
|---|---|---|---|---|---|---|---|
| Slow | 637 | 632 | 632 | 176 | 176 | 320 | 320 |
| Freezing | 101 | 75 | 75 | 0 | 0 | 0 | 0 |
| Crash | 75 | 50 | 50 | 0 | 0 | 0 | 0 |
| Boot | 77 | 37 | 34 | 0 | 0 | 0 | 0 |
| Disk | 166 | 139 | 139 | 70 | 70 | 70 | 70 |
| Driver | 225 | 202 | 203 | 18 | 18 | 69 | 68 |
| Wi-Fi | 57 | 11 | 10 | 0 | 0 | 3 | 3 |
| Battery | 21 | 12 | 12 | 0 | 0 | 0 | 0 |

Notes: `{"I5_mode": "driver_w26_31", "I5_calibration_weeks": {"Slow": "W28-W31", "Freezing": "W28-W31", "Crash": "W28-W31", "Boot": "W28-W31", "Disk": "W28-W31", "Driver": "W26-W31", "Wi-Fi": "W28-W31", "Battery": "W28-W31"}}`


### I6: seed averaging (5 seeds)

| list | measure | BASE tickets | I6 tickets | difference tickets [95% interval] | BASE hours | I6 hours | difference hours [95% interval] | median days of warning |
|---|---|---|---|---|---|---|---|---|
| main list (per-issue budgets) | top 3 named | 1,158 | 1,164 | +6 [-7, +19] | 88,965 | 90,897 | +1932 [-1071, +5293] |  |
| main list (per-issue budgets) | top 1 named | 786 | 789 | +3 [-18, +25] | 49,653 | 50,684 | +1031 [-3487, +5460] |  |
| main list (per-issue budgets) | caught at 0.25% | 118 | 119 | +1 [-11, +13] | 1,628 | 1,674 | +46 [-175, +316] | 3.79 / 3.80 |
| main list (per-issue budgets) | caught at 1% | 264 | 268 | +4 [-10, +17] | 6,246 | 5,183 | -1063 [-3385, +566] | 3.81 / 3.81 |
| main list (per-issue budgets) | caught at 5% | 462 | 486 | +24 [+9, +41] | 14,009 | 16,433 | +2425 [-106, +5549] | 3.90 / 3.90 |
| fleet list (reference) | top 3 named | 1,158 | 1,164 | +6 [-7, +19] | 88,965 | 90,897 | +1932 [-1071, +5293] |  |
| fleet list (reference) | top 1 named | 786 | 789 | +3 [-18, +25] | 49,653 | 50,684 | +1031 [-3487, +5460] |  |
| fleet list (reference) | caught at 0.25% | 123 | 117 | -6 [-16, +4] | 1,397 | 1,767 | +370 [-420, +1718] | 3.79 / 3.77 |
| fleet list (reference) | caught at 1% | 240 | 263 | +23 [+9, +38] | 4,240 | 5,425 | +1184 [-169, +3001] | 3.80 / 3.84 |
| fleet list (reference) | caught at 5% | 423 | 447 | +24 [+6, +42] | 13,318 | 15,187 | +1869 [-394, +4706] | 3.93 / 3.96 |

Per issue (main list):

| issue | tickets | BASE top-3 | I6 top-3 | BASE 1% | I6 1% | BASE 5% | I6 5% |
|---|---|---|---|---|---|---|---|
| Slow | 637 | 632 | 633 | 176 | 159 | 320 | 314 |
| Freezing | 101 | 75 | 77 | 0 | 0 | 0 | 0 |
| Crash | 75 | 50 | 54 | 0 | 0 | 0 | 1 |
| Boot | 77 | 37 | 38 | 0 | 0 | 0 | 0 |
| Disk | 166 | 139 | 137 | 70 | 83 | 70 | 100 |
| Driver | 225 | 202 | 201 | 18 | 26 | 69 | 70 |
| Wi-Fi | 57 | 11 | 13 | 0 | 0 | 3 | 1 |
| Battery | 21 | 12 | 11 | 0 | 0 | 0 | 0 |

Notes: `{"I6_seeds": [0, 1, 2, 3, 4]}`


### I6: the five single seeds and the average (tickets)

| list | run | h3_tickets | h1_tickets | c025_tickets | c1_tickets | c5_tickets | h3_vs_seed0 | h1_vs_seed0 | c025_vs_seed0 | c1_vs_seed0 | c5_vs_seed0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| main (per-issue) | seed 0 | 1,158 | 786 | 118 | 264 | 462 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| fleet | seed 0 | 1,158 | 786 | 123 | 240 | 423 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| main (per-issue) | seed 1 | 1,148 | 779 | 117 | 244 | 489 | -10 | -7.000 | -1.000 | -20 | 27 |
| fleet | seed 1 | 1,148 | 779 | 118 | 245 | 441 | -10 | -7.000 | -5.000 | 5.000 | 18 |
| main (per-issue) | seed 2 | 1,165 | 792 | 120 | 270 | 494 | 7.000 | 6.000 | 2.000 | 6.000 | 32 |
| fleet | seed 2 | 1,165 | 792 | 115 | 257 | 444 | 7.000 | 6.000 | -8.000 | 17 | 21 |
| main (per-issue) | seed 3 | 1,157 | 780 | 114 | 267 | 488 | -1.000 | -6.000 | -4.000 | 3.000 | 26 |
| fleet | seed 3 | 1,157 | 780 | 118 | 252 | 438 | -1.000 | -6.000 | -5.331 | 12 | 15 |
| main (per-issue) | seed 4 | 1,145 | 781 | 108 | 277 | 481 | -13 | -5.000 | -10 | 13 | 19 |
| fleet | seed 4 | 1,145 | 781 | 116 | 254 | 447 | -13 | -5.000 | -7.000 | 14 | 24 |
| main (per-issue) | average of 5 | 1,164 | 789 | 119 | 268 | 486 |  |  |  |  |  |
| fleet | average of 5 | 1,164 | 789 | 117 | 263 | 447 |  |  |  |  |  |

## 4. I1 triage at ticket time (separate stage)

Inputs known at opening only (text, PC profile, readings of the 7 days before, past tickets); not used: assignment group, resolution, close notes, close code, cause, category fields, priority, impact, urgency, contact type, configuration item, any later field (the store holds one final record per ticket and cannot tell what was set at opening). The description could have been edited after opening: the store cannot tell. Training: tickets opened up to W31 and resolved before 8 Aug; validation: tickets opened W32-W36.

Choice on the training weeks (5 folds by week, W22-W31, hit rates on held-out tickets):

| target | model | training_tickets | tickets | hit_at_1 | hit_at_3 |
|---|---|---|---|---|---|
| team | text_tfidf_lr | 8 issues | 4454 | 0.771 | 0.901 |
| team | text_tfidf_lr | all P tickets | 33653 | 0.786 | 0.907 |
| team | text_minilm_lr | 8 issues | 4454 | 0.744 | 0.886 |
| team | text_minilm_lr | all P tickets | 33653 | 0.758 | 0.893 |
| team | stack_lgbm | 8 issues | 4454 | 0.816 | 0.925 |
| team | stack_lgbm | all P tickets | 33653 | 0.820 | 0.932 |
| fix | text_tfidf_lr | 8 issues | 3513 | 0.569 | 0.769 |
| fix | text_tfidf_lr | all P tickets | 26874 | 0.603 | 0.828 |
| fix | text_minilm_lr | 8 issues | 3513 | 0.548 | 0.753 |
| fix | text_minilm_lr | all P tickets | 26874 | 0.567 | 0.802 |
| fix | stack_lgbm | 8 issues | 3513 | 0.576 | 0.779 |
| fix | stack_lgbm | all P tickets | 26874 | 0.609 | 0.833 |

Validation hit rates (8-issue tickets of the step-21 comparison, and all P tickets), with the hours of the tickets routed right first time (top-1 correct):

| target | model | tickets | n_tickets | hit_at_1 | hit_at_3 | mrr | routed_right_first_time_tickets | routed_right_first_time_hours | all_hours |
|---|---|---|---|---|---|---|---|---|---|
| team | text_tfidf_lr | 8 issues (the step-21 ticket set) | 1305 | 0.784 | 0.884 | 0.843 | 1023 | 35,360 | 47,056 |
| team | text_tfidf_lr | all P tickets | 16076 | 0.760 | 0.885 | 0.834 | 12215 | 406,813 | 536,597 |
| team | text_minilm_lr | 8 issues (the step-21 ticket set) | 1305 | 0.760 | 0.880 | 0.831 | 992 | 36,550 | 47,056 |
| team | text_minilm_lr | all P tickets | 16076 | 0.722 | 0.863 | 0.806 | 11609 | 404,670 | 536,597 |
| team | stack_lgbm | 8 issues (the step-21 ticket set) | 1305 | 0.828 | 0.919 | 0.881 | 1081 | 35,651 | 47,056 |
| team | stack_lgbm | all P tickets | 16076 | 0.806 | 0.920 | 0.871 | 12952 | 418,855 | 536,597 |
| team | step-21 learned ranker (reference) | 8 issues (the step-21 ticket set) | 1305 | 0.559 | 0.753 | 0.673 | 729 | 22,359 | 47,056 |
| fix | text_tfidf_lr | 8 issues (the step-21 ticket set) | 970 | 0.596 | 0.810 | 0.722 | 578 | 15,848 | 36,008 |
| fix | text_tfidf_lr | all P tickets | 11672 | 0.597 | 0.839 | 0.732 | 6967 | 240,477 | 443,297 |
| fix | text_minilm_lr | 8 issues (the step-21 ticket set) | 970 | 0.567 | 0.781 | 0.697 | 550 | 17,276 | 36,008 |
| fix | text_minilm_lr | all P tickets | 11672 | 0.564 | 0.812 | 0.707 | 6584 | 243,637 | 443,297 |
| fix | stack_lgbm | 8 issues (the step-21 ticket set) | 970 | 0.601 | 0.820 | 0.729 | 583 | 16,614 | 36,008 |
| fix | stack_lgbm | all P tickets | 11672 | 0.601 | 0.843 | 0.736 | 7012 | 244,323 | 443,297 |
| fix | step-21 learned ranker (reference) | 8 issues (the step-21 ticket set) | 970 | 0.345 | 0.540 | 0.489 | 335 | 8,555 | 36,008 |

Paired difference against the step-21 learned ranker (8-issue tickets):

| target | model | measure | minus | difference | lo | hi | tickets |
|---|---|---|---|---|---|---|---|
| team | text_tfidf_lr | hit_at_1 | step-21 learned ranker | 0.225 | 0.199 | 0.254 | 1305 |
| team | text_tfidf_lr | hit_at_3 | step-21 learned ranker | 0.130 | 0.108 | 0.154 | 1305 |
| team | text_minilm_lr | hit_at_1 | step-21 learned ranker | 0.202 | 0.175 | 0.229 | 1305 |
| team | text_minilm_lr | hit_at_3 | step-21 learned ranker | 0.127 | 0.104 | 0.153 | 1305 |
| team | stack_lgbm | hit_at_1 | step-21 learned ranker | 0.270 | 0.243 | 0.297 | 1305 |
| team | stack_lgbm | hit_at_3 | step-21 learned ranker | 0.166 | 0.144 | 0.190 | 1305 |
| fix | text_tfidf_lr | hit_at_1 | step-21 learned ranker | 0.251 | 0.214 | 0.285 | 970 |
| fix | text_tfidf_lr | hit_at_3 | step-21 learned ranker | 0.270 | 0.235 | 0.304 | 970 |
| fix | text_minilm_lr | hit_at_1 | step-21 learned ranker | 0.222 | 0.187 | 0.255 | 970 |
| fix | text_minilm_lr | hit_at_3 | step-21 learned ranker | 0.241 | 0.204 | 0.278 | 970 |
| fix | stack_lgbm | hit_at_1 | step-21 learned ranker | 0.256 | 0.218 | 0.290 | 970 |
| fix | stack_lgbm | hit_at_3 | step-21 learned ranker | 0.279 | 0.243 | 0.317 | 970 |

Per issue (stack against the ranker, 8-issue tickets):

| target | issue | tickets | hit_at_1 | hit_at_3 | ranker_hit_at_1 | ranker_hit_at_3 |
|---|---|---|---|---|---|---|
| team | Slow | 573 | 0.815 | 0.897 | 0.513 | 0.714 |
| team | Freezing | 105 | 0.924 | 0.952 | 0.619 | 0.819 |
| team | Crash | 69 | 0.797 | 0.870 | 0.522 | 0.783 |
| team | Boot | 117 | 0.684 | 0.923 | 0.427 | 0.615 |
| team | Disk | 152 | 0.901 | 0.941 | 0.750 | 0.868 |
| team | Driver | 194 | 0.876 | 0.964 | 0.655 | 0.820 |
| team | Wi-Fi | 67 | 0.851 | 0.955 | 0.567 | 0.776 |
| team | Battery | 28 | 0.643 | 0.821 | 0.179 | 0.679 |
| fix | Slow | 430 | 0.523 | 0.763 | 0.135 | 0.365 |
| fix | Freezing | 78 | 0.628 | 0.795 | 0.385 | 0.551 |
| fix | Crash | 45 | 0.356 | 0.644 | 0.089 | 0.333 |
| fix | Boot | 86 | 0.674 | 0.837 | 0.442 | 0.616 |
| fix | Disk | 120 | 0.825 | 0.967 | 0.750 | 0.875 |
| fix | Driver | 135 | 0.704 | 0.956 | 0.607 | 0.756 |
| fix | Wi-Fi | 52 | 0.385 | 0.712 | 0.269 | 0.500 |
| fix | Battery | 24 | 0.875 | 0.917 | 0.792 | 0.958 |

Leakage checks (stack):

| target | model | validation_tickets | tickets | share_of_all | hit_at_1 | hit_at_3 |
|---|---|---|---|---|---|---|
| team | stack_lgbm | all labelled validation tickets | 16076 | 1.000 | 0.806 | 0.920 |
| team | stack_lgbm | text has no resolution-phase word | 15112 | 0.940 | 0.803 | 0.918 |
| team | stack_lgbm | text has a resolution-phase word | 964 | 0.060 | 0.840 | 0.950 |
| team | stack_lgbm | text is not a copy of a training text (digits ignored) | 15552 | 0.967 | 0.807 | 0.921 |
| team | stack_lgbm | text is a copy of a training text | 524 | 0.033 | 0.758 | 0.882 |
| fix | stack_lgbm | all labelled validation tickets | 11672 | 1.000 | 0.601 | 0.843 |
| fix | stack_lgbm | text has no resolution-phase word | 10892 | 0.933 | 0.601 | 0.840 |
| fix | stack_lgbm | text has a resolution-phase word | 780 | 0.067 | 0.596 | 0.885 |
| fix | stack_lgbm | text is not a copy of a training text (digits ignored) | 11421 | 0.978 | 0.599 | 0.841 |
| fix | stack_lgbm | text is a copy of a training text | 251 | 0.022 | 0.661 | 0.928 |

## 5. I7 problems-fixed (separate report)

PCs with a confirmed current problem in the 7 days after the Saturday (W32-W35, fleet-weighted PC counts per week), whether or not a ticket followed. Disk full = disk used 95% or more on a day; driver errors = events 4101, 10110, 10111; unclean shutdown = event 41; "any" = one of these three; the common driver-load events (219, 7026) are shown apart.

| list | weekly flagged PCs | weekly disk full | weekly driver errors | weekly unclean shutdown | weekly any of the three | weekly driver-load events (common, not in any) | share_with_any_problem | weekly problem_and_ticket_of_the_8 | weekly problem_and_no_ticket | weekly problem_and_ticket_of_this_issue |
|---|---|---|---|---|---|---|---|---|---|---|
| all eligible PCs (base rate) | 275,126 | 12,142 | 2,593 | 49,386 | 59,033 | 171,672 | 0.200 | 106 | 58,927 |  |
| tier A (automatic): top 5%, Disk or Driver named, not in the top 0.25% | 2,861 | 512 | 43 | 724 | 1,016 | 2,178 | 0.400 | 14 | 1,002 |  |
| 1% per-issue lists: Slow list (0.7% of PCs) | 2,022 | 15 | 31 | 348 | 382 | 1,659 | 0.200 | 14 | 368 | 8.000 |
| 1% per-issue lists: Freezing list (0.025% of PCs) | 72 | 3.000 | 0.000 | 19 | 20 | 67 | 0.300 | 0.200 | 19 | 0.200 |
| 1% per-issue lists: Disk list (0.225% of PCs) | 650 | 294 | 0.200 | 252 | 434 | 550 | 0.700 | 13 | 421 | 13 |
| 1% per-issue lists: Driver list (0.05% of PCs) | 144 | 0.000 | 0.000 | 17 | 17 | 132 | 0.100 | 1.200 | 16 | 1.000 |
| 1% per-issue lists: all lists together (a PC once) | 2,700 | 311 | 32 | 608 | 824 | 2,236 | 0.300 | 28 | 796 |  |
| 5% per-issue lists: Slow list (4.15% of PCs) | 11,988 | 157 | 204 | 2,117 | 2,381 | 9,416 | 0.200 | 34 | 2,347 | 20 |
| 5% per-issue lists: Freezing list (0.025% of PCs) | 72 | 3.000 | 0.000 | 19 | 20 | 67 | 0.300 | 0.200 | 19 | 0.200 |
| 5% per-issue lists: Boot list (0.025% of PCs) | 72 | 0.000 | 0.000 | 23 | 23 | 58 | 0.300 | 0.000 | 23 | 0.000 |
| 5% per-issue lists: Disk list (0.225% of PCs) | 650 | 294 | 0.200 | 252 | 434 | 550 | 0.700 | 13 | 421 | 13 |
| 5% per-issue lists: Driver list (0.35% of PCs) | 1,011 | 0.000 | 11 | 162 | 172 | 858 | 0.200 | 8.000 | 164 | 4.000 |
| 5% per-issue lists: Wi-Fi list (0.175% of PCs) | 506 | 46 | 22 | 115 | 163 | 381 | 0.300 | 1.000 | 162 | 0.200 |
| 5% per-issue lists: Battery list (0.05% of PCs) | 144 | 5.400 | 0.000 | 39 | 45 | 127 | 0.300 | 0.800 | 44 | 0.000 |
| 5% per-issue lists: all lists together (a PC once) | 13,234 | 502 | 225 | 2,503 | 3,001 | 10,408 | 0.200 | 48 | 2,953 |  |

## 6. I4 and the fleet finding on PCs that never send 7 days of readings

The 439 validation tickets with no BASE row:

| category | tickets | hours | share_of_tickets_without_a_BASE_row |
|---|---|---|---|
| PC first seen after the alert Saturday or never (nothing to score at alert time) | 8 | 748 | 0.018 |
| PC not in the registry population (no row is possible) | 373 | 17,830 | 0.850 |
| PC seen before the Saturday with 0-6 reading days (I4 scores it) | 58 | 4,614 | 0.132 |

The 373 outside the registry population, by the registry's exclusion reason:

| registry exclusion | tickets | hours | share_of_tickets_without_a_BASE_row |
|---|---|---|---|
| Mac | 301 | 12,871 | 0.686 |
| virtual machine | 58 | 4,655 | 0.132 |
| Mac (retired) | 9 | 75 | 0.021 |
| not Windows | 4 | 170 | 0.009 |
| chassis type not among store PCs | 1 | 60 | 0.002 |

I4's tickets with a low-reading row (58): tickets named / caught by the lists (tickets, with interval limits):

| list | tickets_with_a_low_row | h3_tickets | h1_tickets | c025_tickets | c1_tickets | c5_tickets | h3_lo | h1_lo | c025_lo | c1_lo | c5_lo | h3_hi | h1_hi | c025_hi | c1_hi | c5_hi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main (per-issue) | 58 | 45 | 28 | 0.000 | 0.000 | 12 | 31 | 17 | 0.000 | 0.000 | 6.000 | 60 | 40 | 0.000 | 0.000 | 19 |
| fleet | 58 | 45 | 28 | 0.000 | 2.000 | 18 | 31 | 17 | 0.000 | 0.000 | 9.975 | 60 | 40 | 0.000 | 5.000 | 28 |

PCs that never send 7 days of readings in any 43-day input window of W22-W36 (counts only; the window rule is the frame's, readings up to 6 Sep). By registry status (all 439,223 registry PCs):

| registry status | pcs | never_7_days | no_reading_at_all | share_never_7_days |
|---|---|---|---|---|
| active population | 313613 | 21366 | 17526 | 0.068 |
| retired | 45120 | 20594 | 17039 | 0.456 |
| Mac (retired) | 6530 | 2942 | 2496 | 0.451 |
| Mac | 41062 | 2140 | 1372 | 0.052 |
| virtual machine | 29747 | 1134 | 925 | 0.038 |
| no profile (seen only before 1 Feb or only in history pulls) | 881 | 862 | 860 | 0.978 |
| other (retired) | 1046 | 304 | 272 | 0.291 |
| chassis type not among store PCs | 1067 | 41 | 33 | 0.038 |
| not Windows | 146 | 9 | 6 | 0.062 |
| virtual machine (retired) | 2 | 2 | 2 | 1.000 |
| ambiguous name (case variants with disjoint serials) | 9 | 0 | 0 | 0.000 |

Active population (not retired, Windows, physical; 313,613 PCs): 21,366 never send 7 days (6.8%), 17,526 send no reading at all. By chassis:

| chassis | pcs | never_7_days | no_reading_at_all | share_never_7_days |
|---|---|---|---|---|
| Desktop | 175010 | 11748 | 9938 | 0.067 |
| Notebook | 107646 | 8865 | 6974 | 0.082 |
| Mini PC | 10206 | 256 | 203 | 0.025 |
| Convertible | 11658 | 165 | 136 | 0.014 |
| All-in-One | 2486 | 144 | 135 | 0.058 |
| Mini Tower | 2391 | 109 | 82 | 0.046 |
| Laptop | 1013 | 67 | 50 | 0.066 |
| Lunch Box | 878 | 7 | 6 | 0.008 |
| Space Saving | 2325 | 5 | 2 | 0.002 |

By operating system:

| operating system | pcs | never_7_days | no_reading_at_all | share_never_7_days |
|---|---|---|---|---|
| Windows 11 Enterprise | 275323 | 19919 | 16271 | 0.072 |
| Windows 11 企业版 | 8914 | 1047 | 943 | 0.117 |
| Windows 10 Enterprise | 28001 | 309 | 231 | 0.011 |
| Windows 11 Pro | 358 | 59 | 54 | 0.165 |
| Windows 10 Education | 33 | 14 | 13 | 0.424 |
| Windows 11 Entreprise | 492 | 8 | 5 | 0.016 |
| Windows 10 企业版 | 12 | 6 | 6 | 0.500 |
| Windows 10 Pro | 417 | 2 | 1 | 0.005 |
| Windows 11 Enterprise Insider Preview | 7 | 2 | 2 | 0.286 |
| Windows 10 Enterprise Evaluation | 8 | 0 | 0 | 0.000 |
| Windows 10 Entreprise | 17 | 0 | 0 | 0.000 |
| Windows 11 Education | 16 | 0 | 0 | 0.000 |
| Windows 11 Enterprise Evaluation | 1 | 0 | 0 | 0.000 |
| Windows 11 Pro N | 9 | 0 | 0 | 0.000 |
| Windows 11 Pro for Workstations | 1 | 0 | 0 | 0.000 |
| Windows 11 企業版 | 4 | 0 | 0 | 0.000 |

By hardware model (the 40 models with most such PCs; the rest in "all other"):

| hardware model | pcs | never_7_days | no_reading_at_all | share_never_7_days |
|---|---|---|---|---|
| Dell Pro Slim Plus QBS1250 | 7984 | 4432 | 4040 | 0.555 |
| ThinkPad T14s Gen 6 | 12868 | 2666 | 1823 | 0.207 |
| Dell Pro Micro Plus QBM1250 | 6956 | 1722 | 1450 | 0.248 |
| Dell Pro 14 Plus PB14250 | 8758 | 1597 | 1297 | 0.182 |
| HP Pro SFF 400 G9 Desktop PC | 5659 | 1260 | 994 | 0.223 |
| HP EliteBook 8 G1i 14 inch Notebook Next Gen AI PC | 2988 | 809 | 590 | 0.271 |
| HP EliteDesk 8 Tower G1i Desktop AI PC | 1432 | 735 | 593 | 0.513 |
| Dell Pro Micro QCM1250 | 3623 | 665 | 498 | 0.184 |
| Dell Pro Tower Plus QBT1250 | 1394 | 592 | 592 | 0.425 |
| OptiPlex Micro 7010 | 4245 | 490 | 282 | 0.115 |
| Dell Pro Max Tower T2 FCT2250 | 2583 | 460 | 386 | 0.178 |
| ThinkPad P1 Gen 8 | 3398 | 427 | 328 | 0.126 |
| HP EliteBook 840 G8 Notebook PC | 7614 | 415 | 387 | 0.055 |
| Latitude 7450 | 13945 | 353 | 307 | 0.025 |
| Latitude 7440 | 8004 | 311 | 275 | 0.039 |
| Dell Pro Max 16 MC16250 | 1543 | 237 | 186 | 0.154 |
| OptiPlex SFF 7020 | 11037 | 236 | 111 | 0.021 |
| OptiPlex 3070 | 16282 | 212 | 198 | 0.013 |
| HP EliteBook 8 G1i 14 inch Notebook AI PC | 1153 | 210 | 200 | 0.182 |
| OptiPlex 3080 | 34134 | 201 | 151 | 0.006 |
| Latitude 7420 | 15017 | 177 | 141 | 0.012 |
| HP EliteBook 840 14 inch G11 Notebook PC | 4072 | 156 | 134 | 0.038 |
| OptiPlex Micro 7020 | 4332 | 152 | 123 | 0.035 |
| ThinkPad T14 Gen 6 | 151 | 151 | 150 | 1.000 |
| ThinkPad X1 Carbon Gen 13 | 669 | 149 | 113 | 0.223 |
| ThinkPad P1 Gen 7 | 3583 | 146 | 131 | 0.041 |
| HP EliteBook 840 14 inch G10 Notebook PC | 6005 | 122 | 113 | 0.020 |
| Latitude 7430 | 3996 | 121 | 108 | 0.030 |
| ThinkCentre M70a Gen 3 | 709 | 117 | 114 | 0.165 |
| HP EliteBook 8 G2i 14 inch Notebook Next Gen AI PC | 117 | 107 | 107 | 0.915 |
| HP EliteDesk 800 G6 Desktop Mini PC | 6803 | 107 | 84 | 0.016 |
| HP EliteDesk 800 G5 Desktop Mini | 2139 | 103 | 76 | 0.048 |
| Precision 5690 | 763 | 98 | 76 | 0.128 |
| HP EliteDesk 800 G6 Small Form Factor PC | 3414 | 84 | 75 | 0.025 |
| HP Elite Mini 800 G9 Desktop PC | 2743 | 83 | 64 | 0.030 |
| OptiPlex 3050 | 18428 | 58 | 48 | 0.003 |
| Precision 5560 | 1124 | 53 | 49 | 0.047 |
| OptiPlex 3090 | 4638 | 52 | 48 | 0.011 |
| ThinkPad L14 Gen 5 | 1725 | 52 | 36 | 0.030 |
| HP EliteDesk 8 Mini G1i Desktop AI PC | 232 | 49 | 43 | 0.211 |
| all other | 77353 | 1199 | 1005 | 0.016 |

Virtual-machine flag, every registry PC that is not retired:

| virtual-machine flag | pcs | never_7_days | no_reading_at_all | share_never_7_days |
|---|---|---|---|---|
| physical | 355666 | 23539 | 18923 | 0.066 |
| virtual machine | 29747 | 1134 | 925 | 0.038 |
| unknown (empty or sensor error) | 1112 | 879 | 874 | 0.790 |

Reading of the finding: the PCs that never send 7 days of readings are concentrated in the newest hardware models (for example 55% of one desktop model and 51% of one tower model) and in desktops and notebooks (about 7% and 8% of each); Windows 10 PCs are rarely affected (1%). The 45,120 retired PCs (46% never) are not part of the active fleet.

## 7. The delivered configs/improvements.yaml

I1 and I7 on, I2 to I6 off. See `configs/improvements.yaml` and the table at the end of `IMPROVEMENTS.md`.

## 8. What was not done, and limits

- Variants were fitted with one seed (seed 0), except I6 (five). Differences are read against the seed spread above; a single fit of BASE (seed 0) is below the seed mean at 5% on the main list by about 20 tickets.
- I4 builds a second population from the registry population; PCs outside it (Macs, virtual machines, retired) have no model, 373 of the 439 tickets without a BASE row.
- I1 uses the final assignment group as the team label; a reassigned ticket counts as its final team. The fix-type label for tickets outside the 8 issues is the nearest step-19e centroid of the close-note vector (an outcome label). The stack uses the step-21 ranker's scores, which are computed given the ticket's issue (as the step-21 numbers are), for the 8-issue tickets only.
- I7's problem definitions are mine (disk used 95% or more, display / driver-host events, event 41); they are counts of confirmed events, not a measure of whether an action fixed them.

## 9. Files

`reports/improve_v2/` (check_switches_off.csv/json, table_*.csv, tables.md, decision.json, i1_*.csv), `results/improve_v2/` (runs, fits, i1, i4, i7), `src/ew/improve/`, `configs/improvements.yaml`, `configs/experiments/improve_v2_*.yaml`, registry rows `improve_v2_*` in `results/runs/index.csv` / `.parquet`.
