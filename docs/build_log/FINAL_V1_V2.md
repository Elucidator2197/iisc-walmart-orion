# FINAL_V1 part 2 (corrected run): direct model and knowledge graph on test, read caps lifted

Written 5 Nov 2026. Company data only; counts, hours and shares; PCs only. Supersedes the test tables of FINAL_V1.md (that run read nothing after 6 Sep; kept there, marked superseded). Declaration, audit and completeness: FINAL_V1_READ_CAPS.md. Validation re-score with the caps lifted equals the saved scores exactly (1,446,092 rows, max difference 0.0). Test scored once.

**Headline test = 12, 19 and 26 Sep (weeks 16-18).** 3 Oct and 10 Oct are a stale-data check (hygiene and battery tables end 27 Sep) and are in no headline number. Overlap check = 19 and 26 Sep. Definition RECONCILE_V1; hours = resolved minus opened, uncapped, tickets without a resolved time count with no hours; intervals 95%, 1,000 PC resamples (seed 7), paired for differences. Live W42-W43 not scored.

## Summary: validation against test

Early warning (direct model). On the primary test (12, 19, 26 Sep; 747 scorable tickets) the right issue is in the PC's top 3 for 85.7% of tickets (validation 84.9%), and the frozen list predicts 10.3% / 24.2% / 41.4% of the tickets at the 0.25 / 1 / 5% lists (validation 10.8 / 25.3 / 41.7), all inside the intervals; only the 0.1% list is lower (2.9% [1.7, 4.3] against 5.3% [3.9, 7.0]). Hours predicted at the 1 / 5% lists: 8.0% / 19.3% of the hours (validation 5.6% / 18.0%). The best simple rule (the PC's last 3 issues) names better on test than on validation (79.1% against 72.9%), so the direct model's naming lead over it fell from 12.0 to 6.6 points; the direct model keeps its lead on the lists (24.2% against 15.1% at 1%). By issue, ROC-AUC is within 0.02 of validation on six issues (Boot, Crash, Disk, Driver, Slow, Wi-Fi); Battery 0.866 against 0.929 (9 tickets) and Freezing 0.773 against 0.724 move most; the Driver reinstall tickets are fewer on test (24 a week against 45) and fewer are caught on the lists (15% against 36% at 1%) while their ROC-AUC holds (0.919 against 0.931). The overlap check (19 and 26 Sep alone) gives the same picture as the three Saturdays. The stale-data check (3 and 10 Oct, 269 and 273 tickets, excluded from every headline) shows no sign of harm from the short hygiene and battery tables: right issue in top 3 85.5% and 89.4%, 1% list 21.2% and 28.9% (intervals overlap the primary test and validation); the optional re-score of validation with hygiene and battery cut 5 and 12 days early (the gap of 3 and 10 Oct, same boosters, same Saturdays) measures the cost of the gap alone: right issue in top 3 1,143 (84.9%) normal, 1,137 (84.5%) cut 5, 1,135 (84.3%) cut 12; lists 0.1 / 0.25 / 1 / 5%: 71 / 145 / 341 / 561 normal, 74 / 147 / 341 / 559 cut 5, 74 / 147 / 341 / 558 cut 12; the 1% list is the same PCs on every Saturday, ROC-AUC moves by 0.002 at most except Freezing (0.724, 0.717, 0.714). The gap alone costs 6 to 8 tickets of 1,143 on naming and 2 to 3 of 561 on the 5% list, far inside the intervals.

Knowledge graph (saved rankers, no family links on test; the ablation on validation changed fix and team by 0.1 point). Given the issue, on the primary test the ranker has the right fix type in the top 3 for 46.8% of tickets with a known fix (validation 53.4%) and the right team for 69.7% (73.4%). The references hold: B3 (the PC's own last label) 46.7% fix and 68.1% team, B1 (popularity) 34.3% and 36.3%. So the ranker's lead over B3 shrank from +5.2 points [3.2, 7.2] to +0.1 [-2.3, +2.6] on fix and from +3.6 [2.2, 4.9] to +1.7 [-0.2, +3.5] on team; its lead over B1 stays large (+12.5 fix, +33.5 team). On real fixes only (532 tickets) the ranker is at 40.8% and B3 at 42.7%. End to end on the frozen list the ranker and B3 are level (1% list: right fix 92 against 93 tickets, right team 173 against 172). The honest reading: the graph ranker's gain over the PC's own last label did not carry to test; both beat popularity by a wide margin.

Not done: Block 3 (triage, switch I1) is skipped: the I1 stage has no saved models (it fits TF-IDF and MiniLM logistic regressions and a LightGBM stack on the training tickets at run time and stores only the validation scores), so scoring test means new fitting, and its reading inputs go through the capped reader; this needs your decision. Family scores for the test Saturdays are not computed (estimate 10-15 minutes, 8-10 GB of memory, under 0.1 GB of disk; the stored top-3 arrays of mixed_v2 were deleted, so it needs a short new pass over the five alert days with the saved scale minimums, battery and hygiene families left out). The 21-W queue is still paused.

## Block 1: headline (direct model)

| set | base tickets | no resolved time | right issue in top 3 | first | 0.1% list | 0.25% list | 1.0% list | 5.0% list |
|---|---|---|---|---|---|---|---|---|
| Validation W32-W36 (reference) | 1346 | 38 | 1,143 (84.9%) [1,075, 1,219] | 57.4% | 71 (5.3%) [52, 94] | 145 (10.8%) [117, 176] | 341 (25.3%) [300, 387] | 561 (41.7%) [512, 620] |
| PRIMARY TEST 12, 19, 26 Sep | 747 | 25 | 640 (85.7%) [589, 700] | 65.1% | 22 (2.9%) [13, 32] | 77 (10.3%) [60, 95] | 181 (24.2%) [154, 212] | 309 (41.4%) [275, 352] |
| Overlap check 19 + 26 Sep | 493 | 22 | 425 (86.2%) [381, 469] | 65.3% | 13 (2.6%) [6, 21] | 49 (9.9%) [35, 65] | 125 (25.4%) [102, 150] | 206 (41.8%) [176, 237] |
| Stale-data check 3 Oct | 269 | 16 | 230 (85.5%) [200, 262] | 61.7% | 14 (5.2%) [7, 22] | 23 (8.6%) [14, 33] | 57 (21.2%) [43, 73] | 101 (37.5%) [81, 121] |
| Stale-data check 10 Oct | 273 | 17 | 244 (89.4%) [214, 280] | 61.9% | 18 (6.6%) [10, 27] | 41 (15.0%) [28, 56] | 79 (28.9%) [63, 99] | 113 (41.4%) [92, 137] |
| Validation, hygiene + battery cut 5 days | 1346 | 38 | 1,137 (84.5%) [1,067, 1,215] | 57.3% | 74 (5.5%) [54, 98] | 147 (10.9%) [118, 178] | 341 (25.3%) [300, 387] | 559 (41.5%) [509, 616] |
| Validation, hygiene + battery cut 12 days | 1346 | 38 | 1,135 (84.3%) [1,066, 1,211] | 57.4% | 74 (5.5%) [54, 98] | 147 (10.9%) [118, 178] | 341 (25.3%) [300, 387] | 558 (41.5%) [509, 614] |

### Validation W32-W36 (reference)

Naming (right issue in the PC's top 3 / first):

| method | scope | tickets | hours | tickets_without_resolved_time | top3_tickets | top3_lo | top3_hi | top3_pct | top3_hours | first_tickets | first_pct | first_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 1346 | 107,866 | 38 | 1,143 | 1,075 | 1,219 | 84.9 | 86,772 | 773 | 57.4 | 49,545 |
| direct | outside Slow | 713 | 72,250 | 28 | 516 | 471 | 564 | 72.4 | 51,812 | 254 | 35.6 | 22,539 |
| best simple rule: the PC's last 3 issues | all | 1346 | 107,866 | 38 | 981 | 917 | 1,048 | 72.9 | 48,604 | 708 | 52.6 | 38,399 |
| best simple rule: the PC's last 3 issues | outside Slow | 713 | 72,250 | 28 | 353 | 314 | 395 | 49.5 | 13,626 | 117 | 16.4 | 4,223 |

Lists (alerts = list share of the PCs scored that Saturday):

| list_pct | method | alerts_per_week | tickets_predicted | lo | hi | pct_of_base_tickets | hours_predicted | pct_of_base_hours | median_days_of_warning | tickets_predicted_without_resolved_time | alerts followed by a predicted ticket % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | frozen list (direct model) | 289 | 71 | 52 | 94 | 5.3 | 566 | 0.5 | 3.0 | 0.0 | 4.22 |
| 0.1 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 289 | 59 | 42 | 79 | 4.4 | 1,244 | 1.2 | 3.0 | 0.0 | 3.73 |
| 0.1 | rule list: lowest free disk share, own naming | 289 | 3 | 0 | 7 | 0.2 | 656 | 0.6 | 2.0 | 0.0 | 0.21 |
| 0.1 | random list (expected value) | 289 | 1 |  |  | 0.0 | 43 |  |  |  | 0.04 |
| 0.25 | frozen list (direct model) | 723 | 145 | 117 | 176 | 10.8 | 1,370 | 1.3 | 3.0 | 1.0 | 3.57 |
| 0.25 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 723 | 96 | 74 | 120 | 7.1 | 1,873 | 1.7 | 4.0 | 2.0 | 2.49 |
| 0.25 | rule list: lowest free disk share, own naming | 723 | 7 | 2 | 13 | 0.5 | 934 | 0.9 | 3.0 | 0.0 | 0.19 |
| 0.25 | random list (expected value) | 723 | 1 |  |  | 0.1 | 108 |  |  |  | 0.04 |
| 1.0 | frozen list (direct model) | 2892 | 341 | 300 | 387 | 25.3 | 6,039 | 5.6 | 3.0 | 2.0 | 2.12 |
| 1.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2892 | 210 | 178 | 244 | 15.6 | 6,533 | 6.1 | 3.0 | 5.0 | 1.33 |
| 1.0 | rule list: lowest free disk share, own naming | 2892 | 25 | 16 | 36 | 1.9 | 1,781 | 1.7 | 4.0 | 0.0 | 0.17 |
| 1.0 | random list (expected value) | 2892 | 5 |  |  | 0.4 | 433 |  |  |  | 0.04 |
| 5.0 | frozen list (direct model) | 14461 | 561 | 512 | 620 | 41.7 | 19,404 | 18.0 | 4.0 | 7.0 | 0.72 |
| 5.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14461 | 298 | 262 | 339 | 22.1 | 9,720 | 9.0 | 3.0 | 8.0 | 0.38 |
| 5.0 | rule list: lowest free disk share, own naming | 14461 | 95 | 76 | 118 | 7.1 | 5,302 | 4.9 | 4.0 | 0.0 | 0.12 |
| 5.0 | random list (expected value) | 14461 | 27 |  |  | 2.0 | 2,167 |  |  |  | 0.04 |

### PRIMARY TEST 12, 19, 26 Sep

Naming (right issue in the PC's top 3 / first):

| method | scope | tickets | hours | tickets_without_resolved_time | top3_tickets | top3_lo | top3_hi | top3_pct | top3_hours | first_tickets | first_pct | first_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 747 | 43,062 | 25 | 640 | 589 | 700 | 85.7 | 31,753 | 486 | 65.1 | 20,971 |
| direct | outside Slow | 292 | 21,010 | 6 | 189 | 160 | 218 | 64.7 | 10,233 | 89 | 30.5 | 2,838 |
| best simple rule: the PC's last 3 issues | all | 747 | 43,062 | 25 | 591 | 543 | 645 | 79.1 | 29,420 | 459 | 61.4 | 23,471 |
| best simple rule: the PC's last 3 issues | outside Slow | 292 | 21,010 | 6 | 139 | 116 | 166 | 47.6 | 7,705 | 42 | 14.4 | 2,405 |

Lists (alerts = list share of the PCs scored that Saturday):

| list_pct | method | alerts_per_week | tickets_predicted | lo | hi | pct_of_base_tickets | hours_predicted | pct_of_base_hours | median_days_of_warning | tickets_predicted_without_resolved_time | alerts followed by a predicted ticket % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | frozen list (direct model) | 290 | 22 | 13 | 32 | 2.9 | 207 | 0.5 | 4.0 | 0.0 | 2.53 |
| 0.1 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 290 | 28 | 17 | 40 | 3.7 | 721 | 1.7 | 4.0 | 0.0 | 2.99 |
| 0.1 | rule list: lowest free disk share, own naming | 290 | 1 | 0 | 3 | 0.1 | 6 | 0.0 | 6.0 | 0.0 | 0.11 |
| 0.1 | random list (expected value) | 290 | 0 |  |  | 0.0 | 18 |  |  |  | 0.04 |
| 0.25 | frozen list (direct model) | 725 | 77 | 60 | 95 | 10.3 | 341 | 0.8 | 4.0 | 0.0 | 3.45 |
| 0.25 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 725 | 45 | 31 | 61 | 6.0 | 1,096 | 2.5 | 4.0 | 0.0 | 1.98 |
| 0.25 | rule list: lowest free disk share, own naming | 725 | 3 | 0 | 7 | 0.4 | 47 | 0.1 | 3.0 | 0.0 | 0.14 |
| 0.25 | random list (expected value) | 725 | 1 |  |  | 0.1 | 45 |  |  |  | 0.04 |
| 1.0 | frozen list (direct model) | 2902 | 181 | 154 | 212 | 24.2 | 3,426 | 8.0 | 4.0 | 1.0 | 1.98 |
| 1.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2902 | 113 | 91 | 136 | 15.1 | 4,579 | 10.6 | 4.0 | 0.0 | 1.25 |
| 1.0 | rule list: lowest free disk share, own naming | 2902 | 10 | 4 | 16 | 1.3 | 335 | 0.8 | 3.0 | 0.0 | 0.11 |
| 1.0 | random list (expected value) | 2902 | 3 |  |  | 0.4 | 179 |  |  |  | 0.04 |
| 5.0 | frozen list (direct model) | 14509 | 309 | 275 | 352 | 41.4 | 8,321 | 19.3 | 4.0 | 2.0 | 0.68 |
| 5.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14509 | 153 | 127 | 179 | 20.5 | 6,721 | 15.6 | 4.0 | 0.0 | 0.34 |
| 5.0 | rule list: lowest free disk share, own naming | 14509 | 49 | 34 | 64 | 6.6 | 1,992 | 4.6 | 3.0 | 0.0 | 0.11 |
| 5.0 | random list (expected value) | 14509 | 15 |  |  | 2.1 | 895 |  |  |  | 0.04 |

### Overlap check 19 + 26 Sep

Naming (right issue in the PC's top 3 / first):

| method | scope | tickets | hours | tickets_without_resolved_time | top3_tickets | top3_lo | top3_hi | top3_pct | top3_hours | first_tickets | first_pct | first_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 493 | 26,268 | 22 | 425 | 381 | 469 | 86.2 | 18,393 | 322 | 65.3 | 10,991 |
| direct | outside Slow | 193 | 13,616 | 5 | 127 | 106 | 153 | 65.8 | 6,273 | 58 | 30.1 | 1,351 |
| best simple rule: the PC's last 3 issues | all | 493 | 26,268 | 22 | 386 | 348 | 429 | 78.3 | 15,979 | 303 | 61.5 | 12,530 |
| best simple rule: the PC's last 3 issues | outside Slow | 193 | 13,616 | 5 | 87 | 69 | 108 | 45.1 | 3,664 | 26 | 13.5 | 643 |

Lists (alerts = list share of the PCs scored that Saturday):

| list_pct | method | alerts_per_week | tickets_predicted | lo | hi | pct_of_base_tickets | hours_predicted | pct_of_base_hours | median_days_of_warning | tickets_predicted_without_resolved_time | alerts followed by a predicted ticket % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | frozen list (direct model) | 290 | 13 | 6 | 21 | 2.6 | 153 | 0.6 | 3.0 | 0.0 | 2.24 |
| 0.1 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 290 | 19 | 10 | 29 | 3.9 | 104 | 0.4 | 4.0 | 0.0 | 3.1 |
| 0.1 | rule list: lowest free disk share, own naming | 290 | 1 | 0 | 3 | 0.2 | 96 | 0.4 | 6.0 | 0.0 | 0.17 |
| 0.1 | random list (expected value) | 290 | 0 |  |  | 0.0 | 11 |  |  |  | 0.04 |
| 0.25 | frozen list (direct model) | 726 | 49 | 35 | 65 | 9.9 | 207 | 0.8 | 3.0 | 0.0 | 3.3 |
| 0.25 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 726 | 37 | 24 | 51 | 7.5 | 448 | 1.7 | 3.0 | 0.0 | 2.41 |
| 0.25 | rule list: lowest free disk share, own naming | 726 | 1 | 0 | 3 | 0.2 | 96 | 0.4 | 6.0 | 0.0 | 0.07 |
| 0.25 | random list (expected value) | 726 | 1 |  |  | 0.1 | 28 |  |  |  | 0.04 |
| 1.0 | frozen list (direct model) | 2905 | 125 | 102 | 150 | 25.4 | 1,273 | 4.8 | 4.0 | 1.0 | 2.03 |
| 1.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2905 | 73 | 57 | 93 | 14.8 | 1,598 | 6.1 | 3.0 | 0.0 | 1.2 |
| 1.0 | rule list: lowest free disk share, own naming | 2905 | 6 | 2 | 11 | 1.2 | 275 | 1.0 | 4.0 | 0.0 | 0.1 |
| 1.0 | random list (expected value) | 2905 | 2 |  |  | 0.4 | 111 |  |  |  | 0.04 |
| 5.0 | frozen list (direct model) | 14525 | 206 | 176 | 237 | 41.8 | 3,980 | 15.2 | 4.0 | 1.0 | 0.67 |
| 5.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14525 | 94 | 75 | 115 | 19.1 | 2,026 | 7.7 | 3.0 | 0.0 | 0.31 |
| 5.0 | rule list: lowest free disk share, own naming | 14525 | 35 | 23 | 48 | 7.1 | 1,178 | 4.5 | 3.0 | 0.0 | 0.11 |
| 5.0 | random list (expected value) | 14525 | 10 |  |  | 2.1 | 555 |  |  |  | 0.04 |

### Stale-data check 3 Oct

Naming (right issue in the PC's top 3 / first):

| method | scope | tickets | hours | tickets_without_resolved_time | top3_tickets | top3_lo | top3_hi | top3_pct | top3_hours | first_tickets | first_pct | first_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 269 | 13,558 | 16 | 230 | 200 | 262 | 85.5 | 10,431 | 166 | 61.7 | 6,841 |
| direct | outside Slow | 138 | 7,662 | 5 | 99 | 81 | 120 | 71.7 | 4,535 | 50 | 36.2 | 1,910 |
| best simple rule: the PC's last 3 issues | all | 269 | 13,558 | 16 | 180 | 154 | 209 | 66.9 | 8,069 | 150 | 55.8 | 6,341 |
| best simple rule: the PC's last 3 issues | outside Slow | 138 | 7,662 | 5 | 49 | 37 | 63 | 35.5 | 2,173 | 24 | 17.4 | 684 |

Lists (alerts = list share of the PCs scored that Saturday):

| list_pct | method | alerts_per_week | tickets_predicted | lo | hi | pct_of_base_tickets | hours_predicted | pct_of_base_hours | median_days_of_warning | tickets_predicted_without_resolved_time | alerts followed by a predicted ticket % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | frozen list (direct model) | 292 | 14 | 7 | 22 | 5.2 | 270 | 2.0 | 3.5 | 0.0 | 4.45 |
| 0.1 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 292 | 10 | 4 | 16 | 3.7 | 77 | 0.6 | 4.0 | 0.0 | 3.42 |
| 0.1 | rule list: lowest free disk share, own naming | 292 | 0 | 0 | 0 | 0.0 | 0 | 0.0 |  | 0.0 | 0.0 |
| 0.1 | random list (expected value) | 292 | 0 |  |  | 0.0 | 6 |  |  |  | 0.04 |
| 0.25 | frozen list (direct model) | 730 | 23 | 14 | 33 | 8.6 | 331 | 2.4 | 4.0 | 0.0 | 3.01 |
| 0.25 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 730 | 19 | 11 | 28 | 7.1 | 375 | 2.8 | 4.0 | 0.0 | 2.6 |
| 0.25 | rule list: lowest free disk share, own naming | 730 | 2 | 0 | 5 | 0.7 | 22 | 0.2 | 5.0 | 0.0 | 0.27 |
| 0.25 | random list (expected value) | 730 | 0 |  |  | 0.1 | 15 |  |  |  | 0.04 |
| 1.0 | frozen list (direct model) | 2920 | 57 | 43 | 73 | 21.2 | 871 | 6.4 | 4.0 | 0.0 | 1.88 |
| 1.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2920 | 37 | 25 | 49 | 13.8 | 1,020 | 7.5 | 3.0 | 2.0 | 1.27 |
| 1.0 | rule list: lowest free disk share, own naming | 2920 | 7 | 2 | 13 | 2.6 | 431 | 3.2 | 3.0 | 0.0 | 0.24 |
| 1.0 | random list (expected value) | 2920 | 1 |  |  | 0.4 | 59 |  |  |  | 0.04 |
| 5.0 | frozen list (direct model) | 14598 | 101 | 81 | 121 | 37.5 | 2,716 | 20.0 | 4.0 | 2.0 | 0.68 |
| 5.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14598 | 53 | 39 | 67 | 19.7 | 1,218 | 9.0 | 3.0 | 2.0 | 0.36 |
| 5.0 | rule list: lowest free disk share, own naming | 14598 | 20 | 12 | 29 | 7.4 | 664 | 4.9 | 3.5 | 0.0 | 0.14 |
| 5.0 | random list (expected value) | 14598 | 6 |  |  | 2.1 | 294 |  |  |  | 0.04 |

### Stale-data check 10 Oct

Naming (right issue in the PC's top 3 / first):

| method | scope | tickets | hours | tickets_without_resolved_time | top3_tickets | top3_lo | top3_hi | top3_pct | top3_hours | first_tickets | first_pct | first_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 273 | 10,649 | 17 | 244 | 214 | 280 | 89.4 | 9,798 | 169 | 61.9 | 7,333 |
| direct | outside Slow | 133 | 4,453 | 7 | 106 | 86 | 125 | 79.7 | 3,863 | 41 | 30.8 | 1,998 |
| best simple rule: the PC's last 3 issues | all | 273 | 10,649 | 17 | 203 | 176 | 234 | 74.4 | 7,259 | 154 | 56.4 | 6,800 |
| best simple rule: the PC's last 3 issues | outside Slow | 133 | 4,453 | 7 | 65 | 48 | 82 | 48.9 | 1,324 | 22 | 16.5 | 899 |

Lists (alerts = list share of the PCs scored that Saturday):

| list_pct | method | alerts_per_week | tickets_predicted | lo | hi | pct_of_base_tickets | hours_predicted | pct_of_base_hours | median_days_of_warning | tickets_predicted_without_resolved_time | alerts followed by a predicted ticket % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | frozen list (direct model) | 293 | 18 | 10 | 27 | 6.6 | 331 | 3.1 | 4.0 | 0.0 | 5.8 |
| 0.1 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 293 | 12 | 5 | 21 | 4.4 | 834 | 7.8 | 5.0 | 0.0 | 3.41 |
| 0.1 | rule list: lowest free disk share, own naming | 293 | 0 | 0 | 0 | 0.0 | 0 | 0.0 |  | 0.0 | 0.0 |
| 0.1 | random list (expected value) | 293 | 0 |  |  | 0.0 | 5 |  |  |  | 0.04 |
| 0.25 | frozen list (direct model) | 733 | 41 | 28 | 56 | 15.0 | 579 | 5.4 | 4.0 | 0.0 | 5.05 |
| 0.25 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 733 | 18 | 9 | 28 | 6.6 | 1,124 | 10.6 | 5.0 | 0.0 | 2.18 |
| 0.25 | rule list: lowest free disk share, own naming | 733 | 0 | 0 | 0 | 0.0 | 0 | 0.0 |  | 0.0 | 0.0 |
| 0.25 | random list (expected value) | 733 | 0 |  |  | 0.1 | 11 |  |  |  | 0.04 |
| 1.0 | frozen list (direct model) | 2932 | 79 | 63 | 99 | 28.9 | 1,408 | 13.2 | 4.0 | 0.0 | 2.52 |
| 1.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2932 | 44 | 31 | 59 | 16.1 | 1,658 | 15.6 | 4.0 | 0.0 | 1.36 |
| 1.0 | rule list: lowest free disk share, own naming | 2932 | 7 | 3 | 12 | 2.6 | 594 | 5.6 | 5.0 | 0.0 | 0.24 |
| 1.0 | random list (expected value) | 2932 | 1 |  |  | 0.4 | 46 |  |  |  | 0.04 |
| 5.0 | frozen list (direct model) | 14660 | 113 | 92 | 137 | 41.4 | 2,939 | 27.6 | 4.0 | 2.0 | 0.74 |
| 5.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14660 | 54 | 39 | 69 | 19.8 | 2,016 | 18.9 | 4.0 | 0.0 | 0.34 |
| 5.0 | rule list: lowest free disk share, own naming | 14660 | 24 | 15 | 34 | 8.8 | 1,482 | 13.9 | 4.0 | 1.0 | 0.16 |
| 5.0 | random list (expected value) | 14660 | 6 |  |  | 2.1 | 228 |  |  |  | 0.04 |

### Validation, hygiene + battery cut 5 days

Naming (right issue in the PC's top 3 / first):

| method | scope | tickets | hours | tickets_without_resolved_time | top3_tickets | top3_lo | top3_hi | top3_pct | top3_hours | first_tickets | first_pct | first_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 1346 | 107,866 | 38 | 1,137 | 1,067 | 1,215 | 84.5 | 84,928 | 771 | 57.3 | 49,380 |
| direct | outside Slow | 713 | 72,250 | 28 | 510 | 465 | 558 | 71.5 | 49,968 | 251 | 35.2 | 22,373 |
| best simple rule: the PC's last 3 issues | all | 1346 | 107,866 | 38 | 981 | 917 | 1,048 | 72.9 | 48,604 | 708 | 52.6 | 38,399 |
| best simple rule: the PC's last 3 issues | outside Slow | 713 | 72,250 | 28 | 353 | 314 | 395 | 49.5 | 13,626 | 117 | 16.4 | 4,223 |

Lists (alerts = list share of the PCs scored that Saturday):

| list_pct | method | alerts_per_week | tickets_predicted | lo | hi | pct_of_base_tickets | hours_predicted | pct_of_base_hours | median_days_of_warning | tickets_predicted_without_resolved_time | alerts followed by a predicted ticket % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | frozen list (direct model) | 289 | 74 | 54 | 98 | 5.5 | 618 | 0.6 | 3.0 | 0.0 | 4.42 |
| 0.1 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 289 | 59 | 42 | 79 | 4.4 | 1,244 | 1.2 | 3.0 | 0.0 | 3.73 |
| 0.1 | rule list: lowest free disk share, own naming | 289 | 3 | 0 | 7 | 0.2 | 656 | 0.6 | 2.0 | 0.0 | 0.21 |
| 0.1 | random list (expected value) | 289 | 1 |  |  | 0.0 | 43 |  |  |  | 0.04 |
| 0.25 | frozen list (direct model) | 723 | 147 | 118 | 178 | 10.9 | 1,376 | 1.3 | 3.0 | 1.0 | 3.62 |
| 0.25 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 723 | 96 | 74 | 120 | 7.1 | 1,873 | 1.7 | 4.0 | 2.0 | 2.49 |
| 0.25 | rule list: lowest free disk share, own naming | 723 | 7 | 2 | 13 | 0.5 | 934 | 0.9 | 3.0 | 0.0 | 0.19 |
| 0.25 | random list (expected value) | 723 | 1 |  |  | 0.1 | 108 |  |  |  | 0.04 |
| 1.0 | frozen list (direct model) | 2892 | 341 | 300 | 387 | 25.3 | 6,039 | 5.6 | 3.0 | 2.0 | 2.12 |
| 1.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2892 | 210 | 178 | 244 | 15.6 | 6,533 | 6.1 | 3.0 | 5.0 | 1.33 |
| 1.0 | rule list: lowest free disk share, own naming | 2892 | 25 | 16 | 36 | 1.9 | 1,781 | 1.7 | 4.0 | 0.0 | 0.17 |
| 1.0 | random list (expected value) | 2892 | 5 |  |  | 0.4 | 433 |  |  |  | 0.04 |
| 5.0 | frozen list (direct model) | 14461 | 559 | 509 | 616 | 41.5 | 19,097 | 17.7 | 4.0 | 7.0 | 0.72 |
| 5.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14461 | 298 | 262 | 339 | 22.1 | 9,720 | 9.0 | 3.0 | 8.0 | 0.38 |
| 5.0 | rule list: lowest free disk share, own naming | 14461 | 95 | 76 | 118 | 7.1 | 5,302 | 4.9 | 4.0 | 0.0 | 0.12 |
| 5.0 | random list (expected value) | 14461 | 27 |  |  | 2.0 | 2,167 |  |  |  | 0.04 |

### Validation, hygiene + battery cut 12 days

Naming (right issue in the PC's top 3 / first):

| method | scope | tickets | hours | tickets_without_resolved_time | top3_tickets | top3_lo | top3_hi | top3_pct | top3_hours | first_tickets | first_pct | first_hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 1346 | 107,866 | 38 | 1,135 | 1,066 | 1,211 | 84.3 | 84,127 | 772 | 57.4 | 48,759 |
| direct | outside Slow | 713 | 72,250 | 28 | 508 | 463 | 557 | 71.2 | 49,167 | 250 | 35.1 | 21,751 |
| best simple rule: the PC's last 3 issues | all | 1346 | 107,866 | 38 | 981 | 917 | 1,048 | 72.9 | 48,604 | 708 | 52.6 | 38,399 |
| best simple rule: the PC's last 3 issues | outside Slow | 713 | 72,250 | 28 | 353 | 314 | 395 | 49.5 | 13,626 | 117 | 16.4 | 4,223 |

Lists (alerts = list share of the PCs scored that Saturday):

| list_pct | method | alerts_per_week | tickets_predicted | lo | hi | pct_of_base_tickets | hours_predicted | pct_of_base_hours | median_days_of_warning | tickets_predicted_without_resolved_time | alerts followed by a predicted ticket % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | frozen list (direct model) | 289 | 74 | 54 | 98 | 5.5 | 618 | 0.6 | 3.0 | 0.0 | 4.42 |
| 0.1 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 289 | 59 | 42 | 79 | 4.4 | 1,244 | 1.2 | 3.0 | 0.0 | 3.73 |
| 0.1 | rule list: lowest free disk share, own naming | 289 | 3 | 0 | 7 | 0.2 | 656 | 0.6 | 2.0 | 0.0 | 0.21 |
| 0.1 | random list (expected value) | 289 | 1 |  |  | 0.0 | 43 |  |  |  | 0.04 |
| 0.25 | frozen list (direct model) | 723 | 147 | 118 | 178 | 10.9 | 1,376 | 1.3 | 3.0 | 1.0 | 3.62 |
| 0.25 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 723 | 96 | 74 | 120 | 7.1 | 1,873 | 1.7 | 4.0 | 2.0 | 2.49 |
| 0.25 | rule list: lowest free disk share, own naming | 723 | 7 | 2 | 13 | 0.5 | 934 | 0.9 | 3.0 | 0.0 | 0.19 |
| 0.25 | random list (expected value) | 723 | 1 |  |  | 0.1 | 108 |  |  |  | 0.04 |
| 1.0 | frozen list (direct model) | 2892 | 341 | 300 | 387 | 25.3 | 6,039 | 5.6 | 3.0 | 2.0 | 2.12 |
| 1.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2892 | 210 | 178 | 244 | 15.6 | 6,533 | 6.1 | 3.0 | 5.0 | 1.33 |
| 1.0 | rule list: lowest free disk share, own naming | 2892 | 25 | 16 | 36 | 1.9 | 1,781 | 1.7 | 4.0 | 0.0 | 0.17 |
| 1.0 | random list (expected value) | 2892 | 5 |  |  | 0.4 | 433 |  |  |  | 0.04 |
| 5.0 | frozen list (direct model) | 14461 | 558 | 509 | 614 | 41.5 | 19,097 | 17.7 | 4.0 | 7.0 | 0.72 |
| 5.0 | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14461 | 298 | 262 | 339 | 22.1 | 9,720 | 9.0 | 3.0 | 8.0 | 0.38 |
| 5.0 | rule list: lowest free disk share, own naming | 14461 | 95 | 76 | 118 | 7.1 | 5,302 | 4.9 | 4.0 | 0.0 | 0.12 |
| 5.0 | random list (expected value) | 14461 | 27 |  |  | 2.0 | 2,167 |  |  |  | 0.04 |

## By issue: ROC-AUC (all PCs scored, issue not already open)

| issue | val | test (3 Sat) | 19+26 Sep | 3 Oct | 10 Oct | val cut 5 | val cut 12 |
|---|---|---|---|---|---|---|---|
| Battery / charger | 0.929 | 0.866 | 0.853 | 0.878 | 0.921 | 0.929 | 0.929 |
| Boot / power | 0.847 | 0.831 | 0.847 | 0.865 | 0.853 | 0.848 | 0.847 |
| Crash / blue screen / restart | 0.831 | 0.824 | 0.806 | 0.84 | 0.776 | 0.831 | 0.829 |
| Disk space / storage | 0.906 | 0.899 | 0.887 | 0.913 | 0.9 | 0.906 | 0.906 |
| Driver reinstall | 0.931 | 0.919 | 0.919 | 0.89 | 0.961 | 0.931 | 0.932 |
| Freezing / hanging | 0.724 | 0.773 | 0.754 | 0.634 | 0.765 | 0.717 | 0.714 |
| Slow / unresponsive | 0.898 | 0.881 | 0.879 | 0.834 | 0.855 | 0.898 | 0.898 |
| Wi-Fi | 0.839 | 0.844 | 0.817 | 0.849 | 0.753 | 0.838 | 0.839 |

## By issue: tickets under their first issue (n) and % predicted on the 1.0% list

| issue | n val | n test (3 Sat) | n 19+26 Sep | n 3 Oct | n 10 Oct | n val cut 5 | n val cut 12 | % val | % test (3 Sat) | % 19+26 Sep | % 3 Oct | % 10 Oct | % val cut 5 | % val cut 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Battery / charger | 21 | 9 | 8 | 4 | 6 | 21 | 21 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Boot / power | 76 | 36 | 22 | 17 | 14 | 76 | 76 | 6.6 | 11.1 | 18.2 | 5.9 | 7.1 | 6.6 | 6.6 |
| Crash / blue screen / restart | 75 | 28 | 23 | 11 | 8 | 75 | 75 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Disk space / storage | 163 | 89 | 60 | 49 | 43 | 163 | 163 | 46.6 | 43.8 | 41.7 | 49.0 | 41.9 | 46.6 | 46.6 |
| Driver reinstall | 225 | 72 | 48 | 22 | 39 | 225 | 225 | 36.4 | 15.3 | 18.8 | 18.2 | 74.4 | 36.4 | 36.4 |
| Freezing / hanging | 99 | 29 | 17 | 30 | 17 | 99 | 99 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Slow / unresponsive | 633 | 455 | 300 | 131 | 140 | 633 | 633 | 28.1 | 27.9 | 29.0 | 21.4 | 22.1 | 28.1 | 28.1 |
| Wi-Fi | 54 | 29 | 15 | 5 | 6 | 54 | 54 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

## By issue: tickets under their first issue (n) and % predicted on the 5.0% list

| issue | n val | n test (3 Sat) | n 19+26 Sep | n 3 Oct | n 10 Oct | n val cut 5 | n val cut 12 | % val | % test (3 Sat) | % 19+26 Sep | % 3 Oct | % 10 Oct | % val cut 5 | % val cut 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Battery / charger | 21 | 9 | 8 | 4 | 6 | 21 | 21 | 14.3 | 33.3 | 25.0 | 0.0 | 33.3 | 14.3 | 14.3 |
| Boot / power | 76 | 36 | 22 | 17 | 14 | 76 | 76 | 15.8 | 13.9 | 22.7 | 5.9 | 7.1 | 15.8 | 14.5 |
| Crash / blue screen / restart | 75 | 28 | 23 | 11 | 8 | 75 | 75 | 9.3 | 10.7 | 8.7 | 27.3 | 12.5 | 9.3 | 9.3 |
| Disk space / storage | 163 | 89 | 60 | 49 | 43 | 163 | 163 | 63.2 | 52.8 | 50.0 | 65.3 | 58.1 | 63.2 | 63.2 |
| Driver reinstall | 225 | 72 | 48 | 22 | 39 | 225 | 225 | 56.0 | 33.3 | 31.2 | 36.4 | 76.9 | 56.0 | 56.4 |
| Freezing / hanging | 99 | 29 | 17 | 30 | 17 | 99 | 99 | 2.0 | 0.0 | 0.0 | 0.0 | 11.8 | 1.0 | 1.0 |
| Slow / unresponsive | 633 | 455 | 300 | 131 | 140 | 633 | 633 | 48.5 | 49.9 | 50.7 | 43.5 | 37.1 | 48.3 | 48.2 |
| Wi-Fi | 54 | 29 | 15 | 5 | 6 | 54 | 54 | 1.9 | 0.0 | 0.0 | 0.0 | 0.0 | 1.9 | 1.9 |

## By issue: right issue in the PC's top 3, % of tickets under that first issue

| issue | val | test (3 Sat) | 19+26 Sep | 3 Oct | 10 Oct | val cut 5 | val cut 12 |
|---|---|---|---|---|---|---|---|
| Battery / charger | 61.9 | 55.6 | 50.0 | 0.0 | 66.7 | 61.9 | 61.9 |
| Boot / power | 43.4 | 27.8 | 31.8 | 41.2 | 57.1 | 43.4 | 42.1 |
| Crash / blue screen / restart | 62.7 | 64.3 | 56.5 | 63.6 | 75.0 | 62.7 | 62.7 |
| Disk space / storage | 81.0 | 79.8 | 78.3 | 83.7 | 88.4 | 81.0 | 80.4 |
| Driver reinstall | 91.1 | 81.9 | 83.3 | 77.3 | 92.3 | 91.6 | 92.4 |
| Freezing / hanging | 78.8 | 79.3 | 82.4 | 86.7 | 76.5 | 72.7 | 70.7 |
| Slow / unresponsive | 99.1 | 99.1 | 99.3 | 100.0 | 98.6 | 99.1 | 99.1 |
| Wi-Fi | 14.8 | 10.3 | 13.3 | 20.0 | 16.7 | 13.0 | 13.0 |

## Block 2: right fix type and right team in the top 3 (saved rankers, history-only graph, no family links on test)

Ticket counts:

| item | v2_validation_nofam | test (3 Sat) | 19+26 Sep | 3 Oct | 10 Oct |
|---|---|---|---|---|---|
| tickets of the 8 issues opened day 1-7 after a Saturday of the period | 1784 | 1001 | 659 | 356 | 352 |
| of them scorable by the direct model (the PC was scored that Saturday) | 1346 | 747 | 493 | 269 | 273 |
| with a resolved time | 1728 | 965 | 630 | 331 | 330 |
| with a known fix type (close note, one of the 41 kept types) | 1259 | 688 | 445 | 257 | 252 |
| with a known fix type, without the 9 note-only types | 922 | 532 | 341 | 171 | 192 |
| with a known team (resolved, assignment group) | 1728 | 965 | 630 | 331 | 330 |
| known team outside the 205 saved teams (never a hit) | 1 | 6 | 3 | 3 | 1 |

Given the issue (the ticket's first issue), right label in the top 3, % [95%]. B1 popularity, B2 issue + hardware model, B3 the PC's own last label, PRH walk alone, LTRH ranker with graph:

| set | target | tickets | subset | B1 | B2 | B3 | PRH | LTRH |
|---|---|---|---|---|---|---|---|---|
| Validation (no family links, like the test) | right fix type | 1259 | all tickets with a known label | 34.7 [32.1, 37.6] | 48.7 [45.9, 51.5] | 48.2 [45.6, 51.1] | 48.8 [46.2, 51.5] | 53.4 [50.5, 56.1] |
| Validation (no family links, like the test) | right fix type | 922 | real fixes only (9 note-only types out) | 28.6 [25.6, 31.7] | 43.6 [40.5, 46.7] | 43.9 [40.7, 47.1] | 43.9 [40.6, 47.2] | 47.2 [43.8, 50.4] |
| Validation (no family links, like the test) | right team | 1728 | all tickets with a known label | 43.2 [40.8, 45.9] | 68.8 [66.1, 71.1] | 69.8 [67.6, 72.0] | 70.5 [68.3, 72.7] | 73.4 [71.3, 75.7] |
| Validation (stored family scores, as 21-L) | right fix type | 1259 | all tickets with a known label | 34.7 [32.1, 37.6] | 48.7 [45.9, 51.5] | 48.2 [45.6, 51.1] | 48.8 [46.1, 51.5] | 53.5 [50.7, 56.3] |
| Validation (stored family scores, as 21-L) | right fix type | 922 | real fixes only (9 note-only types out) | 28.6 [25.6, 31.7] | 43.6 [40.5, 46.7] | 43.9 [40.7, 47.1] | 43.8 [40.5, 47.1] | 47.3 [44.0, 50.5] |
| Validation (stored family scores, as 21-L) | right team | 1728 | all tickets with a known label | 43.2 [40.8, 45.9] | 68.8 [66.1, 71.1] | 69.8 [67.6, 72.0] | 70.5 [68.2, 72.6] | 73.4 [71.2, 75.6] |
| PRIMARY TEST 12, 19, 26 Sep | right fix type | 688 | all tickets with a known label | 34.3 [30.3, 38.4] | 47.7 [44.0, 51.4] | 46.7 [42.9, 50.4] | 43.9 [39.5, 47.9] | 46.8 [42.6, 50.8] |
| PRIMARY TEST 12, 19, 26 Sep | right fix type | 532 | real fixes only (9 note-only types out) | 31.0 [26.7, 35.6] | 42.7 [38.3, 46.8] | 42.7 [38.0, 47.4] | 37.6 [32.5, 42.3] | 40.8 [35.7, 45.6] |
| PRIMARY TEST 12, 19, 26 Sep | right team | 965 | all tickets with a known label | 36.3 [33.0, 39.8] | 67.5 [64.0, 70.6] | 68.1 [64.8, 71.2] | 69.0 [66.0, 72.2] | 69.7 [66.7, 72.9] |
| Overlap check 19 + 26 Sep | right fix type | 445 | all tickets with a known label | 35.3 [30.5, 40.3] | 49.9 [45.0, 54.7] | 49.0 [43.9, 54.3] | 46.7 [41.5, 52.3] | 48.8 [43.6, 53.9] |
| Overlap check 19 + 26 Sep | right fix type | 341 | real fixes only (9 note-only types out) | 32.3 [27.1, 37.7] | 45.2 [39.3, 50.7] | 45.5 [39.0, 51.7] | 40.5 [33.5, 47.8] | 43.4 [37.2, 50.3] |
| Overlap check 19 + 26 Sep | right team | 630 | all tickets with a known label | 37.1 [32.9, 41.1] | 68.7 [64.8, 72.5] | 69.4 [65.4, 73.1] | 70.6 [66.9, 74.1] | 70.3 [66.4, 73.7] |
| Stale-data check 3 Oct | right fix type | 257 | all tickets with a known label | 31.5 [25.9, 37.5] | 53.7 [47.9, 59.6] | 52.1 [46.4, 58.2] | 53.3 [47.5, 59.2] | 52.5 [46.6, 58.4] |
| Stale-data check 3 Oct | right fix type | 171 | real fixes only (9 note-only types out) | 25.1 [18.7, 31.6] | 42.1 [35.1, 49.4] | 42.1 [35.4, 49.3] | 39.8 [32.5, 47.2] | 42.1 [35.3, 49.5] |
| Stale-data check 3 Oct | right team | 331 | all tickets with a known label | 48.0 [42.5, 54.1] | 67.1 [61.8, 72.4] | 69.2 [64.3, 74.7] | 75.2 [70.6, 79.7] | 73.1 [68.4, 77.7] |
| Stale-data check 10 Oct | right fix type | 252 | all tickets with a known label | 39.7 [33.3, 45.6] | 52.0 [45.8, 58.4] | 51.6 [45.5, 58.1] | 50.0 [43.7, 56.3] | 55.6 [49.0, 62.2] |
| Stale-data check 10 Oct | right fix type | 192 | real fixes only (9 note-only types out) | 39.1 [31.9, 46.1] | 52.1 [45.0, 59.3] | 52.1 [44.7, 59.3] | 47.9 [40.9, 55.2] | 55.7 [48.7, 63.4] |
| Stale-data check 10 Oct | right team | 330 | all tickets with a known label | 48.5 [43.0, 54.5] | 67.3 [61.9, 72.4] | 70.0 [64.7, 74.9] | 71.8 [67.2, 76.4] | 73.6 [69.1, 78.3] |

Paired differences (ranker minus reference), points:

| set | target | subset | ranker minus | points [95%] |
|---|---|---|---|---|
| Validation (no family links, like the test) | right fix type | all tickets with a known label | B3 | +5.2 [+3.2, +7.2] |
| Validation (no family links, like the test) | right fix type | all tickets with a known label | B1 | +18.7 [+15.5, +21.6] |
| Validation (no family links, like the test) | right fix type | real fixes only (9 note-only types out) | B3 | +3.3 [+0.9, +5.6] |
| Validation (no family links, like the test) | right fix type | real fixes only (9 note-only types out) | B1 | +18.5 [+14.6, +22.3] |
| Validation (no family links, like the test) | right team | all tickets with a known label | B3 | +3.6 [+2.2, +4.9] |
| Validation (no family links, like the test) | right team | all tickets with a known label | B1 | +30.2 [+27.6, +32.6] |
| Validation (stored family scores, as 21-L) | right fix type | all tickets with a known label | B3 | +5.3 [+3.3, +7.3] |
| Validation (stored family scores, as 21-L) | right fix type | all tickets with a known label | B1 | +18.8 [+15.6, +21.8] |
| Validation (stored family scores, as 21-L) | right fix type | real fixes only (9 note-only types out) | B3 | +3.4 [+0.9, +5.8] |
| Validation (stored family scores, as 21-L) | right fix type | real fixes only (9 note-only types out) | B1 | +18.7 [+14.8, +22.3] |
| Validation (stored family scores, as 21-L) | right team | all tickets with a known label | B3 | +3.5 [+2.2, +4.8] |
| Validation (stored family scores, as 21-L) | right team | all tickets with a known label | B1 | +30.2 [+27.6, +32.6] |
| PRIMARY TEST 12, 19, 26 Sep | right fix type | all tickets with a known label | B3 | +0.1 [-2.3, +2.6] |
| PRIMARY TEST 12, 19, 26 Sep | right fix type | all tickets with a known label | B1 | +12.5 [+7.2, +17.9] |
| PRIMARY TEST 12, 19, 26 Sep | right fix type | real fixes only (9 note-only types out) | B3 | -1.9 [-4.9, +0.7] |
| PRIMARY TEST 12, 19, 26 Sep | right fix type | real fixes only (9 note-only types out) | B1 | +9.8 [+3.1, +16.6] |
| PRIMARY TEST 12, 19, 26 Sep | right team | all tickets with a known label | B3 | +1.7 [-0.2, +3.5] |
| PRIMARY TEST 12, 19, 26 Sep | right team | all tickets with a known label | B1 | +33.5 [+30.1, +36.7] |
| Overlap check 19 + 26 Sep | right fix type | all tickets with a known label | B3 | -0.2 [-3.7, +3.1] |
| Overlap check 19 + 26 Sep | right fix type | all tickets with a known label | B1 | +13.5 [+6.5, +20.5] |
| Overlap check 19 + 26 Sep | right fix type | real fixes only (9 note-only types out) | B3 | -2.1 [-5.8, +1.8] |
| Overlap check 19 + 26 Sep | right fix type | real fixes only (9 note-only types out) | B1 | +11.1 [+2.5, +20.2] |
| Overlap check 19 + 26 Sep | right team | all tickets with a known label | B3 | +1.0 [-1.3, +3.1] |
| Overlap check 19 + 26 Sep | right team | all tickets with a known label | B1 | +33.2 [+29.5, +37.3] |
| Stale-data check 3 Oct | right fix type | all tickets with a known label | B3 | +0.4 [-3.7, +4.7] |
| Stale-data check 3 Oct | right fix type | all tickets with a known label | B1 | +21.0 [+14.2, +27.6] |
| Stale-data check 3 Oct | right fix type | real fixes only (9 note-only types out) | B3 | +0.0 [-4.2, +4.8] |
| Stale-data check 3 Oct | right fix type | real fixes only (9 note-only types out) | B1 | +17.0 [+7.7, +26.0] |
| Stale-data check 3 Oct | right team | all tickets with a known label | B3 | +3.9 [+0.9, +7.0] |
| Stale-data check 3 Oct | right team | all tickets with a known label | B1 | +25.1 [+19.7, +30.3] |
| Stale-data check 10 Oct | right fix type | all tickets with a known label | B3 | +4.0 [-0.5, +8.6] |
| Stale-data check 10 Oct | right fix type | all tickets with a known label | B1 | +15.9 [+8.7, +23.1] |
| Stale-data check 10 Oct | right fix type | real fixes only (9 note-only types out) | B3 | +3.6 [-1.3, +8.6] |
| Stale-data check 10 Oct | right fix type | real fixes only (9 note-only types out) | B1 | +16.7 [+8.6, +24.7] |
| Stale-data check 10 Oct | right team | all tickets with a known label | B3 | +3.6 [+0.9, +6.6] |
| Stale-data check 10 Oct | right team | all tickets with a known label | B1 | +25.2 [+19.7, +30.7] |

End to end on the frozen direct list (the ticket counts only when the PC is on the list, a ticket issue is in the PC's top 3 issues and the ranker's top 3 for that (PC, issue, Saturday) holds the label):

| set | list % | target | subset | base | predicted | method | right (issue and label) [95%] | hours | right tickets without hours |
|---|---|---|---|---|---|---|---|---|---|
| Validation (no family links, like the test) | 0.1 | right fix type | all tickets with a known label | 1346 | 71 | B1 | 38 (2.8% of base) [26, 52] | 545 | 0 |
| Validation (no family links, like the test) | 0.1 | right fix type | all tickets with a known label | 1346 | 71 | B3 | 58 (4.3% of base) [42, 78] | 560 | 0 |
| Validation (no family links, like the test) | 0.1 | right fix type | all tickets with a known label | 1346 | 71 | LTRH | 56 (4.2% of base) [40, 76] | 559 | 0 |
| Validation (no family links, like the test) | 0.1 | right fix type | real fixes only (9 note-only types out) | 1346 | 71 | B1 | 19 (1.4% of base) [10, 29] | 8 | 0 |
| Validation (no family links, like the test) | 0.1 | right fix type | real fixes only (9 note-only types out) | 1346 | 71 | B3 | 38 (2.8% of base) [24, 55] | 20 | 0 |
| Validation (no family links, like the test) | 0.1 | right fix type | real fixes only (9 note-only types out) | 1346 | 71 | LTRH | 36 (2.7% of base) [22, 53] | 19 | 0 |
| Validation (no family links, like the test) | 0.1 | right team | all tickets with a known label | 1346 | 71 | B1 | 53 (3.9% of base) [37, 71] | 559 | 0 |
| Validation (no family links, like the test) | 0.1 | right team | all tickets with a known label | 1346 | 71 | B3 | 71 (5.3% of base) [52, 94] | 566 | 0 |
| Validation (no family links, like the test) | 0.1 | right team | all tickets with a known label | 1346 | 71 | LTRH | 71 (5.3% of base) [52, 94] | 566 | 0 |
| Validation (no family links, like the test) | 0.25 | right fix type | all tickets with a known label | 1346 | 145 | B1 | 76 (5.6% of base) [57, 97] | 1,328 | 0 |
| Validation (no family links, like the test) | 0.25 | right fix type | all tickets with a known label | 1346 | 145 | B3 | 107 (7.9% of base) [83, 131] | 1,349 | 0 |
| Validation (no family links, like the test) | 0.25 | right fix type | all tickets with a known label | 1346 | 145 | LTRH | 109 (8.1% of base) [85, 136] | 1,350 | 0 |
| Validation (no family links, like the test) | 0.25 | right fix type | real fixes only (9 note-only types out) | 1346 | 145 | B1 | 30 (2.2% of base) [19, 42] | 14 | 0 |
| Validation (no family links, like the test) | 0.25 | right fix type | real fixes only (9 note-only types out) | 1346 | 145 | B3 | 60 (4.5% of base) [42, 79] | 31 | 0 |
| Validation (no family links, like the test) | 0.25 | right fix type | real fixes only (9 note-only types out) | 1346 | 145 | LTRH | 62 (4.6% of base) [44, 83] | 32 | 0 |
| Validation (no family links, like the test) | 0.25 | right team | all tickets with a known label | 1346 | 145 | B1 | 107 (7.9% of base) [84, 132] | 1,353 | 0 |
| Validation (no family links, like the test) | 0.25 | right team | all tickets with a known label | 1346 | 145 | B3 | 144 (10.7% of base) [116, 175] | 1,370 | 0 |
| Validation (no family links, like the test) | 0.25 | right team | all tickets with a known label | 1346 | 145 | LTRH | 144 (10.7% of base) [116, 175] | 1,370 | 0 |
| Validation (no family links, like the test) | 1.0 | right fix type | all tickets with a known label | 1346 | 341 | B1 | 148 (11.0% of base) [124, 178] | 2,464 | 0 |
| Validation (no family links, like the test) | 1.0 | right fix type | all tickets with a known label | 1346 | 341 | B3 | 216 (16.0% of base) [186, 254] | 2,831 | 0 |
| Validation (no family links, like the test) | 1.0 | right fix type | all tickets with a known label | 1346 | 341 | LTRH | 225 (16.7% of base) [193, 262] | 2,858 | 0 |
| Validation (no family links, like the test) | 1.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 341 | B1 | 80 (5.9% of base) [62, 101] | 534 | 0 |
| Validation (no family links, like the test) | 1.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 341 | B3 | 145 (10.8% of base) [119, 174] | 850 | 0 |
| Validation (no family links, like the test) | 1.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 341 | LTRH | 153 (11.4% of base) [125, 183] | 853 | 0 |
| Validation (no family links, like the test) | 1.0 | right team | all tickets with a known label | 1346 | 341 | B1 | 207 (15.4% of base) [177, 243] | 3,774 | 0 |
| Validation (no family links, like the test) | 1.0 | right team | all tickets with a known label | 1346 | 341 | B3 | 329 (24.4% of base) [288, 375] | 5,387 | 0 |
| Validation (no family links, like the test) | 1.0 | right team | all tickets with a known label | 1346 | 341 | LTRH | 332 (24.7% of base) [291, 379] | 5,409 | 0 |
| Validation (no family links, like the test) | 5.0 | right fix type | all tickets with a known label | 1346 | 561 | B1 | 205 (15.2% of base) [175, 238] | 5,716 | 0 |
| Validation (no family links, like the test) | 5.0 | right fix type | all tickets with a known label | 1346 | 561 | B3 | 285 (21.2% of base) [248, 326] | 6,251 | 0 |
| Validation (no family links, like the test) | 5.0 | right fix type | all tickets with a known label | 1346 | 561 | LTRH | 303 (22.5% of base) [265, 344] | 6,821 | 0 |
| Validation (no family links, like the test) | 5.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 561 | B1 | 119 (8.8% of base) [96, 144] | 1,862 | 0 |
| Validation (no family links, like the test) | 5.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 561 | B3 | 194 (14.4% of base) [163, 228] | 2,318 | 0 |
| Validation (no family links, like the test) | 5.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 561 | LTRH | 209 (15.5% of base) [176, 244] | 2,862 | 0 |
| Validation (no family links, like the test) | 5.0 | right team | all tickets with a known label | 1346 | 561 | B1 | 286 (21.2% of base) [251, 327] | 8,770 | 0 |
| Validation (no family links, like the test) | 5.0 | right team | all tickets with a known label | 1346 | 561 | B3 | 482 (35.8% of base) [436, 536] | 14,431 | 0 |
| Validation (no family links, like the test) | 5.0 | right team | all tickets with a known label | 1346 | 561 | LTRH | 486 (36.1% of base) [440, 540] | 14,035 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right fix type | all tickets with a known label | 1346 | 71 | B1 | 38 (2.8% of base) [26, 52] | 545 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right fix type | all tickets with a known label | 1346 | 71 | B3 | 58 (4.3% of base) [42, 78] | 560 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right fix type | all tickets with a known label | 1346 | 71 | LTRH | 56 (4.2% of base) [40, 76] | 559 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right fix type | real fixes only (9 note-only types out) | 1346 | 71 | B1 | 19 (1.4% of base) [10, 29] | 8 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right fix type | real fixes only (9 note-only types out) | 1346 | 71 | B3 | 38 (2.8% of base) [24, 55] | 20 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right fix type | real fixes only (9 note-only types out) | 1346 | 71 | LTRH | 36 (2.7% of base) [22, 53] | 19 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right team | all tickets with a known label | 1346 | 71 | B1 | 53 (3.9% of base) [37, 71] | 559 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right team | all tickets with a known label | 1346 | 71 | B3 | 71 (5.3% of base) [52, 94] | 566 | 0 |
| Validation (stored family scores, as 21-L) | 0.1 | right team | all tickets with a known label | 1346 | 71 | LTRH | 71 (5.3% of base) [52, 94] | 566 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right fix type | all tickets with a known label | 1346 | 145 | B1 | 76 (5.6% of base) [57, 97] | 1,328 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right fix type | all tickets with a known label | 1346 | 145 | B3 | 107 (7.9% of base) [83, 131] | 1,349 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right fix type | all tickets with a known label | 1346 | 145 | LTRH | 109 (8.1% of base) [85, 136] | 1,350 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right fix type | real fixes only (9 note-only types out) | 1346 | 145 | B1 | 30 (2.2% of base) [19, 42] | 14 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right fix type | real fixes only (9 note-only types out) | 1346 | 145 | B3 | 60 (4.5% of base) [42, 79] | 31 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right fix type | real fixes only (9 note-only types out) | 1346 | 145 | LTRH | 62 (4.6% of base) [44, 83] | 32 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right team | all tickets with a known label | 1346 | 145 | B1 | 107 (7.9% of base) [84, 132] | 1,353 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right team | all tickets with a known label | 1346 | 145 | B3 | 144 (10.7% of base) [116, 175] | 1,370 | 0 |
| Validation (stored family scores, as 21-L) | 0.25 | right team | all tickets with a known label | 1346 | 145 | LTRH | 144 (10.7% of base) [116, 175] | 1,370 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right fix type | all tickets with a known label | 1346 | 341 | B1 | 148 (11.0% of base) [124, 178] | 2,464 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right fix type | all tickets with a known label | 1346 | 341 | B3 | 216 (16.0% of base) [186, 254] | 2,831 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right fix type | all tickets with a known label | 1346 | 341 | LTRH | 225 (16.7% of base) [193, 262] | 2,858 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 341 | B1 | 80 (5.9% of base) [62, 101] | 534 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 341 | B3 | 145 (10.8% of base) [119, 174] | 850 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 341 | LTRH | 153 (11.4% of base) [125, 183] | 853 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right team | all tickets with a known label | 1346 | 341 | B1 | 207 (15.4% of base) [177, 243] | 3,774 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right team | all tickets with a known label | 1346 | 341 | B3 | 329 (24.4% of base) [288, 375] | 5,387 | 0 |
| Validation (stored family scores, as 21-L) | 1.0 | right team | all tickets with a known label | 1346 | 341 | LTRH | 332 (24.7% of base) [291, 379] | 5,409 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right fix type | all tickets with a known label | 1346 | 561 | B1 | 205 (15.2% of base) [175, 238] | 5,716 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right fix type | all tickets with a known label | 1346 | 561 | B3 | 285 (21.2% of base) [248, 326] | 6,251 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right fix type | all tickets with a known label | 1346 | 561 | LTRH | 303 (22.5% of base) [265, 344] | 6,821 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 561 | B1 | 119 (8.8% of base) [96, 144] | 1,862 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 561 | B3 | 194 (14.4% of base) [163, 228] | 2,318 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right fix type | real fixes only (9 note-only types out) | 1346 | 561 | LTRH | 209 (15.5% of base) [176, 244] | 2,862 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right team | all tickets with a known label | 1346 | 561 | B1 | 286 (21.2% of base) [251, 327] | 8,770 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right team | all tickets with a known label | 1346 | 561 | B3 | 482 (35.8% of base) [436, 536] | 14,431 | 0 |
| Validation (stored family scores, as 21-L) | 5.0 | right team | all tickets with a known label | 1346 | 561 | LTRH | 486 (36.1% of base) [440, 540] | 14,035 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right fix type | all tickets with a known label | 747 | 22 | B1 | 14 (1.9% of base) [7, 22] | 202 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right fix type | all tickets with a known label | 747 | 22 | B3 | 13 (1.7% of base) [6, 21] | 191 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right fix type | all tickets with a known label | 747 | 22 | LTRH | 11 (1.5% of base) [5, 18] | 189 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right fix type | real fixes only (9 note-only types out) | 747 | 22 | B1 | 5 (0.7% of base) [1, 10] | 14 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right fix type | real fixes only (9 note-only types out) | 747 | 22 | B3 | 4 (0.5% of base) [1, 8] | 2 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right fix type | real fixes only (9 note-only types out) | 747 | 22 | LTRH | 2 (0.3% of base) [0, 5] | 0 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right team | all tickets with a known label | 747 | 22 | B1 | 11 (1.5% of base) [5, 18] | 189 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right team | all tickets with a known label | 747 | 22 | B3 | 22 (2.9% of base) [13, 32] | 207 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right team | all tickets with a known label | 747 | 22 | LTRH | 22 (2.9% of base) [13, 32] | 207 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right fix type | all tickets with a known label | 747 | 77 | B1 | 35 (4.7% of base) [23, 48] | 310 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right fix type | all tickets with a known label | 747 | 77 | B3 | 45 (6.0% of base) [32, 59] | 308 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right fix type | all tickets with a known label | 747 | 77 | LTRH | 44 (5.9% of base) [31, 58] | 308 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right fix type | real fixes only (9 note-only types out) | 747 | 77 | B1 | 18 (2.4% of base) [10, 27] | 22 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right fix type | real fixes only (9 note-only types out) | 747 | 77 | B3 | 28 (3.7% of base) [18, 40] | 20 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right fix type | real fixes only (9 note-only types out) | 747 | 77 | LTRH | 27 (3.6% of base) [17, 39] | 20 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right team | all tickets with a known label | 747 | 77 | B1 | 47 (6.3% of base) [34, 62] | 314 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right team | all tickets with a known label | 747 | 77 | B3 | 77 (10.3% of base) [60, 95] | 341 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right team | all tickets with a known label | 747 | 77 | LTRH | 76 (10.2% of base) [59, 94] | 341 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right fix type | all tickets with a known label | 747 | 181 | B1 | 87 (11.6% of base) [68, 108] | 1,677 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right fix type | all tickets with a known label | 747 | 181 | B3 | 93 (12.4% of base) [74, 115] | 1,889 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right fix type | all tickets with a known label | 747 | 181 | LTRH | 92 (12.3% of base) [73, 113] | 1,894 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right fix type | real fixes only (9 note-only types out) | 747 | 181 | B1 | 50 (6.7% of base) [36, 65] | 987 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right fix type | real fixes only (9 note-only types out) | 747 | 181 | B3 | 56 (7.5% of base) [41, 72] | 1,199 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right fix type | real fixes only (9 note-only types out) | 747 | 181 | LTRH | 55 (7.4% of base) [40, 71] | 1,204 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right team | all tickets with a known label | 747 | 181 | B1 | 93 (12.4% of base) [74, 117] | 1,500 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right team | all tickets with a known label | 747 | 181 | B3 | 172 (23.0% of base) [146, 203] | 2,853 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right team | all tickets with a known label | 747 | 181 | LTRH | 173 (23.2% of base) [146, 203] | 3,069 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right fix type | all tickets with a known label | 747 | 309 | B1 | 117 (15.7% of base) [96, 141] | 1,909 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right fix type | all tickets with a known label | 747 | 309 | B3 | 134 (17.9% of base) [111, 160] | 3,507 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right fix type | all tickets with a known label | 747 | 309 | LTRH | 134 (17.9% of base) [111, 160] | 3,192 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right fix type | real fixes only (9 note-only types out) | 747 | 309 | B1 | 74 (9.9% of base) [57, 92] | 1,066 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right fix type | real fixes only (9 note-only types out) | 747 | 309 | B3 | 89 (11.9% of base) [70, 110] | 2,362 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right fix type | real fixes only (9 note-only types out) | 747 | 309 | LTRH | 90 (12.0% of base) [71, 111] | 2,346 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right team | all tickets with a known label | 747 | 309 | B1 | 128 (17.1% of base) [106, 154] | 2,126 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right team | all tickets with a known label | 747 | 309 | B3 | 265 (35.5% of base) [233, 305] | 6,042 | 0 |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right team | all tickets with a known label | 747 | 309 | LTRH | 268 (35.9% of base) [235, 307] | 6,249 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right fix type | all tickets with a known label | 493 | 13 | B1 | 10 (2.0% of base) [4, 17] | 151 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right fix type | all tickets with a known label | 493 | 13 | B3 | 9 (1.8% of base) [3, 16] | 140 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right fix type | all tickets with a known label | 493 | 13 | LTRH | 7 (1.4% of base) [2, 13] | 138 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right fix type | real fixes only (9 note-only types out) | 493 | 13 | B1 | 4 (0.8% of base) [1, 8] | 13 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right fix type | real fixes only (9 note-only types out) | 493 | 13 | B3 | 3 (0.6% of base) [0, 6] | 2 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right fix type | real fixes only (9 note-only types out) | 493 | 13 | LTRH | 1 (0.2% of base) [0, 3] | 0 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right team | all tickets with a known label | 493 | 13 | B1 | 7 (1.4% of base) [2, 13] | 138 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right team | all tickets with a known label | 493 | 13 | B3 | 13 (2.6% of base) [6, 21] | 153 | 0 |
| Overlap check 19 + 26 Sep | 0.1 | right team | all tickets with a known label | 493 | 13 | LTRH | 13 (2.6% of base) [6, 21] | 153 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right fix type | all tickets with a known label | 493 | 49 | B1 | 21 (4.3% of base) [13, 31] | 185 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right fix type | all tickets with a known label | 493 | 49 | B3 | 30 (6.1% of base) [20, 41] | 182 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right fix type | all tickets with a known label | 493 | 49 | LTRH | 28 (5.7% of base) [18, 39] | 181 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right fix type | real fixes only (9 note-only types out) | 493 | 49 | B1 | 12 (2.4% of base) [6, 20] | 18 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right fix type | real fixes only (9 note-only types out) | 493 | 49 | B3 | 21 (4.3% of base) [12, 30] | 16 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right fix type | real fixes only (9 note-only types out) | 493 | 49 | LTRH | 19 (3.9% of base) [10, 28] | 14 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right team | all tickets with a known label | 493 | 49 | B1 | 29 (5.9% of base) [19, 42] | 185 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right team | all tickets with a known label | 493 | 49 | B3 | 49 (9.9% of base) [35, 65] | 207 | 0 |
| Overlap check 19 + 26 Sep | 0.25 | right team | all tickets with a known label | 493 | 49 | LTRH | 48 (9.7% of base) [35, 64] | 206 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right fix type | all tickets with a known label | 493 | 125 | B1 | 59 (12.0% of base) [45, 76] | 804 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right fix type | all tickets with a known label | 493 | 125 | B3 | 65 (13.2% of base) [49, 83] | 566 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right fix type | all tickets with a known label | 493 | 125 | LTRH | 63 (12.8% of base) [46, 81] | 571 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right fix type | real fixes only (9 note-only types out) | 493 | 125 | B1 | 35 (7.1% of base) [24, 47] | 279 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right fix type | real fixes only (9 note-only types out) | 493 | 125 | B3 | 41 (8.3% of base) [28, 54] | 41 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right fix type | real fixes only (9 note-only types out) | 493 | 125 | LTRH | 39 (7.9% of base) [26, 52] | 45 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right team | all tickets with a known label | 493 | 125 | B1 | 66 (13.4% of base) [49, 85] | 723 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right team | all tickets with a known label | 493 | 125 | B3 | 119 (24.1% of base) [95, 143] | 1,249 | 0 |
| Overlap check 19 + 26 Sep | 1.0 | right team | all tickets with a known label | 493 | 125 | LTRH | 119 (24.1% of base) [95, 143] | 1,104 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right fix type | all tickets with a known label | 493 | 206 | B1 | 81 (16.4% of base) [64, 100] | 981 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right fix type | all tickets with a known label | 493 | 206 | B3 | 91 (18.5% of base) [72, 112] | 1,096 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right fix type | all tickets with a known label | 493 | 206 | LTRH | 90 (18.3% of base) [70, 110] | 803 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right fix type | real fixes only (9 note-only types out) | 493 | 206 | B1 | 52 (10.5% of base) [39, 68] | 325 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right fix type | real fixes only (9 note-only types out) | 493 | 206 | B3 | 61 (12.4% of base) [45, 77] | 142 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right fix type | real fixes only (9 note-only types out) | 493 | 206 | LTRH | 61 (12.4% of base) [45, 78] | 147 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right team | all tickets with a known label | 493 | 206 | B1 | 90 (18.3% of base) [70, 112] | 1,296 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right team | all tickets with a known label | 493 | 206 | B3 | 181 (36.7% of base) [153, 211] | 3,233 | 0 |
| Overlap check 19 + 26 Sep | 5.0 | right team | all tickets with a known label | 493 | 206 | LTRH | 180 (36.5% of base) [153, 211] | 3,076 | 0 |
| Stale-data check 3 Oct | 0.1 | right fix type | all tickets with a known label | 269 | 14 | B1 | 8 (3.0% of base) [3, 14] | 98 | 0 |
| Stale-data check 3 Oct | 0.1 | right fix type | all tickets with a known label | 269 | 14 | B3 | 9 (3.3% of base) [4, 15] | 99 | 0 |
| Stale-data check 3 Oct | 0.1 | right fix type | all tickets with a known label | 269 | 14 | LTRH | 9 (3.3% of base) [4, 15] | 99 | 0 |
| Stale-data check 3 Oct | 0.1 | right fix type | real fixes only (9 note-only types out) | 269 | 14 | B1 | 2 (0.7% of base) [0, 5] | 1 | 0 |
| Stale-data check 3 Oct | 0.1 | right fix type | real fixes only (9 note-only types out) | 269 | 14 | B3 | 3 (1.1% of base) [0, 7] | 1 | 0 |
| Stale-data check 3 Oct | 0.1 | right fix type | real fixes only (9 note-only types out) | 269 | 14 | LTRH | 3 (1.1% of base) [0, 7] | 1 | 0 |
| Stale-data check 3 Oct | 0.1 | right team | all tickets with a known label | 269 | 14 | B1 | 10 (3.7% of base) [4, 17] | 269 | 0 |
| Stale-data check 3 Oct | 0.1 | right team | all tickets with a known label | 269 | 14 | B3 | 14 (5.2% of base) [7, 22] | 270 | 0 |
| Stale-data check 3 Oct | 0.1 | right team | all tickets with a known label | 269 | 14 | LTRH | 14 (5.2% of base) [7, 22] | 270 | 0 |
| Stale-data check 3 Oct | 0.25 | right fix type | all tickets with a known label | 269 | 23 | B1 | 12 (4.5% of base) [6, 19] | 156 | 0 |
| Stale-data check 3 Oct | 0.25 | right fix type | all tickets with a known label | 269 | 23 | B3 | 13 (4.8% of base) [7, 20] | 157 | 0 |
| Stale-data check 3 Oct | 0.25 | right fix type | all tickets with a known label | 269 | 23 | LTRH | 14 (5.2% of base) [7, 21] | 157 | 0 |
| Stale-data check 3 Oct | 0.25 | right fix type | real fixes only (9 note-only types out) | 269 | 23 | B1 | 2 (0.7% of base) [0, 5] | 1 | 0 |
| Stale-data check 3 Oct | 0.25 | right fix type | real fixes only (9 note-only types out) | 269 | 23 | B3 | 3 (1.1% of base) [0, 7] | 1 | 0 |
| Stale-data check 3 Oct | 0.25 | right fix type | real fixes only (9 note-only types out) | 269 | 23 | LTRH | 4 (1.5% of base) [1, 8] | 2 | 0 |
| Stale-data check 3 Oct | 0.25 | right team | all tickets with a known label | 269 | 23 | B1 | 17 (6.3% of base) [10, 25] | 328 | 0 |
| Stale-data check 3 Oct | 0.25 | right team | all tickets with a known label | 269 | 23 | B3 | 22 (8.2% of base) [14, 32] | 330 | 0 |
| Stale-data check 3 Oct | 0.25 | right team | all tickets with a known label | 269 | 23 | LTRH | 23 (8.6% of base) [14, 33] | 331 | 0 |
| Stale-data check 3 Oct | 1.0 | right fix type | all tickets with a known label | 269 | 57 | B1 | 30 (11.2% of base) [20, 41] | 379 | 0 |
| Stale-data check 3 Oct | 1.0 | right fix type | all tickets with a known label | 269 | 57 | B3 | 35 (13.0% of base) [24, 46] | 668 | 0 |
| Stale-data check 3 Oct | 1.0 | right fix type | all tickets with a known label | 269 | 57 | LTRH | 35 (13.0% of base) [24, 47] | 401 | 0 |
| Stale-data check 3 Oct | 1.0 | right fix type | real fixes only (9 note-only types out) | 269 | 57 | B1 | 7 (2.6% of base) [2, 12] | 7 | 0 |
| Stale-data check 3 Oct | 1.0 | right fix type | real fixes only (9 note-only types out) | 269 | 57 | B3 | 12 (4.5% of base) [6, 19] | 296 | 0 |
| Stale-data check 3 Oct | 1.0 | right fix type | real fixes only (9 note-only types out) | 269 | 57 | LTRH | 12 (4.5% of base) [6, 19] | 29 | 0 |
| Stale-data check 3 Oct | 1.0 | right team | all tickets with a known label | 269 | 57 | B1 | 42 (15.6% of base) [30, 55] | 555 | 0 |
| Stale-data check 3 Oct | 1.0 | right team | all tickets with a known label | 269 | 57 | B3 | 56 (20.8% of base) [42, 71] | 870 | 0 |
| Stale-data check 3 Oct | 1.0 | right team | all tickets with a known label | 269 | 57 | LTRH | 57 (21.2% of base) [43, 73] | 871 | 0 |
| Stale-data check 3 Oct | 5.0 | right fix type | all tickets with a known label | 269 | 101 | B1 | 44 (16.4% of base) [31, 57] | 662 | 0 |
| Stale-data check 3 Oct | 5.0 | right fix type | all tickets with a known label | 269 | 101 | B3 | 56 (20.8% of base) [41, 71] | 1,808 | 0 |
| Stale-data check 3 Oct | 5.0 | right fix type | all tickets with a known label | 269 | 101 | LTRH | 55 (20.4% of base) [41, 69] | 1,200 | 0 |
| Stale-data check 3 Oct | 5.0 | right fix type | real fixes only (9 note-only types out) | 269 | 101 | B1 | 14 (5.2% of base) [7, 22] | 199 | 0 |
| Stale-data check 3 Oct | 5.0 | right fix type | real fixes only (9 note-only types out) | 269 | 101 | B3 | 25 (9.3% of base) [15, 35] | 983 | 0 |
| Stale-data check 3 Oct | 5.0 | right fix type | real fixes only (9 note-only types out) | 269 | 101 | LTRH | 25 (9.3% of base) [16, 35] | 738 | 0 |
| Stale-data check 3 Oct | 5.0 | right team | all tickets with a known label | 269 | 101 | B1 | 64 (23.8% of base) [50, 81] | 1,438 | 0 |
| Stale-data check 3 Oct | 5.0 | right team | all tickets with a known label | 269 | 101 | B3 | 85 (31.6% of base) [67, 103] | 2,351 | 0 |
| Stale-data check 3 Oct | 5.0 | right team | all tickets with a known label | 269 | 101 | LTRH | 87 (32.3% of base) [70, 106] | 2,466 | 0 |
| Stale-data check 10 Oct | 0.1 | right fix type | all tickets with a known label | 273 | 18 | B1 | 13 (4.8% of base) [6, 20] | 114 | 0 |
| Stale-data check 10 Oct | 0.1 | right fix type | all tickets with a known label | 273 | 18 | B3 | 14 (5.1% of base) [7, 22] | 157 | 0 |
| Stale-data check 10 Oct | 0.1 | right fix type | all tickets with a known label | 273 | 18 | LTRH | 13 (4.8% of base) [6, 20] | 114 | 0 |
| Stale-data check 10 Oct | 0.1 | right fix type | real fixes only (9 note-only types out) | 273 | 18 | B1 | 9 (3.3% of base) [3, 15] | 9 | 0 |
| Stale-data check 10 Oct | 0.1 | right fix type | real fixes only (9 note-only types out) | 273 | 18 | B3 | 9 (3.3% of base) [4, 15] | 9 | 0 |
| Stale-data check 10 Oct | 0.1 | right fix type | real fixes only (9 note-only types out) | 273 | 18 | LTRH | 9 (3.3% of base) [4, 15] | 9 | 0 |
| Stale-data check 10 Oct | 0.1 | right team | all tickets with a known label | 273 | 18 | B1 | 16 (5.9% of base) [8, 25] | 330 | 0 |
| Stale-data check 10 Oct | 0.1 | right team | all tickets with a known label | 273 | 18 | B3 | 18 (6.6% of base) [10, 27] | 331 | 0 |
| Stale-data check 10 Oct | 0.1 | right team | all tickets with a known label | 273 | 18 | LTRH | 18 (6.6% of base) [10, 27] | 331 | 0 |
| Stale-data check 10 Oct | 0.25 | right fix type | all tickets with a known label | 273 | 41 | B1 | 26 (9.5% of base) [16, 37] | 147 | 0 |
| Stale-data check 10 Oct | 0.25 | right fix type | all tickets with a known label | 273 | 41 | B3 | 30 (11.0% of base) [20, 42] | 191 | 0 |
| Stale-data check 10 Oct | 0.25 | right fix type | all tickets with a known label | 273 | 41 | LTRH | 29 (10.6% of base) [19, 41] | 148 | 0 |
| Stale-data check 10 Oct | 0.25 | right fix type | real fixes only (9 note-only types out) | 273 | 41 | B1 | 18 (6.6% of base) [10, 27] | 15 | 0 |
| Stale-data check 10 Oct | 0.25 | right fix type | real fixes only (9 note-only types out) | 273 | 41 | B3 | 21 (7.7% of base) [12, 31] | 16 | 0 |
| Stale-data check 10 Oct | 0.25 | right fix type | real fixes only (9 note-only types out) | 273 | 41 | LTRH | 21 (7.7% of base) [12, 31] | 16 | 0 |
| Stale-data check 10 Oct | 0.25 | right team | all tickets with a known label | 273 | 41 | B1 | 35 (12.8% of base) [24, 48] | 577 | 0 |
| Stale-data check 10 Oct | 0.25 | right team | all tickets with a known label | 273 | 41 | B3 | 41 (15.0% of base) [28, 56] | 579 | 0 |
| Stale-data check 10 Oct | 0.25 | right team | all tickets with a known label | 273 | 41 | LTRH | 41 (15.0% of base) [28, 56] | 579 | 0 |
| Stale-data check 10 Oct | 1.0 | right fix type | all tickets with a known label | 273 | 79 | B1 | 48 (17.6% of base) [35, 62] | 518 | 0 |
| Stale-data check 10 Oct | 1.0 | right fix type | all tickets with a known label | 273 | 79 | B3 | 53 (19.4% of base) [39, 68] | 677 | 0 |
| Stale-data check 10 Oct | 1.0 | right fix type | all tickets with a known label | 273 | 79 | LTRH | 55 (20.1% of base) [40, 69] | 732 | 0 |
| Stale-data check 10 Oct | 1.0 | right fix type | real fixes only (9 note-only types out) | 273 | 79 | B1 | 36 (13.2% of base) [24, 49] | 250 | 0 |
| Stale-data check 10 Oct | 1.0 | right fix type | real fixes only (9 note-only types out) | 273 | 79 | B3 | 40 (14.7% of base) [28, 53] | 365 | 0 |
| Stale-data check 10 Oct | 1.0 | right fix type | real fixes only (9 note-only types out) | 273 | 79 | LTRH | 43 (15.8% of base) [30, 55] | 463 | 0 |
| Stale-data check 10 Oct | 1.0 | right team | all tickets with a known label | 273 | 79 | B1 | 61 (22.3% of base) [46, 79] | 955 | 0 |
| Stale-data check 10 Oct | 1.0 | right team | all tickets with a known label | 273 | 79 | B3 | 75 (27.5% of base) [58, 94] | 1,090 | 0 |
| Stale-data check 10 Oct | 1.0 | right team | all tickets with a known label | 273 | 79 | LTRH | 75 (27.5% of base) [58, 94] | 1,090 | 0 |
| Stale-data check 10 Oct | 5.0 | right fix type | all tickets with a known label | 273 | 113 | B1 | 62 (22.7% of base) [47, 79] | 999 | 0 |
| Stale-data check 10 Oct | 5.0 | right fix type | all tickets with a known label | 273 | 113 | B3 | 67 (24.5% of base) [52, 83] | 1,683 | 0 |
| Stale-data check 10 Oct | 5.0 | right fix type | all tickets with a known label | 273 | 113 | LTRH | 71 (26.0% of base) [55, 87] | 1,739 | 0 |
| Stale-data check 10 Oct | 5.0 | right fix type | real fixes only (9 note-only types out) | 273 | 113 | B1 | 45 (16.5% of base) [32, 60] | 645 | 0 |
| Stale-data check 10 Oct | 5.0 | right fix type | real fixes only (9 note-only types out) | 273 | 113 | B3 | 50 (18.3% of base) [37, 64] | 1,340 | 0 |
| Stale-data check 10 Oct | 5.0 | right fix type | real fixes only (9 note-only types out) | 273 | 113 | LTRH | 55 (20.1% of base) [41, 70] | 1,439 | 0 |
| Stale-data check 10 Oct | 5.0 | right team | all tickets with a known label | 273 | 113 | B1 | 78 (28.6% of base) [61, 97] | 2,096 | 0 |
| Stale-data check 10 Oct | 5.0 | right team | all tickets with a known label | 273 | 113 | B3 | 100 (36.6% of base) [81, 122] | 2,514 | 0 |
| Stale-data check 10 Oct | 5.0 | right team | all tickets with a known label | 273 | 113 | LTRH | 101 (37.0% of base) [82, 124] | 2,515 | 0 |

End to end, paired difference ranker minus B3:

| set | list % | target | subset | ranker minus B3, tickets [95%] |
|---|---|---|---|---|
| Validation (no family links, like the test) | 0.1 | right fix type | all tickets with a known label | -2 [-5, +0] |
| Validation (no family links, like the test) | 0.1 | right fix type | real fixes only (9 note-only types out) | -2 [-5, +0] |
| Validation (no family links, like the test) | 0.1 | right team | all tickets with a known label | +0 [+0, +0] |
| Validation (no family links, like the test) | 0.25 | right fix type | all tickets with a known label | +2 [-4, +10] |
| Validation (no family links, like the test) | 0.25 | right fix type | real fixes only (9 note-only types out) | +2 [-4, +10] |
| Validation (no family links, like the test) | 0.25 | right team | all tickets with a known label | +0 [+0, +0] |
| Validation (no family links, like the test) | 1.0 | right fix type | all tickets with a known label | +9 [+0, +18] |
| Validation (no family links, like the test) | 1.0 | right fix type | real fixes only (9 note-only types out) | +8 [-1, +18] |
| Validation (no family links, like the test) | 1.0 | right team | all tickets with a known label | +3 [-1, +8] |
| Validation (no family links, like the test) | 5.0 | right fix type | all tickets with a known label | +18 [+5, +30] |
| Validation (no family links, like the test) | 5.0 | right fix type | real fixes only (9 note-only types out) | +15 [+3, +27] |
| Validation (no family links, like the test) | 5.0 | right team | all tickets with a known label | +4 [-6, +14] |
| Validation (stored family scores, as 21-L) | 0.1 | right fix type | all tickets with a known label | -2 [-5, +0] |
| Validation (stored family scores, as 21-L) | 0.1 | right fix type | real fixes only (9 note-only types out) | -2 [-5, +0] |
| Validation (stored family scores, as 21-L) | 0.1 | right team | all tickets with a known label | +0 [+0, +0] |
| Validation (stored family scores, as 21-L) | 0.25 | right fix type | all tickets with a known label | +2 [-4, +10] |
| Validation (stored family scores, as 21-L) | 0.25 | right fix type | real fixes only (9 note-only types out) | +2 [-4, +10] |
| Validation (stored family scores, as 21-L) | 0.25 | right team | all tickets with a known label | +0 [+0, +0] |
| Validation (stored family scores, as 21-L) | 1.0 | right fix type | all tickets with a known label | +9 [+0, +18] |
| Validation (stored family scores, as 21-L) | 1.0 | right fix type | real fixes only (9 note-only types out) | +8 [-1, +18] |
| Validation (stored family scores, as 21-L) | 1.0 | right team | all tickets with a known label | +3 [-1, +8] |
| Validation (stored family scores, as 21-L) | 5.0 | right fix type | all tickets with a known label | +18 [+5, +30] |
| Validation (stored family scores, as 21-L) | 5.0 | right fix type | real fixes only (9 note-only types out) | +15 [+3, +27] |
| Validation (stored family scores, as 21-L) | 5.0 | right team | all tickets with a known label | +4 [-6, +14] |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right fix type | all tickets with a known label | -2 [-5, +0] |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right fix type | real fixes only (9 note-only types out) | -2 [-5, +0] |
| PRIMARY TEST 12, 19, 26 Sep | 0.1 | right team | all tickets with a known label | +0 [+0, +0] |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right fix type | all tickets with a known label | -1 [-7, +5] |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right fix type | real fixes only (9 note-only types out) | -1 [-7, +5] |
| PRIMARY TEST 12, 19, 26 Sep | 0.25 | right team | all tickets with a known label | -1 [-3, +0] |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right fix type | all tickets with a known label | -1 [-7, +6] |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right fix type | real fixes only (9 note-only types out) | -1 [-7, +6] |
| PRIMARY TEST 12, 19, 26 Sep | 1.0 | right team | all tickets with a known label | +1 [-3, +6] |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right fix type | all tickets with a known label | +0 [-8, +8] |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right fix type | real fixes only (9 note-only types out) | +1 [-7, +9] |
| PRIMARY TEST 12, 19, 26 Sep | 5.0 | right team | all tickets with a known label | +3 [-5, +11] |
| Overlap check 19 + 26 Sep | 0.1 | right fix type | all tickets with a known label | -2 [-5, +0] |
| Overlap check 19 + 26 Sep | 0.1 | right fix type | real fixes only (9 note-only types out) | -2 [-5, +0] |
| Overlap check 19 + 26 Sep | 0.1 | right team | all tickets with a known label | +0 [+0, +0] |
| Overlap check 19 + 26 Sep | 0.25 | right fix type | all tickets with a known label | -2 [-7, +4] |
| Overlap check 19 + 26 Sep | 0.25 | right fix type | real fixes only (9 note-only types out) | -2 [-7, +4] |
| Overlap check 19 + 26 Sep | 0.25 | right team | all tickets with a known label | -1 [-3, +0] |
| Overlap check 19 + 26 Sep | 1.0 | right fix type | all tickets with a known label | -2 [-8, +5] |
| Overlap check 19 + 26 Sep | 1.0 | right fix type | real fixes only (9 note-only types out) | -2 [-8, +5] |
| Overlap check 19 + 26 Sep | 1.0 | right team | all tickets with a known label | +0 [-4, +4] |
| Overlap check 19 + 26 Sep | 5.0 | right fix type | all tickets with a known label | -1 [-8, +6] |
| Overlap check 19 + 26 Sep | 5.0 | right fix type | real fixes only (9 note-only types out) | +0 [-6, +7] |
| Overlap check 19 + 26 Sep | 5.0 | right team | all tickets with a known label | -1 [-7, +6] |
| Stale-data check 3 Oct | 0.1 | right fix type | all tickets with a known label | +0 [+0, +0] |
| Stale-data check 3 Oct | 0.1 | right fix type | real fixes only (9 note-only types out) | +0 [+0, +0] |
| Stale-data check 3 Oct | 0.1 | right team | all tickets with a known label | +0 [+0, +0] |
| Stale-data check 3 Oct | 0.25 | right fix type | all tickets with a known label | +1 [+0, +3] |
| Stale-data check 3 Oct | 0.25 | right fix type | real fixes only (9 note-only types out) | +1 [+0, +3] |
| Stale-data check 3 Oct | 0.25 | right team | all tickets with a known label | +1 [+0, +3] |
| Stale-data check 3 Oct | 1.0 | right fix type | all tickets with a known label | +0 [-3, +3] |
| Stale-data check 3 Oct | 1.0 | right fix type | real fixes only (9 note-only types out) | +0 [-3, +3] |
| Stale-data check 3 Oct | 1.0 | right team | all tickets with a known label | +1 [+0, +3] |
| Stale-data check 3 Oct | 5.0 | right fix type | all tickets with a known label | -1 [-6, +3] |
| Stale-data check 3 Oct | 5.0 | right fix type | real fixes only (9 note-only types out) | +0 [-4, +4] |
| Stale-data check 3 Oct | 5.0 | right team | all tickets with a known label | +2 [+0, +5] |
| Stale-data check 10 Oct | 0.1 | right fix type | all tickets with a known label | -1 [-3, +0] |
| Stale-data check 10 Oct | 0.1 | right fix type | real fixes only (9 note-only types out) | +0 [+0, +0] |
| Stale-data check 10 Oct | 0.1 | right team | all tickets with a known label | +0 [+0, +0] |
| Stale-data check 10 Oct | 0.25 | right fix type | all tickets with a known label | -1 [-3, +0] |
| Stale-data check 10 Oct | 0.25 | right fix type | real fixes only (9 note-only types out) | +0 [+0, +0] |
| Stale-data check 10 Oct | 0.25 | right team | all tickets with a known label | +0 [+0, +0] |
| Stale-data check 10 Oct | 1.0 | right fix type | all tickets with a known label | +2 [-2, +6] |
| Stale-data check 10 Oct | 1.0 | right fix type | real fixes only (9 note-only types out) | +3 [+0, +7] |
| Stale-data check 10 Oct | 1.0 | right team | all tickets with a known label | +0 [+0, +0] |
| Stale-data check 10 Oct | 5.0 | right fix type | all tickets with a known label | +4 [+0, +9] |
| Stale-data check 10 Oct | 5.0 | right fix type | real fixes only (9 note-only types out) | +5 [+1, +10] |
| Stale-data check 10 Oct | 5.0 | right team | all tickets with a known label | +1 [-2, +5] |
