# archive__data_old__daily__extra__device_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__device_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 78.7 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/device_daily_detail`
- **Rows:** 5,343,521  | **Columns:** 60
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 5.8 s)

## What one row is

no tested key is unique. Closest: network_dns_server + load_date (day) + cpu_logical_processors -> 569,915 rows, 300,605 distinct, 269,310 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 5,343,521 | 39,701 | 5,303,820 | no |
| computer_name + load_date (day) | 5,343,521 | 2,795,385 | 2,548,136 | no |
| computer_name + day (day) | 5,343,521 | 2,795,385 | 2,548,136 | no |
| host | 5,343,521 | 37,228 | 5,306,293 | no |
| host + load_date (day) | 5,343,521 | 2,792,397 | 2,551,124 | no |
| host + day (day) | 5,343,521 | 2,792,397 | 2,551,124 | no |
| operating_system_build_number | 2,849,374 | 288 | 2,849,086 | no |
| operating_system_build_number + load_date (day) | 2,849,374 | 16,268 | 2,833,106 | no |
| operating_system_build_number + day (day) | 2,849,374 | 16,268 | 2,833,106 | no |
| network_dns_server | 569,915 | 8,591 | 561,324 | no |
| network_dns_server + load_date (day) | 569,915 | 214,722 | 355,193 | no |
| network_dns_server + day (day) | 569,915 | 214,722 | 355,193 | no |
| network_dns_server + load_date (day) + cpu_physical_processors | 569,915 | 215,359 | 354,556 | no |
| network_dns_server + load_date (day) + win11_processor_compatible | 569,915 | 236,786 | 333,129 | no |
| network_dns_server + load_date (day) + cpu_system_type | 569,915 | 217,559 | 352,356 | no |
| network_dns_server + load_date (day) + device_role_type | 569,915 | 245,154 | 324,761 | no |
| network_dns_server + load_date (day) + ram_slots_unused | 569,915 | 261,900 | 308,015 | no |
| network_dns_server + load_date (day) + ram_slots_used | 569,915 | 264,008 | 305,907 | no |
| network_dns_server + load_date (day) + cpu_logical_processors | 569,915 | 300,605 | 269,310 | no |
| network_dns_server + load_date (day) + os_release_id | 569,915 | 249,279 | 320,636 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on network_dns_server + load_date (day): 66,921 keys appear more than once, 355,193 surplus rows; 0 of those keys have identical copies (same values), 66,921 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 5,343,521 | 0 | 14 | 14 | 1,151 / 426,480 / 447,595 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 5,343,521 | 0 | 14 | 14 | 1,151 / 426,480 / 447,595 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__device_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 5,343,521 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 39,701 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 37,228 |  | <id: 37,228 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-09-16 ; 2026-08-14 ; 2026-09-01 ; 2026-08-09 ; 2026-10-16 |
| `computer_name` | VARCHAR | 0.00% | 39,701 |  | <id: 39,701 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-09-16 ; 2026-08-14 ; 2026-09-01 ; 2026-08-09 ; 2026-10-16 |
| `operating_system` | VARCHAR | 46.68% | 22 |  | Windows 11 Enterprise (1,990,124) ; macOS (610,756) ; Windows 10 Enterprise (181,717) ; Windows 11 企业版 (34,021) ; Windows 11 Enterprise multi-session (20,087) |
| `os_version` | VARCHAR | 46.74% | 52 |  | 10.0 ;  ; 26.7.1 ; 26.5.2 ; 26.6.2 |
| `operating_system_build_number` | VARCHAR | 46.69% | 288 |  | <id: 288 distinct> |
| `os_release_id` | VARCHAR | 46.68% | 19 |  | 24H2 (1,315,134) ; 25H2 (691,209) ; Not Available in Tanium (613,976) ; 22H2 (183,430) ; 23H2 (41,763) |
| `bios_version` | VARCHAR | 46.68% | 754 |  | <string, 754 distinct; length 0/7/105> |
| `device_uptime_days` | VARCHAR | 46.68% | 480 |  | <id: 480 distinct> |
| `disk_used_percent` | VARCHAR | 46.69% | 102,184 |  | <text: length min 0 / median 6 / max 3861> |
| `disk_free_space_gb` | VARCHAR | 46.69% | 138,644 |  | <text: length min 0 / median 9 / max 3949> |
| `disk_total_space_gb` | VARCHAR | 46.69% | 34,448 |  | <text: length min 0 / median 9 / max 5433> |
| `ram_gb` | VARCHAR | 46.68% | 21 |  | 16.0000 (1,195,660) ; 32.0000 (942,135) ; 48.0000 (223,065) ; 8.0000 (190,854) ; 36.0000 (136,691) |
| `cpu` | VARCHAR | 46.70% | 191 |  | <string, 191 distinct; length 0/30/42> |
| `model` | VARCHAR | 46.68% | 298 |  | OptiPlex SFF 7020 ; Mac16,7 ; Mac14,10 ; VMware7,1 ; OptiPlex 3050 |
| `manufacturer` | VARCHAR | 46.68% | 25 |  | Dell Inc. (1,444,971) ; Apple (613,885) ; HP (335,385) ; LENOVO (306,819) ; Microsoft Corporation (89,027) |
| `chassis_type` | VARCHAR | 46.68% | 70 |  | Desktop ; Mac16,7 ; Mac14,10 ; Virtual ; Notebook |
| `is_virtual` | VARCHAR | 46.68% | 16 |  | No (2,705,251) ; Yes (143,190) ; TSE-Error: Sensor evaluation timed out (313) ; [no results] (237) ;  (121) |
| `country` | VARCHAR | 82.91% | 11 |  |  (1,935,993) ; Not Available in Tanium (613,976) ; US (267,105) ; IN (28,460) ; CL (1,266) |
| `device_role_type` | VARCHAR | 46.68% | 9 |  | Standard (1,554,040) ; Not Available in Tanium (613,976) ; Kiosk (550,108) ; Empty string found (114,333) ; Not Provided (8,908) |
| `serial_number` | VARCHAR | 46.68% | 38,642 |  | <id: 38,642 distinct> |
| `reboot_required` | VARCHAR | 46.69% | 64 |  | <text: length min 0 / median 133 / max 262> |
| `domain` | VARCHAR | 46.68% | 31 |  | <string, 31 distinct; length 0/17/97> |
| `n_raw` | BIGINT | 0.00% | 81 | 1 .. 105 | 1 ; 2 ; 67 ; 12 ; 13 |
| `device_ipv4_address` | VARCHAR | 89.34% | 80,096 |  | <id: 80,096 distinct> |
| `network_dns_server` | VARCHAR | 89.34% | 8,591 |  | <id: 8,591 distinct> |
| `network_gateway` | VARCHAR | 89.34% | 19,433 |  | <id: 19,433 distinct> |
| `device_last_online_ts` | VARCHAR | 89.34% | 42,559 |  | <id: 42,559 distinct> |
| `device_last_reboot_ts` | VARCHAR | 89.34% | 113,948 |  | <id: 113,948 distinct> |
| `last_logged_in_user` | VARCHAR | 42.67% | 92,285 |  | <id: 92,285 distinct> |
| `os_install_date` | VARCHAR | 89.33% | 2,313 |  | <id: 2,313 distinct> |
| `ad_primary_user` | VARCHAR | 89.34% | 24,785 |  | <id: 24,785 distinct> |
| `cpu_architecture` | VARCHAR | 89.33% | 9 |  | x64-based PC (481,774) ; arm64 (87,573) ; x86_64 (339) ; [no results] (93) ; TSE-Error: Sensor evaluation timed out (73) |
| `custom_tags` | VARCHAR | 89.34% | 12,681 |  | <text: length min 0 / median 239 / max 457> |
| `provisioning_method` | VARCHAR | 89.33% | 68 |  | <string, 68 distinct; length 8/19/42> |
| `device_first_seen_ts` | VARCHAR | 89.33% | 12,148 |  | <id: 12,148 distinct> |
| `win11_tpm_compatible` | VARCHAR | 97.50% | 6 |  |  (436,317) ; Not Available in Tanium (87,940) ; Fail (39,011) ; Pass (6,438) ; WMI Error (58) |
| `primary_disk_total_space_gb` | VARCHAR | 89.33% | 75 |  | 128.0000 ; 995.0000 ; 236.0000 ; 494.0000 ; 474.0000 |
| `win11_secure_boot_compatible` | VARCHAR | 97.50% | 6 |  |  (436,317) ; Not Available in Tanium (87,940) ; Fail (29,096) ; Pass (16,409) ; [no results] (4) |
| `fqdn` | VARCHAR | 89.33% | 19,492 |  | <id: 19,492 distinct> |
| `os_available_ram_gb` | VARCHAR | 89.33% | 274 |  | 15.9990 ; 64.0000 ; 7.6348 ; 36.0000 ; 15.7529 |
| `provisioning_role` | VARCHAR | 89.33% | 162 |  | BUILD:Win11x64.US.VPC.HO.EUS ; Not Available in Tanium ; BUILD:WIN10x64.MX.STORE.MX.MPC ; BUILD:WIN10x64.US.STORE.US.RXCO ; BUILD:Win11x64.CL.HO.CL.EUS |
| `primary_disk_free_space_gb` | VARCHAR | 89.33% | 2,123 |  | <id: 2,123 distinct> |
| `win11_processor_compatible` | VARCHAR | 97.50% | 6 |  |  (436,317) ; Not Available in Tanium (87,940) ; Fail (40,668) ; Pass (4,645) ; WMI Error (194) |
| `bios_release_date` | VARCHAR | 89.34% | 476 |  | <string, 476 distinct; length 0/10/120> |
| `win11_memory_compatible` | VARCHAR | 97.50% | 5 |  |  (436,317) ; Not Available in Tanium (87,940) ; Pass (45,441) ; WMI Error (66) ; [no results] (4) |
| `last_managed_reboot_triggered_ts` | VARCHAR | 97.81% | 790 |  | <string, 790 distinct; length 0/0/23> |
| `cpu_total_cores` | VARCHAR | 89.34% | 15 |  | 6 (129,610) ; 4 (101,498) ; 14 (76,587) ; 12 (73,114) ; 8 (54,273) |
| `ram_slots_unused` | VARCHAR | 90.98% | 13 |  | 0 (219,790) ; 1 (185,270) ;  (87,966) ; 63 (22,562) ; 3 (21,286) |
| `cpu_speed` | VARCHAR | 89.34% | 60 |  | <string, 60 distinct; length 0/8/8> |
| `cpu_logical_processors` | VARCHAR | 89.34% | 16 |  | 12 (157,263) ; 8 (85,981) ; 4 (77,504) ; 14 (72,140) ; 20 (67,118) |
| `ram_max_capacity_gb` | VARCHAR | 89.34% | 29 |  | 64 GB (219,587) ; 32 GB (139,873) ; N/A on Mac (87,885) ; Error / Unknown (35,532) ; 128 GB (33,447) |
| `ram_slots_used` | VARCHAR | 89.34% | 13 |  | 1 (229,293) ; 2 (128,287) ; 8 (104,772) ; N/A on Mac (87,882) ; 3 (13,833) |
| `cpu_system_type` | VARCHAR | 89.34% | 6 |  | x64-based PC (482,086) ; arm64-based PC (87,551) ; TSE-Error: Sensor evaluation timed out (43) ; TSE-Error: Error (35) ; TSE-Error: Failed to send to sensor c... (21) |
| `action_lock_status` | VARCHAR | 89.34% | 8 |  | Action Lock Off (569,629) ;  (233) ; TSE-Error: Sensor evaluation timed out (24) ; TSE-Error: Failed to send to sensor c... (22) ; [no results] (4) |
| `cpu_physical_processors` | VARCHAR | 89.34% | 4 |  | 1 (546,966) ; 2 (21,513) ; 4 (1,158) ;  (101) |
| `hardware_model` | VARCHAR | 89.34% | 43 |  | Not Available in Tanium ; MacBook Pro (16-inch, Nov 2024) M4 Max ; MacBook Pro (14-inch, Nov 2023) M3 Pro ; MacBook Pro (16-inch, M5 Pro) M5 Pro ; MacBook Pro (16-inch, Nov 2024) M4 Pro |
| `pulls` | VARCHAR | 0.00% | 15 |  | backfill_extra (2,494,147) ; fresh_controls (681,986) ; option_a (541,355) ; option_a+sep_controls (456,059) ; option_a_topup (452,518) |
| `pc_key` | VARCHAR | 0.00% | 37,228 |  | <id: 37,228 distinct> |

Full table: `dict/archive__data_old__daily__extra__device_daily_detail.parquet.columns.csv`.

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
- `country`: 36.2% blank strings (not null)
- `serial_number`: 0.0% blank strings (not null)
- `reboot_required`: 0.0% blank strings (not null)
- `domain`: 0.0% blank strings (not null)
- `device_ipv4_address`: 0.0% blank strings (not null)
- `network_dns_server`: 0.0% blank strings (not null)
- `network_gateway`: 0.0% blank strings (not null)
- `device_last_online_ts`: 0.0% blank strings (not null)
- `device_last_reboot_ts`: 0.0% blank strings (not null)
- `last_logged_in_user`: 0.0% blank strings (not null)
- `ad_primary_user`: 0.0% blank strings (not null)
- `custom_tags`: 0.0% blank strings (not null)
- `win11_tpm_compatible`: 8.2% blank strings (not null)
- `primary_disk_total_space_gb`: stored as text but 99.9% of sampled values are numbers
- `win11_secure_boot_compatible`: 8.2% blank strings (not null)
- `os_available_ram_gb`: stored as text but 99.9% of sampled values are numbers
- `win11_processor_compatible`: 8.2% blank strings (not null)
- `bios_release_date`: 0.0% blank strings (not null)
- `win11_memory_compatible`: 8.2% blank strings (not null)
- `last_managed_reboot_triggered_ts`: 8.5% blank strings (not null)
- `cpu_total_cores`: stored as text but 100.0% of sampled values are numbers
- `cpu_total_cores`: 0.0% blank strings (not null)
- `ram_slots_unused`: stored as text but 100.0% of sampled values are numbers
- `ram_slots_unused`: 1.6% blank strings (not null)
- `cpu_speed`: 0.0% blank strings (not null)
- `cpu_logical_processors`: stored as text but 100.0% of sampled values are numbers
- `cpu_logical_processors`: 0.0% blank strings (not null)
- `ram_max_capacity_gb`: 0.0% blank strings (not null)
- `action_lock_status`: 0.0% blank strings (not null)
- `cpu_physical_processors`: stored as text but 100.0% of sampled values are numbers
- `cpu_physical_processors`: 0.0% blank strings (not null)
- `hardware_model`: 0.0% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
