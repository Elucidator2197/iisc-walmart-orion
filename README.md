# Orion Early Warning

Device-health early warning for a large corporate PC fleet. Every week it ranks the PCs that are most likely to get a device-health ticket in the next 7 days, and attaches to each alert the likely issue, the usual fix and the support team that normally handles it.

It uses company data only: **Orion (Tanium) device readings and event logs**, and **ServiceNow tickets**.

> **This repository contains no data.** No device telemetry, tickets, scores, trained models or reports are published; the rows carry device identifiers and ticket text. The schema, the definitions and the layout the code expects are documented in [docs/DATA.md](docs/DATA.md).

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Repository layout](#repository-layout)
- [Setup](#setup)
- [Running it](#running-it)
- [Configuration](#configuration)
- [Tests](#tests)
- [Privacy and safety rules](#privacy-and-safety-rules)
- [Documentation map](#documentation-map)
- [Project status and history](#project-status-and-history)

## What it does

Orion collects daily readings from every PC (performance score, CPU, memory, disk, uptime, event and crash counts, battery, drivers, network and more). ServiceNow holds the tickets users raise. A ticket names its PC only inside its text and fields, so tickets are first linked to PCs; the rest of the system learns which readings precede a ticket.

Each Saturday the system scores every eligible PC for **8 issues**:

| # | Issue |
|---|---|
| 1 | Slow / unresponsive |
| 2 | Freezing / hanging |
| 3 | Crash / blue screen / restart |
| 4 | Boot / power |
| 5 | Disk space / storage |
| 6 | Driver reinstall |
| 7 | Wi-Fi |
| 8 | Battery / charger |

A PC is a positive example for an issue when a ticket of that issue opens for it in `[Saturday, Saturday + 7 days)`. An issue the PC already has open is never offered again.

The project asks three research questions (see [docs/PLAN.md](docs/PLAN.md)):

1. **RQ1.** Can anomaly detection on event logs find PCs that are heading for a problem?
2. **RQ2.** Does fusing log signals and metric signals work better than either alone?
3. **RQ3.** Can a small knowledge graph explain an alert (likely issue, usual fix, other PCs with the same cause)?

## How it works

```
Orion daily tables                                   registry, ticket history
            |                                                   |
            v                                                   v
  input builder (frame_v3b)  ----------------------------->  profile, history, presence
  (43-day window ending the day before the Saturday)
            |
            v
  ONE model per issue (8 issues, XGBoost)
            |
            v
  calibration (isotonic, per issue)
            |
            v
  ONE weekly Saturday list for the whole fleet:
  PCs ranked by their highest calibrated chance over the issues
            |
            v
  every alert carries the likely fix and the team  ->  stage 2: what to do
```

### Stage 1: the early warning

- **Population.** A PC gets a row for a Saturday when it has at least 7 days with readings in the 43-day window that ends the day before. Rows are built by `frame_v3b`.
- **Inputs.** About 900 numbers per PC and Saturday, in six groups: CORE (daily telemetry, each summarised several ways), EVENTS (Orion events and event-log entries), NEW (battery, disk health, Wi-Fi, network adapters, application crashes, drivers, GPU and others), PRESENCE (the most common installed applications and drivers), PROFILE (hardware model, OS class, age) and HISTORY (the PC's own earlier tickets). The groups are defined in [docs/build_log/DATA_DESCRIPTION_V1.md](docs/build_log/DATA_DESCRIPTION_V1.md).
- **Model.** One binary XGBoost model per issue, trained on healthy rows against case rows, then calibrated with isotonic regression on out-of-fold scores.
- **List.** Every eligible PC is ranked by its highest calibrated chance over the issues. The list is cut at a share of the fleet (0.25%, 1% or 5%).
- **Noise.** Five seeds give the spread; any claimed gain or loss is judged against it.

### Stage 2: what to do with an alert or a ticket

- **Fix type and team** from a knowledge graph (fix types taken from ticket close notes, plus the support team) with a learned ranker and PageRank.
- **Triage at ticket time** (switch `I1`): team and fix type from what is known when the ticket opens: its text, the PC profile, the last 7 days of readings and past tickets.
- **Reasons**: per-issue explanations and a SHAP view of why an alert fired; a problems-fixed report (switch `I7`).
- **Dashboard**: a view-only Streamlit app; PCs are shown as "PC &lt;rank&gt;", never by name.

### Architectures compared

The project builds and compares three ways to produce the risk score on exactly the same rows, with the winner chosen by a rule written before any run:

- **Direct (B):** learn the ticket label straight from the readings. This is the setup described above and the one served.
- **Detect then fuse (A):** metric and log detectors learn what normal looks like, and their scores are fused.
- **Mixed (A+B):** the direct model with the detector scores added as extra inputs.

Many further studies (daily scoring, event-sequence models, link variants, knowledge-graph variants, wide algorithm searches) are indexed in [docs/STUDIES.md](docs/STUDIES.md); [docs/DECISIONS.md](docs/DECISIONS.md) records what was adopted and why.

## Repository layout

| path | what is in it |
|---|---|
| `src/ew/` | the pipeline package (about 40 sub-packages, one per step or contest) |
| `src/ew/frame_v3b/` | input builder: readings, profile, history, presence, labels |
| `src/ew/direct/`, `src/ew/improve/` | the direct model, calibration, weekly lists and the switchable improvements |
| `src/ew/detectors/`, `src/ew/fusion/`, `src/ew/mixed/` | architecture A and A+B: detectors and score fusion |
| `src/ew/kg/`, `src/ew/kg_v2/`, `src/ew/explain/` | knowledge graph, embeddings and vector index, SHAP reasons |
| `src/ew/triage/`, `src/ew/classifiers/` | ticket-text triage, label and fix classifiers |
| `src/ew/cases/`, `src/ew/data/`, `src/ew/vpn/` | cases and folds, the store build and checks, the pulls from BigQuery and ServiceNow |
| `src/ew/contest/`, `src/ew/rounds/`, `src/ew/orchestrate/` | the contest engine, staged search rounds and the command runner |
| `src/ew/evaluation/`, `src/ew/report/` | measures, significance tests, privacy scan, tables and figures |
| `src/ew/serving/` | read-only API and prediction from a frozen model |
| `src/ew/algos/` | plug-in registry of algorithms |
| `src/dashboard/`, `app/dashboard/` | dashboard cache builders and the Streamlit app |
| `configs/` | every setting, as YAML (contests, rounds, frame, privacy, improvements, ...) |
| `tests/` | unit, gate, smoke and toy-data tests, with synthetic fixtures |
| `docs/` | plan, decisions, parameters, studies, results, and the data schema and definitions |
| `docs/build_log/`, `docs/eda/` | the step-by-step build record with its scripts, and the exploratory data analysis |
| `docs/parameters/`, `docs/mentor/`, `docs/dashboard_design/` | parameter tables, mentor summaries, dashboard design mockups |
| `reports/` | aggregate tables and notes of the study runs (no row-level data) |
| `dashboard_site/` | the static dashboard website (code only; its data files are not published) |
| `Makefile` | one command per step |

## Setup

Python 3.13. The Makefile expects a virtual environment at `.venv` and does not install anything itself.

```
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt -c requirements.lock.txt
make setup        # environment check and unit tests
```

Main dependencies: pandas, pyarrow, scikit-learn, XGBoost, LightGBM, CatBoost, PyTorch, SHAP, sentence-transformers, qdrant-client, hnswlib, networkx, pyod, Streamlit. The full pinned list is in `requirements.lock.txt`.

## Running it

Everything below needs the data store described in [docs/DATA.md](docs/DATA.md), except `make setup` and `make test`. Every command sets `PYTHONPATH=src`.

```
make setup                # environment check and unit tests
make smoke                # the whole chain on a 1 percent slice (gate G4); proves the code runs, never a result
make plan                 # timing probe and estimated hours (a full-data job: start it yourself)
make run TIER=1           # the full run in run_order, resumable, caffeinate -i
make run TIER=2           # the rest of the grids, then the matched sequence detectors
make freeze               # gate G6: fit the models and write models/ with a sha256 manifest and the freeze marker
make score-locked         # score the locked weeks once; a second call is refused
make report               # audit, then tables, figures and docs/RESULTS.md from results/ only (gate G7)
make docs                 # docs/STUDIES.md and docs/DATA_CATALOG.md from the contest files and the store schemas
make privacy              # counts of names, serials, ticket numbers, addresses, tokens and paths in reports/ and docs/
make snapshot NAME=AG8    # dated copy of src/, configs/ and tests/ in _snapshots/
```

Staged search rounds (each prints what it will run first, sets no time limit, and resumes when run again):

```
make round0               # window and warning-gap studies, learning curve, reference reproduction
make round1 K=8           # all settings, K most recent weeks, dev scale   (then: make screen1)
make round2 K=8           # survivors of R1, 2K weeks                      (then: make screen2)
make round3               # survivors of R2, all weeks, four folds
make round4               # finalists at full scale; the winners
```

Add `DRY=1` to any round target to print its plan and run nothing. Other helpers: `make status` (per contest: done, total, failed, free disk), `make doctor` (failed and missing runs), `make audit` (fails if anything is not saved), `make test`.

API and dashboard (both read `results/` and `models/` only; a view with no data says "not computed yet"):

```
PYTHONPATH=src .venv/bin/python -m ew.serving.api --port 8765      # read-only API on 127.0.0.1; --check serves every endpoint once
.venv/bin/streamlit run app/dashboard/app.py --server.headless true
```

## Configuration

All settings live in `configs/` as YAML; nothing is hard-coded in the scripts. Some that matter most:

| file | controls |
|---|---|
| `project.yaml` | project settings and `run_order` (what `make plan` prints) |
| `frame.yaml`, `input_sets.yaml`, `labels.yaml` | the rows, the input groups and the issue labels |
| `improvements.yaml` | the switchable improvements (`I1` triage and `I7` report on, `I8` off) |
| `alert_tiers.yaml`, `explain.yaml` | alert tiers and explanations |
| `rounds.yaml`, `contests/`, `experiments/` | the staged search and every contest grid |
| `freeze.yaml`, `final_setup.yaml` | the freeze gate and the frozen setup |
| `privacy.yaml` | what the privacy scan looks for and what is never shared |
| `data.yaml`, `catalog.yaml` | data sources, readings, cleaning rules |

`configs/local.yaml` (machine-local values) is git-ignored and not published; credentials are never in the code or the configs.

## Tests

```
make test                 # PYTHONPATH=src:. pytest -q tests
```

A test never starts `plan`, `smoke`, `run`, `freeze`, `score-locked`, `report`, `docs` or `privacy-scan` on the real folders; it uses a temporary root (`EW_ROOT`). Test fixtures use synthetic values only.

## Privacy and safety rules

- **No identifiers in outputs.** PCs are keyed by a salted hash. The salt is read from the environment or a git-ignored file, never from the code. The ticket-to-PC name map stays private.
- **Counts-only privacy scan.** `make privacy` counts device names, serials, ticket numbers, personal values, e-mail/IP/MAC addresses, tokens and absolute paths in `reports/` and `docs/`; it never prints or saves a value.
- **Locked weeks.** The last weeks of data are locked. Files of locked weeks are not opened before the freeze marker exists, and the locked scoring runs once (a second call is refused).
- **Reports from stored results only.** Every table and figure comes from stored result rows whose code, config and frame hashes are current; no number is typed by hand (gate G7).
- **Credentials by name only.** ServiceNow headers come from `$ORION_SNOW_HEADERS` or a git-ignored secret file; BigQuery uses Google application default credentials.
- **Published repository.** Only code, configs, tests and the data schema and definition docs are tracked; see `.gitignore`.

## Documentation map

| file | what it answers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | the short description of how the current system is built |
| [docs/PLAN.md](docs/PLAN.md) | the complete project plan: goal, research questions, data, algorithms, evaluation (parts are superseded; see DECISIONS) |
| [docs/DECISIONS.md](docs/DECISIONS.md) | every numbered decision and the answer used |
| [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md) | questions still open |
| [docs/PARAMETERS.md](docs/PARAMETERS.md) | every parameter and its value |
| [docs/STUDIES.md](docs/STUDIES.md) | every study: question, method, result, decision |
| [docs/RESULTS.md](docs/RESULTS.md) | the results report built from stored rows (items not yet built are marked) |
| [docs/DATA.md](docs/DATA.md) | where the schema and definitions are, and the store layout |
| [docs/DATA_CATALOG.md](docs/DATA_CATALOG.md) | tables, columns, types and fill rates (no values) |
| [docs/build_log/DATA_DESCRIPTION_V1.md](docs/build_log/DATA_DESCRIPTION_V1.md) | what the data is, how it is collected, normal values, data quality |
| [docs/reference/](docs/reference) | raw-source catalogue, label rules, splits, assumptions |

## Project status and history

This is a research and thesis project. It was built in numbered steps, each a self-contained package under `src/ew/` with its own contest file in `configs/`; earlier steps are kept rather than edited, so the code shows how the design changed. The plan was written first and then revised: [docs/PLAN.md](docs/PLAN.md) describes the original design (a Monday top-50 list for a 14-day horizon), and the current system (a weekly Saturday list for a 7-day horizon, one model per issue) is the one in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DECISIONS.md](docs/DECISIONS.md). Where documents disagree, `DECISIONS.md` and `ARCHITECTURE.md` win.

`docs/build_log/` holds the step-by-step record of that work (one note and its scripts per step), `docs/eda/` the exploratory analysis, and `reports/` the aggregate tables of the study runs. Only files that passed the project's privacy scan and a manual filter are published; see [What is not published](#what-is-not-published). Reproducing the results needs the private data store.

### What is not published

- **All data and data derivatives:** `data/`, `results/`, `models/` and every parquet, npy, npz, joblib, pickle and jsonl file.
- **Row-level tables:** any CSV with identifier-style columns or thousands of rows, the per-week alert lists behind the dashboard site (`dashboard_site/data/`), and the dashboard-site and report HTML/JS that embed rows.
- **Images and PDFs** (figures, the thesis PDF): they cannot be scanned for identifiers. Markdown that links to them shows a broken image.
- **Files the privacy scan flagged** (device names, ticket numbers, the login name, absolute paths), run logs, `.secrets/`, `_archive/` and `_snapshots/`.

Because of this, some build-log notes mention files or figures that are not in the repository.
