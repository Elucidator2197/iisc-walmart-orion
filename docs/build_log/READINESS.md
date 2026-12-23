# READINESS: may round 0 start? (STEP 3C)

Run on 27 Oct 2026. Nothing was trained on the real frame; no `make plan`, `make run` or round was started; no row of W40 to W43 was read. Each check is PASS or FAIL with its evidence. **Round 0 may start only if every check passes. Two checks FAIL (10b and 11): round 0 must not start yet.**

| # | Check | Result |
|---|---|---|
| 1 | Plan coverage | PASS |
| 2 | Every contest of the plan has a config, candidates and a place in the round order | PASS |
| 3 | Fit check | PASS |
| 4 | Save check | PASS (two limits, stated) |
| 5 | Rounds check | PASS |
| 6 | Known fixes of steps 3 and 3B | PASS |
| 7 | Packages | PASS |
| 8 | NAB constants | PASS |
| 9 | Plan text matches the data | PASS (text fixed) |
| 10 | Locked and live weeks untouched | PASS |
| 10b | Locked build check | **FAIL** (a missing guard fixed; eight differences written down, not removed: the user decides) |
| 10c | The two failing tests | PASS |
| 10d | d3_events label neutrality | PASS (written result: it fails, so report only) |
| 10e | Disk health (SMART) and battery data | PASS (data found and built; both fail neutrality, report only) |
| 10f | OQ-83 and OQ-84 | PASS |
| 10g | OQ-87 recorded | PASS |
| 11 | Disk budget | **FAIL** (2.4 GB short with the sequence detectors; passes without them) |
| 12 | Smoke, full suite, privacy scan, snapshot | section 12 |

## 1. Plan coverage: PASS
- `sh docs/parameters/run_all.sh` ran (settings.csv 9,083 rows, 9,057 counted; contests.csv 23 contests; fixed values, rules, PARAMETERS.md, the PLAN counts table). Totals: 23 contests, 219 candidates (A+B counts its 26 family candidates and 3 real settings), **9,057 settings, 1,019 Tier 1**.
- `docs/parameters/not_built.md` has two tables: items built since (the fix-classifier grid, the triage fusions, the Mac log detectors, A+B at dev scale, and the SMART and battery groups moved there in this step), and **four gaps the plan itself records in section 13 and does not need to run**: a second embedding model (the plan recommends not building it), log templates as graph nodes (AG6 decision 2), the Qdrant server result (no server; the in-process study is measurable now), hand-labelled windows and public benchmarks (not possible, company data only). Nothing the project needs to run is listed.
- `docs/parameters/mismatches.md`: every line of the four "difference" and "note" sections ends with `[decision 3C-Mn]`; 0 lines say `[NO DECISION]`; the 22 decisions are in `docs/DECISIONS.md` ("3C-M"); `tests/unit/test_mismatch_decisions.py` fails on a line without one.

## 2. Every contest of the plan has a config, candidates and a place in the round order: PASS
The contests of PLAN section 10 equal the 23 of `run_order` (the two lists were compared; `ticket_triage` was added to the PLAN table in this step). Rounds come from `ew.rounds.plan.contests_for`; A+B runs in R3 (dev) and R4 (full); calibration, lists, macs, ticket_triage and variants run in R4 only (their inputs exist only after R4; PLAN section 12 names all five).

| Part of the plan | Contest | Config | Candidates | Settings | Tier 1 | Rounds |
|---|---|---|---|---|---|---|
| studies | gap | configs/contests/gap.yaml | 1 | 18 | 6 | R0 |
| studies | window | configs/contests/window.yaml | 1 | 34 | 4 | R0 |
| A | metric_detectors | configs/contests/metric_detectors.yaml | 16 | 790 | 39 | R1, R2, R3, R4 |
| A | log_detectors | configs/contests/log_detectors.yaml | 11 | 555 | 26 | R1, R2, R3, R4 |
| A (restricted, not served) | seq_detectors | configs/contests/seq_detectors.yaml | 2 | 200 | 12 | R1, R2, R3, R4 |
| A | fusion | configs/contests/fusion.yaml | 11 | 588 | 35 | R1, R2, R3, R4 |
| B | predictor | configs/contests/predictor.yaml | 26 | 2410 | 130 | R1, R2, R3, R4 |
| B (add-ons) | addons | configs/contests/addons.yaml | 1 | 58 | 14 | R1, R2, R3, R4 |
| studies | learning_curve | configs/contests/learning_curve.yaml | 1 | 12 | 6 | R0 |
| A+B | a_plus_b | configs/contests/a_plus_b.yaml | 26 | 3 | 3 | R3, R4 |
| after-score | calibration | configs/contests/calibration.yaml | 9 | 41 | 11 | R4 |
| after-score | lists | configs/contests/lists.yaml | 42 | 42 | 18 | R4 |
| B (Macs) | macs | configs/contests/macs.yaml | 3 | 3 | 3 | R4 |
| B (Tier 2 models) | extras | configs/contests/extras.yaml | 1 | 21 | 0 | R1, R2, R3, R4 |
| ticket side | label_classifier | configs/contests/label_classifier.yaml | 9 | 1110 | 270 | R1, R2, R3, R4 |
| ticket side | fix_classifier | configs/contests/fix_classifier.yaml | 33 | 2363 | 39 | R1, R2, R3, R4 |
| ticket side | issue_type | configs/contests/issue_type.yaml | 2 | 4 | 4 | R1, R2, R3, R4 |
| ticket side | vectordb | configs/contests/vectordb.yaml | 2 | 56 | 14 | R1, R2, R3, R4 |
| ticket side | retrieval | configs/contests/retrieval.yaml | 3 | 49 | 3 | R1, R2, R3, R4 |
| ticket side | duplicates | configs/contests/duplicates.yaml | 3 | 495 | 324 | R1, R2, R3, R4 |
| knowledge graph | kg | configs/contests/kg.yaml | 7 | 186 | 55 | R1, R2, R3, R4 |
| ticket side | ticket_triage | configs/contests/ticket_triage.yaml | 6 | 16 | 0 | R4 |
| after-score | variants | configs/contests/variants.yaml | 3 | 3 | 3 | R4 |
| | **23 contests** | | 219 | 9057 | 1019 | |

## 3. Fit check: PASS
`docs/parameters/fit_check.csv`: 9,080 settings fitted on a tiny synthetic table: **ok 8,909, partial 152, skipped 19, FAILED 0**; every partial and skipped row has its stored reason (0 rows without one). Partial: the frame-variant studies (gap, window, learning_curve: the model fits, the frame variant is accepted), the add-on groups and extras (grouping columns checked), A+B (family fitted; the detector-score columns are built at run time). Skipped: the knowledge-graph methods that use the fix winner, and `variants` (no training). Three ids differ from settings.csv: the three real A+B part-1 settings are built at run time and the fit check fits the 26 family candidates instead (settings.csv lists those as not counted).

## 4. Save check: PASS (two limits)
`docs/build_log/scripts/save_check.py`, output `docs/build_log/READINESS_save_check.csv`. A fresh `ew smoke` run into an empty results folder (so every row is of the code now; 23 contests) was checked field by field: **0 problems**. Each row holds: the setting and the resolved library values (`params_json.setting` and `.resolved`: every sklearn, lightgbm, xgboost, torch and other library object is stored with its defaults; the candidates without a library object, such as the simple rules, the event-rate detectors, the lists and five fusion rules, store their own values); every metric of its contest (binary frame contests: ROC-AUC, PR-AUC, Brier, the threshold and its rule, the top fraction and its threshold, both confusion matrices, F1, precision and recall at the list sizes, false alarms per 1,000 PC-days, NAB where the contest has it; class contests: macro and micro F1, top-1, top-3, MRR, confusion matrix, classes); the counts (`n_train`, `n_train_cases`, `n_valid`, `n_valid_cases`); seconds and peak memory (`peak_mb`); the code, config, frame and data hashes (sha256); the package versions (`packages_json`); stage, scale, fold, seed; and a non-empty predictions file. One job per contest through the round engine (round R1, K 8, fold W39) also carries `round` and `train_weeks` in `params_json`: ok for 16 contests (gap, window, metric_detectors, log_detectors, predictor, learning_curve, extras, label_classifier, fix_classifier, issue_type, vectordb, retrieval, duplicates, kg, plus seq_detectors through the plain runner). Skipped jobs have a stored reason (macs x3, calibration cv x2, vectordb Qdrant server, variants A+B).
Limits: (a) the Mac contest has no row to check, because the 1% slice has no Mac (its three jobs are skipped with the reason); (b) fusion, a_plus_b, calibration, lists, ticket_triage, variants and addons need the results of other contests and could not run alone through the round engine in an empty folder; their `round` and `train_weeks` come from the one function that adds them to every row (`RoundRunner._base_row`, tested in `tests/unit/test_rounds_engine.py`) and are present in the 16 rows above.
Fields found missing and fixed during the check: the ticket-side providers stored the word `data_hash_reference` instead of a data hash (label, retrieval, duplicates, vectordb), and the triage rows had no threshold or confusion matrix (DECISIONS 3C-9).

## 5. Rounds check: PASS
`make round0 DRY=1` to `make round4 DRY=1` print the plan and run nothing (`docs/build_log/READINESS_round_plans.txt`; the dry-run flag was added, DECISIONS 3C-10). R1 enters **8,885 settings: every setting of the 14 R1 contests** (790 + 555 + 200 + 588 + 2,410 + 58 + 21 + 1,110 + 2,363 + 4 + 56 + 49 + 495 + 186); `tests/unit/test_rounds_plan.py` checks that the recipe passes all of them. R0 runs gap (18), window (34) and the learning curve (12). R3 leaves out calibration, lists, macs, ticket_triage and variants (R4 only); A+B is built from B's winner at run time. The exceptions of `configs/rounds.yaml` equal PLAN section 12 (ticket_triage was missing in that text and was added).
Found while reading the plans: both log YAMLs had `events_tag: smoke`, which would have made a real round read the 1% slice for the sequence detectors (DECISIONS 3C-8, fixed).

## 6. Known fixes of steps 3 and 3B: PASS
Window limit applied (`WINDOW_LIMIT.md`, `test_window_limit.py`); fusion scaling (`test_fusion_scaling.py`); sample caps the same in every contest and no A+B placeholder (`test_sample_caps.py`); add-on failures fixed (`test_addons_gap.py`, `test_cases_addons.py`); status file correct (`test_status_killed.py`; `results/_status.json` says completed); event-ID lookup built (`data/_build/event_id_lookup.csv`, 25 IDs, `test_event_lookup.py`); fix-classifier grid (2,363 settings) and triage fusions (16 settings) built. These files plus the fix and triage tests: 148 passed together.

## 7. Packages: PASS
hnswlib 0.8.0 is installed and answered a query. All 26 packages of requirements.txt import (numpy 2.1.3, pandas 2.3.0, pyarrow 20.0.0, scipy 1.15.3, scikit-learn 1.5.2, lightgbm 4.7.0, xgboost 3.4.1, torch 2.7.1, qdrant-client, sentence-transformers 3.3.1, drain3, networkx 3.4.2, pyyaml, joblib, matplotlib, streamlit, tornado, lifelines, tsfresh, pytest 9.1.1, psutil, shap, hnswlib, imbalanced-learn 0.14.2, catboost 1.2.10, pyod 3.6.7). `requirements.txt`, not_built.md and the mismatch text no longer say hnswlib is missing (OQ-51 closed).

## 8. NAB: PASS
`results/nab_constants.json`: weights "verified (otsad GetDetectorScore table)" (the label was applied on the user's instruction; this project could not re-check it), sigmoid "package form: 2 * sigmoid(-5 x) - 1, and -1.0 for x > 3", normalisation "recalled, unverified", window "this project's adaptation, not NAB's rule".

## 9. Plan text matches the data: PASS (text fixed)
PLAN 2.1 now says: event counts (`d3_system_events`) start on **23 Mar 2026 (W13)** and run to 23 Oct; `d3_events` starts 5 Feb 2026 (W06) and its Windows use is report only; raw message text exists only from 25 Jul 2026 and is **restricted** (the three pulls chosen by tickets are never used for a model; case PCs are 17.9% of the PCs with text against 8.7% of all frame PCs); and a new paragraph describes the disk-health (SMART) and battery data exactly as check 10e found it. PLAN 4.4 and 13 and the not_built rows changed from "no data" to "built from the raw pulls, report only".

## 10. Locked and live weeks untouched: PASS
Evidence in `docs/build_log/STEP3C_10_notes.md`: 1,319 parquet files (footer statistics) and 1,378 stored row files hold no week, fold, reference day, ticket date or label end after 2026-W39 / 2026-09-27; `models/` is empty; there is no freeze marker, no `results/freeze`, no `results/locked_test`; of 423 run records, 396 are `smoke` and 23 are `plan`, none `freeze`, `score-locked` or `run`.
Caution: `reports/eda/` (written 25 Oct, before this project's build) holds per-week ticket counts and device-health rates for W40 to W43, and `data/_build/data_gate.json` records the last ticket date 2026-10-24. They are aggregates; no model or choice used them. They stay in place (nothing is deleted); see 10b.

## 10b. Locked build check: FAIL
Full text with file:line in `docs/build_log/LOCKED_BUILD_CHECK.md`.
1. **How the rows are built: FAIL.** Locked rows use the same window (45), gap (3), minimum days (7), label rule, healthy sampling (50 per case, weight 1/rate) and measures as a validation fold, but differ in eight ways (D1 to D8): every clean PC gets a row; a clean PC's day is drawn over the set's days; one row per PC and set; no 28 Sep ticket cutoff, telemetry to 21 Oct; W43 has 3 reference days; a lower sampling rate with higher weights. They are by design and are now written in PLAN 7.7, but they remain differences. **Decision needed (OQ-93): accept them or change the build.**
2. **Guard: was a FAIL, fixed.** Every model-path reader was guarded and tested (66 tests), but the data gate and the EDA listed and opened locked-week files. They now list files through `ew.cases.folds.readable_files()` (locked weeks left out until the freeze marker exists; a file's footer row count excepted); test added (`test_locked_reading.py`); DECISIONS 3C-7. The aggregates written on 25 Oct stay.
3. **Reference days and label horizons: PASS.** W40: 28 Sep to 4 Oct; W41: 5 to 11 Oct; W42: 12 to 18 Oct; W43: 19 to 21 Oct (3 days). The label is a ticket on the reference day itself, so the label horizon ends on the reference day and no reference day has an incomplete label window. Latest ticket date in the store 2026-10-24; latest telemetry day 2026-10-23.
4. **Same healthy sampling and weights as validation: PASS** (`FR.v6_sample_healthy`, same salts and rule; test `test_locked_rows.py`).

## 10c. The two failing tests: PASS
(a) `docs/mentor/` is allowed in the layout rules; (b) `test_g2_cases` compares the present frame with the comparison recorded while the cache existed (`data/cases/frame_comparison_R1.json`) and the saved content hash, so no test depends on an archive cache. DECISIONS 3C-1 and 3C-2. Both pass (section 12).

## 10d. d3_events label neutrality: PASS (written result)
`results/eda/d3_events_availability_by_label.csv` (unmatched: 25 of 35 weeks over 2 points) and `results/eda/d3_events_counts_matched.csv` (matched on telemetry coverage: still over 2 points in W10, W18, W19, W21, W27, W28, W29, W35, W36, W38; largest 2.8 points). It fails, so the `events_source` settings of the log contest are **report only**: they never win, never enter the top lists, get no score files and cannot reach fusion, A or A+B (`detectors.report_only_params`, `ew.detectors.scores.report_only`, test `test_report_only_settings_never_win_never_enter_the_top_lists_and_get_no_score_files`). The event-ID counts show the same pattern (OQ-45, still the user's decision).

## 10e. Disk health (SMART) and battery: PASS (data found, built, report only)
Source tables: `data/raw/orion/hygiene_checks_daily_summary` (27,841,585 rows) and `battery_daily_detail` (31,515,998 rows), 25 Jul to 21 Oct 2026 (W30 to W43), about 78% of the Windows population in a week; never loaded into the store. The v6 study used the same two tables (`_archive/runs/2026-10-23_v6_features/`, `_archive/scripts/build_features_fleet.py:104-113`). Nothing exists before W30, so frame rows have data from W31 (94.9% to 98.3% of the rows of W31, 99.9% to 100% from W36). Built as the add-on groups `health_smart` (13 inputs) and `health_battery` (7) (`src/ew/data/addon_tables.py`; tables in `data/features/addon_tables/`; 4 Tier 1 settings; addons 54 to 58 settings). Neutrality (`results/eda/addons_health_smart_availability_by_label.csv` and `..._battery_...`): smart fails by 0.1 point in W31 only (2.1 after matching); the battery reading fails in every week (10 to 23 points; laptops). Both are `not_served`. The rows were removed from not_built.md. Details in `STEP3C_10e_notes.md`; questions in OQ-92.

## 10f. OQ-83 and OQ-84: PASS
The 26 is a stale docstring number (24 telemetry classifiers in the code and in every archived board); the 363 rows are 11 input sets x 33 settings of a nine-method panel, inputs the old study compared: built as the `*_device_extra` candidates (353 settings; fix_classifier has 2,363). DECISIONS 3C-5; `STEP3C_10f_notes.md`.

## 10g. OQ-87: PASS
Recorded in DECISIONS 3C-6: one fixed name per event ID, the same for every PC, so it cannot carry any PC's label.

## 11. Disk budget: FAIL
Method (`docs/build_log/scripts/disk_budget.py`): disk per job = row + predictions + run-log share, measured from stored rows and prediction files (`READINESS_disk_per_job.csv`; where a contest has no stored job at a scale it is estimated from the measured bytes per validation row, 7,527 validation rows a fold), times the jobs of `docs/build_log/ROUNDS_BUDGET.csv` (regenerated for the 2,363-setting fix grid, 555 log and 58 add-on settings; K = 8, high estimate). Measured: a frame job is about 115 to 135 KB (row 3.8 KB + predictions 107 to 137 KB); a ticket-side job 10 to 50 KB.

| round | jobs_low | jobs_high | gb_low | gb_high |
|---|---|---|---|---|
| R0 | 316 | 356 | 0.05 | 0.06 |
| R1 | 8885 | 8885 | 0.8 | 0.8 |
| R2 | 3654 | 4840 | 0.33 | 0.43 |
| R3 | 2436 | 4252 | 0.22 | 0.39 |
| R4 | 376 | 764 | 0.05 | 0.1 |

| Other writes of the rounds | GB (estimate) |
|---|---|
| rows + predictions + logs of all rounds (table above) | 1.77 |
| frame variants of gap and window (51 variants; dev 33 MB, full 70 MB) | 3.15 |
| detector score files for fusion (3 contests x 5 settings x 11 folds x 3 MB) | 0.48 |
| Drain template events of the sequence detectors, full tag (20 pairs x 0.3 GB, from the 4.9 MB of the smoke tag x 100) | 6.00 |
| ticket embeddings (210,000 x 384 x 4 bytes) | 0.32 |
| extra-metric daily tables, add-on tables | 0.50 |
| **Total need** | **12.23** |
| **Total + 20%** | **14.67** |

Free disk 27.8 GB; floor 15.5 GB; **free above the floor 12.3 GB, less than the 14.7 GB needed: FAIL, short by 2.4 GB** (the freeze needs about 2 GB more for `models/`). Without `seq_detectors` and its Drain files the need is 7.4 GB and the check passes. **To pass, free at least 2.4 GB (5 GB is safer) by moving, never deleting, folders to an external drive (none is attached):** `_archive/data_old` (4.8 GB, old daily copies; alone enough), or `_archive/artifacts` + `_archive/runs` + `_archive/models_old` (3.3 GB), `data/raw/snow` (2.7 GB, raw tickets; the store holds them), `data/store/tickets/_by_folder` (1.6 GB). Nothing was moved.

The 15 largest folders (`du`, depth 3; nested lines are parents and children; the largest raw table is `data/raw/orion/event_details_daily_log`, 10.9 GB):

| gb | folder |
|---|---|
| 66.0 | ./data |
| 51.42 | ./data/raw |
| 47.54 | ./data/raw/orion |
| 10.77 | ./data/store |
| 8.44 | ./_archive |
| 7.48 | ./data/store/fleet |
| 4.83 | ./_archive/data_old |
| 3.29 | ./data/store/tickets |
| 3.15 | ./data/incoming |
| 3.04 | ./data/incoming/fleet_names |
| 2.79 | ./_archive/data_old/daily |
| 2.67 | ./data/raw/snow |
| 1.82 | ./.venv |
| 1.78 | ./.venv/lib |
| 1.78 | ./.venv/lib/python3.13 |

## 12. Smoke, full suite, privacy scan, snapshot
- **`make smoke`: PASS.** 23 contests, 0 failed, 1,297.8 s (limit 30 minutes) on the real results folder (27 Oct, after the last change to code and configs), and a second `ew smoke` into an empty results folder for the save check (every row of the code now). The 15 new add-on, `d3_events` and meaning-group settings also ran on the real smoke slice in a temporary folder (15 ok).
- **Full test suite: PASS.** `make test` alone: **1,631 passed, 3 skipped, 0 failed** (29 min). The two failures of step 3B (`test_layout`, `test_g2_cases`) pass. Failures met on the way and fixed: `test_g2_hashes_are_stable` (the saved frame hashes were written again; the content hash of the frame is unchanged; old file in `_archive/STEP3C/`), the smoke counts of `test_g6_ticket_side` (33 fix candidates), two add-on tests that now also saw the SMART and battery grid block, the banned word in a test comment, and the hash reference files (DECISIONS 3C-12).
- **Privacy scan: PASS on the new and changed files.** `ew privacy-scan --only-paths` over the new files: no device name, serial, address, token or path; the only matches are plain numbers equal to a store value (event IDs 10110 and 10111, grid values 30000 to 300000, row counts in three CSV files, a two-word code fragment). `data/_build/event_id_lookup.csv` is under `never_share` and was checked by hand (no e-mail, address, GUID, user path or company domain). `make privacy` over all of docs/ and reports/ still reports the older findings of earlier steps (absolute paths and the login name in AG1 and AG8 console files, EDA tables); none is in a file of this step.
- **Snapshot:** `make snapshot NAME=READY` (see the last line of this file).

## What was fixed during the check
Locked-week guard for the data gate and EDA (3C-7); `events_tag` full for real runs (3C-8); real data hash for four ticket-side providers and a threshold and confusion matrix for triage (3C-9); `make roundN DRY=1` (3C-10); the d3_events report-only mechanism (3C-3); SMART and battery add-on groups (3C-4); the extra-input feature sets of the fix classifier (3C-5); `test_g2_cases` and `test_layout` (3C-1, 3C-2); PLAN 2.1, 4.4, 7.7, 10, 12 and 13 text; `ROUNDS_BUDGET.csv` regenerated; hash reference files rewritten (3C-12); `not_built.md` and the 22 mismatch decisions.

## Still open (the two FAILs and the questions)
1. **10b:** accept the eight differences of the locked rows, or change the build (OQ-93).
2. **11:** free at least 2.4 GB of disk (5 GB is safer) by moving `_archive/data_old` (4.8 GB) or other folders to an external drive, or leave `seq_detectors` out of the rounds (OQ-94, OQ-95).
3. Questions: SMART and battery serving (OQ-92); the sequence detectors' full template build will not fit in memory as written (OQ-95); the 25 Oct EDA tables and gate record hold W40 to W43 aggregates (10b).

Snapshot: _snapshots/2026-10-27_0541_READY
