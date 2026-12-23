# V4 numbers (current values)

Generated 2026-10-12 20:30 from saved files only (no code, data, artifact or setting changed; no BigQuery). Every value names its source file and that file's modified time. Device and ticket identifiers are not shown (reports use hashed keys). NOT FOUND = not in any file read.

## 1. Training set
*Source: `artifacts/training_set.parquet` (modified 2026-10-12T01:16:33)*

Rows per week x class (production target frame, feedback rows excluded; 13,653 rows in the file, 13,653 used):

| week | clean control | device health | other ticket | total |
|---|---|---|---|---|
| 2026-W35 | 2,063 | 93 | 1,020 | 3,176 |
| 2026-W36 | 3,838 | 129 | 1,973 | 5,940 |
| 2026-W37 | 2,961 | 131 | 1,445 | 4,537 |

coverage_days per class:

| class | rows | min | p10 | median | max |
|---|---|---|---|---|---|
| clean control | 8,862 | 3 | 28.0 | 28.0 | 28 |
| device health | 353 | 5 | 28.0 | 28.0 | 28 |
| other ticket | 4,438 | 3 | 24.0 | 28.0 | 28 |

## 2. Headline W37 (W35+W36 -> W37)
*Source: `outputs/thesis/results/rq1_core.json` (modified 2026-10-12T02:24:32); `outputs/thesis/results/capacity.csv` (modified 2026-10-12T01:30:32); `outputs/thesis/results/lead_time.csv` (modified 2026-10-12T01:34:23); `artifacts/model_card.json` (modified 2026-10-12T02:25:14)*

| metric | value (95% CI) |
|---|---|
| rows / positives / base rate | 4,537 / 131 / 0.0289 |
| ROC-AUC (bootstrap 95% CI) | 0.6834 (0.6382-0.7294) |
| ROC-AUC (DeLong 95% CI) | 0.6834 (0.6376-0.7291) |
| PR-AUC | 0.0669 (0.0520-0.1000) |
| fleet PR-AUC | 0.0015 (0.0011-0.0209) |
| fleet base rate | 0.00040 |
| P@10 (Wilson CI) | 0.200 (0.057-0.510), 2 TP, lift 6.93 |
| P@25 (Wilson CI) | 0.160 (0.064-0.347), 4 TP, lift 5.54 |
| P@50 (Wilson CI) | 0.100 (0.043-0.214), 5 TP, lift 3.46 |
| P@100 (Wilson CI) | 0.100 (0.055-0.174), 10 TP, lift 3.46 |
| calibration raw: Brier / ECE | 0.0612 / 0.1364 |
| calibration Platt: Brier / ECE | 0.0276 / 0.0077 |
| pooled out-of-sample ROC-AUC (rq1_core.json, bootstrap 1000) | 0.6935 (0.6673-0.7188) |

Pooled out-of-sample over all positives: cross-week scores for W35 (trained on W36) and W36 (trained on W35) from `oof_predictions.parquet` plus the W37 scores from `w37_predictions.parquet`, column `score` (as in `reports.rq1_core`). *Source: `artifacts/eval/oof_predictions.parquet` (modified 2026-10-12T01:17:50); `artifacts/eval/w37_predictions.parquet` (modified 2026-10-12T01:17:25)*

| pooled | value (95% CI) |
|---|---|
| rows / positives | 13,653 / 353 |
| pooled ROC-AUC (bootstrap 2000) | 0.6935 (0.6673-0.7180) |
| pooled PR-AUC (bootstrap 2000) | 0.0525 (0.0452-0.0665), base rate 0.0259 |

Budget tiers (product tiers = top N a day; model card):

| tier | alerts/day | sample precision | sample recall | fleet precision |
|---|---|---|---|---|
| High | 10 | 0.129 (0.057-0.200) | 0.069 | 0.0000 (0.0000-0.0350) |
| Elevated | 50 | 0.086 (0.060-0.109) | 0.229 | 0.0066 (0.0000-0.0196) |

Lead time (window ending N days before the ticket; 1 / 3 / 7 / 14 days):

| days ahead | test rows | positives | ROC-AUC | PR-AUC |
|---|---|---|---|---|
| 1 | 4,364 | 128 | 0.685 (0.640-0.731) | 0.069 (0.051-0.103) |
| 3 | 4,364 | 128 | 0.672 (0.625-0.718) | 0.056 (0.046-0.082) |
| 7 | 4,364 | 128 | 0.669 (0.620-0.716) | 0.069 (0.050-0.104) |
| 14 | 4,364 | 128 | 0.677 (0.630-0.726) | 0.068 (0.051-0.105) |

Baselines (W37, DeLong p vs the model):

| method | ROC-AUC | PR-AUC | P@25 | DeLong p |
|---|---|---|---|---|
| Hardware-model ticket rate | 0.698 (0.649-0.742) | 0.064 (0.052-0.084) | 0.12 | 0.4776 |
| Model (Random Forest) | 0.683 (0.638-0.729) | 0.067 (0.052-0.100) | 0.16 | - (reference) |
| Runner-up: Extra Trees | 0.651 (0.602-0.699) | 0.053 (0.043-0.075) | 0.08 | 0.0010 |
| Logistic regression, same 135 features | 0.650 (0.601-0.699) | 0.053 (0.043-0.073) | 0.04 | 0.1412 |
| Rule: low performance score (last day) | 0.586 (0.540-0.632) | 0.037 (0.032-0.048) | 0.00 | 0.0007 |
| Rule: app crashes (last day) | 0.506 (0.470-0.543) | 0.030 (0.028-0.042) | 0.08 | 0.0000 |
| Random | 0.486 (0.440-0.535) | 0.027 (0.024-0.031) | 0.00 | 0.0000 |
| Rule: disk used % (last day) | 0.468 (0.418-0.519) | 0.027 (0.024-0.034) | 0.04 | 0.0000 |

Significantly beaten: ['Runner-up: Extra Trees', 'Rule: low performance score (last day)', 'Rule: app crashes (last day)', 'Random', 'Rule: disk used % (last day)']. Not significantly different: ['Hardware-model ticket rate', 'Logistic regression, same 135 features'].

## 3. M1, M3, M8, D11 check, backtests (V7)

**Locked week** — *Source: `outputs/thesis/results/m1_beyond_device_type.md` (modified 2026-10-12T03:14:08)*

| score | ROC-AUC | PR-AUC | DeLong p vs full | PR-AUC: full minus this | within-model ROC-AUC |
|---|---|---|---|---|---|
| Full model (telemetry + profile) | 0.709 (0.664-0.754) | 0.077 (0.058-0.117) | - | - | 0.594 (0.540-0.651) |
| Telemetry only | 0.683 (0.638-0.729) | 0.067 (0.052-0.100) | 5e-06 | +0.010 (-0.000 to +0.024) | 0.584 (0.532-0.641) |
| Profile only | 0.695 (0.651-0.739) | 0.063 (0.050-0.084) | 0.502 | +0.014 (-0.008 to +0.048) | 0.506 (0.499-0.516) |
| Hardware-model ticket rate | 0.698 (0.649-0.742) | 0.064 (0.052-0.084) | 0.558 | +0.013 (-0.006 to +0.043) | 0.500 (0.500-0.500) |

**Pooled over the three** — *Source: `outputs/thesis/results/m1_beyond_device_type.md` (modified 2026-10-12T03:14:08)*

13,653 scored rows, 353 positives.

| score | ROC-AUC | PR-AUC | DeLong p vs full | PR-AUC: full minus this | within-model ROC-AUC |
|---|---|---|---|---|---|
| Full model (telemetry + profile) | 0.709 (0.683-0.732) | 0.058 (0.050-0.074) | - | - | 0.574 (0.537-0.613) |
| Telemetry only | 0.693 (0.668-0.717) | 0.052 (0.045-0.067) | 1.64e-07 | +0.006 (+0.001 to +0.011) | 0.577 (0.540-0.614) |
| Profile only | 0.682 (0.653-0.711) | 0.054 (0.047-0.063) | 0.0551 | +0.004 (-0.006 to +0.019) | 0.503 (0.497-0.510) |
| Hardware-model ticket rate | 0.684 (0.654-0.712) | 0.052 (0.046-0.060) | 0.0508 | +0.006 (-0.004 to +0.021) | 0.500 (0.500-0.500) |
**Device health vs other-ticket devices** — *Source: `outputs/thesis/results/m3_linkability.md` (modified 2026-10-12T03:15:47)*

| score | ROC-AUC 2026-W35+2026-W36 -> 2026-W37 | ROC-AUC pooled |
|---|---|---|
| Full model | 0.577 (0.525-0.627) | 0.574 (0.546-0.606) |
| Telemetry only | 0.570 (0.517-0.623) | 0.569 (0.540-0.599) |
| Profile only | 0.562 (0.507-0.617) | 0.548 (0.517-0.581) |
| Hardware-model ticket rate | 0.583 (0.531-0.637) | 0.568 (0.535-0.600) |
| Full model trained on linked devices only | 0.584 (0.528-0.635) | 0.611 (0.582-0.643) |

**Other-ticket devices vs clean controls** — *Source: `outputs/thesis/results/m3_linkability.md` (modified 2026-10-12T03:15:47)*

| score | ROC-AUC 2026-W35+2026-W36 -> 2026-W37 | ROC-AUC pooled |
|---|---|---|
| Full model | 0.744 (0.728-0.759) | 0.722 (0.712-0.731) |
| Telemetry only | 0.714 (0.697-0.729) | 0.699 (0.689-0.709) |
| Profile only | 0.719 (0.703-0.737) | 0.718 (0.708-0.727) |
| Hardware-model ticket rate | 0.762 (0.747-0.776) | 0.735 (0.725-0.744) |
**Readings by group** — *Source: `outputs/thesis/results/m8_error_analysis.md` (modified 2026-10-12T03:16:23)*

| reading | True alert | False alarm | Miss | Healthy, low score | p False alarm vs true alert | p Miss vs true alert |
|---|---:|---:|---:|---:|---:|---:|
| Disk used % (last) | 34.5 | 36 | 34.5 | 34 | 0.512 | 0.561 |
| Disk free GB (last) | 294 | 306 | 288 | 159 | 0.348 | 0.595 |
| Performance score (mean) | 86.3 | 89.1 | 93.8 | 94.6 | 0.0117 | 0.000102 |
| Memory use % (mean) | 68 | 64.6 | 55.5 | 58.8 | 0.0304 | 0.00122 |
| CPU use % (mean) | 22.9 | 23 | 5.11 | 6.14 | 0.942 | 5.15e-10 |
| App crashes / day (mean) | 0.429 | 0.375 | 1.13 | 0.964 | 0.627 | 0.253 |
| Perf events / day (mean) | 14.6 | 9.61 | 7.23 | 4.37 | 0.000184 | 0.178 |
| Uptime days (last) | 2 | 1 | 2.5 | 4 | 0.442 | 0.576 |
| Telemetry days in window | 28 | 28 | 28 | 28 | 0.159 | 0.617 |
| Hardware-model ticket rate | 0.0504 | 0.0344 | 0.0103 | 0.00993 | 0.139 | 4.5e-07 |
**All folds** — *Source: `outputs/thesis/results/d10_d11_negatives.md` (modified 2026-10-12T06:17:03)*

| fold | test_week | setting | train_rows | train_pos | E1_auc_vs_controls | E2_auc_vs_other_tickets | E3_auc_vs_all | E3_fleet_pr_auc | E3_top50_fleet_precision |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-W35 -> 2026-W36 | 2026-W36 | current (VMs in, controls only) | 1315 | 86 | 0.754 | 0.567 | 0.690 | 0.001 | 0.000 |
| 2026-W35 -> 2026-W36 | 2026-W36 | D10 VMs out | 1322 | 86 | 0.759 | 0.584 | 0.700 | 0.001 | 0.000 |
| 2026-W35 -> 2026-W36 | 2026-W36 | D11 other-ticket negatives | 2523 | 93 | 0.731 | 0.582 | 0.680 | 0.001 | 0.000 |
| 2026-W35 -> 2026-W36 | 2026-W36 | D10 + D11 | 3176 | 93 | 0.747 | 0.595 | 0.695 | 0.001 | 0.000 |
| 2026-W36 -> 2026-W35 | 2026-W35 | current (VMs in, controls only) | 3423 | 124 | 0.762 | 0.580 | 0.702 | 0.001 | 0.000 |
| 2026-W36 -> 2026-W35 | 2026-W35 | D10 VMs out | 3125 | 119 | 0.764 | 0.586 | 0.705 | 0.001 | 0.000 |
| 2026-W36 -> 2026-W35 | 2026-W35 | D11 other-ticket negatives | 5458 | 134 | 0.752 | 0.606 | 0.704 | 0.001 | 0.000 |
| 2026-W36 -> 2026-W35 | 2026-W35 | D10 + D11 | 5940 | 129 | 0.759 | 0.610 | 0.710 | 0.001 | 0.000 |
| 2026-W35+2026-W36 -> 2026-W37 | 2026-W37 | current (VMs in, controls only) | 4604 | 210 | 0.759 | 0.575 | 0.698 | 0.005 | 0.004 |
| 2026-W35+2026-W36 -> 2026-W37 | 2026-W37 | D10 VMs out | 4220 | 205 | 0.758 | 0.572 | 0.697 | 0.005 | 0.004 |
| 2026-W35+2026-W36 -> 2026-W37 | 2026-W37 | D11 other-ticket negatives | 7737 | 227 | 0.731 | 0.580 | 0.681 | 0.001 | 0.006 |
| 2026-W35+2026-W36 -> 2026-W37 | 2026-W37 | D10 + D11 | 9116 | 222 | 0.736 | 0.575 | 0.683 | 0.002 | 0.006 |

**Gain vs current** — *Source: `outputs/thesis/results/d10_d11_negatives.md` (modified 2026-10-12T06:17:03)*

- **D10 VMs out**: E1_auc_vs_controls +0.004 (both folds); E2_auc_vs_other_tickets +0.012 (both folds); E3_auc_vs_all +0.006 (both folds); E3_fleet_pr_auc +0.000 (both folds); E3_top50_fleet_precision +0.000
- **D11 other-ticket negatives**: E1_auc_vs_controls -0.016; E2_auc_vs_other_tickets +0.021 (both folds); E3_auc_vs_all -0.004; E3_fleet_pr_auc -0.000; E3_top50_fleet_precision +0.000
- **D10 + D11**: E1_auc_vs_controls -0.005; E2_auc_vs_other_tickets +0.029 (both folds); E3_auc_vs_all +0.006 (both folds); E3_fleet_pr_auc -0.000; E3_top50_fleet_precision +0.000
**D11 check** — *Source: `outputs/thesis/results/m5_frozen_new_weeks.md` (modified 2026-10-12T11:14:38)*

The frozen model differs from the current one in more than D11 (pre-S0 data, 7-day minimum coverage, VMs in), so this isolates D11: current data and settings, labels <= 13 Sep, trained twice (scores averaged over 3 seeds), scored on the same new-week devices. The p column compares with the first row of each contrast.

| contrast | score | positives | negatives | ROC-AUC | PR-AUC | DeLong p vs frozen |
|---|---|---:|---:|---|---|---|
| vs clean controls | Clean controls only | 433 | 8403 | 0.783 (0.762-0.803) | 0.152 (base 0.049) | - |
| vs clean controls | D11: + other-ticket devices | 433 | 8403 | 0.770 (0.748-0.791) | 0.143 (base 0.049) | 5.4e-07 |
| vs other tickets | Clean controls only | 433 | 6595 | 0.571 (0.543-0.598) | 0.078 (base 0.062) | - |
| vs other tickets | D11: + other-ticket devices | 433 | 6595 | 0.586 (0.558-0.613) | 0.081 (base 0.062) | 2.43e-05 |
| vs everyone | Clean controls only | 433 | 14998 | 0.690 (0.667-0.712) | 0.055 (base 0.028) | - |
| vs everyone | D11: + other-ticket devices | 433 | 14998 | 0.689 (0.666-0.712) | 0.054 (base 0.028) | 0.897 |
**Populations** — *Source: `outputs/thesis/results/backtest.md` (modified 2026-10-12T02:19:42)*

| backtest | as_of | horizon | train rows | train positives | ticket devices scored | controls scored | trained devices excluded | older-ticket devices excluded | 1 control = |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 30 Aug +7d | 2026-08-30 | 7 | 3176 | 93 | 10186 | 6678 | 3167 | 0 | 49 fleet devices |
| A: 06 Sep +7d | 2026-09-06 | 7 | 9116 | 222 | 8202 | 2975 | 9055 | 0 | 109 fleet devices |
| B: 30 Aug +14d | 2026-08-30 | 14 | 3176 | 93 | 10186 | 6678 | 3167 | 0 | 49 fleet devices |

**Ranking** — *Source: `outputs/thesis/results/backtest.md` (modified 2026-10-12T02:19:42)*

| backtest | group | scale | devices | positives | base rate | ROC-AUC | PR-AUC | x random |
|---|---|---|---:|---:|---|---|---|---|
| 30 Aug +7d | new | sample | 16809 | 125 | 0.00744 | 0.641 (0.598-0.683) | 0.0105 (0.0093-0.0127) | 1.4 |
| 30 Aug +7d | new | fleet | 334803 | 125 | 0.00037 | 0.736 (0.695-0.775) | 0.0008 (0.0007-0.0010) | 2.2 |
| 30 Aug +7d | known | sample | 55 | 5 | 0.09091 | 0.704 | 0.3461 | 3.8 |
| 30 Aug +7d | known | fleet | 55 | 5 | 0.09091 | 0.704 | 0.3461 | 3.8 |
| A: 06 Sep +7d | new | sample | 11039 | 121 | 0.01096 | 0.631 (0.580-0.683) | 0.0231 (0.0169-0.0423) | 2.1 |
| A: 06 Sep +7d | new | fleet | 333109 | 121 | 0.00036 | 0.740 (0.693-0.785) | 0.0034 (0.0010-0.0185) | 9.4 |
| A: 06 Sep +7d | known | sample | 138 | 10 | 0.07246 | 0.579 | 0.0971 | 1.3 |
| A: 06 Sep +7d | known | fleet | 138 | 10 | 0.07246 | 0.579 | 0.0971 | 1.3 |
| B: 30 Aug +14d | new | sample | 16809 | 252 | 0.01499 | 0.641 (0.611-0.672) | 0.0251 (0.0213-0.0351) | 1.7 |
| B: 30 Aug +14d | new | fleet | 334803 | 252 | 0.00075 | 0.731 (0.702-0.760) | 0.0028 (0.0017-0.0102) | 3.8 |
| B: 30 Aug +14d | known | sample | 55 | 8 | 0.14545 | 0.473 | 0.2705 | 1.9 |
| B: 30 Aug +14d | known | fleet | 55 | 8 | 0.14545 | 0.473 | 0.2705 | 1.9 |

**Against baselines** — *Source: `outputs/thesis/results/backtest.md` (modified 2026-10-12T02:19:42)*

| backtest | scale | model_roc | model_pr | Hardware-model ticket rate roc | Hardware-model ticket rate pr | Logistic regression roc | Logistic regression pr | Rule: disk used % roc | Rule: disk used % pr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 Aug +7d | sample | 0.6413 | 0.0105 | 0.6366 | 0.0123 | 0.5477 | 0.0095 | 0.5330 | 0.0111 |
| 30 Aug +7d | fleet | 0.7364 | 0.0008 | 0.7218 | 0.0011 | 0.5873 | 0.0006 | 0.4507 | 0.0005 |
| A: 06 Sep +7d | sample | 0.6315 | 0.0231 | 0.6366 | 0.0190 | 0.5964 | 0.0175 | 0.5255 | 0.0120 |
| A: 06 Sep +7d | fleet | 0.7396 | 0.0034 | 0.7612 | 0.0013 | 0.6712 | 0.0008 | 0.4202 | 0.0003 |
| B: 30 Aug +14d | sample | 0.6410 | 0.0251 | 0.6348 | 0.0252 | 0.5606 | 0.0192 | 0.5153 | 0.0174 |
| B: 30 Aug +14d | fleet | 0.7307 | 0.0028 | 0.7170 | 0.0023 | 0.6002 | 0.0012 | 0.4293 | 0.0007 |

## 4. M5, F6, B8 (W38-W41)

**Label rule on W38-W41:** tickets are labelled by the current `orion_ew/labels.py` (v4, V1 option A: keyword ties are not device health), applied to every ticket in `artifacts/incidents.parquet` (modified 2026-10-12T01:16:22). The frozen model was trained on the pre-v4 label rule. *Source: `orion_ew/labels.py` (modified 2026-10-12T10:57:07)*

**All devices** — *Source: `outputs/thesis/results/m5_frozen_new_weeks.md` (modified 2026-10-12T11:14:38)*

| contrast | score | positives | negatives | ROC-AUC | PR-AUC | DeLong p vs frozen |
|---|---|---:|---:|---|---|---|
| vs clean controls | Frozen model (13 Sep, before S0) | 433 | 8403 | 0.618 (0.596-0.641) | 0.074 (base 0.049) | - |
| vs clean controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 433 | 8403 | 0.769 (0.747-0.790) | 0.144 (base 0.049) | 3.55e-17 |
| vs clean controls | Hardware-model ticket rate | 433 | 8403 | 0.804 (0.784-0.823) | 0.158 (base 0.049) | 4.27e-32 |
| vs clean controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 433 | 8403 | 0.592 (0.570-0.613) | 0.060 (base 0.049) | 0.0155 |
| vs other tickets | Frozen model (13 Sep, before S0) | 433 | 6595 | 0.488 (0.461-0.517) | 0.059 (base 0.062) | - |
| vs other tickets | Current model (D10 + D11, retuned, labels <= 13 Sep) | 433 | 6595 | 0.586 (0.557-0.613) | 0.082 (base 0.062) | 1.55e-05 |
| vs other tickets | Hardware-model ticket rate | 433 | 6595 | 0.589 (0.559-0.615) | 0.084 (base 0.062) | 7.89e-07 |
| vs other tickets | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 433 | 6595 | 0.467 (0.438-0.496) | 0.057 (base 0.062) | 0.119 |
| vs everyone | Frozen model (13 Sep, before S0) | 433 | 14998 | 0.561 (0.537-0.586) | 0.033 (base 0.028) | - |
| vs everyone | Current model (D10 + D11, retuned, labels <= 13 Sep) | 433 | 14998 | 0.688 (0.665-0.711) | 0.055 (base 0.028) | 6.7e-11 |
| vs everyone | Hardware-model ticket rate | 433 | 14998 | 0.709 (0.686-0.731) | 0.058 (base 0.028) | 7.86e-18 |
| vs everyone | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 433 | 14998 | 0.537 (0.512-0.563) | 0.030 (base 0.028) | 0.0413 |

**Devices the frozen model never saw** — *Source: `outputs/thesis/results/m5_frozen_new_weeks.md` (modified 2026-10-12T11:14:38)*

| contrast | score | positives | negatives | ROC-AUC | PR-AUC | DeLong p vs frozen |
|---|---|---:|---:|---|---|---|
| vs clean controls | Frozen model (13 Sep, before S0) | 415 | 230 | 0.538 (0.490-0.586) | 0.664 (base 0.643) | - |
| vs clean controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 415 | 230 | 0.792 (0.756-0.826) | 0.877 (base 0.643) | 1.38e-15 |
| vs clean controls | Hardware-model ticket rate | 415 | 230 | 0.744 (0.702-0.783) | 0.814 (base 0.643) | 5.31e-11 |
| vs clean controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 415 | 230 | 0.633 (0.588-0.678) | 0.719 (base 0.643) | 3.56e-05 |
| vs other tickets | Frozen model (13 Sep, before S0) | 415 | 6217 | 0.488 (0.460-0.518) | 0.060 (base 0.063) | - |
| vs other tickets | Current model (D10 + D11, retuned, labels <= 13 Sep) | 415 | 6217 | 0.586 (0.557-0.613) | 0.084 (base 0.063) | 2.29e-05 |
| vs other tickets | Hardware-model ticket rate | 415 | 6217 | 0.586 (0.558-0.615) | 0.083 (base 0.063) | 2.83e-06 |
| vs other tickets | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 415 | 6217 | 0.468 (0.439-0.496) | 0.058 (base 0.063) | 0.138 |
| vs everyone | Frozen model (13 Sep, before S0) | 415 | 6447 | 0.490 (0.462-0.517) | 0.058 (base 0.060) | - |
| vs everyone | Current model (D10 + D11, retuned, labels <= 13 Sep) | 415 | 6447 | 0.593 (0.564-0.620) | 0.083 (base 0.060) | 6.65e-06 |
| vs everyone | Hardware-model ticket rate | 415 | 6447 | 0.591 (0.564-0.618) | 0.082 (base 0.060) | 9.38e-07 |
| vs everyone | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 415 | 6447 | 0.474 (0.443-0.503) | 0.056 (base 0.060) | 0.232 |

**All positives** — *Source: `outputs/thesis/results/m5_frozen_new_weeks.md` (modified 2026-10-12T11:14:38)*

| contrast | score | positives | negatives | ROC-AUC | PR-AUC | DeLong p vs frozen |
|---|---|---:|---:|---|---|---|
| vs fresh controls | Frozen model (13 Sep, before S0) | 433 | 9046 | 0.607 (0.584-0.630) | 0.073 (base 0.046) | - |
| vs fresh controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 433 | 9046 | 0.771 (0.749-0.791) | 0.134 (base 0.046) | 5.98e-20 |
| vs fresh controls | Hardware-model ticket rate | 433 | 9046 | 0.806 (0.787-0.825) | 0.149 (base 0.046) | 8.74e-36 |
| vs fresh controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 433 | 9046 | 0.592 (0.569-0.613) | 0.059 (base 0.046) | 0.176 |
| vs other tickets + fresh controls | Frozen model (13 Sep, before S0) | 433 | 15641 | 0.557 (0.533-0.582) | 0.031 (base 0.027) | - |
| vs other tickets + fresh controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 433 | 15641 | 0.693 (0.669-0.716) | 0.054 (base 0.027) | 2.82e-12 |
| vs other tickets + fresh controls | Hardware-model ticket rate | 433 | 15641 | 0.714 (0.692-0.736) | 0.056 (base 0.027) | 7.88e-20 |
| vs other tickets + fresh controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 433 | 15641 | 0.539 (0.515-0.564) | 0.029 (base 0.027) | 0.137 |

**Device-disjoint: devices neither model trained on** — *Source: `outputs/thesis/results/m5_frozen_new_weeks.md` (modified 2026-10-12T11:14:38)*

| contrast | score | positives | negatives | ROC-AUC | PR-AUC | DeLong p vs frozen |
|---|---|---:|---:|---|---|---|
| vs fresh controls | Frozen model (13 Sep, before S0) | 397 | 9046 | 0.604 (0.579-0.629) | 0.067 (base 0.042) | - |
| vs fresh controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 397 | 9046 | 0.769 (0.747-0.791) | 0.125 (base 0.042) | 4.98e-19 |
| vs fresh controls | Hardware-model ticket rate | 397 | 9046 | 0.803 (0.782-0.823) | 0.135 (base 0.042) | 2.28e-32 |
| vs fresh controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 397 | 9046 | 0.590 (0.566-0.612) | 0.052 (base 0.042) | 0.213 |
| vs other tickets + fresh controls | Frozen model (13 Sep, before S0) | 397 | 15008 | 0.557 (0.532-0.583) | 0.030 (base 0.026) | - |
| vs other tickets + fresh controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 397 | 15008 | 0.699 (0.674-0.722) | 0.054 (base 0.026) | 1.58e-12 |
| vs other tickets + fresh controls | Hardware-model ticket rate | 397 | 15008 | 0.718 (0.695-0.742) | 0.054 (base 0.026) | 5.28e-19 |
| vs other tickets + fresh controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 397 | 15008 | 0.540 (0.516-0.565) | 0.027 (base 0.026) | 0.159 |
**W38-W41** — *Source: `outputs/thesis/results/fleet_new_weeks.md` (modified 2026-10-12T11:16:57)*

*M5 cohort, 14 Sep - 10 Oct (27 days; W41 partial): 433 device-health, 6,595 other-ticket, 8,403 clean controls, each device once. Fleet weighting as in the W37 reports: each clean control stands for 37 eligible no-ticket fleet devices; device-health and other-ticket devices count once (all are included). 'N alerts a day' = the top N x 27 fleet devices by score over the period. 95% CIs: stratified bootstrap (2000). Frozen model = primary, clean out-of-time test; current model = secondary, post-hoc (F3); hardware-model ticket rate = baseline (fitted on the current training set).*

**Fleet-size assumption.** The fleet size is the existing count of distinct Orion devices for 27 Jul - 13 Sep (367,084; `config.FLEET_ORION_DEVICES`), minus the 2,781 ticket devices of that count = 364,303 no-ticket devices; eligible share 86.2% of the 9,748 clean controls (VMs and devices with < 3 days of telemetry are ineligible) -> 314,038 eligible fleet devices. A W38-W41 count (`scripts/fleet_count.sql` with 14 Sep - 10 Oct) was dry-run only: 4.13 GB, about $0.026 at list price; not run pending approval. If the fleet grew or shrank, every fleet precision scales roughly with 1 / fleet size.

Fleet base rate (share of fleet devices with a new device-health ticket in the period): 0.00135.

**All positives and other-ticket devices** — *Source: `outputs/thesis/results/fleet_new_weeks.md` (modified 2026-10-12T11:16:57)*

| score | role | fleet PR-AUC | fleet PR-AUC / base rate | fleet precision @ 10/day | fleet recall @ 10/day | fleet precision @ 50/day | fleet recall @ 50/day |
|---|---|---|---|---|---|---|---|
| Frozen model (13 Sep, before S0) | primary (clean test) | 0.0023 (0.0019-0.0036) | 1.7x | 0.011 (0.000-0.033) | 0.007 | 0.010 (0.004-0.015) | 0.030 |
| Current model (D10 + D11, retuned, labels <= 13 Sep) | secondary (post-hoc) | 0.0055 (0.0038-0.0115) | 4.0x | 0.015 (0.000-0.029) | 0.009 | 0.009 (0.004-0.015) | 0.028 |
| Hardware-model ticket rate | baseline | 0.0050 (0.0043-0.0058) | 3.6x | 0.007 (0.000-0.018) | 0.005 | 0.006 (0.002-0.011) | 0.018 |
| Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | baseline | 0.0018 (0.0016-0.0022) | 1.3x | 0.004 (0.000-0.021) | 0.002 | 0.005 (0.001-0.009) | 0.016 |

**Only devices neither model trained on** — *Source: `outputs/thesis/results/fleet_new_weeks.md` (modified 2026-10-12T11:16:57)*

| score | role | fleet PR-AUC | fleet PR-AUC / base rate | fleet precision @ 10/day | fleet recall @ 10/day | fleet precision @ 50/day | fleet recall @ 50/day |
|---|---|---|---|---|---|---|---|
| Frozen model (13 Sep, before S0) | primary (clean test) | 0.0021 (0.0017-0.0035) | 1.7x | 0.010 (0.000-0.036) | 0.008 | 0.008 (0.004-0.013) | 0.028 |
| Current model (D10 + D11, retuned, labels <= 13 Sep) | secondary (post-hoc) | 0.0053 (0.0036-0.0120) | 4.2x | 0.013 (0.000-0.030) | 0.010 | 0.009 (0.004-0.014) | 0.030 |
| Hardware-model ticket rate | baseline | 0.0044 (0.0039-0.0052) | 3.5x | 0.007 (0.000-0.017) | 0.005 | 0.005 (0.001-0.010) | 0.018 |
| Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | baseline | 0.0016 (0.0014-0.0019) | 1.2x | 0.007 (0.000-0.019) | 0.005 | 0.003 (0.001-0.007) | 0.010 |
**Time to a useful signal** — *Source: `outputs/thesis/results/outcomes.md` (modified 2026-10-12T11:19:14)*

| look-back | tickets from | budget | score | tickets | alerted before the ticket | alerted >= 3 days before | median lead, days (95% CI) | lead IQR, days | distinct devices alerted | alerts followed by a device-health ticket within 14 days | alerts followed by a device-health ticket within 7 days |
|---|---|---|---|---:|---|---|---|---|---:|---|---|
| 14 days | 28 Sep | High (top 10 / day) | Frozen model (13 Sep) | 227 | 0.000 (0.000-0.017) | 0.000 (0.000-0.017) | - | - | 68 | 0.000 (0.000-0.015) |  |
| 14 days | 28 Sep | High (top 10 / day) | Hardware-model rate, frozen-time (baseline) | 227 | 0.009 (0.002-0.032) | 0.004 (0.001-0.025) | 6 (1-12) | 4-9 | 174 | 0.012 (0.004-0.033) |  |
| 14 days | 28 Sep | High (top 10 / day) | Random daily ranking (baseline) | 227 | 0.004 (0.001-0.025) | 0.004 (0.001-0.025) | 6 (6-6) | 6-6 | 260 | 0.012 (0.004-0.033) |  |
| 14 days | 28 Sep | Elevated (top 50 / day) | Frozen model (13 Sep) | 227 | 0.004 (0.001-0.025) | 0.004 (0.001-0.025) | 7 (7-7) | 7-7 | 182 | 0.002 (0.000-0.006) |  |
| 14 days | 28 Sep | Elevated (top 50 / day) | Hardware-model rate, frozen-time (baseline) | 227 | 0.009 (0.002-0.032) | 0.009 (0.002-0.032) | 14 (14-14) | 14-14 | 306 | 0.011 (0.006-0.018) |  |
| 14 days | 28 Sep | Elevated (top 50 / day) | Random daily ranking (baseline) | 227 | 0.035 (0.018-0.068) | 0.031 (0.015-0.062) | 6 (3-11) | 4-9 | 1253 | 0.012 (0.008-0.020) |  |
| 7 days | 21 Sep | High (top 10 / day) | Frozen model (13 Sep) | 348 | 0.000 (0.000-0.011) | 0.000 (0.000-0.011) | - | - | 68 |  | 0.000 (0.000-0.015) |
| 7 days | 21 Sep | High (top 10 / day) | Hardware-model rate, frozen-time (baseline) | 348 | 0.003 (0.001-0.016) | 0.000 (0.000-0.011) | 1 (1-1) | 1-1 | 174 |  | 0.004 (0.001-0.021) |
| 7 days | 21 Sep | High (top 10 / day) | Random daily ranking (baseline) | 348 | 0.006 (0.002-0.021) | 0.006 (0.002-0.021) | 4 (3-6) | 4-5 | 260 |  | 0.008 (0.002-0.028) |
| 7 days | 21 Sep | Elevated (top 50 / day) | Frozen model (13 Sep) | 348 | 0.006 (0.002-0.021) | 0.006 (0.002-0.021) | 5 (3-7) | 4-6 | 182 |  | 0.002 (0.000-0.006) |
| 7 days | 21 Sep | Elevated (top 50 / day) | Hardware-model rate, frozen-time (baseline) | 348 | 0.006 (0.002-0.021) | 0.003 (0.001-0.016) | 4 (1-6) | 2-5 | 306 |  | 0.004 (0.002-0.009) |
| 7 days | 21 Sep | Elevated (top 50 / day) | Random daily ranking (baseline) | 348 | 0.020 (0.010-0.041) | 0.017 (0.008-0.037) | 4 (3-6) | 3-6 | 1253 |  | 0.006 (0.003-0.012) |

**Device-disjoint check** — *Source: `outputs/thesis/results/outcomes.md` (modified 2026-10-12T11:19:14)*

Same scoring and budgets on a population no model trained on: ticket devices outside both training sets plus the fresh controls (never pulled before, no SNOW ticket) instead of the pulled controls; about 15,838 devices a day (16,450 distinct).

| look-back | tickets from | budget | score | tickets | alerted before the ticket | alerted >= 3 days before | median lead, days (95% CI) | lead IQR, days | distinct devices alerted | alerts followed by a device-health ticket within 14 days |
|---|---|---|---|---:|---|---|---|---|---:|---|
| 14 days | 28 Sep | High (top 10 / day) | Frozen model (13 Sep) | 200 | 0.000 (0.000-0.019) | 0.000 (0.000-0.019) | - | - | 53 | 0.000 (0.000-0.015) |
| 14 days | 28 Sep | High (top 10 / day) | Hardware-model rate, frozen-time (baseline) | 200 | 0.010 (0.003-0.036) | 0.010 (0.003-0.036) | 12 (12-13) | 12-13 | 108 | 0.038 (0.021-0.069) |
| 14 days | 28 Sep | High (top 10 / day) | Random daily ranking (baseline) | 200 | 0.005 (0.001-0.028) | 0.005 (0.001-0.028) | 6 (6-6) | 6-6 | 257 | 0.012 (0.004-0.033) |
| 14 days | 28 Sep | Elevated (top 50 / day) | Frozen model (13 Sep) | 200 | 0.025 (0.011-0.057) | 0.020 (0.008-0.050) | 13 (2-14) | 5-14 | 134 | 0.041 (0.031-0.053) |
| 14 days | 28 Sep | Elevated (top 50 / day) | Hardware-model rate, frozen-time (baseline) | 200 | 0.015 (0.005-0.043) | 0.015 (0.005-0.043) | 12 (5-13) | 8-12 | 157 | 0.028 (0.020-0.038) |
| 14 days | 28 Sep | Elevated (top 50 / day) | Random daily ranking (baseline) | 200 | 0.035 (0.017-0.070) | 0.030 (0.014-0.064) | 5 (3-12) | 4-9 | 1240 | 0.012 (0.007-0.019) |

'Alerted >= 3 days before' counts only alerts that leave time to act (the model is trained to see 3+ days ahead). Backtests (`backtest_summary.csv`) give ranking quality on 30 Aug and 6 Sep, not lead times.

### M5 with W38-W41 labelled by the old (pre-v4) rule
Computed for this file in memory, nothing saved: the pre-v4 issue-type rule (current `labels.py` without the V1 changes: no product-name stripping, keyword ties go to the first-listed class, i.e. the device-health classes) applied to the saved tickets; the M5 cohort rebuilt with those labels by the same `frozen_eval` code; the saved frozen model, current model and both hardware-model baselines scored (no fitting). Check of the rule: linked device-health tickets opened <= 13 Sep = 1,273 (the pre-v4 value recorded in THESIS_STATUS / RESULTS_CHANGELOG is 1,273; v4 gives 546). Cohort: 1,270 device-health, 5,694 other-ticket, 8,409 clean controls. 95% CIs: bootstrap (2000); p: DeLong. *Source: `artifacts/incidents.parquet` (modified 2026-10-12T01:16:22); `orion_ew/labels.py` (modified 2026-10-12T10:57:07); `artifacts/frozen/2026-09-13/model.joblib` (modified 2026-10-09T16:02:12); `artifacts/model.joblib` (modified 2026-10-12T01:23:47)*

**All devices**

| contrast | score | positives | negatives | ROC-AUC (95% CI) | PR-AUC | DeLong p vs frozen |
|---|---|---|---|---|---|---|
| vs clean controls | Frozen model (13 Sep, before S0) | 1,270 | 8,409 | 0.691 (0.676-0.706) | 0.303 (base 0.131) | - |
| vs clean controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 1,270 | 8,409 | 0.633 (0.618-0.649) | 0.208 (base 0.131) | 3.35e-06 |
| vs clean controls | Hardware-model ticket rate | 1,270 | 8,409 | 0.684 (0.668-0.699) | 0.232 (base 0.131) | 0.537 |
| vs clean controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 1,270 | 8,409 | 0.681 (0.667-0.695) | 0.267 (base 0.131) | 0.0994 |
| vs other tickets | Frozen model (13 Sep, before S0) | 1,270 | 5,694 | 0.602 (0.583-0.619) | 0.282 (base 0.182) | - |
| vs other tickets | Current model (D10 + D11, retuned, labels <= 13 Sep) | 1,270 | 5,694 | 0.409 (0.390-0.428) | 0.159 (base 0.182) | 7.76e-37 |
| vs other tickets | Hardware-model ticket rate | 1,270 | 5,694 | 0.426 (0.408-0.444) | 0.162 (base 0.182) | 2.91e-36 |
| vs other tickets | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 1,270 | 5,694 | 0.608 (0.589-0.627) | 0.285 (base 0.182) | 0.424 |
| vs everyone | Frozen model (13 Sep, before S0) | 1,270 | 14,103 | 0.655 (0.640-0.670) | 0.176 (base 0.083) | - |
| vs everyone | Current model (D10 + D11, retuned, labels <= 13 Sep) | 1,270 | 14,103 | 0.543 (0.527-0.558) | 0.097 (base 0.083) | 6.29e-18 |
| vs everyone | Hardware-model ticket rate | 1,270 | 14,103 | 0.580 (0.564-0.595) | 0.103 (base 0.083) | 3.06e-10 |
| vs everyone | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 1,270 | 14,103 | 0.651 (0.636-0.668) | 0.159 (base 0.083) | 0.604 |

**Device-disjoint: fresh controls, devices neither model trained on**

| contrast | score | positives | negatives | ROC-AUC (95% CI) | PR-AUC | DeLong p vs frozen |
|---|---|---|---|---|---|---|
| vs fresh controls | Frozen model (13 Sep, before S0) | 1,156 | 9,039 | 0.680 (0.665-0.696) | 0.274 (base 0.113) | - |
| vs fresh controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 1,156 | 9,039 | 0.638 (0.621-0.654) | 0.180 (base 0.113) | 0.000948 |
| vs fresh controls | Hardware-model ticket rate | 1,156 | 9,039 | 0.680 (0.663-0.696) | 0.201 (base 0.113) | 0.958 |
| vs fresh controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 1,156 | 9,039 | 0.679 (0.664-0.694) | 0.243 (base 0.113) | 0.845 |
| vs other tickets + fresh controls | Frozen model (13 Sep, before S0) | 1,156 | 14,185 | 0.651 (0.635-0.667) | 0.162 (base 0.075) | - |
| vs other tickets + fresh controls | Current model (D10 + D11, retuned, labels <= 13 Sep) | 1,156 | 14,185 | 0.556 (0.540-0.572) | 0.091 (base 0.075) | 1.27e-12 |
| vs other tickets + fresh controls | Hardware-model ticket rate | 1,156 | 14,185 | 0.586 (0.570-0.603) | 0.096 (base 0.075) | 2.74e-07 |
| vs other tickets + fresh controls | Hardware-model ticket rate, frozen-time (fair baseline for the frozen model) | 1,156 | 14,185 | 0.653 (0.637-0.668) | 0.145 (base 0.075) | 0.814 |

## 5. RQ1, RQ2, RQ3, vector DB, text model, root cause

### RQ1
**S1 - Log templates** — *Source: `outputs/thesis/results/s1_log_templates.md` (modified 2026-10-10T08:56:31)*

*131,696,725 Critical / Error / Warning Windows events and 55,693,177 event-detail events on 16,078 devices, 27 Jul - 09 Oct 2026. Masks: GUIDs, device paths, hex codes, numbers. Drain3 similarity 0.5, depth 4, one miner per event type, over unique messages. Stored as 37,024,977 runs (same template, device and day).*

- Raw messages: **39,469** distinct -> **1,637** after masking -> **140 templates** over 19 event types (source + event ID), plus 11 event-detail categories.
- Coverage: 5,969 devices with a ticket and 9,802 clean controls (of 9,919) have at least one event.
- Orion's event feed is curated (about 21 event types), not the full Windows event log, so the log vocabulary is small by design.
**Label: a Critical event 1-3 days later** — *Source: `outputs/thesis/results/s2_log_anomaly.md` (modified 2026-10-12T06:10:32)*

Test 2026-09-01 - 2026-09-10: 151,550 device-days on 15,155 devices, 12,212 positive (base rate 0.081).

| method | ROC-AUC | PR-AUC | precision top 5% |
|---|---|---|---:|
| PCA reconstruction error (counts) | 0.700 (0.690-0.709) | 0.162 (0.152-0.173) | 0.204 |
| Isolation Forest (counts) | 0.666 (0.656-0.677) | 0.179 (0.165-0.194) | 0.263 |
| Local Outlier Factor (counts) | 0.630 (0.621-0.641) | 0.122 (0.115-0.129) | 0.139 |
| Markov chain surprise (sequence) | 0.609 (0.599-0.619) | 0.107 (0.102-0.112) | 0.123 |
| LSTM next-event surprise (sequence) | 0.584 (0.573-0.596) | 0.104 (0.099-0.109) | 0.110 |
| LSTM share outside top-5 (sequence) | 0.608 (0.598-0.618) | 0.104 (0.099-0.110) | 0.113 |
| Baseline: event volume | 0.520 (0.509-0.531) | 0.085 (0.081-0.091) | 0.111 |
| Baseline: any Critical event in window | 0.695 (0.686-0.705) | 0.180 (0.170-0.191) | 0.307 |

**Label: a device-health ticket 3-9 days later** — *Source: `outputs/thesis/results/s2_log_anomaly.md` (modified 2026-10-12T06:10:32)*

Test 2026-08-29 - 2026-09-04: 104,726 device-days on 15,023 devices, 893 positive (base rate 0.009).

| method | ROC-AUC | PR-AUC | precision top 5% |
|---|---|---|---:|
| PCA reconstruction error (counts) | 0.500 (0.461-0.539) | 0.008 (0.007-0.010) | 0.008 |
| Isolation Forest (counts) | 0.555 (0.518-0.589) | 0.010 (0.008-0.011) | 0.009 |
| Local Outlier Factor (counts) | 0.524 (0.488-0.556) | 0.009 (0.007-0.010) | 0.004 |
| Markov chain surprise (sequence) | 0.513 (0.476-0.553) | 0.008 (0.007-0.010) | 0.006 |
| LSTM next-event surprise (sequence) | 0.557 (0.522-0.596) | 0.010 (0.008-0.011) | 0.008 |
| LSTM share outside top-5 (sequence) | 0.542 (0.507-0.577) | 0.009 (0.008-0.011) | 0.009 |
| Baseline: event volume | 0.547 (0.508-0.584) | 0.012 (0.008-0.020) | 0.004 |
| Baseline: any Critical event in window | 0.517 (0.495-0.541) | 0.009 (0.008-0.010) | 0.008 |
**B3a. LSTM tuning** — *Source: `outputs/thesis/results/s2_b3_sections.md` (modified 2026-10-12T06:10:32)*

*Grid: embedding (16, 32), hidden (32, 64, 128), context (10, 20, 50) events, epochs (3, 10), two window scores = 72 settings x 2 folds. Same training budget for every fit: 300,000 event windows sampled (seed 42) from the fit period, Adam lr 0.003, batch 1024. Label: Critical event 1-3 days later. Fold W35 -> W36 learns from events to 30 Aug and scores 31 Aug - 3 Sep; W36 -> W35 learns from 31 Aug - 6 Sep and scores 24 - 30 Aug (label windows close by 6 Sep). ROC-AUC per fold; chosen by the mean.*

**Top 10 settings and the default** (selection folds):

| emb | hidden | ctx | epochs | W35 -> W36 | W36 -> W35 | mean | score |
|---:|---:|---:|---:|---:|---:|---:|---|
| 16 | 32 | 20 | 3 | 0.652 | 0.662 | 0.657 | share outside top 5 |
| 16 | 32 | 50 | 3 | 0.651 | 0.662 | 0.656 | share outside top 5 |
| 32 | 32 | 50 | 3 | 0.645 | 0.663 | 0.654 | share outside top 5 |
| 16 | 32 | 10 | 3 | 0.647 | 0.660 | 0.654 | share outside top 5 |
| 32 | 32 | 10 | 3 | 0.641 | 0.666 | 0.653 | share outside top 5 |
| 16 | 64 | 50 | 3 | 0.651 | 0.655 | 0.653 | share outside top 5 |
| 32 | 32 | 20 | 3 | 0.642 | 0.663 | 0.653 | share outside top 5 |
| 16 | 64 | 10 | 3 | 0.645 | 0.659 | 0.652 | share outside top 5 |
| 16 | 64 | 20 | 3 | 0.645 | 0.657 | 0.651 | share outside top 5 |
| 16 | 32 | 10 | 10 | 0.642 | 0.660 | 0.651 | share outside top 5 |
| 16 | 64 | 10 | 3 | 0.623 | 0.627 | 0.625 | mean next-event surprise |

**Winner:** embedding 16, hidden 32, context 20, 3 epochs, score = share outside top 5: mean 0.657 vs default 0.652 (fold gains +0.007, +0.003). Adoption rule (+0.02 mean and better on both): **not adopted**.

**Reported once (winner vs default, same budget; Markov for reference):**

- W37 (locked, report only): 106,085 device-days on 15,155 devices, 8,495 positive.
- W38-W41 (prospective): 348,565 device-days on 15,155 devices, 24,125 positive.

| period | method | all | with Critical in window | without Critical in window |
|---|---|---|---|---|
| W37 (locked, report only) | winner - mean next-event surprise | 0.607 (0.593-0.619) | 0.428 (0.409-0.449) | 0.595 (0.580-0.608) |
| W37 (locked, report only) | winner - share outside top 5 | 0.626 (0.614-0.637) | 0.434 (0.414-0.452) | 0.581 (0.569-0.593) |
| W37 (locked, report only) | default - mean next-event surprise | 0.602 (0.589-0.615) | 0.430 (0.411-0.450) | 0.592 (0.578-0.605) |
| W37 (locked, report only) | default - share outside top 5 | 0.629 (0.619-0.640) | 0.445 (0.424-0.463) | 0.584 (0.572-0.597) |
| W37 (locked, report only) | Markov chain | 0.611 (0.598-0.622) | 0.416 (0.395-0.435) | 0.615 (0.601-0.628) |
| W38-W41 (prospective) | winner - mean next-event surprise | 0.619 (0.610-0.627) | 0.461 (0.446-0.474) | 0.596 (0.587-0.605) |
| W38-W41 (prospective) | winner - share outside top 5 | 0.652 (0.644-0.659) | 0.477 (0.462-0.490) | 0.603 (0.596-0.611) |
| W38-W41 (prospective) | default - mean next-event surprise | 0.617 (0.609-0.626) | 0.458 (0.443-0.471) | 0.595 (0.586-0.604) |
| W38-W41 (prospective) | default - share outside top 5 | 0.650 (0.642-0.657) | 0.469 (0.456-0.482) | 0.599 (0.591-0.607) |
| W38-W41 (prospective) | Markov chain | 0.623 (0.615-0.631) | 0.446 (0.431-0.458) | 0.623 (0.616-0.632) |

The F4 rule ("any Critical event in the window") scores 0.5 inside each split by construction; its overall value is in the S2 table above.
**W35+W36 -> W37** — *Source: `outputs/thesis/results/b1_anomaly_fusion.md` (modified 2026-10-12T03:24:34)*

4,537 devices, 131 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.591 (0.547-0.637) | 0.037 (0.032-0.051) | 30% / 0.039 / 0.397 | 293 (279-306) | 4% / 0.039 / 0.053 | 39 (34-45) |
| PCA reconstruction error (135 features) | 0.614 (0.570-0.657) | 0.039 (0.034-0.053) | 12% / 0.040 / 0.160 | 114 (105-123) | 5% / 0.034 / 0.053 | 45 (39-51) |
| Unusual readings (symptom count, p80) | 0.605 (0.556-0.651) | 0.040 (0.034-0.050) | 7% / 0.054 / 0.130 | 67 (60-75) | 5% / 0.056 / 0.092 | 46 (40-52) |
| CUSUM change detector (per device) | 0.517 (0.471-0.564) | 0.031 (0.027-0.037) | 21% / 0.029 / 0.214 | 214 (202-226) | 6% / 0.039 / 0.076 | 55 (49-63) |
| Supervised model (reference) | 0.683 (0.637-0.725) | 0.067 (0.052-0.101) | 27% / 0.056 / 0.527 | 264 (251-277) | 13% / 0.069 / 0.321 | 129 (120-140) |

**W38-W41 (frozen model as reference)** — *Source: `outputs/thesis/results/b1_anomaly_fusion.md` (modified 2026-10-12T03:24:34)*

15,431 devices, 433 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.574 (0.546-0.597) | 0.039 (0.033-0.050) | 31% / 0.032 / 0.358 | 314 (306-321) | 5% / 0.048 / 0.079 | 45 (42-49) |
| PCA reconstruction error (135 features) | 0.594 (0.568-0.617) | 0.040 (0.034-0.048) | 12% / 0.042 / 0.180 | 117 (112-123) | 4% / 0.055 / 0.088 | 44 (40-47) |
| Unusual readings (symptom count, p80) | 0.571 (0.545-0.595) | 0.033 (0.031-0.037) | 8% / 0.034 / 0.099 | 81 (77-86) | 5% / 0.036 / 0.069 | 54 (51-58) |
| CUSUM change detector (per device) | 0.554 (0.529-0.579) | 0.032 (0.030-0.035) | 20% / 0.034 / 0.238 | 195 (189-201) | 5% / 0.034 / 0.065 | 53 (49-56) |
| Supervised model (reference) | 0.561 (0.538-0.584) | 0.033 (0.030-0.037) | 15% / 0.033 / 0.178 | 149 (144-155) | 5% / 0.035 / 0.062 | 50 (46-53) |
### RQ2
**2026-W35+2026-W36 -> 2026-W37** — *Source: `outputs/thesis/results/s3_fusion.md` (modified 2026-10-12T02:46:50)*

4,537 devices, 131 device-health.

| method | ROC-AUC | PR-AUC | vs metrics only |
|---|---|---|---|
| Metrics only (production features) | 0.683 (0.638-0.729) | 0.067 | - |
| Logs only | 0.694 (0.650-0.737) | 0.058 | +0.011 (p = 0.508) |
| Early fusion (metrics + logs) | 0.699 (0.654-0.744) | 0.068 | +0.016 (p = 5.92e-06) |
| Late fusion (mean rank) | 0.701 (0.656-0.745) | 0.064 | +0.018 (p = 0.0301) |

**Adoption** — *Source: `outputs/thesis/results/s3_fusion.md` (modified 2026-10-12T02:46:50)*

- Logs only: mean gain -0.017 (-0.013, -0.021) -> not adopted
- Early fusion (metrics + logs): mean gain +0.006 (+0.006, +0.006) -> not adopted
- Late fusion (mean rank): mean gain +0.008 (+0.012, +0.004) -> not adopted
**Pooled W38-W41, vs everyone** — *Source: `outputs/thesis/results/s3_fusion_prospective.md` (modified 2026-10-12T11:22:33)*

9,668 devices, 79 device-health.

| method | ROC-AUC | PR-AUC | vs metrics only |
|---|---|---|---|
| Metrics only (production features) | 0.692 (0.634-0.745) | 0.017 (0.013-0.024) | - |
| Logs only | 0.736 (0.683-0.784) | 0.028 (0.018-0.061) | +0.044 (DeLong p = 0.0472) |
| Early fusion (metrics + logs) | 0.718 (0.663-0.766) | 0.019 (0.015-0.028) | +0.025 (DeLong p = 9.81e-05) |
| Late fusion (mean rank) | 0.732 (0.680-0.779) | 0.021 (0.016-0.033) | +0.040 (DeLong p = 0.000235) |

**Device-disjoint subset** — *Source: `outputs/thesis/results/s3_fusion_prospective.md` (modified 2026-10-12T11:22:33)*

Only devices that neither the current nor the frozen model trained on: 43 of 79 device-health, 553 of 1,186 other-ticket, 135 of 8,403 clean controls. The fresh controls of D1 have no event logs (core tables only), so they are not in this test.

##### vs everyone

731 devices, 43 device-health.

| method | ROC-AUC | PR-AUC | vs metrics only |
|---|---|---|---|
| Metrics only (production features) | 0.525 (0.435-0.618) | 0.069 (0.054-0.104) | - |
| Logs only | 0.557 (0.457-0.653) | 0.086 (0.061-0.156) | +0.032 (DeLong p = 0.375) |
| Early fusion (metrics + logs) | 0.539 (0.449-0.629) | 0.072 (0.056-0.110) | +0.015 (DeLong p = 0.123) |
| Late fusion (mean rank) | 0.543 (0.449-0.636) | 0.072 (0.056-0.108) | +0.018 (DeLong p = 0.301) |

##### vs other-ticket devices

596 devices, 43 device-health.

| method | ROC-AUC | PR-AUC | vs metrics only |
|---|---|---|---|
| Metrics only (production features) | 0.482 (0.394-0.579) | 0.075 (0.061-0.111) | - |
| Logs only | 0.509 (0.411-0.608) | 0.090 (0.065-0.157) | +0.027 (DeLong p = 0.473) |
| Early fusion (metrics + logs) | 0.493 (0.405-0.590) | 0.077 (0.062-0.116) | +0.011 (DeLong p = 0.244) |
| Late fusion (mean rank) | 0.495 (0.400-0.591) | 0.077 (0.062-0.111) | +0.013 (DeLong p = 0.489) |
### RQ3
**Pattern strength** — *Source: `outputs/thesis/results/kg.md` (modified 2026-10-12T06:16:21)*

455 patterns (30 single symptoms, 425 symptom pairs). Lift = the pattern's device-health rate / the overall rate in the training sample.

| lift band | patterns | single symptoms | symptom pairs |
|---|---:|---:|---:|
| < 1 (below average risk) | 120 | 10 | 110 |
| 1 - 1.5 | 168 | 14 | 154 |
| 1.5 - 2 | 115 | 6 | 109 |
| >= 2 | 52 | 0 | 52 |

| measure | min | p10 | p25 | median | p75 | p90 | max |
|---|---:|---:|---:|---:|---:|---:|---:|
| support (devices) | 34.000 | 270.800 | 470.000 | 628.000 | 929.000 | 1316.400 | 3821.000 |
| confidence (device-health rate) | 0.000 | 0.018 | 0.025 | 0.035 | 0.043 | 0.053 | 0.098 |
| lift | 0.000 | 0.693 | 0.985 | 1.345 | 1.680 | 2.043 | 3.787 |
| likely-issue share | 0.000 | 0.444 | 0.545 | 0.635 | 0.714 | 0.800 | 1.000 |
| likely-fix share | 0.000 | 0.286 | 0.333 | 0.500 | 0.667 | 1.000 | 1.000 |

**Replication on 2026-W37** — *Source: `outputs/thesis/results/kg.md` (modified 2026-10-12T06:16:21)*

- 449 patterns mined on the selection weeks; 441 have >= 30 devices on 2026-W37.
- Rank agreement of lift between the two periods (Spearman): 0.50.
- Of 331 patterns with lift > 1 on the selection weeks, 270 still have lift > 1 on 2026-W37.
- 2026-W37 devices matching any lift > 1 pattern: device-health rate 3.1% (2.6%-3.7%, 3,752 devices) vs 1.8% (1.1%-3.0%, 785 devices) for the rest.

**Top 10 patterns by selection-week lift, re-measured**

| pattern | dev_support | dev_lift | test_support | test_hw | test_lift |
|---|---:|---:|---:|---:|---:|
| Memory events rising + Network outage events high | 233 | 3.701 | 104 | 12 | 3.996 |
| Memory events high + Network outage events high | 224 | 3.300 | 103 | 12 | 4.035 |
| CPU queue length high + Memory utilization high | 266 | 3.242 | 123 | 4 | 1.126 |
| Network outage events high + Memory utilization high | 371 | 3.210 | 188 | 11 | 2.026 |
| CPU queue length high + Memory events rising | 286 | 2.872 | 141 | 11 | 2.702 |
| Memory pressure high + Uptime rising | 86 | 2.865 | 41 | 1 | 0.845 |
| CPU queue length high + Application crashes rising | 146 | 2.813 | 18 | 1 | 1.924 |
| Performance events rising + Memory pressure high | 117 | 2.808 | 67 | 4 | 2.068 |
| Application crashes rising + Network outage events high | 212 | 2.712 | 58 | 3 | 1.791 |
| Memory events rising + Network outage events rising | 274 | 2.698 | 159 | 10 | 2.178 |
**Blast radius on period B** — *Source: `outputs/thesis/results/s4_kg_impact.md` (modified 2026-10-12T06:16:21)*

Devices sharing at least one implicated factor (from period A) vs the rest. ROC-AUC uses the largest period-A lift among the device's factors as a score. The first row is the device-type baseline. Within-model ROC-AUC compares only devices of the same hardware model (as in M1), so it shows what the factors add beyond device type; old app versions and store agents can still mark a device's role or disk image rather than a cause.

| graph | devices in blast radius | share | health rate inside | health rate outside | risk ratio | ROC-AUC of max lift | within-model ROC-AUC |
|---|---:|---:|---:|---:|---|---|---|
| Hardware model only (device-type baseline) | 537 | 0.118 | 0.082 | 0.022 | 3.77 (2.65-5.35) | 0.613 (0.571-0.656) | 0.500 (0.500-0.500) |
| + Operating system | 1281 | 0.282 | 0.056 | 0.018 | 3.10 (2.21-4.35) | 0.654 (0.608-0.700) | 0.500 (0.500-0.501) |
| + Driver version | 2889 | 0.637 | 0.033 | 0.021 | 1.56 (1.07-2.29) | 0.630 (0.576-0.683) | 0.523 (0.481-0.566) |
| + Application version | 4437 | 0.978 | 0.030 | 0.000 | - | 0.636 (0.592-0.677) | 0.484 (0.424-0.542) |
| + Log template | 4281 | 0.944 | 0.030 | 0.004 | 7.77 (1.09-55.38) | 0.675 (0.627-0.719) | 0.513 (0.476-0.554) |
| All factor families | 4525 | 0.997 | 0.029 | 0.000 | - | 0.643 (0.601-0.684) | 0.490 (0.429-0.547) |
| Log templates only | 4262 | 0.939 | 0.030 | 0.007 | 4.16 (1.04-16.73) | 0.635 (0.590-0.679) | 0.524 (0.484-0.568) |
| Drivers + apps + logs (no device type) | 4508 | 0.994 | 0.029 | 0.000 | - | 0.643 (0.601-0.684) | 0.490 (0.429-0.547) |
**1. Factor screen** — *Source: `outputs/thesis/results/b4_kg_stats.md` (modified 2026-10-12T06:16:21)*

44,862 factors seen on W35+W36 devices; 6,890 have >= 20 devices and are tested (one-sided binomial test: device-health rate above the base rate). The S4 rule (Wilson lower bound above the base rate, no correction) is shown for comparison. If every factor in the graph is counted as a test, 367 factors survive BH.

| factor family | tested (>= 20 devices) | S4 rule (Wilson bound > base rate) | BH 5% survivors | survivors seen on W37 | lift > 1 on W37 | replicate at BH 5% on W37 | significant after hardware-model adjustment (MH, BH 5%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hardware model | 68 | 7 | 4 | 4 | 4 | 2 | 0 |
| Operating system | 4 | 1 | 0 | 0 | 0 | 0 | 0 |
| Driver version | 1643 | 300 | 203 | 203 | 182 | 122 | 0 |
| App version | 5121 | 1081 | 481 | 480 | 382 | 277 | 14 |
| Log template | 54 | 12 | 6 | 6 | 6 | 4 | 0 |
| Total | 6890 | 1401 | 694 | 693 | 574 | 405 | 14 |

694 survivors form **383 bundles** (device sets overlapping with Jaccard >= 0.9: versions installed together count once). 693 survivors appear on W37; 574 have lift > 1 there and 405 replicate at BH 5%. 0 survivors stay significant after the hardware-model adjustment AND replicate.

**4. Why-chain accuracy** — *Source: `outputs/thesis/results/b4_kg_stats.md` (modified 2026-10-12T06:16:21)*

Production KG setting (cases, symptom p80, support 30, k = 30) mined on 2026-W35+2026-W36 only; the majority answer is the most common issue / fix among the same weeks' device-health tickets. 'Unknown' counts as wrong. Issue types are keyword-derived from ticket text; fixes come from resolution notes.

| what | tickets | KG accuracy | majority answer accuracy | majority answer | KG right, majority wrong | majority right, KG wrong | McNemar p (exact) |
|---|---:|---|---|---|---:|---:|---:|
| Likely issue type | 131 | 0.550 (0.464-0.632) | 0.573 (0.487-0.654) | Hardware Fault | 0 | 3 | 0.25 |
| Usual fix | 33 | 0.333 (0.198-0.504) | 0.333 (0.198-0.504) | Hardware replaced / repaired | 1 | 1 | 1 |
### Vector DB (S5, B5)
**Retrieval of prior similar incidents** — *Source: `outputs/thesis/results/grouping.md` (modified 2026-10-12T03:02:20)*

Queries: random tickets of the week with a known root cause. Candidates: tickets with a known root cause **fixed before the query was opened**. Relevant = same root cause (close-note taxonomy). Recall@k = at least one relevant ticket in the top k; Precision@k = share of the top k that are relevant. 95% CIs: bootstrap over queries. 2026-W36 decides whether embeddings replace TF-IDF in the product (P6); 2026-W37 is locked and only reported.

**2026-W36** (selection): 5,000 queries (of 42,049), 61,146 candidates, chance precision 0.239.

| method | Recall@1 | Recall@3 | Recall@5 | Precision@3 | Precision@5 | MRR |
|---|---|---|---|---|---|---|
| Embeddings (Qdrant) | 0.762 (0.751-0.774) | 0.861 (0.852-0.871) | 0.892 (0.883-0.900) | 0.753 (0.742-0.763) | 0.748 | 0.813 (0.804-0.823) |
| Embeddings, same-category filter | 0.768 (0.757-0.780) | 0.870 (0.861-0.880) | 0.907 (0.899-0.915) | 0.760 (0.751-0.770) | 0.759 | 0.822 (0.813-0.831) |
| TF-IDF cosine | 0.755 (0.743-0.766) | 0.861 (0.851-0.870) | 0.897 (0.888-0.905) | 0.747 (0.737-0.757) | 0.743 | 0.811 (0.801-0.820) |
| Random past ticket (baseline) | 0.211 (0.200-0.223) | 0.445 (0.431-0.458) | 0.583 (0.570-0.597) | 0.209 (0.201-0.216) | 0.211 | 0.344 (0.334-0.354) |
| Random, same category (baseline) | 0.494 (0.481-0.509) | 0.694 (0.680-0.706) | 0.770 (0.759-0.782) | 0.489 (0.478-0.501) | 0.488 | 0.600 (0.588-0.612) |

Embeddings minus TF-IDF (paired, same queries): mrr +0.002 (-0.004 to +0.009); precision@3 +0.006 (+0.000 to +0.011); hit@3 +0.000 (-0.007 to +0.008).

**2026-W37** (locked, reporting only): 5,000 queries (of 29,672), 96,895 candidates, chance precision 0.259.

| method | Recall@1 | Recall@3 | Recall@5 | Precision@3 | Precision@5 | MRR |
|---|---|---|---|---|---|---|
| Embeddings (Qdrant) | 0.809 (0.797-0.819) | 0.900 (0.892-0.909) | 0.926 (0.918-0.933) | 0.806 (0.796-0.815) | 0.801 | 0.856 (0.847-0.864) |
| Embeddings, same-category filter | 0.813 (0.802-0.824) | 0.900 (0.892-0.909) | 0.926 (0.919-0.934) | 0.809 (0.799-0.818) | 0.803 | 0.858 (0.850-0.866) |
| TF-IDF cosine | 0.803 (0.793-0.814) | 0.897 (0.889-0.906) | 0.927 (0.920-0.934) | 0.795 (0.785-0.804) | 0.790 | 0.851 (0.842-0.860) |
| Random past ticket (baseline) | 0.228 (0.217-0.239) | 0.489 (0.475-0.502) | 0.622 (0.609-0.635) | 0.227 (0.220-0.235) | 0.226 | 0.371 (0.360-0.381) |
| Random, same category (baseline) | 0.525 (0.512-0.538) | 0.730 (0.718-0.742) | 0.803 (0.792-0.814) | 0.524 (0.512-0.535) | 0.525 | 0.634 (0.623-0.645) |

Embeddings minus TF-IDF (paired, same queries): mrr +0.005 (-0.002 to +0.011); precision@3 +0.011 (+0.006 to +0.017); hit@3 +0.003 (-0.004 to +0.010).

**Decision (on 2026-W36):** embeddings do not beat TF-IDF on both MRR and precision@3, so the product keeps TF-IDF text similarity.

**Grouping near-duplicate** — *Source: `outputs/thesis/results/grouping.md` (modified 2026-10-12T03:02:20)*

Leader clustering in time order with a 3-day window. Ground truth = pairs ServiceNow links (`parent_incident` child-parent or siblings, same `problem_id`) opened within 3 days; it covers only the few tickets engineers linked, so it measures recall. Cause purity = share of same-group ticket pairs (both with a known root cause) that share it, a precision proxy; chance purity = the same for two random tickets of the week.

**Threshold selection (W35 and W36 only)**

| threshold | truth_pair_recall | cause_purity | f1 |
|---:|---:|---:|---:|
| 0.800 | 0.453 | 0.922 | 0.608 |
| 0.850 | 0.376 | 0.923 | 0.535 |
| 0.900 | 0.319 | 0.937 | 0.476 |
| 0.950 | 0.227 | 0.943 | 0.366 |

Chosen threshold: **0.8** (best F1 of truth-pair recall and cause purity on the selection weeks).

**All weeks at every threshold**

| week | threshold | tickets | groups_of_2plus | share_grouped | largest_group | truth_pairs | truth_pair_recall | cause_purity | chance_purity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-W35 | 0.800 | 65800 | 5877 | 0.848 | 1175 | 4082 | 0.457 | 0.898 | 0.205 |
| 2026-W35 | 0.850 | 65800 | 6279 | 0.791 | 1155 | 4082 | 0.379 | 0.898 | 0.205 |
| 2026-W35 | 0.900 | 65800 | 6498 | 0.712 | 1146 | 4082 | 0.329 | 0.922 | 0.205 |
| 2026-W35 | 0.950 | 65800 | 6392 | 0.588 | 477 | 4082 | 0.233 | 0.919 | 0.205 |
| 2026-W36 | 0.800 | 107192 | 9228 | 0.860 | 1471 | 8278 | 0.450 | 0.946 | 0.200 |
| 2026-W36 | 0.850 | 107192 | 9975 | 0.806 | 1488 | 8278 | 0.374 | 0.948 | 0.200 |
| 2026-W36 | 0.900 | 107192 | 10408 | 0.732 | 1389 | 8278 | 0.309 | 0.953 | 0.200 |
| 2026-W36 | 0.950 | 107192 | 10329 | 0.611 | 1257 | 8278 | 0.221 | 0.966 | 0.200 |
| 2026-W37 | 0.800 | 94967 | 8355 | 0.857 | 1321 | 4386 | 0.403 | 0.935 | 0.242 |
| 2026-W37 | 0.850 | 94967 | 9012 | 0.802 | 1318 | 4386 | 0.343 | 0.932 | 0.242 |
| 2026-W37 | 0.900 | 94967 | 9528 | 0.727 | 1243 | 4386 | 0.296 | 0.939 | 0.242 |
| 2026-W37 | 0.950 | 94967 | 9566 | 0.602 | 527 | 4386 | 0.203 | 0.946 | 0.242 |
| 2026-W38 | 0.800 | 105263 | 8892 | 0.860 | 1251 | 9996 | 0.384 | 0.948 | 0.217 |
| 2026-W38 | 0.850 | 105263 | 9583 | 0.810 | 1235 | 9996 | 0.315 | 0.960 | 0.217 |
| 2026-W38 | 0.900 | 105263 | 10034 | 0.738 | 1213 | 9996 | 0.283 | 0.967 | 0.217 |
| 2026-W38 | 0.950 | 105263 | 10149 | 0.622 | 644 | 9996 | 0.193 | 0.969 | 0.217 |
| 2026-W39 | 0.800 | 104564 | 9208 | 0.853 | 3471 | 10622 | 0.551 | 0.925 | 0.195 |
| 2026-W39 | 0.850 | 104564 | 9939 | 0.800 | 3399 | 10622 | 0.503 | 0.932 | 0.195 |
| 2026-W39 | 0.900 | 104564 | 10458 | 0.725 | 3203 | 10622 | 0.433 | 0.937 | 0.195 |
| 2026-W39 | 0.950 | 104564 | 10304 | 0.602 | 566 | 10622 | 0.177 | 0.938 | 0.195 |
| 2026-W40 | 0.800 | 100723 | 8978 | 0.855 | 1218 | 6540 | 0.462 | 0.945 | 0.227 |
| 2026-W40 | 0.850 | 100723 | 9729 | 0.801 | 1219 | 6540 | 0.409 | 0.944 | 0.227 |
| 2026-W40 | 0.900 | 100723 | 10173 | 0.723 | 1164 | 6540 | 0.361 | 0.951 | 0.227 |
| 2026-W40 | 0.950 | 100723 | 10043 | 0.598 | 680 | 6540 | 0.272 | 0.968 | 0.227 |
| 2026-W41 | 0.800 | 91088 | 7380 | 0.857 | 3352 | 6155 | 0.370 | 0.978 | 0.265 |
| 2026-W41 | 0.850 | 91088 | 7976 | 0.807 | 3055 | 6155 | 0.337 | 0.985 | 0.265 |
| 2026-W41 | 0.900 | 91088 | 8340 | 0.736 | 3042 | 6155 | 0.292 | 0.992 | 0.265 |
| 2026-W41 | 0.950 | 91088 | 8360 | 0.624 | 2341 | 6155 | 0.205 | 0.993 | 0.265 |

**At the chosen threshold**

| week | threshold | tickets | groups_of_2plus | share_grouped | largest_group | truth_pairs | truth_pair_recall | cause_purity | chance_purity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-W35 | 0.800 | 65800 | 5877 | 0.848 | 1175 | 4082 | 0.457 | 0.898 | 0.205 |
| 2026-W36 | 0.800 | 107192 | 9228 | 0.860 | 1471 | 8278 | 0.450 | 0.946 | 0.200 |
| 2026-W37 | 0.800 | 94967 | 8355 | 0.857 | 1321 | 4386 | 0.403 | 0.935 | 0.242 |
| 2026-W38 | 0.800 | 105263 | 8892 | 0.860 | 1251 | 9996 | 0.384 | 0.948 | 0.217 |
| 2026-W39 | 0.800 | 104564 | 9208 | 0.853 | 3471 | 10622 | 0.551 | 0.925 | 0.195 |
| 2026-W40 | 0.800 | 100723 | 8978 | 0.855 | 1218 | 6540 | 0.462 | 0.945 | 0.227 |
| 2026-W41 | 0.800 | 91088 | 7380 | 0.857 | 3352 | 6155 | 0.370 | 0.978 | 0.265 |

- 50 random multi-ticket W37 groups are exported to `outputs/labelling/group_check_50.csv` for a hand check of group precision (fill `same_issue_as_group`).
**Threshold choice** — *Source: `outputs/thesis/results/grouping_duplicates.md` (modified 2026-10-12T03:25:39)*

| threshold | recall | purity | f1 |
|---:|---:|---:|---:|
| 0.800 | 0.378 | 0.911 | 0.534 |
| 0.850 | 0.308 | 0.914 | 0.461 |
| 0.900 | 0.250 | 0.924 | 0.394 |
| 0.950 | 0.173 | 0.943 | 0.293 |

Chosen: **0.8**.

**Results (S5 baselines** — *Source: `outputs/thesis/results/grouping_duplicates.md` (modified 2026-10-12T03:25:39)*

| week | role | method | tickets | grouped | group size median / p95 / max | SNOW-linked pair recall | pair precision vs SNOW links (lower bound) | root-cause purity | random purity | merged triage steps |
|---|---|---|---:|---|---|---|---|---|---|---:|
| 2026-W35 | selection | S5 text only, all tickets (t = 0.8) | 65800 | 84.8% | 3 / 31 / 1175 | 0.457 (0.442-0.472) | 0.016 (0.006-0.035) | 0.898 (0.856-0.937) | 0.199 | 49939 |
| 2026-W35 | selection | Text only, templated removed (t = 0.8) | 51482 | 81.1% | 3 / 25 / 382 | 0.391 (0.373-0.409) | 0.020 (0.008-0.042) | 0.894 (0.841-0.934) | 0.190 | 36099 |
| 2026-W35 | selection | B5: text + same team + same CI class | 51482 | 77.0% | 3 / 25 / 331 | 0.389 (0.372-0.408) | 0.027 (0.012-0.049) | 0.914 (0.878-0.942) | 0.186 | 34032 |
| 2026-W36 | selection | S5 text only, all tickets (t = 0.8) | 107192 | 86.0% | 3 / 31 / 1471 | 0.450 (0.439-0.460) | 0.037 (0.017-0.072) | 0.946 (0.892-0.971) | 0.198 | 82913 |
| 2026-W36 | selection | Text only, templated removed (t = 0.8) | 80345 | 81.7% | 3 / 25 / 395 | 0.364 (0.350-0.379) | 0.023 (0.011-0.040) | 0.899 (0.844-0.935) | 0.183 | 56829 |
| 2026-W36 | selection | B5: text + same team + same CI class | 80345 | 78.6% | 3 / 25 / 395 | 0.366 (0.351-0.380) | 0.027 (0.013-0.045) | 0.908 (0.866-0.938) | 0.181 | 54675 |
| 2026-W37 | locked (report only) | S5 text only, all tickets (t = 0.8) | 94967 | 85.7% | 3 / 31 / 1321 | 0.403 (0.389-0.418) | 0.009 (0.004-0.016) | 0.935 (0.889-0.962) | 0.243 | 73047 |
| 2026-W37 | locked (report only) | Text only, templated removed (t = 0.8) | 72053 | 81.6% | 3 / 24 / 382 | 0.372 (0.354-0.391) | 0.010 (0.006-0.016) | 0.913 (0.863-0.948) | 0.223 | 50754 |
| 2026-W37 | locked (report only) | B5: text + same team + same CI class | 72053 | 78.2% | 3 / 25 / 310 | 0.361 (0.343-0.380) | 0.012 (0.006-0.021) | 0.921 (0.886-0.950) | 0.218 | 48534 |
| 2026-W38 | new week (report only) | S5 text only, all tickets (t = 0.8) | 105263 | 86.0% | 3 / 32 / 1251 | 0.384 (0.375-0.394) | 0.059 (0.027-0.115) | 0.948 (0.904-0.970) | 0.220 | 81651 |
| 2026-W38 | new week (report only) | Text only, templated removed (t = 0.8) | 75793 | 81.0% | 3 / 24 / 319 | 0.391 (0.376-0.405) | 0.039 (0.009-0.098) | 0.902 (0.860-0.931) | 0.185 | 52876 |
| 2026-W38 | new week (report only) | B5: text + same team + same CI class | 75793 | 77.7% | 3 / 25 / 276 | 0.391 (0.377-0.406) | 0.046 (0.011-0.107) | 0.919 (0.886-0.944) | 0.189 | 50849 |
| 2026-W39 | new week (report only) | S5 text only, all tickets (t = 0.8) | 104564 | 85.3% | 3 / 30 / 3471 | 0.551 (0.541-0.560) | 0.366 (0.015-0.523) | 0.925 (0.878-0.946) | 0.196 | 79938 |
| 2026-W39 | new week (report only) | Text only, templated removed (t = 0.8) | 79745 | 81.0% | 3 / 24 / 384 | 0.358 (0.344-0.373) | 0.011 (0.007-0.018) | 0.890 (0.851-0.924) | 0.187 | 55804 |
| 2026-W39 | new week (report only) | B5: text + same team + same CI class | 79745 | 77.9% | 3 / 26 / 339 | 0.357 (0.342-0.371) | 0.013 (0.009-0.020) | 0.898 (0.867-0.926) | 0.186 | 53634 |
| 2026-W40 | new week (report only) | S5 text only, all tickets (t = 0.8) | 100723 | 85.5% | 3 / 31 / 1218 | 0.462 (0.450-0.474) | 0.033 (0.014-0.063) | 0.945 (0.911-0.968) | 0.225 | 77113 |
| 2026-W40 | new week (report only) | Text only, templated removed (t = 0.8) | 77463 | 81.6% | 3 / 25 / 680 | 0.367 (0.352-0.383) | 0.009 (0.005-0.017) | 0.915 (0.870-0.945) | 0.200 | 54707 |
| 2026-W40 | new week (report only) | B5: text + same team + same CI class | 77463 | 78.4% | 3 / 26 / 645 | 0.367 (0.351-0.382) | 0.010 (0.006-0.018) | 0.916 (0.874-0.946) | 0.205 | 52585 |
| 2026-W41 | new week (report only) | S5 text only, all tickets (t = 0.8) | 91088 | 85.7% | 3 / 30 / 3352 | 0.370 (0.358-0.383) | 0.027 (0.005-0.132) | 0.978 (0.931-0.992) | 0.264 | 70663 |
| 2026-W41 | new week (report only) | Text only, templated removed (t = 0.8) | 64071 | 80.2% | 3 / 24 / 350 | 0.304 (0.285-0.323) | 0.005 (0.003-0.007) | 0.907 (0.855-0.946) | 0.222 | 44322 |
| 2026-W41 | new week (report only) | B5: text + same team + same CI class | 64071 | 76.5% | 3 / 25 / 337 | 0.289 (0.271-0.308) | 0.005 (0.004-0.008) | 0.909 (0.866-0.950) | 0.206 | 42155 |
### Text model splits
*Source: `artifacts/text_model.joblib` (modified 2026-10-12T01:16:29); `outputs/tuning/3_text_results.json` (modified 2026-10-12T01:00:33)*

| text_model.joblib metric | value |
|---|---|
| algorithm | Logistic Regression |
| n_labeled | 35,308 |
| n_hardware | 23,864 |
| test_auc | 0.9895 |
| test_f1_macro | 0.9637 |
| unseen_template_auc | 0.9886 |
| strict_template_auc | 0.9792 |
| unseen_template_f1_macro | 0.9530 |

Study 3 (v4): random-split AUC 0.9893; unseen-template AUC of the winner 0.9784 on 4,372 W37 tickets.

### Root cause (mode B, mode C) with baselines
**T33 - Root-cause significance** — *Source: `outputs/thesis/results/root_cause.md` (modified 2026-10-12T01:43:25)*

*Locked week 2026-W37; memory and models built from 2026-W35, 2026-W36 only. Methods = study 7 winners as deployed; baseline = list the causes in training-frequency order. Top-k: Wilson 95% CIs, exact McNemar test on the same tickets. Macro-F1: bootstrap CI and paired bootstrap p (2000).*

| mode | metric | n | model | baseline | diff | model right only | baseline right only | p | significant (p < 0.05) |
|---|---|---:|---|---|---|---:|---:|---|---:|
| New ticket (text, all root causes) | top-1 accuracy | 902 | 0.647 (0.616-0.678) | 0.414 (0.382-0.446) | +0.234 | 278.000 | 67.000 | 1.13e-31 | True |
| New ticket (text, all root causes) | top-3 accuracy | 902 | 0.890 (0.868-0.909) | 0.696 (0.665-0.725) | +0.194 | 214.000 | 39.000 | 1.98e-30 | True |
| New ticket (text, all root causes) | macro-F1 | 902 | 0.470 (0.428-0.503) | 0.053 | +0.416 |  |  | < 0.0005 | True |
| Alert (telemetry, device root causes) | top-1 accuracy | 342 | 0.421 (0.370-0.474) | 0.319 (0.272-0.370) | +0.102 | 55.000 | 20.000 | 6.49e-05 | True |
| Alert (telemetry, device root causes) | top-3 accuracy | 342 | 0.819 (0.774-0.856) | 0.801 (0.756-0.840) | +0.018 | 33.000 | 27.000 | 0.519 | False |
| Alert (telemetry, device root causes) | macro-F1 | 342 | 0.223 (0.182-0.264) | 0.081 | +0.143 |  |  | < 0.0005 | True |

- **New ticket (text, all root causes):** top-1 +23.4% (p = 1.13e-31), top-3 +19.4% (p = 1.98e-30), macro-F1 +0.416 (p = < 0.0005).
- **Alert (telemetry, device root causes):** top-1 +10.2% (p = 6.49e-05), top-3 +1.8% (p = 0.519), macro-F1 +0.143 (p = < 0.0005).
- Macro-F1 against a constant baseline is a weak test: the baseline always names one cause, so any method that names other causes sometimes gains macro-F1. Top-1 and top-3 are the fair comparisons for what an engineer sees.
**1. Root cause from a new ticket** — *Source: `outputs/thesis/results/text_eval.md` (modified 2026-10-12T03:29:44)*

Method chosen by study 7: Text Logistic Regression {'C': 3, 'class_weight': 'balanced'}. Memory = 2026-W35+2026-W36 tickets; 902 2026-W37 tickets with a known root cause scored once. Same path as `root_cause.md` (top-k accuracy and McNemar tests are there).

| metric | model | most-common-class baseline |
|---|---|---|
| macro precision | 0.473 (0.436-0.511) | 0.038 |
| macro recall | 0.484 (0.443-0.520) | 0.091 |
| macro F1 | 0.470 (0.428-0.503) | 0.053 |
| micro precision | 0.647 (0.615-0.677) | 0.414 |
| micro recall | 0.647 (0.615-0.677) | 0.414 |
| micro F1 | 0.647 (0.615-0.677) | 0.414 |

**Per class**

| class | support | predicted | precision | recall | F1 |
|---|---:|---:|---|---|---:|
| Access / account fix | 373 | 345 | 0.887 (0.849-0.916) | 0.820 (0.778-0.856) | 0.852 |
| Auto-cleared / monitoring | 25 | 20 | 1.000 (0.839-1.000) | 0.800 (0.609-0.911) | 0.889 |
| Disk cleanup | 9 | 1 | 0.000 (0.000-0.793) | 0.000 (0.000-0.299) | 0.000 |
| Driver / patch update | 13 | 14 | 0.286 (0.117-0.546) | 0.308 (0.127-0.576) | 0.296 |
| Hardware replaced / repaired | 109 | 109 | 0.752 (0.664-0.824) | 0.752 (0.664-0.824) | 0.752 |
| Known problem / workaround | 15 | 25 | 0.560 (0.371-0.733) | 0.933 (0.702-0.988) | 0.700 |
| Network fix | 46 | 35 | 0.543 (0.382-0.695) | 0.413 (0.283-0.557) | 0.469 |
| Other fix | 1 | 0 | - | 0.000 (0.000-0.793) | 0.000 |
| Restart / power cycle | 57 | 97 | 0.216 (0.146-0.308) | 0.368 (0.255-0.498) | 0.273 |
| Software fix / reinstall | 108 | 89 | 0.539 (0.436-0.639) | 0.444 (0.354-0.538) | 0.487 |
| User guidance / no fault | 146 | 167 | 0.419 (0.347-0.495) | 0.479 (0.400-0.560) | 0.447 |

**Confusion matrix** (rows = true cause, columns = predicted)

| index | Access | Auto-cleared | Disk cleanup | Driver | Hardware replaced | Known problem | Network fix | Other fix | Restart | Software fix | User guidance |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Access | 306 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 26 | 14 | 25 |
| Auto-cleared | 1 | 20 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| Disk cleanup | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 3 | 1 | 3 |
| Driver | 2 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 5 | 0 | 2 |
| Hardware replaced | 1 | 0 | 0 | 2 | 82 | 2 | 6 | 0 | 4 | 1 | 11 |
| Known problem | 0 | 0 | 0 | 0 | 0 | 14 | 1 | 0 | 0 | 0 | 0 |
| Network fix | 2 | 0 | 1 | 1 | 5 | 4 | 19 | 0 | 7 | 0 | 7 |
| Other fix | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| Restart | 1 | 0 | 0 | 3 | 4 | 3 | 5 | 0 | 21 | 7 | 13 |
| Software fix | 6 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 18 | 48 | 34 |
| User guidance | 26 | 0 | 0 | 2 | 13 | 2 | 3 | 0 | 12 | 18 | 70 |

## 6. Check C1: coverage only, and results restricted to coverage_days >= 14
*Source: `artifacts/training_set.parquet` (modified 2026-10-12T01:16:33); `artifacts/eval/w37_predictions.parquet` (modified 2026-10-12T01:17:25); `artifacts/eval/oof_predictions.parquet` (modified 2026-10-12T01:17:50); `artifacts/eval/m5_fresh_predictions.parquet` (modified 2026-10-12T11:13:30)*

Model = the production algorithm and settings (`config.PREDICTOR`, profile off) on two inputs only: `coverage_days` and the number of the 15 metrics with any value in the window (`<metric>_mean` not missing). Same folds as the reports (`ablation.selection_folds`). Fitted in memory for this check only; nothing saved. 'raw' = `coverage_days` itself used as the score. 95% CIs: bootstrap (1000).

| fold | rows | positives | coverage_days as score | model on coverage + n metrics | production model |
|---|---|---|---|---|---|
| 2026-W35 -> 2026-W36 | 5,940 | 129 | 0.495 (0.466-0.519) | 0.488 (0.458-0.514) | 0.695 (0.652-0.734) |
| 2026-W36 -> 2026-W35 | 3,176 | 93 | 0.512 (0.478-0.537) | 0.505 (0.470-0.534) | 0.710 (0.662-0.755) |
| 2026-W35+2026-W36 -> 2026-W37 | 4,537 | 131 | 0.513 (0.490-0.536) | 0.538 (0.512-0.565) | 0.683 (0.637-0.725) |

W37 rows matched to the training set by hashed key + reference date: 4,537 of 4,537.

| score | W37 all rows | W37 coverage_days >= 14 (4,336 rows, 128 positives) |
|---|---|---|
| production model (prob) | 0.683 (0.637-0.725) | 0.679 (0.632-0.725) |
| hardware-model rate | 0.698 (0.648-0.741) | 0.699 (0.650-0.743) |

DeLong p, model vs hardware-model rate, coverage >= 14: 0.3522.

Device-disjoint (M5 fresh-control test, devices neither model trained on), restricted by coverage in the current 28-day window. Rows rebuilt with the same deterministic cohort code and checked against the saved predictions: aligned = True.

| contrast | subset | rows | positives | current model | hardware-model rate | frozen model |
|---|---|---|---|---|---|---|
| vs fresh controls | all coverage | 9,443 | 397 | 0.769 (0.747-0.791) | 0.803 (0.782-0.824) | 0.604 (0.581-0.628) |
| vs fresh controls | coverage >= 14 | 9,327 | 395 | 0.769 (0.747-0.793) | 0.803 (0.782-0.824) | 0.604 (0.582-0.628) |
| vs other tickets + fresh controls | all coverage | 15,405 | 397 | 0.699 (0.675-0.722) | 0.718 (0.696-0.743) | 0.557 (0.532-0.582) |
| vs other tickets + fresh controls | coverage >= 14 | 15,183 | 395 | 0.698 (0.673-0.721) | 0.718 (0.696-0.739) | 0.557 (0.533-0.583) |

## 7. Check C2: saved mode-C model inputs and the extra-table reader
*Source: `artifacts/root_cause_memory.joblib` (modified 2026-10-12T01:23:57); `orion_ew/memory.py` (modified 2026-10-10T15:31:48); `orion_ew/ingest.py` (modified 2026-10-12T19:37:26); `artifacts/telemetry_extra.parquet` (modified 2026-10-04T21:28:40)*

| item | value |
|---|---|
| mode C config extra_groups | ['Application performance'] |
| mode C fitted model | HistGradientBoostingClassifier |
| mode C n_features_in_ | 135 |
| base telemetry features (len FEATURE_COLS) | 135 |
| app-performance metrics expected | ['app_crashing_apps', 'app_max_mem'] |
| app-performance features among the model inputs | No: n_features_in_ equals the base feature count |
| 'extra' in orion_ew/memory.py | only feedback cases (`feedback_cases`), no extra tables |
| extra-table reader (ingest_extra) file pattern | data/monthly_pull/*/<table>.jsonl |
| files it matches now | 24 files in ['orion_week_2026-W35', 'orion_week_2026-W36', 'orion_week_2026-W37'] |
| S0 option-A .jsonl.gz extra-table files it does not match | 88 |
| telemetry_extra.parquet coverage | 100,667 device-days, 2,781 devices, 2026-07-27 to 2026-09-13 |

So the study-7 decision (adopt Application performance) is not in the deployed mode C, and the extra tables it was chosen on come from the older weekly pulls (ticket devices, to 13 Sep), not the S0 pull.

## 8. MODEL_SELECTION_REGISTER: 10 Oct per-week counts
*Source: `docs/thesis/MODEL_SELECTION_REGISTER.json` (modified 2026-10-12T20:22:49); `docs/thesis/MODEL_SELECTION_REGISTER.md` (modified 2026-10-12T20:22:49); `docs/full_report/A01_architecture_and_data.md` (modified 2026-10-12T10:57:08)*

The register now carries the 10 Oct training-set counts per week and class, taken from `docs/full_report/A01_architecture_and_data.md` section 5.7, and was rebuilt (`scripts/build_selection_register.py`).

| week | device health | other ticket | clean control | total | device-health rate |
|---|---|---|---|---|---|
| 2026-W35 | 230 | 796 | 1,994 | 3,020 | 7.6% |
| 2026-W36 | 385 | 1,584 | 3,533 | 5,502 | 7.0% |
| 2026-W37 (locked) | 334 | 1,153 | 2,710 | 4,197 | 8.0% |
| Total | 949 | 3,533 | 8,237 | 12,719 | 7.5% |

## 9. Result files older than artifacts/model.joblib
model.joblib modified 2026-10-12T01:23:47. Scope: `outputs/thesis/results/`, `outputs/thesis/checks/`, `outputs/thesis/model_card.md`, `outputs/thesis/FROZEN_MODEL.md`, `outputs/RESULTS_CHANGELOG.md`, `outputs/monitoring/`, `outputs/tuning/` (top level), `artifacts/eval/`, `artifacts/model_card.json`.

| file | modified | note |
|---|---|---|
| outputs/tuning/run_root_cause.log | 2026-10-04T19:03:34 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/run.log | 2026-10-04T20:29:09 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/thesis/checks/weekday_check.md | 2026-10-09T12:11:01 | T08-T11 audit (not rerun in v4) |
| outputs/thesis/checks/calibration_fit.md | 2026-10-09T12:11:01 | T08-T11 audit (not rerun in v4) |
| outputs/thesis/checks/text_split.md | 2026-10-09T12:11:21 | T08-T11 audit (not rerun in v4) |
| outputs/thesis/checks/sampling.md | 2026-10-09T13:29:07 | T08-T11 audit (not rerun in v4) |
| outputs/thesis/results/s1_log_templates.md | 2026-10-10T08:56:31 | S1 was not rerun in v4 (label-free; raw logs unchanged) |
| artifacts/eval/b8_daily_scores.parquet | 2026-10-11T18:10:44 | old B8 cache; no longer read (B8 now reads b8_daily_scores_v4b.parquet) |
| outputs/tuning/1_windows_results.json | 2026-10-12T00:48:20 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/2_predictor_detailed.txt | 2026-10-12T00:59:18 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/2_predictor_results.json | 2026-10-12T00:59:18 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/9_onset_results.json | 2026-10-12T00:59:39 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/10_profile_results.json | 2026-10-12T00:59:46 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/3_text_detailed.txt | 2026-10-12T01:00:33 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/3_text_results.json | 2026-10-12T01:00:33 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/4_kg_results.json | 2026-10-12T01:00:38 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/5_fusion_detailed.txt | 2026-10-12T01:00:55 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/5_fusion_results.json | 2026-10-12T01:00:55 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/7_root_cause_detailed.txt | 2026-10-12T01:09:46 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/7_root_cause_results.json | 2026-10-12T01:09:46 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/8_calibration_results.json | 2026-10-12T01:10:06 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/1_windows_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/2_predictor_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/3_text_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/4_kg_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/5_fusion_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/7_root_cause_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/8_calibration_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/9_onset_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/10_profile_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/11_significance_summary.txt | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/11_significance_results.json | 2026-10-12T01:13:53 | tuning output (tuning runs before the pipeline trains model.joblib) |
| outputs/tuning/6_final_summary.txt | 2026-10-12T01:14:00 | tuning output (tuning runs before the pipeline trains model.joblib) |
| artifacts/eval/w37_predictions.parquet | 2026-10-12T01:17:25 | written by the same pipeline model step that saved model.joblib (exports come before the final save) |
| artifacts/eval/oof_predictions.parquet | 2026-10-12T01:17:50 | same as above |

## Appendix: tuning winners (v4), as recorded in the register
*Source: `docs/thesis/MODEL_SELECTION_REGISTER.json` (modified 2026-10-12T20:22:49)*

Taken from `MODEL_SELECTION_REGISTER.json` (not recomputed); grids, leaderboards, runners-up and study-11 ties are in `docs/thesis/MODEL_SELECTION_REGISTER.md`.

| task | winner (v4) |
|---|---|
| 1_window | {"lookback": 30, "min_coverage": 3} |
| 2_predictor | {"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": 10, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}} |
| 9_onset | {"onset": false} |
| 10_profile | {"profile": false} |
| 8_calibration | {"method": "platt", "tiers": "cumulative"} |
| 3_text | {"algorithm": "Logistic Regression", "params": {"clf__C": 3, "clf__class_weight": null, "tfidf__min_df": 1, "tfidf__ngram_range": [1, 2], "tfidf__sublinear_tf": true}} |
| 5_fusion | {"method": "Text only (Signal A)", "description": "Text only (Signal A)"} |
| 7_root_cause | {"B": "Text Logistic Regression {'C': 3, 'class_weight': 'balanced'}", "Cd": "Random-forest proximity (min leaf 5) / k=10 / similarity / prior \u03bb=0.2"} |
| 4_kg | {"method": "cases", "symptom_pct": 80, "min_support": 30, "scoring": "lift_log_support", "k": 30} |

## Files read

- `artifacts/devices.parquet` (modified 2026-10-10T13:19:55)
- `artifacts/eval/b8_daily_scores.parquet` (modified 2026-10-11T18:10:44)
- `artifacts/eval/m5_fresh_predictions.parquet` (modified 2026-10-12T11:13:30)
- `artifacts/eval/oof_predictions.parquet` (modified 2026-10-12T01:17:50)
- `artifacts/eval/w37_predictions.parquet` (modified 2026-10-12T01:17:25)
- `artifacts/frozen/2026-09-13/model.joblib` (modified 2026-10-09T16:02:12)
- `artifacts/incidents.parquet` (modified 2026-10-12T01:16:22)
- `artifacts/model.joblib` (modified 2026-10-12T01:23:47)
- `artifacts/model_card.json` (modified 2026-10-12T02:25:14)
- `artifacts/root_cause_memory.joblib` (modified 2026-10-12T01:23:57)
- `artifacts/telemetry_extra.parquet` (modified 2026-10-04T21:28:40)
- `artifacts/text_model.joblib` (modified 2026-10-12T01:16:29)
- `artifacts/training_set.parquet` (modified 2026-10-12T01:16:33)
- `artifacts/tuned_params.json` (modified 2026-10-12T01:14:00)
- `docs/full_report/A01_architecture_and_data.md` (modified 2026-10-12T10:57:08)
- `docs/thesis/MODEL_SELECTION_REGISTER.json` (modified 2026-10-12T20:22:49)
- `docs/thesis/MODEL_SELECTION_REGISTER.md` (modified 2026-10-12T20:22:49)
- `orion_ew/config.py` (modified 2026-10-12T19:37:26)
- `orion_ew/ingest.py` (modified 2026-10-12T19:37:26)
- `orion_ew/labels.py` (modified 2026-10-12T10:57:07)
- `orion_ew/memory.py` (modified 2026-10-10T15:31:48)
- `outputs/thesis/checks/calibration_fit.md` (modified 2026-10-09T12:11:01)
- `outputs/thesis/checks/sampling.md` (modified 2026-10-09T13:29:07)
- `outputs/thesis/checks/text_split.md` (modified 2026-10-09T12:11:21)
- `outputs/thesis/checks/weekday_check.md` (modified 2026-10-09T12:11:01)
- `outputs/thesis/results/b1_anomaly_fusion.md` (modified 2026-10-12T03:24:34)
- `outputs/thesis/results/b4_kg_stats.md` (modified 2026-10-12T06:16:21)
- `outputs/thesis/results/backtest.md` (modified 2026-10-12T02:19:42)
- `outputs/thesis/results/capacity.csv` (modified 2026-10-12T01:30:32)
- `outputs/thesis/results/d10_d11_negatives.md` (modified 2026-10-12T06:17:03)
- `outputs/thesis/results/fleet_new_weeks.md` (modified 2026-10-12T11:16:57)
- `outputs/thesis/results/grouping.md` (modified 2026-10-12T03:02:20)
- `outputs/thesis/results/grouping_duplicates.md` (modified 2026-10-12T03:25:39)
- `outputs/thesis/results/kg.md` (modified 2026-10-12T06:16:21)
- `outputs/thesis/results/lead_time.csv` (modified 2026-10-12T01:34:23)
- `outputs/thesis/results/m1_beyond_device_type.md` (modified 2026-10-12T03:14:08)
- `outputs/thesis/results/m3_linkability.md` (modified 2026-10-12T03:15:47)
- `outputs/thesis/results/m5_frozen_new_weeks.md` (modified 2026-10-12T11:14:38)
- `outputs/thesis/results/m8_error_analysis.md` (modified 2026-10-12T03:16:23)
- `outputs/thesis/results/outcomes.md` (modified 2026-10-12T11:19:14)
- `outputs/thesis/results/root_cause.md` (modified 2026-10-12T01:43:25)
- `outputs/thesis/results/rq1_core.json` (modified 2026-10-12T02:24:32)
- `outputs/thesis/results/s1_log_templates.md` (modified 2026-10-10T08:56:31)
- `outputs/thesis/results/s2_b3_sections.md` (modified 2026-10-12T06:10:32)
- `outputs/thesis/results/s2_log_anomaly.md` (modified 2026-10-12T06:10:32)
- `outputs/thesis/results/s3_fusion.md` (modified 2026-10-12T02:46:50)
- `outputs/thesis/results/s3_fusion_prospective.md` (modified 2026-10-12T11:22:33)
- `outputs/thesis/results/s4_kg_impact.md` (modified 2026-10-12T06:16:21)
- `outputs/thesis/results/text_eval.md` (modified 2026-10-12T03:29:44)
- `outputs/tuning/10_profile_results.json` (modified 2026-10-12T00:59:46)
- `outputs/tuning/10_profile_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/11_significance_results.json` (modified 2026-10-12T01:13:53)
- `outputs/tuning/11_significance_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/1_windows_results.json` (modified 2026-10-12T00:48:20)
- `outputs/tuning/1_windows_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/2_predictor_detailed.txt` (modified 2026-10-12T00:59:18)
- `outputs/tuning/2_predictor_results.json` (modified 2026-10-12T00:59:18)
- `outputs/tuning/2_predictor_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/3_text_detailed.txt` (modified 2026-10-12T01:00:33)
- `outputs/tuning/3_text_results.json` (modified 2026-10-12T01:00:33)
- `outputs/tuning/3_text_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/4_kg_results.json` (modified 2026-10-12T01:00:38)
- `outputs/tuning/4_kg_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/5_fusion_detailed.txt` (modified 2026-10-12T01:00:55)
- `outputs/tuning/5_fusion_results.json` (modified 2026-10-12T01:00:55)
- `outputs/tuning/5_fusion_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/6_final_summary.txt` (modified 2026-10-12T01:14:00)
- `outputs/tuning/7_root_cause_detailed.txt` (modified 2026-10-12T01:09:46)
- `outputs/tuning/7_root_cause_results.json` (modified 2026-10-12T01:09:46)
- `outputs/tuning/7_root_cause_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/8_calibration_results.json` (modified 2026-10-12T01:10:06)
- `outputs/tuning/8_calibration_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/9_onset_results.json` (modified 2026-10-12T00:59:39)
- `outputs/tuning/9_onset_summary.txt` (modified 2026-10-12T01:13:53)
- `outputs/tuning/run.log` (modified 2026-10-04T20:29:09)
- `outputs/tuning/run_root_cause.log` (modified 2026-10-04T19:03:34)

Privacy scan of this file: 0 hostname, 0 serial, 0 ticket-number matches.
