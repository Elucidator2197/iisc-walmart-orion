# data__raw__orion__application_crash_daily_log.jsonl_gz

- **Source id:** `data__raw__orion__application_crash_daily_log.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 81 (total 472.6 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/application_crash_daily_log`
- **Rows:** 36,214,023  | **Columns:** 8
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 269.9 s)

## What one row is

no tested key is unique. Closest: computer_id + load_date (day) + application_version -> 644,653 rows, 616,114 distinct, 28,539 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 36,214,023 | 395,456 | 35,818,567 | no |
| computer_name + load_date (day) | 36,214,023 | 29,235,065 | 6,978,958 | no |
| computer_name + dataproc_processed_ts (day) | 644,653 | 553,088 | 91,565 | no |
| computer_id | 644,653 | 14,249 | 630,404 | no |
| computer_id + load_date (day) | 644,653 | 569,967 | 74,686 | no |
| computer_id + dataproc_processed_ts (day) | 644,653 | 569,967 | 74,686 | no |
| application_version | 36,210,646 | 6,417 | 36,204,229 | no |
| application_version + load_date (day) | 36,210,646 | 142,276 | 36,068,370 | no |
| application_version + dataproc_processed_ts (day) | 644,493 | 15,673 | 628,820 | no |
| crash_count | 36,210,646 | 3,746 | 36,206,900 | no |
| crash_count + load_date (day) | 36,210,646 | 80,739 | 36,129,907 | no |
| crash_count + dataproc_processed_ts (day) | 644,493 | 6,880 | 637,613 | no |
| computer_id + load_date (day) + dataproc_processed_ts | 644,653 | 569,967 | 74,686 | no |
| computer_id + load_date (day) + application_version | 644,653 | 616,114 | 28,539 | no |
| computer_id + load_date (day) + computer_name | 644,653 | 569,975 | 74,678 | no |
| computer_id + load_date (day) + tanium_collected_ts | 644,653 | 569,967 | 74,686 | no |
| computer_id + load_date (day) + crash_count | 644,653 | 606,068 | 38,585 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **3,340,823** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_id + load_date (day): 48,765 keys appear more than once, 74,686 surplus rows; 11,097 of those keys have identical copies (same values), 37,668 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 36,214,023 | 0 | 14 | 14 | 1,267 / 2,899,929 / 3,158,542 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:58:14.404608 | 2026-09-13 13:29:24.067130 | 644,653 | 0 | 7 | 7 | 80,654 / 92,930 / 102,753 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 12:21:53 | 644,653 | 0 | 7 | 7 | 80,654 / 92,930 / 102,753 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__application_crash_daily_log.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 32,387,635 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 395,456 |
| option_a | 1,246,172 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 17,193 |
| fresh_controls | 772,080 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 10,229 |
| sep_controls | 502,673 | 1 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 10,194 |
| option_a_topup | 500,873 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 7,723 |
| oct_extend | 466,867 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,328 |
| new_pcs | 157,038 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,565 |
| sep_incident_pull | 141,980 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,060 |
| text_pcs | 38,705 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 395,456 |  | <id: 395,456 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-09-14 00:00:00 ; 2026-10-07 00:00:00 ; 2026-08-17 00:00:00 ; 2026-10-15 00:00:00 ; 2026-08-11 00:00:00 |
| `process_name` | VARCHAR | 0.01% | 9,305 |  | <text: length min 1 / median 12 / max 352> |
| `application_version` | VARCHAR | 3.36% | 6,417 |  | <id: 6,417 distinct> |
| `crash_count` | VARCHAR | 3.36% | 3,746 |  | <id: 3,746 distinct> |
| `computer_id` | VARCHAR | 98.22% | 14,249 |  | <id: 14,249 distinct> |
| `dataproc_processed_ts` | VARCHAR | 98.22% | 98 |  | 2026-08-04 13:04:10.640438+00:00 ; 2026-07-29 13:03:35.078711+00:00 ; 2026-08-17 13:01:42.502647+00:00 ; 2026-09-01 13:03:58.985509+00:00 ; 2026-08-10 13:37:07.770411+00:00 |
| `tanium_collected_ts` | VARCHAR | 98.22% | 98 |  | 2026-08-04 12:00:27+00:00 ; 2026-07-29 11:15:56+00:00 ; 2026-08-17 12:00:30+00:00 ; 2026-09-01 12:00:30+00:00 ; 2026-08-10 12:19:06+00:00 |

Full table: `dict/data__raw__orion__application_crash_daily_log.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name`: 0.0% blank strings (not null)
- `application_version`: 3.4% blank strings (not null)
- `crash_count`: 3.4% blank strings (not null)
- 546,375 of 36,214,023 rows have a primary-date week different from the week in their file path
