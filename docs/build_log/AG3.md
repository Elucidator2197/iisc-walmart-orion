# AG3: data and cases, and frame R1 reproduced — 25 Oct 2026

Applied first (AG2 decisions): `make test` target and README line; every job's predictions saved as zstd parquet; reference setting on top of the cap of 4; 17:29 AG2 snapshot marked superseded; no git commands; `tests/unit/test_results_guard.py` plus a session-end hook fail any run that leaves a file in the real `results/` (all in `docs/DECISIONS.md`).

## Result
| Gate | Result |
|---|---|
| G1 data | pass. Raw files and store agree on 126,382,143 PC-days and 3,954,917 tickets; the only difference is +36 tickets on 24 Oct. Data gate D1 to D6 all pass. |
| G2 cases | pass. Frame R1: 485,056 rows, 9,636 cases; fold sizes equal the plan table; 17,065 W34 rows purged from the W36 fold; all seven no-leak tests pass. |
| G3 reproduction | pass. Folds 0.77359, 0.76697, 0.79609, 0.79602 (reference 0.7736, 0.7670, 0.7961, 0.7960); mean 0.78317 against 0.7832 (difference -0.00003, tolerance 0.006). One run of about 7 minutes (96 to 103 s a fold). |

**New frame against the old frame** (`data/cases/frame_comparison_R1.csv`): 485,056 keys in both, 0 only in one, 0 label, weight, week, part or purge differences, 0 differences in the NaN pattern of the inputs, largest difference of any of the 135 inputs 0.0. Nothing is hidden: every measure is in that CSV.

## Files written
- configs: `data.yaml`, `labels.yaml`, `frame.yaml` (values machine-copied from `configs_old/`, each section named), `contests/g3_reproduction.yaml`.
- `src/ew/core`: `paths.py` (data, cases, gate, freeze marker, EDA paths; `EW_DATA_ROOT`), `config.py` (`load_section`).
- `src/ew/data`: `build_store.py`, `build_tickets.py`, `checks.py`, `cleaning.py`, `eda.py`, `gate.py`. `ew run data --gate` in `__main__.py`.
- `src/ew/cases`: `link.py`, `labels.py`, `frame.py`, `folds.py`, `features.py`, `addons.py` (18 groups), `provider.py`, `compare.py`, `reproduce.py`.
- tests: `tests/unit/test_cases_*.py`, `test_data_build.py`, `test_data_gate.py`, `test_results_guard.py`; `tests/gates/test_g1_data.py`, `test_g2_cases.py`, `test_g3_reproduction.py`; `tests/fixtures/` (tiny store and raw tree).
- outputs: `data/cases/` (frame R1 at three scales, counts CSVs, `frame_hashes.json`, `folds.json`, comparison, G3 rows and predictions), `data/_build/` (`data_gate.json`, `cleaning_log.csv`, `checks_AG3/`), `reports/eda/` (8 outputs, README).

## Tests run
`make test`: 257 passed, 0 failed (about 95 s once the check and G3 results are saved). Unit: window arithmetic, nine summaries on hand-worked numbers, purge, four link rules, label rules, donor fill, dev is a subset of full, hash stability, locked weeks, store builders on a tiny raw tree, gate refusal, EDA. `results/` is empty after the run.
G1 reuses the saved check tables when they belong to the current stores (hash of the build records); `EW_RECHECK=1` recomputes (225 s). G3 reads the saved run when it belongs to the current frame hash; `EW_RERUN_G3=1` reruns it.

## Also checked on the real data
- Ported label rules (v4 and v5) and the four link rules reproduce the stored columns: 15,000 and 20,000 tickets sampled, 0 differences.
- Cleaning counts: 6,227 impossible days recomputed exactly; 0 in the new store; 9 ambiguous PCs; 52,698 retired PCs flagged; 15,852 tickets carry a junk serial (no documented count).
- Add-on groups: all 18 run on real rows; the first two unit tests show they read only days up to the window end.

## Not done and why
- Real stores were not rebuilt (flag refused). Parts of the 25 Oct build are not ported (OQ-17).
- Add-on contest and the top-k pool ranking belong to a later prompt; only the group inputs are built.
- Pre-final frame files from the first build are in `_archive/AG3_prefinal/`; a mistaken write into `data/store/` was moved to `_archive/AG3_misplaced/` (OQ-25).

## Open questions
OQ-17 to OQ-25 in `docs/OPEN_QUESTIONS.md`.

## What the next prompt (AG4) needs
`FrameProvider` (`get(scale, fold, variant)` returns train and validation tables with the 135 inputs, `label`, `weight`, `pc_key`, `ref_day`); `FrameSettings` for variants; `ew.cases.features.DonorFill` for rule C6; the data gate must pass; `EW_RESULTS_ROOT` in tests; frame code and config edits change the frame hash.
