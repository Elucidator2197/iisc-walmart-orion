# Next downloads (one VPN prompt)

*Written by Prompt 11f (24 Oct 2026) from the source audit (`runs/2026-10-24_11f/step3_source_gaps.csv`,
`step3_sources.json`) and the population and exclusion tests (`step4_population.json`, `step5_tests.json`). Each item
below has a clear use for the early warning and is **tested after the download** (the test is named). Nothing here
has been run: BigQuery answers 403 (VPC Service Controls) off the VPN, and the ServiceNow API needs the VPN too.*

## Rules for the VPN prompt (from the Prompt D overrun)

Prompt D's catalogue queries scanned **9,406 GB ($58.79) against about $16 approved**, because `LIMIT` on these
unpartitioned views still scans whole columns. So:

1. **Dry-run every query first** (`QueryJobConfig(dry_run=True)`, as `scripts/pull/bq.py dry()` does); cost = bytes ×
   $6.25 / TB; record it in the run's query log; run only after approval, with `maximum_bytes_billed` = dry run + 10%.
2. **Stop and ask before any query over 200 GB**, even inside a standing approval.
3. **Samples: the free table preview only** (`bq head -n 20 <project>:<dataset>.<table>` or `tabledata.list`, which
   cost nothing). The `data_oasis_orion_raw_vw` objects are views; if the preview refuses a view, do **not** fall back
   to `SELECT ... LIMIT` (it scans every column it names over the whole history): dry-run the narrowest query and ask.
4. A host filter does not reduce the scan of an unpartitioned view either: pull the whole fleet and drop rows of PCs
   that are not on the fleet list locally (as `fleet_uniform` and `fleet_agg` did).
5. Never write into `data/raw/` from the pull: write to `data/incoming/<pull>/`, sha256 and manifest as before; filing
   is a separate step.

Project / dataset: query project `wmt-ebs-ade-sandbox`, source `wmt-ebs-ade-prod.data_oasis_orion_raw_vw`
(`configs/bigquery.yaml`). `pv()` below is the parse function of `scripts/pull/fleet_history.py` (`PV`): sentinels and
"error" values -> NULL, "less than N" -> N / 2, "a-b" -> midpoint, else the first number.

Dates: 1 Feb 2026 (the start of the fleet history) to the day of the pull, unless a table starts later.
<!-- D3-BEGIN -->
## Prompt D3 status (25 Oct): what ran, what waits

*Written by Prompt D3. Phase A ran every query with a dry run of at most 200 GB. Phase B (six pulls, each over 200 GB): 5 ran after the user's answers of 25 Oct (d3_perf_category, d3_app_perf_by_app, d3_drivers, d3_events, d3_system_events), 1 did not (d3_installed_vendor). 3,136.9 GB billed in all ($19.61). Files are in `data/incoming/` (not filed). Details: `runs/2026-10-24_D3/plan.csv`, `docs/COLUMN_LEDGER.csv` (d3_* columns), `docs/DECISIONS.md` (PD3-1 to PD3-27).*

### Items 0-7 of this file

| item | result | where |
|---|---|---|
| 0 macOS log metadata | listed: no macOS log table; Jamf device tables only | `runs/2026-10-24_D3/item0_listing.json` |
| 1 predictions | done: storage 3,868,387, stability 1,194,036, slowness 2,386,344 PC-days; 0.40 GB gz | `data/incoming/d3_predictions/` |
| 2 remediation | done: 32,460 action runs; targets 804,980 rows | `data/incoming/d3_remediation/`, `d3_targets/` |
| 3 disk latency and GPU | done: GPU 57,004,251 PC-days, disk latency 24,433,010; 1.28 GB gz | `data/incoming/d3_gpu_disk/` |
| 4 device-detail columns | done: 88,635,583 PC-days x 43 columns; 3.09 GB gz | `data/incoming/d3_device_extra/` |
| 5 performance-category scores | done: d3_perf_category 46,148,006 rows, 434512 PCs, 0.87 GB gz, $1.32 | `data/incoming/d3_perf_category/` |
| 6 driver classes | done: d3_drivers 16,411,709 rows, 401487 PCs, 0.22 GB gz, $4.10 | `data/incoming/d3_drivers/` |
| 7 ServiceNow 1 Feb-31 May | done: 1,836,403 tickets in 18 weekly files, every day equal to the API count; 23 Oct re-pulled (14,575) | `data/incoming/snow_history_2/`, `snow_repull_D3/` |

### Pulls that ran (steps 3-5 and phase B)

| query | rows | PCs | days | size gz | scan GB | $ | what it holds |
|---|---|---|---|---|---|---|---|
| d3_pred_storage | 3,868,387 | 108266 | 86 | 94 MB | 0.8 | 0.01 | Orion storage predictions per PC-day (item 1): baseline and inputs; reasons -> flags |
| d3_pred_stability | 1,194,036 | 83534 | 45 | 108 MB | 2.3 | 0.01 | Orion stability predictions per PC-day (item 1); context_json = 45 raw_* readings (event counts, EWMAs, z-scor |
| d3_pred_slowness | 2,386,344 | 135243 | 45 | 195 MB | 4.5 | 0.03 | Orion slowness predictions per PC-day (item 1); context_json = 45 raw_* readings (event counts, EWMAs, z-score |
| d3_remediation | 32,460 | 9535 | 74 | 1 MB | 0.0 | 0.00 | remediation actions per run (item 2): confounder of disk readings; PCs Orion acts on |
| d3_tanium_targets | 142,873 | 7365 | 82 | 1 MB | 0.0 | 0.00 | Orion action targets per day (item 2): PCs Orion is acting on |
| d3_slowness_tanium_targets | 391,078 | 29348 | 41 | 3 MB | 0.0 | 0.00 | Orion action targets per day (item 2): PCs Orion is acting on |
| d3_stability_tanium_targets | 271,029 | 17285 | 41 | 2 MB | 0.0 | 0.00 | Orion action targets per day (item 2): PCs Orion is acting on |
| d3_gpu | 57,004,251 | 381241 | 191 | 1,079 MB | 6.7 | 0.04 | GPU use per PC-day (item 3; from 16 Apr) |
| d3_disk_latency | 24,433,010 | 379040 | 73 | 200 MB | 7.6 | 0.05 | disk latency per PC-day: max and mean over the PC's disks of each of the four metric types (read / write x avg |
| d3_intune | 2,948,633 | 301021 | 10 | 55 MB | 0.4 | 0.00 | MDM certificate status per PC-day: certificates, count per status, private key, days remaining / to expiry / a |
| d3_user_profile | 2,948,629 | 301021 | 10 | 78 MB | 1.7 | 0.01 | user profiles per PC-day: count, cache size, staleness (never pulled; since 14 Oct) |
| d3_users_all | 19,642,113 | 448957 |  | 393 MB | 10.1 | 0.06 | every logged-in user per PC and ISO week with days seen (step 5; the earlier pulls kept only the top user) |
| d3_netadapter | 88,643,667 | 449093 | 265 | 709 MB | 28.9 | 0.18 | adapters per PC-day by manufacturer family (count per value; 80 raw spellings grouped into 17 families + other |
| d3_perf_extra | 88,644,491 | 449097 | 265 | 864 MB | 12.6 | 0.08 | the ten performance-summary columns not yet pulled (memory pressure range, CPU queue / interrupt / DPC / kerne |
| d3_device_extra | 88,635,583 | 449060 | 265 | 3,094 MB | 77.2 | 0.48 | device-detail columns never pulled (item 4): hardware, TPM / Windows 11, provisioning, tags, gateway, primary  |
| d3_app_perf | 88,635,794 | 449036 | 265 | 1,252 MB | 164.9 | 1.03 | application performance for ALL PCs, summarised per PC-day (rows, max, mean per metric: crashes, CPU, memory) |
| d3_perf_category | 46,148,006 | 434512 | 265 | 874 MB | 212.0 | 1.32 | Orion's category scores (value, status, weight per category) for the whole fleet (item 5) |
| d3_app_perf_by_app | 88,635,794 | 449036 | 265 | 1,873 MB | 211.1 | 1.32 | application performance per application: crashes, CPU, memory of the 12 applications that hold at least 3% of  |
| d3_drivers | 16,411,709 | 401487 | 265 | 217 MB | 655.5 | 4.10 | driver class / provider of driver changes and driver age (item 6 extended): baseline per class on a PC's first |
| d3_events | 87,321,504 | 448365 | 261 | 1,305 MB | 261.2 | 1.63 | event details for ALL PCs: events per PC-day by category (one count per value); text and times left out |
| d3_system_events | 64,159,579 | 387954 | 215 | 1,557 MB | 1,187.2 | 7.42 | system events for EVERY log and level: counts per PC-day by level (all logs, System, Storage), number of logs  |

### Phase B: still not run (each scans more than 200 GB)

| query | scan GB | $ | expected size gz | live free GB needed | status | purpose |
|---|---|---|---|---|---|---|
| d3_installed_vendor | 875.516 | 5.47 | up to 1.53 GB (model, upper bound) | 30.5 | deferred: repeats installed-app data (user decision 25 Oct) | installed applications per PC-day by vendor (count per vendor; vendor was never pulled) - low expected value |

Nothing waits for disk any more (free 39.1 GB; the guard needs 27.94 GB before any new gz fits).

Run an approved query (dry run, cap at dry run + 10% and the disk guard are built in). By default it starts the paid query only when the room covers the model's whole estimate and otherwise skips it with nothing billed; `--allow-partial` starts it when the first part fits (it writes part by part and keeps finished parts when the next part does not fit):

```
PYTHONPATH=src .venv/bin/python3 -I scripts/pull/d3_run.py run --only <query> --approved [--allow-partial]
```

Still deferred by the user: d3_installed_vendor (repeats installed-app data).

### Not pulled, with the reason

- Per-log counts of system events: need the list of log names first (`log_name` is a 607 GB column); levels are pulled instead (phase B).
- Event evidence text, event start / end times, system event message / time_created / source, installed application name / version, driver names / hardware ids: prose, raw times or identifiers (see ledger d3_reason). Both event tables do carry a time within the day (to the second) and a text; the pulls keep only counts per PC-day (PD3-24).
- System event `event_id`: 27 distinct values (25 numeric ids, '[no results]', empty); the first note 'very many values' was wrong. Counted per PC-day in d3_system_events: evid_<id> for the 25 ids, evid_none, evid_no_results, evid_other (PD3-25).
- 24 Oct (partial day at the pull): one more query per table when needed.
- Eight tables with nothing left but keys, pipeline timestamps and addresses: application_crash, battery, device_driver_errors, dhcp_interface, hygiene_checks, top_process_metric, device_performance_event, wireless_network.

### Disk: the 6.4 GB of rebuildable files, and what was done with each on 25 Oct

| path | size | what it is / how to rebuild | 25 Oct |
|---|---|---|---|
| data/examples_11c | 0.04 GB (before) | derived example frame of Prompt 11c: `python3 scripts/p11c_step1_examples.py` | **deleted** (36.3 MB, 12 files; list with sha256 in `runs/2026-10-24_D3/deleted_25Oct.csv`) |
| data/daily/extra | 2.75 GB | derived parquet store of the extra Orion tables: `python3 scripts/build_data_store.py` (extra step) from data/raw; CPU only | kept: a store layer, not an example frame or cache |
| artifacts/ticket_embeddings.npy | 0.51 GB | ticket vectors: no current script writes it | kept: could not be rebuilt |
| artifacts/log_events.parquet | 0.19 GB | derived log events: from data/raw by `src/orion_ew/features/logs.py` | kept: input of build_features.py and freeze_results.py |
| runs/2026-10-24_11e | 1.09 GB | study outputs of Prompt 11e: re-run the 11e scripts | kept: run folder |
| runs/2026-10-24_11f | 0.34 GB | outputs of Prompt 11f: re-run the 11f scripts | kept: run folder |
| .venv | 1.52 GB | python environment: `python3 -m venv .venv` and reinstall | kept: runs these scripts |

All 9 other `data/examples*` / `data/features*` frames together are 0.22 GB (kept).
After the restart (swap released) the free space covered every approved pull, so none of these files had to go.


Not cheap to rebuild (BigQuery re-pull): `data/incoming/fleet_names` (2.97 GB, $12 of scans) and the raw gz under `data/raw/orion`.
<!-- D3-END -->


---

## 0. Metadata: is there any macOS log table anywhere? (expected ~0 GB; INFORMATION_SCHEMA bills 10 MB minimum)

Why: the Windows event logs (`system_events_daily_log`) hold no row for any of the 39,996 Macs (W35: 0 rows), and
the catalogue of `data_oasis_orion_raw_vw` has no macOS log table (unified log, crash reports, kernel panics). Other
datasets of the project were never listed. Use: log signals for the Mac model of Prompt 11c2.

```sql
SELECT schema_name FROM `wmt-ebs-ade-prod`.INFORMATION_SCHEMA.SCHEMATA ORDER BY schema_name;

SELECT table_schema, table_name, table_type
FROM `wmt-ebs-ade-prod`.`region-us`.INFORMATION_SCHEMA.TABLES
WHERE REGEXP_CONTAINS(LOWER(table_name), r'mac|osx|darwin|unified|panic|crash|log|event|jamf')
ORDER BY table_schema, table_name;
```
(If the region is not `us`, read it from `INFORMATION_SCHEMA.SCHEMATA.location` first.) Test after download: if a
macOS log table exists, preview it for free, then dry-run a daily count per PC like `fleet_agg.sql_sys` and test it
as an add-on group of the Mac model (Prompt 11c2).

## 1. Orion's own risk predictions (small tables, from 30 Jul / 9 Sep)

Why: Orion already scores every PC for storage, stability and slowness. These are the baseline the early warning must
beat on the same weeks, and possible inputs (dated per day, so usable without leakage if read as of the window end).

```sql
SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, LOWER(TRIM(computer_name)) AS computer_name,
       LOWER(TRIM(serial_number)) AS serial, prediction_date, storage_risk_level, overall_severity, storage_reasons,
       first_flagged_date, days_in_current_state, is_newly_flagged, flag_disk_low, flag_smart_failure,
       flag_disk_capacity_event, flag_disk_latency, flag_slow_boot, flag_disk_decline, disk_low_worsening,
       cross_stability_signal, disk_severity, smart_severity, disk_free_gb, disk_delta_7d, smart_days_in_window,
       diskcap_event_count_7d, disklat_event_count_7d, slow_boot_count_7d, source_data_date, data_is_stale, load_date
FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.storage_predictions_daily`;

SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, LOWER(TRIM(computer_name)) AS computer_name,
       LOWER(TRIM(serial_number)) AS serial, prediction_date, risk_level, risk_score, risk_reasons, first_flagged_date,
       days_in_current_state, is_newly_flagged, source_data_date, data_is_stale, total_scored, flag_rate, load_date
FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.stability_predictions_daily`;
-- the same column list for slowness_predictions_daily
```
`context_json` is left out (large text; preview it for free first and add it only if it carries readings we lack).
Test after download: AUC / precision of each Orion score against our labels on W36-W39 (the same validation rows as
the folds), and as an add-on input (add-on rule).

## 2. Remediation actions and action targets (small)

Why: an automatic disk cleanup changes the disk readings our model relies on and marks PCs Orion is already acting
on (a confounder of the labels and the "known problem" idea).

```sql
SELECT load_date, run_date, action, action_version, model_version, computer_id, LOWER(TRIM(computer_name)) AS computer_name,
       LOWER(TRIM(serial_number)) AS serial, os, target_key, remediation_tag, dispatched_ts, completed_ts, status,
       retry_count, disk_total_gb_before, disk_free_gb_before, disk_total_gb_after, disk_free_gb_after, freed_mb,
       precondition_detail, error, user_profile_resolved, cleanup_error_count
FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.remediation_action_log`;

SELECT target_id, LOWER(TRIM(serial_number)) AS serial, LOWER(TRIM(computer_name)) AS computer_name, tag_1, tag_count, load_date
FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.tanium_targets_daily`;
-- the same for slowness_tanium_targets_daily and stability_tanium_targets_daily
```
`raw_result`, `target_results` and `user_context` are left out (free text / user names). Prompt D's statistics query
on `remediation_action_log` failed on a billing-limit error: dry-run it alone first. Test after download: (a) remediated
PCs per week among positives / negatives; (b) the folds with remediated PC-days marked and with a "remediated in the
window" input (add-on rule); (c) known-problem rule with "Orion target in the last 14 days" added (alert list check).

## 3. Disk latency (from 12 Aug) and GPU use (from 16 Apr), per PC and day

Why: no pulled reading measures disk latency (disk / slowness tickets are the largest device-health types); GPU use
covers display / slowness faults.

```sql
-- PV() as in scripts/pull/fleet_history.py
SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(load_date, 1, 10) AS day, LOWER(metric_type) AS metric_type,
       COUNT(DISTINCT disk) AS disks, MAX(pv(latency_ms)) AS latency_ms_max, AVG(pv(latency_ms)) AS latency_ms_mean
FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.device_disk_latency_daily_detail`
WHERE computer_name IS NOT NULL
GROUP BY host, day, metric_type
ORDER BY host, day;

SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(load_date, 1, 10) AS day, COUNT(DISTINCT gpu_index) AS gpus,
       MAX(pv(avg_utilization)) AS gpu_avg_util_max, MAX(pv(max_utilization)) AS gpu_max_util_max,
       SUM(pv(sample_count)) AS gpu_samples, ANY_VALUE(gpu_name) AS gpu_name
FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.gpu_utilization_daily_detail`
WHERE computer_name IS NOT NULL
GROUP BY host, day
ORDER BY host, day;
```
Test after download: each as an add-on group of 9 summaries over the window (add-on rule; disk latency on the rows
whose window lies after 12 Aug, as the has-data rule of the add-on contests requires).

## 4. Device-detail columns never pulled (one query, per PC and day)

Why (step 3): `os_install_date` dates a reimage (a repaired PC; also PC age); `device_last_reboot_ts` and
`device_last_online_ts` add reboot and connectivity patterns; `ad_primary_user` is a second route for the caller link
(the `id.suffix` callers did not match `last_logged_in_user`); `custom_tags` and `network_gateway` place the PC in a
site (site-level ticket rates; a route from a ticket's department to its PCs); `computer_id` is a stable machine id
(name changes, the 10 ambiguous names); `cpu_architecture` a segment. The hardware columns (TPM, cores, RAM slots,
BIOS date, Windows 11 readiness) were empty on the catalogue's sample day: **preview several days for free first**
and keep only the columns that are filled.

```sql
SELECT LOWER(TRIM(computer_name)) AS n, SUBSTR(load_date, 1, 10) AS d,
       ANY_VALUE(computer_id) AS computer_id, MAX(os_install_date) AS os_install_date,
       MAX(device_last_reboot_ts) AS device_last_reboot_ts, MAX(device_last_online_ts) AS device_last_online_ts,
       ANY_VALUE(LOWER(TRIM(ad_primary_user))) AS ad_primary_user, ANY_VALUE(custom_tags) AS custom_tags,
       ANY_VALUE(network_gateway) AS network_gateway, ANY_VALUE(cpu_architecture) AS cpu_architecture
       -- add after the free preview, if filled: bios_release_date, cpu_total_cores, cpu_logical_processors,
       -- ram_slots_used, ram_slots_unused, ram_max_capacity_gb, tpm_version, tpm_enabled, win11_tpm_compatible,
       -- win11_processor_compatible, win11_memory_compatible, primary_disk_total_space_gb, primary_disk_free_space_gb
FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.device_daily_detail`
WHERE computer_name IS NOT NULL AND TRIM(computer_name) != '' AND SUBSTR(load_date, 1, 10) >= '2026-02-01'
GROUP BY n, d
ORDER BY n, d;
```
Test after download: days since OS install, reboots per week and offline days as an add-on group (add-on rule);
`ad_primary_user` as a caller link (precision on name-linked tickets >= 90%, then trained with and without, as
Prompt 11c's caller test: CI of the gain must exclude 0); gateway-site ticket rate cross-fitted as Prompt 11e's rates
(add-on rule); `network_gateway` and `ad_primary_user` are identifiers: privacy scan in Prompt 14.

## 5. Performance-category scores for the fleet (store PCs only so far) - **likely over 200 GB: ask**

Why: Orion's eight category health scores (boot, disk latency, logon, system crash, Wi-Fi, app crash, network outage,
network latency) were pulled for store PCs only; they were left out of v5 for coverage reasons and never tested on the
fleet. 3.2 billion rows.

```sql
SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(load_date, 1, 10) AS day,
       MAX(IF(TRIM(performance_key) = 'Boot Time Score', pv(performance_value), NULL)) AS cat_boot_value,
       MAX(IF(TRIM(performance_key) = 'Boot Time Score',
              CASE LOWER(TRIM(health_status)) WHEN 'good' THEN 0 WHEN 'fair' THEN 1 WHEN 'poor' THEN 2 WHEN 'very poor' THEN 3 END, NULL)) AS cat_boot,
       -- the same two lines for 'Disk Latency Score', 'Logon Time Score', 'System Crash Score', 'WiFi Signal Score',
       -- 'App Crash Score', 'Network Outage Score', 'Process Network Latency Score' (ingest.CATEGORY_KEYS)
FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.device_performance_category_daily_detail`
WHERE SUBSTR(load_date, 1, 10) >= '2026-02-01'
GROUP BY host, day
ORDER BY host, day;
```
Dry-run it; if it is over 200 GB, stop and ask (a shorter date range does not reduce the scan). Test after download:
the eight scores as an add-on group (add-on rule).

## 6. Driver class / provider of driver changes - **likely over 200 GB: ask**

Why: driver names are already pulled (top 100 per fleet, Prompt 11c: +0.0217, kept); the class (DiskDrive, Display,
Net ...) would group the changes by device. The drivers view is 5.2 billion rows; the names pull scanned 420 GB.

```sql
WITH r AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(load_date, 1, 10) AS day,
                  driver_class, driver_name, driver_version
           FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.device_drivers_daily_detail`
           WHERE SUBSTR(load_date, 1, 10) >= '2026-02-01'),
     vf AS (SELECT host, driver_class, driver_name, driver_version, MIN(day) AS first_day FROM r GROUP BY 1, 2, 3, 4)
SELECT host, first_day AS day, driver_class, COUNT(*) AS versions_first_seen
FROM vf GROUP BY host, day, driver_class
ORDER BY host, day;
```
Test after download: changes per driver class over the window as an add-on group (add-on rule), beside the kept
driver / app names.

## 7. ServiceNow incidents 1 Feb - 31 May 2026 (API, not BigQuery)

Why: tickets begin 1 Jun, so the 17 weeks W05-W22 of fleet telemetry have no labels; with them the Saturday design
gets 17 more training weeks (the learning curve of Prompt 11c still rose at W23). Pull exactly as
`scripts/pull/snow_history.py` does (one request per day, `sys_created_on` day filter, **`date_filter` "Last 365
days"**: "Last 60 days" silently cuts old days short), into `data/incoming/snow_history_2/`; then the per-day count
check against the API (as `runs/2026-10-24_pull/ticket_completeness.json`) **and a check that every week reaches
`data/tickets/` after the rebuild** (Prompt 11f found W34 missing from the store although its raw file was complete).
About 1.65 million tickets (≈100,000 a week); about 2.5 hours at Prompt 11b's rate. Test after download: the folds with
and without W05-W22 training weeks (switching rule).

## 8. Not needed from the sources (already downloaded, not yet built)

- Retired Mac / other PCs (7,823 PCs, Prompt D) and older readings (Sep 2025 - Jan 2026, Prompt D): filed in
  `data/raw/orion/core_readings_daily/` but not built into `data/fleet/`. Build in Prompt 11c2 (Macs) / when a window
  longer than ~120 days is tested.
- The PC registry must be rebuilt with the serving weeks before each list: 11,761 fleet PCs first seen after 27 Sep are
  not in it, so the served list never scores them (Prompt 11f step 4). No download needed.
- ServiceNow fields with a use that are already in `data/tickets/` (`u_department_*`, `u_resolution_type`,
  `u_knowledge_id`, `u_issue_start`, `correlation_id`, `contact_type`, `opened_by`): no download; tested where they are
  used.

## D4-source (written by Prompt D4-local, 25 Oct 2026): days that need a count in the source

From `runs/2026-10-25_D4local/gaps.csv` (P rows with action 'check in D4-source' and every S row). Scan sizes are Prompt D3's per-column dry runs (`runs/2026-10-24_D3/column_bytes.csv`); every query still needs its own dry run first and stops for approval over 200 GB.

| table | local pull | days flagged (first - last) | what to count | expected scan |
|---|---|---|---|---|
| `device_performance_category_daily_detail` | d3_perf_category | 142 (2026-05-02 - 2026-09-20) | per-day rows and PCs, all days (one query covers every day: the view is not partition-pruned) | load_date + computer_id: 76.5 GB (38.23 + 38.23; with computer_name instead 103.8 GB) |
| `device_drivers_daily_detail` | d3_drivers | 104 (2026-02-08 - 2026-10-23) | per-day rows and PCs, all days | load_date + computer_id: 124.9 GB (62.46 + 62.46) |
| `system_events_daily_log` | fleet_agg | 13 (2026-07-27 - 2026-10-21) | per-day rows and PCs (the fleet_agg days below 90% of the median) | load_date + computer_id: 335.6 GB (167.8 + 167.8) - **over 200 GB: stop and ask** |
| `remediation_action_log` | d3_remediation | 64 (2026-07-14 - 2026-10-23) | per-day rows and PCs incl. the S days 15 Jul - 16 Aug | < 0.01 GB (10 MB minimum) |
| `tanium_targets_daily` | d3_targets/tanium | 31 (2026-09-04 - 2026-10-18) | per-day rows and PCs | < 0.01 GB |
| `slowness_tanium_targets_daily` | slowness_tanium | 7 (2026-09-13 - 2026-09-28) | per-day rows and PCs | 0.01 GB |
| `stability_tanium_targets_daily` | stability_tanium | 4 (2026-09-13 - 2026-10-04) | per-day rows and PCs | < 0.01 GB |
| `stability_predictions_daily` | stability_predictions | 2 (2026-10-04 - 2026-10-05) | per-day rows and PCs | 0.02 GB |
| ServiceNow incidents | files | 2: 2026-10-22, 2026-10-24 (no saved API check; 24 Oct is a pull day) | `totalRowCount` per `sys_created_on` day, `date_filter` 'Last 365 days' | no BigQuery scan |
| macOS log metadata | - | - | done in Prompt D3 (PD3-17): free `list_datasets` / `list_tables` on `wmt-ebs-ade-prod` found 18 datasets and no macOS log table (Jamf device and application lists in `ade_device_data_vw`, `ade_software_data`); left: the same free listing on any other project the team names | 0 bytes (list API) |

SQL shape (one query per table): `SELECT SUBSTR(CAST(load_date AS STRING), 1, 10) AS d, COUNT(*) AS n_rows, COUNT(DISTINCT computer_id) AS n_pcs FROM `wmt-ebs-ade-prod.data_oasis_orion_raw_vw.<table>` WHERE SUBSTR(CAST(load_date AS STRING), 1, 10) BETWEEN '2026-02-01' AND '2026-10-23' GROUP BY d`.
Note: a parallel run of 25 Oct 03:30 (`runs/2026-10-25_D4/`) holds `source_counts.csv` and a 24 Oct ticket file; it has no row in DECISIONS.md or all_results.csv, so Prompt D4-local did not use it. If it is accepted, it may already answer part of this list.

**Closed by Prompt 11g (25 Oct) from the D4 source counts (`runs/2026-10-25_D4/source_counts.csv`, checked sound: DECISIONS G0.1-G0.2); no query is left on this list:** category scores - the source also has only about 36,000 PCs a day 2 May - 20 Sep (Windows scores absent at the source); drivers - the source has ~298,000 PCs every day, the local file holds change events by design; system events - D3 totals equal the source rows every day, the 13 low fleet_agg days have ~300,000 PCs with events in the source; remediation - 70 of 80 source load days have rows (the local file is keyed by run day); targets and stability predictions - local PCs equal source PCs every day; tickets 22 Oct - files equal the D4 API count; 24 Oct is the pull day (files 8,424, API 8,388 at count time, partial).
