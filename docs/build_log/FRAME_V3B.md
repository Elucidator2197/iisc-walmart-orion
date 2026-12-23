# Contest frame_v3b: frame_v3 with Wi-Fi from wireless rows only and the battery limits (direct_v1 step 0, 29 Oct 2026)

Company data only: no PC names, serials, user names or ticket numbers. No model was run for this frame, no test week (W37-W41) or live week (W42-W43) label or reading was read, no git, no tests, no gate. Code: `src/ew/frame_v3b/` (a copy of `src/ew/frame_v3/` with the changes in section 5), the new table builder `src/ew/data/wifi_rows.py`, config `configs/contests/frame_v3b.yaml`, results `results/frame_v3b/frame/gap1/`. Build commands (project root, `PYTHONPATH=src`): `python -m ew.data.wifi_rows` (22 s), `python -m ew.frame_v3b rows 1`, `python -m ew.frame_v3b inputs 1` (2 min), `python -m ew.frame_v3b compare 1`.

## 1. What is the same as frame_v3, and what is not

Same: the rows (the train and validation row files are copied from frame_v3, which copied them from issue_b2: same PC-Saturdays, matched healthy sample, labels and weights; the test rows have identifiers only), blocks (train W22-W31, validation W32-W36, test W37-W41 rows only), the 43-day window ending the day before the alert day, the input rules (not constant; at most 90% empty in training or validation; a source value in every week W16-W36; not an exact copy), all other tables, the 13 fleet day-statistics files that did not change (copied), the top-process caps.

Different: (a) the Wi-Fi inputs come from wireless rows only; (b) battery health above 120 and battery cycles = 65535 are missing; (d) names: A3r = A3_noPRES; A4_noPRES = A4 without PRESENCE.

## 2. (a) Wi-Fi: wireless rows only

The raw Wi-Fi rows of a day: about 98% are the text ':wired:' with an empty signal (the PC is on a cable), about 0.1% are the sensor texts 'Sensor Error', 'No Results' and 'TSE-Error: ...' (timeouts of the sensor), and about 1.8% are wireless rows (a network name and a signal of 1 to 5). The old table `wireless_daily` counted all of them in `wl_rows` and `wl_ssids` (99.5% of all PC-days had exactly one row, almost always the wired text). New table `data/features/backfill_vpn2_tables/wireless_rows_daily` (same columns, same raw files and PC mapping, weeks W15-W36 only): a row counts only when its name is not ':wired:', empty, 'Sensor Error', 'No Results' / '[no results]' or 'TSE-Error: ...'. A PC-day with no wireless row has no row in the table, so every Wi-Fi input of a window with no wireless day is missing, also the number of days (set to missing instead of 0, as for the battery). The old table is untouched (earlier contests read it).

| W15-W36 | before (`wireless_daily`) | after (`wireless_rows_daily`) |
|---|---|---|
| PC-days | 44,201,295 | 825,469 (1.9%) |
| PCs with at least one row | all PCs seen (about 306,000 a week) | 148,528 over the 22 weeks (about 6,300 to 8,400 a week) |
| PC-days with a signal value | 825,435 | 825,396 |
| PC-days with exactly one row | 43,994,117 | n/a (these are the wireless rows only) |

The 39 PC-days that have a signal in the old table and none in the new one were not looked into one by one (0.005% of the new table). Per-week counts are in `logs/wifi_rows_counts.csv`.

Rows of the frame (train + validation, 137,574) with at least one wireless day in the window: before 100% (the count was always at least 1); after 3.55% in the training rows and 3.11% in the validation rows (empty 96.4% and 96.9%).

**Consequence: all 30 Wi-Fi inputs are now dropped** by the unchanged rule "at most 90% empty in training or validation" (before, 14 of 30 were kept, but only because the wired rows made them non-empty; the 12 signal-based ones were already dropped as over 90% empty). The Wi-Fi tickets therefore have no Wi-Fi reading input in any arm; the performance-event and event columns that mention the Wi-Fi signal (`pe_wifisignal`, `ev_wifi_signal`) and the profile remain. If a later step wants the Wi-Fi readings back, the choices are an exception to the 90% rule for this one table, or a profile flag "has a wireless reading" (3.1% to 3.6% of the rows) like the battery flag. Neither was done here.

## 3. (b) Battery limits

`features.COLUMN_LIMITS = {bat_health_pct: > 120, bat_cycles: = 65535}`, applied wherever a table is read (readers, fleet day-statistics, weekly coverage, the flag `pf_has_battery_reading`). In the two battery tables, W15-W36:

| table | PC-days | health above 120 | cycles = 65535 |
|---|---|---|---|
| backfill_vpn1 battery | 35,316,753 | 107 PC-days, 1 PC (largest value 137) | 0 |
| orion_raw battery | about 14.26 million | 77 PC-days, 2 PCs (largest value 981) | 28 PC-days, 1 PC |

So 184 PC-days of 3 PCs and 28 PC-days of 1 PC become missing. In the frame, 2 of the 137,574 rows change (share 0.0015%): the five `nw_battery__bat_health_pct_*` inputs, raw; nothing else changes (the cycles inputs are identical). The effect is small because the values are rare; the rule is there so they cannot enter.

## 4. Rows, inputs, changed columns

Rows: train 71,631 (3,411 cases), validation 65,943 (1,293 cases), test 63,903 (identifiers only). Identical to frame_v3.

| group | kept | dropped | frame_v3 kept | frame_v3 dropped |
|---|---|---|---|---|
| CORE | 117 | 0 | 117 | 0 |
| EVENTS | 146 | 1 | 146 | 1 |
| NEW | 361 | 175 | 375 | 161 |
| PRESENCE | 188 | 12 | 188 | 12 |
| PROFILE | 63 | 2 | 63 | 2 |
| HISTORY | 49 | 0 | 49 | 0 |
| **total** | **924 of 1,114** | **190** | 938 of 1,114 | 176 |

The 14 inputs that went from kept to dropped are the 14 Wi-Fi inputs that frame_v3 kept (every Wi-Fi input is now dropped, 30 of 30: over 90% empty, 96.4% training, 96.9% validation). The list with the reason of every column: `docs/build_log/FRAME_V3B_INPUTS.csv`; the decisions that changed: `FRAME_V3B_DECISIONS.csv`.

Columns whose values changed against frame_v3 among the kept ones (`FRAME_V3B_CHANGED_COLUMNS.csv`, train + validation, raw): the five battery-health inputs, 2 of 137,574 rows each (0.0015%). Every other kept column is identical in all rows (compared value by value, NaN equal to NaN). The week-standardised files of frame_v3b are built too and are not used by direct_v1.

## 5. Code changes of the package (against `src/ew/frame_v3/`)

`features.COLUMN_LIMITS` and `features.num(expr, col)` (limits applied wherever a table is read); the battery and the Wi-Fi tables set "number of days with a value" to missing when it is 0 (`Builder.build`); `static.has_battery_reading` uses the same limits; `rows.copy_rows` reads from frame_v3 (`rows_from: frame_v3`); `compare.py` compares with frame_v3; `__main__.py` has the command `compare`. New: `src/ew/data/wifi_rows.py` and the config `configs/contests/frame_v3b.yaml` (the Wi-Fi source is `wireless_rows_daily`).

## 6. (c) Registration of frame_v3, frame_v3b and direct_v1

Only what registration needs; originals are in `_archive/registration_2026-10-29_before_frame_v3b/` (8 files). `src/ew/predictor/contests.py` (three `register` calls and the candidate and provider factories of frame_v3 and frame_v3b); `src/ew/orchestrate/steps.py` (recipe kind `frame_only` for the three contests: smoke on a synthetic frame, nothing is run); `src/ew/orchestrate/plan.py` and `src/ew/rounds/plan.py` (the three contests have their own plan, as issue_b and issue_b2); `configs/project.yaml` run_order (three lines after issue_b2); `configs/studies.yaml` (three entries); `docs/parameters/build_inventory.py` and `build_documents.py` (the three names where issue_b2 is named). New contest YAML: `configs/contests/direct_v1.yaml`. No test, gate or audit was run.

## 7. (e) Searches

No search was made recursively from the project root; only named source folders (src, configs, docs, tests) were searched, so `.secrets/` was never walked.

## 8. Disk

The Wi-Fi table is 2.5 MB; the frame_v3b files are about 250 MB (both scalings). Free disk stayed above 35 GB. Nothing was deleted in this step.
