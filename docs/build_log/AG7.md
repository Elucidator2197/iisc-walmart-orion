# AG7 build log: runner commands, smoke chain, serving and dashboard

AG7 started with the full test suite (443 passed) and built nothing until it was green (decision 6). The AG6 decisions 1 to 5 were done first (below), then the AG7 task.

## AG6 decisions carried out
1. **Sequence detectors (OQ-44).** Healthy rows matched to case rows on the exact number of text days (`ew/detectors/log/text_matched.py`, `results/eda/log_text_matched.csv`): gap 0 in every week by construction, at least 98.7% of the case rows kept (OQ-52). The detectors may run, reported as "restricted, matched, not served" (`seq_detectors.yaml`, `RestrictedProvider(matched=True)`); they are never served. Not run at scale.
2. **Event-ID counts (OQ-45).** Normal numeric inputs, no missing-flag; the contest scores only rows that have counts. Sensitivity check `ew/detectors/log/counts_sensitivity.py` (all rows against rows with counts, from the stored predictions; stop if the winner changes or a score moves by more than 0.006) writes `results/eda/log_counts_sensitivity.csv` (and `_smoke`). Run on the smoke results by the chain; the real check is part of the user's full run.
3. **Index study (OQ-48).** hnswlib in process (`ew/explain/hnsw_index.py`), pinned `hnswlib==0.8.0` in requirements.txt but NOT installed here (OQ-51), so the study rows are skipped with that reason; the Qdrant server entry is "not measured". The embedded-Qdrant recall is no longer reported.
4. **Driver/app gap** (3.7 points) and the other limits are in the gaps table of PLAN section 13. 5. **Knowledge-graph report** states the n (33 to 43 tickets per fold) beside the results and claims no significance (`run_kg`).

## Built
- `src/ew/orchestrate/`: `steps.py` (recipes of every `run_order` entry), `smoke.py`, `plan.py` (probe, line fit, estimate, trim order, `_trim.json`), `run_all.py`, `status.py`, `doctor.py`, `audit.py`, `progress.py`; `python -m ew smoke | plan | run --tier N | status | doctor | audit`, Makefile targets (`run` under `caffeinate -i`, `report` runs the audit first).
- Engine: `Candidate.unavailable()` and `Skip` (a job the data cannot judge is stored as `skipped` with `not judged: ...`); `read_rows()` (a reader that writes nothing); scale-aware paths (`EW_SCORES_SCOPE=smoke`, `results/kg/_smoke/`).
- `configs/project.yaml`: `run_order`, `plan`, smoke fold W39. Contest configs: predictor smoke folds W38 and W39, calibration and lists W39, add-ons `smoke_group`, toy smoke folds.
- Serving: `src/ew/serving/` (version, pipeline, predict, api; read-only API; `feedback.py` stays in the archive). Dashboard: `app/dashboard/` rebuilt on results/ and models/ with nine views; a view without data says "not computed yet" (the old dashboard is copied to `_archive/AG7_dashboard_old/`).
- Fixes found on the way: variant frames were rebuilt on every run (saved as `frame_frame.parquet`, looked up as `frame.parquet`); the results guard no longer needs an empty `results/`.

## Smoke chain (gate G4)
`make smoke` finished with no failed contest. The run below (4th run of the chain, with every contest recomputed after a code change) took the total in the last line; its console lines are saved in `docs/build_log/AG7_counts/smoke_run_4.txt` (runs 2, 3 and 5 beside it; run 5 only resumed stored jobs). `results/_smoke.json` holds the last run and `results/_smoke_runs.jsonl` the runs from now on.

| contest | state | seconds |
|---|---|---|
| gap | done | 4.5 |
| window | done | 4.3 |
| metric_detectors | done | 52.3 |
| log_detectors | done | 66.3 |
| seq_detectors | done | 86.3 |
| fusion | done | 1.2 |
| predictor | done | 17.4 |
| addons | done | 4.2 |
| learning_curve | done | 4.1 |
| a_plus_b | done | 1.7 |
| calibration | done | 1.1 |
| lists | done | 1.5 |
| macs | done | 0.1 |
| extras | done | 1.6 |
| label_classifier | done | 5.6 |
| fix_classifier | done | 32.5 |
| issue_type | done | 46.3 |
| vectordb | done | 0.2 |
| retrieval | done | 7.4 |
| duplicates | done | 9.7 |
| kg | done | 149.2 |
| variants | skipped | 0.0 |

smoke: 497.8 s (within the 30-minute limit); failed: none

The frame builds of the studies and of the Mac slice were already cached in this run. A cold chain adds the builds measured in the first runs (about 4 minutes for the gap variant, 3 to 4 for the window variant, about 4 for the Mac slice): about 20 minutes in all, still under 30 (derived from those measurements, not re-run cold).

## Tests
Full suite at the end: 487 passed, 1 skipped (the hnswlib test, until the package is installed), 12 minutes 29 seconds. New: `test_orchestrate.py` (plan arithmetic and trim order as hand examples, probe on a toy contest, run loop, status, doctor, audit, Skip, smoke settings), `test_serving.py` (API, served variant, manifest guard, every dashboard view on empty and on toy results), `test_counts_sensitivity.py`, the gate `test_g7_smoke_chain.py` (smoke results complete, the audit finds nothing missing at smoke scale, the API answers every endpoint and as a process, the dashboard starts headless and every view renders on the smoke results), `test_cli.py` (the AG7 commands are checked with `--help` only).

## State of `make audit` and `make doctor` at the end
Smoke scale: complete for every contest (the gate test checks it). Whole `results/`: `make audit` FAILS, because of the accidental probe: gap, window, metric_detectors, log_detectors, seq_detectors and fusion have a few dev or full rows and the rest of their grid is missing (816 jobs listed by `make doctor`), and 16 failed fusion rows from the probe (no detector score files existed at those scales). That is what a half-run looks like; `make run` fills it. `make report` therefore refuses to start, as designed.

## Not done, and why
- `make plan` and `make run` were not run on the full data (the prompt reserves them for the user); the time table of the plan is still unmeasured (OQ-54). An accidental partial probe did run (OQ-57), see below.
- hnswlib is not installed (OQ-51); the sequence detectors, the real index study and every full-scale result wait for the full run.
- `variants` (AG8): reported as not built. Freeze, the report body and the served-variant file are AG8.
- The served variant is B until AG8 writes `results/variants/winner.json`; reasons need a frozen model (`models/`), so the API says "not computed yet" for them.

## The accidental probe (OQ-57)
The old CLI test ran `ew plan` and `ew smoke` once the commands were real, during a full-suite run. I stopped the processes after about 35 minutes of real probe jobs. They left ordinary stage-0 rows at dev and full scale for gap, window, the detector contests, fusion (failed: no score files) and part of the predictor; nothing was deleted. `make audit` therefore fails for those scales until `make run` fills the gaps, which is the audit working as designed. The test no longer runs any runner command.

## Open questions
OQ-51 to OQ-57 in docs/OPEN_QUESTIONS.md.

## What the next prompt (AG8) needs
Your call on OQ-44/52 (run the matched sequence detectors or not) and OQ-51 (install hnswlib); then `make plan`, `make run TIER=1`, `make audit`. AG8 writes the report body, the freeze (models/, manifests), the variants contest and `results/variants/winner.json`.
