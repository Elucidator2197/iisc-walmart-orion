# FUNNEL_AND_HOURS_ALLPC: the counts of the all-PC system (allpc_compare_v1, part 1, 2 Nov 2026)

Written for the project owner. Company data only; no PC name, serial, user name, ticket number or ticket text. Off VPN, no new pull, no BigQuery, no git; no reading after Fri 18 Sep (the weekly rows read days up to Fri 11 Sep); tickets after Fri 18 Sep are counted only. Rules: `issue_rules_allpc.py` (current rules + C1-C10); links: full name, serial, text name (short name dropped); population: Windows, Mac, VM PCs in use; the 15 bulk-closed Freezing tickets out; split: `configs/split_allpc.yaml`. **Blocks count tickets by the alert's Saturday-to-Friday week** (the Saturday on or before the opened date; as the labels do). Hours = resolved minus opened, uncapped; every hours figure comes with its ticket count and median hours (over tickets with a resolved time); tickets with no resolved time are counted and have no hours. Scripts `docs/build_log/ALLPC_COMPARE_V1_scripts/` (s0, s1, s3, render_part1); tables `reports/allpc_compare_v1/part1_*.csv`.

## 0. Reconciliation with ALLPC_SPLIT_V1 (stop rule)

| item | this_run | earlier | source | difference |
|---|---|---|---|---|
| tickets, all | 3,998,450 | 3,998,450 | FUNNEL_AND_HOURS / ALLPC_SPLIT_V1 | 0 |
| tied (stored links, four rules) | 141,739 | 141,739 | FUNNEL_AND_HOURS step b | 0 |
| tied by the kept rules (short name dropped, re-linked) | 136,031 | 136,029 | stored links 141,739 less the 5,710 tied only by the short-name rule (expected 136,029; +2 tied by other rules at once) | 2 |
| conflicts among the tied tickets | 1,707 | 1,707 | FUNNEL_AND_HOURS step c | 0 |
| P used by ALLPC_SPLIT_V1 (W+M+VM, short-name stored dropped) - this run, same definition, reading limit 18 Sep | 119,484 | 120,695 | ALLPC_SPLIT_V1 table 1 step f | -1,211 |
| ...of which opened in ISO W05-W37 (up to Sun 13 Sep) | 98,647 | 98,647 | ALLPC_SPLIT_V1 p_used_tickets_by_iso_week (W05-W37) | 0 |
| ...opened in ISO W38 and later | 20,837 | 22,048 | ALLPC_SPLIT_V1 (explained: a PC whose first reading day is after Fri 18 Sep cannot be seen as 'readings before the ticket' without reading after that day) | -1,211 |

**Result.** Every ticket of ISO weeks W05-W37 matches ALLPC_SPLIT_V1 exactly (98,647 = 98,647). The difference of -1,211 is entirely in ISO W38 and later (20,837 against 22,048) and has one cause: ALLPC_SPLIT_V1 took 'the PC has readings before the ticket' from a file built with every reading day, while here no reading after Fri 18 Sep may be read, so a PC whose first reading day is after 18 Sep cannot be seen as having readings before a ticket of W38 or later. It touches counts of the final test (W38-W42) and the dropped weeks only, never a development week. Second expected difference: dropping the short-name rule now re-links the 2 tickets that other rules also tie (136,031 tied against 136,029) and the other-rule agreement of the links is in section 6. No unexpected difference; no stop.

## 1. Table 1: the ticket funnel (what each step removes)

**whole period**

| step | tickets | no resolved time | hours | median hours | removed: tickets | removed: no resolved | removed: hours | removed: median hours |
|---|---|---|---|---|---|---|---|---|
| a. all tickets | 3,998,450 | 275,338 | 485,646,906 | 8.37 |  |  |  |  |
| b. tied to a PC (full name, serial, text name) | 136,031 | 4,963 | 10,003,037 | 1.02 | 3,862,419 | 270,375 | 475,643,869 | 8.79 |
| c. conflicting links removed | 134,324 | 4,928 | 9,862,080 | 1.03 | 1,707 | 35 | 140,957 | 0.69 |
| d. the PC has readings before the ticket | 128,846 | 4,715 | 9,518,869 | 1.02 | 5,478 | 213 | 343,211 | 1.20 |
| e. PCs in use (Windows, Mac, VM; retired and unknown out) | 119,486 | 4,233 | 8,378,148 | 0.93 | 9,360 | 482 | 1,140,721 | 12.18 |
| f. bulk-closed Freezing tickets out = P | 119,471 | 4,233 | 8,360,278 | 0.93 | 15 | 0 | 17,870 | 1,201.06 |

**development W22-W37**

| step | tickets | no resolved time | hours | median hours | removed: tickets | removed: no resolved | removed: hours | removed: median hours |
|---|---|---|---|---|---|---|---|---|
| a. all tickets | 1,622,053 | 101,248 | 177,027,280 | 8.77 |  |  |  |  |
| b. tied to a PC (full name, serial, text name) | 59,212 | 1,712 | 3,804,373 | 0.94 | 1,562,841 | 99,536 | 173,222,907 | 9.33 |
| c. conflicting links removed | 58,585 | 1,695 | 3,766,201 | 0.95 | 627 | 17 | 38,172 | 0.60 |
| d. the PC has readings before the ticket | 57,114 | 1,671 | 3,669,084 | 0.93 | 1,471 | 24 | 97,117 | 2.31 |
| e. PCs in use (Windows, Mac, VM; retired and unknown out) | 55,558 | 1,570 | 3,499,278 | 0.89 | 1,556 | 101 | 169,806 | 25.28 |
| f. bulk-closed Freezing tickets out = P | 55,543 | 1,570 | 3,481,408 | 0.89 | 15 | 0 | 17,870 | 1,201.06 |

**test W38-W42 (counts only)**

| step | tickets | no resolved time | hours | median hours | removed: tickets | removed: no resolved | removed: hours | removed: median hours |
|---|---|---|---|---|---|---|---|---|
| a. all tickets | 508,315 | 77,235 | 20,528,251 | 5.98 |  |  |  |  |
| b. tied to a PC (full name, serial, text name) | 17,977 | 1,267 | 617,040 | 0.66 | 490,338 | 75,968 | 19,911,210 | 6.35 |
| c. conflicting links removed | 17,846 | 1,264 | 613,765 | 0.66 | 131 | 3 | 3,275 | 0.56 |
| d. the PC has readings before the ticket | 16,507 | 1,156 | 572,010 | 0.65 | 1,339 | 108 | 41,755 | 0.89 |
| e. PCs in use (Windows, Mac, VM; retired and unknown out) | 16,366 | 1,139 | 568,138 | 0.65 | 141 | 17 | 3,872 | 0.42 |
| f. bulk-closed Freezing tickets out = P | 16,366 | 1,139 | 568,138 | 0.65 | 0 | 0 | 0 |  |

**dropped W43+**

| step | tickets | no resolved time | hours | median hours | removed: tickets | removed: no resolved | removed: hours | removed: median hours |
|---|---|---|---|---|---|---|---|---|
| a. all tickets | 51,956 | 19,351 | 306,970 | 2.28 |  |  |  |  |
| b. tied to a PC (full name, serial, text name) | 1,769 | 441 | 4,406 | 0.33 | 50,187 | 18,910 | 302,564 | 2.46 |
| c. conflicting links removed | 1,754 | 441 | 4,392 | 0.32 | 15 | 0 | 13 | 0.45 |
| d. the PC has readings before the ticket | 1,534 | 398 | 3,889 | 0.31 | 220 | 43 | 503 | 0.41 |
| e. PCs in use (Windows, Mac, VM; retired and unknown out) | 1,497 | 386 | 3,808 | 0.31 | 37 | 12 | 82 | 0.45 |
| f. bulk-closed Freezing tickets out = P | 1,497 | 386 | 3,808 | 0.31 | 0 | 0 | 0 |  |

**history W05-W21**

| step | tickets | no resolved time | hours | median hours | removed: tickets | removed: no resolved | removed: hours | removed: median hours |
|---|---|---|---|---|---|---|---|---|
| a. all tickets | 1,816,126 | 77,504 | 287,784,406 | 9.17 |  |  |  |  |
| b. tied to a PC (full name, serial, text name) | 57,073 | 1,543 | 5,577,218 | 1.33 | 1,759,053 | 75,961 | 282,207,188 | 9.43 |
| c. conflicting links removed | 56,139 | 1,528 | 5,477,722 | 1.35 | 934 | 15 | 99,496 | 0.90 |
| d. the PC has readings before the ticket | 53,691 | 1,490 | 5,273,886 | 1.36 | 2,448 | 38 | 203,836 | 1.16 |
| e. PCs in use (Windows, Mac, VM; retired and unknown out) | 46,065 | 1,138 | 4,306,924 | 1.17 | 7,626 | 352 | 966,961 | 10.65 |
| f. bulk-closed Freezing tickets out = P | 46,065 | 1,138 | 4,306,924 | 1.17 | 0 | 0 | 0 |  |

PC types (whole period), tickets at the steps that know the PC type:

| step | Mac | VM | Windows |
|---|---|---|---|
| d. the PC has readings before the ticket | 32,065 | 10,382 | 77,039 |
| e. PCs in use (Windows, Mac, VM; retired and unknown out) | 32,065 | 10,382 | 77,039 |
| f. bulk-closed Freezing tickets out = P | 32,065 | 10,382 | 77,024 |

Old figures (FUNNEL_AND_HOURS.md, every registry group, 8 issues, Windows-agnostic): all 3,998,450; tied 141,739 (four rules); conflicts removed 140,032; P 131,689; ALLPC_SPLIT_V1: Windows + Mac + VM 121,838, short-name links dropped 120,695. Windows-only (the first analysis' population `in_population`, ALLPC_EDA_V1): 77,952 of the 131,689 P tickets. New P (all PCs, short name dropped, bulk-closed out): see step f above.

## 2. Table 2: P by kind

**whole period**

| kind | tickets | no resolved time | hours | median hours |
|---|---|---|---|---|
| other rules only (not about the PC) | 69,442 | 1,742 | 4,258,884 | 0.52 |
| fits no issue | 13,326 | 808 | 1,499,834 | 3.93 |
| other hardware rules only | 10,659 | 638 | 475,658 | 1.47 |
| left-out device issues (4) | 8,945 | 684 | 711,752 | 22.57 |
| the 11 issues | 17,099 | 361 | 1,414,150 | 1.78 |
| all P tickets | 119,471 | 4,233 | 8,360,278 | 0.93 |

**history W05-W21**

| kind | tickets | no resolved time | hours | median hours |
|---|---|---|---|---|
| other rules only (not about the PC) | 27,546 | 388 | 2,278,199 | 0.62 |
| fits no issue | 5,134 | 181 | 792,781 | 4.24 |
| other hardware rules only | 3,899 | 233 | 229,594 | 2.42 |
| left-out device issues (4) | 2,822 | 234 | 183,799 | 6.84 |
| the 11 issues | 6,664 | 102 | 822,552 | 2.96 |
| all P tickets | 46,065 | 1,138 | 4,306,924 | 1.17 |

**development W22-W37**

| kind | tickets | no resolved time | hours | median hours |
|---|---|---|---|---|
| other rules only (not about the PC) | 31,795 | 634 | 1,705,666 | 0.48 |
| fits no issue | 6,110 | 326 | 625,309 | 6.11 |
| other hardware rules only | 4,847 | 242 | 204,557 | 1.05 |
| left-out device issues (4) | 4,578 | 244 | 431,802 | 44.39 |
| the 11 issues | 8,213 | 124 | 514,074 | 1.38 |
| all P tickets | 55,543 | 1,570 | 3,481,408 | 0.89 |

**test W38-W42 (counts only)**

| kind | tickets | no resolved time | hours | median hours |
|---|---|---|---|---|
| other rules only (not about the PC) | 9,232 | 528 | 273,356 | 0.41 |
| fits no issue | 1,904 | 228 | 81,304 | 1.43 |
| other hardware rules only | 1,745 | 129 | 40,672 | 1.20 |
| left-out device issues (4) | 1,447 | 146 | 95,965 | 25.08 |
| the 11 issues | 2,038 | 108 | 76,841 | 1.30 |
| all P tickets | 16,366 | 1,139 | 568,138 | 0.65 |

**dropped W43+**

| kind | tickets | no resolved time | hours | median hours |
|---|---|---|---|---|
| other rules only (not about the PC) | 869 | 192 | 1,664 | 0.28 |
| fits no issue | 178 | 73 | 440 | 0.19 |
| other hardware rules only | 168 | 34 | 834 | 0.55 |
| left-out device issues (4) | 98 | 60 | 187 | 1.27 |
| the 11 issues | 184 | 27 | 682 | 0.43 |
| all P tickets | 1,497 | 386 | 3,808 | 0.31 |

## 3. Table 3: per issue, each ticket once (order of the owner's decision)

**tickets**

| issue | whole period | history W05-W21 | development W22-W37 | fold 1 train W22-W27 | fold 1 check W28-W31 | fold 2 train W22-W31 | fold 2 check W32-W34 | fold 3 train W22-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 | test W38-W42 (counts only) | dropped W43+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 6,356 | 2,581 | 2,896 | 1,168 | 790 | 1,958 | 444 | 2,402 | 494 | 2,269 | 627 | 819 | 60 |
| Driver reinstall | 1,924 | 632 | 1,143 | 536 | 330 | 866 | 137 | 1,003 | 140 | 962 | 181 | 134 | 15 |
| Component failure | 1,888 | 594 | 964 | 288 | 303 | 591 | 204 | 795 | 169 | 734 | 230 | 292 | 38 |
| Windows OS issue | 868 | 299 | 459 | 191 | 118 | 309 | 86 | 395 | 64 | 373 | 86 | 105 | 5 |
| Crash / blue screen / restart | 962 | 461 | 420 | 177 | 116 | 293 | 71 | 364 | 56 | 346 | 74 | 76 | 5 |
| Disk space / storage | 847 | 312 | 396 | 162 | 114 | 276 | 64 | 340 | 56 | 319 | 77 | 128 | 11 |
| Freezing / hanging | 704 | 297 | 305 | 104 | 73 | 177 | 77 | 254 | 51 | 230 | 75 | 91 | 11 |
| Wi-Fi | 644 | 259 | 329 | 175 | 59 | 234 | 47 | 281 | 48 | 264 | 65 | 54 | 2 |
| Boot / power | 588 | 276 | 257 | 91 | 71 | 162 | 55 | 217 | 40 | 199 | 58 | 46 | 9 |
| Battery / charger | 521 | 194 | 244 | 78 | 65 | 143 | 58 | 201 | 43 | 183 | 61 | 72 | 11 |
| Network connectivity | 1,797 | 759 | 800 | 333 | 191 | 524 | 136 | 660 | 140 | 621 | 179 | 221 | 17 |
| TOTAL the 11 | 17,099 | 6,664 | 8,213 | 3,303 | 2,230 | 5,533 | 1,379 | 6,912 | 1,301 | 6,500 | 1,713 | 2,038 | 184 |

**hours (uncapped)**

| issue | whole period | history W05-W21 | development W22-W37 | fold 1 train W22-W27 | fold 1 check W28-W31 | fold 2 train W22-W31 | fold 2 check W32-W34 | fold 3 train W22-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 | test W38-W42 (counts only) | dropped W43+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 498,148 | 286,792 | 180,922 | 76,605 | 52,017 | 128,622 | 25,169 | 153,791 | 27,131 | 147,070 | 33,853 | 30,290 | 144 |
| Driver reinstall | 165,607 | 113,698 | 47,968 | 31,612 | 8,162 | 39,774 | 4,316 | 44,090 | 3,878 | 43,474 | 4,494 | 3,938 | 3 |
| Component failure | 73,730 | 38,463 | 29,882 | 11,472 | 8,287 | 19,760 | 6,140 | 25,900 | 3,983 | 25,256 | 4,627 | 5,129 | 255 |
| Windows OS issue | 64,453 | 29,202 | 29,253 | 11,887 | 6,706 | 18,593 | 5,192 | 23,785 | 5,467 | 22,596 | 6,657 | 5,994 | 4 |
| Crash / blue screen / restart | 191,025 | 118,984 | 63,210 | 23,801 | 19,350 | 43,151 | 15,299 | 58,450 | 4,761 | 56,642 | 6,568 | 8,827 | 3 |
| Disk space / storage | 51,535 | 28,227 | 19,039 | 10,587 | 4,073 | 14,660 | 3,128 | 17,788 | 1,251 | 16,758 | 2,281 | 4,185 | 84 |
| Freezing / hanging | 73,849 | 36,659 | 33,282 | 15,284 | 4,979 | 20,263 | 8,648 | 28,911 | 4,371 | 26,905 | 6,377 | 3,883 | 26 |
| Wi-Fi | 98,034 | 65,497 | 29,784 | 17,298 | 2,232 | 19,530 | 3,864 | 23,394 | 6,390 | 22,168 | 7,616 | 2,753 | 0 |
| Boot / power | 70,320 | 46,006 | 22,775 | 9,769 | 6,265 | 16,034 | 4,863 | 20,897 | 1,878 | 19,229 | 3,546 | 1,532 | 6 |
| Battery / charger | 19,801 | 10,290 | 7,323 | 1,366 | 3,117 | 4,483 | 1,624 | 6,107 | 1,216 | 5,425 | 1,898 | 2,137 | 51 |
| Network connectivity | 107,648 | 48,734 | 50,635 | 22,036 | 5,617 | 27,653 | 14,454 | 42,107 | 8,528 | 40,023 | 10,612 | 8,173 | 105 |
| TOTAL the 11 | 1,414,150 | 822,552 | 514,074 | 231,719 | 120,805 | 352,524 | 92,696 | 445,219 | 68,855 | 425,545 | 88,529 | 76,841 | 682 |

**median hours (tickets with a resolved time)**

| issue | whole period | history W05-W21 | development W22-W37 | fold 1 train W22-W27 | fold 1 check W28-W31 | fold 2 train W22-W31 | fold 2 check W32-W34 | fold 3 train W22-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 | test W38-W42 (counts only) | dropped W43+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1.37 | 3.57 | 0.99 | 1.08 | 1.13 | 1.11 | 0.88 | 1.06 | 0.76 | 1.07 | 0.77 | 0.92 | 0.19 |
| Driver reinstall | 1.03 | 9.13 | 0.56 | 1.54 | 0.49 | 0.80 | 0.30 | 0.64 | 0.39 | 0.67 | 0.36 | 0.83 | 0.23 |
| Component failure | 1.56 | 1.63 | 1.54 | 1.51 | 1.50 | 1.51 | 1.52 | 1.51 | 1.89 | 1.52 | 1.58 | 1.53 | 1.50 |
| Windows OS issue | 17.59 | 22.41 | 3.25 | 11.68 | 1.81 | 3.63 | 2.47 | 3.56 | 2.16 | 3.57 | 2.18 | 2.39 | 0.24 |
| Crash / blue screen / restart | 30.98 | 26.96 | 35.55 | 23.74 | 48.03 | 29.31 | 161.36 | 45.63 | 25.00 | 45.08 | 25.79 | 50.87 | 1.27 |
| Disk space / storage | 3.74 | 3.53 | 3.57 | 3.08 | 2.71 | 2.98 | 17.33 | 3.52 | 3.87 | 3.14 | 6.27 | 6.03 | 5.73 |
| Freezing / hanging | 10.61 | 3.93 | 14.97 | 8.47 | 1.69 | 7.45 | 22.08 | 12.90 | 21.41 | 11.60 | 20.95 | 21.70 | 0.14 |
| Wi-Fi | 21.19 | 40.84 | 20.03 | 24.93 | 2.33 | 7.44 | 22.60 | 19.63 | 26.03 | 18.76 | 25.26 | 3.33 | 0.27 |
| Boot / power | 0.95 | 0.75 | 1.66 | 1.10 | 1.66 | 1.39 | 5.46 | 1.90 | 0.58 | 1.71 | 0.91 | 1.04 | 0.54 |
| Battery / charger | 0.56 | 0.45 | 0.63 | 0.51 | 0.76 | 0.58 | 0.76 | 0.60 | 0.74 | 0.63 | 0.62 | 0.61 | 0.42 |
| Network connectivity | 1.35 | 1.03 | 1.75 | 1.73 | 0.94 | 1.35 | 4.68 | 1.68 | 2.12 | 1.70 | 2.09 | 1.29 | 2.80 |
| TOTAL the 11 | 1.78 | 2.96 | 1.38 | 1.62 | 1.18 | 1.42 | 1.55 | 1.43 | 1.11 | 1.44 | 1.11 | 1.30 | 0.43 |

**tickets with no resolved time**

| issue | whole period | history W05-W21 | development W22-W37 | fold 1 train W22-W27 | fold 1 check W28-W31 | fold 2 train W22-W31 | fold 2 check W32-W34 | fold 3 train W22-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 | test W38-W42 (counts only) | dropped W43+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 105 | 20 | 24 | 6 | 5 | 11 | 7 | 18 | 6 | 15 | 9 | 58 | 3 |
| Driver reinstall | 49 | 22 | 20 | 3 | 2 | 5 | 11 | 16 | 4 | 15 | 5 | 4 | 3 |
| Component failure | 6 | 0 | 6 | 3 | 3 | 6 | 0 | 6 | 0 | 6 | 0 | 0 | 0 |
| Windows OS issue | 19 | 3 | 9 | 2 | 1 | 3 | 4 | 7 | 2 | 6 | 3 | 5 | 2 |
| Crash / blue screen / restart | 45 | 18 | 15 | 4 | 3 | 7 | 3 | 10 | 5 | 10 | 5 | 10 | 2 |
| Disk space / storage | 14 | 2 | 6 | 1 | 2 | 3 | 2 | 5 | 1 | 5 | 1 | 4 | 2 |
| Freezing / hanging | 23 | 2 | 4 | 0 | 0 | 0 | 3 | 3 | 1 | 1 | 3 | 12 | 5 |
| Wi-Fi | 30 | 16 | 10 | 5 | 2 | 7 | 2 | 9 | 1 | 9 | 1 | 3 | 1 |
| Boot / power | 24 | 1 | 13 | 0 | 5 | 5 | 3 | 8 | 5 | 8 | 5 | 7 | 3 |
| Battery / charger | 23 | 12 | 4 | 1 | 1 | 2 | 1 | 3 | 1 | 2 | 2 | 3 | 4 |
| Network connectivity | 23 | 6 | 13 | 2 | 2 | 4 | 5 | 9 | 4 | 7 | 6 | 2 | 2 |
| TOTAL the 11 | 361 | 102 | 124 | 27 | 26 | 53 | 41 | 94 | 30 | 84 | 40 | 108 | 27 |

**Old beside new, whole period** (old = FUNNEL_AND_HOURS.md section 2a: every registry group incl. retired PCs, old rules without C1-C10, old order of counting once, so the rows are not additive in the same way; new = this run):

| issue | old tickets | old hours | new tickets | new hours | new median hours | new no resolved |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 7,374 | 677,262 | 6,356 | 498,148 | 1.37 | 105 |
| Driver reinstall | 2,041 | 184,406 | 1,924 | 165,607 | 1.03 | 49 |
| Wi-Fi | 794 | 112,887 | 644 | 98,034 | 21.19 | 30 |
| Disk space / storage | 1,519 | 98,530 | 847 | 51,535 | 3.74 | 14 |
| Freezing / hanging | 990 | 105,556 | 704 | 73,849 | 10.61 | 23 |
| Crash / blue screen / restart | 1,009 | 211,351 | 962 | 191,025 | 30.98 | 45 |
| Boot / power | 1,150 | 117,321 | 588 | 70,320 | 0.95 | 24 |
| Battery / charger | 287 | 8,631 | 521 | 19,801 | 0.56 | 23 |
| Component failure | 1,824 | 82,755 | 1,888 | 73,730 | 1.56 | 6 |
| Windows OS issue | 761 | 42,903 | 868 | 64,453 | 17.59 | 19 |
| Network connectivity | 3,649 | 127,692 | 1,797 | 107,648 | 1.35 | 23 |

Every ticket that fits the issue (a ticket can be in several), whole period: Slow / unresponsive 6,356; Driver reinstall 2,049; Component failure 2,083; Windows OS issue 1,566; Crash / blue screen / restart 1,251; Disk space / storage 1,223; Freezing / hanging 1,352; Wi-Fi 1,111; Boot / power 908; Battery / charger 636; Network connectivity 2,125.

## 4. Table 4: the 11 issues together

| block | tickets | no resolved time | hours | median hours | P tickets in block |
|---|---|---|---|---|---|
| whole period | 17,099 | 361 | 1,414,150 | 1.78 | 119,471 |
| history W05-W21 | 6,664 | 102 | 822,552 | 2.96 | 46,065 |
| development W22-W37 | 8,213 | 124 | 514,074 | 1.38 | 55,543 |
| fold 1 train W22-W27 | 3,303 | 27 | 231,719 | 1.62 | 20,184 |
| fold 1 check W28-W31 | 2,230 | 26 | 120,805 | 1.18 | 15,001 |
| fold 2 train W22-W31 | 5,533 | 53 | 352,524 | 1.42 | 35,185 |
| fold 2 check W32-W34 | 1,379 | 41 | 92,696 | 1.55 | 10,255 |
| fold 3 train W22-W34 | 6,912 | 94 | 445,219 | 1.43 | 45,440 |
| fold 3 check W35-W37 | 1,301 | 30 | 68,855 | 1.11 | 10,103 |
| final train W22-W33 | 6,500 | 84 | 425,545 | 1.44 | 42,074 |
| calibration W34-W37 | 1,713 | 40 | 88,529 | 1.11 | 13,469 |
| test W38-W42 (counts only) | 2,038 | 108 | 76,841 | 1.30 | 16,366 |
| dropped W43+ | 184 | 27 | 682 | 0.43 | 1,497 |

By PC type (breakdown rows), tickets:

| block | ALL | Windows | Mac | VM |
|---|---|---|---|---|
| whole period | 17,099 | 13,149 | 3,185 | 765 |
| history W05-W21 | 6,664 | 4,953 | 1,250 | 461 |
| development W22-W37 | 8,213 | 6,531 | 1,413 | 269 |
| fold 1 train W22-W27 | 3,303 | 2,672 | 498 | 133 |
| fold 1 check W28-W31 | 2,230 | 1,774 | 367 | 89 |
| fold 2 train W22-W31 | 5,533 | 4,446 | 865 | 222 |
| fold 2 check W32-W34 | 1,379 | 1,081 | 274 | 24 |
| fold 3 train W22-W34 | 6,912 | 5,527 | 1,139 | 246 |
| fold 3 check W35-W37 | 1,301 | 1,004 | 274 | 23 |
| final train W22-W33 | 6,500 | 5,217 | 1,038 | 245 |
| calibration W34-W37 | 1,713 | 1,314 | 375 | 24 |
| test W38-W42 (counts only) | 2,038 | 1,545 | 459 | 34 |
| dropped W43+ | 184 | 120 | 63 | 1 |

## 5. Table 5: cases per issue per block

A case = a PC-Saturday of the block with a ticket of the issue in the next 7 days; the PC has 7+ reading days in the 43-day window ending the day before. Flag '<30' = under 30 cases. Windows, Mac, VM split of the cases of the development weeks is in `part1_table5_cases.csv`.

| issue | fold 1 train W22-W27 | fold 1 check W28-W31 | fold 2 train W22-W31 | fold 2 check W32-W34 | fold 3 train W22-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 | development W22-W37 |
|---|---|---|---|---|---|---|---|---|---|
| (eligible PC-Saturday rows) | 1,924,637 | 1,340,249 | 3,264,886 | 1,047,549 | 4,312,435 | 1,065,439 | 3,961,044 | 1,416,830 | 5,377,874 |
| Slow / unresponsive | 1,061 | 746 | 1,807 | 409 | 2,216 | 470 | 2,098 | 588 | 2,686 |
| Driver reinstall | 510 | 300 | 810 | 118 | 928 | 128 | 886 | 170 | 1,056 |
| Component failure | 341 | 314 | 655 | 199 | 854 | 175 | 794 | 235 | 1,029 |
| Windows OS issue | 274 | 216 | 490 | 135 | 625 | 128 | 592 | 161 | 753 |
| Crash / blue screen / restart | 190 | 143 | 333 | 84 | 417 | 73 | 394 | 96 | 490 |
| Disk space / storage | 223 | 145 | 368 | 81 | 449 | 66 | 424 | 91 | 515 |
| Freezing / hanging | 188 | 128 | 316 | 114 | 430 | 88 | 398 | 120 | 518 |
| Wi-Fi | 478 | 88 | 566 | 47 | 613 | 51 | 596 | 68 | 664 |
| Boot / power | 122 | 125 | 247 | 86 | 333 | 72 | 302 | 103 | 405 |
| Battery / charger | 98 | 68 | 166 | 69 | 235 | 50 | 214 | 71 | 285 |
| Network connectivity | 383 | 195 | 578 | 146 | 724 | 153 | 679 | 198 | 877 |
| any of the 11 | 2,958 | 2,029 | 4,987 | 1,252 | 6,239 | 1,205 | 5,867 | 1,577 | 7,444 |

**Flags: none of the 11 issues is under 30 cases in any block** (smallest: Battery / charger).

## 6. Link accuracy of each kept rule

The data holds no ground truth for a ticket's PC. The measure is the agreement of each kept rule with the other two kept rules on the tickets where both fire (same PC = agree). The caller-based check of LINK_V2.md (last logged-in user's PC 76.9%) is a different, weaker rule and is not repeated. 'alone' = no other kept rule fires (the link cannot be checked).

| ptype | rule | tickets_where_the_rule_fires | alone | with_another_rule_that_agrees | with_another_rule_that_disagrees | agreement_rate_when_another_rule_fires | pcs | max_tickets_on_one_pc |
|---|---|---|---|---|---|---|---|---|
| ALL PCs | full name | 52,660 | 1,471 | 50,086 | 1,103 | 97.9% | 34,489 | 491 |
| ALL PCs | serial | 85,551 | 27,332 | 56,959 | 1,260 | 97.8% | 49,940 | 101 |
| ALL PCs | text name | 77,489 | 37,100 | 39,278 | 1,111 | 97.2% | 50,592 | 38 |
| Windows | full name | 31,589 | 487 | 30,499 | 603 | 98.1% | 22,278 | 71 |
| Windows | serial | 50,709 | 11,771 | 38,171 | 767 | 98.0% | 31,062 | 71 |
| Windows | text name | 61,177 | 30,106 | 30,070 | 1,001 | 96.8% | 40,400 | 38 |
| Mac | full name | 14,242 | 128 | 13,680 | 434 | 96.9% | 8,111 | 491 |
| Mac | serial | 30,174 | 15,489 | 14,240 | 445 | 97.0% | 15,889 | 90 |
| Mac | text name | 8,270 | 3,087 | 5,141 | 42 | 99.2% | 5,378 | 23 |
| VM | full name | 6,829 | 856 | 5,907 | 66 | 98.9% | 4,100 | 114 |
| VM | serial | 4,668 | 72 | 4,548 | 48 | 99.0% | 2,995 | 101 |
| VM | text name | 8,042 | 3,907 | 4,067 | 68 | 98.4% | 4,830 | 22 |

**Reading.** Where a second kept rule fires the rules agree for 97-99% of tickets on every PC type (full name 97.9%, serial 97.8%, text name 97.3% over all PCs); conflicts are 1,707 tickets (1.3% of the tied) and are removed. Text name is the rule that most often stands alone (37,100 tickets, 38 on the busiest PC at most); serial alone ties 27,332. The busiest PC under full name holds 491 tickets: a Mac, the same wrong-link pattern as the short-name rule (MAC_SIGNALS_V1), left as it is because the owner kept this rule.

