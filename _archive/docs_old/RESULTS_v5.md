# Results v5

*Generated 2026-10-23 22:00 by `scripts/v5_report.py` from saved files only. Every number names its source file and that file's modified time. v5.3 (served) comes first, then v5.1 (store PCs only), then v5's sections, with v4 beside v5 where both exist.*

## v5.3: missing readings count as missing; window contest with Extra Trees (23 Oct)

**Served model: v5.3** (`SERVING_VERSION: v5.3`). Choices on the 4 clean forward folds (store PCs); the locked test and live check scored once at the end. Disclosure as for v5.1: the locked test had been looked at before (smoke harness, v5 scoring, v5.1 scoring and the 8b store-PC split), so v5.3's test numbers are a confirmation check, not an untouched estimate.

### Data catalogue

Every raw table and column, with pulls, weeks, coverage per week and use: [DATA_CATALOG.md](DATA_CATALOG.md) (numbers in [data_catalog_columns.csv](data_catalog_columns.csv)). Unused Orion columns with values in every store pull and week: `country`, `device_role_type`, `domain` (device_daily_detail); in every pull including new_pcs / text_pcs / fresh controls: only `application_vendor`.

### Which inputs give the store sub-pull away (healthy training examples, quick check model)

| pair | as built | missing as missing | + cpu_queue, mem_pressure left out | top readings as built |
|---|---:|---:|---:|---|
| option_a_topup vs sep_incident_pull | 0.7390 | 0.7323 | 0.7296 | crash_count +0.070, cpu_queue +0.035, disk_pct +0.028, disk_free +0.022 |
| option_a vs sep_controls | 0.8402 | 0.8379 | 0.8386 | cpu_queue +0.103, disk_free +0.025, event_netlat +0.020, event_netoutage +0.019 |
| option_a_topup vs sep_controls | 0.7717 | 0.7698 | 0.7680 | cpu_queue +0.074, disk_free +0.025, event_netlat +0.018, uptime +0.013 |
| option_a vs sep_incident_pull | 0.7384 | 0.7362 | 0.7328 | cpu_queue +0.048, disk_free +0.029, event_netlat +0.019, mem_util +0.017 |
| option_a vs option_a_topup | 0.7124 | 0.7036 | 0.6952 | cpu_queue +0.056, disk_pct +0.032, crash_count +0.021, event_netlat +0.019 |
| sep_controls vs sep_incident_pull | 0.7379 | 0.7384 | 0.7416 | crash_count +0.030, event_netlat +0.026, disk_pct +0.022, disk_free +0.015 |
| **mean** | 0.7566 | 0.7530 | 0.7510 | |

Share of examples with a reading missing for the whole window, per sub-pull (collection differences have a large spread):

| reading | option_a | option_a_topup | sep_controls | sep_incident_pull | spread |
|---|---:|---:|---:|---:|---:|
| perf_score | 0.034 | 0.035 | 0.031 | 0.026 | 0.010 |
| cpu_util | 0.028 | 0.027 | 0.026 | 0.023 | 0.004 |
| cpu_kernel | 0.028 | 0.028 | 0.026 | 0.024 | 0.004 |
| cpu_queue | 0.411 | 0.398 | 0.162 | 0.328 | 0.248 |
| mem_util | 0.029 | 0.027 | 0.027 | 0.022 | 0.007 |
| mem_pressure | 0.621 | 0.632 | 0.876 | 0.705 | 0.255 |
| disk_pct | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| disk_free | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| uptime | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| event_total | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| event_netlat | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| event_appcrash | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| event_mem | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| event_netoutage | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| crash_count | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

- **Collection differences:** `cpu_queue` (no values anywhere in W31-W32; missing share 0.16-0.41 by pull after) and `mem_pressure` (0.62-0.88); missing CPU readings in every pull (~3%) scored as risk under median imputation. **Fix:** a reading missing for the whole window is filled from random training PCs that have it, and scoring averages 5 fills (`models.estimators.MissingAsMissing`); leaving the two readings out lowered the clean fold mean (0.6495 vs 0.6566) and was not adopted.
- **Real population differences** remain: free disk (median 320 GB option_a vs 158 GB sep_controls), disk used, network-outage / latency event days, crashes per crash day (crash days 0.23-0.25 in every pull). The pull check barely moves (0.757 -> 0.753 -> 0.751): the sub-pulls are different fleets of PCs.
- Sources: `reports/v5.3/pull_check.json` (2026-10-23 11:07), `reports/v5.3/drop_collection_readings.json` (2026-10-23 11:09).

### Inside one pull, where the pull cannot help (forward folds W36 / W37 / W38 / W39)

Device-health examples against examples with other tickets, inside the ticket-PC pull (sep_incident_pull) and inside option_a_topup (also selected only by tickets); models trained on all store rows of the earlier weeks. `-` = no device-health or no other-ticket example in that week.

| settings | inside sep_incident_pull (folds) | mean* | PC-model baseline* | inside option_a_topup (folds) | mean* | baseline* | all store PCs |
|---|---|---:|---:|---|---:|---:|---:|
| v5.3 settings | 0.629 / 0.466 / - / - | 0.5473 | 0.5040 | - / 0.120 / 0.689 / 0.654 | 0.6715 | 0.6445 | 0.6566 |
| v5.1 settings | 0.630 / 0.459 / - / - | 0.5448 | 0.5040 | - / 0.040 / 0.690 / 0.642 | 0.6663 | 0.6445 | 0.6535 |
| v4 settings | 0.613 / 0.476 / - / - | 0.5446 | 0.5040 | - / 0.000 / 0.660 / 0.641 | 0.6505 | 0.6445 | 0.6518 |

Means over the folds with at least 10 device-health and 10 other-ticket examples (sep_incident_pull: W36+W37; option_a_topup: W38+W39); the other folds have 0-5 cases (`reports/v5.3/within_pull_counts.json`). Inside sep_incident_pull the models are barely above chance (0.54-0.55, PC-model baseline 0.50); inside option_a_topup they reach 0.65-0.67 against 0.65 for the baseline. Source: `reports/v5.3/within_pull_folds.json` (2026-10-23 11:11).

### Window contest with Extra Trees and Random Forest (clean folds, 135 inputs)

| window / min days | Extra Trees | Extra Trees, missing as missing | Random Forest | Random Forest, missing as missing |
|---|---:|---:|---:|---:|
| 14 / 3 | 0.6450 | 0.6476 | 0.6409 | 0.6410 |
| 14 / 7 | 0.6476 | 0.6499 | 0.6457 | 0.6442 |
| 30 / 3 | 0.6535 | 0.6566 | 0.6518 | 0.6519 |
| 30 / 7 | 0.6562 | 0.6540 | 0.6523 | 0.6492 |
| 45 / 3 | 0.6466 | 0.6508 | 0.6488 | 0.6468 |
| 45 / 7 | 0.6558 | 0.6560 | 0.6526 | 0.6453 |

Best: Extra Trees, 30 / 3, missing as missing: 0.6566 (0.6514 / 0.5917 / 0.7209 / 0.6622); every fold in docs/thesis/MENTOR_SETTINGS.md. Source: `reports/v5.3/windows.json` (2026-10-23 11:05).

### Unused columns as one add-on group

`country`, `device_role_type`, `domain` (category codes, latest value before the window end; {'country': 8, 'device_role_type': 8, 'domain': 17} distinct values; has data for every example in every pull): mean gain +0.0128 (3/4 weeks), with the sub-pull known +0.0053: **not kept** (+0.02 rule). Source: `reports/v5.3/addon_unused_columns.json` (2026-10-23 11:04).

### Serving decision (folds, before the test)

v5.3 clean fold mean 0.6566 vs v5.1 0.6535: **serve v5.3** (decided 2026-10-23T11:11:14). Frozen model `models/v5.3/` (MANIFEST.md with sha256): Extra Trees, 2,000 trees, 30 / 3 window, 135 inputs, missing as missing, Platt. Source: `reports/v5.3/serving_decision.json` (2026-10-23 11:11).

### Locked test W40-W41, live check W42-W43 (store PCs, known problems left out; scored once)

| group | n | device health | v5.3 | v5.1 | v5 | v4 | PC-model baseline | p vs v5.1 | p vs v4 | p vs baseline |
|---|---:|---:|---|---|---|---|---|---:|---:|---:|
| locked test W40-W41: all PCs | 17,372 | 202 | 0.618 (0.579-0.657) | 0.619 (0.578-0.657) | 0.579 (0.539-0.617) | 0.613 (0.576-0.650) | 0.633 (0.593-0.674) | 0.9062 | 0.7356 | 0.4381 |
| locked test W40-W41: unseen PCs | 5,843 | 83 | 0.639 (0.583-0.696) | 0.633 (0.577-0.691) | 0.556 (0.500-0.610) | 0.672 (0.620-0.724) | 0.651 (0.590-0.710) | 0.2541 | 0.1349 | 0.6772 |
| locked test W40-W41: all PCs vs clean negatives | 14,228 | 202 | 0.629 (0.589-0.665) | 0.629 (0.588-0.665) | 0.577 (0.541-0.614) | 0.633 (0.597-0.670) | 0.645 (0.611-0.682) | 0.9969 | 0.7538 | 0.3848 |
| live check W42-W43: all PCs | 17,231 | 35 | 0.662 (0.582-0.739) | 0.668 (0.588-0.746) | 0.634 (0.553-0.706) | 0.654 (0.576-0.735) | 0.660 (0.578-0.731) | 0.4552 | 0.8170 | 0.9669 |
| live check W42-W43: unseen PCs | 4,643 | 6 | 0.603 (0.432-0.748) | 0.608 (0.415-0.765) | 0.622 (0.402-0.798) | 0.596 (0.448-0.756) | 0.571 (0.338-0.773) | 0.7479 | 0.9116 | 0.8412 |
| live check W42-W43: all PCs vs clean negatives | 16,742 | 35 | 0.665 (0.587-0.744) | 0.671 (0.589-0.751) | 0.635 (0.552-0.715) | 0.658 (0.581-0.735) | 0.662 (0.584-0.739) | 0.4671 | 0.8429 | 0.9556 |
| locked test W40-W41: inside the sep_incident_pull pull (device health vs other tickets) | 133 | 5 | 0.741 (0.497-0.952) | 0.719 (0.470-0.942) | 0.698 (0.416-0.918) | 0.553 (0.320-0.803) | 0.724 (0.449-0.909) | 0.1088 | 0.3032 | 0.8287 |
| locked test W40-W41: inside the option_a_topup pull (device health vs other tickets) | 2,396 | 135 | 0.590 (0.539-0.639) | 0.588 (0.538-0.636) | 0.587 (0.537-0.638) | 0.553 (0.504-0.598) | 0.590 (0.539-0.637) | 0.6900 | 0.0950 | 0.9995 |
| live check W42-W43: inside the sep_incident_pull pull (device health vs other tickets) | 86 | 5 | 0.578 (0.390-0.795) | 0.578 (0.397-0.798) | 0.664 (0.526-0.805) | 0.479 (0.284-0.672) | 0.706 (0.500-0.890) | 1.0000 | 0.4805 | 0.4693 |
| live check W42-W43: inside the option_a_topup pull (device health vs other tickets) | 182 | 5 | 0.734 (0.452-0.947) | 0.714 (0.423-0.936) | 0.563 (0.275-0.816) | 0.741 (0.547-0.895) | 0.465 (0.355-0.574) | 0.0248 | 0.9496 | 0.0516 |
| fresh-PC test W40-W41 (unseen positives vs fresh-control negatives) | 9,380 | 83 | 0.675 (0.622-0.724) | 0.669 (0.614-0.721) | 0.558 (0.512-0.609) | 0.727 (0.672-0.776) | 0.697 (0.631-0.754) | 0.1712 | 0.0122 | 0.4300 |

Fresh-PC test: its negatives come from a separate pull (pull caveat). Source: `reports/v5.3/locked_test/2026-10-23/results.json` (2026-10-23 11:15).

### Ticket side (served model's run)

`{"train": "tickets opened up to 2026-09-27 (W35-W39)", "score": "tickets opened 28 Sep - 11 Oct (W40-W41)", "labels": {"text_model": "fix-based hardware root cause (resolution_target: hardware fix = 1, software / access fix = 0); store-device and physical-damage hardware work count as hardware", "likely_fix": "fix category (resolution, Unresolved left out)", "similar_tickets": "no training label; scored on same fix category of the top 3", "duplicate_groups": "no label; scored on ServiceNow parent-incident pairs"}, "text_model": {"config": {"algorithm": "Ridge", "params": {"clf__alpha": 3.0, "tfidf__min_df": 3, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}}, "train_tickets": 68951, "train_hardware": 45860, "score_tickets": 25762, "roc_auc": 0.9849120873375903, "ci": [0.9831731480903343, 0.9865463070813792]}, "likely_fix": {"classes": 11, "train_tickets": 191789, "score_tickets": 83579, "macro_f1": 0.5564595534599378, "top1_accuracy": 0.7653477548187942, "top3_accuracy": 0.9418274925519569, "baseline_most_common_fix": "Auto-cleared / monitoring", "baseline_top1_accuracy": 0.3977554170305938, "baseline_top3_accuracy": 0.7099032053506263, "baseline_macro_f1": 0.051739500238511565}, "similar_tickets": {"queries": 5000, "precision_at_3": 0.7432666666666666, "hit_at_3": 0.863, "random_precision": 0.21167226900395744}, "duplicate_groups": {"tickets": 210910, "pairs_found": 198693, "tickets_in_a_pair": 105918, "parent_pairs": 6382, "parent_pairs_recalled": 532, "note": "n`

Source: `reports/v5.3/ticket_side/results.json` (2026-10-23 11:29).

### Knowledge graph

`{"cases": 175, "factor_nodes": 997, "edges": 4535, "most_common_fix": "Hardware replaced / repaired", "k": 30, "symptom_percentile": 80, "groups": {"locked test W40-W41": {"tickets": 65, "kg_accuracy": 0.36923076923076925, "kg_ci": [0.262293958741, 0.490761826374], "baseline_accuracy": 0.46153846153846156, "baseline_ci": [0.345903341228, 0.581466007335], "mcnemar": {"a_right_b_wrong": 1, "b_right_a_wrong": 7, "accuracy_a": 0.36923076923076925, "accuracy_b": 0.46153846153846156, "p_value": 0.0703125}}, "live check W42-W43": {"tickets": 14, "kg_accuracy": 0.42857142857142855, "kg_ci": [0.213807989045, 0.674093554203], "baseline_accuracy": 0.35714285714285715, "baseline_ci": [0.163447317536, 0.612355768961], "mcnemar": {"a_right_b_wrong": 2, "b_right_a_wrong": 1, "accuracy_a": 0.42857142857142855, "accuracy_b": 0.35714285714285715, "p_value": 1.0}}}}`

Source: `reports/v5.3/kg/results.json` (2026-10-23 11:16).

### Daily scoring, 21 Oct

`{"window_end": "2026-10-21", "scored": 20771, "tiers": {"Normal": 20718, "Elevated": 40, "High": 10, "Known problem": 3}, "model_folder": "models/v5.3/2026-10-23", "model_version": "v5.3"}`

Source: `runs/2026-10-23_v5.3_daily/daily.json` (2026-10-23 11:16).

### Alert explanations, 21 Oct list

`{"window_end": "2026-10-21", "alerts_explained": 53, "with_reasons": 53, "with_pattern": 53, "disk_issue": 0, "shapley_mean_se": 0.0016539575725002446, "background_risk": 0.030830233126528456, "most_common_top_reason": {"App-crash events": 32, "Performance score": 5, "Disk used": 4, "Network outage events": 4, "CPU kernel time": 3}}`

Source: `runs/2026-10-23_v5.3_alerts/alert_explanations.json` (2026-10-23 11:17).

### Monitoring

# v5 monitoring (2026-10-21)

Model `models/v5.3/2026-10-23`. Score PSI training -> latest day: **0.074** (OK; > 0.10 watch, > 0.25 alert).

Top input drift (PSI):

```
             feature      psi   status
     crash_count_max 0.511849  shifted
     crash_count_std 0.402798  shifted
  event_appcrash_std 0.266965  shifted
  event_appcrash_max 0.238976 moderate
   crash_count_cusum 0.200620 moderate
    crash_count_mean 0.151767 moderate
   crash_count_slope 0.151584 moderate
event_appcrash_cusum 0.124442 moderate
event_appcrash_slope 0.115672 moderate
     disk_free_delta 0.102963 moderate
      disk_pct_slope 0.095404   stable
     disk_free_slope 0.093727   stable
 event_appcrash_mean 0.091382   stable
  mem_pressure_slope 0.089844   stable
      disk_pct_delta 0.087252   stable
```


Source: `reports/v5.3/monitoring/MONITORING.md` (2026-10-23 11:17).

### Where the clean examples are (for Prompt 8c)

Unchanged: `data/examples_v5.1/` and `data/features_v5.1/` (v5.3 reads them); settings `artifacts/v5.3/tuned_params.json`.

## v5.1: store PCs only (23 Oct)

**Why v5.1.** The 22 Oct pulls new_pcs and text_pcs downloaded PCs *because they had tickets*. Their telemetry differs from the store PCs' (different pull and collection), so v5 partly learned which pull a PC came from: on store PCs only, v5 scored 0.579 on the locked test against 0.618 for v4 (v5 section 10). v5.1 is built only from PCs pulled independently of their labels: the uniform store pulls (option_a, option_a_topup, sep_incident_pull, sep_controls, extended by oct_extend and backfill_extra). new_pcs / text_pcs are never used; fresh controls only in the fresh-PC test. Every example has a `pull` column, and the leak check stops any run with a row from a pull selected by tickets. v5 (below) is kept as it was.

**The locked test is not untouched for v5.1.** It had been looked at before v5.1 was built (the smoke harness, the v5 scoring of Prompt 8, the store-PC split of Prompt 8b, which is why v5.1 exists). v5.1's settings were chosen on the forward folds only; read its test numbers as a confirmation check (`docs/DECISIONS.md`).

**Caveat inside the store population.** The device-health rate differs ~18x between the store sub-pulls (option_a 8.3%, option_a_topup 4.5%, sep_incident_pull 4.9%, sep_controls 0.5% of training examples), and the core 135 inputs tell healthy PCs of different sub-pulls apart (ROC-AUC 0.74-0.84); telling a model the sub-pull adds +0.07-0.08 fold AUC. v5.1 may still learn part of that signature (`runs/2026-10-23_v5.1_addons/`).

### Population

- Final training (W35-W39): 14,560 examples, 579 device health. Examples by role / pull: fresh_test / fresh 9,297, live / store 20,090, test / store 20,132, train / store 14,560.
- Pull check (fresh-control negatives vs unseen locked-test negatives on the 135 inputs): ROC-AUC 0.5671 (flag above 0.60).
- Source: `runs/2026-10-23_v5.1_splits/counts.json` (2026-10-23 09:42).

### Chosen settings

| setting | v5.1 (store PCs) | v5 (all PCs) | v4 |
|---|---|---|---|
| window | `{"lookback": 30, "min_coverage": 3}` | `{"lookback": 30, "min_coverage": 7}` | `{"lookback": 30, "min_coverage": 3}` |
| predictor | `{"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced", "clf__max_depth": null, "clf__min_samples_leaf": 5, "clf__n_estimators": 400}}` | `{"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced", "clf__max_depth": null, "clf__min_samples_leaf": 5, "clf__n_estimators": 400}}` | `{"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": 10, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__` |
| features | `{"onset": false, "profile": false}` | `{"onset": false, "profile": false}` | `{"onset": false, "profile": false}` |
| calibration | `{"method": "platt", "tiers": "probability"}` | `{"method": "platt", "tiers": "probability"}` | `{"method": "platt", "tiers": "cumulative"}` |
| text_model | `{"algorithm": "Ridge", "params": {"clf__alpha": 3.0, "tfidf__min_df": 3, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}}` | `{"algorithm": "Ridge", "params": {"clf__alpha": 3.0, "tfidf__min_df": 3, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}}` | `{"algorithm": "Logistic Regression", "params": {"clf__C": 3, "clf__class_weight": null, "tfidf__min_df": 1, "tfidf__ngram_range": [1, 2], "tfidf__sublinear_tf":` |

Sources: `artifacts/v5.1/tuned_params.json` (2026-10-23 10:40); `artifacts/v5/tuned_params.json` (2026-10-23 01:52); v4 `outputs/tuning/runs/2026-10-12/tuned_params.json` (2026-10-12 01:14).

### Fold means: best setting of each algorithm (4 forward folds W36 / W37 / W38 / W39)

| algorithm | v5.1 mean | v5.1 folds | v5 mean | v5 folds |
|---|---:|---|---:|---|
| Extra Trees | 0.6535 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6935 | 0.6982 / 0.6453 / 0.7296 / 0.7009 |
| Random Forest | 0.6529 | 0.6518 / 0.6036 / 0.7057 / 0.6506 | 0.6904 | 0.6869 / 0.6596 / 0.7112 / 0.7040 |
| Hist Gradient Boosting | 0.6389 | 0.6459 / 0.6005 / 0.6704 / 0.6387 | 0.6761 | 0.6559 / 0.6479 / 0.7044 / 0.6960 |
| SGD | 0.6322 | 0.6688 / 0.5803 / 0.6874 / 0.5924 | 0.6710 | 0.6554 / 0.6550 / 0.6928 / 0.6808 |
| Logistic Regression | 0.6282 | 0.6449 / 0.5782 / 0.6844 / 0.6055 | 0.6791 | 0.6742 / 0.6593 / 0.6955 / 0.6874 |
| K-Nearest Neighbors | 0.6136 | 0.6336 / 0.5563 / 0.6558 / 0.6085 | 0.6531 | 0.6366 / 0.6298 / 0.6695 / 0.6765 |
| Linear SVM | 0.6041 | 0.5800 / 0.5895 / 0.6534 / 0.5935 | 0.6646 | 0.6339 / 0.6455 / 0.6878 / 0.6910 |
| Decision Tree | 0.6027 | 0.5739 / 0.5910 / 0.6152 / 0.6306 | 0.6313 | 0.5745 / 0.6374 / 0.6652 / 0.6481 |
| Gaussian NB | 0.5394 | 0.4806 / 0.5406 / 0.5779 / 0.5585 | 0.6118 | 0.5974 / 0.6040 / 0.6268 / 0.6188 |
| Baseline (most frequent) | 0.5000 | 0.5000 / 0.5000 / 0.5000 / 0.5000 | 0.5000 | 0.5000 / 0.5000 / 0.5000 / 0.5000 |

v5.1 is scored on store-PC folds, v5 on all-PC folds (different validation rows): the drop is mostly v5's pull signature leaving. Sources: `outputs/tuning_v5.1/runs/2026-10-23/2_predictor_results.json` (2026-10-23 09:56); `outputs/tuning_v5/runs/2026-10-23/2_predictor_results.json` (2026-10-23 01:04).

### Serving decision (clean store-PC folds, not the test)

| settings retrained on the clean folds | window | folds W36 / W37 / W38 / W39 | mean |
|---|---|---|---:|
| v5.1 settings (Extra Trees) | 30 / 3 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6535 |
| v5 settings (Extra Trees) | 30 / 7 | 0.6592 / 0.5900 / 0.7214 / 0.6543 | 0.6562 |
| v4 settings (Random Forest) | 30 / 3 | 0.6447 / 0.6083 / 0.7004 / 0.6537 | 0.6518 |

Decision: **serve v5.1** (v5.1 minus v4 settings: +0.0017, far inside the fold-to-fold spread; the rule is the prompt's). v5's settings (30 / 7 window) score a little higher on the clean folds; the window study fixes the model to Random Forest, so Extra Trees + 30 / 7 was never a candidate. Source: `reports/v5.1/serving_decision.json` (2026-10-23 10:09).

### Add-on contests (keep: mean gain >= +0.02 and better on 3 of 4 weeks; has-data rules)

| group | tested on | mean gain | better | with the sub-pull known | kept |
|---|---|---:|---:|---|---|
| eventlog | all rows | -0.0065 | 3/4 | - | no |
| health_app_perf | all rows | -0.0009 | 3/4 | - | no |
| health_battery | all rows | +0.0070 | 3/4 | - | no |
| health_driver_errors | all rows | +0.0010 | 2/4 | - | no |
| health_smart | covered rows | +0.0039 | 2/4 | - | no |
| health_system_events | all rows | +0.0111 | 4/4 | - | no |
| health_top_process | all rows | +0.0005 | 2/4 | - | no |
| health_wifi | covered rows | +0.0032 | 3/4 | - | no |
| network_adapter | all rows | -0.0107 | 0/4 | - | no |
| network_dhcp | covered rows | +0.0243 | 3/4 | -0.0072, 1/4 | no |
| personal | all rows | +0.0257 | 4/4 | +0.0042, 3/4 | no |
| profile | all rows | +0.0125 | 4/4 | - | no |
| static | all rows | +0.0041 | 3/4 | - | no |
| versions | all rows | -0.0291 | 2/4 | - | no |

Risk + PC-model rate: mean gain +0.0108 (4/4), not kept.

Kept groups: none. Source: `artifacts/v5.1/addons.json` (2026-10-23 10:08); evidence `runs/2026-10-23_v5.1_addons/` (personal_ablation.json, group_pull_check.json, gain_with_pull_known.json).

### Frozen v5.1 model

- `models/v5.1/2026-10-23` (MANIFEST.md with sha256): 14,560 training examples, 579 device health, 135 inputs, Extra Trees, window 30 / 3, calibration platt, groups none, combined False.

### Locked test W40-W41, live check W42-W43, fresh-PC test (store PCs; known problems left out)

ROC-AUC with 95% bootstrap intervals; v5 and v4 are the saved models on the same examples (their own windows; examples without a v4 / v5 window are left out of that pair). DeLong p: paired.

| group | n | device health | v5.1 | v5 | v4 | PC-model baseline | p v5.1 vs v4 | p v5.1 vs baseline | p v5.1 vs v5 |
|---|---:|---:|---|---|---|---|---:|---:|---:|
| locked test W40-W41: all PCs | 17,372 | 202 | 0.619 (0.578-0.657) | 0.579 (0.539-0.617) | 0.613 (0.576-0.650) | 0.633 (0.593-0.674) | 0.7233 | 0.4534 | 0.0001 |
| locked test W40-W41: unseen PCs | 5,843 | 83 | 0.633 (0.577-0.691) | 0.556 (0.500-0.610) | 0.672 (0.620-0.724) | 0.651 (0.590-0.710) | 0.0877 | 0.5527 | 0.0000 |
| locked test W40-W41: all PCs vs clean negatives | 14,228 | 202 | 0.629 (0.588-0.665) | 0.577 (0.541-0.614) | 0.633 (0.597-0.670) | 0.645 (0.611-0.682) | 0.7613 | 0.3893 | 0.0000 |
| live check W42-W43: all PCs | 17,231 | 35 | 0.668 (0.588-0.746) | 0.634 (0.553-0.706) | 0.654 (0.576-0.735) | 0.660 (0.578-0.731) | 0.6945 | 0.8740 | 0.4287 |
| live check W42-W43: unseen PCs | 4,643 | 6 | 0.608 (0.415-0.765) | 0.622 (0.402-0.798) | 0.596 (0.448-0.756) | 0.571 (0.338-0.773) | 0.8614 | 0.8297 | 0.8971 |
| live check W42-W43: all PCs vs clean negatives | 16,742 | 35 | 0.671 (0.589-0.751) | 0.635 (0.552-0.715) | 0.658 (0.581-0.735) | 0.662 (0.584-0.739) | 0.7214 | 0.8656 | 0.3949 |
| fresh-PC test W40-W41 (unseen positives vs fresh-control negatives) | 9,380 | 83 | 0.669 (0.614-0.721) | 0.558 (0.512-0.609) | 0.727 (0.672-0.776) | 0.697 (0.631-0.754) | 0.0061 | 0.3216 | 0.0000 |

Fresh-PC test caveat: its negatives are fresh controls from a separate pull, so the score also reflects how the fresh pull differs from the store pulls (pull check above), not only device health. Source: `reports/v5.1/locked_test/2026-10-23/results.json` (2026-10-23 10:44).

### Short-history check (store-PC locked-test examples, history cut before the window end)

| history | scored | not enough data yet (< 7 days) | ROC-AUC | full window, same examples | mean score | mean score, full window | mean score device health / others | share above the full-window top 10% |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| full (27 days) | 17,372 | - | 0.6187 | - | 0.0388 | - | 0.0505 / 0.0386 | 0.1000 |
| 7 days | 16,679 | 693 | 0.6173 | 0.6200 | 0.0358 | 0.0391 | 0.0425 / 0.0357 | 0.0511 |
| 14 days | 16,912 | 460 | 0.6170 | 0.6190 | 0.0373 | 0.0390 | 0.0458 / 0.0372 | 0.0840 |
| 21 days | 17,068 | 304 | 0.6144 | 0.6204 | 0.0383 | 0.0389 | 0.0491 / 0.0382 | 0.0970 |

Rule: fewer than 7 days of data in the cut window -> 'not enough data yet' (no score). A model that scored PCs high only for short history would show the mean score and the share above the full-window top 10% rising as history shrinks; both fall. Source: `reports/v5.1/short_history.json` (2026-10-23 10:44).

### v5.2: new-batch PCs back + short-history copies (v5.1 settings, not retuned)

- Training rows by pull: {'store': 14553, 'new_or_text': 1425}; short-history copies of healthy store examples: 17,089 {'7': 5615, '14': 5703, '21': 5771}.
- Pull check (new_or_text vs store negatives): 0.7651 before, 0.7299 after the copies (bar <= 0.55).
- Clean folds (store-PC validation rows): v5.2 0.6370 (0.6371 / 0.5781 / 0.6815 / 0.6513) vs v5.1 0.6521 (0.6557 / 0.5902 / 0.7162 / 0.6463; built with all PCs loaded, so a few store rows differ from the v5.1 tuning frame: 0.6521 here vs 0.6535 there).
- **Not kept** (pull check after <= 0.55 and clean fold mean >= v5.1's). Source: `reports/v5.1/v5.2.json` (2026-10-23 10:11).

### Daily scoring, 21 Oct (served model)

`{"window_end": "2026-10-21", "scored": 20771, "tiers": {"Normal": 20717, "Elevated": 40, "High": 10, "Known problem": 4}, "model_folder": "models/v5.1/2026-10-23", "model_version": "v5.1"}`

Source: `runs/2026-10-23_v5.1_daily/daily.json` (2026-10-23 10:46).

### Alert explanations, 21 Oct list

`{"window_end": "2026-10-21", "alerts_explained": 54, "with_reasons": 54, "with_pattern": 46, "disk_issue": 14, "shapley_mean_se": 0.0016738420809891427, "background_risk": 0.03054989406060047, "most_common_top_reason": {"App-crash events": 25, "Disk used": 14, "Network outage events": 7, "Performance score": 4, "Disk free": 3}}`

Source: `runs/2026-10-23_v5.1_alerts/alert_explanations.json` (2026-10-23 10:47).

### Duplicate grouping (templated tickets left out, as v4)

213,416 templated tickets left out. W35-W39 F1 against parent links: 0.50: 0.00025, 0.55: 0.00032, 0.60: 0.00039, 0.65: 0.00047, 0.70: 0.00052, 0.75: 0.00063, 0.80: 0.00077, 0.85: 0.00081, 0.90: 0.00087, 0.95: 0.00092. Best 0.95, but every F1 is below 0.001 (precision is a lower bound: most duplicates have no parent link), so no threshold clearly wins: **0.80 kept**. W40-W41 at 0.80: precision 0.00048, recall 0.176. Source: `reports/v5.1/ticket_side/duplicate_threshold_no_templates.json` (2026-10-23 09:49).

### Where the clean examples are (for Prompt 8c)

- Examples: `data/examples_v5.1/<week>.parquet` (with `pull`, `role`, `seen`, `known_problem`).
- Input groups: `data/features_v5.1/<group>/`.
- Settings: `artifacts/v5.1/tuned_params.json`, `artifacts/v5.1/addons.json`; tuning run `outputs/tuning_v5.1/runs/2026-10-23/`.

# v5 (all PCs, 22-23 Oct)

## 1. Data

- Telemetry: 2,792,664 PC-days on 37,228 PCs (v4 store of 14 Oct: 2,259,849 PC-days on 33,108 PCs). Source: `data/_build/telemetry.json` (2026-10-22 23:22).
- Tickets: 871,174 unique; copies kept by source {'weekly pull': 621223, 'refreshed week': 210908, 'gap days': 39043}; refreshed copies of tickets opened before 28 Sep ignored: 3. Source: `data/_build/tickets.json` (2026-10-22 23:27).
- PCs: 37,228 (27,228 main, 10,000 fresh); ticket links {'tickets': 871174, 'v4_linked': 18688, 'v5_linked': 25023, 'text_links': 2530, 'changed': 6393, 'changed_device_health': 874}. Source: `data/_build/pc_keys.json` (2026-10-22 23:45).
- Fresh W40-W41 copies and open W42-W43 tickets: {"2026-W40": {"kept_from_first_pull_only": 3, "tickets_before": 100723, "tickets_after": 100725, "only_in_first_pull_kept": 0, "new_in_fresh_copy": 2, "v4_label_changed": 109, "v4_label_changed_on_usable_pcs": 2, "state_changed": 24923, "fix_section_filled_in_fresh_copy": 86204, "v5_label_changed": 97, "v5_label_changed_on_usable_pcs": 1}, "2026-W41": {"kept_from_first_pull_only": 2, "tickets_before": 91088, "tickets_after": 110185, "only_in_first_pull_kept": 0, "new_in_fresh_copy": 19097, "v4_label_changed": 496, "v4_label_changed_on_usable_pcs": 13, "state_changed": 54140, "fix_section_filled_in_fresh_copy": 74821, "v5_label_changed": 355, "v5_label_changed_on_usable_pcs": 11}, "2026-W42": {"tickets": 96506, "still_open": 18244, "still_open_share": 0.189, "open_on_usable_pcs": 199, "empty_fix_section": 21137, "states": {"Closed": 45246, "Resolved": 30048, "Assigned": 11552, "Work in Progress": 3883, "Canceled": 2968, "Pending": 2809}}, "2026-W43": {"tickets": 46929, "still_open": 16595, "still_open_share": 0.354, "open_on_usable_pcs": 280, "empty_fix_section": 17484, "states": {"Resolved": 19969, "Assigned": 11279, "Closed": 9061, "Work in Progress": 3647, "Pending": 1669, "Canceled": 1304}}}. Source: `runs/2026-10-22_label/refresh_report.json` (2026-10-22 23:51).

## 2. Labels (v5 = DECISION.md)

- Usable-PC device-health tickets W35-W39: v4 1,335, v5 1,139; W40-W41: v4 522, v5 441. Source: `runs/2026-10-22_label/counts.json` (2026-10-22 23:49).

## 3. Examples and splits

- Final training: 14,560 examples, 579 device health. Folds: 2026-W35 -> 2026-W36 validate 3,274 (118); 2026-W35+2026-W36 -> 2026-W37 validate 2,766 (120); 2026-W35+2026-W36+2026-W37 -> 2026-W38 validate 2,907 (122); 2026-W35+2026-W36+2026-W37+2026-W38 -> 2026-W39 validate 3,216 (117).
- Locked test (scored): all {'examples': 17372, 'device_health': 202, 'other_ticket_neg': 3144, 'clean_neg': 14026}, unseen {'examples': 5843, 'device_health': 83, 'other_ticket_neg': 1454, 'clean_neg': 4306}.
- Live check (scored): {'examples': 17231, 'device_health': 35, 'other_ticket_neg': 489, 'clean_neg': 16707}. Leak check: {'final training rows (full build)': 'passed', 'tuning frame': 'passed'}. Source: `runs/2026-10-23_v5.1_splits/counts.json` (2026-10-23 09:42).

## 4. Chosen settings (v5 forward folds) vs v4

| setting | v5 | v4 |
|---|---|---|
| window | `{"lookback": 30, "min_coverage": 7}` | `{"lookback": 30, "min_coverage": 3}` |
| predictor | `{"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced", "clf__max_depth": null, "clf__min_samples_leaf": 5, "clf__n_estimators": 400}}` | `{"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": 10, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}}` |
| features | `{"onset": false, "profile": false}` | `{"onset": false, "profile": false}` |
| calibration | `{"method": "platt", "tiers": "probability"}` | `{"method": "platt", "tiers": "cumulative"}` |
| text_model | `{"algorithm": "Ridge", "params": {"clf__alpha": 3.0, "tfidf__min_df": 3, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}}` | `{"algorithm": "Logistic Regression", "params": {"clf__C": 3, "clf__class_weight": null, "tfidf__min_df": 1, "tfidf__ngram_range": [1, 2], "tfidf__sublinear_tf": true}}` |
| kg | `{"method": "cases", "symptom_pct": 80, "min_support": 30, "scoring": "lift_log_support", "k": 30}` | `{"method": "cases", "symptom_pct": 80, "min_support": 30, "scoring": "lift_log_support", "k": 30}` |

Sources: `artifacts/v5/tuned_params.json` (2026-10-23 01:52); v4 `outputs/tuning/runs/2026-10-12/tuned_params.json` (2026-10-12 01:14).

| algorithm | v5 mean of 4 folds | v5 folds W36 / W37 / W38 / W39 | v4 mean of 2 folds |
|---|---:|---|---:|
| Extra Trees | 0.6935 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6853 |
| Random Forest | 0.6904 | 0.6869 / 0.6596 / 0.7112 / 0.7040 | 0.6999 |
| Logistic Regression | 0.6791 | 0.6742 / 0.6593 / 0.6955 / 0.6874 | 0.6575 |
| Hist Gradient Boosting | 0.6761 | 0.6559 / 0.6479 / 0.7044 / 0.6960 | 0.6757 |
| SGD | 0.6710 | 0.6554 / 0.6550 / 0.6928 / 0.6808 | 0.6547 |
| Linear SVM | 0.6646 | 0.6339 / 0.6455 / 0.6878 / 0.6910 | 0.5921 |
| K-Nearest Neighbors | 0.6531 | 0.6366 / 0.6298 / 0.6695 / 0.6765 | 0.6285 |
| Decision Tree | 0.6313 | 0.5745 / 0.6374 / 0.6652 / 0.6481 | 0.6538 |
| Gaussian NB | 0.6118 | 0.5974 / 0.6040 / 0.6268 / 0.6188 | 0.5686 |
| Baseline (most frequent) | 0.5000 | 0.5000 / 0.5000 / 0.5000 / 0.5000 | 0.5000 |

Sources: `outputs/tuning_v5/2_predictor_results.json` (2026-10-23 01:04); v4 `outputs/tuning/runs/2026-10-12/2_predictor_results.json` (2026-10-12 00:59).

## 5. Add-on contests (keep: mean gain >= +0.02 and better on 3 of 4 weeks)

| group | coverage | rows | mean gain | better weeks | kept |
|---|---|---:|---:|---:|---|
| eventlog | stable | 38,588 | +0.0051 | 4/4 | no |
| health_smart | stable | 38,588 | +0.0031 | 4/4 | no |
| health_driver_errors | stable | 38,588 | -0.0004 | 2/4 | no |
| health_top_process | stable | 38,588 | +0.0094 | 4/4 | no |
| health_system_events | stable | 38,588 | -0.0030 | 1/4 | no |
| health_battery | stable | 38,588 | +0.0073 | 4/4 | no |
| health_wifi | stable | 38,588 | -0.0026 | 1/4 | no |
| profile | stable | 38,588 | +0.0096 | 4/4 | no |
| network_dhcp | stable | 38,588 | +0.0013 | 2/4 | no |
| static | stable | 38,588 | -0.0026 | 1/4 | no |
| network_adapter | stable | 38,588 | +0.0073 | 3/4 | no |
| versions | stable | 38,588 | +0.0077 | 2/4 | no |
| health_app_perf | unstable: covered rows only | 5,662 | +0.0172 | 3/4 | no |
| health_event_details | unstable: covered rows only | 5,662 | +0.0172 | 4/4 | no |

Combined model (risk + PC-model rate): risk 0.7638, PC-model baseline 0.7282, combined 0.7767 (gain vs risk +0.0129, 4/4): not kept.
Source: `runs/2026-10-23_v6_addons/addons.json` (2026-10-23 18:59).

## 6. Frozen v5 model

- `models/v5/2026-10-23`: 15,501 training rows, 907 device health, 135 inputs, groups [], combined False, predictor Extra Trees, calibration platt. Source: `models/v5/2026-10-23/model_card.json` (2026-10-23 01:53).
- v4: Random Forest, 2,000 trees, 30-day window, 135 inputs, labels to 13 Sep (`models/v4/MANIFEST.md`).

## 7. Locked test W40-W41 and live check W42-W43 (scored once)

| group | n | device health | v5 ROC-AUC (95% CI) | v5 PR-AUC | PC-model baseline | v4 (same rows) | DeLong p (v5 vs v4) |
|---|---:|---:|---|---:|---:|---:|---:|
| locked test W40-W41: all PCs | 19,051 | 282 | 0.6307 (0.596-0.663) | 0.0399 | 0.6270 | 0.5281 | 0.0000 |
| locked test W40-W41: unseen PCs | 6,840 | 135 | 0.6432 (0.593-0.693) | 0.0686 | 0.6212 | 0.5497 | 0.0043 |
| locked test W40-W41: all PCs vs clean negatives | 15,905 | 282 | 0.6288 (0.595-0.664) | 0.0440 | 0.6210 | 0.5467 | 0.0001 |
| live check W42-W43: all PCs | 18,795 | 155 | 0.7571 (0.721-0.794) | 0.0507 | 0.7010 | 0.5254 | 0.0000 |
| live check W42-W43: unseen PCs | 5,653 | 114 | 0.7716 (0.725-0.810) | 0.0988 | 0.7047 | 0.5487 | 0.0000 |
| live check W42-W43: all PCs vs clean negatives | 17,333 | 155 | 0.7575 (0.721-0.794) | 0.0529 | 0.6992 | 0.5346 | 0.0000 |
| fresh-PC test W40-W41 (unseen positives vs fresh-control negatives) | 9,314 | 135 | 0.6476 (0.603-0.695) | 0.0434 | 0.6175 | 0.6259 | 0.4839 |

Source: `reports/v5/locked_test/2026-10-23/results.json` (2026-10-23 01:55). v4 = the saved v4 model (`models/v4/model.joblib`, labels up to 13 Sep) on the same examples with its own 30-day window; v4's own W37 locked week was 0.6834 (`models/v4/MANIFEST.md`).

## 8. Ticket side (trained W35-W39, scored W40-W41)

- Labels: {"text_model": "fix-based hardware root cause (resolution_target: hardware fix = 1, software / access fix = 0); store-device and physical-damage hardware work count as hardware", "likely_fix": "fix category (resolution, Unresolved left out)", "similar_tickets": "no training label; scored on same fix category of the top 3", "duplicate_groups": "no label; scored on ServiceNow parent-incident pairs"}
- Text model ROC-AUC 0.9849 (CI [0.9831731480903343, 0.9865463070813792]) on 25,762 tickets (v4 headline: strict-template AUC 0.972, D1).
- Likely fix: top-1 0.7688 vs always 'Auto-cleared / monitoring' 0.3978; top-3 0.9425 vs 0.7099; macro F1 0.5577 vs 0.0517.
- Similar tickets: precision@3 same fix 0.7433 vs random 0.2117.
- Duplicate groups: {'tickets': 210910, 'pairs_found': 198693, 'tickets_in_a_pair': 105918, 'parent_pairs': 6382, 'parent_pairs_recalled': 532, 'note': 'nearest 5 neighbours per ticket checked (approximation of all pairs)'}.
Source: `reports/v5/ticket_side/results.json` (2026-10-23 02:09).

## 9. Knowledge graph (v5) - suggested fix vs the most common fix

- 237 training cases, 1,342 factor nodes, 7,706 edges; baseline = always 'Hardware replaced / repaired'.
- locked test W40-W41: 76 tickets; graph 0.382 (0.281-0.494) vs baseline 0.421; McNemar {'a_right_b_wrong': 3, 'b_right_a_wrong': 6, 'accuracy_a': 0.3815789473684211, 'accuracy_b': 0.42105263157894735, 'p_value': 0.5078125}.
- live check W42-W43: 34 tickets; graph 0.235 (0.124-0.400) vs baseline 0.412; McNemar {'a_right_b_wrong': 1, 'b_right_a_wrong': 7, 'accuracy_a': 0.23529411764705882, 'accuracy_b': 0.4117647058823529, 'p_value': 0.0703125}.
Source: `reports/v5/kg/results.json` (2026-10-23 02:10). RQ1 (log anomaly) and RQ2 (log + metric fusion): v4 results kept (`outputs/thesis/results/s2_log_anomaly.md`, `s3_fusion.md`); not rerun on the v5 splits.

## 10. Pull artefacts: store PCs only (from the saved predictions; nothing rescored)

Store PCs = PCs in the pulls the training PCs come from (option_a, top-up, September pulls); the 22 Oct new_pcs and text_pcs pulls hold PCs pulled because they had new tickets. Examples / device health: fresh_test / fresh 9,179 / 0; live / new_or_text 1,915 / 121; live / store 16,880 / 34; test / new_or_text 2,079 / 85; test / store 16,972 / 197.

| group | v5 (95% CI) | PC-model baseline | v4 | DeLong p (v5 vs v4) |
|---|---|---|---|---:|
| locked test W40-W41: all PCs | 0.631 (0.596-0.663) | 0.627 (0.591-0.661) | 0.528 (0.496-0.559) | 0.0000 |
| locked test W40-W41: all PCs, unseen | 0.643 (0.593-0.694) | 0.621 (0.570-0.674) | 0.550 (0.502-0.598) | 0.0043 |
| locked test W40-W41: all PCs, vs clean negatives | 0.629 (0.595-0.664) | 0.621 (0.587-0.658) | 0.547 (0.516-0.577) | 0.0001 |
| locked test W40-W41: store PCs | 0.579 (0.539-0.615) | 0.568 (0.528-0.607) | 0.618 (0.583-0.653) | 0.0534 |
| locked test W40-W41: store PCs, unseen | 0.555 (0.500-0.610) | 0.535 (0.476-0.595) | 0.675 (0.621-0.725) | 0.0001 |
| locked test W40-W41: store PCs, vs clean negatives | 0.577 (0.542-0.616) | 0.562 (0.520-0.603) | 0.639 (0.606-0.675) | 0.0019 |
| live check W42-W43: all PCs | 0.757 (0.721-0.794) | 0.701 (0.661-0.743) | 0.525 (0.483-0.569) | 0.0000 |
| live check W42-W43: all PCs, unseen | 0.772 (0.725-0.810) | 0.705 (0.647-0.753) | 0.549 (0.502-0.593) | 0.0000 |
| live check W42-W43: all PCs, vs clean negatives | 0.757 (0.721-0.794) | 0.699 (0.658-0.743) | 0.535 (0.493-0.577) | 0.0000 |
| live check W42-W43: store PCs | 0.634 (0.548-0.714) | 0.616 (0.538-0.691) | 0.650 (0.569-0.727) | 0.7542 |
| live check W42-W43: store PCs, unseen | 0.622 (0.402-0.797) | 0.673 (0.487-0.856) | 0.594 (0.447-0.763) | 0.8429 |
| live check W42-W43: store PCs, vs clean negatives | 0.635 (0.558-0.711) | 0.615 (0.536-0.694) | 0.654 (0.573-0.725) | 0.7115 |

Live-check pull check: a quick check model tells new_or_text negatives (1,794) from store negatives (16,846) with ROC-AUC **0.618** (above 0.60); top inputs event_netoutage_mean, uptime_cusum, uptime_slope, event_netoutage_slope, cpu_queue_mean. Source: `reports/v5/pull_artifacts.json` (2026-10-23 08:43).

## 11. Model age (development weeks only, chosen v5 settings)

| trained on | scored | weeks after training | ROC-AUC all PCs | ROC-AUC store PCs | device health |
|---|---|---:|---:|---:|---:|
| W35+W36 | W37 | 1 | 0.645 | 0.5427 | 181 |
| W35+W36 | W38 | 2 | 0.715 | 0.6739 | 169 |
| W35+W36 | W39 | 3 | 0.690 | 0.6298 | 166 |
| W35+W36+W37 | W38 | 1 | 0.730 | 0.6860 | 169 |
| W35+W36+W37 | W39 | 2 | 0.694 | 0.6341 | 166 |
| W35+W36+W37+W38 | W39 | 1 | 0.701 | 0.6403 | 166 |

| week | saved v4 model, all PCs | store PCs | device health | of which from new_pcs / text_pcs |
|---|---:|---:|---:|---:|
| W35 (v4 training) | 0.699 | 0.934 | 220 | 118 |
| W36 (v4 training) | 0.784 | 0.973 | 175 | 57 |
| W37 (v4 training) | 0.753 | 0.971 | 182 | 62 |
| W38 | 0.564 | 0.681 | 172 | 50 |
| W39 | 0.551 | 0.651 | 168 | 51 |

Inputs that moved most from W35-W37 to W38-W39 (PSI): crash_count_slope 0.243, event_appcrash_slope 0.202, disk_pct_slope 0.126, disk_free_slope 0.122, disk_free_delta 0.113, disk_pct_delta 0.098, crash_count_std 0.054, event_appcrash_std 0.053, cpu_queue_cusum 0.052, event_total_slope 0.050.
Figure: `reports/v5/model_age/model_age.png`. Source: `reports/v5/model_age/results.json` (2026-10-23 08:44).

**Why the saved v4 model drops to ~0.53 after W37:** no ageing - with the v5 settings AUC does not fall with the weeks since training (1 week: 0.65 / 0.73 / 0.70; 2 weeks: 0.72 / 0.69; 3 weeks: 0.69), and input drift is small (largest PSI 0.24). Two things make the v4 number fall: (1) W35-W37 are v4's own training weeks (store PCs 0.93-0.97 in-sample), so they are not a fair before; on store PCs after training it scores 0.68 (W38) and 0.65 (W39), like its own locked week (0.68); (2) about 30% of each week's device-health examples come from PCs pulled only because they had new tickets (new_pcs / text_pcs), which v4 never saw and which carry pull-specific telemetry; on all PCs v4 then falls to 0.56 / 0.55.

## 12. Alert explanations (21 Oct list)

- 75 alerts above Normal explained: Shapley top-3 reasons of the frozen v5 model for 75, a matching knowledge-graph pattern for 66, 'Disk / Storage' by the v4 disk rule for 75; mean Shapley sampling error 0.0033; top reason {'Disk used': 75}. Dashboard and API read `reports/v5/alerts.parquet` and `reports/v5/shap_alerts.parquet` (SERVING_VERSION v5); API check: every endpoint 200. Source: `runs/2026-10-23_alert_explanations/alert_explanations.json` (2026-10-23 08:47).

## 13. Duplicate-grouping threshold (chosen on W35-W39 parent links)

| threshold | W35-W39 precision | recall | F1 | W40-W41 precision | recall | F1 |
|---:|---:|---:|---:|---:|---:|---:|
| 0.50 | 0.000 | 0.163 | 0.000 | 0.000 | 0.161 | 0.000 |
| 0.55 | 0.000 | 0.157 | 0.000 | 0.000 | 0.158 | 0.000 |
| 0.60 | 0.000 | 0.149 | 0.000 | 0.000 | 0.151 | 0.000 |
| 0.65 | 0.000 | 0.134 | 0.000 | 0.000 | 0.141 | 0.000 |
| 0.70 | 0.000 | 0.107 | 0.000 | 0.000 | 0.132 | 0.000 |
| 0.75 | 0.000 | 0.083 | 0.000 | 0.000 | 0.125 | 0.000 |
| 0.80 | 0.000 | 0.069 | 0.000 | 0.000 | 0.112 | 0.001 |
| 0.85 | 0.000 | 0.053 | 0.000 | 0.000 | 0.085 | 0.000 |
| 0.90 | 0.000 | 0.040 | 0.000 | 0.000 | 0.067 | 0.001 |
| 0.95 | 0.000 | 0.025 | 0.000 | 0.000 | 0.038 | 0.001 |

Chosen 0.95 (best W35-W39 F1; beats 0.80 there: True). W35-W39 parent pairs 15,135, W40-W41 6,382. Precision is a lower bound (true duplicates without a parent link count as wrong). Source: `reports/v5/ticket_side/duplicate_threshold.json` (2026-10-23 09:16).

**Product setting kept at 0.80.** F1 is below 0.001 at every threshold: the rule (same group, CI class, 3 days) yields millions of candidate pairs, mostly templated automatic tickets, against ~15k parent links, so precision is ~0.0001-0.0002 everywhere and best-F1 picks 0.95 by 0.00006 while recall of parent pairs falls from 6.9% to 2.5% (W35-W39). The rule allows a change only when the chosen threshold beats 0.80; it does not require one, and this margin is noise. A meaningful choice needs template exclusion (as v4's F8 did) or a hand-labelled sample. The ticket-side figure 532 / 6,382 (top-5 neighbours) is approximate; the exact count at 0.80 is 712 / 6,382 on W40-W41.

## Daily scoring

Source: `runs/2026-10-23_daily_scoring/daily.json` (2026-10-23 02:10). {"window_end": "2026-10-21", "scored": 23924, "tiers": {"Normal": 23849, "Elevated": 40, "Known problem": 25, "High": 10}, "model_folder": "models/v5/2026-10-23"}

## Monitoring

Source: `reports/v5/monitoring/MONITORING.md` (2026-10-23 02:23).

## Checks and caveats (v5 run of 22-23 Oct)

- **Store PCs only:** v5's lead on all PCs comes from PCs pulled because they had new tickets; on store PCs v5 is not better than v4 (section 10).
- **Locked test opened early by a development harness.** While testing the code of the locked-test stage (23 Oct ~00:35), a harness scored W40-W41 and W42-W43 with a provisional model fitted on the smoke-run settings (Logistic Regression), writing only to a scratch folder. No setting was chosen or changed from it: tuning was already running on the forward folds and the add-on contests use the folds only. The official one-time scoring (stamp `reports/v5/locked_test/SCORED.json`) used the frozen model. The locked test is therefore not fully untouched; the live check W42-W43 numbers carry the same caveat.
- **Add-on contest artefacts removed before deciding:** caller ticket history (`personal__earlier_callers`, `personal__earlier_caller_tickets`) nearly equals the label by construction of the examples and is never an input; logged-in-user data exists for ~98% of healthy but 47-71% of device-health training examples (a pull artefact), so the personal group is tested on covered rows only (+0.011, not kept). Groups whose coverage differs by > 0.20 between classes or weeks are tested on covered rows (`runs/2026-10-23_addons/`).
- **Tuning cut:** 2 Logistic Regression settings (C = 30 and 100, L1, balanced) did not finish after 31 min each and were cut under the time-budget rule (family behind in v4; those values scored ~0.58).
- **Pull check flags:** fresh-control vs unseen locked-test negatives are separable at ROC-AUC 0.613 (> 0.60), so the fresh-PC test partly measures the pull.
- **W42-W43 labels are incomplete:** 19% (W42) and 35% (W43) of tickets were still open on 22 Oct and their fix sections may be empty; live-check negatives are right-censored.
- **v5 vs the PC-model baseline:** on the locked test v5 (0.631) is not significantly above the PC model's past device-health rate (0.627); on the live check it is (0.757 vs 0.701).
