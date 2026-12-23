# direct_mix_v1: tables (counts only)

## Choices made on the training weeks W28-W31

### M1: cadence and budget share per issue (choice weeks W28-W31, out of fold)

| budget | issue | tickets | caught by the weekly list | caught by the daily list | cadence picked | alerts of the weekly list | budget share |
|---|---|---|---|---|---|---|---|
| 1% | Slow / unresponsive | 501 | 110 | 112 | daily | 6,939 | 60.0% |
| 1% | Freezing / hanging | 32 | 0 | 1 | daily | 46 | 0.4% |
| 1% | Crash / blue screen / restart | 55 | 0 | 2 | daily | 0 | 0.0% |
| 1% | Boot / power | 74 | 0 | 2 | daily | 0 | 0.0% |
| 1% | Disk space / storage | 107 | 49 | 52 | daily | 3,135 | 27.1% |
| 1% | Driver reinstall | 251 | 19 | 11 | Saturday | 1,443 | 12.5% |
| 1% | Wi-Fi | 35 | 0 | 0 | Saturday | 0 | 0.0% |
| 1% | Battery / charger | 19 | 0 | 2 | daily | 0 | 0.0% |
| 5% | Slow / unresponsive | 501 | 187 | 189 | daily | 36,178 | 62.6% |
| 5% | Freezing / hanging | 32 | 0 | 0 | Saturday | 259 | 0.4% |
| 5% | Crash / blue screen / restart | 55 | 0 | 2 | daily | 0 | 0.0% |
| 5% | Boot / power | 74 | 1 | 10 | daily | 573 | 1.0% |
| 5% | Disk space / storage | 107 | 66 | 66 | Saturday | 8,627 | 14.9% |
| 5% | Driver reinstall | 251 | 41 | 28 | Saturday | 11,760 | 20.3% |
| 5% | Wi-Fi | 35 | 0 | 1 | daily | 62 | 0.1% |
| 5% | Battery / charger | 19 | 1 | 3 | daily | 351 | 0.6% |

### All setups on the choice weeks (out of fold)

| setup | budget | alerts | tickets caught | hours caught | chosen |
|---|---|---|---|---|---|
| weekly|1 | 1% | 11,563 | 178 | 2,696 |  |
| weekly|5 | 5% | 57,810 | 296 | 10,889 |  |
| daily|1 | 1% | 11,563 | 182 | 4,695 |  |
| daily|5 | 5% | 57,810 | 299 | 11,873 |  |
| m1|1 | 1% | 11,563 | 170 | 3,996 |  |
| m1_allSaturday|1 | 1% | 11,563 | 167 | 2,500 |  |
| m1_allDaily|1 | 1% | 11,563 | 171 | 4,681 |  |
| m2|1|60 | 1% | 11,563 | 181 | 3,641 | yes |
| m3|1|60 | 1% | 11,563 | 170 | 3,693 |  |
| m2|1|70 | 1% | 11,563 | 178 | 3,624 |  |
| m3|1|70 | 1% | 11,563 | 168 | 3,560 |  |
| m2|1|80 | 1% | 11,563 | 177 | 3,716 |  |
| m3|1|80 | 1% | 11,563 | 172 | 3,789 | yes |
| m2|1|90 | 1% | 11,563 | 174 | 3,311 |  |
| m3|1|90 | 1% | 11,563 | 170 | 3,291 |  |
| m1|5 | 5% | 57,810 | 298 | 11,393 |  |
| m1_allSaturday|5 | 5% | 57,810 | 280 | 9,951 |  |
| m1_allDaily|5 | 5% | 57,810 | 302 | 10,980 |  |
| m2|5|60 | 5% | 57,810 | 295 | 13,527 | yes |
| m3|5|60 | 5% | 57,810 | 278 | 10,205 |  |
| m2|5|70 | 5% | 57,810 | 290 | 11,618 |  |
| m3|5|70 | 5% | 57,810 | 268 | 10,523 |  |
| m2|5|80 | 5% | 57,810 | 288 | 11,434 |  |
| m3|5|80 | 5% | 57,810 | 280 | 10,732 |  |
| m2|5|90 | 5% | 57,810 | 294 | 10,936 |  |
| m3|5|90 | 5% | 57,810 | 287 | 10,702 | yes |

## Table 1, totals, 1% of the scorable PCs per week (validation W32-W36, 1,127 tickets)

| setup | alerts | tickets caught | share of tickets | hours caught | caught per 1,000 alerts | change in tickets vs weekly A4 | change in hours vs weekly A4 | change in tickets vs best daily | change in hours vs best daily |
|---|---|---|---|---|---|---|---|---|---|
| weekly A4 (step 17) | 14,460 | 210 (177-244) | 18.6% | 4,296 (2,568-6,489) | 14.5 |  |  | +3 (-15 to +22) | +244 (-150 to +738) |
| best daily of step 17: A4, 7-day | 14,460 | 207 (174-239) | 18.4% | 4,051 (2,323-6,232) | 14.3 | -3 (-22 to +15) | -244 (-738 to +150) |  |  |
| M1 per-issue cadence (Slow:D, Freez:D, Crash:D, Boot:D, Disk:D, Driver:S, Wi-Fi:S, Batt:D) | 14,460 | 203 (170-236) | 18.0% | 3,985 (2,239-6,147) | 14.0 | -7 (-24 to +11) | -310 (-800 to +90) | -4 (-15 to +6) | -66 (-160 to -2) |
| M2 Saturday 60% + daily top-up | 14,460 | 204 (172-237) | 18.1% | 4,064 (2,344-6,289) | 14.1 | -6 (-19 to +6) | -231 (-676 to +79) | -3 (-18 to +12) | +13 (-336 to +376) |
| M3 Saturday 80% + daily jumps | 14,460 | 201 (169-233) | 17.8% | 3,516 (2,129-5,261) | 13.9 | -9 (-21 to +1) | -780 (-2,033 to -26) | -6 (-23 to +11) | -536 (-1,773 to +225) |

## Table 1, totals, 5% of the scorable PCs per week (validation W32-W36, 1,127 tickets)

| setup | alerts | tickets caught | share of tickets | hours caught | caught per 1,000 alerts | change in tickets vs weekly A4 | change in hours vs weekly A4 | change in tickets vs best daily | change in hours vs best daily |
|---|---|---|---|---|---|---|---|---|---|
| weekly A4 (step 17) | 72,305 | 338 (297-380) | 30.0% | 11,568 (7,947-16,072) | 4.7 |  |  | -20 (-43 to +5) | -595 (-3,551 to +2,979) |
| daily A4, 7-day (step 17) | 72,305 | 348 (307-392) | 30.9% | 11,339 (8,236-14,971) | 4.8 | +10 (-14 to +35) | -229 (-3,027 to +1,614) | -10 (-27 to +7) | -824 (-3,374 to +1,756) |
| best daily of step 17: A4 + recent-change, soonest of 1/3/7 | 72,305 | 358 (316-403) | 31.8% | 12,163 (8,769-16,226) | 5.0 | +20 (-5 to +43) | +595 (-2,979 to +3,551) |  |  |
| M1 per-issue cadence (Slow:D, Freez:S, Crash:D, Boot:D, Disk:S, Driver:S, Wi-Fi:D, Batt:D) | 72,305 | 346 (305-392) | 30.7% | 11,755 (8,371-15,788) | 4.8 | +8 (-15 to +30) | +187 (-2,872 to +2,515) | -12 (-30 to +6) | -408 (-2,561 to +1,878) |
| M2 Saturday 60% + daily top-up | 72,305 | 340 (299-379) | 30.2% | 11,148 (7,888-15,288) | 4.7 | +2 (-17 to +21) | -421 (-2,330 to +595) | -18 (-36 to +1) | -1,016 (-3,732 to +2,042) |
| M3 Saturday 90% + daily jumps | 72,305 | 334 (296-373) | 29.6% | 11,682 (8,058-16,219) | 4.6 | -4 (-17 to +8) | +114 (-153 to +444) | -24 (-47 to -1) | -481 (-3,400 to +3,116) |

## Table 1 per issue, 1% of the scorable PCs per week

**weekly A4 (step 17)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 210 (177-244) |  | +3 (-15 to +22) | 4,296 |  | 14,460 | 14.5 |
| Slow / unresponsive | 505 | 112 (90-135) |  | -20 (-33 to -8) | 1,971 |  | 7,724 | 14.5 |
| Freezing / hanging | 90 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 55 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 0 | n/a |
| Boot / power | 73 | 0 (0-0) |  | -1 (-3 to +0) | 0 |  | 0 | n/a |
| Disk space / storage | 143 | 66 (48-86) |  | +0 (-6 to +6) | 2,312 |  | 4,618 | 14.3 |
| Driver reinstall | 190 | 32 (20-45) |  | +24 (+12 to +37) | 13 |  | 2,063 | 15.5 |
| Wi-Fi | 45 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 0 | n/a |

**best daily of step 17: A4, 7-day**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 207 (174-239) | -3 (-22 to +15) |  | 4,051 | -244 (-738 to +150) | 14,460 | 14.3 |
| Slow / unresponsive | 505 | 132 (106-159) | +20 (+8 to +33) |  | 1,845 | -125 (-562 to +207) | 8,544 | 15.4 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 222 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 209 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) |  | 0 | +0 (+0 to +0) | 448 | 2.2 |
| Disk space / storage | 143 | 66 (49-85) | +0 (-6 to +6) |  | 2,203 | -109 (-356 to +58) | 4,172 | 15.8 |
| Driver reinstall | 190 | 8 (3-15) | -24 (-37 to -12) |  | 3 | -10 (-15 to -5) | 670 | 11.9 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 195 | 0.0 |

**M1 per-issue cadence (Slow:D, Freez:D, Crash:D, Boot:D, Disk:D, Driver:S, Wi-Fi:S, Batt:D)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 203 (170-236) | -7 (-24 to +11) | -4 (-15 to +6) | 3,985 | -310 (-800 to +90) | 14,460 | 14.0 |
| Slow / unresponsive | 505 | 125 (99-152) | +13 (+1 to +25) | -7 (-14 to -1) | 1,813 | -158 (-615 to +164) | 8,677 | 14.4 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 57 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Boot / power | 73 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Disk space / storage | 143 | 61 (44-80) | -5 (-12 to +2) | -5 (-9 to -1) | 2,166 | -147 (-392 to +35) | 3,921 | 15.6 |
| Driver reinstall | 190 | 17 (9-25) | -15 (-26 to -5) | +9 (+2 to +16) | 7 | -6 (-11 to -2) | 1,805 | 9.4 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |

**M2 Saturday 60% + daily top-up**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 204 (172-237) | -6 (-19 to +6) | -3 (-18 to +12) | 4,064 | -231 (-676 to +79) | 14,460 | 14.1 |
| Slow / unresponsive | 505 | 116 (92-141) | +4 (-5 to +13) | -16 (-27 to -6) | 1,721 | -249 (-674 to +56) | 7,138 | 16.3 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 209 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 139 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 393 | 2.5 |
| Disk space / storage | 143 | 66 (49-86) | +0 (-3 to +3) | +0 (-6 to +5) | 2,335 | +23 (-6 to +75) | 4,702 | 14.0 |
| Driver reinstall | 190 | 21 (12-31) | -11 (-20 to -4) | +13 (+4 to +23) | 8 | -5 (-9 to -2) | 1,742 | 12.1 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 137 | 0.0 |

**M3 Saturday 80% + daily jumps**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 201 (169-233) | -9 (-21 to +1) | -6 (-23 to +11) | 3,516 | -780 (-2,033 to -26) | 14,460 | 13.9 |
| Slow / unresponsive | 505 | 105 (82-129) | -7 (-16 to +1) | -27 (-40 to -14) | 1,186 | -785 (-2,033 to -22) | 6,915 | 15.2 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 211 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 154 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 369 | 2.7 |
| Disk space / storage | 143 | 67 (50-86) | +1 (-2 to +5) | +1 (-5 to +6) | 2,320 | +8 (-61 to +75) | 4,708 | 14.2 |
| Driver reinstall | 190 | 28 (17-40) | -4 (-10 to +0) | +20 (+9 to +32) | 10 | -3 (-6 to +0) | 1,962 | 14.3 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 141 | 0.0 |

## Table 1 per issue, 5% of the scorable PCs per week

**weekly A4 (step 17)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 338 (297-380) |  | -20 (-43 to +5) | 11,568 |  | 72,305 | 4.7 |
| Slow / unresponsive | 505 | 200 (171-234) |  | -41 (-58 to -23) | 6,947 |  | 42,413 | 4.7 |
| Freezing / hanging | 90 | 0 (0-0) |  | -1 (-3 to +0) | 0 |  | 367 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) |  | -1 (-3 to +0) | 0 |  | 0 | n/a |
| Boot / power | 73 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 1,129 | 0.0 |
| Disk space / storage | 143 | 91 (71-114) |  | +1 (-4 to +7) | 3,735 |  | 14,679 | 6.2 |
| Driver reinstall | 190 | 47 (33-64) |  | +22 (+8 to +37) | 886 |  | 12,819 | 3.7 |
| Wi-Fi | 45 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 10 | 0.0 |
| Battery / charger | 19 | 0 (0-0) |  | +0 (+0 to +0) | 0 |  | 888 | 0.0 |

**daily A4, 7-day (step 17)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 348 (307-392) | +10 (-14 to +35) | -10 (-27 to +7) | 11,339 | -229 (-3,027 to +1,614) | 72,305 | 4.8 |
| Slow / unresponsive | 505 | 232 (199-268) | +32 (+12 to +50) | -9 (-21 to +3) | 6,550 | -397 (-3,142 to +1,336) | 43,899 | 5.3 |
| Freezing / hanging | 90 | 2 (0-5) | +2 (+0 to +5) | +1 (+0 to +3) | 80 | +80 (+0 to +225) | 1,363 | 1.5 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 267 | 0.0 |
| Boot / power | 73 | 7 (2-13) | +7 (+2 to +13) | +7 (+2 to +13) | 276 | +276 (+0 to +700) | 8,458 | 0.8 |
| Disk space / storage | 143 | 88 (68-110) | -3 (-8 to +2) | -2 (-7 to +2) | 3,738 | +2 (-275 to +298) | 12,628 | 7.0 |
| Driver reinstall | 190 | 17 (8-27) | -30 (-44 to -16) | -8 (-17 to +2) | 694 | -192 (-551 to -8) | 4,249 | 4.0 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 153 | 0.0 |
| Battery / charger | 19 | 2 (0-5) | +2 (+0 to +5) | +2 (+0 to +5) | 1 | +1 (+0 to +4) | 1,288 | 1.6 |

**best daily of step 17: A4 + recent-change, soonest of 1/3/7**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 358 (316-403) | +20 (-5 to +43) |  | 12,163 | +595 (-2,979 to +3,551) | 72,305 | 5.0 |
| Slow / unresponsive | 505 | 241 (206-279) | +41 (+23 to +58) |  | 8,081 | +1,134 (-1,889 to +3,845) | 43,911 | 5.5 |
| Freezing / hanging | 90 | 1 (0-3) | +1 (+0 to +3) |  | 15 | +15 (+0 to +45) | 1,132 | 0.9 |
| Crash / blue screen / restart | 62 | 1 (0-3) | +1 (+0 to +3) |  | 46 | +46 (+0 to +139) | 1,437 | 0.7 |
| Boot / power | 73 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 597 | 0.0 |
| Disk space / storage | 143 | 90 (70-112) | -1 (-7 to +4) |  | 3,808 | +73 (-238 to +389) | 17,044 | 5.3 |
| Driver reinstall | 190 | 25 (16-36) | -22 (-37 to -8) |  | 213 | -673 (-2,699 to +52) | 7,800 | 3.2 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 100 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) |  | 0 | +0 (+0 to +0) | 284 | 0.0 |

**M1 per-issue cadence (Slow:D, Freez:S, Crash:D, Boot:D, Disk:S, Driver:S, Wi-Fi:D, Batt:D)**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 346 (305-392) | +8 (-15 to +30) | -12 (-30 to +6) | 11,755 | +187 (-2,872 to +2,515) | 72,305 | 4.8 |
| Slow / unresponsive | 505 | 234 (199-271) | +34 (+16 to +52) | -7 (-19 to +5) | 7,426 | +479 (-2,489 to +2,774) | 45,250 | 5.2 |
| Freezing / hanging | 90 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 325 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 0 | n/a |
| Boot / power | 73 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 717 | 0.0 |
| Disk space / storage | 143 | 86 (67-108) | -5 (-10 to -1) | -4 (-11 to +3) | 3,428 | -307 (-832 to -16) | 10,789 | 8.0 |
| Driver reinstall | 190 | 25 (15-36) | -22 (-35 to -11) | +0 (-10 to +10) | 900 | +14 (-13 to +62) | 14,709 | 1.7 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 76 | 0.0 |
| Battery / charger | 19 | 1 (0-3) | +1 (+0 to +3) | +1 (+0 to +3) | 1 | +1 (+0 to +4) | 439 | 2.3 |

**M2 Saturday 60% + daily top-up**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 340 (299-379) | +2 (-17 to +21) | -18 (-36 to +1) | 11,148 | -421 (-2,330 to +595) | 72,305 | 4.7 |
| Slow / unresponsive | 505 | 222 (191-257) | +22 (+9 to +35) | -19 (-33 to -5) | 7,229 | +282 (-43 to +724) | 41,823 | 5.3 |
| Freezing / hanging | 90 | 2 (0-5) | +2 (+0 to +5) | +1 (+0 to +3) | 80 | +80 (+0 to +225) | 1,264 | 1.6 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 189 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) | +1 (+0 to +3) | 0 | +0 (+0 to +0) | 1,356 | 0.7 |
| Disk space / storage | 143 | 89 (69-111) | -2 (-6 to +2) | -1 (-5 to +3) | 3,649 | -86 (-311 to +54) | 14,802 | 6.0 |
| Driver reinstall | 190 | 26 (17-37) | -21 (-33 to -10) | +1 (-8 to +10) | 190 | -697 (-2,760 to -4) | 12,030 | 2.2 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 27 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 814 | 0.0 |

**M3 Saturday 90% + daily jumps**

| issue | tickets | caught | vs weekly A4 | vs best daily | hours caught | hours vs weekly A4 | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 334 (296-373) | -4 (-17 to +8) | -24 (-47 to -1) | 11,682 | +114 (-153 to +444) | 72,305 | 4.6 |
| Slow / unresponsive | 505 | 203 (173-237) | +3 (-7 to +14) | -38 (-55 to -21) | 7,066 | +119 (-97 to +384) | 40,613 | 5.0 |
| Freezing / hanging | 90 | 2 (0-5) | +2 (+0 to +5) | +1 (+0 to +3) | 80 | +80 (+0 to +225) | 1,066 | 1.9 |
| Crash / blue screen / restart | 62 | 0 (0-0) | +0 (+0 to +0) | -1 (-3 to +0) | 0 | +0 (+0 to +0) | 150 | 0.0 |
| Boot / power | 73 | 1 (0-3) | +1 (+0 to +3) | +1 (+0 to +3) | 0 | +0 (+0 to +0) | 2,197 | 0.5 |
| Disk space / storage | 143 | 88 (70-108) | -3 (-8 to +1) | -2 (-8 to +4) | 3,653 | -83 (-205 to +21) | 14,807 | 5.9 |
| Driver reinstall | 190 | 40 (27-55) | -7 (-14 to -1) | +15 (+2 to +29) | 883 | -3 (-7 to -0) | 12,509 | 3.2 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 30 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | +0 (+0 to +0) | +0 (+0 to +0) | 0 | +0 (+0 to +0) | 933 | 0.0 |

## Table 2, days of warning, totals, 1% of the scorable PCs per week

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|---|
| weekly A4 (step 17) | 210 | 3.0 | 3.25 | 11 (5%) | 64 (30%) | 135 (64%) | 0 |
| best daily of step 17: A4, 7-day | 207 | 3.0 | 2.79 | 41 (20%) | 61 (29%) | 105 (51%) | 0 |
| M1 per-issue cadence (Slow:D, Freez:D, Crash:D, Boot:D, Disk:D, Driver:S, Wi-Fi:S, Batt:D) | 203 | 3.0 | 2.87 | 45 (22%) | 45 (22%) | 113 (56%) | 0 |
| M2 Saturday 60% + daily top-up | 204 | 3.0 | 3.14 | 25 (12%) | 53 (26%) | 126 (62%) | 0 |
| M3 Saturday 80% + daily jumps | 201 | 3.0 | 3.35 | 16 (8%) | 53 (26%) | 132 (66%) | 0 |

## Table 2, days of warning, totals, 5% of the scorable PCs per week

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|---|
| weekly A4 (step 17) | 338 | 3.0 | 3.43 | 16 (5%) | 93 (28%) | 229 (68%) | 0 |
| daily A4, 7-day (step 17) | 348 | 3.0 | 2.72 | 70 (20%) | 102 (29%) | 176 (51%) | 0 |
| best daily of step 17: A4 + recent-change, soonest of 1/3/7 | 358 | 3.0 | 2.76 | 64 (18%) | 114 (32%) | 180 (50%) | 0 |
| M1 per-issue cadence (Slow:D, Freez:S, Crash:D, Boot:D, Disk:S, Driver:S, Wi-Fi:D, Batt:D) | 346 | 3.0 | 2.95 | 53 (15%) | 100 (29%) | 193 (56%) | 0 |
| M2 Saturday 60% + daily top-up | 340 | 3.0 | 2.94 | 54 (16%) | 98 (29%) | 188 (55%) | 0 |
| M3 Saturday 90% + daily jumps | 334 | 3.0 | 3.41 | 29 (9%) | 90 (27%) | 215 (64%) | 0 |

## Table 2 per issue, 1% of the scorable PCs per week

**weekly A4 (step 17)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 210 | 3.0 | 11 | 64 | 135 | 0 |
| Slow / unresponsive | 112 | 3.0 | 3 | 37 | 72 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 66 | 3.0 | 8 | 18 | 40 | 0 |
| Driver reinstall | 32 | 3.0 | 0 | 9 | 23 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**best daily of step 17: A4, 7-day**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 207 | 3.0 | 41 | 61 | 105 | 0 |
| Slow / unresponsive | 132 | 3.0 | 27 | 37 | 68 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 3.0 | 0 | 0 | 1 | 0 |
| Disk space / storage | 66 | 2.0 | 12 | 22 | 32 | 0 |
| Driver reinstall | 8 | 2.0 | 2 | 2 | 4 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M1 per-issue cadence (Slow:D, Freez:D, Crash:D, Boot:D, Disk:D, Driver:S, Wi-Fi:S, Batt:D)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 203 | 3.0 | 45 | 45 | 113 | 0 |
| Slow / unresponsive | 125 | 3.0 | 34 | 23 | 68 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 61 | 3.0 | 9 | 19 | 33 | 0 |
| Driver reinstall | 17 | 4.0 | 2 | 3 | 12 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M2 Saturday 60% + daily top-up**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 204 | 3.0 | 25 | 53 | 126 | 0 |
| Slow / unresponsive | 116 | 4.0 | 12 | 29 | 75 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 2.0 | 0 | 1 | 0 | 0 |
| Disk space / storage | 66 | 3.0 | 13 | 17 | 36 | 0 |
| Driver reinstall | 21 | 3.0 | 0 | 6 | 15 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M3 Saturday 80% + daily jumps**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 201 | 3.0 | 16 | 53 | 132 | 0 |
| Slow / unresponsive | 105 | 3.0 | 7 | 30 | 68 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 2.0 | 0 | 1 | 0 | 0 |
| Disk space / storage | 67 | 3.0 | 9 | 15 | 43 | 0 |
| Driver reinstall | 28 | 3.0 | 0 | 7 | 21 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

## Table 2 per issue, 5% of the scorable PCs per week

**weekly A4 (step 17)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 338 | 3.0 | 16 | 93 | 229 | 0 |
| Slow / unresponsive | 200 | 3.0 | 6 | 59 | 135 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 91 | 3.0 | 10 | 22 | 59 | 0 |
| Driver reinstall | 47 | 3.0 | 0 | 12 | 35 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**daily A4, 7-day (step 17)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 348 | 3.0 | 70 | 102 | 176 | 0 |
| Slow / unresponsive | 232 | 3.0 | 43 | 72 | 117 | 0 |
| Freezing / hanging | 2 | 4.5 | 0 | 0 | 2 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 7 | 4.0 | 1 | 2 | 4 | 0 |
| Disk space / storage | 88 | 2.0 | 20 | 26 | 42 | 0 |
| Driver reinstall | 17 | 3.0 | 6 | 2 | 9 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 2 | 3.5 | 0 | 0 | 2 | 0 |

**best daily of step 17: A4 + recent-change, soonest of 1/3/7**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 358 | 3.0 | 64 | 114 | 180 | 0 |
| Slow / unresponsive | 241 | 2.0 | 47 | 79 | 115 | 0 |
| Freezing / hanging | 1 | 0.0 | 1 | 0 | 0 | 0 |
| Crash / blue screen / restart | 1 | 2.0 | 0 | 1 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 90 | 2.5 | 14 | 31 | 45 | 0 |
| Driver reinstall | 25 | 4.0 | 2 | 3 | 20 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M1 per-issue cadence (Slow:D, Freez:S, Crash:D, Boot:D, Disk:S, Driver:S, Wi-Fi:D, Batt:D)**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 346 | 3.0 | 53 | 100 | 193 | 0 |
| Slow / unresponsive | 234 | 2.5 | 43 | 74 | 117 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 86 | 3.0 | 10 | 21 | 55 | 0 |
| Driver reinstall | 25 | 4.0 | 0 | 5 | 20 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 1 | 3.0 | 0 | 0 | 1 | 0 |

**M2 Saturday 60% + daily top-up**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 340 | 3.0 | 54 | 98 | 188 | 0 |
| Slow / unresponsive | 222 | 3.0 | 38 | 66 | 118 | 0 |
| Freezing / hanging | 2 | 4.0 | 0 | 0 | 2 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 1.0 | 0 | 1 | 0 | 0 |
| Disk space / storage | 89 | 3.0 | 15 | 27 | 47 | 0 |
| Driver reinstall | 26 | 4.0 | 1 | 4 | 21 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**M3 Saturday 90% + daily jumps**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 334 | 3.0 | 29 | 90 | 215 | 0 |
| Slow / unresponsive | 203 | 3.0 | 18 | 58 | 127 | 0 |
| Freezing / hanging | 2 | 3.0 | 1 | 0 | 1 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 5.0 | 0 | 0 | 1 | 0 |
| Disk space / storage | 88 | 3.0 | 10 | 21 | 57 | 0 |
| Driver reinstall | 40 | 3.0 | 0 | 11 | 29 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |