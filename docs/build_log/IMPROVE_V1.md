# IMPROVE_V1: why we miss tickets, and what would catch more (step 22)

Contest `improve_v1`. Package `src/ew/improve_v1`, results `results/improve_v1/`, tables `reports/improve_v1/`, log `results/_runs/logs/improve_v1.log`. Company data only; no PC names, serial numbers, user names, ticket numbers or ticket text are in this file or in the tables.

## How the round was run

- No git. No test weeks (W37-W41) and no live weeks (W42-W43) were scored; no freeze, no score-locked. No new data pulls. Nothing dated after 6 Sep 2026 was read. New files and a new contest only; rows of earlier contests were not edited.
- One heavy process at a time. No tests, gates or `make audit` were run. Free disk stayed above 31 GB (floor 22 GB).
- Setup: frame_v3b rows; training W22-W31, validation W32-W36 (1,798 tickets, 1,359 of them with a frame row = "scorable"); weekly Saturday fleet list; 7-day label window; isotonic calibration on W28-W31; hours = resolved minus opened, no cap; intervals = 1,000 resamples of PCs, paired against BASE.
- BASE = direct A4 (the step-16 XGBoost, 924 inputs, 71,631 training rows, 20 healthy rows per case), weekly list. It was refitted from scratch with the same seed and gives the registered scores exactly. Fix recommender = the step-21 learned ranker.
- Every setting that was chosen was chosen on the training weeks only (5-fold by week); the validation weeks were scored once per variant.
- The registry: `results/runs/index.parquet` was rebuilt from `index.csv` (82 rows then, 125 now; the step-21 `compare_v1_*` rows and the `improve_v1_*` rows are visible). Backup of the old file kept outside the project until this round ended.
- Logged compute time: 01:06 to 04:12 on 1 Nov 2026 (3 h 6 min), plus the time to write and test the code.

## Noise floor (read every difference with this)

The same BASE setup refitted with two other seeds moves the top 3 by -10 and +7 tickets, the catch at 1% by +5 and +17, and the catch at 5% by +18 and +21 (one of the two intervals just excludes 0). Differences of that size are not evidence. Of ~40 variants and 5 measures each, a few intervals will exclude 0 by chance.

## Item 1: the registry

`index.parquet` rebuilt from `index.csv`: the 17 `compare_v1` rows and the `improve_v1` rows are now visible (125 rows; parquet and CSV agree).

## Item 2: the step-21 learned ranker without the PageRank score

The ranker (LightGBM LambdaRank on B1 / B2 / B3 / PageRank features) refitted with the PageRank share and rank dropped (kept: B1 share and rank, B2 share and rank, B3 own-last flag, number of B3 flags, issue). Given the ticket's true issue:

| target | measure | built choice | B3 | PageRank alone | ranker with PageRank | ranker without PageRank |
|---|---|---|---|---|---|---|
| fix type (970 tickets) | hit@1 | 0.235 | 0.326 | 0.303 | 0.345 | 0.344 |
| fix type | hit@3 | 0.444 | 0.507 | 0.516 | 0.540 | 0.508 |
| team (1,305 tickets) | hit@1 | 0.250 | 0.533 | 0.523 | 0.559 | 0.539 |
| team | hit@3 | 0.537 | 0.716 | 0.725 | 0.753 | 0.711 |

With PageRank minus without (paired): fix-type hit@1 +0.001 [-0.014, +0.017], hit@3 +0.032 [+0.011, +0.052]; team hit@1 +0.020 [+0.003, +0.037], hit@3 +0.042 [+0.026, +0.057].
Training-week cv top-3 (tickets with a label): fix type 1,757 with, 1,691 without (of 3,606); team 3,289 with, 3,176 without (of 4,617).

End to end (the model names the right fix type / team inside its top 3 of issues and of fixes), direct architecture, right issue and right fix in the top 3, with PageRank minus without: fix type +20 tickets [+5, +35] (+3,365 hours), team +29 tickets [+14, +44]; mixed architecture: fix type +27 [+11, +44], team +26 [+11, +41]. So PageRank, which alone is about the same as B3, adds a small, real amount as a ranker input (about 3 to 4 points of hit@3), mostly at hit@3, not hit@1 for fix types.

## Part 1: why tickets are missed (validation W32-W36, BASE, weekly 5% list)

Groups are exclusive and were assigned in this order. "Caught at 5%" means the PC was on the 5% list in the ticket's week and the list named an issue of the ticket.

| group | tickets | share | hours | share of hours |
|---|---|---|---|---|
| caught at 5% (right issue named) | 423 | 23.5% | 13,318 | 10.1% |
| on the 5% list, but another issue named | 216 | 12.0% | 12,132 | 9.2% |
| a: fewer than 7 days of readings (no frame row) | 439 | 24.4% | 23,192 | 17.7% |
| b: new PC (first seen under 43 days) | 37 | 2.1% | 2,320 | 1.8% |
| c: not a device fault (user guidance, access / account, no fault) | 98 | 5.5% | 5,176 | 3.9% |
| d: repeat of the same issue within 14 days | 8 | 0.4% | 263 | 0.2% |
| e: nothing unusual in the readings | 450 | 25.0% | 60,964 | 46.4% |
| f1: unusual, rank 5-10% | 47 | 2.6% | 3,097 | 2.4% |
| f2: unusual, rank 10-20% | 43 | 2.4% | 2,419 | 1.8% |
| f3: unusual, rank 20% or lower | 37 | 2.1% | 8,492 | 6.5% |
| all validation tickets | 1,798 | 100% | 131,374 | 100% |

- Group a: of the 439, only 50 (3,323 h) belong to a PC that has 7 or more days of readings at some other Saturday of W22-W36 (a gap in its readings that week); 389 (19,869 h) never have 7 days of readings at any Saturday (or are not in the readings at all). This is a coverage problem, not a model problem.
- Group c (not a device fault) by resolution class: 213 user guidance / no fault and 66 access / account fixes; by fix type: access / licence / browser requests, how-to chat confirmations, password and login steps, caller-closed (no fault), account locks, recovery keys, surveys (`part1_not_a_device_fault_types.csv`).
- Group f is the 'something unusual' set: 268 tickets (with the 8 repeats of group d these are the 276 "reachable" ones). By the rank of the PC's strongest unusual score among that Saturday's scorable PCs (the 235 with a rank): top 0.25%: 19 tickets (13 caught at 5%); 0.25-1%: 26 (19); 1-5%: 63 (35); 5-10%: 47 (0); 10-20%: 43 (0); 20-50%: 25 (0); 50-100%: 12 (0). Inside the budget 67 of 108 are caught; the 127 outside it are the f1-f3 rows above, so a bigger list is the only way to get them and each extra percent of PCs buys little (S9).
- The 5% fleet list only ever names Slow, Disk and Driver. The five other issues (Freezing, Crash, Boot, Wi-Fi, Battery: 550 of 1,798 tickets) are never caught at 0.25%, 1% or 5%, although the top-3 (which ignores the budget) names them for 75 of 101 Freezing, 50 of 75 Crash, 37 of 77 Boot, 11 of 57 Wi-Fi and 12 of 21 Battery tickets.

By issue (all validation tickets; reachable = groups d + f = something unusual in the readings or a repeat):

| issue | tickets | caught 5% | caught 1% | a: <7 days | b: new PC | c: not a fault | d: repeat | e: nothing unusual | f: unusual | reachable | caught 5% of reachable |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow | 799 | 282 | 124 | 162 | 29 | 126 | 22 | 354 | 106 | 128 | 43% |
| Freezing | 154 | 0 | 0 | 53 | 3 | 12 | 1 | 74 | 11 | 12 | 0% |
| Crash | 108 | 0 | 0 | 33 | 6 | 9 | 1 | 47 | 12 | 13 | 0% |
| Boot | 158 | 0 | 0 | 81 | 1 | 15 | 2 | 41 | 18 | 20 | 0% |
| Disk | 198 | 89 | 79 | 32 | 5 | 5 | 14 | 123 | 19 | 33 | 73% |
| Driver | 251 | 52 | 37 | 26 | 10 | 63 | 0 | 97 | 55 | 55 | 29% |
| Wi-Fi | 95 | 0 | 0 | 38 | 5 | 20 | 1 | 21 | 10 | 11 | 0% |
| Battery | 35 | 0 | 0 | 14 | 1 | 3 | 0 | 13 | 4 | 4 | 0% |

Ceiling (what could be reached from the readings), and what BASE catches of it:

| set | tickets | hours | caught 0.25% | caught 1% | caught 5% (tickets) | caught 5% (hours share) |
|---|---|---|---|---|---|---|
| all tickets | 1,798 | 131,374 | 123 (6.8%) | 240 (13.3%) | 423 (23.5%) | 10.1% |
| scorable (a frame row) | 1,359 | 108,181 | 123 (9.1%) | 240 (17.7%) | 423 (31.1%) | 12.3% |
| reachable from the readings (d + f) | 276 | 23,268 | 29 (10.5%) | 51 (18.5%) | 95 (34.4%) | 25.4% |
| not reachable (a, b, c, e) | 1,522 | 108,106 | 94 (6.2%) | 189 (12.4%) | 328 (21.6%) | 6.9% |

The ceiling is soft: 328 tickets in the "not reachable" groups are still caught at 5%, so the readings carry some signal below what the unusual-reading rule sees. Still, 1,522 of 1,798 tickets (85%) and 82% of the hours are in groups where the readings show nothing the rule can use, or no readings at all. Hours are dominated by a few long tickets (S8), which is why group e holds 46% of the hours with 25% of the tickets.

## Part 2: learning curve, windows, extra weeks, refit

Learning curve: BASE refitted on the last 2, 4, 6, 8 and all 10 training weeks (calibration and list rule unchanged). Validation, difference to BASE with paired 95% interval:

| training weeks | rows | top-3 | top-1 | catch 0.25% | catch 1% | catch 5% |
|---|---|---|---|---|---|---|
| last 2 (W30-31) | 13,335 | 1,111 (-47 [-72, -25]) | 746 (-40) | 77 (-46) | 200 (-40) | 328 (-95 [-128, -61]) |
| last 4 | 27,342 | 1,122 (-36 [-58, -16]) | 756 (-30) | 113 (-10) | 205 (-35) | 388 (-35 [-63, -8]) |
| last 6 | 40,173 | 1,152 (-6) | 781 (-5) | 114 (-9) | 255 (+15) | 409 (-14) |
| last 8 | 59,430 | 1,147 (-11) | 783 (-3) | 120 (-3) | 258 (+18) | 416 (-7) |
| all 10 (BASE) | 71,631 | 1,158 | 786 | 123 | 240 | 423 |

Is it still rising? Steeply up to 6 weeks, then flat: from 6 to 10 weeks the top 3 moves by +6 and the 5% catch by +14, both inside the seed noise. The curve does not show a model that is starved of weeks. (The training-week cv in the table is not comparable across rows because fewer weeks are scored with fewer folds.)

First Saturday with a full window (readings start 13 Apr 2026, first reading table day):

| input window | first Saturday with a full window | first training week | extra training weeks before W22 |
|---|---|---|---|
| 43 days (BASE) | 30 May | W22 | 0 |
| 28 days | 16 May | W20 | 2 |
| 14 days | 2 May | W18 | 4 |

Window comparison on the same weeks (W22-W31 rows, same cases and healthy rows, only the reading window changes) and with the extra weeks:

| arm | training rows | top-3 | top-1 | catch 0.25% | catch 1% | catch 5% |
|---|---|---|---|---|---|---|
| 43 days (BASE) | 71,631 | 1,158 | 786 | 123 | 240 | 423 |
| 28 days, same weeks | 71,631 | 1,144 (-14 [-33, +4]) | 775 (-11) | 124 (+1) | 256 (+16) | 400 (-23 [-51, +2]) |
| 14 days, same weeks | 71,631 | 1,157 (-1) | 776 (-10) | 123 (+0) | 251 (+11) | 407 (-16) |
| 28 days + 2 extra weeks (W20-W31) | 81,333 | 1,154 (-4) | 796 (+10) | 134 (+11) | 265 (+25 [+4, +45]) | 422 (-1) |
| 14 days + 4 extra weeks (W18-W31) | 91,266 | 1,158 (+0) | 786 (+0) | 140 (+17) | 269 (+29 [+8, +51]) | 426 (+3) |

Best shorter window by training-week cv top-3: 14 days on the same weeks (2,980 against BASE 2,959, 28 days 2,977); with extra weeks the cv is 2,940 (14) and 2,950 (28), but those folds contain different weeks and are not comparable. The 14-day window with the 4 extra weeks has the one 1% result whose interval excludes 0 (+29 [+8, +51]); the top 3 and the 5% catch do not move. Per issue the gain is a reshuffle (Slow 1% +17, Slow 5% -29, Driver 5% +28), so I read it as noise plus a small real effect at most; it is flagged in Part 5, not adopted.

Simulated final refit (train W22-W33 with calibration on W30-W33, against W22-W31 with calibration on W28-W31, both scored on W34-W36 only; paired on those weeks):

| measure | W22-W31 fit (BASE) | W22-W33 fit | difference |
|---|---|---|---|
| top-3 | 660 | 662 | +2 [-15, +17] |
| top-1 | | | -33 [-57, -7] |
| catch 0.25% | | | -18 [-33, -2] |
| catch 1% | 165 | 152 | -13 [-30, +5] |
| catch 5% | 269 | 238 | -31 [-54, -8] |

Two more training weeks did not help on W34-W36 and the 5% catch was worse, with an interval that excludes 0 (the same seed noise applies, but the direction is not the one a refit is supposed to give).

## Part 2b: the study questions

S1. The gap between the end of the reading window and the alert day. Quoted from `docs/build_log/ISSUE_B2.md` (gap 1 against gap 3, best setting of each arm): "Gap 3 against gap 1: the arms lose a little with the window ending three days before the alert day: A3 1,156 to 1,136, A4 1,160 to 1,151, A3 without NEW 1,149 to 1,145, A1 1,125 to 1,122, A2 989 to 981 tickets named in the top 3 (on the 1,352 tickets scorable at both gaps A3 1,149 against 1,136, A4 1,154 against 1,151). The gap comparison has no intervals." BASE is gap 1 (the window ends the day before the Saturday). Not rerun: a smaller gap (0 days) is not possible with data that is read on the alert day.

S2. Calibration (validation, per-issue ratio of mean predicted to observed rate; 1.0 = right):

| calibration | Slow | Freezing | Crash | Boot | Disk | Driver | Wi-Fi | Battery |
|---|---|---|---|---|---|---|---|---|
| isotonic W28-W31 (BASE) | 1.44 | 1.11 | 1.48 | 1.57 | 1.30 | 4.13 | 1.08 | 1.38 |
| isotonic W26-W31 | 1.54 | 0.97 | 1.36 | 1.68 | 1.33 | 1.50 | 1.26 | 1.22 |
| Platt W28-W31 | 1.56 | 1.86 | 2.45 | 2.76 | 2.03 | 1.91 | 1.72 | 8.74 |
| Platt W26-W31 | 1.66 | 1.89 | 2.36 | 2.57 | 2.05 | 1.64 | 2.68 | 8.36 |
| none (raw score) | 640 | 2,759 | 2,790 | 2,907 | 1,348 | 1,165 | 2,645 | 3,464 |

Expected calibration error per issue is in `s2_calibration_error.csv` (ECE of the BASE calibration is 2e-4 for Slow and 4.9e-4 for Driver, the worst). Tickets caught:

| calibration | top-3 | top-1 | catch 0.25% | catch 1% | catch 5% |
|---|---|---|---|---|---|
| isotonic W28-W31 (BASE) | 1,158 | 786 | 123 | 240 | 423 |
| isotonic W26-W31 | 1,150 (-8) | 798 (+12) | 129 (+6) | 256 (+16 [-2, +34]) | 438 (+15 [-3, +33]) |
| Platt W28-W31 | 1,154 (-4) | 775 (-11) | 115 (-8) | 228 (-12) | 417 (-6) |
| Platt W26-W31 | 1,159 (+1) | 783 (-3) | 121 (-2) | 230 (-10) | 418 (-5) |
| none | 1,115 (-43 [-64, -23]) | 672 (-114 [-154, -77]) | 105 (-18) | 218 (-22) | 369 (-54 [-81, -26]) |

Change: nothing. Isotonic is clearly better than no calibration (-54 at 5% without it) and than Platt, and W26-W31 is inside the noise. The Driver over-prediction in W32-W36 (4.1x with W28-W31, 1.5x with W26-W31) is the one visible calibration problem. Because the list ranks PCs by the highest calibrated probability across issues, an over-calibrated issue pushes its PCs ahead of the others; W26-W31 reduces that but its catch gain is inside the noise.

S3. Healthy rows per case in training: current 20 (validation uses 50). Half (10): top-3 1,149 (-9), 1% 254 (+14), 5% 429 (+6), 163 s. Double (40): top-3 1,162 (+4), 1% 259 (+19 [+1, +38]), 5% 428 (+5), 566 s. No monotone gain; keep 20.

S4. Summary groups dropped (the nine summaries of each reading column in CORE / EVENTS / NEW, by group):

| dropped group | inputs left | top-3 | top-1 | catch 1% | catch 5% | cv top-3 |
|---|---|---|---|---|---|---|
| level (average, lowest, highest, spread) | 681 | 1,163 (+5) | 795 (+9) | 249 (+9) | 447 (+24 [+2, +48]) | 2,974 |
| shape (first, last, change, trend) | 697 | 1,168 (+10) | 781 (-5) | 253 (+13) | 446 (+23 [+4, +44]) | 2,958 |
| build-up of bad days (cusum) | 911 | 1,157 (-1) | 771 (-15) | 259 (+19 [+3, +33]) | 421 (-2) | 2,951 |
| days with a value | 893 | 1,142 (-16 [-30, -2]) | 793 (+7) | 255 (+15) | 427 (+4) | 2,955 |

Dropping a quarter of the inputs (the level group or the shape group) loses nothing at the top 3 and the 5% catch is +23 to +24: the same size as the seed shift (+21). The model is not helped by those 243 inputs; fewer inputs are cheaper (fit 180 s against 297 s) and a safe simplification, not a gain.

S5. History look-backs 30 / 90 / 180 days instead of 7 / 28 / 90: top-3 1,160 (+2 [-2, +6]), 1% 252 (+12 [+4, +21]), 5% 426 (+3). Nothing for the top 3 and 5%; the 1% interval excludes 0 but it is a +12 against a seed range of +5 to +17.

S6. Input rules (empty-share cut): 70% instead of 90% keeps 912 of 924 inputs: top-3 1,159 (+1), 1% 255 (+15 [+1, +31]), 5% 421 (-2). 98% adds 37 more inputs (961): top-3 1,158 (+0), 1% 260 (+20 [+7, +33]), 0.25% 115 (-8 [-16, -1]), 5% 426 (+3). No change at the top 3; keep 90%.

S7. Fix-type label from other text representations (same tickets, same 50 types, Ward linkage; note text read in memory only):

| representation | held-out AMI with the 11 resolution classes | purity | AMI with current types | types with 20+ training tickets | B3 hit@1 / hit@3 | PageRank hit@1 / hit@3 |
|---|---|---|---|---|---|---|
| MiniLM (current) | 0.340 | 0.601 | 1.00 | 48 | 0.337 / 0.510 | 0.340 / 0.523 |
| mpnet (all-mpnet-base-v2) | 0.352 | 0.606 | 0.72 | 49 | 0.340 / 0.516 | 0.344 / 0.521 |
| TF-IDF + SVD (384) | 0.372 | 0.614 | 0.56 | 48 | 0.348 / 0.586 | 0.352 / 0.619 |

(1,278 validation tickets with a fix type.) The hit@3 of TF-IDF is higher, but that is partly the label: its largest type holds 10.2% of tickets (current 5.9%), so a top-3 of 3 types covers more and the numbers are not like for like. Its agreement with the 11 hand-built resolution classes is higher too (AMI +0.03), which is the fairer sign. mpnet is the same as MiniLM within noise. "G1" in the brief is approximated by the step-21 PageRank. Change: none yet; if the fix-type label is rebuilt, TF-IDF is the one worth a second look with a cap on the largest type.

S8. Hours: median 1.4 h per scorable ticket, mean 82 h; the top 1% of tickets (18) hold 16.5% of all hours and the top 10% hold 69%. 8.4% of hours are tickets open over 30 days (Freezing 25%). Capping hours at 30 days per ticket: top-3 hours 79,759 (81.3% of the capped total), catch 1% 4,240 h (4.3%), catch 5% 13,048 h (13.3%); the capped total is 98,138 h against 108,181 h uncapped. The per-variant hours in the tables are uncapped as asked; the cap was applied to BASE only. The hours of Driver are 97% in the top 10% of tickets and Battery's top 1% is 38%. Medians of the caught tickets are shorter (0.7 h at 5%) than all tickets (1.4 h): the model catches the quick-to-solve tickets and misses the long ones. Hours are reported without a cap as asked.

S9. Budget curve of the weekly fleet list (share of PCs flagged, tickets caught, hours, days of warning): 0.1%: 58; 0.25%: 123; 0.5%: 178; 1%: 240; 2%: 337; 3%: 363; 5%: 423; 7.5%: 501; 10%: 542. Tickets per percent of PCs: 580 at 0.1%, 240 at 1%, 85 at 5%, 54 at 10%. Hours: 606 at 0.1%, 4,240 at 1%, 13,318 at 5%, 19,063 at 10%. Median warning 3.8 to 4.0 days at every budget. The curve flattens after 2%: from 2% to 5% the list grows 2.5 times for +86 tickets. Full table in `s9_budget_curve.csv`.

## Part 3: the levers

Each lever alone against BASE, then the best together. The tables are generated (variants_tables below): tickets in the top 3 and top 1 with hours, catch at 0.25 / 1 / 5%, days of warning, paired intervals, fit time. Levers that were not run or only partly:

- L1 (fleet context inputs): run, three sets (all, model + country, cohort).
- L2 (train for the top of the list): positive weight x2 / x5 / x10 and the pairwise ranking objective.
- L3 (per-issue budgets): list rule only, no refit; budgets set from training yields.
- L4 (all PC-weeks): NOT RUN. Estimate 2,869,303 rows, 21.2 GB as float64, ~55 GB at peak, over the 16 GB limit (`l4_memory_estimate.json`). S3's 40-per-case run is the nearest thing that fit in memory.
- L5 (recency weights): half-life 4 and 8 weeks.
- L6 (14-day label): NOT RUN. It needs a custom scoring world (each ticket appears in two Saturday windows); left as a separate question.
- L7 (sequence score stacked): the step-21 stored scores of the TCN, stacked into BASE with both losses; not refitted here.

L3, per-issue budgets (the list gets a budget per issue, set from training yields; the other 5 issues get ~0 because they never pay):

| total budget | unique PCs flagged | tickets caught | fleet list | difference | hours | fleet-list hours |
|---|---|---|---|---|---|---|
| 0.25% | 0.24% | 118 | 123 | -5 [-18, +9] | 1,628 | 1,397 |
| 1% | 0.93% | 264 | 240 | +24 [+5, +45] | 6,246 | 4,240 |
| 5% | 4.57% | 462 | 423 | +39 [+17, +61] | 14,009 | 13,318 |

At 1% the issue lists spend 70% of the budget on Slow, 22.5% on Disk, 5% on Driver, 2.5% on Freezing; Freezing still gets 0 tickets. The gain is real at 1% and 5% (intervals exclude 0) and is the lever with the largest 5% gain here (+39 against +21 for the best seed shift and +28 for the best model lever).

Choosing the best 2-3 together, on training weeks only: by cv top-3 the best setting of each lever was L2 x10 (2,982), L5 half-life 4 (2,975), S4 drop level (2,974), L1 all (2,968), S3 double (2,968); BASE is 2,959. Fits: top 2 (L2 x10 + L5 hl4), top 3 (+ S4 drop level), and the best two without L2 (L5 hl4 + S4 drop level). On validation: top 2 lost (top-3 -10, 1% -26 [-50, -2], 5% -38 [-66, -9]); top 3 lost (1% -25, 5% -50 [-80, -19]); the pair without L2 was +5 at the top 3, +9 at 1% and +28 at 5% [+2, +54], with 0.25% -10, which is a little more than the seed 2 shift (+21). The training-week cv gain of +33 to +37 did not transfer for the two that contain L2: that is the main finding of this part.

## Part 4: the silent-crash alert stream (reported apart from the tickets)

Label: unclean shutdown (Windows event 41) or an Orion system-crash event in S..S+6 (the step-20 label; 17.8% of PC-weeks). BASE setup, trained on the training rows for this label alone, calibrated on W28-W31, scored on W32-W35 (the W36 rows have 2 of 7 days). Weekly lists of the eligible PCs by the highest probability:

| list | weekly alerts | alerts with a failure | precision | base rate | lift | share of all failures | median days of warning |
|---|---|---|---|---|---|---|---|
| 0.25% | ~722 | 2,750 of 2,889 (4 weeks) | 95.2% | 18.0% | 5.3 | 1.4% | not measured |
| 1% | ~2,889 | 10,300 of 11,555 (4 weeks) | 89.1% [86.4, 91.7] | 18.0% | 5.0 | 5.2% | 0 |
| 5% | ~14,444 | 39,740 of 57,776 | 68.8% | 18.0% | 3.8 | 20.1% | not measured |

Of the 11,555 alerts at 1%, 27 (0.23%) also raised a ticket of the 8 issues in the same week (base rate 0.097%), and 398 were on the 8-issue 1% list. The stream is accurate but it flags PCs that are already crashing: the median warning is 0 days (measured on the 521 caught failures that have a timestamp), so it looks like a list of PCs that are already crashing, not a forecast; I did not check this against earlier crashes of the same PCs. It does not help the 8 issues (the same finding as link_v2).

## Part 5: recommendation

1. Final setup for step 22: BASE unchanged (direct A4, 43-day window, 20 healthy per case, isotonic W28-W31, weekly list). No model lever beat it by more than the seed noise on validation, and the combinations picked on training weeks alone either lost (the two with L2) or gained only at 5% by about a seed shift (the pair without L2).
2. Keep one list-rule change: per-issue budgets (L3). Gain +24 [+5, +45] at 1% and +39 [+17, +61] at 5% (about +10% of tickets caught at both), and +2,006 hours at 1% (the 5% hours interval includes 0). It is not a model change, costs nothing to fit, and does not change the top-3 ranking. Open point: its budgets come from the training yields, so it needs the same check on a later window; do not claim the gain on the test weeks until it is scored there.
3. Do not refit on W22-W36 before the test weeks expecting gain. The simulated refit with two more weeks gave no top-3 gain and a lower 5% catch (-31 [-54, -8]). If a refit is needed for freshness it should be treated as a risk and the calibration weeks kept at four.
4. Candidates worth one more look, not adopted: 14-day window with 4 extra weeks (1% +29 [+8, +51]; top-3 and 5% unchanged); dropping the level or shape summaries (about a third fewer inputs, same top-3, 5% +23 / +24); stacking the stored TCN scores (1% +24 / +26, 5% -1 / +9; they come from step 21 and cost 429 / 816 s to fit there, against 297 s for BASE). Each moves one measure by about as much as a different seed does.
5. What new data would help, from Part 1: (a) readings for PCs that have none: 389 tickets (22%, 19,869 h) are on PCs with no 7-day readings at any Saturday; (b) a source for the "nothing unusual" tickets (450 tickets, 46% of hours): the current readings do not see them; (c) issue-specific signals for Freezing, Crash, Boot, Wi-Fi and Battery (550 tickets, none caught at 5%), for example application-hang, boot-time and radio logs; (d) a longer history, so that a 14-day or 28-day window has its extra weeks and the learning curve (flat after about 6 weeks) can be rechecked with more distinct months. These are inferences from the tables, not tested.
6. Expected gain if only 1 and 2 are done: about +24 tickets at 1% and +39 at 5% on a base of 240 and 423, in the range of 10% more tickets caught, with the same alert count.

## What was not done

L4 (all PC-weeks; memory) and L6 (14-day label; needs a custom world) were not run. The "G1" model of S7 is approximated by the step-21 PageRank. Variance: variants were run with one seed; the seed shifts (above) are the best guide to how much a single fit moves.

## Files

Tables: `reports/improve_v1/` (variants_all.csv, variants_per_issue.csv, variants_tables.md, levers_per_issue.md, part1_*, part2_window_coverage.csv, s2_calibration_error.csv, s7_*, s8_*, s9_budget_curve.csv, l3_*, part4_*, graph_credit_*). Code: `src/ew/improve_v1/`. Plug-in: `src/ew/algos/classifier/improve.py` (`xgboost_improve`). Registry rows: `improve_v1_*` in `results/runs/index.parquet`. Experiment configs: `configs/experiments/improve_v1_*.yaml`.

## All variants against BASE (generated)


### Variants against BASE (validation W32-W36)

BASE = direct A4 (step-16 XGBoost), weekly Saturday list, isotonic calibration on W28-W31. Tickets are the validation tickets (1,359 scorable). In brackets: the difference to BASE with its paired 95% interval (1,000 resamples of PCs). The same setup refitted with another seed moves the catch at 5% by up to 18 tickets and the top 3 by 10 (see the noise rows): read differences of that size as noise.


## noise (same setup, other seeds)

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| BASE_refit_seed0 | 1,158 (+0 [+0, +0]) | 88,965 (+0) | 786 (+0 [+0, +0]) | 123 (+0 [+0, +0]) | 240 (+0 [+0, +0]) | 4,240 (+0) | 423 (+0 [+0, +0]) | 13,318 (+0) | 3.80 / 3.93 | 924 | 71,631 | 2,959 | 297 |
| BASE_refit_seed1 | 1,148 (-10 [-25, +6]) | 86,753 (-2,212) | 779 (-7 [-30, +16]) | 118 (-5 [-16, +6]) | 245 (+5 [-11, +21]) | 4,665 (+424) | 441 (+18 [-3, +38]) | 14,139 (+821) | 3.80 / 3.89 | 924 | 71,631 | 2,964 | 298 |
| BASE_refit_seed2 | 1,165 (+7 [-9, +23]) | 88,261 (-705) | 792 (+6 [-19, +32]) | 115 (-8 [-26, +9]) | 257 (+17 [-2, +35]) | 5,150 (+910) | 444 (+21 [+1, +42]) | 14,407 (+1,088) | 3.90 / 3.90 | 924 | 71,631 | 2,952 | 293 |


## learning curve (last weeks of training)

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| curve_last2_weeks | 1,111 (-47 [-72, -25]) | 84,691 (-4,274) | 746 (-40 [-72, -8]) | 77 (-46 [-75, -17]) | 200 (-40 [-66, -13]) | 3,001 (-1,240) | 328 (-95 [-128, -61]) | 8,274 (-5,044) | 3.81 / 3.87 | 924 | 13,335 | 361 | 32 |
| curve_last4_weeks | 1,122 (-36 [-58, -16]) | 83,525 (-5,440) | 756 (-30 [-61, -1]) | 113 (-10 [-32, +11]) | 205 (-35 [-62, -8]) | 6,182 (+1,942) | 388 (-35 [-63, -8]) | 12,866 (-452) | 3.88 / 3.91 | 924 | 27,342 | 1,111 | 53 |
| curve_last6_weeks | 1,152 (-6 [-26, +11]) | 85,918 (-3,047) | 781 (-5 [-35, +21]) | 114 (-9 [-25, +6]) | 255 (+15 [-5, +36]) | 6,730 (+2,490) | 409 (-14 [-39, +12]) | 14,364 (+1,046) | 3.87 / 3.90 | 924 | 40,173 | 1,644 | 105 |
| curve_last8_weeks | 1,147 (-11 [-27, +5]) | 85,475 (-3,490) | 783 (-3 [-29, +23]) | 120 (-3 [-21, +15]) | 258 (+18 [-3, +38]) | 5,770 (+1,530) | 416 (-7 [-31, +19]) | 13,709 (+391) | 3.87 / 3.91 | 924 | 59,430 | 2,463 | 194 |


## input windows and extra weeks

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| refit_W22_W33 | 662 (+2 [-15, +17]) | 37,400 (+1,310) | 426 (-33 [-57, -7]) | 66 (-18 [-33, -2]) | 152 (-13 [-30, +5]) | 3,181 (+158) | 238 (-31 [-54, -8]) | 8,753 (+660) | 3.79 / 3.86 |  |  |  | 491 |
| window14_extra_weeks | 1,158 (+0 [-19, +19]) | 89,933 (+968) | 786 (+0 [-31, +30]) | 140 (+17 [-3, +36]) | 269 (+29 [+8, +51]) | 6,345 (+2,105) | 426 (+3 [-25, +32]) | 12,743 (-576) | 3.86 / 3.87 | 924 | 91,266 | 2,940 | 367 |
| window14_same_weeks | 1,157 (-1 [-21, +21]) | 92,229 (+3,264) | 776 (-10 [-38, +17]) | 123 (+0 [-15, +16]) | 251 (+11 [-9, +32]) | 5,197 (+957) | 407 (-16 [-43, +11]) | 13,713 (+394) | 3.82 / 3.90 | 924 | 71,631 | 2,980 | 275 |
| window28_extra_weeks | 1,154 (-4 [-23, +14]) | 89,576 (+611) | 796 (+10 [-15, +36]) | 134 (+11 [-6, +27]) | 265 (+25 [+4, +45]) | 5,968 (+1,727) | 422 (-1 [-27, +22]) | 13,111 (-207) | 3.79 / 3.88 | 924 | 81,333 | 2,950 | 327 |
| window28_same_weeks | 1,144 (-14 [-33, +4]) | 89,634 (+668) | 775 (-11 [-37, +13]) | 124 (+1 [-14, +15]) | 256 (+16 [-4, +35]) | 5,258 (+1,018) | 400 (-23 [-51, +2]) | 13,407 (+89) | 3.80 / 3.90 | 924 | 71,631 | 2,977 | 288 |


## S2 calibration

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| cal_isotonic_w26_31 | 1,150 (-8 [-18, +2]) | 86,137 (-2,829) | 798 (+12 [-9, +35]) | 129 (+6 [-6, +17]) | 256 (+16 [-2, +34]) | 4,768 (+528) | 438 (+15 [-3, +33]) | 14,073 (+755) | 3.81 / 3.92 | 924 | 71,631 | 2,959 |  |
| cal_none | 1,115 (-43 [-64, -23]) | 87,122 (-1,843) | 672 (-114 [-154, -77]) | 105 (-18 [-34, -3]) | 218 (-22 [-40, -2]) | 3,764 (-476) | 369 (-54 [-81, -26]) | 11,916 (-1,402) | 3.80 / 3.87 | 924 | 71,631 | 2,959 |  |
| cal_platt_w26_31 | 1,159 (+1 [-14, +17]) | 88,235 (-730) | 783 (-3 [-33, +27]) | 121 (-2 [-18, +14]) | 230 (-10 [-29, +10]) | 4,666 (+425) | 418 (-5 [-29, +18]) | 14,407 (+1,089) | 3.81 / 3.93 | 924 | 71,631 | 2,959 |  |
| cal_platt_w28_31 | 1,154 (-4 [-19, +11]) | 87,883 (-1,082) | 775 (-11 [-41, +17]) | 115 (-8 [-25, +7]) | 228 (-12 [-30, +8]) | 4,665 (+425) | 417 (-6 [-29, +15]) | 13,259 (-59) | 3.80 / 3.91 | 924 | 71,631 | 2,959 |  |


## S3 healthy sampling

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| s3_healthy_double | 1,162 (+4 [-11, +20]) | 89,201 (+236) | 775 (-11 [-33, +11]) | 108 (-15 [-30, +0]) | 259 (+19 [+1, +38]) | 5,279 (+1,039) | 428 (+5 [-17, +26]) | 13,436 (+118) | 3.84 / 3.87 | 924 | 139,851 | 2,968 | 566 |
| s3_healthy_half | 1,149 (-9 [-25, +8]) | 84,049 (-4,916) | 791 (+5 [-18, +31]) | 128 (+5 [-13, +21]) | 254 (+14 [-5, +33]) | 5,717 (+1,476) | 429 (+6 [-16, +28]) | 11,992 (-1,326) | 3.85 / 3.90 | 924 | 37,521 | 2,963 | 163 |


## S4 summary groups dropped

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| s4_drop_1 | 1,163 (+5 [-10, +20]) | 91,115 (+2,150) | 795 (+9 [-17, +35]) | 118 (-5 [-21, +10]) | 249 (+9 [-9, +27]) | 4,638 (+397) | 447 (+24 [+2, +48]) | 14,325 (+1,006) | 3.79 / 3.91 | 681 | 71,631 | 2,974 | 180 |
| s4_drop_2 | 1,168 (+10 [-5, +26]) | 89,542 (+577) | 781 (-5 [-27, +20]) | 112 (-11 [-26, +3]) | 253 (+13 [-5, +30]) | 4,416 (+176) | 446 (+23 [+4, +44]) | 14,194 (+876) | 3.80 / 3.90 | 697 | 71,631 | 2,958 | 202 |
| s4_drop_3 | 1,157 (-1 [-14, +11]) | 88,346 (-619) | 771 (-15 [-33, +1]) | 116 (-7 [-19, +4]) | 259 (+19 [+3, +33]) | 5,098 (+858) | 421 (-2 [-21, +17]) | 13,296 (-23) | 3.84 / 3.90 | 911 | 71,631 | 2,951 | 280 |
| s4_drop_4 | 1,142 (-16 [-30, -2]) | 86,717 (-2,248) | 793 (+7 [-16, +32]) | 121 (-2 [-11, +7]) | 255 (+15 [-2, +33]) | 5,404 (+1,163) | 427 (+4 [-14, +21]) | 14,422 (+1,103) | 3.81 / 3.90 | 893 | 71,631 | 2,955 | 277 |


## S5 history look-backs

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| s5_history_30_90_180 | 1,160 (+2 [-2, +6]) | 89,482 (+516) | 786 (+0 [-8, +7]) | 119 (-4 [-13, +4]) | 252 (+12 [+4, +21]) | 4,773 (+533) | 426 (+3 [-4, +9]) | 13,253 (-65) | 3.81 / 3.90 | 924 | 71,631 | 2,959 | 283 |


## S6 input rules

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| s6_cut70 | 1,159 (+1 [-7, +9]) | 89,730 (+764) | 780 (-6 [-18, +7]) | 122 (-1 [-11, +9]) | 255 (+15 [+1, +31]) | 5,082 (+842) | 421 (-2 [-15, +11]) | 13,713 (+394) | 3.87 / 3.96 | 912 | 71,631 | 2,961 | 291 |
| s6_cut98 | 1,158 (+0 [-4, +4]) | 89,117 (+152) | 787 (+1 [-10, +13]) | 115 (-8 [-16, -1]) | 260 (+20 [+7, +33]) | 4,875 (+635) | 426 (+3 [-12, +15]) | 13,966 (+648) | 3.85 / 3.93 | 961 | 71,631 | 2,949 | 290 |


## L1 fleet-context inputs

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| l1_context_cohort | 1,158 (+0 [-15, +15]) | 89,746 (+781) | 786 (+0 [-23, +22]) | 115 (-8 [-21, +4]) | 250 (+10 [-6, +24]) | 5,581 (+1,341) | 410 (-13 [-32, +4]) | 13,764 (+445) | 3.81 / 3.91 | 933 | 71,631 | 2,944 | 297 |
| l1_context_model_country | 1,156 (-2 [-22, +16]) | 90,890 (+1,925) | 768 (-18 [-49, +12]) | 94 (-29 [-50, -11]) | 235 (-5 [-29, +16]) | 3,480 (-761) | 407 (-16 [-43, +11]) | 12,813 (-506) | 3.82 / 4.14 | 956 | 71,631 | 2,959 | 288 |
| l1_fleet_context_all | 1,152 (-6 [-25, +12]) | 90,558 (+1,593) | 768 (-18 [-46, +12]) | 124 (+1 [-16, +18]) | 258 (+18 [-7, +41]) | 4,430 (+190) | 415 (-8 [-34, +18]) | 13,610 (+292) | 3.85 / 4.05 | 965 | 71,631 | 2,968 | 302 |


## L2 train for the top of the list

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| l2_pos_weight_x10 | 1,146 (-12 [-29, +6]) | 83,808 (-5,157) | 771 (-15 [-42, +12]) | 94 (-29 [-50, -9]) | 203 (-37 [-59, -14]) | 3,389 (-852) | 397 (-26 [-51, -2]) | 13,652 (+334) | 3.82 / 3.88 | 924 | 71,631 | 2,982 | 284 |
| l2_pos_weight_x2 | 1,149 (-9 [-23, +5]) | 86,924 (-2,041) | 779 (-7 [-29, +15]) | 127 (+4 [-11, +17]) | 245 (+5 [-10, +20]) | 4,835 (+595) | 418 (-5 [-24, +15]) | 14,174 (+855) | 3.86 / 3.93 | 924 | 71,631 | 2,962 | 283 |
| l2_pos_weight_x5 | 1,162 (+4 [-11, +20]) | 89,088 (+123) | 774 (-12 [-38, +13]) | 107 (-16 [-33, +0]) | 225 (-15 [-36, +6]) | 4,316 (+75) | 403 (-20 [-45, +5]) | 13,159 (-160) | 3.82 / 3.90 | 924 | 71,631 | 2,978 | 287 |
| l2_rank_pairwise | 1,019 (-139 [-174, -109]) | 72,822 (-16,143) | 524 (-262 [-313, -217]) | 28 (-95 [-121, -69]) | 81 (-159 [-197, -127]) | 2,550 (-1,690) | 187 (-236 [-277, -197]) | 5,686 (-7,632) | 3.80 / 3.79 | 924 | 71,631 | 2,816 | 417 |


## L5 recency weights

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| l5_recency_hl4 | 1,152 (-6 [-20, +8]) | 88,679 (-286) | 777 (-9 [-34, +17]) | 115 (-8 [-26, +7]) | 249 (+9 [-13, +29]) | 5,520 (+1,280) | 423 (+0 [-24, +23]) | 15,427 (+2,108) | 3.87 / 3.87 | 924 | 71,631 | 2,975 | 284 |
| l5_recency_hl8 | 1,171 (+13 [-1, +27]) | 92,346 (+3,381) | 772 (-14 [-38, +10]) | 136 (+13 [+0, +27]) | 254 (+14 [-9, +36]) | 5,488 (+1,248) | 426 (+3 [-21, +26]) | 15,862 (+2,544) | 3.89 / 3.90 | 924 | 71,631 | 2,973 | 287 |


## L7 sequence score stacked (step 21 scores, not refitted)

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| l7_seq_stacked_balanced_loss | 1,163 (+5 [-11, +21]) | 88,916 (-49) | 772 (-14 [-38, +10]) | 125 (+2 [-16, +18]) | 264 (+24 [+3, +45]) | 6,386 (+2,146) | 422 (-1 [-24, +21]) | 14,149 (+830) | 3.83 / 3.90 | 924 | 71,631 | 2,989 | 429 |
| l7_seq_stacked_frame_loss | 1,157 (-1 [-16, +14]) | 87,269 (-1,696) | 783 (-3 [-27, +19]) | 117 (-6 [-21, +8]) | 266 (+26 [+8, +43]) | 4,888 (+647) | 432 (+9 [-14, +32]) | 14,492 (+1,174) | 3.80 / 3.90 | 924 | 71,631 | 2,992 | 816 |


## combinations of the best levers

| variant | top-3 tickets | top-3 hours | top-1 tickets | catch 0.25% | catch 1% | 1% hours | catch 5% | 5% hours | days of warning 1% / 5% | inputs | train rows | cv top-3 (train) | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 1,158 | 88,965 | 786 | 123 | 240 | 4,240 | 423 | 13,318 | 3.80 / 3.93 | 924 | 71,631 | 2,959 |  |
| combo_top2 | 1,148 (-10 [-27, +7]) | 85,580 (-3,385) | 768 (-18 [-44, +9]) | 100 (-23 [-40, -8]) | 214 (-26 [-50, -2]) | 3,310 (-930) | 385 (-38 [-66, -9]) | 13,414 (+96) | 3.89 / 3.88 | 924 | 71,631 | 2,996 | 301 |
| combo_top3 | 1,151 (-7 [-25, +11]) | 88,794 (-171) | 771 (-15 [-41, +12]) | 93 (-30 [-50, -11]) | 215 (-25 [-47, -3]) | 3,377 (-863) | 373 (-50 [-80, -19]) | 9,769 (-3,549) | 3.82 / 3.87 | 681 | 71,631 | 2,994 | 183 |
| combo_without_l2 | 1,163 (+5 [-10, +20]) | 91,332 (+2,367) | 794 (+8 [-19, +34]) | 113 (-10 [-28, +9]) | 249 (+9 [-12, +32]) | 5,692 (+1,452) | 451 (+28 [+2, +54]) | 15,737 (+2,419) | 3.90 / 3.90 | 681 | 71,631 | 2,992 | 185 |

## Clean-up

Temporary files deleted at the end: rebuilt frames (`results/improve_v1/frames`), the S7 mpnet vectors, the registry backup and scratch logs; 0.41 GB freed; free disk 31.8 GB. Snapshot `_snapshots/2026-11-01_0416_IMPROVE_V1`.
