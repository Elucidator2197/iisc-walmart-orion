# Archive

Code that nothing in the product, the tuning, the results freeze or the dashboard calls, moved here in the October
2026 restructure (docs/ARCHITECTURE.md has the old -> new path of every file). **Nothing was deleted.** Archived
code is kept for the record and is not maintained: its imports still use the old layout (`orion_config`,
`build_temporal_features`, `data/*.json` inputs), so it does not run as is. Results it produced live in
`outputs/` and `data/` and are described in docs/DATA_INVENTORY.md.

## Why each group is here

- **experiments/** - the first phase (August-September 2026), before the `orion_ew` package: early pulls,
  temporal features, signal A/B/C tuning, fusion and EDA. 22 files were called by nothing; the other 7 (marked
  *helper*) were imported only by those 22, so they were archived with them. `d10_d11_study.py`, the one live
  file, moved to `scripts/`.
- **pipeline/** - first-phase SNOW <-> Orion matching and EDA reports over `data/*.json`. The last live piece,
  the ServiceNow API settings in `snow_orion_bulk_analysis.py`, moved to `configs/servicenow.yaml`
  (`scripts/pull_snow_weeks.py` now reads them there; request credentials stay in `.secrets/`).
- **acquire_bigquery.py** - `acquire.run()` and `acquire.estimate()` with the in-BigQuery aggregation SQL. Never
  called (their outputs `data/bq/telemetry_*.parquet` were never produced); superseded by
  `scripts/pull_option_a.py`. The two live helpers stay in `src/orion_ew/data/acquire.py`.
- **orion_config.py** - the old BigQuery settings module, replaced by `configs/bigquery.yaml` (read through
  `orion_ew.common.config.cfg("bigquery")`). Kept because archived code imports it.
- **tickets-subgraph/** - a separate Node/TypeScript GraphQL service owned by another team; never part of this
  tool and still git-ignored.

## experiments/

| file | what it was |
|---|---|
| `algorithm_benchmark.py` (helper) | Benchmark multiple classification algorithms for SNOW incident fix-type prediction. |
| `build_temporal_dataset.py` | Cache the full early-warning dataset (positives + negatives) with enriched features. |
| `build_temporal_features.py` (helper) | Build temporal DEGRADATION features per device from the monthly Orion pull. |
| `control_sanity_check.py` | CONTROL SANITY CHECK - are we detecting DEGRADATION or just DEVICE TYPE? |
| `fleet_scoring.py` | FLEET SCORING - the real deployment path: score EVERY monitored device as of now. |
| `fusion.py` | Fuse & Rank - combine Signal A/B/C into one risk score with JUSTIFIED weights. |
| `hw_labels.py` (helper) | Text-based root-cause filter: keep only hardware/telemetry-caused incidents. |
| `label_cleaning_compare.py` | LABEL CLEANING - does training on hardware-only incidents sharpen the predictor? |
| `lead_time_sweep.py` | LEAD-TIME SWEEP - how many days AHEAD can we warn? |
| `overall_eda.py` | Overall EDA in simple points: SNOW incidents, Orion telemetry, and the joined data. |
| `predict_watchlist.py` | PREDICT STAGE - early-warning watchlist of at-risk devices with evidence. |
| `predict_will_file.py` | Predict WILL-FILE-INCIDENT from pre-incident temporal telemetry (the early-warning test). |
| `predict_will_file_tuning.py` | Early-Warning predictor - EXHAUSTIVE tuning of every algorithm (student-friendly). |
| `profile_labels.py` | Profile how many incidents can be weakly labeled by actual resolution type. |
| `pull_clean_controls.py` | Pull a CLEAN CONTROL GROUP of devices from Orion BigQuery (student-friendly). |
| `pull_incident_events.py` | Re-pull incident devices' event data the SAME way as the clean controls. |
| `pull_metric_data.py` | Pull Orion health-score METRIC data for Signal C (incident + clean control devices). |
| `pull_monthly_orion.py` | Pull corresponding Orion data (ALL 17 tables) for each week's incident devices. |
| `pull_monthly_snow.py` | Pull one month of SNOW incidents, saved INCREMENTALLY by week (crash-safe). |
| `pull_temporal_controls.py` | Pull clean-control devices' DAILY telemetry for the temporal prediction test. |
| `retune_signals_monthly.py` | Re-tune Signals B and C on the NEW monthly data (detailed, per-combination reports). |
| `search_strategy_comparison.py` | Why RandomizedSearchCV? Compare search strategies head-to-head and deduce. |
| `signal_a_monthly_tuning.py` | Signal A (text) - EXHAUSTIVE re-tuning on the NEW monthly incidents (detailed report). |
| `signal_a_tuning.py` (helper) | Signal A - EXHAUSTIVE grid tuning of every candidate algorithm (student-friendly). |
| `signal_b_event_anomaly.py` (helper) | Signal B - Event Anomaly Detector (supervised benchmark, student-friendly). |
| `signal_b_tuning.py` | Signal B - EXTENSIVE hyperparameter tuning of every anomaly detector. |
| `signal_c_tuning.py` | Signal C - Metric Anomaly Detector with EXTENSIVE tuning (student-friendly). |
| `time_validation.py` (helper) | TIME-BASED VALIDATION - does the predictor actually forecast the future? |
| `tune_numeric.py` (helper) | Reusable EXHAUSTIVE tuning harness for numeric-feature classification. |

## pipeline/

| file | what it was |
|---|---|
| `orion_correlated_export.py` | Export Orion-correlated incidents in proper formats and run an EDA on that subset. |
| `orion_eda_online.py` | Orion EDA via BigQuery (no downloads needed). Runs analytical queries directly against the Orion views and produces a comprehensive report with statistics, distributions, and insights. |
| `orion_full_match.py` | Match all 14K Orion-joinable SNOW incidents against ALL 17 Orion BigQuery tables. Queries once per unique hostname (8.8K), saves incrementally. |
| `orion_matched_eda.py` | Create a local EDA report from the completed SNOW-to-Orion match results. |
| `orion_resolution_eda.py` | EDA over the SNOW resolution vs Orion validation results. |
| `orion_resolution_match.py` | Validate SNOW incident resolutions against Orion telemetry. |
| `snow_eda.py` | Comprehensive EDA on 212K SNOW incidents (7 days, open + closed). Reads snow_incidents_raw.json and produces snow_eda_report.txt with stats, distributions, patterns, and correlations. |
| `snow_orion_bulk_analysis.py` | Bulk fetch SNOW incidents via the List API, then correlate with Orion BigQuery to produce a detailed root-cause analysis report. |
| `snow_orion_deep_report.py` | SNOW Incident ↔ Orion Deep Analysis Report Generator. |

## Other

| file | what it was |
|---|---|
| `acquire_bigquery.py` | ARCHIVED (October 2026 restructure): acquire.run() and acquire.estimate() with the BigQuery SQL they used. |
| `orion_config.py` | Non-secret configuration for Orion BigQuery downloads. |
| `tickets-subgraph/` | Separate Node/TypeScript GraphQL service for ServiceNow tickets (another team's repository). |
