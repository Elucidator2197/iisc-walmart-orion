#### Step 0(a): weekly A3r and A4 with the 25 Wi-Fi inputs and the wireless flag (Wi-Fi) against step 16 (step16): tickets named correctly (each ticket once, under its first issue)

| input set | issue | scorable | top-3 step16 | top-3 Wi-Fi | change | top-1 step16 | top-1 Wi-Fi | change  | top-3 hours step16 | top-3 hours Wi-Fi |
|---|---|---|---|---|---|---|---|---|---|---|
| A3r | TOTAL | 1359 | 1162 | 1163 | +1 | 792 | 785 | -7 | 88,215 | 89,544 |
| A3r | Slow / unresponsive | 637 | 632 | 632 | +0 | 565 | 561 | -4 | 35,416 | 35,416 |
| A3r | Freezing / hanging | 101 | 74 | 75 | +1 | 42 | 41 | -1 | 26,495 | 27,696 |
| A3r | Crash / blue screen / restart | 75 | 35 | 37 | +2 | 1 | 0 | -1 | 9,364 | 9,554 |
| A3r | Boot / power | 77 | 17 | 15 | -2 | 2 | 2 | +0 | 1,680 | 1,398 |
| A3r | Disk space / storage | 166 | 137 | 137 | +0 | 126 | 125 | -1 | 6,616 | 6,616 |
| A3r | Driver reinstall | 225 | 214 | 215 | +1 | 51 | 51 | +0 | 4,354 | 4,666 |
| A3r | Wi-Fi | 57 | 41 | 40 | -1 | 3 | 3 | +0 | 4,071 | 3,978 |
| A3r | Battery / charger | 21 | 12 | 12 | +0 | 2 | 2 | +0 | 220 | 220 |
| A4 | TOTAL | 1359 | 1168 | 1165 | -3 | 781 | 779 | -2 | 87,718 | 87,762 |
| A4 | Slow / unresponsive | 637 | 632 | 632 | +0 | 557 | 557 | +0 | 35,416 | 35,416 |
| A4 | Freezing / hanging | 101 | 72 | 74 | +2 | 38 | 38 | +0 | 25,183 | 25,430 |
| A4 | Crash / blue screen / restart | 75 | 42 | 48 | +6 | 4 | 2 | -2 | 10,432 | 11,308 |
| A4 | Boot / power | 77 | 20 | 19 | -1 | 0 | 0 | +0 | 2,150 | 2,021 |
| A4 | Disk space / storage | 166 | 136 | 136 | +0 | 124 | 124 | +0 | 6,318 | 6,318 |
| A4 | Driver reinstall | 225 | 219 | 217 | -2 | 54 | 52 | -2 | 4,689 | 4,378 |
| A4 | Wi-Fi | 57 | 35 | 29 | -6 | 3 | 3 | +0 | 3,311 | 2,674 |
| A4 | Battery / charger | 21 | 12 | 10 | -2 | 1 | 3 | +2 | 220 | 218 |

Fleet flag, tickets caught / hours caught (the sampled validation frame of step 16):

| flag share | A3r step16 | A3r wifi | A4 step16 | A4 wifi |
|---|---|---|---|---|
| 0.1% | 61 / 606 h | 55 / 602 h | 52 / 216 h | 48 / 291 h |
| 0.5% | 174 / 1,997 h | 173 / 2,002 h | 181 / 2,672 h | 173 / 2,442 h |
| 1% | 235 / 4,267 h | 240 / 4,269 h | 257 / 5,455 h | 257 / 5,356 h |
| 2% | 282 / 6,802 h | 281 / 6,700 h | 337 / 10,998 h | 335 / 10,988 h |
| 5% | 391 / 11,110 h | 391 / 11,421 h | 427 / 16,094 h | 431 / 15,786 h |

#### Step 0(b): mean predicted over observed, validation fleet (weights restore the whole-fleet rate)

| issue | A3r: all training weeks | A3r: last four weeks | A4: all training weeks | A4: last four weeks |
|---|---|---|---|---|
| Battery / charger | 1.72 | 1.34 | 1.58 | 1.38 |
| Boot / power | 1.36 | 1.62 | 1.34 | 1.57 |
| Crash / blue screen / restart | 1.52 | 1.46 | 1.53 | 1.48 |
| Disk space / storage | 1.43 | 1.28 | 1.42 | 1.30 |
| Driver reinstall | 1.80 | 2.00 | 1.80 | 4.13 |
| Freezing / hanging | 0.98 | 0.98 | 0.98 | 1.11 |
| Slow / unresponsive | 1.50 | 1.42 | 1.61 | 1.44 |
| Wi-Fi | 3.12 | 1.14 | 2.64 | 1.08 |

Mean |ln(predicted/observed)| over issues and the two input sets: all training weeks (W22-W31): 0.460; last four training weeks (W28-W31): 0.374. Chosen: last four training weeks (W28-W31).


10-bin reliability, A3r, calibration on all training weeks (W22-W31): predicted / observed in each decile of the predicted probability (bin 1 lowest). Predicted and observed rates per bin: step0_calibration_reliability.csv

| bin | Battery / charger | Boot / power | Crash / blue screen / restart | Disk space / storage | Driver reinstall | Freezing / hanging | Slow / unresponsive | Wi-Fi |
|---|---|---|---|---|---|---|---|---|
| 1 | n/a | 0.03 | 0.37 | 0.66 | n/a | n/a | 1.63 | n/a |
| 2 | n/a | n/a | n/a | n/a | n/a | n/a | 1.30 | 0.69 |
| 3 | n/a | n/a | n/a | 1.27 | n/a | 0.87 | 1.49 | n/a |
| 4 | n/a | n/a | 1.42 | 1.35 | 1.30 | 0.66 | 2.71 | 0.69 |
| 5 | n/a | 0.87 | 1.12 | 1.26 | 2.93 | 0.92 | 1.59 | 0.34 |
| 6 | 0.31 | 1.54 | 0.81 | 1.68 | 1.32 | 1.00 | 1.36 | n/a |
| 7 | 0.25 | 2.07 | 1.03 | 0.78 | 4.31 | 0.66 | 2.51 | 1.60 |
| 8 | n/a | 1.09 | 2.72 | 0.48 | 2.63 | 0.80 | 2.11 | 2.35 |
| 9 | 1.97 | 2.30 | 1.77 | 1.34 | 3.68 | 1.40 | 1.53 | 3.30 |
| 10 | 1.72 | 1.09 | 1.47 | 1.56 | 1.37 | 1.19 | 1.39 | 3.65 |

10-bin reliability, A3r, calibration on last four training weeks (W28-W31): predicted / observed in each decile of the predicted probability (bin 1 lowest). Predicted and observed rates per bin: step0_calibration_reliability.csv

| bin | Battery / charger | Boot / power | Crash / blue screen / restart | Disk space / storage | Driver reinstall | Freezing / hanging | Slow / unresponsive | Wi-Fi |
|---|---|---|---|---|---|---|---|---|
| 1 | n/a | 0.00 | 0.85 | 0.62 | n/a | n/a | 1.30 | n/a |
| 2 | n/a | n/a | n/a | n/a | n/a | n/a | 1.04 | 0.59 |
| 3 | n/a | n/a | n/a | 1.85 | n/a | 0.90 | 1.16 | n/a |
| 4 | n/a | n/a | 1.02 | 2.28 | n/a | 0.71 | 2.10 | 0.59 |
| 5 | n/a | 0.89 | 0.87 | 2.50 | 1.07 | 0.60 | 1.82 | 0.30 |
| 6 | 0.14 | 2.10 | 1.38 | 1.00 | 1.35 | 1.12 | 1.16 | n/a |
| 7 | 0.32 | 2.55 | 0.83 | 0.75 | 1.67 | 0.61 | 2.48 | 0.73 |
| 8 | 1.10 | 1.31 | 3.19 | 0.68 | 1.65 | 0.73 | 2.35 | 1.42 |
| 9 | 1.77 | 1.94 | 1.43 | 1.16 | 1.64 | 1.51 | 1.51 | 1.05 |
| 10 | 1.49 | 1.45 | 1.47 | 1.33 | 2.11 | 1.38 | 1.28 | 1.19 |

10-bin reliability, A4, calibration on all training weeks (W22-W31): predicted / observed in each decile of the predicted probability (bin 1 lowest). Predicted and observed rates per bin: step0_calibration_reliability.csv

| bin | Battery / charger | Boot / power | Crash / blue screen / restart | Disk space / storage | Driver reinstall | Freezing / hanging | Slow / unresponsive | Wi-Fi |
|---|---|---|---|---|---|---|---|---|
| 1 | n/a | n/a | 0.29 | 0.90 | n/a | n/a | 1.60 | n/a |
| 2 | n/a | 0.01 | n/a | n/a | n/a | n/a | 1.39 | 0.71 |
| 3 | n/a | n/a | n/a | 1.56 | n/a | 0.81 | 1.29 | 0.71 |
| 4 | n/a | 1.66 | 2.57 | 1.17 | 2.08 | 0.61 | 2.60 | n/a |
| 5 | n/a | n/a | 0.70 | 2.24 | 2.39 | 0.88 | 1.68 | n/a |
| 6 | n/a | 1.57 | 0.64 | 0.67 | 1.24 | 0.49 | 1.59 | 0.65 |
| 7 | 0.32 | 1.50 | 1.50 | 0.84 | 2.15 | 1.02 | 2.57 | 1.20 |
| 8 | 3.44 | 1.25 | 2.51 | 0.85 | 2.98 | 0.96 | 1.82 | 1.83 |
| 9 | 1.89 | 1.60 | 1.79 | 0.94 | 4.60 | 1.19 | 1.79 | 3.11 |
| 10 | 1.60 | 1.17 | 1.55 | 1.56 | 1.33 | 1.34 | 1.51 | 2.88 |

10-bin reliability, A4, calibration on last four training weeks (W28-W31): predicted / observed in each decile of the predicted probability (bin 1 lowest). Predicted and observed rates per bin: step0_calibration_reliability.csv

| bin | Battery / charger | Boot / power | Crash / blue screen / restart | Disk space / storage | Driver reinstall | Freezing / hanging | Slow / unresponsive | Wi-Fi |
|---|---|---|---|---|---|---|---|---|
| 1 | n/a | n/a | 0.70 | 0.62 | n/a | n/a | 4.22 | n/a |
| 2 | n/a | 0.00 | n/a | n/a | n/a | 2.78 | 0.77 | 0.65 |
| 3 | n/a | n/a | n/a | 4.01 | n/a | 1.55 | 1.23 | 0.65 |
| 4 | n/a | n/a | 0.98 | 1.17 | n/a | 0.49 | 1.85 | n/a |
| 5 | n/a | 1.41 | 0.80 | 1.56 | 0.50 | 0.59 | 1.60 | n/a |
| 6 | n/a | 2.90 | 0.69 | 0.94 | n/a | 0.53 | 1.50 | 0.74 |
| 7 | 0.22 | 1.69 | 1.27 | 1.56 | 1.46 | 0.79 | 2.08 | 0.32 |
| 8 | n/a | 1.32 | 2.05 | 0.57 | 1.29 | 0.92 | 1.84 | 1.06 |
| 9 | 3.06 | 1.56 | 1.78 | 1.31 | 2.03 | 1.55 | 1.79 | 1.16 |
| 10 | 1.42 | 1.57 | 1.49 | 1.36 | 4.76 | 1.82 | 1.29 | 1.07 |
