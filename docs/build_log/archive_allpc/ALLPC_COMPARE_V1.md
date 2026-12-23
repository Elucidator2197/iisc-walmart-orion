# ALLPC_COMPARE_V1: stage-1 comparisons on ALL PCs (Windows, Mac, VM), rolling folds

Contest `allpc_compare_v1`. One system for all PCs; 11 issues; folds: 1 train W22-W27 / check W28-W31, 2 train W22-W31 / check W32-W34, 3 train W22-W34 / check W35-W37 (alert weeks Saturday-Friday). The final test W38-W42 is not read. Measures per scorable ticket: top-3 / top-1 (an issue of the ticket is among the 3 highest / the highest chance of the PC's row on its alert Saturday; issues open at that time are not offered) and the fleet list at 0.25 / 1 / 5% (one issue per PC; per Saturday the PCs with the highest chance until the share of that Saturday's eligible PCs is reached). Intervals: 1,000 resamples of PCs, paired, the 3 folds pooled. Decision rule (owner): keep the current choice unless another beats it beyond the seed spread with a pooled paired interval above zero. Hours = resolved minus opened as recorded, uncapped; each hours figure shown with its ticket count and median hours, tickets without a resolved time counted apart.

## The current choice and the seed spread

Current choice: XGBoost per issue (step-16 setting), inputs A4, window 43 days, gap 1 day, label window 7 days, 20 healthy rows per case, class balance by scale_pos_weight, isotonic calibration on the last 4 training weeks, weekly Saturday fleet list. Five seeds of the same fit: pooled top-3 tickets range 46 (the seed spread used below); 1% catches range 13.

| seed | fold1_h3 | fold1_c1 | fold2_h3 | fold2_c1 | fold3_h3 | fold3_c1 | pooled_h3 | pooled_c1 | pooled_h1 |
|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 1,463 | 186 | 944 | 135 | 900 | 152 | 3,307 | 473 | 1,936 |
| 1.0 | 1,461 | 191 | 949 | 125 | 909 | 148 | 3,319 | 464 | 1,918 |
| 2.0 | 1,443 | 184 | 945 | 131 | 902 | 156 | 3,290 | 471 | 1,911 |
| 3.0 | 1,439 | 199 | 941 | 124 | 893 | 153 | 3,273 | 476 | 1,897 |
| 4.0 | 1,458 | 197 | 932 | 122 | 909 | 144 | 3,299 | 463 | 1,884 |

## How this run was done and what was reduced

- **Time.** Started 2 Nov 00:31. About 2.3 h ran before a stop for free disk (02:49), then 15.6 h from 14:53 on 2 Nov to 06:30 on 3 Nov: about 17.9 h of running time, with 12 h stopped in between. The estimate printed first was 15 h, over the 14 h limit, so settings were reduced for every candidate alike (below); the run still took longer because of a period with 6 instead of 11 parallel fits (kept disk swap down), CatBoost fits that cost 3 times XGBoost, and about 1 h lost to three process hangs and one leak, all fixed (below).
- **Reductions (same rule for every candidate of a choice).** C1: complete (17 candidates). C2: 4 settings. C5, C6: complete. C7: 16 settings per family drawn at random from the brief's grids (caps in the all-settings table), screened on fold 3 only (healthy ratio 10, calibration on 2 weeks), the best 3 per family on all folds under the standard protocol. C8: the best setting of the 2 best families (CatBoost and the current XGBoost), 5 seeds each. C10: one setting per net. C12: the weekly-trained model is applied to daily rows, not retrained. C14: 2 to 4 settings per detector chosen by stability, fusion set F3 only.
- **Problems found and fixed during the run.** (1) C4: a 14-day label lets the last training week carry labels from the first check week; the first run (+116 top-3 tickets) is shown but not used; the purged run is the one decided on. (2) Two forked worker pools hung after PyTorch or BLAS threads had run in the parent (C10 nets, C14 detectors): the nets and the detector workers now run in spawned processes. (3) C12: the ticket-to-alert-row match used different date units, so the daily arms first caught 0 tickets; fixed and re-run.
- **Disk.** The owner set the floor to 22 GB, then 10 GB, then 5 GB. Free disk was 19.7 GB at the end; temporary files (sequence tensors, the memory-mapped detector inputs, the daily frame) were deleted: 3.5 GB freed.
- **Not read.** The final test W38-W42; no reading after Fri 18 Sep; no BigQuery; no new pulls; no tests, gates or audit; no git. Privacy scan of the new documents, reports, scripts and configs: 0 findings.


## C1. input set

Current choice: A4 (all six groups).
Candidates and ranges: 6 input sets (A1 profile+platform, A2 history, A3 readings+presence+profile, A3r without presence, A4 without PRESENCE, A4 without NEW) and A4 with each of 11 summary statistics dropped.

Settings: 17 settings tried (17 on all 3 folds); mean top-3 tickets per fold: best 1107, median 1098, worst 891.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| A4 minus trend | 1470 / 945 / 907 | 3,322 [3,200, 3,460] | +15 [-14, +47] | 1,902 [1,806, 2,007] | 189 / 131 / 148 | 468 [417, 524] | -5 [-24, +14] | 822 [755, 891] | 10,420 h (468 tickets; median 0.6 h; 4 without resolved time) |
| A4 minus cusum | 1463 / 946 / 901 | 3,310 [3,193, 3,445] | +3 [-26, +34] | 1,952 [1,855, 2,055] | 184 / 119 / 153 | 456 [405, 510] | -17 [-35, +0] | 820 [758, 888] | 9,885 h (456 tickets; median 0.7 h; 4 without resolved time) |
| A4 minus max | 1456 / 950 / 903 | 3,309 [3,188, 3,438] | +2 [-27, +36] | 1,916 [1,825, 2,021] | 194 / 119 / 164 | 477 [425, 531] | +4 [-21, +27] | 853 [788, 923] | 9,659 h (477 tickets; median 0.6 h; 2 without resolved time) |
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| A3 | 1457 / 940 / 910 | 3,307 [3,188, 3,446] | +0 [-31, +31] | 1,933 [1,840, 2,038] | 178 / 110 / 139 | 427 [381, 480] | -46 [-77, -17] | 750 [694, 812] | 5,139 h (427 tickets; median 0.6 h; 1 without resolved time) |
| A4 minus slope | 1461 / 946 / 895 | 3,302 [3,181, 3,437] | -5 [-33, +24] | 1,905 [1,812, 2,013] | 190 / 124 / 152 | 466 [418, 519] | -7 [-25, +11] | 817 [756, 884] | 10,995 h (466 tickets; median 0.7 h; 3 without resolved time) |
| A4 minus min | 1465 / 939 / 897 | 3,301 [3,181, 3,433] | -6 [-32, +20] | 1,951 [1,859, 2,056] | 191 / 127 / 160 | 478 [429, 533] | +5 [-12, +22] | 837 [775, 907] | 10,969 h (478 tickets; median 0.6 h; 4 without resolved time) |
| A4 minus first | 1454 / 943 / 901 | 3,298 [3,177, 3,430] | -9 [-35, +18] | 1,884 [1,790, 1,989] | 190 / 121 / 148 | 459 [410, 513] | -14 [-32, +1] | 812 [748, 878] | 9,831 h (459 tickets; median 0.6 h; 4 without resolved time) |
| A3r | 1449 / 936 / 909 | 3,294 [3,174, 3,427] | -13 [-47, +22] | 1,874 [1,781, 1,976] | 173 / 90 / 126 | 389 [346, 437] | -84 [-117, -52] | 710 [653, 770] | 6,115 h (389 tickets; median 0.6 h; 1 without resolved time) |
| A4 minus last | 1463 / 936 / 894 | 3,293 [3,166, 3,423] | -14 [-45, +18] | 1,923 [1,829, 2,022] | 183 / 123 / 153 | 459 [412, 512] | -14 [-33, +4] | 817 [752, 884] | 9,066 h (459 tickets; median 0.6 h; 3 without resolved time) |
| A4 minus delta | 1453 / 942 / 889 | 3,284 [3,166, 3,419] | -23 [-49, +5] | 1,922 [1,829, 2,030] | 185 / 127 / 148 | 460 [412, 515] | -13 [-28, +2] | 820 [756, 888] | 9,898 h (460 tickets; median 0.7 h; 3 without resolved time) |
| A4_noPRES | 1464 / 916 / 902 | 3,282 [3,166, 3,419] | -25 [-58, +9] | 1,895 [1,807, 2,001] | 199 / 119 / 143 | 461 [408, 518] | -12 [-35, +10] | 790 [726, 860] | 11,041 h (461 tickets; median 0.6 h; 3 without resolved time) |
| A4 minus std | 1454 / 940 / 886 | 3,280 [3,158, 3,411] | -27 [-55, +1] | 1,905 [1,814, 2,007] | 187 / 125 / 147 | 459 [410, 513] | -14 [-31, +3] | 815 [754, 884] | 11,428 h (459 tickets; median 0.6 h; 4 without resolved time) |
| A4 minus ndays | 1438 / 937 / 897 | 3,272 [3,148, 3,409] | -35 [-64, -4] | 1,897 [1,805, 1,999] | 193 / 115 / 157 | 465 [417, 518] | -8 [-26, +8] | 798 [737, 868] | 9,879 h (465 tickets; median 0.6 h; 2 without resolved time) |
| A4_noNEW | 1436 / 926 / 907 | 3,269 [3,150, 3,400] | -38 [-79, +2] | 1,839 [1,752, 1,946] | 186 / 121 / 146 | 453 [403, 503] | -20 [-48, +6] | 778 [715, 844] | 10,032 h (453 tickets; median 0.6 h; 4 without resolved time) |
| A4 minus mean | 1441 / 931 / 893 | 3,265 [3,149, 3,398] | -42 [-75, -4] | 1,851 [1,760, 1,953] | 191 / 117 / 154 | 462 [412, 516] | -11 [-33, +9] | 794 [730, 860] | 10,492 h (462 tickets; median 0.7 h; 3 without resolved time) |
| A1 | 1443 / 895 / 841 | 3,179 [3,059, 3,308] | -128 [-176, -76] | 1,805 [1,712, 1,901] | 149 / 68 / 108 | 325 [284, 371] | -148 [-186, -107] | 608 [553, 668] | 4,440 h (325 tickets; median 0.6 h; 4 without resolved time) |
| A2 | 1154 / 764 / 756 | 2,674 [2,551, 2,801] | -633 [-702, -569] | 1,707 [1,615, 1,805] | 122 / 94 / 96 | 312 [270, 357] | -161 [-201, -120] | 494 [438, 551] | 12,601 h (312 tickets; median 1.0 h; 5 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: A4 minus trend, +15 tickets against the current choice [95% -14, +47]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C2. input window

Current choice: 43 days.
Candidates and ranges: input window 14 and 28 days (against 43): span14 / span28 on the same weeks; span14x / span28x on a longer training period (training from W18 / W20 instead of W22, the extra weeks being the weeks the shorter window makes usable). 4 settings (REDUCED from a finer grid).

Settings: 4 settings tried (4 on all 3 folds); mean top-3 tickets per fold: best 1092, median 1084, worst 1070.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| span28 | 1443 / 925 / 908 | 3,276 [3,154, 3,412] | -31 [-71, +9] | 1,906 [1,813, 2,005] | 182 / 118 / 164 | 464 [416, 517] | -9 [-36, +17] | 827 [763, 894] | 8,893 h (464 tickets; median 0.6 h; 1 without resolved time) |
| span28x | 1424 / 936 / 907 | 3,267 [3,148, 3,403] | -40 [-84, +2] | 1,889 [1,795, 1,993] | 187 / 111 / 158 | 456 [407, 506] | -17 [-47, +10] | 841 [779, 911] | 8,725 h (456 tickets; median 0.6 h; 3 without resolved time) |
| span14x | 1423 / 924 / 887 | 3,234 [3,108, 3,368] | -73 [-116, -27] | 1,783 [1,688, 1,883] | 181 / 120 / 146 | 447 [401, 493] | -26 [-55, +4] | 804 [743, 869] | 9,628 h (447 tickets; median 0.7 h; 3 without resolved time) |
| span14 | 1417 / 925 / 869 | 3,211 [3,088, 3,345] | -96 [-138, -53] | 1,810 [1,721, 1,907] | 177 / 119 / 152 | 448 [402, 500] | -25 [-56, +3] | 755 [698, 819] | 7,774 h (448 tickets; median 0.6 h; 3 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: span28, -31 tickets against the current choice [95% -71, +9]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C3. gap before the alert day

Current choice: 1 day.
Candidates and ranges: gap before the alert day 3 days (against 1).

Settings: 1 settings tried (1 on all 3 folds); mean top-3 tickets per fold: best 1086, median 1086, worst 1086.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| gap 3 | 1424 / 937 / 896 | 3,257 [3,140, 3,395] | -50 [-87, -11] | 1,885 [1,792, 1,986] | 195 / 120 / 145 | 460 [411, 513] | -13 [-37, +10] | 805 [740, 875] | 10,516 h (460 tickets; median 0.6 h; 3 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: gap 3, -50 tickets against the current choice [95% -87, -11]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C4. label window

Current choice: 7 days.
Candidates and ranges: label window 14 days (against 7), scored on the same tickets at their own Saturday (the 14-day frame lists each ticket twice, once per Saturday of its window; the comparison uses the first copy only). Two runs: NOT purged (the last training week keeps labels from tickets opened in the first check week: a leak, shown for the record, not used for the decision) and purged (the last training week left out, so no training label reaches into the check weeks).

Settings: 2 settings tried (2 on all 3 folds); mean top-3 tickets per fold: best 1141, median 1118, worst 1096.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| label window 14 days, NOT purged (last training week's label | 1538 / 962 / 923 | 3,423 [3,298, 3,553] | +116 [+69, +162] | 2,001 [1,907, 2,107] | 195 / 133 / 153 | 481 [434, 539] | +8 [-16, +34] | 850 [786, 918] | 10,967 h (481 tickets; median 0.6 h; 3 without resolved time) |
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| label window 14 days, last training week purged | 1455 / 942 / 890 | 3,287 [3,168, 3,429] | -20 [-58, +24] | 1,854 [1,760, 1,958] | 177 / 136 / 136 | 449 [400, 502] | -24 [-48, +1] | 753 [695, 817] | 11,291 h (449 tickets; median 0.6 h; 3 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: label window 14 days, last training week purged, -20 tickets against the current choice [95% -58, +24]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C5. healthy rows per case

Current choice: 20.
Candidates and ranges: healthy rows per case in training: 5, 10, 40, 50 (against 20).

Settings: 4 settings tried (4 on all 3 folds); mean top-3 tickets per fold: best 1100, median 1095, worst 1088.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| 5 per case | 1468 / 934 / 898 | 3,300 [3,178, 3,437] | -7 [-44, +28] | 1,861 [1,771, 1,964] | 191 / 127 / 147 | 465 [418, 522] | -8 [-33, +17] | 789 [730, 853] | 9,693 h (465 tickets; median 0.6 h; 4 without resolved time) |
| 10 per case | 1457 / 938 / 897 | 3,292 [3,173, 3,427] | -15 [-48, +19] | 1,914 [1,823, 2,016] | 195 / 121 / 152 | 468 [421, 520] | -5 [-26, +16] | 822 [760, 887] | 10,834 h (468 tickets; median 0.6 h; 3 without resolved time) |
| 50 per case | 1427 / 948 / 903 | 3,278 [3,157, 3,412] | -29 [-61, +4] | 1,881 [1,788, 1,985] | 185 / 112 / 143 | 440 [394, 491] | -33 [-57, -10] | 791 [729, 861] | 7,361 h (440 tickets; median 0.6 h; 2 without resolved time) |
| 40 per case | 1434 / 938 / 892 | 3,264 [3,146, 3,397] | -43 [-77, -7] | 1,925 [1,830, 2,025] | 195 / 119 / 150 | 464 [416, 517] | -9 [-31, +12] | 825 [762, 899] | 9,572 h (464 tickets; median 0.6 h; 3 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: 5 per case, -7 tickets against the current choice [95% -44, +28]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C6. training weights

Current choice: class balance by scale_pos_weight (healthy rows / case rows).
Candidates and ranges: training weights: frame weights, class-balanced, positive weight x2, x5, recency half-life 4 and 8 weeks (against the class balance by scale_pos_weight).

Settings: 6 settings tried (6 on all 3 folds); mean top-3 tickets per fold: best 1107, median 1096, worst 1075.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| recency half-life 4 weeks | 1473 / 942 / 905 | 3,320 [3,198, 3,451] | +13 [-24, +49] | 1,876 [1,787, 1,977] | 189 / 105 / 127 | 421 [373, 470] | -52 [-82, -26] | 770 [711, 837] | 9,689 h (421 tickets; median 0.6 h; 1 without resolved time) |
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| class-balanced weights | 1449 / 948 / 902 | 3,299 [3,182, 3,431] | -8 [-34, +19] | 1,928 [1,835, 2,033] | 187 / 122 / 156 | 465 [416, 519] | -8 [-24, +7] | 802 [743, 869] | 9,855 h (465 tickets; median 0.6 h; 3 without resolved time) |
| recency half-life 8 weeks | 1457 / 942 / 890 | 3,289 [3,168, 3,424] | -18 [-49, +15] | 1,889 [1,799, 1,994] | 197 / 114 / 141 | 452 [404, 502] | -21 [-49, +1] | 791 [732, 856] | 9,375 h (452 tickets; median 0.6 h; 3 without resolved time) |
| positive weight x2 | 1444 / 937 / 905 | 3,286 [3,166, 3,422] | -21 [-55, +13] | 1,868 [1,780, 1,972] | 184 / 110 / 143 | 437 [387, 489] | -36 [-60, -15] | 790 [730, 855] | 8,675 h (437 tickets; median 0.6 h; 1 without resolved time) |
| positive weight x5 | 1441 / 919 / 873 | 3,233 [3,109, 3,366] | -74 [-109, -37] | 1,802 [1,717, 1,902] | 168 / 94 / 129 | 391 [348, 438] | -82 [-112, -56] | 713 [657, 776] | 8,748 h (391 tickets; median 0.7 h; 1 without resolved time) |
| frame weights | 1418 / 915 / 893 | 3,226 [3,105, 3,364] | -81 [-125, -40] | 1,799 [1,710, 1,899] | 198 / 111 / 143 | 452 [403, 502] | -21 [-50, +6] | 815 [751, 881] | 7,917 h (452 tickets; median 0.6 h; 4 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: recency half-life 4 weeks, +13 tickets against the current choice [95% -24, +49]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C7. classifier

Current choice: XGBoost step-16 setting (lr 0.03, depth 3, 200 trees).
Candidates and ranges: XGBoost, LightGBM, CatBoost, random forest, logistic regression (l1, l2, elastic net), MLP: 16 settings per family drawn at random from the brief's grids (caps in the table below), screened on fold 3 (ratio 10, calibration on 2 weeks), the best 3 per family on all folds under the standard protocol.

Settings: 114 settings tried (18 on all 3 folds); mean top-3 tickets per fold: best 1110, median 1077, worst 960.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| cat #4 | 1470 / 951 / 908 | 3,329 [3,211, 3,464] | +22 [-23, +63] | 1,896 [1,806, 1,997] | 189 / 138 / 146 | 473 [423, 530] | +0 [-29, +29] | 855 [791, 926] | 9,210 h (473 tickets; median 0.7 h; 3 without resolved time) |
| cat #0 | 1464 / 948 / 904 | 3,316 [3,192, 3,453] | +9 [-31, +49] | 1,894 [1,800, 1,997] | 195 / 132 / 149 | 476 [426, 529] | +3 [-23, +29] | 819 [756, 892] | 15,521 h (476 tickets; median 0.6 h; 4 without resolved time) |
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| rf #9 | 1445 / 938 / 906 | 3,289 [3,167, 3,424] | -18 [-56, +20] | 1,857 [1,766, 1,959] | 160 / 119 / 40 | 319 [281, 364] | -154 [-188, -121] | 690 [632, 758] | 3,740 h (319 tickets; median 0.7 h; 1 without resolved time) |
| rf #10 | 1437 / 937 / 913 | 3,287 [3,163, 3,423] | -20 [-64, +22] | 1,885 [1,794, 1,985] | 184 / 112 / 138 | 434 [386, 485] | -39 [-68, -9] | 779 [713, 844] | 6,147 h (434 tickets; median 0.6 h; 1 without resolved time) |
| rf #5 | 1431 / 941 / 902 | 3,274 [3,153, 3,407] | -33 [-77, +14] | 1,835 [1,742, 1,932] | 197 / 143 / 146 | 486 [432, 537] | +13 [-21, +45] | 853 [788, 922] | 9,976 h (486 tickets; median 0.7 h; 4 without resolved time) |
| lr #5 | 1456 / 916 / 902 | 3,274 [3,152, 3,406] | -33 [-83, +14] | 1,826 [1,733, 1,924] | 168 / 113 / 141 | 422 [377, 471] | -51 [-86, -17] | 817 [752, 886] | 13,715 h (422 tickets; median 0.7 h; 3 without resolved time) |
| xgb #3 | 1442 / 927 / 899 | 3,268 [3,142, 3,407] | -39 [-84, +5] | 1,838 [1,753, 1,938] | 186 / 130 / 155 | 471 [426, 522] | -2 [-31, +26] | 743 [685, 809] | 9,486 h (471 tickets; median 0.7 h; 2 without resolved time) |
| cat #8 | 1451 / 913 / 885 | 3,249 [3,129, 3,380] | -58 [-105, -12] | 1,911 [1,811, 2,018] | 194 / 148 / 164 | 506 [451, 563] | +33 [+4, +64] | 858 [793, 927] | 11,598 h (506 tickets; median 0.7 h; 6 without resolved time) |
| xgb #8 | 1431 / 924 / 892 | 3,247 [3,122, 3,383] | -60 [-99, -17] | 1,870 [1,781, 1,974] | 186 / 108 / 148 | 442 [395, 496] | -31 [-57, -4] | 804 [744, 876] | 9,826 h (442 tickets; median 0.7 h; 3 without resolved time) |
| lr #14 | 1431 / 908 / 875 | 3,214 [3,090, 3,346] | -93 [-144, -42] | 1,773 [1,689, 1,869] | 175 / 116 / 131 | 422 [377, 472] | -51 [-86, -18] | 769 [712, 835] | 6,569 h (422 tickets; median 0.7 h; 2 without resolved time) |
| lgbm #5 | 1515 / 861 / 829 | 3,205 [3,089, 3,330] | -102 [-153, -50] | 1,697 [1,611, 1,796] | 101 / 68 / 94 | 263 [225, 303] | -210 [-255, -172] | 518 [468, 573] | 4,882 h (263 tickets; median 0.6 h; 0 without resolved time) |
| xgb #9 | 1408 / 914 / 876 | 3,198 [3,076, 3,325] | -109 [-155, -61] | 1,785 [1,696, 1,883] | 184 / 105 / 133 | 422 [371, 474] | -51 [-81, -21] | 730 [667, 794] | 6,270 h (422 tickets; median 0.6 h; 1 without resolved time) |
| mlp #8 | 1423 / 883 / 866 | 3,172 [3,051, 3,295] | -135 [-191, -78] | 1,687 [1,601, 1,775] | 146 / 103 / 106 | 355 [312, 405] | -118 [-155, -80] | 602 [550, 662] | 5,991 h (355 tickets; median 0.7 h; 1 without resolved time) |
| mlp #15 | 1430 / 876 / 864 | 3,170 [3,052, 3,291] | -137 [-193, -83] | 1,703 [1,618, 1,789] | 145 / 85 / 116 | 346 [303, 394] | -127 [-166, -89] | 613 [561, 674] | 5,522 h (346 tickets; median 0.7 h; 0 without resolved time) |
| mlp #7 | 1429 / 877 / 862 | 3,168 [3,050, 3,293] | -139 [-194, -84] | 1,690 [1,602, 1,778] | 146 / 92 / 111 | 349 [308, 396] | -124 [-163, -88] | 608 [556, 669] | 5,381 h (349 tickets; median 0.7 h; 1 without resolved time) |
| lr #11 | 1282 / 863 / 832 | 2,977 [2,856, 3,103] | -330 [-391, -274] | 1,698 [1,605, 1,794] | 157 / 109 / 120 | 386 [342, 432] | -87 [-123, -53] | 667 [610, 729] | 11,022 h (386 tickets; median 0.6 h; 2 without resolved time) |
| lgbm #15 | 1335 / 811 / 817 | 2,963 [2,846, 3,093] | -344 [-399, -287] | 1,633 [1,540, 1,723] | 98 / 89 / 113 | 300 [263, 340] | -173 [-213, -135] | 644 [588, 705] | 7,703 h (300 tickets; median 0.8 h; 1 without resolved time) |
| lgbm #3 | 1281 / 794 / 805 | 2,880 [2,762, 3,008] | -427 [-485, -369] | 1,463 [1,385, 1,548] | 127 / 68 / 41 | 236 [205, 276] | -237 [-281, -198] | 481 [437, 534] | 1,384 h (236 tickets; median 0.6 h; 0 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: cat #4, +22 tickets against the current choice [95% -23, +63]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C8. seed averaging

Current choice: 1 seed.
Candidates and ranges: the 2 best classifiers of C7: 1 seed against the average of 5 seeds.

Settings: 12 settings tried (12 on all 3 folds); mean top-3 tickets per fold: best 1113, median 1101, worst 1088.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| cat: cat #4 (5-seed average) | 1461 / 957 / 920 | 3,338 [3,220, 3,472] | +31 [-10, +73] | 1,932 [1,833, 2,034] | 196 / 143 / 164 | 503 [451, 562] | +30 [+2, +56] | 862 [794, 935] | 12,488 h (503 tickets; median 0.7 h; 3 without resolved time) |
| cat: cat #4 | 1470 / 951 / 908 | 3,329 [3,211, 3,464] | +22 [-23, +63] | 1,896 [1,806, 1,997] | 189 / 138 / 146 | 473 [423, 530] | +0 [-29, +29] | 855 [791, 926] | 9,210 h (473 tickets; median 0.7 h; 3 without resolved time) |
| cat: cat #4 | 1469 / 948 / 908 | 3,325 [3,201, 3,459] | +18 [-26, +62] | 1,899 [1,802, 2,000] | 191 / 134 / 154 | 479 [428, 535] | +6 [-22, +33] | 839 [771, 908] | 7,746 h (479 tickets; median 0.6 h; 3 without resolved time) |
| xgb: A4_current | 1461 / 949 / 909 | 3,319 [3,199, 3,460] | +12 [-20, +45] | 1,918 [1,822, 2,024] | 191 / 125 / 148 | 464 [416, 517] | -9 [-30, +10] | 812 [747, 883] | 9,439 h (464 tickets; median 0.7 h; 3 without resolved time) |
| xgb: A4_current (5-seed average) | 1454 / 948 / 910 | 3,312 [3,195, 3,447] | +5 [-22, +31] | 1,935 [1,838, 2,041] | 196 / 127 / 157 | 480 [429, 534] | +7 [-10, +23] | 830 [768, 899] | 10,574 h (480 tickets; median 0.6 h; 4 without resolved time) |
| xgb: A4_current | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | +0 [+0, +0] | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | +0 [+0, +0] | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| cat: cat #4 | 1470 / 937 / 893 | 3,300 [3,178, 3,434] | -7 [-51, +37] | 1,870 [1,779, 1,970] | 192 / 124 / 163 | 479 [428, 535] | +6 [-21, +35] | 837 [773, 912] | 9,568 h (479 tickets; median 0.6 h; 3 without resolved time) |
| xgb: A4_current | 1458 / 932 / 909 | 3,299 [3,177, 3,437] | -8 [-41, +27] | 1,884 [1,785, 1,987] | 197 / 122 / 144 | 463 [413, 518] | -10 [-28, +10] | 802 [737, 867] | 9,865 h (463 tickets; median 0.6 h; 4 without resolved time) |
| xgb: A4_current | 1443 / 945 / 902 | 3,290 [3,173, 3,422] | -17 [-49, +14] | 1,911 [1,819, 2,016] | 184 / 131 / 156 | 471 [420, 527] | -2 [-23, +18] | 805 [740, 875] | 10,883 h (471 tickets; median 0.7 h; 3 without resolved time) |
| xgb: A4_current | 1439 / 941 / 893 | 3,273 [3,152, 3,407] | -34 [-65, -2] | 1,897 [1,805, 2,004] | 199 / 124 / 153 | 476 [425, 529] | +3 [-22, +25] | 807 [744, 880] | 10,277 h (476 tickets; median 0.6 h; 3 without resolved time) |
| cat: cat #4 | 1438 / 944 / 890 | 3,272 [3,156, 3,406] | -35 [-81, +6] | 1,917 [1,826, 2,018] | 186 / 136 / 159 | 481 [432, 536] | +8 [-18, +36] | 813 [752, 881] | 12,070 h (481 tickets; median 0.7 h; 3 without resolved time) |
| cat: cat #4 | 1435 / 935 / 895 | 3,265 [3,142, 3,404] | -42 [-88, +1] | 1,857 [1,766, 1,959] | 188 / 128 / 159 | 475 [424, 528] | +2 [-28, +29] | 834 [769, 903] | 9,687 h (475 tickets; median 0.7 h; 1 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: cat: cat #4 (5-seed average), +31 tickets against the current choice [95% -10, +73]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C9. multi-issue structure

Current choice: one binary model per issue.
Candidates and ranges: one binary model per issue (current), one multiclass model, any ticket then the issue: (a) the any-ticket chance times the current per-issue chances renormalised to sum to 1 (the order of the issues within a PC is then the current one by construction, so top-3 and top-1 equal the current choice; only the fleet-list key differs) and (b) the any-ticket chance times a multiclass model fitted on the case rows only.

Settings: 3 settings tried (3 on all 3 folds); mean top-3 tickets per fold: best 1102, median 1055, worst 1001.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| any ticket, then the issue (renormalised) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | +0 [+0, +0] | 1,936 [1,845, 2,041] | 184 / 135 / 146 | 465 [412, 519] | -8 [-35, +16] | 842 [775, 915] | 12,348 h (465 tickets; median 0.6 h; 4 without resolved time) |
| one multiclass model | 1335 / 926 / 905 | 3,166 [3,052, 3,292] | -141 [-197, -84] | 1,563 [1,480, 1,651] | 188 / 119 / 146 | 453 [403, 505] | -20 [-56, +13] | 679 [621, 744] | 10,070 h (453 tickets; median 0.8 h; 3 without resolved time) |
| any ticket, then the issue (multiclass on cases) | 1353 / 840 / 809 | 3,002 [2,891, 3,132] | -305 [-373, -239] | 1,416 [1,339, 1,506] | 171 / 119 / 122 | 412 [366, 462] | -61 [-99, -25] | 663 [605, 724] | 11,834 h (412 tickets; median 0.7 h; 2 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: any ticket, then the issue (renormalised), +0 tickets against the current choice [95% +0, +0]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C10. sequence nets stacked

Current choice: none.
Candidates and ranges: GRU and TCN on the daily event-count sequences of the 43-day window (66 count channels + 5 day-present flags), trained on 10 healthy rows per case, their out-of-fold chances (3 week groups) stacked as extra inputs of the XGBoost. REDUCED: ONE setting per net (hidden size 32, dropout 0.1, learning rate 0.001, frame weights, 8 epochs), not a grid.

Settings: 2 settings tried (2 on all 3 folds); mean top-3 tickets per fold: best 1103, median 1100, worst 1096.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| GRU h32 d0.1 lr0.001 frame | 1477 / 933 / 898 | 3,308 [3,185, 3,443] | +1 [-30, +34] | 1,949 [1,860, 2,049] | 199 / 121 / 153 | 473 [425, 528] | +0 [-25, +21] | 824 [761, 891] | 10,816 h (473 tickets; median 0.6 h; 2 without resolved time) |
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| TCN h32 d0.1 lr0.001 frame | 1451 / 948 / 890 | 3,289 [3,168, 3,425] | -18 [-44, +10] | 1,891 [1,800, 1,997] | 182 / 129 / 149 | 460 [409, 514] | -13 [-32, +3] | 802 [738, 868] | 9,915 h (460 tickets; median 0.7 h; 4 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: GRU h32 d0.1 lr0.001 frame, +1 tickets against the current choice [95% -30, +34]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C11. calibration

Current choice: isotonic, last 4 training weeks.
Candidates and ranges: calibration: isotonic, Platt, none; last 4 and 6 training weeks; per issue the method with the lowest Brier score inside the training weeks.

Settings: 6 settings tried (6 on all 3 folds); mean top-3 tickets per fold: best 1113, median 1092, worst 1017.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| isotonic, last 6 weeks | 1464 / 957 / 917 | 3,338 [3,218, 3,472] | +31 [+2, +61] | 1,966 [1,871, 2,069] | 186 / 126 / 140 | 452 [404, 509] | -21 [-37, -6] | 824 [763, 893] | 10,735 h (452 tickets; median 0.7 h; 3 without resolved time) |
| per-issue choice (isotonic / Platt / none by leave-one-pair- | 1466 / 945 / 913 | 3,324 [3,205, 3,456] | +17 [-30, +60] | 1,935 [1,842, 2,037] | 185 / 117 / 153 | 455 [406, 508] | -18 [-44, +7] | 820 [755, 886] | 9,715 h (455 tickets; median 0.7 h; 1 without resolved time) |
| isotonic, last 4 weeks (current) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | +0 [+0, +0] | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | +0 [+0, +0] | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| Platt, last 6 weeks | 1410 / 934 / 898 | 3,242 [3,121, 3,368] | -65 [-114, -17] | 1,898 [1,809, 2,003] | 179 / 117 / 150 | 446 [398, 498] | -27 [-54, -4] | 783 [720, 846] | 9,771 h (446 tickets; median 0.7 h; 1 without resolved time) |
| Platt, last 4 weeks | 1415 / 930 / 895 | 3,240 [3,121, 3,371] | -67 [-111, -24] | 1,887 [1,798, 1,997] | 189 / 117 / 152 | 458 [408, 510] | -15 [-43, +8] | 785 [727, 849] | 10,077 h (458 tickets; median 0.6 h; 2 without resolved time) |
| none (raw chances) | 1381 / 868 / 802 | 3,051 [2,932, 3,177] | -256 [-315, -199] | 1,489 [1,411, 1,586] | 128 / 89 / 92 | 309 [273, 351] | -164 [-198, -128] | 610 [558, 671] | 5,002 h (309 tickets; median 0.8 h; 1 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: isotonic, last 6 weeks, +31 tickets against the current choice [95% +2, +61]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C12. scoring cadence

Current choice: weekly Saturday.
Candidates and ranges: weekly Saturday list, daily list (each day b/7 % of that day's eligible PCs), Saturday + daily top-up (Saturday b/2 plus b/12 on each of the 6 following days), at equal alerts per week (b = 1% and 5%). REDUCED: the weekly-trained model is applied to the daily rows, it is NOT retrained on daily rows (direct_daily_v1 found retraining on daily rows cost about an hour of fitting for no gain). Tickets: those opened from 6 days after the first alert day to the last alert day (Sat 12 Sep at the latest), the same set for all arms.

Caught tickets at equal alerts per week (the same tickets for all arms; the weekly-trained model, not retrained on daily rows):

| budget_pct_per_week | arm | caught_pooled | lo | hi | tickets | diff_vs_weekly | diff_lo | diff_hi |
|---|---|---|---|---|---|---|---|---|
| 1.0 | weekly Saturday list | 297 | 260 | 339 | 3061 |  |  |  |
| 1.0 | daily list (b/7 each day) | 137 | 112 | 168 | 3061 | -160 | -190 | -132 |
| 1.0 | Saturday b/2 + daily top-up b/12 (6 days) | 205 | 174 | 241 | 3061 | -92.0 | -114 | -73.0 |
| 5.0 | weekly Saturday list | 522 | 474 | 577 | 3061 |  |  |  |
| 5.0 | daily list (b/7 each day) | 324 | 285 | 369 | 3061 | -198 | -229 | -166 |
| 5.0 | Saturday b/2 + daily top-up b/12 (6 days) | 405 | 362 | 452 | 3061 | -117 | -140 | -94.0 |

By fold, with hours:

| fold | budget_pct_per_week | arm | tickets | caught | hours_of_caught_tickets | median_hours_of_tickets |
|---|---|---|---|---|---|---|
| fold1 | 1.0 | weekly Saturday list | 1656 | 141 | 1,919 | 1.1 |
| fold2 | 1.0 | weekly Saturday list | 927 | 102 | 2,978 | 1.5 |
| fold3 | 1.0 | weekly Saturday list | 478 | 54.0 | 1,587 | 1.1 |
| fold1 | 1.0 | daily list (b/7 each day) | 1656 | 61.0 | 863 | 1.1 |
| fold2 | 1.0 | daily list (b/7 each day) | 927 | 48.0 | 373 | 1.5 |
| fold3 | 1.0 | daily list (b/7 each day) | 478 | 28.0 | 481 | 1.1 |
| fold1 | 1.0 | Saturday b/2 + daily top-up b/12 (6 days) | 1656 | 88.0 | 390 | 1.1 |
| fold2 | 1.0 | Saturday b/2 + daily top-up b/12 (6 days) | 927 | 77.0 | 1,684 | 1.5 |
| fold3 | 1.0 | Saturday b/2 + daily top-up b/12 (6 days) | 478 | 40.0 | 515 | 1.1 |
| fold1 | 5.0 | weekly Saturday list | 1656 | 263 | 8,266 | 1.1 |
| fold2 | 5.0 | weekly Saturday list | 927 | 171 | 7,450 | 1.5 |
| fold3 | 5.0 | weekly Saturday list | 478 | 88.0 | 2,175 | 1.1 |
| fold1 | 5.0 | daily list (b/7 each day) | 1656 | 153 | 3,834 | 1.1 |
| fold2 | 5.0 | daily list (b/7 each day) | 927 | 112 | 2,860 | 1.5 |
| fold3 | 5.0 | daily list (b/7 each day) | 478 | 59.0 | 1,658 | 1.1 |
| fold1 | 5.0 | Saturday b/2 + daily top-up b/12 (6 days) | 1656 | 202 | 5,677 | 1.1 |
| fold2 | 5.0 | Saturday b/2 + daily top-up b/12 (6 days) | 927 | 136 | 4,644 | 1.5 |
| fold3 | 5.0 | Saturday b/2 + daily top-up b/12 (6 days) | 478 | 67.0 | 2,008 | 1.1 |

Decision: best alternative at the 1% working point: Saturday b/2 + daily top-up b/12 (6 days), -92 caught tickets against the current choice [95% -114, -73]; seed spread of the 1% catches 13. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C13. alert list

Current choice: fleet list.
Candidates and ranges: fleet list (one issue per PC), per-issue budgets by training yield, tiers T/A; budget curve 0.1% - 10%.

Fleet list against per-issue budgets, pooled over the folds (tickets caught, paired difference):

| budget_pct | fleet_tickets | fleet_lo | fleet_hi | per_issue_tickets | per_issue_lo | per_issue_hi | diff_per_issue_minus_fleet | diff_lo | diff_hi |
|---|---|---|---|---|---|---|---|---|---|
| 0.1 | 124 | 98.5 | 154 | 121 | 96.0 | 152 | -3.0 | -16.0 | 9.0 |
| 0.2 | 224 | 190 | 264 | 204 | 168 | 245 | -20.0 | -46.0 | 5.0 |
| 0.5 | 325 | 282 | 373 | 321 | 278 | 366 | -3.6 | -25.9 | 18.0 |
| 1.0 | 473 | 424 | 528 | 427 | 373 | 482 | -46.0 | -75.0 | -17.0 |
| 2.0 | 591 | 535 | 654 | 612 | 552 | 678 | 21.0 | -5.0 | 48.0 |
| 5.0 | 818 | 755 | 885 | 867 | 794 | 941 | 49.0 | 19.0 | 80.0 |
| 10.0 | 1,085 | 1,012 | 1,164 | 1,151 | 1,071 | 1,231 | 66.0 | 25.0 | 104 |

By fold (including tiers T / A, alerts per Saturday and hours of caught tickets):

| fold | list | budget_pct | tickets_caught | hours_caught | alerts_per_saturday | scorable | tickets_with_hours |
|---|---|---|---|---|---|---|---|
| fold1 | fleet list | 0.1 | 50.5 | 52.4 | 331 | 2101 | 51 |
| fold1 | per-issue budgets | 0.1 | 50.5 | 52.4 | 331 | 2101 | 51 |
| fold1 | fleet list | 0.2 | 82.0 | 132 | 829 | 2101 | 82 |
| fold1 | per-issue budgets | 0.2 | 71.0 | 1,109 | 829 | 2101 | 71 |
| fold1 | fleet list | 0.5 | 123 | 492 | 1,657 | 2101 | 123 |
| fold1 | per-issue budgets | 0.5 | 117 | 1,414 | 1,657 | 2101 | 118 |
| fold1 | fleet list | 1.0 | 186 | 2,089 | 3,314 | 2101 | 186 |
| fold1 | per-issue budgets | 1.0 | 151 | 2,249 | 3,314 | 2101 | 151 |
| fold1 | fleet list | 2.0 | 241 | 4,262 | 6,629 | 2101 | 241 |
| fold1 | per-issue budgets | 2.0 | 229 | 4,683 | 6,629 | 2101 | 229 |
| fold1 | fleet list | 5.0 | 342 | 11,580 | 16,572 | 2101 | 342 |
| fold1 | per-issue budgets | 5.0 | 345 | 10,538 | 16,572 | 2101 | 345 |
| fold1 | fleet list | 10.0 | 459 | 16,054 | 33,144 | 2101 | 459 |
| fold1 | per-issue budgets | 10.0 | 467 | 19,432 | 33,144 | 2101 | 467 |
| fold1 | tier T technician 0.1% | 0.1 | 50.5 | 52.4 | 331 | 2101 | 51 |
| fold1 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.1% | 0.1 | 84.0 | 4,021 | 5,919 | 2101 | 84 |
| fold1 | T 0.1% + A | 0.1 | 134 | 4,073 | 6,250 | 2101 | 135 |
| fold1 | tier T technician 0.25% | 0.2 | 82.0 | 132 | 829 | 2101 | 82 |
| fold1 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.25% | 0.2 | 84.0 | 4,021 | 5,919 | 2101 | 84 |
| fold1 | T 0.25% + A | 0.2 | 166 | 4,153 | 6,747 | 2101 | 166 |
| fold1 | tier T technician 0.5% | 0.5 | 123 | 492 | 1,657 | 2101 | 123 |
| fold1 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.5% | 0.5 | 84.0 | 4,021 | 5,910 | 2101 | 84 |
| fold1 | T 0.5% + A | 0.5 | 207 | 4,512 | 7,568 | 2101 | 207 |
| fold2 | fleet list | 0.1 | 30.0 | 545 | 338 | 1302 | 30 |
| fold2 | per-issue budgets | 0.1 | 32.0 | 16.1 | 338 | 1302 | 32 |
| fold2 | fleet list | 0.2 | 59.0 | 1,158 | 846 | 1302 | 59 |
| fold2 | per-issue budgets | 0.2 | 63.0 | 1,114 | 846 | 1302 | 63 |
| fold2 | fleet list | 0.5 | 98.0 | 2,020 | 1,691 | 1302 | 98 |
| fold2 | per-issue budgets | 0.5 | 97.0 | 1,969 | 1,691 | 1302 | 97 |
| fold2 | fleet list | 1.0 | 135 | 3,704 | 3,382 | 1302 | 135 |
| fold2 | per-issue budgets | 1.0 | 133 | 3,362 | 3,382 | 1302 | 133 |
| fold2 | fleet list | 2.0 | 163 | 5,224 | 6,765 | 1302 | 163 |
| fold2 | per-issue budgets | 2.0 | 174 | 4,509 | 6,765 | 1302 | 174 |
| fold2 | fleet list | 5.0 | 229 | 9,252 | 16,912 | 1302 | 229 |
| fold2 | per-issue budgets | 5.0 | 242 | 9,820 | 16,912 | 1302 | 242 |
| fold2 | fleet list | 10.0 | 306 | 11,841 | 33,824 | 1302 | 306 |
| fold2 | per-issue budgets | 10.0 | 326 | 14,834 | 33,824 | 1302 | 326 |
| fold2 | tier T technician 0.1% | 0.1 | 30.0 | 545 | 338 | 1302 | 30 |
| fold2 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.1% | 0.1 | 50.0 | 1,641 | 3,288 | 1302 | 50 |
| fold2 | T 0.1% + A | 0.1 | 80.0 | 2,186 | 3,626 | 1302 | 80 |
| fold2 | tier T technician 0.25% | 0.2 | 59.0 | 1,158 | 846 | 1302 | 59 |
| fold2 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.25% | 0.2 | 34.0 | 1,635 | 3,024 | 1302 | 34 |
| fold2 | T 0.25% + A | 0.2 | 93.0 | 2,794 | 3,870 | 1302 | 93 |
| fold2 | tier T technician 0.5% | 0.5 | 98.0 | 2,020 | 1,691 | 1302 | 98 |
| fold2 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.5% | 0.5 | 32.0 | 1,627 | 2,968 | 1302 | 32 |
| fold2 | T 0.5% + A | 0.5 | 130 | 3,647 | 4,659 | 1302 | 130 |
| fold3 | fleet list | 0.1 | 44.0 | 368 | 343 | 1247 | 44 |
| fold3 | per-issue budgets | 0.1 | 39.0 | 19.0 | 343 | 1247 | 39 |
| fold3 | fleet list | 0.2 | 83.0 | 512 | 858 | 1247 | 83 |
| fold3 | per-issue budgets | 0.2 | 70.0 | 758 | 858 | 1247 | 70 |
| fold3 | fleet list | 0.5 | 104 | 1,572 | 1,715 | 1247 | 104 |
| fold3 | per-issue budgets | 0.5 | 107 | 1,243 | 1,715 | 1247 | 107 |
| fold3 | fleet list | 1.0 | 152 | 4,168 | 3,431 | 1247 | 152 |
| fold3 | per-issue budgets | 1.0 | 143 | 1,462 | 3,431 | 1247 | 143 |
| fold3 | fleet list | 2.0 | 187 | 5,362 | 6,861 | 1247 | 187 |
| fold3 | per-issue budgets | 2.0 | 209 | 5,176 | 6,861 | 1247 | 209 |
| fold3 | fleet list | 5.0 | 247 | 6,076 | 17,153 | 1247 | 247 |
| fold3 | per-issue budgets | 5.0 | 280 | 6,982 | 17,153 | 1247 | 280 |
| fold3 | fleet list | 10.0 | 320 | 9,456 | 34,305 | 1247 | 320 |
| fold3 | per-issue budgets | 10.0 | 358 | 12,175 | 34,305 | 1247 | 358 |
| fold3 | tier T technician 0.1% | 0.1 | 44.0 | 368 | 343 | 1247 | 44 |
| fold3 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.1% | 0.1 | 22.0 | 836 | 1,874 | 1247 | 22 |
| fold3 | T 0.1% + A | 0.1 | 66.0 | 1,204 | 2,217 | 1247 | 66 |
| fold3 | tier T technician 0.25% | 0.2 | 83.0 | 512 | 858 | 1247 | 83 |
| fold3 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.25% | 0.2 | 22.0 | 836 | 1,874 | 1247 | 22 |
| fold3 | T 0.25% + A | 0.2 | 105 | 1,348 | 2,731 | 1247 | 105 |
| fold3 | tier T technician 0.5% | 0.5 | 104 | 1,572 | 1,715 | 1247 | 104 |
| fold3 | tier A automatic (Disk, Driver in the 5% list, not in T) with T 0.5% | 0.5 | 11.0 | 135 | 1,393 | 1247 | 11 |
| fold3 | T 0.5% + A | 0.5 | 115 | 1,707 | 3,108 | 1247 | 115 |

Decision: best alternative at the 1% working point: per-issue budgets, -46 caught tickets against the current choice [95% -75, -17]; seed spread of the 1% catches 13. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## C14. mixed vs direct

Current choice: direct.
Candidates and ranges: 6 window-summary detectors (robust z-score, CUSUM, ECOD, isolation forest, local outlier factor, autoencoder), 2 to 4 settings each chosen by stability (mean Spearman correlation of the scores over the 3 folds), each fused with the A4 inputs by the step-16 XGBoost (fusion set F3). REDUCED: only fusion set F3 was run, F1 and F2 were not.

Settings: 6 settings tried (6 on all 3 folds); mean top-3 tickets per fold: best 1070, median 1057, worst 1041.

Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):

| candidate | top-3 tickets, folds 1/2/3 | top-3 pooled [95%] | top-3 vs current [95%] | top-1 pooled | 1% list, folds 1/2/3 | 1% pooled [95%] | 1% vs current [95%] | 5% pooled | hours of 1%-caught tickets |
|---|---|---|---|---|---|---|---|---|---|
| current choice (A4, XGBoost step-16) | 1463 / 944 / 900 | 3,307 [3,189, 3,438] | - | 1,936 [1,845, 2,041] | 186 / 135 / 152 | 473 [424, 528] | - | 818 [755, 885] | 9,962 h (473 tickets; median 0.7 h; 3 without resolved time) |
| mixed rz F3 step-16 XGBoost | 1434 / 908 / 868 | 3,210 [3,087, 3,338] | -97 [-141, -46] | 1,803 [1,712, 1,900] | 163 / 95 / 127 | 385 [337, 437] | -88 [-123, -53] | 716 [661, 781] | 11,747 h (385 tickets; median 0.6 h; 6 without resolved time) |
| mixed cusum F3 step-16 XGBoost | 1406 / 900 / 879 | 3,185 [3,061, 3,314] | -122 [-175, -69] | 1,793 [1,698, 1,899] | 174 / 87 / 124 | 385 [338, 432] | -88 [-125, -51] | 691 [630, 758] | 10,721 h (385 tickets; median 0.7 h; 6 without resolved time) |
| mixed ecod F3 step-16 XGBoost | 1412 / 901 / 862 | 3,175 [3,054, 3,308] | -132 [-180, -83] | 1,795 [1,705, 1,893] | 166 / 98 / 104 | 368 [324, 417] | -105 [-140, -69] | 659 [603, 720] | 8,202 h (368 tickets; median 0.8 h; 5 without resolved time) |
| mixed iforest F3 step-16 XGBoost | 1409 / 892 / 868 | 3,169 [3,050, 3,301] | -138 [-187, -86] | 1,812 [1,717, 1,913] | 167 / 100 / 113 | 380 [338, 430] | -93 [-129, -59] | 703 [645, 765] | 10,625 h (380 tickets; median 0.8 h; 5 without resolved time) |
| mixed lof F3 step-16 XGBoost | 1396 / 901 / 867 | 3,164 [3,045, 3,293] | -143 [-189, -92] | 1,758 [1,675, 1,855] | 162 / 97 / 107 | 366 [321, 411] | -107 [-144, -71] | 668 [610, 729] | 11,804 h (366 tickets; median 0.7 h; 2 without resolved time) |
| mixed ae F3 step-16 XGBoost | 1393 / 876 / 853 | 3,122 [3,005, 3,252] | -185 [-236, -131] | 1,781 [1,694, 1,876] | 180 / 105 / 112 | 397 [351, 443] | -76 [-111, -42] | 689 [631, 749] | 14,094 h (397 tickets; median 0.8 h; 4 without resolved time) |

Decision: best other candidate by pooled top-3 tickets: mixed rz F3 step-16 XGBoost, -97 tickets against the current choice [95% -141, -46]; seed spread of the current choice 46. Not beyond the seed spread with an interval above zero: KEEP the current choice.

## Decisions

| choice | title | current | changed | best other |
|---|---|---|---|---|
| C1 | input set | A4 (all six groups) | no | A4 minus trend |
| C2 | input window | 43 days | no | span28 |
| C3 | gap before the alert day | 1 day | no | gap 3 |
| C4 | label window | 7 days | no | label window 14 days, last training week purged |
| C5 | healthy rows per case | 20 | no | 5 per case |
| C6 | training weights | class balance by scale_pos_weight (healthy rows / case rows) | no | recency half-life 4 weeks |
| C7 | classifier | XGBoost step-16 setting (lr 0.03, depth 3, 200 trees) | no | cat #4 |
| C8 | seed averaging | 1 seed | no | cat: cat #4 (5-seed average) |
| C9 | multi-issue structure | one binary model per issue | no | any ticket, then the issue (renormalised) |
| C10 | sequence nets stacked | none | no | GRU h32 d0.1 lr0.001 frame |
| C11 | calibration | isotonic, last 4 training weeks | no | isotonic, last 6 weeks |
| C12 | scoring cadence | weekly Saturday | no | Saturday b/2 + daily top-up b/12 (6 days) |
| C13 | alert list | fleet list | no | per-issue budgets |
| C14 | mixed vs direct | direct | no | mixed rz F3 step-16 XGBoost |
