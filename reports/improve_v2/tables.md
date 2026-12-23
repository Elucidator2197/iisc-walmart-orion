# improve_v2: tables


## I2: cleaner healthy examples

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


## I3: any-ticket first, then the issue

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


## I4: low-reading PCs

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


## I5: calibration weeks per issue (per-issue choice)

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


## I5_driver_w26_31: calibration: Driver on W26-W31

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


## I6: seed averaging (5 seeds)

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
