# data__raw__orion__device_performance_daily_summary.jsonl_gz

- **Source id:** `data__raw__orion__device_performance_daily_summary.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 81 (total 646.5 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/device_performance_daily_summary`
- **Rows (full data):** 32,966,444  | **Columns:** 21
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 233.9 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) -> 32,966,444 rows, 29,233,628 distinct, 3,732,816 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name + load_date (day) | 32,966,444 | 29,233,628 | 3,732,816 | no |

## Duplicates

- exact duplicate rows: not computed (not computed in the light profile)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 32,966,444 | 0 | 14 | 14 | 1,151 / 2,666,271 / 2,718,781 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:57:14.099395 | 2026-09-13 13:28:53.944632 | 586,783 | 0 | 7 | 7 | 74,410 / 85,394 / 89,120 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 12:21:26 | 586,783 | 0 | 7 | 7 | 74,410 / 85,394 / 89,120 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_performance_daily_summary.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 29,467,976 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 395,429 |
| option_a | 1,141,031 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 17,193 |
| fresh_controls | 701,040 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 10,229 |
| option_a_topup | 466,017 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 7,723 |
| sep_controls | 456,100 | 1 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 10,194 |
| oct_extend | 430,335 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,329 |
| new_pcs | 144,686 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,565 |
| sep_incident_pull | 130,683 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,060 |
| text_pcs | 28,576 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 395,429 |  | <id: 395,429 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-08-29 00:00:00 ; 2026-09-17 00:00:00 ; 2026-08-26 00:00:00 ; 2026-09-21 00:00:00 ; 2026-10-01 00:00:00 |
| `performance_overall_score` | VARCHAR | 0.02% | n/a |  | <text: length min 0 / median 2 / max 352> |
| `avg_cpu_utilization` | VARCHAR | 0.03% | n/a |  | <text: length min 0 / median 2 / max 352> |
| `avg_cpu_kernel_utilization` | VARCHAR | 0.02% | n/a |  | <text: length min 0 / median 1 / max 352> |
| `avg_cpu_queue_length` | VARCHAR | 18.88% | n/a |  | <text: length min 0 / median 1 / max 326> |
| `avg_memory_utilization` | VARCHAR | 0.03% | n/a |  | <text: length min 0 / median 2 / max 301> |
| `memory_pressure_avg` | VARCHAR | 0.01% | n/a |  | <string, None distinct; length 1/23/81> |
| `computer_id` | VARCHAR | 98.22% | 14,250 |  | <id: 14,250 distinct> |
| `dataproc_processed_ts` | VARCHAR | 98.22% | 98 |  | 2026-08-14 13:06:40.913924+00:00 ; 2026-09-01 13:02:51.657683+00:00 ; 2026-08-31 13:15:33.763779+00:00 ; 2026-08-01 16:35:02.073277+00:00 ; 2026-08-21 13:05:37.741522+00:00 |
| `tanium_collected_ts` | VARCHAR | 98.22% | 98 |  | 2026-08-14 11:15:54+00:00 ; 2026-09-01 11:15:59+00:00 ; 2026-08-31 12:20:48+00:00 ; 2026-08-01 11:16:00+00:00 ; 2026-08-21 11:15:59+00:00 |
| `memory_pressure_sample_count` | VARCHAR | 98.23% | n/a |  | <string, None distinct; length 0/23/23> |
| `memory_pressure_min` | VARCHAR | 98.23% | n/a |  | <string, None distinct; length 0/23/23> |
| `memory_pressure_max` | VARCHAR | 98.23% | n/a |  | <string, None distinct; length 0/23/23> |
| `memory_pressure_lookback_hours` | VARCHAR | 98.23% | n/a |  | <string, None distinct; length 0/23/23> |
| `max_cpu_queue_length` | VARCHAR | 98.78% | n/a |  | <string, None distinct; length 0/2/110> |
| `max_cpu_kernel_utilization` | VARCHAR | 98.78% | n/a |  | <string, None distinct; length 0/2/128> |
| `avg_cpu_interrupt` | VARCHAR | 98.79% | n/a |  | <string, None distinct; length 0/1/248> |
| `max_cpu_interrupt` | VARCHAR | 98.79% | n/a |  | <string, None distinct; length 0/1/251> |
| `avg_cpu_dpc` | VARCHAR | 98.78% | n/a |  | <string, None distinct; length 0/1/138> |
| `max_cpu_utilization` | VARCHAR | 98.78% | n/a |  | <string, None distinct; length 0/2/169> |

Full table: `dict/data__raw__orion__device_performance_daily_summary.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name`: 0.0% blank strings (not null)
- `performance_overall_score`: 0.0% blank strings (not null)
- `avg_cpu_utilization`: 0.0% blank strings (not null)
- `avg_cpu_kernel_utilization`: 0.0% blank strings (not null)
- `avg_cpu_queue_length`: 0.1% blank strings (not null)
- `avg_memory_utilization`: 0.0% blank strings (not null)
- `memory_pressure_sample_count`: 0.0% blank strings (not null)
- `memory_pressure_min`: 0.0% blank strings (not null)
- `memory_pressure_max`: 0.0% blank strings (not null)
- `memory_pressure_lookback_hours`: 0.0% blank strings (not null)
- `max_cpu_queue_length`: 0.0% blank strings (not null)
- `max_cpu_kernel_utilization`: 0.0% blank strings (not null)
- `avg_cpu_interrupt`: 0.0% blank strings (not null)
- `max_cpu_interrupt`: 0.0% blank strings (not null)
- `avg_cpu_dpc`: 0.0% blank strings (not null)
- `max_cpu_utilization`: 0.0% blank strings (not null)
- 496,385 of 32,966,444 rows have a primary-date week different from the week in their file path
- NOTE: LIGHT PROFILE: distinct counts only for identifier-like and date-like columns; key/duplicate tests limited; no per-column top values.
