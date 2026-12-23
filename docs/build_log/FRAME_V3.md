# Contest frame_v3: the issue_b2 frame with the "no reading" markers fixed (step 14, 29 Oct 2026)

Written 29 Oct 2026. Company data only: no PC names, serials, user names or ticket numbers. No model was run, no test week (W37-W41) or live week (W42-W43) label or reading was read, no git, no tests, no gate. Companion: `docs/build_log/SENTINEL_SCAN.md` (the markers and the fix). Code: `src/ew/frame_v3/` (a copy of `src/ew/issue_b2/` with the changes listed in section 5), config `configs/contests/frame_v3.yaml`, results `results/frame_v3/frame/gap1/`. Build commands (from the project root, `PYTHONPATH=src`): `python -m ew.frame_v3 rows 1` (copies the rows), `python -m ew.frame_v3 inputs 1` (about 2 minutes). The contest is not yet in the run order / contest registry: step 16 registers it with the models.

## 1. What is the same as issue_b2, and what is not

Same: the rows (the same PC-Saturdays, the same matched healthy sample and weights, the same labels, W22-W31 train, W32-W36 validation, W37-W41 test), the 43-day window ending the day before the alert day (gap 1), the input rules (not constant; at most 90% empty in training or validation; a source value in every week W16-W36 and an input value for some row of every Saturday week; not an exact copy of another column), the summaries, the week standardisation (statistics only from days on or before the window end), the clipping of top-process columns at the training 99.9th percentile (`top_process_caps.json` copied), the arms and settings code. The train and validation rows files are the issue_b2 files copied byte for byte (same hash). Only gap 1 was built (the brief asks for no gap-3 frame).

Different: (1) the parsers read the sign and the markers -99999 / 99999 are missing in every feature table, two tables were rebuilt (SENTINEL_SCAN.md section 5); (2) the PROFILE input `pf_has_battery_reading` was added; (3) every battery input is missing for a PC with no battery reading in the window, also the number of days; (4) the driver and application presence flags are their own group PRESENCE (they were inside NEW); (5) the frame builder turns -99999 and 99999 into missing when it reads any table (second lock); (6) the arms A3 and A4 contain PRESENCE (so they have the same inputs as before, plus the flag), and two new arms leave it out: A3_noPRES, A4_noPRES.

## 2. Rows per block

Test rows are the issue_b2 test rows with identifiers only (`pc_key`, alert day, week, block, days with readings, label end): **no label, no issue flag, no weight, no case / healthy part column**. They were selected in issue_b2 with the rule of that contest; they are not labelled, not scored and carry no inputs. `eligible_all.parquet` keeps weeks W22-W36 only (4,319,176 PC-Saturdays) and `saturday_counts.csv` the train and validation weeks.

| block | rows | cases (a ticket of one of the 8 issues in [S, S+7)) | healthy rows |
|---|---|---|---|
| train (W22-W31) | 71,631 | 3,411 | 68,220 |
| validation (W32-W36) | 65,943 | 1,293 | 64,650 |
| test (W37-W41) | 63,903 | not read | not read |

| block | week | rows | cases | healthy |
|---|---|---|---|---|
| train | 2026-W22 | 5,670 | 270 | 5,400 |
| train | 2026-W23 | 6,531 | 311 | 6,220 |
| train | 2026-W24 | 8,526 | 406 | 8,120 |
| train | 2026-W25 | 10,731 | 511 | 10,220 |
| train | 2026-W26 | 5,439 | 259 | 5,180 |
| train | 2026-W27 | 7,392 | 352 | 7,040 |
| train | 2026-W28 | 7,371 | 351 | 7,020 |
| train | 2026-W29 | 6,636 | 316 | 6,320 |
| train | 2026-W30 | 7,413 | 353 | 7,060 |
| train | 2026-W31 | 5,922 | 282 | 5,640 |
| validation | 2026-W32 | 13,719 | 269 | 13,450 |
| validation | 2026-W33 | 14,637 | 287 | 14,350 |
| validation | 2026-W34 | 12,342 | 242 | 12,100 |
| validation | 2026-W35 | 13,515 | 265 | 13,250 |
| validation | 2026-W36 | 11,730 | 230 | 11,500 |
| test | 2026-W37 | 12,699 | not read | not read |
| test | 2026-W38 | 12,087 | not read | not read |
| test | 2026-W39 | 12,036 | not read | not read |
| test | 2026-W40 | 13,668 | not read | not read |
| test | 2026-W41 | 13,413 | not read | not read |

## 3. Inputs per group, kept and dropped (gap 1; the list with the reason of every column is `docs/build_log/FRAME_V3_INPUTS.csv` and `results/frame_v3/frame/gap1/inputs_table.csv`)

| group | kept | dropped | issue_b2 kept | issue_b2 dropped | note |
|---|---|---|---|---|---|
| CORE (13 telemetry x 9 summaries) | 117 | 0 | 117 | 0 | unchanged |
| EVENTS | 146 | 1 | 146 | 1 | 1 constant; unchanged |
| NEW (readings, change counts) | 375 | 161 | 563 (with presence) | 173 | battery inputs changed; presence moved out |
| PRESENCE (100 application + 100 driver flags) | 188 | 12 | (inside NEW) | (12 inside NEW) | its own group |
| PROFILE | 63 | 2 | 62 | 2 | + `pf_has_battery_reading` |
| HISTORY | 49 | 0 | 49 | 0 | unchanged |
| **total** | **938 of 1,114** | **176** | 937 of 1,113 | 176 | |

Dropped inputs and the reason (a column can have several):

| group | dropped | reasons |
|---|---|---|
| EVENTS | 1 | constant (1) |
| NEW | 161 | exact copy of another column (70, mostly the days-with-rows columns of the same table); constant (43 in all: 37 alone, 1 also without source values, 5 also over 90% empty); over 90% empty (24 alone, 3 more also without source values); the source has no value in some of the weeks W16-W36 (21 alone; the performance-summary table has no values for W31-W36, so its 30 inputs are all dropped) |
| PRESENCE | 12 | exact copy (6), over 90% empty with no value for 10 Saturday weeks (5: driver ranks 3, 92, 93, 98, 99), constant (1: application rank 2) |
| PROFILE | 2 | exact copy of another column (2, as in issue_b2) |

NEW kept by source table: battery 10 of 10, disk health 20 of 20, change counts 6 of 6, Wi-Fi 14 of 30, application crashes 18 of 20, DHCP 13 of 15, driver errors 41 of 50, performance events 48 of 60, top processes 46 of 80, application performance 44 of 55, GPU 50 of 60, network adapter 65 of 100, performance summary 0 of 30.

The PRESENCE decisions are the issue_b2 decisions column by column (no decision changed between the two frames; `FRAME_V3_DECISIONS.csv` lists only the group move and the new flag).

Frame hashes (first 16 characters) per arm and scaling are in `frame.json` (A1 raw 0f3a8c0b72b22a4e, A3 raw eb148f2254cff05d, A4 raw b53fdeaf3f20223e, A3_noPRES raw 485f5f019c39c973, A4_noPRES raw 061c6e72805def44, ...).

## 4. Columns whose values changed against issue_b2 (train + validation rows, 137,574; `docs/build_log/FRAME_V3_CHANGED_COLUMNS.csv`)

Every other kept column (all of CORE, EVENTS, the other NEW tables, the 6 change counts, the 188 PRESENCE flags, the other 62 PROFILE columns and the 49 HISTORY columns, raw and week-standardised) is **identical in all rows** (compared value by value, NaN equal to NaN). Changed: the 10 battery inputs of the NEW group, in both scalings, and the new flag.

| input | share of rows changed, raw | share of rows changed, week-standardised | empty before | empty now |
|---|---|---|---|---|
| nw_battery__bat_cycles_mean | 61.0% | 98.6% | 0.6% | 60.7% |
| nw_battery__bat_cycles_max | 61.0% | 87.8% | 0.6% | 60.7% |
| nw_battery__bat_cycles_last | 60.2% | 79.9% | 0.6% | 60.7% |
| nw_battery__bat_cycles_trend | 61.0% | 98.6% | 0.6% | 60.7% |
| nw_battery__bat_cycles_ndays | 61.6% | 61.6% | 0.0% | 60.7% |
| nw_battery__bat_health_pct_mean | 61.0% | 98.6% | 0.6% | 60.7% |
| nw_battery__bat_health_pct_max | 60.9% | 94.3% | 0.6% | 60.7% |
| nw_battery__bat_health_pct_last | 60.2% | 79.9% | 0.6% | 60.7% |
| nw_battery__bat_health_pct_trend | 61.0% | 98.6% | 0.6% | 60.7% |
| nw_battery__bat_health_pct_ndays | 61.6% | 61.6% | 0.0% | 60.7% |
| pf_has_battery_reading (new) | new column | not in the week arms (PROFILE is one file) | | |

The raw changes are the PCs without a battery reading (60.7% of the rows) plus the PCs that had a mix of real and marker days in the window. The week-standardised values change for nearly all rows because the fleet mean and SD of the week no longer contain the 99999 values.

`pf_has_battery_reading` (1 when the PC has a battery health or cycle count that is not the marker on a day on or before the window end, known on the alert day; else 0), by chassis, train rows: Desktop 0.01%, Notebook 99.91%, Mini PC 0.08%, other 63.4%; validation rows: 0.01% / 99.91% / 0.04% / 59.2%. It carries the same information as the old 99999 flag, now as one explicit input that a later step can drop.

Rescan of the frame inputs (kept columns, train + validation): no -99999 and no 99999 in any column (SENTINEL_SCAN.csv, `state = after fix`); the hits left are -1 (differences and slopes) and 9999 (real counts) in 1 to 15,000 rows.

## 5. Code changes of the contest package

`rows.copy_rows` (rows from issue_b2, the test file reduced to identifiers, eligible weeks to W36); `build.build_rows` calls it (the sampling functions that read the test labels are not used); `features.num()` (markers to NULL when a table is read) in the readers, the fleet statistics, the weekly coverage and the top-process caps; battery `ndays` 0 to missing in `features.Builder.build`; `static.has_battery_reading` and `static.profile`; group PRESENCE in `build.py`, `fleet.py`, `settings.py` (`GROUPS`, `STATIC_GROUPS`); `compare.py` (this comparison). The fleet daily statistics of the unchanged tables (13 files) were copied from issue_b2; those of the battery and performance-summary tables were computed again.

## 6. Files deleted and disk

Deleted: the issue_b2 frame files, `results/issue_b2/frame/` (19 entries, 522 MB: rows, eligible_all, inputs of gap 1 and gap 3, fleet daily statistics, caps) and the empty temp folders `results/issue_b2/_tmp` and `results/frame_v3/_tmp`; the scratch DuckDB spill folder. Kept: `results/issue_b2/predictions`, `rows.parquet`, `_rows`, `tickets`, and everything under `reports/issue_b2/` (results tables). Not deleted: the old battery and performance tables in `_archive/sentinel_fix_2026-10-29/` (about 250 MB, the version with the sign-less marker; delete when satisfied). Free disk: 36.5 GB before the deletion, 37.1 GB after; 34 GB at the start of the step (the rebuilt tables replaced the old ones in place).

Consequence: `python -m ew.issue_b2` stages that read the frame (`inputs`, `measures`, `fleet`) cannot be run again without rebuilding it with `rows` and `inputs` (the stored issue_b2 results and predictions are untouched). `frame_v3.compare` and `frame_v3.rows.copy_rows` need the issue_b2 frame and were run before the deletion; their outputs are `FRAME_V3_CHANGED_COLUMNS.csv`, `FRAME_V3_DECISIONS.csv` and the frame itself.
