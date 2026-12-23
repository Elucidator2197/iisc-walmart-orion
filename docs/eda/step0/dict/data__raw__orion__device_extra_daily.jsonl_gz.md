# data__raw__orion__device_extra_daily.jsonl_gz

- **Source id:** `data__raw__orion__device_extra_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 39 (total 3,093.8 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/device_extra_daily`
- **Rows (full data):** 88,635,583  | **Columns:** 42
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,435,524 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 90.0 s)

## What one row is

one row per computer_name + day (day) (all 4,435,524 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 4,435,524 | 22,446 | 4,413,078 | no |
| computer_name + day (day) | 4,435,524 | 4,435,524 | 0 | yes |
| host | 4,435,524 | 22,446 | 4,413,078 | no |
| host + day (day) | 4,435,524 | 4,435,524 | 0 | yes |
| network_gateway | 4,435,292 | 54,155 | 4,381,137 | no |
| network_gateway + day (day) | 4,435,292 | 2,245,808 | 2,189,484 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,583 | None | 39 | 39 | 331,139 / 2,336,089 / 2,385,452 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_extra_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_device_extra | 88,635,583 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,060 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `host` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-09-22 00:00:00 ; 2026-05-07 00:00:00 ; 2026-02-23 00:00:00 ; 2026-08-04 00:00:00 ; 2026-06-12 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 28,425 |  | <id: 28,425 distinct> |
| `serial` | VARCHAR | 0.00% | 23,240 |  | <id: 23,240 distinct> |
| `cpu_architecture` | VARCHAR | 0.00% | 25 |  | x64-based pc (3,963,549) ; arm64 (464,308) ; x86_64 (5,849) ; tse-error: sensor evaluation timed out (1,024) ; tse-error: query enumeration failed: ... (289) |
| `provisioning_method` | VARCHAR | 0.00% | 87 |  | <string, 87 distinct; length 8/19/46> |
| `provisioning_role` | VARCHAR | 0.00% | 208 |  | autopilot:win10x64.us.dc.wmsc.schaefer ; build:win10x64.cl.store.cl.mpc ; build:win11x64.us.store.us.rxpc ; build:win10x64.us.dc.wmsc.dc ; build:win10x64.mx.store.mx.mpc |
| `win11_tpm_compatible` | VARCHAR | 79.28% | 5 |  | not available in tanium (470,217) ; fail (342,969) ; pass (105,213) ; wmi error (492) ; [no results] (11) |
| `win11_secure_boot_compatible` | VARCHAR | 79.28% | 5 |  | not available in tanium (470,217) ; fail (257,775) ; pass (190,898) ; [no results] (11) ; unknown error (1) |
| `win11_processor_compatible` | VARCHAR | 79.28% | 5 |  | not available in tanium (470,217) ; fail (362,676) ; pass (84,405) ; wmi error (1,593) ; [no results] (11) |
| `win11_memory_compatible` | VARCHAR | 79.28% | 4 |  | not available in tanium (470,217) ; pass (447,737) ; wmi error (937) ; [no results] (11) |
| `cpu_system_type` | VARCHAR | 1.51% | 21 |  | x64-based pc (3,894,560) ; arm64-based pc (455,651) ; not available in tanium (16,733) ; tse-error: sensor evaluation timed out (879) ; tse-error: error (418) |
| `action_lock_status` | VARCHAR | 1.52% | 13 |  | action lock off (4,367,836) ; tse-error: sensor evaluation timed out (105) ; tse-error: failed to send to sensor c... (93) ; tse-error: failed to create pipe: emf... (47) ; tse-error: failed to send to sensor c... (39) |
| `hardware_model` | VARCHAR | 61.70% | 44 |  | not available in tanium ; macbook pro (16-inch, 2023) m2 pro ; macbook pro (16-inch, 2021) m1 pro ; macbook air (m1, 2020) m1 ; macbook pro (16-inch, nov 2024) m4 pro |
| `managed_by` | VARCHAR | 94.54% | 11 |  | co-managed (233,638) ; intune (6,154) ; sccm (1,536) ; unmanaged (752) ; tse-error: failed to send to sensor c... (12) |
| `tpm_ready` | VARCHAR | 94.54% | 3 |  | yes (223,836) ; no (18,063) ; n/a (68) |
| `tpm_activated` | VARCHAR | 94.54% | 3 |  | yes (223,630) ; no (18,269) ; n/a (68) |
| `secure_boot_certificate_status` | VARCHAR | 94.54% | 10 |  | yes (213,495) ; no (28,570) ; tse-error: sensor evaluation timed out (26) ; tse-error: failed to send to sensor c... (17) ; tse-error: el subproceso no consiguió... (4) |
| `tpm_enabled` | VARCHAR | 94.54% | 3 |  | yes (223,630) ; no (18,269) ; n/a (68) |
| `tpm_owned` | VARCHAR | 94.54% | 3 |  | yes (222,480) ; no (19,419) ; n/a (68) |
| `tpm_version` | VARCHAR | 94.54% | 4 |  | 2.0 (222,089) ; not available (17,961) ; 1.2 (1,850) ; not supported (67) |
| `tpm_present` | VARCHAR | 94.54% | 11 |  | yes (224,063) ; no (17,902) ; tse-error: sensor evaluation timed out (87) ; tse-error: failed to send to sensor c... (13) ; tse-error: el subproceso no consiguió... (3) |
| `ad_primary_user` | VARCHAR | 0.01% | 77,744 |  | <id: 77,744 distinct> |
| `custom_tags` | VARCHAR | 0.00% | 51,350 |  | <text: length min 5 / median 237 / max 400> |
| `network_gateway` | VARCHAR | 0.01% | 54,155 |  | <id: 54,155 distinct> |
| `primary_disk_total_space_gb` | DOUBLE | 0.05% | 105 | 56 .. 3996 | 237 ; 236 ; 474 ; 235 ; 255 |
| `primary_disk_free_space_gb` | DOUBLE | 0.04% | 3,604 | 0 .. 2270 | 171 ; 69 ; 178 ; 78 ; 42 |
| `os_available_ram_gb` | DOUBLE | 0.04% | 372 | 3.781 .. 255.2 | 15.81 ; 15.78 ; 15.69 ; 15.73 ; 15.75 |
| `cpu_total_cores` | DOUBLE | 1.92% | 18 | 1 .. 96 | 6 ; 14 ; 4 ; 20 ; 10 |
| `ram_slots_unused` | DOUBLE | 12.31% | 14 | 0 .. 63 | 1 ; 3 ; 0 ; 2 ; 63 |
| `ram_slots_used` | DOUBLE | 12.31% | 7 | 0 .. 8 | 1 ; 8 ; 2 ; 4 ; 3 |
| `cpu_speed` | DOUBLE | 1.92% | 64 | 2 .. 4200 | 1700 ; 3100 ; 2700 ; 1800 ; 2300 |
| `cpu_logical_processors` | DOUBLE | 1.92% | 17 | 1 .. 192 | 6 ; 12 ; 20 ; 8 ; 4 |
| `ram_max_capacity_gb` | DOUBLE | 15.74% | 22 | 4 .. 1024 | 32 ; 64 ; 16 ; 128 ; 257 |
| `cpu_physical_processors` | DOUBLE | 1.92% | 4 | 1 .. 4 | 1 ; 2 ; 4 ; 3 |
| `last_online_days_ago` | BIGINT | 0.00% | 31 | 0 .. 30 | 0 ; 2 ; 4 ; 5 ; 20 |
| `last_reboot_days_ago` | BIGINT | 28.14% | 796 | 0 .. 18325 | 19 ; 27 ; 2 ; 3 ; 7 |
| `os_install_days_ago` | BIGINT | 10.64% | 4,100 | -1 .. 4098 | 2184 ; 1368 ; 229 ; 1629 ; 1317 |
| `first_seen_days_ago` | BIGINT | 0.00% | 502 | 0 .. 501 | 412 ; 275 ; 203 ; 363 ; 311 |
| `bios_release_days_ago` | BIGINT | 10.64% | 5,453 | 18 .. 5677 | 383 ; 1576 ; 433 ; 126 ; 210 |
| `managed_reboot_days_ago` | JSON | 95.17% | 398 |  | <nested> |

Full table: `dict/data__raw__orion__device_extra_daily.jsonl_gz.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `computer_name` and `host` are identical in every row
- `tpm_ready` and `tpm_activated` are identical in the sample but differ in 256 rows
- `tpm_ready` and `tpm_enabled` are identical in the sample but differ in 256 rows
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
