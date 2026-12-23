# Architecture

*Restructured 2026-10-14 without changing any result (proof: `runs/2026-10-14_restructure_check/`). Later instructions
may name old paths such as `orion_ew/model.py`; the [old -> new table](#old---new-path-of-every-file) at the end maps
every file. Data files did not move in this step.*

## Layers

The product package is `src/orion_ew/`, one sub-package per layer. Research code for the thesis questions is in
`research/` and is never imported by the product. Every setting comes from `configs/*.yaml` through one loader,
`src/orion_ew/common/config.py`.

| Layer | Folder | What it does | Reads | Writes |
|---|---|---|---|---|
| common | `src/orion_ew/common/` | configuration loader (`config.py`), salted hash keys (`anonymise.py`) | `configs/*.yaml`, `artifacts/tuned_params.json`, `.secrets/anon_salt` | nothing (`anonymise --init` creates the salt once) |
| data | `src/orion_ew/data/` | the data store (`store.py`: where every raw pull lives), raw SNOW + Orion JSONL -> de-duplicated Parquet; ticket-device identity, control list | `data/raw/` (read only, never edited) through `store.py` | `artifacts/telemetry.parquet`, `devices.parquet`, `profile_history.parquet`, `incidents.parquet`, `telemetry_extra.parquet` |
| labels | `src/orion_ew/labels/` | issue type, resolution, device-health rule, Signal A text model | `artifacts/incidents.parquet` | labels into `incidents.parquet`, `text_model.joblib` |
| features | `src/orion_ew/features/` | telemetry windows -> feature rows; S1 log templates | `artifacts/` telemetry, incidents, devices, profile history; option-A log tables | `training_set.parquet`, `population.json`, `log_events.parquet`, `log_templates.parquet` |
| models | `src/orion_ew/models/` | estimator families, the device-health predictor, calibration, issue-type head | `training_set.parquet`, tuned settings | `model.joblib`, `artifacts/eval/w37_predictions.parquet`, `oof_predictions.parquet`, `model_card.json` (targets) |
| selection | `src/orion_ew/selection/` | tuning studies 1-11 and their runner (`runner.py`) | `artifacts/`, `outputs/tuning/` (earlier decisions) | `outputs/tuning/runs/<date>/` (new folder per run), copies to `outputs/tuning/`, `artifacts/tuned_params.json`, `fusion.joblib` |
| evaluation | `src/orion_ew/evaluation/` | metrics library, baselines, backtest, validity checks (M1, M3, M5, F6, M8), B6, B8, reports, model card | `artifacts/`, `artifacts/eval/`, `artifacts/frozen/` | `outputs/thesis/results/`, `artifacts/eval/` (m1, m3, m5, b8), `outputs/thesis/model_card.md` |
| explain | `src/orion_ew/explain/` | knowledge graph, root-cause memory, permutation importance, Shapley drivers | `artifacts/` | `knowledge_graph.pkl`, `patterns.parquet`, `kg_cases.parquet`, `kg_edges.parquet`, `root_cause_memory.joblib`, `root_cause_cases.parquet`, `shap_alerts.parquet` |
| ticketside | `src/orion_ew/ticketside/` | triage queue, signal fusion, duplicate groups, ticket vector index | `artifacts/` | `triage.parquet`, `ticket_embeddings.npy`, `ticket_meta.parquet`, `ticket_links.parquet`, `qdrant/` |
| serving | `src/orion_ew/serving/` | the daily pipeline (`pipeline.py`), fleet scoring, feedback loop, read-only API | `artifacts/` | `alerts.parquet`, `feedback.jsonl`, `run_log.json`; API writes nothing (its `--check` writes `api_check.md`) |
| monitoring | `src/orion_ew/monitoring/` | drift and data-freshness checks | `artifacts/`, raw core tables (freshness) | `outputs/monitoring/` |
| research | `research/rq1_log_anomaly/`, `rq2_fusion/`, `rq3_knowledge_graph/` | RQ1 log-sequence anomaly (S2, B3); RQ2 fusion (S3, F5, B1); RQ3 knowledge graph (S4, B4, F7, T35) | `artifacts/`, option-A tables | `outputs/thesis/results/`, `artifacts/log_anomaly_scores.parquet`, `device_versions.parquet`, `artifacts/eval/` (b1, b3, b4, s3) |
| app | `app/dashboard/` | Streamlit engineer dashboard | `artifacts/`, `outputs/` | `feedback.jsonl` (engineer verdicts); may launch `run_pipeline.py --from features` |
| scripts | `scripts/` | one-off tools: data pulls (dry run first), demo data, results regeneration and freeze, review pack, register, audits, gold labels | as each script says | new files only: pulls add files to `data/monthly_pull/`, never edit existing ones |

Frozen and archived folders: `models/v4/` and `reports/v4/` (frozen copies, nothing writes there), `artifacts/frozen/`
(the 9 Oct pre-v4 frozen model, read only by `evaluation/frozen_eval.py`), `archive/` (code nothing calls), `runs/`
(dated one-off runs and checks).

### Import direction

Intended order: common <- data <- labels <- features <- models <- explain <- ticketside <- evaluation <- selection <-
monitoring <- serving; research may import any product layer; the product never imports research (checked: no
`src/` module imports `research`). The code was moved as it was, so these imports still go against that order. The
main one is `evaluation/evaluation.py`, the shared metrics library (AUC, bootstrap CIs, McNemar, top-k, tie-break);
treat it as importable by any layer.

| against the order | imports (file -> module; top-level or lazy) |
|---|---|
| labels -> models | labels.py -> models.estimators (top) |
| features -> evaluation | logs.py -> evaluation.evaluation (top) |
| features -> serving | features.py -> serving.feedback (lazy) |
| models -> explain | model.py -> explain.importance (lazy) |
| models -> evaluation | calibration.py -> evaluation.evaluation (top); issue_type.py -> evaluation.evaluation (top); issue_type.py -> orion_ew.evaluation.ablation (top); model.py -> evaluation.baselines (lazy); model.py -> evaluation.evaluation (top); model.py -> orion_ew.evaluation.reports (lazy) |
| explain -> evaluation | importance.py -> evaluation.evaluation (top); importance.py -> orion_ew.evaluation.ablation (top); shapley.py -> evaluation.evaluation (top) |
| explain -> serving | memory.py -> serving.feedback (lazy) |
| ticketside -> evaluation | duplicates.py -> evaluation.evaluation (top); vectordb.py -> evaluation.evaluation (top); vectordb.py -> orion_ew.evaluation.retrieval_eval (lazy) |
| evaluation -> selection | retrieval_eval.py -> orion_ew.selection.common (top); root_cause_eval.py -> orion_ew.selection.common (top); root_cause_eval.py -> selection.root_cause (top); text_eval.py -> orion_ew.selection.common (top); text_eval.py -> selection.root_cause (top) |
| evaluation -> serving | feedback_sim.py -> serving.feedback (top) |

## Folder tree

```
orion/
├── run_pipeline.py, run_tuning.py     thin wrappers (same arguments as before)
├── configs/                           every setting: paths, protocol, features, labels, model, serving, fleet, data,
│                                      selection, evaluation, explain, ticketside, monitoring, research, scripts,
│                                      bigquery, servicenow (.yaml)
├── src/orion_ew/                      the product package
│   ├── __init__.py, _legacy.py        old module-name aliases (saved models load)
│   ├── common/ data/ labels/ features/ models/ selection/ evaluation/ explain/ ticketside/ serving/ monitoring/
├── research/                          rq1_log_anomaly/ rq2_fusion/ rq3_knowledge_graph/
├── app/dashboard/                     app.py, common.py, views/
├── scripts/                           one-off tools
├── models/v4/  reports/v4/            frozen v4 copies + MANIFEST.md
├── runs/                              dated one-off runs and checks
├── archive/                           experiments/, pipeline/, acquire_bigquery.py, orion_config.py, tickets-subgraph/
├── docs/  thesis/  notebooks/  logs/
├── data/  artifacts/  outputs/  demo/ (unchanged in this step)
└── requirements.txt, requirements.lock.txt, .venv/ (rebuilt; orion.pth puts src/ and the root on the path)
```

## Data store (14 Oct 2026)

All data lives under one root, `C.DATA` (`configs/paths.yaml` `DATA`), and every reader finds raw files through
`src/orion_ew/data/store.py`. The switch `DATA_LAYOUT` (`store`, or `legacy` = the old `data/monthly_pull/` layout and
file choices; env `ORION_DATA_LAYOUT`) stays until the store is approved; backing out = `legacy` +
`scripts/move_raw_to_store.py --undo`. Details and every column: [DATA_CATALOG.md](DATA_CATALOG.md).

| path | made by | holds |
|---|---|---|
| `data/raw/<source>/<table>/<week>/<pull>.jsonl.gz` | pull scripts -> `data/incoming/`, filed by `scripts/move_raw_to_store.py` | raw pulls, never changed (lossless gzip by `scripts/compress_raw.py`) |
| `data/daily/telemetry/<week>.parquet` | `scripts/build_data_store.py` | one row per PC per day, the 15 readings |
| `data/daily/extra/<table>/<week>.parquet` | `scripts/build_data_store.py` | every extra Orion table, every column |
| `data/tickets/<week>.parquet` | `scripts/build_data_store.py` | every SNOW column, linked, labelled |
| `data/MANIFEST.csv` | `scripts/build_data_manifest.py` | every file: rows, dates, sha256, day status, duplicates, supersession |
| `data/_build/` | the scripts above + `scripts/check_data_store.py` | counts and checks |

The product pipeline still reads the raw files through `store.py` (identical outputs, checked); moving it onto the
daily / tickets layers is a later step. Personal columns: `configs/privacy.yaml`; check: `scripts/privacy_scan.py`.

## Splits and protocols (14 Oct 2026)

`configs/splits.yaml` + `src/orion_ew/selection/splits.py` decide the weeks every tuning study uses
([SPLITS.md](SPLITS.md)): **v5** (default) = 4 forward folds W35 -> W36 ... W35-W38 -> W39, final training W35-W39, label
cut-off 2026-09-27, locked test W40-W41 scored once, fresh-PC test; v5 reads only the data store
(`store.telemetry_v5 / tickets_v5 / extra_metrics_v5 / pcs_v5`, keyed by `pc_key`) through
`src/orion_ew/features/v5_dataset.py`, and its tuning writes to `outputs/tuning_v5/` and `artifacts/v5/`. **v4**
(`ORION_PROTOCOL=v4`) = the old folds and readers, unchanged. `splits.check_no_leak` stops a run that lets a test-week
row or anything after the cut-off reach training or tuning.

## Configuration

`src/orion_ew/common/config.py` is the only loader. Core settings keep their old names (`C.LOOKBACK`, `C.METRICS`,
`C.ALERT_CAPACITY`, ...). Module settings: `module_settings("<file>", "<module>")["NAME"]`, module paths:
`module_paths("<layer>.<module>")["NAME"]`; in the code each still has its old constant name, e.g.
`MIN_SUPPORT = _cfg("research", "kg_impact")["MIN_SUPPORT"]`. YAML tags keep Python types exact (`!tuple`, `!set`,
`!frozenset`, `!regex`). Paths are `{BASE}/a/b` templates over `configs/paths.yaml` (`{HOME}` = project root or
`$ORION_HOME`). `artifacts/tuned_params.json` still overrides the model defaults unless `ORION_IGNORE_TUNED=1`.
BigQuery names (`configs/bigquery.yaml`) and the ServiceNow URL (`configs/servicenow.yaml`) are excluded from the
clean export (`scripts/export_clean_repo.py`); ServiceNow credentials stay in `.secrets/` (`config.snow_headers()`).

| file | holds |
|---|---|
| `paths.yaml` | every directory and file (core) + module-level paths |
| `protocol.yaml` | seed, window (lookback, gap, coverage), label cut-off, selection and locked weeks, D10 / D11 |
| `features.yaml` | the 15 metrics, statistics, extra tables, profile attributes, quantiles; feature/log module settings |
| `labels.yaml` | device-health classes; issue / resolution keyword rules, peripheral and not-device rules |
| `model.yaml` | predictor defaults, stable trees, text model, calibration, tier precision, KG defaults; model module settings |
| `serving.yaml` | alert budget, known-problem window and states, open-ticket states, disk-full threshold; serving modules |
| `fleet.yaml` | fleet counts (T10) |
| `data.yaml`, `selection.yaml`, `evaluation.yaml`, `explain.yaml`, `ticketside.yaml`, `monitoring.yaml`, `research.yaml`, `scripts.yaml` | module-level settings of that layer |
| `bigquery.yaml`, `servicenow.yaml` | pull settings (non-secret; never shared) |
| `privacy.yaml` | personal / identifier / free-text columns, never-share files, privacy-scan targets |
| `splits.yaml` | protocol switch (v5 / v4), folds, label cut-off, locked and fresh-PC tests, one-week-per-PC rule, add-on rule, PC key |
| `local.yaml` | local-only settings (the local user name); never shared, git-ignored |

## Running

| task | command (from the project root, inside `.venv`) |
|---|---|
| pipeline | `python run_pipeline.py [--refresh] [--from STEP]` |
| tuning | `python run_tuning.py [--only STUDY] [--no-apply]` |
| dashboard | `streamlit run app/dashboard/app.py` |
| API / API check | `python -m orion_ew.serving.api [--check]` |
| a product module | `python -m orion_ew.<layer>.<module>`, e.g. `python -m orion_ew.evaluation.frozen_eval` |
| a research module | `python -m research.rq1_log_anomaly.log_anomaly` |
| reports stage | `python scripts/regenerate_results.py`; full freeze `python scripts/freeze_results.py` (now also runs B6, B1, B8 and the API check) |

## Old module names

Saved models were pickled with the old module paths (`orion_ew.calibration`, `orion_ew.memory`, `orion_ew.fusion`).
`src/orion_ew/_legacy.py` maps each old flat name to the same module object at its new path, so they keep loading and
old imports keep working. Four old names are not aliased because a layer package now has that name:
`orion_ew.features` -> `orion_ew.features.features`, `orion_ew.labels` -> `orion_ew.labels.labels`,
`orion_ew.evaluation` -> `orion_ew.evaluation.evaluation`, `orion_ew.monitoring` -> `orion_ew.monitoring.monitoring`.

| old module | new module |
|---|---|
| `orion_ew.ablation` | `orion_ew.evaluation.ablation` |
| `orion_ew.acquire` | `orion_ew.data.acquire` |
| `orion_ew.anonymise` | `orion_ew.common.anonymise` |
| `orion_ew.api` | `orion_ew.serving.api` |
| `orion_ew.backtest` | `orion_ew.evaluation.backtest` |
| `orion_ew.baselines` | `orion_ew.evaluation.baselines` |
| `orion_ew.beyond_type` | `orion_ew.evaluation.beyond_type` |
| `orion_ew.calibration` | `orion_ew.models.calibration` |
| `orion_ew.config` | `orion_ew.common.config` |
| `orion_ew.duplicates` | `orion_ew.ticketside.duplicates` |
| `orion_ew.error_analysis` | `orion_ew.evaluation.error_analysis` |
| `orion_ew.estimators` | `orion_ew.models.estimators` |
| `orion_ew.feedback` | `orion_ew.serving.feedback` |
| `orion_ew.feedback_sim` | `orion_ew.evaluation.feedback_sim` |
| `orion_ew.fleet_new_weeks` | `orion_ew.evaluation.fleet_new_weeks` |
| `orion_ew.frozen_eval` | `orion_ew.evaluation.frozen_eval` |
| `orion_ew.fusion` | `orion_ew.ticketside.fusion` |
| `orion_ew.graph` | `orion_ew.explain.graph` |
| `orion_ew.importance` | `orion_ew.explain.importance` |
| `orion_ew.ingest` | `orion_ew.data.ingest` |
| `orion_ew.issue_type` | `orion_ew.models.issue_type` |
| `orion_ew.kg_eval` | `research.rq3_knowledge_graph.kg_eval` |
| `orion_ew.kg_examples` | `research.rq3_knowledge_graph.kg_examples` |
| `orion_ew.kg_impact` | `research.rq3_knowledge_graph.kg_impact` |
| `orion_ew.kg_stats` | `research.rq3_knowledge_graph.kg_stats` |
| `orion_ew.linkability` | `orion_ew.evaluation.linkability` |
| `orion_ew.log_anomaly` | `research.rq1_log_anomaly.log_anomaly` |
| `orion_ew.log_fusion` | `research.rq2_fusion.log_fusion` |
| `orion_ew.log_lstm_grid` | `research.rq1_log_anomaly.log_lstm_grid` |
| `orion_ew.logs` | `orion_ew.features.logs` |
| `orion_ew.memory` | `orion_ew.explain.memory` |
| `orion_ew.metric_anomaly` | `research.rq2_fusion.metric_anomaly` |
| `orion_ew.model` | `orion_ew.models.model` |
| `orion_ew.model_card` | `orion_ew.evaluation.model_card` |
| `orion_ew.outcomes` | `orion_ew.evaluation.outcomes` |
| `orion_ew.predict` | `orion_ew.serving.predict` |
| `orion_ew.reports` | `orion_ew.evaluation.reports` |
| `orion_ew.retrieval_eval` | `orion_ew.evaluation.retrieval_eval` |
| `orion_ew.root_cause_eval` | `orion_ew.evaluation.root_cause_eval` |
| `orion_ew.shapley` | `orion_ew.explain.shapley` |
| `orion_ew.text_eval` | `orion_ew.evaluation.text_eval` |
| `orion_ew.triage` | `orion_ew.ticketside.triage` |
| `orion_ew.tuning` | `orion_ew.selection` |
| `orion_ew.tuning.calibration` | `orion_ew.selection.calibration` |
| `orion_ew.tuning.common` | `orion_ew.selection.common` |
| `orion_ew.tuning.final` | `orion_ew.selection.final` |
| `orion_ew.tuning.fusion_study` | `orion_ew.selection.fusion_study` |
| `orion_ew.tuning.kg` | `orion_ew.selection.kg` |
| `orion_ew.tuning.onset` | `orion_ew.selection.onset` |
| `orion_ew.tuning.predictor` | `orion_ew.selection.predictor` |
| `orion_ew.tuning.profile` | `orion_ew.selection.profile` |
| `orion_ew.tuning.root_cause` | `orion_ew.selection.root_cause` |
| `orion_ew.tuning.significance` | `orion_ew.selection.significance` |
| `orion_ew.tuning.text` | `orion_ew.selection.text` |
| `orion_ew.tuning.windows` | `orion_ew.selection.windows` |
| `orion_ew.vectordb` | `orion_ew.ticketside.vectordb` |

## New files

| path | what |
|---|---|
| `run_pipeline.py` | thin wrapper -> `orion_ew.serving.pipeline.main` (same arguments) |
| `run_tuning.py` | thin wrapper -> `orion_ew.selection.runner.main` (same arguments) |
| `src/orion_ew/_legacy.py` | old flat module names -> new modules (saved models load; see 'Old module names') |
| `src/orion_ew/<layer>/__init__.py` | one per layer (11) + `research/<rq>/__init__.py` (3) |
| `research/__init__.py` | puts `src/` on the path so `python -m research...` works from the project root |
| `configs/*.yaml` | every setting (17 files; docs/CONFIG_CONSTANTS.md lists each constant) |
| `archive/acquire_bigquery.py` | `acquire.run()`, `acquire.estimate()` and their SQL |
| `archive/README.md` | what each archived file was |
| `models/v4/, reports/v4/` | frozen copies of the v4 model, settings, card and reports, with MANIFEST.md checksums |
| `requirements.txt, requirements.lock.txt` | exact versions; full lock of the rebuilt `.venv` |
| `docs/ARCHITECTURE.md, docs/CONFIG_CONSTANTS.md` | this file; the constants list |
| `runs/2026-10-14_restructure_check/` | proof that the restructure changed no result |

## Old -> new path of every file

| old path | new path | note |
|---|---|---|
| `dashboard/app.py` | `app/dashboard/app.py` |  |
| `dashboard/common.py` | `app/dashboard/common.py` |  |
| `dashboard/views/alerts.py` | `app/dashboard/views/alerts.py` |  |
| `dashboard/views/device.py` | `app/dashboard/views/device.py` |  |
| `dashboard/views/feedback_loop.py` | `app/dashboard/views/feedback_loop.py` |  |
| `dashboard/views/groups.py` | `app/dashboard/views/groups.py` |  |
| `dashboard/views/knowledge.py` | `app/dashboard/views/knowledge.py` |  |
| `dashboard/views/monitoring.py` | `app/dashboard/views/monitoring.py` |  |
| `dashboard/views/overview.py` | `app/dashboard/views/overview.py` |  |
| `dashboard/views/performance.py` | `app/dashboard/views/performance.py` |  |
| `dashboard/views/triage_queue.py` | `app/dashboard/views/triage_queue.py` |  |
| `dashboard/views/tuning.py` | `app/dashboard/views/tuning.py` |  |
| `experiments/algorithm_benchmark.py` | `archive/experiments/algorithm_benchmark.py` | archived (nothing calls it) |
| `experiments/build_temporal_dataset.py` | `archive/experiments/build_temporal_dataset.py` | archived (nothing calls it) |
| `experiments/build_temporal_features.py` | `archive/experiments/build_temporal_features.py` | archived (nothing calls it) |
| `experiments/control_sanity_check.py` | `archive/experiments/control_sanity_check.py` | archived (nothing calls it) |
| `experiments/d10_d11_study.py` | `scripts/d10_d11_study.py` |  |
| `experiments/fleet_scoring.py` | `archive/experiments/fleet_scoring.py` | archived (nothing calls it) |
| `experiments/fusion.py` | `archive/experiments/fusion.py` | archived (nothing calls it) |
| `experiments/hw_labels.py` | `archive/experiments/hw_labels.py` | archived (nothing calls it) |
| `experiments/label_cleaning_compare.py` | `archive/experiments/label_cleaning_compare.py` | archived (nothing calls it) |
| `experiments/lead_time_sweep.py` | `archive/experiments/lead_time_sweep.py` | archived (nothing calls it) |
| `experiments/overall_eda.py` | `archive/experiments/overall_eda.py` | archived (nothing calls it) |
| `experiments/predict_watchlist.py` | `archive/experiments/predict_watchlist.py` | archived (nothing calls it) |
| `experiments/predict_will_file.py` | `archive/experiments/predict_will_file.py` | archived (nothing calls it) |
| `experiments/predict_will_file_tuning.py` | `archive/experiments/predict_will_file_tuning.py` | archived (nothing calls it) |
| `experiments/profile_labels.py` | `archive/experiments/profile_labels.py` | archived (nothing calls it) |
| `experiments/pull_clean_controls.py` | `archive/experiments/pull_clean_controls.py` | archived (nothing calls it) |
| `experiments/pull_incident_events.py` | `archive/experiments/pull_incident_events.py` | archived (nothing calls it) |
| `experiments/pull_metric_data.py` | `archive/experiments/pull_metric_data.py` | archived (nothing calls it) |
| `experiments/pull_monthly_orion.py` | `archive/experiments/pull_monthly_orion.py` | archived (nothing calls it) |
| `experiments/pull_monthly_snow.py` | `archive/experiments/pull_monthly_snow.py` | archived (nothing calls it) |
| `experiments/pull_temporal_controls.py` | `archive/experiments/pull_temporal_controls.py` | archived (nothing calls it) |
| `experiments/retune_signals_monthly.py` | `archive/experiments/retune_signals_monthly.py` | archived (nothing calls it) |
| `experiments/search_strategy_comparison.py` | `archive/experiments/search_strategy_comparison.py` | archived (nothing calls it) |
| `experiments/signal_a_monthly_tuning.py` | `archive/experiments/signal_a_monthly_tuning.py` | archived (nothing calls it) |
| `experiments/signal_a_tuning.py` | `archive/experiments/signal_a_tuning.py` | archived (nothing calls it) |
| `experiments/signal_b_event_anomaly.py` | `archive/experiments/signal_b_event_anomaly.py` | archived (nothing calls it) |
| `experiments/signal_b_tuning.py` | `archive/experiments/signal_b_tuning.py` | archived (nothing calls it) |
| `experiments/signal_c_tuning.py` | `archive/experiments/signal_c_tuning.py` | archived (nothing calls it) |
| `experiments/time_validation.py` | `archive/experiments/time_validation.py` | archived (nothing calls it) |
| `experiments/tune_numeric.py` | `archive/experiments/tune_numeric.py` | archived (nothing calls it) |
| `orion_config.py` | `archive/orion_config.py` | values -> `configs/bigquery.yaml`; file archived |
| `orion_ew/__init__.py` | `src/orion_ew/__init__.py` |  |
| `orion_ew/ablation.py` | `src/orion_ew/evaluation/ablation.py` |  |
| `orion_ew/acquire.py` | `src/orion_ew/data/acquire.py` | only `incident_identity()`, `control_hosts()`; `run()`, `estimate()` + SQL -> `archive/acquire_bigquery.py` |
| `orion_ew/anonymise.py` | `src/orion_ew/common/anonymise.py` |  |
| `orion_ew/api.py` | `src/orion_ew/serving/api.py` |  |
| `orion_ew/backtest.py` | `src/orion_ew/evaluation/backtest.py` |  |
| `orion_ew/baselines.py` | `src/orion_ew/evaluation/baselines.py` |  |
| `orion_ew/beyond_type.py` | `src/orion_ew/evaluation/beyond_type.py` |  |
| `orion_ew/calibration.py` | `src/orion_ew/models/calibration.py` |  |
| `orion_ew/config.py` | `src/orion_ew/common/config.py` | now the one loader of `configs/*.yaml`; same constant names |
| `orion_ew/duplicates.py` | `src/orion_ew/ticketside/duplicates.py` |  |
| `orion_ew/error_analysis.py` | `src/orion_ew/evaluation/error_analysis.py` |  |
| `orion_ew/estimators.py` | `src/orion_ew/models/estimators.py` |  |
| `orion_ew/evaluation.py` | `src/orion_ew/evaluation/evaluation.py` |  |
| `orion_ew/features.py` | `src/orion_ew/features/features.py` |  |
| `orion_ew/feedback.py` | `src/orion_ew/serving/feedback.py` |  |
| `orion_ew/feedback_sim.py` | `src/orion_ew/evaluation/feedback_sim.py` |  |
| `orion_ew/fleet_new_weeks.py` | `src/orion_ew/evaluation/fleet_new_weeks.py` |  |
| `orion_ew/frozen_eval.py` | `src/orion_ew/evaluation/frozen_eval.py` |  |
| `orion_ew/fusion.py` | `src/orion_ew/ticketside/fusion.py` |  |
| `orion_ew/graph.py` | `src/orion_ew/explain/graph.py` |  |
| `orion_ew/importance.py` | `src/orion_ew/explain/importance.py` |  |
| `orion_ew/ingest.py` | `src/orion_ew/data/ingest.py` |  |
| `orion_ew/issue_type.py` | `src/orion_ew/models/issue_type.py` |  |
| `orion_ew/kg_eval.py` | `research/rq3_knowledge_graph/kg_eval.py` |  |
| `orion_ew/kg_examples.py` | `research/rq3_knowledge_graph/kg_examples.py` |  |
| `orion_ew/kg_impact.py` | `research/rq3_knowledge_graph/kg_impact.py` |  |
| `orion_ew/kg_stats.py` | `research/rq3_knowledge_graph/kg_stats.py` |  |
| `orion_ew/labels.py` | `src/orion_ew/labels/labels.py` |  |
| `orion_ew/linkability.py` | `src/orion_ew/evaluation/linkability.py` |  |
| `orion_ew/log_anomaly.py` | `research/rq1_log_anomaly/log_anomaly.py` |  |
| `orion_ew/log_fusion.py` | `research/rq2_fusion/log_fusion.py` |  |
| `orion_ew/log_lstm_grid.py` | `research/rq1_log_anomaly/log_lstm_grid.py` |  |
| `orion_ew/logs.py` | `src/orion_ew/features/logs.py` |  |
| `orion_ew/memory.py` | `src/orion_ew/explain/memory.py` |  |
| `orion_ew/metric_anomaly.py` | `research/rq2_fusion/metric_anomaly.py` |  |
| `orion_ew/model.py` | `src/orion_ew/models/model.py` |  |
| `orion_ew/model_card.py` | `src/orion_ew/evaluation/model_card.py` |  |
| `orion_ew/monitoring.py` | `src/orion_ew/monitoring/monitoring.py` |  |
| `orion_ew/outcomes.py` | `src/orion_ew/evaluation/outcomes.py` |  |
| `orion_ew/predict.py` | `src/orion_ew/serving/predict.py` |  |
| `orion_ew/reports.py` | `src/orion_ew/evaluation/reports.py` |  |
| `orion_ew/retrieval_eval.py` | `src/orion_ew/evaluation/retrieval_eval.py` |  |
| `orion_ew/root_cause_eval.py` | `src/orion_ew/evaluation/root_cause_eval.py` |  |
| `orion_ew/shapley.py` | `src/orion_ew/explain/shapley.py` |  |
| `orion_ew/text_eval.py` | `src/orion_ew/evaluation/text_eval.py` |  |
| `orion_ew/triage.py` | `src/orion_ew/ticketside/triage.py` |  |
| `orion_ew/tuning/__init__.py` | `src/orion_ew/selection/__init__.py` |  |
| `orion_ew/tuning/calibration.py` | `src/orion_ew/selection/calibration.py` |  |
| `orion_ew/tuning/common.py` | `src/orion_ew/selection/common.py` |  |
| `orion_ew/tuning/final.py` | `src/orion_ew/selection/final.py` |  |
| `orion_ew/tuning/fusion_study.py` | `src/orion_ew/selection/fusion_study.py` |  |
| `orion_ew/tuning/kg.py` | `src/orion_ew/selection/kg.py` |  |
| `orion_ew/tuning/onset.py` | `src/orion_ew/selection/onset.py` |  |
| `orion_ew/tuning/predictor.py` | `src/orion_ew/selection/predictor.py` |  |
| `orion_ew/tuning/profile.py` | `src/orion_ew/selection/profile.py` |  |
| `orion_ew/tuning/root_cause.py` | `src/orion_ew/selection/root_cause.py` |  |
| `orion_ew/tuning/significance.py` | `src/orion_ew/selection/significance.py` |  |
| `orion_ew/tuning/text.py` | `src/orion_ew/selection/text.py` |  |
| `orion_ew/tuning/windows.py` | `src/orion_ew/selection/windows.py` |  |
| `orion_ew/vectordb.py` | `src/orion_ew/ticketside/vectordb.py` |  |
| `pipeline/orion_correlated_export.py` | `archive/pipeline/orion_correlated_export.py` | archived (nothing calls it) |
| `pipeline/orion_eda_online.py` | `archive/pipeline/orion_eda_online.py` | archived (nothing calls it) |
| `pipeline/orion_full_match.py` | `archive/pipeline/orion_full_match.py` | archived (nothing calls it) |
| `pipeline/orion_matched_eda.py` | `archive/pipeline/orion_matched_eda.py` | archived (nothing calls it) |
| `pipeline/orion_resolution_eda.py` | `archive/pipeline/orion_resolution_eda.py` | archived (nothing calls it) |
| `pipeline/orion_resolution_match.py` | `archive/pipeline/orion_resolution_match.py` | archived (nothing calls it) |
| `pipeline/snow_eda.py` | `archive/pipeline/snow_eda.py` | archived (nothing calls it) |
| `pipeline/snow_orion_bulk_analysis.py` | `archive/pipeline/snow_orion_bulk_analysis.py` | ServiceNow API settings -> `configs/servicenow.yaml`; file archived |
| `pipeline/snow_orion_deep_report.py` | `archive/pipeline/snow_orion_deep_report.py` | archived (nothing calls it) |
| `run_pipeline.py` | `src/orion_ew/serving/pipeline.py` | logic moved; `run_pipeline.py` is now a thin wrapper calling it |
| `run_tuning.py` | `src/orion_ew/selection/runner.py` | logic moved; `run_tuning.py` is now a thin wrapper calling it |
| `scripts/build_review_pack.py` | `scripts/build_review_pack.py` | stays; imports updated |
| `scripts/build_selection_register.py` | `scripts/build_selection_register.py` | stays; imports updated |
| `scripts/draw_gold_sample.py` | `scripts/draw_gold_sample.py` | stays; imports updated |
| `scripts/export_clean_repo.py` | `scripts/export_clean_repo.py` | stays; imports updated |
| `scripts/freeze_model.py` | `scripts/freeze_model.py` | stays; imports updated |
| `scripts/freeze_results.py` | `scripts/freeze_results.py` | stays; imports updated |
| `scripts/make_demo_data.py` | `scripts/make_demo_data.py` | stays; imports updated |
| `scripts/make_rating_sheet.py` | `scripts/make_rating_sheet.py` | stays; imports updated |
| `scripts/misrouted_review.py` | `scripts/misrouted_review.py` | stays; imports updated |
| `scripts/pull_fresh_controls.py` | `scripts/pull_fresh_controls.py` | stays; imports updated |
| `scripts/pull_option_a.py` | `scripts/pull_option_a.py` | stays; imports updated |
| `scripts/pull_snow_weeks.py` | `scripts/pull_snow_weeks.py` | stays; imports updated |
| `scripts/regenerate_results.py` | `scripts/regenerate_results.py` | stays; imports updated |
| `scripts/run_audits.py` | `scripts/run_audits.py` | stays; imports updated |
| `scripts/sample_for_labelling.py` | `scripts/sample_for_labelling.py` | stays; imports updated |
| `scripts/score_gold.py` | `scripts/score_gold.py` | stays; imports updated |
| `scripts/sensitivity_fixed_settings.py` | `scripts/sensitivity_fixed_settings.py` | stays; imports updated |
| `tickets-subgraph/` | `archive/tickets-subgraph/` | unrelated Node app (another team); moved whole |
