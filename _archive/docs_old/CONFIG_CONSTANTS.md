# Constants moved into configs/

*Generated 2026-10-14 by the layer restructure. Every setting and hard-coded threshold that was a module-level
constant now lives in `configs/*.yaml` and is read through the one loader `src/orion_ew/common/config.py`
(`C.<NAME>` for the core settings, `module_settings(file, module)[NAME]` / `module_paths(layer.module)[NAME]`
for module settings; the code keeps the same constant names). Old line numbers refer to the files before the
restructure (old paths: docs/ARCHITECTURE.md). Every value was checked to load back identical, type included
(613 module attributes compared, tuned overrides on and off: 0 differences).*

**Totals:** 79 core settings from `orion_ew/config.py`, 7 from `orion_config.py`, 9 ServiceNow settings, 324 module-level constants from 72 files = **419**.

**Not moved (still in code):** values computed from other settings (e.g. `FEATURE_COLS`, `TIER_ORDER`, the
tuned overrides), numbers written inline inside function bodies (e.g. a model's `n_estimators=400` in a research
builder), dashboard presentation constants (colours, CSS, navigation in `app/dashboard/`), report prose and
table layouts in `scripts/`, and the constants of the two standalone scripts that do not import the package
(`scripts/make_demo_data.py` synthetic-data generator, `scripts/export_clean_repo.py` file filters).

> **14 Oct, data store:** `paths.yaml` gained `DATA_LAYOUT` and the store paths (`RAW`, `DAILY`, `TICKETS_STORE`, `INCOMING`, `DATA_MANIFEST`); the module paths `data.acquire.OUT` and `scripts.pull_option_a / pull_fresh_controls / pull_snow_weeks` (old pull folders) were removed - those files now resolve through `src/orion_ew/data/store.py`.

## Core settings (old `orion_ew/config.py`)

| old file:line | constant | new file | key |
|---|---|---|---|
| `orion_ew/config.py:15` | `DATA` | `configs/paths.yaml` | `core.DATA` |
| `orion_ew/config.py:16` | `MONTHLY` | `configs/paths.yaml` | `core.MONTHLY` |
| `orion_ew/config.py:17` | `ARTIFACTS` | `configs/paths.yaml` | `core.ARTIFACTS` |
| `orion_ew/config.py:18` | `OUTPUTS` | `configs/paths.yaml` | `core.OUTPUTS` |
| `orion_ew/config.py:20` | `TELEMETRY` | `configs/paths.yaml` | `core.TELEMETRY` |
| `orion_ew/config.py:21` | `TELEMETRY_EXTRA` | `configs/paths.yaml` | `core.TELEMETRY_EXTRA` |
| `orion_ew/config.py:22` | `DEVICES` | `configs/paths.yaml` | `core.DEVICES` |
| `orion_ew/config.py:23` | `PROFILE_HISTORY` | `configs/paths.yaml` | `core.PROFILE_HISTORY` |
| `orion_ew/config.py:25` | `FRESH_PULL` | `configs/paths.yaml` | `core.FRESH_PULL` |
| `orion_ew/config.py:26` | `FRESH` | `configs/paths.yaml` | `core.FRESH` |
| `orion_ew/config.py:27` | `FRESH_TELEMETRY` | `configs/paths.yaml` | `core.FRESH_TELEMETRY` |
| `orion_ew/config.py:28` | `FRESH_DEVICES` | `configs/paths.yaml` | `core.FRESH_DEVICES` |
| `orion_ew/config.py:29` | `FRESH_PROFILE_HISTORY` | `configs/paths.yaml` | `core.FRESH_PROFILE_HISTORY` |
| `orion_ew/config.py:30` | `FLEET_COUNT_NEW_WEEKS` | `configs/paths.yaml` | `core.FLEET_COUNT_NEW_WEEKS` |
| `orion_ew/config.py:31` | `INCIDENTS` | `configs/paths.yaml` | `core.INCIDENTS` |
| `orion_ew/config.py:32` | `TRAINING_SET` | `configs/paths.yaml` | `core.TRAINING_SET` |
| `orion_ew/config.py:33` | `MODEL` | `configs/paths.yaml` | `core.MODEL` |
| `orion_ew/config.py:34` | `MODEL_CARD` | `configs/paths.yaml` | `core.MODEL_CARD` |
| `orion_ew/config.py:35` | `TEXT_MODEL` | `configs/paths.yaml` | `core.TEXT_MODEL` |
| `orion_ew/config.py:36` | `GRAPH` | `configs/paths.yaml` | `core.GRAPH` |
| `orion_ew/config.py:37` | `PATTERNS` | `configs/paths.yaml` | `core.PATTERNS` |
| `orion_ew/config.py:38` | `KG_CASES` | `configs/paths.yaml` | `core.KG_CASES` |
| `orion_ew/config.py:39` | `KG_EDGES` | `configs/paths.yaml` | `core.KG_EDGES` |
| `orion_ew/config.py:40` | `MIN_PATTERN_SUPPORT` | `configs/model.yaml` | `core.MIN_PATTERN_SUPPORT` |
| `orion_ew/config.py:41` | `ALERTS` | `configs/paths.yaml` | `core.ALERTS` |
| `orion_ew/config.py:42` | `SHAP_ALERTS` | `configs/paths.yaml` | `core.SHAP_ALERTS` |
| `orion_ew/config.py:43` | `KG_REPLICATION` | `configs/paths.yaml` | `core.KG_REPLICATION` |
| `orion_ew/config.py:44` | `TRIAGE` | `configs/paths.yaml` | `core.TRIAGE` |
| `orion_ew/config.py:45` | `FEEDBACK` | `configs/paths.yaml` | `core.FEEDBACK` |
| `orion_ew/config.py:46` | `RUN_LOG` | `configs/paths.yaml` | `core.RUN_LOG` |
| `orion_ew/config.py:47` | `POPULATION` | `configs/paths.yaml` | `core.POPULATION` |
| `orion_ew/config.py:48` | `TUNED` | `configs/paths.yaml` | `core.TUNED` |
| `orion_ew/config.py:49` | `FUSION` | `configs/paths.yaml` | `core.FUSION` |
| `orion_ew/config.py:50` | `MEMORY` | `configs/paths.yaml` | `core.MEMORY` |
| `orion_ew/config.py:51` | `MEMORY_CASES` | `configs/paths.yaml` | `core.MEMORY_CASES` |
| `orion_ew/config.py:52` | `TUNING_OUT` | `configs/paths.yaml` | `core.TUNING_OUT` |
| `orion_ew/config.py:53` | `EVAL` | `configs/paths.yaml` | `core.EVAL` |
| `orion_ew/config.py:54` | `THESIS_OUT` | `configs/paths.yaml` | `core.THESIS_OUT` |
| `orion_ew/config.py:56` | `RANDOM_STATE` | `configs/protocol.yaml` | `RANDOM_STATE` |
| `orion_ew/config.py:57` | `LOOKBACK` | `configs/protocol.yaml` | `LOOKBACK` |
| `orion_ew/config.py:58` | `GAP` | `configs/protocol.yaml` | `GAP` |
| `orion_ew/config.py:59` | `LEAD_TIME_GAPS` | `configs/protocol.yaml` | `LEAD_TIME_GAPS` |
| `orion_ew/config.py:60` | `LEAD_TIME_WIDTH` | `configs/protocol.yaml` | `LEAD_TIME_WIDTH` |
| `orion_ew/config.py:61` | `RECENT_TICKET_DAYS` | `configs/serving.yaml` | `core.RECENT_TICKET_DAYS` |
| `orion_ew/config.py:64` | `LABEL_END` | `configs/protocol.yaml` | `LABEL_END` |
| `orion_ew/config.py:66` | `SELECTION_WEEKS` | `configs/protocol.yaml` | `SELECTION_WEEKS` |
| `orion_ew/config.py:67` | `SELECTION_END` | `configs/protocol.yaml` | `SELECTION_END` |
| `orion_ew/config.py:68` | `LOCKED_WEEK` | `configs/protocol.yaml` | `LOCKED_WEEK` |
| `orion_ew/config.py:71` | `EXCLUDE_VIRTUAL` | `configs/protocol.yaml` | `EXCLUDE_VIRTUAL` |
| `orion_ew/config.py:75` | `OTHER_TICKETS_AS_NEGATIVES` | `configs/protocol.yaml` | `OTHER_TICKETS_AS_NEGATIVES` |
| `orion_ew/config.py:76` | `MIN_COVERAGE` | `configs/protocol.yaml` | `MIN_COVERAGE` |
| `orion_ew/config.py:77` | `ACTIVE_STATES` | `configs/serving.yaml` | `core.ACTIVE_STATES` |
| `orion_ew/config.py:79` | `METRICS` | `configs/features.yaml` | `core.METRICS` |
| `orion_ew/config.py:85` | `BAD_LOW` | `configs/features.yaml` | `core.BAD_LOW` |
| `orion_ew/config.py:87` | `METRIC_LABELS` | `configs/features.yaml` | `core.METRIC_LABELS` |
| `orion_ew/config.py:107` | `EXTRA_GROUPS` | `configs/features.yaml` | `core.EXTRA_GROUPS` |
| `orion_ew/config.py:120` | `EXTRA_BAD_LOW` | `configs/features.yaml` | `core.EXTRA_BAD_LOW` |
| `orion_ew/config.py:122` | `STATS` | `configs/features.yaml` | `core.STATS` |
| `orion_ew/config.py:123` | `LEVEL_STATS` | `configs/features.yaml` | `core.LEVEL_STATS` |
| `orion_ew/config.py:124` | `TREND_STATS` | `configs/features.yaml` | `core.TREND_STATS` |
| `orion_ew/config.py:130` | `TIER_PRECISION` | `configs/model.yaml` | `core.TIER_PRECISION` |
| `orion_ew/config.py:134` | `ALERT_CAPACITY` | `configs/serving.yaml` | `core.ALERT_CAPACITY` |
| `orion_ew/config.py:137` | `KNOWN_PROBLEM` | `configs/serving.yaml` | `core.KNOWN_PROBLEM` |
| `orion_ew/config.py:138` | `KNOWN_STATES` | `configs/serving.yaml` | `core.KNOWN_STATES` |
| `orion_ew/config.py:141` | `DISK_FULL_PCT` | `configs/serving.yaml` | `core.DISK_FULL_PCT` |
| `orion_ew/config.py:145` | `N_CONTROLS` | `configs/fleet.yaml` | `N_CONTROLS` |
| `orion_ew/config.py:146` | `FLEET_ORION_DEVICES` | `configs/fleet.yaml` | `FLEET_ORION_DEVICES` |
| `orion_ew/config.py:147` | `FLEET_TICKET_DEVICES` | `configs/fleet.yaml` | `FLEET_TICKET_DEVICES` |
| `orion_ew/config.py:152` | `HW_ISSUE_TYPES` | `configs/labels.yaml` | `core.HW_ISSUE_TYPES` |
| `orion_ew/config.py:155` | `QUANTILES` | `configs/features.yaml` | `core.QUANTILES` |
| `orion_ew/config.py:156` | `SYMPTOM_PCT` | `configs/model.yaml` | `core.SYMPTOM_PCT` |
| `orion_ew/config.py:157` | `KG_METHOD` | `configs/model.yaml` | `core.KG_METHOD` |
| `orion_ew/config.py:158` | `PATTERN_SCORING` | `configs/model.yaml` | `core.PATTERN_SCORING` |
| `orion_ew/config.py:159` | `KG_K` | `configs/model.yaml` | `core.KG_K` |
| `orion_ew/config.py:160` | `PREDICTOR` | `configs/model.yaml` | `core.PREDICTOR` |
| `orion_ew/config.py:163` | `TEXT_MODEL_CFG` | `configs/model.yaml` | `core.TEXT_MODEL_CFG` |
| `orion_ew/config.py:166` | `CALIBRATION` | `configs/model.yaml` | `core.CALIBRATION` |
| `orion_ew/config.py:185` | `STABLE_TREES` | `configs/model.yaml` | `core.STABLE_TREES` |
| `orion_ew/config.py:206` | `PROFILE_ATTRS` | `configs/features.yaml` | `core.PROFILE_ATTRS` |

## BigQuery and ServiceNow

| old file:line | constant | new file | key |
|---|---|---|---|
| `orion_config.py:3` | `QUERY_PROJECT` | `configs/bigquery.yaml` | `QUERY_PROJECT` |
| `orion_config.py:4` | `SOURCE_DATASET` | `configs/bigquery.yaml` | `SOURCE_DATASET` |
| `orion_config.py:6` | `START_DATE` | `configs/bigquery.yaml` | `START_DATE` |
| `orion_config.py:7` | `END_DATE_EXCLUSIVE` | `configs/bigquery.yaml` | `END_DATE_EXCLUSIVE` |
| `orion_config.py:8` | `DEFAULT_BATCH_DAYS` | `configs/bigquery.yaml` | `DEFAULT_BATCH_DAYS` |
| `orion_config.py:9` | `DEFAULT_OUTPUT_DIR` | `configs/bigquery.yaml` | `DEFAULT_OUTPUT_DIR` |
| `orion_config.py:11` | `TABLES` | `configs/bigquery.yaml` | `TABLES` |
| `pipeline/snow_orion_bulk_analysis.py:37` | `SNOW_LIST_URL` | `configs/servicenow.yaml` | `LIST_URL` |
| `pipeline/snow_orion_bulk_analysis.py:51` | `PAGE_SIZE` | `configs/servicenow.yaml` | `PAGE_SIZE` |
| `pipeline/snow_orion_bulk_analysis.py:40` | `_SECRET (path of the headers file)` | `configs/servicenow.yaml` | `HEADERS_SECRET_FILE` |
| `pipeline/snow_orion_bulk_analysis.py:41` | `ORION_SNOW_HEADERS (env var name)` | `configs/servicenow.yaml` | `HEADERS_ENV` |
| `scripts/pull_snow_weeks.py:38` | `"Last 60 days" (inline)` | `configs/servicenow.yaml` | `DATE_FILTER` |
| `scripts/pull_snow_weeks.py:40` | `range(5) retries (inline)` | `configs/servicenow.yaml` | `RETRIES` |
| `scripts/pull_snow_weeks.py:42` | `timeout=120 (inline)` | `configs/servicenow.yaml` | `TIMEOUT_SECONDS` |
| `scripts/pull_snow_weeks.py:42` | `verify=False (inline)` | `configs/servicenow.yaml` | `VERIFY_TLS` |
| `scripts/pull_snow_weeks.py:59` | `25_000 progress step (inline)` | `configs/servicenow.yaml` | `PROGRESS_EVERY` |

## Module-level constants

| old file:line | constant | kind | new file | key |
|---|---|---|---|---|
| `experiments/d10_d11_study.py:29` | `SETTINGS` | literal | `configs/scripts.yaml` | `modules.d10_d11_study.SETTINGS` |
| `experiments/d10_d11_study.py:31` | `OUT` | path | `configs/paths.yaml` | `modules.scripts.d10_d11_study.OUT` |
| `orion_ew/ablation.py:17` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.ablation.RESULTS` |
| `orion_ew/ablation.py:18` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.ablation.N_BOOT` |
| `orion_ew/ablation.py:19` | `FAMILIES` | literal | `configs/evaluation.yaml` | `modules.ablation.FAMILIES` |
| `orion_ew/acquire.py:17` | `OUT` | path | `configs/paths.yaml` | `modules.data.acquire.OUT` |
| `orion_ew/anonymise.py:13` | `SALT_FILE` | path | `configs/paths.yaml` | `modules.common.anonymise.SALT_FILE` |
| `orion_ew/api.py:30` | `DATE` | regex | `configs/serving.yaml` | `modules.api.DATE` |
| `orion_ew/api.py:31` | `KEY` | regex | `configs/serving.yaml` | `modules.api.KEY` |
| `orion_ew/api.py:32` | `NUMBER` | regex | `configs/serving.yaml` | `modules.api.NUMBER` |
| `orion_ew/api.py:33` | `TIERS` | literal | `configs/serving.yaml` | `modules.api.TIERS` |
| `orion_ew/api.py:34` | `ALERT_COLS` | literal | `configs/serving.yaml` | `modules.api.ALERT_COLS` |
| `orion_ew/backtest.py:28` | `HORIZONS` | literal | `configs/evaluation.yaml` | `modules.backtest.HORIZONS` |
| `orion_ew/backtest.py:29` | `MIN_TRAIN_POS` | literal | `configs/evaluation.yaml` | `modules.backtest.MIN_TRAIN_POS` |
| `orion_ew/backtest.py:30` | `KS` | literal | `configs/evaluation.yaml` | `modules.backtest.KS` |
| `orion_ew/backtest.py:31` | `CAPACITY` | literal | `configs/evaluation.yaml` | `modules.backtest.CAPACITY` |
| `orion_ew/backtest.py:32` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.backtest.N_BOOT` |
| `orion_ew/backtest.py:33` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.backtest.RESULTS` |
| `orion_ew/backtest.py:36` | `BASELINES` | literal | `configs/evaluation.yaml` | `modules.backtest.BASELINES` |
| `orion_ew/baselines.py:13` | `RULES` | literal | `configs/evaluation.yaml` | `modules.baselines.RULES` |
| `orion_ew/baselines.py:15` | `SMOOTH` | literal | `configs/evaluation.yaml` | `modules.baselines.SMOOTH` |
| `orion_ew/beyond_type.py:22` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.beyond_type.RESULTS` |
| `orion_ew/beyond_type.py:23` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.beyond_type.N_BOOT` |
| `orion_ew/beyond_type.py:27` | `HW` | literal | `configs/evaluation.yaml` | `modules.beyond_type.HW` |
| `orion_ew/calibration.py:18` | `EPS` | literal | `configs/model.yaml` | `modules.calibration.EPS` |
| `orion_ew/calibration.py:19` | `INNER_FOLDS` | literal | `configs/model.yaml` | `modules.calibration.INNER_FOLDS` |
| `orion_ew/calibration.py:108` | `SIMPLICITY` | literal | `configs/model.yaml` | `modules.calibration.SIMPLICITY` |
| `orion_ew/calibration.py:193` | `CUTOFF_METHODS` | literal | `configs/model.yaml` | `modules.calibration.CUTOFF_METHODS` |
| `orion_ew/duplicates.py:26` | `RESULTS` | path | `configs/paths.yaml` | `modules.ticketside.duplicates.RESULTS` |
| `orion_ew/duplicates.py:27` | `CHOICE` | path | `configs/paths.yaml` | `modules.ticketside.duplicates.CHOICE` |
| `orion_ew/duplicates.py:28` | `THRESHOLDS` | literal | `configs/ticketside.yaml` | `modules.duplicates.THRESHOLDS` |
| `orion_ew/duplicates.py:29` | `TEMPLATE_N` | literal | `configs/ticketside.yaml` | `modules.duplicates.TEMPLATE_N` |
| `orion_ew/duplicates.py:30` | `DEFAULT_T` | literal | `configs/ticketside.yaml` | `modules.duplicates.DEFAULT_T` |
| `orion_ew/duplicates.py:31` | `N_BOOT` | literal | `configs/ticketside.yaml` | `modules.duplicates.N_BOOT` |
| `orion_ew/error_analysis.py:21` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.error_analysis.RESULTS` |
| `orion_ew/error_analysis.py:22` | `SHEET` | path | `configs/paths.yaml` | `modules.evaluation.error_analysis.SHEET` |
| `orion_ew/error_analysis.py:23` | `N_FP` | literal | `configs/evaluation.yaml` | `modules.error_analysis.N_FP` |
| `orion_ew/error_analysis.py:23` | `N_FN` | literal | `configs/evaluation.yaml` | `modules.error_analysis.N_FN` |
| `orion_ew/error_analysis.py:23` | `N_TP` | literal | `configs/evaluation.yaml` | `modules.error_analysis.N_TP` |
| `orion_ew/error_analysis.py:23` | `N_TN` | literal | `configs/evaluation.yaml` | `modules.error_analysis.N_TN` |
| `orion_ew/error_analysis.py:24` | `READINGS` | literal | `configs/evaluation.yaml` | `modules.error_analysis.READINGS` |
| `orion_ew/estimators.py:25` | `RS` | path | `configs/paths.yaml` | `modules.models.estimators.RS` |
| `orion_ew/estimators.py:26` | `CS` | literal | `configs/model.yaml` | `modules.estimators.CS` |
| `orion_ew/estimators.py:67` | `MISSING_FAMILIES` | literal | `configs/model.yaml` | `modules.estimators.MISSING_FAMILIES` |
| `orion_ew/estimators.py:86` | `OPTIONAL_FAMILIES` | literal | `configs/model.yaml` | `modules.estimators.OPTIONAL_FAMILIES` |
| `orion_ew/estimators.py:88` | `TFIDF_GRID` | literal | `configs/model.yaml` | `modules.estimators.TFIDF_GRID` |
| `orion_ew/estimators.py:106` | `HYPERPARAM_DOCS` | literal | `configs/model.yaml` | `modules.estimators.HYPERPARAM_DOCS` |
| `orion_ew/evaluation.py:67` | `DEFAULT_KS` | literal | `configs/evaluation.yaml` | `modules.evaluation.DEFAULT_KS` |
| `orion_ew/evaluation.py:68` | `DEFAULT_TIERS` | literal | `configs/evaluation.yaml` | `modules.evaluation.DEFAULT_TIERS` |
| `orion_ew/features.py:132` | `ONSET_DAYS` | literal | `configs/features.yaml` | `modules.features.ONSET_DAYS` |
| `orion_ew/feedback.py:18` | `VERDICTS` | literal | `configs/serving.yaml` | `modules.feedback.VERDICTS` |
| `orion_ew/feedback.py:19` | `LEARNABLE` | literal | `configs/serving.yaml` | `modules.feedback.LEARNABLE` |
| `orion_ew/feedback.py:20` | `TRAINED` | literal | `configs/serving.yaml` | `modules.feedback.TRAINED` |
| `orion_ew/feedback_sim.py:24` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.feedback_sim.RESULTS` |
| `orion_ew/feedback_sim.py:26` | `REVIEWED` | literal | `configs/evaluation.yaml` | `modules.feedback_sim.REVIEWED` |
| `orion_ew/feedback_sim.py:27` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.feedback_sim.N_BOOT` |
| `orion_ew/feedback_sim.py:28` | `N_SHUFFLE` | literal | `configs/evaluation.yaml` | `modules.feedback_sim.N_SHUFFLE` |
| `orion_ew/feedback_sim.py:29` | `CAP` | literal | `configs/evaluation.yaml` | `modules.feedback_sim.CAP` |
| `orion_ew/fleet_new_weeks.py:19` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.fleet_new_weeks.RESULTS` |
| `orion_ew/fleet_new_weeks.py:20` | `PRED` | path | `configs/paths.yaml` | `modules.evaluation.fleet_new_weeks.PRED` |
| `orion_ew/fleet_new_weeks.py:21` | `N_DAYS` | literal | `configs/evaluation.yaml` | `modules.fleet_new_weeks.N_DAYS` |
| `orion_ew/fleet_new_weeks.py:23` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.fleet_new_weeks.N_BOOT` |
| `orion_ew/frozen_eval.py:29` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.frozen_eval.RESULTS` |
| `orion_ew/frozen_eval.py:30` | `FROZEN` | path | `configs/paths.yaml` | `modules.evaluation.frozen_eval.FROZEN` |
| `orion_ew/frozen_eval.py:35` | `PERIOD` | literal | `configs/evaluation.yaml` | `modules.frozen_eval.PERIOD` |
| `orion_ew/frozen_eval.py:36` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.frozen_eval.N_BOOT` |
| `orion_ew/frozen_eval.py:37` | `GROUPS` | literal | `configs/evaluation.yaml` | `modules.frozen_eval.GROUPS` |
| `orion_ew/frozen_eval.py:39` | `FRESH_PRED` | path | `configs/paths.yaml` | `modules.evaluation.frozen_eval.FRESH_PRED` |
| `orion_ew/frozen_eval.py:40` | `FRESH_INFO` | path | `configs/paths.yaml` | `modules.evaluation.frozen_eval.FRESH_INFO` |
| `orion_ew/frozen_eval.py:156` | `CONTRASTS` | literal | `configs/evaluation.yaml` | `modules.frozen_eval.CONTRASTS` |
| `orion_ew/frozen_eval.py:157` | `FRESH_CONTRASTS` | literal | `configs/evaluation.yaml` | `modules.frozen_eval.FRESH_CONTRASTS` |
| `orion_ew/fusion.py:14` | `EPS` | literal | `configs/ticketside.yaml` | `modules.fusion.EPS` |
| `orion_ew/graph.py:24` | `UNKNOWN` | literal | `configs/explain.yaml` | `modules.graph.UNKNOWN` |
| `orion_ew/importance.py:21` | `N_REPEATS` | literal | `configs/explain.yaml` | `modules.importance.N_REPEATS` |
| `orion_ew/importance.py:22` | `TOP` | literal | `configs/explain.yaml` | `modules.importance.TOP` |
| `orion_ew/importance.py:23` | `RESULTS` | path | `configs/paths.yaml` | `modules.explain.importance.RESULTS` |
| `orion_ew/ingest.py:24` | `PERF_FIELDS` | literal | `configs/data.yaml` | `modules.ingest.PERF_FIELDS` |
| `orion_ew/ingest.py:27` | `DETAIL_FIELDS` | literal | `configs/data.yaml` | `modules.ingest.DETAIL_FIELDS` |
| `orion_ew/ingest.py:29` | `EVENT_CATS` | literal | `configs/data.yaml` | `modules.ingest.EVENT_CATS` |
| `orion_ew/ingest.py:31` | `COUNT_METRICS` | literal | `configs/data.yaml` | `modules.ingest.COUNT_METRICS` |
| `orion_ew/ingest.py:33` | `DEVICE_ATTRS` | literal | `configs/data.yaml` | `modules.ingest.DEVICE_ATTRS` |
| `orion_ew/ingest.py:35` | `INCIDENT_FIELDS` | literal | `configs/data.yaml` | `modules.ingest.INCIDENT_FIELDS` |
| `orion_ew/ingest.py:38` | `JUNK_SERIALS` | literal | `configs/data.yaml` | `modules.ingest.JUNK_SERIALS` |
| `orion_ew/ingest.py:41` | `_NUM` | regex | `configs/data.yaml` | `modules.ingest._NUM` |
| `orion_ew/ingest.py:42` | `_RANGE` | regex | `configs/data.yaml` | `modules.ingest._RANGE` |
| `orion_ew/ingest.py:43` | `_MISSING` | literal | `configs/data.yaml` | `modules.ingest._MISSING` |
| `orion_ew/ingest.py:252` | `CATEGORY_KEYS` | literal | `configs/data.yaml` | `modules.ingest.CATEGORY_KEYS` |
| `orion_ew/ingest.py:256` | `HEALTH` | literal | `configs/data.yaml` | `modules.ingest.HEALTH` |
| `orion_ew/ingest.py:360` | `EXTRA_TABLES` | literal | `configs/data.yaml` | `modules.ingest.EXTRA_TABLES` |
| `orion_ew/ingest.py:363` | `COUNTED` | literal | `configs/data.yaml` | `modules.ingest.COUNTED` |
| `orion_ew/issue_type.py:25` | `RESULTS` | path | `configs/paths.yaml` | `modules.models.issue_type.RESULTS` |
| `orion_ew/issue_type.py:26` | `MIN_GAIN` | literal | `configs/model.yaml` | `modules.issue_type.MIN_GAIN` |
| `orion_ew/kg_eval.py:22` | `RESULTS` | path | `configs/paths.yaml` | `modules.research.kg_eval.RESULTS` |
| `orion_ew/kg_examples.py:24` | `RESULTS` | path | `configs/paths.yaml` | `modules.research.kg_examples.RESULTS` |
| `orion_ew/kg_examples.py:25` | `TOP` | literal | `configs/research.yaml` | `modules.kg_examples.TOP` |
| `orion_ew/kg_examples.py:26` | `FAMILY` | literal | `configs/research.yaml` | `modules.kg_examples.FAMILY` |
| `orion_ew/kg_impact.py:39` | `RESULTS` | path | `configs/paths.yaml` | `modules.research.kg_impact.RESULTS` |
| `orion_ew/kg_impact.py:40` | `VERSIONS` | path | `configs/paths.yaml` | `modules.research.kg_impact.VERSIONS` |
| `orion_ew/kg_impact.py:41` | `MIN_SUPPORT` | literal | `configs/research.yaml` | `modules.kg_impact.MIN_SUPPORT` |
| `orion_ew/kg_impact.py:42` | `FAMILIES` | literal | `configs/research.yaml` | `modules.kg_impact.FAMILIES` |
| `orion_ew/kg_impact.py:43` | `FAMILY_NAMES` | literal | `configs/research.yaml` | `modules.kg_impact.FAMILY_NAMES` |
| `orion_ew/kg_stats.py:34` | `RESULTS` | path | `configs/paths.yaml` | `modules.research.kg_stats.RESULTS` |
| `orion_ew/kg_stats.py:35` | `FDR` | literal | `configs/research.yaml` | `modules.kg_stats.FDR` |
| `orion_ew/kg_stats.py:35` | `JACCARD` | literal | `configs/research.yaml` | `modules.kg_stats.JACCARD` |
| `orion_ew/kg_stats.py:35` | `LINK_DAYS` | literal | `configs/research.yaml` | `modules.kg_stats.LINK_DAYS` |
| `orion_ew/kg_stats.py:35` | `TOP_SHARE` | literal | `configs/research.yaml` | `modules.kg_stats.TOP_SHARE` |
| `orion_ew/kg_stats.py:356` | `B4_HEAD` | literal | `configs/research.yaml` | `modules.kg_stats.B4_HEAD` |
| `orion_ew/labels.py:21` | `ISSUE_RULES` | literal | `configs/labels.yaml` | `modules.labels.ISSUE_RULES` |
| `orion_ew/labels.py:45` | `RESOLUTION_RULES` | literal | `configs/labels.yaml` | `modules.labels.RESOLUTION_RULES` |
| `orion_ew/labels.py:84` | `PERIPHERAL_RE` | regex | `configs/labels.yaml` | `modules.labels.PERIPHERAL_RE` |
| `orion_ew/labels.py:87` | `NOT_DEVICE_RE` | regex | `configs/labels.yaml` | `modules.labels.NOT_DEVICE_RE` |
| `orion_ew/labels.py:89` | `NOT_DEVICE_WORDS` | regex | `configs/labels.yaml` | `modules.labels.NOT_DEVICE_WORDS` |
| `orion_ew/labels.py:91` | `HW_RES` | literal | `configs/labels.yaml` | `modules.labels.HW_RES` |
| `orion_ew/labels.py:93` | `SW_RES` | literal | `configs/labels.yaml` | `modules.labels.SW_RES` |
| `orion_ew/labels.py:94` | `FIX_MARKERS` | regex | `configs/labels.yaml` | `modules.labels.FIX_MARKERS` |
| `orion_ew/labels.py:96` | `FIX_TAIL_CHARS` | literal | `configs/labels.yaml` | `modules.labels.FIX_TAIL_CHARS` |
| `orion_ew/linkability.py:25` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.linkability.RESULTS` |
| `orion_ew/linkability.py:26` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.linkability.N_BOOT` |
| `orion_ew/linkability.py:29` | `HW` | literal | `configs/evaluation.yaml` | `modules.linkability.HW` |
| `orion_ew/linkability.py:30` | `LINKED` | literal | `configs/evaluation.yaml` | `modules.linkability.LINKED` |
| `orion_ew/linkability.py:31` | `GROUPS` | literal | `configs/evaluation.yaml` | `modules.linkability.GROUPS` |
| `orion_ew/linkability.py:32` | `CONTRASTS` | literal | `configs/evaluation.yaml` | `modules.linkability.CONTRASTS` |
| `orion_ew/log_anomaly.py:34` | `RESULTS` | path | `configs/paths.yaml` | `modules.research.log_anomaly.RESULTS` |
| `orion_ew/log_anomaly.py:35` | `SCORES` | path | `configs/paths.yaml` | `modules.research.log_anomaly.SCORES` |
| `orion_ew/log_anomaly.py:36` | `UNSEEN` | literal | `configs/research.yaml` | `modules.log_anomaly.UNSEEN` |
| `orion_ew/log_anomaly.py:37` | `WIN` | literal | `configs/research.yaml` | `modules.log_anomaly.WIN` |
| `orion_ew/log_anomaly.py:37` | `SEQ_CAP` | literal | `configs/research.yaml` | `modules.log_anomaly.SEQ_CAP` |
| `orion_ew/log_anomaly.py:37` | `CTX` | literal | `configs/research.yaml` | `modules.log_anomaly.CTX` |
| `orion_ew/log_anomaly.py:37` | `TOPG` | literal | `configs/research.yaml` | `modules.log_anomaly.TOPG` |
| `orion_ew/log_anomaly.py:38` | `N_BOOT` | literal | `configs/research.yaml` | `modules.log_anomaly.N_BOOT` |
| `orion_ew/log_anomaly.py:39` | `SPLITS` | literal | `configs/research.yaml` | `modules.log_anomaly.SPLITS` |
| `orion_ew/log_anomaly.py:42` | `THRESHOLD_DAYS` | literal | `configs/research.yaml` | `modules.log_anomaly.THRESHOLD_DAYS` |
| `orion_ew/log_anomaly.py:259` | `METHOD_NAMES` | literal | `configs/research.yaml` | `modules.log_anomaly.METHOD_NAMES` |
| `orion_ew/log_fusion.py:31` | `RESULTS` | path | `configs/paths.yaml` | `modules.research.log_fusion.RESULTS` |
| `orion_ew/log_fusion.py:32` | `MIN_TEMPLATE_DEVICES` | literal | `configs/research.yaml` | `modules.log_fusion.MIN_TEMPLATE_DEVICES` |
| `orion_ew/log_lstm_grid.py:35` | `RESULTS` | path | `configs/paths.yaml` | `modules.research.log_lstm_grid.RESULTS` |
| `orion_ew/log_lstm_grid.py:36` | `OUT_JSON` | path | `configs/paths.yaml` | `modules.research.log_lstm_grid.OUT_JSON` |
| `orion_ew/log_lstm_grid.py:38` | `MARKER` | literal | `configs/research.yaml` | `modules.log_lstm_grid.MARKER` |
| `orion_ew/log_lstm_grid.py:39` | `DOM` | literal | `configs/research.yaml` | `modules.log_lstm_grid.DOM` |
| `orion_ew/log_lstm_grid.py:40` | `GRID` | literal | `configs/research.yaml` | `modules.log_lstm_grid.GRID` |
| `orion_ew/log_lstm_grid.py:41` | `DEFAULT` | literal | `configs/research.yaml` | `modules.log_lstm_grid.DEFAULT` |
| `orion_ew/log_lstm_grid.py:43` | `FOLDS` | literal | `configs/research.yaml` | `modules.log_lstm_grid.FOLDS` |
| `orion_ew/log_lstm_grid.py:45` | `REPORT` | literal | `configs/research.yaml` | `modules.log_lstm_grid.REPORT` |
| `orion_ew/log_lstm_grid.py:47` | `SCORES` | literal | `configs/research.yaml` | `modules.log_lstm_grid.SCORES` |
| `orion_ew/log_lstm_grid.py:48` | `SCORE_NAMES` | literal | `configs/research.yaml` | `modules.log_lstm_grid.SCORE_NAMES` |
| `orion_ew/logs.py:34` | `EVENTS` | path | `configs/paths.yaml` | `modules.features.logs.EVENTS` |
| `orion_ew/logs.py:34` | `TEMPLATES` | path | `configs/paths.yaml` | `modules.features.logs.TEMPLATES` |
| `orion_ew/logs.py:35` | `RESULTS` | path | `configs/paths.yaml` | `modules.features.logs.RESULTS` |
| `orion_ew/logs.py:36` | `LEVELS` | literal | `configs/features.yaml` | `modules.logs.LEVELS` |
| `orion_ew/logs.py:37` | `SYS` | literal | `configs/features.yaml` | `modules.logs.SYS` |
| `orion_ew/logs.py:37` | `DET` | literal | `configs/features.yaml` | `modules.logs.DET` |
| `orion_ew/memory.py:35` | `UNKNOWN_CAUSE` | literal | `configs/explain.yaml` | `modules.memory.UNKNOWN_CAUSE` |
| `orion_ew/memory.py:36` | `MIN_CLASS` | literal | `configs/explain.yaml` | `modules.memory.MIN_CLASS` |
| `orion_ew/memory.py:37` | `RS` | path | `configs/paths.yaml` | `modules.explain.memory.RS` |
| `orion_ew/memory.py:39` | `DEVICE_SCOPE` | literal | `configs/explain.yaml` | `modules.memory.DEVICE_SCOPE` |
| `orion_ew/memory.py:510` | `DEFAULT_C` | literal | `configs/explain.yaml` | `modules.memory.DEFAULT_C` |
| `orion_ew/memory.py:511` | `DEFAULT_B` | literal | `configs/explain.yaml` | `modules.memory.DEFAULT_B` |
| `orion_ew/metric_anomaly.py:34` | `RESULTS` | path | `configs/paths.yaml` | `modules.research.metric_anomaly.RESULTS` |
| `orion_ew/metric_anomaly.py:35` | `DAYDAYS` | path | `configs/paths.yaml` | `modules.research.metric_anomaly.DAYDAYS` |
| `orion_ew/metric_anomaly.py:37` | `BASE_DAYS` | literal | `configs/research.yaml` | `modules.metric_anomaly.BASE_DAYS` |
| `orion_ew/metric_anomaly.py:37` | `K_CUSUM` | literal | `configs/research.yaml` | `modules.metric_anomaly.K_CUSUM` |
| `orion_ew/metric_anomaly.py:37` | `H_CUSUM` | literal | `configs/research.yaml` | `modules.metric_anomaly.H_CUSUM` |
| `orion_ew/metric_anomaly.py:38` | `DETECTORS` | literal | `configs/research.yaml` | `modules.metric_anomaly.DETECTORS` |
| `orion_ew/metric_anomaly.py:40` | `N_BOOT` | literal | `configs/research.yaml` | `modules.metric_anomaly.N_BOOT` |
| `orion_ew/metric_anomaly.py:41` | `CRIT_SELECT` | literal | `configs/research.yaml` | `modules.metric_anomaly.CRIT_SELECT` |
| `orion_ew/metric_anomaly.py:41` | `CRIT_REPORT` | literal | `configs/research.yaml` | `modules.metric_anomaly.CRIT_REPORT` |
| `orion_ew/metric_anomaly.py:108` | `OPS` | literal | `configs/research.yaml` | `modules.metric_anomaly.OPS` |
| `orion_ew/metric_anomaly.py:298` | `FUSION_HEAD` | literal | `configs/research.yaml` | `modules.metric_anomaly.FUSION_HEAD` |
| `orion_ew/metric_anomaly.py:299` | `LOG_SCORES` | literal | `configs/research.yaml` | `modules.metric_anomaly.LOG_SCORES` |
| `orion_ew/metric_anomaly.py:299` | `MET` | literal | `configs/research.yaml` | `modules.metric_anomaly.MET` |
| `orion_ew/model.py:28` | `PRIMARY` | literal | `configs/model.yaml` | `modules.model.PRIMARY` |
| `orion_ew/model.py:29` | `KS` | literal | `configs/model.yaml` | `modules.model.KS` |
| `orion_ew/model_card.py:20` | `RES` | path | `configs/paths.yaml` | `modules.evaluation.model_card.RES` |
| `orion_ew/model_card.py:21` | `OUT_MD` | path | `configs/paths.yaml` | `modules.evaluation.model_card.OUT_MD` |
| `orion_ew/monitoring.py:26` | `OUT` | path | `configs/paths.yaml` | `modules.monitoring.monitoring.OUT` |
| `orion_ew/monitoring.py:27` | `DAYS` | literal | `configs/monitoring.yaml` | `modules.monitoring.DAYS` |
| `orion_ew/outcomes.py:25` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.outcomes.RESULTS` |
| `orion_ew/outcomes.py:27` | `BUDGETS` | literal | `configs/evaluation.yaml` | `modules.outcomes.BUDGETS` |
| `orion_ew/outcomes.py:28` | `LOOKBACKS` | literal | `configs/evaluation.yaml` | `modules.outcomes.LOOKBACKS` |
| `orion_ew/outcomes.py:29` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.outcomes.N_BOOT` |
| `orion_ew/outcomes.py:30` | `DAILY` | path | `configs/paths.yaml` | `modules.evaluation.outcomes.DAILY` |
| `orion_ew/outcomes.py:31` | `DAILY_FRESH` | path | `configs/paths.yaml` | `modules.evaluation.outcomes.DAILY_FRESH` |
| `orion_ew/outcomes.py:168` | `NAMES` | literal | `configs/evaluation.yaml` | `modules.outcomes.NAMES` |
| `orion_ew/predict.py:13` | `EVIDENCE` | literal | `configs/serving.yaml` | `modules.predict.EVIDENCE` |
| `orion_ew/predict.py:15` | `DEVICE_COLS` | literal | `configs/serving.yaml` | `modules.predict.DEVICE_COLS` |
| `orion_ew/predict.py:17` | `ACTIONS` | literal | `configs/serving.yaml` | `modules.predict.ACTIONS` |
| `orion_ew/predict.py:30` | `ISSUE_ACTIONS` | literal | `configs/serving.yaml` | `modules.predict.ISSUE_ACTIONS` |
| `orion_ew/reports.py:15` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.reports.RESULTS` |
| `orion_ew/reports.py:16` | `N_DAYS` | literal | `configs/evaluation.yaml` | `modules.reports.N_DAYS` |
| `orion_ew/reports.py:17` | `CAPACITY` | literal | `configs/evaluation.yaml` | `modules.reports.CAPACITY` |
| `orion_ew/reports.py:19` | `NAMES` | literal | `configs/evaluation.yaml` | `modules.reports.NAMES` |
| `orion_ew/retrieval_eval.py:28` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.retrieval_eval.RESULTS` |
| `orion_ew/retrieval_eval.py:29` | `EMBED_MODEL` | literal | `configs/evaluation.yaml` | `modules.retrieval_eval.EMBED_MODEL` |
| `orion_ew/retrieval_eval.py:30` | `KS` | literal | `configs/evaluation.yaml` | `modules.retrieval_eval.KS` |
| `orion_ew/retrieval_eval.py:30` | `TOP` | literal | `configs/evaluation.yaml` | `modules.retrieval_eval.TOP` |
| `orion_ew/retrieval_eval.py:30` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.retrieval_eval.N_BOOT` |
| `orion_ew/retrieval_eval.py:31` | `HYBRID` | literal | `configs/evaluation.yaml` | `modules.retrieval_eval.HYBRID` |
| `orion_ew/retrieval_eval.py:32` | `ALERT_SPEC` | literal | `configs/evaluation.yaml` | `modules.retrieval_eval.ALERT_SPEC` |
| `orion_ew/root_cause_eval.py:26` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.root_cause_eval.RESULTS` |
| `orion_ew/root_cause_eval.py:27` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.root_cause_eval.N_BOOT` |
| `orion_ew/root_cause_eval.py:28` | `MODES` | literal | `configs/evaluation.yaml` | `modules.root_cause_eval.MODES` |
| `orion_ew/shapley.py:24` | `N_PERM` | literal | `configs/explain.yaml` | `modules.shapley.N_PERM` |
| `orion_ew/shapley.py:25` | `N_BACKGROUND` | literal | `configs/explain.yaml` | `modules.shapley.N_BACKGROUND` |
| `orion_ew/shapley.py:26` | `TOP` | literal | `configs/explain.yaml` | `modules.shapley.TOP` |
| `orion_ew/shapley.py:27` | `RESULTS` | path | `configs/paths.yaml` | `modules.explain.shapley.RESULTS` |
| `orion_ew/text_eval.py:34` | `RESULTS` | path | `configs/paths.yaml` | `modules.evaluation.text_eval.RESULTS` |
| `orion_ew/text_eval.py:35` | `N_BOOT` | literal | `configs/evaluation.yaml` | `modules.text_eval.N_BOOT` |
| `orion_ew/text_eval.py:35` | `N_ERRORS` | literal | `configs/evaluation.yaml` | `modules.text_eval.N_ERRORS` |
| `orion_ew/text_eval.py:36` | `GENERIC` | literal | `configs/evaluation.yaml` | `modules.text_eval.GENERIC` |
| `orion_ew/text_eval.py:37` | `MIN_DF` | literal | `configs/evaluation.yaml` | `modules.text_eval.MIN_DF` |
| `orion_ew/text_eval.py:38` | `TOKEN` | regex | `configs/evaluation.yaml` | `modules.text_eval.TOKEN` |
| `orion_ew/text_eval.py:39` | `WORD` | regex | `configs/evaluation.yaml` | `modules.text_eval.WORD` |
| `orion_ew/triage.py:24` | `HW_CATEGORIES` | literal | `configs/ticketside.yaml` | `modules.triage.HW_CATEGORIES` |
| `orion_ew/tuning/calibration.py:25` | `CAL_KEYS` | literal | `configs/selection.yaml` | `modules.calibration.CAL_KEYS` |
| `orion_ew/tuning/calibration.py:26` | `TIE` | literal | `configs/selection.yaml` | `modules.calibration.TIE` |
| `orion_ew/tuning/final.py:27` | `PREVIOUS` | literal | `configs/selection.yaml` | `modules.final.PREVIOUS` |
| `orion_ew/tuning/fusion_study.py:32` | `REPEATS` | literal | `configs/selection.yaml` | `modules.fusion_study.REPEATS` |
| `orion_ew/tuning/fusion_study.py:32` | `FOLDS` | literal | `configs/selection.yaml` | `modules.fusion_study.FOLDS` |
| `orion_ew/tuning/fusion_study.py:33` | `SENSITIVITY` | literal | `configs/selection.yaml` | `modules.fusion_study.SENSITIVITY` |
| `orion_ew/tuning/fusion_study.py:34` | `PREVIOUS` | literal | `configs/selection.yaml` | `modules.fusion_study.PREVIOUS` |
| `orion_ew/tuning/kg.py:23` | `PCTS` | literal | `configs/selection.yaml` | `modules.kg.PCTS` |
| `orion_ew/tuning/kg.py:24` | `SUPPORTS` | literal | `configs/selection.yaml` | `modules.kg.SUPPORTS` |
| `orion_ew/tuning/kg.py:25` | `SCORINGS` | literal | `configs/selection.yaml` | `modules.kg.SCORINGS` |
| `orion_ew/tuning/kg.py:26` | `KS` | literal | `configs/selection.yaml` | `modules.kg.KS` |
| `orion_ew/tuning/onset.py:23` | `MIN_GAIN` | literal | `configs/selection.yaml` | `modules.onset.MIN_GAIN` |
| `orion_ew/tuning/onset.py:24` | `BOOT` | literal | `configs/selection.yaml` | `modules.onset.BOOT` |
| `orion_ew/tuning/profile.py:25` | `MIN_GAIN` | literal | `configs/selection.yaml` | `modules.profile.MIN_GAIN` |
| `orion_ew/tuning/root_cause.py:35` | `HYBRID_TEL` | literal | `configs/selection.yaml` | `modules.root_cause.HYBRID_TEL` |
| `orion_ew/tuning/root_cause.py:36` | `KS` | literal | `configs/selection.yaml` | `modules.root_cause.KS` |
| `orion_ew/tuning/root_cause.py:37` | `WEIGHTINGS` | literal | `configs/selection.yaml` | `modules.root_cause.WEIGHTINGS` |
| `orion_ew/tuning/root_cause.py:40` | `DEVICE_CAUSES` | literal | `configs/selection.yaml` | `modules.root_cause.DEVICE_CAUSES` |
| `orion_ew/tuning/root_cause.py:42` | `TEXT_LR` | literal | `configs/selection.yaml` | `modules.root_cause.TEXT_LR` |
| `orion_ew/tuning/root_cause.py:43` | `TEL_RF` | literal | `configs/selection.yaml` | `modules.root_cause.TEL_RF` |
| `orion_ew/tuning/root_cause.py:44` | `LAMBDAS` | literal | `configs/selection.yaml` | `modules.root_cause.LAMBDAS` |
| `orion_ew/tuning/root_cause.py:45` | `MIN_GAIN` | literal | `configs/selection.yaml` | `modules.root_cause.MIN_GAIN` |
| `orion_ew/tuning/root_cause.py:46` | `BASE_LABEL` | literal | `configs/selection.yaml` | `modules.root_cause.BASE_LABEL` |
| `orion_ew/tuning/root_cause.py:47` | `RULES` | literal | `configs/selection.yaml` | `modules.root_cause.RULES` |
| `orion_ew/tuning/root_cause.py:63` | `WHY` | literal | `configs/selection.yaml` | `modules.root_cause.WHY` |
| `orion_ew/tuning/root_cause.py:216` | `MODES` | literal | `configs/selection.yaml` | `modules.root_cause.MODES` |
| `orion_ew/tuning/significance.py:38` | `TOP` | literal | `configs/selection.yaml` | `modules.significance.TOP` |
| `orion_ew/tuning/significance.py:39` | `B` | literal | `configs/selection.yaml` | `modules.significance.B` |
| `orion_ew/tuning/text.py:26` | `TUNE_SAMPLE` | literal | `configs/selection.yaml` | `modules.text.TUNE_SAMPLE` |
| `orion_ew/tuning/windows.py:14` | `LOOKBACKS` | literal | `configs/selection.yaml` | `modules.windows.LOOKBACKS` |
| `orion_ew/tuning/windows.py:15` | `MIN_COVERAGES` | literal | `configs/selection.yaml` | `modules.windows.MIN_COVERAGES` |
| `orion_ew/vectordb.py:27` | `RESULTS` | path | `configs/paths.yaml` | `modules.ticketside.vectordb.RESULTS` |
| `orion_ew/vectordb.py:28` | `EMB` | path | `configs/paths.yaml` | `modules.ticketside.vectordb.EMB` |
| `orion_ew/vectordb.py:28` | `META` | path | `configs/paths.yaml` | `modules.ticketside.vectordb.META` |
| `orion_ew/vectordb.py:28` | `QDIR` | path | `configs/paths.yaml` | `modules.ticketside.vectordb.QDIR` |
| `orion_ew/vectordb.py:29` | `LINKS` | path | `configs/paths.yaml` | `modules.ticketside.vectordb.LINKS` |
| `orion_ew/vectordb.py:30` | `COLLECTION` | literal | `configs/ticketside.yaml` | `modules.vectordb.COLLECTION` |
| `orion_ew/vectordb.py:30` | `MODEL` | literal | `configs/ticketside.yaml` | `modules.vectordb.MODEL` |
| `orion_ew/vectordb.py:31` | `UNKNOWN` | literal | `configs/ticketside.yaml` | `modules.vectordb.UNKNOWN` |
| `orion_ew/vectordb.py:32` | `KS` | literal | `configs/ticketside.yaml` | `modules.vectordb.KS` |
| `orion_ew/vectordb.py:32` | `TOP` | literal | `configs/ticketside.yaml` | `modules.vectordb.TOP` |
| `orion_ew/vectordb.py:32` | `N_QUERIES` | literal | `configs/ticketside.yaml` | `modules.vectordb.N_QUERIES` |
| `orion_ew/vectordb.py:32` | `N_BOOT` | literal | `configs/ticketside.yaml` | `modules.vectordb.N_BOOT` |
| `orion_ew/vectordb.py:33` | `SELECTION_WEEKS` | literal | `configs/ticketside.yaml` | `modules.vectordb.SELECTION_WEEKS` |
| `orion_ew/vectordb.py:33` | `TEST_WEEK` | literal | `configs/ticketside.yaml` | `modules.vectordb.TEST_WEEK` |
| `orion_ew/vectordb.py:34` | `WINDOW_DAYS` | literal | `configs/ticketside.yaml` | `modules.vectordb.WINDOW_DAYS` |
| `orion_ew/vectordb.py:34` | `THRESHOLDS` | literal | `configs/ticketside.yaml` | `modules.vectordb.THRESHOLDS` |
| `orion_ew/vectordb.py:35` | `DESC_CHARS` | literal | `configs/ticketside.yaml` | `modules.vectordb.DESC_CHARS` |
| `orion_ew/vectordb.py:500` | `SWEEP` | literal | `configs/ticketside.yaml` | `modules.vectordb.SWEEP` |
| `orion_ew/vectordb.py:501` | `CHOSEN` | literal | `configs/ticketside.yaml` | `modules.vectordb.CHOSEN` |
| `run_pipeline.py:31` | `STEPS` | literal | `configs/serving.yaml` | `modules.pipeline.STEPS` |
| `run_tuning.py:49` | `LATEST` | path | `configs/paths.yaml` | `modules.selection.runner.LATEST` |
| `run_tuning.py:50` | `VERSIONED` | literal | `configs/selection.yaml` | `modules.runner.VERSIONED` |
| `scripts/build_review_pack.py:28` | `RES` | path | `configs/paths.yaml` | `modules.scripts.build_review_pack.RES` |
| `scripts/build_review_pack.py:68` | `TOKEN` | regex | `configs/scripts.yaml` | `modules.build_review_pack.TOKEN` |
| `scripts/build_review_pack.py:69` | `EMAIL` | regex | `configs/scripts.yaml` | `modules.build_review_pack.EMAIL` |
| `scripts/draw_gold_sample.py:30` | `SEED` | literal | `configs/scripts.yaml` | `modules.draw_gold_sample.SEED` |
| `scripts/draw_gold_sample.py:31` | `TARGET` | literal | `configs/scripts.yaml` | `modules.draw_gold_sample.TARGET` |
| `scripts/draw_gold_sample.py:32` | `N_SECOND` | literal | `configs/scripts.yaml` | `modules.draw_gold_sample.N_SECOND` |
| `scripts/draw_gold_sample.py:33` | `DESC_CHARS` | literal | `configs/scripts.yaml` | `modules.draw_gold_sample.DESC_CHARS` |
| `scripts/freeze_results.py:53` | `RESULTS` | path | `configs/paths.yaml` | `modules.scripts.freeze_results.RESULTS` |
| `scripts/freeze_results.py:54` | `FINAL` | path | `configs/paths.yaml` | `modules.scripts.freeze_results.FINAL` |
| `scripts/freeze_results.py:55` | `PRE` | path | `configs/paths.yaml` | `modules.scripts.freeze_results.PRE` |
| `scripts/freeze_results.py:56` | `S1_STAMP` | path | `configs/paths.yaml` | `modules.scripts.freeze_results.S1_STAMP` |
| `scripts/freeze_results.py:57` | `MIN_FREE_GB` | literal | `configs/scripts.yaml` | `modules.freeze_results.MIN_FREE_GB` |
| `scripts/make_rating_sheet.py:21` | `OUT` | path | `configs/paths.yaml` | `modules.scripts.make_rating_sheet.OUT` |
| `scripts/make_rating_sheet.py:22` | `RATE` | literal | `configs/scripts.yaml` | `modules.make_rating_sheet.RATE` |
| `scripts/misrouted_review.py:29` | `OUT` | path | `configs/paths.yaml` | `modules.scripts.misrouted_review.OUT` |
| `scripts/misrouted_review.py:31` | `RESULT` | path | `configs/paths.yaml` | `modules.scripts.misrouted_review.RESULT` |
| `scripts/misrouted_review.py:32` | `N_TOTAL` | literal | `configs/scripts.yaml` | `modules.misrouted_review.N_TOTAL` |
| `scripts/misrouted_review.py:32` | `TEXT_MIN` | literal | `configs/scripts.yaml` | `modules.misrouted_review.TEXT_MIN` |
| `scripts/misrouted_review.py:33` | `BANDS` | literal | `configs/scripts.yaml` | `modules.misrouted_review.BANDS` |
| `scripts/pull_fresh_controls.py:33` | `N_FRESH` | literal | `configs/scripts.yaml` | `modules.pull_fresh_controls.N_FRESH` |
| `scripts/pull_fresh_controls.py:34` | `ACTIVE` | literal | `configs/scripts.yaml` | `modules.pull_fresh_controls.ACTIVE` |
| `scripts/pull_fresh_controls.py:35` | `FLEET_WINDOW` | literal | `configs/scripts.yaml` | `modules.pull_fresh_controls.FLEET_WINDOW` |
| `scripts/pull_fresh_controls.py:36` | `SEED` | literal | `configs/scripts.yaml` | `modules.pull_fresh_controls.SEED` |
| `scripts/pull_fresh_controls.py:37` | `MIN_FREE_GB` | literal | `configs/scripts.yaml` | `modules.pull_fresh_controls.MIN_FREE_GB` |
| `scripts/pull_fresh_controls.py:38` | `HOSTS_CSV` | path | `configs/paths.yaml` | `modules.scripts.pull_fresh_controls.HOSTS_CSV` |
| `scripts/pull_option_a.py:48` | `START` | literal | `configs/scripts.yaml` | `modules.pull_option_a.START` |
| `scripts/pull_option_a.py:48` | `END` | literal | `configs/scripts.yaml` | `modules.pull_option_a.END` |
| `scripts/pull_option_a.py:49` | `OUT` | path | `configs/paths.yaml` | `modules.scripts.pull_option_a.OUT` |
| `scripts/pull_option_a.py:50` | `TOPUP` | path | `configs/paths.yaml` | `modules.scripts.pull_option_a.TOPUP` |
| `scripts/pull_option_a.py:51` | `CORE` | literal | `configs/scripts.yaml` | `modules.pull_option_a.CORE` |
| `scripts/pull_option_a.py:54` | `USD_PER_TB` | literal | `configs/scripts.yaml` | `modules.pull_option_a.USD_PER_TB` |
| `scripts/pull_option_a.py:55` | `HOST` | literal | `configs/scripts.yaml` | `modules.pull_option_a.HOST` |
| `scripts/pull_option_a.py:56` | `LOG_FILTER` | literal | `configs/scripts.yaml` | `modules.pull_option_a.LOG_FILTER` |
| `scripts/pull_snow_weeks.py:27` | `OUT` | path | `configs/paths.yaml` | `modules.scripts.pull_snow_weeks.OUT` |
| `scripts/regenerate_results.py:22` | `RES` | path | `configs/paths.yaml` | `modules.scripts.regenerate_results.RES` |
| `scripts/regenerate_results.py:22` | `OLD` | path | `configs/paths.yaml` | `modules.scripts.regenerate_results.OLD` |
| `scripts/regenerate_results.py:23` | `LOG` | path | `configs/paths.yaml` | `modules.scripts.regenerate_results.LOG` |
| `scripts/run_audits.py:34` | `OUT` | path | `configs/paths.yaml` | `modules.scripts.run_audits.OUT` |
| `scripts/run_audits.py:35` | `B` | literal | `configs/scripts.yaml` | `modules.run_audits.B` |
| `scripts/run_audits.py:36` | `DAYS` | literal | `configs/scripts.yaml` | `modules.run_audits.DAYS` |
| `scripts/sample_for_labelling.py:29` | `OUT` | path | `configs/paths.yaml` | `modules.scripts.sample_for_labelling.OUT` |
| `scripts/sample_for_labelling.py:30` | `GUIDE` | path | `configs/paths.yaml` | `modules.scripts.sample_for_labelling.GUIDE` |
| `scripts/sample_for_labelling.py:31` | `N_AMBIGUOUS` | literal | `configs/scripts.yaml` | `modules.sample_for_labelling.N_AMBIGUOUS` |
| `scripts/sample_for_labelling.py:31` | `N_HW_TYPE` | literal | `configs/scripts.yaml` | `modules.sample_for_labelling.N_HW_TYPE` |
| `scripts/sample_for_labelling.py:31` | `N_OTHER_TYPE` | literal | `configs/scripts.yaml` | `modules.sample_for_labelling.N_OTHER_TYPE` |
| `scripts/sample_for_labelling.py:31` | `N_SECOND` | literal | `configs/scripts.yaml` | `modules.sample_for_labelling.N_SECOND` |
| `scripts/sample_for_labelling.py:32` | `MAX_CHARS` | literal | `configs/scripts.yaml` | `modules.sample_for_labelling.MAX_CHARS` |
| `scripts/sample_for_labelling.py:33` | `HW_PROBA` | literal | `configs/scripts.yaml` | `modules.sample_for_labelling.HW_PROBA` |
| `scripts/score_gold.py:28` | `N_BOOT` | literal | `configs/scripts.yaml` | `modules.score_gold.N_BOOT` |
| `scripts/score_gold.py:28` | `SEED` | literal | `configs/scripts.yaml` | `modules.score_gold.SEED` |
| `scripts/score_gold.py:28` | `KAPPA_MIN` | literal | `configs/scripts.yaml` | `modules.score_gold.KAPPA_MIN` |
| `scripts/score_gold.py:29` | `RULES` | literal | `configs/scripts.yaml` | `modules.score_gold.RULES` |
| `scripts/sensitivity_fixed_settings.py:31` | `OUT` | path | `configs/paths.yaml` | `modules.scripts.sensitivity_fixed_settings.OUT` |
| `scripts/sensitivity_fixed_settings.py:32` | `MD` | path | `configs/paths.yaml` | `modules.scripts.sensitivity_fixed_settings.MD` |
| `scripts/sensitivity_fixed_settings.py:33` | `VERDICTS` | path | `configs/paths.yaml` | `modules.scripts.sensitivity_fixed_settings.VERDICTS` |
| `scripts/sensitivity_fixed_settings.py:34` | `BARELY` | literal | `configs/scripts.yaml` | `modules.sensitivity_fixed_settings.BARELY` |
| `scripts/sensitivity_fixed_settings.py:34` | `MATTERS` | literal | `configs/scripts.yaml` | `modules.sensitivity_fixed_settings.MATTERS` |
| `scripts/sensitivity_fixed_settings.py:35` | `N_BOOT` | literal | `configs/scripts.yaml` | `modules.sensitivity_fixed_settings.N_BOOT` |
