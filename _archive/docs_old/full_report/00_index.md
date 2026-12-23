# Orion Early Warning: full technical report (index)

Written 2026-10-11 from the code and the result files, read-only: no code, config, data or result was changed and
no pipeline, tuning or BigQuery job was run. Every claim cites a file and line or a result file. Numbers are copied,
never estimated; missing numbers say NOT FOUND.

## Parts

| Part | File | Contents |
|---|---|---|
| A01 | [A01_architecture_and_data.md](A01_architecture_and_data.md) | 0 How the report was made (hashes, cut-offs) - 1 Architecture (module table, component and pipeline diagrams) - 2 Data sources and artifact schemas - 3 Ingest - 4 Labels - 5 Populations and sampling |
| A02 | [A02_features_models_eval.md](A02_features_models_eval.md) | 6 Features - 7 Models (predictor, calibration, budgets, any-ticket model, retraining) - 8 Evaluation machinery (splits, bootstrap, DeLong, Wilson, fleet weights, prior shift, capacity, backtests, M5, baselines) |
| A03 | [A03_tuning_studies.md](A03_tuning_studies.md) | 9 Every tuning study 1-11: search space, folds, metric, top configurations, winner, adoption rule, decision, runtime |
| A04 | [A04_research_and_ticket_side.md](A04_research_and_ticket_side.md) | 10 Research analyses (RQ1 S1/S2/F4/B3, B1, RQ2 S3/F5, RQ3 S4/KG/F7/B4, vector DB S5/F8/B5, M1/M3/M5/M8/D10-D11/F6/B8) - 11 Ticket side (text model, root-cause memory, retrieval, triage) - 12 Product (scoring, Shapley, monitoring, feedback, API, dashboard) |
| A05 | [A05_safeguards_config_results.md](A05_safeguards_config_results.md) | 13 Leak and validity safeguards + audits - 14 Config (default / tuned / production) - 15 Results index - 16 Discrepancies - 17 Known bugs, TODOs, open questions - 18 Could not verify |
| B01 | [B01_code_orion_ew.md](B01_code_orion_ew.md) | Every file in `orion_ew/` (Parts 1-6) + Part 7: cross-module call graph, every function that writes to `artifacts/` or `outputs/`, every use of randomness and its seed |
| B02 | [B02_code_tuning.md](B02_code_tuning.md) | Every file in `orion_ew/tuning/` |
| B03 | [B03_code_dashboard.md](B03_code_dashboard.md) | Every file in `dashboard/` |
| B04 | [B04_code_scripts_runners.md](B04_code_scripts_runners.md) | `scripts/` (incl. `fleet_count.sql`, `hooks/pre-commit`), `run_pipeline.py`, `run_tuning.py`, `orion_config.py` |
| B05 | [B05_code_experiments_pipeline.md](B05_code_experiments_pipeline.md) | `experiments/` and `pipeline/` (research-phase code; each file marked still used or legacy) |

## Scope

In scope: every `.py` file in `orion_ew/` (with `tuning/`), `dashboard/` (with `views/`), `scripts/`,
`experiments/`, `pipeline/`, plus `run_pipeline.py`, `run_tuning.py`, `orion_config.py`, `scripts/fleet_count.sql`
and the shell hook `scripts/hooks/pre-commit`. No other `.sql` or shell files exist in these folders.

Excluded: `tickets-subgraph/` (an unrelated Node app), `data/`, `artifacts/` and `outputs/` (data and results:
only their schemas and result values were read), `demo/` (generated synthetic data), `logs/`, `docs/` (read only as
sources to check against), `.venv/`, `__pycache__/` and third-party packages.

## Headline counts

| Item | Count |
|---|---:|
| Code files in scope | 129 |
| Code files covered (read fully, documented) | 129 |
| Functions and classes documented | 954 (B01 516, B02 84, B03 48 functions + 101 page-script blocks, B04 70, B05 236) |
| Review notes | High 59, Medium 368, Low 545 |
| NOT FOUND mentions | 74 (grouped into 19 items in A05 section 18) |
| Discrepancies (A05 section 16) | 114 (High 12, Medium 38, Low 64) |

## Coverage table

Review notes are High / Medium / Low. Function counts include classes and methods; for Streamlit page scripts
without functions the count of documented page blocks is given in brackets.

| Path | Lines | Read fully | Functions documented | Review notes (H/M/L) | Report part |
|---|---:|---|---:|---|---|
| orion_ew/__init__.py | 1 | yes | 0 | 0/0/1 | B01 Part 1 |
| orion_ew/config.py | 197 | yes | 2 (+ table of every constant) | 0/4/4 | B01 Part 1 |
| orion_ew/anonymise.py | 26 | yes | 2 | 0/1/3 | B01 Part 1 |
| orion_ew/acquire.py | 289 | yes | 8 | 0/3/5 | B01 Part 1 |
| orion_ew/ingest.py | 408 | yes | 15 | 0/6/5 | B01 Part 1 |
| orion_ew/labels.py | 207 | yes | 12 | 1/3/6 | B01 Part 1 |
| orion_ew/features.py | 259 | yes | 18 | 0/4/6 | B01 Part 1 |
| orion_ew/logs.py | 263 | yes | 13 | 0/3/8 | B01 Part 1 |
| orion_ew/estimators.py | 183 | yes | 8 | 0/2/6 | B01 Part 2 |
| orion_ew/model.py | 310 | yes | 19 | 0/4/8 | B01 Part 2 |
| orion_ew/calibration.py | 250 | yes | 17 | 0/2/6 | B01 Part 2 |
| orion_ew/baselines.py | 31 | yes | 1 | 0/1/5 | B01 Part 2 |
| orion_ew/evaluation.py | 814 | yes | 37 | 0/3/9 | B01 Part 2 |
| orion_ew/reports.py | 353 | yes | 11 | 0/4/9 | B01 Part 2 |
| orion_ew/graph.py | 290 | yes | 17 | 0/3/8 | B01 Part 3 |
| orion_ew/memory.py | 553 | yes | 37 | 1/5/5 | B01 Part 3 |
| orion_ew/predict.py | 168 | yes | 5 | 0/4/5 | B01 Part 3 |
| orion_ew/triage.py | 120 | yes | 3 | 0/4/5 | B01 Part 3 |
| orion_ew/fusion.py | 239 | yes | 20 | 0/1/5 | B01 Part 3 |
| orion_ew/shapley.py | 171 | yes | 7 | 0/4/6 | B01 Part 3 |
| orion_ew/monitoring.py | 224 | yes | 9 | 0/4/5 | B01 Part 3 |
| orion_ew/feedback.py | 73 | yes | 4 | 0/1/5 | B01 Part 3 |
| orion_ew/feedback_sim.py | 163 | yes | 2 | 0/2/5 | B01 Part 3 |
| orion_ew/model_card.py | 269 | yes | 5 | 0/3/5 | B01 Part 3 |
| orion_ew/backtest.py | 267 | yes | 10 | 0/4/7 | B01 Part 4 |
| orion_ew/ablation.py | 160 | yes | 8 | 0/3/5 | B01 Part 4 |
| orion_ew/importance.py | 132 | yes | 8 | 0/2/5 | B01 Part 4 |
| orion_ew/beyond_type.py | 145 | yes | 8 | 0/2/5 | B01 Part 4 |
| orion_ew/linkability.py | 147 | yes | 6 | 0/3/4 | B01 Part 4 |
| orion_ew/error_analysis.py | 135 | yes | 7 | 1/3/4 | B01 Part 4 |
| orion_ew/issue_type.py | 137 | yes | 6 | 0/1/5 | B01 Part 4 |
| orion_ew/root_cause_eval.py | 142 | yes | 5 | 1/1/4 | B01 Part 4 |
| orion_ew/retrieval_eval.py | 171 | yes | 7 | 2/2/4 | B01 Part 4 |
| orion_ew/frozen_eval.py | 217 | yes | 7 | 1/3/6 | B01 Part 4 |
| orion_ew/fleet_new_weeks.py | 126 | yes | 5 | 0/3/4 | B01 Part 4 |
| orion_ew/log_anomaly.py | 549 | yes | 27 | 1/6/7 | B01 Part 5 |
| orion_ew/log_lstm_grid.py | 344 | yes | 14 | 1/6/6 | B01 Part 5 |
| orion_ew/log_fusion.py | 256 | yes | 8 | 1/5/4 | B01 Part 5 |
| orion_ew/kg_impact.py | 245 | yes | 8 | 1/5/6 | B01 Part 5 |
| orion_ew/kg_eval.py | 152 | yes | 7 | 0/3/5 | B01 Part 5 |
| orion_ew/kg_examples.py | 189 | yes | 7 | 0/3/6 | B01 Part 5 |
| orion_ew/metric_anomaly.py | 365 | yes | 16 | 0/3/8 | B01 Part 6 |
| orion_ew/kg_stats.py | 375 | yes | 11 | 0/3/7 | B01 Part 6 |
| orion_ew/vectordb.py | 573 | yes | 24 | 1/3/10 | B01 Part 6 |
| orion_ew/duplicates.py | 243 | yes | 10 | 0/3/7 | B01 Part 6 |
| orion_ew/text_eval.py | 215 | yes | 9 | 0/3/7 | B01 Part 6 |
| orion_ew/outcomes.py | 243 | yes | 10 | 0/5/8 | B01 Part 6 |
| orion_ew/api.py | 202 | yes | 16 | 1/3/6 | B01 Part 6 |
| orion_ew/tuning/__init__.py | 8 | yes | 0 | 0/0/1 | B02 |
| orion_ew/tuning/common.py | 140 | yes | 22 | 0/2/3 | B02 |
| orion_ew/tuning/windows.py | 59 | yes | 1 | 0/2/3 | B02 |
| orion_ew/tuning/predictor.py | 128 | yes | 1 | 0/2/5 | B02 |
| orion_ew/tuning/text.py | 105 | yes | 1 | 0/2/4 | B02 |
| orion_ew/tuning/kg.py | 180 | yes | 6 | 1/2/4 | B02 |
| orion_ew/tuning/fusion_study.py | 220 | yes | 7 | 0/4/4 | B02 |
| orion_ew/tuning/root_cause.py | 513 | yes | 15 | 1/3/6 | B02 |
| orion_ew/tuning/calibration.py | 215 | yes | 5 | 0/2/4 | B02 |
| orion_ew/tuning/onset.py | 150 | yes | 4 | 0/2/4 | B02 |
| orion_ew/tuning/profile.py | 96 | yes | 1 | 0/2/4 | B02 |
| orion_ew/tuning/significance.py | 377 | yes | 19 | 0/4/4 | B02 |
| orion_ew/tuning/final.py | 162 | yes | 2 | 0/5/5 | B02 |
| dashboard/app.py | 61 | yes | 0 (8 blocks) | 0/1/3 | B03 |
| dashboard/common.py | 411 | yes | 43 | 1/2/7 | B03 |
| dashboard/views/overview.py | 124 | yes | 0 (9 blocks) | 0/1/5 | B03 |
| dashboard/views/alerts.py | 103 | yes | 0 (7 blocks) | 1/1/5 | B03 |
| dashboard/views/device.py | 217 | yes | 0 (11 blocks) | 0/2/7 | B03 |
| dashboard/views/triage_queue.py | 132 | yes | 0 (9 blocks) | 0/2/7 | B03 |
| dashboard/views/groups.py | 65 | yes | 0 (6 blocks) | 0/0/5 | B03 |
| dashboard/views/knowledge.py | 196 | yes | 2 (8 blocks) | 0/2/5 | B03 |
| dashboard/views/performance.py | 268 | yes | 1 (15 blocks) | 0/0/9 | B03 |
| dashboard/views/monitoring.py | 96 | yes | 0 (10 blocks) | 0/0/5 | B03 |
| dashboard/views/tuning.py | 434 | yes | 2 (11 blocks) | 0/2/6 | B03 |
| dashboard/views/feedback_loop.py | 84 | yes | 0 (7 blocks) | 0/2/3 | B03 |
| run_pipeline.py | 96 | yes | 1 | 0/3/4 | B04 |
| run_tuning.py | 70 | yes | 1 | 0/2/3 (+0/1/1 in the B02 overview) | B04 |
| orion_config.py | 29 | yes | 0 (constants) | 0/1/2 | B04 |
| scripts/pull_snow_weeks.py | 69 | yes | 1 | 1/2/3 | B04 |
| scripts/pull_option_a.py | 308 | yes | 15 | 0/3/6 | B04 |
| scripts/fleet_count.sql | 9 | yes | 0 (SQL) | 0/2/2 | B04 |
| scripts/freeze_model.py | 72 | yes | 2 | 1/2/2 | B04 |
| scripts/regenerate_results.py | 94 | yes | 4 | 0/3/3 | B04 |
| scripts/freeze_results.py | 220 | yes | 8 | 1/2/5 | B04 |
| scripts/run_audits.py | 325 | yes | 9 | 0/3/5 | B04 |
| scripts/build_review_pack.py | 166 | yes | 7 | 0/4/3 | B04 |
| scripts/sample_for_labelling.py | 186 | yes | 5 | 1/1/3 | B04 |
| scripts/misrouted_review.py | 112 | yes | 3 | 1/2/3 | B04 |
| scripts/make_demo_data.py | 255 | yes | 7 | 1/1/5 | B04 |
| scripts/make_rating_sheet.py | 63 | yes | 2 | 0/2/3 | B04 |
| scripts/export_clean_repo.py | 76 | yes | 2 | 1/1/3 | B04 |
| scripts/hooks/pre-commit | 72 | yes | 3 | 0/3/4 | B04 |
| experiments/algorithm_benchmark.py | 342 | yes | 8 | 0/3/3 | B05 Part 1 |
| experiments/build_temporal_dataset.py | 86 | yes | 4 | 0/3/2 | B05 Part 1 |
| experiments/build_temporal_features.py | 243 | yes | 8 | 2/2/2 | B05 Part 1 |
| experiments/control_sanity_check.py | 154 | yes | 5 | 1/2/2 | B05 Part 1 |
| experiments/d10_d11_study.py | 113 | yes | 4 | 0/2/4 | B05 Part 1 |
| experiments/fleet_scoring.py | 152 | yes | 4 | 1/3/2 | B05 Part 1 |
| experiments/fusion.py | 285 | yes | 9 | 1/4/1 | B05 Part 1 |
| experiments/hw_labels.py | 118 | yes | 3 | 0/2/2 | B05 Part 1 |
| experiments/label_cleaning_compare.py | 140 | yes | 3 | 1/2/1 | B05 Part 1 |
| experiments/lead_time_sweep.py | 135 | yes | 6 | 0/3/2 | B05 Part 1 |
| experiments/overall_eda.py | 232 | yes | 9 | 1/2/3 | B05 Part 1 |
| experiments/predict_watchlist.py | 171 | yes | 5 | 1/3/2 | B05 Part 1 |
| experiments/predict_will_file_tuning.py | 252 | yes | 7 | 2/2/1 | B05 Part 1 |
| experiments/predict_will_file.py | 169 | yes | 5 | 2/1/2 | B05 Part 1 |
| experiments/profile_labels.py | 62 | yes | 2 | 0/1/2 | B05 Part 2 |
| experiments/pull_clean_controls.py | 140 | yes | 3 | 0/3/2 | B05 Part 2 |
| experiments/pull_incident_events.py | 81 | yes | 1 | 1/2/2 | B05 Part 2 |
| experiments/pull_metric_data.py | 127 | yes | 4 | 1/2/1 | B05 Part 2 |
| experiments/pull_monthly_orion.py | 164 | yes | 6 | 1/3/1 | B05 Part 2 |
| experiments/pull_monthly_snow.py | 152 | yes | 6 | 0/4/2 | B05 Part 2 |
| experiments/pull_temporal_controls.py | 92 | yes | 2 | 0/2/3 | B05 Part 2 |
| experiments/retune_signals_monthly.py | 58 | yes | 4 | 0/2/2 | B05 Part 2 |
| experiments/search_strategy_comparison.py | 165 | yes | 4 | 0/3/3 | B05 Part 2 |
| experiments/signal_a_monthly_tuning.py | 166 | yes | 6 | 1/4/3 | B05 Part 2 |
| experiments/signal_a_tuning.py | 256 | yes | 6 | 0/3/3 | B05 Part 2 |
| experiments/signal_b_event_anomaly.py | 256 | yes | 9 | 1/3/2 | B05 Part 2 |
| experiments/signal_b_tuning.py | 247 | yes | 8 | 1/2/2 | B05 Part 2 |
| experiments/signal_c_tuning.py | 309 | yes | 13 | 1/2/3 | B05 Part 2 |
| experiments/time_validation.py | 205 | yes | 8 | 1/3/1 | B05 Part 2 |
| experiments/tune_numeric.py | 192 | yes | 6 | 0/2/3 | B05 Part 2 |
| pipeline/snow_eda.py | 556 | yes | 3 | 1/6/3 | B05 Part 3 |
| pipeline/snow_orion_bulk_analysis.py | 699 | yes | 13 | 3/9/3 | B05 Part 3 |
| pipeline/snow_orion_deep_report.py | 798 | yes | 19 | 4/7/5 | B05 Part 3 |
| pipeline/orion_correlated_export.py | 228 | yes | 5 | 0/6/3 | B05 Part 4 |
| pipeline/orion_eda_online.py | 508 | yes | 4 | 1/7/4 | B05 Part 4 |
| pipeline/orion_full_match.py | 286 | yes | 6 | 4/5/3 | B05 Part 4 |
| pipeline/orion_matched_eda.py | 206 | yes | 6 | 0/7/3 | B05 Part 4 |
| pipeline/orion_resolution_eda.py | 169 | yes | 4 | 0/5/3 | B05 Part 4 |
| pipeline/orion_resolution_match.py | 221 | yes | 8 | 2/6/2 | B05 Part 4 |

Every row is "yes": all 129 in-scope files were read to their last line before they were described.
