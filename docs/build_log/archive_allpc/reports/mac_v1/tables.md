### Naming on the 257 scorable Mac validation tickets (of 310)
| method | top 3 named (tickets) | top 3 hours | top 1 named (tickets) | top 1 hours | mean ROC-AUC (3 measured issues) | mean average precision |
|---|---|---|---|---|---|---|
| rule b (own last 3) | 146 [123, 170] | 7,089 [4,651, 9,722] | 105 [84, 126] | 5,859 [3,662, 8,302] |  |  |
| hardware-model list | 184 [156, 210] | 9,013 [5,618, 12,631] | 101 [80, 120] | 5,853 [3,657, 8,300] | 0.569 | 0.0006 |
| A1 profile only | 175 [150, 201] | 8,237 [5,516, 11,199] | 102 [81, 121] | 5,667 [3,421, 8,000] | 0.545 | 0.0136 |
| A2 history only | 185 [158, 211] | 8,180 [5,497, 11,139] | 102 [81, 121] | 5,856 [3,660, 8,300] | 0.482 | 0.0004 |
| profile + history | 180 [152, 206] | 7,962 [5,105, 10,858] | 103 [83, 123] | 5,291 [3,141, 7,562] | 0.553 | 0.0137 |
| A3r_mac readings + profile + history | 178 [150, 204] | 9,347 [6,131, 13,086] | 106 [86, 126] | 5,276 [3,138, 7,557] | 0.592 | 0.0008 |
| A4_mac = A3r_mac + the Mac-only inputs | 173 [144, 198] | 7,731 [4,993, 10,685] | 102 [82, 123] | 5,103 [2,974, 7,193] | 0.597 | 0.0009 |
| pooled model (Windows + Mac rows, is_mac flag) | 184 [159, 210] | 8,482 [5,715, 11,522] | 102 [82, 121] | 5,478 [3,302, 7,915] | 0.549 | 0.0006 |

### MAIN list: per-issue budgets, tickets caught
| method | caught at 0.25% of the Macs (tickets) | caught at 1% of the Macs (tickets) | caught at 5% of the Macs (tickets) |
|---|---|---|---|
| rule b (own last 3) | 2 [0, 5] | 2 [0, 5] | 8 [3, 15] |
| hardware-model list | 0 [0, 0] | 4 [0, 8] | 17 [10, 26] |
| A1 profile only | 1 [0, 3] | 1 [0, 3] | 8 [3, 14] |
| A2 history only | 1 [0, 3] | 2 [0, 5] | 5 [1, 10] |
| profile + history | 0 [0, 0] | 1 [0, 3] | 7 [3, 12] |
| A3r_mac readings + profile + history | 1 [0, 3] | 2 [0, 5] | 11 [5, 18] |
| A4_mac = A3r_mac + the Mac-only inputs | 2 [0, 5] | 3 [0, 7] | 12 [5, 20] |
| pooled model (Windows + Mac rows, is_mac flag) | 1 [0, 3] | 2 [0, 5] | 6 [2, 11] |

### MAIN list: per-issue budgets, hours caught
| method | caught at 0.25% of the Macs (hours) | caught at 1% of the Macs (hours) | caught at 5% of the Macs (hours) |
|---|---|---|---|
| rule b (own last 3) | 1 [0, 3] | 1 [0, 3] | 260 [2, 714] |
| hardware-model list | 0 [0, 0] | 207 [0, 509] | 823 [213, 1,562] |
| A1 profile only | 0 [0, 1] | 0 [0, 1] | 478 [1, 1,248] |
| A2 history only | 0 [0, 0] | 192 [0, 577] | 454 [0, 1,169] |
| profile + history | 0 [0, 0] | 0 [0, 1] | 23 [0, 66] |
| A3r_mac readings + profile + history | 0 [0, 1] | 1 [0, 4] | 196 [1, 769] |
| A4_mac = A3r_mac + the Mac-only inputs | 1 [0, 3] | 1 [0, 3] | 361 [3, 1,002] |
| pooled model (Windows + Mac rows, is_mac flag) | 0 [0, 0] | 65 [0, 194] | 188 [0, 504] |

### REFERENCE list: one fleet list, tickets caught
| method | caught at 0.25% of the Macs (tickets) | caught at 1% of the Macs (tickets) | caught at 5% of the Macs (tickets) |
|---|---|---|---|
| rule b (own last 3) | 2 [0, 5] | 2 [0, 5] | 8 [3, 15] |
| hardware-model list | 0 [0, 0] | 4 [0, 8] | 17 [10, 26] |
| A1 profile only | 1 [0, 3] | 2 [0, 5] | 8 [2, 15] |
| A2 history only | 0 [0, 0] | 2 [0, 5] | 5 [1, 10] |
| profile + history | 2 [0, 5] | 3 [0, 7] | 10 [4, 17] |
| A3r_mac readings + profile + history | 1 [0, 3] | 2 [0, 5] | 12 [5, 21] |
| A4_mac = A3r_mac + the Mac-only inputs | 0 [0, 0] | 2 [0, 6] | 13 [6, 22] |
| pooled model (Windows + Mac rows, is_mac flag) | 1 [0, 3] | 2 [0, 5] | 8 [3, 14] |

### REFERENCE list: one fleet list, hours caught
| method | caught at 0.25% of the Macs (hours) | caught at 1% of the Macs (hours) | caught at 5% of the Macs (hours) |
|---|---|---|---|
| rule b (own last 3) | 1 [0, 3] | 1 [0, 3] | 260 [2, 714] |
| hardware-model list | 0 [0, 0] | 207 [0, 509] | 823 [213, 1,562] |
| A1 profile only | 0 [0, 1] | 0 [0, 1] | 204 [0, 602] |
| A2 history only | 0 [0, 0] | 192 [0, 577] | 454 [0, 1,169] |
| profile + history | 1 [0, 3] | 2 [0, 4] | 225 [2, 640] |
| A3r_mac readings + profile + history | 0 [0, 1] | 1 [0, 4] | 246 [1, 769] |
| A4_mac = A3r_mac + the Mac-only inputs | 0 [0, 0] | 0 [0, 1] | 360 [3, 1,002] |
| pooled model (Windows + Mac rows, is_mac flag) | 0 [0, 0] | 65 [0, 194] | 188 [0, 504] |

### Paired differences (tickets, 95% interval over Mac PCs)
| a minus b | list | top 3 | top 1 | caught 1% | caught 5% | 5% hours |
|---|---|---|---|---|---|---|
| A2 history only minus profile + history | main list | 5 [-4, 14] | -1 [-9, 6] | 1 [-2, 5] | -2 [-8, 4] | 431 [-43, 1,147] |
| A2 history only minus profile + history | fleet list | 5 [-4, 14] | -1 [-9, 6] | -1 [-6, 4] | -5 [-14, 3] | 229 [-425, 994] |
| A2 history only minus rule b (own last 3) | main list | 39 [18, 61] | -3 [-9, 1] | 0 [-3, 3] | -3 [-10, 3] | 194 [-194, 780] |
| A2 history only minus rule b (own last 3) | fleet list | 39 [18, 61] | -3 [-9, 1] | 0 [-3, 3] | -3 [-10, 3] | 194 [-194, 780] |
| A2 history only minus hardware-model list | main list | 1 [-8, 10] | 1 [0, 3] | -2 [-7, 3] | -12 [-21, -4] | -369 [-942, 241] |
| A2 history only minus hardware-model list | fleet list | 1 [-8, 10] | 1 [0, 3] | -2 [-7, 3] | -12 [-21, -4] | -369 [-942, 241] |
| hardware-model list minus profile + history | main list | 4 [-7, 16] | -2 [-10, 5] | 3 [-1, 7] | 10 [0, 20] | 801 [189, 1,561] |
| hardware-model list minus profile + history | fleet list | 4 [-7, 16] | -2 [-10, 5] | 1 [-5, 6] | 7 [-4, 18] | 598 [-137, 1,426] |
| profile + history minus rule b (own last 3) | main list | 34 [15, 53] | -2 [-9, 5] | -1 [-4, 2] | -1 [-9, 6] | -238 [-709, 41] |
| profile + history minus rule b (own last 3) | fleet list | 34 [15, 53] | -2 [-9, 5] | 1 [-2, 4] | 2 [-5, 9] | -35 [-635, 539] |
| pooled model (Windows + Mac rows, is_mac flag) minus A2 history only | main list | -1 [-11, 10] | 0 [-8, 9] | 0 [-3, 3] | 1 [-5, 7] | -266 [-992, 370] |
| pooled model (Windows + Mac rows, is_mac flag) minus A2 history only | fleet list | -1 [-11, 10] | 0 [-8, 9] | 0 [-3, 3] | 3 [-4, 10] | -266 [-992, 370] |
| pooled model (Windows + Mac rows, is_mac flag) minus profile + history | main list | 4 [-8, 17] | -1 [-12, 11] | 1 [-2, 4] | -1 [-7, 5] | 165 [-43, 494] |
| pooled model (Windows + Mac rows, is_mac flag) minus profile + history | fleet list | 4 [-8, 17] | -1 [-12, 11] | -1 [-5, 3] | -2 [-11, 7] | -37 [-519, 431] |
| pooled model (Windows + Mac rows, is_mac flag) minus hardware-model list | main list | 0 [-11, 11] | 1 [-8, 10] | -2 [-7, 3] | -11 [-20, -2] | -635 [-1,377, 41] |
| pooled model (Windows + Mac rows, is_mac flag) minus hardware-model list | fleet list | 0 [-11, 11] | 1 [-8, 10] | -2 [-7, 3] | -9 [-18, 1] | -635 [-1,376, 41] |
| pooled model (Windows + Mac rows, is_mac flag) minus A4_mac = A3r_mac + the Mac-only inputs | main list | 11 [-2, 24] | 0 [-11, 11] | -1 [-5, 3] | -6 [-14, 2] | -173 [-818, 369] |
| pooled model (Windows + Mac rows, is_mac flag) minus A4_mac = A3r_mac + the Mac-only inputs | fleet list | 11 [-2, 24] | 0 [-11, 11] | 0 [-6, 4] | -5 [-14, 4] | -172 [-818, 370] |
| A1 profile only minus profile + history | main list | -5 [-13, 3] | -1 [-7, 5] | 0 [0, 0] | 1 [-4, 6] | 455 [-3, 1,226] |
| A1 profile only minus profile + history | fleet list | -5 [-13, 3] | -1 [-7, 5] | -1 [-5, 2] | -2 [-7, 3] | -22 [-63, 0] |
| A3r_mac readings + profile + history minus profile + history | main list | -2 [-15, 10] | 3 [-6, 13] | 1 [0, 3] | 4 [-4, 12] | 173 [-57, 693] |
| A3r_mac readings + profile + history minus profile + history | fleet list | -2 [-15, 10] | 3 [-6, 13] | -1 [-5, 2] | 2 [-6, 11] | 20 [-535, 626] |
| A4_mac = A3r_mac + the Mac-only inputs minus profile + history | main list | -7 [-20, 5] | -1 [-10, 8] | 2 [0, 5] | 5 [-2, 13] | 338 [-21, 970] |
| A4_mac = A3r_mac + the Mac-only inputs minus profile + history | fleet list | -7 [-20, 5] | -1 [-10, 8] | -1 [-6, 5] | 3 [-6, 12] | 135 [-488, 895] |

### Per issue (main list; tickets by first issue)
| method | issue | scorable_tickets | h3_tickets | h1_tickets | c1_tickets | c5_tickets | roc_auc | average_precision |
|---|---|---|---|---|---|---|---|---|
| rule b (own last 3) | Slow | 102 | 102.0 | 101.0 | 1.0 | 4.0 |  |  |
| rule b (own last 3) | Freezing | 37 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| rule b (own last 3) | Crash | 17 | 1.0 | 1.0 | 1.0 | 1.0 |  |  |
| rule b (own last 3) | Boot | 48 | 3.0 | 3.0 | 0.0 | 3.0 |  |  |
| rule b (own last 3) | Disk | 19 | 19.0 | 0.0 | 0.0 | 0.0 |  |  |
| rule b (own last 3) | Driver | 2 | 1.0 | 0.0 | 0.0 | 0.0 |  |  |
| rule b (own last 3) | Wi-Fi | 20 | 20.0 | 0.0 | 0.0 | 0.0 |  |  |
| rule b (own last 3) | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| hardware-model list | Slow | 102 | 102.0 | 101.0 | 4.0 | 16.8 | 0.629 | 0.0011 |
| hardware-model list | Freezing | 37 | 35.0 | 0.0 | 0.0 | 0.0 | 0.511 | 0.0003 |
| hardware-model list | Crash | 17 | 5.0 | 0.0 | 0.0 | 0.0 | 0.544 | 0.0001 |
| hardware-model list | Boot | 48 | 40.0 | 0.0 | 0.0 | 0.0 | 0.567 | 0.0003 |
| hardware-model list | Disk | 19 | 0.0 | 0.0 | 0.0 | 0.0 | 0.439 | 0.0001 |
| hardware-model list | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| hardware-model list | Wi-Fi | 20 | 2.0 | 0.0 | 0.0 | 0.0 | 0.573 | 0.0002 |
| hardware-model list | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 | 0.468 | 0.0001 |
| A1 profile only | Slow | 102 | 102.0 | 97.0 | 1.0 | 8.0 | 0.550 | 0.0008 |
| A1 profile only | Freezing | 37 | 37.0 | 0.0 | 0.0 | 0.0 | 0.513 | 0.0003 |
| A1 profile only | Crash | 17 | 5.0 | 0.0 | 0.0 | 0.0 | 0.576 | 0.0002 |
| A1 profile only | Boot | 48 | 27.0 | 4.0 | 0.0 | 0.0 | 0.571 | 0.0397 |
| A1 profile only | Disk | 19 | 0.0 | 0.0 | 0.0 | 0.0 | 0.413 | 0.0001 |
| A1 profile only | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| A1 profile only | Wi-Fi | 20 | 4.0 | 1.0 | 0.0 | 0.0 | 0.574 | 0.0002 |
| A1 profile only | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 | 0.499 | 0.0001 |
| A2 history only | Slow | 102 | 102.0 | 102.0 | 2.0 | 5.0 | 0.506 | 0.0006 |
| A2 history only | Freezing | 37 | 37.0 | 0.0 | 0.0 | 0.0 | 0.489 | 0.0003 |
| A2 history only | Crash | 17 | 0.0 | 0.0 | 0.0 | 0.0 | 0.513 | 0.0002 |
| A2 history only | Boot | 48 | 46.0 | 0.0 | 0.0 | 0.0 | 0.451 | 0.0003 |
| A2 history only | Disk | 19 | 0.0 | 0.0 | 0.0 | 0.0 | 0.468 | 0.0001 |
| A2 history only | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| A2 history only | Wi-Fi | 20 | 0.0 | 0.0 | 0.0 | 0.0 | 0.472 | 0.0001 |
| A2 history only | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 | 0.517 | 0.0001 |
| profile + history | Slow | 102 | 101.0 | 95.0 | 1.0 | 7.0 | 0.556 | 0.0007 |
| profile + history | Freezing | 37 | 37.0 | 1.0 | 0.0 | 0.0 | 0.535 | 0.0007 |
| profile + history | Crash | 17 | 1.0 | 1.0 | 0.0 | 0.0 | 0.588 | 0.0003 |
| profile + history | Boot | 48 | 34.0 | 5.0 | 0.0 | 0.0 | 0.568 | 0.0397 |
| profile + history | Disk | 19 | 0.0 | 0.0 | 0.0 | 0.0 | 0.407 | 0.0001 |
| profile + history | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| profile + history | Wi-Fi | 20 | 7.0 | 1.0 | 0.0 | 0.0 | 0.586 | 0.0002 |
| profile + history | Battery | 12 | 0.0 | 0.0 | 0.0 | 0.0 | 0.510 | 0.0001 |
| A3r_mac readings + profile + history | Slow | 102 | 102.0 | 96.0 | 2.0 | 11.0 | 0.599 | 0.0009 |
| A3r_mac readings + profile + history | Freezing | 37 | 35.0 | 0.0 | 0.0 | 0.0 | 0.584 | 0.0004 |
| A3r_mac readings + profile + history | Crash | 17 | 8.0 | 0.0 | 0.0 | 0.0 | 0.554 | 0.0002 |
| A3r_mac readings + profile + history | Boot | 48 | 26.0 | 9.0 | 0.0 | 0.0 | 0.592 | 0.0010 |
| A3r_mac readings + profile + history | Disk | 19 | 1.0 | 1.0 | 0.0 | 0.0 | 0.621 | 0.0002 |
| A3r_mac readings + profile + history | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| A3r_mac readings + profile + history | Wi-Fi | 20 | 5.0 | 0.0 | 0.0 | 0.0 | 0.481 | 0.0001 |
| A3r_mac readings + profile + history | Battery | 12 | 1.0 | 0.0 | 0.0 | 0.0 | 0.610 | 0.0003 |
| A4_mac = A3r_mac + the Mac-only inputs | Slow | 102 | 102.0 | 96.0 | 3.0 | 12.0 | 0.607 | 0.0010 |
| A4_mac = A3r_mac + the Mac-only inputs | Freezing | 37 | 34.0 | 0.0 | 0.0 | 0.0 | 0.594 | 0.0005 |
| A4_mac = A3r_mac + the Mac-only inputs | Crash | 17 | 1.0 | 0.0 | 0.0 | 0.0 | 0.615 | 0.0002 |
| A4_mac = A3r_mac + the Mac-only inputs | Boot | 48 | 24.0 | 6.0 | 0.0 | 0.0 | 0.591 | 0.0011 |
| A4_mac = A3r_mac + the Mac-only inputs | Disk | 19 | 5.0 | 0.0 | 0.0 | 0.0 | 0.587 | 0.0002 |
| A4_mac = A3r_mac + the Mac-only inputs | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 |  |  |
| A4_mac = A3r_mac + the Mac-only inputs | Wi-Fi | 20 | 4.0 | 0.0 | 0.0 | 0.0 | 0.460 | 0.0001 |
| A4_mac = A3r_mac + the Mac-only inputs | Battery | 12 | 3.0 | 0.0 | 0.0 | 0.0 | 0.630 | 0.0001 |
| pooled model (Windows + Mac rows, is_mac flag) | Slow | 102 | 102.0 | 92.0 | 2.0 | 6.0 | 0.601 | 0.0009 |
| pooled model (Windows + Mac rows, is_mac flag) | Freezing | 37 | 34.0 | 3.0 | 0.0 | 0.0 | 0.532 | 0.0004 |
| pooled model (Windows + Mac rows, is_mac flag) | Crash | 17 | 6.0 | 1.0 | 0.0 | 0.0 | 0.610 | 0.0005 |
| pooled model (Windows + Mac rows, is_mac flag) | Boot | 48 | 35.0 | 3.0 | 0.0 | 0.0 | 0.513 | 0.0003 |
| pooled model (Windows + Mac rows, is_mac flag) | Disk | 19 | 2.0 | 2.0 | 0.0 | 0.0 | 0.742 | 0.0009 |
| pooled model (Windows + Mac rows, is_mac flag) | Driver | 2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.512 | 0.0000 |
| pooled model (Windows + Mac rows, is_mac flag) | Wi-Fi | 20 | 3.0 | 0.0 | 0.0 | 0.0 | 0.560 | 0.0002 |
| pooled model (Windows + Mac rows, is_mac flag) | Battery | 12 | 2.0 | 1.0 | 0.0 | 0.0 | 0.579 | 0.0001 |

### Mac frame: rows
| block | rows | cases | healthy_rows | distinct_pcs | saturdays |
|---|---|---|---|---|---|
| train W22-W31 | 11340 | 540 | 10800 | 9968 | 10 |
| validation W32-W36 | 12954 | 254 | 12700 | 11346 | 5 |

### Mac frame: cases per issue
| issue | train_positive_pc_saturdays | train_distinct_pcs | validation_positive_pc_saturdays | validation_distinct_pcs | validation_tickets_first_issue | validation_tickets_with_a_row | validation_hours_with_a_row | status |
|---|---|---|---|---|---|---|---|---|
| Slow | 227 | 224 | 101 | 101 | 112 | 102 | 5,856 | measured |
| Freezing | 91 | 90 | 44 | 44 | 47 | 37 | 1,288 | measured |
| Crash | 49 | 48 | 19 | 19 | 18 | 17 | 1,901 | indicative (under 30 validation positives) |
| Boot | 94 | 92 | 51 | 48 | 70 | 48 | 1,088 | measured |
| Disk | 24 | 23 | 20 | 20 | 21 | 19 | 292 | indicative (under 30 validation positives) |
| Driver | 3 | 3 | 2 | 2 | 2 | 2 | 3 | not offered on Macs |
| Wi-Fi | 58 | 58 | 22 | 21 | 27 | 20 | 938 | indicative (under 30 validation positives) |
| Battery | 35 | 33 | 13 | 13 | 13 | 12 | 328 | indicative (under 30 validation positives) |

### Mac frame: inputs per group
| group | dropped | kept | candidates | note |
|---|---|---|---|---|
| CORE | 1 | 116 | 117 |  |
| EVENTS | 114 | 33 | 147 |  |
| NEW | 387 | 149 | 536 |  |
| PROFILE | 1 | 34 | 35 |  |
| HISTORY | 2 | 47 | 49 |  |
| MACX | 86 | 104 | 190 |  |

### Choice of the Mac arm on the training weeks
| arm | inputs | training_cv_top3_tickets | training_cv_top1_tickets | training_scorable_tickets | fit_seconds | candidate_for_the_Mac_arm | chosen |
|---|---|---|---|---|---|---|---|
| A1 profile only | 34 | 397 | 237 | 554 | 9 | True | False |
| A2 history only | 47 | 404 | 227 | 554 | 9 | True | True |
| profile + history | 81 | 405 | 234 | 554 | 10 | False | False |
| A3r_mac readings + profile + history | 379 | 387 | 228 | 554 | 27 | True | False |
| A4_mac = A3r_mac + the Mac-only inputs | 483 | 393 | 230 | 554 | 34 | True | False |
| hardware-model list | 0 | 400 | 237 | 554 | 0 | False | False |

### Combined list
| variant | mac_method | total_alerts_pct_of_windows_pcs | windows_only_tickets | windows_only_hours | whole_fleet_tickets | whole_fleet_tickets_lo | whole_fleet_tickets_hi | whole_fleet_hours | difference_tickets | difference_lo | difference_hi | difference_hours | windows_inside_tickets | windows_inside_minus_base | windows_inside_lo | windows_inside_hi | windows_inside_hours_minus_base | mac_inside_tickets | mac_inside_hours | mac_share_of_alerts_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chosen_A2 | chosen Mac arm A2 | 0.2 | 118.0 | 1,627.9 | 118.0 | 94.0 | 143.0 | 1,627.9 | 0.0 | 0.0 | 0.0 | 0.0 | 118.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| chosen_A2 | chosen Mac arm A2 | 1.0 | 264.0 | 6,245.8 | 264.0 | 227.0 | 306.0 | 6,245.8 | 0.0 | 0.0 | 0.0 | 0.0 | 264.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| chosen_A2 | chosen Mac arm A2 | 5.0 | 462.0 | 14,008.7 | 462.0 | 415.0 | 519.0 | 14,008.7 | 0.0 | 0.0 | 0.0 | 0.0 | 462.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5 |
| A4_mac | A4_mac (best readings arm) | 0.2 | 118.0 | 1,627.9 | 118.0 | 94.0 | 143.0 | 1,627.9 | 0.0 | 0.0 | 0.0 | 0.0 | 118.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| A4_mac | A4_mac (best readings arm) | 1.0 | 264.0 | 6,245.8 | 264.0 | 227.0 | 306.0 | 6,245.8 | 0.0 | 0.0 | 0.0 | 0.0 | 264.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 2.5 |
| A4_mac | A4_mac (best readings arm) | 5.0 | 462.0 | 14,008.7 | 460.0 | 413.0 | 516.0 | 13,385.0 | -2.0 | -5.0 | 0.0 | -623.8 | 460.0 | -2.0 | -5.0 | 0.0 | -623.8 | 0.0 | 0.0 | 2.5 |
| hardware | hardware-model list | 0.2 | 118.0 | 1,627.9 | 118.0 | 94.0 | 143.0 | 1,627.9 | 0.0 | 0.0 | 0.0 | 0.0 | 118.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hardware | hardware-model list | 1.0 | 264.0 | 6,245.8 | 264.0 | 227.0 | 306.0 | 6,245.8 | 0.0 | 0.0 | 0.0 | 0.0 | 264.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hardware | hardware-model list | 5.0 | 462.0 | 14,008.7 | 462.0 | 415.0 | 519.0 | 14,008.7 | 0.0 | 0.0 | 0.0 | 0.0 | 462.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5 |
| pooled | pooled model | 0.2 | 118.0 | 1,627.9 | 118.0 | 94.0 | 143.0 | 1,627.9 | 0.0 | 0.0 | 0.0 | 0.0 | 118.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| pooled | pooled model | 1.0 | 264.0 | 6,245.8 | 264.0 | 227.0 | 306.0 | 6,245.8 | 0.0 | 0.0 | 0.0 | 0.0 | 264.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| pooled | pooled model | 5.0 | 462.0 | 14,008.7 | 462.0 | 415.0 | 519.0 | 13,385.0 | 0.0 | -4.0 | 4.0 | -623.7 | 460.0 | -2.0 | -5.0 | 0.0 | -623.8 | 2.0 | 0.0 | 2.0 |
| forced_A4_mac | A4_mac with a forced proportional split | 0.2 | 118.0 | 1,627.9 | 116.0 | 93.0 | 142.0 | 1,555.6 | -2.0 | -5.0 | 0.0 | -72.3 | 116.0 | -2.0 | -5.0 | 0.0 | -72.3 | 0.0 | 0.0 | 10.0 |
| forced_A4_mac | A4_mac with a forced proportional split | 1.0 | 264.0 | 6,245.8 | 245.0 | 208.0 | 287.0 | 4,594.8 | -19.0 | -28.0 | -11.0 | -1,651.0 | 245.0 | -19.0 | -28.0 | -11.0 | -1,651.0 | 0.0 | 0.0 | 12.5 |
| forced_A4_mac | A4_mac with a forced proportional split | 5.0 | 462.0 | 14,008.7 | 459.0 | 412.0 | 514.0 | 12,783.1 | -3.0 | -12.0 | 5.0 | -1,225.6 | 451.0 | -11.0 | -18.0 | -5.0 | -1,484.2 | 8.0 | 258.6 | 11.5 |
| forced_A2 | chosen arm A2 with a forced proportional split | 0.2 | 118.0 | 1,627.9 | 116.0 | 93.0 | 142.0 | 1,555.6 | -2.0 | -5.0 | 0.0 | -72.3 | 116.0 | -2.0 | -5.0 | 0.0 | -72.3 | 0.0 | 0.0 | 10.0 |
| forced_A2 | chosen arm A2 with a forced proportional split | 1.0 | 264.0 | 6,245.8 | 247.0 | 210.0 | 290.0 | 4,787.2 | -17.0 | -26.0 | -8.0 | -1,458.6 | 245.0 | -19.0 | -28.0 | -11.0 | -1,651.0 | 2.0 | 192.4 | 12.5 |
| forced_A2 | chosen arm A2 with a forced proportional split | 5.0 | 462.0 | 14,008.7 | 455.0 | 409.0 | 512.0 | 12,978.4 | -7.0 | -14.0 | 0.0 | -1,030.3 | 451.0 | -11.0 | -18.0 | -5.0 | -1,484.2 | 4.0 | 453.9 | 11.5 |
| forced_hardware | hardware-model list with a forced proportional split | 0.2 | 118.0 | 1,627.9 | 116.0 | 93.0 | 142.0 | 1,555.6 | -2.0 | -5.0 | 0.0 | -72.3 | 116.0 | -2.0 | -5.0 | 0.0 | -72.3 | 0.0 | 0.0 | 10.0 |
| forced_hardware | hardware-model list with a forced proportional split | 1.0 | 264.0 | 6,245.8 | 248.0 | 210.0 | 290.0 | 4,801.8 | -16.0 | -26.0 | -8.0 | -1,444.0 | 245.0 | -19.0 | -28.0 | -11.0 | -1,651.0 | 3.0 | 207.0 | 12.5 |
| forced_hardware | hardware-model list with a forced proportional split | 5.0 | 462.0 | 14,008.7 | 465.0 | 419.0 | 520.0 | 12,942.8 | 3.0 | -7.0 | 14.0 | -1,065.9 | 451.0 | -11.0 | -18.0 | -5.0 | -1,484.2 | 14.0 | 418.3 | 11.5 |

### Repeat tickets, Mac against Windows
| platform | issue | window_days | positive_rows | positives_with_an_earlier_ticket_share | fleet_rows_with_an_earlier_ticket_share |
|---|---|---|---|---|---|
| Mac | Slow | 90 | 101 | 0.020 | 0.009 |
| Mac | Slow | 28 | 101 | 0.010 | 0.002 |
| Mac | Slow | 7 | 101 | 0.000 | 0.001 |
| Mac | Freezing | 90 | 44 | 0.000 | 0.003 |
| Mac | Freezing | 28 | 44 | 0.000 | 0.001 |
| Mac | Freezing | 7 | 44 | 0.000 | 0.000 |
| Mac | Boot | 90 | 51 | 0.078 | 0.002 |
| Mac | Boot | 28 | 51 | 0.059 | 0.001 |
| Mac | Boot | 7 | 51 | 0.039 | 0.000 |
| Windows | Slow | 90 | 614 | 0.168 | 0.007 |
| Windows | Slow | 28 | 614 | 0.078 | 0.002 |
| Windows | Slow | 7 | 614 | 0.034 | 0.000 |
| Windows | Freezing | 90 | 150 | 0.060 | 0.001 |
| Windows | Freezing | 28 | 150 | 0.013 | 0.000 |
| Windows | Freezing | 7 | 150 | 0.007 | 0.000 |
| Windows | Boot | 90 | 94 | 0.064 | 0.001 |
| Windows | Boot | 28 | 94 | 0.021 | 0.000 |
| Windows | Boot | 7 | 94 | 0.021 | 0.000 |

### Hardware-model report
| mac_model | train_exposure | train_weighted_cases | train_cases | train_rate_per_1000 | val_exposure | val_weighted_cases | val_cases | val_rate_per_1000 | spearman_train_vs_validation_listed_models |
|---|---|---|---|---|---|---|---|---|---|
| Mac15,13 | 18,185.8 | 44.0 | 44.0 | 2.4 | 8,672.6 | 11.0 | 11.0 | 1.3 | 0.1 |
| Mac16,12 | 25,496.4 | 55.0 | 55.0 | 2.2 | 13,995.5 | 24.0 | 24.0 | 1.7 | 0.1 |
| Mac16,7 | 98,050.6 | 157.0 | 157.0 | 1.6 | 53,229.1 | 69.0 | 69.0 | 1.3 | 0.1 |
| Mac14,10 | 18,151.3 | 28.0 | 28.0 | 1.5 | 8,538.0 | 10.0 | 10.0 | 1.2 | 0.1 |
| Mac15,7 | 82,638.7 | 122.0 | 122.0 | 1.5 | 40,341.1 | 53.0 | 53.0 | 1.3 | 0.1 |
| MacBookPro18,1 | 44,706.9 | 61.0 | 61.0 | 1.4 | 21,974.6 | 44.0 | 44.0 | 2.0 | 0.1 |
| Mac14,2 | 11,770.2 | 14.0 | 14.0 | 1.2 | 6,138.0 | 8.0 | 8.0 | 1.3 | 0.1 |
|  | 11,731.9 | 10.0 | 10.0 | 0.9 | 578.6 | 0.0 | 0.0 | 0.0 | 0.1 |

### Pooled arm on Windows against BASE
| platform | list | measure | unit | pooled | pooled_lo | pooled_hi | difference_vs_BASE | diff_lo | diff_hi |
|---|---|---|---|---|---|---|---|---|---|
| Windows | main | h3 | tickets | 1,160.0 | 1,087.0 | 1,239.0 | 2.0 | -14.0 | 20.0 |
| Windows | main | h3 | hours | 88,088.7 | 75,179.1 | 101,956.4 | -876.4 | -4,170.3 | 2,655.6 |
| Windows | main | h1 | tickets | 789.0 | 729.0 | 852.0 | 3.0 | -20.0 | 25.0 |
| Windows | main | h1 | hours | 50,531.1 | 40,683.8 | 61,225.2 | 878.0 | -3,349.4 | 4,967.8 |
| Windows | main | c025 | tickets | 113.3 | 89.5 | 137.3 | -4.7 | -15.5 | 5.8 |
| Windows | main | c025 | hours | 1,768.3 | 998.5 | 2,622.4 | 140.3 | -318.0 | 661.9 |
| Windows | main | c1 | tickets | 266.0 | 227.0 | 309.0 | 2.0 | -18.0 | 24.0 |
| Windows | main | c1 | hours | 3,939.8 | 2,488.3 | 5,708.0 | -2,306.1 | -4,838.9 | -386.7 |
| Windows | main | c5 | tickets | 484.0 | 436.0 | 541.0 | 22.0 | 4.0 | 41.0 |
| Windows | main | c5 | hours | 14,490.0 | 10,427.2 | 19,122.4 | 481.2 | -1,253.3 | 2,086.4 |
| Windows | fleet | h3 | tickets | 1,160.0 | 1,087.0 | 1,239.0 | 2.0 | -14.0 | 20.0 |
| Windows | fleet | h3 | hours | 88,088.7 | 75,179.1 | 101,956.4 | -876.4 | -4,170.3 | 2,655.6 |
| Windows | fleet | h1 | tickets | 789.0 | 729.0 | 852.0 | 3.0 | -20.0 | 25.0 |
| Windows | fleet | h1 | hours | 50,531.1 | 40,683.8 | 61,225.2 | 878.0 | -3,349.4 | 4,967.8 |
| Windows | fleet | c025 | tickets | 115.0 | 91.0 | 140.0 | -8.0 | -23.0 | 5.0 |
| Windows | fleet | c025 | hours | 1,246.2 | 621.7 | 1,898.9 | -151.1 | -456.1 | 150.1 |
| Windows | fleet | c1 | tickets | 257.0 | 220.0 | 297.0 | 17.0 | -1.0 | 36.0 |
| Windows | fleet | c1 | hours | 4,600.0 | 2,893.5 | 6,501.8 | 359.7 | -1,490.7 | 2,144.4 |
| Windows | fleet | c5 | tickets | 433.0 | 390.0 | 484.0 | 10.0 | -9.0 | 31.0 |
| Windows | fleet | c5 | hours | 13,152.5 | 9,329.3 | 17,466.1 | -166.0 | -2,068.7 | 1,249.7 |

### I1 on Mac tickets
| target | class | tickets_set | model | tickets | hit_at_1 | hit_at_3 | routed_right_first_time_tickets | routed_right_first_time_hours | all_hours |
|---|---|---|---|---|---|---|---|---|---|
| team | Mac | 8 issues (the step-21 ticket set) | stack (the I1 model) | 229 | 0.694 | 0.843 | 159 | 3,716 | 6,583 |
| team | Mac | 8 issues (the step-21 ticket set) | TF-IDF + LR | 229 | 0.603 | 0.782 | 138 | 3,583 | 6,583 |
| team | Mac | 8 issues (the step-21 ticket set) | MiniLM + LR | 229 | 0.541 | 0.751 | 124 | 4,700 | 6,583 |
| team | Mac | 8 issues (the step-21 ticket set) | step-21 learned ranker | 229 | 0.306 | 0.576 | 70 | 1,715 | 6,583 |
| team | Mac | all P tickets | stack (the I1 model) | 4912 | 0.760 | 0.876 | 3734 | 36,508 | 57,147 |
| team | Mac | all P tickets | TF-IDF + LR | 4912 | 0.695 | 0.826 | 3412 | 34,476 | 57,147 |
| team | Mac | all P tickets | MiniLM + LR | 4912 | 0.644 | 0.787 | 3163 | 35,780 | 57,147 |
| team | Windows and others | 8 issues (the step-21 ticket set) | stack (the I1 model) | 1076 | 0.857 | 0.935 | 922 | 31,936 | 40,473 |
| team | Windows and others | 8 issues (the step-21 ticket set) | TF-IDF + LR | 1076 | 0.822 | 0.905 | 885 | 31,777 | 40,473 |
| team | Windows and others | 8 issues (the step-21 ticket set) | MiniLM + LR | 1076 | 0.807 | 0.908 | 868 | 31,850 | 40,473 |
| team | Windows and others | 8 issues (the step-21 ticket set) | step-21 learned ranker | 1076 | 0.612 | 0.791 | 659 | 20,644 | 40,473 |
| team | Windows and others | all P tickets | stack (the I1 model) | 11164 | 0.826 | 0.939 | 9218 | 382,347 | 479,451 |
| team | Windows and others | all P tickets | TF-IDF + LR | 11164 | 0.789 | 0.911 | 8803 | 372,337 | 479,451 |
| team | Windows and others | all P tickets | MiniLM + LR | 11164 | 0.757 | 0.897 | 8446 | 368,890 | 479,451 |
| fix | Mac | 8 issues (the step-21 ticket set) | stack (the I1 model) | 127 | 0.449 | 0.693 | 57 | 1,306 | 5,056 |
| fix | Mac | 8 issues (the step-21 ticket set) | TF-IDF + LR | 127 | 0.457 | 0.677 | 58 | 1,380 | 5,056 |
| fix | Mac | 8 issues (the step-21 ticket set) | MiniLM + LR | 127 | 0.417 | 0.669 | 53 | 1,389 | 5,056 |
| fix | Mac | 8 issues (the step-21 ticket set) | step-21 learned ranker | 127 | 0.252 | 0.378 | 32 | 181 | 5,056 |
| fix | Mac | all P tickets | stack (the I1 model) | 3358 | 0.584 | 0.839 | 1960 | 12,640 | 44,116 |
| fix | Mac | all P tickets | TF-IDF + LR | 3358 | 0.585 | 0.837 | 1964 | 14,066 | 44,116 |
| fix | Mac | all P tickets | MiniLM + LR | 3358 | 0.529 | 0.798 | 1778 | 12,685 | 44,116 |
| fix | Windows and others | 8 issues (the step-21 ticket set) | stack (the I1 model) | 843 | 0.624 | 0.839 | 526 | 15,308 | 30,952 |
| fix | Windows and others | 8 issues (the step-21 ticket set) | TF-IDF + LR | 843 | 0.617 | 0.830 | 520 | 14,468 | 30,952 |
| fix | Windows and others | 8 issues (the step-21 ticket set) | MiniLM + LR | 843 | 0.590 | 0.798 | 497 | 15,887 | 30,952 |
| fix | Windows and others | 8 issues (the step-21 ticket set) | step-21 learned ranker | 843 | 0.359 | 0.565 | 303 | 8,374 | 30,952 |
| fix | Windows and others | all P tickets | stack (the I1 model) | 8314 | 0.608 | 0.845 | 5052 | 231,683 | 399,182 |
| fix | Windows and others | all P tickets | TF-IDF + LR | 8314 | 0.602 | 0.840 | 5003 | 226,411 | 399,182 |
| fix | Windows and others | all P tickets | MiniLM + LR | 8314 | 0.578 | 0.818 | 4806 | 230,952 | 399,182 |

### Scope audit
| order | filter | where_in_code | added_when | status | validation_tickets_removed | validation_hours_removed | tickets_left | hours_left | note |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ticket not tied to a PC (links: full name, short name, serial, name in the text) | src/ew/issue_b/population.py (tied = t['pc'].notna(), link rules of the store: data/store/tickets_refresh_vpn1/ticket_links.parquet) | ISSUE_B.md (28 Oct 2026); rules from the ticket store build (AG-era) | inherited, not decided | 49277 | 3,433,281.4 | 1868 | 134,806.9 | includes tickets that are not about a PC at all; the caller's PC (LINK_V2) was measured and not adopted |
| 2 | conflicting links (two link rules point at different PCs) | src/ew/issue_b/population.py:36-59 (_conflicts_of_week), :96 (noconf) | ISSUE_B.md (28 Oct 2026) | inherited, not decided | 32 | 1,548.3 | 1836 | 133,258.7 |  |
| 3 | the PC has no Orion reading on a day before the ticket opened (population P) | src/ew/issue_b/population.py:70-98 (first_reading_day, ok = noconf & first < opened) | ISSUE_B.md (28 Oct 2026); refreshed 28 Oct (issue_b_refresh) | inherited, not decided | 38 | 1,885.0 | 1798 | 131,373.7 |  |
| 4 | registry: ambiguous name (case variants with disjoint serials) | src/ew/data/build_store.py:215-222 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1798 | 131,373.7 |  |
| 4 | registry: virtual machine (active) | src/ew/data/build_store.py:215-222 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided (PLAN.md: 'VMs stay out') | 58 | 4,654.6 | 1740 | 126,719.1 |  |
| 4 | registry: virtual machine (retired) | src/ew/data/build_store.py:244-251 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1740 | 126,719.1 |  |
| 4 | registry: Mac, active (operating system or maker names Apple/Mac) | src/ew/data/build_store.py:215-222; frame population src/ew/frame_v3b/rows.py:28-30 (in_population) | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided (PLAN.md 4.6: 'Macs get their own run', DECISIONS.md decision 6 'recommended answer used'; that run never ran at scale) | 301 | 12,871.0 | 1439 | 113,848.2 |  |
| 4 | registry: Mac, retired | src/ew/data/build_store.py:244-251 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 9 | 74.8 | 1430 | 113,773.4 |  |
| 4 | registry: not Windows (and not a Mac) | src/ew/data/build_store.py:215-222 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 4 | 170.0 | 1426 | 113,603.4 |  |
| 4 | registry: chassis type not among the store PCs | src/ew/data/build_store.py:215-222; list in configs/data.yaml | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 1 | 59.7 | 1425 | 113,543.7 |  |
| 4 | registry: other (retired) | src/ew/data/build_store.py:244-251 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1425 | 113,543.7 |  |
| 4 | registry: no profile (seen only before 1 Feb or only in history pulls) | src/ew/data/build_store.py:244-251 | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1425 | 113,543.7 |  |
| 4 | registry: PC not in the registry | ew.core (store) | registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6 | inherited, not decided | 0 | 0.0 | 1425 | 113,543.7 |  |
| 5 | fewer than 7 days with readings in the 43-day window (Windows PCs; 1 to 6 days, and none) | src/ew/frame_v3b/rows.py:59 (HAVING count(*) >= min_days); configs/contests/frame_v3b.yaml:29 | PLAN.md (planned 7 days, retested in Tier 2); ISSUE_B.md 28 Oct 2026 | inherited, not decided | 66 | 5,362.4 | 1359 | 108,181.3 | 42 tickets on PCs with 1 to 6 days, 24 with none |
| 6 | the issue is already open on the PC at the alert Saturday (never offered, so it cannot be named) | src/ew/frame_v3b/static.py:214 (open_matrix), scoring.py:93 (mask_open) | ISSUE_B_MEASURE_V3.md (28 Oct 2026, FOLLOW-UP) | inherited, not decided | 8 | 611.4 | 1351 | 107,569.8 | a removed ticket stays in the count of scorable tickets; it cannot be a hit |
| 7 | a PC with only a ticket of the 7 left-out device issues in the label window is dropped (neither case nor healthy) | src/ew/frame_v3b/rows.py:40-90 (any_excluded), src/ew/frame_v3b/run.py:86 | DECISIONS.md 28A (28 Oct 2026): the 7 hardware issues are excluded | owner decision (28A) | 0 | 0.0 | 1351 | 107,569.8 | removes 1,903 Windows PC-Saturdays of W32-W36, no 8-issue ticket |
| 8 | the 8 predicted issues only (tickets that fit none of the 8 are not labels) | configs/contests/frame_v3b.yaml:18 (target_issues) | DECISIONS.md 28A (28 Oct 2026) | owner decision (28A) | 0 | 0.0 | 1351 | 107,569.8 | the funnel above is already limited to the 8 issues; tickets of the other issues are not counted |
| 9 | label window [S, S+7) and Saturday alert day; blocks train W22-W31, validation W32-W36 | configs/contests/frame_v3b.yaml:28; frame_v3b/rows.py | DECISIONS.md 28B, 28C (28 Oct 2026); 7-day window since ISSUE_B2 (29 Oct) | owner decision (28B, 28C) | 0 | 0.0 | 1351 | 107,569.8 | a ticket belongs to the Saturday window it opens in |
| 10 | readings after 6 Sep 2026 (W36) are never read; tickets opened from 12 Sep are test | src/ew/frame_v3b/settings.py:LAST_READ_DAY | project rule (test W37-W41 and live W42-W43 never read) | owner decision (project rule) | 0 | 0.0 | 1351 | 107,569.8 |  |
| 11 | bulk-closed Freezing tickets (15, one assignment group) | configs/contests/frame_v3b.yaml:21; frame_v3b/tickets.py:bulk_closed | ISSUE_B_MEASURE_V3.md / ISSUE_B2 (28-29 Oct) | inherited, not decided | 0 | 0.0 | 1351 | 107,569.8 | not removed in the main measure; reported as a second scope |
| 12 | healthy rows are a sample (20 per case in training, 50 in validation); weights restore the fleet | src/ew/frame_v3b/rows.py:sample_rows; configs/contests/frame_v3b.yaml:34 | ISSUE_B_SPLIT.md (28 Oct 2026) | inherited, not decided | 0 | 0.0 | 1351 | 107,569.8 | removes healthy PC-Saturdays, no ticket |
| 13 | input columns dropped by the input rules (constant, over 90% empty, missing in a week, exact copy) | src/ew/frame_v3b/build.py:input_rules | ISSUE_B.md / FRAME_V3.md (28-29 Oct) | inherited, not decided | 0 | 0.0 | 1351 | 107,569.8 | removes inputs, no ticket or PC |
