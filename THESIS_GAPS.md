# Orion Early Warning: gaps to close before thesis submission

This file is a work plan for a coding agent working in the `orion/` repository.
It lists everything the project still needs to stand up as an M.Tech thesis:
evidence for every number, a check for every leak, a reason for every model
choice, and one command that regenerates every result.

Read `docs/PROJECT_EXPLAINED.md` first. It describes the data, the 8-step
pipeline, the 8 tuning studies and every artifact referred to below.

---

## How to use this file with the agent

Give the agent one task at a time, in order, one pull request per task. Paste:

> Read `THESIS_GAPS.md` and `docs/PROJECT_EXPLAINED.md`. Do task **T0X** only.
> Follow the ground rules. Before writing code, read the files the task names
> and tell me which functions and columns you will use. If a field the task
> needs does not exist, stop and list what is missing instead of guessing.

Tasks marked **[human]** cannot be done by the agent. The agent can prepare
for them (sampling scripts, SQL, templates), and a person does the rest.

---

## Ground rules (apply to every task)

1. **W37 (7–13 Sep 2026) is locked.** It is never used to choose anything:
   features, settings, thresholds, calibration or adoption decisions. Choices
   use W35 (24–30 Aug) and W36 (31 Aug–6 Sep) only, training on one week and
   testing on the other, both ways. W37 is scored once, for reporting.
2. **Adoption rule for extra complexity.** A new feature set, model or
   component replaces the current one only if it gains at least +0.02 on the
   study's primary metric **and** wins on every selection week. Otherwise
   report it and keep the simpler option.
3. **Every reported number gets a 95% confidence interval** (stratified
   bootstrap, 2,000 resamples, or Wilson for proportions) **and a baseline**.
4. **Every leak rule and data rule gets a pytest test.**
5. **One seed.** All randomness reads `config.RANDOM_SEED`.
6. **Never commit** `data/`, `.secrets/`, `logs/`, raw device identifiers, or
   any artifact that contains hostnames, serials or incident numbers.
7. **No silent changes to headline results.** If a change moves a number that
   is already reported (AUC 0.712, P@25 20/25, top-1 66%, and so on), record
   the old value, the new value and the reason in `outputs/RESULTS_CHANGELOG.md`.
8. `python run_pipeline.py` and `python run_tuning.py` must still work after
   every task.
9. Do not invent data fields. If something is missing, stop and ask.

---

## Definition of done: what "ironclad" means here

- `python run_thesis.py` regenerates every number, table and figure in the
  thesis from saved artifacts into `outputs/thesis/`, with identical results
  on a second run.
- `outputs/thesis/RESULTS.json` is the single source of truth for every
  number quoted in the thesis.
- Every metric has a 95% CI and is shown next to at least one baseline.
- Every model choice comes from a recorded tuning study that includes a
  significance test and lists any statistically tied options.
- Every leak rule has a passing test, and CI runs the tests on synthetic data.
- Labels are validated against a hand-labelled gold set, with kappa reported.
- A prospective backtest shows how the system performs when run as deployed.
- Precision and alert volume are reported for the sample and for the fleet.
- The model card states intended use, out-of-scope use, metrics with CIs,
  subgroup results and limits.
- A synthetic demo runs end to end without company data.
- Every thesis export is anonymised.

---

## Task overview

| ID | Task | Priority | Depends on |
|---|---|---|---|
| T01 | Git repository and secret hygiene | Critical | — |
| T02 | Pinned environment | High | T01 |
| T03 | Seeds and run metadata | High | T01 |
| T04 | Raw-data manifest | High | T01 |
| T05 | Test suite and CI | Critical | T01 |
| T06 | Synthetic data and demo mode | High | T05 |
| T07 | Leak and data-rule tests | Critical | T05 |
| T08 | Weekday leak check and fix | Critical | T12 |
| T09 | Calibration-fit audit | Critical | T05 |
| T10 | Control-sampling audit and fleet count | Critical | — |
| T11 | Text-split audit | High | — |
| T12 | Evaluation module | Critical | T05 |
| T13 | Prediction exports | Critical | T12 |
| T14 | Baselines | Critical | T13 |
| T15 | Core RQ1 results report | Critical | T13, T14 |
| T16 | Significance and ties in tuning studies | High | T12 |
| T17 | Fleet-scale reporting | Critical | T10, T15 |
| T18 | Capacity curve | High | T17 |
| T19 | Week-pair stability table | High | T12 |
| T20 | Prospective backtest | Critical | T13 |
| T21 | Lead time with CIs | High | T12 |
| T22 | Ablation study | High | T12 |
| T23 | Permutation importance | High | T13 |
| T24 | SHAP drivers and explanation agreement | Medium | T13 |
| T25 | LightGBM in the predictor study | Medium | T16 |
| T26 | Learning curve | Medium | T13 |
| T27 | Onset features | High | T22 |
| T28 | Issue-type head for alerts | High | T13 |
| T29 | Gold-label sampling and guide | Critical | — |
| T30 | Label-quality report | Critical | T29 [human labels] |
| T31 | Text, triage and fusion on gold labels | Critical | T30 |
| T32 | Misrouted-flag check | Medium | T29 |
| T33 | Root-cause significance | High | T12 |
| T34 | Similar-incident retrieval evaluation | High | T12 |
| T35 | Knowledge-graph evaluation | High | T13 |
| T36 | Drift and monitoring | High | T12 |
| T37 | Scheduled daily run | Medium | T06 |
| T38 | Feedback-loop simulation | Medium | T30 |
| T39 | Complete model card | High | T15, T17 |
| T40 | Dashboard updates | Medium | T15, T36 |
| T41 | Anonymisation utility | Critical | — |
| T42 | Figure generation | High | T15–T36 |
| T43 | Table generation | High | T15–T36 |
| T44 | `run_thesis.py` single entry point | Critical | T42, T43 |
| T45 | Data report | High | T04 |
| T46 | Decision record export | High | T44 |
| T47 | README and reproducibility guide | High | T06, T44 |
| T48 | Data-acquisition prep for more weeks | High | — |

---

## Phase 0: Foundation

### T01 Git repository and secret hygiene

- **Why:** there is no version control. An examiner will ask for the code and its history.
- **Build:** `git init`; a `.gitignore` covering `data/`, `.secrets/`, `logs/`,
  `artifacts/*.parquet`, `artifacts/*.joblib`, `artifacts/*.pkl`,
  `artifacts/feedback.jsonl` and `__pycache__/`; a pre-commit hook that blocks
  files containing `Authorization`, `password`, `Bearer ` or `.secrets`.
  Leave `tickets-subgraph/` out of the repository, or document why it is in.
- **Done when:** `git ls-files` lists no data, secret or artifact files; the
  hook rejects a test file containing `password=`.

### T02 Pinned environment

- **Build:** `requirements.txt` with exact versions of what the code imports;
  record the Python version in the README.
- **Done when:** a fresh virtual environment built from it runs `pytest` and
  the synthetic demo (T06).

### T03 Seeds and run metadata

- **Build:** `config.RANDOM_SEED`, used by every estimator, sampler and
  bootstrap. Each pipeline run writes `artifacts/run_metadata.json` with the
  git commit, the config snapshot, the data-manifest hash (T04), the start and
  end time, and the package versions.
- **Done when:** two runs on the same data give byte-identical
  `model_card.json` metrics.

### T04 Raw-data manifest

- **Build:** `scripts/make_manifest.py` records each file under
  `data/monthly_pull/`: path, size, row count, SHA-256, and the date range it
  covers. Output: `artifacts/data_manifest.json`.
- **Done when:** the pipeline logs which manifest hash it ran on.

### T05 Test suite and CI

- **Build:** a `tests/` folder with pytest. Add `tests/test_thesis_eval.py`
  (provided). Add a CI workflow, GitHub Actions or the internal equivalent,
  that runs `pytest` on the synthetic data from T06.
- **Done when:** CI is green on the main branch.

### T06 Synthetic data and demo mode

- **Why:** examiners cannot see company data, but they should be able to run the system.
- **Build:** `scripts/make_synthetic.py` writes small raw files in the same
  formats as the SNOW `.jsonl` pulls and the Orion tables: about 300 devices,
  60 days, 2,000 tickets, with planted signal (for example, rising disk use
  before disk tickets). Add `run_pipeline.py --data-root <dir>` so the
  pipeline can run on it.
- **Done when:** `python run_pipeline.py --data-root data_synthetic/` finishes
  in under 2 minutes and writes every artifact, and the dashboard opens on it.

---

## Phase 1: Leak and validity checks

### T07 Leak and data-rule tests

Write one test per rule in `tests/test_leaks.py`:

1. Value parsing: `"1-4"` → 2.5, `"C: 34%"` → 34, `"Less than 1 day"` → 0.5,
   `"[no results]"` and `"TSE-Error"` → missing.
2. No duplicate (device, day) rows after ingest.
3. For every training row, the latest telemetry day used is ≤ reference date − 3.
4. No prediction feature comes from the 13 extra tables (`telemetry_extra`).
5. No ticket after the last telemetry day reaches the training set.
6. Root-cause model inputs never include close-note text. Close notes are used
   only to make labels.
7. Calibrated probability is monotone in the raw score, and tier cut-offs are ordered.
8. Junk serials (`"0"`, `"Default string"`) and shared serials never create a link.
9. The pipeline runs end to end on synthetic data (T06).

- **Done when:** all tests pass. If test 6 fails, stop and report it: the
  root-cause numbers would have to be recomputed.

### T08 Weekday leak check and fix

- **Why:** positives use ticket dates, which cluster on weekdays, while
  controls use random dates. Features such as `first`, `last`, `slope` and
  `cusum` can then encode the weekday.
- **Build:** use `weekday_leak_check()` from the evaluation module (T12) on
  the training set's reference dates. Report the weekday share for positives
  vs controls and the AUC (with CI) of a weekday-only model. Add a config
  option `CONTROL_DATE_MODE = "uniform" | "match_weekday"`. `match_weekday`
  draws control reference dates from the positives' weekday distribution,
  within the same date range.
- **Done when:** `outputs/thesis/checks/weekday_check.md` exists. If the
  weekday-only CI excludes 0.5, rerun study 2 and the W37 evaluation with
  `match_weekday`, report both, and log the change (ground rule 7).

### T09 Calibration-fit audit

- **Build:** find exactly which predictions Platt scaling is fitted on, and
  enforce out-of-fold predictions from the training data only. Add an
  assertion and a test that W37 rows never reach the calibrator.
- **Done when:** the model card says what calibration was fitted on.

### T10 Control-sampling audit and fleet count

- **Build:** document in `outputs/thesis/checks/sampling.md` how the 10,000
  controls were drawn: from which device population, and what "no ticket"
  means (which window, which ticket types). Write `scripts/fleet_count.sql`
  to count distinct Orion devices, and devices with no ticket in the SNOW
  window, reading as few columns as possible. Add `config.FLEET_NO_TICKET_DEVICES = None`.
- **[human]** Run the SQL with `bq query --dry_run` first to check the bytes,
  then run it for real and put the number in config.
- **Done when:** `NEG_FRACTION = 10_000 / FLEET_NO_TICKET_DEVICES` is
  available to the reports. Also confirm whether every device with a
  device-health ticket was included. If not, record the positive sampling fraction too.

### T11 Text-split audit

- **Build:** document how the "unseen wording" split for the text model was
  made: the grouping key, group sizes, and how leakage between near-duplicate
  templates was prevented. Explain why the AUC is 0.987 in one place and
  0.985 in study 3.
- **Done when:** both points are documented in `outputs/thesis/checks/text_split.md`.

---

## Phase 2: Evaluation module and core results

### T12 Evaluation module

- **Build:** copy the provided `thesis_eval.py` to `orion_ew/evaluation.py`
  and keep its tests. It provides `auc_with_ci`, `pr_auc_with_ci`,
  `bootstrap_ci`, `wilson_ci`, `precision_at_k`, `fleet_adjusted_precision`,
  `prior_shift_adjust`, `precision_at_capacity`, `tier_report`,
  `calibration_report`, `lead_time_table`, `compare_scores`, `delong_test`,
  `paired_bootstrap`, `recall_by_group`, `weekday_leak_check`,
  `agreement_report`, `per_class_report`, `topk_accuracy`,
  `frequency_baseline_topk`, `mcnemar_test`, `retrieval_metrics`, `psi` and `psi_table`.
- **Done when:** `pytest` passes and the module is importable from the pipeline.

### T13 Prediction exports

- **Build:** after training, write `artifacts/eval/w37_predictions.parquet`
  with columns `device_key` (hashed, see T41), `y`, `score` (raw), `prob`
  (calibrated), `ref_date`, `issue_type` (positives only), `hardware_model`,
  `os` and every baseline score from T14 as `base_*`. Write the out-of-fold
  predictions for W35 and W36 in the same format as
  `artifacts/eval/oof_predictions.parquet`.
- **Done when:** `python orion_ew/evaluation.py report --pred artifacts/eval/w37_predictions.parquet`
  produces a report.

### T14 Baselines

- **Build:** `orion_ew/baselines.py`, scoring W37 with:
  - random;
  - single rules on the last window values: disk used %, performance score
    (in its risky direction) and app-crash count;
  - Logistic Regression on the same 135 features (standardised, class-weighted);
  - the hardware-model base rate, computed on the training weeks only.
- **Done when:** the baseline scores are in the T13 export.

### T15 Core RQ1 results report

- **Build:** `outputs/thesis/results/rq1_core.md` plus CSVs containing:
  - ROC-AUC and PR-AUC with bootstrap and DeLong CIs;
  - P@10/25/50/100/200 with Wilson CIs, recall@k and lift@k;
  - calibration: Brier score, log loss, ECE and the reliability table, before and after Platt;
  - tiers: devices, precision with CI, recall, alerts per day, and whether each tier keeps its promise;
  - model vs every baseline and runner-up, with DeLong p-values;
  - recall and AUC by issue type;
  - subgroups by hardware model and OS (only groups with at least 30 positives).
- **Done when:** every number in the "Results" section of the model card
  comes from this report.

### T16 Significance and ties in tuning studies

- **Build:** for each of the 8 studies in `orion_ew/tuning/`, add the top 5
  options with CIs and a paired test against the winner (DeLong for AUC,
  paired bootstrap for other metrics). Define a tie as an option whose
  difference from the winner has a CI containing 0. List the tied set and the
  tie-break that chose the winner. Update `0_TUNING_SUMMARY.txt`.
- **Done when:** each study summary has a "Statistically tied with the winner" line.

### T17 Fleet-scale reporting

- **Build:** when `FLEET_NO_TICKET_DEVICES` is set, add to the reports:
  fleet-adjusted precision at thresholds and at k ≥ 100, fleet PR-AUC, fleet
  alerts per day per tier, and prior-shift-corrected probabilities. Add a
  "sample / fleet" toggle on the Model Performance dashboard page.
- **Done when:** every precision figure in the thesis appears in both a sample
  and a fleet version, clearly labelled.

### T18 Capacity curve

- **Build:** precision, recall and true alerts per day at 5, 10, 20, 50 and
  100 alerts per day, on the sample and fleet scales (`precision_at_capacity`).
- **Done when:** `outputs/thesis/results/capacity.csv` exists and the figure is generated (T42).

### T19 Week-pair stability table

- **Build:** ROC-AUC and PR-AUC with CIs for W35→W36, W36→W35 and W35+W36→W37.
- **Done when:** `outputs/thesis/results/stability.csv` exists.

---

## Phase 3: Deployment-style evaluation

### T20 Prospective backtest

- **Why:** the current test is case-control. The product scores every device
  each day and waits to see who files a ticket. This task tests it the way it runs.
- **Build:** `orion_ew/backtest.py`:
  - **Backtest A:** train on examples with reference dates on or before 6 Sep;
    score every device with at least 7 days of data, using the 21 days ending
    6 Sep; label = a device-health ticket filed 7–13 Sep.
  - **Backtest B:** train on examples with reference dates on or before 30 Aug;
    score as of 30 Aug; label = a ticket filed 31 Aug–13 Sep.
  - In both, positives **and** controls in training must have reference dates
    on or before the as-of date.
  - Report devices that already had a device-health ticket in the 14 days
    before the as-of date as a separate group ("known problems").
  - Report PR-AUC, ROC-AUC, P@k, recall, and alerts per day per tier, on the
    sample and fleet scales.
  - Make it rolling, so that new weeks (T48) add backtests automatically.
- **Done when:** `outputs/thesis/results/backtest.md` exists with both backtests.

### T21 Lead time with CIs

- **Build:** extend the existing lead-time sweep (1–14 days) to report
  ROC-AUC and PR-AUC with CIs (`lead_time_table`).
- **Done when:** the lead-time CSV includes CI columns and the figure has CI bands.

---

## Phase 4: Model analysis and improvements

### T22 Ablation study

- **Build:** retrain under the selection protocol with:
  - levels only (mean, min, max, first, last);
  - trends only (std, change, slope, CUSUM);
  - no CUSUM;
  - each of the 15 metrics dropped in turn;
  - each metric family dropped (performance, disk, events, crashes).

  Report cross-week and W37 results with CIs.
- **Done when:** `outputs/thesis/results/ablation.csv` exists.

### T23 Permutation importance

- **Build:** permutation importance on W37 and on the cross-week folds, with
  30 repeats and CIs. Replace impurity importance in the model card and the dashboard.
- **Done when:** the top 15 features with CIs are saved.

### T24 SHAP drivers and explanation agreement

- **Build:** per-device SHAP values (TreeExplainer) for alerted devices. For
  each, compare the top 3 SHAP features with the top 3 "distance from normal"
  drivers the dashboard shows now. Report the overlap. Optionally show SHAP
  drivers on Device 360.
- **Done when:** the agreement table is saved. If the overlap is low, say so
  in the report. Do not hide it.

### T25 LightGBM in the predictor study

- **Build:** add LightGBM (and XGBoost if available) to `estimators.py` and
  rerun study 2 with them. Apply ground rules 1–2.
- **Done when:** the study records whether either model was adopted, and why.

### T26 Learning curve

- **Build:** train on 25%, 50%, 75% and 100% of the training data
  (stratified, 5 seeds each) and evaluate on W37. This is analysis only, not selection.
- **Done when:** `outputs/thesis/results/learning_curve.csv` exists.

### T27 Onset features

- **Why:** AUC is the same at 1 and 14 days ahead, so the model mostly ranks
  chronic state. This task tests whether it can detect problems starting.
- **Build:** for each metric, compute (mean of the last 3 window days − mean of
  the previous 18) ÷ the device's own standard deviation over the window.
  Add it behind a config flag. Run it under the selection protocol, and adopt
  it only under rule 2. Report the lead-time curve with and without it.
- **Done when:** the result is recorded either way.

### T28 Issue-type head for alerts

- **Why:** root cause for alerts equals the baseline (29% top-1). Telemetry is
  more likely to tell "disk" from "crash" than to say what fixed it.
- **Build:** a 5-class model (Extra Trees, same 135 features, trained on
  positives only) that predicts the device-health type: Disk/Storage,
  Performance/Slowness, Crash/Freeze, Boot/Power or Hardware Fault. Report
  top-1 and top-3 accuracy against the training-frequency baseline, with a
  McNemar test. Keep a config table mapping each type to an action. If the
  model beats the baseline, add `likely_issue_type` and `action` to
  `alerts.parquet`, and search the root-cause case library within the
  predicted type.
- **Done when:** the result is recorded and the decision follows rule 2.

---

## Phase 5: Labels, text, triage and fusion

### T29 Gold-label sampling and guide

- **Why:** issue-type labels come from keyword rules on the same text the text
  model reads. That inflates text AUC and biases the fusion study toward text.
- **Build:** `scripts/sample_for_labelling.py`:
  - a stratified sample of 400 tickets by keyword label, oversampling the
    ambiguous tickets from the SNOW EDA (filed as software, signs of hardware);
  - export columns `ticket_key`, `title`, `description`, `close_notes`, plus
    blank `gold_issue_type`, `gold_root_cause`, `labeller` and `notes`;
  - **the keyword label is hidden** from the export and kept in a separate file;
  - a second file holding 100 of the same tickets, for a second labeller.

  Also write `docs/labelling_guide.md`, generated from the classes in
  `labels.py`, with a definition and two placeholder examples per class for
  the human to fill in.
- **[human]** Label the 400 tickets; a second person labels the 100.
- **Done when:** the export and the guide exist.

### T30 Label-quality report

- **Build (after the human labels are in):** keyword rules vs gold labels
  (accuracy, Cohen's kappa, confusion matrix, per-class P/R/F1); kappa between
  the two labellers; disagreements listed for review.
  Output: `outputs/thesis/results/label_quality.md`.

### T31 Text, triage and fusion on gold labels

- **Build:** evaluate on the gold labels, with CIs: the text model (ROC-AUC,
  PR-AUC, per-class report); the triage ranking (P@k of "real device problem");
  and the fusion study's 16 methods, with paired tests against text only.
  Report the same numbers on keyword labels next to them, for comparison.
- **Done when:** `outputs/thesis/results/rq2.md` states clearly whether text
  only still wins on gold labels.

### T32 Misrouted-flag check

- **Build:** export 50 tickets flagged "possibly misrouted" for hand review;
  compute precision once they are reviewed.

---

## Phase 6: Root cause, retrieval and knowledge graph

### T33 Root-cause significance

- **Build:** for new tickets and for alerts, report top-1 and top-3 with
  Wilson CIs against the training-frequency baseline, with McNemar tests,
  per-cause recall, macro-F1 and confusion matrices.
- **Done when:** the report says whether alert top-3 (80% vs 78%) is
  significantly better. It probably is not; report it either way.

### T34 Similar-incident retrieval evaluation

- **Build:** for each test incident, retrieve the 3 (and 5) most similar
  incidents from the case library. Count a result as relevant if it has the
  same root cause. Report hit@k, precision@k, MRR and nDCG.
  **Retrieve only incidents dated before the query.** Never retrieve the
  query itself or later incidents, or the results leak. Compare TF-IDF with
  sentence embeddings (all-MiniLM-L6-v2) if the model can be installed.
- **Done when:** `outputs/thesis/results/retrieval.csv` exists.

### T35 Knowledge-graph evaluation

- **Build:** node and edge counts by type; the distribution of pattern
  support, confidence and lift; coverage (the share of W37 alerts with at
  least one matching pattern); a schema figure of node and edge types.
- **Done when:** `outputs/thesis/results/kg.md` exists.

---

## Phase 7: Production readiness

### T36 Drift and monitoring

- **Build:** `orion_ew/monitoring.py` producing a weekly report:
  - PSI per feature, week over week (below 0.1 stable, 0.1–0.25 moderate, above 0.25 shifted);
  - drift in the score distribution;
  - alert volume per day and tier;
  - data freshness (last telemetry day per table);
  - calibration on the latest labelled week.

  Run it on W35→W36→W37 now. Add a "Monitoring" dashboard page.
- **Done when:** `outputs/monitoring/` holds the report and the page renders.

### T37 Scheduled daily run

- **Build:** `run_daily.py`: idempotent ingest, features, scoring and alerts;
  writes a run-log JSON; exits non-zero on failure. Document a cron entry.
- **Done when:** it runs twice in a row on synthetic data without duplicating output.

### T38 Feedback-loop simulation

- **Build:** treat known outcomes (gold labels, or later weeks' tickets) as
  engineer confirmations. Run the feedback path in `feedback.py`, retrain,
  and measure the change on held-out data.
- **Done when:** the effect is reported, even if it is small.

### T39 Complete model card

- **Build:** extend `model_card.json`, and render it to markdown, in the
  model-card format (Mitchell et al., 2019):
  - intended use: proactive IT support for device-health issues;
  - out-of-scope use: **not for evaluating employees**, and not for servers,
    network gear or accounts;
  - a summary of the training data;
  - metrics with CIs on the sample and fleet scales;
  - calibration and what it was fitted on;
  - subgroup results;
  - limitations and ethical considerations;
  - version, date and git commit.

### T40 Dashboard updates

- **Build:** on Model Performance, add CIs, the PR curve, baselines, the
  sample/fleet toggle, the capacity curve and the backtest. Add the
  Monitoring page. Add `THESIS_MODE=1`, which shows hashed IDs instead of
  hostnames, serials and incident numbers, for screenshots.

---

## Phase 8: Thesis artifacts

### T41 Anonymisation utility

- **Build:** `orion_ew/anonymise.py`, a salted SHA-256 hash (salt kept in
  `.secrets/`) for hostnames, serials, incident numbers and user names. It
  also replaces internal BigQuery project and dataset names in exported text.
  Apply it to every file under `outputs/thesis/`.
- **Done when:** a test greps `outputs/thesis/` and finds no raw identifiers.

### T42 Figure generation

- **Build:** `scripts/make_figures.py` builds every figure from saved results
  (no retraining), in one style, as PNG and PDF at 300 dpi, into
  `outputs/thesis/figures/`:
  1. Data linking funnel
  2. Feature construction (15 metrics × 9 statistics)
  3. ROC and PR curves on W37 with baselines
  4. Reliability diagram before and after Platt
  5. Lead time 1–14 days with CI band, with and without onset features
  6. Precision and alert volume by tier
  7. Capacity curve, sample vs fleet
  8. Permutation importance, top 15
  9. Fusion: 16 methods, AUC with CIs (dot plot), on keyword and gold labels
  10. Root-cause and issue-type confusion matrices
  11. Knowledge-graph schema
  12. Feature drift heatmap (PSI by feature and week)
  13. Learning curve
  14. Ablation bar chart with CIs
  15. Backtest results

### T43 Table generation

- **Build:** CSV and LaTeX for each table, written to `outputs/thesis/tables/`:
  1. Dataset summary
  2. Leak and data-problem catalogue (the 12 rows from PROJECT_EXPLAINED Part 9, plus any new ones)
  3. Feature list
  4. Search space per study: families, number of configurations, primary metric, winner, tied set
  5. Main W37 results with CIs vs baselines
  6. Backtest results
  7. Ablation
  8. Label validation
  9. Root cause and issue type vs baseline
  10. Fleet-adjusted precision and alerts per day
  11. Runtime and cost
  12. Week-pair stability

### T44 `run_thesis.py` single entry point

- **Build:** runs T15–T36 analyses, then T42–T43, in order. Writes
  `outputs/thesis/RESULTS.json`, with every number keyed by name (for example
  `rq1.w37.roc_auc.value`, `rq1.w37.roc_auc.ci_low`), and a readable `RESULTS.md`.
- **Done when:** two runs give identical `RESULTS.json`.

### T45 Data report

- **Build:** `outputs/thesis/results/data_report.md`, covering:
  - the funnel: all tickets → device-health → linked by hostname → linked by
    serial → at least 7 days of telemetry → positives;
  - missingness per metric;
  - devices dropped by each rule;
  - link rate by ticket category;
  - class balance per week;
  - the telemetry and ticket date ranges.

### T46 Decision record export

- **Build:** `docs/DECISIONS.md`, generated from the tuning outputs and
  `RESULTS.json`. Each decision gets: what was chosen, the alternatives, the
  study that decided it, the evidence (numbers with CIs), and the tied options.
- **Done when:** every model or setting in `tuned_params.json` has an entry.

### T47 README and reproducibility guide

- **Build:** a README covering setup, the note on private data, the synthetic
  demo, every command and its runtime, an output map, and how to regenerate
  the thesis results.

### T48 Data-acquisition prep for more weeks

- **Why:** there is only one test week. More weeks give more test sets and rolling backtests.
- **Build:** extend `acquire.py` to pull the 4 base tables from 14 Sep
  onwards, selecting only the columns the features use. BigQuery bills by the
  columns a query reads, and a date filter on an unpartitioned view does not
  reduce the cost. Print a `--dry_run` byte estimate, and refuse to run
  without `--approved`. Add a resume option to the SNOW pull for W38–W40.
- **[human]** Get approval, run it, then rerun T15, T19 and T20 with the new weeks.

---

## Human-only tasks (the agent prepares, a person does)

| Task | Agent prepares | Person does |
|---|---|---|
| Hand labels (T29–T30) | Sample, export, guide | Labels 400 tickets; a colleague labels 100 |
| Fleet count (T10) | SQL with dry run | Runs the query and fills in config |
| More weeks (T48) | Pull script with byte estimate | Gets approval and runs it |
| Misrouted check (T32) | Export of 50 tickets | Reviews them |
| Engineer study (RQ3) | 20 anonymised alert cards and a 1–5 rating form | 3 engineers rate the explanations |
| Publication approval | Anonymised results pack | Gets written approval to publish |
| Security | — | Rotates the exposed ServiceNow service-account password |

---

## Appendix: definitions the agent should use

- **PR-AUC:** average precision. Its baseline is the positive rate, not 0.5.
- **Wilson interval:** use it for any proportion with a small denominator (P@10, P@25, tier precision).
- **Fleet-adjusted precision:** with negatives sampled at fraction f,
  precision = TP / (TP + FP / f).
- **Prior-shift correction:** fleet odds = sample odds × f (divide by the
  positive fraction if positives were also sampled).
- **ECE:** Σ over bins of (bin share × |mean predicted − observed rate|), with 10 quantile bins.
- **PSI:** Σ (actual share − expected share) × ln(actual share / expected
  share), with 10 bins taken from the expected distribution's quantiles.
- **DeLong:** compares two correlated ROC-AUCs on the same rows.
- **McNemar:** exact binomial test on the discordant pairs, for paired right/wrong outcomes.
- **Tie:** an option whose difference from the winner has a 95% CI that contains 0.
- **Adoption rule:** at least +0.02 on the primary metric **and** wins on every selection week.
