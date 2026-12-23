# archive__artifacts.parquet_v14

- **Source id:** `archive__artifacts.parquet_v14`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 212.9 MB on disk); first/last modified 2026-10-12 / 2026-10-12
- **Location:** `_archive/artifacts`
- **Rows:** 669,597  | **Columns:** 21
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 3.9 s)

## What one row is

one row per `number` (distinct = rows = 669,597, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 669,597 | 669,597 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2026-08-26 00:00:10 | 2026-10-10 04:29:35 | 669,597 | 0 | 7 | 7 | 65,800 / 100,723 / 107,192 | none |
| `resolved_at` | date | 2026-08-26 00:01:12 | 2026-10-10 05:40:01 | 530,117 | 0 | 7 | 7 | 41,514 / 81,317 / 86,128 | none |
| `closed_at` | date | 2026-08-26 00:01:22 | 2026-10-10 05:30:26 | 433,348 | 0 | 7 | 7 | 16,025 / 76,728 / 91,604 | none |

Rows per ISO week for every date column: `dict/archive__artifacts.parquet_v14.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 669,597 |  | <id: 669,597 distinct> |
| `opened_at` | TIMESTAMP_NS | 0.00% | 564,365 | 2026-08-26 00:00:10 .. 2026-10-10 04:29:35 | 2026-09-06 15:32:09 ; 2026-09-01 16:09:35 ; 2026-09-12 14:01:02 ; 2026-09-10 21:45:13 ; 2026-10-02 20:59:02 |
| `resolved_at` | TIMESTAMP_NS | 20.83% | 468,294 | 2026-08-26 00:01:12 .. 2026-10-10 05:40:01 | 2026-09-06 18:58:16 ; 2026-09-01 18:18:04 ; 2026-09-12 21:15:13 ; 2026-09-10 22:13:53 ; 2026-10-02 21:32:15 |
| `closed_at` | TIMESTAMP_NS | 35.28% | 398,906 | 2026-08-26 00:01:22 .. 2026-10-10 05:30:26 | 2026-09-02 20:59:33 ; 2026-09-10 22:13:55 ; 2026-10-09 22:37:48 ; 2026-09-28 18:34:11 ; 2026-08-28 02:24:00 |
| `state` | VARCHAR | 0.00% | 7 |  | Closed (412,227) ; Resolved (119,818) ; Assigned (84,126) ; Canceled (21,058) ; Work in Progress (18,985) |
| `priority` | VARCHAR | 0.00% | 5 |  | 5 - Very Low (224,391) ; 3 - Medium (194,737) ; 4 - Low (181,047) ; 2 - High (43,918) ; 1 - Critical (25,504) |
| `category` | VARCHAR | 0.49% | 25 |  | Application (300,207) ; Hardware (146,742) ; Monitoring (126,426) ; Access (30,178) ; Network (11,724) |
| `subcategory` | VARCHAR | 44.60% | 127 |  | Print queue ; Alert ; Error ; Maintenance ; Peripherals / Cables |
| `short_description` | VARCHAR | 0.00% | 257,050 |  | <text: length min 0 / median 62 / max 160> |
| `description` | VARCHAR | 5.33% | 599,807 |  | <text: length min 0 / median 250 / max 1500> |
| `close_notes` | VARCHAR | 21.15% | 339,707 |  | <text: length min 0 / median 52 / max 1500> |
| `close_code` | VARCHAR | 9.83% | 14 |  | Integration (223,434) ; Solved (198,746) ; Solved Remotely (Permanently) (97,031) ; Solved Remotely (42,076) ; Closed/Resolved by Caller (22,050) |
| `assignment_group` | VARCHAR | 0.00% | 2,874 |  | <id: 2,874 distinct> |
| `u_ci_class_name` | VARCHAR | 0.07% | 229 |  | <id: 229 distinct> |
| `u_serial_number` | VARCHAR | 77.38% | 79,134 |  | <id: 79,134 distinct> |
| `host` | VARCHAR | 56.89% | 49,942 |  | <id: 49,942 distinct> |
| `ci_host` | VARCHAR | 57.89% | 44,080 |  | <id: 44,080 distinct> |
| `match` | VARCHAR | 0.00% | 3 |  | none (652,444) ; hostname (9,251) ; serial (7,902) |
| `issue_type` | VARCHAR | 0.00% | 10 |  | Software / Application (277,795) ; Other (85,814) ; Hardware Fault (85,106) ; Access / Account (74,762) ; Peripheral / Accessory (69,961) |
| `resolution` | VARCHAR | 0.00% | 12 |  | <text: length min 11 / median 18 / max 28> |
| `is_hardware` | BOOLEAN | 0.00% | 2 |  | true=128,164 ; false=541,433 |

Full table: `dict/archive__artifacts.parquet_v14.columns.csv`.

## Anything odd

- `short_description`: 0.0% blank strings (not null)
- `description`: 5.3% blank strings (not null)
- `close_notes`: 21.2% blank strings (not null)
- `assignment_group`: 0.0% blank strings (not null)
- `u_serial_number`: 77.4% blank strings (not null)
- `host`: 56.9% blank strings (not null)
- `ci_host`: 57.9% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
