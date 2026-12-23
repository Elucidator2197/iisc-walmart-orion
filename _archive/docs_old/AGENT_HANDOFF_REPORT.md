# Orion Early Warning: complete hand-off report for the next agent

*Written 10 Oct 2026 at the end of a long build session. Self-contained: read this first, then the files it points
to. Repository root: `<project>` (macOS, zsh). All paths below are relative to it.*

**Reading order for a new agent:** this file -> `THESIS_STATUS.md` (live tracker: task status, decisions, limitations
L1-L30, product backlog, issues log) -> `docs/PROJECT_REPORT.md` (results write-up) -> `THESIS_GAPS.md` (the original
48-task plan and ground rules) -> code.

---

## Contents

1. Project in one page
2. The user: standing instructions and preferences
3. Research questions and protocol (rules you must not break)
4. History: how the project got here, start to finish
5. Environment, access and cost rules
6. Repository map (every module)
7. Data: raw files, pulls, how to pull more
8. Artifacts (pipeline outputs) and their schemas
9. Configuration and tuned settings
10. The pipeline step by step
11. Modelling details (target, negatives, features, weighting)
12. Evaluation machinery and report regeneration
13. Tuning studies
14. Final results (every headline number)
15. Research-question analyses (S1-S5, M1-M8) and how to rerun them
16. The dashboard
17. Decisions D1-D11
18. Limitations (summary of L1-L30)
19. Bugs found and fixed (what to never reintroduce)
20. Pitfalls and gotchas for the next agent
21. Task status: done, open, deferred, human-only
22. Known gaps and technical debt
23. Suggested next steps
24. Command cheat sheet
25. Glossary

---

## 1. Project in one page

- **What:** Walmart M.Tech thesis "Orion Early Warning". Predict which end-user computers will file a
  **device-health ServiceNow (SNOW) ticket** (disk, slowness, crash / freeze, boot / power, hardware fault) from
  **Orion** (Tanium) daily telemetry, before the ticket is filed. Plus a working product: daily alert list,
  explanations, ticket triage with root cause and similar incidents, knowledge graph, monitoring, dashboard.
- **Data:** Orion telemetry 27 Jul - 9 Oct 2026 (23,108 devices, 1.56M device-days), SNOW tickets 24 Aug - 10 Oct
  2026 (669,597 unique). Labels capped at 13 Sep 2026.
- **Model:** Extra Trees (2,000 trees) on 135 window features + 4 target-encoded device-profile codes, Platt
  calibration, alert budgets (High = top 10 a day, Elevated = top 50).
- **Headline (locked week W37, 4,197 devices, 334 positives):** ROC-AUC 0.714 (0.686-0.740), PR-AUC 0.263 (base 0.080),
  P@25 0.76. Ties the hardware-model ticket-rate baseline (0.710, p = 0.74). Prospective W38-W41: 0.749 vs clean
  controls, 0.672 vs everyone.
- **RQ answers:** RQ1 log anomaly detection ~ a one-line rule; RQ2 log + metric fusion +0.013 (below the +0.02 bar);
  RQ3 knowledge-graph factors replicate but add little beyond device type; vector DB grouping works (cause purity
  0.94). Strongest value: ticket text (root cause top-1 0.637 vs 0.422 baseline).
- **State:** everything the agent can do is done; remaining work is human (gold labels, hand checks, package
  install, approval) or deferred by the user (thesis figures / tables, anonymisation, tests, git).

---

## 2. The user: standing instructions and preferences

Follow these unless the user changes them:

| Instruction | Meaning |
|---|---|
| "no need to write tests for now"; "skip test and git" | Do not write pytest tests; do not commit (97 uncommitted changes exist; last commit `fb116a5`). |
| Focus on a working, improved product | Product first; thesis outputs (figures, tables) deferred. |
| "fix and keep track of what wrong" | Every bug found goes into the issues log in `THESIS_STATUS.md` section 6 with its fix. |
| Keep `THESIS_STATUS.md` updated after every task | Update log (section 5), task rows, limitations, issues. |
| Use simple words | Short sentences, plain English in reports and replies. |
| Keep disk use under 20 GB | ~11 GB free on the volume now (98% used). Check `df -h .` before pulls. |
| Approvals | BigQuery spend and other irreversible actions need the user's go-ahead (D4 approved the S0 pull; "pull" on 10 Oct approved the $0.58 top-up). Always dry-run first. |
| Progress questions | The user often asks "progress?"; answer with a short status table. |

The user is the thesis author; Walmart internal data. Never print secrets.

---

## 3. Research questions and protocol

**Approved RQs (cannot change):**

| RQ | Question | Module | Report |
|---|---|---|---|
| RQ1 | Log sequence anomaly detection | `orion_ew/log_anomaly.py` (S2), `logs.py` (S1) | `s1_log_templates.md`, `s2_log_anomaly.md` |
| RQ2 | Log + metric fusion for early warning | `orion_ew/log_fusion.py` (S3) | `s3_fusion.md` |
| RQ3 | Knowledge graph linking anomalies to impact / blast radius | `orion_ew/kg_impact.py` (S4), `graph.py`, `kg_eval.py` | `s4_kg_impact.md`, `kg.md` |
| Title | Vector-DB incident grouping | `orion_ew/vectordb.py` (S5) | `grouping.md` |

Reports live in `outputs/thesis/results/`.

**Ground rules (`THESIS_GAPS.md`):**

1. **W37 (7-13 Sep) is locked.** Never use it to choose anything. Choose on **W35 (24-30 Aug) <-> W36 (31 Aug-6
   Sep)**, train on one, test on the other, both ways. W37 is reported once.
2. **Adoption rule:** a change is adopted only with **>= +0.02 mean gain on the primary metric AND a win on both
   selection folds**. Otherwise report it and keep the simpler option.
3. Every number has a **95% CI** (stratified bootstrap 2,000; Wilson for proportions; DeLong for paired AUCs) **and a
   baseline**.
4. (pytest per leak rule: skipped by the user.)
5. One seed: `config.RANDOM_STATE = 42` (plan calls it `RANDOM_SEED`; name differs).
6. Close notes never feed root-cause *inputs* (they define the root-cause label).
7. Headline changes go into `outputs/RESULTS_CHANGELOG.md`.

**Label cut-off:** `config.LABEL_END = "2026-09-13"`. Tickets after it are never labels; W38-W41 are only for the
prospective test (M5). If you ever extend labels, W40 would become the last week and silently replace W37 as the
test week: think about the protocol first.

---

## 4. History: start to finish

### 4.1 Research phase (before the product)
Scripts in `pipeline/` and `experiments/`, reports in `outputs/{eda,correlation,signals,fusion,benchmark,predict,snow}`.
- SNOW EDA (212k tickets): ~10% ambiguous; ~1,060 clearly misfiled software tickets fixed by hardware.
- Orion matching across 17 tables; many tickets unmatchable (servers, printers, no device name).
- Three signals: A = ticket text model, B = event anomaly detector, C = metric health score. Text strong; telemetry
  weaker.
- Algorithm benchmark: tree ensembles best on telemetry.
- Temporal dataset with healthy controls; time validation (future-week ~ random-split accuracy); lead-time sweep
  (flat); fleet scoring / watchlists.

### 4.2 Product build (`orion_ew/`, `run_pipeline.py`, `dashboard/`)
8-step pipeline (now 11), tuning studies 1-8 (`run_tuning.py`), Streamlit dashboard. Documented in
`docs/PROJECT_EXPLAINED.md` (rewritten 11 Oct as a from-zero guide; the 9 Oct version is in `docs/old/`).

### 4.3 Thesis hardening: `THESIS_GAPS.md` tasks T01-T48 (9 Oct)
T08-T11 audits (`outputs/thesis/checks/`), T12 evaluation module, T13 exports, T14 baselines, T15 RQ1 report,
T16 significance, T17 fleet scale (fleet count 367,084 via `scripts/fleet_count.sql`), T18 capacity, T19 stability,
T20 backtests, T21 lead time with CIs, T22 ablation, T23 permutation importance, T24 Shapley, T25 LightGBM (blocked),
T26 learning curve, T27 onset (not adopted), T28 issue-type head (not adopted), T29 gold sample, T32 misrouted
sheet, T33 root-cause significance, T34 retrieval, T35 KG evaluation, T36 monitoring, T38 feedback simulation,
T39 model card. T02-T07, T37 skipped; T41-T47 deferred.

### 4.4 Product backlog P1-P12 (9-10 Oct)
P1 feedback fix; P2 alert budgets (Critical tier dropped, D2); P3 disk-only issue label; P4 known-problem tier; P5
replicating KG patterns only; P6 text-only similar incidents; P8 monitoring / Shapley / card inside the pipeline
(10 Oct); P9 PR curve, baselines, backtests on Model Performance (10 Oct); P12 2,000 trees (retrain noise 0.005 ->
0.002). P7 (misroute redesign) waits on D7 (skipped); P10 daily run is the user's call; P11 superseded.

### 4.5 v2 plan (`THESIS_STATUS.md` section 7): M and S items
- **M0** (9 Oct): model frozen in `artifacts/frozen/2026-09-13/` (`scripts/freeze_model.py`, `outputs/thesis/FROZEN_MODEL.md`);
  all reports regenerated with 2,000 trees (old in `results_400trees/`).
- **M1** beyond device type, **M3** linkability, **M5** frozen model on new weeks, **M8** error analysis.
- **S0** Orion option-A pull (all 17 tables, $37.9) -> **S1** log templates, **S2** RQ1, **S3** RQ2, **S4** RQ3,
  **S5** Qdrant vector DB + grouping.
- **Q7** product consistency (P2-P6).

### 4.6 10 Oct sequence (this session's last day)
1. S0 pull finished; ingest moved to the weekly option-A layout; `LABEL_END` added; pipeline and all reports rerun
   (changelog vs `results_pre_s0/`).
2. S1-S4, M1, M3, M8, M5 rerun on S0 data. M3 showed the model mostly learned "files a linked ticket".
3. User decisions: **D3** keep SNOW credentials, **D10** exclude VMs, **D11** other-ticket devices as negatives,
   **retune**.
4. SNOW W38-W41 pulled in parallel (`scripts/pull_snow_weeks.py`). D10 / D11 implemented (config flags, features,
   model, per-row fleet weights, backtest, monitoring); before/after study `experiments/d10_d11_study.py`.
5. Pipeline + retune + reports (changelog vs `results_pre_d11/`). Retune changed: min coverage 7 -> 14 days, text
   model min_df 1 / no sublinear, alert root cause -> random forest + system-event features, tier cut-offs ->
   bootstrap.
6. M5 rewritten for W38-W41 with a controlled D11 check.
7. User: "pull and retune what you want". **Orion top-up** (`pull_option_a.py --topup`, $0.58) for 6,897 newly found
   ticket devices; pipeline + retune (same settings chosen again) + reports (changelog vs `results_pre_topup/`);
   S2-S4, M1, M3, M5, M8 rerun on final data; P8, P9 done; `docs/PROJECT_REPORT.md` written.

---

## 5. Environment, access and cost rules

| Item | Detail |
|---|---|
| Machine | macOS, zsh, 38 GB RAM, ~11 GB disk free (volume 98% used) |
| Python | System `/Library/Frameworks/Python.framework/Versions/3.13/bin/python3` (3.13.2). A `.venv/` exists and one terminal activates it, but the work was run with the system interpreter, which has all packages. |
| No PyPI | pypi.org times out; nothing new can be pip-installed (LightGBM / XGBoost / shap / db_dtypes unavailable). |
| Installed | pandas, numpy, scikit-learn, pyarrow 20, orjson, joblib, networkx, streamlit 1.40, altair, scipy, drain3, qdrant_client, torch, sentence_transformers, google-cloud-bigquery + bigquery_storage, duckdb |
| Hugging Face | Model `sentence-transformers/all-MiniLM-L6-v2` is cached; set `HF_HUB_OFFLINE=1`. |
| BigQuery | Query project `<bigquery-project>`, source `<bigquery-dataset>` (`orion_config.py`). Auth = the user's gcloud identity. **Storage Read API works** (`to_arrow_iterable(bqstorage_client=...)`); `db_dtypes` is NOT installed, so never call `.to_dataframe()`. |
| BigQuery cost | Views are **unpartitioned**: every query scans the full column history regardless of the date filter. $6.25/TB list. Pull each table once for all devices; always dry-run (`dry_run=True`) first and set `maximum_bytes_billed`. Identical queries within 24 h hit the cache (0 bytes). Full 17-table pull ~6 TB ($38); the 4 core tables ~92 GB ($0.58). |
| SNOW API | `pipeline/snow_orion_bulk_analysis.py`: `SNOW_LIST_URL`, `SNOW_HEADERS` (from `.secrets/snow_headers.json`, mode 600), `PAGE_SIZE = 250`. Filters via `sysparm_query` (e.g. `sys_created_on>=...^sys_created_on<...^ORDERBYDESCsys_created_on`). ~1,100-1,750 incidents/min per stream; run one stream per ISO week in parallel. |
| Secrets | `.secrets/snow_headers.json`, `.secrets/anon_salt` (anonymisation salt). Not in git. The SNOW service password was once exposed in logs; user chose not to rotate (D3). |
| Background runs | Use `PYTHONUNBUFFERED=1` or logs lag (stdout is block-buffered when redirected). |

---

## 6. Repository map

### 6.1 Top level

| Path | What |
|---|---|
| `run_pipeline.py` | Runs the 11 pipeline steps (`--refresh` re-ingests raw data; `--from <step>` resumes) |
| `run_tuning.py` | Runs all tuning studies (`--only <study>`, `--no-apply`), writes `artifacts/tuned_params.json`, then reruns the pipeline from `labels` |
| `orion_config.py` | BigQuery project / dataset names (non-secret) |
| `orion_ew/` | The product package |
| `dashboard/` | Streamlit app (`app.py`, `common.py`, `views/*.py`) |
| `scripts/` | Pulls, report regeneration, audits, labelling, freeze |
| `experiments/` | Research-phase scripts + `d10_d11_study.py` |
| `pipeline/` | Research-phase EDA / matching scripts; holds the SNOW API client |
| `data/` | Raw data (not in git) |
| `artifacts/` | Pipeline outputs |
| `outputs/` | Reports: `thesis/`, `tuning/`, `monitoring/`, `labelling/`, `RESULTS_CHANGELOG.md`, older research outputs |
| `docs/` | `PROJECT_REPORT.md`, `STATUS_FOR_HANDOFF.md`, `PROJECT_EXPLAINED.md` (from-zero guide, 11 Oct), `MENTOR_SUMMARY.md`, `labelling_guide.md`, architecture files, this file |
| `THESIS_STATUS.md` | **Live tracker** (update after every task) |
| `THESIS_GAPS.md` | Original plan T01-T48 + ground rules |
| `README.md` | **Stale**: an old BigQuery download guide, not the project README (T47 deferred) |
| `tickets-subgraph/` | Unrelated Node app; ignore |

### 6.2 `orion_ew/` modules

| Module | Lines | Role |
|---|---:|---|
| `config.py` | 193 | Paths, windows, metrics, flags (`LABEL_END`, `EXCLUDE_VIRTUAL`, `OTHER_TICKETS_AS_NEGATIVES`), budgets, fleet constants; loads `tuned_params.json` unless `ORION_IGNORE_TUNED=1` |
| `ingest.py` | 408 | Raw SNOW + Orion JSONL(.gz) -> Parquet; parse / clean values; de-duplicate; link tickets by hostname then serial; pool assignment; `telemetry_files()` reads option_a + option_a_topup |
| `acquire.py` | 289 | Older acquisition helpers; `incident_identity()` (SNOW hostnames / serials), `control_hosts()` (fixed 10,000 control sample) |
| `labels.py` | 207 | Issue type and root cause by keyword rules; Signal A text model |
| `features.py` | 259 | `TelemetryStore` (drops VMs), `virtual_hosts()`, `feature_matrix()`, `build_training_set()`, `label_last_day()`, `profile_codes()`, population stats |
| `estimators.py` | 183 | Predictor and text families + grids (incl. inactive LightGBM / XGBoost) |
| `model.py` | 310 | `target_frame()`, `time_split()`, `calibrated_fit()`, `evaluate()`, `export_predictions()`, `budget_precision()`, `capacity_tiers()`, `run()` |
| `calibration.py` | 250 | Calibration methods and tier cut-off rules |
| `graph.py` | 290 | Knowledge graph + symptom-pattern mining; `Explainer` |
| `memory.py` | 553 | Root-cause memory (mode B new tickets, mode C alerts) |
| `fusion.py` | 239 | 16 text + telemetry fusion methods (product uses text only) |
| `predict.py` | 168 | Daily scoring, tiers, drivers, disk flag, actions -> `alerts.parquet` |
| `triage.py` | 115 | Open-ticket queue -> `triage.parquet` |
| `feedback.py` | 73 | Engineer verdicts -> `feedback.jsonl`; only "Confirmed issue" trains (P1) |
| `shapley.py` | 170 | Permutation Shapley per alert (T24) |
| `monitoring.py` | 224 | PSI drift, freshness, calibration, alert volume (T36) |
| `model_card.py` | 269 | Mitchell model card; **asserts its AUC equals `rq1_core.json`** |
| `evaluation.py` | 808 | All metrics, CIs, DeLong, fleet weighting (`_class_weights` accepts per-row fractions), capacity, tiers, calibration |
| `reports.py` | 353 | RQ1 core, capacity, stability, lead time, learning curve; `fleet_fraction()`, `fleet_rows()` |
| `baselines.py` | 31 | Random, disk %, low perf score, app crashes, logistic regression, hardware-model rate |
| `backtest.py` | 267 | T20 prospective backtests |
| `ablation.py` | 160 | T22; `selection_folds()` |
| `importance.py` | 132 | T23 permutation importance (~33 min) |
| `issue_type.py` | 137 | T28 |
| `root_cause_eval.py` | 142 | T33 (records drift from study 7 instead of asserting) |
| `retrieval_eval.py` | 171 | T34 |
| `kg_eval.py` | 150 | T35 |
| `feedback_sim.py` | 163 | T38 |
| `beyond_type.py` | 145 | M1 (within-hardware-model AUC) |
| `linkability.py` | 147 | M3 (trains on clean controls by design) |
| `error_analysis.py` | 135 | M8 |
| `frozen_eval.py` | 193 | M5 (W38-W41, with controlled D11 check) |
| `logs.py` | 263 | S1 Drain3 templates; `log_hosts()` |
| `log_anomaly.py` | 330 | S2 |
| `log_fusion.py` | 149 | S3 |
| `kg_impact.py` | 243 | S4 |
| `vectordb.py` | 380 | S5 Qdrant |
| `anonymise.py` | 26 | Salted SHA-256 keys |
| `tuning/*.py` | | Studies 1-11 (section 13) |

### 6.3 Scripts

| Script | Use |
|---|---|
| `scripts/pull_option_a.py` | Orion pull. Dry run by default. `--approved --message --max-gb N` = full 17-table pull; `--topup [--approved]` = 4 core tables for SNOW ticket devices not yet pulled |
| `scripts/pull_snow_weeks.py 2026-W42 ...` | SNOW pull per ISO week in parallel, resumable (`snow_pull_state_<week>.json`) |
| `scripts/regenerate_results.py` | All 15 thesis reports in order; `--changelog --baseline <results_folder> --title --reason`; `--only a,b` |
| `scripts/freeze_model.py` | Freeze the production model (M0) |
| `scripts/run_audits.py` | T08-T11 audits |
| `scripts/sample_for_labelling.py` | Gold sample + guide (T29) |
| `scripts/misrouted_review.py` | T32 export / score |
| `scripts/fleet_count.sql` | Fleet device count (T10) |
| `experiments/d10_d11_study.py` | D10 / D11 before-after |
| `experiments/pull_monthly_snow.py` | Older SNOW pull (single stream; `--state`) |

---

## 7. Data

### 7.1 Raw layout (`data/monthly_pull/`)

| Path | Contents |
|---|---|
| `snow_incidents_week_2026-W35..W41.jsonl` | SNOW tickets per ISO week (W40 also holds an older partial pull; ingest de-duplicates by ticket number, keep last) |
| `snow_pull_state_2026-W38..W41.json` | Resume state of the parallel SNOW pull (`done: true`) |
| `option_a/orion_week_2026-W31..W41/<table>.jsonl.gz` + `.done` | **S0 pull**: 17 tables, 27 Jul - 9 Oct, 16,211 devices; `option_a/<table>.done` = table finished |
| `option_a/resolved_ticket_devices.csv` | SNOW ticket devices found in Orion at S0 time (host, serial) |
| `option_a/hosts.json` | **The S0 host list (16,211)**: devices that have logs / versions. Used by `logs.log_hosts()` |
| `option_a_topup/orion_week_*/<4 core tables>.jsonl.gz` | **Top-up**: 6,897 more ticket devices, core telemetry only |
| `option_a_topup/resolved_ticket_devices.csv` | 13,368 SNOW ticket devices in Orion at top-up time |
| `orion_week_2026-W35..W37/`, `controls/` | Older pulls (superseded by option_a when its 4 core `.done` markers exist) |
| `data/bq/` | `control_hosts.json` cache |

Ingest reads option_a (+ top-up) automatically when the 4 core `.done` markers exist.

### 7.2 Orion tables

- **Core (used for prediction):** `device_performance_daily_summary`, `device_daily_detail`,
  `device_performance_event_daily_summary`, `application_crash_daily_log`.
- **Logs:** `system_events_daily_log` (filtered to Critical / Error / Warning on System, Application, Storage,
  Kernel; with message text), `event_details_daily_log`.
- **Versions:** `device_drivers_daily_detail`, `installed_application_daily_detail` (first / last seen per week).
- **Others:** battery, network adapter, wireless, DHCP, app performance, hygiene checks, top processes, performance
  categories, driver errors.
- Host key = `LOWER(SPLIT(computer_name, '.')[OFFSET(0)])`.

### 7.3 SNOW fields used
number, opened_at, resolved_at, closed_at, state, priority, category, subcategory, short_description, description,
close_notes, close_code, assignment_group, cmdb_ci (-> host), u_serial_number, u_ci_class_name, parent_incident,
problem_id.

### 7.4 Pull history and cost

| Pull | Date | Cost |
|---|---|---|
| Fleet count (T10) | 9 Oct | 4.11 GB |
| S0 option A, 17 tables (+ ticket-device lookup) | 9-10 Oct | ~6,067 GB, ~$37.9 |
| SNOW W38-W41 | 10 Oct | free (API) |
| Orion top-up, 4 core tables | 10 Oct | 92.8 GB, $0.58 |

### 7.5 To pull more data
1. SNOW: `python3 scripts/pull_snow_weeks.py 2026-W42 2026-W43` (parallel, resumable).
2. Orion: extend `START, END` in `scripts/pull_option_a.py`, dry-run, get approval, run `--topup --approved` for
   core tables or the full pull. New weekly folders must not overwrite old ones (the `WeeklyWriter` deletes
   leftovers of the same table name in `OUT`; use a new `OUT` folder for a new window).
3. `python3 run_pipeline.py --refresh`.
4. Decide on `LABEL_END` (protocol, section 3).

---

## 8. Artifacts (`artifacts/`)

| File | Rows | Key columns / content | Producer |
|---|---:|---|---|
| `telemetry.parquet` | 1,564,336 | host, date, 15 metrics | ingest |
| `devices.parquet` | 23,108 | host, pool (`control_pull` / `incident_pull`), model, manufacturer, chassis_type, operating_system, is_virtual, serial_number, ... | ingest |
| `incidents.parquet` | 669,597 | number, opened_at, ..., host, match, issue_type, resolution, is_hardware | ingest + labels |
| `training_set.parquet` | 12,719 | host, ref_date, label_any, label_hw, issue_type, source, coverage_days, week, 135 features, profile_* | features |
| `model.joblib` | | `{"models": {"hw", "any"}, ...}` calibrated models | model |
| `model_card.json` | | metrics, budgets, lead time, importance, `model_card` section | model, model_card |
| `text_model.joblib` | | Signal A | labels |
| `knowledge_graph.pkl`, `patterns.parquet`, `kg_cases.parquet`, `kg_edges.parquet` | | KG | graph |
| `root_cause_memory.joblib`, `root_cause_cases.parquet` | 2,745 cases | memory | memory |
| `alerts.parquet` | 19,990 | rank, host, risk, risk_any, status, tier, drivers, symptoms, pattern, likely_issue, action, ... | predict |
| `shap_alerts.parquet` | 70 alerts | Shapley per signal group | shapley |
| `triage.parquet` | 116,494 | open tickets, text_hw, fused_risk, root cause, references, misrouted | triage |
| `population.json` | | healthy-fleet quantiles | features |
| `tuned_params.json` | | chosen settings | run_tuning |
| `fusion.joblib` | | fusion choice (text only) | tuning |
| `eval/w37_predictions.parquet` | 4,197 | device_key, y, score, prob, fold, issue_type, **other_ticket**, hardware_model, os, base_*, alt_* | model |
| `eval/oof_predictions.parquet` | | W35 / W36 cross-week predictions | model |
| `eval/m5_new_weeks_predictions.parquet` | 15,010 | y, group, week, 3 scores | frozen_eval |
| `eval/s3_fusion_predictions.parquet` | | S3 | log_fusion |
| `log_events.parquet` | 37.0M | host, ts, day, level, source, event_id, template_id, n (run length) | logs (S1) |
| `log_templates.parquet` | 140 | template texts | logs |
| `log_anomaly_scores.parquet` | | S2 scores | log_anomaly |
| `device_versions.parquet` | 6.17M | host, kind, factor, first_day, last_day | kg_impact |
| `ticket_embeddings.npy`, `ticket_meta.parquet`, `ticket_links.parquet`, `qdrant/` | 291,885 | S5 vector DB (**tickets to W37 only**) | vectordb |
| `frozen/2026-09-13/` | | M0 frozen model (2,000 trees, pre-S0, 7-day coverage) | freeze_model |
| `pre_s0/`, `pre_d11/`, `pre_topup/` | | Snapshots (training set, card, tuned params, tuning outputs; pre_s0 also telemetry / devices / incidents / alerts, old `logs.py`) | manual |
| `run_log.json` | | last pipeline step timings | run_pipeline |

---

## 9. Configuration and tuned settings

`orion_ew/config.py` defaults are overridden by `artifacts/tuned_params.json` (unless `ORION_IGNORE_TUNED=1`, which
the tuning studies set). Production forces `n_estimators >= 2000` (`STABLE_TREES`).

| Setting | Value now | Where |
|---|---|---|
| Window | lookback 21 days, gap 3, **min coverage 14** | tuned |
| Predictor | Extra Trees, class_weight balanced, max_depth None, min_samples_leaf 5, 2,000 trees | tuned + STABLE_TREES |
| Features | 15 metrics x 9 stats = 135; profile on (model, manufacturer, chassis, OS); onset off | tuned |
| Text model | Logistic Regression C = 10, no class weight, TF-IDF 1-2 grams, min_df 1, no sublinear | tuned |
| KG | method `cases`, symptom percentile 80, min support 30, scoring lift_log_support, k 30 | tuned |
| Root cause | mode C: random forest on telemetry + "System event log" extra group, prior blend 0.2; mode B: text LogReg C = 10 | tuned |
| Calibration | Platt; tier cut-offs bootstrap | tuned |
| `LABEL_END` | 2026-09-13 | config |
| `EXCLUDE_VIRTUAL` | True (D10) | config |
| `OTHER_TICKETS_AS_NEGATIVES` | True (D11) | config |
| `ALERT_CAPACITY` | High 10, Elevated 50 a day | config |
| `RECENT_TICKET_DAYS` | 14 (known-problem window) | config |
| `DISK_FULL_PCT` | 90 | config |
| Fleet | `FLEET_ORION_DEVICES = 367,084` (count of 27 Jul-13 Sep), `FLEET_TICKET_DEVICES = 2,781` | config |

---

## 10. The pipeline (`python3 run_pipeline.py`)

| # | Step | What happens | Time (final run) |
|---|---|---|---|
| 1 | ingest | Parse 44 core files in parallel (option_a + top-up); clean values ("1-4" -> 2.5, "C: 34%" -> 34, "Less than 1 day" -> 0.5, "[no results]" / "TSE-Error" -> NaN); de-duplicate device-days; pool = control if in `control_hosts()`; read SNOW weeks, de-duplicate by number; link by hostname then serial (junk / shared serials skipped) | ~40 s (only with `--refresh`) |
| 2 | labels | Issue type, root cause, Signal A text model | ~140 s |
| 3 | features | `TelemetryStore` (VMs dropped), training set (`build_training_set`), population stats | ~4 s |
| 4 | model | Time split (last week = test), calibrated fit, evaluation, lead-time sweep, exports, "any ticket" model, card | ~9 min |
| 5 | graph | KG + patterns | ~2 s |
| 6 | memory | Root-cause memory | ~8 s |
| 7 | predict | Score every device as of the last telemetry day; budgets; known problems | ~30 s |
| 8 | triage | Open tickets | ~40 s |
| 9 | shapley | Shapley for alerts | ~10 s |
| 10 | monitoring | 21 days x ~22k devices | ~8 min |
| 11 | card | Refresh `rq1_core`, then model card | ~30 s |

Full `--refresh` run: ~22 minutes.

---

## 11. Modelling details

**Target (`model.target_frame(train, "hw")`):** `label_hw` (device-health ticket). With D11 on, all rows are used:
positives = device-health devices; negatives = clean controls + other-ticket devices.

**Training set (`features.build_training_set`):**
- Tickets on devices in the store, opened on or before `label_last_day(store)` (= min(last telemetry day,
  `LABEL_END`)).
- One row per ticket device: reference date = first device-health ticket if any (D11), else first ticket.
  `label_any = 1`, `label_hw = is_hardware`.
- Controls = `control_pull` devices with no ticket in any pulled SNOW week; reference dates drawn at random from
  the positives' dates (seed 42).
- Feedback rows (`feedback.training_rows()`) added if any.
- Window = `LOOKBACK - GAP` days ending `GAP` days before the reference date; rows with fewer than `MIN_COVERAGE`
  days dropped.
- `week` = ISO week of the reference date (drives the time split).

**Fleet weighting (`reports.fleet_rows`, `evaluation._class_weights`):**
- Clean controls are a sample of the no-ticket fleet: weight 1 / f, where
  f = (controls in the week) / (`FLEET_NO_TICKET_DEVICES` x eligible share).
- Eligible share = trainable clean controls / all clean controls (VMs count as ineligible).
- About 1 control = 113 fleet devices.
- Positives and other-ticket devices: weight 1 (all are included).
- Prior shift uses `effective_neg_fraction`.

**Alert tiers (`model.capacity_tiers`):** rank devices with no open / recent ticket; High = top 10, Elevated = top 50;
devices with an open / recent ticket scoring at least the Elevated edge = "Known problem".

---

## 12. Evaluation machinery and report regeneration

- `scripts/regenerate_results.py` runs, in order: rq1_core, capacity, stability, backtest, lead_time,
  learning_curve, ablation, issue_type, root_cause, kg, shapley, feedback_sim, monitoring, importance (~33 min),
  model_card. About 75 minutes in total. Writes `outputs/thesis/regenerate_log.txt`.
- With `--changelog --baseline <folder>`, it appends a before / after table to `outputs/RESULTS_CHANGELOG.md`.
  **Snapshot `outputs/thesis/results/` to a `results_pre_<x>/` folder before a big change.**
- Not in the regeneration list (run them by hand): `s2_log_anomaly`, `s3_fusion`, `s4_kg_impact` (`python3 -m
  orion_ew.<module>`), `m1` (`beyond_type`), `m3` (`linkability`), `m5` (`frozen_eval`), `m8` (`error_analysis`),
  `s1` (`logs`), `s5` (`vectordb`), `retrieval_eval`, `d10_d11_study`.
- The model card asserts its AUC equals `rq1_core.json`: after retraining, run `rq1_core` before the card (the
  pipeline's card step does this).

---

## 13. Tuning studies (`run_tuning.py`, ~40 min + pipeline)

| # | Study | Chosen (10 Oct, chosen twice) |
|---|---|---|
| 1 | Window (8 settings) | 21 / 14 (all runners-up tied) |
| 2 | Predictor (10 families, 297 combos) | Extra Trees (tied with RF) |
| 9 | Onset features | not adopted |
| 10 | Device profile | adopted |
| 3 | Text model (7 families x TF-IDF) | Logistic Regression |
| 4 | KG settings | cases, p80, support 30 (the only untied winner) |
| 5 | Fusion (16 methods) | text only |
| 7 | Root cause (1,933 configs) | see section 9 |
| 8 | Calibration x tiers (40) | Platt + bootstrap |
| 11 | Significance / ties | most studies tied |
| 6 | Final decision record | `outputs/tuning/0_TUNING_SUMMARY.txt` |

Outputs: `outputs/tuning/<n>_<name>_{summary.txt,detailed.txt,results.json}`. Tuning uses `target_frame`, so it
already follows D11.

---

## 14. Final results (10 Oct, after the top-up and retune)

### 14.1 Core predictor (W37 locked)

| Metric | Value |
|---|---|
| ROC-AUC | 0.714 (0.686-0.740) |
| PR-AUC | 0.263 (0.223-0.311), base 0.080 |
| P@10 / 25 / 50 / 100 / 200 | 0.80 / 0.76 / 0.62 / 0.56 / 0.36 |
| Calibration | Brier 0.067, ECE 0.012 |
| Fleet PR-AUC | 0.054 (0.033-0.097); unstable (0.015 one retrain earlier) |
| vs hardware-model rate | 0.710 (p = 0.74) |
| vs Random Forest | 0.701 (p = 0.08) |
| vs logistic regression / rules / random | 0.587 / 0.48-0.52 / 0.491 (all p < 1e-13) |
| Capacity, sample precision (10 / 50 a day) | 0.60 / 0.25 |
| Capacity, fleet precision (10 / 50 a day) | 0.13 / 0.06 |
| Stability (W35 -> W36, W36 -> W35, -> W37) | 0.698 / 0.688 / 0.714 |
| Backtests (fleet ROC-AUC) | 0.753 / 0.745 / 0.755 (hardware-model rate 0.713 / 0.745 / 0.714) |
| Lead time 1 -> 14 days | ~0.72-0.73 flat |
| Learning curve | +0.002 from 75% to 100% |
| Permutation importance (W37 AUC drop) | profile 0.071; each telemetry metric <= 0.006 |
| Shapley | profile top driver for 96% of alerts |
| M1 within hardware model (pooled) | telemetry 0.570 (0.546-0.596), full 0.573 |
| M3 (clean-control-trained model) | device health vs other tickets 0.518 pooled; other tickets vs clean 0.791; trained on linked devices only 0.676 |
| Text model | 0.975 strict / 0.987 template / 0.989 random |
| "Any ticket" model | W37 0.822 |

### 14.2 D10 / D11 (`d10_d11_negatives.md`, M5 D11 check)

| | Effect |
|---|---|
| D10 exclude VMs | ~0 (+0.002) |
| D11 vs other tickets | +0.071 on the selection weeks; W38-W41: 0.493 -> 0.556 (p = 2e-35) |
| D11 vs clean controls | -0.02 to -0.04 |
| D11 vs everyone | W37 about -0.01; W38-W41 0.660 -> 0.672 (p = 0.001) |

### 14.3 M5 prospective (W38-W41; 1,250 device-health / 5,535 other / 8,225 clean)

| Contrast | Frozen | Current | Hardware-model rate |
|---|---|---|---|
| vs clean | 0.692 | 0.749 | 0.736 (current vs rate p = 0.03) |
| vs other tickets | 0.603 | 0.557 | 0.558 |
| vs everyone | 0.656 | 0.672 | 0.664 (p = 0.25) |

Per week vs clean: 0.779 (W38) / 0.753 / 0.735 / 0.725 (W41 partial).

### 14.4 RQs and ticket side

| Item | Result |
|---|---|
| S1 | 131.7M + 55.7M events -> 37.0M runs; 140 templates |
| S2 Critical 1-3 d | PCA 0.700, iForest 0.672, LOF 0.630, Markov 0.609, LSTM 0.585-0.611; rule 0.695 |
| S2 ticket 3-9 d | 0.51-0.55; event volume 0.552 |
| S3 early fusion | +0.017 / +0.009 selection (mean +0.013, not adopted); W37 0.734 vs 0.714 (p = 5e-5) |
| S4 | 892 / 1,000 factors replicate; blast radius 0.650-0.660 vs device type 0.655; within-model 0.52-0.53 |
| KG | 19,224 nodes, 59,251 edges, 455 patterns, Spearman 0.45 |
| S5 retrieval (W37) | Embeddings P@3 0.799, TF-IDF 0.783, random-same-category 0.489; product keeps TF-IDF |
| S5 grouping | 40% of SNOW-linked pairs found, purity 0.94 |
| Root cause, new ticket (text) | top-1 0.637 vs 0.422; top-3 0.897 vs 0.696 |
| Root cause, alert (telemetry) | top-1 0.340 vs 0.264 (p = 0.025); top-3 0.772 vs 0.789 (n.s.) |
| Issue type | 0.563 vs 0.548 (not adopted) |
| M8 | False alarms on risky hardware models (rate 0.277); misses on low-risk models with ordinary readings |
| Monitoring | WATCH (2 network-outage features shifted W39 -> W40); score PSI 0.003 |
| Daily run | 19,990 devices scored as of 9 Oct; 50 warnings; 20 known problems; 116,494 open tickets in triage |

---

## 15. Research analyses: how to rerun them

```
python3 -m orion_ew.logs            # S1: rebuild log_events / templates (long; ~30+ min)
python3 -m orion_ew.log_anomaly     # S2 (~20 min, LSTM)
python3 -m orion_ew.log_fusion      # S3
python3 -m orion_ew.kg_impact       # S4 (uses artifacts/device_versions.parquet cache)
python3 -m orion_ew.beyond_type     # M1
python3 -m orion_ew.linkability     # M3 (~8 min)
python3 -m orion_ew.frozen_eval     # M5 (~5 min, retrains 6 models for the D11 check)
python3 -m orion_ew.error_analysis  # M8
HF_HUB_OFFLINE=1 python3 -m orion_ew.vectordb   # S5
python3 experiments/d10_d11_study.py            # D10 / D11
```

**Important:**
- S2-S4 use only `logs.log_hosts()`: the S0 host list minus VMs (15,155 hosts). The 6,897 top-up devices have no
  logs / versions; including them would look like "silent devices".
- S3 and S4 use the D11 target when `OTHER_TICKETS_AS_NEGATIVES` is on.
- M3 deliberately trains on clean controls only (it demonstrates the linkability problem).

---

## 16. The dashboard (`streamlit run dashboard/app.py --server.port 8601`)

| Page (file) | Content |
|---|---|
| Command Center (`overview.py`) | Totals, tiers, top risks, trends |
| Early-Warning Alerts (`alerts.py`) | Ranked list, tier, reasons, disk flag, action, filters |
| Device 360 (`device.py`) | Health vs healthy range, Shapley reasons, unusual readings, context pattern, feedback form |
| Triage Queue (`triage_queue.py`) | Open tickets, root cause, similar incidents |
| Knowledge Graph (`knowledge.py`) | Replicating patterns, graph view |
| Model Performance (`performance.py`) | Sample / fleet toggle, KPIs, ROC, P@k or capacity, lead time, ablation, importance, calibration, **PR curve, baselines, backtests**, budgets, limitations |
| Monitoring (`monitoring.py`) | Drift, freshness, calibration, alert volume |
| Tuning & Selection (`tuning.py`) | Evidence per study |
| Feedback & Learning (`feedback_loop.py`) | Verdicts, field precision |

Data access and caching are in `dashboard/common.py` (cached by file mtime). Headless check of all pages:

```
cd dashboard && python3 -c "
from streamlit.testing.v1 import AppTest; import glob
for p in sorted(glob.glob('views/*.py')):
    at = AppTest.from_file(p, default_timeout=240).run(); print(p, [e.value for e in at.exception] or 'OK')"
```

All 9 pages passed on 10 Oct.

---

## 17. Decisions

| # | Decision | Outcome |
|---|---|---|
| D1 | Text-model headline | strict-topic AUC (0.975), template AUC alongside |
| D2 | Critical tier | dropped; budget tiers |
| D3 | Rotate SNOW password | No: keep current credentials (10 Oct) |
| D4 | Data pull | Option A approved ($37.91) and done; top-up done |
| D5 | LightGBM / XGBoost | skip (cannot install) |
| D6 | Gold labels | **open** (human) |
| D7 | Misrouted review | skipped |
| D8 | Feedback design | done as P1 |
| D9 | Packages | resolved |
| D10 | Virtual machines | excluded |
| D11 | Training negatives | other-ticket devices added |

---

## 18. Limitations (full list: `THESIS_STATUS.md` section 4)

1. **L1, linking:** only tickets on Orion devices count; precision is a lower bound.
2. **L2, fleet precision:** low; it is a ranking aid.
3. **L3, state not onset:** flat lead time.
4. **L4 / L20, device type:** the profile dominates; ties the hardware-model rate; within-model 0.57.
5. **L5, recent-ticket devices:** barely predictable.
6. **L6, few weeks:** most choices are statistical ties.
7. **L8, labels:** keyword labels, not gold.
8. **L11, explanations:** reflect abnormal readings, not the model's reasons.
9. **L12, more data:** more of the same data won't help.
10. **L13 / L22, issue type:** only disk is recognisable.
11. **L14, alert root cause:** no better than the baseline.
12. **L15, retrieval:** text only.
13. **L16, KG patterns:** weak.
14. **L17, drift:** score stable while inputs move.
15. **L18, feedback:** design fixed by P1.
16. **L19, retrain noise:** fixed by P12.
17. **L21, linkability:** led to D11.
18. **L23, error analysis:** see M8.
19. **L24, log feed:** curated.
20. **L25-L28:** RQ1-RQ3 and vector DB, as in section 14.
21. **L29, M5:** retraining needed; small edge over device type on new weeks.
22. **L30, D11 trade-off.**

---

## 19. Bugs found and fixed (never reintroduce)

| Area | Bug | Fix |
|---|---|---|
| Parsing | "1-4" read as -4 | range -> midpoint |
| Duplicates | same device-day in several pulls | de-duplicated |
| Labels | "monitor" vs "Monitoring", peripherals as device health, "dispatch" -> "patch", Live-caption campaign | taxonomy fixes |
| Leak | extra tables only for ticket devices | never used for prediction (S0 now has them for all, but unused in prediction) |
| Leak | KG study chose on W37 | chooses on W35 / W36 |
| Calibration | scores 3.5x too high | Platt |
| Feedback | false alarms trained -> biased controls; double-counting | P1 |
| Stability | retrain noise | 2,000 trees |
| Weekday leak (T08) | checked | none |
| M1 | pairs crossed folds (0.462 instead of 0.5) | pairs within fold and model |
| S3 | locked fold counted in the adoption mean | fixed |
| S0 | `db_dtypes` missing; REST paging slow; missing columns | lookup without pandas; Storage Read API; columns added |
| Ingest | skipped new files without `--refresh`; `control_hosts` cache folder missing | `--refresh`; folder created |
| Labels | W40 would replace W37 as the test week | `LABEL_END` |
| Root-cause report | asserted equality with study 7 | drift recorded |
| D11 | other-then-device-health devices labelled negative | reference at first device-health ticket |
| D11 | fleet weights treated every negative as a sampled control | per-row fractions (`fleet_rows`) |
| D10 | VM removal inflated fleet weights (backtest, monitoring) | VMs count as ineligible |
| Retune | hand-typed "7 days" in reports | reads `C.MIN_COVERAGE` |
| M5 | apparent contradiction of D11 | controlled same-data check |
| M5 | W38 / W39 / W41 devices lacked telemetry | Orion top-up |
| S2-S4 | top-up devices looked log-silent | `log_hosts()` |
| P8 | model card stopped on a stale `rq1_core` | card step refreshes `rq1_core` first |

---

## 20. Pitfalls and gotchas

1. **Never use W37 to choose anything.** New ideas: evaluate on `ablation.selection_folds()` W35 <-> W36 and apply the
   +0.02 / both-weeks rule.
2. **BigQuery scans full columns** on every query. Dry run first; set `maximum_bytes_billed`; one query per table.
3. **`ORION_IGNORE_TUNED=1`** makes config ignore tuned params (tuning studies). Do not leave it set in a shell that
   runs the pipeline.
4. **`LABEL_END`** caps labels everywhere (`features.label_last_day`, memory, backtest).
5. **Changing the training population changes the reference dates of controls** (they are drawn from the positives'
   dates); when comparing settings on "the same test rows", remove test hosts from training (see
   `d10_d11_study.py`).
6. **Fleet numbers are fragile:** one healthy control near the top moves fleet precision a lot (1 control ~ 113
   devices). Always show CIs.
7. **The model card asserts consistency** with `rq1_core.json`: rerun `reports.rq1_core()` after retraining.
8. **`regenerate_results.py` does not rerun** S2-S4, M1, M3, M5, M8, S5: run them by hand after model changes.
9. **zsh:** never use bare `==` in echo; `status` is read-only; unmatched globs fail (`grep --include=*.py` fails;
   use the search tools or quote).
10. **Background jobs:** `PYTHONUNBUFFERED=1`, log to `/tmp/*.log`, poll with grep.
11. **Disk:** `artifacts/qdrant` 1.1 GB, `data/monthly_pull/orion_week_2026-W3*` ~22 GB of superseded older pulls
    (candidates for deletion only with the user's OK), SNOW weekly files ~3 GB.
12. **Edits to big markdown tables:** the replace tool needs exact text; long tracker rows are easy to mismatch
    (one earlier edit accidentally replaced a row; check after editing).
13. **Snapshots:** before a big rerun copy `outputs/thesis/results/` -> `results_pre_<x>/` and key artifacts ->
    `artifacts/pre_<x>/`, then use `--changelog --baseline results_pre_<x>`.
14. **Qdrant / ticket_meta** hold 291,885 tickets (to W37). Rebuilding with W38-W41 tickets: `vectordb.build(refresh=True)`
    (embedding ~670k tickets takes long; check disk).
15. **`FLEET_ORION_DEVICES`** is the 27 Jul-13 Sep count; a new window would need a new count (`scripts/fleet_count.sql`).

---

## 21. Task status

**Done:**
- T01, T08-T24, T26-T29 (agent part), T32 (agent part), T33-T36, T38-T40, T48.
- M0, M1, M3, M5, M8 (agent part); Q7; S0-S5.
- P1-P6, P8, P9, P12.

**Human only:**

| Item | What |
|---|---|
| D6 / M10 / T30 / T31 | Label `outputs/labelling/gold_sample_400.csv` (person A) and `gold_sample_100_second.csv` (person B) per `docs/labelling_guide.md`; then the agent runs T30 (label quality) and T31 (text / triage / fusion on gold labels) |
| M8 | Hand-check `outputs/labelling/m8_error_review.csv` (130 rows) |
| S5 | Hand-check `outputs/labelling/group_check_50.csv` |
| T32 | Review `misrouted_review_50.csv` (D7 skipped) |
| T25 | Install `lightgbm`, `xgboost`, then `python3 run_tuning.py --only predictor` |
| Publication | Approval |

**Deferred by the user** (do only when asked):
- T41 anonymisation: `anonymise.key()` exists; apply it to `outputs/thesis/`, replace project / dataset names, add an ID grep check.
- T42 figures (15) and T43 tables (12).
- T44 `run_thesis.py` + `RESULTS.json`.
- T45 data report, T46 decision record, T47 README.

**Skipped by the user:** T02-T07 (pinned env, seeds metadata, data manifest, tests, synthetic data, leak tests),
T37 (daily schedule), P7, P10.

---

## 22. Known gaps and technical debt

- `README.md` is an old download guide; `docs/PROJECT_EXPLAINED.md` is the current from-zero guide (11 Oct) (pre-S0 numbers). Use
  `docs/PROJECT_REPORT.md` and this file.
- `requirements.txt` not pinned; mixes `.venv` and system Python.
- 97 uncommitted changes; git skipped.
- S5 vector DB not rebuilt with W38-W41 tickets.
- Logs / versions not pulled for the 6,897 top-up devices (most of the $38 cost; not needed for the RQs).
- `config.LOOKBACK = 30` and `PREDICTOR` defaults in code differ from the tuned values (harmless; tuned params win).
- `config.FLEET_TICKET_DEVICES = 2,781` is the pre-S0 value (used only for `NEG_FRACTION`; reports use
  `fleet_fraction()`).
- Monitoring status WATCH (network-outage features).
- `outputs/thesis/model_card.md` version says "uncommitted changes".

---

## 23. Suggested next steps (if the user asks)

1. Thesis outputs (T42-T47): figures and tables straight from `outputs/thesis/results/*.csv|json`; one
   `run_thesis.py` that calls the pipeline, `regenerate_results.py` and the manual analyses in section 15.
2. Gold labels -> T30 / T31 when the CSVs come back.
3. More weeks: SNOW W42+ and an Orion core top-up, then a decision on extending `LABEL_END` (would let RQ2 fusion be
   tested with more selection weeks; it is close to the bar).
4. Optional: rebuild the vector DB with all 669k tickets.
5. Anonymise before sharing anything outside the company (T41).

---

## 24. Command cheat sheet

```
cd <project>
python3 run_pipeline.py                      # all steps, reuse Parquet
python3 run_pipeline.py --refresh            # re-ingest raw data first
python3 run_pipeline.py --from model         # resume
python3 run_tuning.py                        # all studies + pipeline (~60 min total)
python3 run_tuning.py --only calibration --no-apply
python3 scripts/regenerate_results.py --changelog --baseline results_pre_x --title "..." --reason "..."
python3 scripts/regenerate_results.py --only backtest,model_card
python3 scripts/pull_option_a.py             # dry run (free)
python3 scripts/pull_option_a.py --topup     # dry run of the core-table top-up
python3 scripts/pull_snow_weeks.py 2026-W42
streamlit run dashboard/app.py --server.port 8601 --server.headless true
```

---

## 25. Glossary

| Term | Meaning |
|---|---|
| Device-health ticket | Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power, Hardware Fault |
| Clean control | Random Orion device with no ticket in any pulled SNOW week |
| Other-ticket device | Has tickets, none device-health (negative under D11) |
| Reference date | Date the window is anchored to (ticket date, or a drawn date for controls) |
| Sample vs fleet scale | Case-control sample as scored vs weighted to the 367k-device fleet |
| Budget tiers | High = top 10 a day, Elevated = top 50, among devices with no open / recent ticket |
| Known problem | Device with an open or recent ticket that scores at least the Elevated edge |
| Selection folds | W35 -> W36 and W36 -> W35 |
| Locked week | W37 |
| Option A / S0 | The 17-table Orion pull of 9-10 Oct |
| Top-up | The 4-core-table pull for 6,897 more ticket devices (10 Oct) |
| Signal A | Ticket-text model |
| Mode B / C | Root cause for new tickets (text) / alerts (telemetry) |
| PSI | Population stability index (drift) |
| D-numbers / L-numbers / P-numbers / T / M / S | Decisions / limitations / product backlog / plan tasks / v2 analyses / data and RQ steps in `THESIS_STATUS.md` |
