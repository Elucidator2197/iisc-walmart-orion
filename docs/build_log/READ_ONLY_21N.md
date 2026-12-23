# READ_ONLY_21N: seven checks on the saved validation outputs (step 21-N, 4 Nov 2026)

Company data only: counts, hours and shares; no PC key, serial, user name, ticket number or ticket text. Validation Saturdays 8, 15, 22, 29 Aug and 5 Sep 2026 (W32-W36); test and live weeks not read. No training, no scoring, no pull, no git, no tests. One process at a time, `nice -n 19`, one thread. New files only: nothing earlier was edited.

Scripts: `docs/build_log/READ_ONLY_21N_scripts/` (`n123_alerts_misses_hours.py`, `n4_paired_direct_v1.py`, `n4567_lookups.py`). Tables: `reports/read_only_21n/`. The scripts are copies of the 21-R / 21-S2 code (`docs/build_log/RECONCILE_V1_scripts/reconcile.py`, `hours_direct_mixed.py`) with the list sizes added; the 1% and 5% rows of item 3 reproduce `reports/reconcile_v1/hours_direct_vs_mixed.csv` exactly (341 / 270 tickets, -1,912 [-4,062, +116] hours).

**The thesis text is not in the repo** (`thesis/` holds a README only), so the statements quoted in the request ("45 tickets", "37", "419 -> 438", "190", Table 4.5, the Results page) are matched to rows by their numbers. Where two rows fit, both are shown.

## Bases used by items 1-3

| set | tickets | what it is |
|---|---|---|
| all tickets of the 8 issues, opened 8 Aug - 11 Sep, any PC | 1,798 | the frame's windows [S, S+7) of the 5 Saturdays (each ticket once) |
| of them opened on the first list Saturday itself (8 Aug, day 0) | 14 | no earlier list exists, so no list can predict them |
| opened day 1-7 after a list Saturday, 9 Aug - 11 Sep, any PC | 1,784 | the 21-R base (a ticket on a Saturday counts as day 7 of the list a week before) |
| of them the PC was scored on that Saturday | 1,346 | the 21-R "scorable" base |
| scored PCs per Saturday | 289,815 / 289,620 / 289,009 / 288,630 / 289,018 | sum 1,446,092 |

**Predicted** = the PC was on that Saturday's list AND one of the ticket's issues is in the PC's top 3 (open issues removed) AND the ticket opened on day 1-7 (21-R definition). Direct = weekly A4 (`results/direct_daily_v1/recommended/validation_scores.parquet`), mixed = F3 list (`results/mixed_v2/saturday/scores_mixed_v2_F3.parquet`). A list of s% = the top s% of each Saturday's scored PCs by their highest calibrated chance.

## 1. Alert outcome (direct, five Saturdays)

Base: the alerted PC-Saturdays. A PC-Saturday counts once even if it had two tickets. File: `item1_alert_outcome.csv`.

| list | alerted PC-Saturdays | with a ticket of any of the 8 issues, day 1-7 | ticket issue = issue named first | a ticket issue in the top 3 |
|---|---|---|---|---|
| 1% | 14,460 (2,898 / 2,896 / 2,890 / 2,886 / 2,890) | 326 (2.25%) | 241 (1.67%) | 307 (2.12%) |
| 5% | 72,305 (14,491 / 14,481 / 14,450 / 14,432 / 14,451) | 576 (0.80%) | 383 (0.53%) | 522 (0.72%) |

Same thing counted in tickets (of the 1,346 scorable tickets): tickets on an alerted PC 360 (1%) and 618 (5%); issue named first 259 and 405; issue in the top 3 (= predicted) 341 and 561. Tickets are more than PC-Saturdays because some PC-Saturdays have two tickets (259 tickets on 241 PC-Saturdays at 1%).

## 2. Why tickets are missed (direct, 5% list; the 1% list alongside)

Base: all 1,798 tickets. Misses = 1,798 - 561 = 1,237 at 5% (1,457 at 1%). File: `item2_why_missed.csv`, split of the not-scored rows in `item2_not_scored_split.csv`.

| category | tickets | share of 1,798 | share of the 5% misses | 1% list: tickets / of 1,798 / of misses |
|---|---|---|---|---|
| PC not in the registry population, never scored (310 Mac, 58 virtual machine, 5 other) | 373 | 20.7% | 30.2% | 373 / 20.7% / 25.6% |
| in the registry, **no reading day** in the 43 days | 23 | 1.3% | 1.9% | 23 / 1.3% / 1.6% |
| in the registry, 1 to 6 reading days (7 needed) | 42 | 2.3% | 3.4% | 42 / 2.3% / 2.9% |
| opened 8 Aug (day 0 of the first list) | 14 | 0.8% | 1.1% | 14 / 0.8% / 1.0% |
| scored, PC **not on the list** | 728 | 40.5% | 58.9% | 986 / 54.8% / 67.7% |
| on the list, **no ticket issue in the PC's top 3** | 57 | 3.2% | 4.6% | 19 / 1.1% / 1.3% |
| **predicted** (on the list, a ticket issue in the top 3, day 1-7) | 561 | 31.2% | | 341 / 19.0% / |
| total | 1,798 | 100% | | |

How I mapped your wording: every ticket of population P is tied to a PC, so there is no "not linked" ticket. The nearest category is "the PC was not scored that Saturday", which is rows 1-3 (438 tickets = 1,784 - 1,346). Within it, "scored but no readings in the 43 days" is the 23 tickets with zero reading days; the 42 with 1-6 days are shown separately because the rule needs 7. The 14 tickets of 8 Aug are shown on their own because their scored status was not split. Reading days are counted for the window of gap 1 (43 days ending the day before the list Saturday) from the telemetry day files, a count of distinct days only.

## 3. Ticket hours at 0.1% and 0.25%, direct against mixed

Base: predicted tickets of the 1,346 scorable (window day 1-7). Hours = resolved minus opened, no cap; a ticket with no resolved time is a ticket with 0 h. Difference = direct minus mixed; 95% interval from 1,000 paired PC resamples (Poisson(1) weights, seed 7), same as `hours_direct_mixed.py`. File: `item3_hours_direct_vs_mixed.csv`.

| list | alerts per Saturday | tickets direct / mixed | difference [95%] | hours direct / mixed | difference [95%] |
|---|---|---|---|---|---|
| 0.1% | 290 / 290 / 289 / 289 / 289 | 71 / 65 | +6 [-10, +22] | 566 / 1,102 | **-536 [-1,005, -145]** |
| 0.25% | 725 / 724 / 723 / 722 / 723 | 145 / 152 | -7 [-25, +10] | 1,370 / 2,166 | **-796 [-1,980, -84]** |
| 1% (check) | 2,898 / 2,896 / 2,890 / 2,886 / 2,890 | 341 / 270 | +71 [+44, +99] | 6,039 / 7,951 | -1,912 [-4,062, +116] |
| 5% (check) | 14,491 / 14,481 / 14,450 / 14,432 / 14,451 | 561 / 523 | +38 [+7, +69] | 19,404 / 16,298 | +3,106 [-1,211, +7,515] |

Reading: at 0.1% and 0.25% the ticket counts are level, and mixed catches more hours with an interval that excludes 0. Few long tickets drive this: at 0.1% the three longest direct tickets are 41% of its 566 h (longest 81 h), and the mean hours per predicted ticket are 8.0 (direct) against 17.0 (mixed). Median hours per ticket (tickets with a resolved time): 0.48 / 0.64 direct, 2.36 / 0.85 mixed at 0.1% / 0.25%. Both lists share 39 (0.1%) and 121 (0.25%) predicted tickets.

## 4. The bases behind the three statements

All counts are tickets named right (or caught) out of the **1,359 scorable validation tickets of 1,798** (scope "all tickets", the 15 bulk-closed Freezing tickets included), frame sample with PC resampling. Files: `item4_saved_rows.csv`, `item4_paired_direct_v1.csv`.

| statement | study and rows | before | after | difference [95%] |
|---|---|---|---|---|
| "readings add 45 tickets named right" | direct_v1 (frame_v3b): top 3, A3r minus A1 | A1 1,117 [1,044, 1,193] | A3r 1,162 [1,089, 1,238] | **+45 [+22, +67]** (A3 minus A1: +44 [+20, +67]) |
| "37 over the profile alone" | issue_b2 (frame_v3, XGBoost, week-scaled): top 3, A3 minus A1 | A1 1,119 [1,046, 1,194] | A3 1,156 [1,082, 1,234] | **+37 [+11, +62]** |
| "ticket history adds 19 at 5% (419 -> 438)" | issue_b2 M1, fleet flag 5%, one issue per PC, XGBoost, A3 -> A4 | A3 419 [373, 467] | A4 438 [392, 487] | +19, **no paired interval saved** |
| same, whole fleet | issue_b2 M6 | 415 [370, 463] | 433 [386, 482] | +18, none saved |
| same, current frame | direct_v1 (frame_v3b), recomputed here from the saved run scores | A3 411 [369, 460] | A4 427 [381, 475] | **+16 [-6, +39]** |
| same, readings only -> history | direct_v1, A3r -> A4 | A3r 391 [349, 437] | A4 427 [381, 475] | +36 [+12, +61] |

Points to know before writing these sentences. (a) 45 and 37 are two different studies (45: direct_v1 setting, raw values, A3r; 37: issue_b2, week-scaled A3, XGBoost), not two estimates of one quantity; the "profile alone" is A1 in both. (b) 419 -> 438 comes from issue_b2, which direct_v1 superseded (frame_v3b: Wi-Fi and battery fixes). In the current frame the same step is 411 -> 427 (+16), and its paired interval includes 0, so "history adds 19 tickets at 5%" has no interval in the repo and the recomputed one does not exclude zero. Adding history to the readings is significant only against A3r (+36) and against history-free arms in the top-3 naming (A4 minus A2 +179 [+149, +210], not the same contrast). (c) Hours of the tickets named right do not differ from zero for the readings step in either study.

## 5. Input pruning: 205 rule hits, 190 inputs dropped

Frame_v3b has 1,114 inputs: 924 kept, **190 dropped** (`docs/build_log/FRAME_V3B_INPUTS.csv`, column `reason`; the thesis figure is right). The four rules hit 74 + 55 + 46 + 30 = 205 times because some inputs are hit by several rules. Files: `item5_input_pruning_overlap.csv`, `item5_input_pruning_combinations.csv`.

| rule | inputs hit |
|---|---|
| exact copy of another input | 74 |
| over 90% empty (training or validation) | 55 |
| constant (or no value at all) | 46 |
| source has no value in 6 or more weeks of W16-W36 | 30 |
| sum of the four (74 + 55 + 46 + 30) | 205 |
| **union = inputs dropped** | **190** |
| overlap = extra hits (205 - 190) | 15, on 10 inputs hit by two or three of the four rules |
| fifth rule, "no input value for any row of some Saturday weeks" | 13 hits, never alone (all 13 also hit by a rule above), so it changes no count |

One way to state both together: 190 inputs were dropped; 180 by one rule (74 copies, 46 over 90% empty only or with the fifth rule, 39 constant, 21 source gap) and 10 by two or three rules; the rules fire 205 times in all.

## 6. Fix-type shares: two bases for FT25 (Driver reinstall)

Counted from `results/kg_v1/tickets/tickets.parquet` and `results/kg_v2/fixtypes/assignments.parquet`. File: `item6_fix_type_bases.csv` (also `item6_generic_types_dropped.csv`, `item6_resolved_after_29aug.csv`).

| base | Driver reinstall tickets | FT25 | share | top fix type |
|---|---|---|---|---|
| A. kg_v2 fix-type table (`reports/kg_v2/tables.md`): all tickets with a fix type, 50 types, resolved up to 6 Sep | 1,865 | 171 | **9.2%** | FT06 406 (21.8%) |
| B. A without the 9 generic types (41 types) | 1,524 | 171 | 11.2% | FT06 406 (26.6%) |
| C. B and resolved before 29 Aug = the worked example (GraphH) | 1,459 | 129 | **8.8%** | FT06 402 (27.6%) |

- A to B: 341 tickets drop out because their type is a generic one (closing phrases FT01 186, FT42 64, FT17 38, FT48 3, FT44 2; survey templates FT07 30, FT50 17, FT49 1). A to C also keeps only tickets resolved before the Saturday of the query, which is the rule of every graph and of B1/B2/B3.
- 42 of FT25's 171 tickets were resolved on 29 Aug or later (against 4 of FT06's 406): FT25 is a recent wave, so a count made before 29 Aug sees 129.
- **Top B1 score 0.276 = FT06** ("problem related resolved"): 402 of 1,459 = 0.2755. B1 is plain issue popularity (the share of each fix type among past tickets of the issue), so the most common type wins. FT06 is a close-note template cluster whose known classes are 96% "Known problem / workaround" (93% of its notes carry a class). FT25 ("live caption learn language voice") is second at 0.088 and is right only on Model A, where it is 125 of 231.

## 7. Dashboard Results page against thesis Table 4.5

Both rows are B1 / B3, label in the top 3, "given the right issue", but the ticket sets differ. File: `item7_ticket_sets.csv`.

| | dashboard Results page (45.7 / 57.4) | thesis Table 4.5 (36.5 / 50.7) |
|---|---|---|
| source | `reports/reconcile_v1/label_given_issue.csv` (step 21-R, `src/dashboard/build.py`) | `reports/kg_final/table_4_5_given_true_issue.csv` (step 21-L, GraphH) |
| window | tickets opened day 1-7 after a Saturday (1,346 scorable of 1,784) | the frame's windows [S, S+7) (1,359 scorable of 1,798) |
| which tickets | scorable tickets whose issue is **in the direct model's top 3** (1,143), with a recorded fix | scorable tickets whose first issue is the issue asked about, **whether or not the model named it**, with a known fix type |
| issue asked | the issue the model ranked highest among the ticket's issues inside its top 3 | the ticket's first issue in training order |
| fix types | **50** kg_v2 types, generic ones kept (`FixBuilder`) | **41** types, 9 generic dropped (a ticket with a generic type has no label) |
| fix tickets / hit | 820 / B1 375 (45.7%), B3 471 (57.4%) | 970 / B1 354 (36.5%), B3 492 (50.7%) |
| team tickets / hit | 954 / B1 443 (46.4%), B3 726 (76.1%) | 1,305 / B1 604 (46.3%), B3 934 (71.6%) |

The team B1 values agree (46.4 against 46.3) and team B3 differs by 4.5 points, while fix B1 and B3 differ by 9.2 and 6.7: the fix-type label set (50 against 41 types) is the likeliest large source of the fix gap, since the two ticket sets use the same team labels. I did not split the gap into label set, issue mix and window; that needs B1/B3 recomputed on one set with both label sets (a read-only rerun, not done here). The Results page should carry its base ("820 tickets whose issue is in the PC's top 3, 50 fix types") or be switched to the Table 4.5 set before both are quoted.

## Files

`reports/read_only_21n/`: `item1_alert_outcome.csv`, `item2_why_missed.csv`, `item2_not_scored_split.csv`, `item3_hours_direct_vs_mixed.csv`, `item4_saved_rows.csv`, `item4_paired_direct_v1.csv`, `item5_input_pruning_overlap.csv`, `item5_input_pruning_combinations.csv`, `item6_fix_type_bases.csv`, `item6_generic_types_dropped.csv`, `item6_resolved_after_29aug.csv`, `item7_ticket_sets.csv`. Scripts: `docs/build_log/READ_ONLY_21N_scripts/`. This file: `docs/build_log/READ_ONLY_21N.md`.
