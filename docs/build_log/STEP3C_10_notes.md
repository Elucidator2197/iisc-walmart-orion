# STEP 3C check 10: locked and live weeks untouched (notes for READINESS.md)

Read only; nothing in the project was changed by this check except this file and `docs/build_log/LOCKED_BUILD_CHECK.md`. Run on 2026-10-27.

## Check 10: PASS

No row, prediction or score file for W40-W43 exists, and the freeze, score-locked and live-check commands have never run.

| test | command or path | result |
|---|---|---|
| file names with W40-W43, `locked`, `live`, `freeze` under results/, models/, data/features/, reports/ | `find` / `glob` on those folders | 0 files |
| column statistics of 1,319 parquet files (`results/**`, `data/features/**`, `data/cases/**`; footers only): `fold`, `week` >= 2026-W40, or `ref_day`, `ticket_opened`, `label_end`, `date` >= 2026-09-28 | pyarrow row-group statistics | 0 hits; maxima: fold/week 2026-W39, ref_day 2026-09-27, ticket_opened 2026-09-27 21:56, label_end 2026-09-27 |
| 1,378 stored row files `results/*/_rows/*.json` | field `fold` >= 2026-W40 | 0 |
| `data/features/log_events/text_days.parquet` and `smoke/.../events.parquet` (largest `day` 20723) | 20723 days after 1970-01-01 = 2026-09-27 (the frame cut-off) | not a locked day |
| text of `results/_runs/*.json` mentioning W40-W43 | the only mention is the copied `locked_test` / `live_check` week lists of `configs/project.yaml`; no mention outside that context | PASS |
| freeze marker | `data/cases/freeze.marker` | does not exist |
| models | `models/` | empty (no `freeze_record.json`, no `MANIFEST.sha256`, no model folder) |
| outputs of the two commands | `results/freeze/`, `results/locked_test/`, `data/cases/locked_*.parquet` | none exist |
| commands that ran | `command` field of 423 run records in `results/_runs/`: `smoke` 396, `plan` 23, 4 with an empty command (probe/debug records), none `freeze`, `score-locked` or `run`; `results/_status.json`, `_progress.json`, `_plan.json` hold no freeze record | PASS |

## Open points from check 10b (details in `LOCKED_BUILD_CHECK.md`)

1. **Item 1 FAIL (decision needed).** The locked rows differ from the v6 rows of W35-W39 in eight ways (D1-D8), all by design in `locked.py`/`freeze.yaml`; none is in PLAN. Either write them into PLAN 2.6/7.7 (and accept) or change the build. The ones that matter for comparing measures with the validation weeks: every clean PC gets a row (R1 only the half not in the test pool), clean-PC reference days are drawn uniformly over the set's days (R1: from the positives' days), one row per PC per set. The sampling rule, weights, window, gap, minimum days and label rule are the same.
2. **Item 2 FAIL (decision needed).** `src/ew/data/gate.py` (steps D1, D2, D3) and `src/ew/data/eda.py` read locked-week ticket and telemetry files by glob without `FO.assert_readable`. Results: `data/_build/data_gate.json` (`last_opened 2026-10-24`), `reports/eda/*per_week*.csv` with W40-W43 ticket counts and device-health rates, `reports/eda/reading_coverage_by_day.csv` up to 2026-10-23. Aggregates only, no model and no choice used them; the module text of `eda.py` says the opposite. No fix was made: filtering the file lists changes the gate's expected totals.
3. **PLAN gap.** PLAN 7.7 says the label and fix classifiers are also "scored once on W40 to W41"; no locked scoring code exists for them (`ew/freeze/` scores only B, A+B, A). Not part of this check.
4. **Unchecked by design.** The stored embedding files (`data/features/` embeddings keyed by ticket number) were not opened; the only reader (`embed.py:166`) lists W35-W39.
5. **W43 is a part week** (3 reference days, 19-21 Oct): the live check has 10 days against 14 for the locked test.
6. Free-text claim to put in READINESS: "the loaders raise otherwise" holds for all model-path code (66 tests passed on 2026-10-27) but not for the data gate and the EDA.

No fix or new test was written by this check; no source file, config or other document was edited.
