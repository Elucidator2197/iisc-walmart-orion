# B05 - Code walkthrough: `experiments/` and `pipeline/` (research-phase code)

Every file was read in full before it was described. Line numbers refer to the files as of 2026-10-11. Each file
says whether it is still used by the product or the thesis results, or is legacy.
Severity of review notes: **High** (wrong result or leak possible), **Medium** (fragile, misleading or silent
failure), **Low** (style, duplication, small inefficiency).

## Part 1 - experiments/ (batch A)

### experiments/algorithm_benchmark.py

| Item | Value |
|---|---|
| Lines | 342 |
| Last modified | 2026-09-23 |
| Purpose | Early benchmark: which text classifier best predicts the fix type (hardware vs software) from filing-time ticket text. Labels come from keyword hits in close notes. |
| Status | **Legacy.** Not imported or run by orion_ew/, dashboard/, scripts/, run_pipeline.py or run_tuning.py. Its outputs (outputs/benchmark/...) are not cited in outputs/thesis/results, THESIS_STATUS.md or current docs. Only mention: docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 93), an archived doc. The current text model is tuned elsewhere (orion_ew/labels.py docstring points to experiments/signal_a_monthly_tuning.py). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_raw.json (key `incidents`) |
| Writes | outputs/benchmark/benchmark_report.txt, outputs/benchmark/benchmark_results.csv, outputs/benchmark/benchmark_results.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `resolution_label(close_notes)` | 78-88 | Counts hardware and software keywords (`HW_RES_KW`, `SW_RES_KW`, lines 71-75) found as substrings in the close notes. Returns the side with more hits, or `None` on a tie or empty note. |
| `load_dataset()` | 91-104 | Loads the incidents, keeps those with a label and non-empty text, and returns `short_description + description` texts and labels as arrays. |
| `make_vectorizer()` | 107-111 | TF-IDF with sublinear tf, 1-2 grams, `min_df=5`, 30,000 features, English stop words. |
| `build_models()` | 114-135 | Builds 9 pipelines (dummy, two Naive Bayes, Logistic Regression, Linear SVM, SGD, Passive Aggressive, Ridge, Random Forest on 150 SVD components). Inner `pipe(clf, reduce=False)` (118-123) puts TF-IDF (and SVD) before the classifier. |
| `mcnemar(y_true, pred_a, pred_b)` | 138-148 | Continuity-corrected McNemar test on paired predictions; returns statistic, p-value and the two discordant counts. |
| `main()` | 151-234 | Stratified 80/20 split (seed 42); 5-fold CV on train (macro-F1, balanced accuracy); ranks models; fits top 2 plus `DEPLOY_CHOICE` ("Logistic Regression") on train and scores the test set (P/R/F1, confusion matrix, ROC-AUC and PR-AUC when probabilities exist); McNemar top vs deploy choice; writes outputs. |
| `write_report(total, class_counts, n_train, n_test, ranked, finalists, test_metrics, significance, top_performer)` | 237-328 | Writes the 9-section text report (problem, data, method, why each model, CV table, test table, McNemar, decision, threats). |
| `write_machine_outputs(ranked, test_metrics, significance)` | 331-338 | Writes the CV ranking to CSV and everything to JSON. |

Module level: constants (lines 46-75) and `if __name__ == "__main__": main()` (341-342).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/algorithm_benchmark.py:71-88 | Keywords are matched as plain substrings: `"rma"` also matches "information"/"format"/"normal", `"nic"` matches "technician"/"clinic". This inflates the hardware label. The current labeller uses regex rules with word boundaries: orion_ew/labels.py:label_incidents (lines 125-136) and resolution_target (lines 139-144). |
| 2 | Medium | experiments/algorithm_benchmark.py:157-158 | Random stratified split. Catalog tickets share title templates, so near-identical texts land in train and test (optimistic scores). The product checks this with a template-grouped split: orion_ew/labels.py:strict_template_auc (line 158). |
| 3 | Medium | experiments/algorithm_benchmark.py:323 | "Class imbalance (~87/13)" is hard-coded text in the report, not computed from the data. A reader could take it as a measured value. |
| 4 | Low | experiments/algorithm_benchmark.py:311 | Report says Logistic Regression gives "calibrated" probabilities; with `class_weight="balanced"` (line 128) they are shifted, not calibrated. The product calibrates separately (orion_ew/calibration.py). |
| 5 | Low | experiments/algorithm_benchmark.py:71-88 | Duplicates the idea of orion_ew/labels.py:resolution_target with a different, older keyword set. Results are not comparable to the thesis text-model numbers. |
| 6 | Low | experiments/algorithm_benchmark.py:126-127 | `MultinomialNB`/`ComplementNB` have no seed (deterministic, fine); seeds are set for split, CV and stochastic models (line 51). |

### experiments/build_temporal_dataset.py

| Item | Value |
|---|---|
| Lines | 86 |
| Last modified | 2026-09-15 |
| Purpose | Cache one row per device (label 1 = device had an incident, 0 = control device) with windowed telemetry features, built through one code path for both classes. The docstring (lines 4-7) records why: an earlier version mixed pre-rounded incident features with full-precision control features, and a model learnt that "fingerprint" (a fake ROC-AUC near 0.97). |
| Status | **Legacy** for the product. Not used by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs. Its output data/temporal_dataset.csv is still read by other research scripts: experiments/overall_eda.py (lines 205-206), experiments/predict_will_file_tuning.py (line 30), experiments/retune_signals_monthly.py (line 14). The product builds its training set in orion_ew/features.py:build_training_set (line 179 onward). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | Incident targets and raw telemetry through `build_temporal_features` (`tf.load_incident_targets`, `tf.stream_series` with bases `orion_week_*` and `controls`); `<tf.MONTHLY>/controls/device_daily_detail.jsonl` for the control host list |
| Writes | data/temporal_dataset.csv (`label` + `FEATURE_COLS`) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `feature_vector(series_for_host, ref_date)` | 28-38 | For each metric in `tf.METRICS`, takes the days in `[ref_date - LOOKBACK, ref_date - GAP]`, computes `tf.temporal_features` and appends the 10 stats rounded to 6 decimals. Also returns whether any metric had data. |
| `build_rows(targets, base, label)` | 41-50 | Streams the series for the target hosts, builds one feature vector per host, and keeps the row only if some data exists in the window. |
| `control_targets(opened_dates)` | 53-63 | Reads every control host name, then gives each host a reference date drawn at random (seed 42) from the incident opened dates, so controls share the incident date distribution. |
| `main()` | 66-82 | Builds positives (label 1) and negatives (label 0) and writes the CSV with a header row. |

Module level: `FEATS` (10 stats) and `FEATURE_COLS = metric x stat` (lines 24-25); docstring says 150 columns (line 9). `if __name__ == "__main__": main()` (85-86).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/build_temporal_dataset.py:53-63 | Control hosts are not filtered against incident hosts. A device can appear once as positive and once as negative. |
| 2 | Medium | experiments/build_temporal_dataset.py:79-80 | The CSV keeps no host name and no reference date. Downstream scripts cannot do device-grouped or time-ordered CV, so their scores use random splits. |
| 3 | Medium | experiments/build_temporal_dataset.py:68-69 | Label 1 is "any incident in the loaded targets", not the product's device-health target (orion_ew/labels.py `is_hardware`, orion_ew/features.py:build_training_set). Numbers from this file are not comparable to thesis results. |
| 4 | Low | experiments/build_temporal_dataset.py:28-38 | Window feature logic is duplicated in orion_ew/features.py:window_stats (line 79) and feature_matrix (line 156); the product version uses 9 stats (orion_ew/config.py line 110, no `n`). |
| 5 | Low | experiments/build_temporal_dataset.py:18 | `import build_temporal_features as tf` only works when run from inside experiments/ (or with it on `sys.path`). |

### experiments/build_temporal_features.py

| Item | Value |
|---|---|
| Lines | 243 |
| Last modified | 2026-09-15 |
| Purpose | Build pre-incident trend features (slope, change, volatility, CUSUM, simple stats) per incident device from the monthly Orion pull. Also the shared helper module for many research scripts. |
| Status | **Legacy** for the product (not imported by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py; not cited in THESIS_STATUS.md or docs). **Still imported** as a helper (`import build_temporal_features as tf`) by 9 research scripts: build_temporal_dataset, control_sanity_check, fleet_scoring, hw_labels, label_cleaning_compare, lead_time_sweep, predict_watchlist, predict_will_file, time_validation. Its output data/temporal_features_incidents.csv is read by experiments/predict_will_file.py (line 32). The product replacements are orion_ew/ingest.py (parsing, de-duplication) and orion_ew/features.py (window features). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/monthly_pull/snow_incidents_week_*.jsonl; data/monthly_pull/<base>/{device_performance_daily_summary, device_daily_detail, device_performance_event_daily_summary, application_crash_daily_log}.jsonl, with `base` = `orion_week_*` or `controls` |
| Writes | data/temporal_features_incidents.csv (`hostname`, `opened_at`, `label`=1, 150 feature columns = 15 metrics x 10 stats, lines 39-44) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `short_host(name)` | 51-52 | Lower-cases a host name and keeps the part before the first dot. |
| `to_number(value)` | 55-60 | Pulls all numbers out of a string with regex `-?\d+(?:\.\d+)?`; returns the midpoint of the first two, or the single value. |
| `parse_date(value)` | 63-67 | Parses the first 10 characters as `YYYY-MM-DD`; `None` on failure. |
| `load_incident_targets()` | 70-85 | Reads all weekly incident files and maps each host (`cmdb_ci`) to its earliest `opened_at` (or `sys_created_on`). |
| `stream_series(targets, base="orion_week_*")` | 88-182 | For target hosts only, builds `series[host][metric] = [(date, value)]` from the 4 Orion tables. Perf and detail values are appended per row; event counts (total and 4 categories) and crash counts are summed per (host, date). Inner `files(table)` (98-99) globs the table files under `base`. |
| `temporal_features(points)` | 185-200 | Sorts the points and returns mean, min, max, std, first, last, delta, slope (`np.polyfit`), CUSUM peak of the drop below the window median, and `n` (number of points). All zeros if the window is empty. |
| `main()` | 203-239 | For each incident host, keeps points in `[opened - 30, opened - 3]` days (`LOOKBACK`, `GAP`, lines 29-30), computes features rounded to 4 decimals, and writes rows with some data. |

Module level: constants (lines 27-48) and `if __name__ == "__main__": main()` (242-243).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/build_temporal_features.py:98-99, 144-181 | `orion_week_*` globs several overlapping weekly pulls, so the same (host, day) is read more than once: event and crash counts are summed once per pull that holds that day, and `n` grows. Controls come from one pull. This gives incidents a "data density" fingerprint. Fixed in the product: orion_ew/ingest.py docstring (lines 6-7) says every (device, day) is now unique. |
| 2 | High | experiments/build_temporal_features.py:55-60 | Range buckets like "1-4" are read as 1 and -4, giving midpoint -1.5. orion_ew/ingest.py:parse_value (lines 46-63) fixes this (docstring lines 4-5 name the old bug). Any research result built on these features carries this error. |
| 3 | Medium | experiments/build_temporal_features.py:193-197 | CUSUM only measures drops below the median. For metrics where higher is worse (CPU, memory, events, crashes) it tracks the wrong direction. The product CUSUM is direction-aware (orion_ew/features.py docstring lines 3-5, `SIGN` line 20). |
| 4 | Medium | experiments/build_temporal_features.py:70-85 | Only the earliest incident per host is kept and every incident counts as positive (no device-health filter). Different target from the thesis. |
| 5 | Low | experiments/build_temporal_features.py:234 vs experiments/build_temporal_dataset.py:37 | This file rounds to 4 decimals, the dataset builder to 6. Mixing the two outputs re-creates the rounding fingerprint described in experiments/build_temporal_dataset.py lines 4-7. |
| 6 | Low | experiments/build_temporal_features.py:51-52 | `short_host` duplicates orion_ew/ingest.py:short_host (line 66). |

### experiments/control_sanity_check.py

| Item | Value |
|---|---|
| Lines | 154 |
| Last modified | 2026-09-23 |
| Purpose | Honesty check: does the early-warning model see real degradation (trends) or just device state / type (levels)? A: feature-family ablation on a future-week split. B: host-name prefix overlap between incident and control devices. |
| Status | **Legacy.** Not referenced by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs. Its output outputs/predict/control_sanity_report.txt (dated 2026-09-23) is not cited. The product has its own ablation in orion_ew/ablation.py (e.g. the "No CUSUM" variant at line 35). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | Same raw sources as experiments/build_temporal_features.py, through `tf.load_incident_targets` and `tv.build_dated` / `tv.control_targets` from experiments/time_validation.py |
| Writes | outputs/predict/control_sanity_report.txt |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `family_columns(family)` | 36-37 | Returns column indices whose stat suffix (`mean`, `slope`, ...) is in the given family set. |
| `auc_for_columns(x, y, weeks, cols)` | 40-49 | Uses the latest ISO week as test and all earlier weeks as train; fits `tv.tuned_rf()` on the chosen columns and returns test ROC-AUC. |
| `host_prefix(host)` | 52-54 | Leading letters of a host name (the "host family"). |
| `main()` | 57-85 | Builds dated positive and control rows, runs the ablation for ALL / LEVELS / TRENDS / COUNT, counts host prefixes per class, writes the report. |
| `write_report(n_pos, n_neg, families, aucs, pos_pref, neg_pref)` | 88-150 | Writes the AUC table, rule-based verdicts (TRENDS >= 0.60 "real", >= 0.55 "weak"; COUNT >= 0.60 flags a density confound), the top-12 prefix table and the share of each class in shared prefixes (> 70% = "overlap well"). |

Module level: family sets (lines 31-33) and `if __name__ == "__main__": main()` (153-154).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/control_sanity_check.py:60-61 | Inherits the density and bucket-parsing bugs of experiments/build_temporal_features.py (notes 1-2 there). The "COUNT only" flag (lines 120-124) is likely measuring that duplication, not device behaviour. |
| 2 | Medium | experiments/control_sanity_check.py:40-49 | One test week, one fit, no confidence interval and no device grouping (a host can be control in train and incident in test). The verdict thresholds (0.55 / 0.60 / 0.005) turn a single noisy AUC into a yes/no claim. |
| 3 | Medium | experiments/control_sanity_check.py:61 | Control "weeks" are random draws of incident dates (experiments/time_validation.py `control_targets`, seed 42 at line 71), so the time split is only real for positives. |
| 4 | Low | experiments/control_sanity_check.py:129-130 | The report prints raw host-name prefixes; check before sharing. |
| 5 | Low | experiments/control_sanity_check.py:29-37 | Ablation by stat family is duplicated in orion_ew/ablation.py (uses `C.TREND_STATS`, orion_ew/config.py line 112). |

### experiments/d10_d11_study.py

| Item | Value |
|---|---|
| Lines | 113 |
| Last modified | 2026-10-10 |
| Purpose | Before/after study for decisions D10 (drop virtual machines) and D11 (devices with other tickets become training negatives). Four training settings are scored on the same test rows (the D10+D11 population) on the protocol folds, against three comparison sets E1/E2/E3. |
| Status | **Still used.** Run by scripts/freeze_results.py (lines 20, 72). Output d10_d11_negatives.md is listed in scripts/build_review_pack.py (line 42) and cited in THESIS_STATUS.md (D10/D11 rows lines 97-98, L30 line 135, log line 199), docs/PROJECT_REPORT.md (lines 299, 560), docs/AGENT_HANDOFF_REPORT.md (lines 159, 266, 495, 547), docs/STATUS_FOR_HANDOFF.md (line 29). Unlike the other files in this batch it imports orion_ew (config, evaluation, features, model, ablation). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | `C.INCIDENTS`, `C.DEVICES` parquet tables; telemetry through `F.TelemetryStore()`; tuned predictor settings through `orion_ew.config` |
| Writes | outputs/thesis/results/d10_d11_negatives.md, outputs/thesis/results/d10_d11_negatives.json (`C.THESIS_OUT / "results"`, line 30) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `build(vm_out, other_neg, stores, inc, dev)` | 33-39 | Sets the global flags `C.EXCLUDE_VIRTUAL` and `C.OTHER_TICKETS_AS_NEGATIVES`, builds (or reuses, keyed by `vm_out`) a `TelemetryStore`, builds the training set without writing it, drops feedback rows, and returns the device-health frame (`M.target_frame(..., "hw")`). |
| `main()` | 42-72 | Builds 4 frames (`SETTINGS`, lines 28-29). Test rows = the "D10 + D11" frame split by `selection_folds` (W-a -> W-b both ways, then dev weeks -> locked week). Fleet weight per clean control = `C.FLEET_NO_TICKET_DEVICES * share / controls in the week`, other rows weight 1. For each fold and setting: trains on the train weeks with every test host removed (line 59), scores the test rows, records E1 AUC (vs clean controls), E2 AUC (vs other-ticket devices), E3 AUC (vs all), fleet-weighted PR-AUC, and fleet-weighted top-350 precision. |
| `_top_fleet_precision(y, s, w, k)` | 75-79 | Sorts by score, walks down until the cumulative fleet weight reaches `k`, returns the weighted share of positives so far. |
| `write(r, locked, test)` | 82-109 | Computes, per setting, the mean gain vs "current" over the selection folds only (locked week excluded) and whether both folds improved; writes the markdown (all folds table + gain bullets) and JSON. |

Module level: imports with `sys.path` insert (lines 21-26) and `if __name__ == "__main__": main()` (112-113).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | outputs/thesis/results/d10_d11_negatives.md (mtime 2026-10-10 10:08) | The cited result is older than artifacts/tuned_params.json (2026-10-10 13:51) and artifacts/training_set.parquet (13:54). `M.fit` uses the tuned predictor from config, so the D10/D11 numbers in THESIS_STATUS.md lines 98 and 199 come from the pre-tuning configuration until scripts/freeze_results.py is re-run. |
| 2 | Medium | experiments/d10_d11_study.py:60 | One fit per fold with the single config seed. THESIS_STATUS.md L30 (line 135) already notes fleet PR-AUC moves 0.015 -> 0.054 between two near-identical retrains, so the E3 fleet PR-AUC gains (+0.001) are below noise. |
| 3 | Low | experiments/d10_d11_study.py:34 | Mutates global config flags and never restores them (orion_ew/frozen_eval.py lines 128-140 does restore). Harmless here because the last setting (True, True) equals the defaults in orion_ew/config.py lines 59 and 63. |
| 4 | Low | experiments/d10_d11_study.py:49 | `share` is computed over all weeks of the test frame, not per week; the per-week control count is used only in the denominator (line 56). |
| 5 | Low | experiments/d10_d11_study.py:97 | "Model: production Extra Trees" is hard-coded text; it is only true while tuned_params.json picks Extra Trees. |
| 6 | Low | experiments/d10_d11_study.py:100 | The "All folds" table includes the locked week next to the selection folds; only the bullet gains exclude it. |

### experiments/fleet_scoring.py

| Item | Value |
|---|---|
| Lines | 152 |
| Last modified | 2026-09-23 |
| Purpose | First "deployment-style" run: train the research Random Forest on all labelled history, then score every monitored device on a window ending at the latest telemetry date and rank them. |
| Status | **Legacy.** No reference in orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs; outputs outputs/predict/fleet_watchlist.csv and outputs/predict/fleet_scoring_report.txt (2026-09-23) are not cited. Replaced by orion_ew/predict.py:run (line 86, "Score the whole monitored fleet as of today and generate explained alerts"). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/monthly_pull/<base>/device_performance_daily_summary.jsonl (host list and latest date, for `orion_week_*` and `controls`); all sources of experiments/build_temporal_features.py through `tf` / `tv` |
| Writes | outputs/predict/fleet_watchlist.csv (rank, host name, risk, `known_incident_in_window`, 6 evidence columns), outputs/predict/fleet_scoring_report.txt |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `fleet_hosts_and_now(base)` | 40-57 | Reads the perf summary of one pool; returns all host names and the latest `load_date` ("now"). |
| `score_pool(base, model, incident_targets)` | 60-73 | Sets the reference date to `now + GAP` so the feature window `[ref - 30, ref - 3]` ends at "now"; streams the series, builds feature vectors with `tv.feature_vector`, and flags whether each host is in the incident targets. The `model` argument is not used. |
| `main()` | 76-108 | Builds dated positives and controls, fits `tv.tuned_rf()` on all of them, scores both pools, ranks by risk and writes the CSV (with evidence columns) and the report. |
| `write_report(n_train, n_pos, n_scored, now, risk, order, scored)` | 111-148 | Writes counts, the number with risk >= 0.5, how many of the top 100 are never-filed devices, a usage guide and limitations. |

Module level: constants (lines 29-37) and `if __name__ == "__main__": main()` (151-152).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/fleet_scoring.py:79-84, 88-89 | Every scored device was also a training row: incident devices as positives and all control-pool devices as negatives (experiments/time_validation.py `control_targets`). The report (lines 142-143) admits this only for incident devices and calls the clean top-100 "early-warning catches", but those were training negatives too. Not an out-of-sample result. |
| 2 | Medium | experiments/fleet_scoring.py:72, 101 | `known_incident_in_window` is just "host ever in the incident targets", not "incident inside the scored window". The name overstates what it shows. |
| 3 | Medium | experiments/fleet_scoring.py:144 | "~14% coverage today" is hard-coded text, not computed here. |
| 4 | Medium | experiments/fleet_scoring.py:112 | Risk >= 0.5 on an uncalibrated forest trained on a class-balanced-by-sampling set is not a fleet probability. The product calibrates and sets tiers (orion_ew/calibration.py; tiers in the tuned config). |
| 5 | Low | experiments/fleet_scoring.py:65 | Inherits the duplicate-days and bucket-parsing issues of experiments/build_temporal_features.py (notes 1-2 there). |
| 6 | Low | experiments/fleet_scoring.py:60 | Unused `model` parameter; the CSV writes raw host names (not anonymised). |

### experiments/fusion.py

| Item | Value |
|---|---|
| Lines | 285 |
| Last modified | 2026-09-23 |
| Purpose | Early "Fuse & Rank": combine Signal A (text), B (event count) and C (poor-day rate) into one score for the hardware-vs-software fix type. Weights = average of AUC-above-chance weights and logistic-regression coefficient weights, plus a 7-subset ablation. |
| Status | **Legacy.** Not imported or run by orion_ew/, dashboard/, scripts/, run_pipeline.py or run_tuning.py; outputs outputs/fusion/fusion_report.txt and outputs/fusion/fusion_results.json are not cited. Only mention: docs/old/PROJECT_EXPLAINED_2026-10-09.md line 92 ("Later replaced by the proper fusion study"). The product uses orion_ew/fusion.py (imported by orion_ew/triage.py line 18) and orion_ew/tuning/fusion_study.py. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_orion_candidates.json, data/orion_incident_events.json, data/orion_metric_incident.json |
| Writes | outputs/fusion/fusion_report.txt, outputs/fusion/fusion_results.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `resolution_label(close_notes)` | 64-74 | Same keyword-count labeller as experiments/algorithm_benchmark.py, returning 1 (hardware) / 0 (software) / `None`. |
| `bucket_to_number(value)` | 77-81 | Midpoint of the first two integers in a bucket string, or the single number, or 0.0. |
| `normalize(values)` | 84-87 | Min-max scaling to [0, 1]; zeros if the range is empty. |
| `event_scores()` | 90-101 | Signal B per host: total `event_match_count` over all rows of the event table, min-max scaled across hosts. |
| `metric_scores()` | 104-114 | Signal C per host: share of days with health status "Poor" or "Very Poor", min-max scaled. |
| `orient(signal, label)` | 117-120 | Flips a signal (1 - x) if its AUC is below 0.5, so higher always means hardware. |
| `auc_proportional_weights(signals, label)` | 123-130 | Method A: weight = max(0, AUC - 0.5), normalised. |
| `learned_weights(signals, label)` | 133-142 | Method B: logistic regression on standardised signals; weight = abs(coefficient), normalised. |
| `main()` | 145-217 | Aligns incidents that have a label, text, and both B and C scores; Signal A = 5-fold out-of-fold probability from a fixed TF-IDF + Logistic Regression (`SIGNAL_A_PARAMS`, lines 50-55); orients all signals; 70/30 stratified split (seed 42); weights on train; fused test AUC; every signal subset fitted with logistic regression and scored on test; writes the outputs. |
| `write_report(n, n_hw, n_sw, n_tr, n_te, w_auc, auc_contrib, w_learned, coef_contrib, final_w, fused_auc, ablation)` | 220-281 | Writes the report: a hard-coded summary of earlier A/B/C tuning results, data counts, weight table, "what the weights say", ablation table, decision text. |

Module level: constants (lines 42-62) and `if __name__ == "__main__": main()` (284-285).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/fusion.py:178-180 | `orient` uses the labels of ALL rows (train and test) before the split on line 182, so the test labels decide the sign of B and C. Small but real leak into the test AUC. |
| 2 | Medium | experiments/fusion.py:182 | Random split by incident; Signals B and C are per host, so the same device (and the same B/C value) can sit in train and test. The product fusion study uses device-grouped CV (25-fold, per the tuning decision record). |
| 3 | Medium | experiments/fusion.py:90-114 | B and C use every row in the device files; this script does not restrict them to days before the ticket, so post-incident telemetry may be included (window set by whoever built the input JSON). |
| 4 | Medium | experiments/fusion.py:230-241 | Signal A/B/C tuning scores (e.g. "Passive Aggressive 0.862", "Category Spread 0.548") are hard-coded text, not computed here. A reader can take them as current results. |
| 5 | Medium | experiments/fusion.py:257 | "They agree, so the weights are robust" is printed whether or not the two methods agree. |
| 6 | Low | experiments/fusion.py:50-55, 64-74 | `SIGNAL_A_PARAMS` were tuned on the same incident pool (selection leak), and the labeller duplicates experiments/algorithm_benchmark.py:resolution_label (same substring issue, see that section). Current text label: orion_ew/labels.py:resolution_target. |

### experiments/hw_labels.py

| Item | Value |
|---|---|
| Lines | 118 |
| Last modified | 2026-09-23 |
| Purpose | Offline label filter: keep a device as a positive only when its earliest incident reads as hardware / telemetry-caused (regex hits for hardware words vs access / software words). |
| Status | **Legacy.** Not used by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py; not cited in THESIS_STATUS.md or docs. Only importer: experiments/label_cleaning_compare.py (lines 19, 52). The product label is orion_ew/labels.py:label_incidents (issue type rules, `is_hardware` via `C.HW_ISSUE_TYPES`, orion_ew/config.py line 140). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/monthly_pull/snow_incidents_week_*.jsonl |
| Writes | Nothing (prints counts when run directly) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `incident_text(rec)` | 54-55 | Joins 10 text fields (`TEXT_FIELDS`, lines 24-26), including close notes, cause and resolution type, in lower case. |
| `classify_incident(rec)` | 58-64 | Counts hardware-pattern hits and exclude-pattern hits; hardware if at least one hardware hit and hardware hits >= exclude hits. |
| `load_hardware_incident_targets()` | 67-105 | Finds each host's earliest incident; returns all hosts with their earliest date, the subset whose earliest incident is hardware, and category counts. |

Module level: pattern lists (lines 29-51); the `__main__` block (108-118) prints the share of hardware devices and top categories.

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/hw_labels.py:86-87, 91-96 | Only the earliest incident decides. A device whose first ticket is "other" but a later one is device-health is lost as a positive. THESIS_STATUS.md D11 (line 98) records the product fix: reference at the first device-health ticket (89 devices affected). |
| 2 | Medium | experiments/hw_labels.py:24-26, 36 | Uses resolution-time fields (close notes, close code, resolution type) and counts `\breboot` / `\brestart` as hardware. "Rebooted" as a fix pushes many non-hardware tickets into the positive class. The product issue type reads only ticket text and category (orion_ew/labels.py:ticket_text, lines 120-122). |
| 3 | Low | experiments/hw_labels.py:63 | Ties (hw == ex) go to hardware. |
| 4 | Low | experiments/hw_labels.py:29-51 | Pattern lists duplicate orion_ew/labels.py `ISSUE_RULES` (lines 21-43) with a different, older set; no peripheral exclusion (product: `PERIPHERAL_RE`, lines 84-85). |

### experiments/label_cleaning_compare.py

| Item | Value |
|---|---|
| Lines | 140 |
| Last modified | 2026-09-23 |
| Purpose | Compare the research predictor trained on all incident devices vs only hardware-labelled devices (experiments/hw_labels.py), with the same controls and the same "latest week = test" split. |
| Status | **Legacy.** No reference in orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs; output outputs/predict/label_cleaning_report.txt (2026-09-23) is not cited. The product makes the device-health target the default via orion_ew/model.py:target_frame (lines 31-36). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | Via `hw_labels`, `tf` and `tv`: data/monthly_pull/ incident and telemetry files |
| Writes | outputs/predict/label_cleaning_report.txt |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `evaluate(pos_rows, neg_rows)` | 23-47 | Latest ISO week = test, earlier weeks = train; fits `tv.tuned_rf()`; returns test AUC, precision@K (`tv.precision_at_k`), base rate and counts. |
| `main()` | 50-71 | Loads all and hardware-only targets, builds dated positives and controls once, keeps hardware positives by host, evaluates both variants, writes the report. |
| `write_report(stats, n_pos_all, n_pos_hw, n_neg, res_all, res_hw)` | 74-136 | Writes the filter stats by category, counts, AUC table and change, precision@K with lift (precision / base rate), a fixed "what this means" text and limitations. |

Module level: `if __name__ == "__main__": main()` (139-140).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/label_cleaning_compare.py:124-126 | The conclusion "the hardware model is much stronger" on a lift basis is fixed text, printed whatever the numbers are. A reader can take it as a measured result. |
| 2 | Medium | experiments/label_cleaning_compare.py:62-66 | The two variants are scored on different test sets: non-hardware incident devices are dropped, not turned into negatives. The AUCs are not on "the same rows" as the docstring (lines 9-10) suggests. The product study that does this properly is experiments/d10_d11_study.py (same test rows for all settings). |
| 3 | Medium | experiments/label_cleaning_compare.py:30-37 | One test week, one fit, no confidence interval; precision@K on a small hardware-only week is noisy (the report says so at line 133). |
| 4 | Low | experiments/label_cleaning_compare.py:55-59 | Inherits the duplicate-days and bucket-parsing issues of experiments/build_temporal_features.py and the earliest-ticket labelling of experiments/hw_labels.py. |

### experiments/lead_time_sweep.py

| Item | Value |
|---|---|
| Lines | 135 |
| Last modified | 2026-09-23 |
| Purpose | How many days ahead can we warn? Uses a fixed 14-day window that ends `gap` days before the reference date, for gaps 1, 3, 7, 10, 14, and reports future-week AUC and precision@10/25/50 per gap. |
| Status | **Legacy.** The script and its output outputs/predict/lead_time_report.txt are not referenced by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs. The thesis lead-time result comes from orion_ew/reports.py:lead_time (line 256, gaps 1-14, bootstrap CIs) -> outputs/thesis/results/lead_time.csv / lead_time.md (THESIS_STATUS.md T21 line 36, L3 line 108), and orion_ew/model.py:lead_time (line 191) for the model card. Same window width idea: `C.LEAD_TIME_WIDTH = 14` (orion_ew/config.py line 52). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | Via `tf` and `tv`: data/monthly_pull/ incident and telemetry files (`orion_week_*`, `controls`) |
| Writes | outputs/predict/lead_time_report.txt |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `vector_for(series_for_host, ref, gap, width)` | 27-36 | Features over `[ref - gap - width, ref - gap]` for every metric (10 stats, rounded to 6 decimals); also returns whether any data exists. |
| `rows_for_gap(targets, series, label, gap)` | 39-48 | One row `(host, ISO week, label, vector)` per host with data for the given gap. |
| `evaluate(pos_rows, neg_rows)` | 51-67 | Latest week = test; fits `tv.tuned_rf()`; returns AUC, precision@10/25/50, base rate, total positives. |
| `main()` | 70-86 | Streams telemetry once for incidents and controls, then loops over `GAPS` and evaluates each. |
| `write_report(results)` | 89-127 | Table of AUC and P@K per gap, AUC change from first to last gap, the largest gap with AUC >= 0.70, fixed explanation and limitations. |
| `_pct(prec, k)` | 130-131 | Formats precision at K as a percentage, or "-". |

Module level: `WIDTH = 14`, `GAPS` (lines 23-24); `if __name__ == "__main__": main()` (134-135).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/lead_time_sweep.py:44-47 | Rows without data in the window are dropped per gap, so each gap is scored on a different set of devices. Larger gaps reach outside the pulled telemetry, mixing "lead time" with "coverage". The product version reports coverage and uses bootstrap CIs (orion_ew/reports.py:lead_time). |
| 2 | Medium | experiments/lead_time_sweep.py:56-61 | Single test week, single fit, no CI; the ">= 0.70 is useful" verdict (lines 111-115) rests on one number per gap. |
| 3 | Medium | outputs/predict/lead_time_report.txt | Same topic and similar name as the thesis result outputs/thesis/results/lead_time.md. Readers should only quote the thesis file (THESIS_STATUS.md L3: lead time is flat from 1 to 14 days). |
| 4 | Low | experiments/lead_time_sweep.py:123 | "Only ~30 days of telemetry" is hard-coded text. |
| 5 | Low | experiments/lead_time_sweep.py:72-75 | Inherits the duplicate-days and bucket-parsing issues of experiments/build_temporal_features.py. |

### experiments/overall_eda.py

| Item | Value |
|---|---|
| Lines | 232 |
| Last modified | 2026-09-23 |
| Purpose | Bullet-point EDA for a mentor review: SNOW incident counts and breakdowns, Orion table row counts and health / disk distributions, and the incident-to-telemetry join rate. |
| Status | **Legacy.** Not referenced by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs (only mentioned in docs/full_report/B01_code_orion_ew.md line 558 as a duplicate `short_host`). Output outputs/eda/overall_eda_report.txt is dated 2026-09-15 and is not cited. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/monthly_pull/snow_incidents_week_*.jsonl; data/monthly_pull/orion_week_*/*.jsonl (row counts), .../device_daily_detail.jsonl, .../device_performance_category_daily_detail.jsonl; data/temporal_dataset.csv (row count only, if present) |
| Writes | outputs/eda/overall_eda_report.txt (`OUT`, line 17; the docstring at line 5 gives a different path, outputs/overall_eda_report.txt) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `short_host(name)` | 26-27 | Lower-case host name before the first dot. |
| `num(v)` | 30-32 | First number in a string (regex `-?\d+(?:\.\d+)?`), or `None`. |
| `resolution_label(cn)` | 35-41 | Third copy of the substring keyword labeller (`HW_RES`, `SW_RES`, lines 19-23): "hardware", "software" or `None`. |
| `pct(a, b)` | 44-45 | Formats a / b as a percentage string. |
| `top(counter, n, total)` | 48-49 | Formats the top-n entries of a counter as bullet lines with counts and shares. |
| `analyse_snow()` | 52-82 | One pass over weekly incident files: totals; counters for category, state, priority, close code, CI class, open day; number with a device; set of incident hosts; label counts. |
| `analyse_orion()` | 85-123 | Row counts per Orion table across all weekly folders; set of hosts in device detail; health status counts and performance values for "Performance Score"; disk-used values. |
| `median(vals)` | 126-130 | Upper median of a list (0 if empty). |
| `main()` | 133-228 | Runs both analyses, intersects incident hosts with Orion hosts, and writes a 3-part report plus 5 "takeaways for the mentor". |

Module level: constants (lines 16-23) and `if __name__ == "__main__": main()` (231-232).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/overall_eda.py:208, 213-214, 221-222 | "~2,711 incident devices", "macro-F1 0.875" and "ROC-AUC ~0.75" are hard-coded text, not computed by this script. The 0.75 came from research features that had the density and bucket-parsing problems (see experiments/build_temporal_features.py). A reader could quote them as results; the thesis numbers are in outputs/thesis/results. |
| 2 | Medium | experiments/overall_eda.py:147, 179 | The data window ("2026-08-26 to 2026-09-13") and "30-day pre-incident window" are fixed text, not read from the data. |
| 3 | Medium | experiments/overall_eda.py:87-89, 112-121 | Row counts and disk device-days are summed over all overlapping weekly folders, so the same device-day can be counted more than once (the duplication fixed in orion_ew/ingest.py, docstring lines 6-7). |
| 4 | Low | experiments/overall_eda.py:30-32 | `num` keeps only the first number, so a bucket "1-4" becomes 1 (other scripts use the midpoint; orion_ew/ingest.py:parse_value gives 2.5). |
| 5 | Low | experiments/overall_eda.py:171 | `sorted(...)[:0] or ...most_common(5)` - the first part is always empty, so it always prints the 5 busiest days. Dead code. |
| 6 | Low | experiments/overall_eda.py:26-41 | `short_host` and `resolution_label` are copies (see experiments/build_temporal_features.py and experiments/algorithm_benchmark.py); `short_host` also exists as orion_ew/ingest.py:short_host. |

### experiments/predict_watchlist.py

| Item | Value |
|---|---|
| Lines | 171 |
| Last modified | 2026-09-23 |
| Purpose | Early "Predict" stage: train a Random Forest on incident vs control devices (windowed telemetry), score a random 30% hold-out, and write a ranked watchlist with evidence columns plus a report (AUC, precision@K, feature importance). |
| Status | **Legacy.** Not referenced by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or current docs. Only mention: docs/old/README_orion_download_guide.md line 296 (an example command in an archived guide). Outputs outputs/predict/early_warning_watchlist.csv and outputs/predict/early_warning_report.txt (2026-09-23) are not cited. Replaced by orion_ew/model.py and orion_ew/predict.py:run (line 86). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | Via `tf`: data/monthly_pull/ incident and telemetry files; data/monthly_pull/controls/device_daily_detail.jsonl (control host list) |
| Writes | outputs/predict/early_warning_watchlist.csv, outputs/predict/early_warning_report.txt (lines 29-30; the docstring lines 10-11 give the paths without `predict/`) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `feature_vector(series_for_host, ref_date)` | 42-51 | Same as experiments/build_temporal_dataset.py:feature_vector: 10 stats per metric over `[ref - 30, ref - 3]`, rounded to 6 decimals. |
| `build_named(targets, base, label)` | 54-63 | Like `build_rows` in the dataset builder but keeps the host name: rows `(host, label, vector)`. |
| `control_targets(opened_dates)` | 66-76 | Same as the dataset builder: every control host gets a random incident date (seed 42). |
| `main()` | 79-123 | Builds positives and controls, random stratified 70/30 split (seed 42), fits a fixed Random Forest (400 trees, depth 20, sqrt features, min leaf 5, balanced; lines 98-100), scores the test part, writes the watchlist sorted by risk and computes precision@10/25/50/100/200 and the base rate. |
| `write_report(n_pos, n_neg, n_tr, n_te, auc, base_rate, prec, model, order, y_sorted)` | 126-167 | Writes AUC, base rate, precision@K with lift, a plain-English reading, the top-12 impurity importances, a CSV guide and limitations. |

Module level: constants (lines 28-39) and `if __name__ == "__main__": main()` (170-171).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/predict_watchlist.py:6-7, 81-87 | The docstring says "the risk scores are honest", but both classes still come through `tf.stream_series`, which double-counts device-days for incident devices (several weekly pulls) and misreads range buckets (experiments/build_temporal_features.py notes 1-2). The test AUC and precision@K are inflated by that fingerprint. |
| 2 | Medium | experiments/predict_watchlist.py:95 | Random device split, not time-ordered; control reference dates are random draws (line 75). Not comparable to the thesis protocol (week-based folds in orion_ew/ablation.py:selection_folds). |
| 3 | Medium | experiments/predict_watchlist.py:98-100 | "Tuned" hyperparameters are hard-coded from an earlier tuning on the same pool (selection leak). The product predictor comes from artifacts/tuned_params.json via orion_ew/config.py. |
| 4 | Medium | experiments/predict_watchlist.py:133, 162 | "30-day" and "~14% of incident devices" are fixed text. experiments/fleet_scoring.py line 144 uses "~14%" for fleet coverage instead - the same number with two meanings. |
| 5 | Low | experiments/predict_watchlist.py:42-76 | `feature_vector` and `control_targets` are copies of experiments/build_temporal_dataset.py lines 28-63; `top_k` (line 145) is unused. |
| 6 | Low | experiments/predict_watchlist.py:127 | Impurity-based importances favour high-cardinality features; the product uses permutation importance (outputs/thesis/results/permutation_importance_metrics.csv, required by run_pipeline.py line 63). |

### experiments/predict_will_file_tuning.py

| Item | Value |
|---|---|
| Lines | 252 |
| Last modified | 2026-09-23 |
| Purpose | Grid-search 10 algorithm families (dummy, Gaussian NB, Logistic Regression, Linear SVM, SGD, KNN, Decision Tree, Random Forest, Extra Trees, Hist Gradient Boosting) on data/temporal_dataset.csv with 4-fold CV ROC-AUC, then rank them on a 30% test split. |
| Status | **Legacy.** Not referenced by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs. Outputs outputs/predict/predict_will_file_tuning_report.txt, ..._detailed_report.txt, ..._tuning_results.json (2026-09-14) are not cited. The product predictor search is orion_ew/tuning/predictor.py:run (line 15), run by run_tuning.py; result in artifacts/tuned_params.json. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/temporal_dataset.csv (column 0 = label, then features) |
| Writes | outputs/predict/predict_will_file_tuning_report.txt, outputs/predict/predict_will_file_detailed_report.txt, outputs/predict/predict_will_file_tuning_results.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `load_dataset()` | 58-64 | Reads the CSV as floats; returns features, integer labels and feature names. |
| `pipe(estimator, scale)` | 67-70 | Pipeline with optional `StandardScaler` before the classifier. |
| `families()` | 73-111 | Returns `{name: (estimator, scale, grid, why)}` for the 10 families with discrete grids. |
| `clean(params)` | 114-115 | Turns tuple values into lists for JSON. |
| `main()` | 118-165 | Stratified 70/30 split (seed 42); for each family, `GridSearchCV` (4-fold shuffled CV, ROC-AUC, `error_score=0.0`) on train; scores the test part (proba, decision function or labels); stores CV and test AUC, test PR-AUC, best params and every combination; keeps Random Forest impurity importances; writes 3 outputs. |
| `write_report(shape, n_pos, n_neg, n_train, n_test, family_results, rf_importances)` | 168-220 | Leaderboard sorted by test AUC, chosen parameters with explanations, top-15 RF importances, and a verdict by threshold (>= 0.75 usable, >= 0.68 moderate). |
| `write_detailed_report(family_results)` | 223-248 | Every combination per family with CV AUC mean and std, best first. |

Module level: constants and `HYPERPARAM_DOCS` (lines 30-55); `if __name__ == "__main__": main()` (251-252).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/predict_will_file_tuning.py:169, 208 | The winner is the family with the best **test** AUC, so the test split is used for selection and its AUC is optimistic. The product selects on CV and keeps an untouched week (decision record in run_tuning output; orion_ew/ablation.py:selection_folds for the locked week). |
| 2 | High | experiments/predict_will_file_tuning.py:30, 58-64 | Input is data/temporal_dataset.csv, built with experiments/build_temporal_features.py (density and bucket bugs). The `n` features (days of data) are in the matrix and carry the density fingerprint directly. |
| 3 | Medium | data/temporal_dataset.csv (mtime 2026-09-14) | The CSV is older than its builder experiments/build_temporal_dataset.py (2026-09-15), so the reported scores may come from an earlier builder version. |
| 4 | Medium | experiments/predict_will_file_tuning.py:122 | Random row split; the CSV has no host or date (see experiments/build_temporal_dataset.py note 2), so no device- or time-grouping is possible. |
| 5 | Low | experiments/predict_will_file_tuning.py:128 | `error_score=0.0` silently scores failed combinations as 0 instead of raising. |

### experiments/predict_will_file.py

| Item | Value |
|---|---|
| Lines | 169 |
| Last modified | 2026-09-23 |
| Purpose | First early-warning test: do pre-incident telemetry trends separate incident devices from control devices? Fits Logistic Regression and Random Forest on a 70/30 split and reports ROC-AUC, PR-AUC and RF importances. |
| Status | **Legacy.** Not referenced by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs. Output outputs/predict/predict_will_file_report.txt (2026-09-13) is not cited. This is the setup that experiments/build_temporal_dataset.py (docstring lines 4-7) was written to fix. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/temporal_features_incidents.csv (positives, from experiments/build_temporal_features.py); data/monthly_pull/controls/device_daily_detail.jsonl and the control telemetry via `tf.stream_series` |
| Writes | outputs/predict/predict_will_file_report.txt |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `load_positives()` | 41-48 | Reads the 150 feature columns and `opened_at` from the incident CSV; returns the feature matrix and the list of open dates. |
| `control_hosts()` | 51-61 | Sorted set of control host names from the control device-detail file. |
| `build_control_features(opened_dates)` | 64-85 | Gives each control host a random incident date (seed 42), streams its telemetry and computes the 10 stats per metric over `[ref - 30, ref - 3]`, without rounding. |
| `main()` | 88-123 | Stacks positives and controls, stratified 70/30 split (seed 42), scales for Logistic Regression (balanced), fits a 300-tree balanced Random Forest on raw features, records test ROC-AUC and PR-AUC, sorts RF importances, writes the report. |
| `write_report(n_pos, n_neg, n_train, n_test, results, importances)` | 126-165 | Writes setup, results table, top-12 importances and a threshold verdict (>= 0.70 "does carry signal", >= 0.60 "moderate", else "weak"). |

Module level: constants (lines 32-38) and `if __name__ == "__main__": main()` (168-169).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/predict_will_file.py:41-48 vs 82 | Positives are read from a CSV rounded to 4 decimals (experiments/build_temporal_features.py line 234); controls are computed here at full precision. This is the processing fingerprint that experiments/build_temporal_dataset.py lines 4-7 says gave a fake ROC-AUC near 0.97. Any AUC from this script is not valid. |
| 2 | High | experiments/predict_will_file.py:152-154 | The ">= 0.70: telemetry DOES carry early-warning signal ... justifies the Predict stage" verdict would fire on the leaked AUC. A thesis reader must not use outputs/predict/predict_will_file_report.txt as evidence. |
| 3 | Medium | experiments/predict_will_file.py:99 | Random split; positives come from several weekly pulls, controls from one (density bug, experiments/build_temporal_features.py note 1). |
| 4 | Low | experiments/predict_will_file.py:46-47 | Rows with an unparsable `opened_at` are kept as features but dropped from the date list; harmless here, but the two lists can differ in length. |
| 5 | Low | experiments/predict_will_file.py:71, 132 | Imports inside functions; `control_targets` logic is a fourth copy (see experiments/build_temporal_dataset.py, experiments/predict_watchlist.py, experiments/time_validation.py). |

## Part 2 - experiments/ (batch B)

### experiments/profile_labels.py

| Item | Value |
|---|---|
| Lines | 62 |
| Last modified | 2026-09-13 |
| Purpose | Sizing check: how many tickets get a weak hardware/software label from the close notes, and how many of those also have filing-time text. Prints counts and class balance only. |
| Status | **Legacy.** `grep -rn "profile_labels" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing (outside this report). Writes no file. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_raw.json (key `incidents`) |
| Writes | Nothing (stdout only) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `resolution_label(close_notes)` | 21-31 | Counts hardware and software keyword hits (sets `HW_RES_KW`, `SW_RES_KW`, lines 14-18) as substrings of the lower-cased close notes; returns the larger side, or `None` on a tie or empty note. |
| `main()` | 34-58 | Loads all incidents, counts tickets with text, with a label, and with both; prints totals and the label distribution. |

Module level: `INPUT` constant (line 12) and `if __name__ == "__main__": main()` (61-62).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/profile_labels.py:14-31 | Same substring matching problem as experiments/algorithm_benchmark.py note 1 (`"rma"` hits "information", `"nic"` hits "technician"). The counts it prints overstate the hardware class. |
| 2 | Low | experiments/profile_labels.py:14-31 | Exact copy of experiments/algorithm_benchmark.py:resolution_label (lines 71-88). The current labeller is orion_ew/labels.py:label_incidents / resolution_target. |
| 3 | Low | experiments/profile_labels.py:52-58 | Printed counts are not saved. Any class-balance figure quoted from this script cannot be traced to a file (NOT FOUND in outputs/). |

### experiments/pull_clean_controls.py

| Item | Value |
|---|---|
| Lines | 140 |
| Last modified | 2026-09-13 |
| Purpose | BigQuery pull of a "clean" control group: sample N devices (default 5,000) with no SNOW incident and download their daily event-category counts, saved in the same shape as the incident devices so Signal B can reuse them. |
| Status | **Legacy.** `grep -rn "pull_clean_controls" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing. Its output data/orion_clean_controls.json is read only by other research scripts: experiments/pull_metric_data.py (line 24) and experiments/signal_b_event_anomaly.py (line 44). The product's controls come from experiments/pull_temporal_controls.py via orion_ew/acquire.py (line 219). |
| Table pulled | `<project>.<dataset>.device_performance_event_daily_summary` (columns `computer_name, load_date, event_category, event_match_count`) |
| Date range | 2026-05-25 to 2026-08-28 (`WINDOW_START`, `WINDOW_END`, lines 40-41) |
| BigQuery cost | NOT FOUND. docs/PROJECT_EXPLAINED.md (section 3.3) lists "Early pulls ... before 9 Oct" with cost "earlier budget" only. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_orion_candidates.json, data/orion_match_results.json, orion_config.py (`QUERY_PROJECT`, `SOURCE_DATASET`), BigQuery |
| Writes | data/orion_clean_controls.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `parse_args()` | 44-47 | One option `--n-devices` (default 5000). |
| `incident_hostnames()` | 50-64 | Builds the exclusion set: lower-cased `cmdb_ci` of every candidate incident plus `hostname` and `resolved_name` of every matched device. |
| `main()` | 67-136 | Query 1 (78-93): distinct `computer_name` in the window, not in the exclusion list, ordered by `FARM_FINGERPRINT(name + 'control-seed')`, `LIMIT n` (reproducible pseudo-random sample). Query 2 (97-120): all event rows for those names in the window. Saves one record per device (`incident_count: 0`) plus window and counts. |

Module level: `sys.path` insert so `orion_config` imports (line 30); constants (35-41); `if __name__ == "__main__": main()` (139-140).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/pull_clean_controls.py:76-120 | Billing without a dry run and without `maximum_bytes_billed`. docs/AGENT_HANDOFF_REPORT.md (section 5, line 180) says the views are unpartitioned, so both queries scan the full column history whatever the date filter. |
| 2 | Medium | experiments/pull_clean_controls.py:84 | Exclusion compares `LOWER(computer_name)` with short ticket host names. The product host key is `LOWER(SPLIT(computer_name, '.')[OFFSET(0)])` (docs/AGENT_HANDOFF_REPORT.md section 7.2). A fully-qualified name would not match, so an incident device could enter the "clean" group. |
| 3 | Medium | experiments/pull_clean_controls.py:50-64 | "Clean" only means "no ticket in the files at pull time". Devices that file tickets in later weeks are not removed; the window (lines 40-41) is also older than the S0 window (27 Jul - 9 Oct). |
| 4 | Low | experiments/pull_clean_controls.py:84-91 | The exclusion list is sent as one array parameter; large lists push query size up but are not a correctness issue. |
| 5 | Low | experiments/pull_clean_controls.py:85 | Sampling is reproducible (fixed hash salt), so no extra seed is needed. |

### experiments/pull_incident_events.py

| Item | Value |
|---|---|
| Lines | 81 |
| Last modified | 2026-09-13 |
| Purpose | Re-pull the incident devices' event-category rows over the same window as the clean controls, with no per-device row cap (the docstring, lines 5-9, says the earlier match step kept only 20 rows per device). |
| Status | **Legacy.** `grep -rn "pull_incident_events" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing. Its output data/orion_incident_events.json is read only by experiments/signal_b_event_anomaly.py (line 43) and experiments/fusion.py (line 43). |
| Table pulled | `<project>.<dataset>.device_performance_event_daily_summary` (`computer_name, load_date, event_category, event_match_count`) |
| Date range | 2026-05-25 to 2026-08-28 (lines 27-28) |
| BigQuery cost | NOT FOUND (only "earlier budget", docs/PROJECT_EXPLAINED.md section 3.3). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/orion_match_results.json (written by pipeline/orion_full_match.py), orion_config.py, BigQuery |
| Writes | data/orion_incident_events.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `main()` | 31-77 | Maps each matched device's Orion `resolved_name` to its SNOW host name, queries all event rows for those names in the window (one query, lines 44-55), groups by device and saves one record per device with `incident_count: 1`. |

Module level: `sys.path` insert (line 18), constants (23-28), `if __name__ == "__main__": main()` (80-81).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/pull_incident_events.py:27-28, 47 | One fixed window for all devices, not cut at each ticket's open date. Rows after (and during) the incident are kept, and experiments/signal_b_event_anomaly.py:device_vectors (lines 84-100) sums every row. Signal B scores from this file are not early-warning evidence. The product ends each window `GAP` days before the reference date (orion_ew/features.py:build_training_set, lines 213-214; orion_ew/config.py line 50). |
| 2 | Medium | experiments/pull_incident_events.py:43-58 | Billing without a dry run or `maximum_bytes_billed` on an unpartitioned view. |
| 3 | Medium | experiments/pull_incident_events.py:58-69 | Devices with no rows in the window drop out silently; the saved count can be smaller than the matched set and the loss is only printed. |
| 4 | Low | experiments/pull_incident_events.py:44-50 | Same SQL as experiments/pull_clean_controls.py lines 97-103 (copy). |
| 5 | Low | experiments/pull_incident_events.py:69-70 | `incident_count` is hard-coded to 1, even for devices with several tickets. |

### experiments/pull_metric_data.py

| Item | Value |
|---|---|
| Lines | 127 |
| Last modified | 2026-09-13 |
| Purpose | BigQuery pull of Orion health-score metrics for Signal C: the daily overall "Performance Score" series and per-score aggregates (avg, min, poor days, days) for incident devices and clean controls. |
| Status | **Legacy.** `grep -rn "pull_metric_data" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing. Outputs are read only by experiments/signal_c_tuning.py (lines 39-40) and experiments/fusion.py (line 44). |
| Table pulled | `<project>.<dataset>.device_performance_category_daily_detail` (`computer_name, load_date, performance_key, performance_value, health_status`) |
| Date range | 2026-05-25 to 2026-08-28 (lines 29-30) |
| BigQuery cost | NOT FOUND (only "earlier budget", docs/PROJECT_EXPLAINED.md section 3.3). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/orion_match_results.json, data/orion_clean_controls.json, orion_config.py, BigQuery |
| Writes | data/orion_metric_incident.json, data/orion_metric_controls.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `daily_series(client, names)` | 40-59 | Query for the daily `Performance Score` value and `health_status` per device in the window; returns `{name: [rows]}`. |
| `key_aggregates(client, names)` | 62-86 | Query grouped by device and key for the 10 `SCORE_KEYS` (lines 33-37): average, minimum, count of 'Poor'/'Very Poor' days, number of days. |
| `pull_group(client, name_to_host, label)` | 89-101 | Runs both queries for one group and keeps devices that have any series or aggregate data. |
| `main()` | 104-123 | Builds the incident name map (matched devices) and the control name map, pulls both groups and writes two JSON files. |

Module level: `sys.path` insert (line 18), constants (23-37), `if __name__ == "__main__": main()` (126-127).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/pull_metric_data.py:29-30, 62-73 | Aggregates (average, minimum, poor days) cover the whole fixed window, including days after each ticket was opened. Signal C features built from them can see the incident itself. The product cuts at `ref_date - GAP` (orion_ew/features.py:build_training_set, lines 213-214). |
| 2 | Medium | experiments/pull_metric_data.py:112-116 | Four billed queries (two per group) with no dry run and no `maximum_bytes_billed`. |
| 3 | Medium | experiments/pull_metric_data.py:43, 64-65 | `SAFE_CAST(performance_value AS FLOAT64)` turns non-numeric values into NULL with no count reported. |
| 4 | Low | experiments/pull_metric_data.py:67 | Poor-day rule ('Poor', 'Very Poor') is hard-coded here and not shared with orion_ew. |

### experiments/pull_monthly_orion.py

| Item | Value |
|---|---|
| Lines | 164 |
| Last modified | 2026-09-13 |
| Purpose | For each weekly SNOW file, pull all 17 Orion tables for that week's ticket devices over `[first ticket - lookback, last ticket + 3 days]`, streamed to per-week JSONL files with a `.done` marker per table so a re-run resumes. |
| Status | **Legacy (superseded by scripts/pull_option_a.py).** Not run by orion_ew/, dashboard/, scripts/, run_pipeline.py or run_tuning.py. Its output folders data/monthly_pull/orion_week_2026-W35..W37/ are only a fallback in orion_ew/ingest.py:telemetry_files (lines 139-142), orion_ew/logs.py (line 61) and orion_ew/kg_impact.py (line 57). The fallback is not taken today: all option_a `.done` markers exist (orion_ew/ingest.py lines 131-138; docs/AGENT_HANDOFF_REPORT.md section 7.1 "Older pulls (superseded by option_a ...)"). Named in an audit text: scripts/run_audits.py (line 215). |
| Tables pulled | All 17 in `COLS` (lines 40-59) from `<project>.<dataset>`, e.g. device_daily_detail, device_performance_daily_summary, device_performance_event_daily_summary, application_crash_daily_log, system_events_daily_log, installed_application_daily_detail. |
| Date range | Per week: min ticket `opened_at` minus `--lookback` (default 30) to max `opened_at` plus `LOOKAHEAD` = 3 days (lines 33, 128-129). Fixed dates NOT FOUND in the file; existing folders are W35-W37. |
| BigQuery cost | NOT FOUND for this script. docs/PROJECT_EXPLAINED.md section 3.3 lists an early pull of "17 tables for 2,781 ticket PCs" before 9 Oct with cost "earlier budget", without naming a script. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/monthly_pull/snow_incidents_week_*.jsonl (from experiments/pull_monthly_snow.py), orion_config.py, BigQuery |
| Writes | data/monthly_pull/orion_week_<week>/<table>.jsonl and <table>.done |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `parse_args()` | 62-66 | Options `--week` (one ISO week, default all) and `--lookback` (default 30 days). |
| `read_week(path)` | 69-88 | Reads a weekly SNOW JSONL; returns the set of short host names (`cmdb_ci` before the first dot, lower case) and the min/max of `opened_at` (or `sys_created_on`). Bad lines are skipped. |
| `chunks(items, size)` | 91-93 | Yields slices of `size` items. |
| `pull_table(client, table, hosts, start, end, out_path)` | 96-120 | For each chunk of 1,500 hosts runs `SELECT *` on the table with the date window and the short-host key, writes every row as JSON; on error writes one `{"_error": ...}` line and carries on. |
| `process_week(client, week, snow_path, lookback)` | 123-143 | Computes the week's window, then pulls each table not yet marked done and writes the `.done` marker with the row count. |
| `main()` | 146-160 | Finds the weekly SNOW files (one or all) and runs `process_week` for each. |

Module level: `sys.path` insert (line 28), constants (32-59), `if __name__ == "__main__": main()` (163-164).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/pull_monthly_orion.py:40-59 vs 102 | The comment says the per-table column lists keep "huge tables ... cheap", but the query is `SELECT *`; `COLS` only sets the table order. With unpartitioned views (docs/AGENT_HANDOFF_REPORT.md line 180) each 1,500-host chunk (line 34) re-scans every column of the table. No dry run, no `maximum_bytes_billed`. |
| 2 | Medium | experiments/pull_monthly_orion.py:117-119, 140-142 | A failed query only writes an `_error` line, and the `.done` marker is still written. A resume then skips the table, so missing data looks complete. |
| 3 | Medium | experiments/pull_monthly_orion.py:33, 129 | Raw files hold up to 3 days after the last ticket. Safe in the product (orion_ew/features.py:build_training_set ends windows at `ref_date - GAP`, lines 213-214), but a script that reads these files without that cut sees post-ticket data. |
| 4 | Medium | scripts/run_audits.py:215 | The audit text says positives were downloaded by this script. Ingest now reads the S0 option_a pull instead (orion_ew/ingest.py lines 131-138), so that sentence may be stale. |
| 5 | Low | experiments/pull_monthly_orion.py:99 | `open(out_path, "w")` restarts an unfinished table from zero, so an interrupted table is paid for again. |

### experiments/pull_monthly_snow.py

| Item | Value |
|---|---|
| Lines | 152 |
| Last modified | 2026-10-10 |
| Purpose | Single-stream pull of SNOW incidents from the ticketing API for the last N days (newest first), appended one JSON line at a time to one file per ISO week, with a resume state file. |
| Status | **Still used (outputs), script superseded.** Its weekly files data/monthly_pull/snow_incidents_week_*.jsonl are read by the product: orion_ew/ingest.py (line 221), orion_ew/acquire.py (line 199), orion_ew/vectordb.py (line 42). docs/AGENT_HANDOFF_REPORT.md (line 267) lists it as "Older SNOW pull (single stream; `--state`)"; new weeks are pulled with scripts/pull_snow_weeks.py. |
| Source | SNOW REST API (URL and headers imported from pipeline/snow_orion_bulk_analysis.py, lines 37-51; URL masked here). Not BigQuery. |
| Date range | "Last `--days` days" from the run date (default 30, lines 43, 84), optionally stopped at `--stop-before`. Fixed dates NOT FOUND in the file. docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 356) shows one run with `--days 22 --stop-before 2026-09-14`. |
| Cost | No BigQuery. docs/AGENT_HANDOFF_REPORT.md section 7.4 lists SNOW pulls as "free (API)" (for W38-W41, pulled with scripts/pull_snow_weeks.py). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | SNOW API; data/monthly_pull/snow_pull_state.json (or the `--state` file) |
| Writes | data/monthly_pull/snow_incidents_week_<YYYY-Www>.jsonl (append), the state file |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `parse_args()` | 41-48 | Options `--days` (30), `--max-pages` (4000), `--stop-before` (date), `--state` (resume file). |
| `incident_date(incident)` | 51-53 | First 10 characters of `opened_at` (or `sys_created_on`). |
| `iso_week(incident)` | 56-63 | ISO week label `YYYY-Www` of the open date, or `"unknown"`. |
| `load_state(path)` | 66-70 | Loads the resume state or returns a fresh one (`offset`, `total`, `fetched`, `week_counts`). |
| `save_state(state, path)` | 73-75 | Writes the state as JSON. |
| `main()` | 78-148 | Pages through the API (250 per page) from the saved offset; skips tickets older than `--stop-before` and stops when a whole page is older; appends each ticket to its week file; checkpoints the offset after every page; stops on HTTP error, empty page, page cap or end of data. Inner `week_handle(week)` (87-91) keeps one append handle per week. |

Module level: `sys.path` insert to pipeline/ (line 32), TLS warnings disabled (line 35), constants (37-38), `if __name__ == "__main__": main()` (151-152).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/pull_monthly_snow.py:35, 100 | `verify=False` with TLS warnings switched off, on a request that carries the API auth headers. Same pattern in pipeline/snow_orion_bulk_analysis.py (line 113). |
| 2 | Medium | experiments/pull_monthly_snow.py:83-84, 98-100 | Offset paging over a moving "last N days, newest first" list: tickets created during the pull shift the pages, so some can be read twice and some skipped. Duplicates are removed at ingest (docs/AGENT_HANDOFF_REPORT.md section 7.1, "de-duplicates by ticket number, keep last"); skipped tickets are not recovered. |
| 3 | Medium | experiments/pull_monthly_snow.py:84, 70 | The window is relative to the run time and the state file does not store the actual dates. The pull cannot be reproduced from the files alone. |
| 4 | Medium | experiments/pull_monthly_snow.py:90 | Week files are opened in append mode. A new run with a fresh `--state` over an overlapping range appends duplicates (W40 holds an older partial pull, docs/AGENT_HANDOFF_REPORT.md section 7.1). |
| 5 | Low | experiments/pull_monthly_snow.py:117-132 | Rows are written before the offset is saved; a crash in between re-writes that page on resume (more duplicates, handled by ingest). |
| 6 | Low | experiments/pull_monthly_snow.py:84, 114 | Sorting is by `sys_created_on` but the cutoff uses `opened_at`; the "whole page older" stop rule assumes both orders agree. |

### experiments/pull_temporal_controls.py

| Item | Value |
|---|---|
| Lines | 92 |
| Last modified | 2026-09-15 |
| Purpose | Draw 10,000 "no ticket" control devices from Orion and pull their 4 core daily telemetry tables for the prediction test. |
| Status | **Still used (its sample).** The product's control set is read from this script's output: orion_ew/acquire.py:control_hosts (lines 217-234, docstring "chosen once by experiments/pull_temporal_controls.py") reads data/monthly_pull/controls/device_daily_detail.jsonl and caches data/bq/control_hosts.json; orion_ew/ingest.py:telemetry_files uses it (line 133). The draw is documented in scripts/run_audits.py (lines 196-203). The control telemetry rows themselves are only a fallback (orion_ew/ingest.py lines 139-142); today the S0 option_a pull supplies them. |
| Tables pulled | Sample from `<project>.<dataset>.device_performance_daily_summary`; then `SELECT *` from device_performance_daily_summary, device_performance_event_daily_summary, application_crash_daily_log, device_daily_detail (lines 25-26). |
| Date range | 2026-07-27 to 2026-09-13 (lines 22-23) |
| BigQuery cost | NOT FOUND. docs/PROJECT_EXPLAINED.md section 3.3: "4 core tables for 10,000 random clean controls", cost "earlier budget". |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/monthly_pull/snow_incidents_week_*.jsonl, orion_config.py, BigQuery |
| Writes | data/monthly_pull/controls/<table>.jsonl (4 files) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `incident_hosts()` | 29-41 | Short host names (lower case, before the first dot) of every `cmdb_ci` in the weekly SNOW files. |
| `main()` | 44-88 | Query 1 (51-65): distinct short host names in the window, minus incident hosts, ordered by `FARM_FINGERPRINT(host || 'ctrl')`, `LIMIT 10000`. Then for each of the 4 tables and each chunk of 1,500 hosts, `SELECT *` rows in the window and write them as JSON lines. |

Module level: `sys.path` insert (line 16), constants (20-26), `if __name__ == "__main__": main()` (91-92).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/pull_temporal_controls.py:68-87 | 4 tables x 7 chunks of `SELECT *` (plus the sample query), each a full scan of an unpartitioned view; no dry run and no `maximum_bytes_billed`. The docstring (line 5) calls it "cheap". The product pull does a dry run first (orion_ew/acquire.py line 178). |
| 2 | Medium | experiments/pull_temporal_controls.py:71-87 | No error handling and no `.done` marker. A crash leaves a partial device_daily_detail.jsonl, and orion_ew/acquire.py:control_hosts would then freeze a smaller control set into data/bq/control_hosts.json. |
| 3 | Low | experiments/pull_temporal_controls.py:29-41 | Exclusion uses host names from the week files present at draw time only (W35-W37, scripts/run_audits.py line 199); no serials, no later tickets. Handled downstream: controls with any ticket are dropped from the negatives (scripts/run_audits.py lines 205-213). |
| 4 | Low | experiments/pull_temporal_controls.py:22-23 | Window ends 2026-09-13, older than the S0 window (to 9 Oct); fine for the fixed sample, stale for the telemetry rows. |
| 5 | Low | experiments/pull_temporal_controls.py:13-14, 31 | Unused imports (`defaultdict`, `datetime`); `import glob` inside a function. |

### experiments/retune_signals_monthly.py

| Item | Value |
|---|---|
| Lines | 58 |
| Last modified | 2026-09-23 |
| Purpose | Re-tune Signal B (event and crash columns) and Signal C (health and utilisation columns) as column subsets of data/temporal_dataset.csv, using the shared exhaustive harness in experiments/tune_numeric.py. |
| Status | **Legacy.** `grep -rn "retune_signals_monthly" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing. Its outputs outputs/signals/signal_{b,c}_monthly_* (dated 2026-09-14) are not cited by orion_ew/, outputs/thesis/results, THESIS_STATUS.md or docs. The product tunes in run_tuning.py / orion_ew/tuning/. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/temporal_dataset.csv (from experiments/build_temporal_dataset.py) |
| Writes (via `tn.run`) | outputs/signals/signal_b_monthly_report.txt, signal_b_monthly_detailed.txt, signal_b_monthly_results.json; the same three for signal_c |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `load()` | 23-29 | Reads the CSV; column 0 is the label, the rest are features; returns `y`, `x` and feature names. |
| `metric_of(col)` | 32-33 | Metric name = column name without its last `_stat` part (safe: none of the 10 stat names has an underscore, experiments/build_temporal_dataset.py line 24). |
| `subset(x, feature_names, metrics)` | 36-38 | Keeps the columns whose metric is in the given set. |
| `main()` | 41-54 | Runs `tn.run` on the 6 Signal B metrics (lines 17-18) and on the 9 Signal C metrics (lines 19-20). |

Module level: `import tune_numeric as tn` (line 12, only works from inside experiments/), constants (14-20), `if __name__ == "__main__": main()` (57-58).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/retune_signals_monthly.py:23-29 | The CSV has no host or date column (experiments/build_temporal_dataset.py note 2), so whatever split `tn.run` uses cannot group by device or time. Scores are not comparable to the product's time-ordered evaluation (orion_ew/evaluation.py). |
| 2 | Medium | experiments/retune_signals_monthly.py:4-5 | Label 1 is "any incident", not the device-health target (experiments/build_temporal_dataset.py note 3). The "Signal B/C" numbers in outputs/signals/*_monthly_* answer a different question from the thesis RQ1. |
| 3 | Low | experiments/retune_signals_monthly.py:14 | Outputs (2026-09-14 01:46-01:51) were made after data/temporal_dataset.csv (2026-09-14 01:07), but experiments/build_temporal_dataset.py and experiments/tune_numeric.py were edited later (2026-09-15). The saved reports may not match the current code. |
| 4 | Low | experiments/retune_signals_monthly.py:17-20 | Hard-coded metric lists; a new metric in the dataset would silently join neither signal. |

### experiments/search_strategy_comparison.py

| Item | Value |
|---|---|
| Lines | 165 |
| Last modified | 2026-09-23 |
| Purpose | Compare three hyperparameter search methods (GridSearchCV, RandomizedSearchCV, HalvingRandomSearchCV) on the TF-IDF + Logistic Regression text pipeline: best CV macro-F1, number of candidates and fits, time. |
| Status | **Legacy.** Not referenced by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py or THESIS_STATUS.md. Only mention: docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 93), an archived doc. Output outputs/benchmark/search_strategy_report.txt (2026-09-13) is not cited in current docs or outputs/thesis/results. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_raw.json via `algorithm_benchmark.load_dataset` |
| Writes | outputs/benchmark/search_strategy_report.txt |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `pipe()` | 60-62 | TF-IDF (English stop words) + Logistic Regression (L2, liblinear, 2,000 iterations). |
| `grid_size(grid)` | 65-69 | Number of combinations in a discrete grid. |
| `main()` | 72-106 | Same 80/20 split as the benchmark (seed 42), keeps a stratified sample of up to 12,000 training rows, 3-fold stratified CV; runs Grid on `FINE_GRID` (84 points), Random on `WIDE_DIST` with the same number of draws, and Halving on `WIDE_DIST` (factor 3, min 1,500 rows); records best macro-F1, candidates, fits and time. |
| `write_report(n_tune, n_grid, runs)` | 109-161 | Writes strategies, why grid alone is not enough, the results table and a "deduction" with a decision rule. |

Module level: constants and grids (lines 33-57), `if __name__ == "__main__": main()` (164-165).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/search_strategy_comparison.py:153-154 | "HalvingRandomSearchCV evaluated the most candidates in the least time" is fixed text, written whatever the measured results are. |
| 2 | Medium | experiments/search_strategy_comparison.py:155-158 | `full_space = 3 * 6 * 5 * 2 * 2 * 5 * 20` uses an assumed "~classifier combos" factor of 20; the "hundreds of thousands of fits" claim is not measured. |
| 3 | Medium | experiments/search_strategy_comparison.py:31, 73-75 | Inherits the substring keyword labels and random split of experiments/algorithm_benchmark.py (notes 1-2 there). |
| 4 | Low | experiments/search_strategy_comparison.py:86-91 | Grid searches a small space and Random/Halving a wide one, so a score gap mixes "method" with "search space". |
| 5 | Low | experiments/search_strategy_comparison.py:96 | For Halving, "model fits" counts early fits on 1,500 rows the same as full fits. |
| 6 | Low | experiments/search_strategy_comparison.py:118 | Calls the model "deployed"; the product text model is now set by orion_ew/labels.py (docstring lines 4-6). |

### experiments/signal_a_monthly_tuning.py

| Item | Value |
|---|---|
| Lines | 166 |
| Last modified | 2026-09-23 |
| Purpose | Exhaustive GridSearchCV for 10 text-classifier families (grids from experiments/signal_a_tuning.py) on the weekly SNOW files, labelled hardware/software from close-note keywords; records every combination's CV macro-F1 and a held-out test macro-F1 per family. |
| Status | **Legacy (cited, but superseded).** orion_ew/labels.py docstring (lines 4-6) says the text model is "tuned in experiments/signal_a_monthly_tuning.py (5,344 combinations)", and 5,344 matches the sum of `combinations_tried` in outputs/signals/signal_a_monthly_results.json. Its Logistic Regression best parameters (C 30, balanced, 1-2 grams, min_df 1, sublinear tf) equal the untuned default in orion_ew/config.py (lines 151-153). But that default is overridden by artifacts/tuned_params.json `text_model` (orion_ew/config.py line 176): C 10, `class_weight` null, `sublinear_tf` false, which comes from the product study orion_ew/tuning/text.py (line 61). Not run by any product code. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/monthly_pull/snow_incidents_week_*.jsonl (all weeks present at run time) |
| Writes | outputs/signals/signal_a_monthly_report.txt, outputs/signals/signal_a_monthly_detailed.txt, outputs/signals/signal_a_monthly_results.json (all dated 2026-09-14) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `resolution_label(close_notes)` | 39-49 | Substring keyword vote, hardware vs software (copy of experiments/algorithm_benchmark.py lines 78-88). |
| `load_monthly()` | 52-68 | Reads every weekly SNOW line, keeps tickets with a label and non-empty `short_description + description`. |
| `clean(params)` | 71-72 | Turns tuples into lists so parameters can be saved as JSON. |
| `main()` | 75-120 | Stratified 80/20 split (seed 42); tuning sample up to 12,000 rows, 4,000 for KNN / Decision Tree / Random Forest; 3-fold CV GridSearchCV per family on `sat.TFIDF_GRID` + family grid; refits the best on the full train split and scores the test split; stores all combinations sorted by CV score; writes the three outputs. |
| `write_summary(total, family_results)` | 123-141 | Summary report: hyperparameter glossary, leaderboard sorted by test macro-F1, chosen parameters per family. |
| `write_detailed(family_results)` | 144-162 | Every combination per family with CV mean +/- std, best marked "CHOSEN". |

Module level: `import signal_a_tuning as sat` (line 20, works only from inside experiments/), constants and keyword sets (22-36), `if __name__ == "__main__": main()` (165-166).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | orion_ew/labels.py:4-6 | Stale citation: the docstring says the live text model was tuned here, but the live parameters come from artifacts/tuned_params.json (orion_ew/tuning/text.py). A thesis reader could quote "5,344 combinations" for the current model. |
| 2 | Medium | experiments/signal_a_monthly_tuning.py:52-68 | No de-duplication by ticket number. The weekly files can hold the same ticket twice (docs/AGENT_HANDOFF_REPORT.md section 7.1), so copies can land in both train and test. |
| 3 | Medium | experiments/signal_a_monthly_tuning.py:80-81 | Random stratified split. Near-identical catalog tickets fall on both sides; the product also reports a template-grouped score (orion_ew/labels.py:train_text_model, lines 177-185). |
| 4 | Medium | experiments/signal_a_monthly_tuning.py:32-49 | Target is the old substring keyword label, not orion_ew/labels.py:resolution_target (lines 139-144). Tuned parameters were chosen for a different target from the one the product trains on. |
| 5 | Medium | experiments/signal_a_monthly_tuning.py:124, 131 | Leaderboard is sorted by test macro-F1, i.e. families are compared on the test split. In the saved JSON Logistic Regression is not the top family by test macro-F1 (Passive Aggressive, Linear SVM, Ridge, SGD and KNN score higher), so its choice is not "the winner" of this table. |
| 6 | Low | experiments/signal_a_monthly_tuning.py:22, 54 | Globs all week files now present (W35-W41). A re-run uses more data than the 2026-09-14 outputs. |
| 7 | Low | experiments/signal_a_monthly_tuning.py:93 | Heavy families are tuned on 4,000 rows, others on 12,000, so CV scores are not like for like. |
| 8 | Low | experiments/signal_a_monthly_tuning.py:9 | Unused import `csv`. |

### experiments/signal_a_tuning.py

| Item | Value |
|---|---|
| Lines | 256 |
| Last modified | 2026-09-23 |
| Purpose | First exhaustive GridSearchCV over 10 text-classifier families (shared TF-IDF grid x family grid) on the older single SNOW file, with a leaderboard and a fixed "deploy Logistic Regression" decision. Also the source of the grids reused by the monthly version. |
| Status | **Legacy.** Not used by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md or docs. Only other experiments use it: experiments/signal_a_monthly_tuning.py (line 20, imports `families`, `build_pipeline`, `TFIDF_GRID`, `HYPERPARAM_DOCS`) and a comment in experiments/fusion.py (line 49). Outputs outputs/signals/signal_a_tuning_report.txt and signal_a_tuning_results.json (2026-09-13) are not cited. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_raw.json via `algorithm_benchmark.load_dataset` |
| Writes | outputs/signals/signal_a_tuning_report.txt, outputs/signals/signal_a_tuning_results.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `build_pipeline(estimator, needs_svd)` | 79-84 | TF-IDF (English stop words), optional TruncatedSVD (seed 42), then the classifier. |
| `families()` | 87-128 | Returns 10 families with estimator, SVD flag, discrete grid and a one-line reason: two Naive Bayes, KNN, Decision Tree, Logistic Regression, Linear SVM, SGD, Passive Aggressive, Ridge, Random Forest. |
| `clean(params)` | 131-132 | Tuples to lists for JSON. |
| `top_configs(search, k=5)` | 135-140 | Top k combinations by mean CV macro-F1 with their std. |
| `main()` | 143-187 | Stratified 80/20 split (seed 42); tuning sample up to 12,000 rows (4,000 for heavy models); 3-fold CV GridSearchCV per family on `TFIDF_GRID` (lines 49-54) + family grid; refits the best on the full train split, scores the test split; saves results. |
| `write_report(total, n_train, n_test, n_tune, family_results)` | 190-252 | Writes method, setup, glossary, TF-IDF grid, leaderboard by test macro-F1, chosen parameters, and the decision (lines 235-249). |

Module level: constants, grid and glossary (lines 36-76), `if __name__ == "__main__": main()` (255-256).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/signal_a_tuning.py:236, 246-249 | The decision is fixed in code: Logistic Regression is "deployed" whatever the gap to the winner; the text "within {gap}" is printed for any gap size. |
| 2 | Medium | experiments/signal_a_tuning.py:191, 239 | Families are ranked and the "winner" named by held-out test macro-F1, so the test split is used for model selection. |
| 3 | Medium | experiments/signal_a_tuning.py:34, 146-147 | Inherits the substring keyword labels and random split from experiments/algorithm_benchmark.py (notes 1-2 there). |
| 4 | Low | experiments/signal_a_tuning.py:49-54, 87-128 | Duplicated in the product with different values: orion_ew/estimators.py `TFIDF_GRID` (line 88, `min_df` [1, 3], no `max_features`) and `TEXT_FAMILIES` (line 90). Numbers from this file and from orion_ew/tuning/text.py are not comparable. |
| 5 | Low | experiments/signal_a_tuning.py:9-10 | "Hundreds of thousands of fits" for a full grid is a claim, not a measured count. |
| 6 | Low | experiments/signal_a_tuning.py:110 | `LinearSVC()` has no `random_state`; other stochastic models are seeded. |

### experiments/signal_b_event_anomaly.py

| Item | Value |
|---|---|
| Lines | 256 |
| Last modified | 2026-09-23 |
| Purpose | Signal B benchmark: build a device x event-category count matrix for incident devices and clean controls, fit unsupervised anomaly detectors on a train split, compare test ROC-AUC / average precision, then score every incident device with the best detector. |
| Status | **Legacy.** `grep -rn "signal_b_event_anomaly" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing. Only experiments/signal_b_tuning.py imports it (line 35). Outputs outputs/signals/signal_b_report.txt, signal_b_results.json, signal_b_device_scores.csv (2026-09-13) are not referenced anywhere else. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/orion_incident_events.json (experiments/pull_incident_events.py), data/orion_clean_controls.json (experiments/pull_clean_controls.py) |
| Writes | outputs/signals/signal_b_report.txt, outputs/signals/signal_b_results.json, outputs/signals/signal_b_device_scores.csv |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `ResultTracker` (`__init__`, `log`, `save`) | 58-71 | Collects step notes, prints them, and saves them with extra results to JSON. |
| `bucket_to_number(value)` | 74-81 | Turns a count bucket such as "50-99" into its midpoint and "100+" into 100; no number gives 0. |
| `device_vectors(devices, label)` | 84-100 | Sums bucket counts per category for the 11 `SIGNAL_CATEGORIES` (lines 51-54) over all of a device's rows; skips devices with no rows or a zero total. |
| `normalize(scores)` | 103-105 | Min-max scaling to [0, 1] (zeros if constant). |
| `evaluate_detectors(x_train, x_test, raw_test)` | 108-127 | Two baselines on raw test counts (total, std across categories) and three detectors fit on train: Isolation Forest (200 trees, seed 42), LOF (`novelty=True`, 20 neighbours), One-Class SVM (`nu` 0.1). |
| `score_all(name, features_all, raw_counts)` | 130-143 | Refits the chosen detector on all devices and scores all of them. |
| `main()` | 146-202 | Loads both groups, builds the matrix, stratified 70/30 split (seed 42), `log1p` + scaler fit on train, scores test, ranks detectors by test ROC-AUC, refits the best on all data and exports scores for incident devices only. |
| `write_report(labels, raw_counts, benchmark, best, n_train, n_test)` | 205-252 | Report: purpose, data counts, category totals, detectors, results table, decision, limitations. |

Module level: constants (lines 43-55), `if __name__ == "__main__": main()` (255-256).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/signal_b_event_anomaly.py:84-100 | Counts cover the whole fixed window (2026-05-25 to 2026-08-28, see experiments/pull_incident_events.py lines 27-28), including days during and after each ticket. The ROC-AUC measures "had an incident in the window", not early warning. |
| 2 | Medium | experiments/signal_b_event_anomaly.py:181-182 | The best detector is picked by test ROC-AUC and the same test ROC-AUC is reported for it (optimistic). |
| 3 | Medium | experiments/signal_b_event_anomaly.py:245-248 | "Limitations" text is stale: the incident file is now the uncapped re-pull (line 43 comment), and the "7-day SNOW pull" is hard-coded text. |
| 4 | Medium | experiments/signal_b_event_anomaly.py:189-194 | Writes real host names to outputs/signals/signal_b_device_scores.csv; scores come from a refit on all devices (in-sample), not held-out. |
| 5 | Low | experiments/signal_b_event_anomaly.py:74-81 | Bucket midpoints are an approximation ("100+" counts as 100). |
| 6 | Low | experiments/signal_b_event_anomaly.py:76 | `import re` inside a function. The product has its own event features (orion_ew/features.py), so this file is not duplicated there. |

### experiments/signal_b_tuning.py

| Item | Value |
|---|---|
| Lines | 247 |
| Last modified | 2026-09-23 |
| Purpose | Tune the three Signal B anomaly detectors over hyperparameters and feature representation (raw, log1p, log1p+scale) with a fit / validation / test split, plus two baselines. |
| Status | **Legacy.** `grep -rn "signal_b_tuning" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing. Outputs outputs/signals/signal_b_tuning_report.txt and signal_b_tuning_results.json (2026-09-13) are not cited. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/orion_incident_events.json, data/orion_clean_controls.json (paths imported from experiments/signal_b_event_anomaly.py) |
| Writes | outputs/signals/signal_b_tuning_report.txt, outputs/signals/signal_b_tuning_results.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `normalize(scores)` | 71-73 | Min-max to [0, 1] (copy of experiments/signal_b_event_anomaly.py lines 103-105). |
| `represent(raw, mode, scaler=None)` | 76-81 | Raw counts, `log1p`, or `log1p` then the fitted scaler. |
| `make_detector(name, params)` | 84-89 | Isolation Forest (seed 42), LOF (`novelty=True`) or One-Class SVM (RBF). |
| `anomaly_score(name, model, features)` | 92-98 | Higher = more anomalous for each detector. |
| `grid_dicts(grid)` | 101-103 | All combinations of a grid as a list of dicts. |
| `main()` | 106-178 | Builds the matrix (via `device_vectors`); stratified 60/20/20 split (seed 42); scaler fit on the fit part; baselines scored on validation and test; for each detector tries every representation x grid point (`GRIDS`, lines 63-68), keeps the best validation ROC-AUC, refits on the fit part and scores test; sorts by test ROC-AUC; writes outputs. Inner `features_for(mode, subset)` (126-127). |
| `write_report(n_incident, n_clean, n_fit, n_val, n_test, results)` | 181-243 | Report: reasons, setup, glossary, untuned parameters, grids, leaderboard by test ROC-AUC, chosen parameters, decision text. |

Module level: constants, glossary, grids (lines 37-68), `if __name__ == "__main__": main()` (246-247).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/signal_b_tuning.py:35, 112 | Uses the same whole-window event counts as experiments/signal_b_event_anomaly.py (note 1): post-ticket days are included, so ROC-AUC values are not early-warning evidence. |
| 2 | Medium | experiments/signal_b_tuning.py:236-239 | "Event-only anomaly scores are a WEAK signal ... do not separate incident from healthy devices well" is fixed text, printed whatever the measured AUC is. |
| 3 | Medium | experiments/signal_b_tuning.py:171, 229, 240 | The final pick across detectors uses test ROC-AUC (within a detector, validation is used correctly). The rule "prefer the baseline if it ties" (line 240) is text only; it is not coded. |
| 4 | Low | experiments/signal_b_tuning.py:150-154, 160 | Failed fits are skipped silently (`except Exception: continue`) and not counted; if every fit of a detector failed, `best` is `None` and line 160 would crash. |
| 5 | Low | experiments/signal_b_tuning.py:71-73 | `normalize` is copied instead of imported. |

### experiments/signal_c_tuning.py

| Item | Value |
|---|---|
| Lines | 309 |
| Last modified | 2026-09-23 |
| Purpose | Signal C: turn health-score metrics into an anomaly score and compare Z-Score, CUSUM and two simple baselines with tuned Isolation Forest, LOF and One-Class SVM (fit / validation / test). |
| Status | **Legacy.** `grep -rn "signal_c_tuning" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing. Outputs outputs/signals/signal_c_tuning_report.txt and signal_c_tuning_results.json (2026-09-13) are not cited. The product's metric anomaly study is orion_ew/metric_anomaly.py. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/orion_metric_incident.json, data/orion_metric_controls.json (from experiments/pull_metric_data.py) |
| Writes | outputs/signals/signal_c_tuning_report.txt, outputs/signals/signal_c_tuning_results.json |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `normalize(scores)` | 76-78 | Min-max to [0, 1]. |
| `load_devices(path, label)` | 81-83 | Loads a metric file and tags each device with its label. |
| `device_record(device)` | 86-100 | From one device: numeric daily Performance Scores, share of Poor/Very Poor days, mean and min score, average per score key, and bad-day rate per key. |
| `build_matrix(records, fit_medians)` | 103-120 | 22 columns (avg and bad rate for 10 keys, `perf_min`, `pct_poor`); missing values filled with the fit-set median. |
| `column_medians(records)` | 123-130 | Per-column medians on the given (fit) records. |
| `zscore_anomaly(records, fit_mean, fit_std)` | 133-142 | How far below the fit-set mean a device's mean score sits (missing gives 0). |
| `cusum_anomaly(records, target)` | 145-154 | One-sided CUSUM of `target - value` over the daily series; score = peak. |
| `make_detector(name, params)` | 157-162 | Isolation Forest (seed 42), LOF (`novelty=True`), One-Class SVM (RBF). |
| `anomaly_score(name, model, features)` | 165-166 | Higher = more anomalous. |
| `grid_dicts(grid)` | 169-171 | All grid combinations. |
| `main()` | 174-244 | Stratified 60/20/20 split (seed 42); medians, mean, std and CUSUM target (median) from the fit part; scaler fit on fit part; 4 baselines scored on validation and test; grid search per detector on validation ROC-AUC over raw/scaled features, refit on fit part, score test; sort by test ROC-AUC; write outputs. Inner `feats(mode, subset)` (194-195). |
| `write_report(n_incident, n_clean, n_fit, n_val, n_test, results)` | 247-305 | Report: purpose, data, glossary, untuned parameters, grids, leaderboard by test ROC-AUC, chosen parameters, decision text. |

Module level: constants, glossary, grids (lines 39-73), `if __name__ == "__main__": main()` (308-309).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/signal_c_tuning.py:86-100 | All features cover the whole fixed window (2026-05-25 to 2026-08-28, experiments/pull_metric_data.py note 1), including days after the ticket. The ROC-AUC values are not early-warning evidence. The product CUSUM, orion_ew/metric_anomaly.py:cusum_scores (line 64), ends at `ref_date - GAP` (line 92). |
| 2 | Medium | experiments/signal_c_tuning.py:145-154 | CUSUM peak grows with the number of days below target, so devices with longer series score higher (coverage bias). The product version standardises by each device's own first 7 days (orion_ew/metric_anomaly.py lines 7-8). |
| 3 | Medium | experiments/signal_c_tuning.py:237, 294 | The overall winner is chosen by test ROC-AUC; "the winner is chosen on held-out ROC-AUC" (line 299) is selection on test. The "keep a simple baseline if it wins" rule (line 300) is text only. |
| 4 | Low | experiments/signal_c_tuning.py:116-117 | If a fit median is NaN, the fallback median is computed on all records, including validation and test (small leak). |
| 5 | Low | experiments/signal_c_tuning.py:223-224, 229 | Failed fits are skipped silently; if all fail, `best` is `None` and line 229 crashes. |
| 6 | Low | experiments/signal_c_tuning.py:262 | "Only a minority of devices have performance-score telemetry" is fixed text, not computed. |

### experiments/time_validation.py

| Item | Value |
|---|---|
| Lines | 205 |
| Last modified | 2026-09-23 |
| Purpose | Time check for the early-warning Random Forest: train on earlier ISO weeks, test on the latest week, and compare with a random 70/30 split (ROC-AUC, base rate, precision@K). |
| Status | **Legacy** for the product; shared helper for other experiments. Not used by orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py or THESIS_STATUS.md. Imported as `tv` by experiments/control_sanity_check.py (line 27), experiments/fleet_scoring.py (line 27), experiments/label_cleaning_compare.py (line 20) and experiments/lead_time_sweep.py (line 21) for `feature_vector`, `build_dated`, `control_targets`, `tuned_rf`, `precision_at_k`, `FEATS`, `FEATURE_COLS`. Only doc mention: docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 95), an archived doc. The product's time-ordered evaluation is orion_ew/backtest.py and orion_ew/evaluation.py. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | Incident targets and telemetry via `build_temporal_features` (`tf.load_incident_targets`, `tf.stream_series` with bases `orion_week_*` and `controls`); data/monthly_pull/controls/device_daily_detail.jsonl |
| Writes | outputs/predict/time_validation_report.txt (2026-09-23) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `feature_vector(series_for_host, ref_date)` | 36-45 | Window `[ref - LOOKBACK, ref - GAP]`; 10 stats per metric from `tf.temporal_features`, rounded to 6 decimals; also says whether any data exists. |
| `build_dated(targets, base, label)` | 48-59 | One row per host with data: host, ISO week of the reference date, reference date, label, features. |
| `control_targets(opened_dates)` | 62-72 | Control host list from the controls file; each host gets a reference date drawn at random (seed 42) from the incident dates. |
| `tuned_rf()` | 75-77 | Random Forest: 400 trees, depth 20, `sqrt` features, leaf 5, balanced, seed 42. |
| `precision_at_k(y_true, risk, ks)` | 81-84 | Share of positives in the top K for K in 10, 25, 50, 100, 200. |
| `main()` | 87-139 | Builds positives and negatives; the last ISO week is the test week, earlier weeks train; fits and scores the forecast split; fits and scores a stratified 70/30 random split (seed 42); writes the report. |
| `fmt_week(w)` | 142-143 | `(year, week)` to `YYYY-Www`. |
| `write_report(...)` | 146-201 | Report: counts per week, random vs future ROC-AUC table with a verdict, precision@K table, plain-English meaning, limitations. |

Module level: constants (lines 28-33), `if __name__ == "__main__": main()` (204-205).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | experiments/time_validation.py:90, 94, 32 | Positives are read from the overlapping `orion_week_*` pulls and negatives from the single `controls` pull, and the `n` (days) stat is a feature. This is the "data density" fingerprint of experiments/build_temporal_features.py (note 1). Both AUCs can be inflated, and the "genuine forecast" verdict (lines 172-174) can fire on it. docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 95) quotes that verdict; it is an archived doc, not a current result. |
| 2 | Medium | experiments/time_validation.py:102-106 | One test week only (the last), no repeats or confidence interval. The product backtest uses several folds (orion_ew/backtest.py). |
| 3 | Medium | experiments/time_validation.py:172-178, 195-196 | Verdict thresholds (0.65 / 0.55) and "Only ~2.5 weeks of incident data" are fixed text. |
| 4 | Medium | experiments/time_validation.py:62-72 | Control week labels come from randomly drawn reference dates, so the "future week" negatives are synthetic (stated in the report, line 198); control hosts are not filtered against incident hosts. |
| 5 | Low | experiments/time_validation.py:36-45, 75-77 | `feature_vector` is the same code as experiments/build_temporal_dataset.py:feature_vector; `tuned_rf` repeats the product default `PREDICTOR` (orion_ew/config.py lines 148-150), which the product overrides from artifacts/tuned_params.json (now Extra Trees). |

### experiments/tune_numeric.py

| Item | Value |
|---|---|
| Lines | 192 |
| Last modified | 2026-09-15 |
| Purpose | Reusable exhaustive tuning harness for numeric features: GridSearchCV (4-fold, ROC-AUC) over 10 algorithm families, held-out test ROC-AUC / PR-AUC, Random Forest importances, a summary and a per-combination report. |
| Status | **Legacy.** `grep -rn "tune_numeric" orion_ew dashboard scripts run_pipeline.py run_tuning.py THESIS_STATUS.md docs` finds nothing. Only experiments/retune_signals_monthly.py imports it (line 12). The product equivalent is orion_ew/tuning/predictor.py:run with orion_ew/estimators.py `PREDICTOR_FAMILIES` (line 29). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | Nothing itself (arrays passed in by the caller) |
| Writes | The three paths passed to `run` (report, detailed report, results JSON) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `_pipe(estimator, scale)` | 55-58 | Optional StandardScaler, then the classifier. |
| `families()` | 61-95 | 10 families with grids: most-frequent dummy, Gaussian NB, Logistic Regression, Linear SVM, SGD, KNN, Decision Tree, Random Forest, Extra Trees, Hist Gradient Boosting. |
| `_clean(params)` | 98-99 | Tuples to lists for JSON. |
| `run(x, y, feature_names, title, report, detailed, results_json)` | 102-146 | Stratified 70/30 split (seed 42); per family GridSearchCV on train with 4-fold stratified CV (`error_score=0.0`); scores test with `predict_proba`, `decision_function` or `predict`; keeps all combinations; saves RF importances; writes the reports and JSON; returns the results. |
| `_write_summary(title, shape, n_pos, n_neg, family_results, rf_importances, path)` | 149-172 | Summary: data shape, glossary, leaderboard by test ROC-AUC, chosen parameters, top 15 RF importances. |
| `_write_detailed(title, family_results, path)` | 175-192 | Every combination per family with CV mean +/- std; first marked "CHOSEN". |

Module level: constants and glossary (lines 31-52). No `__main__` block.

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | experiments/tune_numeric.py:106-107 | Random stratified split and shuffled CV, no device or week grouping. The product study uses week-blocked folds and an untouched last week (orion_ew/tuning/predictor.py:run, lines 19-23). |
| 2 | Medium | experiments/tune_numeric.py:150, 176 | Leaderboards are sorted by test ROC-AUC. The product reports the untouched-week score but never selects with it (orion_ew/tuning/predictor.py line 39). |
| 3 | Low | experiments/tune_numeric.py:61-95 | Near copy of orion_ew/estimators.py `PREDICTOR_FAMILIES` (e.g. dummy `most_frequent` vs `prior`, `max_iter` 2000 vs 3000); results are not interchangeable. |
| 4 | Low | experiments/tune_numeric.py:108 | `error_score=0.0` records failed combinations as AUC 0.0 in the detailed trace, which looks like a real score. |
| 5 | Low | experiments/tune_numeric.py:12, 70 | Unused import `csv`; `LinearSVC()` has no `random_state`. |

## Part 3 - pipeline/ (research-phase scripts, batch 1)

Note: the folder name `pipeline/` does **not** mean the product pipeline. The product pipeline is run_pipeline.py,
which calls the `orion_ew/` package. The scripts in `pipeline/` are early, stand-alone research scripts.

### pipeline/snow_eda.py

| Item | Value |
|---|---|
| Lines | 556 |
| Last modified | 2026-09-23 |
| Purpose | First exploratory data analysis (EDA) of the raw SNOW ticket dump: states, CI classes, categories, priority, time of day, stores, assignment groups, CIs, resolution time, keywords, a 6-signal hardware/software/ambiguous scoring and a "misclassification" count. Writes one 18-section text report. |
| Status | **Still used - as a cited source only.** Not imported or run by orion_ew/, dashboard/, scripts/, run_pipeline.py or run_tuning.py, and not cited in outputs/thesis/results or THESIS_STATUS.md. Its report is cited in docs/ARCHITECTURE_PLAN.txt: as a Phase 1 deliverable (lines 270-271) and through its figures (line 19 and line 249 quote the section 18 count; line 266 calls it "confirmed misclassifications (ground truth)"). That plan still lists Phase 2 as "TO DO" (line 276), so it is an early planning document. Also mentioned in docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 89), an archived doc. The product labeller is orion_ew/labels.py:label_incidents (lines 125-136). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_raw.json (key `incidents`; the whole file is loaded with `json.load`) |
| Writes | outputs/snow/snow_eda_report.txt (folder must already exist) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `load_data()` | 17-20 | Opens the input JSON and returns the list under `incidents`. |
| `write_section(f, title)` | 23-24 | Writes a section title between two lines of box-drawing characters. |
| `main()` | 27-552 | Loads the tickets and writes the report, section by section (table below). Prints the output size at the end (line 552). |

Sections written by `main()`:

| # | Section | Lines | What it computes |
|---|---|---|---|
| - | Header box | 32-37 | Ticket count, the fixed text "7 days, open + closed", generation time. |
| 1 | Overview | 40-55 | Count per `state`; active = not Closed/Canceled/Resolved. |
| 2 | CI class | 58-66 | Number of unique `u_ci_class_name` values, top 30. |
| 3 | Category | 69-82 | Top 20 categories and top 20 category/subcategory pairs. |
| 4 | Priority and impact | 85-104 | Counts for priority, impact, urgency. |
| 5 | Temporal patterns | 107-131 | Tickets per day and per hour (from `opened_at`, else `sys_created_on`). The heading says UTC; the code does no time-zone conversion. |
| 6 | Store / department | 134-157 | Unique `u_department_id`, top 30 stores with city and state (first seen), top 15 states. |
| 7 | Assignment group | 160-166 | Unique groups, top 20. |
| 8 | CMDB CI | 169-199 | Share with `cmdb_ci` filled, top 20 CIs with their class (found by a scan over all tickets for each CI), fill rate per CI class. |
| 9 | Resolution | 202-242 | Top 15 close codes; open-to-close hours for tickets with both times, kept only if 0 < hours < 720; median, P25, P75, P90 (by list index), mean; 8 time buckets. |
| 10 | Affected application | 245-250 | Top 20 `affected_application`. |
| 11 | Contact type | 253-258 | Count per `contact_type`. |
| 12 | Serial number and device | 261-278 | Share with `u_serial_number`; "repeat offender devices" = `cmdb_ci` values with more than one ticket; top 20. |
| 13 | Keywords | 281-300 | For 27 fixed keywords, number of tickets whose short description + description contains the keyword as a substring. |
| 14 | CI class x category | 303-329 | Cross-table of the top 8 CI classes by the top 8 categories. |
| 15 | Summary | 332-349 | Totals, "daily average" = total // 7, median resolution time, five auto-written key findings, including the worst CI by ticket count. |
| 16 | HW / SW / ambiguous | 352-465 | Scores each ticket: category (+3), CI class (+2), description keywords (+1 each), close-note keywords (+2 each), assignment group words (+1), subcategory (+1). Label rule (lines 422-431): HARDWARE if hw > sw + 2, SOFTWARE if sw > hw + 2, AMBIGUOUS_SW_MAYBE_HW if both > 0, else the larger side. Writes the label counts, top keywords, top signals in ambiguous tickets and 10 sample ambiguous tickets. |
| 17 | Resolution pathway | 468-503 | Maps each close note to the first of 11 action groups whose keyword it contains (order matters), else "other" or "(no resolution notes)". |
| 18 | Misclassification | 506-550 | Counts tickets with a software category but a hardware keyword in the close note, and the reverse; prints up to 5 examples of each. |

Module level: constants `INPUT`, `OUTPUT` (lines 13-14) and `if __name__ == "__main__": main()` (lines 555-556).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | pipeline/snow_eda.py:506-550; docs/ARCHITECTURE_PLAN.txt:19, 249, 266 | The section 18 count is a keyword match on the whole close note, with no human check. docs/ARCHITECTURE_PLAN.txt quotes it as "provably misclassified" and "confirmed misclassifications (ground truth)". A thesis reader could take it as a verified label set. It is a heuristic count from one early data pull. |
| 2 | Medium | pipeline/snow_eda.py:399-409, 523-524 | Keywords are matched as plain substrings. Examples: "nic" matches "technician", "rma" matches "information"/"format"/"normal", "access" matches "accessories", "power" matches "powerpoint", "update" matches "updated". This inflates both scores. The product uses regex rules with word boundaries: orion_ew/labels.py:label_incidents (lines 125-136) with `ISSUE_RULES` / `RESOLUTION_RULES` (lines 21-79). |
| 3 | Medium | pipeline/snow_eda.py:405-412 | Close notes are searched in full, so symptom text in the note counts as a "fix". The product looks only at the fix part of the note: orion_ew/labels.py:fix_section (lines 96-108). |
| 4 | Medium | pipeline/snow_eda.py:352-465 | The HW/SW/ambiguous label mixes filing-time fields (category, CI class, description) with close-time fields (close notes). It is fine for EDA, but it must not be reused as a training label for a model that sees the same filing-time fields (circular). It duplicates the purpose of orion_ew/labels.py:label_incidents and orion_ew/labels.py:resolution_target (lines 139-144), with different rules, so its counts are not comparable to thesis numbers. |
| 5 | Medium | pipeline/snow_eda.py:3, 35, 275, 335, 346 | "7 days" is fixed text and the daily average divides by 7, whatever dates the file holds. Section 5 (by day) is the only place the real date range shows. |
| 6 | Medium | pipeline/snow_eda.py:261-278, 346-349 | Section is titled "Serial number & device data", but "repeat offender devices" are counted by `cmdb_ci`, which can also be an application, service or server CI, not only a device. |
| 7 | Medium | pipeline/snow_eda.py:145-147, 179-185, 349, 463, 541, 548 | The report writes raw store IDs with city, CI names (hostnames) and ticket numbers into outputs/snow/snow_eda_report.txt. That file is not anonymised and should not be quoted as is. |
| 8 | Low | pipeline/snow_eda.py:219, 237 | Times of 720 hours or more are silently dropped, so the ">7 days" bucket is really 7-30 days and the mean and percentiles exclude long tickets. |
| 9 | Low | pipeline/snow_eda.py:472-494 | First-match-wins grouping: a note with "reboot" and "replaced" counts as "rebooted/power cycled". The keyword "7 days" for "auto-closed" (line 482) can match any note with that phrase. |
| 10 | Low | pipeline/snow_eda.py:17-20 | Loads the whole input into memory (the file is about 925 MB on disk, `ls -la`). |

### pipeline/snow_orion_bulk_analysis.py

| Item | Value |
|---|---|
| Lines | 699 |
| Last modified | 2026-10-04 |
| Purpose | Early end-to-end probe: fetch SNOW tickets page by page from the ticket list API, find each ticket's device in Orion (hostname, serial, hostname parsed from text, or store number), pull 7 days before to 3 days after of Orion data per device, and write a per-ticket "root cause" text report plus a JSON dump. |
| Status | **Still used - only its API constants.** scripts/pull_snow_weeks.py (line 20) imports `PAGE_SIZE`, `SNOW_HEADERS`, `SNOW_LIST_URL` from it; THESIS_STATUS.md (lines 63, 290, 308) cites scripts/pull_snow_weeks.py as the source of the SNOW W38-W41 tickets. experiments/pull_monthly_snow.py (line 33) imports the same constants. docs/AGENT_HANDOFF_REPORT.md (line 181) and docs/full_report/B04_code_scripts_runners.md (line 295) describe this. The rest of the file (fetch, Orion matching, report) is **legacy**: no other caller; its report outputs/snow/snow_orion_analysis_report.txt does not exist on disk (`ls`). Its JSON is the input of pipeline/snow_orion_deep_report.py (line 32). The product links tickets to devices in orion_ew/ingest.py:link_serials (lines 204-217). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | Environment variable `ORION_SNOW_HEADERS` or .secrets/snow_headers.json (at import time, line 41); SNOW ticket list API (`SNOW_LIST_URL`, internal URL, masked); with `--resume`: data/snow_incidents_raw.json; BigQuery tables in `<project>.<dataset>` (from orion_config.py): `device_daily_detail`, `device_performance_category_daily_detail`, `device_performance_event_daily_summary`, `application_crash_daily_log` |
| Writes | data/snow_incidents_raw.json (rewritten after every page, line 133); data/snow_orion_analysis_results.json; outputs/snow/snow_orion_analysis_report.txt |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `parse_args()` | 54-70 | CLI flags: `--user`, `--user-field` (caller / customer / on-behalf-of), `--days` (7), `--states` (all/open/closed), `--skip-orion`, `--max-incidents`, `--max-pages` (20 pages = 5,000 tickets), `--resume`. |
| `fetch_all_incidents(user_field, user_name, days, states, max_pages=20)` | 75-149 | Builds a SNOW filter (user, active flag, newest first) and a "Last N days" date filter; pages with offset/limit 250 until the total or `max_pages`; rewrites the whole raw JSON after each page; stops quietly on an HTTP or API error and returns what it has. |
| `extract_hostnames_from_text(text)` | 154-168 | Three regexes find candidate device names in free text: company FQDNs (first label kept if 4+ characters), names with known site prefixes, and VM-style names. Returns a de-duplicated list (unordered). |
| `get_device_name(incident)` | 171-186 | Uses `cmdb_ci` if the CI class is in `DEVICE_CLASSES` (lines 43-47) and it does not look like an IP-style value; else the first hostname parsed from the description; else `(None, None)`. |
| `extract_store_number(dept_id)` | 189-194 | Leading digits before the dot of `u_department_id`. |
| `orion_lookup_hostname(client, hostname)` | 199-215 | Parameterised query on `device_daily_detail`: exact name or name + company domain suffix; first/last seen, day count, serial, model, OS; up to 3 rows. No date filter. |
| `orion_lookup_serial(client, serial_number)` | 218-235 | Same, matched on serial number (3+ characters); up to 5 rows. No date filter. |
| `orion_lookup_store(client, store_number)` | 238-257 | Regex search on computer names for the zero-padded store number or `s` + number; up to 20 devices, most days first. No date filter. |
| `orion_full_diagnosis(client, computer_name, opened_at_str)` | 260-341 | Window opened - 7 days to opened + 3 days (lines 49-50). Four queries: device detail (latest 10 rows, newest first), performance scores rated Poor/Very Poor, event counts, app crashes (20 rows). Each query failure is caught; the last three turn into empty lists. |
| `main()` | 346-478 | Step 1 (355-371): fetch or `--resume`, optional cap. Split into "device" vs "other" tickets (373-384). Step 2 (387-452): per device ticket, try hostname, serial, parsed hostname, then store number; run the full diagnosis for non-store matches. `--skip-orion` only records the device name. Step 3 (454-478): save JSON with a summary (`orion_matched`, line 465) and write the report. |
| `write_report(output_data, results, other_incidents)` | 481-545 | Header with query and counts; full analysis per direct match; store-level matches; first 20 unmatched; first 20 non-device tickets. |
| `_write_incident_analysis(f, r)` | 548-641 | One ticket block: why raised (text, category, store, opened, close note), device state from Orion (latest row), Poor performance scores by date, events, crashes, then the root-cause lines. |
| `_determine_root_causes(detail, perf_issues, crashes)` | 644-695 | Rules: first number in disk used % >= 90 -> "disk nearly full"; uptime > 30 days -> "patches not applied"; reboot pending; always adds "Last seen online"; maps Poor score names (Disk, Boot, Crash, Memory/RAM, CPU, Network) to cause labels; lists up to 3 crashing apps. |

Module level: imports, `sys.path` insert and `orion_config` import (lines 15-28); global `urllib3.disable_warnings` (line 30); output paths (32-33); API URL and headers (37-41); `DEVICE_CLASSES`, window and page constants (43-51); `if __name__ == "__main__": main()` (698-699).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | pipeline/snow_orion_bulk_analysis.py:30, 113 | TLS certificate checks are off (`verify=False`) while the request carries the SNOW auth headers, and the warning is silenced for the whole process. Because scripts/pull_snow_weeks.py imports this module, the global silencing also applies there (that script also uses `verify=False`, line 42). |
| 2 | High | pipeline/snow_orion_bulk_analysis.py:199-257, 391-442 | BigQuery billing without a dry run or `maximum_bytes_billed`: up to 4 lookups + 4 diagnosis queries per device ticket, and the 3 lookups have no `load_date` filter, so each can scan the whole `device_daily_detail` view. The product checks cost first: orion_ew/acquire.py:estimate (lines 164-184, `dry_run=True`); scripts/pull_option_a.py caps bytes (lines 191, 240, 276). |
| 3 | High | pipeline/snow_orion_bulk_analysis.py:49-50, 279-288, 583, 648 | The "device state" and root causes come from `detail[0]`, the newest row in a window that runs up to 3 days **after** the ticket opened. So disk %, uptime and reboot state can be the state after the fix. Not leak-safe if reused as evidence or features. The product ends each window `GAP = 3` days before the reference date (orion_ew/config.py line 50; orion_ew/features.py:build_training_set, lines 213-214). |
| 4 | Medium | pipeline/snow_orion_bulk_analysis.py:424-431, 465 | Store-number fallback sets `found=True`, so the summary "Matched to Orion" (line 465) counts tickets matched only to some device in the same store (printed at line 497). The store regex (line 243) can also match any name that contains those digits. A reader could take this count as a device-level match rate. |
| 5 | Medium | pipeline/snow_orion_bulk_analysis.py:379 | A ticket counts as a "device incident" if it has **any** `cmdb_ci`, including application or service CIs. The printed "Device-class incidents" count is too high. |
| 6 | Medium | pipeline/snow_orion_bulk_analysis.py:97, 133 | Every fetch overwrites data/snow_incidents_raw.json, the file read by pipeline/snow_eda.py and `--resume`. A small filtered run replaces the large dump. The JSON is rewritten in full after each page (cost grows with every page). |
| 7 | Medium | pipeline/snow_orion_bulk_analysis.py:41 | Credentials are read at import time. Importing the module only for 3 constants also needs `google-cloud-bigquery` and orion_config.py, and fails if no secret is present, even for `--resume`/`--skip-orion`. The file handle is not closed. |
| 8 | Medium | pipeline/snow_orion_bulk_analysis.py:309-310, 323-324, 338-339, 639 | Failed Orion queries become empty lists; the report then says "No obvious hardware/performance issue in Orion", which hides a query error. |
| 9 | Medium | pipeline/snow_orion_bulk_analysis.py:657-670 | Rule text states guesses as causes: "uptime > 30 days -> patches not applied"; "Last seen online" is always added as a cause (the comment says "if device was offline before the incident", but no comparison is made). |
| 10 | Medium | pipeline/snow_orion_bulk_analysis.py:650-660 | Range-bucket parsing: the rules take the **first** number in `disk_used_percent` and `device_uptime_days`. Orion stores some values as text ranges ("a - b") or "less than x"; the product takes the midpoint or half (orion_ew/ingest.py:parse_value, lines 46-63; SQL twin orion_ew/acquire.py:num, lines 30-41). Here a range is read at its lower bound. |
| 11 | Medium | pipeline/snow_orion_bulk_analysis.py:297-339 | Stale schema risk: the crash query reads `application_name` from `application_crash_daily_log`, while the product reads `process_name` from that table (orion_ew/acquire.py:queries, line 83). Health status is compared without trimming; the product trims `health_status` and `performance_key` (orion_ew/acquire.py lines 44, 86). A mismatch fails silently (note 8). |
| 12 | Medium | pipeline/snow_orion_bulk_analysis.py:10-12, 37, 157-159, 190, 205 | Source holds internal identifiers (API host, user names in the usage text, company domain, hostname prefixes, a store ID example); all masked here. The usage lines also use a `--months` flag that does not exist (`--days` does, line 61). |
| 13 | Low | pipeline/snow_orion_bulk_analysis.py:154-168 | Duplicates ticket-to-device matching done in the product by orion_ew/ingest.py:short_host (lines 66-67) and orion_ew/ingest.py:link_serials (lines 204-217). The product keeps only serials owned by one host and drops junk serials; this script takes the first match. `list(set(...))` makes "first parsed hostname" order random between runs. |
| 14 | Low | pipeline/snow_orion_bulk_analysis.py:144-145 | Progress print shows the previous page's count after "Fetching page N". |
| 15 | Low | pipeline/snow_orion_bulk_analysis.py:20, 26, 38 | Unused `urlencode`; `os` imported twice. SQL values are passed as query parameters (good); no randomness, so no seed is needed. |

### pipeline/snow_orion_deep_report.py

| Item | Value |
|---|---|
| Lines | 798 |
| Last modified | 2026-09-23 |
| Purpose | Second step after pipeline/snow_orion_bulk_analysis.py: load its JSON, add six more Orion tables per diagnosed ticket (overall health, hygiene, top processes, driver errors, WiFi, network adapters), apply hand-written root-cause rules, and write a 4-part text report, an enriched JSON and a one-row-per-ticket CSV. |
| Status | **Legacy.** `grep -rn "snow_orion_deep\|snow_orion_summary\|deep_report"` over orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md, docs/, outputs/thesis/, README.md and experiments/ finds no use (one unrelated hit: pipeline/orion_eda_online.py line 498 names a different script). Outputs on disk: outputs/snow/snow_orion_deep_report.txt (2026-08-25), outputs/snow/snow_orion_summary.csv and outputs/snow/snow_orion_deep_results.json (2026-08-24). The product's root-cause step is the learned case memory orion_ew/memory.py:RootCauseMemory (line 400). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_orion_analysis_results.json; BigQuery tables in `<project>.<dataset>`: `device_performance_daily_summary`, `hygiene_checks_daily_summary`, `top_process_metric_daily_detail`, `device_driver_errors_daily_detail`, `wireless_network_daily_detail`, `network_adapter_daily_detail` |
| Writes | outputs/snow/snow_orion_deep_results.json (only when enriching), outputs/snow/snow_orion_deep_report.txt, outputs/snow/snow_orion_summary.csv |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `parse_args()` | 41-45 | `--max` (cap on tickets to enrich, 0 = all) and `--skip-enrich`. |
| `_make_params(computer_name, start_date, end_date)` | 50-55 | Query config with the device name and date window as parameters. |
| `_date_window(opened_at_str)` | 58-66 | Opened - 7 days to opened + 3 days (lines 37-38); `(None, None)` if the date does not parse. |
| `query_overall_health(client, computer_name, start, end)` | 69-82 | Daily `overall_score` and `health_status`. Returns `[]` on any error. |
| `query_hygiene(client, computer_name, start, end)` | 85-98 | Daily `check_name`, `check_result`, `check_detail`. `[]` on error. |
| `query_top_processes(client, computer_name, start, end)` | 101-115 | Process name, average CPU %, memory MB, instance count; 30 rows. `[]` on error. |
| `query_driver_errors(client, computer_name, start, end)` | 118-132 | Driver name, error count, message; 20 rows. `[]` on error. |
| `query_wifi(client, computer_name, start, end)` | 135-149 | SSID, signal strength, channel, frequency, auth type; 15 rows. `[]` on error. |
| `query_network_adapters(client, computer_name, start, end)` | 152-166 | Adapter name, status, link speed, MAC and IPv4 address; 20 rows. `[]` on error. |
| `enrich_results(results, client, max_count)` | 171-199 | For tickets that already have a diagnosis (optionally the first `max_count`), runs the six queries on the first Orion match and stores them under `orion.extra`. |
| `determine_root_causes(r)` | 204-299 | Severity-tagged rules: disk >= 90 % (CRITICAL); uptime > 30 days, reboot pending (HIGH); per score key "Very Poor" > 3 rows CRITICAL, > 0 HIGH, "Poor" > 3 MEDIUM; crashes > 10 HIGH else MEDIUM; overall health poor > 3 rows CRITICAL; any driver error MEDIUM; WiFi < -70 HIGH; failed hygiene MEDIUM; process CPU > 50 % HIGH. Sorted by severity. |
| `correlate_keywords(incident, events)` | 326-342 | For each keyword in `INCIDENT_KEYWORDS` (lines 304-323) found in the ticket text: CONFIRMED if an expected Orion event category is present in the window, UNCONFIRMED if not, HARDWARE if the keyword has no event mapping (printer, monitor, keyboard, mouse). |
| `write_report(data, results)` | 347-357 | Writes the four report parts for diagnosed tickets and prints the line count. |
| `_write_executive_summary(f, data, results, diagnosed)` | 360-399 | Counts analysed / matched / diagnosed; severity distribution and top 10 cause labels over all diagnosed tickets. |
| `_write_pattern_analysis(f, diagnosed)` | 402-449 | Top 10 device models, stores (with city), ticket categories and operating systems among diagnosed tickets. |
| `_write_incident_details(f, diagnosed)` | 452-615 | Per ticket: ticket info, device, health timeline, last 5 days of poor scores, processes, WiFi, adapters, driver errors, events, crashes, hygiene, keyword-event check, root-cause summary. |
| `_write_recommendations(f, diagnosed)` | 618-693 | Lists (up to 15 each) of devices needing reboot, disk >= 85 %, WiFi < -70, CPU "Very Poor", failed hygiene checks, each with store. |
| `write_csv(results)` | 698-751 | One row per diagnosed ticket: ticket, store, device, OS, model, serial, hardware, disk, uptime, reboot flag, average health, counts, top severity and up to 3 causes. |
| `main()` | 756-794 | Load the input JSON; unless `--skip-enrich`, enrich via BigQuery and save the enriched JSON; write the report and the CSV. |

Module level: imports, `sys.path` insert and `orion_config` import (lines 18-30); output paths and window constants (32-38); `INCIDENT_KEYWORDS` (304-323); `if __name__ == "__main__": main()` (797-798).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | pipeline/snow_orion_deep_report.py:69-166 | The six enrichment queries return nothing in the saved run: in outputs/snow/snow_orion_deep_results.json all 50 enriched tickets have empty lists for all six tables (`grep -c`), and the report on disk has 0 health, hygiene, WiFi, driver, process or adapter sections. Errors are caught and turned into `[]`. Column names differ from what the product reads from the same tables (for example `performance_overall_score`, hygiene `status`/`additional_data`, driver `driver_id`, process `metric`/`metric_category`: orion_ew/acquire.py:queries, lines 65, 103-106, 115, 125), which points to a stale schema. |
| 2 | High | pipeline/snow_orion_deep_report.py:611-614; outputs/snow/snow_orion_deep_report.txt | When no rule fires, the report says "Issue likely software/config/user-level"; this text appears 44 times for 121 diagnosed tickets in the saved report. Because the enrichment was empty (note 1), that conclusion partly reflects missing data, not evidence. A thesis reader could mistake it for a measured software share. |
| 3 | High | pipeline/snow_orion_deep_report.py:37-38, 58-66 | Same window as the bulk script: up to 3 days **after** the ticket opened. Health, hygiene and process rules can count post-fix days. Not leak-safe if reused; the product ends windows `GAP = 3` days before the reference date (orion_ew/config.py line 50). |
| 4 | High | pipeline/snow_orion_deep_report.py:171-199, 773-776 | Six extra BigQuery queries per diagnosed ticket with no dry run or byte cap. The `load_date` filter may not reduce the scan: THESIS_STATUS.md (line 308) calls these views unpartitioned. The product estimates cost first (orion_ew/acquire.py:estimate, lines 164-184). |
| 5 | Medium | pipeline/snow_orion_deep_report.py:238-246, 261-265 | "Very Poor for N days" and "Poor/Very Poor for N days" count **rows**, not distinct days; if a table holds more than one row per device-day, the day count is inflated (double-counted device-days). The product aggregates to one value per host and day (`GROUP BY 1, 2` in orion_ew/acquire.py:queries). |
| 6 | Medium | pipeline/snow_orion_deep_report.py:217-226 | Range-bucket parsing: first number of `disk_used_percent` and `device_uptime_days`, so a text range is read at its lower bound. The product uses the midpoint (orion_ew/ingest.py:parse_value, lines 46-63). |
| 7 | Medium | pipeline/snow_orion_deep_report.py:367, 374 | "Matched to Orion device" counts store-level matches from the bulk script too (see pipeline/snow_orion_bulk_analysis.py note 4). `total` (line 366) is computed and never used. |
| 8 | Medium | pipeline/snow_orion_deep_report.py:326-342 | "CONFIRMED" only means an event of the expected type exists somewhere in the 10-11 day window (it may come after the ticket). Keywords are substrings ("boot" also matches "reboot"). Printer/monitor/keyboard/mouse are tagged "HARDWARE"; the product treats such peripherals as never device-health tickets (orion_ew/labels.py `PERIPHERAL_RE`, lines 83-85). |
| 9 | Medium | pipeline/snow_orion_deep_report.py:405-415 | "Top Failing Device Models" are raw ticket counts with no fleet denominator, so they show fleet share, not a failure rate. |
| 10 | Medium | pipeline/snow_orion_deep_report.py:155, 554, 718-742 | Report and CSV hold raw ticket numbers, hostnames, serials, store IDs and cities, and the adapter query fetches MAC and IP addresses (IP printed at line 554). Outputs are not anonymised. |
| 11 | Medium | pipeline/snow_orion_deep_report.py:43, 773-784 | `--skip-enrich` help says "use existing data", but the script then reads only the base input, never the enriched JSON, so all six extra sections and their rules are silently empty. |
| 12 | Low | pipeline/snow_orion_deep_report.py:220, 644 | Disk thresholds disagree inside the file: >= 90 % for a root cause, >= 85 % for "critical disk usage". |
| 13 | Low | pipeline/snow_orion_deep_report.py:278, 291 | WiFi rule assumes dBm and integer strings ("-70.5" is skipped); CPU rule assumes per-process % on a 0-100 scale. Neither unit is checked. |
| 14 | Low | pipeline/snow_orion_deep_report.py:589 | `result.lower()` fails with an error if `check_result` is present but null. |
| 15 | Low | pipeline/snow_orion_deep_report.py:380, 606, 709 | `determine_root_causes` runs three times per ticket; `list(set(...))[:3]` (lines 254, 256, 271, 287) gives a different order between runs. Hand rules duplicate the purpose of orion_ew/memory.py:RootCauseMemory with no evaluation; no randomness, so no seed is needed. |
| 16 | Low | pipeline/snow_orion_deep_report.py:357 | Opens the report again to count lines without closing the file. |

## Part 4 - pipeline/ (research-phase scripts, batch 2)

Same note as Part 3: `pipeline/` is early research code, not the product pipeline (run_pipeline.py + `orion_ew/`).
The six scripts below form one chain: pipeline/orion_full_match.py pulls Orion rows for ticket devices into
data/orion_match_results.json; the other scripts read that file and write EDA and "resolution check" reports
into outputs/correlation/. pipeline/orion_eda_online.py is a separate fleet-level EDA.

### pipeline/orion_correlated_export.py

| Item | Value |
|---|---|
| Lines | 228 |
| Last modified | 2026-09-23 |
| Purpose | Take every candidate ticket that has a resolution (close notes or close code) and whose CI joins to an Orion device, and export it as a flat CSV, a nested JSON and a short EDA report: ticket fields, Orion device facts and a "resolution verdict" (supported / contradicted / inconclusive / unclassified). |
| Status | **Legacy.** `grep -rn "orion_correlated_export\|orion_correlated"` over orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md, docs/, README.md, experiments/ and outputs/thesis/ finds no caller. Only mention: docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 90, `orion_correlated_*`), an archived doc. Its outputs in outputs/correlation/ (dated 2026-09-13, `ls -la`) are not cited; the report's head figures (3,030 tickets, 39.9 % "supported") do not appear in THESIS_STATUS.md or docs/. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_orion_candidates.json (key `incidents`), data/orion_match_results.json (key `devices`, written by pipeline/orion_full_match.py) |
| Imports | pipeline/orion_resolution_match.py as `rm` (line 15): `has_text`, `latest_row`, `rows_for`, `event_categories`, `classify_theme`, `evaluate`, `numeric` |
| Writes | outputs/correlation/orion_correlated_incidents.csv, outputs/correlation/orion_correlated_incidents.json, outputs/correlation/orion_correlated_eda_report.txt (folder must already exist) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `dist(counter, total, limit=12)` | 31-37 | Formats the top `limit` keys of a counter as "key, count, share of total"; "No data." if the counter is empty. |
| `build_correlated()` | 40-101 | Loads both files. Builds a map lower-case `hostname` -> device for devices with `found_in_orion`. For each ticket with close notes or a close code, looks up its lower-cased `cmdb_ci`. For a hit: newest `device_daily_detail` row, event counts per category, themes of the resolution text. Runs `rm.evaluate` for every theme and keeps the best verdict in the order supported < contradicted < inconclusive (lines 65-69); no theme gives "unclassified" (lines 70-71). "Dominant health" = most common `health_status` over all `device_performance_category_daily_detail` rows (lines 73-77). Returns records with 13 ticket fields (`INCIDENT_FIELDS`, lines 24-28), 16 Orion fields and the verdict. |
| `write_files(correlated)` | 104-124 | Writes the nested JSON (count + records) and a flat CSV whose columns are `incident_*`, `orion_*` (taken from the first record's keys) plus `theme`, `verdict`, `evidence`. |
| `write_report(correlated)` | 127-211 | Counts verdicts, themes, priority, category, close code, match method, OS/version, model, domain and dominant health; median/min/max of disk %, RAM, uptime and tables-with-data (via `rm.numeric`); share of devices at >= 90 % disk; sums of four event counts over all tickets. Writes 13 numbered sections. |
| `main()` | 214-224 | Builds the records, stops with a message if none, writes the three files and prints their paths. |

Module level: `import orion_resolution_match as rm` (line 15), path constants and `INCIDENT_FIELDS` (lines 17-28),
`if __name__ == "__main__": main()` (lines 227-228). No BigQuery, no network, no randomness.

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | pipeline/orion_correlated_export.py:65-69 | When a ticket has several themes, the script keeps the **most favourable** verdict ("supported" wins over the others). This biases the "supported" share upwards. The saved report (outputs/correlation/orion_correlated_eda_report.txt, section 1) shows 1,208 of 3,030 (39.9 %) "supported" and 11 (0.4 %) "contradicted". |
| 2 | Medium | pipeline/orion_correlated_export.py:155-211; outputs/correlation/orion_correlated_eda_report.txt | The report is dated 2026-09-13 and is built from the early candidate pull. Its headline counts (3,030 correlated tickets, verdict shares) could be mistaken for a validated result. Verdicts are keyword rules (see pipeline/orion_resolution_match.py), not a human-checked label, and the product has no such verdict. The product's root-cause component is orion_ew/memory.py:RootCauseMemory (line 400), evaluated in orion_ew/root_cause_eval.py. |
| 3 | Medium | pipeline/orion_correlated_export.py:62, 73-77 | "Device state" is the newest `device_daily_detail` row and "dominant health" uses all rows in the device's window. Whether that window ends before the ticket depends on pipeline/orion_full_match.py (see its notes); if it does not, the export mixes post-ticket state into "evidence". |
| 4 | Medium | pipeline/orion_correlated_export.py:56-58, 148-153, 202-204 | Several tickets on the same `cmdb_ci` share one device record, so its event counts are summed once per ticket in section 12 (double-counted device-days). The section title says "sampled" but the totals are raw sums. |
| 5 | Medium | pipeline/orion_correlated_export.py:73-77 | "Dominant health" is a majority over rows (one row per performance category and day), not over days; empty values become "Unknown". In the saved report 72.8 % of tickets are "Unknown" and 27.1 % "Very Poor", so the field is mostly empty. |
| 6 | Medium | pipeline/orion_correlated_export.py:24-28, 80, 104-124, 188-189 | The CSV and JSON hold raw ticket numbers, assignee names (`assigned_to`), CI hostnames, serial numbers and short descriptions; the report prints company domain names (section 9). The outputs are not anonymised and should not be quoted as is. |
| 7 | Low | pipeline/orion_correlated_export.py:54-56 | "Resolved" means "has close notes or a close code", not a closed state. The match uses the full lower-cased CI string; the product matches on the first label of the host name and falls back to a serial owned by one host only: orion_ew/ingest.py:short_host (lines 66-67) and orion_ew/ingest.py:link_serials (lines 204-217). |
| 8 | Low | pipeline/orion_correlated_export.py:140-145 | Disk %, RAM and uptime go through `rm.numeric`; how that reads text ranges is covered under pipeline/orion_resolution_match.py. |
| 9 | Low | pipeline/orion_correlated_export.py:15, 105, 113, 210 | Works only when run as `python pipeline/orion_correlated_export.py` from the repository root (sibling import plus root-relative paths); outputs/correlation/ is not created. |

### pipeline/orion_eda_online.py

| Item | Value |
|---|---|
| Lines | 508 |
| Last modified | 2026-09-23 |
| Purpose | Fleet-level EDA of the Orion views, run as SQL directly in BigQuery (no download). Prints a 12-section text report to the terminal: table sizes, fleet make-up, disk, performance scores, events, crashes, network, battery, hygiene, uptime/reboot, driver errors, top processes. |
| Status | **Legacy.** `grep -rn "orion_eda_online"` over orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md and docs/ finds only docs/full_report/B04_code_scripts_runners.md (lines 246, 257-258, 261), which lists it as the only user of some orion_config.py constants. Nothing runs it. A saved run, outputs/eda/orion_eda_report.txt (669 lines, generated 2026-08-04 per its header), is not cited anywhere (`grep -rn "orion_eda_report"` finds nothing). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | orion_config.py (`QUERY_PROJECT`, `SOURCE_DATASET`, `TABLES`; line 15); BigQuery views in `<project>.<dataset>`: all 17 views in `TABLES` (section 1), then `device_daily_detail`, `device_performance_category_daily_detail`, `device_performance_event_daily_summary`, `application_crash_daily_log`, `network_adapter_daily_detail`, `wireless_network_daily_detail`, `battery_daily_detail`, `hygiene_checks_daily_summary`, `device_driver_errors_daily_detail`, `top_process_metric_daily_detail` |
| Writes | Nothing. Prints to stdout only (the saved report above was redirected by hand). |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `q(sql)` | 25-27 | Runs one SQL string on the module-level BigQuery client (created at import, line 17) and returns the rows as dicts. |
| `section(title)` | 30-33 | Prints a title between two lines of 90 "=". |
| `subsection(title)` | 36-39 | Prints a sub-title between two thin lines. |
| `main()` | 42-504 | Prints a header box (43-48, including the dataset name) and then the sections below, all over the fixed window `EDA_START` = 2026-01-01 to `EDA_END` = 2026-08-01 (lines 21-22). |

Sections printed by `main()`:

| # | Section | Lines | What it computes |
|---|---|---|---|
| 1 | Table row counts | 50-74 | For each of the 17 views: row count and min/max `load_date` in the window. A failing view prints "ERROR" and counts as 0 (69-71). Prints the total. |
| 2 | Fleet overview | 76-153 | Distinct devices overall and by chassis (Desktop / Laptop / other); top chassis types, OS, OS + version, manufacturers, models, each as distinct device counts over 7 months. |
| 3 | Disk usage | 155-216 | **One day only** (`load_date = EDA_START`). Mean / median / min / max / stdev of `disk_used_percent` where the whole value casts to a number (158-174); buckets 0-49 / 50-69 / 70-79 / 80-89 / 90-100 on the first number in the text (176-201); top 20 devices by disk % (203-216). |
| 4 | Performance health | 218-268 | Row counts per `health_status` for `Performance Score` (221-234); per score key, share of Poor / Very Poor rows, flagged above 20 % (236-251); 20 devices with the lowest average `performance_value` (253-268). |
| 5 | Performance events | 270-285 | Top 15 `event_category` by row count, with distinct devices. |
| 6 | Application crashes | 287-319 | Top 20 `process_name` by summed `crash_count` with device counts; daily crash totals with a bar chart. |
| 7 | Network | 321-348 | One day only: device counts per `adapter_type` and per `signal_strength` value. |
| 8 | Battery | 350-368 | Distinct devices with battery rows in the window; prints the column names of one row (schema check, errors ignored). |
| 9 | Hygiene | 370-385 | One day only: device counts per `check_type` and `status` (top 20). |
| 10 | Uptime and reboot | 387-447 | One day only: uptime buckets on the first integer of `device_uptime_days` (390-415); "reboot required" Yes / No (417-431); 15 devices with the longest uptime (433-447). |
| 11 | Driver errors | 449-466 | Top 15 `driver_error_name` by row count, with devices. |
| 12 | Top processes | 468-484 | Top 20 `process_name` by distinct devices in `top_process_metric_daily_detail`. |
| - | Summary | 486-500 | Fixed text with five "key areas" and a pointer to another script. Nothing in it is computed. |

Module level: imports and `sys.path` insert (lines 8-15), BigQuery client and dataset (17-18), window constants (21-22),
`if __name__ == "__main__": main()` (lines 507-508).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | pipeline/orion_eda_online.py:17, 25-27, 50-484 | 42 BigQuery queries per run (26 `q(...)` calls, one of them inside the loop over 17 views) with no dry run and no `maximum_bytes_billed`. Section 1 alone counts rows in all 17 views over 7 months, and most other sections scan 7 months of a view. THESIS_STATUS.md (line 308) calls these views unpartitioned, so the `load_date` filter may not cut the scan. The product estimates cost first: orion_ew/acquire.py:estimate (lines 164-184, `dry_run=True`). |
| 2 | Medium | pipeline/orion_eda_online.py:486-500 | The "SUMMARY & KEY FINDINGS" text is hard-coded, not derived from the data: e.g. "Application crashes correlate with incidents" and "Battery health below 50% indicates hardware replacement needed" (no battery health is computed; section 8 only counts devices and lists columns). The script it points to, correlate_snow_orion_summary.py, does not exist in the repository (`find`). A thesis reader could take these lines as findings. |
| 3 | Medium | pipeline/orion_eda_online.py:417-431 | Reboot rule: only NULL, empty or values starting with "No" count as "No"; everything else, including sentinels such as "[no results]" or error strings, counts as "Yes". The saved report shows 274,171 devices "Yes" vs 54,931 "No" for one day. The product treats such sentinels as missing: orion_ew/ingest.py:parse_value (lines 46-63). |
| 4 | Medium | pipeline/orion_eda_online.py:158-216, 390-415 | Range-bucket parsing differs inside the file: the disk summary drops text values (whole-string cast), the disk buckets and top-20 take the **first** number (a range "a - b" is read as a), and uptime takes the first integer. Unparseable uptime (NULL after the regex) is put in the "< 1 day" bucket (line 401). The product reads ranges at the midpoint and "less than x" as x/2: orion_ew/ingest.py:parse_value (lines 46-63), SQL twin orion_ew/acquire.py:num (lines 30-41). |
| 5 | Medium | pipeline/orion_eda_online.py:163, 182, 210, 328, 341, 377, 396, 427, 439 | Sections 3, 7, 9 and 10 use only `load_date = '2026-01-01'` (New Year's Day), but their headings do not say so. The figures are a one-day snapshot on a holiday, not the 7-month window printed in the header. |
| 6 | Medium | pipeline/orion_eda_online.py:221-268, 273-285, 449-466 | Performance, event and driver counts are row counts (device-days or device-day-category rows), not devices or days; a device seen every day counts many times. Health values are compared without trimming; the product trims `health_status` and `performance_key` (orion_ew/acquire.py, lines 44 and 86). |
| 7 | Medium | pipeline/orion_eda_online.py:93-153; outputs/eda/orion_eda_report.txt | No sentinel filter: in the saved report, sensor error strings ("TSE-Error: ...") appear as chassis, OS and model categories and as top event categories. These rows inflate category counts. |
| 8 | Medium | pipeline/orion_eda_online.py:45, 203-216, 253-268, 433-447 | Output prints the BigQuery dataset name and raw host names (top 20 by disk, worst 20 by score, top 15 by uptime). The saved report is not anonymised. |
| 9 | Low | pipeline/orion_eda_online.py:15, 21-22 | Imports `START_DATE`, `END_DATE_EXCLUSIVE` and never uses them; the window is hard-coded. docs/full_report/B04_code_scripts_runners.md (lines 257-258) lists this script as their only user, which overstates their use. The saved report (2026-08-04) is older than the file's last change (2026-09-23), so it may not match the current code. |
| 10 | Low | pipeline/orion_eda_online.py:25-27, 69-71, 367-368 | Only section 1 and the battery schema check catch errors; any other failing query (for example a renamed column) stops the run. `statistics.stdev` (line 174) fails with one value; a NULL average in section 4 sorts first and would fail the `.1f` format (line 268). |
| 11 | Low | pipeline/orion_eda_online.py:394, 436, 441 | `r'(\d+)'` sits inside a non-raw Python f-string, so Python sees `\d` as an invalid escape (a `SyntaxWarning` in recent Python); it still works. Bars in sections 2-3 scale to the first row, which is not the largest after `ORDER BY bucket` (line 200). |
| 12 | Low | pipeline/orion_eda_online.py:58-64 and others | SQL is built with f-strings from config constants (no user input, so no injection path). No randomness, so no seed is needed. |

### pipeline/orion_full_match.py

| Item | Value |
|---|---|
| Lines | 286 |
| Last modified | 2026-09-23 |
| Purpose | For every unique ticket CI in the candidate file, find the device in Orion (host name, domain variants, then serial number) and pull up to 10-50 of the newest rows from each of 17 Orion views in a window of 7 days before to 3 days after the device's earliest ticket. Saves everything to one JSON, with resume. |
| Status | **Legacy** for the product. `grep -rn "orion_full_match"` over orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md and docs/ finds only docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 90, archived; it says "across 17 tables"). Its output data/orion_match_results.json (2026-09-01) is read only by research code: pipeline/orion_correlated_export.py (line 18), pipeline/orion_matched_eda.py (line 12), pipeline/orion_resolution_match.py (line 16), experiments/pull_incident_events.py (line 23), experiments/pull_metric_data.py (line 23), experiments/pull_clean_controls.py (line 36), all legacy (Parts 2 and 4). The product links tickets to devices in orion_ew/ingest.py:link_serials (lines 204-217) and pulls telemetry in bulk in orion_ew/acquire.py. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_orion_candidates.json (key `incidents`); orion_config.py (`QUERY_PROJECT`, `SOURCE_DATASET`); BigQuery views in `<project>.<dataset>`: `device_daily_detail` (look-up) and the 17 views in `TABLE_LIMITS` (lines 131-149) |
| Writes | data/orion_match_results.json (keys `total_devices`, `found_in_orion`, `devices`), rewritten every 20 new devices and at the end; also read back for resume |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `parse_args()` | 28-31 | One flag, `--max-devices` (0 = all). |
| `date_window(opened_at)` | 34-39 | Parses the first 19 characters as a timestamp; returns opened - `LOOKBACK` (7) days and opened + `LOOKAHEAD` (3) days as dates (lines 24-25), or `(None, None)` if it does not parse. |
| `resolve_hostname(client, hostname, serial_number)` | 42-85 | Query 1 (44-63): `device_daily_detail` rows whose name equals the CI, the CI plus a fixed company domain suffix (masked), or starts with "CI." ; keeps the name with the most rows; method "hostname". Query 2 (65-83), only if query 1 finds nothing and the serial has 3+ characters: same on the serial; method "serial_number". Errors are swallowed; returns `(None, None)` if nothing matches. Neither query has a date filter. |
| `query_table(client, table, computer_name, start, end, limit=20)` | 88-127 | Picks a fixed column list per view (`col_map`, lines 90-108) and fetches that device's rows in the window, newest first, up to `limit`. Returns a list of dicts, or `{"error": ...}` (first 200 characters) on failure. |
| `main()` | 154-273 | Loads tickets (161-165). Groups them by lower-case CI: first serial seen, **earliest** open date, ticket count (167-182). Optional cap (187-189). Resume from the saved JSON (191-200). Per device not yet done: window from the earliest ticket, resolve, and if found, query all 17 views with their row limits; errors are stored too (208-250). Saves (253) and prints found share, match methods and per-view hit rates (255-273). |
| `_save(results)` | 276-282 | Rewrites the whole output JSON with totals and all device records. |

Module level: imports, duplicated `import os`, `sys.path` insert and `orion_config` import (lines 10-20); paths and
window constants (22-25); `TABLE_LIMITS` and `TABLES` (131-151); `if __name__ == "__main__": main()` (285-286).

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | pipeline/orion_full_match.py:90-108, 123-127; data/orion_match_results.json | 13 of the 17 column lists are stale. In the saved output (counted read-only with `python3 -c`), every one of the 2,408 found devices has an `{"error": ...}` entry for 13 views, all "400 Unrecognized name" (for example `battery_health`, `adapter_status`, `overall_score`, `application_name` in the crash log, `check_name` "did you mean check_type?", `driver_name` "did you mean driver_id?", `avg_cpu_percent`, `event_id`). Only 4 views hold data: `device_daily_detail` (2,320 devices), `device_performance_event_daily_summary` (2,320), `device_drivers_daily_detail` (1,836), `device_performance_category_daily_detail` (484). The docstring, banner and the archived doc say "all 17 tables"; that is not what the data holds. |
| 2 | High | pipeline/orion_full_match.py:24-25, 34-39, 113-115 | The window runs to 3 days **after** the ticket opened, and rows are taken newest first, so the kept rows are biased to the days around and after the ticket. Everything built on this file (device state, health, events, "supported" verdicts) can reflect the post-fix state. Not leak-safe as features or evidence. The product ends each window `GAP = 3` days **before** the reference date (orion_ew/config.py line 50; orion_ew/features.py:build_training_set, lines 213-214). |
| 3 | High | pipeline/orion_full_match.py:167-182, 220 | One window per device, from its **earliest** ticket. Scripts that join this file back per ticket (pipeline/orion_correlated_export.py, pipeline/orion_resolution_match.py) give a later ticket the evidence of the first one, which may be weeks away. |
| 4 | High | pipeline/orion_full_match.py:42-85, 240-247 | Up to 2 look-ups without a date filter (full scan of `device_daily_detail`) per device for 8,815 devices, plus 17 view queries per found device; no dry run and no `maximum_bytes_billed`. THESIS_STATUS.md (line 308) calls these views unpartitioned. The product estimates first: orion_ew/acquire.py:estimate (lines 164-184, `dry_run=True`). |
| 5 | Medium | pipeline/orion_full_match.py:110-116, 131-149 | Per-view `LIMIT` (10-50 rows) cuts the data silently: e.g. 50 rows of `device_performance_category_daily_detail` (one row per category and day) cover only the last days of the window. Event sums built later on these rows are truncated counts, not window totals. |
| 6 | Medium | pipeline/orion_full_match.py:58-63, 78-83, 123-127, 193-200 | Errors are hidden: a failed look-up becomes "not found in Orion"; failed view queries are stored as dicts and skipped by the hit-rate print (268-271), which shows them as 0 %. Resume skips devices already in the file, so errors are never retried. If the JSON is corrupt (e.g. cut during a save), resume silently starts again and overwrites it. |
| 7 | Medium | pipeline/orion_full_match.py:49-50, 65-83 | Matching is looser than the product: `LIKE 'CI.%'` can hit other devices, the device with the most rows wins, and the serial fallback has no junk-serial filter and no check that the serial belongs to one host only. The product does both: orion_ew/ingest.py:link_serials (lines 204-217, `JUNK_SERIALS`, one owner per serial) and orion_ew/ingest.py:short_host (lines 66-67). |
| 8 | Medium | pipeline/orion_full_match.py:3-4, 158, 257 | Hard-coded "14K incidents" and "8.8K unique devices" in the docstring and banner. They match the current input (14,057 tickets, 8,815 unique CIs; counted read-only), but they do not update if the input changes, and "Orion-joinable" is not checked: only 2,408 of the 8,815 devices (27 %) were found. A reader could take 14K as the matched count. |
| 9 | Medium | pipeline/orion_full_match.py:49, 91, 93 | The column lists ask for MAC and IPv4 addresses, serials and domains, and the source holds a company domain suffix (masked here). The output file is not anonymised. |
| 10 | Low | pipeline/orion_full_match.py:170-172 | `inc.get("cmdb_ci", "").strip()` fails if the key exists with a null value (same for the serial). |
| 11 | Low | pipeline/orion_full_match.py:216-218, 276-282 | The whole JSON (43 MB on disk now, `ls -la`) is rewritten every 20 devices; the write is not atomic. |
| 12 | Low | pipeline/orion_full_match.py:7, 12, 18, 22-23 | Usage text says `python orion_full_match.py`, but paths are relative to the repository root; `os` imported twice. Query values are passed as parameters (good). No randomness, so no seed is needed. |

### pipeline/orion_matched_eda.py

| Item | Value |
|---|---|
| Lines | 206 by `wc -l` (the last line, `main()`, has no final newline, so line 207 in an editor) |
| Last modified | 2026-09-23 |
| Purpose | Local EDA (no BigQuery) of data/orion_match_results.json: match coverage, tickets per matched device, which Orion views returned rows, device profile from the newest row, performance and event signals. Writes a text report and a one-row-per-device CSV. |
| Status | **Legacy.** `grep -rn "orion_matched_eda"` over orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md, docs/, README.md, experiments/ and outputs/thesis/ finds only the file's own `REPORT` constant (line 13). Outputs outputs/correlation/orion_matched_eda_report.txt and outputs/correlation/orion_matched_device_summary.csv (2026-09-13) are not cited. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/orion_match_results.json (key `devices`) |
| Writes | outputs/correlation/orion_matched_eda_report.txt, outputs/correlation/orion_matched_device_summary.csv (folder must already exist) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `numeric(value)` | 17-22 | Returns the first number (sign and decimals allowed) found in the text, else `None`. |
| `latest_row(rows)` | 25-26 | Row with the largest `load_date` string, or `{}`. |
| `rows_for(tables, table)` | 29-31 | The rows of one view if they are a list, else `[]` (so stored query errors are skipped). |
| `distribution(counter, limit=12)` | 34-41 | Formats the top values with counts and shares of the counter total. |
| `percentage(numerator, denominator)` | 44-45 | Safe ratio (0 when the denominator is 0). |
| `main()` | 48-203 | Loads the devices; keeps those found in Orion. Per found device (75-124): counts views with rows and rows per view; from the newest `device_daily_detail` row counts OS/version, model, domain, CPU, reboot flag and collects disk %, RAM, uptime; from category rows counts health per key and collects values; from event rows counts categories and sums `event_match_count`; from driver-error rows sums errors per driver; adds a CSV row. Then writes 6 report sections (126-190): match coverage, ticket concentration with the top 15 devices, view coverage, platform profile, performance and event signals, interpretation. Writes the report and the CSV sorted by ticket count (192-198) and prints a summary (201-203). |

Module level: imports (lines 4-10), path constants (12-14), `if __name__ == "__main__": main()` (lines 206-207).
No BigQuery, no network, no randomness.

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | pipeline/orion_matched_eda.py:152-155, 189; outputs/correlation/orion_matched_eda_report.txt | Section 3 shows 13 of 17 views at 0 devices / 0.0 %, and the interpretation says a missing row "is not proof that the device lacks that telemetry". The real cause is that those 13 queries failed with stale column names (see pipeline/orion_full_match.py note 1); `rows_for` hides the stored errors. A reader could conclude that matched devices have no battery, network, hygiene or crash data. |
| 2 | Medium | pipeline/orion_matched_eda.py:132 | The report says evidence is from "each incident's -7 to +3 day window". It is one window per device, from its earliest ticket (pipeline/orion_full_match.py lines 167-182), and it includes 3 days after the ticket. |
| 3 | Medium | pipeline/orion_matched_eda.py:82, 157-170 | The platform profile, disk %, uptime and reboot flag come from the newest row in that window, which can be after the ticket (post-fix state). |
| 4 | Medium | pipeline/orion_matched_eda.py:17-22, 89-92 | Range-bucket parsing: `numeric` takes the first number, so "a - b" is read as a and "less than x" as x. The product reads ranges at the midpoint and "less than x" as x/2, and treats sentinels as missing: orion_ew/ingest.py:parse_value (lines 46-63). The same helper is copied in pipeline/orion_resolution_match.py (imported by pipeline/orion_correlated_export.py). |
| 5 | Medium | pipeline/orion_matched_eda.py:103-106; outputs/correlation/orion_matched_eda_report.txt | No sentinel filter: the saved report lists "[no results]" (3,980 rows) and two "TSE-Error" strings as performance-event categories. Event sums are taken over row-limited samples (20 newest rows per device), not window totals. |
| 6 | Medium | pipeline/orion_matched_eda.py:94-101, 175-178 | "Lowest median numeric value" ranks score keys and weight keys together (in the saved report the list is mostly "... Weight" keys). Weights are not health values, so this ranking does not show the worst metrics. Health counts are rows (one per category and day), not devices. |
| 7 | Medium | pipeline/orion_matched_eda.py:148-150, 111-124, 196-198 | The report prints the 15 host names with the most tickets, and the CSV holds host names and resolved Orion names. Outputs are not anonymised. |
| 8 | Low | pipeline/orion_matched_eda.py:108-109, 182-185 | Driver-error rows are always empty (that view's query failed in the saved input), so this block never prints. |
| 9 | Low | pipeline/orion_matched_eda.py:136 | "Candidate incidents with joinable hostname" (14,057 in the saved report) is just the number of candidate tickets; joinability is not tested here. |
| 10 | Low | pipeline/orion_matched_eda.py:6, 146, 195 | `math` is unused. `median` fails if no device was found; with no rows the CSV is written with no header fields. |

### pipeline/orion_resolution_eda.py

| Item | Value |
|---|---|
| Lines | 169 |
| Last modified | 2026-09-23 |
| Purpose | Second-stage EDA over the per-ticket verdicts written by pipeline/orion_resolution_match.py: joins each verdict row back to the ticket (priority, category, assignment group, close code, open/close times) and writes cross-tables, an audit list of "contradicted" tickets and a fixed interpretation. |
| Status | **Legacy.** `grep -rn "orion_resolution_eda"` over orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md, docs/, README.md, experiments/ and outputs/thesis/ finds only the file's own `REPORT` constant (line 17); docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 90, archived) names the group `orion_resolution_*`. Outputs outputs/correlation/orion_resolution_eda_report.txt and outputs/correlation/orion_resolution_contradicted.csv (2026-09-13) are not cited. |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_orion_candidates.json (key `incidents`), outputs/correlation/orion_resolution_match_detail.csv (must be written first by pipeline/orion_resolution_match.py) |
| Writes | outputs/correlation/orion_resolution_eda_report.txt; outputs/correlation/orion_resolution_contradicted.csv (only if there is at least one "contradicted" row) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `has_text(value)` | 21-22 | True if the value is not empty, "none" or "nan". Defined but never called in this file. |
| `parse_dt(value)` | 25-29 | Parses the first 19 characters as `%Y-%m-%d %H:%M:%S`; `None` on failure. |
| `dist(counter, total, limit=12)` | 32-38 | Formats the top values with counts and shares of `total`. |
| `main()` | 41-165 | Indexes tickets by number (42-43) and reads the verdict CSV (45-46). "Matched" = verdict supported, contradicted or inconclusive (51). Per row (61-84): verdict counts by priority, category, close code, and (matched only) assignment group; open-to-close hours (close = `closed_at`, else `resolved_at`) per verdict; collects contradicted rows. Writes 10 report sections (86-151): verdicts, themes, verdicts within matched, by priority, by top 10 categories, by top 12 groups, by top 10 close codes, resolution time per verdict, the contradicted audit list, and fixed interpretation lines. Writes the report and the contradicted CSV (153-160) and prints counts (162-165). |

Module level: imports (lines 8-13), path constants (15-18), `if __name__ == "__main__": main()` (lines 168-169).
No BigQuery, no network, no randomness.

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | pipeline/orion_resolution_eda.py:101-103; outputs/correlation/orion_resolution_eda_report.txt | Section 3 ("1,208 supported, 42.1 % within matched") reads like a validation rate of SNOW fixes. It inherits every weakness of the input: keyword themes, one window per device from its earliest ticket, 3 days after the ticket, only 4 of 17 views with data, and the most favourable verdict per ticket (see pipeline/orion_full_match.py notes 1-3 and pipeline/orion_resolution_match.py). It should not be quoted as a result. |
| 2 | Medium | pipeline/orion_resolution_eda.py:148-151 | The interpretation is fixed text, not computed: "network/app-crash/reboot resolutions validate well; hardware/account do not (expected)". This script builds no theme-by-verdict table, so nothing in its own report supports that line. |
| 3 | Medium | pipeline/orion_resolution_eda.py:51, 92-93 | "Joined to an Orion device" counts only supported / contradicted / inconclusive rows. Tickets on a found device whose text has no theme ("unclassified") are counted as not joined. The saved report says 2,868 (20.6 %); pipeline/orion_correlated_export.py counts 3,030 resolved tickets on found devices from the same inputs. |
| 4 | Medium | pipeline/orion_resolution_eda.py:74-77, 133-138 | Resolution time uses `closed_at` first and `resolved_at` only as a fallback. In the saved report the medians for "supported" and "inconclusive" are 168.6 h and 168.8 h, almost exactly 7 days, which suggests the close step after resolution is being measured, not the time to fix. "no_orion_device" has a median of 11.8 h, so the comparison between verdicts is not like for like. |
| 5 | Medium | pipeline/orion_resolution_eda.py:140-146, 156-160 | The audit list prints ticket numbers, themes, evidence and short descriptions; the CSV adds priority, assignment group and open time. Outputs are not anonymised. |
| 6 | Low | pipeline/orion_resolution_eda.py:42-43 | Tickets are indexed by number; a repeated number keeps the last copy, and a verdict row with an unknown number gets "Unknown" for every field. |
| 7 | Low | pipeline/orion_resolution_eda.py:119-124 | Section 6 is titled "join rate" but shows matched counts only (no rate). |
| 8 | Low | pipeline/orion_resolution_eda.py:10, 21-22 | `re` and `has_text` are unused (another `has_text` lives in pipeline/orion_resolution_match.py, used through `rm.has_text` in pipeline/orion_correlated_export.py line 54). |

### pipeline/orion_resolution_match.py

| Item | Value |
|---|---|
| Lines | 221 |
| Last modified | 2026-09-23 |
| Purpose | "Validate" SNOW resolutions with Orion: for each resolved candidate ticket, find its device in data/orion_match_results.json, map the ticket text to one or more resolution themes by keyword, and give each a verdict (supported / contradicted / inconclusive) from simple Orion rules. Writes a short report and a per-ticket detail CSV. Also serves as a helper module for pipeline/orion_correlated_export.py. |
| Status | **Legacy.** `grep -rn "orion_resolution_match"` over orion_ew/, dashboard/, scripts/, run_pipeline.py, run_tuning.py, THESIS_STATUS.md, docs/, README.md, experiments/ and outputs/thesis/ finds only pipeline/orion_correlated_export.py (line 15, `import orion_resolution_match as rm`) and pipeline/orion_resolution_eda.py (line 16, reads its detail CSV), both legacy; docs/old/PROJECT_EXPLAINED_2026-10-09.md (line 90, archived) names the group `orion_resolution_*`. Outputs outputs/correlation/orion_resolution_match_report.txt and outputs/correlation/orion_resolution_match_detail.csv (2026-09-13) are not cited. The product has no verdict step; its resolution label is orion_ew/labels.py:label_incidents (lines 125-136) and its root-cause step is orion_ew/memory.py:RootCauseMemory (line 400). |

**Reads / writes**

| Direction | Path |
|---|---|
| Reads | data/snow_incidents_orion_candidates.json (key `incidents`), data/orion_match_results.json (key `devices`) |
| Writes | outputs/correlation/orion_resolution_match_report.txt, outputs/correlation/orion_resolution_match_detail.csv (folder must already exist) |

**Functions**

| Function | Lines | What it does |
|---|---|---|
| `has_text(value)` | 33-34 | True if the value is not empty, "none" or "nan". |
| `numeric(value)` | 37-41 | First number in the text (sign and decimals allowed), else `None`. Same code as pipeline/orion_matched_eda.py:numeric (lines 17-22). |
| `latest_row(rows)` | 44-45 | Row with the largest `load_date` string, or `{}`. |
| `rows_for(tables, table)` | 48-50 | Rows of one view if they are a list, else `[]` (stored query errors are skipped). |
| `classify_theme(incident)` | 53-59 | Joins close notes, close code, category, subcategory, short description and resolution type, lower-cased; returns every theme in `THEME_KEYWORDS` (lines 21-30: reboot, disk, network, app_crash, driver, hardware, reimage, account) with at least one keyword as a substring. |
| `event_categories(tables)` | 62-67 | Sums `event_match_count` per lower-cased `event_category` over the device's event rows. |
| `evaluate(theme, tables)` | 70-123 | Rules on the newest `device_daily_detail` row and the event sums. reboot (75-84): uptime <= 3 days -> supported; reboot flag starts with "yes" -> contradicted; else inconclusive. disk (86-92): disk >= 90 % -> contradicted, else supported (inconclusive if no value). network (94-98): any netlat + netoutage + wifisignal matches -> supported, else inconclusive. app_crash (100-104): any appcrash matches -> supported. driver (106-113): any driver-error row -> supported, else inconclusive. hardware / reimage / account (115-121): always inconclusive. |
| `main()` | 126-217 | Loads both files; maps lower-case host name -> found device (132-136). "Resolved" = close notes or close code present (143). Per ticket (145-176): no device -> "no_orion_device"; no theme -> "unclassified"; else evaluates every theme and keeps the most favourable verdict, supported < contradicted < inconclusive (156-164); adds a detail row. Writes the report: overall verdicts, joined count, verdicts per (winning) theme, fixed interpretation (178-205), then the report and CSV (207-213), and prints counts (215-217). |

Module level: imports (lines 9-13), path constants (15-18), `THEME_KEYWORDS` (20-30), an orphan comment (line 32)
that announces a per-theme table that is not there, `if __name__ == "__main__": main()` (lines 220-221). No BigQuery,
no network, no randomness.

**Review notes**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | pipeline/orion_resolution_match.py:94-104; outputs/correlation/orion_resolution_match_report.txt | "Supported" for network and app-crash fixes only needs any matching event in the window, with no comparison against devices without that fix. "netlat" is the most frequent event category in the saved matched-EDA report (12,408 rows), so the rule fires almost by default: the saved report shows network 532 of 587 and app_crash 438 of 544 "supported". This is a base-rate effect, not a validation of the fix. |
| 2 | High | pipeline/orion_resolution_match.py:70-84, 86-92 | Verdicts use the newest row in a window that runs 3 days after the device's **earliest** ticket (pipeline/orion_full_match.py notes 2-3). For a later ticket on the same device the "after fix" uptime or disk value can come from a different ticket's period. Uptime <= 3 days as "reboot supported" is also common in general (median uptime 2.0 days in outputs/correlation/orion_correlated_eda_report.txt, section 11). |
| 3 | Medium | pipeline/orion_resolution_match.py:156-164, 196-200 | The most favourable verdict wins, and section 2 counts only the winning theme. So "hardware 965, all inconclusive" means "tickets where no other theme gave support", not all hardware fixes. pipeline/orion_correlated_export.py (lines 65-69) copies this rule. |
| 4 | Medium | pipeline/orion_resolution_match.py:21-30, 53-59 | Substring keywords over fix **and** symptom fields (category, short description): "lan" matches "plan" or "language", the app_crash words "application" and "software" match most application tickets, "screen" matches "screenshot", "replace" matches any replacement. The product reads only the fix part of the close note and uses regex rules with word boundaries: orion_ew/labels.py:fix_section (lines 96-108) and orion_ew/labels.py:label_incidents (lines 125-136). |
| 5 | Medium | pipeline/orion_resolution_match.py:106-113 | The driver rule can never return "supported": the driver-error view failed for every device in the saved input (pipeline/orion_full_match.py note 1). The saved report shows driver 0 supported of 19. |
| 6 | Medium | pipeline/orion_resolution_match.py:37-41, 76-92 | Range-bucket parsing: the first number of uptime and disk % is used, so "a - b" is read as a (a "90 - 100" bucket counts as 90, "contradicted"). The product uses the midpoint: orion_ew/ingest.py:parse_value (lines 46-63). The reboot flag test (`startswith("yes")`) differs from pipeline/orion_eda_online.py (anything not "No" is yes). |
| 7 | Medium | pipeline/orion_resolution_match.py:193-194 | "Incidents joined to an Orion device" (2,868, 20.6 % in the saved report) leaves out "unclassified" tickets on found devices; the true count of resolved tickets on found devices is 3,030 (pipeline/orion_correlated_export.py, same inputs). |
| 8 | Medium | pipeline/orion_resolution_match.py:166-176, 210-213 | The detail CSV holds ticket numbers, CI host names, close codes and short descriptions. Not anonymised. |
| 9 | Low | pipeline/orion_resolution_match.py:202-205 | The interpretation lines are careful ("not proof of causation"), but the report title says "VALIDATION". |
| 10 | Low | pipeline/orion_resolution_match.py:32, 211 | Orphan comment at line 32; `detail_rows[0]` fails if no ticket is resolved. |

## Summary of experiments/ and pipeline/

Built from the status rows of Parts 1-4 above (30 files in experiments/, 9 in pipeline/).

| Status | Number of files | Files |
|---|---|---|
| Still used - the product or the thesis depends on it | 3 | experiments/d10_d11_study.py (run by scripts/freeze_results.py; cited in THESIS_STATUS.md); experiments/pull_monthly_snow.py (its weekly SNOW files are read by orion_ew/; the script itself is superseded by scripts/pull_snow_weeks.py); experiments/pull_temporal_controls.py (its control sample is read by orion_ew/acquire.py:control_hosts) |
| Still used - partly (constants or a cited report only) | 2 | pipeline/snow_orion_bulk_analysis.py (API constants imported by scripts/pull_snow_weeks.py and experiments/pull_monthly_snow.py); pipeline/snow_eda.py (report cited in docs/ARCHITECTURE_PLAN.txt) |
| Legacy - superseded, but still named or used as a fallback | 2 | experiments/pull_monthly_orion.py (output folders are an untaken fallback in orion_ew/ingest.py:telemetry_files); experiments/signal_a_monthly_tuning.py (named in the orion_ew/labels.py docstring; its parameters are overridden by artifacts/tuned_params.json) |
| Legacy - no product or thesis use | 32 | experiments/ (25): algorithm_benchmark, build_temporal_dataset, build_temporal_features, control_sanity_check, fleet_scoring, fusion, hw_labels, label_cleaning_compare, lead_time_sweep, overall_eda, predict_watchlist, predict_will_file_tuning, predict_will_file, profile_labels, pull_clean_controls, pull_incident_events, pull_metric_data, retune_signals_monthly, search_strategy_comparison, signal_a_tuning, signal_b_event_anomaly, signal_b_tuning, signal_c_tuning, time_validation, tune_numeric. pipeline/ (7): snow_orion_deep_report, orion_correlated_export, orion_eda_online, orion_full_match, orion_matched_eda, orion_resolution_eda, orion_resolution_match |
| **Total** | **39** | |

What a thesis reader should **not** quote from these folders:

- **Resolution "validation" rates and match counts** from outputs/correlation/ (for example 39.9 % or 42.1 % "supported", 2,868 or 3,030 joined tickets, "17 tables"). They rest on keyword themes, the most favourable verdict per ticket, a base-rate "any event" rule, a window that runs 3 days past the device's earliest ticket, and only 4 of 17 Orion views with data (13 failed on stale column names).
- **Fixed text that reads like a finding**: the "SUMMARY & KEY FINDINGS" of pipeline/orion_eda_online.py, the interpretation lines of pipeline/orion_resolution_eda.py, the section 18 "misclassification" count of pipeline/snow_eda.py (called "ground truth" in docs/ARCHITECTURE_PLAN.txt), the "~87/13" imbalance text in experiments/algorithm_benchmark.py, and "Issue likely software/config/user-level" in pipeline/snow_orion_deep_report.py.
- **Early scores and benchmarks** from experiments/ (random splits, substring keyword labels, the fingerprint leak described in experiments/build_temporal_dataset.py lines 4-7). Thesis numbers come from orion_ew/ via run_pipeline.py and run_tuning.py, in outputs/thesis/results.
- **Any device "state" or root cause** from pipeline/snow_orion_*.py and pipeline/orion_*.py: their windows end after the ticket opened, so they are not leak-safe; the product ends windows `GAP = 3` days before the reference date (orion_ew/config.py line 50).
- **Raw report files as they are**: outputs/snow/, outputs/correlation/ and outputs/eda/ hold ticket numbers, host names, serials, store IDs, assignee names and domain names; pipeline/snow_orion_deep_report.py and pipeline/orion_full_match.py also request MAC and IP addresses. Anonymise before quoting.


