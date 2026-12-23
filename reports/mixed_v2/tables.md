# Tables of mixed_v2 (validation W32-W36)

Company data only; counts, hours and shares. Intervals: 95%, 1,000 resamples of PCs.

### Detector checks: ROC-AUC of each family score on the validation rows (frame sample, 65,943 rows; weighted; 95% interval from 1,000 resamples of PCs)

| family | rows with a score | ROC-AUC for the related issue(s) | ROC-AUC for any issue | average precision, any issue |
|---|---|---|---|---|
| CPU and kernel | 95.3% | Slow 0.513 (0.492-0.535); Freezing 0.546 (0.502-0.589) | 0.509 (0.493-0.525) | 0.00093 |
| Memory | 95.3% | Slow 0.506 (0.483-0.529); Freezing 0.524 (0.480-0.568) | 0.501 (0.486-0.516) | 0.00090 |
| Disk space | 95.3% | Disk 0.658 (0.620-0.697) | 0.524 (0.508-0.539) | 0.00096 |
| Disk health | 95.3% | none named by the brief | 0.467 (0.457-0.477) | 0.00092 |
| Restarts and uptime | 95.3% | Crash 0.538 (0.479-0.598); Boot 0.455 (0.397-0.512) | 0.494 (0.478-0.512) | 0.00097 |
| App crashes and app performance | 100.0% | none named by the brief | 0.539 (0.524-0.552) | 0.00103 |
| Orion events and Windows system log | 95.4% | Crash 0.536 (0.489-0.580); Boot 0.523 (0.462-0.577) | 0.540 (0.526-0.553) | 0.00102 |
| Battery | 35.7% | Battery 0.903 (0.860-0.940) | 0.605 (0.590-0.620) | 0.00144 |
| Network (adapters, DHCP, Wi-Fi) | 95.3% | Wi-Fi 0.522 (0.464-0.581) | 0.507 (0.493-0.521) | 0.00091 |
| Driver errors and driver changes | 100.0% | Driver 0.590 (0.555-0.630) | 0.581 (0.566-0.596) | 0.00119 |
| Graphics card | 95.3% | none named by the brief | 0.529 (0.513-0.546) | 0.00105 |
| Top processes | 95.3% | none named by the brief | 0.506 (0.491-0.522) | 0.00093 |

ROC-AUC of every family score against every issue (point values; a PC with no reading of the family ranks lowest):

| family (validation ROC-AUC against each issue) | Slow | Freezing | Crash | Boot | Disk | Driver | Wi-Fi | Battery |
|---|---|---|---|---|---|---|---|---|
| cpu_kernel | 0.513 | 0.546 | 0.537 | 0.544 | 0.498 | 0.458 | 0.587 | 0.543 |
| memory | 0.506 | 0.524 | 0.475 | 0.497 | 0.473 | 0.497 | 0.457 | 0.544 |
| disk_space | 0.503 | 0.541 | 0.421 | 0.502 | 0.658 | 0.519 | 0.471 | 0.563 |
| disk_health | 0.455 | 0.469 | 0.454 | 0.499 | 0.535 | 0.445 | 0.432 | 0.495 |
| restarts_uptime | 0.486 | 0.546 | 0.538 | 0.455 | 0.508 | 0.485 | 0.492 | 0.454 |
| app_crash_perf | 0.544 | 0.511 | 0.546 | 0.51 | 0.598 | 0.543 | 0.499 | 0.511 |
| orion_winlog | 0.539 | 0.576 | 0.536 | 0.523 | 0.593 | 0.475 | 0.558 | 0.615 |
| battery | 0.635 | 0.478 | 0.642 | 0.683 | 0.451 | 0.58 | 0.792 | 0.903 |
| network | 0.517 | 0.503 | 0.524 | 0.497 | 0.515 | 0.459 | 0.522 | 0.56 |
| drivers | 0.585 | 0.538 | 0.56 | 0.624 | 0.519 | 0.59 | 0.681 | 0.673 |
| gpu | 0.548 | 0.511 | 0.468 | 0.507 | 0.578 | 0.503 | 0.518 | 0.496 |
| top_processes | 0.492 | 0.476 | 0.509 | 0.508 | 0.565 | 0.486 | 0.524 | 0.594 |

### Naming, totals (all tickets)

| method | scorable tickets | scorable hours | top-3 tickets | top-1 tickets | top-3 hours | top-1 hours |
|---|---|---|---|---|---|---|
| F1 | 1,359 | 108,181 | 1,084 (1,016-1,159) | 657 (603-712) | 69,006 (57,765-81,406) | 36,718 (29,977-45,128) |
| F2 | 1,359 | 108,181 | 1,122 (1,051-1,201) | 780 (723-844) | 84,548 (72,434-98,594) | 47,770 (38,858-57,954) |
| A3r | 1,359 | 108,181 | 1,170 (1,094-1,249) | 777 (716-837) | 89,500 (76,597-103,390) | 49,295 (39,688-59,728) |
| F3 | 1,359 | 108,181 | 1,139 (1,067-1,217) | 766 (705-830) | 85,477 (72,922-99,694) | 49,717 (40,269-60,291) |
| A4 | 1,359 | 108,181 | 1,158 (1,084-1,235) | 786 (725-850) | 88,965 (75,886-102,483) | 49,653 (39,867-60,811) |
| rule a (training top 3) | 1,359 | 108,181 | 914 (849-983) | 633 (582-688) | 45,855 (37,920-54,926) | 35,416 (28,444-43,813) |
| rule b (own last 3) | 1,359 | 108,181 | 991 (923-1,061) | 719 (666-778) | 49,248 (41,278-58,521) | 39,138 (31,841-47,614) |
| rule c (random 3) | 1,359 | 108,181 | 546 (501-598) | 200 (172-231) | 49,243 (39,459-58,746) | 21,570 (14,758-29,004) |

### Naming per issue, top-3 tickets (all tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 1,084 | 1,122 | 1,170 | 1,139 | 1,158 |  |  | 914 | 991 | 546 |
| Slow | 637 | 632 | 629 | 631 | 632 | 632 |  |  | 633 | 633 | 248 |
| Freezing | 101 | 48 | 78 | 73 | 79 | 75 |  |  | 0 | 5 | 52 |
| Crash | 75 | 30 | 40 | 55 | 40 | 50 |  |  | 0 | 4 | 26 |
| Boot | 77 | 25 | 49 | 41 | 44 | 37 |  |  | 0 | 3 | 30 |
| Disk | 166 | 123 | 126 | 138 | 132 | 139 |  |  | 0 | 67 | 68 |
| Driver | 225 | 221 | 194 | 210 | 204 | 202 |  |  | 225 | 224 | 88 |
| Wi-Fi | 57 | 5 | 5 | 8 | 7 | 11 |  |  | 56 | 54 | 22 |
| Battery | 21 | 0 | 1 | 14 | 1 | 12 |  |  | 0 | 1 | 12 |

### Naming per issue, top-1 tickets (all tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,359 | 657 | 780 | 777 | 766 | 786 |  |  | 633 | 719 | 200 |
| Slow | 637 | 559 | 538 | 506 | 530 | 520 |  |  | 633 | 593 | 96 |
| Freezing | 101 | 1 | 40 | 45 | 38 | 38 |  |  | 0 | 5 | 18 |
| Crash | 75 | 0 | 0 | 2 | 1 | 3 |  |  | 0 | 4 | 6 |
| Boot | 77 | 0 | 1 | 4 | 2 | 1 |  |  | 0 | 3 | 13 |
| Disk | 166 | 65 | 106 | 126 | 109 | 126 |  |  | 0 | 66 | 21 |
| Driver | 225 | 32 | 95 | 92 | 85 | 98 |  |  | 0 | 40 | 29 |
| Wi-Fi | 57 | 0 | 0 | 0 | 1 | 0 |  |  | 0 | 7 | 12 |
| Battery | 21 | 0 | 0 | 2 | 0 | 0 |  |  | 0 | 1 | 5 |

### Naming per issue, top-3 hours (all tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 69,006 | 84,548 | 89,500 | 85,477 | 88,965 |  |  | 45,855 | 49,248 | 49,243 |
| Slow | 35,618 | 35,414 | 35,336 | 35,246 | 35,415 | 35,398 |  |  | 35,416 | 35,416 | 15,165 |
| Freezing | 28,971 | 14,946 | 26,956 | 25,414 | 27,127 | 26,261 |  |  | 0 | 102 | 16,518 |
| Crash | 16,066 | 5,020 | 8,861 | 12,533 | 7,621 | 11,458 |  |  | 0 | 581 | 5,893 |
| Boot | 6,426 | 481 | 2,838 | 4,604 | 2,064 | 4,376 |  |  | 0 | 0 | 2,308 |
| Disk | 9,854 | 7,236 | 6,631 | 6,652 | 7,429 | 6,530 |  |  | 0 | 2,785 | 5,081 |
| Driver | 5,580 | 5,542 | 3,791 | 4,354 | 4,365 | 3,894 |  |  | 5,580 | 5,580 | 1,280 |
| Wi-Fi | 4,859 | 369 | 136 | 477 | 1,455 | 828 |  |  | 4,859 | 4,783 | 2,512 |
| Battery | 807 | 0 | 0 | 221 | 0 | 220 |  |  | 0 | 1 | 485 |

### Naming per issue, top-1 hours (all tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 108,181 | 36,718 | 47,770 | 49,295 | 49,717 | 49,653 |  |  | 35,416 | 39,138 | 21,570 |
| Slow | 35,618 | 30,717 | 30,647 | 25,817 | 29,674 | 27,938 |  |  | 35,416 | 33,897 | 6,667 |
| Freezing | 28,971 | 272 | 10,813 | 14,429 | 12,032 | 12,446 |  |  | 0 | 102 | 9,110 |
| Crash | 16,066 | 0 | 0 | 1,276 | 1,047 | 2,323 |  |  | 0 | 581 | 442 |
| Boot | 6,426 | 0 | 0 | 124 | 31 | 53 |  |  | 0 | 0 | 1,666 |
| Disk | 9,854 | 3,540 | 4,632 | 5,799 | 4,999 | 4,999 |  |  | 0 | 2,659 | 1,808 |
| Driver | 5,580 | 2,189 | 1,678 | 1,849 | 1,883 | 1,894 |  |  | 0 | 331 | 468 |
| Wi-Fi | 4,859 | 0 | 0 | 0 | 51 | 0 |  |  | 0 | 1,566 | 927 |
| Battery | 807 | 0 | 0 | 2 | 0 | 0 |  |  | 0 | 1 | 481 |

### Naming, totals (without the 15 bulk-closed Freezing tickets)

| method | scorable tickets | scorable hours | top-3 tickets | top-1 tickets | top-3 hours | top-1 hours |
|---|---|---|---|---|---|---|
| F1 | 1,344 | 90,311 | 1,076 (1,006-1,151) | 657 (603-712) | 59,643 (50,406-69,932) | 36,718 (29,977-45,128) |
| F2 | 1,344 | 90,311 | 1,108 (1,038-1,184) | 774 (716-839) | 67,879 (58,355-78,933) | 40,758 (33,865-49,046) |
| A3r | 1,344 | 90,311 | 1,156 (1,081-1,235) | 768 (708-828) | 72,831 (62,296-83,436) | 38,671 (31,930-46,671) |
| F3 | 1,344 | 90,311 | 1,125 (1,055-1,204) | 760 (699-824) | 68,824 (58,773-80,103) | 42,705 (35,185-51,801) |
| A4 | 1,344 | 90,311 | 1,144 (1,070-1,220) | 778 (717-841) | 72,312 (61,443-83,390) | 40,242 (32,826-49,041) |
| rule a (training top 3) | 1,344 | 90,311 | 914 (849-983) | 633 (582-688) | 45,855 (37,920-54,926) | 35,416 (28,444-43,813) |
| rule b (own last 3) | 1,344 | 90,311 | 991 (923-1,061) | 719 (666-778) | 49,248 (41,278-58,521) | 39,138 (31,841-47,614) |
| rule c (random 3) | 1,344 | 90,311 | 536 (489-588) | 194 (166-225) | 37,424 (30,200-45,047) | 14,351 (9,597-19,178) |

### Naming per issue, top-3 tickets (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 1,076 | 1,108 | 1,156 | 1,125 | 1,144 |  |  | 914 | 991 | 536 |
| Slow | 637 | 632 | 629 | 631 | 632 | 632 |  |  | 633 | 633 | 248 |
| Freezing | 86 | 40 | 64 | 59 | 65 | 61 |  |  | 0 | 5 | 42 |
| Crash | 75 | 30 | 40 | 55 | 40 | 50 |  |  | 0 | 4 | 26 |
| Boot | 77 | 25 | 49 | 41 | 44 | 37 |  |  | 0 | 3 | 30 |
| Disk | 166 | 123 | 126 | 138 | 132 | 139 |  |  | 0 | 67 | 68 |
| Driver | 225 | 221 | 194 | 210 | 204 | 202 |  |  | 225 | 224 | 88 |
| Wi-Fi | 57 | 5 | 5 | 8 | 7 | 11 |  |  | 56 | 54 | 22 |
| Battery | 21 | 0 | 1 | 14 | 1 | 12 |  |  | 0 | 1 | 12 |

### Naming per issue, top-1 tickets (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,344 | 657 | 774 | 768 | 760 | 778 |  |  | 633 | 719 | 194 |
| Slow | 637 | 559 | 538 | 506 | 530 | 520 |  |  | 633 | 593 | 96 |
| Freezing | 86 | 1 | 34 | 36 | 32 | 30 |  |  | 0 | 5 | 12 |
| Crash | 75 | 0 | 0 | 2 | 1 | 3 |  |  | 0 | 4 | 6 |
| Boot | 77 | 0 | 1 | 4 | 2 | 1 |  |  | 0 | 3 | 13 |
| Disk | 166 | 65 | 106 | 126 | 109 | 126 |  |  | 0 | 66 | 21 |
| Driver | 225 | 32 | 95 | 92 | 85 | 98 |  |  | 0 | 40 | 29 |
| Wi-Fi | 57 | 0 | 0 | 0 | 1 | 0 |  |  | 0 | 7 | 12 |
| Battery | 21 | 0 | 0 | 2 | 0 | 0 |  |  | 0 | 1 | 5 |

### Naming per issue, top-3 hours (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 90,311 | 59,643 | 67,879 | 72,831 | 68,824 | 72,312 |  |  | 45,855 | 49,248 | 37,424 |
| Slow | 35,618 | 35,414 | 35,336 | 35,246 | 35,415 | 35,398 |  |  | 35,416 | 35,416 | 15,165 |
| Freezing | 11,101 | 5,583 | 10,287 | 8,745 | 10,474 | 9,608 |  |  | 0 | 102 | 4,699 |
| Crash | 16,066 | 5,020 | 8,861 | 12,533 | 7,621 | 11,458 |  |  | 0 | 581 | 5,893 |
| Boot | 6,426 | 481 | 2,838 | 4,604 | 2,064 | 4,376 |  |  | 0 | 0 | 2,308 |
| Disk | 9,854 | 7,236 | 6,631 | 6,652 | 7,429 | 6,530 |  |  | 0 | 2,785 | 5,081 |
| Driver | 5,580 | 5,542 | 3,791 | 4,354 | 4,365 | 3,894 |  |  | 5,580 | 5,580 | 1,280 |
| Wi-Fi | 4,859 | 369 | 136 | 477 | 1,455 | 828 |  |  | 4,859 | 4,783 | 2,512 |
| Battery | 807 | 0 | 0 | 221 | 0 | 220 |  |  | 0 | 1 | 485 |

### Naming per issue, top-1 hours (without the 15 bulk-closed Freezing tickets)

| issue | scorable | F1 | F2 | A3r | F3 | A4 | F2 LR | F3 LR | rule a | rule b | rule c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 90,311 | 36,718 | 40,758 | 38,671 | 42,705 | 40,242 |  |  | 35,416 | 39,138 | 14,351 |
| Slow | 35,618 | 30,717 | 30,647 | 25,817 | 29,674 | 27,938 |  |  | 35,416 | 33,897 | 6,667 |
| Freezing | 11,101 | 272 | 3,801 | 3,804 | 5,020 | 3,035 |  |  | 0 | 102 | 1,891 |
| Crash | 16,066 | 0 | 0 | 1,276 | 1,047 | 2,323 |  |  | 0 | 581 | 442 |
| Boot | 6,426 | 0 | 0 | 124 | 31 | 53 |  |  | 0 | 0 | 1,666 |
| Disk | 9,854 | 3,540 | 4,632 | 5,799 | 4,999 | 4,999 |  |  | 0 | 2,659 | 1,808 |
| Driver | 5,580 | 2,189 | 1,678 | 1,849 | 1,883 | 1,894 |  |  | 0 | 331 | 468 |
| Wi-Fi | 4,859 | 0 | 0 | 0 | 51 | 0 |  |  | 0 | 1,566 | 927 |
| Battery | 807 | 0 | 0 | 2 | 0 | 0 |  |  | 0 | 1 | 481 |

### Mixed against direct, paired difference: F2 minus A3r (all tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -48 (-72 to -23) | -4,952 (-10,214 to +495) | +3 (-32 to +39) | -1,525 (-7,843 to +4,711) |
| Slow | -2 (-7 to +3) | +89 (-229 to +507) | +32 (+8 to +60) | +4,830 (+1,811 to +8,579) |
| Freezing | +5 (-0 to +11) | +1,542 (+228 to +3,566) | -5 (-14 to +5) | -3,616 (-8,624 to +953) |
| Crash | -15 (-26 to -3) | -3,672 (-7,328 to +243) | -2 (-5 to +0) | -1,276 (-3,218 to +0) |
| Boot | +8 (-3 to +19) | -1,766 (-5,236 to +509) | -3 (-8 to +1) | -124 (-339 to +0) |
| Disk | -12 (-21 to -4) | -21 (-360 to +373) | -20 (-30 to -11) | -1,167 (-2,238 to -201) |
| Driver | -16 (-29 to -3) | -563 (-1,677 to +33) | +3 (-15 to +22) | -171 (-1,284 to +910) |
| Wi-Fi | -3 (-9 to +2) | -341 (-984 to +128) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | -13 (-20 to -7) | -221 (-652 to -3) | -2 (-5 to +0) | -2 (-5 to +0) |

### Mixed against direct, paired difference: F3 minus A4 (all tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -19 (-41 to +4) | -3,488 (-8,112 to +1,508) | -20 (-50 to +12) | +64 (-5,913 to +5,462) |
| Slow | +0 (-3 to +3) | +17 (-1 to +52) | +10 (-13 to +33) | +1,735 (-1,429 to +5,102) |
| Freezing | +4 (-1 to +10) | +866 (+135 to +1,793) | +0 (-8 to +8) | -414 (-4,575 to +2,927) |
| Crash | -10 (-20 to +0) | -3,837 (-6,810 to -835) | -2 (-5 to +0) | -1,276 (-3,218 to +0) |
| Boot | +7 (-5 to +19) | -2,312 (-5,571 to -64) | +1 (-2 to +5) | -22 (-159 to +93) |
| Disk | -7 (-15 to +1) | +899 (+46 to +2,000) | -17 (-27 to -7) | +0 (-1,274 to +1,469) |
| Driver | +2 (-8 to +13) | +471 (-11 to +1,416) | -13 (-30 to +5) | -10 (-1,062 to +1,090) |
| Wi-Fi | -4 (-11 to +2) | +627 (-883 to +2,977) | +1 (+0 to +3) | +51 (+0 to +154) |
| Battery | -11 (-18 to -5) | -220 (-650 to -2) | +0 (+0 to +0) | +0 (+0 to +0) |

### Mixed against direct, paired difference: F2 minus A3r (without the 15 bulk-closed Freezing tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -48 (-72 to -23) | -4,952 (-10,214 to +495) | +6 (-28 to +41) | +2,088 (-2,479 to +7,130) |
| Slow | -2 (-7 to +3) | +89 (-229 to +507) | +32 (+8 to +60) | +4,830 (+1,811 to +8,579) |
| Freezing | +5 (-0 to +11) | +1,542 (+228 to +3,566) | -2 (-10 to +7) | -3 (-2,560 to +2,442) |
| Crash | -15 (-26 to -3) | -3,672 (-7,328 to +243) | -2 (-5 to +0) | -1,276 (-3,218 to +0) |
| Boot | +8 (-3 to +19) | -1,766 (-5,236 to +509) | -3 (-8 to +1) | -124 (-339 to +0) |
| Disk | -12 (-21 to -4) | -21 (-360 to +373) | -20 (-30 to -11) | -1,167 (-2,238 to -201) |
| Driver | -16 (-29 to -3) | -563 (-1,677 to +33) | +3 (-15 to +22) | -171 (-1,284 to +910) |
| Wi-Fi | -3 (-9 to +2) | -341 (-984 to +128) | +0 (+0 to +0) | +0 (+0 to +0) |
| Battery | -13 (-20 to -7) | -221 (-652 to -3) | -2 (-5 to +0) | -2 (-5 to +0) |

### Mixed against direct, paired difference: F3 minus A4 (without the 15 bulk-closed Freezing tickets; 95% interval from 1,000 paired resamples of PCs)

| issue | top-3 tickets | top-3 hours | top-1 tickets | top-1 hours |
|---|---|---|---|---|
| TOTAL | -19 (-41 to +4) | -3,488 (-8,112 to +1,508) | -18 (-49 to +14) | +2,463 (-1,997 to +6,932) |
| Slow | +0 (-3 to +3) | +17 (-1 to +52) | +10 (-13 to +33) | +1,735 (-1,429 to +5,102) |
| Freezing | +4 (-1 to +10) | +866 (+135 to +1,793) | +2 (-5 to +9) | +1,985 (+355 to +4,063) |
| Crash | -10 (-20 to +0) | -3,837 (-6,810 to -835) | -2 (-5 to +0) | -1,276 (-3,218 to +0) |
| Boot | +7 (-5 to +19) | -2,312 (-5,571 to -64) | +1 (-2 to +5) | -22 (-159 to +93) |
| Disk | -7 (-15 to +1) | +899 (+46 to +2,000) | -17 (-27 to -7) | +0 (-1,274 to +1,469) |
| Driver | +2 (-8 to +13) | +471 (-11 to +1,416) | -13 (-30 to +5) | -10 (-1,062 to +1,090) |
| Wi-Fi | -4 (-11 to +2) | +627 (-883 to +2,977) | +1 (+0 to +3) | +51 (+0 to +154) |
| Battery | -11 (-18 to -5) | -220 (-650 to -2) | +0 (+0 to +0) | +0 (+0 to +0) |

### ROC-AUC per issue on the validation rows (raw scores; weighted frame sample; 95% interval from 1,000 resamples of PCs)

| issue | F1 | F2 | A3r | F3 | A4 |
|---|---|---|---|---|---|
| Slow | 0.745 (0.728-0.763) | 0.852 (0.837-0.867) | 0.888 (0.874-0.901) | 0.868 (0.854-0.882) | 0.900 (0.887-0.913) |
| Freezing | 0.562 (0.513-0.605) | 0.670 (0.631-0.707) | 0.719 (0.687-0.749) | 0.675 (0.633-0.713) | 0.716 (0.683-0.749) |
| Crash | 0.695 (0.641-0.743) | 0.768 (0.720-0.813) | 0.829 (0.793-0.861) | 0.774 (0.724-0.819) | 0.833 (0.797-0.864) |
| Boot | 0.719 (0.669-0.763) | 0.822 (0.786-0.854) | 0.845 (0.811-0.874) | 0.831 (0.795-0.864) | 0.849 (0.817-0.877) |
| Disk | 0.746 (0.701-0.791) | 0.856 (0.818-0.888) | 0.909 (0.882-0.935) | 0.862 (0.824-0.894) | 0.910 (0.883-0.934) |
| Driver | 0.754 (0.728-0.781) | 0.916 (0.897-0.934) | 0.930 (0.917-0.943) | 0.922 (0.904-0.940) | 0.936 (0.923-0.949) |
| Wi-Fi | 0.799 (0.755-0.837) | 0.817 (0.778-0.853) | 0.858 (0.824-0.888) | 0.833 (0.792-0.869) | 0.868 (0.834-0.899) |
| Battery | 0.839 (0.792-0.883) | 0.913 (0.879-0.944) | 0.931 (0.885-0.970) | 0.913 (0.879-0.943) | 0.934 (0.888-0.971) |
| mean over the 8 issues | 0.732 | 0.827 | 0.864 | 0.835 | 0.868 |

### Average precision per issue on the validation rows (raw scores; weighted frame sample; 95% interval from 1,000 resamples of PCs)

| issue | F1 | F2 | A3r | F3 | A4 |
|---|---|---|---|---|---|
| Slow | 0.0033 (0.0013-0.0070) | 0.0053 (0.0042-0.0084) | 0.0096 (0.0074-0.0146) | 0.0102 (0.0069-0.0158) | 0.0106 (0.0084-0.0194) |
| Freezing | 0.0001 (0.0001-0.0002) | 0.0002 (0.0002-0.0003) | 0.0003 (0.0002-0.0006) | 0.0006 (0.0002-0.0153) | 0.0004 (0.0002-0.0009) |
| Crash | 0.0002 (0.0001-0.0004) | 0.0003 (0.0002-0.0005) | 0.0008 (0.0003-0.0096) | 0.0007 (0.0003-0.0186) | 0.0005 (0.0003-0.0009) |
| Boot | 0.0002 (0.0001-0.0003) | 0.0003 (0.0002-0.0005) | 0.0004 (0.0003-0.0006) | 0.0004 (0.0003-0.0007) | 0.0004 (0.0003-0.0006) |
| Disk | 0.0012 (0.0006-0.0123) | 0.0268 (0.0075-0.0587) | 0.0139 (0.0091-0.0382) | 0.0314 (0.0167-0.0886) | 0.0277 (0.0158-0.0625) |
| Driver | 0.0005 (0.0004-0.0010) | 0.0066 (0.0046-0.0151) | 0.0061 (0.0041-0.0097) | 0.0170 (0.0056-0.0406) | 0.0084 (0.0056-0.0190) |
| Wi-Fi | 0.0001 (0.0001-0.0002) | 0.0002 (0.0001-0.0003) | 0.0003 (0.0002-0.0005) | 0.0010 (0.0003-0.0037) | 0.0004 (0.0002-0.0008) |
| Battery | 0.0001 (0.0000-0.0003) | 0.0002 (0.0001-0.0003) | 0.0007 (0.0003-0.0017) | 0.0002 (0.0001-0.0003) | 0.0006 (0.0003-0.0015) |
| mean over the 8 issues | 0.0007 | 0.0050 | 0.0040 | 0.0077 | 0.0061 |

### Early warning on the frame sample: fleet flag each Saturday, 0.1% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 13 (7-21) | 1.0% | 9 | 69.7 | 3.8 |
| F2 | 28 (17-41) | 2.1% | 633 | 150.1 | 3.8 |
| F3 | 68 (49-88) | 5.0% | 1,553 | 364.6 | 3.9 |
| A3r | 33 (21-47) | 2.4% | 62 | 176.9 | 3.7 |
| A4 | 58 (41-76) | 4.3% | 606 | 311.4 | 3.8 |
| rule b (own last 3) | 20 (10-32) | 1.5% | 1,315 | 107.2 | 3.6 |

### Early warning on the frame sample: fleet flag each Saturday, 0.5% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 33 (22-46) | 2.4% | 584 | 35.4 | 3.8 |
| F2 | 134 (109-161) | 9.9% | 1,947 | 143.7 | 3.6 |
| F3 | 180 (149-211) | 13.2% | 3,606 | 193.0 | 3.8 |
| A3r | 178 (147-211) | 13.1% | 1,928 | 190.9 | 3.8 |
| A4 | 178 (147-214) | 13.1% | 2,556 | 190.9 | 3.8 |
| rule b (own last 3) | 67 (50-86) | 4.9% | 1,962 | 71.8 | 3.8 |

### Early warning on the frame sample: fleet flag each Saturday, 1% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 47 (34-62) | 3.5% | 1,498 | 25.2 | 3.8 |
| F2 | 179 (149-213) | 13.2% | 3,344 | 96.0 | 3.8 |
| F3 | 232 (197-266) | 17.1% | 6,760 | 124.4 | 3.8 |
| A3r | 240 (203-276) | 17.7% | 4,156 | 128.7 | 3.8 |
| A4 | 240 (203-280) | 17.7% | 4,240 | 128.7 | 3.8 |
| rule b (own last 3) | 132 (107-159) | 9.7% | 4,013 | 70.8 | 3.8 |

### Early warning on the frame sample: fleet flag each Saturday, 2% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 72 (55-90) | 5.3% | 2,596 | 19.3 | 3.8 |
| F2 | 251 (216-290) | 18.5% | 5,585 | 67.3 | 3.9 |
| F3 | 299 (262-340) | 22.0% | 9,013 | 80.2 | 3.8 |
| A3r | 289 (250-328) | 21.3% | 5,377 | 77.5 | 3.8 |
| A4 | 337 (295-382) | 24.8% | 10,560 | 90.3 | 3.9 |
| rule b (own last 3) | 246 (211-280) | 18.1% | 9,858 | 66.0 | 3.8 |

### Early warning on the frame sample: fleet flag each Saturday, 5% of the PCs (one issue per PC; 1,359 scorable tickets)

| method | tickets caught | share of tickets | hours caught | lift over random | median days of warning |
|---|---|---|---|---|---|
| F1 | 114 (92-138) | 8.4% | 3,954 | 12.2 | 3.9 |
| F2 | 351 (310-395) | 25.8% | 8,345 | 37.6 | 3.9 |
| F3 | 382 (342-427) | 28.1% | 11,507 | 41.0 | 3.9 |
| A3r | 378 (335-424) | 27.8% | 10,882 | 40.5 | 3.9 |
| A4 | 423 (377-473) | 31.1% | 13,318 | 45.4 | 3.9 |
| rule b (own last 3) | 265 (230-301) | 19.5% | 9,998 | 28.4 | 3.8 |

### Early warning on the frame sample: split budget (1% of the PCs in total shared by issue)

| method | tickets caught | share of tickets | hours caught | median days of warning |
|---|---|---|---|---|
| F1 | 35 (23-49) | 2.6% | 565 | 3.8 |
| F2 | 168 (136-200) | 12.4% | 1,902 | 3.8 |
| F3 | 202 (169-236) | 14.9% | 5,488 | 3.8 |
| A3r | 213 (179-253) | 15.7% | 2,404 | 3.8 |
| A4 | 221 (184-260) | 16.2% | 2,867 | 3.8 |

### Early warning, whole fleet, totals, 1% of the scorable PCs per week (fleet list)

| setup | alerts | tickets caught | share of tickets | weekly direct A4 | change | hours caught | hours change | caught per 1,000 alerts | expected if the alerts fell on random PCs |
|---|---|---|---|---|---|---|---|---|---|
| weekly direct A4 | 14,460 | 210 (177-244) | 18.6% |  |  | 4,296 |  | 14.5 | 4.2 |
| F1 list | 14,460 | 38 (27-51) | 3.4% | 210 | -172 (-203 to -142) | 1,313 | -2,982 (-5,202 to -1,026) | 2.6 | 3.6 |
| F2 list | 14,460 | 148 (121-181) | 13.1% | 210 | -62 (-90 to -34) | 2,648 | -1,647 (-4,014 to +1,159) | 10.2 | 3.2 |
| F3 list | 14,460 | 188 (156-220) | 16.7% | 210 | -22 (-47 to +1) | 5,986 | +1,691 (-43 to +3,591) | 13.0 | 4.5 |
| triggers alone (20% of the budget) | 2,892 | 0 (0-0) | 0.0% | 210 | -210 (-244 to -177) | 0 | -4,296 (-6,489 to -2,568) | 0.0 | 0.4 |
| F3 list (80%) + daily triggers (20%) | 14,460 | 176 (145-207) | 15.6% | 210 | -34 (-60 to -12) | 5,051 | +756 (-1,383 to +3,010) | 12.2 | 3.7 |
| F2 list (80%) + daily triggers (20%) | 14,460 | 139 (113-171) | 12.3% | 210 | -71 (-98 to -43) | 2,582 | -1,713 (-4,091 to +1,113) | 9.6 | 3.0 |
| triggers alone (whole budget) | 14,460 | 2 (0-5) | 0.2% | 210 | -208 (-242 to -175) | 0 | -4,295 (-6,488 to -2,568) | 0.1 | 1.9 |

### Early warning, whole fleet, totals, 5% of the scorable PCs per week (fleet list)

| setup | alerts | tickets caught | share of tickets | weekly direct A4 | change | hours caught | hours change | caught per 1,000 alerts | expected if the alerts fell on random PCs |
|---|---|---|---|---|---|---|---|---|---|
| weekly direct A4 | 72,305 | 338 (297-380) | 30.0% |  |  | 11,568 |  | 4.7 | 22.0 |
| F1 list | 72,305 | 98 (78-119) | 8.7% | 338 | -240 (-279 to -205) | 3,622 | -7,946 (-12,467 to -4,283) | 1.4 | 19.1 |
| F2 list | 72,305 | 280 (244-322) | 24.8% | 338 | -58 (-90 to -28) | 7,310 | -4,258 (-8,213 to -742) | 3.9 | 21.6 |
| F3 list | 72,305 | 309 (270-349) | 27.4% | 338 | -29 (-62 to +0) | 10,337 | -1,231 (-5,013 to +1,768) | 4.3 | 21.2 |
| triggers alone (20% of the budget) | 14,460 | 2 (0-5) | 0.2% | 338 | -336 (-376 to -295) | 0 | -11,568 (-16,072 to -7,947) | 0.1 | 1.9 |
| F3 list (80%) + daily triggers (20%) | 72,268 | 295 (255-334) | 26.2% | 338 | -43 (-73 to -15) | 9,611 | -1,957 (-5,825 to +1,036) | 4.1 | 17.2 |
| F2 list (80%) + daily triggers (20%) | 72,298 | 256 (220-295) | 22.7% | 338 | -82 (-115 to -50) | 6,450 | -5,118 (-8,998 to -1,656) | 3.5 | 18.4 |
| triggers alone (whole budget) | 67,245 | 8 (3-14) | 0.7% | 338 | -330 (-372 to -288) | 313 | -11,256 (-15,719 to -7,583) | 0.1 | 8.4 |

### Early warning, whole fleet, totals, split budget (1% in total, shared by issue)

| setup | alerts | tickets caught | share of tickets | weekly direct A4 | change | hours caught | hours change | caught per 1,000 alerts | expected if the alerts fell on random PCs |
|---|---|---|---|---|---|---|---|---|---|
| weekly direct A4 | 14,459 | 188 (153-224) | 16.7% |  |  | 2,417 |  | 13.0 |  |
| F1 list | 14,459 | 27 (17-40) | 2.4% | 188 | -161 (-196 to -128) | 534 | -1,883 (-3,617 to -511) | 1.9 |  |
| F2 list | 14,459 | 136 (107-167) | 12.1% | 188 | -52 (-78 to -28) | 1,526 | -891 (-2,837 to +1,148) | 9.4 |  |
| F3 list | 14,459 | 178 (147-210) | 15.8% | 188 | -10 (-32 to +11) | 5,478 | +3,060 (+937 to +5,925) | 12.3 |  |

### Early warning per issue, weekly direct A4, 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 210 (177-244) |  | 4,296 | 14,460 | 14.5 |
| Slow | 505 | 112 (90-135) |  | 1,971 | 7,724 | 14.5 |
| Freezing | 90 | 0 (0-0) |  | 0 | 55 | 0.0 |
| Crash | 62 | 0 (0-0) |  | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) |  | 0 | 0 | n/a |
| Disk | 143 | 66 (48-86) |  | 2,312 | 4,618 | 14.3 |
| Driver | 190 | 32 (20-45) |  | 13 | 2,063 | 15.5 |
| Wi-Fi | 45 | 0 (0-0) |  | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) |  | 0 | 0 | n/a |

### Early warning per issue, F1 list, 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 38 (27-51) | -172 (-203 to -142) | 1,313 | 14,460 | 2.6 |
| Slow | 505 | 26 (16-37) | -86 (-109 to -63) | 325 | 6,088 | 4.3 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 12 (6-20) | -54 (-73 to -37) | 988 | 7,658 | 1.6 |
| Driver | 190 | 0 (0-0) | -32 (-45 to -20) | 0 | 714 | 0.0 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, F2 list, 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 148 (121-181) | -62 (-90 to -34) | 2,648 | 14,460 | 10.2 |
| Slow | 505 | 47 (32-65) | -65 (-88 to -44) | 608 | 3,784 | 12.4 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 41 (28-56) | -25 (-37 to -14) | 1,329 | 3,900 | 10.5 |
| Driver | 190 | 60 (42-79) | +28 (+12 to +44) | 712 | 6,776 | 8.9 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, F3 list, 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 188 (156-220) | -22 (-47 to +1) | 5,986 | 14,460 | 13.0 |
| Slow | 505 | 96 (76-117) | -16 (-35 to +2) | 3,568 | 8,559 | 11.2 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 85 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 59 (42-77) | -7 (-16 to +2) | 2,204 | 2,662 | 22.2 |
| Driver | 190 | 33 (21-47) | +1 (-10 to +13) | 215 | 3,154 | 10.5 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, triggers alone (20% of the budget), 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 0 (0-0) | -210 (-244 to -177) | 0 | 2,892 | 0.0 |
| Slow | 505 | 0 (0-0) | -112 (-135 to -90) | 0 | 146 | 0.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 172 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 384 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 0 (0-0) | -66 (-86 to -48) | 0 | 1,606 | 0.0 |
| Driver | 190 | 0 (0-0) | -32 (-45 to -20) | 0 | 252 | 0.0 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 188 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 144 | 0.0 |

### Early warning per issue, F3 list (80%) + daily triggers (20%), 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 176 (145-207) | -34 (-60 to -12) | 5,051 | 14,460 | 12.2 |
| Slow | 505 | 85 (66-105) | -27 (-46 to -8) | 2,652 | 5,978 | 14.2 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 259 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 384 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 58 (41-76) | -8 (-17 to +1) | 2,184 | 4,103 | 14.1 |
| Driver | 190 | 33 (21-47) | +1 (-10 to +13) | 215 | 3,405 | 9.7 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 188 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 143 | 0.0 |

### Early warning per issue, F2 list (80%) + daily triggers (20%), 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 139 (113-171) | -71 (-98 to -43) | 2,582 | 14,460 | 9.6 |
| Slow | 505 | 45 (30-63) | -67 (-89 to -47) | 607 | 3,559 | 12.6 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 173 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 383 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 37 (25-51) | -29 (-42 to -18) | 1,267 | 5,118 | 7.2 |
| Driver | 190 | 57 (40-75) | +25 (+10 to +41) | 709 | 4,895 | 11.6 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 188 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 144 | 0.0 |

### Early warning per issue, triggers alone (whole budget), 1% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 2 (0-5) | -208 (-242 to -175) | 0 | 14,460 | 0.1 |
| Slow | 505 | 0 (0-0) | -112 (-135 to -90) | 0 | 909 | 0.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,207 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,536 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 0 (0-0) | -66 (-86 to -48) | 0 | 7,736 | 0.0 |
| Driver | 190 | 2 (0-5) | -30 (-43 to -17) | 0 | 1,252 | 1.6 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,000 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 820 | 0.0 |

### Early warning per issue, weekly direct A4, 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 338 (297-380) |  | 11,568 | 72,305 | 4.7 |
| Slow | 505 | 200 (171-234) |  | 6,947 | 42,413 | 4.7 |
| Freezing | 90 | 0 (0-0) |  | 0 | 367 | 0.0 |
| Crash | 62 | 0 (0-0) |  | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) |  | 0 | 1,129 | 0.0 |
| Disk | 143 | 91 (71-114) |  | 3,735 | 14,679 | 6.2 |
| Driver | 190 | 47 (33-64) |  | 886 | 12,819 | 3.7 |
| Wi-Fi | 45 | 0 (0-0) |  | 0 | 10 | 0.0 |
| Battery | 19 | 0 (0-0) |  | 0 | 888 | 0.0 |

### Early warning per issue, F1 list, 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 98 (78-119) | -240 (-279 to -205) | 3,622 | 72,305 | 1.4 |
| Slow | 505 | 59 (44-76) | -141 (-172 to -111) | 1,625 | 34,570 | 1.7 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 673 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 36 (24-48) | -55 (-73 to -40) | 1,994 | 31,597 | 1.1 |
| Driver | 190 | 3 (0-7) | -44 (-61 to -29) | 3 | 2,861 | 1.0 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 2,604 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, F2 list, 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 280 (244-322) | -58 (-90 to -28) | 7,310 | 72,305 | 3.9 |
| Slow | 505 | 127 (105-155) | -73 (-102 to -47) | 3,233 | 39,650 | 3.2 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 71 (54-90) | -20 (-30 to -10) | 2,628 | 13,532 | 5.2 |
| Driver | 190 | 82 (61-105) | +35 (+18 to +53) | 1,450 | 19,123 | 4.3 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, F3 list, 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 309 (270-349) | -29 (-62 to +0) | 10,337 | 72,305 | 4.3 |
| Slow | 505 | 164 (138-193) | -36 (-62 to -14) | 5,411 | 37,482 | 4.4 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 86 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 75 (56-95) | -16 (-25 to -8) | 3,276 | 9,212 | 8.1 |
| Driver | 190 | 70 (52-89) | +23 (+7 to +41) | 1,650 | 25,416 | 2.8 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 109 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |

### Early warning per issue, triggers alone (20% of the budget), 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 2 (0-5) | -336 (-376 to -295) | 0 | 14,460 | 0.1 |
| Slow | 505 | 0 (0-0) | -200 (-234 to -171) | 0 | 909 | 0.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,207 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,536 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 0 (0-0) | -91 (-114 to -71) | 0 | 7,736 | 0.0 |
| Driver | 190 | 2 (0-5) | -45 (-62 to -30) | 0 | 1,252 | 1.6 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,000 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 820 | 0.0 |

### Early warning per issue, F3 list (80%) + daily triggers (20%), 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 295 (255-334) | -43 (-73 to -15) | 9,611 | 72,268 | 4.1 |
| Slow | 505 | 149 (123-175) | -51 (-77 to -29) | 4,685 | 25,040 | 6.0 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,294 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,538 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 75 (56-95) | -16 (-25 to -8) | 3,276 | 16,877 | 4.4 |
| Driver | 190 | 71 (53-90) | +24 (+8 to +41) | 1,650 | 25,645 | 2.8 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,093 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 781 | 0.0 |

### Early warning per issue, F2 list (80%) + daily triggers (20%), 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 256 (220-295) | -82 (-115 to -50) | 6,450 | 72,298 | 3.5 |
| Slow | 505 | 103 (82-129) | -97 (-125 to -72) | 2,490 | 29,767 | 3.5 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,208 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,531 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 69 (52-88) | -22 (-32 to -12) | 2,510 | 17,663 | 3.9 |
| Driver | 190 | 84 (63-107) | +37 (+20 to +55) | 1,450 | 20,301 | 4.1 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 996 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 832 | 0.0 |

### Early warning per issue, triggers alone (whole budget), 5% of the scorable PCs per week (fleet list)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 8 (3-14) | -330 (-372 to -288) | 313 | 67,245 | 0.1 |
| Slow | 505 | 1 (0-3) | -199 (-234 to -170) | 28 | 4,360 | 0.2 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 5,241 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 8,136 | 0.0 |
| Boot | 73 | 0 (0-0) | +0 (+0 to +0) | 0 | 0 | n/a |
| Disk | 143 | 1 (0-3) | -90 (-112 to -70) | 166 | 33,405 | 0.0 |
| Driver | 190 | 3 (0-7) | -44 (-60 to -29) | 13 | 5,196 | 0.6 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 5,454 | 0.0 |
| Battery | 19 | 3 (0-7) | +3 (+0 to +7) | 106 | 5,453 | 0.6 |

### Early warning per issue, weekly direct A4, split budget (1% in total, shared by issue)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 188 (153-224) |  | 2,417 | 14,459 | 13.0 |
| Slow | 505 | 100 (76-124) |  | 1,086 | 5,324 | 18.8 |
| Freezing | 90 | 0 (0-0) |  | 0 | 1,047 | 0.0 |
| Crash | 62 | 0 (0-0) |  | 0 | 967 | 0.0 |
| Boot | 73 | 1 (0-3) |  | 0 | 897 | 1.1 |
| Disk | 143 | 43 (28-59) |  | 1,314 | 1,351 | 31.8 |
| Driver | 190 | 44 (30-62) |  | 16 | 2,423 | 18.2 |
| Wi-Fi | 45 | 0 (0-0) |  | 0 | 1,726 | 0.0 |
| Battery | 19 | 0 (0-0) |  | 0 | 724 | 0.0 |

### Early warning per issue, F1 list, split budget (1% in total, shared by issue)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 27 (17-40) | -161 (-196 to -128) | 534 | 14,459 | 1.9 |
| Slow | 505 | 22 (13-33) | -78 (-102 to -55) | 299 | 5,324 | 4.1 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,047 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 967 | 0.0 |
| Boot | 73 | 0 (0-0) | -1 (-3 to +0) | 0 | 897 | 0.0 |
| Disk | 143 | 3 (0-7) | -40 (-56 to -25) | 233 | 1,351 | 2.2 |
| Driver | 190 | 2 (0-5) | -42 (-59 to -27) | 3 | 2,423 | 0.8 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,726 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 724 | 0.0 |

### Early warning per issue, F2 list, split budget (1% in total, shared by issue)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 136 (107-167) | -52 (-78 to -28) | 1,526 | 14,459 | 9.4 |
| Slow | 505 | 75 (55-98) | -25 (-41 to -8) | 59 | 5,324 | 14.1 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,047 | 0.0 |
| Crash | 62 | 0 (0-0) | +0 (+0 to +0) | 0 | 967 | 0.0 |
| Boot | 73 | 0 (0-0) | -1 (-3 to +0) | 0 | 897 | 0.0 |
| Disk | 143 | 21 (13-30) | -22 (-38 to -7) | 762 | 1,351 | 15.5 |
| Driver | 190 | 40 (27-56) | -4 (-16 to +8) | 705 | 2,423 | 16.5 |
| Wi-Fi | 45 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,726 | 0.0 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 724 | 0.0 |

### Early warning per issue, F3 list, split budget (1% in total, shared by issue)

| issue | tickets | caught | change vs weekly A4 | hours caught | alerts | per 1,000 alerts |
|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 178 (147-210) | -10 (-32 to +11) | 5,478 | 14,459 | 12.3 |
| Slow | 505 | 87 (67-108) | -13 (-30 to +3) | 2,555 | 5,324 | 16.3 |
| Freezing | 90 | 0 (0-0) | +0 (+0 to +0) | 0 | 1,047 | 0.0 |
| Crash | 62 | 1 (0-3) | +1 (+0 to +3) | 1 | 967 | 1.0 |
| Boot | 73 | 1 (0-3) | +0 (-3 to +3) | 0 | 897 | 1.1 |
| Disk | 143 | 47 (32-64) | +4 (-4 to +12) | 1,404 | 1,351 | 34.8 |
| Driver | 190 | 39 (26-54) | -5 (-14 to +4) | 16 | 2,423 | 16.1 |
| Wi-Fi | 45 | 3 (0-7) | +3 (+0 to +7) | 1,502 | 1,726 | 1.7 |
| Battery | 19 | 0 (0-0) | +0 (+0 to +0) | 0 | 724 | 0.0 |

### Days of warning, totals, 1% of the scorable PCs per week (fleet list)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 210 | 3.0 | 3.25 | 11 (5%) | 64 (30%) | 135 (64%) |
| F1 list | 38 | 3.0 | 2.76 | 5 (13%) | 13 (34%) | 20 (53%) |
| F2 list | 148 | 3.0 | 3.00 | 19 (13%) | 33 (22%) | 96 (65%) |
| F3 list | 188 | 3.0 | 3.26 | 14 (7%) | 57 (30%) | 117 (62%) |
| F3 list (80%) + daily triggers (20%) | 176 | 3.0 | 3.27 | 14 (8%) | 51 (29%) | 111 (63%) |
| F2 list (80%) + daily triggers (20%) | 139 | 3.0 | 2.89 | 19 (14%) | 33 (24%) | 87 (63%) |
| triggers alone (whole budget) | 2 | 5.5 | 5.50 | 0 (0%) | 0 (0%) | 2 (100%) |

### Days of warning, totals, 5% of the scorable PCs per week (fleet list)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 338 | 3.0 | 3.43 | 16 (5%) | 93 (28%) | 229 (68%) |
| F1 list | 98 | 3.0 | 3.19 | 9 (9%) | 28 (29%) | 61 (62%) |
| F2 list | 280 | 3.0 | 3.33 | 23 (8%) | 64 (23%) | 193 (69%) |
| F3 list | 309 | 3.0 | 3.37 | 19 (6%) | 87 (28%) | 203 (66%) |
| triggers alone (20% of the budget) | 2 | 5.5 | 5.50 | 0 (0%) | 0 (0%) | 2 (100%) |
| F3 list (80%) + daily triggers (20%) | 295 | 3.0 | 3.36 | 19 (6%) | 83 (28%) | 193 (65%) |
| F2 list (80%) + daily triggers (20%) | 256 | 3.0 | 3.28 | 22 (9%) | 60 (23%) | 174 (68%) |
| triggers alone (whole budget) | 8 | 3.0 | 2.88 | 2 (25%) | 0 (0%) | 6 (75%) |

### Days of warning, totals, split budget (1% in total, shared by issue)

| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|
| weekly direct A4 | 188 | 3.0 | 3.09 | 13 (7%) | 55 (29%) | 120 (64%) |
| F1 list | 27 | 2.0 | 2.74 | 3 (11%) | 11 (41%) | 13 (48%) |
| F2 list | 136 | 3.0 | 2.83 | 16 (12%) | 37 (27%) | 83 (61%) |
| F3 list | 178 | 3.0 | 3.22 | 12 (7%) | 53 (30%) | 113 (63%) |

### Days of warning per issue, weekly direct A4, 1% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 210 | 3.0 | 11 | 64 | 135 |
| Slow | 112 | 3.0 | 3 | 37 | 72 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 66 | 3.0 | 8 | 18 | 40 |
| Driver | 32 | 3.0 | 0 | 9 | 23 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, F3 list, 1% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 188 | 3.0 | 14 | 57 | 117 |
| Slow | 96 | 3.0 | 4 | 30 | 62 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 59 | 3.0 | 8 | 16 | 35 |
| Driver | 33 | 3.0 | 2 | 11 | 20 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, F3 list (80%) + daily triggers (20%), 1% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 176 | 3.0 | 14 | 51 | 111 |
| Slow | 85 | 3.0 | 4 | 25 | 56 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 58 | 3.0 | 8 | 15 | 35 |
| Driver | 33 | 3.0 | 2 | 11 | 20 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, weekly direct A4, 5% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 338 | 3.0 | 16 | 93 | 229 |
| Slow | 200 | 3.0 | 6 | 59 | 135 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 91 | 3.0 | 10 | 22 | 59 |
| Driver | 47 | 3.0 | 0 | 12 | 35 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, F3 list, 5% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 309 | 3.0 | 19 | 87 | 203 |
| Slow | 164 | 3.0 | 8 | 49 | 107 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 75 | 3.0 | 9 | 19 | 47 |
| Driver | 70 | 3.0 | 2 | 19 | 49 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Days of warning per issue, F3 list (80%) + daily triggers (20%), 5% of the scorable PCs per week (fleet list)

| issue | caught | median days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|
| TOTAL | 295 | 3.0 | 19 | 83 | 193 |
| Slow | 149 | 3.0 | 8 | 45 | 96 |
| Freezing | 0 | n/a | 0 | 0 | 0 |
| Crash | 0 | n/a | 0 | 0 | 0 |
| Boot | 0 | n/a | 0 | 0 | 0 |
| Disk | 75 | 3.0 | 9 | 19 | 47 |
| Driver | 71 | 3.0 | 2 | 19 | 50 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 |
| Battery | 0 | n/a | 0 | 0 | 0 |

### Trigger thresholds chosen on the training weeks: triggers, 20% of the budget, budget 1% (weekly budget 2,873 alerts)

| family | issue named | training ROC-AUC of that issue | threshold | percentile of the threshold (training days) | allowance (alerts/week) | training alerts/week |
|---|---|---|---|---|---|---|
| CPU and kernel | Freezing | 0.506 | 6 | 99.90 | 47.9 | 47.8 |
| Memory | Slow | 0.506 | 6 | 99.90 | 47.9 | 41.6 |
| Disk space | Disk | 0.689 | 6 | 99.90 | 47.9 | 44.5 |
| Disk health | Disk | 0.541 | 6 | 99.90 | 47.9 | 46.6 |
| Restarts and uptime | Crash | 0.508 | 6 | 99.90 | 47.9 | 27.0 |
| App crashes and app performance | Disk | 0.607 | 7 | 99.90 | 47.9 | 47.8 |
| Orion events and Windows system log | Crash | 0.488 | 7 | 99.90 | 47.9 | 47.7 |
| Battery | Battery | 0.832 | 7 | 99.90 | 47.9 | 47.8 |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.550 | 7 | 99.90 | 47.9 | 47.8 |
| Driver errors and driver changes | Driver | 0.625 | 6 | 99.90 | 47.9 | 47.7 |
| Graphics card | Disk | 0.608 | 7 | 99.90 | 47.9 | 47.8 |
| Top processes | Disk | 0.575 | 7 | 99.90 | 47.9 | 47.8 |

### Trigger thresholds chosen on the training weeks: triggers, 20% of the budget, budget 5% (weekly budget 14,366 alerts)

| family | issue named | training ROC-AUC of that issue | threshold | percentile of the threshold (training days) | allowance (alerts/week) | training alerts/week |
|---|---|---|---|---|---|---|
| CPU and kernel | Freezing | 0.506 | 6 | 99.90 | 239.4 | 238.6 |
| Memory | Slow | 0.506 | 6 | 99.90 | 239.4 | 235.3 |
| Disk space | Disk | 0.689 | 6 | 99.90 | 239.4 | 227.7 |
| Disk health | Disk | 0.541 | 6 | 99.90 | 239.4 | 199.6 |
| Restarts and uptime | Crash | 0.508 | 6 | 99.90 | 239.4 | 82.7 |
| App crashes and app performance | Disk | 0.607 | 7 | 99.90 | 239.4 | 239.4 |
| Orion events and Windows system log | Crash | 0.488 | 7 | 99.90 | 239.4 | 239.3 |
| Battery | Battery | 0.832 | 7 | 99.90 | 239.4 | 239.4 |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.550 | 7 | 99.90 | 239.4 | 239.4 |
| Driver errors and driver changes | Driver | 0.625 | 6 | 99.90 | 239.4 | 237.6 |
| Graphics card | Disk | 0.608 | 7 | 99.90 | 239.4 | 239.4 |
| Top processes | Disk | 0.575 | 7 | 99.90 | 239.4 | 239.4 |

### Trigger thresholds chosen on the training weeks: triggers, whole budget, budget 1% (weekly budget 2,873 alerts)

| family | issue named | training ROC-AUC of that issue | threshold | percentile of the threshold (training days) | allowance (alerts/week) | training alerts/week |
|---|---|---|---|---|---|---|
| CPU and kernel | Freezing | 0.506 | 6 | 99.90 | 239.4 | 238.6 |
| Memory | Slow | 0.506 | 6 | 99.90 | 239.4 | 235.3 |
| Disk space | Disk | 0.689 | 6 | 99.90 | 239.4 | 227.7 |
| Disk health | Disk | 0.541 | 6 | 99.90 | 239.4 | 199.6 |
| Restarts and uptime | Crash | 0.508 | 6 | 99.90 | 239.4 | 82.7 |
| App crashes and app performance | Disk | 0.607 | 7 | 99.90 | 239.4 | 239.4 |
| Orion events and Windows system log | Crash | 0.488 | 7 | 99.90 | 239.4 | 239.3 |
| Battery | Battery | 0.832 | 7 | 99.90 | 239.4 | 239.4 |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.550 | 7 | 99.90 | 239.4 | 239.4 |
| Driver errors and driver changes | Driver | 0.625 | 6 | 99.90 | 239.4 | 237.6 |
| Graphics card | Disk | 0.608 | 7 | 99.90 | 239.4 | 239.4 |
| Top processes | Disk | 0.575 | 7 | 99.90 | 239.4 | 239.4 |

### Trigger thresholds chosen on the training weeks: triggers, whole budget, budget 5% (weekly budget 14,366 alerts)

| family | issue named | training ROC-AUC of that issue | threshold | percentile of the threshold (training days) | allowance (alerts/week) | training alerts/week |
|---|---|---|---|---|---|---|
| CPU and kernel | Freezing | 0.506 | 6 | 99.80 | 1,197.1 | 1,181.2 |
| Memory | Slow | 0.506 | 6 | 99.80 | 1,197.1 | 1,141.7 |
| Disk space | Disk | 0.689 | 6 | 99.70 | 1,197.1 | 1,197.1 |
| Disk health | Disk | 0.541 | 5 | 99.60 | 1,197.1 | 1,190.0 |
| Restarts and uptime | Crash | 0.508 | 6 | 99.70 | 1,197.1 | 514.8 |
| App crashes and app performance | Disk | 0.607 | 7 | 99.90 | 1,197.1 | 1,197.1 |
| Orion events and Windows system log | Crash | 0.488 | 7 | 99.90 | 1,197.1 | 1,196.9 |
| Battery | Battery | 0.832 | 6 | 98.80 | 1,197.1 | 1,196.8 |
| Network (adapters, DHCP, Wi-Fi) | Wi-Fi | 0.550 | 6 | 99.70 | 1,197.1 | 1,179.5 |
| Driver errors and driver changes | Driver | 0.625 | 5 | 99.80 | 1,197.1 | 1,181.5 |
| Graphics card | Disk | 0.608 | 7 | 99.90 | 1,197.1 | 1,197.1 |
| Top processes | Disk | 0.575 | 7 | 99.90 | 1,197.1 | 1,197.1 |

### Triggers by family on the validation weeks: triggers alone (20% of the budget), budget 1%

| family | issue named | alerts raised | tickets caught | hours caught |
|---|---|---|---|---|
| cpu_kernel | Freezing | 172 | 0 | 0 |
| memory | Slow | 146 | 0 | 0 |
| disk_space | Disk | 389 | 0 | 0 |
| disk_health | Disk | 668 | 0 | 0 |
| restarts_uptime | Crash | 179 | 0 | 0 |
| app_crash_perf | Disk | 109 | 0 | 0 |
| orion_winlog | Crash | 205 | 0 | 0 |
| battery | Battery | 144 | 0 | 0 |
| network | Wi-Fi | 188 | 0 | 0 |
| drivers | Driver | 252 | 0 | 0 |
| gpu | Disk | 167 | 0 | 0 |
| top_processes | Disk | 273 | 0 | 0 |

### Triggers by family on the validation weeks: F3 list (80%) + daily triggers (20%), budget 1%

| family | issue named | alerts raised | tickets caught | hours caught |
|---|---|---|---|---|
| cpu_kernel | Freezing | 174 | 0 | 0 |
| memory | Slow | 146 | 0 | 0 |
| disk_space | Disk | 389 | 0 | 0 |
| disk_health | Disk | 668 | 0 | 0 |
| restarts_uptime | Crash | 179 | 0 | 0 |
| app_crash_perf | Disk | 109 | 0 | 0 |
| orion_winlog | Crash | 205 | 0 | 0 |
| battery | Battery | 143 | 0 | 0 |
| network | Wi-Fi | 188 | 0 | 0 |
| drivers | Driver | 252 | 0 | 0 |
| gpu | Disk | 165 | 0 | 0 |
| top_processes | Disk | 274 | 0 | 0 |

### Triggers by family on the validation weeks: triggers alone (20% of the budget), budget 5%

| family | issue named | alerts raised | tickets caught | hours caught |
|---|---|---|---|---|
| cpu_kernel | Freezing | 1,207 | 0 | 0 |
| memory | Slow | 909 | 0 | 0 |
| disk_space | Disk | 1,805 | 0 | 0 |
| disk_health | Disk | 2,581 | 0 | 0 |
| restarts_uptime | Crash | 404 | 0 | 0 |
| app_crash_perf | Disk | 675 | 0 | 0 |
| orion_winlog | Crash | 1,132 | 0 | 0 |
| battery | Battery | 820 | 0 | 0 |
| network | Wi-Fi | 1,000 | 0 | 0 |
| drivers | Driver | 1,252 | 2 | 0 |
| gpu | Disk | 991 | 0 | 0 |
| top_processes | Disk | 1,684 | 0 | 0 |

### Triggers by family on the validation weeks: F3 list (80%) + daily triggers (20%), budget 5%

| family | issue named | alerts raised | tickets caught | hours caught |
|---|---|---|---|---|
| cpu_kernel | Freezing | 1,208 | 0 | 0 |
| memory | Slow | 922 | 0 | 0 |
| disk_space | Disk | 1,809 | 0 | 0 |
| disk_health | Disk | 2,596 | 0 | 0 |
| restarts_uptime | Crash | 386 | 0 | 0 |
| app_crash_perf | Disk | 672 | 0 | 0 |
| orion_winlog | Crash | 1,152 | 0 | 0 |
| battery | Battery | 781 | 0 | 0 |
| network | Wi-Fi | 999 | 0 | 0 |
| drivers | Driver | 1,215 | 2 | 0 |
| gpu | Disk | 985 | 0 | 0 |
| top_processes | Disk | 1,698 | 0 | 0 |

### Alerts raised per validation week (W32-W36) by source

| setup | budget | source | week 1 | week 2 | week 3 | week 4 | week 5 |
|---|---|---|---|---|---|---|---|
| F1 list | 1 | Saturday list | 2898 | 2896 | 2890 | 2886 | 2890 |
| F1 list | 5 | Saturday list | 14491 | 14481 | 14450 | 14432 | 14451 |
| F2 list | 1 | Saturday list | 2898 | 2896 | 2890 | 2886 | 2890 |
| F2 list | 5 | Saturday list | 14491 | 14481 | 14450 | 14432 | 14451 |
| F2 list (80%) + daily triggers (20%) | 1 | Saturday list | 2318 | 2317 | 2312 | 2309 | 2312 |
| F2 list (80%) + daily triggers (20%) | 1 | trigger | 580 | 579 | 578 | 577 | 578 |
| F2 list (80%) + daily triggers (20%) | 5 | Saturday list | 11593 | 11585 | 11560 | 11546 | 11561 |
| F2 list (80%) + daily triggers (20%) | 5 | trigger | 2898 | 2896 | 2890 | 2879 | 2890 |
| F3 list | 1 | Saturday list | 2898 | 2896 | 2890 | 2886 | 2890 |
| F3 list | 5 | Saturday list | 14491 | 14481 | 14450 | 14432 | 14451 |
| F3 list (80%) + daily triggers (20%) | 1 | Saturday list | 2318 | 2317 | 2312 | 2309 | 2312 |
| F3 list (80%) + daily triggers (20%) | 1 | trigger | 580 | 579 | 578 | 577 | 578 |
| F3 list (80%) + daily triggers (20%) | 5 | Saturday list | 11593 | 11585 | 11560 | 11546 | 11561 |
| F3 list (80%) + daily triggers (20%) | 5 | trigger | 2898 | 2896 | 2890 | 2849 | 2890 |
| triggers alone (20% of the budget) | 1 | trigger | 580 | 579 | 578 | 577 | 578 |
| triggers alone (20% of the budget) | 5 | trigger | 2898 | 2896 | 2890 | 2886 | 2890 |
| triggers alone (whole budget) | 1 | trigger | 2898 | 2896 | 2890 | 2886 | 2890 |
| triggers alone (whole budget) | 5 | trigger | 14491 | 13634 | 13235 | 12643 | 13242 |

### The "why" families against the ticket's issue: F1 list @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 38 | 16 (42%) | 7 (18%) | 42% | 27% |
| Slow | 26 | 10 (38%) | 5 (19%) | 38% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 12 | 6 (50%) | 2 (17%) | 50% | 17% |
| Driver | 0 |  |  |  | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F2 list @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 148 | 52 (35%) | 34 (23%) | 35% | 21% |
| Slow | 47 | 10 (21%) | 5 (11%) | 21% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 41 | 16 (39%) | 9 (22%) | 39% | 17% |
| Driver | 60 | 26 (43%) | 20 (33%) | 43% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F3 list @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 188 | 56 (30%) | 31 (16%) | 30% | 24% |
| Slow | 96 | 25 (26%) | 10 (10%) | 26% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 59 | 19 (32%) | 11 (19%) | 32% | 17% |
| Driver | 33 | 12 (36%) | 10 (30%) | 36% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F1 list @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 98 | 38 (39%) | 18 (18%) | 39% | 26% |
| Slow | 59 | 17 (29%) | 7 (12%) | 29% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 36 | 19 (53%) | 9 (25%) | 53% | 17% |
| Driver | 3 | 2 (67%) | 2 (67%) | 67% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F2 list @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 280 | 83 (30%) | 47 (17%) | 30% | 24% |
| Slow | 127 | 27 (21%) | 11 (9%) | 21% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 71 | 23 (32%) | 12 (17%) | 32% | 17% |
| Driver | 82 | 33 (40%) | 24 (29%) | 40% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F3 list @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 309 | 93 (30%) | 52 (17%) | 30% | 25% |
| Slow | 164 | 44 (27%) | 22 (13%) | 27% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 75 | 24 (32%) | 14 (19%) | 32% | 17% |
| Driver | 70 | 25 (36%) | 16 (23%) | 36% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: triggers alone (20% of the budget) @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 0 |  |  |  |  |
| Slow | 0 |  |  |  | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 0 |  |  |  | 17% |
| Driver | 0 |  |  |  | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F3 list (80%) + daily triggers (20%) @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 176 | 52 (30%) | 30 (17%) | 30% | 24% |
| Slow | 85 | 21 (25%) | 9 (11%) | 25% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 58 | 19 (33%) | 11 (19%) | 33% | 17% |
| Driver | 33 | 12 (36%) | 10 (30%) | 36% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F2 list (80%) + daily triggers (20%) @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 139 | 47 (34%) | 29 (21%) | 34% | 22% |
| Slow | 45 | 10 (22%) | 5 (11%) | 22% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 37 | 14 (38%) | 7 (19%) | 38% | 17% |
| Driver | 57 | 23 (40%) | 17 (30%) | 40% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: triggers alone (whole budget) @ 1%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 2 | 2 (100%) | 2 (100%) | 100% | 17% |
| Slow | 0 |  |  |  | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 0 |  |  |  | 17% |
| Driver | 2 | 2 (100%) | 2 (100%) | 100% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: triggers alone (20% of the budget) @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 2 | 2 (100%) | 2 (100%) | 100% | 17% |
| Slow | 0 |  |  |  | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 0 |  |  |  | 17% |
| Driver | 2 | 2 (100%) | 2 (100%) | 100% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F3 list (80%) + daily triggers (20%) @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 295 | 92 (31%) | 51 (17%) | 31% | 24% |
| Slow | 149 | 42 (28%) | 20 (13%) | 28% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 75 | 24 (32%) | 14 (19%) | 32% | 17% |
| Driver | 71 | 26 (37%) | 17 (24%) | 37% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: F2 list (80%) + daily triggers (20%) @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 256 | 79 (31%) | 47 (18%) | 31% | 23% |
| Slow | 103 | 21 (20%) | 9 (9%) | 20% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 69 | 23 (33%) | 12 (17%) | 33% | 17% |
| Driver | 84 | 35 (42%) | 26 (31%) | 42% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 0 |  |  |  | 17% |

### The "why" families against the ticket's issue: triggers alone (whole budget) @ 5%

| ticket issue | caught tickets | top-2 why matches | top-1 why matches | top-2 matches any issue of the ticket | chance (random pair of families) |
|---|---|---|---|---|---|
| TOTAL | 8 | 7 (88%) | 7 (88%) | 88% | 19% |
| Slow | 1 | 1 (100%) | 1 (100%) | 100% | 32% |
| Freezing | 0 |  |  |  | 32% |
| Crash | 0 |  |  |  | 32% |
| Boot | 0 |  |  |  | 32% |
| Disk | 1 | 0 (0%) | 0 (0%) | 0% | 17% |
| Driver | 3 | 3 (100%) | 3 (100%) | 100% | 17% |
| Wi-Fi | 0 |  |  |  | 17% |
| Battery | 3 | 3 (100%) | 3 (100%) | 100% | 17% |

### The "why" families against the alert's own named issue (all alerts, caught or not)

| setup | alerts | top-2 why includes a family related to the alert's own issue |
|---|---|---|
| F1 list @ 1% | 14,460 | 41.1% |
| F2 list @ 1% | 14,460 | 31.1% |
| F3 list @ 1% | 14,460 | 31.8% |
| F1 list @ 5% | 72,305 | 38.1% |
| F2 list @ 5% | 72,305 | 29.7% |
| F3 list @ 5% | 72,305 | 28.8% |
| triggers alone (20% of the budget) @ 1% | 2,892 | 59.7% |
| F3 list (80%) + daily triggers (20%) @ 1% | 14,460 | 38.1% |
| F2 list (80%) + daily triggers (20%) @ 1% | 14,460 | 36.0% |
| triggers alone (whole budget) @ 1% | 14,460 | 62.0% |
| triggers alone (20% of the budget) @ 5% | 14,460 | 62.0% |
| F3 list (80%) + daily triggers (20%) @ 5% | 72,268 | 36.1% |
| F2 list (80%) + daily triggers (20%) @ 5% | 72,298 | 35.9% |
| triggers alone (whole budget) @ 5% | 67,245 | 65.9% |
