# Check: are the performance-category (cat_*) columns usable for Windows PCs in W22-W41?

Local data only, read only. OS field: registry `operating_system` / `exclusion` / `is_virtual` (os_group: Windows = Windows and not a virtual machine; Mac; VM and unknown listed separately). Numbers: full store table and full telemetry (no sample) for steps 2-4; step 5 uses the Windows in-population PCs. Script: scripts/95_cat_columns_check.py, report scripts/96_cat_columns_report.py; every table is also in CAT_COLUMNS_CHECK.csv (long format).

## 1. Where the Windows skip is set and why

- **Setting:** `configs/frame.yaml:91` and `:103` (also listed in docs/PARAMETERS.md:1491): `category_gap_where: "NOT (t.date BETWEEN DATE '2026-05-02' AND DATE '2026-09-20')"   # Windows PCs have no category rows then`; used by add-on group `category_scores` (`where: category_gap_where`).
- **It is a filter that mirrors a data gap, not a modelling choice.** The comment on the setting says: "Windows PCs have no category rows then".
- docs/build_log/ROUNDS_BUILD.md:30: Cause (read, not guessed): `configs/frame.yaml:91` `category_gap_where: NOT (t.date BETWEEN '2026-05-02' AND '2026-09-20')` ("Windows PCs have no category rows then"); the W36 window ends in the first days of September, entirely inside that gap, so no validation row has data, and `AddonCandidate.fit_score` (`src/ew/predictor/addon_contest.py:80-84`) raises `Skip` as designed. It is a property of the data, not a bug; the group can only be judged on folds whose window reaches past 20 Sep (W39). Test: `tests/unit/test_addons_gap.py`.
- docs/build_log/STEP3C_10f_notes.md:21: "The SQL was run read-only on one real raw file per table (option_a, W36, 3,000 population hosts): all 8 queries run and give plausible values; the category table has no rows for those hosts in W36 (the known category gap, `frame.yaml category_gap_where`)."
- _archive/docs_old/snapshot/PROJECT_SNAPSHOT_2026-10-25.md (the D4 check, DECISIONS G0.1 / G0.2 as cited there): "- **Decision.** D4 recorded as sound (DECISIONS G0.1); the D4-source rows closed (G0.2): the category-score gap (no Windows PC 2 May - 20 Sep) is at the source, the driver file holds change events by design, system-event totals match the source, remediation is keyed by run day, 22 Oct tickets equal the API count."
- **Why the source has no rows: no reason recorded.** The notes say the gap is "at the source" and "known"; nothing says why Orion produced no Windows category rows 2 May to 20 Sep.

## 2. Where the data is

| copy | weeks covered | rows | whole fleet? |
|---|---|---|---|
| store: `data/store/fleet/extra/d3_perf_category__perf_category_daily/<week>.parquet` | 2026-02-01 to 2026-10-23 (W05-W43, 39 files) | 46,148,006 | No, and not constant: Windows 278,864 PCs in W10, then 1-5 PCs a week in W20-W38, then 285,668 in W40; Mac 36,956 PCs every week |
| raw: `data/raw/orion/perf_category_daily/<week>/d3_perf_category.jsonl.gz` | same 39 weekly files | 46,148,006 | Same as the store: rows and weekly distinct PCs per OS are identical (it is the file the store table was built from) |
| raw: `data/raw/orion/device_performance_category_daily_detail/<week>/` | 2026-07-25 to 2026-10-21 (47 files) | 30,488,009 | No: 35,373 PCs in all, one row per PC, day and category key (76 keys); a different Orion table with the same Windows break (see below) |
| archive: `_archive/data_old/daily/extra/device_performance_category_daily_detail` and `_archive/data_old/features/health_perf_category` | listed in docs/eda/step0/SOURCES.csv (14 and 7 files) | 13,021,700 and 1,906,881 | Old derived copies; not read (archive) |

Raw category-detail table, distinct PCs per week by OS (W30-W43):

| week | Mac | VM | Windows |
|---|---|---|---|
| 2026-W30 | 234 | 0 | 0 |
| 2026-W31 | 3100 | 0 | 1 |
| 2026-W32 | 3205 | 0 | 0 |
| 2026-W33 | 3596 | 0 | 1 |
| 2026-W34 | 4264 | 0 | 0 |
| 2026-W35 | 5135 | 0 | 0 |
| 2026-W36 | 5901 | 0 | 0 |
| 2026-W37 | 6682 | 0 | 0 |
| 2026-W38 | 7072 | 0 | 0 |
| 2026-W39 | 7174 | 790 | 25597 |
| 2026-W40 | 6314 | 745 | 22482 |
| 2026-W41 | 7247 | 1348 | 25377 |
| 2026-W42 | 7238 | 1306 | 25064 |
| 2026-W43 | 7193 | 1195 | 24614 |

**The break, exactly:** Windows rows in the store table stop after 2026-05-01 and restart on 2026-09-21 (142 days without 1,000+ Windows rows). Both raw category tables show the same break, so it is not a store-building or add-on filter effect.

## 3. Coverage by week, W22-W41

The 8 columns: `cat_disk_capacity_status`, `cat_system_crash_status`, `cat_system_crash_score`, `cat_app_crash_status`, `cat_logon_time_status`, `cat_network_outage_status`, `cat_app_crash_score`, `cat_app_crash_weight` (six named plus the two with the highest coverage). Cell = share of PCs with telemetry that week that have a non-empty value of the column on at least one day of the week. 'cat row' = any cat_* row that week.

### Windows

| week | PCs with telemetry | PCs with a cat row | share | disk_capacity_status | system_crash_status | system_crash_score | app_crash_status | logon_time_status | network_outage_status | app_crash_score | app_crash_weight |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-W22 | 277,910 | 4 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W23 | 277,706 | 1 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W24 | 278,244 | 5 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W25 | 279,269 | 4 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W26 | 280,700 | 1 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W27 | 280,481 | 1 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W28 | 280,950 | 1 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W29 | 280,869 | 1 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W30 | 280,247 | 2 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W31 | 280,097 | 2 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W32 | 280,208 | 0 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W33 | 280,037 | 1 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W34 | 280,758 | 0 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W35 | 281,801 | 2 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W36 | 282,229 | 3 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W37 | 282,609 | 2 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W38 | 282,659 | 1 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 2026-W39 | 283,953 | 283,953 | 100.0% | 96.7% | 96.7% | 96.7% | 96.7% | 96.7% | 96.7% | 96.7% | 96.7% |
| 2026-W40 | 285,668 | 285,668 | 100.0% | 96.6% | 96.6% | 96.6% | 96.6% | 96.6% | 96.6% | 96.6% | 96.6% |
| 2026-W41 | 285,926 | 285,925 | 100.0% | 96.8% | 96.8% | 96.8% | 96.8% | 96.8% | 96.8% | 96.8% | 96.8% |

### Mac

| week | PCs with telemetry | PCs with a cat row | share | disk_capacity_status | system_crash_status | system_crash_score | app_crash_status | logon_time_status | network_outage_status | app_crash_score | app_crash_weight |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-W22 | 36,761 | 36,756 | 100.0% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% |
| 2026-W23 | 36,818 | 36,811 | 100.0% | 98.3% | 98.3% | 98.3% | 98.3% | 98.2% | 98.3% | 98.3% | 98.3% |
| 2026-W24 | 36,541 | 36,535 | 100.0% | 99.0% | 99.0% | 99.0% | 99.0% | 99.0% | 99.0% | 99.0% | 99.0% |
| 2026-W25 | 36,501 | 36,497 | 100.0% | 98.7% | 98.7% | 98.7% | 98.7% | 98.7% | 98.7% | 98.7% | 98.7% |
| 2026-W26 | 36,564 | 36,559 | 100.0% | 98.3% | 98.3% | 98.3% | 98.3% | 98.3% | 98.3% | 98.3% | 98.3% |
| 2026-W27 | 36,486 | 36,481 | 100.0% | 98.6% | 98.6% | 98.6% | 98.6% | 98.6% | 98.6% | 98.6% | 98.6% |
| 2026-W28 | 36,712 | 36,707 | 100.0% | 98.0% | 98.0% | 98.0% | 98.0% | 97.9% | 98.0% | 98.0% | 98.0% |
| 2026-W29 | 37,087 | 37,081 | 100.0% | 98.5% | 98.5% | 98.5% | 98.5% | 98.4% | 98.5% | 98.5% | 98.5% |
| 2026-W30 | 36,957 | 36,954 | 100.0% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% |
| 2026-W31 | 37,086 | 37,084 | 100.0% | 98.1% | 98.1% | 98.1% | 98.1% | 98.1% | 98.1% | 98.1% | 98.1% |
| 2026-W32 | 37,060 | 37,057 | 100.0% | 98.7% | 98.7% | 98.7% | 98.7% | 98.6% | 98.7% | 98.7% | 98.7% |
| 2026-W33 | 37,238 | 37,238 | 100.0% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% | 98.5% |
| 2026-W34 | 37,373 | 37,373 | 100.0% | 98.2% | 98.2% | 98.2% | 98.2% | 98.2% | 98.2% | 98.2% | 98.2% |
| 2026-W35 | 37,330 | 37,329 | 100.0% | 98.2% | 98.2% | 98.2% | 98.2% | 98.2% | 98.2% | 98.2% | 98.2% |
| 2026-W36 | 37,229 | 37,229 | 100.0% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% |
| 2026-W37 | 37,216 | 37,214 | 100.0% | 98.3% | 98.3% | 98.3% | 98.3% | 98.3% | 98.3% | 98.3% | 98.3% |
| 2026-W38 | 37,000 | 37,000 | 100.0% | 98.8% | 98.8% | 98.8% | 98.8% | 98.7% | 98.8% | 98.8% | 98.8% |
| 2026-W39 | 36,978 | 36,977 | 100.0% | 98.9% | 98.9% | 98.9% | 98.9% | 98.9% | 98.9% | 98.9% | 98.9% |
| 2026-W40 | 37,186 | 37,186 | 100.0% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% |
| 2026-W41 | 37,119 | 37,119 | 100.0% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% |

Other OS groups and all 34 columns per week are in the CSV (sections step3_coverage, step3_column_coverage). Every cat_* column has the same coverage within a few hundredths of a point, because a cat row is either present with its values or absent.

## 4. Sanity of the values, Windows

| week | disk_capacity_status | system_crash_status | system_crash_score | app_crash_status | logon_time_status | network_outage_status | app_crash_score | app_crash_weight |
|---|---|---|---|---|---|---|---|---|
| 2026-W22 | n=6; 2 values; top 83%; 0..3 | n=6; 1 values; top 100%; 0..0 | n=6; 1 values; top 100%; 100..100 | n=6; 2 values; top 67%; 0..2 | n=6; 1 values; top 100%; 0..0 | n=6; 3 values; top 33%; 0..3 | n=6; 2 values; top 67%; 50..100 | n=6; 1 values; top 100%; 15..15 |
| 2026-W23 | n=2; 1 values; top 100%; 2..2 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 100..100 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 100..100 | n=2; 1 values; top 100%; 15..15 |
| 2026-W24 | n=7; 3 values; top 57%; 0..3 | n=7; 1 values; top 100%; 0..0 | n=7; 1 values; top 100%; 100..100 | n=7; 2 values; top 86%; 0..2 | n=7; 1 values; top 100%; 0..0 | n=7; 3 values; top 43%; 0..3 | n=7; 2 values; top 86%; 50..100 | n=7; 1 values; top 100%; 15..15 |
| 2026-W25 | n=4; 2 values; top 75%; 0..3 | n=4; 1 values; top 100%; 0..0 | n=4; 1 values; top 100%; 100..100 | n=4; 1 values; top 100%; 0..0 | n=4; 1 values; top 100%; 0..0 | n=4; 3 values; top 50%; 0..3 | n=4; 1 values; top 100%; 100..100 | n=4; 1 values; top 100%; 15..15 |
| 2026-W26 | n=1; 1 values; top 100%; 0..0 | n=1; 1 values; top 100%; 0..0 | n=1; 1 values; top 100%; 100..100 | n=1; 1 values; top 100%; 2..2 | n=1; 1 values; top 100%; 0..0 | n=1; 1 values; top 100%; 0..0 | n=1; 1 values; top 100%; 50..50 | n=1; 1 values; top 100%; 15..15 |
| 2026-W27 | no rows | no rows | no rows | no rows | no rows | no rows | no rows | no rows |
| 2026-W28 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 100..100 | n=2; 1 values; top 100%; 2..2 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 33..33 | n=2; 1 values; top 100%; 15..15 |
| 2026-W29 | n=1; 1 values; top 100%; 0..0 | n=1; 1 values; top 100%; 0..0 | n=1; 1 values; top 100%; 100..100 | n=1; 1 values; top 100%; 2..2 | n=1; 1 values; top 100%; 0..0 | n=1; 1 values; top 100%; 0..0 | n=1; 1 values; top 100%; 33..33 | n=1; 1 values; top 100%; 15..15 |
| 2026-W30 | n=2; 2 values; top 50%; 0..3 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 100..100 | n=2; 2 values; top 50%; 0..3 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 2..2 | n=2; 2 values; top 50%; 14..100 | n=2; 1 values; top 100%; 15..15 |
| 2026-W31 | n=3; 1 values; top 100%; 0..0 | n=3; 1 values; top 100%; 0..0 | n=3; 1 values; top 100%; 100..100 | n=3; 1 values; top 100%; 0..0 | n=3; 1 values; top 100%; 0..0 | n=3; 1 values; top 100%; 2..2 | n=3; 1 values; top 100%; 100..100 | n=3; 1 values; top 100%; 15..15 |
| 2026-W32 | no rows | no rows | no rows | no rows | no rows | no rows | no rows | no rows |
| 2026-W33 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 100..100 | n=2; 1 values; top 100%; 0..0 | n=2; 1 values; top 100%; 0..0 | n=2; 2 values; top 50%; 0..3 | n=2; 1 values; top 100%; 100..100 | n=2; 1 values; top 100%; 15..15 |
| 2026-W34 | no rows | no rows | no rows | no rows | no rows | no rows | no rows | no rows |
| 2026-W35 | n=4; 1 values; top 100%; 0..0 | n=4; 1 values; top 100%; 0..0 | n=4; 1 values; top 100%; 100..100 | n=4; 2 values; top 50%; 0..2 | n=4; 1 values; top 100%; 0..0 | n=4; 2 values; top 50%; 0..2 | n=4; 2 values; top 50%; 50..100 | n=4; 1 values; top 100%; 15..15 |
| 2026-W36 | n=9; 1 values; top 100%; 0..0 | n=9; 1 values; top 100%; 0..0 | n=9; 1 values; top 100%; 100..100 | n=9; 2 values; top 89%; 0..2 | n=9; 1 values; top 100%; 0..0 | n=9; 2 values; top 56%; 0..2 | n=9; 2 values; top 89%; 50..100 | n=9; 1 values; top 100%; 15..15 |
| 2026-W37 | n=8; 1 values; top 100%; 0..0 | n=8; 1 values; top 100%; 0..0 | n=8; 1 values; top 100%; 100..100 | n=8; 1 values; top 100%; 0..0 | n=8; 1 values; top 100%; 0..0 | n=8; 3 values; top 50%; 0..3 | n=8; 1 values; top 100%; 100..100 | n=8; 1 values; top 100%; 15..15 |
| 2026-W38 | n=7; 1 values; top 100%; 0..0 | n=7; 1 values; top 100%; 0..0 | n=7; 1 values; top 100%; 100..100 | n=7; 1 values; top 100%; 0..0 | n=7; 1 values; top 100%; 0..0 | n=7; 1 values; top 100%; 3..3 | n=7; 1 values; top 100%; 100..100 | n=7; 1 values; top 100%; 15..15 |
| 2026-W39 | n=1,886,949; 3 values; top 96%; 0..3 | n=1,886,949; 3 values; top 100%; 0..3 | n=1,886,949; 17 values; top 100%; 3..100 | n=1,886,949; 3 values; top 74%; 0..3 | n=1,886,881; 3 values; top 98%; 0..3 | n=1,886,949; 3 values; top 72%; 0..3 | n=1,886,949; 20 values; top 74%; 0..100 | n=1,886,949; 2 values; top 100%; 15..20 |
| 2026-W40 | n=1,895,102; 3 values; top 96%; 0..3 | n=1,895,102; 3 values; top 100%; 0..3 | n=1,895,102; 18 values; top 100%; 1..100 | n=1,895,102; 3 values; top 71%; 0..3 | n=1,895,035; 3 values; top 98%; 0..3 | n=1,895,102; 3 values; top 83%; 0..3 | n=1,895,102; 20 values; top 71%; 0..100 | n=1,895,102; 2 values; top 100%; 15..20 |
| 2026-W41 | n=1,901,501; 3 values; top 96%; 0..3 | n=1,901,501; 3 values; top 100%; 0..3 | n=1,901,501; 19 values; top 100%; 1..100 | n=1,901,501; 3 values; top 71%; 0..3 | n=1,901,431; 3 values; top 98%; 0..3 | n=1,901,501; 3 values; top 82%; 0..3 | n=1,901,501; 20 values; top 71%; 0..100 | n=1,901,501; 2 values; top 100%; 15..20 |

Flags (weeks with at least 1,000 rows are compared with each other: total variation distance or top-share change above 0.10):

- Windows: not assessable (fewer than 1,000 rows): 112, no rows: 24, ok: 24. No Windows week is constant or changes suddenly.
- W22-W38 have 0 to 5 Windows PCs, so their values are not assessable; the three weeks with data (W39-W41) agree with each other.
- Before vs after the gap (Windows, W10 to 1 May against 21 Sep to W41), total variation distance of the value distribution: disk_capacity_status 0.01, system_crash_status 0.00, system_crash_score 0.00, app_crash_status 0.04, logon_time_status 0.00, network_outage_status 0.09, app_crash_score 0.05, app_crash_weight 0.43. Only `cat_app_crash_weight` (the weight, not a reading) changed its values after the gap.
- Largest week-to-week shift inside W39-W41 (under the 0.10 flag threshold): `cat_network_outage_status` most common value W39 72%, W40 83%, W41 82% (W39 holds only 21-27 Sep).
- Mac, for comparison: three of the 8 columns (`logon_time_status`, `system_crash_score`, `system_crash_status`) are constant in every week W22-W41; the other five vary.

## 5. Ticket neutrality, Windows (in-population PCs)

Per Saturday, A = PCs with a ticket of the 8 issues in the next 14 days, controls = PCs with no ticket, matched on the same Saturday and the same number of telemetry days in the 43-day window (stratified). Cell = share with a cat_* value in the window. W22-W38 Saturdays have almost no Windows cat data in their windows (the window reaches back at most 45 days), so the informative Saturdays are W39-W41.

| column | A W39-W41 | matched controls | gap pp | A PC-Saturdays | A all 20 Sat. | controls all 20 | gap pp all 20 |
|---|---|---|---|---|---|---|---|
| disk_capacity_status | 91.6% | 89.9% | +1.7 | 1519 | 27.7% | 27.7% | +0.0 |
| system_crash_status | 91.6% | 89.9% | +1.7 | 1519 | 27.7% | 27.7% | +0.0 |
| system_crash_score | 91.6% | 89.9% | +1.7 | 1519 | 27.7% | 27.7% | +0.0 |
| app_crash_status | 91.6% | 89.9% | +1.7 | 1519 | 27.7% | 27.7% | +0.0 |
| logon_time_status | 91.6% | 89.9% | +1.7 | 1519 | 27.7% | 27.7% | +0.0 |
| network_outage_status | 91.6% | 89.9% | +1.7 | 1519 | 27.7% | 27.7% | +0.0 |
| app_crash_score | 91.6% | 89.9% | +1.7 | 1519 | 27.7% | 27.7% | +0.0 |
| app_crash_weight | 91.6% | 89.9% | +1.7 | 1519 | 27.7% | 27.7% | +0.0 |

- All 34 columns, W39-W41: gap between +1.7 and +1.7 points; all 20 Saturdays: +0.0 to +0.0. **No column has a gap over 10 points.**
- By Saturday (the 8 columns, W22-W41) the gap is within -1.4 and +1.9 points; see CSV section step5_neutrality_by_saturday. Group sizes (A and C PCs per Saturday) are in section step5_group_sizes.

## 6. Verdict per cat_* column

USABLE = covers at least 60% of Windows PCs with telemetry in every week W22-W41, sane, neutral. PARTLY = some weeks or a subset only. NOT USABLE = reason given. Windows coverage is 0.0-0.0% in W20-W38 and about 97% from W39, so no column can be USABLE for W22-W41.

| column | verdict | reason |
|---|---|---|
| cat_app_crash_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_app_crash_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_app_crash_weight | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_boot_time_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_boot_time_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_boot_time_weight | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_cpu_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_cpu_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_disk_capacity_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_disk_capacity_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_disk_latency_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_disk_latency_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_logon_time_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_logon_time_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_memory_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_memory_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_network_outage_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_network_outage_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_process_network_latency_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_process_network_latency_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_system_crash_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_system_crash_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_wifi_signal_score | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_wifi_signal_status | PARTLY | Windows coverage 96.6-96.8% only in W39, W40, W41; W22-W38 Windows coverage at most 0.0% |
| cat_cpu_weight | NOT USABLE | constant (one value) |
| cat_disk_capacity_weight | NOT USABLE | copy of cat_app_crash_weight (existing duplicate check) |
| cat_disk_latency_weight | NOT USABLE | copy of cat_app_crash_weight (existing duplicate check) |
| cat_logon_time_weight | NOT USABLE | copy of cat_boot_time_weight (existing duplicate check) |
| cat_lookback_seconds | NOT USABLE | constant (one value) |
| cat_memory_weight | NOT USABLE | copy of cat_logon_time_weight (existing duplicate check) |
| cat_network_outage_weight | NOT USABLE | copy of cat_memory_weight (existing duplicate check) |
| cat_process_network_latency_weight | NOT USABLE | copy of cat_memory_weight (existing duplicate check) |
| cat_system_crash_weight | NOT USABLE | copy of cat_app_crash_weight (existing duplicate check) |
| cat_wifi_signal_weight | NOT USABLE | copy of cat_memory_weight (existing duplicate check) |

Counts: {'PARTLY': 24, 'NOT USABLE': 10}. The 10 NOT USABLE columns are `cat_cpu_weight` and `cat_lookback_seconds` (constant) and 8 weight columns that copy another weight column; the 24 PARTLY columns are the 11 scores, the 11 status codes and 2 weight columns, usable only in W39-W41 (about 97% of Windows PCs with telemetry that week).

**Source pull line: a source pull for the whole fleet W22-W41 would not help.** The two local copies of the category data (the store table and the separate raw category-detail table, which are different Orion tables pulled at different times) both show the same break: no Windows rows from 2 May to 20 Sep, then full coverage from 21 Sep, while Mac is present every week. The break starts and ends on exact day boundaries for the whole fleet at once and the earlier notes also call it a gap at the source. That points to Orion not producing Windows category rows in those 20 weeks; re-pulling the same tables would return the same empty weeks. Not provable without a source query (not done, by instruction).
