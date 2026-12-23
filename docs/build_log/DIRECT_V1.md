# direct_v1: the DIRECT architecture, weekly, one algorithm (build log)

Written 29 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text appear in this file, in `reports/direct_v1/` or in the run index. Test weeks W37-W41 and live weeks W42-W43 were never scored (the frame loader refuses the test block); no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls; one heavy process at a time (each run waited for); free disk never under 35 GB (floor 20 GB).

Companions: `FRAME_V3B.md` (step 0 and the frame), `ALGORITHMS.md/.csv` (the settings), `PLUGIN_GUIDE.md` (how to add an algorithm), `reports/direct_v1/*.csv` (every table), `results/runs/index.parquet` and `index.csv` (the run registry), `results/direct_v1/scores/` (validation scores per PC per Saturday for A3r and A4).

## 1. Step 0 in one paragraph

Frame_v3b: Wi-Fi inputs from wireless rows only (new table `wireless_rows_daily`: 825,469 PC-days against 44,201,295; every Wi-Fi input is missing for a window with no wireless day, and with that all 30 Wi-Fi inputs fall under the unchanged 90%-empty rule: 96.4% empty in training, 96.9% in validation); battery health above 120 (184 PC-days of 3 PCs) and cycles 65535 (28 PC-days of 1 PC) missing (2 of 137,574 rows change); frame_v3 and frame_v3b registered with direct_v1 (run order, contest registry, studies, docs builders; 8 files archived first); A3r = A3_noPRES; searches only in named source folders. Inputs kept: 924 of 1,114 (CORE 117, EVENTS 146, NEW 361, PRESENCE 188, PROFILE 63, HISTORY 49). Details and counts before and after: `FRAME_V3B.md`.

## 2. What was built

| piece | where |
|---|---|
| plug-in interfaces `Classifier`, `Detector`, `KGRanker`, registry with `@register(part, name)` | `src/ew/algos/base.py`, `src/ew/algos/__init__.py` |
| algorithms (one class each): XGBoost, logistic regression, random forest | `src/ew/algos/classifier/` |
| settings per part and algorithm (library, fixed, grid, default) | `configs/algorithms.yaml` |
| input sets A1, A2, A3, A3r, A3_noNEW, A4, A4_noPRES | `configs/input_sets.yaml` |
| experiments (architecture, input set, alert setup, algorithm per part) | `configs/experiments/direct_v1_*.yaml` (10), `direct_v1_report.yaml` |
| pipeline frame -> model -> calibrated scores -> measures | `src/ew/direct/` (`data`, `pipeline`, `measures`, `run`, `report`, `render`) |
| one command per experiment | `python -m ew.run --experiment <name> [--algo <name> --params key=value ...]` (`src/ew/run.py`) |
| run registry | `results/runs/<run_id>/` and `results/runs/index.parquet`, `index.csv` |
| generic random search (5-fold by week on the training weeks) | `src/ew/direct/search.py`; `python -m ew.run --search ...` |
| guide with a LightGBM example (written, not run) | `docs/build_log/PLUGIN_GUIDE.md` |

The registry row of each run holds: run_id, date, architecture, algorithm and parameters of each part (JSON), input set, alert setup (JSON), tickets and hours in the top 3 and top 1, right fix (empty until a fix model exists), tickets and hours caught by the alert list at 1% and 5%, median days of warning, mean ROC-AUC, average precision, Brier, fit seconds, row counts and hashes. Counts only. The 10 runs and one search run in `index.csv` are the runs of this step.

## 3. Settings

XGBoost, one binary model per issue, learning rate 0.03, depth 3, 200 rounds, subsample 0.8, minimum child weight 1, `scale_pos_weight` = healthy rows / case rows of each fit, hist trees, logloss, median imputer in front, every other parameter the library default of xgboost 3.4.1 (listed in `ALGORITHMS.csv`), seed 0, raw values, rows fitted without weights. Calibration: isotonic regression per issue on the out-of-fold training predictions (5 folds of two training weeks, fitted on the other eight, row weights restore the whole-fleet rate), applied to the validation scores of the model fitted on all training weeks. A PC is never offered an issue it has open. Hours are resolved minus opened, no cap; tickets without a resolved time count as tickets with no hours; intervals are 95% from 1,000 resamples of PCs (paired for differences). The validation world is the one of issue_b2: 1,798 tickets, of which 1,359 scorable (1,344 without the 15 bulk-closed Freezing tickets).

Input sets (inputs, raw): A1 PROFILE 63; A2 HISTORY 49; A3 CORE + EVENTS + NEW + PRESENCE + PROFILE 875; A3r = A3 without PRESENCE 687; A3_noNEW = A3 without NEW 514 (PRESENCE kept); A4 = A3 + HISTORY 924.

**Reading note on the issue_b2 comparison.** The "issue_b2" columns are the XGBoost row of the same arm in `reports/issue_b2/table2_named_correctly.csv` (best of the stored XGBoost settings of that arm; A3 there was the week-standardised variant, A1, A2 and A4 raw). A3r has no issue_b2 counterpart (there, the presence flags were inside NEW). The issue_b2 arm "A3_noNEW" had no presence flags; here A3_noNEW keeps them, so that comparison is not like for like. A2 and the three rules are unchanged by construction (no frame change touches them), which is a check: their numbers equal issue_b2 to the ticket.

## 4. What the numbers say

Top 3: the readings add to the profile. A3 minus A1 +44 tickets (+20 to +67) and A3r minus A1 +45 (+22 to +67) of 1,359; hours of those tickets are not different from zero (-1,177 with an interval from -6,027 to +3,074; +383 for A3r). In the top 1: A3 minus A1 +33 (+4 to +58), A3r minus A1 +53 (+25 to +79). By issue the gain is Crash (+21 and +13), Disk (+18 and +17) and Battery (+12); Freezing (-9, -7) and Wi-Fi (-11 for A3) lose tickets in the top 3.

History plus readings against history alone (A4 minus A2): +179 tickets (+149 to +210) and +37,735 hours (+27,808 to +47,819) in the top 3; the gain is Freezing (+67), Disk (+72), Crash (+35), Boot (+18). History alone (989) is level with the rule "own last 3" (991).

The new reading tables on top of the rest (A3 minus A3_noNEW): +10 tickets (-8 to +29), top 1 +17 (-4 to +38): no difference that can be told from zero, as in issue_b2.

The presence flags (A3 against A3r, point values): 1,161 against 1,162 tickets in the top 3, 772 against 792 in the top 1, 242 against 235 tickets at the 1% fleet flag. No sign that they help overall. In A4 they carry a large share of the gain for Driver reinstall (the driver ranked 19: 8.9% of that issue's gain), so they matter for that one issue only, which the totals hide.

Against issue_b2 (same arm, XGBoost): top-3 tickets A1 -2, A3 +5, A3_noNEW +5, A4 +8 (all inside the intervals); A4 hours +3,345; top-1 A3 -12, A4 +7. Frame changes touched only the battery and Wi-Fi inputs, so these differences are the effect of the fixed setting for every arm (raw instead of week-standardised for A3), the removed Wi-Fi inputs and the median imputer; they are not shown to be real differences.

Early warning (fleet flag, one issue per PC): at 1% of the PCs each Saturday A4 catches 257 tickets (221-295, 18.9% of the 1,359; lift 138x), A3 242, A3r 235, A3_noNEW 244, A2 196, A1 184, rule b (own last 3) 132. At 5%: A4 427 (31.4%), A3 411, A3r 391, A3_noNEW 414, A1 320, A2 271, rule b 265. At 0.1%, A2 (history) is best by tickets (63) and the readings arms catch 32 to 61. Median days from the alert Saturday to the ticket are 3.8 to 3.9 for every method at 0.5% to 5% (3.1 to 3.9 at 0.1%). Per-issue watchlists of 1% of the PCs catch 421 to 473 ticket-issues for the readings arms against 306 for history and 375 for the profile; the split budget (1% of the PCs shared out by training tickets, at least 0.05% each) catches 195 to 229 tickets with the readings arms, fewer than the single fleet flag (235 to 257); probably because the rarer issues get lists of 0.05% to 0.17% of the PCs, too short to hit (not tested).

Calibration: the Brier score of the calibrated scores is within 0.000006 of the Brier score of always predicting the fleet rate for every arm and issue (it is above it for Slow / unresponsive in A2 and A3: 0.000452 and 0.000449 against 0.000446); mean predicted over observed rate is 0.8 to 2.0 for seven issues and 2.5 to 4.1 for Wi-Fi. The same pattern as issue_b2 (the training weeks W24-W25 hold a surge of tickets; not tested here as the cause).

Which inputs: the top inputs of A3r are the disk-capacity events (D3 events, average over the 43 days), the number of days with a disk-capacity performance event, Windows system event 219, the highest disk used, the battery-health day count, system event 7026, disk errors in the hygiene check, the battery flag, device role Standard and store PC; in A4 the presence flags of the drivers ranked 19, 42, 28 and 15 and the application ranked 71 come in at ranks 2 to 7. Three issues are explained by one reading each: Disk space by disk-capacity events and highest disk use, Battery by the battery-health day count and notebook chassis, Driver reinstall by system events 219 and 7026 (A3r) or the driver presence flags (A4).

**Does Wi-Fi still lean on PC-type inputs?** Yes, but moderately. There are no Wi-Fi reading inputs left (all dropped, see section 1), so the Wi-Fi model uses what remains: its largest single input is `pf_has_battery_reading` (5.2% of its gain in A3r, 4.9% in A4), and the PC-type inputs together (hardware model, chassis, manufacturer, device role, operating system and the battery flag) carry 8.4% of its gain in A3r and 9.0% in A4, against 3.4% (A3r) and 2.5% (A4) for the other seven issues on average; 2 of its top 10 inputs are PC-type (the battery flag and the desktop chassis). Store PC, hygiene disk errors, GPU sample counts, performance events and system events fill the rest; the top 10 hold only 15% of its gain over 283 inputs, so its score is diffuse. Its ROC-AUC is 0.858 (0.824-0.888) in A3r and 0.868 in A4 against 0.810 for the profile alone (A1), and its tickets in the top 3 were 41 (A3r), 29 (A3), 35 (A4), 40 (A1) of 57: a few tickets either way.

Quick check (library defaults, not tuning): logistic regression 1,102 (A3r) and 1,098 (A4) tickets in the top 3 and random forest 1,072 and 1,065, against XGBoost 1,162 and 1,168: 5.2% to 8.8% fewer. **None names more than 2% more tickets than XGBoost, so no switch is recommended.** Random forest names more in the top 1 on A4 than logistic regression (724 against 658) and still fewer than XGBoost (781). Hours in the top 3 are lower too (65,770 to 78,743 against 87,718 to 88,215).

## 5. Caveats

- The XGBoost setting was selected in round 2 on these same validation weeks (W32-W36), so the validation numbers are not independent of the selection; the test weeks, which would be, were not touched.
- Hours are dominated by a few long tickets: the intervals of every hours cell contain wide ranges; read the ticket counts first.
- 1,359 of the 1,798 validation tickets have a frame row (the PC was scorable); the rest are in no table except the counts of Table 1 of issue_b2.
- Rule b at 5% flags 31,645 PCs, not 72,209, because only PCs with an own earlier ticket can be flagged; the 2% row flags 28,806.
- Average precision is computed on the weighted healthy sample of the frame, so its level depends on that sampling; compare arms within an issue.
- Model fits are single-seed (seed 0); the spread between seeds was not measured, so differences of a few tickets (for example 1,161 against 1,162) are not differences.
- The `right_fix` columns of the index are empty: no fix model exists yet.
- Wi-Fi: all Wi-Fi reading inputs are dropped by the 90%-empty rule (section 1 and FRAME_V3B.md section 2). Options for a later step: an exception to the rule for the one table, or a profile flag "has a wireless reading" (3.1% to 3.6% of the rows).
- Disclosure: the project's own key function reads its salt when a table is built or a ticket id is matched (the Wi-Fi table builder and the bulk-closed ticket lookup of the validation world call it, as the stages of earlier steps do); I did not open, list, count or copy anything in `.secrets/` myself.
- A function check of the search runner was run once (2 settings on A1, training weeks only, 95 s). It is registered as a search run in the index and is not a tuning result. No unit test, gate or audit was run.

## 6. Time and disk

Compute: Wi-Fi table 22 s; frame_v3b inputs 2 x 2 min; XGBoost runs A1 21 s, A2 18 s, A3r 244 s, A3 279 s, A3_noNEW 144 s, A4 289 s (48 fits each, 8 issues x 1 full fit + 5 out-of-fold); quick check logistic regression 406 s and 519 s, random forest 234 s and 270 s; report 48 s; search function check 95 s. About 50 minutes of compute in all. Disk: the runs take 67 MB (`results/runs`), the report 0.6 MB, the scores for later steps 17 MB (`results/direct_v1/scores/`); free disk 37.6 GB at the end. Temp files deleted: the `__pycache__` folders of the new packages, the empty DuckDB spill folder of frame_v3b and the scratch notes; freed 0.0004 GB (about 0.4 MB), because the heavy steps wrote no large temp files. The unused week-standardised input files of frame_v3b (about 140 MB) are not temp files and were kept (frame.json holds their hashes).


## 7. Tables (validation W32-W36)

### Table 1, all tickets: totals

| method | scorable tickets | scorable hours | top-3 tickets | issue_b2 | change | top-1 tickets | issue_b2  | change  |
|---|---|---|---|---|---|---|---|---|
| A1 | 1,359 | 108,181 | 1,117 (1,044-1,193) | 1,119 | -2 | 739 (684-801) | 746 | -7 |
| A2 | 1,359 | 108,181 | 989 (920-1,059) | 989 | +0 | 714 (659-777) | 714 | +0 |
| A3 | 1,359 | 108,181 | 1,161 (1,084-1,238) | 1,156 | +5 | 772 (713-833) | 784 | -12 |
| A3r | 1,359 | 108,181 | 1,162 (1,089-1,238) | n/a | n/a | 792 (732-856) | n/a | n/a |
| A3_noNEW | 1,359 | 108,181 | 1,151 (1,075-1,230) | 1,146 | +5 | 755 (694-817) | 758 | -3 |
| A4 | 1,359 | 108,181 | 1,168 (1,093-1,244) | 1,160 | +8 | 781 (719-845) | 774 | +7 |
| rule a (training top 3) | 1,359 | 108,181 | 914 (849-983) | 914 | +0 | 633 (582-688) | 633 | +0 |
| rule b (own last 3) | 1,359 | 108,181 | 991 (923-1,061) | 991 | +0 | 719 (666-778) | 719 | +0 |
| rule c (random 3) | 1,359 | 108,181 | 546 (501-598) | 546 | +0 | 200 (172-231) | 200 | +0 |

| method | top-3 hours | issue_b2 | change | top-1 hours | issue_b2  | change  |
|---|---|---|---|---|---|---|
| A1 | 87,831 (74,250-100,875) | 86,739 | +1,093 | 45,727 (37,264-55,420) | 45,733 | -6 |
| A2 | 49,983 (41,847-59,194) | 49,983 | +0 | 37,499 (30,483-46,185) | 37,499 | +0 |
| A3 | 86,654 (73,858-99,969) | 87,551 | -897 | 50,402 (40,825-60,871) | 49,851 | +551 |
| A3r | 88,215 (74,782-101,754) | n/a | n/a | 50,445 (40,659-60,827) | n/a | n/a |
| A3_noNEW | 86,937 (74,241-100,981) | 85,422 | +1,515 | 52,436 (43,237-62,723) | 47,756 | +4,680 |
| A4 | 87,718 (74,823-101,221) | 84,373 | +3,345 | 50,991 (41,282-61,390) | 48,456 | +2,535 |
| rule a (training top 3) | 45,855 (37,920-54,926) | 45,855 | +0 | 35,416 (28,444-43,813) | 35,416 | +0 |
| rule b (own last 3) | 49,248 (41,278-58,521) | 49,248 | +0 | 39,138 (31,841-47,614) | 39,138 | +0 |
| rule c (random 3) | 49,243 (39,459-58,746) | 49,243 | +0 | 21,570 (14,758-29,004) | 21,570 | +0 |

### Table 1, without the 15 bulk-closed Freezing tickets: totals

| method | scorable tickets | scorable hours | top-3 tickets | issue_b2 | change | top-1 tickets | issue_b2  | change  |
|---|---|---|---|---|---|---|---|---|
| A1 | 1,344 | 90,311 | 1,102 (1,030-1,178) | 1,104 | -2 | 734 (679-795) | 741 | -7 |
| A2 | 1,344 | 90,311 | 989 (920-1,059) | 989 | +0 | 714 (659-777) | 714 | +0 |
| A3 | 1,344 | 90,311 | 1,147 (1,071-1,225) | 1,141 | +6 | 764 (704-825) | 776 | -12 |
| A3r | 1,344 | 90,311 | 1,148 (1,075-1,225) | n/a | n/a | 783 (724-847) | n/a | n/a |
| A3_noNEW | 1,344 | 90,311 | 1,137 (1,062-1,214) | 1,131 | +6 | 747 (687-809) | 751 | -4 |
| A4 | 1,344 | 90,311 | 1,154 (1,079-1,231) | 1,147 | +7 | 773 (711-837) | 767 | +6 |
| rule a (training top 3) | 1,344 | 90,311 | 914 (849-983) | 914 | +0 | 633 (582-688) | 633 | +0 |
| rule b (own last 3) | 1,344 | 90,311 | 991 (923-1,061) | 991 | +0 | 719 (666-778) | 719 | +0 |
| rule c (random 3) | 1,344 | 90,311 | 536 (489-588) | 536 | +0 | 194 (166-225) | 194 | +0 |

| method | top-3 hours | issue_b2 | change | top-1 hours | issue_b2  | change  |
|---|---|---|---|---|---|---|
| A1 | 69,961 (59,756-80,837) | 68,868 | +1,093 | 39,907 (32,762-47,926) | 39,913 | -6 |
| A2 | 49,983 (41,847-59,194) | 49,983 | +0 | 37,499 (30,483-46,185) | 37,499 | +0 |
| A3 | 70,001 (59,570-80,673) | 69,680 | +321 | 41,021 (33,760-49,051) | 40,516 | +505 |
| A3r | 71,546 (61,144-82,840) | n/a | n/a | 39,820 (32,943-47,756) | n/a | n/a |
| A3_noNEW | 70,284 (60,246-81,604) | 67,551 | +2,733 | 43,056 (35,767-51,684) | 39,589 | +3,467 |
| A4 | 71,065 (60,752-82,028) | 68,922 | +2,143 | 41,610 (33,979-49,919) | 40,289 | +1,321 |
| rule a (training top 3) | 45,855 (37,920-54,926) | 45,855 | +0 | 35,416 (28,444-43,813) | 35,416 | +0 |
| rule b (own last 3) | 49,248 (41,278-58,521) | 49,248 | +0 | 39,138 (31,841-47,614) | 39,138 | +0 |
| rule c (random 3) | 37,424 (30,200-45,047) | 37,424 | +0 | 14,351 (9,597-19,178) | 14,351 | +0 |

### Table 1 per issue, all tickets

Top-3 tickets named correctly

| issue | scorable | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 1,117 | 989 | 1,161 | 1,162 | 1,151 | 1,168 | 914 | 991 | 546 |
| Slow / unresponsive | 637 | 627 | 634 | 632 | 632 | 633 | 632 | 633 | 633 | 248 |
| Freezing / hanging | 101 | 81 | 5 | 72 | 74 | 77 | 72 | 0 | 5 | 52 |
| Crash / blue screen / restart | 75 | 22 | 7 | 43 | 35 | 47 | 42 | 0 | 4 | 26 |
| Boot / power | 77 | 15 | 2 | 20 | 17 | 16 | 20 | 0 | 3 | 30 |
| Disk space / storage | 166 | 120 | 64 | 138 | 137 | 136 | 136 | 0 | 67 | 68 |
| Driver reinstall | 225 | 212 | 224 | 215 | 214 | 212 | 219 | 225 | 224 | 88 |
| Wi-Fi | 57 | 40 | 53 | 29 | 41 | 22 | 35 | 56 | 54 | 22 |
| Battery / charger | 21 | 0 | 0 | 12 | 12 | 8 | 12 | 0 | 1 | 12 |

Top-1 tickets named correctly

| issue | scorable | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 739 | 714 | 772 | 792 | 755 | 781 | 633 | 719 | 200 |
| Slow / unresponsive | 637 | 559 | 621 | 549 | 565 | 556 | 557 | 633 | 593 | 96 |
| Freezing / hanging | 101 | 33 | 0 | 40 | 42 | 37 | 38 | 0 | 5 | 18 |
| Crash / blue screen / restart | 75 | 0 | 0 | 2 | 1 | 4 | 4 | 0 | 4 | 6 |
| Boot / power | 77 | 0 | 0 | 1 | 2 | 1 | 0 | 0 | 3 | 13 |
| Disk space / storage | 166 | 104 | 62 | 126 | 126 | 124 | 124 | 0 | 66 | 21 |
| Driver reinstall | 225 | 40 | 30 | 51 | 51 | 31 | 54 | 0 | 40 | 29 |
| Wi-Fi | 57 | 3 | 1 | 2 | 3 | 2 | 3 | 0 | 7 | 12 |
| Battery / charger | 21 | 0 | 0 | 1 | 2 | 0 | 1 | 0 | 1 | 5 |

Top-3 hours of the tickets named correctly

| issue | scorable | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 87,831 | 49,983 | 86,654 | 88,215 | 86,937 | 87,718 | 45,855 | 49,248 | 49,243 |
| Slow / unresponsive | 35,618 | 35,336 | 35,418 | 35,416 | 35,416 | 35,416 | 35,416 | 35,416 | 35,416 | 15,165 |
| Freezing / hanging | 28,971 | 28,486 | 102 | 25,429 | 26,495 | 26,924 | 25,183 | 0 | 102 | 16,518 |
| Crash / blue screen / restart | 16,066 | 8,169 | 1,579 | 9,344 | 9,364 | 10,885 | 10,432 | 0 | 581 | 5,893 |
| Boot / power | 6,426 | 1,007 | 0 | 2,022 | 1,680 | 1,290 | 2,150 | 0 | 0 | 2,308 |
| Disk space / storage | 9,854 | 6,455 | 2,721 | 6,652 | 6,616 | 6,676 | 6,318 | 0 | 2,785 | 5,081 |
| Driver reinstall | 5,580 | 4,382 | 5,580 | 4,687 | 4,354 | 4,376 | 4,689 | 5,580 | 5,580 | 1,280 |
| Wi-Fi | 4,859 | 3,996 | 4,583 | 2,885 | 4,071 | 1,154 | 3,311 | 4,859 | 4,783 | 2,512 |
| Battery / charger | 807 | 0 | 0 | 220 | 220 | 217 | 220 | 0 | 1 | 485 |

Top-1 hours of the tickets named correctly

| issue | scorable | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 45,727 | 37,499 | 50,402 | 50,445 | 52,436 | 50,991 | 35,416 | 39,138 | 21,570 |
| Slow / unresponsive | 35,618 | 30,489 | 35,004 | 29,082 | 27,453 | 30,560 | 28,967 | 35,416 | 33,897 | 6,667 |
| Freezing / hanging | 28,971 | 9,137 | 0 | 12,514 | 14,049 | 11,705 | 11,964 | 0 | 102 | 9,110 |
| Crash / blue screen / restart | 16,066 | 0 | 0 | 909 | 666 | 2,500 | 2,567 | 0 | 581 | 442 |
| Boot / power | 6,426 | 0 | 0 | 92 | 123 | 92 | 0 | 0 | 0 | 1,666 |
| Disk space / storage | 9,854 | 4,420 | 2,190 | 5,521 | 5,528 | 5,691 | 4,990 | 0 | 2,659 | 1,808 |
| Driver reinstall | 5,580 | 1,659 | 305 | 2,262 | 2,586 | 1,820 | 2,432 | 0 | 331 | 468 |
| Wi-Fi | 4,859 | 21 | 1 | 19 | 39 | 69 | 69 | 0 | 1,566 | 927 |
| Battery / charger | 807 | 0 | 0 | 1 | 2 | 0 | 1 | 0 | 1 | 481 |

Top-3 tickets: now against issue_b2 XGBoost of the same arm (change)

| issue | A1 | A2 | A3 | A3_noNEW | A4 |
|---|---|---|---|---|---|
| TOTAL | 1,117 vs 1,119 (-2) | 989 vs 989 (+0) | 1,161 vs 1,156 (+5) | 1,151 vs 1,146 (+5) | 1,168 vs 1,160 (+8) |
| Slow / unresponsive | 627 vs 628 (-1) | 634 vs 634 (+0) | 632 vs 632 (+0) | 633 vs 631 (+2) | 632 vs 632 (+0) |
| Freezing / hanging | 81 vs 81 (+0) | 5 vs 5 (+0) | 72 vs 77 (-5) | 77 vs 78 (-1) | 72 vs 71 (+1) |
| Crash / blue screen / restart | 22 vs 19 (+3) | 7 vs 7 (+0) | 43 vs 53 (-10) | 47 vs 50 (-3) | 42 vs 38 (+4) |
| Boot / power | 15 vs 17 (-2) | 2 vs 2 (+0) | 20 vs 22 (-2) | 16 vs 17 (-1) | 20 vs 20 (+0) |
| Disk space / storage | 120 vs 121 (-1) | 64 vs 64 (+0) | 138 vs 137 (+1) | 136 vs 132 (+4) | 136 vs 135 (+1) |
| Driver reinstall | 212 vs 212 (+0) | 224 vs 224 (+0) | 215 vs 215 (+0) | 212 vs 215 (-3) | 219 vs 217 (+2) |
| Wi-Fi | 40 vs 41 (-1) | 53 vs 53 (+0) | 29 vs 12 (+17) | 22 vs 20 (+2) | 35 vs 35 (+0) |
| Battery / charger | 0 vs 0 (+0) | 0 vs 0 (+0) | 12 vs 8 (+4) | 8 vs 3 (+5) | 12 vs 12 (+0) |

Top-1 tickets: now against issue_b2 (change)

| issue | A1 | A2 | A3 | A3_noNEW | A4 |
|---|---|---|---|---|---|
| TOTAL | 739 vs 746 (-7) | 714 vs 714 (+0) | 772 vs 784 (-12) | 755 vs 758 (-3) | 781 vs 774 (+7) |
| Slow / unresponsive | 559 vs 567 (-8) | 621 vs 621 (+0) | 549 vs 565 (-16) | 556 vs 558 (-2) | 557 vs 561 (-4) |
| Freezing / hanging | 33 vs 32 (+1) | 0 vs 0 (+0) | 40 vs 41 (-1) | 37 vs 34 (+3) | 38 vs 37 (+1) |
| Crash / blue screen / restart | 0 vs 0 (+0) | 0 vs 0 (+0) | 2 vs 2 (+0) | 4 vs 2 (+2) | 4 vs 1 (+3) |
| Boot / power | 0 vs 3 (-3) | 0 vs 0 (+0) | 1 vs 2 (-1) | 1 vs 1 (+0) | 0 vs 1 (-1) |
| Disk space / storage | 104 vs 101 (+3) | 62 vs 62 (+0) | 126 vs 126 (+0) | 124 vs 118 (+6) | 124 vs 122 (+2) |
| Driver reinstall | 40 vs 40 (+0) | 30 vs 30 (+0) | 51 vs 47 (+4) | 31 vs 41 (-10) | 54 vs 48 (+6) |
| Wi-Fi | 3 vs 3 (+0) | 1 vs 1 (+0) | 2 vs 0 (+2) | 2 vs 4 (-2) | 3 vs 2 (+1) |
| Battery / charger | 0 vs 0 (+0) | 0 vs 0 (+0) | 1 vs 1 (+0) | 0 vs 0 (+0) | 1 vs 2 (-1) |

Top-3 hours: now against issue_b2 (change)

| issue | A1 | A2 | A3 | A3_noNEW | A4 |
|---|---|---|---|---|---|
| TOTAL | 87,831 vs 86,739 (+1,093) | 49,983 vs 49,983 (+0) | 86,654 vs 87,551 (-897) | 86,937 vs 85,422 (+1,515) | 87,718 vs 84,373 (+3,345) |
| Slow / unresponsive | 35,336 vs 35,336 (-0) | 35,418 vs 35,418 (+0) | 35,416 vs 35,398 (+17) | 35,416 vs 34,862 (+554) | 35,416 vs 35,416 (+0) |
| Freezing / hanging | 28,486 vs 28,486 (+0) | 102 vs 102 (+0) | 25,429 vs 27,414 (-1,985) | 26,924 vs 26,950 (-26) | 25,183 vs 24,672 (+511) |
| Crash / blue screen / restart | 8,169 vs 6,389 (+1,780) | 1,579 vs 1,579 (+0) | 9,344 vs 11,428 (-2,085) | 10,885 vs 10,604 (+281) | 10,432 vs 8,634 (+1,798) |
| Boot / power | 1,007 vs 1,343 (-336) | 0 vs 0 (+0) | 2,022 vs 1,585 (+436) | 1,290 vs 1,344 (-54) | 2,150 vs 1,268 (+882) |
| Disk space / storage | 6,455 vs 6,550 (-95) | 2,721 vs 2,721 (+0) | 6,652 vs 6,436 (+216) | 6,676 vs 6,329 (+347) | 6,318 vs 6,339 (-21) |
| Driver reinstall | 4,382 vs 4,383 (-1) | 5,580 vs 5,580 (+0) | 4,687 vs 4,689 (-2) | 4,376 vs 4,685 (-309) | 4,689 vs 4,702 (-13) |
| Wi-Fi | 3,996 vs 4,251 (-255) | 4,583 vs 4,583 (+0) | 2,885 vs 596 (+2,289) | 1,154 vs 646 (+508) | 3,311 vs 3,125 (+186) |
| Battery / charger | 0 vs 0 (+0) | 0 vs 0 (+0) | 220 vs 4 (+216) | 217 vs 2 (+215) | 220 vs 218 (+2) |

Top-1 hours: now against issue_b2 (change)

| issue | A1 | A2 | A3 | A3_noNEW | A4 |
|---|---|---|---|---|---|
| TOTAL | 45,727 vs 45,733 (-6) | 37,499 vs 37,499 (+0) | 50,402 vs 49,851 (+551) | 52,436 vs 47,756 (+4,680) | 50,991 vs 48,456 (+2,535) |
| Slow / unresponsive | 30,489 vs 30,631 (-142) | 35,004 vs 35,004 (+0) | 29,082 vs 28,457 (+625) | 30,560 vs 29,992 (+568) | 28,967 vs 28,607 (+360) |
| Freezing / hanging | 9,137 vs 9,116 (+21) | 0 vs 0 (+0) | 12,514 vs 12,385 (+129) | 11,705 vs 10,889 (+816) | 11,964 vs 11,420 (+545) |
| Crash / blue screen / restart | 0 vs 0 (+0) | 0 vs 0 (+0) | 909 vs 1,339 (-429) | 2,500 vs 666 (+1,834) | 2,567 vs 666 (+1,901) |
| Boot / power | 0 vs 422 (-422) | 0 vs 0 (+0) | 92 vs 145 (-53) | 92 vs 92 (+0) | 0 vs 163 (-163) |
| Disk space / storage | 4,420 vs 3,884 (+536) | 2,190 vs 2,190 (+0) | 5,521 vs 5,346 (+175) | 5,691 vs 4,923 (+768) | 4,990 vs 4,785 (+205) |
| Driver reinstall | 1,659 vs 1,659 (+0) | 305 vs 305 (+0) | 2,262 vs 2,177 (+85) | 1,820 vs 1,148 (+672) | 2,432 vs 2,794 (-363) |
| Wi-Fi | 21 vs 21 (+0) | 1 vs 1 (+0) | 19 vs 0 (+19) | 69 vs 46 (+23) | 69 vs 19 (+50) |
| Battery / charger | 0 vs 0 (+0) | 0 vs 0 (+0) | 1 vs 1 (+0) | 0 vs 0 (+0) | 1 vs 2 (-0) |

### Table 1 per issue, without the 15 bulk-closed Freezing tickets

Top-3 tickets named correctly

| issue | scorable | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 1,102 | 989 | 1,147 | 1,148 | 1,137 | 1,154 | 914 | 991 | 536 |
| Slow / unresponsive | 637 | 627 | 634 | 632 | 632 | 633 | 632 | 633 | 633 | 248 |
| Freezing / hanging | 86 | 66 | 5 | 58 | 60 | 63 | 58 | 0 | 5 | 42 |
| Crash / blue screen / restart | 75 | 22 | 7 | 43 | 35 | 47 | 42 | 0 | 4 | 26 |
| Boot / power | 77 | 15 | 2 | 20 | 17 | 16 | 20 | 0 | 3 | 30 |
| Disk space / storage | 166 | 120 | 64 | 138 | 137 | 136 | 136 | 0 | 67 | 68 |
| Driver reinstall | 225 | 212 | 224 | 215 | 214 | 212 | 219 | 225 | 224 | 88 |
| Wi-Fi | 57 | 40 | 53 | 29 | 41 | 22 | 35 | 56 | 54 | 22 |
| Battery / charger | 21 | 0 | 0 | 12 | 12 | 8 | 12 | 0 | 1 | 12 |

Top-1 tickets named correctly

| issue | scorable | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 734 | 714 | 764 | 783 | 747 | 773 | 633 | 719 | 194 |
| Slow / unresponsive | 637 | 559 | 621 | 549 | 565 | 556 | 557 | 633 | 593 | 96 |
| Freezing / hanging | 86 | 28 | 0 | 32 | 33 | 29 | 30 | 0 | 5 | 12 |
| Crash / blue screen / restart | 75 | 0 | 0 | 2 | 1 | 4 | 4 | 0 | 4 | 6 |
| Boot / power | 77 | 0 | 0 | 1 | 2 | 1 | 0 | 0 | 3 | 13 |
| Disk space / storage | 166 | 104 | 62 | 126 | 126 | 124 | 124 | 0 | 66 | 21 |
| Driver reinstall | 225 | 40 | 30 | 51 | 51 | 31 | 54 | 0 | 40 | 29 |
| Wi-Fi | 57 | 3 | 1 | 2 | 3 | 2 | 3 | 0 | 7 | 12 |
| Battery / charger | 21 | 0 | 0 | 1 | 2 | 0 | 1 | 0 | 1 | 5 |

Top-3 hours of the tickets named correctly

| issue | scorable | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 90,311 | 69,961 | 49,983 | 70,001 | 71,546 | 70,284 | 71,065 | 45,855 | 49,248 | 37,424 |
| Slow / unresponsive | 35,618 | 35,336 | 35,418 | 35,416 | 35,416 | 35,416 | 35,416 | 35,416 | 35,416 | 15,165 |
| Freezing / hanging | 11,101 | 10,616 | 102 | 8,776 | 9,826 | 10,271 | 8,530 | 0 | 102 | 4,699 |
| Crash / blue screen / restart | 16,066 | 8,169 | 1,579 | 9,344 | 9,364 | 10,885 | 10,432 | 0 | 581 | 5,893 |
| Boot / power | 6,426 | 1,007 | 0 | 2,022 | 1,680 | 1,290 | 2,150 | 0 | 0 | 2,308 |
| Disk space / storage | 9,854 | 6,455 | 2,721 | 6,652 | 6,616 | 6,676 | 6,318 | 0 | 2,785 | 5,081 |
| Driver reinstall | 5,580 | 4,382 | 5,580 | 4,687 | 4,354 | 4,376 | 4,689 | 5,580 | 5,580 | 1,280 |
| Wi-Fi | 4,859 | 3,996 | 4,583 | 2,885 | 4,071 | 1,154 | 3,311 | 4,859 | 4,783 | 2,512 |
| Battery / charger | 807 | 0 | 0 | 220 | 220 | 217 | 220 | 0 | 1 | 485 |

Top-1 hours of the tickets named correctly

| issue | scorable | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 90,311 | 39,907 | 37,499 | 41,021 | 39,820 | 43,056 | 41,610 | 35,416 | 39,138 | 14,351 |
| Slow / unresponsive | 35,618 | 30,489 | 35,004 | 29,082 | 27,453 | 30,560 | 28,967 | 35,416 | 33,897 | 6,667 |
| Freezing / hanging | 11,101 | 3,317 | 0 | 3,133 | 3,424 | 2,324 | 2,584 | 0 | 102 | 1,891 |
| Crash / blue screen / restart | 16,066 | 0 | 0 | 909 | 666 | 2,500 | 2,567 | 0 | 581 | 442 |
| Boot / power | 6,426 | 0 | 0 | 92 | 123 | 92 | 0 | 0 | 0 | 1,666 |
| Disk space / storage | 9,854 | 4,420 | 2,190 | 5,521 | 5,528 | 5,691 | 4,990 | 0 | 2,659 | 1,808 |
| Driver reinstall | 5,580 | 1,659 | 305 | 2,262 | 2,586 | 1,820 | 2,432 | 0 | 331 | 468 |
| Wi-Fi | 4,859 | 21 | 1 | 19 | 39 | 69 | 69 | 0 | 1,566 | 927 |
| Battery / charger | 807 | 0 | 0 | 1 | 2 | 0 | 1 | 0 | 1 | 481 |

Top-3 tickets: now against issue_b2 XGBoost of the same arm (change)

| issue | A1 | A2 | A3 | A3_noNEW | A4 |
|---|---|---|---|---|---|
| TOTAL | 1,102 vs 1,104 (-2) | 989 vs 989 (+0) | 1,147 vs 1,141 (+6) | 1,137 vs 1,131 (+6) | 1,154 vs 1,147 (+7) |
| Slow / unresponsive | 627 vs 628 (-1) | 634 vs 634 (+0) | 632 vs 632 (+0) | 633 vs 631 (+2) | 632 vs 632 (+0) |
| Freezing / hanging | 66 vs 66 (+0) | 5 vs 5 (+0) | 58 vs 62 (-4) | 63 vs 63 (+0) | 58 vs 58 (+0) |
| Crash / blue screen / restart | 22 vs 19 (+3) | 7 vs 7 (+0) | 43 vs 53 (-10) | 47 vs 50 (-3) | 42 vs 38 (+4) |
| Boot / power | 15 vs 17 (-2) | 2 vs 2 (+0) | 20 vs 22 (-2) | 16 vs 17 (-1) | 20 vs 20 (+0) |
| Disk space / storage | 120 vs 121 (-1) | 64 vs 64 (+0) | 138 vs 137 (+1) | 136 vs 132 (+4) | 136 vs 135 (+1) |
| Driver reinstall | 212 vs 212 (+0) | 224 vs 224 (+0) | 215 vs 215 (+0) | 212 vs 215 (-3) | 219 vs 217 (+2) |
| Wi-Fi | 40 vs 41 (-1) | 53 vs 53 (+0) | 29 vs 12 (+17) | 22 vs 20 (+2) | 35 vs 35 (+0) |
| Battery / charger | 0 vs 0 (+0) | 0 vs 0 (+0) | 12 vs 8 (+4) | 8 vs 3 (+5) | 12 vs 12 (+0) |

Top-1 tickets: now against issue_b2 (change)

| issue | A1 | A2 | A3 | A3_noNEW | A4 |
|---|---|---|---|---|---|
| TOTAL | 734 vs 741 (-7) | 714 vs 714 (+0) | 764 vs 776 (-12) | 747 vs 751 (-4) | 773 vs 767 (+6) |
| Slow / unresponsive | 559 vs 567 (-8) | 621 vs 621 (+0) | 549 vs 565 (-16) | 556 vs 558 (-2) | 557 vs 561 (-4) |
| Freezing / hanging | 28 vs 27 (+1) | 0 vs 0 (+0) | 32 vs 33 (-1) | 29 vs 27 (+2) | 30 vs 30 (+0) |
| Crash / blue screen / restart | 0 vs 0 (+0) | 0 vs 0 (+0) | 2 vs 2 (+0) | 4 vs 2 (+2) | 4 vs 1 (+3) |
| Boot / power | 0 vs 3 (-3) | 0 vs 0 (+0) | 1 vs 2 (-1) | 1 vs 1 (+0) | 0 vs 1 (-1) |
| Disk space / storage | 104 vs 101 (+3) | 62 vs 62 (+0) | 126 vs 126 (+0) | 124 vs 118 (+6) | 124 vs 122 (+2) |
| Driver reinstall | 40 vs 40 (+0) | 30 vs 30 (+0) | 51 vs 47 (+4) | 31 vs 41 (-10) | 54 vs 48 (+6) |
| Wi-Fi | 3 vs 3 (+0) | 1 vs 1 (+0) | 2 vs 0 (+2) | 2 vs 4 (-2) | 3 vs 2 (+1) |
| Battery / charger | 0 vs 0 (+0) | 0 vs 0 (+0) | 1 vs 1 (+0) | 0 vs 0 (+0) | 1 vs 2 (-1) |

Top-3 hours: now against issue_b2 (change)

| issue | A1 | A2 | A3 | A3_noNEW | A4 |
|---|---|---|---|---|---|
| TOTAL | 69,961 vs 68,868 (+1,093) | 49,983 vs 49,983 (+0) | 70,001 vs 69,680 (+321) | 70,284 vs 67,551 (+2,733) | 71,065 vs 68,922 (+2,143) |
| Slow / unresponsive | 35,336 vs 35,336 (-0) | 35,418 vs 35,418 (+0) | 35,416 vs 35,398 (+17) | 35,416 vs 34,862 (+554) | 35,416 vs 35,416 (+0) |
| Freezing / hanging | 10,616 vs 10,616 (+0) | 102 vs 102 (+0) | 8,776 vs 9,544 (-768) | 10,271 vs 9,080 (+1,191) | 8,530 vs 9,221 (-691) |
| Crash / blue screen / restart | 8,169 vs 6,389 (+1,780) | 1,579 vs 1,579 (+0) | 9,344 vs 11,428 (-2,085) | 10,885 vs 10,604 (+281) | 10,432 vs 8,634 (+1,798) |
| Boot / power | 1,007 vs 1,343 (-336) | 0 vs 0 (+0) | 2,022 vs 1,585 (+436) | 1,290 vs 1,344 (-54) | 2,150 vs 1,268 (+882) |
| Disk space / storage | 6,455 vs 6,550 (-95) | 2,721 vs 2,721 (+0) | 6,652 vs 6,436 (+216) | 6,676 vs 6,329 (+347) | 6,318 vs 6,339 (-21) |
| Driver reinstall | 4,382 vs 4,383 (-1) | 5,580 vs 5,580 (+0) | 4,687 vs 4,689 (-2) | 4,376 vs 4,685 (-309) | 4,689 vs 4,702 (-13) |
| Wi-Fi | 3,996 vs 4,251 (-255) | 4,583 vs 4,583 (+0) | 2,885 vs 596 (+2,289) | 1,154 vs 646 (+508) | 3,311 vs 3,125 (+186) |
| Battery / charger | 0 vs 0 (+0) | 0 vs 0 (+0) | 220 vs 4 (+216) | 217 vs 2 (+215) | 220 vs 218 (+2) |

Top-1 hours: now against issue_b2 (change)

| issue | A1 | A2 | A3 | A3_noNEW | A4 |
|---|---|---|---|---|---|
| TOTAL | 39,907 vs 39,913 (-6) | 37,499 vs 37,499 (+0) | 41,021 vs 40,516 (+505) | 43,056 vs 39,589 (+3,467) | 41,610 vs 40,289 (+1,321) |
| Slow / unresponsive | 30,489 vs 30,631 (-142) | 35,004 vs 35,004 (+0) | 29,082 vs 28,457 (+625) | 30,560 vs 29,992 (+568) | 28,967 vs 28,607 (+360) |
| Freezing / hanging | 3,317 vs 3,296 (+21) | 0 vs 0 (+0) | 3,133 vs 3,050 (+83) | 2,324 vs 2,722 (-398) | 2,584 vs 3,253 (-669) |
| Crash / blue screen / restart | 0 vs 0 (+0) | 0 vs 0 (+0) | 909 vs 1,339 (-429) | 2,500 vs 666 (+1,834) | 2,567 vs 666 (+1,901) |
| Boot / power | 0 vs 422 (-422) | 0 vs 0 (+0) | 92 vs 145 (-53) | 92 vs 92 (+0) | 0 vs 163 (-163) |
| Disk space / storage | 4,420 vs 3,884 (+536) | 2,190 vs 2,190 (+0) | 5,521 vs 5,346 (+175) | 5,691 vs 4,923 (+768) | 4,990 vs 4,785 (+205) |
| Driver reinstall | 1,659 vs 1,659 (+0) | 305 vs 305 (+0) | 2,262 vs 2,177 (+85) | 1,820 vs 1,148 (+672) | 2,432 vs 2,794 (-363) |
| Wi-Fi | 21 vs 21 (+0) | 1 vs 1 (+0) | 19 vs 0 (+19) | 69 vs 46 (+23) | 69 vs 19 (+50) |
| Battery / charger | 0 vs 0 (+0) | 0 vs 0 (+0) | 1 vs 1 (+0) | 0 vs 0 (+0) | 1 vs 2 (-0) |

### Table 2, all tickets: paired differences

**A3 minus A1**

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +44 (+20 to +67) | -1,177 (-6,027 to +3,074) | +33 (+4 to +58) | +4,675 (-751 to +10,891) |
| Slow / unresponsive | +5 (-0 to +12) | +80 (+0 to +237) | -10 (-31 to +10) | -1,407 (-4,538 to +1,780) |
| Freezing / hanging | -9 (-16 to -3) | -3,058 (-6,404 to -654) | +7 (-1 to +15) | +3,377 (-757 to +8,148) |
| Crash / blue screen / restart | +21 (+9 to +33) | +1,175 (-989 to +3,327) | +2 (+0 to +5) | +909 (+0 to +2,485) |
| Boot / power | +5 (-5 to +15) | +1,015 (-449 to +3,028) | +1 (+0 to +3) | +92 (+0 to +276) |
| Disk space / storage | +18 (+9 to +27) | +197 (-881 to +1,151) | +22 (+12 to +31) | +1,101 (-98 to +2,259) |
| Driver reinstall | +3 (-5 to +10) | +305 (-36 to +941) | +11 (-2 to +23) | +603 (-205 to +1,639) |
| Wi-Fi | -11 (-21 to -2) | -1,111 (-2,560 to +101) | -1 (-5 to +3) | -2 (-58 to +39) |
| Battery / charger | +12 (+6 to +19) | +220 (+2 to +650) | +1 (+0 to +3) | +1 (+0 to +4) |

**A3r minus A1**

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +45 (+22 to +67) | +383 (-3,886 to +4,184) | +53 (+25 to +79) | +4,718 (-2,011 to +11,175) |
| Slow / unresponsive | +5 (-0 to +12) | +80 (+0 to +237) | +6 (-14 to +27) | -3,036 (-6,316 to -151) |
| Freezing / hanging | -7 (-13 to -1) | -1,992 (-4,869 to -301) | +9 (+1 to +18) | +4,912 (+295 to +10,365) |
| Crash / blue screen / restart | +13 (+3 to +24) | +1,195 (-1,423 to +3,709) | +1 (+0 to +3) | +666 (+0 to +1,997) |
| Boot / power | +2 (-7 to +12) | +673 (-782 to +2,749) | +2 (+0 to +5) | +123 (+0 to +338) |
| Disk space / storage | +17 (+8 to +26) | +160 (-904 to +1,061) | +22 (+11 to +32) | +1,107 (-104 to +2,245) |
| Driver reinstall | +2 (-9 to +11) | -28 (-89 to +12) | +11 (-3 to +24) | +927 (-544 to +2,633) |
| Wi-Fi | +1 (-6 to +8) | +75 (-754 to +883) | +0 (-5 to +4) | +17 (-41 to +92) |
| Battery / charger | +12 (+6 to +19) | +220 (+2 to +650) | +2 (+0 to +5) | +2 (+0 to +5) |

**A4 minus A2**

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +179 (+149 to +210) | +37,735 (+27,808 to +47,819) | +67 (+31 to +101) | +13,491 (+5,137 to +20,949) |
| Slow / unresponsive | -2 (-5 to +0) | -3 (-8 to +0) | -64 (-83 to -47) | -6,036 (-9,526 to -3,320) |
| Freezing / hanging | +67 (+50 to +85) | +25,081 (+16,578 to +34,030) | +38 (+26 to +50) | +11,964 (+6,192 to +18,890) |
| Crash / blue screen / restart | +35 (+22 to +47) | +8,853 (+4,785 to +12,770) | +4 (+0 to +8) | +2,567 (+0 to +5,502) |
| Boot / power | +18 (+9 to +28) | +2,150 (+633 to +4,232) | +0 (+0 to +0) | +0 (+0 to +0) |
| Disk space / storage | +72 (+56 to +90) | +3,597 (+2,382 to +4,994) | +62 (+47 to +78) | +2,800 (+1,471 to +4,289) |
| Driver reinstall | -5 (-11 to +0) | -891 (-2,325 to -1) | +24 (+4 to +42) | +2,127 (+428 to +4,306) |
| Wi-Fi | -18 (-28 to -10) | -1,272 (-2,275 to -486) | +2 (-2 to +6) | +68 (-1 to +187) |
| Battery / charger | +12 (+6 to +19) | +220 (+2 to +650) | +1 (+0 to +3) | +1 (+0 to +4) |

**A3 minus A3_noNEW**

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +10 (-8 to +29) | -283 (-5,146 to +4,168) | +17 (-4 to +38) | -2,035 (-5,111 to +1,030) |
| Slow / unresponsive | -1 (-3 to +0) | -0 (-0 to +0) | -7 (-23 to +9) | -1,478 (-2,597 to -508) |
| Freezing / hanging | -5 (-10 to -1) | -1,495 (-3,631 to -215) | +3 (-2 to +8) | +809 (-593 to +2,499) |
| Crash / blue screen / restart | -4 (-13 to +4) | -1,541 (-4,796 to +1,116) | -2 (-6 to +2) | -1,591 (-3,854 to +244) |
| Boot / power | +4 (-2 to +10) | +732 (-299 to +2,621) | +0 (+0 to +0) | +0 (+0 to +0) |
| Disk space / storage | +2 (-3 to +8) | -24 (-838 to +766) | +2 (-4 to +7) | -170 (-980 to +576) |
| Driver reinstall | +3 (-5 to +12) | +311 (-2 to +935) | +20 (+10 to +30) | +442 (+11 to +1,190) |
| Wi-Fi | +7 (+0 to +15) | +1,731 (-158 to +4,326) | +0 (-3 to +3) | -49 (-149 to +1) |
| Battery / charger | +4 (+0 to +9) | +3 (-1 to +8) | +1 (+0 to +3) | +1 (+0 to +4) |

### Table 2, without the 15 bulk-closed Freezing tickets

**A3 minus A1**

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +45 (+22 to +69) | +40 (-3,849 to +3,642) | +30 (+1 to +54) | +1,114 (-3,165 to +5,393) |
| Slow / unresponsive | +5 (-0 to +12) | +80 (+0 to +237) | -10 (-31 to +10) | -1,407 (-4,538 to +1,780) |
| Freezing / hanging | -8 (-14 to -2) | -1,840 (-4,077 to -442) | +4 (-3 to +12) | -183 (-2,241 to +1,840) |
| Crash / blue screen / restart | +21 (+9 to +33) | +1,175 (-989 to +3,327) | +2 (+0 to +5) | +909 (+0 to +2,485) |
| Boot / power | +5 (-5 to +15) | +1,015 (-449 to +3,028) | +1 (+0 to +3) | +92 (+0 to +276) |
| Disk space / storage | +18 (+9 to +27) | +197 (-881 to +1,151) | +22 (+12 to +31) | +1,101 (-98 to +2,259) |
| Driver reinstall | +3 (-5 to +10) | +305 (-36 to +941) | +11 (-2 to +23) | +603 (-205 to +1,639) |
| Wi-Fi | -11 (-21 to -2) | -1,111 (-2,560 to +101) | -1 (-5 to +3) | -2 (-58 to +39) |
| Battery / charger | +12 (+6 to +19) | +220 (+2 to +650) | +1 (+0 to +3) | +1 (+0 to +4) |

**A3r minus A1**

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +46 (+24 to +69) | +1,585 (-1,764 to +4,999) | +49 (+21 to +74) | -87 (-4,682 to +4,177) |
| Slow / unresponsive | +5 (-0 to +12) | +80 (+0 to +237) | +6 (-14 to +27) | -3,036 (-6,316 to -151) |
| Freezing / hanging | -6 (-12 to -1) | -790 (-1,662 to -151) | +5 (-3 to +13) | +107 (-2,013 to +2,097) |
| Crash / blue screen / restart | +13 (+3 to +24) | +1,195 (-1,423 to +3,709) | +1 (+0 to +3) | +666 (+0 to +1,997) |
| Boot / power | +2 (-7 to +12) | +673 (-782 to +2,749) | +2 (+0 to +5) | +123 (+0 to +338) |
| Disk space / storage | +17 (+8 to +26) | +160 (-904 to +1,061) | +22 (+11 to +32) | +1,107 (-104 to +2,245) |
| Driver reinstall | +2 (-9 to +11) | -28 (-89 to +12) | +11 (-3 to +24) | +927 (-544 to +2,633) |
| Wi-Fi | +1 (-6 to +8) | +75 (-754 to +883) | +0 (-5 to +4) | +17 (-41 to +92) |
| Battery / charger | +12 (+6 to +19) | +220 (+2 to +650) | +2 (+0 to +5) | +2 (+0 to +5) |

**A4 minus A2**

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +165 (+136 to +195) | +21,082 (+15,256 to +27,195) | +59 (+23 to +92) | +4,111 (-997 to +9,522) |
| Slow / unresponsive | -2 (-5 to +0) | -3 (-8 to +0) | -64 (-83 to -47) | -6,036 (-9,526 to -3,320) |
| Freezing / hanging | +53 (+38 to +68) | +8,428 (+4,856 to +12,520) | +30 (+19 to +42) | +2,584 (+1,077 to +4,290) |
| Crash / blue screen / restart | +35 (+22 to +47) | +8,853 (+4,785 to +12,770) | +4 (+0 to +8) | +2,567 (+0 to +5,502) |
| Boot / power | +18 (+9 to +28) | +2,150 (+633 to +4,232) | +0 (+0 to +0) | +0 (+0 to +0) |
| Disk space / storage | +72 (+56 to +90) | +3,597 (+2,382 to +4,994) | +62 (+47 to +78) | +2,800 (+1,471 to +4,289) |
| Driver reinstall | -5 (-11 to +0) | -891 (-2,325 to -1) | +24 (+4 to +42) | +2,127 (+428 to +4,306) |
| Wi-Fi | -18 (-28 to -10) | -1,272 (-2,275 to -486) | +2 (-2 to +6) | +68 (-1 to +187) |
| Battery / charger | +12 (+6 to +19) | +220 (+2 to +650) | +1 (+0 to +3) | +1 (+0 to +4) |

**A3 minus A3_noNEW**

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | +10 (-8 to +29) | -283 (-5,146 to +4,168) | +17 (-4 to +38) | -2,035 (-5,111 to +1,030) |
| Slow / unresponsive | -1 (-3 to +0) | -0 (-0 to +0) | -7 (-23 to +9) | -1,478 (-2,597 to -508) |
| Freezing / hanging | -5 (-10 to -1) | -1,495 (-3,631 to -215) | +3 (-2 to +8) | +809 (-593 to +2,499) |
| Crash / blue screen / restart | -4 (-13 to +4) | -1,541 (-4,796 to +1,116) | -2 (-6 to +2) | -1,591 (-3,854 to +244) |
| Boot / power | +4 (-2 to +10) | +732 (-299 to +2,621) | +0 (+0 to +0) | +0 (+0 to +0) |
| Disk space / storage | +2 (-3 to +8) | -24 (-838 to +766) | +2 (-4 to +7) | -170 (-980 to +576) |
| Driver reinstall | +3 (-5 to +12) | +311 (-2 to +935) | +20 (+10 to +30) | +442 (+11 to +1,190) |
| Wi-Fi | +7 (+0 to +15) | +1,731 (-158 to +4,326) | +0 (-3 to +3) | -49 (-149 to +1) |
| Battery / charger | +4 (+0 to +9) | +3 (-1 to +8) | +1 (+0 to +3) | +1 (+0 to +4) |

### Early warning: fleet flag each Saturday (one issue per PC, highest calibrated probability)

| flag share | method | PCs flagged | tickets caught | share of tickets | hours caught | share of hours | lift (tickets) | median days of warning |
|---|---|---|---|---|---|---|---|---|
| 0.1% | A1 | 1,444 | 31 (20-44) | 2.3% | 17 | 0.0% | 166x | 3.9 |
| 0.1% | A2 | 1,444 | 63 (45-84) | 4.6% | 1,267 | 1.2% | 338x | 3.8 |
| 0.1% | A3 | 1,444 | 50 (36-67) | 3.7% | 252 | 0.2% | 269x | 3.9 |
| 0.1% | A3r | 1,444 | 61 (46-80) | 4.5% | 606 | 0.6% | 327x | 3.8 |
| 0.1% | A3_noNEW | 1,444 | 32 (21-45) | 2.4% | 346 | 0.3% | 172x | 3.3 |
| 0.1% | A4 | 1,444 | 52 (37-68) | 3.8% | 216 | 0.2% | 279x | 3.1 |
| 0.1% | rule b (own last 3) | 1,444 | 20 (10-32) | 1.5% | 1,315 | 1.2% | 107x | 3.6 |
| 0.1% | rule a (training top 3): random PCs name the first issue | 1,444 | 0.6 | 0.0% | 36 | 0.0% | 3x | n/a |
| 0.1% | rule c (random 3): random PCs, random issue | 1,444 | 0.2 | 0.0% | 15 | 0.0% | 1x | n/a |
| 0.5% | A1 | 7,221 | 124 (99-151) | 9.1% | 1,119 | 1.0% | 133x | 3.8 |
| 0.5% | A2 | 7,221 | 142 (117-171) | 10.4% | 4,751 | 4.4% | 152x | 3.9 |
| 0.5% | A3 | 7,221 | 172 (141-205) | 12.7% | 1,774 | 1.6% | 184x | 3.8 |
| 0.5% | A3r | 7,221 | 174 (145-206) | 12.8% | 1,997 | 1.8% | 187x | 3.8 |
| 0.5% | A3_noNEW | 7,221 | 166 (137-198) | 12.2% | 1,270 | 1.2% | 178x | 3.8 |
| 0.5% | A4 | 7,221 | 181 (150-217) | 13.3% | 2,672 | 2.5% | 194x | 3.8 |
| 0.5% | rule b (own last 3) | 7,221 | 67 (50-86) | 4.9% | 1,962 | 1.8% | 72x | 3.8 |
| 0.5% | rule a (training top 3): random PCs name the first issue | 7,221 | 3.2 | 0.2% | 178 | 0.2% | 3x | n/a |
| 0.5% | rule c (random 3): random PCs, random issue | 7,221 | 0.9 | 0.1% | 74 | 0.1% | 1x | n/a |
| 1% | A1 | 14,442 | 184 (152-215) | 13.5% | 2,840 | 2.6% | 99x | 3.8 |
| 1% | A2 | 14,442 | 196 (164-230) | 14.4% | 6,569 | 6.1% | 105x | 3.9 |
| 1% | A3 | 14,442 | 242 (207-279) | 17.8% | 4,152 | 3.8% | 130x | 3.8 |
| 1% | A3r | 14,442 | 235 (199-272) | 17.3% | 4,267 | 3.9% | 126x | 3.8 |
| 1% | A3_noNEW | 14,442 | 244 (209-281) | 18.0% | 5,460 | 5.0% | 131x | 3.8 |
| 1% | A4 | 14,442 | 257 (221-295) | 18.9% | 5,455 | 5.0% | 138x | 3.8 |
| 1% | rule b (own last 3) | 14,442 | 132 (107-159) | 9.7% | 4,013 | 3.7% | 71x | 3.8 |
| 1% | rule a (training top 3): random PCs name the first issue | 14,442 | 6.4 | 0.5% | 356 | 0.3% | 3x | n/a |
| 1% | rule c (random 3): random PCs, random issue | 14,442 | 1.9 | 0.1% | 149 | 0.1% | 1x | n/a |
| 2% | A1 | 28,884 | 255 (218-292) | 18.8% | 4,788 | 4.4% | 68x | 3.8 |
| 2% | A2 | 28,884 | 253 (218-291) | 18.6% | 8,153 | 7.5% | 68x | 3.9 |
| 2% | A3 | 28,884 | 296 (258-335) | 21.8% | 7,516 | 6.9% | 79x | 3.8 |
| 2% | A3r | 28,884 | 282 (245-323) | 20.8% | 6,802 | 6.3% | 76x | 3.8 |
| 2% | A3_noNEW | 28,884 | 301 (264-340) | 22.1% | 7,005 | 6.5% | 81x | 3.8 |
| 2% | A4 | 28,884 | 337 (297-379) | 24.8% | 10,998 | 10.2% | 90x | 3.8 |
| 2% | rule b (own last 3) | 28,806 | 246 (211-280) | 18.1% | 9,858 | 9.1% | 66x | 3.8 |
| 2% | rule a (training top 3): random PCs name the first issue | 28,884 | 12.7 | 0.9% | 712 | 0.7% | 3x | n/a |
| 2% | rule c (random 3): random PCs, random issue | 28,884 | 3.7 | 0.3% | 298 | 0.3% | 1x | n/a |
| 5% | A1 | 72,209 | 320 (279-362) | 23.5% | 7,141 | 6.6% | 34x | 3.9 |
| 5% | A2 | 72,209 | 271 (235-309) | 19.9% | 9,746 | 9.0% | 29x | 3.9 |
| 5% | A3 | 72,209 | 411 (369-460) | 30.2% | 12,195 | 11.3% | 44x | 3.9 |
| 5% | A3r | 72,209 | 391 (349-437) | 28.8% | 11,110 | 10.3% | 42x | 3.9 |
| 5% | A3_noNEW | 72,209 | 414 (371-460) | 30.5% | 12,583 | 11.6% | 44x | 3.9 |
| 5% | A4 | 72,209 | 427 (381-475) | 31.4% | 16,094 | 14.9% | 46x | 3.9 |
| 5% | rule b (own last 3) | 31,645 | 265 (230-301) | 19.5% | 9,998 | 9.2% | 28x | 3.8 |
| 5% | rule a (training top 3): random PCs name the first issue | 72,209 | 31.9 | 2.3% | 1,781 | 1.6% | 3x | n/a |
| 5% | rule c (random 3): random PCs, random issue | 72,209 | 9.3 | 0.7% | 744 | 0.7% | 1x | n/a |

### Early warning: per-issue watchlists

**Watchlist of 0.5% of the PCs per issue** (tickets of the issue caught / hours of those tickets; a ticket fitting two issues counts under both)

| issue | tickets | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 637 | 118 / 912 h | 101 / 3,689 h | 142 / 746 h | 142 / 665 h | 144 / 1,492 h | 141 / 1,889 h | 3.2 / 178 h | 70 / 1,380 h | 3.2 / 178 h |
| Freezing / hanging | 154 | 1 / 1 h | 9 / 903 h | 8 / 504 h | 5 / 481 h | 8 / 55 h | 9 / 517 h | 0.0 / 0 h | 11 / 937 h | 0.8 / 180 h |
| Crash / blue screen / restart | 106 | 3 / 329 h | 5 / 602 h | 9 / 741 h | 8 / 641 h | 8 / 893 h | 5 / 23 h | 0.0 / 0 h | 6 / 581 h | 0.5 / 90 h |
| Boot / power | 94 | 6 / 155 h | 3 / 1 h | 6 / 126 h | 4 / 0 h | 4 / 1 h | 4 / 126 h | 0.0 / 0 h | 4 / 0 h | 0.5 / 35 h |
| Disk space / storage | 173 | 62 / 2,232 h | 65 / 2,600 h | 92 / 3,415 h | 91 / 3,383 h | 88 / 3,143 h | 93 / 3,499 h | 0.0 / 0 h | 69 / 2,790 h | 0.9 / 52 h |
| Driver reinstall | 234 | 86 / 420 h | 39 / 334 h | 88 / 36 h | 77 / 33 h | 72 / 913 h | 84 / 212 h | 1.2 / 28 h | 47 / 221 h | 1.2 / 28 h |
| Wi-Fi | 70 | 1 / 1,060 h | 9 / 1,664 h | 1 / 255 h | 4 / 1,317 h | 2 / 167 h | 4 / 257 h | 0.3 / 26 h | 11 / 1,707 h | 0.3 / 26 h |
| Battery / charger | 24 | 0 / 0 h | 1 / 1 h | 2 / 215 h | 5 / 217 h | 4 / 215 h | 3 / 215 h | 0.0 / 0 h | 1 / 1 h | 0.1 / 6 h |
| all issues (sum) | 1,492 | 277 / 5,109 h | 232 / 9,795 h | 348 / 6,038 h | 336 / 6,737 h | 330 / 6,877 h | 343 / 6,738 h | 5 / 232 h | 219 / 7,618 h | 7 / 595 h |

**Watchlist of 1% of the PCs per issue** (tickets of the issue caught / hours of those tickets; a ticket fitting two issues counts under both)

| issue | tickets | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 637 | 165 / 1,739 h | 136 / 4,840 h | 189 / 3,184 h | 180 / 1,950 h | 194 / 3,771 h | 204 / 4,200 h | 6.4 / 356 h | 131 / 5,508 h | 6.4 / 356 h |
| Freezing / hanging | 154 | 4 / 1,158 h | 13 / 926 h | 10 / 815 h | 9 / 508 h | 11 / 120 h | 12 / 730 h | 0.0 / 0 h | 11 / 937 h | 1.5 / 360 h |
| Crash / blue screen / restart | 106 | 6 / 332 h | 8 / 1,650 h | 14 / 1,429 h | 11 / 935 h | 13 / 943 h | 11 / 1,108 h | 0.0 / 0 h | 6 / 581 h | 1.1 / 180 h |
| Boot / power | 94 | 10 / 163 h | 8 / 747 h | 8 / 246 h | 10 / 246 h | 7 / 150 h | 12 / 246 h | 0.0 / 0 h | 4 / 0 h | 0.9 / 70 h |
| Disk space / storage | 173 | 87 / 2,802 h | 66 / 2,920 h | 108 / 4,836 h | 107 / 4,819 h | 104 / 4,632 h | 111 / 4,811 h | 0.0 / 0 h | 69 / 2,790 h | 1.7 / 103 h |
| Driver reinstall | 234 | 100 / 1,484 h | 62 / 343 h | 100 / 222 h | 88 / 726 h | 92 / 924 h | 103 / 934 h | 2.3 / 56 h | 47 / 221 h | 2.3 / 56 h |
| Wi-Fi | 70 | 2 / 1,061 h | 12 / 1,877 h | 5 / 1,317 h | 4 / 1,317 h | 3 / 168 h | 8 / 1,500 h | 0.7 / 53 h | 11 / 1,707 h | 0.7 / 53 h |
| Battery / charger | 24 | 1 / 0 h | 1 / 1 h | 12 / 219 h | 12 / 218 h | 8 / 216 h | 12 / 219 h | 0.0 / 0 h | 1 / 1 h | 0.2 / 12 h |
| all issues (sum) | 1,492 | 375 / 8,740 h | 306 / 13,304 h | 446 / 12,267 h | 421 / 10,718 h | 432 / 10,923 h | 473 / 13,748 h | 9 / 465 h | 280 / 11,747 h | 15 / 1,190 h |

**Watchlist of 5% of the PCs per issue** (tickets of the issue caught / hours of those tickets; a ticket fitting two issues counts under both)

| issue | tickets | A1 | A2 | A3 | A3r | A3_noNEW | A4 | rule a (training top 3) | rule b (own last 3) | rule c (random 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 637 | 254 / 5,006 h | 187 / 7,635 h | 330 / 9,792 h | 327 / 9,982 h | 345 / 9,999 h | 352 / 12,851 h | 31.9 / 1,781 h | 146 / 5,780 h | 31.9 / 1,781 h |
| Freezing / hanging | 154 | 16 / 2,601 h | 21 / 3,919 h | 29 / 4,052 h | 21 / 3,572 h | 24 / 2,233 h | 23 / 3,421 h | 0.0 / 0 h | 11 / 937 h | 7.7 / 1,800 h |
| Crash / blue screen / restart | 106 | 21 / 1,061 h | 13 / 2,551 h | 29 / 1,934 h | 32 / 2,239 h | 28 / 2,673 h | 32 / 2,448 h | 0.0 / 0 h | 6 / 581 h | 5.3 / 899 h |
| Boot / power | 94 | 24 / 682 h | 13 / 851 h | 35 / 972 h | 32 / 970 h | 29 / 464 h | 35 / 568 h | 0.0 / 0 h | 4 / 0 h | 4.7 / 351 h |
| Disk space / storage | 173 | 103 / 3,864 h | 73 / 3,423 h | 125 / 5,604 h | 125 / 6,091 h | 128 / 5,835 h | 123 / 5,431 h | 0.0 / 0 h | 69 / 2,790 h | 8.7 / 515 h |
| Driver reinstall | 234 | 137 / 2,411 h | 79 / 684 h | 155 / 1,571 h | 146 / 1,569 h | 136 / 1,167 h | 160 / 1,684 h | 11.7 / 279 h | 47 / 221 h | 11.7 / 279 h |
| Wi-Fi | 70 | 7 / 1,324 h | 17 / 2,012 h | 22 / 2,908 h | 16 / 2,218 h | 16 / 667 h | 22 / 2,314 h | 3.5 / 263 h | 11 / 1,707 h | 3.5 / 263 h |
| Battery / charger | 24 | 5 / 533 h | 3 / 268 h | 15 / 222 h | 15 / 322 h | 15 / 219 h | 15 / 222 h | 0.0 / 0 h | 1 / 1 h | 1.2 / 61 h |
| all issues (sum) | 1,492 | 567 / 17,481 h | 406 / 21,343 h | 740 / 27,055 h | 714 / 26,963 h | 721 / 23,258 h | 762 / 28,938 h | 47 / 2,323 h | 295 / 12,019 h | 75 / 5,950 h |

### Early warning: split budget (1% of the PCs in total)

| method | PCs on a list | tickets caught | share of tickets | hours caught | share of hours | lift (tickets) | median days of warning |
|---|---|---|---|---|---|---|---|
| A1 | 11,695 | 158 (127-190) | 11.6% | 1,876 (415-4,147) | 1.7% | 85x | 3.8 |
| A2 | 11,417 | 167 (139-198) | 12.3% | 5,243 (2,873-8,243) | 4.8% | 90x | 3.9 |
| A3 | 11,907 | 217 (181-256) | 16.0% | 2,344 (1,246-3,729) | 2.2% | 116x | 3.9 |
| A3r | 12,120 | 204 (170-241) | 15.0% | 1,760 (1,059-2,580) | 1.6% | 109x | 3.9 |
| A3_noNEW | 12,161 | 195 (161-232) | 14.3% | 1,254 (706-1,940) | 1.2% | 105x | 3.8 |
| A4 | 12,038 | 229 (192-269) | 16.9% | 2,872 (1,442-4,695) | 2.7% | 123x | 3.8 |

Shares of the 1% budget by issue (the same for every input set):

| issue | training tickets | share of PCs on the list | tickets of the issue | caught on own list | hours caught on own list |
|---|---|---|---|---|---|
| Slow / unresponsive | 2,129 | 0.368% | 637 | 116 | 180 |
| Freezing / hanging | 419 | 0.072% | 154 | 3 | 30 |
| Crash / blue screen / restart | 387 | 0.067% | 106 | 2 | 0 |
| Boot / power | 359 | 0.062% | 94 | 1 | 0 |
| Disk space / storage | 540 | 0.093% | 173 | 46 | 1,536 |
| Driver reinstall | 969 | 0.168% | 234 | 42 | 16 |
| Wi-Fi | 690 | 0.119% | 70 | 1 | 1 |
| Battery / charger | 93 | 0.050% | 24 | 0 | 0 |

### ROC-AUC, average precision, Brier

**ROC-AUC (raw scores)**

| issue | A1 | A2 | A3 | A3r | A3_noNEW | A4 |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 0.849 (0.835-0.865) | 0.627 (0.608-0.645) | 0.893 (0.879-0.906) | 0.888 (0.874-0.901) | 0.889 (0.876-0.902) | 0.900 (0.887-0.913) |
| Freezing / hanging | 0.670 (0.633-0.707) | 0.526 (0.497-0.555) | 0.719 (0.688-0.751) | 0.719 (0.687-0.749) | 0.713 (0.680-0.747) | 0.716 (0.683-0.749) |
| Crash / blue screen / restart | 0.761 (0.716-0.798) | 0.531 (0.493-0.571) | 0.835 (0.799-0.867) | 0.829 (0.793-0.861) | 0.818 (0.776-0.855) | 0.833 (0.797-0.864) |
| Boot / power | 0.834 (0.801-0.863) | 0.541 (0.500-0.582) | 0.849 (0.817-0.878) | 0.845 (0.811-0.874) | 0.850 (0.820-0.879) | 0.849 (0.817-0.877) |
| Disk space / storage | 0.850 (0.812-0.881) | 0.668 (0.624-0.711) | 0.908 (0.882-0.934) | 0.909 (0.882-0.935) | 0.913 (0.886-0.937) | 0.910 (0.883-0.934) |
| Driver reinstall | 0.917 (0.898-0.934) | 0.634 (0.603-0.665) | 0.932 (0.919-0.946) | 0.930 (0.917-0.943) | 0.926 (0.911-0.940) | 0.936 (0.923-0.949) |
| Wi-Fi | 0.810 (0.774-0.843) | 0.579 (0.525-0.632) | 0.865 (0.829-0.897) | 0.858 (0.824-0.888) | 0.846 (0.810-0.879) | 0.868 (0.834-0.899) |
| Battery / charger | 0.903 (0.871-0.934) | 0.489 (0.415-0.556) | 0.933 (0.888-0.970) | 0.931 (0.885-0.970) | 0.934 (0.893-0.967) | 0.934 (0.888-0.971) |

**average precision (raw scores; level set by the healthy sampling of the frame)**

| issue | A1 | A2 | A3 | A3r | A3_noNEW | A4 |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 0.0058 (0.0046-0.0082) | 0.0055 (0.0037-0.0206) | 0.0091 (0.0073-0.0159) | 0.0096 (0.0074-0.0146) | 0.0103 (0.0072-0.0159) | 0.0106 (0.0084-0.0194) |
| Freezing / hanging | 0.0002 (0.0002-0.0003) | 0.0006 (0.0002-0.0020) | 0.0004 (0.0002-0.0009) | 0.0003 (0.0002-0.0006) | 0.0003 (0.0002-0.0005) | 0.0004 (0.0002-0.0009) |
| Crash / blue screen / restart | 0.0003 (0.0002-0.0006) | 0.0002 (0.0001-0.0006) | 0.0005 (0.0003-0.0010) | 0.0008 (0.0003-0.0096) | 0.0004 (0.0003-0.0006) | 0.0005 (0.0003-0.0009) |
| Boot / power | 0.0004 (0.0003-0.0007) | 0.0011 (0.0001-0.0372) | 0.0004 (0.0003-0.0008) | 0.0004 (0.0003-0.0006) | 0.0004 (0.0002-0.0005) | 0.0004 (0.0003-0.0006) |
| Disk space / storage | 0.0043 (0.0028-0.0109) | 0.0255 (0.0110-0.0745) | 0.0127 (0.0086-0.0270) | 0.0139 (0.0091-0.0382) | 0.0225 (0.0087-0.0429) | 0.0277 (0.0158-0.0625) |
| Driver reinstall | 0.0072 (0.0049-0.0105) | 0.0079 (0.0017-0.0232) | 0.0066 (0.0045-0.0097) | 0.0061 (0.0041-0.0097) | 0.0058 (0.0040-0.0091) | 0.0084 (0.0056-0.0190) |
| Wi-Fi | 0.0002 (0.0001-0.0004) | 0.0012 (0.0002-0.0157) | 0.0003 (0.0002-0.0005) | 0.0003 (0.0002-0.0005) | 0.0002 (0.0001-0.0007) | 0.0004 (0.0002-0.0008) |
| Battery / charger | 0.0001 (0.0001-0.0002) | 0.0001 (0.0000-0.0015) | 0.0006 (0.0003-0.0014) | 0.0007 (0.0003-0.0017) | 0.0004 (0.0002-0.0008) | 0.0006 (0.0003-0.0015) |

**Brier score of the calibrated scores on the validation fleet (whole-fleet weights), the Brier score of always predicting the fleet rate, and mean predicted over observed rate**

| issue | A1 | A2 | A3 | A3r | A3_noNEW | A4 |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 0.000446 (fleet rate 0.000446); pred/obs 1.48 | 0.000452 (fleet rate 0.000446); pred/obs 1.32 | 0.000449 (fleet rate 0.000446); pred/obs 1.56 | 0.000445 (fleet rate 0.000446); pred/obs 1.50 | 0.000446 (fleet rate 0.000446); pred/obs 1.57 | 0.000445 (fleet rate 0.000446); pred/obs 1.61 |
| Freezing / hanging | 0.000109 (fleet rate 0.000109); pred/obs 1.03 | 0.000109 (fleet rate 0.000109); pred/obs 0.86 | 0.000109 (fleet rate 0.000109); pred/obs 0.97 | 0.000109 (fleet rate 0.000109); pred/obs 0.98 | 0.000109 (fleet rate 0.000109); pred/obs 0.94 | 0.000109 (fleet rate 0.000109); pred/obs 0.98 |
| Crash / blue screen / restart | 0.000077 (fleet rate 0.000077); pred/obs 1.27 | 0.000077 (fleet rate 0.000077); pred/obs 1.30 | 0.000077 (fleet rate 0.000077); pred/obs 1.51 | 0.000077 (fleet rate 0.000077); pred/obs 1.52 | 0.000077 (fleet rate 0.000077); pred/obs 1.59 | 0.000077 (fleet rate 0.000077); pred/obs 1.53 |
| Boot / power | 0.000068 (fleet rate 0.000068); pred/obs 1.04 | 0.000068 (fleet rate 0.000068); pred/obs 1.04 | 0.000068 (fleet rate 0.000068); pred/obs 1.37 | 0.000068 (fleet rate 0.000068); pred/obs 1.36 | 0.000068 (fleet rate 0.000068); pred/obs 1.47 | 0.000068 (fleet rate 0.000068); pred/obs 1.34 |
| Disk space / storage | 0.000123 (fleet rate 0.000123); pred/obs 1.25 | 0.000122 (fleet rate 0.000123); pred/obs 1.20 | 0.000122 (fleet rate 0.000123); pred/obs 1.46 | 0.000122 (fleet rate 0.000123); pred/obs 1.43 | 0.000123 (fleet rate 0.000123); pred/obs 1.34 | 0.000122 (fleet rate 0.000123); pred/obs 1.42 |
| Driver reinstall | 0.000156 (fleet rate 0.000156); pred/obs 1.95 | 0.000156 (fleet rate 0.000156); pred/obs 1.96 | 0.000156 (fleet rate 0.000156); pred/obs 1.81 | 0.000156 (fleet rate 0.000156); pred/obs 1.80 | 0.000156 (fleet rate 0.000156); pred/obs 1.66 | 0.000156 (fleet rate 0.000156); pred/obs 1.80 |
| Wi-Fi | 0.000049 (fleet rate 0.000049); pred/obs 2.99 | 0.000050 (fleet rate 0.000049); pred/obs 4.14 | 0.000049 (fleet rate 0.000049); pred/obs 2.66 | 0.000049 (fleet rate 0.000049); pred/obs 3.12 | 0.000049 (fleet rate 0.000049); pred/obs 2.54 | 0.000049 (fleet rate 0.000049); pred/obs 2.64 |
| Battery / charger | 0.000017 (fleet rate 0.000017); pred/obs 0.78 | 0.000017 (fleet rate 0.000017); pred/obs 1.19 | 0.000017 (fleet rate 0.000017); pred/obs 1.62 | 0.000017 (fleet rate 0.000017); pred/obs 1.72 | 0.000017 (fleet rate 0.000017); pred/obs 1.29 | 0.000017 (fleet rate 0.000017); pred/obs 1.58 |

### Top 20 inputs of A3r (XGBoost gain)

| rank | input | plain meaning | mean gain share over the 8 issues | issue where largest |
|---|---|---|---|---|
| 1 | ev__ev_disk_capacity_mean | disk-capacity events (D3 events): average over the 43 days | 2.56% | Disk space / storage (4.7%) |
| 2 | nw_perfevent__pe_diskcap_ndays | performance events: disk-capacity events, number of days with a reading | 1.63% | Disk space / storage (1.6%) |
| 3 | se__evid_219_mean | Windows system event 219 (system events): average over the 43 days | 1.52% | Slow / unresponsive (4.1%) |
| 4 | core__disk_pct_max | disk space used: highest value | 1.35% | Disk space / storage (3.6%) |
| 5 | nw_battery__bat_health_pct_ndays | battery: battery health (% of design capacity), number of days with a reading | 1.32% | Battery / charger (2.3%) |
| 6 | se__evid_7026_max | Windows system event 7026 (system events): highest value | 1.14% | Driver reinstall (2.1%) |
| 7 | nw_hygiene__hyg_disk_errors_last | disk-health checks: disk errors in the hygiene check, latest value | 1.14% | Slow / unresponsive (1.9%) |
| 8 | pf_has_battery_reading | the PC reports a battery (1) or not (0) | 1.12% | Wi-Fi (5.2%) |
| 9 | pf_role__Standard | device role is Standard | 1.01% | Slow / unresponsive (2.3%) |
| 10 | pf_store_pc | store PC (1) or not (0) | 0.97% | Driver reinstall (2.2%) |
| 11 | se__evid_219_max | Windows system event 219 (system events): highest value | 0.91% | Driver reinstall (3.3%) |
| 12 | se__evid_7026_mean | Windows system event 7026 (system events): average over the 43 days | 0.83% | Driver reinstall (2.5%) |
| 13 | pf_ram_gb | memory (RAM) size in GB | 0.80% | Crash / blue screen / restart (1.8%) |
| 14 | nw_perfevent__pe_netlat_max | performance events: network-latency events, highest value | 0.77% | Battery / charger (1.4%) |
| 15 | nw_appperf__app_cpu_rows_max | application performance: applications measured for CPU, highest value | 0.75% | Slow / unresponsive (2.0%) |
| 16 | nw_dhcp__dh_interfaces_last | DHCP: DHCP interfaces, latest value | 0.75% | Battery / charger (0.7%) |
| 17 | nw_hygiene__hyg_disk_errors_mean | disk-health checks: disk errors in the hygiene check, average over the 43 days | 0.71% | Wi-Fi (1.4%) |
| 18 | core__event_netlat_std | network-latency events: day-to-day spread | 0.71% | Driver reinstall (1.4%) |
| 19 | nw_gpu__gpus_last | graphics (GPU): number of GPUs, latest value | 0.70% | Crash / blue screen / restart (0.7%) |
| 20 | nw_topproc__metric_sum_last | top processes: total top-process load, latest value | 0.69% | Crash / blue screen / restart (1.6%) |

Top 3 inputs of each issue:

| issue | rank | input | plain meaning | gain share in the issue |
|---|---|---|---|---|
| Battery / charger | 1 | nw_battery__bat_health_pct_ndays | battery: battery health (% of design capacity), number of days with a reading | 2.3% |
| Battery / charger | 2 | pf_chassis__Notebook | PC type (chassis) is Notebook | 1.6% |
| Battery / charger | 3 | nw_battery__bat_health_pct_mean | battery: battery health (% of design capacity), average over the 43 days | 1.4% |
| Boot / power | 1 | pf_store_pc | store PC (1) or not (0) | 2.1% |
| Boot / power | 2 | nw_appperf__app_cpu_max_max | application performance: highest application CPU use, highest value | 1.3% |
| Boot / power | 3 | nw_appperf__app_cpu_rows_last | application performance: applications measured for CPU, latest value | 1.1% |
| Crash / blue screen / restart | 1 | pf_ram_gb | memory (RAM) size in GB | 1.8% |
| Crash / blue screen / restart | 2 | nw_topproc__metric_sum_last | top processes: total top-process load, latest value | 1.6% |
| Crash / blue screen / restart | 3 | se__evid_219_mean | Windows system event 219 (system events): average over the 43 days | 1.3% |
| Disk space / storage | 1 | ev__ev_disk_capacity_mean | disk-capacity events (D3 events): average over the 43 days | 4.7% |
| Disk space / storage | 2 | core__disk_pct_max | disk space used: highest value | 3.6% |
| Disk space / storage | 3 | nw_perfevent__pe_diskcap_ndays | performance events: disk-capacity events, number of days with a reading | 1.6% |
| Driver reinstall | 1 | se__evid_219_max | Windows system event 219 (system events): highest value | 3.3% |
| Driver reinstall | 2 | se__evid_219_mean | Windows system event 219 (system events): average over the 43 days | 3.3% |
| Driver reinstall | 3 | se__evid_7026_mean | Windows system event 7026 (system events): average over the 43 days | 2.5% |
| Freezing / hanging | 1 | nw_netadapter__man_intel_max | network adapters: network adapters made by intel, highest value | 0.9% |
| Freezing / hanging | 2 | nw_hygiene__hyg_disk_errors_last | disk-health checks: disk errors in the hygiene check, latest value | 0.8% |
| Freezing / hanging | 3 | core__perf_score_max | performance score: highest value | 0.8% |
| Slow / unresponsive | 1 | se__evid_219_mean | Windows system event 219 (system events): average over the 43 days | 4.1% |
| Slow / unresponsive | 2 | pf_role__Standard | device role is Standard | 2.3% |
| Slow / unresponsive | 3 | nw_appperf__app_cpu_rows_max | application performance: applications measured for CPU, highest value | 2.0% |
| Wi-Fi | 1 | pf_has_battery_reading | the PC reports a battery (1) or not (0) | 5.2% |
| Wi-Fi | 2 | nw_hygiene__hyg_disk_errors_last | disk-health checks: disk errors in the hygiene check, latest value | 1.7% |
| Wi-Fi | 3 | nw_hygiene__hyg_disk_errors_mean | disk-health checks: disk errors in the hygiene check, average over the 43 days | 1.4% |

### Top 20 inputs of A4 (XGBoost gain)

| rank | input | plain meaning | mean gain share over the 8 issues | issue where largest |
|---|---|---|---|---|
| 1 | ev__ev_disk_capacity_mean | disk-capacity events (D3 events): average over the 43 days | 5.02% | Disk space / storage (5.0%) |
| 2 | pr_drivers__r19 | the driver ranked 19 in how common it is on PCs is installed | 4.59% | Driver reinstall (8.9%) |
| 3 | pr_apps__r71 | the application ranked 71 in how common it is on PCs is installed | 2.85% | Slow / unresponsive (2.9%) |
| 4 | nw_perfevent__pe_diskcap_ndays | performance events: disk-capacity events, number of days with a reading | 1.77% | Disk space / storage (1.8%) |
| 5 | pr_drivers__r42 | the driver ranked 42 in how common it is on PCs is installed | 1.63% | Driver reinstall (1.6%) |
| 6 | pr_drivers__r28 | the driver ranked 28 in how common it is on PCs is installed | 1.52% | Crash / blue screen / restart (3.0%) |
| 7 | pr_drivers__r15 | the driver ranked 15 in how common it is on PCs is installed | 1.32% | Slow / unresponsive (5.2%) |
| 8 | nw_gpu__gpus_mean | graphics (GPU): number of GPUs, average over the 43 days | 1.31% | Crash / blue screen / restart (1.3%) |
| 9 | pf_has_battery_reading | the PC reports a battery (1) or not (0) | 1.29% | Wi-Fi (4.9%) |
| 10 | core__disk_pct_max | disk space used: highest value | 1.28% | Disk space / storage (3.7%) |
| 11 | pf_store_pc | store PC (1) or not (0) | 1.13% | Boot / power (2.2%) |
| 12 | nw_hygiene__hyg_disk_errors_last | disk-health checks: disk errors in the hygiene check, latest value | 1.09% | Wi-Fi (2.0%) |
| 13 | pr_apps__r55 | the application ranked 55 in how common it is on PCs is installed | 1.05% | Driver reinstall (1.1%) |
| 14 | se__evid_219_mean | Windows system event 219 (system events): average over the 43 days | 1.01% | Slow / unresponsive (2.2%) |
| 15 | pr_apps__r95 | the application ranked 95 in how common it is on PCs is installed | 0.91% | Crash / blue screen / restart (0.9%) |
| 16 | nw_hygiene__hyg_bad_block_pct_ndays | disk-health checks: bad-block share of the disk, number of days with a reading | 0.91% | Driver reinstall (2.4%) |
| 17 | pr_drivers__r18 | the driver ranked 18 in how common it is on PCs is installed | 0.89% | Driver reinstall (3.6%) |
| 18 | se__evid_219_last | Windows system event 219 (system events): latest value | 0.83% | Battery / charger (1.0%) |
| 19 | se__evid_219_max | Windows system event 219 (system events): highest value | 0.76% | Driver reinstall (1.8%) |
| 20 | nw_hygiene__hyg_disk_errors_mean | disk-health checks: disk errors in the hygiene check, average over the 43 days | 0.72% | Wi-Fi (1.4%) |

Top 3 inputs of each issue:

| issue | rank | input | plain meaning | gain share in the issue |
|---|---|---|---|---|
| Battery / charger | 1 | pr_drivers__r35 | the driver ranked 35 in how common it is on PCs is installed | 1.9% |
| Battery / charger | 2 | se__evid_19_mean | Windows system event 19 (system events): average over the 43 days | 1.7% |
| Battery / charger | 3 | pf_chassis__Notebook | PC type (chassis) is Notebook | 1.5% |
| Boot / power | 1 | pr_drivers__r28 | the driver ranked 28 in how common it is on PCs is installed | 2.3% |
| Boot / power | 2 | pf_store_pc | store PC (1) or not (0) | 2.2% |
| Boot / power | 3 | pr_apps__r93 | the application ranked 93 in how common it is on PCs is installed | 1.1% |
| Crash / blue screen / restart | 1 | pr_drivers__r28 | the driver ranked 28 in how common it is on PCs is installed | 3.0% |
| Crash / blue screen / restart | 2 | nw_topproc__metric_sum_last | top processes: total top-process load, latest value | 1.6% |
| Crash / blue screen / restart | 3 | pf_ram_gb | memory (RAM) size in GB | 1.3% |
| Disk space / storage | 1 | ev__ev_disk_capacity_mean | disk-capacity events (D3 events): average over the 43 days | 5.0% |
| Disk space / storage | 2 | core__disk_pct_max | disk space used: highest value | 3.7% |
| Disk space / storage | 3 | nw_perfevent__pe_diskcap_ndays | performance events: disk-capacity events, number of days with a reading | 1.8% |
| Driver reinstall | 1 | pr_drivers__r19 | the driver ranked 19 in how common it is on PCs is installed | 8.9% |
| Driver reinstall | 2 | pr_drivers__r18 | the driver ranked 18 in how common it is on PCs is installed | 3.6% |
| Driver reinstall | 3 | nw_hygiene__hyg_bad_block_pct_ndays | disk-health checks: bad-block share of the disk, number of days with a reading | 2.4% |
| Freezing / hanging | 1 | nw_hygiene__hyg_disk_errors_last | disk-health checks: disk errors in the hygiene check, latest value | 0.9% |
| Freezing / hanging | 2 | pr_apps__r61 | the application ranked 61 in how common it is on PCs is installed | 0.9% |
| Freezing / hanging | 3 | pr_drivers__r15 | the driver ranked 15 in how common it is on PCs is installed | 0.9% |
| Slow / unresponsive | 1 | pr_drivers__r15 | the driver ranked 15 in how common it is on PCs is installed | 5.2% |
| Slow / unresponsive | 2 | pr_apps__r71 | the application ranked 71 in how common it is on PCs is installed | 2.9% |
| Slow / unresponsive | 3 | se__evid_219_mean | Windows system event 219 (system events): average over the 43 days | 2.2% |
| Wi-Fi | 1 | pf_has_battery_reading | the PC reports a battery (1) or not (0) | 4.9% |
| Wi-Fi | 2 | nw_hygiene__hyg_disk_errors_last | disk-health checks: disk errors in the hygiene check, latest value | 2.0% |
| Wi-Fi | 3 | pr_apps__r58 | the application ranked 58 in how common it is on PCs is installed | 1.6% |

### Quick check: other algorithms at library defaults

| input set | algorithm (library default) | top-3 tickets | XGBoost top-3 | difference | relative | top-1 tickets | XGBoost top-1 | top-3 hours | XGBoost top-3 hours | more than 2% better | fit seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A3r | logistic regression | 1,102 | 1,162 | -60 | -5.2% | 693 | 792 | 78,743 | 88,215 | no | 404 |
| A3r | random forest | 1,072 | 1,162 | -90 | -7.7% | 709 | 792 | 70,196 | 88,215 | no | 234 |
| A4 | logistic regression | 1,098 | 1,168 | -70 | -6.0% | 658 | 781 | 76,254 | 87,718 | no | 518 |
| A4 | random forest | 1,065 | 1,168 | -103 | -8.8% | 724 | 781 | 65,770 | 87,718 | no | 270 |
