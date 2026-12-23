# data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 39 (total 1,230.3 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_device_extra__device_extra_daily`
- **Rows (full data):** 88,635,583  | **Columns:** 42
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `pc_key` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,425,374 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 58.5 s)

## What one row is

one row per pc_key + date (day) (all 4,425,374 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 4,425,374 | 22,414 | 4,402,960 | no |
| pc_key + date (day) | 4,425,374 | 4,425,374 | 0 | yes |
| pc_key + day (day) | 4,425,374 | 4,425,374 | 0 | yes |
| computer_id | 4,425,374 | 28,575 | 4,396,799 | no |
| computer_id + date (day) | 4,425,374 | 4,425,374 | 0 | yes |
| computer_id + day (day) | 4,425,374 | 4,425,374 | 0 | yes |
| network_gateway | 4,425,134 | 53,078 | 4,372,056 | no |
| network_gateway + date (day) | 4,425,134 | 2,220,502 | 2,204,632 | no |
| network_gateway + day (day) | 4,425,134 | 2,220,502 | 2,204,632 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,583 | None | 39 | 39 | 331,139 / 2,336,089 / 2,385,452 | none |
| `day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,583 | None | 39 | 39 | 331,139 / 2,336,089 / 2,385,452 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 88,635,583 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,060 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 22,414 |  | <id: 22,414 distinct> |
| `date` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-06-18 00:00:00 ; 2026-08-24 00:00:00 ; 2026-08-20 00:00:00 ; 2026-02-10 00:00:00 ; 2026-06-26 00:00:00 |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-06-18 00:00:00 ; 2026-08-24 00:00:00 ; 2026-08-20 00:00:00 ; 2026-02-10 00:00:00 ; 2026-06-26 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 28,575 |  | <id: 28,575 distinct> |
| `serial` | VARCHAR | 0.00% | 23,233 |  | <id: 23,233 distinct> |
| `cpu_architecture` | VARCHAR | 0.00% | 23 |  | x64-based pc (3,951,540) ; arm64 (466,984) ; x86_64 (5,411) ; tse-error: sensor evaluation timed out (764) ; [no results] (180) |
| `provisioning_method` | VARCHAR | 0.00% | 79 |  | <string, 79 distinct; length 8/19/46> |
| `provisioning_role` | VARCHAR | 0.00% | 211 |  | build:win11x64.us.vpc.ho.eus ; build:win11x64.us.store.us.rxpc ; build:win10x64.us.store.us.rxpc ; build:win11x64.us.dc.wmsc.dc ; build:win11x64.us.ho.ho.eus |
| `win11_tpm_compatible` | VARCHAR | 79.37% | 5 |  | not available in tanium (472,547) ; fail (343,505) ; pass (96,390) ; wmi error (499) ; [no results] (7) |
| `win11_secure_boot_compatible` | VARCHAR | 79.37% | 4 |  | not available in tanium (472,547) ; fail (264,404) ; pass (175,990) ; [no results] (7) |
| `win11_processor_compatible` | VARCHAR | 79.37% | 5 |  | not available in tanium (472,547) ; fail (361,305) ; pass (77,970) ; wmi error (1,119) ; [no results] (7) |
| `win11_memory_compatible` | VARCHAR | 79.37% | 5 |  | not available in tanium (472,547) ; pass (439,802) ; wmi error (590) ; [no results] (7) ; fail (2) |
| `cpu_system_type` | VARCHAR | 1.51% | 22 |  | x64-based pc (3,882,207) ; arm64-based pc (458,312) ; not available in tanium (16,734) ; tse-error: sensor evaluation timed out (752) ; tse-error: error (205) |
| `action_lock_status` | VARCHAR | 1.52% | 14 |  | action lock off (4,357,803) ; tse-error: failed to send to sensor c... (104) ; tse-error: sensor evaluation timed out (91) ; tse-error: failed to send to sensor c... (18) ; tse-error: error (17) |
| `hardware_model` | VARCHAR | 61.77% | 44 |  | not available in tanium ; macbook pro (16-inch, nov 2023) m3 pro ; macbook pro (16-inch, nov 2024) m4 pro ; macbook air (15-inch, m3, 2024) m3 ; macbook air (13-inch, m5) m5 |
| `managed_by` | VARCHAR | 94.56% | 10 |  | co-managed (232,088) ; intune (6,245) ; sccm (1,549) ; unmanaged (806) ; tse-error: failed to send to sensor c... (14) |
| `tpm_ready` | VARCHAR | 94.56% | 4 |  | yes (222,649) ; no (17,944) ; n/a (19) ; [no results] (1) |
| `tpm_activated` | VARCHAR | 94.56% | 4 |  | yes (222,569) ; no (18,024) ; n/a (19) ; [no results] (1) |
| `secure_boot_certificate_status` | VARCHAR | 94.56% | 7 |  | yes (212,546) ; no (28,160) ; tse-error: failed to send to sensor c... (13) ; tse-error: sensor evaluation timed out (10) ; tse-error: el subproceso no consiguió... (1) |
| `tpm_enabled` | VARCHAR | 94.56% | 4 |  | yes (222,569) ; no (18,024) ; n/a (19) ; [no results] (1) |
| `tpm_owned` | VARCHAR | 94.56% | 4 |  | yes (221,682) ; no (18,911) ; n/a (19) ; [no results] (1) |
| `tpm_version` | VARCHAR | 94.56% | 5 |  | 2.0 (220,823) ; not available (17,825) ; 1.2 (1,945) ; not supported (19) ; [no results] (1) |
| `tpm_present` | VARCHAR | 94.56% | 7 |  | yes (222,843) ; no (17,767) ; tse-error: sensor evaluation timed out (65) ; tse-error: failed to receive from sen... (15) ; tse-error: failed to send to sensor c... (12) |
| `ad_primary_user` | VARCHAR | 0.01% | 75,305 |  | <id: 75,305 distinct> |
| `custom_tags` | VARCHAR | 0.00% | 51,545 |  | <text: length min 5 / median 236 / max 400> |
| `network_gateway` | VARCHAR | 0.01% | 53,078 |  | <id: 53,078 distinct> |
| `primary_disk_total_space_gb` | DOUBLE | 0.04% | 91 | 46 .. 3809 | 128 ; 474 ; 236 ; 237 ; 494 |
| `primary_disk_free_space_gb` | DOUBLE | 0.04% | 3,319 | 0 .. 3707 | 64 ; 396 ; 62 ; 163 ; 180 |
| `os_available_ram_gb` | DOUBLE | 0.03% | 365 | 2.856 .. 128 | 16 ; 31.46 ; 15.75 ; 31.46 ; 36 |
| `cpu_total_cores` | VARCHAR | 1.92% | 15 |  | 6.0 (1,165,744) ; 4.0 (957,157) ; 14.0 (527,448) ; 12.0 (494,705) ; 10.0 (446,228) |
| `ram_slots_unused` | VARCHAR | 12.39% | 11 |  | 0.0 (1,669,926) ; 1.0 (1,616,028) ; 63.0 (217,959) ; 2.0 (141,491) ; 3.0 (126,777) |
| `ram_slots_used` | VARCHAR | 12.39% | 7 |  | 1.0 (1,959,461) ; 2.0 (1,083,780) ; 8.0 (759,346) ; 4.0 (38,951) ; 3.0 (35,170) |
| `cpu_speed` | VARCHAR | 1.92% | 63 |  | 2790.0 ; 2400.0 ; 2690.0 ; 3100.0 ; 2100.0 |
| `cpu_logical_processors` | VARCHAR | 1.92% | 19 |  | 12.0 (1,296,786) ; 8.0 (675,202) ; 4.0 (580,061) ; 20.0 (486,751) ; 14.0 (465,853) |
| `ram_max_capacity_gb` | VARCHAR | 15.53% | 24 |  | 64.0 (1,768,947) ; 32.0 (1,273,157) ; 16.0 (258,671) ; 257.0 (215,469) ; 128.0 (194,479) |
| `cpu_physical_processors` | VARCHAR | 1.92% | 3 |  | 1.0 (4,123,547) ; 2.0 (209,596) ; 4.0 (7,377) |
| `last_online_days_ago` | BIGINT | 0.00% | 31 | 0 .. 30 | 0 ; 5 ; 17 ; 1 ; 30 |
| `last_reboot_days_ago` | BIGINT | 28.12% | 639 | 0 .. 18327 | 2 ; 5 ; 18 ; 8 ; 131 |
| `os_install_days_ago` | BIGINT | 10.71% | 4,372 | -1 .. 41519 | 392 ; 277 ; 261 ; 1569 ; 18 |
| `first_seen_days_ago` | BIGINT | 0.00% | 502 | 0 .. 501 | 273 ; 277 ; 261 ; 225 ; 18 |
| `bios_release_days_ago` | BIGINT | 10.70% | 5,268 | 14 .. 5561 | 1254 ; 294 ; 1317 ; 382 ; 1705 |
| `managed_reboot_days_ago` | JSON | 95.44% | 403 |  | <nested> |

Full table: `dict/data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `cpu_total_cores`: stored as text but 100.0% of sampled values are numbers
- `ram_slots_unused`: stored as text but 100.0% of sampled values are numbers
- `ram_slots_used`: stored as text but 100.0% of sampled values are numbers
- `cpu_speed`: stored as text but 100.0% of sampled values are numbers
- `cpu_logical_processors`: stored as text but 100.0% of sampled values are numbers
- `ram_max_capacity_gb`: stored as text but 100.0% of sampled values are numbers
- `cpu_physical_processors`: stored as text but 100.0% of sampled values are numbers
- `date` and `day` are identical in every row
- `tpm_ready` and `tpm_activated` are identical in the sample but differ in 294 rows
- `tpm_ready` and `tpm_enabled` are identical in the sample but differ in 294 rows
- `tpm_ready` and `tpm_present` are identical in the sample but differ in 287 rows
- NOTE: file read with the fallback reader (mixed-type columns cast to text per file); first error was: ConversionException: Conversion Error: Error while reading file "<project>/data/store/fleet/extra/d3_device_extra__device_extra_daily/2026-W06.parquet": failed to cast column "cpu_system_type" from type VARCHAR to JSON: : Malformed JSON at byte 0 of input: unexpected character.  Input: "x64-based pc"  In file "<project>/data/store/fleet/extra/d3_device_extra__device_extra_daily/2026-W06.parquet" the column "cpu_system_type" has type VARCHAR, but we ar
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `pc_key` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.

## Schema variation between files

Columns whose arrow type differs between files: `cpu_total_cores`: string in 1 files, double in 38 files; `ram_slots_unused`: string in 1 files, double in 38 files; `ram_slots_used`: string in 1 files, double in 38 files; `cpu_speed`: string in 1 files, double in 38 files; `cpu_logical_processors`: string in 1 files, double in 38 files; `ram_max_capacity_gb`: string in 1 files, double in 38 files; `cpu_physical_processors`: string in 1 files, double in 38 files
