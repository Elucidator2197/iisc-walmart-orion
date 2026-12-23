# data__raw__orion__device_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__device_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 94 (total 1,561.9 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/device_daily_detail`
- **Rows (full data):** 35,486,450  | **Columns:** 58
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 1,771,609 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 44.6 s)

## What one row is

no tested key is unique. Closest: serial_number + dataproc_processed_ts (day) -> 28,772 rows, 28,648 distinct, 124 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 1,771,609 | 19,725 | 1,751,884 | no |
| computer_name + load_date (day) | 1,771,609 | 1,464,230 | 307,379 | no |
| computer_name + dataproc_processed_ts (day) | 28,772 | 28,571 | 201 | no |
| serial_number | 1,646,399 | 19,713 | 1,626,686 | no |
| serial_number + load_date (day) | 1,646,399 | 1,471,900 | 174,499 | no |
| serial_number + dataproc_processed_ts (day) | 28,772 | 28,648 | 124 | no |
| operating_system_build_number | 1,646,399 | 232 | 1,646,167 | no |
| operating_system_build_number + load_date (day) | 1,646,399 | 12,783 | 1,633,616 | no |
| operating_system_build_number + dataproc_processed_ts (day) | 28,772 | 1,994 | 26,778 | no |
| network_gateway | 28,772 | 1,556 | 27,216 | no |
| network_gateway + load_date (day) | 28,772 | 25,024 | 3,748 | no |
| network_gateway + dataproc_processed_ts (day) | 28,772 | 25,024 | 3,748 | no |
| serial_number + dataproc_processed_ts (day) + cpu_system_type | 28,772 | 28,648 | 124 | no |
| serial_number + dataproc_processed_ts (day) + cpu_physical_processors | 28,772 | 28,648 | 124 | no |
| serial_number + dataproc_processed_ts (day) + win11_processor_compatible | 28,772 | 28,648 | 124 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **143,057** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on serial_number + dataproc_processed_ts (day): 124 keys appear more than once, 124 surplus rows; 122 of those keys have identical copies (same values), 2 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 35,486,450 | None | 14 | 14 | 1,151 / 2,871,021 / 2,916,903 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:51:27.171543 | 2026-09-13 13:27:44.707722 | 586,743 | None | 7 | 7 | 74,383 / 85,396 / 89,127 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 12:21:26 | 586,743 | None | 7 | 7 | 74,383 / 85,396 / 89,127 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 29,467,669 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 395,423 |
| backfill_extra | 2,520,425 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 33,344 |
| option_a | 1,140,982 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 17,193 |
| fresh_controls | 701,029 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 10,229 |
| option_a_topup | 466,002 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 7,723 |
| sep_controls | 456,059 | 1 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 10,194 |
| oct_extend | 430,336 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,329 |
| new_pcs | 144,687 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,565 |
| sep_incident_pull | 130,684 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,060 |
| text_pcs | 28,577 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 19,725 |  | <id: 19,725 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-07-29 00:00:00 ; 2026-09-22 00:00:00 ; 2026-08-21 00:00:00 ; 2026-10-05 00:00:00 ; 2026-08-09 00:00:00 |
| `operating_system` | VARCHAR | 7.07% | 19 |  | Windows 11 Enterprise (1,262,760) ; macOS (191,542) ; Windows 10 Enterprise (132,142) ; Windows 11 企业版 (37,015) ; Windows 11 Enterprise multi-session (15,547) |
| `os_version` | VARCHAR | 7.14% | 51 |  | 10.0 ; 26.3 ; 26.5.1 ; 26.6.2 ; 26.5 |
| `operating_system_build_number` | VARCHAR | 7.08% | 232 |  | <id: 232 distinct> |
| `os_release_id` | VARCHAR | 7.08% | 17 |  | 24H2 (923,881) ; 25H2 (361,683) ; Not Available in Tanium (192,518) ; 22H2 (133,526) ; 23H2 (30,909) |
| `bios_version` | VARCHAR | 7.08% | 708 |  | <string, 708 distinct; length 0/6/105> |
| `device_uptime_days` | VARCHAR | 7.08% | 414 |  | <id: 414 distinct> |
| `disk_used_percent` | VARCHAR | 7.09% | 31,463 |  | <text: length min 0 / median 6 / max 1536> |
| `disk_free_space_gb` | VARCHAR | 7.08% | 47,867 |  | <text: length min 0 / median 9 / max 1570> |
| `disk_total_space_gb` | VARCHAR | 7.08% | 9,136 |  | <text: length min 0 / median 9 / max 1563> |
| `ram_gb` | VARCHAR | 7.07% | 21 |  | 16.0000 (860,615) ; 32.0000 (464,472) ; 8.0000 (139,802) ; 48.0000 (69,490) ; 36.0000 (40,894) |
| `cpu` | VARCHAR | 7.12% | 191 |  | <string, 191 distinct; length 0/30/42> |
| `model` | VARCHAR | 7.09% | 286 |  | OptiPlex 3080 ; ThinkPad P1 Gen 8 ; Azure Virtual Machine ; ThinkPad P1 Gen 7 ; Mac16,7 |
| `manufacturer` | VARCHAR | 7.07% | 18 |  | Dell Inc. (931,031) ; HP (283,925) ; Apple (192,475) ; LENOVO (134,394) ; VMware, Inc. (51,625) |
| `chassis_type` | VARCHAR | 7.07% | 65 |  | Desktop ; Notebook ; Virtual ; Mac16,7 ; Space Saving |
| `is_virtual` | VARCHAR | 7.07% | 13 |  | No (1,547,456) ; Yes (98,318) ; TSE-Error: Error (209) ; TSE-Error: Sensor evaluation timed out (182) ; [no results] (109) |
| `country` | VARCHAR | 83.40% | 10 |  |  (1,352,395) ; Not Available in Tanium (192,518) ; US (93,090) ; IN (6,457) ; CL (989) |
| `device_role_type` | VARCHAR | 7.07% | 9 |  | Standard (970,701) ; Kiosk (400,695) ; Not Available in Tanium (192,518) ; Empty string found (69,557) ; Not Provided (7,188) |
| `serial_number` | VARCHAR | 7.07% | 19,713 |  | <id: 19,713 distinct> |
| `reboot_required` | VARCHAR | 7.08% | 48 |  | <text: length min 0 / median 133 / max 262> |
| `domain` | VARCHAR | 7.07% | 32 |  | <string, 32 distinct; length 0/15/118> |
| `last_logged_in_user` | VARCHAR | 91.31% | 5,051 |  | <id: 5,051 distinct> |
| `computer_id` | VARCHAR | 98.38% | 692 |  | <id: 692 distinct> |
| `device_ipv4_address` | VARCHAR | 98.38% | 4,183 |  | <id: 4,183 distinct> |
| `network_dns_server` | VARCHAR | 98.38% | 801 |  | <string, 801 distinct; length 0/27/99> |
| `network_gateway` | VARCHAR | 98.38% | 1,556 |  | <id: 1,556 distinct> |
| `device_last_online_ts` | VARCHAR | 98.38% | 9,202 |  | <id: 9,202 distinct> |
| `device_last_reboot_ts` | VARCHAR | 98.38% | 5,859 |  | <id: 5,859 distinct> |
| `os_install_date` | VARCHAR | 98.38% | 483 |  | <string, 483 distinct; length 8/9/60> |
| `dataproc_processed_ts` | VARCHAR | 98.38% | 98 |  | 2026-08-20 12:54:47.830483+00:00 ; 2026-08-24 12:57:36.823539+00:00 ; 2026-08-19 13:02:30.727740+00:00 ; 2026-08-23 12:53:54.909711+00:00 ; 2026-07-28 12:53:11.364634+00:00 |
| `tanium_collected_ts` | VARCHAR | 98.38% | 98 |  | 2026-08-20 11:15:57+00:00 ; 2026-08-24 11:16:02+00:00 ; 2026-08-19 11:15:57+00:00 ; 2026-08-23 11:15:56+00:00 ; 2026-07-28 11:15:56+00:00 |
| `ad_primary_user` | VARCHAR | 98.38% | 1,216 |  | <id: 1,216 distinct> |
| `cpu_architecture` | VARCHAR | 98.38% | 5 |  | x64-based PC (24,624) ; arm64 (4,066) ; x86_64 (37) ; TSE-Error: Query enumeration failed: ... (34) ; TSE-Error: Sensor evaluation timed out (11) |
| `custom_tags` | VARCHAR | 98.38% | 1,118 |  | <text: length min 0 / median 239 / max 441> |
| `provisioning_method` | VARCHAR | 98.38% | 38 |  | <string, 38 distinct; length 9/19/42> |
| `device_first_seen_ts` | VARCHAR | 98.38% | 707 |  | <id: 707 distinct> |
| `win11_tpm_compatible` | VARCHAR | 99.64% | 4 |  |  (22,303) ; Not Available in Tanium (4,103) ; Fail (1,993) ; Pass (367) |
| `primary_disk_total_space_gb` | VARCHAR | 98.38% | 30 |  | 236.0000 (10,982) ; 474.0000 (4,297) ; 494.0000 (3,083) ; 237.0000 (2,555) ; 475.0000 (2,054) |
| `win11_secure_boot_compatible` | VARCHAR | 99.64% | 4 |  |  (22,303) ; Not Available in Tanium (4,103) ; Fail (1,350) ; Pass (1,010) |
| `fqdn` | VARCHAR | 98.38% | 981 |  | <id: 981 distinct> |
| `os_available_ram_gb` | VARCHAR | 98.38% | 104 |  | 15.4561 ; 31.4561 ; 15.6914 ; 15.7207 ; 15.6963 |
| `provisioning_role` | VARCHAR | 98.38% | 71 |  | BUILD:Win11x64.US.STORE.US.MPC ; BUILD:Win11x64.US.STORE.US.RXPC ; BUILD:WIN10x64.US.STORE.US.DVRPC ; BUILD:WIN10X64.US.STORE.US.MPT ; BUILD:Win11x64.CN.DC.CN.EUS |
| `primary_disk_free_space_gb` | VARCHAR | 98.38% | 923 |  | 299.0000 ; 392.0000 ; 683.0000 ; 158.0000 ; 319.0000 |
| `win11_processor_compatible` | VARCHAR | 99.64% | 5 |  |  (22,303) ; Not Available in Tanium (4,103) ; Fail (1,957) ; Pass (360) ; WMI Error (43) |
| `bios_release_date` | VARCHAR | 98.38% | 151 |  | <string, 151 distinct; length 0/10/38> |
| `win11_memory_compatible` | VARCHAR | 99.64% | 4 |  |  (22,303) ; Not Available in Tanium (4,103) ; Pass (2,319) ; WMI Error (41) |
| `last_managed_reboot_triggered_ts` | VARCHAR | 99.68% | 39 |  | <string, 39 distinct; length 0/0/23> |
| `cpu_total_cores` | VARCHAR | 98.38% | 12 |  | 6 (7,125) ; 4 (4,821) ; 12 (3,807) ; 14 (3,782) ; 8 (2,754) |
| `ram_slots_unused` | VARCHAR | 98.61% | 9 |  | 0 (10,342) ; 1 (10,275) ;  (4,137) ; 3 (1,328) ; 2 (1,035) |
| `cpu_speed` | VARCHAR | 98.38% | 43 |  | <string, 43 distinct; length 0/8/8> |
| `cpu_logical_processors` | VARCHAR | 98.38% | 15 |  | 12 (8,007) ; 8 (4,585) ; 14 (3,755) ; 20 (3,547) ; 4 (3,356) |
| `ram_max_capacity_gb` | VARCHAR | 98.38% | 13 |  | 64 GB (10,809) ; 32 GB (7,696) ; N/A on Mac (4,101) ; 128 GB (2,297) ; Error / Unknown (1,504) |
| `ram_slots_used` | VARCHAR | 98.38% | 7 |  | 1 (12,490) ; 2 (5,989) ; 8 (5,354) ; N/A on Mac (4,103) ; 3 (439) |
| `cpu_system_type` | VARCHAR | 98.38% | 4 |  | x64-based PC (24,646) ; arm64-based PC (4,066) ; TSE-Error: Error (34) ; TSE-Error: Sensor evaluation timed out (8) |
| `action_lock_status` | VARCHAR | 98.38% | 3 |  | Action Lock Off (28,766) ;  (5) ; TSE-Error: Failed to send to sensor c... (1) |
| `cpu_physical_processors` | VARCHAR | 98.38% | 4 |  | 1 (27,825) ; 2 (840) ; 4 (47) ;  (42) |
| `hardware_model` | VARCHAR | 98.38% | 13 |  | Not Available in Tanium (24,669) ; MacBook Pro (16-inch, Nov 2024) M4 Pro (1,512) ; MacBook Pro (16-inch, Nov 2023) M3 Pro (1,175) ; MacBook Pro (16-inch, 2021) M1 Pro (477) ; MacBook Air (15-inch, M3, 2024) M3 (302) |

Full table: `dict/data__raw__orion__device_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `os_version`: 0.1% blank strings (not null)
- `operating_system_build_number`: 0.0% blank strings (not null)
- `os_release_id`: 0.0% blank strings (not null)
- `bios_version`: 0.0% blank strings (not null)
- `device_uptime_days`: 0.0% blank strings (not null)
- `disk_used_percent`: 0.0% blank strings (not null)
- `disk_free_space_gb`: 0.0% blank strings (not null)
- `disk_total_space_gb`: 0.0% blank strings (not null)
- `ram_gb`: stored as text but 100.0% of sampled values are numbers
- `cpu`: 0.0% blank strings (not null)
- `model`: 0.0% blank strings (not null)
- `manufacturer`: 0.0% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)
- `is_virtual`: 0.0% blank strings (not null)
- `country`: 76.3% blank strings (not null)
- `serial_number`: 0.0% blank strings (not null)
- `reboot_required`: 0.0% blank strings (not null)
- `domain`: 0.0% blank strings (not null)
- `last_logged_in_user`: 0.0% blank strings (not null)
- `device_ipv4_address`: 0.0% blank strings (not null)
- `network_dns_server`: 0.0% blank strings (not null)
- `network_gateway`: 0.0% blank strings (not null)
- `device_last_online_ts`: 0.0% blank strings (not null)
- `device_last_reboot_ts`: 0.0% blank strings (not null)
- `ad_primary_user`: 0.0% blank strings (not null)
- `custom_tags`: 0.0% blank strings (not null)
- `win11_tpm_compatible`: 1.3% blank strings (not null)
- `primary_disk_total_space_gb`: stored as text but 100.0% of sampled values are numbers
- `win11_secure_boot_compatible`: 1.3% blank strings (not null)
- `os_available_ram_gb`: stored as text but 100.0% of sampled values are numbers
- `primary_disk_free_space_gb`: stored as text but 100.0% of sampled values are numbers
- `win11_processor_compatible`: 1.3% blank strings (not null)
- `bios_release_date`: 0.0% blank strings (not null)
- `win11_memory_compatible`: 1.3% blank strings (not null)
- `last_managed_reboot_triggered_ts`: 1.3% blank strings (not null)
- `cpu_total_cores`: stored as text but 100.0% of sampled values are numbers
- `cpu_total_cores`: 0.0% blank strings (not null)
- `ram_slots_unused`: stored as text but 100.0% of sampled values are numbers
- `ram_slots_unused`: 0.2% blank strings (not null)
- `cpu_speed`: 0.0% blank strings (not null)
- `cpu_logical_processors`: stored as text but 100.0% of sampled values are numbers
- `cpu_logical_processors`: 0.0% blank strings (not null)
- `ram_max_capacity_gb`: 0.0% blank strings (not null)
- `action_lock_status`: 0.0% blank strings (not null)
- `cpu_physical_processors`: stored as text but 100.0% of sampled values are numbers
- `cpu_physical_processors`: 0.0% blank strings (not null)
- 496,364 of 35,486,450 rows have a primary-date week different from the week in their file path
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
