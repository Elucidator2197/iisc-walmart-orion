# Project state inventory

Written 28 Oct 2026 for the project team. Read-only inventory: nothing was changed, trained, pulled or deleted; this is the only file written (the helper scripts that computed the numbers are in the session scratch folder, not in the project). No PC names, serials, user names, ticket numbers or ticket text are in this file. Every number was read from the files named beside it or computed from the stored files by a read-only script (stored rows via `ew.contest.store.read_rows`, the same job accounting as `ew.orchestrate.audit`, the ticket store and raw ticket files through DuckDB with only date and state columns).

The "current plan" used as the yardstick: 8 issues, B first, Saturday frame, blocks W22-W31 (train) / W32-W36 (validation) / W37-W41 (test), success = tickets named correctly and their hours.

## 0. The short version

1. **Only Issue B follows the current plan, and only Issue B has real results.** `src/ew/issue_b/` + `configs/contests/issue_b.yaml` (192 settings x 4 frame variants = 768 jobs, 768 stored ok, 0 missing, last row 28 Oct 05:18). It is not in `run_order` of `configs/project.yaml`, so `make audit`, `make status` and `make run` do not see it.
2. **Everything else is built for the old target** (R1 label: any Orion-related ticket within 14 days; frame R1 = Saturday W05-W34 + ticket days W35-W39; training W05-W39; four forward folds W36-W39; locked test W40-W41; live W42-W43; 135 inputs). Of those 25 contests, the only stored rows are the 1%-slice smoke rows (27 Oct, 03:22-03:43 and a few of 26 Oct) and 201 timing-probe rows of 26 Oct (fold W36 only, stage 0). **No dev-scale or full-scale contest result exists for any old contest.**
3. **Per-issue detectors, per-issue fusion and a knowledge graph on the 8 issues do not exist.** Detectors, fusion and the knowledge graph exist and are tested, but for the single old R1 label and the old five-to-eight-class issue types. Section 3 and 4 say what would change.
4. **`make audit` is FAILED** and was already failing before Issue B started: 1,238 jobs with no row in 9 contests (gap, window, metric_detectors, log_detectors, seq_detectors, fusion, predictor, addons, learning_curve). The same 9 contests were flagged on 26 Oct 21:28 (`PREPLAN_audit.txt`), 26 hours before the first Issue B file was written. Issue B did not cause or change them.
5. **PLAN.md (27 Oct 03:16), DECISIONS.md (27 Oct 04:10) and OPEN_QUESTIONS.md (27 Oct 03:22) were last written before Issue B started (27 Oct 23:34) and do not mention it.** They conflict with the current plan in the places listed in section 5.
6. **Ticket freshness:** the W36 pull (13 Sep), the W37 pull (13 Sep, only 12-13 Sep refreshed on 22 Oct), the W38 and W39 pulls (10 Oct) and the Aug 26-30 part of W35 (13 Sep) are stale. W32-W34, W40-W42 are fresh (pulled 22-24 Oct).
7. **Tests (28 Oct today):** tests/smoke 13 passed; tests/unit (without the extended-grids file) 1,412 passed, 34 failed, 11 errors, 1 skipped. 13 of the tracebacks are the project's own disk guard (my run took free disk from 15.6 to 13.55 GB, below the 15.5 GB floor); two failures are real and independent of disk: `test_layout` (file names `_v4`/`_v6` in my Step 0 output folder) and `test_code_rules` (unused imports in the newer Issue B files, saved list out of date). The other failures were not diagnosed and need a re-run with more free disk. Gate tests were not run.
8. **Free disk is 16.04 GiB now** (460.4 GiB volume, 97% full); it was 15.63 GiB when this inventory started and fell to 13.55 GiB during my unit-test run before I deleted the pytest temp folders of that run. It is 0.54 GiB above the project floor of 15.5 GiB (`disk_floor_gb`). The system temp folder holds about 7.6 GB of older pytest leftovers and about 15 GB of scratch from Claude sessions (11 GB from another session, 2.8 GB from the Step 0 session); none of that was touched.

## 1. Repo map

### 1.1 Top-level folders and files

| path | what it is | size |
|---|---|---|
| `src/ew/` | the Python package `ew` (Orion Early Warning): 17 sub-packages | 5.5 MB |
| `configs/` | project, frame, label, report, rounds, freeze, privacy, studies, data YAMLs + `contests/` (26 contest YAMLs) | 456 KB |
| `tests/` | `unit/` (77 test files), `gates/` (10 files), `smoke/` (1 file), `toy/` + `fixtures/` helpers | 6.4 MB |
| `data/` | `raw/` (orion 44 GB, phase1 1.1 GB, snow 2.5 GB), `store/` (fleet 7.0 GB, tickets 1.6 GB), `incoming/` (2.9 GB), `cases/` (frames R1, 521 MB), `features/`, `_build/`, `MANIFEST.csv` | **60 GB** |
| `results/` | one folder per contest (rows, predictions, winner_smoke.json, report.md), `_runs/` (448 run records + 7 logs), `eda/`, `issue_b/` (1.6 GB of it), `_audit.json`, `_progress.json`, `_status.json` | **1.8 GB** |
| `_snapshots/` | 54 dated copies of src, configs, tests (`make snapshot`), newest `2026-10-28_0625_ISSUE_B_R1` | **87 MB** |
| `_archive/` | everything moved out of the old layout (old_src, old_root, data_old, runs, results_history, ...) and `MOVES.csv` | **7.6 GB** |
| `docs/` | PLAN, DECISIONS, OPEN_QUESTIONS, PARAMETERS, STUDIES, DATA_CATALOG, `parameters/`, `build_log/`, `eda/`, `mentor/`, `reference/` | 76 MB |
| `reports/` | `issue_b/`, `issue_b_measure_v2/`, `issue_b_measure_v3/`, `eda/`, `privacy_scan.csv` | 1.6 MB |
| `app/dashboard/` | Streamlit dashboard (reads results/ and models/ only) | 92 KB |
| `models/` | **empty** (no freeze has run; `data/cases/freeze.marker` does not exist) | 0 |
| `logs/` | 4 old pull logs | 36 KB |
| `thesis/` | README only | 4 KB |
| `.venv/` | Python 3.13 environment | 1.7 GB |
| `.git/`, `.pytest_cache/`, `.streamlit/`, `.vscode/`, `.wibey/`, `.secrets/`, `__pycache__/` | tooling; `.secrets/` was not opened | |
| `Makefile`, `README.md`, `requirements.txt`, `requirements.lock.txt` | commands, how to run, pinned packages | |

Git: the repository has 2 commits (`T01: initial import ...`, `Study 9: onset features (not adopted ...)`). The committed tree is the old layout (`orion_ew/`, `experiments/`, `dashboard/`); the working tree is the new layout and is untracked (139 changed or untracked entries in `git status --short`). DECISIONS.md decision 2 and AG2 decision 6 say "work without git".

### 1.2 Packages under src/ew (lines of Python)

| package | files | lines | what it does |
|---|---|---|---|
| `core/` | 10 | 1,331 | config loading, paths, hashing, seeds, disk guard, timing, privacy helpers, move log |
| `data/` | 8 | 1,523 | builds the fleet and ticket stores from raw pulls, cleaning, data gate G1, EDA |
| `cases/` | 12 | 2,019 | frame R1: linking tickets to PCs, labels, reference days, 135 window features, folds + purge + locked-week guard, add-on groups, frame providers |
| `contest/` | 11 | 1,773 | the contest engine: grid expansion, runner, result store (rows + predictions), selector (tie and switching rules), current-hash rule, variants |
| `predictor/` | 16 | 2,159 | architecture B families (26 candidates), A+B, add-on contest, calibration, lists, macs, extras, issue-type head, studies (gap, window, learning curve) |
| `detectors/` | 6 + `metric/` 17 + `log/` 26 | 621 + 2,728 in `metric/` and `log/` | architecture A: detector interface, out-of-fold groups, detector candidates and score export; 16 metric detectors, 11 count/rule detectors, 2 sequence detectors (29 registered) |
| `fusion/` | 14 | 529 | architecture A: 11 methods that combine detector scores + the fusion contest |
| `classifiers/` | 8 | 1,253 | ticket side: label classifier (hardware vs software fix), fix classifier, text/data loaders |
| `explain/` | 11 + `kg/` 15 | 1,320 + 1,189 | embeddings, vector index, retrieval, duplicate groups, Shapley reasons, ticket helper; the knowledge graph (`kg/`) |
| `triage/` | 4 | 597 | ticket-helper fusions of text score and telemetry risk |
| `evaluation/` | 7 | 861 | metrics, NAB scorer, tables, figures, significance, privacy scan |
| `freeze/` | 15 | 1,222 | gate G6, fit A / B / A+B on W05-W39, manifests, locked-test and live-check scoring |
| `report/` | 28 | 3,685 | tables and figures from results/ only, cell-level provenance, gate G7, docs catalog |
| `orchestrate/` | 12 | 1,427 | `make run/plan/smoke/status/doctor/audit`, recipes per contest kind |
| `rounds/` | 13 | 1,620 | R0-R4 screening rounds |
| `serving/` | 6 | 541 | read-only API on results/ and models/ |
| `issue_b/` | 17 | 3,498 | **Issue B (current plan):** population, Saturday frame W22-W41, 8-issue labels, one-vs-rest contest, measures v1-v3, raw counts, ticket hours |

Command line: `python -m ew <setup|env|snapshot|run|screen|freeze|score-locked|status|doctor|probe-audit|report|privacy-scan|event-lookup|docs|audit|plan|smoke>`; Issue B has its own: `python -m ew.issue_b <population|inventory|frame|gate|run|measure|report|audit>`.

### 1.3 Disk

| item | size |
|---|---|
| data/ | 60 GB (raw/orion 44 GB; store/fleet 7.0 GB; store/tickets 1.6 GB; incoming 2.9 GB; raw/snow 2.5 GB; raw/phase1 1.1 GB; cases 521 MB; features 107 MB) |
| results/ | 1.8 GB (results/issue_b 1.6 GB) |
| _snapshots/ | 87 MB |
| _archive/ | 7.6 GB |
| **free disk** | **16.04 GiB** (df on the data volume: 460.4 GiB total, 97% full; 15.63 GiB at the start of this inventory) |
| pytest leftovers (system temp folder, older runs) | 7.6 GB |
| Claude session scratch (system temp folder) | 15 GB in all: 11 GB another session, 1.1 GB and 636 MB two older sessions, 2.8 GB the Step 0 session |

## 2. Contests

Counts of settings are from the project's own grid expansion (`ew.contest.grid.expand_grid`) and equal the table "Grid counts" in PLAN.md section 10 (9,057 settings in 23 contests of `run_order`, Tier 1 = 1,019). "Expected" is what `make run TIER=1` would run: stage 1 at dev scale for contests with a dev scale (Tier-1 settings x folds x seeds), otherwise at full scale. "Stored" counts only non-smoke rows. The target column says what is predicted; **all contests except `issue_b` use the old target**.

Old target = R1 label: 1 if an Orion-related (device-health) ticket of the PC opens within 14 days after the reference day; folds W36, W37, W38, W39; training W05 to the week before the fold.

### 2.1 The 26 contest YAMLs and `configs/project.yaml`

| contest | in run_order | what it predicts / decides | architecture | settings (Tier 1 / Tier 2) | jobs expected (Tier 1 run) | non-smoke rows stored | last write | target |
|---|---|---|---|---|---|---|---|---|
| gap | yes (study, dev) | R1 label with warning gaps 1, 3, 14 d on two frame designs (random forest) | frame study | 18 (6 / 12) | 24 dev | 4 (2 dev, 2 full; stage 0, W36 probe) | 27 Oct 03:22 (smoke) | old |
| window | yes (study, dev) | R1 label with look-back 30-90 d | frame study | 34 (4 / 30) | 16 dev | 4 (probe) | 27 Oct 03:23 | old |
| metric_detectors | yes (detectors) | R1 label, ROC-AUC of unusualness scores of 15 readings | **detector** (16 algorithms) | 790 (39 / 751) | 156 full | 20 (probe, W36) | 27 Oct 03:25 | old |
| log_detectors | yes (detectors) | R1 label (+ Critical-event and 3-9 day ticket labels beside it) from event-ID counts | **detector** (11 algorithms) | 555 (26 / 529) | 104 full | 16 (probe) | 27 Oct 03:27 | old |
| seq_detectors | yes (Tier 2 only) | same, from Drain3 template sequences; restricted population, "not served" | **detector** (Markov, LSTM) | 200 (12 / 188) | 48 full | 4 (probe) | 27 Oct 03:28 | old |
| fusion | yes (fusion, dev) | R1 label from the detector scores | **fusion** (11 methods) | 588 (35 / 553) | 140 dev | 52 (all failed: `ranking.json` missing) | 27 Oct 03:28 | old |
| predictor | yes (predictor, dev) | R1 label, direct model B | **direct model** (26 candidates) | 2,410 (130 / 2,280) | 520 dev (stage 2 at full not known from the YAML) | 60 (49 dev + 11 full, probe) | 27 Oct 03:30 | old |
| addons | yes (addons, dev) | B + one add-on input group at a time (+0.02, 3 of 4 folds) | direct model + groups | 58 (14 / 44) | 56 dev | 2 (1 failed, 1 skipped) | 27 Oct 03:30 | old |
| learning_curve | yes (study) | R1 label, last 5-25 weeks and all | frame study | 12 (6 / 6) | 24 full | 1 | 27 Oct 03:30 | old |
| a_plus_b | yes (a_plus_b, dev) | R1 label, B + detector scores | **mixed** | 26 YAML entries are placeholders; 3 real part-1 settings (3 / 0) | not known from the YAML (built at run time) | 38 (26 dev: 23 ok 3 failed; 12 full ok) | 27 Oct 03:30 | old |
| calibration | yes | Brier of 8-9 calibrators on saved predictions | post-processing | 41 (11 / 30) | 123 | 0 | 27 Oct 03:30 | old |
| lists | yes | Recall/Precision@k of 18-42 weekly/daily list designs on saved predictions | post-processing | 42 (18 / 24) | 168 | 0 | 27 Oct 03:30 | old |
| macs | yes | same code on the Mac group | direct model | 3 (3 / 0) | not known (run-time settings) | 0 | 27 Oct 03:31 | old |
| extras | yes (Tier 2) | survival, CNN, GRU, tsfresh, per-group models | other | 21 (0 / 21) | 0 at Tier 1 | 0 | 27 Oct 03:31 | old |
| label_classifier | yes | hardware vs software fix of a ticket from its text (ROC-AUC) | ticket side | 1,110 (270 / 840) | 1,080 | 0 | 26 Oct 14:09 | old (ticket-level, not the 8 issues) |
| fix_classifier | yes | fix class of a ticket (macro-F1 with top-3 floor) | ticket side | 2,363 (39 / 2,324) | 156 | 0 | 27 Oct 03:37 | old |
| issue_type | yes | 5 old issue types of an alerted PC (macro-F1) | direct model head | 4 (4 / 0) | 16 | 0 | 27 Oct 03:38 | old (5 classes of `configs/labels.yaml`, not the 8 issues) |
| vectordb | yes | Qdrant/hnswlib index of ticket embeddings (Recall@10, time) | ticket side | 56 (14 / 42) | 56 | 0 | 26 Oct 17:08 | old |
| retrieval | yes | similar-ticket retrieval (MRR) | ticket side | 49 (3 / 46) | 12 | 0 | 27 Oct 03:38 | old |
| duplicates | yes | duplicate ticket groups (pair F1 against parent/problem links) | ticket side | 495 (324 / 171) | 1,296 | 0 | 27 Oct 03:39 | old |
| kg | yes (kind kg) | fix suggestion for an alerted PC from the knowledge graph (top-1, McNemar) + blast-radius test | **knowledge graph** | 186 (55 / 131) | 220 | 0 | 27 Oct 03:41 | old |
| ticket_triage | yes (Tier 2) | 16 fusions of text score and telemetry risk | fusion (ticket side) | 16 (0 / 16) | 0 at Tier 1 | 0 | 27 Oct 03:43 | old |
| variants | yes (last) | which of B, A+B, A is served (decision 9) | selection on saved predictions | 3 (3 / 0) | 36 | 0 | 27 Oct 03:43 | old |
| g3_reproduction | no (gate G3) | reference forest on frame R1, 4 folds, must give 0.7832 +/- 0.006 | direct model | 1 | n/a | 0 | n/a | old |
| toy | no (tests only) | synthetic | n/a | 12 (7 / 5) | n/a | 0 | n/a | n/a |
| **issue_b** | **no** | **one ticket of 8 issues named for a PC on a Saturday: one-vs-rest, label i = issue i opens within 14 days** | **direct model B** (logistic regression, random forest, XGBoost) | **192 (192 / 0)** x 4 frame variants | **768** | **768 ok** | **28 Oct 05:18** | **new (8 issues)** |

Projects-wide numbers in `configs/project.yaml`: seeds [0, 1, 2]; scales smoke (1% PCs, fold W39), dev (20 healthy per case, 4 folds, 1 seed), full (50 healthy per case, 4 folds, 1 seed, 3 seeds for finalists); `weeks`: first_training 2026-W05, forward folds W36-W39, locked test W40-W41, live check W42-W43 (**old blocks; Issue B uses W22-W31 / W32-W36 / W37-W41 in its own YAML**); `disk_floor_gb` 15.5; `heavy_jobs_at_a_time` 1; time budget 8 h (stage 1) + 6 h (stage 2).

What "stored" means for the old contests: `results/<contest>/rows.parquet` only holds rows of the current code; `_rows/` holds every row ever written. By status and scale (all rows, from `read_rows`):

| contest | all rows | smoke ok / failed / skipped | non-smoke (stage 0, fold W36, 26 Oct 17:48-20:38) |
|---|---|---|---|
| gap | 26 | 19 / 3 / 0 | dev 2 ok, full 2 ok |
| window | 22 | 17 / 1 / 0 | dev 2 ok, full 2 ok |
| metric_detectors | 106 | 86 / 0 / 0 | full 20 ok |
| log_detectors | 79 | 63 / 0 / 0 | full 16 ok |
| seq_detectors | 20 | 16 / 0 / 0 | full 4 ok |
| fusion | 156 | 95 / 9 / 0 | dev 26 failed, full 26 failed |
| predictor | 360 | 300 / 0 / 0 | dev 49 ok, full 11 ok |
| addons | 18 | 14 / 2 / 0 | dev 1 skipped, full 1 failed |
| learning_curve | 17 | 16 / 0 / 0 | full 1 ok |
| a_plus_b | 65 | 24 / 0 / 3 | dev 23 ok + 3 failed, full 12 ok |
| calibration | 204 | 171 / 1 / 32 | none |
| lists | 216 | 216 / 0 / 0 | none |
| macs | 27 | 3 / 3 / 21 | none |
| extras | 8 | 7 / 1 / 0 | none |
| label_classifier | 49 | 49 / 0 / 0 | none |
| fix_classifier | 100 | 100 / 0 / 0 | none |
| issue_type | 18 | 16 / 2 / 0 | none |
| vectordb | 13 | 1 / 0 / 12 | none |
| retrieval | 21 | 21 / 0 / 0 | none |
| duplicates | 21 | 18 / 0 / 3 | none |
| kg | 49 | 49 / 0 / 0 | none |
| ticket_triage | 12 | 12 / 0 / 0 | none |
| variants | 18 | 12 / 0 / 6 | none |
| issue_b | 768 | none (dev scale only) | dev 768 ok |

The 201 non-smoke rows of the old contests are the timing probe of `make plan` on 26 Oct (all stage 0, all fold W36): `plan.log` ends in a KeyboardInterrupt at 19:27 ("plan probe predictor full: 34 job(s)"), `plan_rest.log` was stopped, and `results/_plan.json` holds `"measures": {}` and stage hours 0. They are timing probes and not contest results; every one of them is stale by hash after the later code and YAML changes (3B, 3C).

### 2.2 The 9 contests that `make audit` flags

Audit state read again today with the same functions as `make audit` (without writing `results/_audit.json`): **FAILED, 23 contests checked, 1,238 jobs with no row, 0 incomplete ok rows, 0 winner problems, 0 missing count files.** The stored `results/_audit.json` (28 Oct 05:27) says exactly the same.

| contest | rows | scales with rows | jobs expected | stored | **missing** | missing by scale | first flagged | last row written | predates issue_b? |
|---|---|---|---|---|---|---|---|---|---|
| gap | 26 | dev 24, full 24, smoke 2 | 50 | 4 | **46** | dev 23, full 23 | 26 Oct 21:28 (46) | 27 Oct 03:22 | yes |
| window | 22 | dev 16, full 16, smoke 2 | 34 | 4 | **30** | dev 15, full 15 | 26 Oct 21:28 (38; grid cut to 34 settings by ROUNDS step 0) | 27 Oct 03:23 | yes |
| metric_detectors | 106 | full 156, smoke 16 | 172 | 30 | **142** | full 142 | 26 Oct 21:28 (142) | 27 Oct 03:25 | yes |
| log_detectors | 79 | full 104, smoke 11 | 115 | 22 | **93** | full 93 | 26 Oct 21:28 (93) | 27 Oct 03:27 | yes |
| seq_detectors | 20 | full 48, smoke 2 | 50 | 4 | **46** | full 46 | 26 Oct 21:28 (46) | 27 Oct 03:28 | yes |
| fusion | 156 | dev 140, full 140, smoke 11 | 291 | 29 | **262** | dev 131, full 131 | 26 Oct 21:28 (262) | 27 Oct 03:28 | yes |
| predictor | 360 | dev 520, smoke 52 (full "not checked": finalists unknown) | 572 | 86 | **486** | dev 486 | 26 Oct 21:28 (486) | 27 Oct 03:30 | yes |
| addons | 18 | dev 56, full 56, smoke 2 | 114 | 4 | **110** | dev 55, full 55 | 26 Oct 21:28 (78; grid grew from 46 to 58 settings in STEP 3C-4) | 27 Oct 03:30 | yes |
| learning_curve | 17 | full 24, smoke 2 | 26 | 3 | **23** | full 23 | 26 Oct 21:28 (23) | 27 Oct 03:30 | yes |
| **total** | | | | | **1,238** | | | | |

Do the missing rows predate issue_b? **Yes, all nine, by four pieces of evidence:**
1. File times: the newest row of any of these nine contests was written on 27 Oct between 03:22 and 03:30 (the smoke chain of STEP 3C). The first Issue B file was written on 27 Oct 23:34 (`results/issue_b/population`), the first Issue B row on 27 Oct 23:53. No row of these nine contests was written after the first Issue B file.
2. Logs: `docs/build_log/PREPLAN_audit.txt` (26 Oct 21:28, ran `ew audit`) lists the same nine contests with the same numbers for seven of them (46, 142, 93, 46, 262, 486, 23). The two that differ changed because the grid changed (window 38 to 30: window limit, ROUNDS decision 0; addons 78 to 110: SMART and battery groups, STEP 3C-4), not because of Issue B.
3. Cause: the missing jobs are dev- and full-scale jobs that have never been run. The only dev/full rows are the 26 Oct timing probe (section 2.1); `make run` was never started (`results/_progress.json` says mode `smoke` for every contest, last update 27 Oct 03:43).
4. Issue B writes under `results/issue_b/`, `reports/issue_b*`, `docs/` and `results/_runs/logs/issue_b.log`; the two shared files it touched are `results/_status.json` (last job issue_b, status "running" left behind at 28 Oct 05:18; `make status` shows it as stopped because no run is alive) and `results/_audit.json` (rewritten by `make audit` at 05:27). `docs/build_log/ISSUE_B.md` says the same: `make audit` fails "because 9 older contests ... already had jobs with no row"; issue_b is not in `run_order`.

The audit flag is therefore a statement that the full study has not been run, not a defect introduced by Issue B.

## 3. Architecture A (detectors, fusion) and the knowledge graph: what exists

Plain statement: **everything below was built for the old target and has run only on the 1% smoke slice and the 26 Oct timing probe. There is no per-issue detector, no per-issue fusion and no knowledge graph for the 8 issues. None of it has been run on the Saturday frame W22-W41 or on a W32-W36 validation block.**

### 3.1 Detectors (variant A, step 1)

| item | detail |
|---|---|
| code | `src/ew/detectors/base.py` (Detector interface, `oof_group`, `C6Filler`, `RowViews`, `ScaledInputs`, `DailySeries`), `candidates.py` (`registry()` of 29 detector classes, `fit_score`), `scores.py` (`export_top3`, `decide_detectors`, `detector_id`, `report_only`), `run.py` (`run_detectors`, `run_fusion`), `labels_alt.py`, `metric/*.py` (autoencoder, copod, cusum, deep_svdd, ecod, elliptic_envelope, ewma, half_space_trees, hbos, iforest, knn_distance, lof, ocsvm, pca, unusual_count, zscore), `log/*.py` (count_pca, count_iforest, count_lof, count_tfidf_*, count_rarity, rate_zscore, rate_cusum, rule_volume, rule_any_critical, markov, lstm, events, counts, event_lookup, l0, availability, text_*, provider), `freeze/detector_fit.py` (`fit`, `score_matrix`), `freeze/model_a.py` (`fit`) |
| configs | `configs/contests/metric_detectors.yaml` (16 candidates, 790 settings), `log_detectors.yaml` (11 candidates, 555), `seq_detectors.yaml` (2 candidates, 200); `configs/frame.yaml` |
| takes in | a (train, valid) pair of frame-R1 rows for one fold: the 135 window inputs (15 readings x 9 summaries), the 43 daily values of the window, the 7-day event-ID counts, template sequences (seq only); fitted on the HEALTHY rows (label 0, unweighted) of the training weeks; rule C6 fills gaps |
| puts out | one score per row (higher = more unusual; NaN = no input); ROC-AUC, PR-AUC, NAB and others against the R1 label; for the top 5 settings of a contest, out-of-fold scores of the training rows (5 groups by salted PC hash) in `data/features/detector_scores/<contest>/<detector id>/<fold>.parquet` (pc_key, ref_day, score, role) + `ranking.json` |
| built for | the R1 label, a single yes/no per row; 4 forward folds W36-W39; contest decided by mean ROC-AUC over 4 folds (ties within 0.006 go to the simpler setting) |
| run results | metric_detectors 86 smoke ok + 20 probe ok; log_detectors 63 + 16; seq_detectors 16 + 4; `winner_smoke.json` only; `data/features/detector_scores/` holds `_smoke` only (528 KB); no full-scale winner exists |
| status of the inputs | event-ID counts are **not label-neutral** (OQ-45: 9 of 35 weeks over 2 points after matching on coverage); the d3_events second source is report-only (3C-3); sequence detectors run on a restricted population and are never served (OQ-44, AG8 decision 4) |
| per-issue? | **No.** A detector has no issue-specific input, label or score. "Healthy" means label 0 for the single R1 label. |

What would need to change for the 8 issues, the Saturday frame and the W32-W36 block:
1. A provider that returns the Issue B frame: `results/issue_b/frame/rows_{train,validation,test}.parquet` (keys `pc_key`, `ref_day`; `label`, `t0`-`t7` for the 8 issues, `any_excluded`, `weight`, `purged`) and `inputs_*_{raw,week}.parquet` (264 inputs: 117 core + 147 event). `RowViews.x135` and `ew.cases.features.FEATURE_COLS` are fixed to 135 columns, so a second view for 264 columns, or the 135 core summaries recomputed from the same window, is needed. The daily-value and event-count views are looked up by (PC, window end day) in the stores; the Issue B rows carry the reference day and the window ends 3 days before it, so the lookup key must be built.
2. A fold: one training block W22-W31 (the W30 and W31 Saturdays purged: 24,381 rows) and one validation block W32-W36, instead of `FO.fold_masks` for forward folds W36-W39. The Issue B fold name is `2026-W32_W36`; `ew.cases.folds` reads `configs/frame.yaml folds` and `assert_readable` guards W40-W43.
3. A definition of "healthy" for each issue (rows with `t_i` = 0, with or without `any_excluded` rows) and one run per issue, or one generic anomaly score per row that is then given to eight one-vs-rest evaluations.
4. A new measure: ROC-AUC/Brier per issue plus the top-3 and top-1 "right issue" rate and hours saved of `src/ew/issue_b/measures.py`, `measure_v2.py`, `measure_v3.py`; `ew.evaluation.metrics.fold_metrics` returns the single-label metrics only.
5. A candidate class like `src/ew/issue_b/candidate.py` (setting carries `issue`), and a cut in the number of settings: 790 + 555 settings x 8 issues x 4 frame variants is far beyond the Issue B budget (Issue B ran 192 settings x 4 variants for three algorithms).
6. The event-ID counts: the Issue B report finds 0.0 points difference between cases and matched healthy rows in W22-W41 (`ISSUE_B.md`, "What did not match"), which contradicts the earlier finding and decision 3C-3; if the detectors are rebuilt on this frame the d3_events report-only rule needs a new decision.
7. Test block W37-W41 overlaps the locked weeks W40-W41 of the old guard (`ew.cases.folds.LockedWeeksError`); Issue B built its test block by reading those weeks outside the freeze-marker loaders (`ISSUE_B.md` choice 5), so any detector provider for it must repeat that choice or change the guard.

### 3.2 Fusion (variant A, step 2) and A+B

| item | detail |
|---|---|
| code | `src/ew/fusion/` (base `FusionData`, `Ecdf`, `Combiner`; `average`, `maximum`, `geometric_mean`, `noisy_or`, `rank_average`, `weighted_rank_average`, `calibrated_average`, `logistic`, `gradient_boosting`, `stacking`, `mlp` = 11 methods; `contest.py` `registry()`, `input_columns`, `decide_fusion`); A+B in `src/ew/predictor/a_plus_b.py` (`ranking`, score loader, part 1 / part 2); freeze in `src/ew/freeze/model_a.py`, `model_ab.py`; selection in `src/ew/contest/variants.py` |
| config | `configs/contests/fusion.yaml` (588 settings; inputs `top1`, `top3`, `top5` = best 1/3/5 detectors of each of the two detector contests), `a_plus_b.yaml`, `variants.yaml` |
| takes in | for one fold and role (train = out-of-fold scores, valid = scores of detectors fitted on the training weeks): the R1 label `y`, metric-detector scores `[n, m]`, count-detector scores `[n, l]`; scores become percentiles of the TRAINING out-of-fold distribution |
| puts out | one fused score per row; rule: a fusion beats the best single detector only with +0.02 mean ROC-AUC and better on 3 of 4 folds |
| built for | the R1 label, 4 forward folds |
| run results | smoke: 95 ok, 9 failed; probe: 52 rows, **all failed** with `FileNotFoundError: ... detector_scores/ranking.json is missing` (the detector contests had not exported scores at that scale); no winner except `winner_smoke.json`. A+B: 24 smoke ok, 3 smoke skipped; probe 38 rows (dev 23 ok + 3 failed with `KeyError` 'hidden' / 'members'; full 12 ok) |
| per-issue? | **No.** `FusionData.y` is one label; `names_metric`/`names_log` are the two detector contests. |

What would need to change: detector scores on the Issue B frame must exist first (3.1); `FusionData` must carry a label per issue (loop over `t0`-`t7`, or one fusion per issue) and the ranking of detectors must be per issue (`ranking.json` now has one list per contest); the combiner classes themselves are generic and can be reused; the fusion decision rule (+0.02 mean ROC-AUC over 4 folds, 3 of 4 better) needs a one-block version because W32-W36 is a single validation block; the success measure must be the named-ticket/hours measure.

### 3.3 What does exist for the 8 issues (B)

`src/ew/issue_b/` (17 files, 3,498 lines) + `configs/contests/issue_b.yaml` + `tests/unit/test_issue_b.py` (6 tests, pass). Rows: train 138,747 (6,607 case rows, 24,381 purged), validation 126,327 (2,477 case rows), test 121,788 (2,388 case rows; built and saved, never read by a model). Result of round 1 (validation W32-W36, from `ISSUE_B.md`): top-3 right-issue rate random forest 0.841 (CI 0.819-0.860), XGBoost 0.836, logistic regression 0.776, against own-last-3 rule 0.734, train-top-3 rule 0.674, random 3 0.405; hours saved share random forest 0.757, XGBoost 0.718, logistic 0.691 (rules 0.407, 0.367, 0.453). Measures v2 (alerts) and v3 (technician review) were written on 28 Oct 08:33 and 09:16; raw counts and ticket hours at 09:45 and 10:02. The issue rules are in `docs/eda/issues/scripts/issue_rules.py` (8 target issues, 7 excluded hardware issues).

## 4. Knowledge graph

| question | answer |
|---|---|
| code | `src/ew/explain/kg/` (15 files, 1,189 lines): `build.py` (`build_graph`, `relation_counts`, `node_counts`), `factors.py`, `symptoms.py`, `patterns.py`, `context.py` (`KGData`), `provider.py` (`KGProvider`), `nearest_cases.py`, `pattern_fix.py`, `tfidf_cases.py`, `text_classifier.py`, `most_common.py`, `random_fix.py`, `blast.py`, `contest.py`, `run.py`; config `configs/contests/kg.yaml` (186 settings, 55 Tier 1) and `configs/explain.yaml`; plan text PLAN.md section 9 |
| nodes | pc, hardware_model, operating_system, driver (name@version), app (name@version), ticket (opened day, issue type, fix class, title cut to 140 characters), issue_type, fix, symptom. Log-template nodes and the LOGGED relation are **not built** (AG6 decision 2). |
| edges (relations) | IS_MODEL, RUNS, HAS_DRIVER, HAS_APP, HAD (PC to ticket), IS_TYPE, RESOLVED_BY, PRECEDED_BY, INDICATES (symptom to issue type, with lift, support, Wilson bound), SHOWED (PC to symptom) |
| sources | registry and `profile_history.parquet` (model, OS as of the window end), `data/incoming/fleet_names/{drivers,apps}_snapshots.parquet` (seen inside the window), the R1 frame rows of the fold's training weeks (labels, window readings for symptoms), the ticket store (issue type from keyword rules `configs/labels.yaml`, fix class from the resolution rules, title) |
| how many nodes and edges | **Full-scale graph: never built (no run beyond smoke).** The one graph that exists is the smoke graph of fold W37 (`results/kg/_smoke/graph_counts.json`, 27 Oct 03:41, built on the dev frame with at most 30,000 sampled training rows): **17,313 nodes** (pc 4,177; ticket 4,669; app 6,087; driver 2,246; hardware_model 83; symptom 28; fix 11; operating_system 7; issue_type 5) and **248,419 edges** (HAS_APP 135,915; HAS_DRIVER 39,588; SHOWED 29,984; PRECEDED_BY 29,984; HAD 4,669; IS_TYPE 4,669; RESOLVED_BY 1,799; IS_MODEL 895; RUNS 895; INDICATES 21). Counts of the 10 Oct build on older data (PLAN 9.1): PCs 12,719; hardware models 213; OS 14; drivers 6,465; apps 43,004; log templates 120; tickets 6,240; issue types 10; fixes 12; symptoms 30. |
| how it retrieves similar past incidents | `nearest_cases.py`: each case is a set of items (model, OS, drivers, apps seen in the window, symptoms beyond the healthy percentile); the k training cases with the highest Jaccard similarity to the alerted PC vote for their fix (k 3 to 50; one factor type can be switched off). `pattern_fix.py`: mined single and paired symptoms ranked by lift, lift x log support, or Wilson bound. Separate from the graph: `tfidf_cases.py` (TF-IDF nearest tickets), and the retrieval/vector contests (`src/ew/explain/retrieval.py`, `vector.py`: all-MiniLM-L6-v2 embeddings, cosine search; the memory of a query is the tickets with a known fix **resolved before the query ticket was opened**). |
| uses only information before the alert day? | **Mostly yes, with one gap.** Enforced and tested (`tests/unit/test_kg.py::test_no_ticket_symptom_or_log_template_from_a_later_week_is_in_the_graph`): one graph per fold, built from case tickets whose reference rows are in the fold's training weeks (after the purge); every ticket in the graph was opened before the fold's first Monday; rewriting everything from the fold's week on does not change the graph. Model and OS are taken as of the window end; drivers and apps count only if seen inside the window that ends 3 days before the reference day; healthy cut-offs come from healthy training rows only; the query ticket is scored with its last label-1 row (state at alert time). **Not enforced:** no code in `explain/kg/` filters the training tickets by resolution time (`resolved_at`/`closed_at` do not appear there). A ticket opened before the validation Monday but resolved after it has its fix class, which is read from the close notes, in the graph. The fix classifier (`classifiers/fix_data.py`) and the retrieval contest do apply the resolved-before rule. |
| evaluation that exists | (a) Smoke only, fold W37, 20 validation tickets with a known fix: 7 settings, top-1 accuracy: TF-IDF nearest cases 0.50 (McNemar p 0.0156, beats the reference), text plus graph 0.25, graph nearest cases 0.20, most-common-fix reference 0.15, random 0.15, mined patterns 0.15, text classifier 0.15; the report says it rests on 20 tickets and claims no significance. (b) Blast-radius test, smoke fold W37 (4,360 training PCs, 841 training cases, 7,173 validation PCs, 157 validation cases): 13,640 factors, 2,684 tested, 921 significant after Benjamini-Hochberg, 259 hold within hardware model, 840 flagged and replicated, 240 within the same model; ROC-AUC of the riskiest flagged factor: hardware model only 0.659, + OS 0.668, + drivers 0.685, + apps 0.739, all 0.740, all within the same model 0.630. (c) Older data, reported in PLAN 9.9: fix suggestion right 38.7% against 19.8% for always the most common fix (W37, 10 Oct build, McNemar p = 0.003; another run 36.9% against 46.2% on 65 tickets); issue suggestion 51.2% against 54.8% for always "hardware fault"; 170 of 242 patterns kept lift above 1 on the next week. (d) K0 count: only 33 to 43 validation tickets per fold have a known fix (DECISIONS AG7 item 6). |
| for the 8 issues? | **No.** Its issue_type node and its IS_TYPE edge use the old keyword types (`configs/labels.yaml`, 5 types in the smoke graph); fix classes come from the resolution rules. Nothing links it to `docs/eda/issues/scripts/issue_rules.py`. |

What would need to change for the 8 issues, the Saturday frame and W32-W36: map each ticket to the 8 issues (`issue_rules.py`, including two-issue tickets); build the graph from Saturday rows of W22-W31 only (training block, purged rows left out) and query it for the validation Saturdays W32-W36; supply the symptoms from the 264-input frame or recompute them from the 15 readings; add the resolved-before-query rule for the fix class; decide what the graph is evaluated on (naming the right issue and its hours, not fix top-1); and replace the 4-fold McNemar rule with a single validation block. The tests (`test_kg.py`, 13 tests) use the old frame fixtures.

## 5. Docs

### 5.1 Files and dates

| file | last modified |
|---|---|
| `docs/PLAN.md` (1,366 lines; "25 Oct 2026 · Kshitiz") | 2026-10-27 03:16 |
| `docs/DECISIONS.md` (344 lines) | 2026-10-27 04:10 |
| `docs/OPEN_QUESTIONS.md` (315 lines) | 2026-10-27 03:22 |
| `docs/PARAMETERS.md` | 2026-10-27 03:16 |
| `docs/STUDIES.md` | 2026-10-27 04:12 |
| `docs/DATA_CATALOG.md` | 2026-10-26 12:38 |
| `README.md` | 2026-10-26 10:47 |

`docs/parameters/` (19 files): build_documents.py 10-27 03:14; build_fixed.py 10-26 13:03; build_inventory.py 10-27 01:17; check_fits.py 10-26 13:51; contests.csv 10-27 03:16; fit_check.csv 10-27 03:15; fixed_values.csv 10-27 03:16; fixed_values_review.csv 10-27 03:16; mismatches.md 10-27 03:16; not_built.md 10-27 03:13; plan_spec.py 10-27 03:15; review_fixed.py 10-26 15:30; rules.csv 10-27 03:16; rules_check.csv 10-27 03:16; rules_check.py 10-26 15:25; run_all.sh 10-26 15:35; seeds_and_scales.csv 10-27 03:16; settings.csv 10-27 03:16; update_plan.py 10-27 01:15.

`docs/build_log/` (newest first; times are 2026):
- 10-28 10:02 ISSUE_B_TICKET_HOURS.md/.csv; 09:45 ISSUE_B_RAW_COUNTS.md/.csv; 09:14-09:16 ISSUE_B_MEASURE_V3.md/.csv; 08:31-08:33 ISSUE_B_MEASURE_V2.md/.csv; 07:55 ISSUE_B_EXPLAINED.md (+ `ISSUE_B_EXPLAINED_scripts/`); 06:24 ISSUE_B.md
- 10-27 23:50 ISSUE_B_INPUTS.csv, ISSUE_B_INPUTS_TABLE_COVERAGE.csv; 23:49 ISSUE_B_GATE.md/.csv, ISSUE_B_SPLIT.md; 23:36 ISSUE_B_INVENTORY.md
- 10-27 05:41 READINESS.md; 04:08 READINESS_contests.md, READINESS_round_plans.txt; 04:07 READINESS_disk*.csv; 04:06 ROUNDS_BUDGET.csv, `scripts/`; 04:04 READINESS_save_check.csv; 03:12 STEP3C_10e_notes.md; 03:01 STEP3C_10f_notes.md; 02:58 FIX_EARLIER_RESULTS.md, FIX_GRID_UNION.csv; 02:57 LOCKED_BUILD_CHECK.md, STEP3C_10_notes.md; 01:14 EVENT_LOOKUP.md; 00:59 STEP3B_item2_notes.md; 00:53 STEP3B_item1_notes.md; 00:47 AG8_counts; 00:40 DELETED_GROUP_A.md; 00:09 ARCHIVE_SPACE.md
- 10-26 23:43 ROUNDS.md, ROUNDS_BUILD.md; 22:07 FUSION_SCALING.md; 22:04 WINDOW_LIMIT.md; 21:28 PREPLAN.md, PREPLAN_audit.txt, PREPLAN_doctor.txt, PREPLAN_snapshot.txt; 21:27 PREPLAN_estimate.csv; 21:08 DATA_EXPLAINED.md; 20:29 PLANNED_COMPONENTS.md; 19:31-19:32 PREPLAN_predictor_estimate.*; 19:22 SPLIT_NUMBERS.md; 19:13 TIER2_OPTIONS.md; 19:08 PLAN_COMMAND.md; 13:08 PARAM_INVENTORY.md; 12:39 AG8.md, AG8_resume.md; 03:34 AG7.md; 03:21 AG7_counts; 00:38 AG6.md; 00:13 AG6_counts
- 10-25 23:53 K0.md; 23:52 embedding_speed.md; 22:47 AG5.md; 21:35 L0.md, L0_counts; 21:18 AG4.md; 18:56 AG3.md; 17:30 AG2.md; 17:28 AG2_resume.md; 16:08 AG1_moves.csv; 16:05 AG1.md; 15:51 AG1_env.md

Other doc folders: `docs/eda/issues/` (27 files, 27 Oct 20:42 to 28 Oct 09:16; defines the 8 issues and block counts), `docs/eda/orion/` (110 files, 27 Oct 21:38-23:25), `docs/eda/linked/` (33 files, 27 Oct 20:05-20:12), `docs/eda/linked_times/` (16 files, 27 Oct 19:50-19:52), `docs/eda/step0/` (748 files, my Step 0 output, 27 Oct 13:36-20:05), `docs/mentor/` (25 files, 27 Oct 00:31), `docs/reference/` (8 files, 22-24 Oct).

### 5.2 Statements in DECISIONS.md that conflict with the current plan

The current plan: 8 issues, B first, Saturday frame, blocks W22-W31 / W32-W36 / W37-W41, success = tickets named correctly and their hours. PLAN.md and DECISIONS.md do not contain the words "Issue B", "8 issues", "W22" or "W32 block"; their last edit is 27 Oct 03:16 / 04:10, before Issue B (27 Oct 23:34).

| # | DECISIONS.md says (quoted) | current plan | conflict |
|---|---|---|---|
| 1 | Decision 9: "B is served by default. A+B replaces B if it passes the add-on rule (+0.02 mean ROC-AUC and better on 3 of 4 forward folds). A replaces the current choice only if it passes the switching rule (+0.008 and better on 3 of 4 folds). The decision is made on mean ROC-AUC over the 4 forward folds. PR-AUC and Recall@50 are reported beside it." | success = tickets named correctly and their hours | the success measure is ROC-AUC and PR-AUC on one yes/no label, over 4 folds; Issue B has one validation block and measures the right issue named (top-3, top-1) and hours saved |
| 2 | Decision 7: "Score A, B and A+B once each on W40-W41 (locked test) and once on W42-W43 (live check) after the winners are frozen." and AG8 build decision 3: "Once on W40 to W41 (locked test) and once on W42 to W43 (live check)." | test block W37-W41 | the locked test is W40-W41, not W37-W41; W37-W39 are validation folds in the old plan and part of the test block in the new one |
| 3 | AG4 decision 1: "Frame untouched. Frame R1, the window, the reference day and the 0.7832 reproduction do not change." PLAN 1: "Reference days are Saturdays for W05 to W34 and ticket days (the v6 design) for W35 to W39." | Saturday frame | the old frame mixes Saturdays (W05-W34) with ticket days (W35-W39); the new frame is Saturday for every week W22-W41 (`reference_weekday: saturday`). OQ-29 (OPEN_QUESTIONS.md, line 99): "Validation rows are one row per PC and reference day, and in the v6 design every case is referenced on its ticket day" says the old validation weeks have no Saturday rows ("Distinguishing horizons properly needs rows from the Saturday design, which the validation weeks do not have.") |
| 4 | AG8 build decision 1: freeze "fits ... on all R1 rows of W05 to W39"; project.yaml `weeks.first_training: "2026-W05"`, `forward_folds` W36-W39 | train W22-W31, validate W32-W36 | training starts at W05 and four forward folds validate; new plan trains on 10 weeks and validates on one 5-week block (W30 and W31 Saturdays purged) |
| 5 | AG3 decision 1: "Frame R1 and gate G3 use the 135 inputs" | 264 inputs (117 core + 147 event) | different input set; `RowViews.x135` is built for 135 |
| 6 | STEP 3C-3: "the d3_events counts are not label neutral; the settings with `events_source: true` are **report only**" and AG6/OQ-45 on event-ID counts | `core_events` input set uses telemetry + events + system events | `ISSUE_B.md`: events and system events cover 100% of eligible PCs in W22-W41 and show 0.0 points difference between cases and matched healthy rows; Issue B uses them as inputs |
| 7 | AG5 decision 10: detector contests are decided by "mean ROC-AUC over the 4 forward folds on the R1 label"; fusion "+0.02 over the best single detector and better on 3 of 4 folds" | tickets named correctly and hours | same as item 1 for A |
| 8 | Decision 4: "Anomaly window = the 14 days before a linked device-health ticket" and PLAN 2.4 ("keyword rules decide whether it is Orion-related") | 8 issues from `issue_rules.py`, 7 hardware issues excluded | the old target is any device-health ticket; the new target is one of 8 issues |
| 9 | Decision 2: "Work without git." and AG2 decision 6: "No git. No git commands at all" | n/a | the repository now has a git history (2 commits); the decision text was not updated |
| 10 | `configs/project.yaml run_order`: gap, window, metric_detectors, log_detectors, seq_detectors, fusion, predictor, ... ; PLAN 1: three architectures "built and compared on exactly the same rows" | B first | B (`predictor`) is 7th in the run order and `issue_b` is not in it; A and A+B are not yet rebuilt on the new rows |
| 11 | PLAN 1: "Warn the service desk, every Monday, about the company PCs that are likely to get a device-health ticket in the next 14 days" and PLAN 1 step 8: "Every Monday the 50 PCs with the highest risk: High = top 10, Elevated = next 40" (also `configs/contests/lists.yaml`: "weekly list of 50 on Mondays, 14-day horizon") | Saturday reference day; technician review use case (measure v3); tickets opened from Saturday S up to S+7 | list design and day of the week differ |

Not conflicts: Decision 3 (time budget), Decision 6 (Macs), Decision 8 (banned word), AG6 decision 2 (served pipeline uses whole-fleet sources only; Issue B respects it), AG8 decision 2 (a stored row counts only if status ok and hashes current; the 768 Issue B rows are ok and have one code hash).

## 6. Tests and audit

### 6.1 make audit

Not run through `make` (it overwrites `results/_audit.json`); its functions were run read-only today and give the same result as the file written on 28 Oct 05:27: **FAILED**, 23 contests checked, **1,238 jobs with no row** in 9 contests (table in 2.2), 0 incomplete ok rows, 0 winner-file problems, no missing counts CSV. `issue_b` is outside `run_order`; `python -m ew.issue_b audit` (28 Oct): 768 jobs expected, 768 stored, 0 missing, 0 not ok, 0 incomplete.

### 6.2 Test suite

Collected today (`pytest --collect-only`): tests/unit 1,586, tests/gates 59, tests/smoke 13, tests/toy 0 (helpers). 

Run today (28 Oct 10:06-10:30, `pytest -p no:cacheprovider`, no gate tests, `test_extended_grids.py` left out because it is run apart):

| folder | tests run | passed | failed | errors | skipped |
|---|---|---|---|---|---|
| tests/smoke | 13 | 13 | 0 | 0 | 0 |
| tests/toy | 0 (helpers only) | | | | |
| tests/unit (all files except `test_extended_grids.py`) | 1,458 | 1,412 | **34** | **11** | 1 |
| tests/gates | not run (listed in 6.3) | | | | |

Failures by file (34 failed + 11 errors): `test_score_locked.py` 10 failed + 11 errors; `test_row_hashes.py` 7; `test_rounds_engine.py` 5; `test_serving.py` 3; `test_rounds_screen.py` 2; `test_ticket_triage.py` 2; `test_code_rules.py` 1; `test_layout.py` 1; `test_rounds_end_to_end.py` 1; `test_ticket_side.py` 1; `test_variants.py` 1.

What the failures are (only some were diagnosed):
- **Caused by the run itself: free disk.** 13 tracebacks end in `ew.core.disk.DiskSpaceError: Free disk space 13.62 GB (or 13.65 GB) is below floor 15.50 GB`. The project's disk guard stops a run below 15.5 GB; this test run took free disk from 15.6 GB to 13.55 GB (pytest temp folder grew from 7.7 GB to 10 GB). The 11 errors of `test_score_locked.py` are of this kind. I deleted the two pytest temp folders created by my own runs (`pytest-326`, `pytest-327`, 2.4 GB); free disk is now 16.04 GiB. The older pytest folders (`pytest-310` 1.9 GB, `pytest-316` 5.4 GB and 7 small ones) are not mine and were left.
- **Not diagnosed, most likely the same cause:** the remaining failures in `test_row_hashes.py`, `test_rounds_*.py`, `test_serving.py` (the API test returned 503), `test_ticket_triage.py`, `test_ticket_side.py` and `test_variants.py` all start the contest engine on a temporary root. They passed in the earlier runs (1,451 passed on 28 Oct 06:2x). They need a re-run with at least 25 GB free before they can be called real failures.
- **Real, not caused by disk (2):**
  1. `test_layout.py::test_no_versioned_names_in_new_tree` lists 12 file names in `docs/eda/step0/` (`_v4`, `_v6` in the names of `dict/archive__...` and `_work/stats/archive__...` files). These are outputs of my Step 0 inventory, not of project code. Renaming or moving them fixes the test.
  2. `test_code_rules.py::test_the_older_modules_with_unused_imports_are_listed_in_a_saved_file`: `docs/build_log/AG8_counts/unused_imports_older_modules.csv` is out of date. The files `src/ew/issue_b/measure_v2.py`, `measure_v3.py`, `raw_counts.py`, `ticket_hours.py` (written 28 Oct 06:00 or later, after the last full test run) contain unused imports (first difference: `Tuple` in `measure_v2.py` line 17), and the comparison also shows `src/ew/predictor/studies.py` line 17 (`np`) listed in the CSV but no longer unused.
- The first, smaller run (`tests/smoke`, `tests/unit/test_issue_b.py`, `tests/unit/test_layout.py`): 78 passed, 1 failed (`test_layout`, item 1 above). `test_issue_b.py`: 6 passed.
- `tests/unit/test_extended_grids.py` was not run today (last: 127 passed, 2 skipped, 28 Oct).

### 6.3 Gate tests (not run: they write up to about 9 GB of temporary files)

| file | tests | last known state |
|---|---|---|
| `tests/gates/test_g1_data.py` | 6 | pass (28 Oct, ISSUE_B.md) |
| `tests/gates/test_g2_cases.py` | 14 | pass |
| `tests/gates/test_g3_reproduction.py` | 3 | pass |
| `tests/gates/test_g4_predictor.py` | 4 | pass |
| `tests/gates/test_g5_detectors.py` | 2 | 1 failure (28 Oct, ISSUE_B.md; cause not recorded there) |
| `tests/gates/test_g6_ticket_side.py` | 6 | did not complete (disk) |
| `tests/gates/test_g7_smoke_chain.py` | 5 | did not complete (disk) |
| `tests/gates/test_gate_g5.py` | 1 | did not complete (disk) |
| `tests/gates/test_gate_g6_freeze.py` | 10 | did not complete (disk) |
| `tests/gates/test_gate_g7_report.py` | 8 | did not complete (disk) |

Last complete suite before Issue B (27 Oct, READINESS.md): `make test` **1,631 passed, 3 skipped, 0 failed** (29 min). Last Issue B run (28 Oct 06:2x, ISSUE_B.md): tests/unit 1,451 passed + 1 failed (`test_layout`) + 129 run apart (`test_extended_grids.py`: 127 passed, 2 skipped); tests/smoke and tests/toy 13 passed; gates g1-g4 pass, g5 1 failure, g6-g7 not completed because free disk dropped to 14.4 GB.

## 7. Ticket data freshness (W30-W43)

Raw ticket files: `data/raw/snow/incidents/2026-Www/` (one folder per ISO week; 50 files in all, 25 files for W30-W43). "Pull date" = file modification time, which matches the pull-state files in `data/raw/snow/_pulls/` (W38-W41 states 10 Oct 11:19-11:32; Aug 26-Sep 13 state 13 Sep 19:21) and `PULL_MANIFEST_D4.csv` (`pulled_at` 25 Oct 03:53). Rows, dates and unresolved shares were read from the files themselves (opened_at, sys_updated_on, resolved_at only). The newest ticket in any file opened on 24 Oct 22:23. The ticket store (`data/store/tickets/`, built 25 Oct 05:15-05:21 from these files, 39 weekly files W05-W43) keeps the latest version of each ticket.

| week | raw file | pull date (file time) | MB | rows | opened from | opened to | newest sys_updated_on | no resolved_at |
|---|---|---|---|---|---|---|---|---|
| W30 | snow_history | 23 Oct 23:24 | 62.9 | 107,055 | 19 Jul 22:06 | 26 Jul 23:59 | 23 Oct 17:45 | 4.8% |
| W31 | snow_history | 23 Oct 23:14 | 61.7 | 103,663 | 26 Jul 22:43 | 2 Aug 23:59 | 23 Oct 17:25 | 5.0% |
| W32 | snow_history | 23 Oct 23:05 | 61.4 | 102,055 | 2 Aug 23:19 | 9 Aug 23:59 | 23 Oct 17:13 | 5.6% |
| W33 | snow_history | 23 Oct 22:55 | 61.5 | 99,660 | 9 Aug 23:39 | 16 Aug 23:59 | 23 Oct 17:23 | 5.5% |
| W34 | snow_history | 23 Oct 22:47 | 62.1 | 100,610 | 14 Aug 19:44 | 23 Aug 23:59 | 23 Oct 17:12 | 8.3% |
| W35 | snow_week_pull | **13 Sep 19:20** | 41.2 | 66,287 | 26 Aug 00:00 | 30 Aug 23:59 | 13 Sep 13:24 | 14.8% |
| W35 | snow_gap_days_2026-08-24 | 22 Oct 12:18 | 20.5 | 32,867 | 23 Aug 23:06 | 25 Aug 23:59 | 22 Oct 06:05 | 8.6% |
| W35 | snow_completeness_2026-08-26 | 24 Oct 03:19 | 10.6 | 16,728 | 25 Aug 18:07 | 26 Aug 23:59 | 23 Oct 21:37 | 9.1% |
| W36 | snow_week_pull | **13 Sep 18:07** | 65.1 | 107,643 | 31 Aug 00:00 | 6 Sep 23:59 | **13 Sep 12:34** | 17.5% |
| W37 | snow_week_pull | **13 Sep 16:28** | 58.6 | 95,150 | 7 Sep 00:00 | 13 Sep 09:50 | **13 Sep 10:49** | 33.6% |
| W37 | snow_gap_days_2026-09-13 | 22 Oct 12:18 | 5.3 | 8,616 | 12 Sep 19:39 | 13 Sep 23:59 | 22 Oct 05:59 | 13.6% |
| W38 | snow_week_pull | **10 Oct 11:30** | 62.3 | 105,267 | 13 Sep 22:28 | 20 Sep 23:59 | 10 Oct 05:25 | 12.4% |
| W39 | snow_week_pull | **10 Oct 11:32** | 63.9 | 104,564 | 20 Sep 22:58 | 27 Sep 23:59 | 10 Oct 05:41 | 15.5% |
| W40 | snow_week_pull | 10 Oct 11:28 | 87.8 | 144,225 | 27 Sep 23:39 | 4 Oct 23:59 | 10 Oct 05:40 | 26.8% |
| W40 | snow_refresh_2026-10-22 | 22 Oct 12:18 | 61.3 | 100,725 | 27 Sep 23:39 | 4 Oct 23:59 | 22 Oct 06:43 | 13.0% |
| W41 | snow_week_pull | 10 Oct 11:19 | 56.0 | 95,250 | 3 Oct 17:32 | 10 Oct 04:29 | 10 Oct 05:46 | 34.5% |
| W41 | snow_refresh_2026-10-22 | 22 Oct 12:18 | 65.0 | 110,186 | 3 Oct 17:32 | 11 Oct 23:59 | 22 Oct 06:33 | 17.1% |
| W41 | snow_refresh_2026-10-24 | 24 Oct 03:30 | 64.5 | 109,413 | 3 Oct 17:32 | 11 Oct 23:59 | 23 Oct 21:54 | 16.1% |
| W42 | snow_week_pull | 22 Oct 12:18 | 60.0 | 96,506 | 11 Oct 23:50 | 18 Oct 23:59 | 22 Oct 06:19 | 22.3% |
| W42 | snow_refresh_2026-10-24 | 24 Oct 03:38 | 59.7 | 96,506 | 11 Oct 23:50 | 18 Oct 23:59 | 23 Oct 22:06 | 19.2% |
| W43 | snow_week_pull | 22 Oct 12:18 | 28.9 | 46,931 | 18 Oct 23:53 | 21 Oct 23:59 | 22 Oct 06:24 | 38.3% |
| W43 | snow_refresh_2026-10-24 | 24 Oct 03:46 | 29.7 | 46,931 | 18 Oct 23:53 | 21 Oct 23:59 | 23 Oct 22:15 | 28.3% |
| W43 | snow_ext_2026-10-24 | 24 Oct 03:54 | 17.6 | 28,995 | 21 Oct 23:41 | 23 Oct 22:19 | 23 Oct 22:24 | 46.4% |
| W43 | snow_repull_D3_2026-10-23 | 24 Oct 20:37 | 8.7 | 14,575 | 22 Oct 23:57 | 23 Oct 23:59 | 24 Oct 15:07 | 48.8% |
| W43 | D4_tickets_2026-10-24 | 25 Oct 03:53 | 4.9 | 8,424 | 23 Oct 23:49 | 24 Oct 22:23 | 24 Oct 22:23 | 62.5% |

(25 files: W30-W34 one each, W35 three, W36 one, W37 two, W38 one, W39 one, W40 two, W41 three, W42 two, W43 five.)

State of the stored ticket weeks (store parquet, same columns):

| week | rows | newest opened | newest sys_updated_on | no resolved_at | no closed_at | state not closed/resolved/canceled |
|---|---|---|---|---|---|---|
| W30 | 107,051 | 26 Jul 23:59 | 23 Oct 17:45 | 4.8% | 1.9% | 1.5% |
| W31 | 103,664 | 2 Aug 23:59 | 23 Oct 17:25 | 5.0% | 2.0% | 1.7% |
| W32 | 102,054 | 9 Aug 23:59 | 23 Oct 17:13 | 5.6% | 2.3% | 2.0% |
| W33 | 99,663 | 16 Aug 23:59 | 23 Oct 17:23 | 5.5% | 2.3% | 1.9% |
| W34 | 100,611 | 23 Aug 23:59 | 23 Oct 17:12 | 8.3% | 5.3% | 4.8% |
| W35 | 98,672 | 30 Aug 23:59 | 23 Oct 21:37 | 11.9% | 10.0% | 8.1% |
| W36 | 107,192 | 6 Sep 23:59 | **13 Sep 12:34** | 17.5% | **26.8%** | 14.1% |
| W37 | 101,143 | 13 Sep 23:59 | 22 Oct 05:59 | 32.5% | **72.0%** | 29.2% |
| W38 | 105,263 | 20 Sep 23:59 | **10 Oct 05:25** | 12.4% | 10.3% | 8.6% |
| W39 | 104,564 | 27 Sep 23:59 | **10 Oct 05:41** | 15.5% | 15.2% | 11.9% |
| W40 | 100,725 | 4 Oct 23:59 | 22 Oct 09:36 | 13.0% | 11.6% | 9.5% |
| W41 | 110,185 | 11 Oct 23:59 | 23 Oct 21:54 | 16.1% | 15.5% | 12.4% |
| W42 | 96,506 | 18 Oct 23:59 | 23 Oct 22:06 | 19.2% | 34.8% | 15.7% |
| W43 | 85,173 | 24 Oct 22:23 | 24 Oct 22:23 | 37.0% | 76.7% | 33.9% |

Which weeks are stale (rule: the newest file that covers the week was pulled more than 12 days before the last pull on 24 Oct, so tickets that closed afterwards still look open or have no resolution time; a week is "partly stale" when only a few days of it were pulled again later):
- **Stale:** **W36** (only pull 13 Sep; no sys_updated_on after 13 Sep 12:34; 26.8% without closed_at against 5.3% in W34), **W37** (main pull 13 Sep ending at 09:50 that day; only 12-13 Sep re-pulled on 22 Oct, 72.0% without closed_at), **W38** and **W39** (10 Oct pulls, 14 days older than the 24 Oct refresh).
- **Partly stale:** **W35** (26-30 Aug pulled 13 Sep; 23-26 Aug pulled 22 and 24 Oct).
- **Fresh enough:** W30-W34 (23 Oct), W40 (22 Oct), W41 and W42 (24 Oct).
- **Incomplete by construction:** W43 (the week ends after the last pull; tickets only to 24 Oct 22:23, 37.0% unresolved), and W42 has 34.8% without closed_at because it is recent.
- Effect on Issue B: validation W32-W36 contains one stale week (W36: its hours are lower bounds, already noted in ISSUE_B_TICKET_HOURS.md section 1c: 16.9% of W36 tickets without resolved time against 3-4% in W32-W34); test W37-W41 contains three stale weeks (W37, W38, W39) and two fresh ones; live W42-W43 is recent and right-censored.
