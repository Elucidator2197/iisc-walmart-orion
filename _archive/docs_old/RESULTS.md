# Results

*Generated 2026-10-23 22:00 by `scripts/write_results.py` from saved files. v6 (served) below; v5, v5.1 and v5.3 in [RESULTS_v5.md](RESULTS_v5.md); every setting tried in [thesis/MENTOR_SETTINGS.md](thesis/MENTOR_SETTINGS.md); every study in [thesis/STUDIES.md](thesis/STUDIES.md); decisions in [DECISIONS.md](DECISIONS.md).*

## v6: the uniform fleet (served from 23 Oct)

### Population and examples

- One download of every monitored PC (fleet_uniform); population: Windows desktops and laptops, 303,299 PCs (out: {'Mac': 39996, 'virtual machine': 29380, 'chassis type not among store PCs': 1086, 'not Windows': 113, 'ambiguous name (case variants with disjoint serials)': 10}).
- Training examples W35-W39: 38,828 (every device-health case + >= 50 others per case; sample_weight = 1 / rate); cases by ticket link: {'text name': 325, 'serial': 284, 'full name': 173}.
- Source: `reports/v6/population.json` (2026-10-23 17:46).

### Model

- Random Forest `{"clf__class_weight": "balanced", "clf__max_depth": null, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}`, window {'lookback': 45, 'min_coverage': 7}, missing readings count as missing, calibration {'method': 'logit', 'tiers': 'cumulative'}; fold mean 0.7638 (v4's settings 0.7573, v5.3's 0.7578, PC-model baseline 0.7281 on the same folds). Frozen `models/v6/2026-10-23/` (MANIFEST.md with sha256).
- Not adopted on the folds: any add-on group, own-normal z-scores, the PC-model rate input, a visible-types-only model (every type is visible), survival models (classifier concordance 0.771 >= random survival forest 0.767 > Cox 0.707). Details: [thesis/STUDIES.md](thesis/STUDIES.md).

### Locked test W40-W41 and live check W42-W43 (scored once; known problems left out)

ROC-AUC with 95% intervals (stratified bootstrap: 200 resamples above 50,000 rows, else 1,000); paired DeLong p-values against v6.

| group | n | device health | v6 | v5.3 | v4 | PC-model baseline | p v6 vs v5.3 | p v6 vs v4 | p v6 vs baseline |
|---|---:|---:|---|---|---|---|---:|---:|---:|
| locked test W40-W41: all PCs | 177,862 | 156 | 0.733 (0.693-0.777) | 0.699 (0.657-0.736) | 0.608 (0.567-0.643) | 0.715 (0.674-0.759) | 0.013 | 2e-08 | 0.43 |
| locked test W40-W41: unseen PCs | 140,780 | 108 | 0.731 (0.683-0.777) | 0.706 (0.666-0.751) | 0.603 (0.548-0.649) | 0.699 (0.646-0.748) | 0.16 | 3.5e-06 | 0.24 |
| locked test W40-W41: all PCs vs clean negatives | 175,987 | 156 | 0.734 (0.693-0.773) | 0.700 (0.658-0.734) | 0.609 (0.563-0.641) | 0.716 (0.678-0.752) | 0.013 | 2e-08 | 0.43 |
| live check W42-W43: all PCs | 175,519 | 138 | 0.812 (0.782-0.837) | 0.715 (0.680-0.754) | 0.629 (0.588-0.667) | 0.751 (0.706-0.785) | 1.7e-07 | 3.4e-15 | 0.0011 |
| live check W42-W43: unseen PCs | 138,559 | 105 | 0.815 (0.781-0.846) | 0.713 (0.664-0.756) | 0.613 (0.576-0.653) | 0.734 (0.690-0.779) | 1.2e-06 | 1e-13 | 0.00033 |
| live check W42-W43: all PCs vs clean negatives | 174,108 | 138 | 0.813 (0.775-0.841) | 0.716 (0.674-0.760) | 0.630 (0.594-0.673) | 0.752 (0.707-0.789) | 1.6e-07 | 3.4e-15 | 0.0011 |
| locked test W40-W41: inside the sep_incident_pull pull (device health vs other tickets) | 24 | 3 | 0.841 (0.524-1.000) | 0.950 (0.850-1.000) | 0.750 (0.500-0.950) | 0.714 (0.508-0.889) | 0.53 | 0.5 | 0.53 |
| locked test W40-W41: inside the option_a_topup pull (device health vs other tickets) | 925 | 48 | 0.561 (0.484-0.636) | 0.625 (0.542-0.707) | 0.577 (0.489-0.652) | 0.541 (0.470-0.614) | 0.034 | 0.58 | 0.68 |
| live check W42-W43: inside the option_a_topup pull (device health vs other tickets) | 35 | 1 | 0.559 (0.382-0.735) | 0.500 (0.353-0.676) | 0.912 (0.794-1.000) | 0.338 (0.191-0.485) | 0 | 0 | 0 |
| locked test W40-W41: never-store PCs | 163,990 | 1 | 0.759 (0.757-0.761) | 0.676 (0.674-0.678) | 0.756 (0.753-0.758) | 0.410 (0.408-0.412) | 0 | 0 | 0 |
| locked test W40-W41: never-store PCs, unseen | 131,040 | 1 | 0.757 (0.755-0.759) | 0.676 (0.673-0.678) | 0.755 (0.753-0.757) | 0.409 (0.407-0.412) | 0 | 0 | 0 |
| locked test W40-W41: store PCs | 13,872 | 155 | 0.682 (0.639-0.726) | 0.655 (0.611-0.697) | 0.561 (0.520-0.599) | 0.662 (0.620-0.706) | 0.05 | 2e-07 | 0.39 |
| live check W42-W43: never-store PCs | 162,268 | 3 | 0.703 (0.515-0.931) | 0.497 (0.056-0.938) | 0.411 (0.033-0.790) | 0.655 (0.549-0.834) | 0.33 | 0.11 | 0.24 |
| live check W42-W43: never-store PCs, unseen | 129,675 | 3 | 0.701 (0.513-0.930) | 0.497 (0.056-0.938) | 0.411 (0.033-0.790) | 0.654 (0.547-0.832) | 0.33 | 0.11 | 0.24 |
| live check W42-W43: store PCs | 13,251 | 135 | 0.770 (0.733-0.801) | 0.679 (0.636-0.719) | 0.594 (0.553-0.631) | 0.702 (0.658-0.742) | 4.4e-06 | 1e-12 | 0.00072 |

Source: `reports/v6/locked_test/2026-10-23/results.json` (2026-10-23 19:54). 'never-store PCs' = PCs in no earlier pull; 'store PCs' = PCs in any earlier pull (data/daily/pcs.parquet). Rows with fewer than 10 device-health cases (never-store PCs, inside the ticket-selected pulls in the live check) have no meaningful intervals or p-values (a bootstrap of 1-3 cases; p printed as 0).

### Why there is no clean 'never looked at' estimate

Every PC with a ticket up to 22 Oct had been pulled before (option_a's ticket devices, the top-up, new_pcs / text_pcs), so PCs never pulled before are almost only PCs without tickets: 1 device-health case in the locked test and 3 in the live check among ~164,000 such PCs. Splitting by pull history conditions on the outcome (new_pcs / text_pcs were pulled because of October tickets). The fleet-wide rows above (one uniform download, labels from complete ticket pulls) are the cleanest estimate.

| group (pull history) | examples | device health | v6 | v5.3 | v4 | PC-model baseline |
|---|---:|---:|---:|---:|---:|---:|
| locked test W40-W41: fresh controls | 5,079 | 2 | 0.6007 | 0.3426 | 0.195 | 0.95 |
| locked test W40-W41: never pulled before | 163,990 | 1 | 0.759 | 0.6759 | 0.7556 | 0.4101 |
| locked test W40-W41: new_pcs / text_pcs (pulled for Oct tickets) | 1,526 | 76 | 0.6026 | 0.5706 | 0.4009 | 0.5596 |
| locked test W40-W41: uniform store pulls | 7,267 | 77 | 0.6501 | 0.6485 | 0.6391 | 0.621 |
| live check W42-W43: fresh controls | 5,105 | 3 | 0.656 | 0.5345 | 0.5061 | 0.6325 |
| live check W42-W43: never pulled before | 162,268 | 3 | 0.7026 | 0.497 | 0.411 | 0.6546 |
| live check W42-W43: new_pcs / text_pcs (pulled for Oct tickets) | 1,440 | 122 | 0.6546 | 0.6094 | 0.523 | 0.5686 |
| live check W42-W43: uniform store pulls | 6,706 | 10 | 0.7704 | 0.6761 | 0.7239 | 0.6943 |

Source: `reports/v6/locked_test_by_pull_history.json` (2026-10-23 19:55).

### The alert list on the test weeks (weekly list of 50, Mondays, 14-day horizon)

| period | model | lists | hits | precision | recall | lift | precision (any ticket) | median warning (days) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| locked test W40-W41 | v6 | 2 | 2 | 0.020 | 0.0036 | 20.4 | 0.020 | 8.0 |
| locked test W40-W41 | pc_model_baseline | 2 | 1 | 0.010 | 0.0017 | 10.2 | 0.060 | 8.0 |
| live check W42-W43 | v6 | 2 | 1 | 0.010 | 0.0025 | 23.5 | 0.010 | 3.0 |
| live check W42-W43 | pc_model_baseline | 2 | 1 | 0.010 | 0.0025 | 23.5 | 0.030 | 1.0 |

W43's list (19 Oct) has a 2-day horizon (tickets to 21 Oct). Source: `reports/v6/test_list_design.json` (2026-10-23 20:00).

### List design chosen on the folds

weekly (Monday list, kept 7 days), 50 PCs, 14-day horizon: precision 0.025, lift 30.7, median warning 6.0 days, 7.0 false alarms a day (best precision among designs whose median warning is >= 3 days). High = top 10, Elevated = next 40 (`configs/serving.yaml`). Source: `reports/v6/studies/list_design.json` (2026-10-23 19:36).

### Daily scoring, 21 Oct

`{"window_end": "2026-10-21", "list_day": "2026-10-19", "list_cadence": "weekly", "scored": 286920, "tiers": {"Normal": 286870, "Elevated": 40, "High": 10}, "model_folder": "models/v6/2026-10-23", "model_version": "v6"}`

Source: `reports/v6/daily_summary.json` (2026-10-23 20:03).

### Alert explanations

`{"window_end": "2026-10-21", "alerts_explained": 50, "with_reasons": 50, "with_pattern": 49, "disk_issue": 50, "shapley_mean_se": 0.003239074673546038, "background_risk": 0.015274890991723255, "most_common_top_reason": {"Disk used": 30, "Disk free": 17, "Performance score": 2, "Uptime": 1}}`

Source: `reports/v6/alert_explanations_summary.json` (2026-10-23 20:07).

### Reproduction run

`{"examples": {"v6_rows": 38828, "v6r_training_rows": 38828, "in_both": 38828, "only_v6": 0, "only_v6r": 0, "labels_equal": true, "inputs_equal": true, "max_abs_input_difference": 0.0}, "tuning": {"v6_run": "outputs/tuning_v6/runs/2026-10-23", "v6r_run": "outputs/tuning_v6r_2026-10-23/runs/2026-10-23", "1_windows": {"decision_equal": true, "v6": {"lookback": 45, "min_coverage": 7}, "v6r": {"lookback": 45, "min_coverage": 7}}, "2_predictor": {"decision_equal": true, "v6": {"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": null, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}, "missing": "donor"}, "v6r": {"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": null, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}, "missing": "donor"}}, "9_onset": {"decision_equal": true, "v6": {"onset": false}, "v6r": {"onset": false}}, "10_profile": {"decision_equal": true, "v6": {"profile": false}, "v6r": {"profile": false}}, "8_calibration": {"decision_equal": true, "v6": {"method": "logit", "tiers": "cumulative"}, "v6r": {"method": "logit", "tiers": "cumulative"}}, "best_cv_auc_max_difference": 1.0373651329054212e-06, "best_cv_auc_per_family": {"Baseline (most frequent)": [0.5, 0.5], "Gaussian NB": [0.6466853270732977, 0.6466853270732977], "Logistic Regression": [0.7200759380829549, 0.7200769754480878], "Linear SVM": [0.7080983599872214, 0.708098`

Source: `reports/v6/reproduction.json` (2026-10-23 21:59).

### Monitoring

# v5 monitoring (2026-10-21)

Model `models/v6/2026-10-23`. Score PSI training -> latest day: **0.121** (WATCH; > 0.10 watch, > 0.25 alert).

Top input drift (PSI):

```
              feature      psi   status
      crash_count_max 1.315821  shifted
      crash_count_std 0.910558  shifted
   event_appcrash_max 0.773296  shifted
   event_appcrash_std 0.740973  shifted
event_netoutage_slope 0.686807  shifted
 event_netoutage_mean 0.588332  shifted
    crash_count_cusum 0.346869  shifted
    crash_count_slope 0.339698  shifted
     crash_count_mean 0.338540  shifted
  event_netoutage_max 0.297910  shifted
event_netoutage_cusum 0.263659  shifted
         uptime_first 0.256530  shifted
      event_total_max 0.247716 moderate
 event_appcrash_slope 0.242879 moderate
       disk_pct_slope 0.225084 moderate
```


Source: `reports/v6/monitoring/MONITORING.md` (2026-10-23 20:09).

