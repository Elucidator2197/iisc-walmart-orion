# ALLPC_DROP_V1: why naming fell from 21h to 21i (diagnostic, step 21i-D)

Written for the project owner. Company data only: no PC name, serial, user name, ticket number or ticket text. No BigQuery, no new pull, the final test W38-W42 not read (tickets after Fri 18 Sep are dropped when read). At most 4 workers; free disk stayed above 12 GB. The current choice (XGBoost step-16, inputs A4, 43-day window, 1-day gap, 7-day label, 20 healthy rows per case, isotonic on the last 4 training weeks) is fitted four times on the **same frame rows and the same three checks** (W28-W31, W32-W34, W35-W37; rolling folds), all PCs. What changes between the versions is only the issue definition: **V1** the 21h rules (`issue_rules.py`, before C1-C10) and its 8 issues; **V2** the new rules (C1-C10) for the same 8 issues; **V3** the new rules for 10 issues (the 8 + Component failure + Windows OS issue); **V4** the current 11 issues (V3 + Network connectivity). For each version the labels, the issues fitted and offered, the open-issue mask and the HISTORY inputs are rebuilt from that version's own tickets; the frame rows (PC-Saturdays), the weights, the other inputs and the PCs are the same. V4 rebuilt exactly the stored labels, open mask and history inputs and reproduced the current choice (see the check below). The calibrated per-issue scores of every version and fold are kept in `results/allpc_drop_v1/scores/`.

**Reproduction check.** V4: 3307 of 4,650 scored tickets right in the top 3 (current choice: 3,307 of 4,650); right first 1936 (1,936); 1% fleet list 473 (473). Difference +0, inside the limit of 20.

## Table 1. The four versions, all PCs

Tickets scored = tickets of the version's issues whose PC had a scored row on the ticket's alert Saturday (the same PC-Saturdays in every version). 'Right in top 3' = an issue of the ticket is among the three highest calibrated chances of the PC's row (issues the PC had open are not offered); 'right first' = the highest. '% of hours named right' = hours of the tickets right in the top 3 / hours of the scored tickets. Caught = the weekly Saturday list flagged the PC with the named issue among the ticket's issues: **fleet list** = one issue per PC, **share per issue** = the per-issue lists of 21b (each issue gets a share of the budget from its training yield). The 21h rows are the numbers reported then (one split, validation W32-W36); 21h's list was the share-per-issue list.

| version | tickets scored | right in top 3 | % | right first | % | % of hours named right | caught 1% (fleet list) | caught 5% (fleet list) | caught 1% (share per issue) | caught 5% (share per issue) |
|---|---|---|---|---|---|---|---|---|---|---|
| 21h as reported: Windows only, 8 issues, one split W32-W36 | 1,359 | 1,158 | 85.2% | 786 | 57.8% | not kept | not kept | not kept | 264 (19.4%) | 462 (34.0%) |
| 21h as reported: all PCs, 8 issues, one split W32-W36 | 1,673 | 1,386 | 82.8% | 927 | 55.4% | not kept | not kept | not kept | 291 (17.4%) | 497 (29.7%) |
| V1 old rules, 8 issues (21h) | 3,383 | 2,785 | 82.3% | 1,767 | 52.2% | 77.9% | 488 (14.4%) | 815 (24.1%) | 457 (13.5%) | 840 (24.8%) |
| V2 new rules, the same 8 | 3,461 | 2,819 | 81.5% | 1,791 | 51.7% | 78.1% | 463 (13.4%) | 820 (23.7%) | 460 (13.3%) | 851 (24.6%) |
| V3 new rules, 10 issues | 4,213 | 3,174 | 75.3% | 1,877 | 44.6% | 68.6% | 457 (10.8%) | 798 (18.9%) | 413 (9.8%) | 833 (19.8%) |
| V4 new rules, 11 issues (current) | 4,650 | 3,307 | 71.1% | 1,936 | 41.6% | 62.1% | 473 (10.2%) | 818 (17.6%) | 427 (9.2%) | 867 (18.6%) |

## Table 2. The four versions, Windows PCs only

| version | tickets scored | right in top 3 | % | right first | % | % of hours named right | caught 1% (fleet list) | caught 5% (fleet list) | caught 1% (share per issue) | caught 5% (share per issue) |
|---|---|---|---|---|---|---|---|---|---|---|
| 21h as reported: Windows only, 8 issues, one split W32-W36 | 1,359 | 1,158 | 85.2% | 786 | 57.8% | not kept | not kept | not kept | 264 (19.4%) | 462 (34.0%) |
| V1 old rules, 8 issues (21h) | 2,758 | 2,334 | 84.6% | 1,513 | 54.9% | 78.6% | 473 (17.2%) | 783 (28.4%) | 452 (16.4%) | 815 (29.6%) |
| V2 new rules, the same 8 | 2,797 | 2,342 | 83.7% | 1,504 | 53.8% | 78.3% | 445 (15.9%) | 787 (28.1%) | 441 (15.8%) | 819 (29.3%) |
| V3 new rules, 10 issues | 3,362 | 2,552 | 75.9% | 1,542 | 45.9% | 69.5% | 439 (13.1%) | 747 (22.2%) | 405 (12.0%) | 807 (24.0%) |
| V4 new rules, 11 issues (current) | 3,684 | 2,672 | 72.5% | 1,606 | 43.6% | 62.4% | 454 (12.3%) | 769 (20.9%) | 408 (11.1%) | 834 (22.6%) |

## Table 3. Hours behind the percentages (all PCs; hours = resolved minus opened, uncapped; mean = total / tickets with a resolved time)

| version | scored tickets | no resolved time | total hours | mean | median (half resolved within) | right in top 3: tickets | no resolved | total hours | mean | median | % of the hours |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 old rules, 8 issues (21h) | 3,383 | 69 | 212,507 | 64.12 | 1.06 | 2,785 | 43 | 165,624 | 60.40 | 0.98 | 77.9% |
| V2 new rules, the same 8 | 3,461 | 70 | 215,294 | 63.49 | 1.04 | 2,819 | 38 | 168,091 | 60.44 | 0.96 | 78.1% |
| V3 new rules, 10 issues | 4,213 | 78 | 241,360 | 58.37 | 1.17 | 3,174 | 39 | 165,612 | 52.83 | 1.10 | 68.6% |
| V4 new rules, 11 issues (current) | 4,650 | 89 | 269,428 | 59.07 | 1.23 | 3,307 | 37 | 167,362 | 51.18 | 1.10 | 62.1% |

## Table 4. By check (all PCs): the weeks

| version | check | tickets scored | right in top 3 | right first | caught 1% (fleet) | caught 5% (fleet) |
|---|---|---|---|---|---|---|
| V1 old rules, 8 issues (21h) | W28-W31 | 1,566 | 81.0% | 48.5% | 205 (13.1%) | 351 (22.4%) |
| V1 old rules, 8 issues (21h) | W32-W34 | 918 | 83.6% | 54.0% | 124 (13.5%) | 222 (24.2%) |
| V1 old rules, 8 issues (21h) | W35-W37 | 899 | 83.3% | 56.8% | 159 (17.7%) | 242 (26.9%) |
| V2 new rules, the same 8 | W28-W31 | 1,584 | 80.8% | 48.5% | 187 (11.8%) | 351 (22.2%) |
| V2 new rules, the same 8 | W32-W34 | 951 | 82.1% | 51.8% | 121 (12.7%) | 224 (23.6%) |
| V2 new rules, the same 8 | W35-W37 | 926 | 81.9% | 57.1% | 155 (16.7%) | 245 (26.5%) |
| V3 new rules, 10 issues | W28-W31 | 1,922 | 73.6% | 41.4% | 186 (9.7%) | 345 (18.0%) |
| V3 new rules, 10 issues | W32-W34 | 1,176 | 76.3% | 45.2% | 122 (10.4%) | 218 (18.5%) |
| V3 new rules, 10 issues | W35-W37 | 1,115 | 77.4% | 49.2% | 149 (13.4%) | 235 (21.1%) |
| V4 new rules, 11 issues (current) | W28-W31 | 2,101 | 69.6% | 39.5% | 186 (8.9%) | 342 (16.3%) |
| V4 new rules, 11 issues (current) | W32-W34 | 1,302 | 72.5% | 42.3% | 135 (10.4%) | 229 (17.6%) |
| V4 new rules, 11 issues (current) | W35-W37 | 1,247 | 72.2% | 44.5% | 152 (12.2%) | 247 (19.8%) |

## Table 5. Per issue

A ticket that fits several issues is counted under each issue it fits, so the rows add to more than the tickets scored. 'Issue in top 3' = that issue itself is among the three highest chances of the PC's row; 'caught' = the fleet list flagged the PC with that issue named.

**V1 old rules, 8 issues (21h), all PCs**

| issue (a ticket counts under every issue it fits) | tickets scored | issue in top 3 | % | issue first | % | caught 1% (fleet, named issue) | caught 5% (fleet, named issue) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,697 | 1,677 | 98.8% | 1,286 | 75.8% | 348 (20.5%) | 597 (35.2%) |
| Driver reinstall | 577 | 523 | 90.6% | 188 | 32.6% | 60 (10.4%) | 72 (12.5%) |
| Crash / blue screen / restart | 304 | 112 | 36.8% | 6 | 2.0% | 0 (0.0%) | 0 (0.0%) |
| Disk space / storage | 309 | 231 | 74.8% | 184 | 59.5% | 77 (24.9%) | 141 (45.6%) |
| Freezing / hanging | 341 | 213 | 62.5% | 82 | 24.0% | 2 (0.6%) | 3 (0.9%) |
| Wi-Fi | 196 | 105 | 53.6% | 11 | 5.6% | 1 (0.5%) | 1 (0.5%) |
| Boot / power | 286 | 105 | 36.7% | 7 | 2.4% | 0 (0.0%) | 0 (0.0%) |
| Battery / charger | 76 | 22 | 28.9% | 3 | 3.9% | 0 (0.0%) | 1 (1.3%) |

**V1 old rules, 8 issues (21h), Windows only**

| issue (a ticket counts under every issue it fits) | tickets scored | issue in top 3 | % | issue first | % | caught 1% (fleet, named issue) | caught 5% (fleet, named issue) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,415 | 1,399 | 98.9% | 1,074 | 75.9% | 345 (24.4%) | 587 (41.5%) |
| Driver reinstall | 568 | 523 | 92.1% | 188 | 33.1% | 60 (10.6%) | 72 (12.7%) |
| Crash / blue screen / restart | 233 | 89 | 38.2% | 5 | 2.1% | 0 (0.0%) | 0 (0.0%) |
| Disk space / storage | 242 | 193 | 79.8% | 161 | 66.5% | 65 (26.9%) | 120 (49.6%) |
| Freezing / hanging | 250 | 153 | 61.2% | 73 | 29.2% | 2 (0.8%) | 3 (1.2%) |
| Wi-Fi | 141 | 88 | 62.4% | 9 | 6.4% | 1 (0.7%) | 1 (0.7%) |
| Boot / power | 198 | 48 | 24.2% | 3 | 1.5% | 0 (0.0%) | 0 (0.0%) |
| Battery / charger | 48 | 14 | 29.2% | 0 | 0.0% | 0 (0.0%) | 0 (0.0%) |

**V2 new rules, the same 8, all PCs**

| issue (a ticket counts under every issue it fits) | tickets scored | issue in top 3 | % | issue first | % | caught 1% (fleet, named issue) | caught 5% (fleet, named issue) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,665 | 1,651 | 99.2% | 1,293 | 77.7% | 326 (19.6%) | 619 (37.2%) |
| Driver reinstall | 577 | 519 | 89.9% | 191 | 33.1% | 58 (10.1%) | 72 (12.5%) |
| Crash / blue screen / restart | 304 | 126 | 41.4% | 6 | 2.0% | 0 (0.0%) | 0 (0.0%) |
| Disk space / storage | 298 | 208 | 69.8% | 171 | 57.4% | 77 (25.8%) | 119 (39.9%) |
| Freezing / hanging | 335 | 200 | 59.7% | 70 | 20.9% | 2 (0.6%) | 4 (1.2%) |
| Wi-Fi | 190 | 103 | 54.2% | 10 | 5.3% | 0 (0.0%) | 1 (0.5%) |
| Boot / power | 285 | 88 | 30.9% | 5 | 1.8% | 0 (0.0%) | 0 (0.0%) |
| Battery / charger | 191 | 108 | 56.5% | 45 | 23.6% | 0 (0.0%) | 5 (2.6%) |

**V2 new rules, the same 8, Windows only**

| issue (a ticket counts under every issue it fits) | tickets scored | issue in top 3 | % | issue first | % | caught 1% (fleet, named issue) | caught 5% (fleet, named issue) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,391 | 1,378 | 99.1% | 1,073 | 77.1% | 325 (23.4%) | 611 (43.9%) |
| Driver reinstall | 568 | 519 | 91.4% | 191 | 33.6% | 58 (10.2%) | 72 (12.7%) |
| Crash / blue screen / restart | 233 | 94 | 40.3% | 6 | 2.6% | 0 (0.0%) | 0 (0.0%) |
| Disk space / storage | 231 | 172 | 74.5% | 146 | 63.2% | 60 (26.0%) | 99 (42.9%) |
| Freezing / hanging | 248 | 154 | 62.1% | 69 | 27.8% | 2 (0.8%) | 3 (1.2%) |
| Wi-Fi | 137 | 87 | 63.5% | 9 | 6.6% | 0 (0.0%) | 1 (0.7%) |
| Boot / power | 197 | 48 | 24.4% | 3 | 1.5% | 0 (0.0%) | 0 (0.0%) |
| Battery / charger | 113 | 42 | 37.2% | 7 | 6.2% | 0 (0.0%) | 1 (0.9%) |

**V3 new rules, 10 issues, all PCs**

| issue (a ticket counts under every issue it fits) | tickets scored | issue in top 3 | % | issue first | % | caught 1% (fleet, named issue) | caught 5% (fleet, named issue) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,665 | 1,623 | 97.5% | 1,223 | 73.5% | 329 (19.8%) | 576 (34.6%) |
| Driver reinstall | 577 | 482 | 83.5% | 168 | 29.1% | 52 (9.0%) | 67 (11.6%) |
| Component failure | 697 | 490 | 70.3% | 149 | 21.4% | 0 (0.0%) | 24 (3.4%) |
| Windows OS issue | 488 | 239 | 49.0% | 87 | 17.8% | 6 (1.2%) | 12 (2.5%) |
| Crash / blue screen / restart | 304 | 65 | 21.4% | 2 | 0.7% | 0 (0.0%) | 0 (0.0%) |
| Disk space / storage | 298 | 197 | 66.1% | 162 | 54.4% | 70 (23.5%) | 113 (37.9%) |
| Freezing / hanging | 335 | 149 | 44.5% | 48 | 14.3% | 0 (0.0%) | 1 (0.3%) |
| Wi-Fi | 190 | 84 | 44.2% | 13 | 6.8% | 0 (0.0%) | 1 (0.5%) |
| Boot / power | 285 | 31 | 10.9% | 4 | 1.4% | 0 (0.0%) | 0 (0.0%) |
| Battery / charger | 191 | 83 | 43.5% | 21 | 11.0% | 0 (0.0%) | 4 (2.1%) |

**V3 new rules, 10 issues, Windows only**

| issue (a ticket counts under every issue it fits) | tickets scored | issue in top 3 | % | issue first | % | caught 1% (fleet, named issue) | caught 5% (fleet, named issue) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,391 | 1,355 | 97.4% | 1,025 | 73.7% | 327 (23.5%) | 566 (40.7%) |
| Driver reinstall | 568 | 482 | 84.9% | 168 | 29.6% | 52 (9.2%) | 67 (11.8%) |
| Component failure | 467 | 268 | 57.4% | 55 | 11.8% | 0 (0.0%) | 6 (1.3%) |
| Windows OS issue | 464 | 239 | 51.5% | 87 | 18.8% | 6 (1.3%) | 12 (2.6%) |
| Crash / blue screen / restart | 233 | 44 | 18.9% | 2 | 0.9% | 0 (0.0%) | 0 (0.0%) |
| Disk space / storage | 231 | 161 | 69.7% | 138 | 59.7% | 54 (23.4%) | 94 (40.7%) |
| Freezing / hanging | 248 | 129 | 52.0% | 47 | 19.0% | 0 (0.0%) | 0 (0.0%) |
| Wi-Fi | 137 | 71 | 51.8% | 12 | 8.8% | 0 (0.0%) | 1 (0.7%) |
| Boot / power | 197 | 13 | 6.6% | 4 | 2.0% | 0 (0.0%) | 0 (0.0%) |
| Battery / charger | 113 | 23 | 20.4% | 4 | 3.5% | 0 (0.0%) | 1 (0.9%) |

**V4 new rules, 11 issues (current), all PCs**

| issue (a ticket counts under every issue it fits) | tickets scored | issue in top 3 | % | issue first | % | caught 1% (fleet, named issue) | caught 5% (fleet, named issue) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,665 | 1,596 | 95.9% | 1,205 | 72.4% | 327 (19.6%) | 580 (34.8%) |
| Driver reinstall | 577 | 474 | 82.1% | 186 | 32.2% | 58 (10.1%) | 75 (13.0%) |
| Component failure | 697 | 473 | 67.9% | 140 | 20.1% | 2 (0.3%) | 25 (3.6%) |
| Windows OS issue | 488 | 225 | 46.1% | 78 | 16.0% | 5 (1.0%) | 10 (2.0%) |
| Crash / blue screen / restart | 304 | 51 | 16.8% | 3 | 1.0% | 0 (0.0%) | 0 (0.0%) |
| Disk space / storage | 298 | 195 | 65.4% | 164 | 55.0% | 74 (24.8%) | 115 (38.6%) |
| Freezing / hanging | 335 | 124 | 37.0% | 42 | 12.5% | 0 (0.0%) | 0 (0.0%) |
| Wi-Fi | 190 | 72 | 37.9% | 10 | 5.3% | 0 (0.0%) | 1 (0.5%) |
| Boot / power | 285 | 12 | 4.2% | 2 | 0.7% | 0 (0.0%) | 0 (0.0%) |
| Battery / charger | 191 | 79 | 41.4% | 25 | 13.1% | 0 (0.0%) | 3 (1.6%) |
| Network connectivity | 509 | 251 | 49.3% | 81 | 15.9% | 7 (1.4%) | 9 (1.8%) |

**V4 new rules, 11 issues (current), Windows only**

| issue (a ticket counts under every issue it fits) | tickets scored | issue in top 3 | % | issue first | % | caught 1% (fleet, named issue) | caught 5% (fleet, named issue) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,391 | 1,334 | 95.9% | 1,017 | 73.1% | 326 (23.4%) | 572 (41.1%) |
| Driver reinstall | 568 | 474 | 83.5% | 186 | 32.7% | 58 (10.2%) | 75 (13.2%) |
| Component failure | 467 | 263 | 56.3% | 50 | 10.7% | 1 (0.2%) | 8 (1.7%) |
| Windows OS issue | 464 | 225 | 48.5% | 78 | 16.8% | 5 (1.1%) | 10 (2.2%) |
| Crash / blue screen / restart | 233 | 34 | 14.6% | 3 | 1.3% | 0 (0.0%) | 0 (0.0%) |
| Disk space / storage | 231 | 162 | 70.1% | 139 | 60.2% | 57 (24.7%) | 94 (40.7%) |
| Freezing / hanging | 248 | 118 | 47.6% | 41 | 16.5% | 0 (0.0%) | 0 (0.0%) |
| Wi-Fi | 137 | 63 | 46.0% | 9 | 6.6% | 0 (0.0%) | 1 (0.7%) |
| Boot / power | 197 | 8 | 4.1% | 1 | 0.5% | 0 (0.0%) | 0 (0.0%) |
| Battery / charger | 113 | 25 | 22.1% | 4 | 3.5% | 0 (0.0%) | 0 (0.0%) |
| Network connectivity | 378 | 179 | 47.4% | 78 | 20.6% | 7 (1.9%) | 9 (2.4%) |

## Table 6. Tickets that changed issue under the new rules (V1 to V4)

**the three checks W28-W37 (4,910 tickets of the 11 issues; every ticket with an old or a new issue).** 5,213 tickets: same first issue 3,374; moved to another issue 169; an old issue and now none 303; no old issue and now one of the 11 1,367. Rows = the old rules' first issue (the order of the owner's list), columns = the new rules' first issue among the 11; bold = unchanged.

| from (old rules, first issue in the owner's order) | Slow / unresponsive | Driver reinstall | Component failure | Windows OS issue | Crash / blue screen / restart | Disk space / storage | Freezing / hanging | Wi-Fi | Boot / power | Battery / charger | Network connectivity | none (new) | all |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | **1,728** |  |  |  | 18 | 1 | 4 | 1 | 1 |  | 1 | 56 | 1,810 |
| Driver reinstall |  | **607** |  |  |  |  |  |  |  |  |  |  | 607 |
| Crash / blue screen / restart |  |  | 9 | 3 | **225** |  |  |  |  |  |  |  | 237 |
| Disk space / storage |  |  | 2 | 33 |  | **233** |  |  |  |  |  | 133 | 401 |
| Freezing / hanging |  |  | 2 | 1 |  |  | **197** |  |  |  |  | 59 | 259 |
| Wi-Fi |  |  | 10 |  |  |  |  | **153** |  |  |  | 19 | 182 |
| Boot / power |  |  | 74 | 1 |  |  |  |  | **165** |  |  | 36 | 276 |
| Battery / charger |  |  | 8 |  |  |  |  |  |  | **66** |  |  | 74 |
| **none** (not an old issue) |  |  | 571 | 230 |  |  |  |  |  | 100 | 466 |  | 1,367 |
| all | 1,728 | 607 | 676 | 268 | 243 | 234 | 201 | 154 | 166 | 166 | 467 | 303 | 5,213 |

**all population tickets W05-W37.** 15,843 tickets: same first issue 10,673; moved to another issue 485; an old issue and now none 966; no old issue and now one of the 11 3,719. Rows = the old rules' first issue (the order of the owner's list), columns = the new rules' first issue among the 11; bold = unchanged.

| from (old rules, first issue in the owner's order) | Slow / unresponsive | Driver reinstall | Component failure | Windows OS issue | Crash / blue screen / restart | Disk space / storage | Freezing / hanging | Wi-Fi | Boot / power | Battery / charger | Network connectivity | none (new) | all |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | **5,477** | 1 | 3 | 8 | 69 | 1 | 9 | 9 | 1 | 2 | 10 | 248 | 5,838 |
| Driver reinstall |  | **1,774** |  |  |  |  |  |  |  |  |  |  | 1,774 |
| Crash / blue screen / restart |  |  | 31 | 11 | **812** |  |  |  |  |  |  |  | 854 |
| Disk space / storage |  |  | 7 | 112 |  | **707** |  |  |  |  |  | 408 | 1,234 |
| Freezing / hanging |  |  | 4 | 1 |  |  | **593** |  |  |  |  | 148 | 746 |
| Wi-Fi |  |  | 29 | 1 |  |  |  | **579** | 1 |  |  | 42 | 652 |
| Boot / power |  |  | 151 | 3 |  |  |  |  | **531** |  |  | 120 | 805 |
| Battery / charger |  |  | 21 |  |  |  |  |  |  | **200** |  |  | 221 |
| **none** (not an old issue) |  |  | 1,312 | 622 |  |  |  |  |  | 236 | 1,549 |  | 3,719 |
| all | 5,477 | 1,775 | 1,558 | 758 | 881 | 708 | 602 | 588 | 533 | 438 | 1,559 | 966 | 15,843 |

## Conclusion (naming in the top 3, % of scored tickets)

- **Rules:** V1 82.3% to V2 81.5% = **-0.9 points** (Windows only 84.6% to 83.7%, -0.9).
- **Extra issues:** V2 81.5% to V3 75.3% (Component failure, Windows OS issue) to V4 71.1% (Network connectivity) = **-10.3 points** (-6.1 and -4.2).
- **Weeks (and the rest of the set-up):** 21h reported 82.8% for all PCs (85.2% Windows only) on one split, W32-W36; V1 on the three checks gives 82.3% (84.6% Windows only) = **-0.5 points** for all PCs (-0.6 Windows only); the Windows-only to all-PC step inside 21h is -2.4. Total 85.2% to 71.1% = -14.1 points.
