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
| under 1 hour | 811 | 45.1% | 238.9 | 0.2% |
| 1 to 8 hours | 246 | 13.7% | 692.3 | 0.5% |
| 8 to 24 hours | 120 | 6.7% | 2,221.4 | 1.7% |
| 1 to 3 days | 159 | 8.8% | 6,747.4 | 5.1% |
| 3 to 7 days | 162 | 9.0% | 18,903.8 | 14.4% |
| 7 to 30 days | 212 | 11.8% | 69,188.1 | 52.7% |
| over 30 days | 31 | 1.7% | 33,381.9 | 25.4% |
| no resolved time | 57 | 3.2% | 0.0 |  |
| TOTAL | 1,798 | 100.0% | 131,373.7 | 100.0% |

**test W37-W41**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 701 | 41.0% | 216.4 | 0.3% |
| 1 to 8 hours | 282 | 16.5% | 769.5 | 0.9% |
| 8 to 24 hours | 129 | 7.5% | 2,306.6 | 2.8% |
| 1 to 3 days | 176 | 10.3% | 7,182.8 | 8.8% |
| 3 to 7 days | 140 | 8.2% | 16,459.3 | 20.1% |
| 7 to 30 days | 190 | 11.1% | 51,524.9 | 63.1% |
| over 30 days | 4 | 0.2% | 3,257.7 | 4.0% |
| no resolved time | 87 | 5.1% | 0.0 |  |
| TOTAL | 1,709 | 100.0% | 81,717.3 | 100.0% |

**live W42-W43**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 209 | 47.1% | 57.2 | 1.0% |
| 1 to 8 hours | 82 | 18.5% | 234.9 | 4.0% |
| 8 to 24 hours | 24 | 5.4% | 445.0 | 7.6% |
| 1 to 3 days | 31 | 7.0% | 1,365.1 | 23.4% |
| 3 to 7 days | 31 | 7.0% | 3,346.5 | 57.5% |
| 7 to 30 days | 2 | 0.5% | 375.9 | 6.5% |
| over 30 days | 0 | 0.0% | 0.0 | 0.0% |
| no resolved time | 65 | 14.6% | 0.0 |  |
| TOTAL | 444 | 100.0% | 5,824.6 | 100.0% |

### 1b. Validation (W32-W36), per issue (each ticket once)

**Slow / unresponsive**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 420 | 52.6% | 129.8 | 0.3% |
| 1 to 8 hours | 102 | 12.8% | 265.1 | 0.6% |
| 8 to 24 hours | 37 | 4.6% | 684.4 | 1.5% |
| 1 to 3 days | 52 | 6.5% | 2,190.6 | 4.8% |
| 3 to 7 days | 82 | 10.3% | 9,525.3 | 21.0% |
| 7 to 30 days | 86 | 10.8% | 28,323.1 | 62.5% |
| over 30 days | 4 | 0.5% | 4,192.7 | 9.3% |
| no resolved time | 16 | 2.0% | 0.0 |  |
| TOTAL | 799 | 100.0% | 45,311.1 | 100.0% |

**Freezing / hanging**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 54 | 35.1% | 7.3 | 0.0% |
| 1 to 8 hours | 8 | 5.2% | 21.8 | 0.1% |
| 8 to 24 hours | 23 | 14.9% | 426.7 | 1.4% |
| 1 to 3 days | 16 | 10.4% | 654.2 | 2.1% |
| 3 to 7 days | 14 | 9.1% | 1,594.9 | 5.2% |
| 7 to 30 days | 18 | 11.7% | 6,572.9 | 21.5% |
| over 30 days | 19 | 12.3% | 21,286.8 | 69.6% |
| no resolved time | 2 | 1.3% | 0.0 |  |
| TOTAL | 154 | 100.0% | 30,564.7 | 100.0% |

**Crash / blue screen / restart**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 19 | 17.6% | 6.8 | 0.0% |
| 1 to 8 hours | 15 | 13.9% | 42.8 | 0.2% |
| 8 to 24 hours | 2 | 1.9% | 43.5 | 0.2% |
| 1 to 3 days | 15 | 13.9% | 616.2 | 3.2% |
| 3 to 7 days | 11 | 10.2% | 1,357.9 | 7.1% |
| 7 to 30 days | 38 | 35.2% | 14,049.8 | 74.0% |
| over 30 days | 3 | 2.8% | 2,880.7 | 15.2% |
| no resolved time | 5 | 4.6% | 0.0 |  |
| TOTAL | 108 | 100.0% | 18,997.6 | 100.0% |

**Boot / power**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 59 | 37.3% | 18.9 | 0.2% |
| 1 to 8 hours | 28 | 17.7% | 67.7 | 0.7% |
| 8 to 24 hours | 9 | 5.7% | 193.9 | 2.1% |
| 1 to 3 days | 17 | 10.8% | 738.5 | 8.0% |
| 3 to 7 days | 19 | 12.0% | 2,341.0 | 25.2% |
| 7 to 30 days | 14 | 8.9% | 3,718.3 | 40.0% |
| over 30 days | 2 | 1.3% | 2,209.3 | 23.8% |
| no resolved time | 10 | 6.3% | 0.0 |  |
| TOTAL | 158 | 100.0% | 9,287.6 | 100.0% |

**Disk space / storage**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 35 | 17.7% | 5.6 | 0.1% |
| 1 to 8 hours | 49 | 24.7% | 161.3 | 1.5% |
| 8 to 24 hours | 26 | 13.1% | 439.5 | 4.2% |
| 1 to 3 days | 38 | 19.2% | 1,684.5 | 16.2% |
| 3 to 7 days | 23 | 11.6% | 2,459.3 | 23.6% |
| 7 to 30 days | 23 | 11.6% | 5,677.7 | 54.4% |
| over 30 days | 0 | 0.0% | 0.0 | 0.0% |
| no resolved time | 4 | 2.0% | 0.0 |  |
| TOTAL | 198 | 100.0% | 10,427.8 | 100.0% |

**Driver reinstall**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 179 | 71.3% | 52.1 | 0.8% |
| 1 to 8 hours | 26 | 10.4% | 74.0 | 1.1% |
| 8 to 24 hours | 9 | 3.6% | 163.1 | 2.4% |
| 1 to 3 days | 3 | 1.2% | 132.5 | 2.0% |
| 3 to 7 days | 4 | 1.6% | 512.4 | 7.6% |
| 7 to 30 days | 15 | 6.0% | 5,788.3 | 86.1% |
| over 30 days | 0 | 0.0% | 0.0 | 0.0% |
| no resolved time | 15 | 6.0% | 0.0 |  |
| TOTAL | 251 | 100.0% | 6,722.3 | 100.0% |

**Wi-Fi**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 26 | 27.4% | 11.4 | 0.1% |
| 1 to 8 hours | 12 | 12.6% | 46.0 | 0.5% |
| 8 to 24 hours | 12 | 12.6% | 234.0 | 2.7% |
| 1 to 3 days | 16 | 16.8% | 655.7 | 7.4% |
| 3 to 7 days | 7 | 7.4% | 893.3 | 10.1% |
| 7 to 30 days | 15 | 15.8% | 4,154.6 | 47.2% |
| over 30 days | 3 | 3.2% | 2,812.4 | 31.9% |
| no resolved time | 4 | 4.2% | 0.0 |  |
| TOTAL | 95 | 100.0% | 8,807.4 | 100.0% |

**Battery / charger**

| band | tickets | share of tickets | total hours | share of hours |
|---|---|---|---|---|
| under 1 hour | 19 | 54.3% | 7.0 | 0.6% |
| 1 to 8 hours | 6 | 17.1% | 13.6 | 1.1% |
| 8 to 24 hours | 2 | 5.7% | 36.4 | 2.9% |
| 1 to 3 days | 2 | 5.7% | 75.1 | 6.0% |
| 3 to 7 days | 2 | 5.7% | 219.6 | 17.5% |
| 7 to 30 days | 3 | 8.6% | 903.4 | 72.0% |
| over 30 days | 0 | 0.0% | 0.0 | 0.0% |
| no resolved time | 1 | 2.9% | 0.0 |  |
| TOTAL | 35 | 100.0% | 1,255.2 | 100.0% |

## Table 2. Validation: the tickets named correctly, by time band

Tickets whose issue the rule named correctly (one of the ticket's issues in the top 3, or the top 1) among the 1,345 scorable tickets; tickets and total hours per band; 'scorable' = all 1,345 for comparison.

**random forest, top 3**

| band | scorable: tickets | scorable: hours | random forest, top 3: tickets | random forest, top 3: hours | random forest, top 3: share of its tickets | random forest, top 3: share of scorable hours |
|---|---|---|---|---|---|---|
| under 1 hour | 611 | 194.3 | 538 | 170.5 | 48.0% | 87.8% |
| 1 to 8 hours | 175 | 492.7 | 149 | 410.7 | 13.3% | 83.4% |
| 8 to 24 hours | 96 | 1,736.9 | 83 | 1,485.1 | 7.4% | 85.5% |
| 1 to 3 days | 115 | 4,920.8 | 92 | 3,968.9 | 8.2% | 80.7% |
| 3 to 7 days | 116 | 13,419.2 | 103 | 11,834.8 | 9.2% | 88.2% |
| 7 to 30 days | 159 | 54,093.2 | 109 | 36,337.8 | 9.7% | 67.2% |
| over 30 days | 25 | 27,453.0 | 22 | 24,839.8 | 2.0% | 90.5% |
| no resolved time | 38 | 0.0 | 26 | 0.0 | 2.3% |  |
| TOTAL | 1,335 | 102,310.0 | 1,122 | 79,047.6 | 100.0% | 77.3% |

**random forest, top 1**

| band | scorable: tickets | scorable: hours | random forest, top 1: tickets | random forest, top 1: hours | random forest, top 1: share of its tickets | random forest, top 1: share of scorable hours |
|---|---|---|---|---|---|---|
| under 1 hour | 611 | 194.3 | 292 | 96.4 | 43.6% | 49.6% |
| 1 to 8 hours | 175 | 492.7 | 99 | 275.0 | 14.8% | 55.8% |
| 8 to 24 hours | 96 | 1,736.9 | 64 | 1,127.0 | 9.6% | 64.9% |
| 1 to 3 days | 115 | 4,920.8 | 68 | 2,933.8 | 10.1% | 59.6% |
| 3 to 7 days | 116 | 13,419.2 | 58 | 6,380.5 | 8.7% | 47.5% |
| 7 to 30 days | 159 | 54,093.2 | 60 | 19,041.1 | 9.0% | 35.2% |
| over 30 days | 25 | 27,453.0 | 15 | 17,317.0 | 2.2% | 63.1% |
| no resolved time | 38 | 0.0 | 14 | 0.0 | 2.1% |  |
| TOTAL | 1,335 | 102,310.0 | 670 | 47,170.8 | 100.0% | 46.1% |

**rule b (own last 3), top 3**

| band | scorable: tickets | scorable: hours | rule b (own last 3), top 3: tickets | rule b (own last 3), top 3: hours | rule b (own last 3), top 3: share of its tickets | rule b (own last 3), top 3: share of scorable hours |
|---|---|---|---|---|---|---|
| under 1 hour | 611 | 194.3 | 526 | 170.6 | 53.7% | 87.8% |
| 1 to 8 hours | 175 | 492.7 | 135 | 374.2 | 13.8% | 75.9% |
| 8 to 24 hours | 96 | 1,736.9 | 62 | 1,110.8 | 6.3% | 64.0% |
| 1 to 3 days | 115 | 4,920.8 | 67 | 2,857.7 | 6.8% | 58.1% |
| 3 to 7 days | 116 | 13,419.2 | 77 | 8,887.7 | 7.9% | 66.2% |
| 7 to 30 days | 159 | 54,093.2 | 85 | 28,452.7 | 8.7% | 52.6% |
| over 30 days | 25 | 27,453.0 | 3 | 2,883.3 | 0.3% | 10.5% |
| no resolved time | 38 | 0.0 | 25 | 0.0 | 2.6% |  |
| TOTAL | 1,335 | 102,310.0 | 980 | 44,736.9 | 100.0% | 43.7% |

**rule b (own last 3), top 1**

| band | scorable: tickets | scorable: hours | rule b (own last 3), top 1: tickets | rule b (own last 3), top 1: hours | rule b (own last 3), top 1: share of its tickets | rule b (own last 3), top 1: share of scorable hours |
|---|---|---|---|---|---|---|
| under 1 hour | 611 | 194.3 | 353 | 119.1 | 50.3% | 61.3% |
| 1 to 8 hours | 175 | 492.7 | 106 | 289.1 | 15.1% | 58.7% |
| 8 to 24 hours | 96 | 1,736.9 | 46 | 818.9 | 6.6% | 47.1% |
| 1 to 3 days | 115 | 4,920.8 | 52 | 2,224.2 | 7.4% | 45.2% |
| 3 to 7 days | 116 | 13,419.2 | 66 | 7,460.7 | 9.4% | 55.6% |
| 7 to 30 days | 159 | 54,093.2 | 62 | 20,651.6 | 8.8% | 38.2% |
| over 30 days | 25 | 27,453.0 | 3 | 2,883.3 | 0.4% | 10.5% |
| no resolved time | 38 | 0.0 | 14 | 0.0 | 2.0% |  |
| TOTAL | 1,335 | 102,310.0 | 702 | 34,446.7 | 100.0% | 33.7% |

## Table 3. The 20 longest validation tickets

Hours = resolved minus opened. 'Tickets of the group resolved that day' counts the tickets of the whole local ticket store with that assignment group and that resolution date (this ticket included); '10+ others' = at least 10 other tickets of the same group resolved the same calendar day (count of at least 11). **18 of the 20** were resolved on the same day as 10 or more other tickets of the same group. The 20 hold 23,809.9 h = 18.1% of the 131,373.7 h of all 1,787 validation tickets.

| rank | issue | opened | resolved | hours | days | assignment group | tickets of the group resolved that day | 10+ others the same day | forest named it (top 3) | rule b named it (top 3) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Boot / power | 2026-08-09 | 2026-10-09 | 1,455.2 | 60.6 | STAR - Parts | 17 | yes | yes | no |
| 2 | Slow / unresponsive | 2026-08-29 | 2026-10-23 | 1,310.7 | 54.6 | OPS - Health and Wellness - Pharmacy Store | 401 | yes | no row (not scorable) | no row (not scorable) |
| 3 | Freezing / hanging | 2026-08-14 | 2026-10-06 | 1,266.0 | 52.7 | OPS - PS - Learning | 228 | yes | yes | no |
| 4 | Freezing / hanging | 2026-08-17 | 2026-10-08 | 1,244.1 | 51.8 | OPS - PS - Learning | 92 | yes | yes | no |
| 5 | Freezing / hanging | 2026-08-15 | 2026-10-06 | 1,239.5 | 51.6 | OPS - PS - Learning | 228 | yes | yes | no |
| 6 | Freezing / hanging | 2026-08-16 | 2026-10-06 | 1,221.8 | 50.9 | OPS - PS - Learning | 228 | yes | yes | no |
| 7 | Freezing / hanging | 2026-08-17 | 2026-10-07 | 1,217.5 | 50.7 | OPS - PS - Learning | 109 | yes | yes | no |
| 8 | Freezing / hanging | 2026-08-16 | 2026-10-06 | 1,213.8 | 50.6 | OPS - PS - Learning | 228 | yes | yes | no |
| 9 | Freezing / hanging | 2026-08-19 | 2026-10-08 | 1,201.7 | 50.1 | OPS - PS - Learning | 92 | yes | yes | no |
| 10 | Freezing / hanging | 2026-08-17 | 2026-10-06 | 1,201.1 | 50.0 | OPS - PS - Learning | 228 | yes | yes | no |
| 11 | Freezing / hanging | 2026-08-17 | 2026-10-06 | 1,198.4 | 49.9 | OPS - PS - Learning | 228 | yes | yes | no |
| 12 | Freezing / hanging | 2026-08-17 | 2026-10-06 | 1,193.6 | 49.7 | OPS - PS - Learning | 228 | yes | yes | no |
| 13 | Freezing / hanging | 2026-08-18 | 2026-10-06 | 1,170.7 | 48.8 | OPS - PS - Learning | 228 | yes | yes | no |
| 14 | Freezing / hanging | 2026-08-18 | 2026-10-06 | 1,168.1 | 48.7 | OPS - PS - Learning | 228 | yes | yes | no |
| 15 | Freezing / hanging | 2026-08-19 | 2026-10-06 | 1,154.8 | 48.1 | OPS - PS - Learning | 228 | yes | yes | no |
| 16 | Freezing / hanging | 2026-08-19 | 2026-10-06 | 1,152.9 | 48.0 | OPS - PS - Learning | 228 | yes | yes | no |
| 17 | Wi-Fi | 2026-08-17 | 2026-09-30 | 1,059.9 | 44.2 | SD - FS - NOC - Enterprise | 244 | yes | no | yes |
| 18 | Slow / unresponsive + Freezing / hanging | 2026-08-19 | 2026-10-02 | 1,058.7 | 44.1 | NCR - Canada - Dispatched | 144 | yes | no row (not scorable) | no row (not scorable) |
| 19 | Crash / blue screen / restart | 2026-09-09 | 2026-10-22 | 1,047.1 | 43.6 | gtp-contactcentertechL1 | 5 | no | yes | no |
| 20 | Crash / blue screen / restart | 2026-08-13 | 2026-09-25 | 1,034.4 | 43.1 | APEX - Enterprise Tech Spot - Hoboken | 8 | no | no row (not scorable) | no row (not scorable) |

The same (group, resolution day) pairs inside the 20:

| assignment group | resolved | of the 20 |
|---|---|---|
| OPS - PS - Learning | 2026-10-06 | 11 |
| OPS - PS - Learning | 2026-10-08 | 2 |
| APEX - Enterprise Tech Spot - Hoboken | 2026-09-25 | 1 |
| NCR - Canada - Dispatched | 2026-10-02 | 1 |
| OPS - Health and Wellness - Pharmacy Store | 2026-10-23 | 1 |
| OPS - PS - Learning | 2026-10-07 | 1 |
| SD - FS - NOC - Enterprise | 2026-09-30 | 1 |
| STAR - Parts | 2026-10-09 | 1 |
| gtp-contactcentertechL1 | 2026-10-22 | 1 |

## Check against ISSUE_B_REPORT_TABLES.md

**The band totals add up to the totals of ISSUE_B_REPORT_TABLES.md: 28 of 28 comparisons are identical** (tickets, tickets with no resolved time, hours, the tickets and hours open over 7 days = the two 7+ day bands, the named-correctly totals of the forest and rule b, and the per-issue validation totals).

| item | this document | ISSUE_B_REPORT_TABLES | same |
|---|---|---|---|
| train W22-W31: band tickets / total tickets | 4,686 | 4,686 | yes |
| train W22-W31: no-resolved-time row / no resolved time | 49 | 49 | yes |
| train W22-W31: band hours / total hours | 338,571.7 | 338,571.7 | yes |
| train W22-W31: 7+ day bands / tickets open over 7 days and their hours | 555 / 264,195.4 | 555 / 264,195.4 | yes |
| validation W32-W36: band tickets / total tickets | 1,798 | 1,798 | yes |
| validation W32-W36: no-resolved-time row / no resolved time | 57 | 57 | yes |
| validation W32-W36: band hours / total hours | 131,373.7 | 131,373.7 | yes |
| validation W32-W36: 7+ day bands / tickets open over 7 days and their hours | 243 / 102,570.0 | 243 / 102,570.0 | yes |
| test W37-W41: band tickets / total tickets | 1,709 | 1,709 | yes |
| test W37-W41: no-resolved-time row / no resolved time | 87 | 87 | yes |
| test W37-W41: band hours / total hours | 81,717.3 | 81,717.3 | yes |
| test W37-W41: 7+ day bands / tickets open over 7 days and their hours | 194 / 54,782.7 | 194 / 54,782.7 | yes |
| live W42-W43: band tickets / total tickets | 444 | 444 | yes |
| live W42-W43: no-resolved-time row / no resolved time | 65 | 65 | yes |
| live W42-W43: band hours / total hours | 5,824.6 | 5,824.6 | yes |
| live W42-W43: 7+ day bands / tickets open over 7 days and their hours | 2 / 375.9 | 2 / 375.9 | yes |
| validation named random forest, top 3: band tickets / hours | 1,122 / 79,047.6 | 1,122 / 79,047.6 | yes |
| validation named random forest, top 1: band tickets / hours | 670 / 47,170.8 | 670 / 47,170.8 | yes |
| validation named rule b (own last 3), top 3: band tickets / hours | 980 / 44,736.9 | 980 / 44,736.9 | yes |
| validation named rule b (own last 3), top 1: band tickets / hours | 702 / 34,446.7 | 702 / 34,446.7 | yes |
| validation / Slow / unresponsive: band tickets / hours | 799 / 45,311.1 | 799 / 45,311.1 | yes |
| validation / Freezing / hanging: band tickets / hours | 154 / 30,564.7 | 154 / 30,564.7 | yes |
| validation / Crash / blue screen / restart: band tickets / hours | 108 / 18,997.6 | 108 / 18,997.6 | yes |
| validation / Boot / power: band tickets / hours | 158 / 9,287.6 | 158 / 9,287.6 | yes |
| validation / Disk space / storage: band tickets / hours | 198 / 10,427.8 | 198 / 10,427.8 | yes |
| validation / Driver reinstall: band tickets / hours | 251 / 6,722.3 | 251 / 6,722.3 | yes |
| validation / Wi-Fi: band tickets / hours | 95 / 8,807.4 | 95 / 8,807.4 | yes |
| validation / Battery / charger: band tickets / hours | 35 / 1,255.2 | 35 / 1,255.2 | yes |


*Refresh note: 17 validation tickets are on a PC with enough readings under the new ticket links but have no saved model row (the saved rows belong to the old tickets); they are counted under 'readiness not computed'.*
