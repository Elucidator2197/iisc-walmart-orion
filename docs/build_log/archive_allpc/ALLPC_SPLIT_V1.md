# ALLPC_SPLIT_V1: counts for the new split, ALL PCs

Written for the project owner. Read only: no model, no data change, no readings of W38 or later (tickets of W38-W43 are counted only; readings are read only to count PCs with 7+ reading days before the Saturdays W22-W37, days up to Fri 11 Sep). No PC name, serial, user name, ticket number or ticket text in this file or in `reports/allpc_split_v1/`. Script `docs/build_log/ALLPC_SPLIT_V1_scripts/split_counts.py` (counts) and `render_split.py` (this file); scratch deleted.

**Definitions.** A ticket belongs to the ISO week of its opened date (W22 = Mon 25 May - Sun 31 May; the Saturday of week w is the reference day of its PC rows). Blocks: history W05-W21; development W22-W37; fold 1 train W22-W27 / check W28-W31; fold 2 train W22-W31 / check W32-W34; fold 3 train W22-W34 / check W35-W37; final train W22-W33, calibration W34-W37, test W38-W42; W43 and later (opened from Mon 19 Oct to 28 Oct, which includes ISO W44 = 26-28 Oct) dropped. **Hours** = resolved minus opened as recorded, summed, uncapped; a ticket with no resolved time is a ticket without hours (its count is given). **Population** = Windows + Mac + VM together. **Issues** = `issue_rules.py` with the proposed changes C1-C10 (read from `p3b_proposal.py`; counts equal ALLPC_EDA_V1: Network 2,140, Slow 6,408, Component failure 2,093, Freezing 1,390, Battery 638 before the short-name drop), short-name links dropped. The 10 predicted issues = the proposed set of `configs/issues_allpc_proposal.yaml`; fixed order = by tickets that fit the issue in development W22-W37, then Network (watch), then the rest (whole-unit replacement, Monitor, PC offline, Memory), by the same count. Each ticket is counted once, under its first issue in that order.

## Table 1. Funnel (tickets and hours)

Whole period (31 Jan - 28 Oct):

| step | tickets | no resolved time | hours | removed: tickets | removed: no resolved | removed: hours |
|---|---|---|---|---|---|---|
| a. all tickets | 3,998,450 | 275,338 | 485,646,906 |  |  |  |
| b. tied to a PC | 141,739 | 5,399 | 10,184,204 | 3,856,711 | 269,939 | 475,462,702 |
| c. conflicting links removed | 140,032 | 5,364 | 10,043,248 | 1,707 | 35 | 140,957 |
| d. the PC has readings before the ticket (every registry group) | 131,689 | 4,995 | 9,594,701 | 8,343 | 369 | 448,546 |
| e. PCs people use (Windows + Mac + VM) = P | 121,838 | 4,498 | 8,437,825 | 9,851 | 497 | 1,156,876 |
| f. short-name links dropped = P used below | 120,695 | 4,365 | 8,404,897 | 1,143 | 133 | 32,928 |

development W22-W37:

| step | tickets | no resolved time | hours | removed: tickets | removed: hours |
|---|---|---|---|---|---|
| a. all tickets | 1,611,966 | 96,098 | 185,181,431 |  |  |
| b. tied to a PC | 61,754 | 1,825 | 4,020,862 | 1,550,212 | 181,160,568 |
| c. conflicting links removed | 61,105 | 1,808 | 3,980,985 | 649 | 39,877 |
| d. the PC has readings before the ticket (every registry group) | 57,511 | 1,642 | 3,812,235 | 3,594 | 168,751 |
| e. PCs people use (Windows + Mac + VM) = P | 55,414 | 1,527 | 3,589,547 | 2,097 | 222,688 |
| f. short-name links dropped = P used below | 55,063 | 1,489 | 3,575,186 | 351 | 14,361 |

test W38-W42:

| step | tickets | no resolved time | hours | removed: tickets | removed: hours |
|---|---|---|---|---|---|
| a. all tickets | 517,243 | 67,060 | 24,457,231 |  |  |
| b. tied to a PC | 18,691 | 1,062 | 754,457 | 498,552 | 23,702,774 |
| c. conflicting links removed | 18,552 | 1,060 | 750,732 | 139 | 3,724 |
| d. the PC has readings before the ticket (every registry group) | 18,212 | 1,041 | 733,443 | 340 | 17,290 |
| e. PCs people use (Windows + Mac + VM) = P | 18,020 | 1,022 | 725,945 | 192 | 7,498 |
| f. short-name links dropped = P used below | 17,406 | 955 | 709,812 | 614 | 16,133 |

PC types: step d (readings before the ticket, every registry group) - Windows 77,952, Mac 33,478, VM 10,408, retired 9,719, other 114, no profile 18; step e removes the retired, other and no-profile PCs; step f removes 1,141 Mac and 2 Windows tickets. P used: Windows 77,950, Mac 32,337, VM 10,408.

## Table 2. P by kind (each ticket once; P used = short-name links dropped)

tickets:

| kind | whole period | history W05-W21 | development W22-W37 | test W38-W42 | dropped W43+ |
|---|---|---|---|---|---|
| not about the PC (other rules only) | 70,194 | 26,020 | 31,699 | 9,788 | 2,687 |
| fits no issue | 13,492 | 4,861 | 6,002 | 2,079 | 550 |
| other hardware rules only | 10,785 | 3,687 | 4,760 | 1,799 | 539 |
| device: the 10 predicted issues | 15,405 | 5,603 | 7,380 | 1,933 | 489 |
| device: Network connectivity (watch) | 1,810 | 717 | 801 | 247 | 45 |
| device: the rest (4) | 9,009 | 2,696 | 4,421 | 1,560 | 332 |
| all P tickets | 120,695 | 43,584 | 55,063 | 17,406 | 4,642 |

hours:

| kind | whole period | history W05-W21 | development W22-W37 | test W38-W42 | dropped W43+ |
|---|---|---|---|---|---|
| not about the PC (other rules only) | 4,273,422 | 2,160,777 | 1,755,758 | 336,020 | 20,866 |
| fits no issue | 1,505,485 | 756,966 | 629,087 | 113,731 | 5,701 |
| other hardware rules only | 476,928 | 202,996 | 223,281 | 46,664 | 3,987 |
| device: the 10 predicted issues | 1,327,608 | 742,612 | 494,439 | 84,688 | 5,869 |
| device: Network connectivity (watch) | 107,895 | 44,872 | 52,845 | 9,782 | 396 |
| device: the rest (4) | 713,560 | 168,165 | 419,776 | 118,926 | 6,693 |
| all P tickets | 8,404,897 | 4,076,388 | 3,575,186 | 709,812 | 43,512 |

tickets with no resolved time:

| kind | whole period | history W05-W21 | development W22-W37 | test W38-W42 | dropped W43+ |
|---|---|---|---|---|---|
| not about the PC (other rules only) | 1,811 | 372 | 589 | 460 | 390 |
| fits no issue | 839 | 172 | 297 | 201 | 169 |
| other hardware rules only | 651 | 222 | 240 | 108 | 81 |
| device: the 10 predicted issues | 343 | 92 | 108 | 80 | 63 |
| device: Network connectivity (watch) | 23 | 6 | 11 | 4 | 2 |
| device: the rest (4) | 698 | 222 | 244 | 102 | 130 |
| all P tickets | 4,365 | 1,086 | 1,489 | 955 | 835 |

PC types (P used): Windows 77,950, Mac 32,337, VM 10,408.

## Table 3. Per issue, each ticket once under its first issue (fixed order)

tickets:

| group | issue | whole period | history W05-W21 | development W22-W37 | fold 1 check W28-W31 | fold 2 check W32-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 | test W38-W42 | dropped W43+ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| predicted (10) | Slow / unresponsive | 6,403 | 2,448 | 2,854 | 842 | 507 | 447 | 2,267 | 587 | 893 | 208 |
| predicted (10) | Driver reinstall | 1,928 | 612 | 1,136 | 335 | 143 | 153 | 922 | 214 | 143 | 37 |
| predicted (10) | Component failure | 1,897 | 560 | 961 | 293 | 207 | 190 | 702 | 259 | 292 | 84 |
| predicted (10) | Windows OS issue | 884 | 277 | 458 | 110 | 93 | 62 | 366 | 92 | 119 | 30 |
| predicted (10) | Wi-Fi | 656 | 252 | 333 | 62 | 45 | 50 | 268 | 65 | 61 | 10 |
| predicted (10) | Freezing / hanging | 748 | 290 | 334 | 76 | 92 | 57 | 235 | 99 | 101 | 23 |
| predicted (10) | Disk space / storage | 852 | 294 | 399 | 105 | 77 | 55 | 323 | 76 | 128 | 31 |
| predicted (10) | Crash / blue screen / restart | 925 | 424 | 404 | 97 | 83 | 54 | 327 | 77 | 81 | 16 |
| predicted (10) | Boot / power | 589 | 268 | 255 | 68 | 53 | 46 | 188 | 67 | 45 | 21 |
| predicted (10) | Battery / charger | 523 | 178 | 246 | 62 | 58 | 47 | 181 | 65 | 70 | 29 |
| Network (watch) | Network connectivity | 1,810 | 717 | 801 | 198 | 132 | 137 | 605 | 196 | 247 | 45 |
| rest (left out) | PC whole-unit / hardware replacement | 3,446 | 404 | 2,081 | 636 | 525 | 521 | 1,381 | 700 | 776 | 185 |
| rest (left out) | Monitor / display / screen | 3,136 | 1,294 | 1,309 | 340 | 278 | 223 | 998 | 311 | 413 | 120 |
| rest (left out) | PC offline | 2,405 | 991 | 1,020 | 271 | 198 | 205 | 746 | 274 | 367 | 27 |
| rest (left out) | Memory (RAM) | 22 | 7 | 11 | 1 | 3 | 2 | 8 | 3 | 4 | 0 |
| total | TOTAL the 10 predicted | 15,405 | 5,603 | 7,380 | 2,050 | 1,358 | 1,161 | 5,779 | 1,601 | 1,933 | 489 |
| total | TOTAL Network + rest | 10,819 | 3,413 | 5,222 | 1,446 | 1,136 | 1,088 | 3,738 | 1,484 | 1,807 | 377 |
| total | TOTAL the 15 device issues | 26,224 | 9,016 | 12,602 | 3,496 | 2,494 | 2,249 | 9,517 | 3,085 | 3,740 | 866 |

hours (uncapped):

| group | issue | whole period | history W05-W21 | development W22-W37 | fold 1 check W28-W31 | fold 2 check W32-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 | test W38-W42 | dropped W43+ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| predicted (10) | Slow / unresponsive | 499,523 | 274,619 | 183,797 | 46,750 | 35,527 | 24,498 | 150,672 | 33,124 | 38,119 | 2,987 |
| predicted (10) | Driver reinstall | 165,611 | 106,931 | 53,158 | 7,481 | 6,365 | 2,773 | 47,115 | 6,043 | 5,357 | 164 |
| predicted (10) | Component failure | 74,100 | 36,526 | 30,702 | 9,267 | 7,766 | 3,458 | 24,810 | 5,892 | 6,410 | 462 |
| predicted (10) | Windows OS issue | 65,251 | 28,718 | 28,342 | 7,073 | 5,537 | 5,217 | 20,986 | 7,356 | 7,784 | 408 |
| predicted (10) | Wi-Fi | 98,779 | 63,700 | 30,550 | 3,762 | 3,532 | 5,674 | 23,119 | 7,431 | 4,443 | 86 |
| predicted (10) | Freezing / hanging | 96,011 | 36,399 | 54,685 | 7,560 | 25,118 | 6,328 | 30,992 | 23,693 | 4,793 | 134 |
| predicted (10) | Disk space / storage | 51,463 | 25,701 | 21,026 | 3,929 | 3,281 | 1,654 | 18,760 | 2,266 | 4,204 | 533 |
| predicted (10) | Crash / blue screen / restart | 186,373 | 113,984 | 62,797 | 15,580 | 19,754 | 5,071 | 52,704 | 10,094 | 9,390 | 202 |
| predicted (10) | Boot / power | 70,602 | 45,877 | 22,519 | 5,256 | 5,323 | 2,382 | 18,413 | 4,106 | 1,793 | 413 |
| predicted (10) | Battery / charger | 19,897 | 10,158 | 6,864 | 957 | 3,449 | 1,306 | 5,218 | 1,645 | 2,395 | 480 |
| Network (watch) | Network connectivity | 107,895 | 44,872 | 52,845 | 5,800 | 14,579 | 8,576 | 33,064 | 19,781 | 9,782 | 396 |
| rest (left out) | PC whole-unit / hardware replacement | 481,936 | 68,266 | 311,011 | 85,940 | 78,697 | 75,732 | 211,073 | 99,938 | 97,046 | 5,613 |
| rest (left out) | Monitor / display / screen | 150,890 | 69,483 | 67,577 | 15,764 | 11,281 | 12,256 | 52,861 | 14,716 | 13,025 | 805 |
| rest (left out) | PC offline | 73,254 | 26,633 | 37,829 | 9,212 | 8,539 | 7,092 | 26,519 | 11,310 | 8,517 | 275 |
| rest (left out) | Memory (RAM) | 7,480 | 3,783 | 3,358 | 143 | 1,208 | 4 | 2,693 | 665 | 338 | 0 |
| total | TOTAL the 10 predicted | 1,327,608 | 742,612 | 494,439 | 107,617 | 115,652 | 58,361 | 392,790 | 101,648 | 84,688 | 5,869 |
| total | TOTAL Network + rest | 821,455 | 213,037 | 472,621 | 116,859 | 114,303 | 103,659 | 326,210 | 146,410 | 128,708 | 7,090 |
| total | TOTAL the 15 device issues | 2,149,063 | 955,649 | 967,060 | 224,476 | 229,955 | 162,020 | 719,001 | 248,059 | 213,396 | 12,959 |

tickets with no resolved time:

| group | issue | whole period | history W05-W21 | development W22-W37 | fold 1 check W28-W31 | fold 2 check W32-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 | test W38-W42 | dropped W43+ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| predicted (10) | Slow / unresponsive | 106 | 18 | 23 | 5 | 6 | 6 | 15 | 8 | 47 | 18 |
| predicted (10) | Driver reinstall | 50 | 21 | 21 | 2 | 11 | 5 | 11 | 10 | 3 | 5 |
| predicted (10) | Component failure | 6 | 0 | 6 | 3 | 0 | 0 | 6 | 0 | 0 | 0 |
| predicted (10) | Windows OS issue | 19 | 3 | 8 | 2 | 3 | 2 | 4 | 4 | 4 | 4 |
| predicted (10) | Wi-Fi | 31 | 16 | 10 | 1 | 3 | 1 | 7 | 3 | 1 | 4 |
| predicted (10) | Freezing / hanging | 28 | 4 | 5 | 0 | 1 | 3 | 2 | 3 | 10 | 9 |
| predicted (10) | Disk space / storage | 14 | 2 | 6 | 0 | 4 | 1 | 5 | 1 | 2 | 4 |
| predicted (10) | Crash / blue screen / restart | 41 | 16 | 12 | 2 | 4 | 3 | 8 | 4 | 7 | 6 |
| predicted (10) | Boot / power | 24 | 1 | 12 | 3 | 5 | 4 | 7 | 5 | 3 | 8 |
| predicted (10) | Battery / charger | 24 | 11 | 5 | 2 | 0 | 2 | 3 | 2 | 3 | 5 |
| Network (watch) | Network connectivity | 23 | 6 | 11 | 1 | 4 | 4 | 5 | 6 | 4 | 2 |
| rest (left out) | PC whole-unit / hardware replacement | 189 | 20 | 46 | 6 | 10 | 21 | 17 | 29 | 27 | 96 |
| rest (left out) | Monitor / display / screen | 196 | 68 | 69 | 13 | 20 | 16 | 50 | 19 | 32 | 27 |
| rest (left out) | PC offline | 310 | 134 | 129 | 39 | 15 | 36 | 92 | 37 | 40 | 7 |
| rest (left out) | Memory (RAM) | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 |
| total | TOTAL the 10 predicted | 343 | 92 | 108 | 20 | 37 | 27 | 68 | 40 | 80 | 63 |
| total | TOTAL Network + rest | 721 | 228 | 255 | 59 | 49 | 77 | 164 | 91 | 106 | 132 |
| total | TOTAL the 15 device issues | 1,064 | 320 | 363 | 79 | 86 | 104 | 232 | 131 | 186 | 195 |

Other blocks (fold train blocks) are in `table3_per_issue_each_once.csv`. Every ticket that fits an issue (not once), whole period / development / test: `table3b_per_issue_every_issue_it_fits.csv`.

PC types: the 15 device issues each once - Windows 21,324, Mac 3,895, VM 1,005.

## Table 4. The 10 predicted issues together (each ticket once)

| block | tickets | no resolved time | hours | P tickets in block | share of P tickets |
|---|---|---|---|---|---|
| whole period | 15,405 | 343 | 1,327,608 | 120,695 | 12.8% |
| history W05-W21 | 5,603 | 92 | 742,612 | 43,584 | 12.9% |
| development W22-W37 | 7,380 | 108 | 494,439 | 55,063 | 13.4% |
| fold 1 train W22-W27 | 2,811 | 24 | 212,809 | 19,290 | 14.6% |
| fold 1 check W28-W31 | 2,050 | 20 | 107,617 | 14,940 | 13.7% |
| fold 2 train W22-W31 | 4,861 | 44 | 320,426 | 34,230 | 14.2% |
| fold 2 check W32-W34 | 1,358 | 37 | 115,652 | 10,617 | 12.8% |
| fold 3 train W22-W34 | 6,219 | 81 | 436,078 | 44,847 | 13.9% |
| fold 3 check W35-W37 | 1,161 | 27 | 58,361 | 10,216 | 11.4% |
| final train W22-W33 | 5,779 | 68 | 392,790 | 41,400 | 14.0% |
| calibration W34-W37 | 1,601 | 40 | 101,648 | 13,663 | 11.7% |
| test W38-W42 | 1,933 | 80 | 84,688 | 17,406 | 11.1% |
| dropped W43+ | 489 | 63 | 5,869 | 4,642 | 10.5% |

PC types: Windows 12,063, Mac 2,606, VM 736.

## Table 5. Cases per issue (PC-Saturdays with a ticket of the issue in the next 7 days; PCs with 7+ reading days in the 43 days before the Saturday)

| issue | fold 1 train W22-W27 | fold 1 check W28-W31 | fold 2 train W22-W31 | fold 2 check W32-W34 | fold 3 train W22-W34 | fold 3 check W35-W37 | final train W22-W33 | calibration W34-W37 |
|---|---|---|---|---|---|---|---|---|
| (eligible PC-Saturday rows) | 1,924,637 | 1,340,249 | 3,264,886 | 1,047,549 | 4,312,435 | 1,065,439 | 3,961,044 | 1,416,830 |
| Slow / unresponsive | 1,061 | 746 | 1,807 | 409 | 2,216 | 470 | 2,098 | 588 |
| Driver reinstall | 510 | 300 | 810 | 118 | 928 | 128 | 886 | 170 |
| Component failure | 341 | 314 | 655 | 199 | 854 | 175 | 794 | 235 |
| Windows OS issue | 274 | 216 | 490 | 135 | 625 | 128 | 592 | 161 |
| Wi-Fi | 478 | 88 | 566 | 47 | 613 | 51 | 596 | 68 |
| Freezing / hanging | 188 | 128 | 316 | 129 | 445 | 88 | 412 | 121 |
| Disk space / storage | 223 | 145 | 368 | 81 | 449 | 66 | 424 | 91 |
| Crash / blue screen / restart | 190 | 143 | 333 | 84 | 417 | 73 | 394 | 96 |
| Boot / power | 122 | 125 | 247 | 86 | 333 | 72 | 302 | 103 |
| Battery / charger | 98 | 68 | 166 | 69 | 235 | 50 | 214 | 71 |
| Network connectivity | 383 | 195 | 578 | 146 | 724 | 153 | 679 | 198 |
| PC whole-unit / hardware replacement | 518 | 630 | 1,148 | 563 | 1,711 | 495 | 1,509 | 697 |
| Monitor / display / screen | 576 | 468 | 1,044 | 335 | 1,379 | 286 | 1,269 | 396 |
| PC offline | 306 | 227 | 533 | 174 | 707 | 187 | 648 | 246 |
| Memory (RAM) | 6 <30 | 7 <30 | 13 <30 | 4 <30 | 17 <30 | 0 <30 | 15 <30 | 2 <30 |
| any of the 10 predicted | 2,661 | 1,855 | 4,516 | 1,152 | 5,668 | 1,078 | 5,327 | 1,419 |

'<30' = under 30 cases. A case is a PC-Saturday of the set with a ticket of the issue (counted under every issue it fits) opened from that Saturday to the next Friday; the label window of the last Saturday of a block runs into the next block (no purge applied). Tickets of W38 and later are used only as labels of the W37 Saturday (opened 12-18 Sep, W37-W38).

PC types: eligible PCs at the Saturday of W37 - Windows 289,581, Mac 38,341, VM 27,979; cases of any of the 10 in the final train - Windows 4,343, Mac 767, VM 217.

