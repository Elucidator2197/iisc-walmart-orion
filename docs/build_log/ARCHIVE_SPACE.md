# Archive space (read only: nothing was deleted or moved)

Measured on 2026-10-27 with apparent file sizes in bytes (decimal GB; `du` shows block sizes and reads a little differently). Scope: `_archive/`, `_snapshots/` and the project root (including `.git`, `.venv`, `data/`, `results/`). Free disk now: **19.71 GB**.

## 1. Everything over 50 MB, largest first

`data/` is the live data (66 GB). Its folders to depth 3 are listed; its 259 single files over 50 MB (37.2 GB, mostly the weekly `*.jsonl.gz` files of `data/raw/orion` and the parquet files of `data/store`) are not listed one by one. `_snapshots/` holds 50 snapshots, none over 4 MB (55 MB in all). Folders marked *mixed* hold files of more than one group (GB per group shown).

| size (GB) | type | path | group |
|---|---|---|---|
| 66.227 | dir | `data` | mixed: A 0.77, B 1.21, C 64.25 |
| 51.408 | dir | `data/raw` | mixed: B 1.21, C 50.20 |
| 47.532 | dir | `data/raw/orion` | C |
| 12.088 | dir | `_archive` | mixed: A 3.67, B 6.24, C 2.18 |
| 11.201 | dir | `data/raw/orion/event_details_daily_log` | C |
| 10.774 | dir | `data/store` | C |
| 7.481 | dir | `data/store/fleet` | C |
| 6.207 | dir | `data/store/fleet/extra` | C |
| 4.832 | dir | `_archive/data_old` | mixed: B 4.61, C 0.22 |
| 4.807 | dir | `_archive/runs` | mixed: A 3.54, B 0.89, C 0.38 |
| 4.787 | dir | `data/raw/orion/system_events_daily_log` | C |
| 3.308 | dir | `_archive/runs/2026-10-25_11g` | mixed: A 3.26, C 0.05 |
| 3.292 | dir | `data/store/tickets` | C |
| 3.273 | dir | `data/incoming` | mixed: A 0.12, C 3.15 |
| 3.262 | dir | `_archive/runs/2026-10-25_11g/cache` | A |
| 3.094 | dir | `data/raw/orion/device_extra_daily` | C |
| 3.039 | dir | `data/incoming/fleet_names` | C |
| 3.011 | dir | `data/raw/orion/application_performance_daily_summary` | C |
| 2.786 | dir | `_archive/data_old/daily` | B |
| 2.754 | dir | `_archive/data_old/daily/extra` | B |
| 2.668 | dir | `data/raw/snow` | C |
| 2.668 | dir | `data/raw/snow/incidents` | C |
| 2.386 | dir | `.git` | mixed: A 2.38, C 0.01 |
| 2.386 | dir | `.git/objects` | mixed: A 2.38, C 0.01 |
| 2.307 | dir | `.git/objects/pack` | A |
| 2.298 | dir | `data/raw/orion/installed_application_daily_detail` | C |
| 2.232 | dir | `data/raw/orion/top_process_metric_daily_detail` | C |
| 1.873 | dir | `data/raw/orion/app_perf_by_app_daily` | C |
| 1.690 | dir | `.venv` | C |
| 1.654 | dir | `.venv/lib/python3.13/site-packages` | C |
| 1.654 | dir | `.venv/lib/python3.13` | C |
| 1.654 | dir | `.venv/lib` | C |
| 1.618 | dir | `data/store/tickets/_by_folder` | C |
| 1.562 | dir | `data/raw/orion/device_daily_detail` | C |
| 1.557 | dir | `data/raw/orion/system_events_daily` | C |
| 1.536 | dir | `_archive/artifacts` | mixed: A 0.05, B 0.52, C 0.96 |
| 1.532 | dir | `data/raw/orion/network_adapter_daily_detail` | C |
| 1.472 | dir | `data/raw/orion/core_readings_daily` | C |
| 1.305 | dir | `data/raw/orion/events_daily` | C |
| 1.252 | dir | `data/raw/orion/app_perf_daily` | C |
| 1.234 | dir | `data/store/fleet/telemetry` | C |
| 1.207 | dir | `data/raw/phase1` | B |
| 1.133 | dir | `_archive/data_old/daily/extra/system_events_daily_log` | B |
| 1.085 | dir | `_archive/runs/2026-10-24_11e` | mixed: B 0.89, C 0.20 |
| 1.079 | dir | `data/raw/orion/gpu_daily` | C |
| 1.017 | dir | `_archive/data_old/daily/extra/event_details_daily_log` | B |
| 0.989 | dir | `data/raw/orion/hygiene_checks_daily_summary` | C |
| 0.913 | dir | `_archive/data_old/tickets` | B |
| 0.908 | dir | `_archive/data_old/fleet` | B |
| 0.888 | dir | `_archive/runs/2026-10-24_11e/step5_tsfresh` | B |
| 0.874 | dir | `data/raw/orion/perf_category_daily` | C |
| 0.871 | dir | `_archive/data_old/fleet/telemetry` | B |
| 0.866 | file | `_archive/runs/2026-10-25_11g/cache/tickets.parquet` | A |
| 0.864 | dir | `data/raw/orion/perf_extra_daily` | C |
| 0.757 | dir | `data/cases` | mixed: A 0.64, C 0.12 |
| 0.709 | dir | `data/raw/orion/netadapter_daily` | C |
| 0.709 | file | `_archive/runs/2026-10-25_11g/cache/features_span42.parquet` | A |
| 0.703 | dir | `data/raw/orion/device_performance_event_daily_summary` | C |
| 0.646 | dir | `data/raw/orion/device_performance_daily_summary` | C |
| 0.581 | dir | `_archive/models_old` | mixed: B 0.23, C 0.35 |
| 0.545 | dir | `data/raw/orion/battery_daily_detail` | C |
| 0.518 | dir | `data/raw/orion/device_driver_errors_daily_detail` | C |
| 0.514 | file | `_archive/artifacts/ticket_embeddings.npy` | C |
| 0.500 | dir | `data/raw/orion/dhcp_interface_daily_detail` | C |
| 0.477 | dir | `data/raw/orion/device_drivers_daily_detail` | C |
| 0.473 | dir | `data/raw/orion/application_crash_daily_log` | C |
| 0.393 | dir | `data/raw/orion/device_user_all_weekly` | C |
| 0.336 | dir | `_archive/runs/2026-10-24_11f` | mixed: A 0.28, C 0.05 |
| 0.283 | dir | `_archive/runs/2026-10-24_11f/cache` | A |
| 0.268 | dir | `data/raw/orion/wireless_network_daily_detail` | C |
| 0.252 | dir | `data/raw/orion/device_performance_category_daily_detail` | C |
| 0.234 | dir | `_archive/data_old/daily/extra/installed_application_daily_detail` | B |
| 0.225 | dir | `_archive/artifacts/frozen/2026-09-13` | C |
| 0.225 | dir | `_archive/artifacts/frozen` | C |
| 0.217 | dir | `data/raw/orion/driver_class_daily` | C |
| 0.213 | file | `_archive/artifacts/incidents.parquet` | B |
| 0.210 | file | `_archive/artifacts/frozen/2026-09-13/model.joblib` | C |
| 0.200 | dir | `data/raw/orion/disk_latency_daily` | C |
| 0.195 | dir | `data/raw/orion/slowness_predictions` | C |
| 0.193 | file | `.venv/lib/python3.13/site-packages/torch/lib/libtorch_cpu.dylib` | C |
| 0.188 | file | `_archive/artifacts/log_events.parquet` | B |
| 0.176 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W38.parquet` | B |
| 0.154 | dir | `data/incoming/snow_refresh_2026-10-24` | mixed: A 0.12, C 0.03 |
| 0.148 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g1.parquet` | A |
| 0.148 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g2.parquet` | A |
| 0.148 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g3.parquet` | A |
| 0.148 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g4.parquet` | A |
| 0.148 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d3_g3.parquet` | A |
| 0.148 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g6.parquet` | A |
| 0.148 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g5.parquet` | A |
| 0.147 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g7.parquet` | A |
| 0.147 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d1_g3.parquet` | A |
| 0.147 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g10.parquet` | A |
| 0.146 | file | `_archive/runs/2026-10-25_11g/cache/sat_cov_d6_g14.parquet` | A |
| 0.134 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W39.parquet` | B |
| 0.131 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W42.parquet` | B |
| 0.130 | file | `.venv/lib/python3.13/site-packages/llvmlite/binding/libllvmlite.dylib` | C |
| 0.128 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W42.parquet` | B |
| 0.128 | dir | `_archive/models_old/v5` | B |
| 0.125 | dir | `results` | C |
| 0.122 | dir | `_archive/models_old/v5/2026-10-23` | B |
| 0.122 | file | `_archive/models_old/v5/2026-10-23/model.joblib` | B |
| 0.119 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W41.parquet` | B |
| 0.119 | dir | `_archive/data_old/daily/extra/application_performance_daily_summary` | B |
| 0.116 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W37.parquet` | B |
| 0.111 | dir | `_archive/models_old/v5.3` | C |
| 0.108 | dir | `data/raw/orion/stability_predictions` | C |
| 0.107 | dir | `_archive/artifacts/pre_s0` | B |
| 0.105 | dir | `_archive/models_old/v5.3/2026-10-23` | C |
| 0.105 | file | `_archive/models_old/v5.3/2026-10-23/model.joblib` | C |
| 0.104 | dir | `_archive/AG3_prefinal` | mixed: A 0.07, C 0.03 |
| 0.102 | file | `_archive/runs/2026-10-24_11f/cache/features.parquet` | A |
| 0.101 | dir | `data/raw/orion/device_user_weekly` | C |
| 0.101 | dir | `_archive/models_old/v5.1` | B |
| 0.101 | dir | `_archive/models_old/v5.1/2026-10-23` | B |
| 0.101 | file | `_archive/models_old/v5.1/2026-10-23/model.joblib` | B |
| 0.099 | dir | `_archive/reports_old` | C |
| 0.097 | file | `_archive/runs/2026-10-24_11e/step8_sequences.npy` | C |
| 0.094 | dir | `data/raw/orion/storage_predictions` | C |
| 0.093 | file | `_archive/artifacts/pre_s0/incidents.parquet` | B |
| 0.089 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W34.parquet` | B |
| 0.087 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W39.parquet` | B |
| 0.083 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W38.parquet` | B |
| 0.083 | dir | `_archive/models_old/v6` | C |
| 0.083 | dir | `_archive/models_old/v6/2026-10-23` | C |
| 0.083 | dir | `_archive/models_old/v6r_2026-10-23` | C |
| 0.083 | dir | `_archive/models_old/v6r_2026-10-23/2026-10-23` | C |
| 0.083 | file | `_archive/models_old/v6/2026-10-23/model.joblib` | C |
| 0.083 | file | `_archive/models_old/v6r_2026-10-23/2026-10-23/model.joblib` | C |
| 0.082 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W41.parquet` | B |
| 0.080 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W37.parquet` | B |
| 0.080 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W35.parquet` | B |
| 0.079 | file | `.venv/lib/python3.13/site-packages/catboost/_catboost.so` | C |
| 0.079 | dir | `_archive/data_old/daily/extra/device_daily_detail` | B |
| 0.078 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W40.parquet` | B |
| 0.078 | dir | `data/raw/orion/user_profile_daily` | C |
| 0.076 | dir | `_archive/models_old/v4` | C |
| 0.076 | dir | `_archive/data_old/examples_v6r_2026-10-23` | C |
| 0.074 | dir | `_archive/runs/2026-10-24_11e/predictions` | C |
| 0.072 | dir | `.git/objects/1c` | mixed: A 0.07, C 0.00 |
| 0.072 | file | `.git/objects/1c/tmp_obj_htEftn` | A |
| 0.072 | dir | `results/kg` | C |
| 0.072 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W36.parquet` | B |
| 0.071 | file | `_archive/AG3_prefinal/frame_R1.parquet` | A |
| 0.067 | dir | `_archive/outputs` | C |
| 0.067 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W35.parquet` | B |
| 0.065 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W34.parquet` | B |
| 0.063 | file | `.git/objects/pack/tmp_pack_iJplbw` | A |
| 0.062 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W31.parquet` | B |
| 0.062 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W31.parquet` | B |
| 0.061 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W33.parquet` | B |
| 0.061 | file | `_archive/data_old/daily/extra/event_details_daily_log/2026-W32.parquet` | B |
| 0.061 | file | `.git/objects/pack/tmp_pack_ODeVEY` | A |
| 0.060 | file | `_archive/runs/2026-10-24_11f/cache/features_span87.parquet` | A |
| 0.060 | dir | `_archive/reports_old/v6` | C |
| 0.060 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W33.parquet` | B |
| 0.059 | file | `.git/objects/pack/tmp_pack_aBN1ej` | A |
| 0.059 | file | `.git/objects/pack/tmp_pack_p5aaVs` | A |
| 0.059 | file | `.git/objects/pack/tmp_pack_OiETk5` | A |
| 0.058 | file | `.git/objects/pack/tmp_pack_PNVk93` | A |
| 0.058 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W40.parquet` | B |
| 0.058 | file | `_archive/runs/2026-10-24_11f/cache/sat_coverage.parquet` | A |
| 0.056 | file | `_archive/artifacts/triage.parquet` | C |
| 0.056 | file | `.git/objects/pack/tmp_pack_x6ng6Y` | A |
| 0.056 | file | `.git/objects/pack/tmp_pack_4nrUK0` | A |
| 0.055 | file | `.git/objects/pack/tmp_pack_AdjWP9` | A |
| 0.055 | dir | `_snapshots` | C |
| 0.055 | dir | `data/raw/orion/intune_cert_daily` | C |
| 0.055 | file | `.venv/lib/python3.13/site-packages/pyarrow/libarrow.2000.dylib` | C |
| 0.054 | file | `.git/objects/pack/tmp_pack_Rydk7N` | A |
| 0.054 | file | `.git/objects/pack/tmp_pack_9ISFGP` | A |
| 0.054 | file | `.git/objects/pack/tmp_pack_7df8H6` | A |
| 0.053 | file | `.git/objects/pack/tmp_pack_JMPmSC` | A |
| 0.053 | file | `_archive/data_old/daily/extra/system_events_daily_log/2026-W36.parquet` | B |
| 0.053 | file | `.git/objects/pack/tmp_pack_qmQUM0` | A |
| 0.053 | file | `_archive/models_old/v4/model.joblib` | C |
| 0.053 | file | `_archive/artifacts/model.joblib` | A |

## 2. The groups

### A. SAFE TO DELETE (caches, rebuildable files, temporary files, exact duplicates)

| id | exact paths | GB | why |
|---|---|---|---|
| A1 | `.git/objects/pack/tmp_pack_*` (51 files) and `.git/objects/1c/tmp_obj_htEftn` | 2.380 | Leftover temporary pack files of interrupted git packing on 22-23 Oct. `git count-objects -v` calls them garbage (52 files, 2.21 GiB); the repository has 0 packs and 851 loose objects (8.3 MiB) holding its 2 commits, which stay. Nothing refers to a temporary pack. |
| A2 | `_archive/runs/2026-10-25_11g/cache/` (all files) | 3.262 | The 11g run cache (coverage tables, features, tickets). docs/PLAN.md:1040 says the cache is rebuilt by the new frame builder; the results of that run (outside `cache/`) stay in C. |
| A3 | `_archive/runs/2026-10-24_11f/cache/` (all files) | 0.283 | The 11f run cache, rebuildable in the same way (docs/PLAN.md:1040); the 11f result files stay in C. |
| A4 | `_archive/AG3_prefinal/frame_R1.parquet` | 0.071 | Exact duplicate (same size 70,497,792 bytes and SHA-256 219699fc627e...) of the kept copy `data/cases/frame_R1.parquet`. docs/build_log/AG3.md:34 names the folder; its other files stay. |
| A5 | `_archive/artifacts/model.joblib` | 0.053 | Exact duplicate (same size and SHA-256 1ae9740d1fa7...) of the kept copy `_archive/models_old/v4/model.joblib`. |
| A6 | `data/incoming/snow_refresh_2026-10-24/snow_incidents_week_2026-W41.jsonl.gz` and `..._W42.jsonl.gz` | 0.124 | Exact duplicates (SHA-256 b057f3433ecc... and ec48037bf7eb...) of the kept copies `data/raw/snow/incidents/2026-W41/snow_refresh_2026-10-24.jsonl.gz` and `.../2026-W42/...`. The pull manifests in `data/incoming/` still list the incoming names. |
| A7 | `data/cases/sat_coverage_*.parquet` (the coverage caches of the frame builder) | 0.641 | Rebuildable caches (`ew/cases/frame.py` writes them on demand, 3-4 minutes per variant; OQ-33). Deleting them makes the next frame variant (window or gap study) rebuild them. |

Group A total: **6.81 GB**. Also below 50 MB and safe: `.pytest_cache` (0.2 MB), the `__pycache__` folders, `_archive/AG2_partial/results_test_debris`.

### B. MOVE TO AN EXTERNAL DRIVE (old data, models and results the plan and the build steps do not need)

| id | exact paths | GB | why |
|---|---|---|---|
| B1 | `_archive/data_old/daily/` (the old daily extra tables) | 2.786 | Superseded by the 25 Oct stores (docs/PLAN.md:1041). Not read by any build step. |
| B2 | `_archive/data_old/tickets/` | 0.913 | Old ticket tables, superseded by `data/store/tickets` (PLAN.md:1041). |
| B3 | `_archive/data_old/fleet/` | 0.908 | Old fleet and telemetry tables, superseded by `data/store/fleet` (PLAN.md:1041). |
| B4 | `_archive/runs/2026-10-24_11e/step5_tsfresh/` (the tsfresh feature chunks) | 0.888 | Intermediate feature matrices of the 11e study; its results (`11e_step5_tsfresh.json`, quoted in PLAN.md 4.5) stay in C. |
| B5 | `_archive/artifacts/pre_s0/`, `pre_d11/`, `pre_topup/` | 0.120 | Copies of tables as they were before earlier pulls (S0, D11, top-up); superseded by the 25 Oct stores. |
| B6 | `_archive/models_old/v5/` and `v5.1/` | 0.229 | Old models. v5.3 (its results are quoted in PLAN.md) and v4 (fix-classifier study) are in C. |
| B7 | `data/raw/phase1/` | 1.207 | The phase-1 files of Aug-Sep 2026; no code, config or document refers to them. `data/MANIFEST.csv` lists 11 of them (no code reads that file), so those rows would need removing. |
| B8 | `_archive/artifacts/incidents.parquet` and `log_events.parquet` | 0.401 | Old v4-era artifact tables; superseded by the 25 Oct stores. No document refers to them. |

Group B total: **7.45 GB**.

### C. KEEP

Everything else, in particular (each item over 50 MB):

- `.venv/` 1.7 GB: the environment in use (not an old one).
- `data/raw` (except `phase1`), `data/store`, `data/incoming` (except the two duplicates), `data/cases` (except the coverage caches), `data/features`: the data and stores of the plan; `data/incoming/fleet_names/*_snapshots.parquet` is read by `src/ew/explain/kg/factors.py`.
- `results/` 0.13 GB: the stored rows.
- `_archive/artifacts/ticket_embeddings.npy` (0.51 GB) and `ticket_meta.parquet`: docs/PLAN.md:1033 reuses the 669,597 saved embeddings by ticket number.
- `_archive/artifacts/frozen/2026-09-13/` (0.23 GB, an old frozen model): `_archive/models_old/README.md` says the old M5 prospective test reads it there; nothing in the new plan does, but it is kept because that note exists (unsure).
- `_archive/models_old/v6`, `v6r_2026-10-23`, `v4`, `v5.3`, `_archive/reports_old/*`, `_archive/outputs/*`, `_archive/results_history`: the v6 model, its results and the v4 and v5.3 results (Part 2; PLAN.md 4.1, 8.2, 12; step 3B).
- `_archive/runs/2026-10-24_11e` (apart from `step5_tsfresh`), `2026-10-24_11f` (apart from `cache`), `2026-10-25_11g` (apart from `cache`), `2026-10-24_caller_link`, `*_v6_*`, `*_v5.3_*`, `*_D3`, `*_D4`: results the plan quotes (PLAN.md 4.5, 8.2, 9, 12).
- `_archive/AG3_prefinal` (apart from the duplicate frame), `AG2_partial`, `AG3_misplaced`, `old_src`, `scripts`, `research`, `configs_old`, `docs_old`, `old_root`: named by build logs, decisions or open questions.
- All 50 snapshots in `_snapshots/` (every one from AG8 on, and the newest of each earlier step; they are tiny).
- `.git`: what is left after group A is 8 MB (2 commits, 851 loose objects). docs/PLAN.md:1046 says the old history goes to `_archive/old_git/`; that move has not been made and needs a decision, so it stays.

Group C total: **68.35 GB**.

## 3. Totals

| group | GB |
|---|---|
| A safe to delete | 6.81 |
| B move to an external drive | 7.45 |
| C keep | 68.35 |
| all | 82.61 |

Free disk now: **19.71 GB** (the runs stop below 15.5 GB). Deleting group A would give about 26.5 GB; moving group B as well about 34.0 GB.

Notes: the SHA-256 comparison covered every file over 50 MB in the project (only four groups of equal size existed, and all four were identical); smaller duplicates were not searched. The git checks used read-only commands (`count-objects`, `rev-list`, `cat-file`, `log`).
