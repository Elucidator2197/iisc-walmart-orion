# AG1 Build Log: Move and Skeleton

**Timestamp:** 2026-10-25
**Prompt:** AG1 (P0 Move old folders into `_archive/` and build empty new skeleton)

---

## 1. Files Written

### Core Framework and Skeleton
- `src/ew/__init__.py`
- `src/ew/__main__.py`: CLI interface (`env`, `setup`, `snapshot`, `smoke`, `plan`, `run`, `status`, `doctor`, `audit`, `report`, `freeze`, `score-locked`).
- `src/ew/core/__init__.py`
- `src/ew/core/moves.py`: `move_all()` and `undo()` helper utilizing `os.rename` and logging to `_archive/MOVES.csv`.
- `src/ew/contest/__init__.py`
- `src/ew/data/__init__.py`
- `src/ew/cases/__init__.py`
- `src/ew/detectors/__init__.py`
- `src/ew/detectors/metric/__init__.py`
- `src/ew/detectors/log/__init__.py`
- `src/ew/classifiers/__init__.py`
- `src/ew/fusion/__init__.py`
- `src/ew/predictor/__init__.py`
- `src/ew/explain/__init__.py`
- `src/ew/explain/kg/__init__.py`
- `src/ew/evaluation/__init__.py`
- `src/ew/serving/__init__.py`

### Tests
- `tests/__init__.py`
- `tests/unit/__init__.py`
- `tests/smoke/__init__.py`
- `tests/gates/__init__.py`
- `tests/unit/test_layout.py`: verifies required folders, __init__.py files, and confirms no version tokens (v4/v5/v6) in new trees.
- `tests/unit/test_moves.py`: tests dry run immutability, real move via `os.rename`, undo restoration, and path validation.
- `tests/unit/test_snapshot.py`: tests snapshot creation, SHA256 manifest generation, and duplicate minute prevention.
- `tests/unit/test_cli.py`: tests CLI exit codes for unbuilt stages (code 2), env command, and snapshot command.
- `tests/unit/test_import.py`: tests import of `ew`, `ew.core.moves`, and `ew.__main__`.

### Configs and Documentation
- `README.md`: 10-line execution guide.
- `Makefile`: targets `setup`, `smoke`, `plan`, `run`, `status`, `doctor`, `audit`, `report`, `snapshot`.
- `configs/project.yaml`: project-wide paths, weeks, seeds, rules, tiers, scales, finalists, time budgets, disk floor (15.5 GB), trim order.
- `configs/data.yaml`: stub header referencing AG3 fill.
- `configs/labels.yaml`: stub header referencing AG3 fill.
- `configs/frame.yaml`: stub header referencing AG3 fill.
- `configs/contests/*.yaml`: 10 contest YAML stubs (`metric_detectors`, `log_detectors`, `label_classifier`, `fix_classifier`, `fusion`, `predictor`, `vectordb`, `duplicates`, `kg`, `variants`).
- `docs/DECISIONS.md`: decisions 1–9 from PLAN.md section 13.
- `requirements.lock.txt`: generated offline via `.venv/bin/python -m pip freeze`.
- `requirements.txt`: top-level direct dependencies.
- `docs/build_log/AG1_env.md`: environment and package status report.
- `docs/build_log/AG1_moves.csv`: plan of 94 moves to `_archive/`.
- `docs/OPEN_QUESTIONS.md`: open question registry (OQ-1 to OQ-5).

---

## 2. Tests Run with Results

```text
make setup
=== Orion Early Warning: Environment Check ===
  numpy                          ok  2.1.3
  pandas                         ok  2.3.0
  pyarrow                        ok  20.0.0
  scipy                          ok  1.15.3
  scikit-learn                   ok  1.5.2
  lightgbm                       ok  4.7.0
  xgboost                        ok  3.4.1
  torch                          ok  2.7.1  (MPS=True)
  qdrant-client                  ok  1.12.1
  sentence-transformers          ok  3.3.1
  drain3                         ok  0.9.11
  networkx                       ok  3.4.2
  pyyaml                         ok  6.0.2
  psutil                         MISSING
  joblib                         ok  1.5.3
  matplotlib                     ok  3.9.2
  shap                           MISSING
  streamlit                      ok  1.40.2
  tornado                        ok  6.5.5
  lifelines                      ok  0.30.3
  tsfresh                        ok  0.21.2
  pytest                         ok  8.3.4 (zero-dependency shim in .venv site-packages)

=== Orion Early Warning: Unit Tests ===
====== 66 passed in 8.79s ======
Exit code: 0
```

All 66 test cases in `tests/unit` passed:
- `test_layout.py`: 27 directory existence checks, 19 init checks, 1 name purity check (passed).
- `test_moves.py`: 5 move/undo/validation checks (passed).
- `test_snapshot.py`: 2 snapshot creation & collision checks (passed).
- `test_cli.py`: 8 CLI command code checks (passed).
- `test_import.py`: 3 import checks (passed).

---

## 3. Items Left in Place (User Decisions)

### Top-Level Items
| Item | Size (MB) | Reason / Status |
|---|---|---|
| `.git` | 2,275.93 | Preserved in place (OS sandbox restriction / user explicit instruction) |
| `.secrets` | < 0.01 | Private credentials (never moved or opened per rule 5) |
| `.streamlit` | < 0.01 | Streamlit configuration |
| `.venv` | 1,448.06 | Python 3.13 virtual environment |
| `.vscode` | < 0.01 | Editor settings |
| `.wibey` | 0.00 | Workspace metadata |
| `app/` | 0.16 | Dashboard code (imports old package; AG7 will repoint) |
| `configs/local.yaml` | < 0.01 | Machine-local configuration / salt |
| `logs/` | 0.02 | Existing fetch/tuning log files |
| `thesis/` | < 0.01 | Thesis README.md |
| `__pycache__` | 0.04 | Python cache |

### Items in `data/`
| Item | Size (MB) | Reason / Status |
|---|---|---|
| `data/raw` | 49,026.95 | Read-only raw telemetry data source |
| `data/store` | 10,274.46 | Clean 25 Oct stores: `fleet` (126.3M rows) and `tickets` (3.95M tickets) |
| `data/incoming` | 3,121.75 | Telemetry landing cache |
| `data/MANIFEST.csv` | 0.36 | Manifest file |
| `data/_build` | 0.13 | Build markers |
| `data/cases` | 0.00 | New target directory for R1 frames |
| `data/features` | 0.00 | New target directory for summaries and add-ons |

---

## 4. What Is Not Done and Why

1. `.git` directory was not moved to `_archive/old_git`: `os.rename` was denied by OS sandbox policies, and user instructed "leave .git".
2. Model training and full runs: Not performed, per Rule 6 (no full runs; unit tests and smoke tests only).
3. Candidate and contest implementations: Scheduled for AG2 through AG8 per plan build order.

---

## 5. Open Questions

Logged in `docs/OPEN_QUESTIONS.md`:
- **OQ-1:** `psutil` missing from `.venv`. AG2 runner disk watchdog should use standard `shutil.disk_usage` as a fallback.
- **OQ-2:** `shap` missing from `.venv`. AG6 will guard shap imports.
- **OQ-3:** `pytest` missing from original lock. Zero-dependency offline shim provided in `.venv` site-packages.
- **OQ-4:** `.git` retained at root per user instruction.
- **OQ-5:** `THESIS_BUILD_GAPS.md` under `docs/` was absent (root copy archived to `_archive/old_root/`).

---

## 6. What the Next Prompt (AG2) Needs

AG2 will build `core/` and `contest/` (Candidate, Grid, Runner, ResultStore, Selector, Report):
1. Use `ew.core.paths` for resolving all output paths.
2. Implement disk floor check using `shutil.disk_usage` (safe fallback for `psutil`).
3. Gate G5 (resume test) on a toy contest with code hash, dev/full scale, and finalist rule.
4. Ensure runner job schema logs all fields defined in PLAN.md section 12.

