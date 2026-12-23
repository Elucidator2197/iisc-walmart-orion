# Issue B: ticket time bands

Written for the project team. Produced by `src/ew/issue_b/time_bands.py` (local store only; read-only; no PC names, serials, user names, ticket numbers or ticket text; no reading or prediction from W37 onward). CSV: docs/build_log/ISSUE_B_TIME_BANDS.csv.

## Definitions

- Tickets, blocks and hours exactly as ISSUE_B_REPORT_TABLES.md: population P tickets of the 8 issues, each in the Saturday window it opened in (train W22-W31, validation W32-W36, test W37-W41, live W42-W43), each counted once under its first issue in training-block order (Slow / unresponsive, Driver reinstall, Wi-Fi, Disk space / storage, Freezing / hanging, Crash / blue screen / restart, Boot / power, Battery / charger); hours = resolved_at minus opened_at of the ticket, no cap. A band total is the sum of the hours of its tickets.
- Bands (hours h): under 1 hour (h < 1); 1 to 8 hours (1 <= h < 8); 8 to 24 hours (8 <= h < 24); 1 to 3 days (24 <= h < 72); 3 to 7 days (72 <= h < 168); 7 to 30 days (168 <= h < 720); over 30 days (h >= 720); **no resolved time** = its own row (counted in tickets, no hours). Share of tickets is of all tickets of the group including those with no resolved time; share of hours is of the total hours of the group.

## Table 1. Tickets and hours by time band, per block

**train W22-W31**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 2,031 | 43.3% | 616.3 | 0.2% |
| 1 to 8 hours | 978 | 20.9% | 2,782.6 | 0.8% |
| 8 to 24 hours | 272 | 5.8% | 4,796.2 | 1.4% |
| 1 to 3 days | 366 | 7.8% | 15,131.1 | 4.5% |
| 3 to 7 days | 435 | 9.3% | 51,050.0 | 15.1% |
| 7 to 30 days | 457 | 9.8% | 144,839.1 | 42.8% |
| over 30 days | 98 | 2.1% | 119,356.2 | 35.3% |
| no resolved time | 49 | 1.0% | 0.0 |  |
| TOTAL | 4,686 | 100.0% | 338,571.7 | 100.0% |

**validation W32-W36**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 815 | 45.6% | 240.3 | 0.2% |
| 1 to 8 hours | 246 | 13.8% | 692.3 | 0.7% |
| 8 to 24 hours | 120 | 6.7% | 2,221.4 | 2.1% |
| 1 to 3 days | 159 | 8.9% | 6,711.3 | 6.4% |
| 3 to 7 days | 138 | 7.7% | 15,998.9 | 15.2% |
| 7 to 30 days | 165 | 9.2% | 51,520.5 | 49.1% |
| over 30 days | 25 | 1.4% | 27,614.2 | 26.3% |
| no resolved time | 119 | 6.7% | 0.0 |  |
| TOTAL | 1,787 | 100.0% | 104,998.9 | 100.0% |

**test W37-W41**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 702 | 41.4% | 216.5 | 0.3% |
| 1 to 8 hours | 283 | 16.7% | 771.1 | 1.2% |
| 8 to 24 hours | 127 | 7.5% | 2,260.0 | 3.5% |
| 1 to 3 days | 175 | 10.3% | 7,136.5 | 11.0% |
| 3 to 7 days | 140 | 8.3% | 16,459.3 | 25.4% |
| 7 to 30 days | 155 | 9.1% | 37,183.4 | 57.3% |
| over 30 days | 1 | 0.1% | 890.9 | 1.4% |
| no resolved time | 113 | 6.7% | 0.0 |  |
| TOTAL | 1,696 | 100.0% | 64,917.7 | 100.0% |

**live W42-W43**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 129 | 44.8% | 39.9 | 1.8% |
| 1 to 8 hours | 50 | 17.4% | 145.1 | 6.6% |
| 8 to 24 hours | 19 | 6.6% | 334.7 | 15.1% |
| 1 to 3 days | 22 | 7.6% | 930.2 | 42.1% |
| 3 to 7 days | 8 | 2.8% | 762.2 | 34.5% |
| 7 to 30 days | 0 | 0.0% | 0.0 | 0.0% |
| over 30 days | 0 | 0.0% | 0.0 | 0.0% |
| no resolved time | 60 | 20.8% | 0.0 |  |
| TOTAL | 288 | 100.0% | 2,212.1 | 100.0% |

### 1b. Validation (W32-W36), per issue (each ticket once)

**Slow / unresponsive**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 422 | 53.6% | 130.7 | 0.4% |
| 1 to 8 hours | 102 | 13.0% | 265.1 | 0.8% |
| 8 to 24 hours | 37 | 4.7% | 684.4 | 2.1% |
| 1 to 3 days | 53 | 6.7% | 2,221.7 | 6.9% |
| 3 to 7 days | 70 | 8.9% | 8,029.9 | 24.9% |
| 7 to 30 days | 59 | 7.5% | 17,980.4 | 55.8% |
| over 30 days | 3 | 0.4% | 2,882.1 | 9.0% |
| no resolved time | 41 | 5.2% | 0.0 |  |
| TOTAL | 787 | 100.0% | 32,194.2 | 100.0% |

**Freezing / hanging**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 54 | 34.8% | 7.3 | 0.0% |
| 1 to 8 hours | 8 | 5.2% | 21.8 | 0.1% |
| 8 to 24 hours | 23 | 14.8% | 426.7 | 1.5% |
| 1 to 3 days | 16 | 10.3% | 654.2 | 2.4% |
| 3 to 7 days | 11 | 7.1% | 1,291.6 | 4.7% |
| 7 to 30 days | 15 | 9.7% | 5,634.9 | 20.4% |
| over 30 days | 17 | 11.0% | 19,629.5 | 71.0% |
| no resolved time | 11 | 7.1% | 0.0 |  |
| TOTAL | 155 | 100.0% | 27,666.0 | 100.0% |

**Crash / blue screen / restart**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 19 | 17.6% | 6.8 | 0.0% |
| 1 to 8 hours | 15 | 13.9% | 42.8 | 0.3% |
| 8 to 24 hours | 2 | 1.9% | 43.5 | 0.3% |
| 1 to 3 days | 15 | 13.9% | 616.2 | 3.7% |
| 3 to 7 days | 8 | 7.4% | 944.2 | 5.7% |
| 7 to 30 days | 35 | 32.4% | 13,087.7 | 79.0% |
| over 30 days | 2 | 1.9% | 1,833.5 | 11.1% |
| no resolved time | 12 | 11.1% | 0.0 |  |
| TOTAL | 108 | 100.0% | 16,574.7 | 100.0% |

**Boot / power**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 60 | 37.5% | 19.0 | 0.2% |
| 1 to 8 hours | 28 | 17.5% | 67.7 | 0.9% |
| 8 to 24 hours | 9 | 5.6% | 193.9 | 2.4% |
| 1 to 3 days | 17 | 10.6% | 738.5 | 9.3% |
| 3 to 7 days | 17 | 10.6% | 2,096.7 | 26.4% |
| 7 to 30 days | 11 | 6.9% | 2,620.0 | 33.0% |
| over 30 days | 2 | 1.2% | 2,209.3 | 27.8% |
| no resolved time | 16 | 10.0% | 0.0 |  |
| TOTAL | 160 | 100.0% | 7,945.0 | 100.0% |

**Disk space / storage**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 35 | 17.9% | 5.6 | 0.1% |
| 1 to 8 hours | 49 | 25.1% | 161.3 | 1.7% |
| 8 to 24 hours | 26 | 13.3% | 439.5 | 4.5% |
| 1 to 3 days | 38 | 19.5% | 1,684.5 | 17.3% |
| 3 to 7 days | 20 | 10.3% | 2,127.3 | 21.9% |
| 7 to 30 days | 22 | 11.3% | 5,308.9 | 54.6% |
| over 30 days | 0 | 0.0% | 0.0 | 0.0% |
| no resolved time | 5 | 2.6% | 0.0 |  |
| TOTAL | 195 | 100.0% | 9,727.0 | 100.0% |

**Driver reinstall**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 180 | 71.4% | 52.5 | 1.1% |
| 1 to 8 hours | 26 | 10.3% | 74.0 | 1.6% |
| 8 to 24 hours | 9 | 3.6% | 163.1 | 3.5% |
| 1 to 3 days | 3 | 1.2% | 132.5 | 2.8% |
| 3 to 7 days | 3 | 1.2% | 396.3 | 8.5% |
| 7 to 30 days | 10 | 4.0% | 3,837.1 | 82.4% |
| over 30 days | 0 | 0.0% | 0.0 | 0.0% |
| no resolved time | 21 | 8.3% | 0.0 |  |
| TOTAL | 252 | 100.0% | 4,655.5 | 100.0% |

**Wi-Fi**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 26 | 27.4% | 11.4 | 0.2% |
| 1 to 8 hours | 12 | 12.6% | 46.0 | 0.8% |
| 8 to 24 hours | 12 | 12.6% | 234.0 | 4.1% |
| 1 to 3 days | 15 | 15.8% | 588.5 | 10.4% |
| 3 to 7 days | 7 | 7.4% | 893.3 | 15.8% |
| 7 to 30 days | 12 | 12.6% | 2,837.8 | 50.0% |
| over 30 days | 1 | 1.1% | 1,059.9 | 18.7% |
| no resolved time | 10 | 10.5% | 0.0 |  |
| TOTAL | 95 | 100.0% | 5,670.9 | 100.0% |

**Battery / charger**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 19 | 54.3% | 7.0 | 1.2% |
| 1 to 8 hours | 6 | 17.1% | 13.6 | 2.4% |
| 8 to 24 hours | 2 | 5.7% | 36.4 | 6.4% |
| 1 to 3 days | 2 | 5.7% | 75.1 | 13.3% |
| 3 to 7 days | 2 | 5.7% | 219.6 | 38.8% |
| 7 to 30 days | 1 | 2.9% | 213.8 | 37.8% |
| over 30 days | 0 | 0.0% | 0.0 | 0.0% |
| no resolved time | 3 | 8.6% | 0.0 |  |
| TOTAL | 35 | 100.0% | 565.5 | 100.0% |

## Table 2. Validation: the tickets named correctly, by time band

Tickets whose issue the rule named correctly (one of the ticket's issues in the top 3, or the top 1) among the 1,345 scorable tickets; tickets and total hours per band; 'scorable' = all 1,345 for comparison.

**random forest, top 3**

| band | scorable: tickets | scorable: hours | random forest, top 3: tickets | random forest, top 3: hours | random forest, top 3: share of its tickets | random forest, top 3: share of scorable hours |
|---|---|---|---|---|---|---|
| under 1 hour | 614 | 195.1 | 541 | 171.3 | 47.8% | 87.8% |
| 1 to 8 hours | 175 | 492.7 | 149 | 410.7 | 13.2% | 83.4% |
| 8 to 24 hours | 96 | 1,736.9 | 83 | 1,485.1 | 7.3% | 85.5% |
| 1 to 3 days | 115 | 4,884.7 | 93 | 4,000.0 | 8.2% | 81.9% |
| 3 to 7 days | 103 | 11,787.8 | 90 | 10,203.3 | 8.0% | 86.6% |
| 7 to 30 days | 132 | 43,111.6 | 88 | 27,462.8 | 7.8% | 63.7% |
| over 30 days | 22 | 24,748.5 | 19 | 22,135.4 | 1.7% | 89.4% |
| no resolved time | 88 | 0.0 | 68 | 0.0 | 6.0% |  |
| TOTAL | 1,345 | 86,957.2 | 1,131 | 65,868.6 | 100.0% | 75.7% |

**random forest, top 1**

| band | scorable: tickets | scorable: hours | random forest, top 1: tickets | random forest, top 1: hours | random forest, top 1: share of its tickets | random forest, top 1: share of scorable hours |
|---|---|---|---|---|---|---|
| under 1 hour | 614 | 195.1 | 293 | 96.6 | 43.2% | 49.5% |
| 1 to 8 hours | 175 | 492.7 | 99 | 275.0 | 14.6% | 55.8% |
| 8 to 24 hours | 96 | 1,736.9 | 64 | 1,127.0 | 9.4% | 64.9% |
| 1 to 3 days | 115 | 4,884.7 | 69 | 2,964.9 | 10.2% | 60.7% |
| 3 to 7 days | 103 | 11,787.8 | 51 | 5,520.7 | 7.5% | 46.8% |
| 7 to 30 days | 132 | 43,111.6 | 51 | 15,064.2 | 7.5% | 34.9% |
| over 30 days | 22 | 24,748.5 | 14 | 16,486.2 | 2.1% | 66.6% |
| no resolved time | 88 | 0.0 | 38 | 0.0 | 5.6% |  |
| TOTAL | 1,345 | 86,957.2 | 679 | 41,534.6 | 100.0% | 47.8% |

**rule b (own last 3), top 3**

| band | scorable: tickets | scorable: hours | rule b (own last 3), top 3: tickets | rule b (own last 3), top 3: hours | rule b (own last 3), top 3: share of its tickets | rule b (own last 3), top 3: share of scorable hours |
|---|---|---|---|---|---|---|
| under 1 hour | 614 | 195.1 | 528 | 171.3 | 53.5% | 87.8% |
| 1 to 8 hours | 175 | 492.7 | 135 | 374.2 | 13.7% | 75.9% |
| 8 to 24 hours | 96 | 1,736.9 | 62 | 1,110.8 | 6.3% | 64.0% |
| 1 to 3 days | 115 | 4,884.7 | 67 | 2,821.6 | 6.8% | 57.8% |
| 3 to 7 days | 103 | 11,787.8 | 70 | 7,973.3 | 7.1% | 67.6% |
| 7 to 30 days | 132 | 43,111.6 | 65 | 20,086.2 | 6.6% | 46.6% |
| over 30 days | 22 | 24,748.5 | 3 | 2,883.3 | 0.3% | 11.7% |
| no resolved time | 88 | 0.0 | 57 | 0.0 | 5.8% |  |
| TOTAL | 1,345 | 86,957.2 | 987 | 35,420.6 | 100.0% | 40.7% |

**rule b (own last 3), top 1**

| band | scorable: tickets | scorable: hours | rule b (own last 3), top 1: tickets | rule b (own last 3), top 1: hours | rule b (own last 3), top 1: share of its tickets | rule b (own last 3), top 1: share of scorable hours |
|---|---|---|---|---|---|---|
| under 1 hour | 614 | 195.1 | 354 | 119.3 | 50.0% | 61.2% |
| 1 to 8 hours | 175 | 492.7 | 106 | 289.1 | 15.0% | 58.7% |
| 8 to 24 hours | 96 | 1,736.9 | 46 | 818.9 | 6.5% | 47.1% |
| 1 to 3 days | 115 | 4,884.7 | 52 | 2,188.1 | 7.3% | 44.8% |
| 3 to 7 days | 103 | 11,787.8 | 59 | 6,546.3 | 8.3% | 55.5% |
| 7 to 30 days | 132 | 43,111.6 | 48 | 14,567.6 | 6.8% | 33.8% |
| over 30 days | 22 | 24,748.5 | 3 | 2,883.3 | 0.4% | 11.7% |
| no resolved time | 88 | 0.0 | 40 | 0.0 | 5.6% |  |
| TOTAL | 1,345 | 86,957.2 | 708 | 27,412.5 | 100.0% | 31.5% |

## Table 3. The 20 longest validation tickets

Hours = resolved minus opened. 'Tickets of the group resolved that day' counts the tickets of the whole local ticket store with that assignment group and that resolution date (this ticket included); '10+ others' = at least 10 other tickets of the same group resolved the same calendar day (count of at least 11). **18 of the 20** were resolved on the same day as 10 or more other tickets of the same group. The 20 hold 23,469.1 h = 22.4% of the 104,998.9 h of all 1,787 validation tickets.

| rank | issue | opened | resolved | hours | days | assignment group | tickets of the group resolved that day | 10+ others the same day | forest named it (top 3) | rule b named it (top 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Boot / power | 2026-08-09 | 2026-10-09 | 1,455.2 | 60.6 | STAR - Parts | 18 | yes | yes | no |
| 2 | Freezing / hanging | 2026-08-14 | 2026-10-06 | 1,266.0 | 52.7 | OPS - PS - Learning | 221 | yes | yes | no |
| 3 | Freezing / hanging | 2026-08-17 | 2026-10-08 | 1,244.1 | 51.8 | OPS - PS - Learning | 89 | yes | yes | no |
| 4 | Freezing / hanging | 2026-08-15 | 2026-10-06 | 1,239.5 | 51.6 | OPS - PS - Learning | 221 | yes | yes | no |
| 5 | Freezing / hanging | 2026-08-16 | 2026-10-06 | 1,221.8 | 50.9 | OPS - PS - Learning | 221 | yes | yes | no |
| 6 | Freezing / hanging | 2026-08-17 | 2026-10-07 | 1,217.5 | 50.7 | OPS - PS - Learning | 104 | yes | yes | no |
| 7 | Freezing / hanging | 2026-08-16 | 2026-10-06 | 1,213.8 | 50.6 | OPS - PS - Learning | 221 | yes | yes | no |
| 8 | Freezing / hanging | 2026-08-19 | 2026-10-08 | 1,201.7 | 50.1 | OPS - PS - Learning | 89 | yes | yes | no |
| 9 | Freezing / hanging | 2026-08-17 | 2026-10-06 | 1,201.1 | 50.0 | OPS - PS - Learning | 221 | yes | yes | no |
| 10 | Freezing / hanging | 2026-08-17 | 2026-10-06 | 1,198.4 | 49.9 | OPS - PS - Learning | 221 | yes | yes | no |
| 11 | Freezing / hanging | 2026-08-17 | 2026-10-06 | 1,193.6 | 49.7 | OPS - PS - Learning | 221 | yes | yes | no |
| 12 | Freezing / hanging | 2026-08-18 | 2026-10-06 | 1,170.7 | 48.8 | OPS - PS - Learning | 221 | yes | yes | no |
| 13 | Freezing / hanging | 2026-08-18 | 2026-10-06 | 1,168.1 | 48.7 | OPS - PS - Learning | 221 | yes | yes | no |
| 14 | Freezing / hanging | 2026-08-19 | 2026-10-06 | 1,154.8 | 48.1 | OPS - PS - Learning | 221 | yes | yes | no |
| 15 | Freezing / hanging | 2026-08-19 | 2026-10-06 | 1,152.9 | 48.0 | OPS - PS - Learning | 221 | yes | yes | no |
| 16 | Wi-Fi | 2026-08-17 | 2026-09-30 | 1,059.9 | 44.2 | SD - FS - NOC - Enterprise | 244 | yes | no | yes |
| 17 | Slow / unresponsive + Freezing / hanging | 2026-08-19 | 2026-10-02 | 1,058.7 | 44.1 | NCR - Canada - Dispatched | 143 | yes | no row (not scorable) | no row (not scorable) |
| 18 | Crash / blue screen / restart | 2026-08-13 | 2026-09-25 | 1,034.4 | 43.1 | APEX - Enterprise Tech Spot - Hoboken | 8 | no | no row (not scorable) | no row (not scorable) |
| 19 | Freezing / hanging | 2026-08-26 | 2026-10-08 | 1,026.6 | 42.8 | OPS - PS - Learning | 89 | yes | yes | no |
| 20 | Slow / unresponsive | 2026-08-14 | 2026-09-24 | 990.4 | 41.3 | Infosec - NADA | 2 | no | yes | yes |

The same (group, resolution day) pairs inside the 20:

| assignment group | resolved | of the 20 |
|---|---|---|
| OPS - PS - Learning | 2026-10-06 | 11 |
| OPS - PS - Learning | 2026-10-08 | 3 |
| APEX - Enterprise Tech Spot - Hoboken | 2026-09-25 | 1 |
| Infosec - NADA | 2026-09-24 | 1 |
| NCR - Canada - Dispatched | 2026-10-02 | 1 |
| OPS - PS - Learning | 2026-10-07 | 1 |
| SD - FS - NOC - Enterprise | 2026-09-30 | 1 |
| STAR - Parts | 2026-10-09 | 1 |

## Check against ISSUE_B_REPORT_TABLES.md

**The band totals add up to the totals of ISSUE_B_REPORT_TABLES.md: 28 of 28 comparisons are identical** (tickets, tickets with no resolved time, hours, the tickets and hours open over 7 days = the two 7+ day bands, the named-correctly totals of the forest and rule b, and the per-issue validation totals).

| item | this document | ISSUE_B_REPORT_TABLES | same |
|---|---|---|---|
| train W22-W31: band tickets / total tickets | 4,686 | 4,686 | yes |
| train W22-W31: no-resolved-time row / no resolved time | 49 | 49 | yes |
| train W22-W31: band hours / total hours | 338,571.7 | 338,571.7 | yes |
| train W22-W31: 7+ day bands / tickets open over 7 days and their hours | 555 / 264,195.4 | 555 / 264,195.4 | yes |
| validation W32-W36: band tickets / total tickets | 1,787 | 1,787 | yes |
| validation W32-W36: no-resolved-time row / no resolved time | 119 | 119 | yes |
| validation W32-W36: band hours / total hours | 104,998.9 | 104,998.9 | yes |
| validation W32-W36: 7+ day bands / tickets open over 7 days and their hours | 190 / 79,134.8 | 190 / 79,134.8 | yes |
| test W37-W41: band tickets / total tickets | 1,696 | 1,696 | yes |
| test W37-W41: no-resolved-time row / no resolved time | 113 | 113 | yes |
| test W37-W41: band hours / total hours | 64,917.7 | 64,917.7 | yes |
| test W37-W41: 7+ day bands / tickets open over 7 days and their hours | 156 / 38,074.2 | 156 / 38,074.2 | yes |
| live W42-W43: band tickets / total tickets | 288 | 288 | yes |
| live W42-W43: no-resolved-time row / no resolved time | 60 | 60 | yes |
| live W42-W43: band hours / total hours | 2,212.1 | 2,212.1 | yes |
| live W42-W43: 7+ day bands / tickets open over 7 days and their hours | 0 / 0.0 | 0 / 0.0 | yes |
| validation named random forest, top 3: band tickets / hours | 1,131 / 65,868.6 | 1,131 / 65,868.6 | yes |
| validation named random forest, top 1: band tickets / hours | 679 / 41,534.6 | 679 / 41,534.6 | yes |
| validation named rule b (own last 3), top 3: band tickets / hours | 987 / 35,420.6 | 987 / 35,420.6 | yes |
| validation named rule b (own last 3), top 1: band tickets / hours | 708 / 27,412.5 | 708 / 27,412.5 | yes |
| validation / Slow / unresponsive: band tickets / hours | 787 / 32,194.2 | 787 / 32,194.2 | yes |
| validation / Freezing / hanging: band tickets / hours | 155 / 27,666.0 | 155 / 27,666.0 | yes |
| validation / Crash / blue screen / restart: band tickets / hours | 108 / 16,574.7 | 108 / 16,574.7 | yes |
| validation / Boot / power: band tickets / hours | 160 / 7,945.0 | 160 / 7,945.0 | yes |
| validation / Disk space / storage: band tickets / hours | 195 / 9,727.0 | 195 / 9,727.0 | yes |
| validation / Driver reinstall: band tickets / hours | 252 / 4,655.5 | 252 / 4,655.5 | yes |
| validation / Wi-Fi: band tickets / hours | 95 / 5,670.9 | 95 / 5,670.9 | yes |
| validation / Battery / charger: band tickets / hours | 35 / 565.5 | 35 / 565.5 | yes |

