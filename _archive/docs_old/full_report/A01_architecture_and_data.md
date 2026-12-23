# A01 - Architecture and data (sections 0-5)

Built from the code and the result files (read-only, 2026-10-11). Paths are relative to the repository root.

## 0. How this report was made

### 0.1 Method

- Date: **2026-10-11**. Read-only. No file was changed except this report. The pipeline, tuning and BigQuery were not run.
- Every claim cites `path/file.py:function (lines a-b)` or a result file. Counts marked "counted on 2026-10-11" come from quick read-only reads of the named artifact (pyarrow schemas, pandas row counts, `shasum -a 256`, `stat`, `du -sh`).
- Identifiers are masked. No hostnames, serials, ticket numbers, user names or e-mails are written. The BigQuery source is written as `<project>.<dataset>.<view>`.

| Read | Not read (excluded) |
|---|---|
| `orion_ew/` (48 modules), `orion_ew/tuning/` (13 files), `dashboard/`, `scripts/`, `experiments/` (docstrings and pull scripts), `pipeline/` (imports only), `run_pipeline.py`, `run_tuning.py`, `orion_config.py` | `tickets-subgraph/` (separate app) |
| `outputs/thesis/results/`, `outputs/tuning/`, `outputs/thesis/FROZEN_MODEL.md`, `THESIS_STATUS.md` | contents of `data/` (only folder names, file-name patterns, sizes and `.done` markers) |
| `artifacts/` schemas, row counts and JSON keys | third-party packages |

### 0.2 Artifact fingerprints

First 16 hex characters of SHA-256 (`shasum -a 256`) and file modified time, counted on 2026-10-11.

| File | SHA-256 (first 16) | Modified |
|---|---|---|
| `artifacts/model.joblib` | `87a3020181a3e3e1` | 2026-10-10 14:01:36 |
| `artifacts/tuned_params.json` | `d8d4fa01d5f0af66` | 2026-10-10 13:51:44 |
| `artifacts/frozen/2026-09-13/model.joblib` | `47e1472ebe8eeca6` | 2026-10-09 16:02:12 |

The frozen hash matches the full hash listed in `outputs/thesis/FROZEN_MODEL.md` ("Files (SHA-256)" table).

### 0.3 Data cut-offs

| Cut-off | Value | Source |
|---|---|---|
| Label end (`LABEL_END`) | 2026-09-13 | `orion_ew/config.py` (line 56) |
| Telemetry window | 2026-07-27 to 2026-10-09 (1,564,336 device-days, 23,108 devices) | counted on 2026-10-11 from `artifacts/telemetry.parquet` (min / max of `date`) |
| Ticket window (`opened_at`) | 2026-08-26 to 2026-10-10 (669,597 tickets) | counted on 2026-10-11 from `artifacts/incidents.parquet` |
| Effective label day used in training | min(last telemetry day, `LABEL_END`) = 2026-09-13 | `orion_ew/features.py:label_last_day` (lines 32-34) |
| Training reference dates | 2026-08-26 to 2026-09-13 | counted on 2026-10-11 from `artifacts/training_set.parquet` (`ref_date`) |
| Frozen model | label cut-off 2026-09-13; frozen 2026-10-09T20:03:53; trained on telemetry 2026-07-27 to 2026-09-13 | `outputs/thesis/FROZEN_MODEL.md` ("Training cut-off"); folder name `artifacts/frozen/2026-09-13/` |

### 0.4 Settings used in sections 0-5: default, tuned and production value

`orion_ew/config.py` first sets code defaults, then reads `artifacts/tuned_params.json` and overrides some of them. Excerpt (`orion_ew/config.py:load_tuned` and the override lines, lines 157-183):

```python
def load_tuned():
    # Tuning studies set ORION_IGNORE_TUNED=1 so they always start from the untuned defaults.
    if TUNED.exists() and not os.environ.get("ORION_IGNORE_TUNED"):
        with open(TUNED) as f:
            return json.load(f)
    return {}


_T = load_tuned()
LOOKBACK = _T.get("window", {}).get("lookback", LOOKBACK)
MIN_COVERAGE = _T.get("window", {}).get("min_coverage", MIN_COVERAGE)
PREDICTOR = _T.get("predictor", PREDICTOR)
# P12: more trees only average away split randomness (retrain-noise SD 0.005 -> 0.002, same mean AUC). Production
# only; tuning studies keep their grids (they set ORION_IGNORE_TUNED and compare like with like).
STABLE_TREES = 2000
if not os.environ.get("ORION_IGNORE_TUNED") and "clf__n_estimators" in PREDICTOR.get("params", {}):
    PREDICTOR = {**PREDICTOR, "params": {**PREDICTOR["params"],
                                         "clf__n_estimators": max(PREDICTOR["params"]["clf__n_estimators"],
                                                                  STABLE_TREES)}}
TEXT_MODEL_CFG = _T.get("text_model", TEXT_MODEL_CFG)
CALIBRATION = _T.get("calibration", CALIBRATION)
_KG = _T.get("kg", {})
SYMPTOM_PCT = _KG.get("symptom_pct", SYMPTOM_PCT)
MIN_PATTERN_SUPPORT = _KG.get("min_support", MIN_PATTERN_SUPPORT)
KG_METHOD = _KG.get("method", KG_METHOD)
PATTERN_SCORING = _KG.get("scoring", PATTERN_SCORING)
KG_K = _KG.get("k", KG_K)
```

Rule: a tuned key wins when `tuned_params.json` exists and `ORION_IGNORE_TUNED` is not set. `run_tuning.py` sets `ORION_IGNORE_TUNED=1` (line 23), so tuning studies always see the code defaults. The "production" column below was resolved on 2026-10-11 by importing `orion_ew.config` read-only, once normally and once with `ORION_IGNORE_TUNED=1` (the second run reproduced every code default).

| Setting | Code default (`orion_ew/config.py`) | Tuned (`artifacts/tuned_params.json`) | Production | Which wins and why |
|---|---|---|---|---|
| `LOOKBACK` (days of history) | 30 (line 49) | `window.lookback` = 21 | 21 | tuned (line 166) |
| `GAP` (days between window end and reference date) | 3 (line 50) | no key | 3 | default; never overridden |
| `MIN_COVERAGE` (min telemetry days in window) | 7 (line 64) | `window.min_coverage` = 14 | 14 | tuned (line 167) |
| `LABEL_END` | "2026-09-13" (line 56) | no key | "2026-09-13" | default |
| `RECENT_TICKET_DAYS` | 14 (line 53) | no key | 14 | default |
| `EXCLUDE_VIRTUAL` (D10) | True (line 59) | no key | True | default |
| `OTHER_TICKETS_AS_NEGATIVES` (D11) | True (line 63) | no key | True | default |
| `RANDOM_STATE` | 42 (line 48) | no key | 42 | default |
| `HW_ISSUE_TYPES` | 5 types (lines 140-141) | no key | same | default |
| `PREDICTOR` | Random Forest: `n_estimators` 400, `max_depth` 20, `max_features` "sqrt", `min_samples_leaf` 5, `class_weight` "balanced" (lines 148-150) | Extra Trees: `class_weight` "balanced", `max_depth` null, `min_samples_leaf` 5, `n_estimators` 400 | Extra Trees, same params but `n_estimators` **2000** | tuned dict replaces the default (line 168); then `STABLE_TREES` raises `n_estimators` to 2000 (lines 171-175). `max_features` is not in the tuned dict, so the estimator default applies (`orion_ew/estimators.py` line 56 builds `ExtraTreesClassifier(n_jobs=-1, random_state=RS)`) |
| `TEXT_MODEL_CFG` (Signal A) | Logistic Regression: `ngram_range` [1, 2], `min_df` 1, `sublinear_tf` True, `C` 30, `class_weight` "balanced" (lines 151-153) | Logistic Regression: `C` 10, `class_weight` null, `min_df` 1, `ngram_range` [1, 2], `sublinear_tf` false | = tuned | tuned (line 176) |
| `CALIBRATION` | method "none", tiers "cumulative" (line 154) | method "platt", tiers "bootstrap" | = tuned | tuned (line 177) |
| `ONSET` (onset features) | False (default of `_T.get(...)`, line 185) | `features.onset` = false | False | tuned (= default) |
| `PROFILE` (device-profile codes) | False (default of `_T.get(...)`, line 195) | `features.profile` = true | True, so `MODEL_COLS` = 135 + 4 = 139 | tuned (line 195) |
| KG (`SYMPTOM_PCT`, `MIN_PATTERN_SUPPORT`, `KG_METHOD`, `PATTERN_SCORING`, `KG_K`) | 90, 30, "pattern", "lift_log_support", 15 (lines 32, 144-147) | 80, 30, "cases", "lift_log_support", 30 | = tuned | tuned (lines 178-183) |

The model card confirms the production model was trained with these values: `artifacts/model_card.json` keys `algorithm` = "Extra Trees", `params.clf__n_estimators` = 2000, `window` = {lookback_days 21, gap_days 3, min_coverage_days 14}, `tuned` = true.

## 1. Architecture

### 1.1 Every module

Purpose = first sentence of the module docstring. Calls = internal imports found by an AST scan of each file on 2026-10-11 (`from . import x`, `from .x import y`). Inputs / outputs = artifact constants (`C.X`) and file names found in the file. "results/" means `outputs/thesis/results/`. Group: P = pipeline step, L = library used by steps, R = research / thesis study, T = tuning study.

| Module | Grp | Purpose (docstring) | Main inputs | Main outputs | Calls |
|---|---|---|---|---|---|
| `orion_ew/__init__.py` | L | "Orion Early Warning - predict device incidents from SNOW history + Orion telemetry." | - | - | - |
| `orion_ew/config.py` | L | "Central configuration: paths, windows, metrics and model parameters." | `artifacts/tuned_params.json` | constants | - |
| `orion_ew/acquire.py` | L | "Stage 0 - Acquire: pull device-day telemetry from BigQuery for incident AND control devices." | SNOW weekly JSONL, `data/monthly_pull/controls/device_daily_detail.jsonl`, BigQuery views | `data/bq/` parquet files, `hosts.json`, `control_hosts.json` | config, ingest |
| `orion_ew/ingest.py` | P | "Stage 1 - Ingest: raw SNOW + Orion JSONL -> compact, de-duplicated Parquet tables." | `data/monthly_pull/` raw files, `data/bq/control_hosts.json` | `telemetry.parquet`, `devices.parquet`, `incidents.parquet` (`telemetry_extra.parquet` on demand) | acquire, config |
| `orion_ew/labels.py` | P | "Stage 2a - Understand incident text: issue type, resolution, and Signal A text model." | `incidents.parquet` | `incidents.parquet` (+3 label columns), `text_model.joblib` | config, estimators |
| `orion_ew/features.py` | P | "Stage 2b - Device-health features from daily telemetry windows." | `telemetry.parquet`, `devices.parquet`, `incidents.parquet`, feedback rows | `training_set.parquet`, `population.json` | config, feedback, ingest |
| `orion_ew/model.py` | P | "Stage 4a - Train, validate (future-week split) and persist the incident predictor." | `training_set.parquet`, `devices.parquet`, `text_model.joblib` (metrics) | `model.joblib`, `model_card.json`, `eval/w37_predictions.parquet`, `eval/oof_predictions.parquet` | anonymise, baselines, calibration, config, estimators, evaluation, features, importance, reports |
| `orion_ew/graph.py` | P | "Stage 3 - Knowledge Graph: device <-> incident <-> symptom <-> issue type <-> resolution." | `training_set.parquet`, `incidents.parquet`, `devices.parquet`, `population.json`, `results/kg_replication.csv` | `patterns.parquet`, `kg_cases.parquet`, `kg_edges.parquet`, `knowledge_graph.pkl` | config, features |
| `orion_ew/memory.py` | P | "Root-cause memory: attach a root cause + similar past incidents to new tickets and predicted alerts." | `incidents.parquet`, telemetry store, feedback | `root_cause_memory.joblib`, `root_cause_cases.parquet` | config, features, feedback, graph, labels |
| `orion_ew/predict.py` | P | "Stage 4b - Score the whole monitored fleet as of today and generate explained alerts." | `model.joblib`, `model_card.json`, `population.json`, `incidents.parquet`, `devices.parquet`, `training_set.parquet`, telemetry store | `alerts.parquet`, `shap_alerts.parquet` | config, features, graph, model, shapley |
| `orion_ew/vectordb.py` | P | "S5 - Vector DB of ServiceNow tickets: similar-incident retrieval and grouping of near-duplicate tickets." | `incidents.parquet`, raw SNOW JSONL (link fields) | `ticket_embeddings.npy`, `ticket_meta.parquet`, `ticket_links.parquet`, `qdrant/`; results/grouping*, `vectordb_retrieval.csv` | config, evaluation, retrieval_eval |
| `orion_ew/triage.py` | P | "Stage 5a - Triage queue: fused risk for tickets that are already open." | `incidents.parquet`, `devices.parquet`, `fusion.joblib`, `root_cause_memory.joblib`, model, card, population, text model | `triage.parquet` | config, duplicates, features, fusion, graph, labels, memory, model |
| `orion_ew/shapley.py` | P | "T24 - Shapley drivers per alert and agreement with the dashboard's "top risk drivers"." | `alerts.parquet`, `devices.parquet`, `training_set.parquet`, model | results/`shap_agreement.csv`, `.md`, `shap_signals.csv` | anonymise, config, evaluation, features, importance, model |
| `orion_ew/monitoring.py` | P | "T36 - Drift and monitoring: is the model still seeing the world it was trained on?" | `telemetry.parquet`, `incidents.parquet`, `devices.parquet`, model, `eval/w*_predictions.parquet` | `outputs/monitoring/` csv files, `summary.json`, `report.md` | config, evaluation, features, ingest, model |
| `orion_ew/reports.py` | P | "Thesis result reports built from the saved prediction exports (THESIS_GAPS T15 onwards). No retraining." | `eval/` predictions, `training_set.parquet`, `devices.parquet`, `incidents.parquet` | results/`rq1_core.*`, capacity, lead time, stability, learning curve | config, evaluation, features, model |
| `orion_ew/model_card.py` | P | "T39 - Complete model card (Mitchell et al., 2019), built from the saved thesis results." | results files, `model_card.json`, `training_set.parquet` | `model_card.json` (section `model_card`), `outputs/thesis/model_card.md` | config, evaluation, model |
| `orion_ew/anonymise.py` | L | "Salted SHA-256 keys for hostnames, serials and incident numbers (THESIS_GAPS T41)." | salt file in `.secrets/` | keys in memory | config |
| `orion_ew/estimators.py` | L | "Model families + hyperparameter grids shared by the tuning studies and the production pipeline." | config | estimator pipelines | config |
| `orion_ew/calibration.py` | L | "Risk-score calibration and risk-tier cut-off methods (shared by the pipeline and study 8)." | arrays | calibrators | config |
| `orion_ew/evaluation.py` | L | "evaluation.py - evaluation metrics for the Orion early-warning thesis (THESIS_GAPS T12)." | arrays | metrics, markdown / csv writers | config |
| `orion_ew/baselines.py` | L | "Baselines the predictor must beat (THESIS_GAPS T14)." | arrays | baseline scores | config |
| `orion_ew/fusion.py` | L | "Signal fusion: combine Signal A (ticket text) with telemetry risk into one triage score." | arrays | fusion objects | - |
| `orion_ew/feedback.py` | L | "Feedback loop: engineer verdicts from the dashboard flow back into training and the KG." | `artifacts/feedback.jsonl` | `feedback.jsonl` (append), training rows | config |
| `orion_ew/duplicates.py` | L/R | "B5 - Duplicate ticket groups: text similarity + 3-day window + same assignment group + same CI class." | `incidents.parquet`, vector DB files | results/`grouping_duplicates.*`, `eval/b5_threshold.json` | config, evaluation, vectordb |
| `orion_ew/api.py` | L | "B7 - Read-only HTTP API over the pipeline's outputs (tornado; no extra packages)." | `alerts.parquet`, `incidents.parquet`, `triage.parquet` | HTTP responses | anonymise, config, vectordb |
| `orion_ew/logs.py` | R | "S1 - Log templates: turn raw Windows event-log rows into a small vocabulary of event templates." | `option_a/orion_week_*/system_events_daily_log.jsonl.gz`, `event_details_daily_log.jsonl.gz` | `log_events.parquet`, `log_templates.parquet`, results/`s1_log_templates.md` | config, evaluation, features, ingest |
| `orion_ew/log_anomaly.py` | R | "S2 - RQ1: log sequence anomaly detection." | `log_events.parquet`, `log_templates.parquet`, devices, incidents | `log_anomaly_scores.parquet`, results/`s2_log_anomaly.md` | config, evaluation, logs |
| `orion_ew/log_fusion.py` | R | "S3 - RQ2: does fusing event-log features with telemetry metrics improve early warning?" | `training_set.parquet`, log events | results/`s3_fusion*.md`, `eval/s3_fusion*_predictions.parquet` | ablation, config, evaluation, features, frozen_eval, logs, model |
| `orion_ew/log_lstm_grid.py` | R | "B3 - Give the sequence models a fair test: an LSTM grid chosen on W35 <-> W36, and a dominant-event check." | log events | `b3_lstm_grid.json`, `s2_b3_sections.md` | config, evaluation, log_anomaly |
| `orion_ew/metric_anomaly.py` | R | "B1 - Unsupervised metric anomaly baselines (RQ2's anomaly layer): why the project moved to supervised learning." | `training_set.parquet`, telemetry, eval predictions, `log_anomaly_scores.parquet` | `eval/b1_metric_anomaly_devicedays.parquet`, `eval/b1_thresholds.json`, results/`b1_anomaly_fusion.*` | anonymise, config, evaluation, features, frozen_eval, graph, log_anomaly, logs |
| `orion_ew/kg_impact.py` | R | "S4 - RQ3: a knowledge graph that links anomalies across devices and explains impact (blast radius)." | option-A driver and app tables, `training_set.parquet`, devices, log events | `device_versions.parquet`, results/`s4_kg_impact.md`, `s4_implicated_factors.csv` | beyond_type, config, evaluation, graph, ingest, kg_stats, logs |
| `orion_ew/kg_stats.py` | R | "B4 - RQ3 statistics for the knowledge graph: multiple testing, bundles, device-type adjustment, linked anomalies, why-chain accuracy." | `training_set.parquet`, eval files | results/`b4_kg_stats.md`, `b4_factor_tests.csv`, `eval/b4_summary.json` | config, evaluation, features, graph, kg_examples, kg_impact, tuning.common |
| `orion_ew/kg_examples.py` | R | "F7 - RQ3 evidence: the replicating knowledge-graph factors and three worked alert why-chains." | `training_set.parquet`, `alerts.parquet`, telemetry, `results/kg_replication.csv` | results/`s4_kg_examples.md`, `s4_kg_top_factors.csv` | anonymise, config, evaluation, graph, kg_impact, logs, model |
| `orion_ew/kg_eval.py` | R | "T35 - Knowledge-graph evaluation: what is in the graph, how strong are the mined patterns, how many alerts they explain, and whether the patterns replicate on a week they were not mined on." | `training_set.parquet`, `patterns.parquet`, `alerts.parquet` | results/`kg.md`, `kg_edges.csv`, `kg_nodes.csv`, `kg_replication.csv` | config, evaluation, features, graph, kg_stats, tuning.common |
| `orion_ew/ablation.py` | R | "T22 - Ablation study: retrain without groups of features and measure what each one is worth." | `training_set.parquet` | results/`ablation.*` | config, evaluation, model |
| `orion_ew/importance.py` | R | "T23 - Permutation importance: how much ROC-AUC drops when one feature (or all of one metric's features) is shuffled on a held-out week." | `training_set.parquet` | results/`permutation_importance*` | ablation, config, evaluation, model |
| `orion_ew/backtest.py` | R | "T20 - Prospective backtest: run the product as it would have run on an earlier day." | `training_set.parquet`, devices, incidents, telemetry | results/`backtest.*` | baselines, calibration, config, evaluation, features, model |
| `orion_ew/beyond_type.py` | R | "M1 - What does telemetry add beyond device type?" | `training_set.parquet`, devices | results/`m1_beyond_device_type.md`, `eval/m1_predictions.parquet` | ablation, baselines, config, evaluation, model |
| `orion_ew/linkability.py` | R | "M3 - Linkability control: does the model detect device health, or just "devices that file tickets"?" | `training_set.parquet`, devices | results/`m3_linkability.md`, `eval/m3_predictions.parquet` | ablation, baselines, beyond_type, config, evaluation, model |
| `orion_ew/frozen_eval.py` | R | "M5 - The frozen model on genuinely new weeks (prospective test)." | `artifacts/frozen/2026-09-13/`, incidents, devices, telemetry | results/`m5_frozen_new_weeks.md`, `eval/m5_new_weeks_predictions.parquet` | baselines, config, evaluation, features, model |
| `orion_ew/fleet_new_weeks.py` | R | "F6 - Fleet-scale precision on the new weeks (W38-W41), from the M5 predictions." | `eval/m5_new_weeks_predictions.parquet`, devices, incidents | results/`fleet_new_weeks.*` | config, evaluation, features |
| `orion_ew/outcomes.py` | R | "B8 - Operational outcomes: time to a useful signal, and triage steps saved by duplicate grouping." | frozen model, telemetry, devices, incidents | `eval/b8_daily_scores.parquet`, results/`outcomes*` | baselines, config, evaluation, features, frozen_eval |
| `orion_ew/error_analysis.py` | R | "M8 - Error analysis on the locked week: what do the model's worst mistakes look like?" | `eval/w37_predictions.parquet`, `training_set.parquet`, incidents | results/`m8_error_analysis.md`, `m8_error_review.csv` | anonymise, config, evaluation |
| `orion_ew/feedback_sim.py` | R | "T38 - Feedback-loop simulation: does retraining on engineer verdicts improve the next week's alerts?" | `training_set.parquet`, devices, incidents | results/`feedback_sim*` | backtest, config, evaluation, features, feedback, model |
| `orion_ew/issue_type.py` | R | "T28 - Issue-type head: for an alerted device, which kind of device-health problem is it likely to be?" | `training_set.parquet` | results/`issue_type*` | ablation, config, evaluation |
| `orion_ew/text_eval.py` | R | "B6 - Text classification evaluation: macro / micro precision, recall and F1, confusion matrices, and an error sample." | incidents, `training_set.parquet`, tuning results | results/`text_eval.md`, `text_eval_errors.csv` | ablation, config, evaluation, features, issue_type, labels, logs, memory, tuning, tuning.common |
| `orion_ew/root_cause_eval.py` | R | "T33 - Root-cause significance on the locked week: is the chosen method really better than the baseline?" | incidents, `outputs/tuning/7_root_cause_results.json` | results/`root_cause*` | config, evaluation, features, labels, memory, tuning, tuning.common |
| `orion_ew/retrieval_eval.py` | R | "T34 - Similar-incident retrieval: do the "refer to these past incidents" lists find incidents with the same root cause?" | incidents | results/`retrieval*` | config, evaluation, features, labels, memory, tuning.common |
| `orion_ew/tuning/__init__.py` | T | "Product tuning studies: every component is compared exhaustively and every combination saved." | - | - | - |
| `orion_ew/tuning/common.py` | T | "Shared helpers for the tuning studies: data access, week-blocked splits and report writing." | telemetry, `incidents.parquet`, `devices.parquet` (training sets rebuilt in memory, `write=False`) | `outputs/tuning/<n>_<name>_results.json`, `_summary.txt`, `_detailed.txt` | config, features, model |
| `orion_ew/tuning/windows.py` | T | "Study 1 - Telemetry window: how much history to use and how much data a device must have." | Context | `1_windows_*` | config, estimators, common |
| `orion_ew/tuning/predictor.py` | T | "Study 2 - Predictor: every algorithm family in estimators.PREDICTOR_FAMILIES, every hyperparameter combination, week-blocked CV." | Context | `2_predictor_*` | config, estimators, common |
| `orion_ew/tuning/text.py` | T | "Study 3 - Signal A text model: 7 algorithms x TF-IDF settings, tested on UNSEEN ticket templates." | Context | `3_text_*` | config, estimators, labels, common |
| `orion_ew/tuning/kg.py` | T | "Study 4 - Knowledge Graph settings: are the 'likely issue' and 'usual fix' explanations right?" | Context | `4_kg_*` | config, features, graph, common |
| `orion_ew/tuning/fusion_study.py` | T | "Study 5 - Signal fusion: how should ticket text and telemetry be combined?" | Context | `5_fusion_*`, `artifacts/fusion.joblib` | config, estimators, features, fusion, labels, common |
| `orion_ew/tuning/final.py` | T | "Study 6 - Final check on the untouched week + the overall decision record." | Context, decisions | `6_final_summary.txt`, `artifacts/tuned_params.json` | calibration, config, estimators, model, common |
| `orion_ew/tuning/root_cause.py` | T | "Study 7 - Root-cause memory: which method best names the root cause and finds the right past incidents?" | Context | `7_root_cause_*` | config, features, labels, memory, common |
| `orion_ew/tuning/calibration.py` | T | "Study 8 - Risk-score calibration + risk-tier cut-offs." | Context | `8_calibration_*` | calibration, config, estimators, model, common |
| `orion_ew/tuning/onset.py` | T | "Study 9 - Onset features: can the model see a problem STARTING, not just a device that is always unhealthy?" | Context | `9_onset_*` | config, estimators, features, common |
| `orion_ew/tuning/profile.py` | T | "Study 10 - Device profile: does knowing the device's model, make, chassis and OS add to its telemetry?" | Context | `10_profile_*` | baselines, config, estimators, common, onset |
| `orion_ew/tuning/significance.py` | T | "Study 11 - Significance and ties (THESIS_GAPS T16): is each study's winner really better than the runners-up?" | Context, saved study results | "STATISTICAL TIES" section appended to each study summary, `11_significance_*` | calibration, config, estimators, features, graph, labels, memory, tuning.fusion_study, tuning.text, common, kg, root_cause |

Notes on calls:
- `ingest` imports `acquire` only for `control_hosts()` (`orion_ew/ingest.py:telemetry_files`, lines 126-144). The BigQuery part of `acquire` is not called by the pipeline; locally `data/bq/` holds only `control_hosts.json` (listed 2026-10-11).
- `predict` does not import `memory`; it writes `root_cause` = None and empty references for every alert (`orion_ew/predict.py:run`, lines 86-168, comment "P3").
- Study run order in `run_tuning.py` (`STUDIES`, lines 31-36): windows, predictor, onset, profile, text, kg, fusion, root_cause, calibration, significance, final.

### 1.2 Component diagram

```mermaid
flowchart LR
  subgraph SRC[Data sources]
    SNOW[ServiceNow incidents<br/>scripts/pull_snow_weeks.py]
    ORI[Orion BigQuery views<br/>scripts/pull_option_a.py]
  end
  RAW[(data/monthly_pull/)]
  SNOW --> RAW
  ORI --> RAW
  RAW --> ING[ingest]
  ING --> PQ[(telemetry / devices / incidents)]
  PQ --> LAB[labels]
  LAB --> FEAT[features]
  PQ --> FEAT
  FEAT --> MOD[model]
  FEAT --> GR[graph]
  LAB --> MEM[memory]
  LAB --> VDB[vectordb + Qdrant]
  MOD --> PRED[predict + shapley]
  GR --> PRED
  MOD --> TRI[triage]
  MEM --> TRI
  VDB --> TRI
  PRED --> DASH[dashboard/app.py]
  TRI --> DASH
  PRED --> API[api.py]
  TRI --> API
  MOD --> MON[monitoring]
  MOD --> CARD[reports + model_card]
  subgraph RES[Research / thesis modules]
    LOGS[logs, log_anomaly, log_fusion, log_lstm_grid]
    KGR[kg_impact, kg_stats, kg_examples, kg_eval]
    EVAL[ablation, importance, backtest, beyond_type, linkability,<br/>frozen_eval, fleet_new_weeks, outcomes, error_analysis,<br/>feedback_sim, issue_type, text_eval, root_cause_eval,<br/>retrieval_eval, metric_anomaly, duplicates]
  end
  RAW -.-> LOGS
  RAW -.-> KGR
  FEAT -.-> EVAL
  TUNE[run_tuning.py + orion_ew/tuning/] -.->|tuned_params.json, fusion.joblib| MOD
```

### 1.3 Pipeline steps (`run_pipeline.py`)

`STEPS` (`run_pipeline.py`, lines 23-24): ingest, labels, features, model, graph, memory, predict, vectordb, triage, shapley, monitoring, card. The ingest step is skipped when `telemetry.parquet` and `incidents.parquet` exist and `--refresh` is not given (`run_pipeline.py:main`, lines 34-37). Reads and writes below were checked by grepping `to_parquet`, `joblib.dump`, `pickle.dump`, `json.dump`, `write_text`, `np.save` and `read_parquet` in each step's module.

| # | Step | Function | Reads | Writes |
|---|---|---|---|---|
| 1 | ingest | `orion_ew/ingest.py:run` (lines 403-408) | raw Orion core tables, raw SNOW weeks, `data/bq/control_hosts.json` | `telemetry.parquet` (line 188), `devices.parquet` (line 199), `incidents.parquet` (line 241) |
| 2 | labels | `orion_ew/labels.py:run` (lines 193-201) | `incidents.parquet` | `incidents.parquet` (line 197), `text_model.joblib` (line 186) |
| 3 | features | `features.build_training_set` + `population_stats` (`run_pipeline.py` lines 72-76) | `telemetry.parquet`, `devices.parquet`, `incidents.parquet`, `feedback.jsonl` | `training_set.parquet` (`features.py` line 224), `population.json` (line 252) |
| 4 | model | `orion_ew/model.py:run` (lines 221-270) | `training_set.parquet`, `devices.parquet`, `text_model.joblib` | `eval/w37_predictions.parquet` (line 177), `eval/oof_predictions.parquet` (line 186), `model.joblib` (line 251), `model_card.json` (line 268) |
| 5 | graph | `orion_ew/graph.py:run` | `training_set.parquet`, `incidents.parquet`, `devices.parquet`, `population.json` | `patterns.parquet` (line 184), `kg_cases.parquet` (191), `kg_edges.parquet` (192), `knowledge_graph.pkl` (196) |
| 6 | memory | `orion_ew/memory.py:run` (lines 534-549) | `incidents.parquet`, telemetry store, feedback | `root_cause_memory.joblib` (line 544), `root_cause_cases.parquet` (545) |
| 7 | predict | `orion_ew/predict.py:run` (lines 86-168) | model, card, population, incidents, devices, training set, KG patterns / cases | `alerts.parquet` (line 154), `shap_alerts.parquet` (line 162) |
| 8 | vectordb | `orion_ew/vectordb.py:upsert_new` (lines 114-171) | `incidents.parquet`, `ticket_meta.parquet`, `ticket_embeddings.npy`, raw SNOW (links) | `ticket_embeddings.npy` (line 141), `ticket_meta.parquet` (143), `ticket_links.parquet` (52), Qdrant points |
| 9 | triage | `orion_ew/triage.py:run` | incidents, devices, `fusion.joblib`, memory, model, card, population, text model | `triage.parquet` (line 116) |
| 10 | shapley | `orion_ew/shapley.py:run` | `alerts.parquet`, devices, training set, model | results/`shap_agreement.csv` (102), `shap_signals.csv` (111), `shap_agreement.md` (167) |
| 11 | monitoring | `orion_ew/monitoring.py:run` | telemetry, incidents, devices, model, `eval/w*_predictions.parquet` | `outputs/monitoring/` csv files (lines 130-134), `summary.json` (138), `report.md` (220) |
| 12 | card | `reports.rq1_core`, `reports.capacity` (if missing), `model_card.run` (`run_pipeline.py` lines 58-69) | eval predictions, results files | results/`rq1_core.*`, `model_card.json` (`model_card.py` line 176), `outputs/thesis/model_card.md` (line 257) |

```mermaid
flowchart TD
  RAW[(raw SNOW + Orion files)] --> S1[1 ingest]
  S1 --> TEL[(telemetry.parquet)]
  S1 --> DEV[(devices.parquet)]
  S1 --> INC[(incidents.parquet)]
  INC --> S2[2 labels]
  S2 --> INC
  S2 --> TXT[(text_model.joblib)]
  TEL --> S3[3 features]
  DEV --> S3
  INC --> S3
  FB[(feedback.jsonl)] --> S3
  S3 --> TR[(training_set.parquet)]
  S3 --> POP[(population.json)]
  TR --> S4[4 model]
  TXT --> S4
  S4 --> MDL[(model.joblib)]
  S4 --> CARDJ[(model_card.json)]
  S4 --> EV[(eval/w37 + oof predictions)]
  TR --> S5[5 graph]
  POP --> S5
  S5 --> KG[(patterns, kg_cases, kg_edges, knowledge_graph.pkl)]
  INC --> S6[6 memory]
  TEL --> S6
  S6 --> MEMJ[(root_cause_memory.joblib, root_cause_cases.parquet)]
  MDL --> S7[7 predict]
  KG --> S7
  POP --> S7
  S7 --> AL[(alerts.parquet, shap_alerts.parquet)]
  INC --> S8[8 vectordb]
  S8 --> VEC[(ticket_embeddings.npy, ticket_meta, ticket_links, qdrant/)]
  MDL --> S9[9 triage]
  MEMJ --> S9
  VEC --> S9
  FUS[(fusion.joblib)] --> S9
  S9 --> TRI[(triage.parquet)]
  AL --> S10[10 shapley]
  S10 --> SH[(results/shap_*)]
  EV --> S11[11 monitoring]
  S11 --> MO[(outputs/monitoring/)]
  EV --> S12[12 card]
  S12 --> MC[(results/rq1_core.*, model_card.json, model_card.md)]
```

Last recorded run: `artifacts/run_log.json` (finished 2026-10-10T14:11:18) lists steps labels, features, model, graph, memory, predict, triage, shapley, monitoring, card. It has no `ingest` (reused) and no `vectordb` entry.

## 2. Data sources

### 2.1 ServiceNow (SNOW) incidents

How they are pulled: `scripts/pull_snow_weeks.py:pull_week` (lines 26-62). One worker per ISO week. Filter on `sys_created_on` from Monday 00:00 to the next Monday (line 30). Each page is appended to `data/monthly_pull/snow_incidents_week_<week>.jsonl`; the offset is saved in `snow_pull_state_<week>.json`, so a re-run resumes. The older W35-W37 files came from `experiments/pull_monthly_snow.py` (docstring: "Pull one month of SNOW incidents, saved INCREMENTALLY by week"). The SNOW REST API is used, not BigQuery, so there is no BigQuery cost.

Fields the code reads from the raw SNOW records:

| Field | Read by | Use |
|---|---|---|
| `number`, `opened_at`, `resolved_at`, `closed_at`, `state`, `priority`, `category`, `subcategory`, `short_description`, `description`, `close_notes`, `close_code`, `assignment_group`, `u_ci_class_name`, `u_serial_number` | `orion_ew/ingest.py` `INCIDENT_FIELDS` (lines 35-37), `_read_incidents` (lines 115-123) | kept in `incidents.parquet`; `description` and `close_notes` cut to 1,500 characters |
| `cmdb_ci` | `ingest._read_incidents` (line 119), `acquire.incident_identity` (lines 196-215) | short hostname -> `host` (`short_host`: lower case, text before the first dot, lines 66-67) |
| `u_serial_number`, `opened_at` | `acquire.incident_identity` | serial list and first ticket date for the Orion device lookup in `scripts/pull_option_a.py` |
| `parent_incident`, `problem_id` | `orion_ew/vectordb.py:ticket_links` (lines 39-53) | ground truth for duplicate grouping; cached in `ticket_links.parquet` |
| `sys_created_on` | `scripts/pull_snow_weeks.py` (line 30) | pull filter only |

Counts per ISO week:

| Week | Raw lines in `snow_incidents_week_<week>.jsonl` (counted 2026-10-11) | Unique tickets with `opened_at` in that week (counted 2026-10-11 from `artifacts/incidents.parquet`) | Tickets pulled, as written in `THESIS_STATUS.md` (line 308) |
|---|---:|---:|---:|
| 2026-W35 | 66,287 | 65,800 | NOT FOUND |
| 2026-W36 | 107,643 | 107,192 | NOT FOUND |
| 2026-W37 | 95,150 | 94,967 | NOT FOUND |
| 2026-W38 | 105,267 | 105,263 | 105,267 |
| 2026-W39 | 104,564 | 104,564 | 104,564 |
| 2026-W40 | 144,225 | 100,723 | 100,725 |
| 2026-W41 (to 10 Oct) | 95,250 | 91,088 | 92,000 |
| Total | 718,386 | 669,597 | 669,597 unique after ingest (line 308) |

The raw files contain repeated lines (the pull appends on resume); ingest keeps one row per ticket number (section 3.3).

### 2.2 Orion tables and the columns used

Source: BigQuery views `<project>.<dataset>.<view>` (names in `orion_config.py`, masked here). The views are not partitioned by date, so each query scans the full column history (comment in `orion_ew/acquire.py` line 25; docstring of `scripts/pull_option_a.py`). Every table is keyed by `computer_name` (short host = `LOWER(SPLIT(computer_name, '.')[OFFSET(0)])`, `scripts/pull_option_a.py` line 52) and `load_date`.

Columns pulled = `scripts/pull_option_a.py` `TABLES` (lines 57-90). Rows and GB billed = the `.done` marker of each table in `data/monthly_pull/option_a/` (read 2026-10-11).

| Group | Table | Columns pulled (besides `computer_name`, `load_date`) | Columns used, and by which code | Rows | GB billed |
|---|---|---|---|---:|---:|
| Core | `device_performance_daily_summary` | performance_overall_score, avg_cpu_utilization, avg_cpu_kernel_utilization, avg_cpu_queue_length, avg_memory_utilization, memory_pressure_avg | all six -> `perf_score`, `cpu_util`, `cpu_kernel`, `cpu_queue`, `mem_util`, `mem_pressure` (`ingest.PERF_FIELDS`, lines 24-26) | 1,141,031 | 7.5 |
| Core | `device_daily_detail` | operating_system, os_version, operating_system_build_number, os_release_id, bios_version, device_uptime_days, disk_used_percent, disk_free_space_gb, disk_total_space_gb, ram_gb, cpu, model, manufacturer, chassis_type, is_virtual, country, device_role_type, serial_number, reboot_required, domain | disk_used_percent, disk_free_space_gb, device_uptime_days -> `disk_pct`, `disk_free`, `uptime` (`DETAIL_FIELDS`, lines 27-28); model, manufacturer, chassis_type, operating_system, os_version, is_virtual, country, serial_number, ram_gb, reboot_required from the latest day (`DEVICE_ATTRS`, lines 33-34; `_read_table` lines 96-99) | 1,140,982 | 0.0 |
| Core | `device_performance_event_daily_summary` | event_category, event_match_count | both -> `event_total` and `event_netlat`, `event_appcrash`, `event_mem`, `event_netoutage` (`EVENT_CATS`, lines 29-30; `_read_table` lines 100-105) | 2,361,123 | 10.5 |
| Core | `application_crash_daily_log` | process_name, application_version, crash_count | process_name, crash_count -> `crash_count` (`_read_table` lines 106-111) | 1,246,172 | 0.0 |
| Logs | `system_events_daily_log` | time_created, log_name, level, source, event_id (+ message with `--message`); rows filtered by `LOG_FILTER` (lines 53-54: Critical / Error / Warning on System, Application, Storage, Kernel channels) | level, source, event_id, time_created, message (`orion_ew/logs.py:_read`, lines 82-118); source, level, event_id, time_created (`ingest._system_metrics` / `_read_extra`, old layout only) | 131,696,725 | 2,523.6 |
| Logs | `event_details_daily_log` | event_category, event_evidence, start_time_utc, end_time_utc | event_category, start_time_utc (`logs._read`) | 66,151,820 | 706.0 |
| Versions | `device_drivers_daily_detail` | driver_name, driver_version, driver_date, pulled as first / last day seen per device, name+version and ISO week (`sql_for`, "versions" mode, lines 93-104) | driver_name, driver_version, first_seen, last_seen (`orion_ew/kg_impact.py:read_versions`, lines 45-78) | 5,859,053 | 517.7 |
| Versions | `installed_application_daily_detail` | application_name, application_version, application_vendor (same "versions" mode) | application_name, application_version, first_seen, last_seen (`kg_impact.read_versions`) | 31,456,823 | 1,682.6 |
| Extra | `device_performance_category_daily_detail` | performance_key, performance_value, health_status | performance_key (8 keys) and health_status (Good 0 ... Very Poor 3) -> `cat_*` (`ingest.CATEGORY_KEYS`, `HEALTH`, lines 247-251) | 10,828,806 | 198.9 |
| Extra | `hygiene_checks_daily_summary` | check_type, status, status_message, additional_data | additional_data keys totalDiskErrors, smartErrors, badBlockPercent; status "Non-Compliant" -> `hyg_*` (`_read_extra`) | 2,692,493 | 42.8 |
| Extra | `battery_daily_detail` | battery_model, battery_cycle_count, capacity_remaining, designed_capacity_mwh, current_full_charge_capacity_mwh, battery_condition | full / designed capacity -> `bat_health_pct`; battery_cycle_count -> `bat_cycles` | 1,141,068 | 9.8 |
| Extra | `device_driver_errors_daily_detail` | driver_error_name, driver_id, config_manager_error_code | distinct driver_id -> `drv_errors` | 1,079,552 | 0.0 |
| Extra | `application_performance_daily_summary` | application_name, metric_name, metric_value | "Daily Application Crashes" > 0 -> distinct apps; "Average Daily Memory" -> max (`app_*`) | 46,122,291 | 190.1 |
| Extra | `top_process_metric_daily_detail` | metric_category, process_name, metric | metric_category "Avg CPU Kernel" -> max metric (`proc_max_kernel`) | 5,534,356 | 26.3 |
| Extra | `wireless_network_daily_detail` | ssid, signal_strength | ssid not ":Wired:" -> min signal (`wifi_signal`) | 897,558 | 5.1 |
| Extra | `network_adapter_daily_detail` | adapter_name, adapter_type, adapter_speed, network_connection_id | NOT FOUND (no reader in `orion_ew/` or `dashboard/`, searched 2026-10-11) | 4,293,121 | 48.0 |
| Extra | `dhcp_interface_daily_detail` | interface_alias, dhcp_lease_expiration_ts | NOT FOUND (no reader) | 1,002,286 | 9.2 |
| | **Sum of the 17 markers** | | | **314,645,260** | **5,978.1** |

Pulled but never read (searched in `orion_ew/` and `dashboard/` on 2026-10-11): event_evidence, application_vendor, driver_date, os_release_id, bios_version, device_role_type, disk_total_space_gb.

Where each group is read:
- Core 4 tables -> the product (`ingest.telemetry_files`, lines 126-144: option-A weekly files when all 4 `.done` markers exist, plus `option_a_topup/` when complete).
- Logs -> research only (`logs.sources`, lines 57-61).
- Versions -> research only (`kg_impact.read_versions`).
- Extra tables -> `ingest.ingest_extra` (lines 361-400). It globs `data/monthly_pull/*/<table>.jsonl` (line 363), so it reads only the older uncompressed weekly pulls, not the option-A `.jsonl.gz` files. `ingest.run` does not call it; `features.extra_store` builds it on first use (lines 71-76). The current `artifacts/telemetry_extra.parquet` is dated 2026-10-04 (100,667 rows).

### 2.3 Telemetry, device and ticket counts

| Item | Value | Source |
|---|---|---|
| Telemetry device-days | 1,564,336 (no duplicate host-day) | counted 2026-10-11, `artifacts/telemetry.parquet` |
| Devices in telemetry / `devices.parquet` | 23,108 / 23,108 | counted 2026-10-11 |
| By pool | control_pull: 10,000 devices, 683,543 device-days; incident_pull: 13,108 devices, 880,793 device-days; both pools 2026-07-27 to 2026-10-09 | counted 2026-10-11 (`devices.pool` joined to telemetry) |
| How the 23,108 came about | S0 pull: 16,211 devices (12,781 monitored + 3,430 more SNOW ticket devices); top-up: 6,897 newly found ticket devices; total 23,108 | `THESIS_STATUS.md` lines 308, 269, 178 |
| `is_virtual` values | "No" 21,764; "Yes" 1,332; "" 4; "TSE-Error: Error" 3; "[no results]" 3; two other "TSE-Error: ..." values 1 each | counted 2026-10-11, `artifacts/devices.parquet` |
| Virtual machines by pool | control_pull 764, incident_pull 568; 80,425 device-days | counted 2026-10-11 |
| Tickets | 669,597 unique; 163,253 device-health (`is_hardware`) | counted 2026-10-11, `artifacts/incidents.parquet` |
| Fleet size used for weighting | 367,084 Orion devices, 27 Jul - 13 Sep 2026 | `orion_ew/config.py` lines 132-134 |

### 2.4 Pull scripts and BigQuery cost

Only costs written in `THESIS_STATUS.md` or in code comments are listed. List price constant: `USD_PER_TB = 6.25` (`scripts/pull_option_a.py` line 51).

| Pull | Script | Window | Cost as written | Source |
|---|---|---|---|---|
| S0 "option A": all 17 tables for monitored devices + SNOW ticket devices | `scripts/pull_option_a.py --message --approved --max-gb 12` | 2026-07-27 to 2026-10-09 (`START, END`, line 45) | "~6,067 GB billed in total (~$37.9 list)"; approved at "$37.91 list price" | `THESIS_STATUS.md` lines 308, 91 |
| S0 first run (stopped) | same | same | "only the ~6 GB lookup was billed" | `THESIS_STATUS.md` line 256 |
| S0 column fix | same | same | "+$0.14" | `THESIS_STATUS.md` line 257 |
| Top-up: 4 core tables for 6,897 new ticket devices | `scripts/pull_option_a.py --topup` | same | "92.8 GB scanned, $0.58 list; 466k device-days" | `THESIS_STATUS.md` line 269 |
| Fleet count | `scripts/fleet_count.sql` | 27 Jul - 13 Sep 2026 | "4.11 GB" | `orion_ew/config.py` line 132 |
| Older per-week incident-device pulls (`orion_week_2026-W35..W37`) | `experiments/pull_monthly_orion.py` | 30 days before each ticket week (docstring) | NOT FOUND | - |
| Older clean-control pull (`controls/`) | `experiments/pull_temporal_controls.py` | NOT FOUND | NOT FOUND | - |
| SNOW weeks | `scripts/pull_snow_weeks.py`, `experiments/pull_monthly_snow.py` | ISO weeks W35-W41 | REST API, not BigQuery | - |

Read-only counts from the markers: option-A `.done` files sum to 5,978.1 GB billed and 314,645,260 rows; top-up `.done` files sum to 86.9 GB billed and 2,536,105 rows (counted 2026-10-11). Three option-A markers show 0.0 GB (`application_crash_daily_log`, `device_daily_detail`, `device_driver_errors_daily_detail`). `THESIS_STATUS.md` says re-pulled tables came from BigQuery's cache, "0 GB billed" (lines 258, 260), but does not name the tables.

### 2.5 Raw data folder layout (`data/monthly_pull/`, 32G)

Sizes from `du -sh` on 2026-10-11. File names only; files marked (*) contain device identifiers and were not opened beyond a header or a count.

```
data/monthly_pull/                         32G
  snow_incidents_week_2026-W35.jsonl ... W41.jsonl     275M - 589M each (one SNOW ticket per line)
  snow_pull_state_2026-W38.json ... W41.json, snow_pull_state.json,
  snow_pull_state_aug26-sep13.json, snow_pull_state_sep14-oct10.json   4K each (resume offsets)
  orion_week_2026-W35/   5.9G   17 x <table>.jsonl + <table>.done   (older ticket-device pull)
  orion_week_2026-W36/   9.3G   same
  orion_week_2026-W37/   6.6G   same
  controls/              1.8G   4 core tables: <table>.jsonl          (older clean-control pull)
  option_a/              5.4G   17 x <table>.done, hosts.json (*), resolved_ticket_devices.csv (*)
    orion_week_2026-W31/ ... orion_week_2026-W41/   357M - 585M each: 17 x <table>.jsonl.gz + <table>.done
  option_a_topup/        42M    4 x <table>.done, resolved_ticket_devices.csv (*)
    orion_week_2026-W31/ ... orion_week_2026-W41/   3.0M - 4.2M each: 4 core x <table>.jsonl.gz + .done
data/bq/control_hosts.json (*)                      the fixed list of 10,000 control devices
```

### 2.6 Parquet schemas

Row counts from `pq.ParquetFile(...).metadata.num_rows`, columns and types from `pq.read_schema`, read on 2026-10-11. "Ids" = the file holds raw hostnames, serials or ticket numbers.

`artifacts/`:

| File | Rows | Columns (type) | Ids |
|---|---:|---|---|
| `alerts.parquet` | 19,990 | rank int64, host string, risk double, risk_any double, status string, open_ticket string, last_ticket ts, tickets_in_window int64, in_training bool, coverage_days int64, symptoms list<string>, symptom_ids list<string>, n_symptoms int64, pattern string, pattern_lift / pattern_support / pattern_rate double, likely_issue / likely_fix / pattern_issue / pattern_fix string, root_cause null, root_cause_conf null, root_cause_top3 string, references string, action string, drivers string, horizon_days int64, 9 evidence doubles (disk_pct_last, disk_pct_slope, disk_free_last, mem_util_mean, cpu_util_mean, crash_count_mean, event_total_mean, perf_score_last, uptime_last), model / manufacturer / chassis_type / operating_system / country string, ram_gb double, tier string, scored_at ts[ms], window_end ts[ms] (46 columns) | yes |
| `device_versions.parquet` | 6,174,676 | host dict<string>, kind dict<string>, factor dict<string>, first_day ts, last_day ts | yes |
| `devices.parquet` | 23,108 | host, pool, model, manufacturer, chassis_type, operating_system, os_version, is_virtual, country, serial_number string; ram_gb double; reboot_required string; last_detail_date string; first_seen ts, last_seen ts; days_reported int64 | yes |
| `incidents.parquet` | 669,597 | number string; opened_at, resolved_at, closed_at ts; state, priority, category, subcategory, short_description, description, close_notes, close_code, assignment_group, u_ci_class_name, u_serial_number, host, ci_host, match, issue_type, resolution string; is_hardware bool | yes |
| `kg_cases.parquet` | 4,482 | host string, incident_number string, ref_date ts, issue_type string, resolution string, label_hw int64, symptoms list<string>, title string | yes |
| `kg_edges.parquet` | 190 | source, source_type, target, target_type string; weight int64 | no |
| `log_anomaly_scores.parquet` | 757,750 | host string, d ts, pca float, iforest double, lof float, markov double, lstm_nll double, lstm_miss double, volume float, any_critical double, test bool, y_critical int64, y_ticket int64, known bool, split string | yes |
| `log_events.parquet` | 37,024,977 | host dict<string>, ts ts, day ts, level dict, source dict, event_id dict, template_id dict, n int32 | yes |
| `log_templates.parquet` | 151 | template_id string, events / devices / critical / error / warning int64, source, event_id, template string | possible (2 template tokens equal a device hostname; not inspected) |
| `patterns.parquet` | 455 | pattern_id string, size int64, pattern string, support / tickets_hw / tickets_any int64, rate_hw / rate_any / lift_hw / lift_any double, likely_issue string, issue_share double, likely_fix string, fix_share double, examples string, wilson_hw double | yes (`examples` holds ticket numbers) |
| `root_cause_cases.parquet` | 2,745 | number, host string; opened_at ts; week, root_cause, issue_type, short_description, fix_note, category string | yes |
| `shap_alerts.parquet` | 70 | host string, 15 metric doubles (one per metric group), profile double, background_risk double | yes |
| `telemetry.parquet` | 1,564,336 | host string, date ts, 15 metrics float32 (`config.METRICS`) | yes |
| `telemetry_extra.parquet` | 100,667 | host string, date ts, 28 extra metrics float32 (`config.EXTRA_METRICS`) | yes |
| `ticket_links.parquet` | 669,597 | number, parent_incident, problem_id string | yes |
| `ticket_meta.parquet` | 669,597 | number string, opened_at ts, category, assignment_group, host, resolution string, fixed_at ts, parent_incident, problem_id, week string | yes |
| `training_set.parquet` | 12,719 | host string, ref_date ts, label_any int64, label_hw int64, issue_type, resolution, incident_number, source string, coverage_days int64, week string; **135 feature columns** named `<metric>_<stat>` (15 metrics x 9 stats: mean, min, max, std, first, last, delta, slope, cusum), all double; profile_model, profile_manufacturer, profile_chassis, profile_os double (crc32 codes) | yes |
| `triage.parquet` | 116,494 | number, host string; opened_at ts; age_days int64; state, priority, category, subcategory, assignment_group, short_description, issue_type string; text_hw, telemetry_risk, fused_risk double; signals string; has_telemetry, misrouted bool; pattern, likely_fix, root_cause string; root_cause_conf double; root_cause_top3, references, dup_group string; dup_group_size int64 | yes |

`artifacts/eval/`:

| File | Rows | Columns (type) | Ids |
|---|---:|---|---|
| `b1_metric_anomaly_devicedays.parquet` | 566,810 | host string, d ts, iforest / pca / symptoms / cusum double, y int64, period string | yes |
| `b8_daily_scores.parquet` | 516,168 | host string, d ts, frozen / hw_rate / random double | yes |
| `m1_predictions.parquet` | 12,719 | fold string, y int64, hardware_model string, 4 score doubles ("Full model (telemetry + profile)", "Telemetry only", "Profile only", "Hardware-model ticket rate") | no |
| `m3_predictions.parquet` | 12,719 | fold, group, issue_type string; 5 score doubles ("Full model", "Telemetry only", "Profile only", "Full model trained on linked devices only", "Hardware-model ticket rate") | no |
| `m5_new_weeks_predictions.parquet` | 15,010 | host_seen_in_frozen_training bool, y int64, group string, week string, 4 score doubles (frozen model, current model, hardware-model rate, frozen-time hardware-model rate) | no |
| `oof_predictions.parquet` | 8,522 | device_key string (salted hash), y int64, score / prob double, ref_date / week / fold / issue_type string, other_ticket bool, hardware_model / os string, base_random / base_disk_pct / base_low_perf_score / base_app_crashes / base_logreg / base_hw_model_rate / alt_random_forest double | hashed |
| `s3_fusion_predictions.parquet` | 12,719 | fold string, y int64, 4 score doubles (metrics only, logs only, early fusion, late fusion) | no |
| `s3_fusion_prospective_predictions.parquet` | 9,453 | group, week string, y int64, same 4 score doubles | no |
| `w37_predictions.parquet` | 4,197 | same 18 columns as `oof_predictions.parquet` | hashed |

### 2.7 Other artifacts

| Artifact | What it holds | Source |
|---|---|---|
| `model.joblib` (262 MB) | dict: `models` (`hw`, `any`), `feature_cols` (= `C.FEATURE_COLS`, the 135 telemetry names only), `tiers`, `tier_method`, `calibration` | `orion_ew/model.py:run` lines 251-252 |
| `model_card.json` | keys generated_at, primary_target, algorithm, params, tuned, window, targets, text_model, data, limitations, model_card | read 2026-10-11 |
| `tuned_params.json` | generated_at 2026-10-10T13:51:44; window, predictor, features, text_model, kg, root_cause, calibration, provenance | read 2026-10-11 |
| `text_model.joblib` | dict `pipeline` (sklearn Pipeline: tfidf, clf) and `metrics` (`n_labeled` 84,323, `n_hardware` 56,444) | `labels.train_text_model` line 186; values from `model_card.json` `text_model` |
| `fusion.joblib` | dict: fusion object `TextOnly`, name "Text only (Signal A)", tuned True, cv_auc, cv_auc_std, previous_cv_auc | read 2026-10-11 |
| `root_cause_memory.joblib` | `RootCauseMemory` object with cases, cfg, idx, classes, prior, models, refs, text_only, text_refs | read 2026-10-11 |
| `population.json` | `feature_quantiles` (135 features x quantiles 5/10/20/50/80/90/95 of clean controls) and `metric_daily_quantiles` (15 metrics x p10/p50/p90) | `features.population_stats` lines 239-254 |
| `knowledge_graph.pkl` | pickled graph object | `graph.run` line 196 |
| `run_log.json` | finished_at and seconds per step of the last pipeline run | `run_pipeline.py` lines 90-91 |
| `ticket_embeddings.npy` | float16 array, shape (669,597, 384): all-MiniLM-L6-v2 embedding of title + first 300 characters of description | read 2026-10-11; `vectordb.ticket_text` / `embed` |
| `qdrant/` (2.6G) | local Qdrant store (`.lock`, `collection/`, `meta.json`), collection "tickets" | `orion_ew/vectordb.py` line 30 |
| `eval/b1_thresholds.json`, `eval/b4_summary.json`, `eval/b5_threshold.json` | keys: (ticket, critical); (tested, s4_rule, bh_survivors, bundles, replicate_bh, mh_significant); (threshold, template_n, window_days, chosen_on) | read 2026-10-11 |
| `frozen/2026-09-13/` | 9 files: model.joblib, model_card.json, tuned_params.json, text_model.joblib, population.json, fusion.joblib, root_cause_memory.joblib, patterns.parquet, kg_cases.parquet | `outputs/thesis/FROZEN_MODEL.md` |
| `pre_s0/`, `pre_d11/`, `pre_topup/` | snapshots before S0, D11 and the top-up: model_card.json, training_set.parquet, tuned_params.json and a `tuning/` copy (pre_s0 also alerts, devices, incidents, telemetry, device_versions parquet) | listed 2026-10-11 |
| `feedback.jsonl` | does not exist (listed 2026-10-11); `model_card.json` `data.feedback_rows` = 0 | `orion_ew/feedback.py` |

## 3. Ingest

Entry point: `orion_ew/ingest.py:run` (lines 403-408). Order: telemetry first, then tickets, because ticket linking needs the device table.

### 3.1 Value parsing

Orion sends many numbers as text: range buckets ("1-4"), values with units ("C: 34%", "157 GB") and sentinels. Verbatim (`orion_ew/ingest.py`, lines 41-63):

```python
_NUM = re.compile(r"\d+(?:\.\d+)?")
_RANGE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*$")
_MISSING = {"", "none", "nan", "null", "[no results]", "no data", "n/a"}


def parse_value(raw):
    """Orion value -> float. Handles buckets, units ('C: 34%', '157 GB') and sentinels."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw == raw else None
    s = str(raw).strip()
    low = s.lower()
    if low in _MISSING or low.startswith("not available") or "error" in low:
        return None
    if low.startswith("less than"):
        m = _NUM.search(s)
        return float(m.group()) / 2 if m else None
    m = _RANGE.match(s)
    if m:
        return (float(m.group(1)) + float(m.group(2))) / 2
    m = _NUM.search(s)
    return float(m.group()) if m else None
```

Rules in order, with outputs checked on 2026-10-11 by calling `parse_value` read-only:

| # | Rule | Example in -> out |
|---|---|---|
| 1 | `None` -> None | None -> None |
| 2 | Python number -> float; NaN -> None | 3 -> 3.0; nan -> None |
| 3 | sentinel text, text starting "not available", or any text containing "error" -> None | "[no results]" -> None; "TSE-Error: Error" -> None |
| 4 | "less than X" -> X / 2 | "less than 1" -> 0.5 |
| 5 | whole text is a range "a-b" -> midpoint | "1-4" -> 2.5; "100-199" -> 149.5 |
| 6 | else the first unsigned number in the text | "C: 34%" -> 34.0; "157 GB" -> 157.0 |
| 7 | no number -> None | "abc" -> None |

Side effects of rule 6 (same check): "-5" -> 5.0 (minus sign lost), "1,234" -> 1.0, "Disk 1: 34%" -> 1.0. The BigQuery twin is `orion_ew/acquire.py:num` (lines 30-41), not used by the pipeline.

### 3.2 One row per device-day

Each worker (`_read_table`, lines 80-112) keys every row by `(short host, load_date[:10])`. Performance and detail values: non-null values update the day's dict. Event counts: max per (device, day, event category). App crashes: max per (device, day, process). The merge across files and the row build (verbatim, `orion_ew/ingest.py:ingest_telemetry`, lines 147-181):

```python
def ingest_telemetry(log=print):
    jobs, controls = telemetry_files()
    log(f"  parsing {len(jobs)} telemetry files in parallel" + (" (option-A weekly pull)" if controls else "") + "...")
    daily, counts, attrs, present, pool_of = {}, defaultdict(dict), {}, set(), {}
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        results = ex.map(_read_table, [(p, t) for _, p, t in jobs])
        for (pool, path, _), (table, d, c, a, pres) in zip(jobs, results):
            for key, vals in d.items():
                daily.setdefault(key, {}).update(vals)
            for key, vals in c.items():
                slot = counts[key]
                for k, v in vals.items():
                    slot[k] = max(slot.get(k, 0.0), v)
            for host, rec in a.items():
                if host not in attrs or rec["_day"] >= attrs[host]["_day"]:
                    attrs[host] = rec
            present |= pres
            for host, _ in pres:
                if controls is not None:
                    pool_of[host] = "control_pull" if host in controls else "incident_pull"
                elif pool_of.get(host) != "incident_pull":
                    pool_of[host] = pool
            log(f"    done {table} ({pool or os.path.basename(os.path.dirname(path))})")

    rows = []
    for host, day in present:
        vals = daily.get((host, day), {})
        row = {"host": host, "date": day}
        row.update({m: vals.get(m, np.nan) for m in list(PERF_FIELDS) + list(DETAIL_FIELDS)})
        evt = counts.get((host, day), {})
        row["event_total"] = sum(v for (kind, _), v in evt.items() if kind == "evt")
        for cat, metric in EVENT_CATS.items():
            row[metric] = evt.get(("evt", cat), 0.0)
        row["crash_count"] = sum(v for (kind, _), v in evt.items() if kind == "crash")
        rows.append(row)
```

What this means:
- A device-day exists if any of the 4 core tables has a row for it (`present`).
- Missing level metrics stay NaN. Count metrics (`event_*`, `crash_count`) become 0 when no row exists.
- `event_total` sums every category, not only the four named ones.
- Device attributes come from the latest `device_daily_detail` day (`last_detail_date`).
- Check: `artifacts/telemetry.parquet` has 0 duplicate (host, date) pairs (counted 2026-10-11).

### 3.3 De-duplication

| Data | Rule | Where |
|---|---|---|
| Telemetry | dict keyed by (host, day): overlapping weekly pulls collapse to one device-day; counts take the max | `ingest_telemetry` (above) |
| Tickets | one row per ticket `number`, keep the last (files are read in sorted week order, so the latest week file wins); rows without `opened_at` dropped | `ingest_incidents` (below) |
| System events (extra tables, old layout) | event identity = crc32 of `time_created|event_id|source`; counted on the event's own date | `_read_extra` (lines 289-352) |

Verbatim (`orion_ew/ingest.py:ingest_incidents`, lines 220-243):

```python
def ingest_incidents(log=print, dev=None):
    paths = sorted(glob.glob(str(C.MONTHLY / "snow_incidents_week_*.jsonl")))
    with ProcessPoolExecutor(max_workers=min(4, len(paths) or 1)) as ex:
        records = [r for chunk in ex.map(_read_incidents, paths) for r in chunk]
    inc = pd.DataFrame(records).drop_duplicates(subset=["number"], keep="last")
    for col in ("opened_at", "resolved_at", "closed_at"):
        inc[col] = pd.to_datetime(inc[col], errors="coerce")
    inc = inc.dropna(subset=["opened_at"]).reset_index(drop=True)
    for col in inc.columns:
        if inc[col].dtype == object:
            inc[col] = inc[col].astype("string")
    if dev is None and C.DEVICES.exists():
        dev = pd.read_parquet(C.DEVICES)
    if dev is not None:
        inc = link_serials(inc, dev)
        by = inc["match"].value_counts()
        log(f"  linked to monitored devices: {by.get('hostname', 0):,} by hostname + {by.get('serial', 0):,} by "
            f"serial number ({inc.loc[inc['match'] == 'serial', 'host'].nunique():,} devices)")
    for col in ("ci_host", "match", "host"):
        if col in inc:
            inc[col] = inc[col].astype("string")
    inc.to_parquet(C.INCIDENTS, index=False)
    log(f"  incidents: {len(inc):,} unique tickets, {inc['host'].replace('', pd.NA).nunique():,} devices")
    return inc
```

`incidents.parquet` keeps every ticket of every pulled week (W35-W41). `LABEL_END` is applied later, in `features` and `memory`, not here.

### 3.4 Ticket-to-device linking

Step 1, hostname: `host` = short name of the ticket's `cmdb_ci` (`_read_incidents`, line 119). Step 2, serial: only when that host is not a known device. Verbatim (`orion_ew/ingest.py`, lines 38-39 and `link_serials`, lines 204-217):

```python
JUNK_SERIALS = {"", "none", "null", "n/a", "na", "0", "default string", "to be filled by o.e.m.",
                "system serial number", "[no results]"}
```

```python
def link_serials(inc, dev):
    """Tickets whose CI name is not a monitored hostname are linked by the device serial number."""
    sn = dev[["host", "serial_number"]].dropna()
    sn = sn.assign(sn=sn["serial_number"].str.strip().str.lower())
    sn = sn[~sn["sn"].isin(JUNK_SERIALS)]
    owners = sn.groupby("sn")["host"].nunique()
    s2h = sn[sn["sn"].isin(owners[owners == 1].index)].drop_duplicates("sn").set_index("sn")["host"]
    inc["ci_host"] = inc["host"]
    known = inc["host"].isin(set(dev["host"])).to_numpy()
    via = inc["u_serial_number"].fillna("").str.strip().str.lower().map(s2h)
    use = ~known & via.notna().to_numpy()
    inc.loc[use, "host"] = via[use]
    inc["match"] = np.where(known, "hostname", np.where(use, "serial", "none"))
    return inc
```

Rules:
- Hostname wins. A ticket whose CI is a known device is never re-linked, even if its serial points to another device.
- A serial is used only if it is not junk and belongs to exactly one device. Shared serials are dropped.
- "Known device" = any host in `devices.parquet`, including virtual machines (VMs are removed later, section 3.6).

Counts (counted 2026-10-11 from `artifacts/devices.parquet` and `artifacts/incidents.parquet`):

| Item | Count |
|---|---:|
| Devices with a junk serial | 4 |
| Serials shared by more than one device (not used) | 277 serials on 640 devices |
| Serials with exactly one owner (usable) | 22,464 |
| Tickets linked by hostname | 9,251 (6,843 devices) |
| Tickets linked by serial | 7,902 (6,410 devices) |
| Tickets not linked | 652,444 |
| Linked tickets in total | 17,153 on 12,756 devices (`THESIS_STATUS.md` line 178 also says 17,153) |

### 3.5 Pool assignment (control vs incident)

`telemetry_files` (lines 126-144) decides the source. When all 4 option-A core markers exist, it returns the fixed control list from `acquire.control_hosts()` (line 133; file `data/bq/control_hosts.json`, 10,000 hosts counted 2026-10-11). Then a device is `control_pull` if it is on that list, else `incident_pull` (line 166). In the older layout, the folder decides and `incident_pull` wins over `control_pull` (lines 167-168).

| Pool | Devices (counted 2026-10-11, `devices.parquet`) |
|---|---:|
| control_pull | 10,000 |
| incident_pull | 13,108 |

The pool is not the label. 252 control-pool devices have a ticket in `incidents.parquet`; `build_training_set` removes every device with a ticket from the controls (section 5), and 59 control-pool devices appear in the training set as ticket rows (counted 2026-10-11).

### 3.6 Virtual-machine flag (D10)

Verbatim (`orion_ew/features.py:virtual_hosts`, lines 37-42, and `TelemetryStore.__init__`, lines 48-54):

```python
def virtual_hosts():
    """D10: hosts Orion reports as virtual machines."""
    if not C.DEVICES.exists():
        return set()
    d = pd.read_parquet(C.DEVICES, columns=["host", "is_virtual"])
    return set(d.loc[d["is_virtual"] == "Yes", "host"])
```

```python
    def __init__(self, tel=None, metrics=None, bad_low=None):
        self.metrics = list(metrics or C.METRICS)
        bad_low = C.BAD_LOW if bad_low is None else bad_low
        self.sign = np.array([-1.0 if m in bad_low else 1.0 for m in self.metrics])
        tel = pd.read_parquet(C.TELEMETRY) if tel is None else tel
        if C.EXCLUDE_VIRTUAL:
            tel = tel[~tel["host"].isin(virtual_hosts())]
```

- Only the exact value "Yes" marks a VM. Error strings and empty values count as physical.
- `EXCLUDE_VIRTUAL`: default True (`config.py` line 59), no tuned key, production True. Comment (lines 57-58): VMs "have no physical hardware to fail; they are dropped from the telemetry store, so they are never trained on, scored or alerted."
- VMs stay in `telemetry.parquet` and `devices.parquet`; they are removed when the in-memory store is built. Other users of the flag: `logs.log_hosts` (line 54), `backtest`, `monitoring`, `outcomes`, `fleet_new_weeks`.
- Counts (2026-10-11): 1,332 VMs of 23,108 devices (5.8%); 764 of the 10,000 controls (7.6%); 80,425 device-days. Store after exclusion: 21,776 devices.

### 3.7 Data funnel

All counts counted on 2026-10-11 from the named artifacts, replaying the filters of `link_serials`, `TelemetryStore` and `build_training_set` read-only.

```mermaid
flowchart TD
  A["Raw SNOW lines: 718,386<br/>(7 weekly files)"] --> B["Unique tickets: 669,597<br/>incidents.parquet"]
  B --> C["Linked to an Orion device: 17,153<br/>hostname 9,251 + serial 7,902<br/>12,756 devices"]
  C --> D["On a non-VM device (store): 16,530<br/>12,188 devices"]
  D --> E["Opened on or before LABEL_END: 6,423<br/>5,023 devices<br/>device-health: 1,261 tickets, 1,029 devices"]
  E --> F["Candidate rows: 14,776<br/>1,029 device-health + 3,994 other-ticket<br/>+ 9,753 controls (764 VMs)"]
  F --> G["Training rows (coverage >= 14 days): 12,719<br/>949 device-health + 3,533 other-ticket + 8,237 controls"]
```

| Step | Tickets | Devices | Device-health | Source |
|---|---:|---:|---:|---|
| Raw SNOW lines | 718,386 | - | - | line count of `snow_incidents_week_*.jsonl` |
| Unique tickets | 669,597 | - | 163,253 tickets | `incidents.parquet` |
| Linked by hostname / serial | 9,251 / 7,902 | 6,843 / 6,410 | 1,849 / 1,274 tickets | `incidents.parquet` (`match`) |
| Linked, on a non-VM device | 16,530 | 12,188 | - | + `devices.is_virtual` |
| ... opened <= 2026-09-13 | 6,423 | 5,023 | 1,261 tickets on 1,029 devices | + `LABEL_END` |
| ... opened after 2026-09-13 (not labels) | 10,107 | 7,935 | - | same |
| Training rows before the coverage filter | - | 14,776 | 1,029 | `build_training_set` logic |
| Training rows (`training_set.parquet`) | - | 12,719 | 949 | `artifacts/training_set.parquet`; also `model_card.json` `data` (12,719 / 4,482 with a ticket / 949) |

Dropped by the coverage filter: 80 device-health, 461 other-ticket, 1,516 controls (764 VMs with no telemetry in the store + 752 with fewer than 14 days).

### 3.8 Discrepancies and observations (sections 2-3)

1. `artifacts/model_card.json` `model_card.training_data.linking` says "814 of 74,652 device-health tickets ... 501 become training positives". The text is hard-coded in `orion_ew/model_card.py:build` (lines 120-121). Current data: 1,273 linked device-health tickets of 67,772 opened on or before 2026-09-13 (746 hostname + 527 serial; counted 2026-10-11) and 949 positives. 501 is the frozen model's count (`outputs/thesis/FROZEN_MODEL.md`: 123 + 213 + 165).
2. `THESIS_STATUS.md` line 308 gives 100,725 and 92,000 tickets for W40 and W41; the raw files have 144,225 and 95,250 lines and the parquet has 100,723 and 91,088 unique tickets opened in those weeks. Repeated lines and the opened-week vs created-week difference may explain it; not verified.
3. `THESIS_STATUS.md` line 308 says "~6,067 GB billed in total"; the 17 option-A markers sum to 5,978.1 GB. Top-up: "92.8 GB scanned" (line 269) vs markers 86.9 GB. The gap may be the device-resolve queries, which have no marker; not verified.
4. `ingest.ingest_extra` reads only the older uncompressed pulls (line 363), so `telemetry_extra.parquet` (2026-10-04) does not use the option-A extra tables pulled for every device.
5. Two pulled tables (`network_adapter_daily_detail`, `dhcp_interface_daily_detail`, 57.2 GB billed together) and seven pulled columns are never read.
6. `parse_value` drops a minus sign and takes the first number in any text (rule 6 above).
7. `scripts/pull_snow_weeks.py` calls the SNOW API with TLS certificate checks switched off (`verify=False`, line 42). Not in scope to change; noted for security review.

### 3.9 Could not verify (sections 2-3)

- Which option-A tables were billed 0.0 GB because of the BigQuery cache.
- BigQuery cost of the older pulls (`orion_week_2026-W35..W37`, `controls/`): NOT FOUND.
- Whether all 669,597 unique ticket numbers had an `opened_at` before `dropna` (the raw files were not re-parsed).

## 4. Labels

Entry point: `orion_ew/labels.py:run` (lines 193-201). It reads `incidents.parquet`, adds `issue_type`, `resolution` and `is_hardware`, writes the file back, then trains the Signal A text model. It labels every ticket (W35-W41); `LABEL_END` is not used here.

### 4.1 Issue type: what the ticket is about

Text = `short_description + description + category + subcategory`, lower case (`ticket_text`, lines 120-122). Verbatim (`orion_ew/labels.py`, lines 20-43):

```python
# Ordered: on a tie in hit count, the earlier type wins.
ISSUE_RULES = [
    ("Disk / Storage", [r"\bdisk\b", r"disk space", r"low disk", r"\bstorage\b", r"hard drive",
                        r"\bhdd\b", r"\bssd\b", r"c:? ?drive", r"drive (is )?full"]),
    ("Crash / Freeze", [r"\bcrash", r"blue ?screen", r"\bbsod\b", r"freez", r"\bhang", r"hung",
                        r"not responding", r"unresponsive", r"black screen"]),
    ("Performance / Slowness", [r"\bslow\b", r"slowness", r"performance", r"sluggish", r"\blag",
                                r"high cpu", r"\bcpu\b", r"\bmemory\b", r"\bram\b",
                                r"out of memory"]),
    ("Boot / Power", [r"won'?t boot", r"not boot", r"\bboot", r"won'?t (turn|power) on",
                      r"\bpower\b", r"\bshut ?down", r"\breboot", r"\brestart", r"battery"]),
    ("Hardware Fault", [r"hardware", r"overheat", r"\bfan\b", r"thermal", r"motherboard",
                        r"\bdriver\b", r"device manager", r"keyboard", r"\bmouse\b", r"\bmonitor\b",
                        r"docking", r"\bdock\b", r"printer", r"scanner", r"peripheral"]),
    ("Network", [r"network", r"\bwi-?fi\b", r"wireless", r"\blan\b", r"ethernet",
                 r"connectivity", r"no internet", r"latency", r"\bdns\b", r"\bvpn\b",
                 r"\bip address\b", r"outage"]),
    ("Access / Account", [r"password", r"2-?step", r"verification", r"\bmfa\b", r"log ?in",
                          r"\baccount\b", r"unlock", r"locked out", r"\baccess\b",
                          r"permission", r"authentication", r"enroll"]),
    ("Software / Application", [r"install", r"license", r"outlook", r"\bemail\b", r"mailbox",
                                r"\bteams\b", r"sharepoint", r"onedrive", r"application",
                                r"software", r"update", r"error message", r"\bapp\b"]),
]
```

### 4.2 Resolution: how the ticket was fixed (root-cause classes)

Text = the fix part of the close notes plus `close_code`, lower case (section 4.4). Verbatim (`orion_ew/labels.py`, lines 45-79):

```python
RESOLUTION_RULES = [
    ("Hardware replaced / repaired", [r"replac", r"\brma\b", r"swap", r"new (unit|device|drive|battery|laptop|pc)",
                                      r"repair", r"reseat", r"whole unit", r"depot",
                                      r"laptop is ready", r"collect the (laptop|device|pc)",
                                      r"hardware (issue|fault|failure)"]),
    ("Reimage / rebuild", [r"reimag", r"re-?image", r"rebuild", r"re-?build", r"wipe",
                           r"reinstall(ed)? (os|windows)"]),
    ("Disk cleanup", [r"clean ?up", r"cleared (space|disk|temp)", r"freed", r"disk space",
                      r"deleted (files|temp)", r"temp files"]),
    ("Restart / power cycle", [r"reboot", r"restart", r"power ?cycle", r"power cycled"]),
    ("Driver / patch update", [r"driver", r"\bpatch(ed|es|ing)?\b", r"bios", r"firmware", r"windows update",
                               r"os (was )?updated", r"cumulative update"]),
    ("Software fix / reinstall", [r"reinstall", r"repaired (app|application|office)",
                                  r"cleared cache", r"configured", r"\bprofile\b",
                                  r"certificate", r"license", r"redeploy", r"re-?deploy",
                                  r"vm is (in )?running", r"cache", r"connexus", r"cookies", r"browser",
                                  r"application (was )?(re)?installed"]),
    ("Access / account fix", [r"reset password", r"password reset", r"unlock", r"enroll",
                              r"access (granted|provided)", r"permission", r"\bsamp\b", r"\bvip\b",
                              r"2sv", r"two step", r"2-?step", r"\bsso\b", r"appsso", r"credential",
                              r"password", r"account (is )?expired", r"\bvpn\b", r"security checks",
                              r"\bmfa\b", r"authenticat", r"added .* to the .*group", r"sharepoint"]),
    ("Network fix", [r"network", r"\bwi-?fi\b", r"cable", r"\bport\b", r"switch", r"\bnic\b",
                     r"\bdns\b", r"\bdhcp\b", r"pc is online", r"back online", r"connectivity"]),
    ("Auto-cleared / monitoring", [r"auto(matically)? (resolved|closed|cleared)",
                                   r"alert cleared", r"self[- ]resolved", r"no longer",
                                   r"cleared", r"recovered", r"task associated with alert",
                                   r"\balert\d+", r"recycler is closed"]),
    ("Known problem / workaround", [r"workaround", r"parent prb", r"related problem", r"\bprb\d+",
                                    r"known (issue|error)"]),
    ("User guidance / no fault", [r"guided", r"assisted (the )?user", r"no issue", r"working as",
                                  r"no fault", r"resolved by caller", r"closed by caller",
                                  r"user confirmed", r"duplicate", r"advised the user",
                                  r"issue (got )?resolved", r"able to (login|connect|access)"]),
]
```

Default when nothing matches or the text is empty: "Unresolved / other" (`label_incidents`, lines 133-134).

### 4.3 Order of the rules and the tie rule

Verbatim (`orion_ew/labels.py:_best`, lines 111-117, and `label_incidents`, lines 125-136):

```python
def _best(text, rules, default):
    best, best_hits = default, 0
    for name, regs in rules:
        hits = sum(1 for r in regs if r.search(text))
        if hits > best_hits:
            best, best_hits = name, hits
    return best
```

```python
def label_incidents(inc):
    text = ticket_text(inc)
    res_text = [(fix_section(n) + " " + c).lower() if fix_section(n) or not n.strip() else ""
                for n, c in zip(inc["close_notes"].fillna(""), inc["close_code"].fillna(""))]
    out = inc.copy()
    out["issue_type"] = ["Software / Application" if NOT_DEVICE_RE.search(t) else
                         "Peripheral / Accessory" if PERIPHERAL_RE.search(t) else _best(t, _ISSUE_RE, "Other")
                         for t in text]
    out["resolution"] = [_best(t, _RES_RE, "Unresolved / other") if t.strip() else "Unresolved / other"
                         for t in res_text]
    out["is_hardware"] = out["issue_type"].isin(C.HW_ISSUE_TYPES)
    return out
```

```mermaid
flowchart TD
  T[ticket text, lower case] --> N{"contains 'live caption'?<br/>NOT_DEVICE_RE"}
  N -- yes --> SW[Software / Application]
  N -- no --> P{"PERIPHERAL_RE matches?"}
  P -- yes --> PA[Peripheral / Accessory]
  P -- no --> B["_best over ISSUE_RULES<br/>most patterns matched wins;<br/>tie: earlier rule; none: Other"]
  B --> H{"type in HW_ISSUE_TYPES?"}
  H -- yes --> Y[is_hardware = True]
  H -- no --> X[is_hardware = False]
```

Rules in plain words:
1. Issue type: "live caption" first, then peripherals, then the 8 rule groups.
2. Score = how many patterns of a group match (not how many times). A group must beat the current best strictly, so on a tie the earlier group in the list wins. With 0 hits the default stays.
3. Regexes are compiled without `re.I`; both texts are lower-cased first (lines 81-82, 122, 127).
4. Resolution: the same `_best` over `RESOLUTION_RULES`. If the close note is not empty but its fix section is empty (cancelled dispatch), the text is "" and the result is "Unresolved / other", even when `close_code` is set (line 127).

### 4.4 Special cases

Verbatim (`orion_ew/labels.py`, lines 83-108):

```python
# PC telemetry cannot observe these devices failing, so they are never device-health tickets.
PERIPHERAL_RE = re.compile(r"printer|scanner|signature pad|lexmark|epson|zebra|keyboard|\bmouse\b|"
                           r"\bmonitor\b|\bdock|headset|webcam|charging cable|peripheral|label printer")
# Accessibility-feature campaign filed as "Windows Driver Reinstall": 50/75 closed as user guidance, not a device fault.
NOT_DEVICE_RE = re.compile(r"live caption")
HW_RES = {"Hardware replaced / repaired", "Reimage / rebuild", "Disk cleanup",
          "Restart / power cycle", "Driver / patch update"}
SW_RES = {"Software fix / reinstall", "Access / account fix"}
FIX_MARKERS = re.compile(r"(resolution notes?|resolution|action taken|root cause|fix|resolved by|solution)\s*[:\-]",
                         re.I)
FIX_TAIL_CHARS = 400


def fix_section(note):
    """The part of a close note that says what fixed it - long notes also describe the symptoms."""
    note = re.sub(r"\s+", " ", note or "").strip()
    if re.search(r"dispatch status: cancel", note, re.I) and not re.search(r"resolution notes", note, re.I):
        return ""
    hits = list(FIX_MARKERS.finditer(note))
    if hits:
        return note[hits[-1].end():].strip()
    if len(note) <= FIX_TAIL_CHARS:
        return note
    tail = note[-FIX_TAIL_CHARS:]
    cut = max(tail.find(". "), tail.find(" -"))
    return tail[cut + 2:].strip() if cut >= 0 else tail[tail.find(" ") + 1:].strip()
```

| Case | Rule |
|---|---|
| "Live caption" campaign | any ticket text with "live caption" -> "Software / Application", never device health (`NOT_DEVICE_RE`, line 87) |
| Peripherals | printer, scanner, signature pad, Lexmark, Epson, Zebra, keyboard, mouse, monitor, dock*, headset, webcam, charging cable, peripheral, label printer -> "Peripheral / Accessory" (`PERIPHERAL_RE`, lines 84-85) |
| Fix section | collapse spaces; if a fix marker exists (resolution notes, resolution, action taken, root cause, fix, resolved by, solution, followed by ":" or "-"; case-insensitive) take the text after the **last** marker; else a note of 400 characters or less is used whole; else the last 400 characters, cut after the first sentence break |
| Dispatch cancel | "dispatch status: cancel" without "resolution notes" -> empty fix section -> "Unresolved / other" |

Effect of the order: the Hardware Fault patterns keyboard, mouse, monitor, dock, printer, scanner and peripheral can almost never decide a type, because `PERIPHERAL_RE` is checked first and contains the same words ("docking" can still fire when not at a word start).

### 4.5 Device-health (hardware) issue types

`HW_ISSUE_TYPES` (`orion_ew/config.py`, lines 140-141): Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power, Hardware Fault. Code default only; no tuned key; production = default. `is_hardware` = issue type in this set (`label_incidents`, line 135). This is the target of the alerting model (`label_hw`, section 5).

### 4.6 Text-model target (Signal A)

Verbatim (`orion_ew/labels.py:resolution_target`, lines 139-144, and `text_dataset`, lines 164-168):

```python
def resolution_target(resolution):
    if resolution in HW_RES:
        return 1
    if resolution in SW_RES:
        return 0
    return -1
```

```python
def text_dataset(inc):
    y_all = inc["resolution"].map(resolution_target)
    lab = inc[y_all >= 0]
    x = (lab["short_description"].fillna("") + " " + lab["description"].fillna("")).values
    return lab, x, y_all[y_all >= 0].values, ticket_template(lab).values
```

- Target 1 (hardware fix): Hardware replaced / repaired, Reimage / rebuild, Disk cleanup, Restart / power cycle, Driver / patch update.
- Target 0 (software / access fix): Software fix / reinstall, Access / account fix.
- Dropped (-1): Network fix, Auto-cleared / monitoring, Known problem / workaround, User guidance / no fault, Unresolved / other.
- Input: title + description only (no category). All tickets are used, W35-W41.
- So the text model learns "was it fixed like hardware?" (from close notes), while the alerting model learns "is it a device-health ticket?" (from the ticket's own words). The two labels are different.
- Size: 84,323 labelled tickets, 56,444 hardware (`artifacts/model_card.json` `text_model`). Same numbers from the resolution counts below: 37,927 + 496 + 327 + 11,748 + 5,946 = 56,444 and 20,531 + 7,348 = 27,879.
- Model settings: section 0.4 (`TEXT_MODEL_CFG`, tuned by study 3).

### 4.7 Label counts

Counted on 2026-10-11 from `artifacts/incidents.parquet` (all 669,597 tickets):

| Issue type | Tickets | | Resolution | Tickets |
|---|---:|---|---|---:|
| Software / Application | 254,072 | | Unresolved / other | 424,217 |
| Hardware Fault (hw) | 101,785 | | Auto-cleared / monitoring | 96,259 |
| Other | 85,787 | | Hardware replaced / repaired | 37,927 |
| Access / Account | 71,114 | | User guidance / no fault | 36,197 |
| Peripheral / Accessory | 69,961 | | Access / account fix | 20,531 |
| Performance / Slowness (hw) | 25,464 | | Known problem / workaround | 15,351 |
| Network | 25,410 | | Network fix | 13,250 |
| Boot / Power (hw) | 20,837 | | Restart / power cycle | 11,748 |
| Crash / Freeze (hw) | 12,355 | | Software fix / reinstall | 7,348 |
| Disk / Storage (hw) | 2,812 | | Driver / patch update | 5,946 |
| | | | Reimage / rebuild | 496 |
| | | | Disk cleanup | 327 |

Device-health tickets: 163,253. Training positives by issue type (counted from `training_set.parquet`, `label_hw` = 1): Hardware Fault 534, Performance / Slowness 181, Boot / Power 99, Crash / Freeze 96, Disk / Storage 39 (949).

Root-cause classes in the memory: `resolution` without "Unresolved / other"; classes with fewer than 15 cases become "Other fix" (`orion_ew/memory.py:build_cases`, lines 52-61, `MIN_CLASS` = 15, line 36). `root_cause_cases.parquet` (2,745 cases, counted 2026-10-11): Access / account fix 1,124; User guidance / no fault 533; Hardware replaced / repaired 369; Software fix / reinstall 294; Restart / power cycle 143; Network fix 127; Known problem / workaround 71; Driver / patch update 49; Disk cleanup 17; Auto-cleared / monitoring 16; Other fix 2. The alert scope `DEVICE_SCOPE` (lines 39-40) is Hardware replaced / repaired, Restart / power cycle, Driver / patch update, Disk cleanup, Software fix / reinstall, Network fix.

### 4.8 Discrepancies and observations (section 4)

1. The `labels.py` module docstring (lines 5-6) says the text model is "tuned in experiments/signal_a_monthly_tuning.py (5,344 combinations)". Production uses `tuned_params.json` `text_model`, chosen by study 3 (`orion_ew/tuning/text.py`; `outputs/tuning/3_text_summary.txt`, "Chosen: Logistic Regression (C=10, class_weight=None, min_df=1, ...").
2. Seven Hardware Fault patterns overlap `PERIPHERAL_RE` and are almost dead (4.4).
3. A cancelled dispatch note hides a non-empty `close_code` (4.3, rule 4).
4. The text model is trained on tickets up to 2026-10-10, after `LABEL_END`.

## 5. Populations and sampling

Entry point: `orion_ew/features.py:build_training_set` (lines 179-227), called by the `features` step with `lookback` = `C.LOOKBACK` and `min_coverage` = `C.MIN_COVERAGE` (production 21 and 14, section 0.4). Tuning studies call the same function in memory with other window values (`orion_ew/tuning/common.py:Context.training_set`, `write=False`).

### 5.1 How rows are chosen

Verbatim, part 1 (`orion_ew/features.py`, lines 179-205):

```python
def build_training_set(store, inc, devices, feedback=None, log=print, lookback=None, min_coverage=None,
                       write=True):
    """Positives: devices with a ticket (ref = first ticket). Negatives: clean controls."""
    lookback = lookback or C.LOOKBACK
    min_coverage = C.MIN_COVERAGE if min_coverage is None else min_coverage
    inc = inc[inc["host"].fillna("").str.len() > 0]
    inc = inc[inc["host"].isin(store.index)].sort_values("opened_at")
    # Tickets after the last label day have no matching window; those devices are not clean controls either.
    labelled = inc[inc["opened_at"].dt.normalize() <= from_day(label_last_day(store))]
    first = labelled.groupby("host").first()
    if C.OTHER_TICKETS_AS_NEGATIVES:   # D11: a device-health device is referenced at its first device-health ticket
        hw = labelled[labelled["is_hardware"].astype(bool)].groupby("host").first()
        first = pd.concat([hw, first[~first.index.isin(hw.index)]])
    first = first.reset_index()
    pos = pd.DataFrame({"host": first["host"], "ref_date": first["opened_at"].dt.normalize(),
                        "label_any": 1, "label_hw": first["is_hardware"].astype(int),
                        "issue_type": first["issue_type"], "resolution": first["resolution"],
                        "incident_number": first["number"], "source": "incident"})

    ctrl_hosts = devices.loc[devices["pool"] == "control_pull", "host"]
    ctrl_hosts = sorted(set(ctrl_hosts) - set(inc["host"]))
    rng = np.random.default_rng(C.RANDOM_STATE)
    refs = rng.choice(pos["ref_date"].values, size=len(ctrl_hosts), replace=True)
    neg = pd.DataFrame({"host": ctrl_hosts, "ref_date": pd.to_datetime(refs), "label_any": 0,
                        "label_hw": 0, "issue_type": "None", "resolution": "None",
                        "incident_number": "", "source": "control"})
    parts = [pos, neg]
```

Verbatim, part 2 (lines 206-227):

```python
    if feedback is not None and len(feedback):
        from . import feedback as FB
        feedback, dropped = FB.usable(feedback, set(pos.loc[pos["label_hw"] == 1, "host"]))
        log(f"  feedback: {len(feedback)} rows used" + "".join(f" | {n} dropped: {r}" for r, n in dropped.items() if n))
        parts.append(feedback)
    rows = pd.concat(parts, ignore_index=True)

    end_days = [to_day(r) - C.GAP for r in rows["ref_date"]]
    x, cov = feature_matrix(store, rows["host"].tolist(), end_days, lookback - C.GAP)
    rows["coverage_days"] = cov
    keep = cov >= min_coverage
    rows = rows[keep].reset_index(drop=True)
    feat = pd.DataFrame(x[keep], columns=C.FEATURE_COLS)
    feat[C.PROFILE_COLS] = profile_codes(rows["host"], devices)
    iso = rows["ref_date"].dt.isocalendar()
    rows["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    out = pd.concat([rows, feat], axis=1)
    if write:
        out.to_parquet(C.TRAINING_SET, index=False)
        log(f"  training set: {len(out):,} devices ({int(out['label_any'].sum()):,} with a ticket, "
            f"{int(out['label_hw'].sum()):,} device-health) - {int((~keep).sum()):,} dropped for <{min_coverage} days")
    return out
```

The alerting target then uses every row (verbatim, `orion_ew/model.py:target_frame`, lines 31-36):

```python
def target_frame(train, target):
    if target == "hw":   # positives = device-health tickets vs clean controls (+ other-ticket devices, D11)
        if C.OTHER_TICKETS_AS_NEGATIVES:
            return train.reset_index(drop=True), "label_hw"
        return train[(train["label_hw"] == 1) | (train["label_any"] == 0)].reset_index(drop=True), "label_hw"
    return train, "label_any"
```

| Population | Who | Reference date | `label_any` / `label_hw` | `source` |
|---|---|---|---|---|
| Device-health positives | non-VM devices in the store with at least one device-health ticket opened on or before the label day | day of the **first device-health** ticket (D11) | 1 / 1 | incident |
| Other-ticket negatives (D11) | non-VM devices with tickets, none of them device health, in the label period | day of the first ticket | 1 / 0 | incident |
| Clean controls | `control_pull` devices with no ticket at all in `incidents.parquet` (any week, W35-W41, among store devices) | random draw, with replacement, seed 42, from the reference dates of all ticket rows | 0 / 0 | control |
| Feedback | "Confirmed issue" verdicts that add a new positive (`feedback.usable`); "False alarm" is not trained on | `window_end` + `GAP` (`feedback.training_rows`) | 1 / 1 | feedback |

Settings involved:
- `OTHER_TICKETS_AS_NEGATIVES`: default True (`config.py` line 63), no tuned key, production True. With False, a device is referenced at its first ticket of any kind, and other-ticket rows are dropped from the `hw` target (`target_frame` line 35).
- `RANDOM_STATE`: default 42 (line 48), no tuned key, production 42.
- Feedback: `artifacts/feedback.jsonl` does not exist (2026-10-11), so 0 feedback rows (`model_card.json` `data.feedback_rows` = 0).
- `population_stats` (lines 239-254) takes the "normal fleet" ranges from the training controls only (`label_any == 0`) and writes `population.json`.

### 5.2 Reference dates and the window

- Window end = reference date - `GAP` (3 days). Span passed = `lookback - GAP` = 21 - 3 = 18 (production).
- `TelemetryStore.window` keeps both ends (verbatim, `orion_ew/features.py`, lines 65-68):

```python
    def window(self, host, end_day, span):
        days, vals = self.index[host]
        m = (days >= end_day - span) & (days <= end_day)
        return days[m], vals[m]
```

- So the window runs from 21 days to 3 days before the reference date and can hold up to 19 telemetry days. `coverage_days` in `training_set.parquet` ranges from 14 to 19 (counted 2026-10-11).
- `GAP`: default 3 (line 50), no tuned key, production 3. `LOOKBACK`: default 30, tuned 21, production 21 (tuned wins, line 166).
- Control reference dates follow the date mix of all ticket devices (device health and other), drawn before the coverage filter. Observed: controls 2026-08-26 to 2026-09-13, same range as the ticket rows (counted 2026-10-11).

### 5.3 `RECENT_TICKET_DAYS` rule

- Value: default 14 (`config.py` line 53), no tuned key, production 14.
- **Not used in `build_training_set`.** It is used:
  - in the product: `orion_ew/predict.py:ticket_status` (lines 69-77) marks a device "Open ticket" (state in `ACTIVE_STATES`) or "Recent ticket" (last ticket within 14 days); such devices are "Known problem" and do not use the alert budget (`config.py` lines 123-126);
  - in the prospective test: `orion_ew/frozen_eval.py:cohort` (lines 35-68) keeps a new-week positive or other-ticket negative only if it had no ticket of any kind in the 14 days before (lines 45-49);
  - in `outcomes.py` and `monitoring.py` (same "known problem" rule).
- Effect in training (counted 2026-10-11): 44 of the 949 device-health positives had another ticket in the 14 days before their reference date. 0 of the 3,533 other-ticket rows did (their reference is their first ticket).

### 5.4 Coverage filter

- Rule: keep a row only if `coverage_days >= min_coverage` (line 216).
- `MIN_COVERAGE`: default 7 (`config.py` line 64), tuned 14 (`tuned_params.json` `window.min_coverage`), production 14. Tuned wins (line 167).
- Why 14: study 1 chose "lookback 21 days, minimum coverage 14 days (CV AUC 0.6401). Previous product setting 30d / 7d scored 0.6252" and lists four other window options as statistically tied (`outputs/tuning/1_windows_summary.txt`, DECISION and STATISTICAL TIES).
- The same threshold applies when the fleet is scored (`orion_ew/predict.py:run`, lines 98-100). The root-cause memory uses half of it: `max(1, MIN_COVERAGE // 2)` = 7 (`orion_ew/memory.py:build_cases`, line 51).
- Dropped on 2026-10-11 data: 80 device-health, 461 other-ticket, 1,516 controls (764 VMs with no telemetry in the store, 752 with fewer than 14 days).

### 5.5 `LABEL_END` cap

Verbatim (`orion_ew/features.py:label_last_day`, lines 32-34):

```python
def label_last_day(store):
    """Last day whose tickets may be labels: the telemetry end, capped at config.LABEL_END."""
    return min(store.last_day, to_day(C.LABEL_END))
```

- `LABEL_END`: default "2026-09-13" (`config.py` line 56), no tuned key, production "2026-09-13". The comment (lines 54-55) says SNOW W38-W39 were missing when it was set, and telemetry after 13 Sep is for scoring and the frozen-model test only.
- Last telemetry day is 2026-10-09, so the cap is 2026-09-13.
- Tickets after the cap are not labels (line 187), but their devices are still removed from the controls (line 199 uses all store tickets). On 2026-10-11 data: 10,107 linked tickets on 7,935 devices are after the cap.
- The same cap is used by `memory.build_cases` (line 53) and `backtest` (`plans(train, F.label_last_day(store))`, line 141).

### 5.6 Week assignment

- `week` = ISO year and week of `ref_date`, as "YYYY-Www" (lines 220-221). Controls get the week of their sampled date.
- `model.time_split` (lines 39-44): the latest week among non-feedback rows is the test week; feedback rows always train.
- Tuning: `tuning/common.week_split` holds the latest week out; W35 and W36 are the selection weeks, W37 is locked.

### 5.7 Counts per week and class

Counted on 2026-10-11 from `artifacts/training_set.parquet` (group by `week` x class; class = device health if `label_hw` = 1, other ticket if `label_any` = 1 and `label_hw` = 0, clean control if `label_any` = 0):

| Week | Device health | Other ticket | Clean control | Total | Device-health rate |
|---|---:|---:|---:|---:|---:|
| 2026-W35 | 230 | 796 | 1,994 | 3,020 | 7.6% |
| 2026-W36 | 385 | 1,584 | 3,533 | 5,502 | 7.0% |
| 2026-W37 (locked) | 334 | 1,153 | 2,710 | 4,197 | 8.0% |
| Total | 949 | 3,533 | 8,237 | 12,719 | 7.5% |

Cross-checks (all agree): `artifacts/model_card.json` `model_card.training_data.weeks` (devices 3,020 / 5,502 / 4,197; device_health 230 / 385 / 334; any_ticket 1,026 / 1,969 / 1,487); `outputs/thesis/results/rq1_core.md` (W37: 334 positives, 3,863 negatives = 1,153 + 2,710); `outputs/tuning/1_windows_summary.txt` (21d / 14d: 8,522 devices, 615 positives = W35 + W36); `artifacts/eval/oof_predictions.parquet` 8,522 rows and `w37_predictions.parquet` 4,197 rows. Rows by `source`: incident 4,482, control 8,237, feedback 0.

### 5.8 Discrepancies and observations (section 5)

1. `build_training_set` docstring (line 181): "Positives: devices with a ticket (ref = first ticket). Negatives: clean controls." Under D11 the device-health target uses other-ticket devices as negatives, and device-health devices are referenced at their first device-health ticket.
2. `model_card.json` `training_data.positives` (hard-coded, `orion_ew/model_card.py` line 115): "Devices whose first ServiceNow ticket in the window is device-health". The code uses the first **device-health** ticket; 44 positives had an earlier ticket.
3. `model_card.json` `training_data.negatives` (line 118): "10,000 randomly drawn Orion devices with no ticket in the SNOW window". Training holds 8,237 controls: 10,000 - 247 control-pool devices with a ticket - 764 VMs - 752 with low coverage.
4. `model_card.json` `factors.relevant` (line 108): "devices with < 7 days are not scored". Production uses 14, and the card's own `out_of_scope` (line 103) says 14.
5. `model_card.json` `model_details.inputs` (line 81): "over 18 days" (`LOOKBACK - GAP`). The window holds up to 19 days because both ends are kept (5.2).
6. `RECENT_TICKET_DAYS` is used in the product and in the M5 test but not when training rows are built (5.3).
7. `outputs/thesis/results/d10_d11_negatives.md` reports 967 device-health, 3,668 other-ticket and 8,593 control rows; the current training set has 949 / 3,533 / 8,237. The study's settings and data snapshot are not recorded in the file.
8. The `LABEL_END` comment (`config.py` lines 54-55) says "SNOW W38-W39 are missing". They are now pulled (W38-W41, `THESIS_STATUS.md` line 308); the cap is kept on purpose for the frozen-model test (`THESIS_STATUS.md` line 63: "Labels still stop at 13 Sep"), so only the reason in the comment is out of date.

### 5.9 Could not verify (sections 0, 1, 4, 5)

- The effective `max_features` of the production Extra Trees model: not in the tuned dict, so it is scikit-learn's default for the installed version; the version was not checked.
- Why `artifacts/run_log.json` has no `vectordb` step although `STEPS` includes it (the last full run may predate the step, or the step was run on its own: `ticket_embeddings.npy` is dated 2026-10-11 18:41).
- The data snapshot and settings behind the D10/D11 study counts (5.8 item 7).
- Whether any feedback rows ever existed (the file is absent now).


