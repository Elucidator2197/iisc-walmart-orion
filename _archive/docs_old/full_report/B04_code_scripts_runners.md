# B04 - Code walkthrough: `scripts/`, `run_pipeline.py`, `run_tuning.py`, `orion_config.py`

Every file was read in full before it was described. Line numbers refer to the files as of 2026-10-11.
Severity of review notes: **High** (wrong result or leak possible), **Medium** (fragile, misleading or silent
failure), **Low** (style, duplication, small inefficiency).

## Overview

"Bills BigQuery" means the script can start a query that scans data and costs money. A BigQuery **dry run** is free
(it only returns the byte estimate) but still needs Google Cloud access.

| Script | Purpose | Bills BigQuery? | Writes to | When to run |
|---|---|---|---|---|
| run_pipeline.py | Run the 12 product steps end to end (or resume from one step) | No | artifacts/*, outputs/monitoring/, outputs/thesis/results/ (rq1_core.*, capacity.*, shap_*), outputs/thesis/model_card.md | Full build after new data (`--refresh`); daily scoring (`--from predict`) |
| run_tuning.py | Re-run every tuning study, save chosen settings, then re-run the pipeline | No | outputs/tuning/, artifacts/tuned_params.json, artifacts/fusion.joblib (+ pipeline outputs) | After the final data is in, before the model is frozen |
| orion_config.py | Constants for the Orion BigQuery downloads (project, dataset, dates, table list) | No (constants only) | nothing | Imported by pull scripts and audits |
| scripts/pull_snow_weeks.py | Pull ServiceNow incidents per ISO week (ServiceNow REST, not BigQuery) | No | data/monthly_pull/snow_incidents_week_<week>.jsonl, data/monthly_pull/snow_pull_state_<week>.json | When new SNOW weeks are needed |
| scripts/pull_option_a.py | S0 Orion pull: one query per table for the monitored devices | Yes, only with `--approved` (default is a free dry run) | outputs/s0_pull_plan.json (dry run); data/monthly_pull/option_a*/ (real pull) | Once per data refresh, after the dry-run cost is approved |
| scripts/fleet_count.sql | SQL text: count devices in the Orion fleet | Yes, if someone runs it by hand | nothing | Manual, for the fleet size used in T10 |
| scripts/freeze_model.py | M0: copy the production model + inputs to artifacts/frozen/<cut-off>/ | No | artifacts/frozen/<cut-off>/, outputs/thesis/FROZEN_MODEL.md | Once, before new weeks are scored |
| scripts/regenerate_results.py | Re-run every thesis report in dependency order | No | outputs/thesis/results/, outputs/thesis/regenerate_log.txt, outputs/RESULTS_CHANGELOG.md | After the model changes |
| scripts/freeze_results.py | F2: rerun all reports and snapshot them | No | outputs/thesis/results_final/, results_pre_final/, freeze_logs/, artifacts/s1_inputs.json (+ every step's outputs) | Once, at the final freeze |
| scripts/run_audits.py | Validity audits T08-T11 | Dry run only (T10) | outputs/thesis/checks/*.md | After the model or sampling changes |
| scripts/build_review_pack.py | One masked markdown pack for an external reviewer | No | outputs/review_pack/REVIEW_PACK.md, REVIEW_PACK_CHECK.md | Before sharing results outside the team |
| scripts/sample_for_labelling.py | T29: draw the gold-label sample and write the labelling guide | No | outputs/labelling/gold_*.csv, docs/labelling_guide.md | Once, before hand labelling |
| scripts/misrouted_review.py | T32: export / score the "possibly misrouted" review | No | outputs/labelling/misrouted_review_50.csv, misrouted_review_key.csv, outputs/thesis/results/misrouted.md | `export` once, `score` after review |
| scripts/make_demo_data.py | Synthetic Orion + SNOW data so the pipeline runs without company data | No | demo/ | Before a demo or a clean-install test |
| scripts/make_rating_sheet.py | Sheet of today's High / Elevated alerts for engineer rating | No | outputs/labelling/engineer_rating_sheet.csv, engineer_rating_guide.md | After a daily run, when ratings are collected |
| scripts/export_clean_repo.py | Copy code + docs (no data) to a shareable folder and scan it | No | orion_clean_export/ next to the repo (default) + EXPORT_CHECK.md | Before sharing the code |
| scripts/hooks/pre-commit | Git hook: block secrets, data paths and raw identifiers | No | nothing (blocks the commit) | Automatically on `git commit` once installed |

The rows above were checked against each file section below.

### run_pipeline.py

**Header.** 96 lines. Last modified 2026-10-11. Purpose: run the product pipeline end to end, or resume from one step
(docstring, run_pipeline.py lines 2-11).

**Where it fits.** This is the main entry point of the product. The README calls it for the full build
(`python3 run_pipeline.py --refresh`, README.md line 38), for the daily run (`--from predict`, README.md line 39) and
for the demo (`ORION_HOME=demo HF_HUB_OFFLINE=1 python3 run_pipeline.py --refresh`, README.md line 22).
run_tuning.py also calls it as a subprocess (`--from labels`, run_tuning.py:main lines 63-66).
It calls one `run()`-style function per step in the `orion_ew` package.

**The 12 steps** (`STEPS`, lines 23-24) and what each one reads and writes. Artifact paths come from
orion_ew/config.py (lines 15-46); `ARTIFACTS` and `OUTPUTS` move under `ORION_HOME` when that variable is set
(orion_ew/config.py lines 12-18).

```mermaid
flowchart TD
  RAW["data/monthly_pull/ (Orion option_a*/ jsonl.gz, snow_incidents_week_*.jsonl)"]
  S1["1 ingest: ingest.run()"]
  S2["2 labels: labels.run()"]
  S3["3 features: features.build_training_set() + population_stats()"]
  S4["4 model: model.run(store)"]
  S5["5 graph: graph.run()"]
  S6["6 memory: memory.run(store)"]
  S7["7 predict: predict.run(store)"]
  S8["8 vectordb: vectordb.upsert_new()"]
  S9["9 triage: triage.run(store)"]
  S10["10 shapley: shapley.run()"]
  S11["11 monitoring: monitoring.run()"]
  S12["12 card: reports.rq1_core(), reports.capacity() if missing, model_card.run()"]
  RAW --> S1
  S1 -->|"telemetry.parquet, telemetry_extra.parquet, devices.parquet, incidents.parquet"| S2
  S2 -->|"text_model.joblib, incidents.parquet (labels added)"| S3
  S3 -->|"training_set.parquet, population.json"| S4
  S4 -->|"model.joblib, model_card.json, eval/oof_predictions.parquet"| S5
  S5 -->|"patterns.parquet, kg_cases.parquet, kg_edges.parquet"| S6
  S6 -->|"root_cause_memory.joblib, root_cause_cases.parquet"| S7
  S7 -->|"alerts.parquet, shap_alerts.parquet"| S8
  S8 -->|"ticket_embeddings.npy, ticket_meta.parquet, qdrant/"| S9
  S9 -->|"triage.parquet"| S10
  S10 -->|"outputs/thesis/results/shap_agreement.*, shap_signals.csv"| S11
  S11 -->|"outputs/monitoring/*.csv, summary.json, report.md"| S12
  S12 -->|"outputs/thesis/results/rq1_core.json/.md, capacity.*, model_card.json, outputs/thesis/model_card.md"| END["artifacts/run_log.json"]
```

Evidence for each arrow (write calls found with grep):

| Step | Function called (run_pipeline.py lines) | Main reads | Main writes (call site) |
|---|---|---|---|
| ingest | `ingest.run()` (42-43) | data/monthly_pull/option_a/orion_week_*/<table>.jsonl.gz, option_a_topup/, snow_incidents_week_*.jsonl (orion_ew/ingest.py:telemetry_files lines 126-137; line 221) | artifacts/telemetry.parquet (ingest.py line 188), devices.parquet (199), incidents.parquet (241), telemetry_extra.parquet (398) |
| labels | `labels.run()` (44-45) | artifacts/incidents.parquet (labels.py line 195) | artifacts/text_model.joblib (labels.py line 186), artifacts/incidents.parquet overwritten (197) |
| features | `features.build_training_set(store, incidents, devices, feedback.training_rows())` + `features.population_stats(store, tr)` (72-76) | telemetry store, incidents.parquet, devices.parquet, feedback verdicts | artifacts/training_set.parquet (features.py line 224), artifacts/population.json (252) |
| model | `model.run(store)` (77-78) | artifacts/training_set.parquet (model.py line 223), text_model.joblib (253) | artifacts/eval/<weeks> predictions parquet (177), artifacts/eval/oof_predictions.parquet (186), artifacts/model.joblib (251), artifacts/model_card.json (268) |
| graph | `graph.run()` (79-80) | incidents | artifacts/patterns.parquet (graph.py line 184), kg_cases.parquet (191), kg_edges.parquet (192) |
| memory | `memory.run(store)` (81-82) | incidents.parquet (memory.py line 536) | artifacts/root_cause_memory.joblib (544), root_cause_cases.parquet (545) |
| predict | `predict.run(store)` (83-84) | model.joblib + model_card.json (predict.py line 88), incidents.parquet (90), graph explainer (93) | artifacts/alerts.parquet (154), artifacts/shap_alerts.parquet (162) |
| vectordb | `vectordb.upsert_new()` (46-51) | incidents.parquet (vectordb.py line 123) | artifacts/ticket_embeddings.npy (141), artifacts/ticket_meta.parquet (143), Qdrant collection `tickets` in artifacts/qdrant/ (vectordb.py lines 28-30) |
| triage | `triage.run(store)` (85-86) | root_cause_memory.joblib (triage.py line 32), fusion.joblib if present (53-54), model (64), incidents (67) | artifacts/triage.parquet (116) |
| shapley | `shapley.run()` (52-54) | artifacts/alerts.parquet (shapley.py line 73) | outputs/thesis/results/shap_agreement.csv (102), shap_signals.csv (111), shap_agreement.md (167) |
| monitoring | `monitoring.run()` (55-57) | incidents.parquet (monitoring.py lines 63, 77) | outputs/monitoring/daily_alerts.csv, feature_psi.csv, score_drift.csv, freshness.csv, calibration_reliability.csv (130-134), summary.json (138), report.md (220) |
| card | `reports.rq1_core()`, `reports.capacity()`, `model_card.run()` (58-69) | newest artifacts/eval/w*_predictions.parquet + artifacts/eval/oof_predictions.parquet (orion_ew/reports.py:load_predictions lines 34-36), thesis result files | outputs/thesis/results/rq1_core.json (reports.py line 151), rq1_core.md (193), capacity.csv (214), capacity.md (225), artifacts/model_card.json (model_card.py line 175), outputs/thesis/model_card.md (257) |

After the loop: artifacts/run_log.json (run_pipeline.py lines 90-91).

**Reads / writes of the runner itself.** Creates `artifacts/` if missing (line 32). Checks
artifacts/telemetry.parquet and artifacts/incidents.parquet to decide whether to skip ingest (line 35). Checks
outputs/thesis/results/capacity.csv, backtest.json, lead_time.csv, stability.csv,
permutation_importance_metrics.csv (lines 61-64). Writes artifacts/run_log.json (lines 90-91), overwriting it.

**CLI flags and constants.**

| Flag / constant | Default | Meaning |
|---|---|---|
| `--refresh` | off | Force the ingest step even when Parquet exists (line 29) |
| `--from <step>` | `ingest` | Start at this step; choices = `STEPS` (line 30) |
| `STEPS` | 12 names | Fixed step order (lines 23-24) |
| `HF_HUB_OFFLINE` | set to `"1"` if unset (line 48) | The embedding model must already be in the local Hugging Face cache |
| Card prerequisites | 4 file names (line 63) | Card is skipped if any is missing |

No hard-coded numbers besides the timing rounding (`round(..., 1)`, line 87).

**Functions.**

`main()` (lines 27-92). Parses the two flags, makes the artifacts folder and slices `STEPS` from the chosen start.
If ingest is in the slice, `--refresh` is off, and both telemetry.parquet and incidents.parquet exist, ingest is
removed and a message is printed (lines 35-37). It then runs each step in order with an `if/elif` chain. Steps 3-9
except vectordb share one `features.TelemetryStore()` created lazily (`store = store or ...`, line 71). `vectordb`,
`shapley`, `monitoring`, `model_card` and `reports` are imported only when their step runs (lines 47-59). Each step's
wall time is stored; at the end the timings are written to artifacts/run_log.json. Side effects: every artifact in the
table above is overwritten; the `card` step rewrites two thesis result files (rq1_core.json/.md). No try/except: the
first exception stops the run and run_log.json is not written. Callers: command line, run_tuning.py.

Critical excerpt - ingest reuse and card guard (run_pipeline.py lines 34-37 and 58-69):

```python
    steps = STEPS[STEPS.index(args.start):]
    if "ingest" in steps and not args.refresh and C.TELEMETRY.exists() and C.INCIDENTS.exists():
        steps.remove("ingest")
        print("[ingest] reusing existing Parquet (use --refresh to rebuild)")
...
        elif step == "card":
            from orion_ew import model_card, reports
            reports.rq1_core()   # the card checks its AUC against this report
            if not (C.THESIS_OUT / "results" / "capacity.csv").exists():   # fresh install / demo
                reports.capacity()
            need = ["backtest.json", "lead_time.csv", "stability.csv", "permutation_importance_metrics.csv"]
            missing = [n for n in need if not (C.THESIS_OUT / "results" / n).exists()]
            if missing:
                print(f"[card] skipped: the model card quotes thesis reports not built yet ({', '.join(missing)}); "
                      "run scripts/regenerate_results.py first")
            else:
                model_card.run()
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | run_pipeline.py:60 | Every run that reaches `card` (also the daily `--from predict`) rewrites outputs/thesis/results/rq1_core.json and rq1_core.md. These are thesis results. The bootstrap is seeded (orion_ew/evaluation.py:auc_with_ci line 160, `seed=SEED`), so numbers only change if the model or OOF file changed, but a daily run can silently replace a frozen-looking result. |
| 2 | Medium | README.md:39 vs run_pipeline.py:23-24 | README says `--from predict` will "score the fleet, add new tickets to the vector index, rebuild the triage queue". It also runs shapley, monitoring and card (the slice runs to the end of `STEPS`). The daily run is longer and writes more files than the README says. |
| 3 | Medium | run_pipeline.py:35 | The ingest skip checks only telemetry.parquet and incidents.parquet. devices.parquet and telemetry_extra.parquet (also written by ingest) are not checked; if one is missing, `features` fails later at line 75 instead of at the skip. |
| 4 | Low | README.md:39 / run_pipeline.py:35 | `--from predict` never re-ingests, so "add new tickets to the vector index" only adds tickets already in incidents.parquet; new SNOW weeks need `--refresh` (or a run from ingest) first. |
| 5 | Low | run_pipeline.py:90-91 | run_log.json is overwritten with only the steps of this run; timings of the earlier full run are lost. It is also not written when a step fails. |
| 6 | Low | run_pipeline.py:65-67 | If thesis reports are missing the model card is skipped with a print only; the exit code is still 0. |
| 7 | Low | run_pipeline.py:48 | `HF_HUB_OFFLINE=1` is forced (unless set). On a fresh machine without the cached embedding model the vectordb step fails; the README sets the same variable for the demo (README.md:22). |

Could not verify:
- Run times of each step: artifacts/run_log.json holds them but was not opened for this section (NOT FOUND here).

### run_tuning.py

**Header.** 70 lines. Last modified 2026-10-10. Purpose: re-tune every component on the final data, save the
chosen settings, then re-run the pipeline so production uses them (docstring, lines 2-15).

**Where it fits.** Run by the analyst after the final data is ingested (README.md line 42: "the selection studies
(`outputs/tuning/`)"). It calls `run(ctx)` of each module in `orion_ew/tuning/`, then `run_pipeline.py --from labels`
as a subprocess.

**Reads / writes.**

| Kind | Path | Where |
|---|---|---|
| Reads | outputs/tuning/<key>_results.json (earlier decisions) | run_tuning.py:main lines 46-52; orion_ew/tuning/common.py:load_json lines 78-79 |
| Writes | outputs/tuning/<key>_results.json, outputs/tuning/<name>_<kind>.txt | orion_ew/tuning/common.py:save_json lines 72-74; common.py line 137 |
| Writes | artifacts/tuned_params.json | orion_ew/tuning/final.py line 64 |
| Writes | artifacts/fusion.joblib | orion_ew/tuning/fusion_study.py line 152 |
| Writes (indirect) | every pipeline output from `labels` on | run_tuning.py lines 63-66 |

**Constants, flags, environment.**

| Item | Default | Lines | Meaning |
|---|---|---|---|
| `--only <study>` | none (all) | 41 | Run one study; earlier decisions are restored from saved JSON |
| `--no-apply` | off | 42 | Do not re-run the pipeline |
| `ORION_IGNORE_TUNED=1` | always set | 23 | Studies start from untuned defaults (read in orion_ew/config.py lines 158-159, 172) |
| `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `VECLIB_MAXIMUM_THREADS` | `"1"` if unset | 25-26 | One BLAS thread per grid-search process |
| `STUDIES` | 11 entries | 31-36 | (name, module, result key, decision key); order of execution |

Study order in `STUDIES`: windows (1_windows), predictor (2_predictor), onset (9_onset), profile (10_profile),
text (3_text), kg (4_kg), fusion (5_fusion), root_cause (7_root_cause), calibration (8_calibration), significance
(no key), final (no key).

**Functions.**

`main()` (lines 39-66). Parses `--only` and `--no-apply`. Builds a `common.Context()` and restores every saved
decision: for each study with a result key it loads outputs/tuning/<key>_results.json and copies its `decision` into
`ctx.decisions`; the `onset` and `profile` studies share the `features` decision dict and each updates its own key
(lines 49-50). Then it runs `module.run(ctx)` for every study (or only the one chosen) and prints timings. If
`--no-apply` is off and either all studies ran or `--only final` was used, it re-runs `run_pipeline.py --from labels`
with `ORION_IGNORE_TUNED` removed from the environment, `check=True` (lines 63-66). Side effects: overwrites the
outputs/tuning/ files, artifacts/tuned_params.json, artifacts/fusion.joblib and then every pipeline artifact.
Callers: command line only.

Critical excerpt - decision restore and apply step (run_tuning.py lines 45-52, 63-66):

```python
    ctx = common.Context()
    for name, _, key, decision in STUDIES:   # restore decisions already made by earlier runs
        saved = common.load_json(key) if key else None
        if saved and "decision" in saved:
            if decision == "features":   # studies 9 and 10 each own one key of this dict
                ctx.decisions.setdefault("features", {}).update(saved["decision"])
            else:
                ctx.decisions[decision] = saved["decision"]
...
    if not args.no_apply and (not args.only or args.only == "final"):
        print("\nApplying tuned settings: re-running the pipeline from labels...")
        env = {k: v for k, v in os.environ.items() if k != "ORION_IGNORE_TUNED"}
        subprocess.run([sys.executable, "run_pipeline.py", "--from", "labels"], check=True, env=env)
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | run_tuning.py:66 | `run_pipeline.py` is a relative path with no `cwd=`; the apply step fails if the script is started from another folder. |
| 2 | Medium | run_tuning.py:63 | `--only fusion` (or any study but `final`) changes artifacts/fusion.joblib or saved decisions but does not re-run the pipeline and does not rewrite tuned_params.json; production keeps the old settings until `final` runs. Only a print hints at this. |
| 3 | Low | run_tuning.py:4-5 vs 31-36 | The docstring lists studies 1-8 only; the code also runs onset (9), profile (10) and significance. The docstring order ("... 8 calibration -> 6 final") is right for the end but misses these three. |
| 4 | Low | run_tuning.py:46-52 | A stale outputs/tuning/<key>_results.json from an older data set is silently reused as a decision when running `--only`; there is no date or data-hash check. |
| 5 | Low | run_tuning.py:25-26 | `setdefault` keeps any thread variables already exported in the shell, so a user who exported e.g. `OMP_NUM_THREADS=8` gets oversubscription during grid search. |

Could not verify:
- Total tuning run time (no log file named in the code; NOT FOUND).
- Random seeds of each study (set inside orion_ew/tuning/*, not read for this section).

### orion_config.py

**Header.** 29 lines. Last modified 2026-08-03. Purpose: "Non-secret configuration for Orion BigQuery downloads"
(docstring, line 1). It holds constants only; it has no functions.

**Where it fits.** Imported for `QUERY_PROJECT` and `SOURCE_DATASET` by scripts/pull_option_a.py (line 41),
scripts/build_review_pack.py (line 23, to mask these names), scripts/run_audits.py (line 188), orion_ew/acquire.py
(lines 166, 239) and several older files in pipeline/ and experiments/. pipeline/orion_eda_online.py (line 15) also
imports `TABLES`, `START_DATE`, `END_DATE_EXCLUSIVE`.

**Reads / writes.** Nothing.

**Constants** (identifiers masked):

| Name | Line | Value | Used by (grep) |
|---|---|---|---|
| `QUERY_PROJECT` | 3 | `"<project>"` (the billing project) | pull_option_a, run_audits, acquire, pipeline/*, experiments/* |
| `SOURCE_DATASET` | 4 | `"<project>.<dataset>"` (a second project + the raw view dataset) | same as above |
| `START_DATE` | 6 | `"2026-01-01"` | pipeline/orion_eda_online.py only |
| `END_DATE_EXCLUSIVE` | 7 | `"2026-08-01"` | pipeline/orion_eda_online.py only |
| `DEFAULT_BATCH_DAYS` | 8 | `7` | no importer found |
| `DEFAULT_OUTPUT_DIR` | 9 | `"orion_downloads_2026_01_to_07"` | no importer found; the folder does not exist at the repo root |
| `TABLES` | 11-29 | 17 Orion view names (device_daily_detail ... system_events_daily_log) | pipeline/orion_eda_online.py |

**Functions.** None.

Excerpt (lines 1-9, masked):

```python
"""Non-secret configuration for Orion BigQuery downloads."""

QUERY_PROJECT = "<project>"
SOURCE_DATASET = "<project>.<dataset>"

START_DATE = "2026-01-01"
END_DATE_EXCLUSIVE = "2026-08-01"
DEFAULT_BATCH_DAYS = 7
DEFAULT_OUTPUT_DIR = "orion_downloads_2026_01_to_07"
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | orion_config.py:3-4 | Real project and dataset names are in a tracked source file. They are not secrets (the docstring says so) but they are internal identifiers. build_review_pack masks them; export_clean_repo does **not** copy this file (not in its `INCLUDE`), which in turn breaks the copied scripts that import it. The pre-commit hook has no rule for these names (see its section). |
| 2 | Low | orion_config.py:6-9 | `START_DATE`, `END_DATE_EXCLUSIVE`, `DEFAULT_BATCH_DAYS`, `DEFAULT_OUTPUT_DIR` describe the old Jan-Jul pull. The product window (27 Jul - 9 Oct, scripts/pull_option_a.py docstring line 2) is defined elsewhere. Stale constants can mislead a reader. |
| 3 | Low | orion_config.py:11-29 | `TABLES` lists 17 views; the product pipeline uses its own table lists (e.g. orion_ew/ingest.py:telemetry_files lines 127-128). Two sources of truth. |

### scripts/pull_snow_weeks.py

**Header.** 69 lines. Last modified 2026-10-10. Purpose: pull ServiceNow incidents for given ISO weeks, one thread per
week, resumable (docstring, lines 2-7).

**Where it fits.** First data step for tickets. The analyst runs it by hand (README.md line 37). Its JSONL files are
read by `orion_ew.ingest` (orion_ew/ingest.py line 221: `snow_incidents_week_*.jsonl`). It calls the ServiceNow
list API, **not** BigQuery, so it does not bill BigQuery. It imports `PAGE_SIZE`, `SNOW_HEADERS`, `SNOW_LIST_URL` from
pipeline/snow_orion_bulk_analysis.py (line 20). There, `PAGE_SIZE = 250` (line 51) and the headers come from the
environment variable `ORION_SNOW_HEADERS` or the git-ignored `.secrets/snow_headers.json` (lines 39-41). The URL is
hard-coded there (line 37; not reproduced).

**Reads / writes.**

| Kind | Path |
|---|---|
| Reads | data/monthly_pull/snow_pull_state_<week>.json (resume state), `.secrets/snow_headers.json` or `$ORION_SNOW_HEADERS` (via the import) |
| Writes (append) | data/monthly_pull/snow_incidents_week_<week>.jsonl |
| Writes (overwrite) | data/monthly_pull/snow_pull_state_<week>.json after every page |

**CLI and constants.**

| Item | Value | Line |
|---|---|---|
| Positional args | ISO weeks like `2026-W38`; no default | 66 |
| Threads | `len(weeks)` | 67 |
| Server filter | `sys_created_on` in [Monday 00:00, next Monday 00:00), newest first | 30 |
| Extra param | `"date_filter": "Last 60 days"` (hard-coded) | 38 |
| Retries per page | 5, no wait between tries | 40 |
| HTTP timeout | 120 s | 42 |
| TLS check | `verify=False`, warnings silenced | 22, 42 |
| Progress print | every 25,000 tickets | 59 |

**Functions.**

`pull_week(week)` (lines 26-62). Turns `YYYY-Www` into a Monday start and a +7-day end and builds the ServiceNow filter.
Loads the resume state (offset, fetched, total, done) or starts at offset 0; if `done` is set it returns at once.
Opens the week's JSONL in append mode and loops: GET one page (up to 5 tries), on the first page reads
`totalRowCount`, appends the incidents, flushes, advances the offset by `PAGE_SIZE`, sets `done` when the page is
empty or the offset passes the total, and writes the state file. Returns a status string. Side effects: network calls
with credentials, append to JSONL, overwrite of the state file. Caller: the `__main__` block.

`__main__` block (lines 65-69). Reads the week list from `sys.argv` and runs `pull_week` for all weeks in a thread pool,
printing each result in order.

Critical excerpt - resume and checkpoint logic (lines 31-35, 53-58):

```python
    state_path = OUT / f"snow_pull_state_{week}.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {"offset": 0, "fetched": 0, "total": None,
                                                                           "done": False}
    if state.get("done"):
        return f"{week}: already done ({state['fetched']:,})"
...
            out.writelines(json.dumps(i, default=str) + "\n" for i in inc)
            out.flush()
            state["fetched"] += len(inc)
            state["offset"] += PAGE_SIZE
            state["done"] = not inc or state["offset"] >= state["total"]
            state_path.write_text(json.dumps(state))
```

The JSONL is flushed before the state is saved. A crash between the two re-fetches one page on resume; the docstring
says ingest keeps the last copy per ticket number (line 5).

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | scripts/pull_snow_weeks.py:22, 42 | TLS certificate checks are off (`verify=False`) and the warning is silenced, while auth headers are sent on every request. A man-in-the-middle could read the credentials. |
| 2 | Medium | scripts/pull_snow_weeks.py:38 | `"date_filter": "Last 60 days"` is sent with every request. For weeks older than 60 days the server may return fewer or no tickets, and the script would then mark the week `done` (line 57) with no error. Effect on the server side NOT FOUND in code. |
| 3 | Medium | scripts/pull_snow_weeks.py:34, 57 | Offset paging over a live, newest-first list: if the current week is pulled while tickets are still being created, rows shift between pages (duplicates or gaps), `total` is fixed at the first page, and once `done` is set a re-run never fetches the rest of the week. Delete the state file to re-pull. |
| 4 | Low | scripts/pull_snow_weeks.py:40-48 | Retries have no back-off; a 401/403 is retried 5 times immediately and reported as "HTTP / network errors". The status code is not printed. |
| 5 | Low | scripts/pull_snow_weeks.py:49-52, 66-67 | No input checks: no weeks -> `ThreadPoolExecutor(max_workers=0)` raises; a bad week string raises; an empty `next` list raises `IndexError`; a non-JSON reply raises in the worker and stops the printing loop. |
| 6 | Low | scripts/pull_snow_weeks.py:23 | data/monthly_pull/ is not created if missing (no `mkdir`). |

Could not verify:
- How the ServiceNow endpoint interprets `date_filter` together with `filter` (server behaviour, not in code).

Recorded result (THESIS_STATUS.md line 308): SNOW W38-W41 pulled with this script, "105,267 / 104,564 / 100,725 /
92,000 tickets (W41 to 10 Oct); 669,597 unique tickets after ingest". W41 was pulled while still open, which is the
case in review note 3.

### scripts/pull_option_a.py

**Header.** 308 lines. Last modified 2026-10-10. Purpose: S0 "Option A" pull - every Orion table, one query each, for
the monitored devices over 27 Jul - 9 Oct (docstring, lines 2-24). Default is a free dry run; a real pull needs
`--approved`.

**Where it fits.** Run by hand by the analyst after the spend is approved (decision D4). Its weekly folders are read
by `orion_ew.ingest` (orion_ew/ingest.py:telemetry_files lines 130-137) and `orion_ew.logs`. It calls BigQuery
through `google.cloud.bigquery` (line 39), uses `QUERY_PROJECT` / `SOURCE_DATASET` from orion_config.py (line 41) and
`incident_identity()` from orion_ew/acquire.py (line 43) to get the SNOW short host names and serials.

**BigQuery cost (from THESIS_STATUS.md, not from code).**

| Run | Recorded cost | Where |
|---|---|---|
| Approved main pull (`--message --approved --max-gb 12`) | "$37.91 list price" (plan); "all 17 tables, ~6,067 GB billed in total (~$37.9 list, matches the plan), 5.4 GB on disk" | THESIS_STATUS.md lines 91, 308 |
| First attempt (stopped at lookup) | "only the ~6 GB lookup was billed" | THESIS_STATUS.md line 256 |
| Column fix | "+$0.14" | THESIS_STATUS.md line 257 |
| Restarts | "reused BigQuery's cached result (0 GB billed again)" | THESIS_STATUS.md lines 258, 260 |
| `--topup` | "92.8 GB scanned, $0.58 list; 466k device-days", 6,897 new devices | THESIS_STATUS.md line 269 |

The saved plan outputs/s0_pull_plan.json currently holds `total_gb` 6066.377354013, `usd_list_price` 37.91485846258125,
`devices_to_pull` 16211, `monitored_devices` 12781, `message` true (read with a one-line JSON print).

**Reads / writes.**

| Kind | Path | Lines |
|---|---|---|
| Reads | artifacts/devices.parquet (`host`) | 221, 265 |
| Reads | data/monthly_pull/snow_incidents_week_*.jsonl (`cmdb_ci` short host, `u_serial_number`) via `incident_identity()` (orion_ew/acquire.py lines 196-215) | 223, 266 |
| Writes (every run, overwrite) | outputs/s0_pull_plan.json | 295-296 |
| Writes (approved) | data/monthly_pull/option_a/resolved_ticket_devices.csv (only if missing) | 274-279 |
| Writes (approved) | data/monthly_pull/option_a/orion_week_YYYY-Www/<table>.jsonl.gz + <table>.done (row count) | 147-163 |
| Writes (approved) | data/monthly_pull/option_a/<table>.done ("n rows, x GB billed, weeks ...") | 213 |
| Writes (`--topup --approved`) | same layout under data/monthly_pull/option_a_topup/ | 235-249 |
| Deletes | leftover weekly files of a table (`orion_week_*/<table>.*`) when a pull of that table starts | 144-145 |
| Deletes | the old single-file option_a/<table>.jsonl.gz after it is split by week | 181 |

**CLI flags and constants.**

| Item | Default / value | Line | Meaning |
|---|---|---|---|
| `--approved` | off | 255 | Real pull; without it only dry runs |
| `--message` | off | 256 | Adds `message` column to system_events_daily_log (bigger scan) |
| `--max-gb` | 18.0 | 257 | Stop when the pull folder on disk passes this size |
| `--topup` | off | 258-259 | Core tables only, for SNOW ticket devices not pulled before |
| `START, END` | "2026-07-27", "2026-10-09" | 45 | Window (hard-coded, not in config) |
| `OUT`, `TOPUP` | data/monthly_pull/option_a, option_a_topup | 46-47 | Output folders |
| `CORE` | 4 tables | 48-49 | Tables for `--topup` |
| `USD_PER_TB` | 6.25 | 51 | List price used for the printed cost |
| `HOST` | `LOWER(SPLIT(computer_name, '.')[OFFSET(0)])` | 52 | Short host name key |
| `LOG_FILTER` | Critical/Error/Warning on System, Application, *Storage*, *Kernel* | 53-54 | Extra WHERE for system events |
| `TABLES` | 17 tables -> (columns, extra WHERE, mode) | 57-90 | `"versions"` mode for drivers and installed apps |
| Byte cap | dry run x 1.1 + 10**7 bytes | 191, 240, 276-277 | `maximum_bytes_billed` per real query |
| Read batch | 100,000 rows | 176 | Split of old single files |
| REST page | 50,000 rows | 199 | Fallback paging |
| Disk check | every 1,000,000 rows | 200-210 | Folder size check |

**Functions.**

`sql_for(table, message)` (lines 93-104). Builds the SELECT for one table: the listed columns, the window and host
filter (`@start`, `@end`, `@hosts` are query parameters), plus the table's extra filter. With `message` the system
events query also selects `message`. In `"versions"` mode it groups by host, the listed columns and ISO week and
returns first / last / count of days seen. Output: SQL string. No side effects. Callers: `main`, `topup`.

`resolve_sql()` (lines 107-110). SQL that finds Orion host + serial for every SNOW ticket device, matched by short
host name or by serial, in device_daily_detail over the window. Callers: `main`, `topup`.

`params(hosts=None, snow_hosts=None, snow_serials=None)` (lines 113-120). Builds the BigQuery parameter list:
`start`, `end` always; `hosts` array if given; `snow_hosts` and `snow_serials` arrays if given (lists are sorted).

`dry(client, sql, p)` (lines 123-125). Runs a dry-run query (`dry_run=True`, `use_query_cache=False`) and returns
`total_bytes_processed`. Free, but needs credentials. Callers: `main`, `topup`.

`folder_gb()` (lines 128-129). Sums file sizes under `OUT` (in GB); 0 if the folder does not exist.

`iso_week(row)` (lines 132-136). Returns `row["week"]` if present ("versions" mode), else the ISO week of the first
10 characters of `load_date`, as `YYYY-Www`.

`WeeklyWriter` (lines 139-163). Splits one table's rows into one gzip JSONL per ISO week.
- `__init__(self, name)` (142-145): stores the table name and **deletes** any `orion_week_*/<name>.*` files left by an
  interrupted run.
- `write(self, rows)` (147-157): groups rows by `iso_week`, opens `orion_week_<wk>/<name>.jsonl.gz` on first use,
  appends JSON lines and counts them.
- `close(self)` (159-163): closes every file, writes `<name>.done` with the row count per week, returns the counts.

`split_existing(name, log=print)` (lines 166-182). For a table pulled before the weekly layout (single
`option_a/<name>.jsonl.gz`): reads it in 100,000-row batches into a `WeeklyWriter`, closes it, then **deletes** the
single file. Returns early if the file does not exist. Caller: `pull` (only when the table is already done).

`pull(client, name, sql, p, scan_bytes, max_gb, log=print)` (lines 185-214). If `option_a/<name>.done` exists it only
splits an old single file and returns (resume). Otherwise it runs the real query with `maximum_bytes_billed` = dry
run x 1.1 + 10 MB, reads the result through the BigQuery Storage Read API (falls back to REST pages of 50,000 if that
import or client fails), writes rows by week, checks the folder size every million rows and exits if it passes
`max_gb`. At the end it writes `<name>.done` with rows, GB billed and weeks. **Bills BigQuery.** Callers: `main`,
`topup`.

`topup(a)` (lines 217-250). For new SNOW weeks. Builds the "already pulled" host set (devices.parquet hosts plus
option_a/resolved_ticket_devices.csv), dry-runs the resolve query and the 4 `CORE` tables and prints GB and $.
Without `--approved` it stops. With it, it switches the global `OUT` to option_a_topup/, runs the resolve query once
(capped) and saves resolved_ticket_devices.csv there, keeps only hosts not pulled before, and calls `pull` for the 4
core tables with those hosts. **Bills BigQuery when approved.** Caller: `main`.

`main()` (lines 253-304). Parses flags; `--topup` goes to `topup`. Otherwise: loads monitored hosts and SNOW
identities, dry-runs the resolve query, and (approved only) runs it once and adds the resolved hosts. Dry-runs all 17
table queries, prints a per-table GB / $ table and the total, writes outputs/s0_pull_plan.json, and stops unless
`--approved`. With `--approved` it calls `pull` for every table in `TABLES` order.

Critical excerpt 1 - the query builder (lines 93-110). The dataset is a variable here; rendered it reads
`` `<project>.<dataset>.<table>` ``:

```python
def sql_for(table, message):
    cols, extra, mode = TABLES[table]
    if table == "system_events_daily_log" and message:
        cols += ", message"
    where = f"load_date BETWEEN @start AND @end AND {HOST} IN UNNEST(@hosts)" + (f" AND {extra}" if extra else "")
    src = f"`{SOURCE_DATASET}.{table}`"
    if mode == "versions":   # first / last day seen per device, name+version and ISO week
        wk = "FORMAT_DATE('%G-W%V', SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)))"
        return (f"SELECT {HOST} AS host, {cols}, {wk} AS week, MIN(load_date) AS first_seen, "
                f"MAX(load_date) AS last_seen, COUNT(DISTINCT load_date) AS days_seen FROM {src} WHERE {where} "
                f"GROUP BY host, {cols}, week")
    return f"SELECT {cols} FROM {src} WHERE {where}"


def resolve_sql():
    return (f"SELECT DISTINCT {HOST} AS host, LOWER(TRIM(serial_number)) AS serial "
            f"FROM `{SOURCE_DATASET}.device_daily_detail` WHERE load_date BETWEEN @start AND @end "
            f"AND ({HOST} IN UNNEST(@snow_hosts) OR LOWER(TRIM(serial_number)) IN UNNEST(@snow_serials))")
```

Host lists go in as query parameters, and table names come from the fixed `TABLES` dict, so there is no SQL injection
path.

Critical excerpt 2 - dry-run and cost guards (lines 123-125, 185-193, 298-304):

```python
def dry(client, sql, p):
    cfg = bigquery.QueryJobConfig(query_parameters=p, dry_run=True, use_query_cache=False)
    return client.query(sql, job_config=cfg).total_bytes_processed
...
def pull(client, name, sql, p, scan_bytes, max_gb, log=print):
    done = OUT / f"{name}.done"
    if done.exists():
        split_existing(name, log)
        log(f"  {name:<44} already done ({done.read_text().strip()})")
        return
    cfg = bigquery.QueryJobConfig(query_parameters=p, maximum_bytes_billed=int(math.ceil(scan_bytes * 1.1)) + 10**7)
    job = client.query(sql, job_config=cfg)
    result = job.result()
...
    if not a.approved:
        print("Dry run only. Nothing was pulled or billed. Re-run with --approved after the spend is confirmed.")
        return

    for t in TABLES:
        pull(client, t, sql_for(t, a.message), tp, plan["queries"][t], a.max_gb)
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | scripts/pull_option_a.py:298-304 | `--approved` starts billing right after printing the plan. Nothing compares the new total with the approved budget (D4: $37.91, THESIS_STATUS.md line 91). The per-query cap is 1.1 x the dry run of the same run, so a bigger plan (e.g. more tables or `--message` added) would still be pulled. |
| 2 | Medium | scripts/pull_option_a.py:295-296 | Every dry run overwrites outputs/s0_pull_plan.json, which is the only on-disk record of the approved plan. A later dry run (with today's larger devices.parquet) replaces it. `--topup` writes no plan file at all. |
| 3 | Medium | scripts/pull_option_a.py:144-145, 209-210 | Resume is per table. When the disk cap stops a pull (`SystemExit`), the open gzip files are not closed, and the next run deletes them and re-runs the whole table query. THESIS_STATUS.md line 260 reports 0 GB billed on restart thanks to BigQuery's cached result; whether the cache still holds later is not checked in code. |
| 4 | Low | scripts/pull_option_a.py:194-199 | The Read-API fallback catches only errors raised while creating the client / generator. A permission error raised later inside `to_arrow_iterable` surfaces in the loop (line 202) and stops the run instead of falling back. The bare `except Exception` also hides why the fallback was used. |
| 5 | Low | scripts/pull_option_a.py:219, 235 | `topup` rebinds the module-level `OUT` with `global`; `pull`, `folder_gb`, `WeeklyWriter` silently follow it. Works, but fragile. |
| 6 | Low | scripts/pull_option_a.py:45, 51 | Window and $6.25/TB list price are hard-coded, not in config; printed "$" is list price, not the actual contract price. |
| 7 | Low | scripts/pull_option_a.py:257 vs THESIS_STATUS.md:308 | Default `--max-gb` is 18.0; the recorded run used `--max-gb 12` because "Only 19 GB free" (THESIS_STATUS.md line 259). The default leaves ~1 GB margin on that disk. |
| 8 | Low | scripts/pull_option_a.py:281-283 | In a dry run `devices_to_pull` is only the monitored set (resolved ticket devices are added only when approved), so the plan's device count understates the real pull. Scan bytes are not affected (comment line 282). |
| 9 | Low | scripts/pull_option_a.py:136 | A row with an empty `load_date` raises in `iso_week` and stops the pull mid-table. |

Could not verify:
- Whether `load_date` is a STRING or DATE column (the `BETWEEN` uses STRING parameters; the version query casts it).
- That the views are unpartitioned (stated in the docstring line 8-9 and comments lines 226, 282; not checkable without BigQuery).

### scripts/fleet_count.sql

**Header.** 9 lines. Last modified 2026-10-10. Purpose: count distinct Orion devices in the window the healthy
controls were drawn from, for fleet-scale reporting (THESIS_GAPS T10) (comment lines 1-5). No functions.

**Where it fits.** Not run by any Python code. scripts/run_audits.py reads its text and only **dry-runs** it
(run_audits.py line 189; see that section). A person runs it by hand with the `bq` CLI (comment line 4). The result is
typed into orion_ew/config.py as `FLEET_ORION_DEVICES = 367_084` (config.py lines 132-134), then
`FLEET_NO_TICKET_DEVICES = FLEET_ORION_DEVICES - FLEET_TICKET_DEVICES` (config.py line 136) and
`NEG_FRACTION = N_CONTROLS / FLEET_NO_TICKET_DEVICES` (config.py line 138).

**Reads / writes.** Reads `<project>.<dataset>.device_performance_daily_summary` (columns computer_name, load_date).
Writes nothing.

**Hard-coded values.** Window `'2026-07-27'` to `'2026-09-13'` (line 8); short host name rule
`LOWER(SPLIT(computer_name, '.')[OFFSET(0)])` (line 6), the same as `HOST` in scripts/pull_option_a.py line 52.

**BigQuery cost.** orion_ew/config.py line 132: "run 2026-10-09 (4.11 GB)". A second count for W38-W41 was dry-run
only: "4.13 GB, about $0.026 at list price; not run pending approval" (orion_ew/fleet_new_weeks.py lines 108-109).
THESIS_STATUS.md line 25 records `FLEET_ORION_DEVICES = 367,084`.

Full text (masked; lines 1-9):

```sql
-- Fleet size for fleet-scale reporting (THESIS_GAPS T10).
-- Same table and window the 10,000 healthy controls were drawn from (experiments/pull_temporal_controls.py).
-- Reads only computer_name and load_date. Check the cost first (free, scans nothing):
--   bq query --use_legacy_sql=false --dry_run < scripts/fleet_count.sql
-- Then: FLEET_NO_TICKET_DEVICES = orion_devices - ticket devices found in Orion (see outputs/thesis/checks/sampling.md).
SELECT COUNT(DISTINCT LOWER(SPLIT(computer_name, '.')[OFFSET(0)])) AS orion_devices
FROM `<project>.<dataset>.device_performance_daily_summary`
WHERE load_date BETWEEN '2026-07-27' AND '2026-09-13'
  AND computer_name IS NOT NULL;
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | scripts/fleet_count.sql:7 | The real project and dataset name are hard-coded in the SQL (masked above). The file is not yet tracked by git (`git ls-files` does not list it), but neither the pre-commit hook nor the export scan would stop it. orion_config.py already holds the same names; the SQL cannot import them, so the two can drift. |
| 2 | Medium | orion_ew/config.py:135 vs scripts/fleet_count.sql:5 | The subtraction uses `FLEET_TICKET_DEVICES = 2_781` ("the incident download"). After S0 the pull found 16,211 devices incl. 3,430 more ticket devices, and the top-up 6,897 more (THESIS_STATUS.md lines 269, 308). The fleet no-ticket count is therefore based on an older ticket-device count. |
| 3 | Low | scripts/fleet_count.sql:3 | "free, scans nothing" refers to the dry run only; the real run billed 4.11 GB (config.py line 132). The comment could be read as the query being free. |
| 4 | Low | scripts/fleet_count.sql:8 | Window is hard-coded to the label window (to 13 Sep); the W38-W41 count needs a hand edit (fleet_new_weeks.py line 108 mentions "with 14 Sep - 10 Oct"). |

Could not verify:
- The query result itself (only the number typed into config.py was found; no saved query output).

### scripts/freeze_model.py

**Header.** 72 lines. Last modified 2026-10-10. Purpose: M0 - freeze the production model before new data lands, so
later weeks can be scored without retraining (M5) (docstring, lines 2-7).

**Where it fits.** Run once by hand. The frozen copy is used by orion_ew/frozen_eval.py, which hard-codes
`FROZEN = C.ARTIFACTS / "frozen" / "2026-09-13"` (frozen_eval.py line 29). It calls only pandas, shutil, hashlib and
orion_ew/config.py paths. No BigQuery.

**Reads / writes.**

| Kind | Path | Lines |
|---|---|---|
| Reads | artifacts/telemetry.parquet (host, date) | 33 |
| Reads | artifacts/model_card.json, artifacts/training_set.parquet (week, label_hw, source), artifacts/incidents.parquet (opened_at) | 44-46 |
| Copies (if present) | artifacts/model.joblib, model_card.json, tuned_params.json, text_model.joblib, population.json, fusion.joblib, root_cause_memory.joblib, patterns.parquet, kg_cases.parquet -> artifacts/frozen/<cut-off>/ | 21, 40-43 |
| Writes (overwrite) | outputs/thesis/FROZEN_MODEL.md | 67 |

**Constants.** `FILES` (line 21): the 9 artifacts above. Cut-off = last telemetry date (line 34). Hash block size
1 MiB (`1 << 20`, line 27). No CLI flags.

**Functions.**

`sha256(path)` (lines 24-29). Streams a file in 1 MiB blocks and returns the hex SHA-256. No side effects. Caller:
`main`.

`main()` (lines 32-68). Reads telemetry dates and sets the cut-off to the last date. If
artifacts/frozen/<cut-off>/ exists it exits with a message (guard). Else it creates the folder, copies every file in
`FILES` that exists (with `copy2`, keeping timestamps) and records name, size and SHA-256. It then reads the model
card, training set and incidents and writes outputs/thesis/FROZEN_MODEL.md with: freeze time, telemetry range and
size, ticket date range, training rows and positives per week, algorithm and parameters, window, profile and
calibration settings, locked-week ROC-AUC / PR-AUC, and the file hash table. Side effects: new folder + copies;
overwrite of FROZEN_MODEL.md.

Critical excerpt - cut-off and overwrite guard (lines 33-43):

```python
    tel = pd.read_parquet(C.TELEMETRY, columns=["host", "date"])
    cutoff = tel["date"].max().date()
    out = C.ARTIFACTS / "frozen" / str(cutoff)
    if out.exists():
        sys.exit(f"{out} already exists - a model for this cut-off is frozen; delete it by hand to refreeze")
    out.mkdir(parents=True)
    rows = []
    for f in FILES:
        if f.exists():
            shutil.copy2(f, out / f.name)
            rows.append((f.name, f.stat().st_size, sha256(f)))
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | scripts/freeze_model.py:34-37, 67 | The guard only checks the folder for the *current* last telemetry date. Telemetry now runs to 9 Oct (THESIS_STATUS.md line 175), so a new run would pass the guard, create artifacts/frozen/2026-10-09/ and **overwrite outputs/thesis/FROZEN_MODEL.md**, the only record (hashes, config, locked-week AUC) of the 2026-09-13 model that M5 uses (orion_ew/frozen_eval.py line 29). |
| 2 | Medium | scripts/freeze_model.py:55-56 | The text says "training positives are capped at the last telemetry day ({cutoff})". Since S0, labels are capped by `LABEL_END = "2026-09-13"` (orion_ew/config.py), not by the last telemetry day, so the sentence would be wrong on a new freeze. |
| 3 | Medium | scripts/freeze_model.py:41 | Missing files are skipped silently (no warning). A freeze without, e.g., fusion.joblib or tuned_params.json looks complete. kg_edges.parquet and root_cause_cases.parquet are not in `FILES`; whether scoring needs them was not checked. |
| 4 | Low | scripts/freeze_model.py:4 | The docstring says "data snapshot"; only summary statistics of the data are written, not the training set or telemetry. Reproducing the frozen training set needs other copies (frozen_eval cites artifacts/pre_s0/, THESIS_STATUS.md line 273). |
| 5 | Low | scripts/freeze_model.py:43 | Hash is taken from the source file after the copy, not from the copy; fine with `copy2`, but a copy error would not be caught by a hash check. |

Could not verify:
- Whether the existing artifacts/frozen/2026-09-13/ was made by this exact version of the script (file modified 2026-10-10; frozen_eval.py line 177 says "frozen 9 Oct").
- Whether `G.Explainer.load` needs kg_edges.parquet at scoring time.

### scripts/regenerate_results.py

**Header.** 94 lines. Last modified 2026-10-10. Purpose: M0 - regenerate every thesis report with the current
production model, in dependency order; optional changelog of headline numbers (docstring, lines 2-8).

**Where it fits.** Run by hand after the model changes (README.md line 43), and as step 1 of
scripts/freeze_results.py (its docstring, line 5). run_pipeline.py tells the user to run it when the model card
cannot be built (run_pipeline.py lines 66-67). It calls 15 report functions in `orion_ew`. No BigQuery.

**The 15 steps** (`steps()`, lines 28-32), in order:

| # | Name | Function |
|---|---|---|
| 1 | rq1_core | `reports.rq1_core` |
| 2 | capacity | `reports.capacity` |
| 3 | stability | `reports.stability` |
| 4 | backtest | `backtest.run` |
| 5 | lead_time | `reports.lead_time` |
| 6 | learning_curve | `reports.learning_curve` |
| 7 | ablation | `ablation.run` |
| 8 | issue_type | `issue_type.run` |
| 9 | root_cause | `root_cause_eval.run` |
| 10 | kg | `kg_eval.run` |
| 11 | shapley | `shapley.run` |
| 12 | feedback_sim | `feedback_sim.run` |
| 13 | monitoring | `monitoring.run` |
| 14 | importance | `importance.run` |
| 15 | model_card | `model_card.run` |

**Reads / writes.**

| Kind | Path | Lines |
|---|---|---|
| Writes (via steps) | outputs/thesis/results/*, outputs/monitoring/*, artifacts/model_card.json, outputs/thesis/model_card.md | 28-32 |
| Writes (overwrite) | outputs/thesis/regenerate_log.txt | 22, 87 |
| Reads (`--changelog`) | outputs/thesis/results/rq1_core.json, backtest.json and the same files in the baseline folder | 35-48 |
| Writes (append, `--changelog`) | outputs/RESULTS_CHANGELOG.md | 60-61 |

**CLI flags.**

| Flag | Default | Line | Meaning |
|---|---|---|---|
| `--only a,b` | "" (all) | 67 | Comma list of step names; unknown names are ignored |
| `--changelog` | off | 68 | Append a before/after table to outputs/RESULTS_CHANGELOG.md |
| `--baseline <folder>` | "" -> outputs/thesis/results_400trees | 69 | Folder under outputs/thesis/ to compare with |
| `--title`, `--reason` | "" -> defaults of `changelog()` | 70-71 | Changelog heading and reason |

**Functions.**

`steps()` (lines 25-32). Imports the 11 report modules lazily and returns the ordered list of (name, function)
pairs above. Caller: `main`.

`headline(folder)` (lines 35-48). From `<folder>/rq1_core.json` takes W37 ROC-AUC, PR-AUC, fleet PR-AUC and P@25; from
`<folder>/backtest.json` takes the fleet ROC-AUC of each "new" backtest. Missing files give fewer keys. Returns a dict.
Caller: `changelog`.

`changelog(old_dir=OLD, title=..., reason=...)` (lines 51-62). Compares `headline(old_dir)` with `headline(RES)` for
keys present in both, builds a markdown table (Before / After / Change), and appends it with today's date, the title
and reason to outputs/RESULTS_CHANGELOG.md; also prints it. The default title is "400 -> 2,000 trees (P12 / M0)" with a
fixed reason about Extra Trees retrain noise (lines 51-53).

`main()` (lines 65-90). Parses flags, writes a header line with the tree count, then runs each selected step with
logging silenced (`fn(log=lambda *x, **k: None)`). Any exception is caught and recorded as `FAIL` with the traceback;
the next step still runs. Writes the log file, then the changelog if asked. Exit code is 0 even when steps fail.

Critical excerpt - keep-going loop (lines 76-87):

```python
    for name, fn in steps():
        if only and name not in only:
            continue
        t0 = time.time()
        try:
            fn(log=lambda *x, **k: None)
            msg = f"OK    {name:<15} {time.time() - t0:7.0f}s"
        except Exception:   # keep going: one broken report must not block the rest
            msg = f"FAIL  {name:<15} {time.time() - t0:7.0f}s\n{traceback.format_exc()}"
        print(msg, flush=True)
        lines.append(msg)
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | scripts/regenerate_results.py:80-87 | Failures are swallowed and the process exits 0. A caller that checks the exit code (scripts/freeze_results.py step 1) cannot see a failed report unless it parses the log (checked in that section). |
| 2 | Medium | scripts/regenerate_results.py:51-53, 89 | `--changelog` without `--title` / `--reason` appends an entry titled "400 -> 2,000 trees (P12 / M0)" with that fixed reason, whatever changed. The default baseline outputs/thesis/results_400trees/ is also that old run. Easy to write a misleading changelog. |
| 3 | Medium | scripts/regenerate_results.py:87 | The log is overwritten by every run, also by `--only` runs. Today outputs/thesis/regenerate_log.txt holds only "rq1_core 28s" and "capacity 1s" from 2026-10-11T17:20:33; the timings of the last full run are lost. |
| 4 | Low | scripts/regenerate_results.py:73, 77 | `--only` names are not checked; a typo runs nothing and still writes a log. |
| 5 | Low | scripts/regenerate_results.py:81 | All report logging is silenced, so a step that "succeeds" with warnings (e.g. root-cause drift recorded instead of failing, THESIS_STATUS.md line 264) leaves no trace in the log. |
| 6 | Low | scripts/regenerate_results.py:54-56 | If the baseline folder is missing, an entry with an empty table is still appended. |

Could not verify:
- Total run time of a full regeneration (log overwritten; NOT FOUND).

### scripts/freeze_results.py

**Header.** 220 lines. Last modified 2026-10-11. Purpose: F2 - final freeze: rerun every thesis report in dependency
order and snapshot them to outputs/thesis/results_final/ with a MANIFEST.md (docstring, lines 2-28).

**Where it fits.** Last step before the thesis is written up; run by hand "after the gold labels are done"
(docstring line 26; README.md line 43). It runs 16 subprocesses: scripts/regenerate_results.py, 14 `orion_ew` modules
with `python -m`, and experiments/d10_d11_study.py. No BigQuery. At the time of reading, outputs/thesis/ has no
results_final/ folder (directory listing), so the freeze has not been run yet.

**Reads / writes.**

| Kind | Path | Lines |
|---|---|---|
| Reads | artifacts/model.joblib, artifacts/tuned_params.json (hashes) | 131-132, 192-193 |
| Reads | artifacts/frozen/2026-09-13/model.joblib (hash) | 194-195 |
| Reads | artifacts/telemetry.parquet, incidents.parquet, training_set.parquet, devices.parquet (cut-offs) | 113-115, 121 |
| Reads | artifacts/log_events.parquet (mtime), raw log files from `orion_ew.logs.sources`, artifacts/s1_inputs.json | 88-107 |
| Deletes + writes | outputs/thesis/results_pre_final/ (copy of results/ before step 1) | 154-156 |
| Writes | outputs/thesis/freeze_logs/<step>.log | 158-170 |
| Writes | artifacts/s1_inputs.json (after a successful s1_logs) | 174-175 |
| Deletes + writes | outputs/thesis/results_final/ (copy of results/ + 4 extra files + logs/ + MANIFEST.md) | 182-203 |
| Writes (via steps) | outputs/thesis/results/*, outputs/RESULTS_CHANGELOG.md, other step outputs | 54-73 |

**CLI flags and constants.**

| Item | Default / value | Line | Meaning |
|---|---|---|---|
| `--dry-run` | off | 209 | Print the plan only |
| `--force` | off | 210 | Allow replacing an existing results_final/ |
| `MIN_FREE_GB` | 5 | 51 | Abort if less disk is free (checked once, at start) |
| `STEPS` | 16 entries | 54-73 | Ordered subprocess commands |
| `EXTRA_FILES` | model_card.md, FROZEN_MODEL.md, RESULTS_CHANGELOG.md, monitoring/report.md | 74-75 | Copied next to results |
| Child env | `PYTHONUNBUFFERED=1`, `HF_HUB_OFFLINE=1`, `ORION_IGNORE_TUNED` removed | 160-161 | So steps use the tuned settings |
| Hard-coded weeks | selection W35, W36; locked W37; prospective W38-W41 | 119-120 | Written into the manifest |
| Hard-coded frozen model | artifacts/frozen/2026-09-13/model.joblib | 194-195 | Hash in manifest |

**Functions.**

`sha256(path, chunk=1 << 20)` (lines 78-83). Hex SHA-256 of a file, streamed. Same logic as
scripts/freeze_model.py:sha256 (duplicated). Callers: `plan`, `snapshot`.

`log_inputs()` (lines 86-92). Fingerprint {path: [size, mtime]} of every raw log file `orion_ew.logs` reads (system
events and event details). Callers: `s1_needed`, `run`.

`s1_needed()` (lines 95-107). Decides whether the slow S1 log-template step must run: yes if
artifacts/log_events.parquet is missing; else compare with the saved fingerprint artifacts/s1_inputs.json; if there
is no fingerprint, yes if any raw file is newer than log_events.parquet. Returns (bool, reason).

`cutoffs()` (lines 110-122). Returns a dict for the manifest: telemetry and ticket date ranges, `LABEL_END`, label
weeks, the hard-coded selection / locked / prospective weeks, device count (rows of devices.parquet), training rows
and device-health positives.

`plan()` (lines 125-144). Prints the plan: output folder (and whether it exists), free disk, model and tuned-params
hash prefixes, cut-offs, each step with RUN / SKIP, the copy step, the pre-final snapshot, and that T30 / T31 are not
included. Returns whether S1 is needed. Writes nothing.

`run(force)` (lines 147-178). Exits if results_final/ exists without `--force` or disk is below 5 GB. Prints the plan.
**Deletes** results_pre_final/ and copies results/ there (the changelog baseline). Runs each step as a subprocess in
the repo root with output to freeze_logs/<step>.log, skips S1 if not needed, saves the S1 fingerprint after a good S1
run, and **stops at the first non-zero exit code**. Then calls `snapshot`.

`snapshot(status, logs_dir)` (lines 181-204). **Deletes** results_final/ if present, copies results/ to it, copies the
extra files that exist and the logs folder, and writes MANIFEST.md with model / tuned / frozen-model hashes,
cut-offs, step status table and a table of top-level report files with their modification time ("run date") and
size.

`main()` (lines 207-216). `--dry-run` prints the plan and returns; otherwise `run(a.force)`.

Critical excerpt 1 - step order (lines 54-73):

```python
STEPS = [
    ("regenerate", [PY, "scripts/regenerate_results.py", "--changelog", "--baseline", PRE.name, "--title",
                    "Final freeze", "--reason", "Final freeze run (scripts/freeze_results.py); no setting changed."],
     "15 thesis reports (rq1_core ... model_card); headline changes -> RESULTS_CHANGELOG.md"),
    ("s1_logs", [PY, "-m", "orion_ew.logs"], "S1 log templates (only if raw logs changed)"),
    ("s2_anomaly", [PY, "-m", "orion_ew.log_anomaly"], "S2 RQ1 + F4"),
    ("s3_fusion", [PY, "-m", "orion_ew.log_fusion"], "S3 RQ2"),
    ("s3_prosp", [PY, "-m", "orion_ew.log_fusion", "--prospective"], "F5 RQ2 on W38-W41"),
    ("s4_kg", [PY, "-m", "orion_ew.kg_impact"], "S4 RQ3"),
    ("s4_examples", [PY, "-m", "orion_ew.kg_examples"], "F7 KG factors + why-chains"),
    ("s5_vectordb", [PY, "-m", "orion_ew.vectordb"], "S5 vector DB + grouping"),
    ("s5_threshold", [PY, "-m", "orion_ew.vectordb", "--threshold-curve"], "F8 grouping threshold curve"),
    ("retrieval", [PY, "-m", "orion_ew.retrieval_eval"], "T34 retrieval"),
    ("m1", [PY, "-m", "orion_ew.beyond_type"], "M1 beyond device type"),
    ("m3", [PY, "-m", "orion_ew.linkability"], "M3 linkability"),
    ("m5", [PY, "-m", "orion_ew.frozen_eval"], "M5 frozen model on W38-W41 (+ F3)"),
    ("f6_fleet", [PY, "-m", "orion_ew.fleet_new_weeks"], "F6 fleet numbers on W38-W41"),
    ("m8", [PY, "-m", "orion_ew.error_analysis"], "M8 error analysis"),
    ("d10_d11", [PY, "experiments/d10_d11_study.py"], "D10 / D11 before-after"),
]
```

Critical excerpt 2 - guards, baseline snapshot and stop-on-failure (lines 148-156, 169-177):

```python
    if FINAL.exists() and not force:
        sys.exit(f"{FINAL} exists; use --force to replace it")
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < MIN_FREE_GB:
        sys.exit(f"only {free:.1f} GB free; need {MIN_FREE_GB} GB")
    need_s1 = plan()
    if PRE.exists():
        shutil.rmtree(PRE)
    shutil.copytree(RESULTS, PRE)
...
        with open(logs_dir / f"{name}.log", "w") as out:
            rc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT).returncode
        status[name] = {"status": "ok" if rc == 0 else f"FAILED (exit {rc})", "seconds": round(time.time() - t0),
                        "finished": f"{datetime.now():%Y-%m-%d %H:%M:%S}"}
        print(f"    {status[name]['status']} in {status[name]['seconds']}s", flush=True)
        if name == "s1_logs" and rc == 0:
            S1_STAMP.write_text(json.dumps(log_inputs()))
        if rc != 0:
            sys.exit(f"stopped: {name} failed, see {logs_dir / (name + '.log')}")
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | scripts/freeze_results.py:170, 176 with scripts/regenerate_results.py:80-90 | Step 1 always exits 0 (regenerate catches every report error). A failed report leaves its *old* file in results/, the freeze carries on, the manifest marks "regenerate ok", and the stale file is copied to results_final/. The docstring promise "the run stops at the first failure" (line 4) does not hold for the 15 core reports. Only the per-file mtime in MANIFEST.md would show it. |
| 2 | Medium | scripts/freeze_results.py:154-156 | results_pre_final/ is deleted and re-copied on every run, without `--force`. If an earlier freeze run failed after step 1 had rewritten results/, a rerun snapshots the half-updated results/ as the "before" baseline, so the changelog compares new against new. |
| 3 | Medium | scripts/freeze_results.py:158-159, 188 | freeze_logs/ is never cleared. A skipped step (s1_logs) keeps an old log from an earlier run, and that old log is copied into results_final/logs/ next to fresh ones. The docstring (line 4) says logs go to results_final/logs/; they are written to outputs/thesis/freeze_logs/ first. |
| 4 | Low | scripts/freeze_results.py:26, 143 | Usage says to run "after the gold labels are done", but T30 / T31 (gold-label reports) are not in `STEPS`; the plan only prints that they are not included. |
| 5 | Low | scripts/freeze_results.py:119-120, 194-195 | Week roles and the frozen-model folder are hard-coded strings, duplicated from orion_ew/frozen_eval.py line 29 and the thesis text; not read from config. |
| 6 | Low | scripts/freeze_results.py:78-83 | `sha256` duplicates scripts/freeze_model.py:sha256 (lines 24-29). |
| 7 | Low | scripts/freeze_results.py:150-152 | Disk space is checked once at start; long steps (S1, vector DB) can still fill the disk. |
| 8 | Low | scripts/freeze_results.py:121 | The manifest key `devices_with_telemetry` is the row count of devices.parquet; whether every row has telemetry was not checked. |

Could not verify:
- Run time of a freeze (never run; results_final/ absent; NOT FOUND).
- Whether each `python -m orion_ew.<module>` exits non-zero on internal errors (modules not read here).

### scripts/run_audits.py

**Header.** 325 lines. Last modified 2026-10-10. Purpose: validity audits T08-T11 from THESIS_GAPS.md, each written to
outputs/thesis/checks/*.md (docstring, lines 2-10).

**Where it fits.** Run by hand. Not called by scripts/freeze_results.py or scripts/regenerate_results.py (neither
lists it). It uses `orion_ew.model` (`target_frame`, `time_split`, `load`), `orion_ew.labels` (`text_dataset`),
`orion_ew.estimators` (`build_text`) and sklearn / scipy. T10 makes a BigQuery **dry run** of
scripts/fleet_count.sql (free; needs credentials).

**Reads / writes.**

| Audit | Reads | Writes |
|---|---|---|
| T08 | artifacts/training_set.parquet | outputs/thesis/checks/weekday_check.md |
| T09 | training_set.parquet, artifacts/model.joblib, artifacts/model_card.json | outputs/thesis/checks/calibration_fit.md |
| T10 | training_set.parquet, devices.parquet, incidents.parquet, telemetry.parquet (date), scripts/fleet_count.sql | outputs/thesis/checks/sampling.md |
| T11 | incidents.parquet, artifacts/text_model.joblib, outputs/tuning/3_text_results.json | outputs/thesis/checks/text_split.md |

The four files on disk say "Generated 2026-10-09 12:11" (T08, T09, T11) and "2026-10-09 13:29" (T10)
(line 3 of each file).

**CLI and constants.**

| Item | Value | Line |
|---|---|---|
| `--only` | one of t08, t09, t10, t11; default all | 316 |
| `OUT` | outputs/thesis/checks | 33 |
| `B` | 2000 bootstrap resamples | 34 |
| `DAYS` | Mon..Sun | 35 |
| Seeds | `C.RANDOM_STATE` (bootstrap, GroupShuffleSplit, permutation) | 38, 245, 253, 258 |
| Text hold-out | `test_size=0.2` | 245, 253 |
| Tier names checked | "Critical", "High", "Elevated" | 136 |
| Hard-coded text | control population 27 Jul - 13 Sep, SNOW W35-W37, 10,000 controls | 196-204 |

**Functions.**

`auc_ci(y, s, seed=C.RANDOM_STATE)` (lines 38-44). ROC-AUC plus a stratified bootstrap 95% CI (positives and
negatives resampled separately, `B` times). Returns (auc, lo, hi). Callers: `t08`, `t11`.

`md_table(rows, cols)` (lines 47-49). Builds a markdown table from row dicts and (header, formatter) pairs.

`write(name, title, body)` (lines 52-56). Creates `OUT`, writes `# title`, a "Generated <time>" line and the body to
outputs/thesis/checks/<name>, overwriting it.

`hw_frame()` (lines 59-61). Loads the training set and returns the device-health target frame and label array via
`model.target_frame(..., "hw")`.

`t08()` (lines 65-114). Weekday leak check. Computes weekday shares of positives vs controls and a chi-square test;
then fits a logistic regression on 7 weekday one-hot columns only, on two selection folds (week A -> week B and back)
and on the dev weeks -> last week (reported only), with bootstrap CIs. Verdict "leak" if a selection-fold CI is
above 0.5. Writes weekday_check.md.

`t09()` (lines 118-161). Calibration-fit audit. Counts the rows the calibrator is fitted on per week (non-feedback
rows of training weeks) and whether any test-week row is among them; for each deployed model checks that the
calibrator is monotone on a 201-point grid and reads its slope; checks tier thresholds are ordered
Critical >= High >= Elevated; reads `calibration_fit` from the model card. Verdict Pass only if all hold.

`t10()` (lines 165-234). Sampling audit. Counts controls drawn (`pool == "control_pull"`), controls later found to
have a ticket, controls used as negatives; device-health tickets up to the last telemetry day, linked ones, positives,
and devices whose first ticket was not device-health but a later one was. Dry-runs fleet_count.sql (lines 185-194).
Writes sampling.md with the fleet-count instruction.

`t11()` (lines 238-311). Text split audit. Rebuilds the text dataset; compares three grouping keys (the used template
key, a stronger key without punctuation, and the first 4 words of it) with a fresh `GroupShuffleSplit` and the tuned
text model; adds a random split for comparison; measures near-duplicate titles between train and held-out; explains
0.987 vs 0.985 from the text model metrics and study 3 results. Writes text_split.md. Trains 4 text models.

`main()` (lines 314-321). Runs the chosen audit or all four in order.

Critical excerpt 1 - weekday-only leak test (lines 75-84):

```python
    x = np.eye(7)[dow]
    folds = [(f"{a} -> {b} (selection)", wk == a, wk == b) for a, b in ((dev_weeks[0], dev_weeks[1]),
                                                                          (dev_weeks[1], dev_weeks[0]))]
    folds.append((f"{' + '.join(dev_weeks)} -> {test_week} (reported only)", wk != test_week, wk == test_week))
    rows = []
    for name, tr, te in folds:
        s = LogisticRegression(max_iter=1000).fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
        auc, lo, hi = auc_ci(y[te], s)
        rows.append({"split": name, "auc": auc, "lo": lo, "hi": hi, "leak": lo > 0.5})
    leak = any(r["leak"] for r in rows[:2])
```

Critical excerpt 2 - T10 dry run only, never a real query (lines 185-194):

```python
    dry = "not run"
    try:
        from google.cloud import bigquery
        from orion_config import QUERY_PROJECT
        sql = (C.ROOT / "scripts" / "fleet_count.sql").read_text()
        job = bigquery.Client(project=QUERY_PROJECT).query(
            sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
        dry = f"{job.total_bytes_processed / 1e9:.1f} GB would be scanned (dry run, nothing scanned)"
    except Exception as exc:  # no credentials / network: the query is still documented
        dry = f"dry run not possible here ({type(exc).__name__})"
```

Recorded output: sampling.md line 39 "Cost: 4.1 GB would be scanned (dry run, nothing scanned)".

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | outputs/thesis/checks/*.md line 3; THESIS_STATUS.md line 175 | All four audits were generated 2026-10-09, before the S0 data, D10/D11 target change and retune (2026-10-10). Neither regenerate_results.py nor freeze_results.py runs them, so the final freeze would ship pre-S0 audit verdicts. |
| 2 | Medium | scripts/run_audits.py:231-233 | The sentence "Current value: `FLEET_NO_TICKET_DEVICES = ...` → reports stay on the sample scale" is printed whatever the value. sampling.md line 41 reads "= 364303 → reports stay on the sample scale", which contradicts the fleet-scale numbers that value enables. |
| 3 | Medium | scripts/run_audits.py:170-171, 231 | Pools `"control_pull"` / `"incident_pull"` and the subtraction `orion_devices - len(inc_hosts)` reflect the pre-S0 device list (sampling.md line 41 shows 2,781). After S0 the device set changed (16,211 devices, THESIS_STATUS.md line 308); whether these pool names still exist in devices.parquet was not checked. |
| 4 | Low | scripts/run_audits.py:68-70 | `dev_weeks[0]`, `dev_weeks[1]` and `weeks[-1]` assume exactly 2 selection weeks + 1 test week in the training set; more weeks would silently pick the wrong pair. |
| 5 | Low | scripts/run_audits.py:196-204 | Population, window, W35-W37 and "10,000 devices" are hard-coded prose, not read from data or config. |
| 6 | Low | scripts/run_audits.py:6, 299 | "0.987 vs 0.985" is hard-coded in the docstring and a heading; the table below it prints the current numbers, which may differ. |
| 7 | Low | scripts/run_audits.py:14 | `import re` is unused. |
| 8 | Low | scripts/run_audits.py:193 | Broad `except Exception` hides why the dry run failed (only the exception class name is written). |

Could not verify:
- That `bundle["tiers"]` still has the keys "Critical", "High", "Elevated" (config.py line 118 defines these three in `TIER_PRECISION`; the bundle was not opened).
- Current audit results on S0 data (not rerun; running it is outside this read-only task).

### scripts/build_review_pack.py

**Header.** 166 lines. Last modified 2026-10-11. Purpose: build one masked markdown file for an external reviewer,
outputs/review_pack/REVIEW_PACK.md, and a leftover-identifier check (docstring, lines 2-9).

**Where it fits.** Run by hand before results leave the team. It reads finished reports, so it runs after
scripts/regenerate_results.py / scripts/freeze_results.py. It uses `orion_ew.anonymise.key` (salted SHA-256, salt in
`.secrets/anon_salt`, created on first use; orion_ew/anonymise.py lines 13-26) and imports the BigQuery names from
orion_config.py (line 23) only to mask them. No BigQuery calls.

**Reads / writes.**

| Kind | Path | Lines |
|---|---|---|
| Reads | artifacts/devices.parquet (host, serial_number, model), artifacts/incidents.parquet (host, u_serial_number), artifacts/device_versions.parquet (factor) | 48-60 |
| Reads | 16 reports in outputs/thesis/results/ (`SECTIONS`) | 27-44, 142-148 |
| Reads | THESIS_STATUS.md section "## 4. Findings to state as limitations in the thesis" | 116-118 |
| Reads / creates | `.secrets/anon_salt` (via `A.key`) | 91 |
| Writes (overwrite) | outputs/review_pack/REVIEW_PACK.md, outputs/review_pack/REVIEW_PACK_CHECK.md | 152, 161 |

**Constants.** `SECTIONS` (lines 27-44): 16 (title, report file) pairs, from rq1_core.md to fleet_new_weeks.md.
`TOKEN` (line 65): words of 5+ characters. `EMAIL` (line 66). `PATTERNS` (lines 67-80): ordered regex masks.
Host filter: length >= 5 and contains a digit (lines 52-53). Serial filter: length >= 6, a digit, more than 2
distinct characters (lines 54-55). No CLI flags.

**Masking rules** (applied in this order by `mask`, lines 83-95):

| # | What | Rule | Replacement | Line |
|---|---|---|---|---|
| 1 | Ticket numbers | prefix INC, PRB, RITM, CHG, TASK or SCTASK + 5 or more digits | salted key `tkt_<12 hex>` | 68 |
| 2 | E-mail addresses | `EMAIL` regex (skips `app@1.2.3` versions) | `[email]` | 69 |
| 3 | Windows user paths | `C:\Users\...` / `D:\Users\...` | `[user path]` | 70 |
| 4 | macOS user paths | `/Users/...` | `[local path]` | 71 |
| 5 | System paths | `/tmp`, `/var`, `/private`, `/Library`, `/opt` | `[local path]` | 72 |
| 6 | BigQuery project prefix | `\b<project-prefix>-[a-z0-9-]+\b` | `[bq-project]` | 73 |
| 7 | Dataset name | last part of `SOURCE_DATASET` | `[bq-dataset]` | 74 |
| 8 | Billing project | `QUERY_PROJECT` | `[bq-project]` | 75 |
| 9 | Local user name | one hard-coded user ID | `[user]` | 76 |
| 10 | Repo-relative file paths | `dir/.../name.ext` for 13 extensions | file name only | 78-79 |
| 11 | Hostnames | any `TOKEN` in the known host set | salted key `dev_<12 hex>` | 90-91 |
| 12 | Serials | any `TOKEN` in the known serial set | `[serial]` | 92-93 |

Known hosts and serials come from devices.parquet + incidents.parquet, minus tokens of hardware model names and
driver / app names (so "Latitude 7440" stays readable) (lines 56-62).

**Functions.**

`identifiers()` (lines 47-62). Builds the host set and serial set (lower-case) from devices and incidents with the
filters above, then removes product-name tokens taken from device models and device_versions.parquet `factor`.
Returns (hosts, serials).

`mask(text, hosts, serials)` (lines 83-95). Applies `PATTERNS` in order, then replaces every `TOKEN` that is a known
host (salted key) or serial (`[serial]`). Inner `tok(m)` (lines 87-94) does the per-word lookup.

`leftovers(text, hosts, serials)` (lines 98-108). Scans the masked text for known hosts, serials, ticket numbers,
e-mails, BigQuery names (project prefix or dataset prefix), absolute paths and the local user name. Returns lists
per type.

`demote(md, by=2)` (lines 111-112). Pushes markdown headings down by `by` levels (max H6).

`limitations()` (lines 115-119). Cuts the limitations section out of THESIS_STATUS.md and returns all rows that
start with `| L<n> |` under a fixed table header.

`main()` (lines 122-162). Builds the pack: an intro (protocol, adoption rule, CIs, population), contents, each report
in `SECTIONS` (own H1 removed, headings demoted; missing files listed, not fatal), and the limitations. Masks the
whole text, writes REVIEW_PACK.md, runs `leftovers`, writes REVIEW_PACK_CHECK.md (counts + hashed examples, missing
reports) and prints it.

Critical excerpt - masking rules (lines 65-80; the project prefix and user ID are replaced by placeholders here):

```python
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{4,}")
EMAIL = re.compile(r"[\w.+-]+@[A-Za-z][\w-]*(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")   # not app@1.2.3 version strings
PATTERNS = [
    (re.compile(r"\b(?:INC|PRB|RITM|CHG|TASK|SCTASK)\d{5,}\b", re.I), lambda m: A.key(m.group(0), "tkt")),
    (EMAIL, lambda m: "[email]"),
    (re.compile(r"(?i)\b(?:C|D):\\Users\\[^\\\s`|]+"), lambda m: "[user path]"),
    (re.compile(r"/Users/[^\s`|)]+"), lambda m: "[local path]"),
    (re.compile(r"/(?:tmp|var|private|Library|opt)/[^\s`|)]+"), lambda m: "[local path]"),
    (re.compile(r"\b<project-prefix>-[a-z0-9-]+\b"), lambda m: "[bq-project]"),
    (re.compile(re.escape(SOURCE_DATASET.split(".")[-1])), lambda m: "[bq-dataset]"),
    (re.compile(re.escape(QUERY_PROJECT)), lambda m: "[bq-project]"),
    (re.compile(r"\b<user>\b", re.I), lambda m: "[user]"),
    # repo-relative file paths -> file name only
    (re.compile(r"\b(?:[\w.-]+/)+([\w.-]+\.(?:md|csv|json|parquet|py|joblib|npy|jsonl|gz|txt|pkl|sql))\b"),
     lambda m: m.group(1)),
]
```

Recorded check (outputs/review_pack/REVIEW_PACK_CHECK.md lines 3-15, 2026-10-11 16:52): 104,858 characters scanned
against 54,924 known hostnames and 86,892 serials; 0 leftovers in all 7 types; "Missing reports: none."

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | scripts/build_review_pack.py:47-62, 98-108 | The leftover check uses the same host / serial sets as the masking, so it can only confirm masking of *known* identifiers. Hostnames without a digit, shorter than 5 characters, or not in devices/incidents (e.g. quoted from log text) are neither masked nor flagged. "0 leftovers" is weaker than it looks. |
| 2 | Medium | scripts/build_review_pack.py:5, 76 | The docstring promises masking of "user names"; only one hard-coded local user ID is masked. Other people's names (callers, engineers) in any quoted ticket text would pass. Whether the 16 reports quote ticket text with names was not checked. |
| 3 | Medium | scripts/build_review_pack.py:73, 76, 105, 107 | The script itself hard-codes the local user ID and BigQuery project / dataset prefixes (masked in this report). The file is copied by scripts/export_clean_repo.py (scripts/ is copied). |
| 4 | Medium | scripts/build_review_pack.py:27-44, 139-140, 150 | Contents and heading say "Limitations L1-L30", but `limitations()` copies every `| L<n> |` row; THESIS_STATUS.md now has rows up to L34 (lines 136-139). `SECTIONS` also lacks the newer reports cited there (b1_anomaly_fusion.md, outcomes.md, grouping_duplicates.md). The pack is out of step with the status file. |
| 5 | Low | scripts/build_review_pack.py:117 | `limitations()` splits on an exact heading text; renaming the heading in THESIS_STATUS.md raises `IndexError`. |
| 6 | Low | scripts/build_review_pack.py:59 | Needs artifacts/device_versions.parquet; crashes on an install that has not run the S4 steps. |
| 7 | Low | scripts/build_review_pack.py:61-62 | A real hostname that equals a product-name token would be left unmasked by design. |

Could not verify:
- Whether any included report quotes free ticket text that contains personal names (reports not read in full here).

### scripts/sample_for_labelling.py

**Header.** 186 lines. Last modified 2026-10-10. Purpose: THESIS_GAPS T29 - draw the gold-label sample of 400
tickets (plus a 100-ticket second-labeller subset) and write the labelling guide (docstring, lines 2-14).

**Where it fits.** Run once by hand before human labelling. THESIS_STATUS.md line 44: T29 "Done (agent part)"; the
human labelling of the 400 / 100 and the guide examples is still open, and T30 / T31 (lines 45-46) need those labels.
It uses `orion_ew.labels` (class rules, `ticket_text`, `text_hardware_proba`, `HW_RES`, `_ISSUE_RE`) and
`orion_ew.anonymise.key`. No BigQuery.

**Reads / writes.**

| Kind | Path | Lines | On disk (stat) |
|---|---|---|---|
| Reads | artifacts/incidents.parquet, artifacts/devices.parquet (host), artifacts/text_model.joblib (via `L.text_hardware_proba`) | 96-111 | - |
| Writes (overwrite) | outputs/labelling/gold_sample_400.csv (labeller A, keyword labels hidden, blank gold columns) | 138 | 2026-10-09 14:43 |
| Writes (overwrite) | outputs/labelling/gold_sample_100_second.csv (labeller B) | 139 | 2026-10-09 14:43 |
| Writes (overwrite) | outputs/labelling/gold_key.csv (hidden keyword labels, stratum, link, text score) | 140 | 2026-10-09 14:43 |
| Writes (overwrite) | docs/labelling_guide.md | 182 | 2026-10-09 14:43 |

outputs/ is git-ignored except outputs/tuning/ and outputs/RESULTS_CHANGELOG.md (.gitignore lines 28-30), so the
sheets are not committed by default.

**Constants** (lines 28-32): `N_AMBIGUOUS = 120`, `N_HW_TYPE = 36`, `N_OTHER_TYPE = 20`, `N_SECOND = 100`,
`MAX_CHARS = 2000` (text cut per field), `HW_PROBA = 0.5` (text-model threshold for "ambiguous"). `ISSUE_DEFS`
(lines 34-48, 10 issue classes) and `ROOT_CAUSE_DEFS` (lines 50-63, 12 root-cause classes) hold the guide's
definitions. Seed: `C.RANDOM_STATE`, plus `+1` and `+2` for the second sample (lines 95, 128, 130-131). No CLI flags.

**Functions.**

`check_classes()` (lines 67-71). Asserts that the guide's class lists equal the classes in `labels.ISSUE_RULES` /
`labels.RESOLUTION_RULES` (plus the fixed extras). Stops the run if labels.py changed. Caller: `main`.

`mask(text, inc_row)` (lines 74-81). For the labelling text: replaces anything with `@` by `<email>`, phone-like digit
runs (10+ characters) by `<number>`, and the ticket's own host and serial (if 4+ characters) by `<device>`; cuts to
2,000 characters. Names are not masked.

`draw(pool, n, rng)` (lines 84-90). Takes up to `n` rows from a pool, about half from tickets linked to a monitored
device and the rest from unlinked ones, topping up from linked if the unlinked part is short. Seeded sampling.

`main()` (lines 93-144). Checks classes; loads non-empty, de-duplicated tickets; flags `linked` (host in
devices.parquet). Marks "ambiguous" tickets: keyword issue type is not device-health, but either device-health
keywords appear in the text or the resolution is a hardware fix, and (text-model P(hardware) >= 0.5 or hardware
resolution). Draws 120 ambiguous, then 36 per device-health type and 20 per other type from the rest; shuffles;
adds a salted ticket key. Builds the labeller sheet (masked title, description, close notes + blank gold columns), a
proportional 100-ticket second sample in a different order, and the hidden key file. Writes the three CSVs and the
guide; prints counts.

`write_guide(n)` (lines 147-182). Writes docs/labelling_guide.md: how to label, tie-breaks, the issue-type table
(device-health classes first) and the root-cause table, each with two blank example columns, and a privacy note.

Critical excerpt - "ambiguous" stratum and per-stratum draw (lines 101-117):

```python
    text = L.ticket_text(inc)
    hw_words = np.zeros(len(inc), bool)
    for name, regs in L._ISSUE_RE:
        if name in C.HW_ISSUE_TYPES:
            hw_words |= np.array([any(r.search(t) for r in regs) for t in text])
    not_hw = ~inc["issue_type"].isin(C.HW_ISSUE_TYPES).to_numpy()
    cand = not_hw & (hw_words | inc["resolution"].isin(L.HW_RES).to_numpy())
    proba = np.full(len(inc), np.nan)
    proba[cand] = L.text_hardware_proba(inc[cand])
    inc["text_hw_proba"] = proba
    inc["ambiguous"] = cand & ((proba >= HW_PROBA) | inc["resolution"].isin(L.HW_RES).to_numpy())

    parts = [draw(inc[inc["ambiguous"]], N_AMBIGUOUS, rng).assign(stratum="ambiguous")]
    rest = inc[~inc["ambiguous"]]
    for t in ISSUE_DEFS:
        n = N_HW_TYPE if t in C.HW_ISSUE_TYPES else N_OTHER_TYPE
        parts.append(draw(rest[rest["issue_type"] == t], n, rng).assign(stratum=t))
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | scripts/sample_for_labelling.py:138-140, 182 | No overwrite guard. The sheets are the files humans fill in (THESIS_STATUS.md line 44: labelling still open). A re-run overwrites them and docs/labelling_guide.md (with any filled-in examples). The sample was drawn 2026-10-09 14:43, before the S0 / SNOW W38-W41 ingest, so a re-run on today's incidents.parquet would draw a *different* 400 and a new gold_key.csv; labels already entered would no longer match the key. |
| 2 | Medium | scripts/sample_for_labelling.py:74-81 | Masking covers e-mails, phone-like numbers and the ticket's own host / serial only. Personal names and other hostnames in the text remain (stated in the docstring line 4 and THESIS_STATUS.md line 44). The CSVs rely on .gitignore (`outputs/*`) and on not being shared; the pre-commit hook does not block outputs/ (see its section). |
| 3 | Low | scripts/sample_for_labelling.py:103 | Uses the private `L._ISSUE_RE`; a rename in labels.py breaks the script (the class check would not catch it). |
| 4 | Low | scripts/sample_for_labelling.py:84-90 | If a stratum has fewer tickets than asked, it silently returns fewer; the total can fall below 400 with only the printed counts to show it. |
| 5 | Low | scripts/sample_for_labelling.py:127-129 | `groupby(...).apply(...)` on the grouped frame triggers a pandas deprecation path in newer pandas; behaviour may change on upgrade. |

Could not verify:
- Whether any gold columns in outputs/labelling/gold_sample_400.csv are already filled (file content not inspected).

### scripts/misrouted_review.py

**Header.** 112 lines. Last modified 2026-10-10. Purpose: THESIS_GAPS T32 - export a blind 50-ticket review sheet for
the "possibly misrouted" triage flag, and score it after review (docstring, lines 2-13).

**Where it fits.** Run by hand: `export` once, a human fills the sheet, then `score`. THESIS_STATUS.md line 47: T32
"Done (agent part)"; the deployed flag "fires on only 1 of 63,283 open tickets", the sample adds "28 telemetry
near-misses and 21 text-only tickets in 3 score bands"; human review still open. outputs/thesis/results/misrouted.md
does not exist yet (file search), so `score` has not been run. Uses the triage queue (artifacts/triage.parquet, built
by `orion_ew.triage`, flag rule at orion_ew/triage.py line 100), `anonymise.key`, `evaluation.wilson_ci` and
`evaluation._md`. No BigQuery.

**Reads / writes.**

| Mode | Reads | Writes |
|---|---|---|
| `export` (default) | artifacts/triage.parquet, artifacts/incidents.parquet (number, description) | outputs/labelling/misrouted_review_50.csv (sheet), outputs/labelling/misrouted_review_key.csv (hidden key) - both overwritten (lines 67-68) |
| `score` | the two CSVs | outputs/thesis/results/misrouted.md (line 106) |

On disk: misrouted_review_50.csv modified 2026-10-09 14:45 (stat).

**Constants** (lines 28-33): `N_TOTAL = 50`, `TEXT_MIN = 0.6`, `BANDS = [(0.6, 0.8), (0.8, 0.9), (0.9, 1.01)]`,
`ANSWERS = {"yes", "no", "unsure"}`. Text cut 2,000 characters (line 58). Seed `C.RANDOM_STATE` (lines 54, 56).
CLI: first positional argument `export` or `score`; default `export` (line 112).

**Functions.**

`strata(q)` (lines 36-41). Returns three boolean masks over the triage queue: `flagged` (the deployed flag),
`near_miss` (non-hardware category, text >= 0.6, has telemetry, not flagged), `text_only` (non-hardware category,
text >= 0.6, no telemetry).

`export()` (lines 44-72). Loads the queue and ticket descriptions. Takes **all** flagged and near-miss tickets, then
fills the rest of the 50 with text-only tickets spread evenly over the 3 score bands (seeded sample per band, with
the band pool size kept). Shuffles, adds salted ticket keys, and writes a blind sheet (category, subcategory,
assignment group, masked title and description, blank answer columns) and a key file (stratum, scores, flag, band,
pool size). Masking: anything with `@` -> `<email>`, phone-like numbers -> `<number>`.

`score()` (lines 75-108). Joins sheet and key; exits if any answer is not yes / no / unsure. For the deployed flag, the
near-miss group and each text-only band it reports reviewed count, unsure count, "yes" count, precision (excluding
unsure) with a Wilson 95% CI, and the open-ticket pool size. Computes a band-weighted precision estimate for a
text-only flag over all open software-category tickets with text >= 0.6. Writes misrouted.md.

Main block (lines 111-112). Dispatches on `sys.argv[1]`, default `export`.

Critical excerpt - fill to 50 across score bands (lines 49-57):

```python
    parts = [q[s["flagged"]].assign(stratum="flagged"), q[s["near_miss"]].assign(stratum="near_miss")]
    left = N_TOTAL - sum(len(p) for p in parts)
    per = [left // len(BANDS) + (i < left % len(BANDS)) for i in range(len(BANDS))]
    for (lo, hi), n in zip(BANDS, per):
        pool = q[s["text_only"] & q["text_hw"].between(lo, hi, inclusive="left")]
        parts.append(pool.sample(min(n, len(pool)), random_state=C.RANDOM_STATE).assign(
            stratum="text_only", band=f"{lo:.1f}-{min(hi, 1):.1f}", pool_size=len(pool)))
    pick = pd.concat(parts).sample(frac=1, random_state=C.RANDOM_STATE).reset_index(drop=True)
    pick["ticket_key"] = [A.key(n, "tkt") for n in pick["number"]]
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | scripts/misrouted_review.py:112, 67-68 | Running the script with no argument means `export`, which overwrites the review sheet and key without a guard. The triage queue changes on every pipeline run, so the new sheet would hold different tickets; a half-done human review would be lost or mismatched. |
| 2 | Medium | scripts/misrouted_review.py:50-55 | If flagged + near-miss tickets exceed 50, `left` is negative, `per` has negative counts and `pool.sample(...)` raises `ValueError`; and the sheet would be larger than its "_50" name. On the recorded run near-misses were 28 (THESIS_STATUS.md line 47); with more telemetry after S0 this can grow. |
| 3 | Medium | scripts/misrouted_review.py:58 vs scripts/sample_for_labelling.py:74-81 | Masking here does not hide the ticket's own host or serial, unlike the T29 `mask()`. Same idea, two weaker/stronger copies. |
| 4 | Low | scripts/misrouted_review.py:31 vs orion_ew/triage.py:100 | `TEXT_MIN = 0.6` repeats the triage threshold (and the docstring repeats the 0.5 telemetry threshold); a change in triage.py would not follow here. |
| 5 | Low | scripts/misrouted_review.py:112 | Any other argument gives a bare `KeyError` traceback instead of a usage message. |
| 6 | Low | scripts/misrouted_review.py:100 | Uses the private `EV._md`. |

### scripts/make_demo_data.py

**Header.** 255 lines. Last modified 2026-10-11. Purpose: B7 - write a synthetic dataset in the raw Orion +
ServiceNow JSONL format so the full pipeline and dashboard run without company data (docstring, lines 2-15).

**Where it fits.** First step of the README quick start (README.md lines 21-24):
`python3 scripts/make_demo_data.py`, then `ORION_HOME=demo HF_HUB_OFFLINE=1 python3 run_pipeline.py --refresh`, then the
dashboard / API with `ORION_HOME=demo`. No BigQuery, no network.

**ORION_HOME rules** (orion_ew/config.py lines 11-18): `HOME = Path(os.environ.get("ORION_HOME") or ROOT).resolve()`;
`DATA`, `MONTHLY`, `ARTIFACTS`, `OUTPUTS` move under `HOME`; code, docs and the anonymisation salt stay in the repo
root (config.py line 13). The demo layout is chosen so the normal ingest finds it: with no `option_a/*.done` markers,
`ingest.telemetry_files` falls back to `MONTHLY/orion_week_*/<table>.jsonl` (pool "incident_pull") and
`MONTHLY/controls/<table>.jsonl` (pool "control_pull") (orion_ew/ingest.py lines 139-142), and SNOW files are found by
`snow_incidents_week_*.jsonl` (ingest.py line 221).

**Reads / writes.**

| Kind | Path | Lines |
|---|---|---|
| **Deletes** | `<out>/data/monthly_pull/` (whole folder, if it exists) | 237-239 |
| Reads + copies | artifacts/tuned_params.json (repo root) -> `<out>/artifacts/tuned_params.json` | 242-244 |
| Writes | `<out>/data/monthly_pull/orion_week_demo/<table>.jsonl` (ticket PCs), `<out>/data/monthly_pull/controls/<table>.jsonl` (controls + VMs), 4 tables each | 183-192 |
| Writes | `<out>/data/monthly_pull/snow_incidents_week_<ww>.jsonl` | 224-228 |
| Creates | `<out>/artifacts/` | 241 |

`<out>` defaults to demo/ (git-ignored, .gitignore line 11).

**CLI and constants.**

| Item | Value | Line | Meaning |
|---|---|---|---|
| `--out` | repo-root/demo | 234 | Demo home folder |
| `SEED` | 7 | 26 | One `default_rng` for everything (line 245) |
| `DAYS` | 60 days from 2026-07-20 | 27 | Telemetry window (comment: labels end 13 Sep) |
| `TICKET_START` | 2026-08-12 | 28 | First ticket date |
| `N_TICKET_PCS, N_CONTROLS, N_VM, N_TICKETS` | 150, 140, 10, 2000 | 29 | Fleet and ticket counts |
| `DRIFT` | 0.3 | 30 | Strength of the pre-ticket metric drift |
| `MODELS` | 6 hardware models with a risk weight (0.6-1.6) | 31-33 | Device-type effect |
| `OSES`, `GROUPS`, `OTHER_CI` | 2 OS, 6 "Demo - ..." groups, 4 non-PC CI classes | 34-36, 78 | Categorical values |
| `HEALTH`, `OTHER` | 5 device-health and 4 other ticket kinds (titles, descriptions, close notes, group, category, drift) | 38-77 | Ticket text templates |
| Hard-coded rates | missing day 8% (144); drift lead 0-12 days (149); 33% of tickets on PCs (113); 45% of PC tickets device-health (117); 30% titles get a "store" number (203); 50% chance of a parent link for other tickets (209) | - | Generation rules |

**Functions.**

`bucket(v)` (lines 81-91). Turns a count into an Orion-style range string: "0", "1-4", "5-19", "20-99", "100-199".

`make_devices(rng)` (lines 94-103). 300 hosts `demo0000`..; random model (uniform), risk = model weight x
lognormal noise, OS (70% Windows 11), last 10 are VMs, random `SN` serials; pool "ticket" for the first 150,
"control" for the rest (VMs included).

`make_tickets(rng, dev)` (lines 106-124). 2,000 tickets sorted by open time. The first third go to ticket PCs, chosen
with probability proportional to risk; 45% of those are device-health (random kind), the rest are "other" kinds;
the remaining two thirds have no host. Open time uniform between `TICKET_START` and the last day.

`drift_plan(t)` (lines 127-132). Maps host -> list of (ticket day, kind) for device-health tickets.

`telemetry(rng, dev, plan, out)` (lines 135-193). For each device and day (8% days dropped) computes disk, uptime,
CPU, memory, queue, performance score, events and crashes, adding a drift in the metrics that match the ticket kind
during the 12 days before each device-health ticket. Writes values in the raw Orion formats (e.g. "C: 64%", "16 GB",
range buckets, `<host>.demo.local`). Splits the rows into orion_week_demo/ (ticket pool) and controls/ (control pool).
Returns the number of device-days.

`snow(rng, dev, t, out)` (lines 196-229). Builds a ServiceNow row per ticket: synthetic number ("INC" + 8 digits
counting up from 90,000,000, line 207), open / resolved / closed times (tickets fixed after the last day stay open),
state, priority, category, title (sometimes with a store number), description, close notes, group, CI class,
serial, `cmdb_ci`, optional parent incident. Writes one JSONL per ISO week number.

`main()` (lines 232-251). Parses `--out`; **deletes** `<out>/data/monthly_pull` if present; creates folders; copies
the production tuned settings; seeds the generator; runs the four generators; prints a summary.

Critical excerpt - output folder, delete and tuned-settings copy (lines 236-249):

```python
    home = Path(args.out)
    out = home / "data" / "monthly_pull"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (home / "artifacts").mkdir(parents=True, exist_ok=True)
    tuned = ROOT / "artifacts" / "tuned_params.json"
    if tuned.exists():   # same settings as production (window, model, calibration, KG)
        shutil.copy(tuned, home / "artifacts" / "tuned_params.json")
    rng = np.random.default_rng(SEED)
    dev = make_devices(rng)
    t = make_tickets(rng, dev)
    n_days = telemetry(rng, dev, drift_plan(t), out)
    inc = snow(rng, dev, t, out)
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | scripts/make_demo_data.py:237-239 | `shutil.rmtree(<out>/data/monthly_pull)` runs without any check. `--out .` (or a home that points at the repo root) would delete the real data/monthly_pull/, i.e. the S0 Orion pull that cost "~6,067 GB billed ... ~$37.9" (THESIS_STATUS.md line 308) plus the SNOW weeks. A guard (refuse unless the folder is under demo/ or holds a demo marker) is missing. |
| 2 | Medium | scripts/make_demo_data.py:242-244 | A fresh clone has no artifacts/tuned_params.json; the demo then silently runs with untuned defaults while a dev machine runs with production settings. The two demos differ without a message. |
| 3 | Low | scripts/make_demo_data.py:123 | Comment "each PC files its first device-health ticket at most once per 10 days" has no code behind it; tickets are drawn independently. |
| 4 | Low | scripts/make_demo_data.py:207 | Synthetic ticket numbers have the same "INC + 8 digits" shape as real ones, so identifier scanners (build_review_pack, pre-commit) cannot tell them apart. |
| 5 | Low | README.md:22; run_pipeline.py:48 | The demo still needs the sentence-transformer model in the local Hugging Face cache (`HF_HUB_OFFLINE=1`); on a clean machine without it the vectordb step fails, so "runs without company data" also needs that download first. |
| 6 | Low | orion_ew/config.py:14 | `ORION_HOME=demo` is resolved against the current folder, so the README commands only work from the repo root. |
| 7 | Low | run_pipeline.py:61-67 | On the demo the `card` step builds capacity but then skips the model card (thesis reports missing) and prints a message; expected, but not mentioned in the README quick start. |

Could not verify:
- That a full demo run currently succeeds end to end (running the pipeline is outside this read-only task).

### scripts/make_rating_sheet.py

**Header.** 63 lines. Last modified 2026-10-11. Purpose: "Engineer rating sheet (SHOULD item)": today's High and
Elevated alerts with empty columns an engineer fills in to say whether each alert was useful (docstring, lines 2-8).

**Where it fits.** Run by hand after a daily pipeline run. Devices are shown only as salted keys (`anonymise.key`);
the read-only API can look a device up by the same key (orion_ew/api.py lines 42, 131). No BigQuery.

**Reads / writes.**

| Kind | Path | Lines |
|---|---|---|
| Reads | artifacts/alerts.parquet (under ORION_HOME if set) | 39 |
| Writes (overwrite) | outputs/labelling/engineer_rating_sheet.csv | 50 |
| Writes (overwrite) | outputs/labelling/engineer_rating_guide.md | 58 |

On disk: engineer_rating_sheet.csv modified 2026-10-11 18:42 (stat).

**Constants.** `OUT = C.OUTPUTS / "labelling"` (line 20, follows ORION_HOME). `RATE` (lines 21-26): six blank rating
columns (useful, real_problem, problem_kind, action_taken, minutes_spent, comment) with their allowed answers.
Top readings per alert: `n=3` (line 29). Tiers kept: "High", "Elevated" (line 40). No CLI flags.

**Functions.**

`top_reasons(drivers, n=3)` (lines 29-35). Parses the alert's `drivers` JSON and returns the first 3 as
"label value unit (normal low-high)". Returns "" on invalid JSON.

`main()` (lines 38-59). Loads alerts, keeps High and Elevated sorted by rank, and builds the sheet: salted device key,
tier, rank, risk, scoring date, likely issue, top readings, hardware model, plus the six blank rating columns.
Writes the CSV and a short guide (alert count and date, tier sizes, how to fill each column, a no-personal-data
rule, 14-day rating window).

Critical excerpt - the sheet (lines 39-49):

```python
    a = pd.read_parquet(C.ALERTS)
    a = a[a["tier"].isin(["High", "Elevated"])].sort_values("rank")
    sheet = pd.DataFrame({"device_key": [A.key(h) for h in a["host"]], "tier": a["tier"].to_numpy(),
                          "rank": a["rank"].to_numpy(), "risk": a["risk"].round(3).to_numpy(),
                          "scored_on": a["scored_at"].dt.date.astype(str).to_numpy(),
                          "likely_issue": a["likely_issue"].to_numpy(),
                          "why (top readings)": [top_reasons(d) for d in a["drivers"]],
                          "model": a["model"].to_numpy()})
    for c in RATE:
        sheet[c] = ""
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | scripts/make_rating_sheet.py:50, 58 | Each run overwrites the sheet the engineers fill in; ratings typed into an earlier sheet are lost on the next run. There is no date in the file name and no guard. |
| 2 | Medium | scripts/make_rating_sheet.py:56-57 | The guide says results "feed the field-precision number on the Feedback page and the thesis". A search of orion_ew/ and dashboard/ for `engineer_rating` / `rating_sheet` finds no code that reads the sheet back. |
| 3 | Low | scripts/make_rating_sheet.py:52 | "High = top 10, Elevated = next 40" is hard-coded text, not computed from the alerts; it goes stale if the tier budgets change. `iat[0]` also raises if there are no High / Elevated alerts. |
| 4 | Low | scripts/make_rating_sheet.py:59 | `relative_to(C.ROOT)` raises `ValueError` when `ORION_HOME` is outside the repo (after the files are already written). |
| 5 | Low | scripts/make_rating_sheet.py:30-33 | Only `ValueError` is caught; a driver entry without `normal_low` / `normal_high` raises `KeyError`. |

Could not verify:
- Number of rows in the current sheet and the tier sizes of today's alerts (file content not inspected).

### scripts/export_clean_repo.py

**Header.** 76 lines. Last modified 2026-10-11. Purpose: B7 - copy code, docs and run guide to a new folder that can be
shared, then scan the copy for secrets / personal data (docstring, lines 2-10). Nothing in the repo is deleted or
moved.

**Where it fits.** Run by hand before sharing the code. Standalone (only `argparse`, `re`, `shutil`). No BigQuery.

**Reads / writes.**

| Kind | Path | Lines |
|---|---|---|
| Reads + copies | orion_ew/, dashboard/, scripts/, docs/ (minus skipped dirs), README.md, requirements.txt, run_pipeline.py, run_tuning.py, .gitignore, THESIS_STATUS.md, THESIS_BUILD_GAPS.md | 18-19, 29-39 |
| Writes | `<dest>/...` copies (with `copy2`) | 52-56 |
| Writes | `<dest>/EXPORT_CHECK.md` | 64-70 |

Default `<dest>` is a sibling folder `orion_clean_export` next to the repo (line 44).

**Constants and flags.**

| Item | Value | Line |
|---|---|---|
| `--dest` | `<repo parent>/orion_clean_export` | 44 |
| `INCLUDE` | 11 items listed above | 18-19 |
| `SKIP_DIRS` | `__pycache__`, `old`, `.secrets`, `data`, `artifacts`, `outputs`, `demo`, `logs`, `.venv` (any path part) | 20 |
| `SKIP_EXT` | .parquet .jsonl .joblib .pkl .npy .csv .gz .log .pyc .sqlite | 21 |
| `MAX_BYTES` | 2,000,000 | 22 |
| `PATTERNS` | private key header; quoted `api_key/secret/token/password = '...'` of 12+ chars; GCP service-account JSON; e-mail (not `@example.`) | 23-26 |

**Functions.**

`files()` (lines 29-39). Generator over the files to copy: top-level files in `INCLUDE` as-is; for folders, every file
whose parent path has no `SKIP_DIRS` part, whose suffix is not in `SKIP_EXT`, and which is at most 2 MB.

`main()` (lines 42-72). Resolves `--dest`; refuses a destination inside the repo or a non-empty one (guards). Copies
each file, then reads it as UTF-8 text (binary files are skipped) and records every `PATTERNS` match with its line.
Writes EXPORT_CHECK.md (file count, size, what was not copied, each finding "check by hand") and prints a summary.

Critical excerpt - guards and scan (lines 46-63):

```python
    dest = Path(args.dest).resolve()
    if dest == ROOT or ROOT in dest.parents:
        raise SystemExit("choose a destination outside the repository")
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} is not empty; choose a new folder (nothing is overwritten or deleted)")
    copied, hits = [], []
    for f in files():
        out = dest / f.relative_to(ROOT)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out)
        copied.append(f.relative_to(ROOT))
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name, rx in PATTERNS.items():
            for m in rx.finditer(text):
                hits.append((str(f.relative_to(ROOT)), name, text.count("\n", 0, m.start()) + 1))
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | High | scripts/export_clean_repo.py:23-26 vs docstring lines 6-7 | The docstring says the scan covers the "salt file" and "hostnames of the form seen in the data"; `PATTERNS` has neither, and no rule for BigQuery project / dataset names, absolute paths or user IDs. A grep finds such identifiers in files this script copies: scripts/fleet_count.sql line 7 (project + dataset), scripts/build_review_pack.py lines 76, 105, 107 (user ID, dataset prefix), docs/AGENT_HANDOFF_REPORT.md lines 4, 179, 750 (absolute path with user ID, project + dataset), docs/PROJECT_REPORT.md line 63 and docs/STATUS_FOR_HANDOFF.md line 63 (project + dataset). EXPORT_CHECK.md would not list them. |
| 2 | Medium | scripts/export_clean_repo.py:18-19 | `orion_config.py`, pipeline/ and experiments/ are not copied, but copied scripts import them: scripts/pull_option_a.py line 41, scripts/build_review_pack.py line 23, scripts/run_audits.py line 188 (`orion_config`), scripts/pull_snow_weeks.py line 20 (pipeline/), scripts/freeze_results.py step `d10_d11` (experiments/). Those scripts fail in the export. |
| 3 | Low | scripts/export_clean_repo.py:57-60 | Files that are not UTF-8 text (images, PDFs) are copied but never scanned. |
| 4 | Low | scripts/export_clean_repo.py:4 vs 18-19 | The docstring list omits THESIS_STATUS.md and THESIS_BUILD_GAPS.md, which are copied; THESIS_GAPS.md, cited by several scripts, is not copied. |
| 5 | Low | scripts/export_clean_repo.py:20 | `SKIP_DIRS` matches any folder *name* at any depth (e.g. a future `orion_ew/data/` package would be dropped silently). |

Could not verify:
- The output of a real export (not run; it would write outside the repository).

### scripts/hooks/pre-commit

**Header.** 72 lines, a Python 3 script (shebang `#!/usr/bin/env python3`, line 1). Last modified 2026-10-10.
Purpose: block commits that contain secrets, private data paths or raw device identifiers (THESIS_GAPS T01, rule 6)
(docstring, lines 2-6).

**Where it fits.** Git runs it on every `git commit`. It is active in this clone: `git config core.hooksPath` returns
`scripts/hooks`, and the file is executable (`-rwxr-xr-x`). It is tracked by git (`git ls-files`). It calls `git diff
--cached` and `git show :<path>`; it reads artifacts/devices.parquet if present. No BigQuery.

**Reads / writes.** Reads the list of staged files and their staged content; reads artifacts/devices.parquet (host,
serial_number) relative to the current folder (line 32). Writes nothing; prints problems to stderr and exits 1 to
block the commit.

**Rules** (constants lines 11-21):

| Check | Rule | Line |
|---|---|---|
| Blocked folders | path starts with `.secrets/`, `data/`, `logs/`, `artifacts/` | 11, 46 |
| Blocked file types | ends with `.parquet`, `.joblib`, `.pkl`, `.jsonl` | 12, 46 |
| Secret values | `Authorization: Basic/Bearer/Token ...`; `Bearer` + 12+ chars; `pass`/`password`/`passwd` assigned a value; private key header; `api_key`/`secret`/`token` assigned a quoted 12+ char value | 13-18 |
| Incident numbers | "INC" + 7 or more digits, except "INC" + seven zeros | 19 |
| Hostnames / serials | any 7+ char `[a-z0-9]` token of the lower-cased line that is in the set of known hosts / serials (7+ chars, with a digit) from devices.parquet | 20, 28-38, 59 |
| Allow-list | a line containing `pragma: allowlist secret` skips **all** checks on that line | 21, 53-54 |
| Binary files | skipped if the staged blob contains a NUL byte | 50-51 |

**Functions.**

`git(*args)` (lines 24-25). Runs `git <args>` and returns stdout bytes; raises on a non-zero exit.

`known_identifiers()` (lines 28-38). Loads hosts and serials from artifacts/devices.parquet with pandas and keeps
lower-case values of 7+ characters that contain a digit. On **any** exception (no file, no pandas) it returns an
empty set, which turns the hostname check off.

`main()` (lines 41-68). Gets staged added / copied / modified files (`--diff-filter=ACM`). For each: blocks by path or
suffix; else reads the staged blob, skips binaries, and checks each line for secrets, incident numbers and known
identifiers (unless allow-listed). Prints up to 50 problems as `path:line: reason` (values are never printed) and
returns 1, else 0.

Main block (lines 71-72): `sys.exit(main())`.

Critical excerpt - the checks (lines 41-60):

```python
def main():
    staged = [p for p in git("diff", "--cached", "--name-only", "--diff-filter=ACM").decode().splitlines() if p]
    ids = known_identifiers()
    problems = []
    for path in staged:
        if path.startswith(BLOCKED_DIRS) or path.endswith(BLOCKED_SUFFIXES):
            problems.append(f"{path}: private path / data file")
            continue
        blob = git("show", f":{path}")
        if b"\0" in blob:
            continue
        for n, line in enumerate(blob.decode("utf-8", "ignore").splitlines(), 1):
            if ALLOW in line:
                continue
            if SECRET.search(line):
                problems.append(f"{path}:{n}: looks like a secret value")
            if INCIDENT.search(line):
                problems.append(f"{path}:{n}: raw incident number")
            if ids and set(TOKEN.findall(line.lower())) & ids:
                problems.append(f"{path}:{n}: raw hostname or serial number")
```

**Review notes.**

| # | Severity | Where (file:line) | Note |
|---|---|---|---|
| 1 | Medium | scripts/hooks/pre-commit:28-34 | The hostname / serial check fails open: if artifacts/devices.parquet is missing (fresh clone) or the `python3` on PATH at commit time has no pandas (e.g. the venv is not active), `except Exception` returns an empty set and the check is skipped with no message. |
| 2 | Medium | scripts/hooks/pre-commit:11-12, 19 | No rule for BigQuery project / dataset names, absolute paths, user IDs, e-mails, or PRB/RITM/CHG numbers; `outputs/`, `demo/` and `.csv` / `.npy` / `.gz` files are not blocked (only .gitignore protects outputs/, and `git add -f` bypasses it). These identifiers already sit in untracked files that would pass this hook when added: scripts/fleet_count.sql line 7, scripts/build_review_pack.py lines 76, 105, 107, docs/AGENT_HANDOFF_REPORT.md lines 4, 179, 750. orion_config.py (tracked) holds the project and dataset names. |
| 3 | Medium | scripts/hooks/pre-commit:20, 59 | Tokens are `[a-z0-9]{7,}` only, so a known host containing `-`, `_` or `.` is split and never matches; hosts shorter than 7 characters are never checked; ticket hosts that are not in devices.parquet are not in the set. |
| 4 | Low | scripts/hooks/pre-commit:42 | `--diff-filter=ACM` skips renamed files (R); a file renamed and edited in the same commit is not scanned. |
| 5 | Low | scripts/hooks/pre-commit:21, 53-54 | The allow-list pragma is meant for test secrets but disables the incident and hostname checks on that line too. |
| 6 | Low | scripts/hooks/pre-commit:16 | The password rule also fires on code like `password = os.environ[...]` (any non-quote value), a likely false positive. |
| 7 | Low | scripts/hooks/pre-commit:50-51 | Binary files (images, PDFs) are never scanned. |

Could not verify:
- Which `python3` git uses when committing from the VS Code UI vs the activated venv (environment-dependent).


