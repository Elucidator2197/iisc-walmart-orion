# Orion Early Warning

Device-health early warning for the Walmart fleet. Predicts Orion-related tickets 14 days ahead. **This repository has no data** (see docs/DATA.md for the schema, the definitions and the layout the code expects). Spec: docs/PLAN.md. Decisions: docs/DECISIONS.md. Open questions: docs/OPEN_QUESTIONS.md.

## How to run

```
make setup                # environment check and unit tests (the virtual environment .venv must exist; run nothing outside it)
make smoke                # the whole chain on a 1 percent slice (gate G4); the numbers only show that the code runs, never a result
make plan                 # timing probe and estimated hours (a full-data job: start it yourself)
make run TIER=1           # the full run in run_order, resumable, caffeinate -i; stage 1 on the dev scale, finalists, stage 2 on the full scale
make run TIER=2           # the rest of the grids, then the matched sequence detectors ("restricted, matched, not served")
make freeze               # gate G6: fit A, B and A+B on W05-W39, write models/ with a sha256 manifest and the freeze marker that unlocks W40-W43
make score-locked         # score once on W40-W41 and once on W42-W43; a second call is refused
make report               # audit, then tables, figures, docs/RESULTS.md, docs/STUDIES.md, docs/DATA_CATALOG.md from results/ only (gate G7)
make privacy              # count names, serials, ticket numbers, addresses, tokens and absolute paths in reports/ and docs/ (counts only)
make snapshot NAME=AG8    # dated copy of src/, configs/, tests/ in _snapshots/
```

Also: `make status` (per contest: done, total, failed, free disk), `make doctor` (failed and missing runs), `make audit` (fails if anything is not saved), `make docs`, `make test`.
Every command has `PYTHONPATH=src`. A test never starts `plan`, `smoke`, `run`, `freeze`, `score-locked`, `report`, `docs` or `privacy-scan` on the real folders: it uses a temporary root (`EW_ROOT`).

API and dashboard (read results/ and models/ only; a view with no data says "not computed yet"):

```
PYTHONPATH=src .venv/bin/python -m ew.serving.api --port 8765      # read-only API on 127.0.0.1; --check serves every endpoint once
.venv/bin/streamlit run app/dashboard/app.py --server.headless true
```
