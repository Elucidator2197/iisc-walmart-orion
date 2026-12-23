# archive__demo__data__monthly_pull.jsonl

- **Source id:** `archive__demo__data__monthly_pull.jsonl`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 6 (total 1.2 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull`
- **Rows (full data):** 2,000  | **Columns:** 16
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.7 s)

## What one row is

one row per `number` (distinct = rows = 2,000, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 2,000 | 2,000 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2026-08-12 00:46:10 | 2026-09-16 23:19:29 | 2,000 | 0 | 6 | 6 | 169 / 376 / 423 | none |
| `closed_at` | str | 2026-08-13 06:43:24 | 2026-09-18 22:48:55 | 2,000 | 0 | 6 | 6 | 90 / 364 / 463 | none |
| `resolved_at` | str | 2026-08-12 06:43:24 | 2026-09-17 22:48:55 | 2,000 | 0 | 6 | 6 | 134 / 367 / 456 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull.jsonl.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| snow_incidents_week_34 | 423 | 1 | 2026-08-17 01:15:16 | 2026-08-23 23:39:53 | 370 |
| snow_incidents_week_35 | 386 | 1 | 2026-08-24 00:59:06 | 2026-08-30 23:51:07 | 336 |
| snow_incidents_week_36 | 376 | 1 | 2026-08-31 00:09:46 | 2026-09-06 23:21:17 | 326 |
| snow_incidents_week_37 | 372 | 1 | 2026-09-07 01:05:36 | 2026-09-13 23:30:54 | 319 |
| snow_incidents_week_33 | 274 | 1 | 2026-08-12 00:46:10 | 2026-08-16 23:28:48 | 245 |
| snow_incidents_week_38 | 169 | 1 | 2026-09-14 00:03:49 | 2026-09-16 23:19:29 | 159 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 2,000 |  | <id: 2,000 distinct> |
| `opened_at` | TIMESTAMP | 0.00% | 1,999 | 2026-08-12 00:46:10 .. 2026-09-16 23:19:29 | 2026-08-26 17:20:28 ; 2026-09-06 01:19:59 ; 2026-08-30 18:36:30 ; 2026-09-02 20:12:32 ; 2026-09-14 13:39:37 |
| `resolved_at` | VARCHAR | 5.65% | 1,888 |  | <id: 1,888 distinct> |
| `closed_at` | VARCHAR | 5.65% | 1,888 |  | <id: 1,888 distinct> |
| `state` | VARCHAR | 0.00% | 4 |  | Closed (1,887) ; Work in Progress (41) ; Assigned (37) ; Pending (35) |
| `priority` | VARCHAR | 0.00% | 2 |  | 4 - Low (1,411) ; 3 - Moderate (589) |
| `category` | VARCHAR | 0.00% | 5 |  | Inquiry / Help (442) ; Software (427) ; Network (410) ; Access (407) ; Hardware (314) |
| `subcategory` | VARCHAR | 0.00% | 9 |  | howto (442) ; outlook (427) ; network (410) ; access (407) ; crash (87) |
| `close_code` | VARCHAR | 5.65% | 2 |  | Solved (Permanently) (1,887) ;  (113) |
| `assignment_group` | VARCHAR | 0.00% | 6 |  | Demo - Service Desk (442) ; Demo - App Support (427) ; Demo - Network Ops (410) ; Demo - Identity & Access (407) ; Demo - Desktop Support (187) |
| `u_ci_class_name` | VARCHAR | 0.00% | 5 |  | Computer (660) ; Business Application (355) ; POS Register (353) ; Unverified CI (327) ; Self-Checkout (305) |
| `u_serial_number` | VARCHAR | 67.00% | 144 |  | <id: 144 distinct> |
| `cmdb_ci` | VARCHAR | 0.00% | 1,380 |  | <id: 1,380 distinct> |
| `parent_incident` | VARCHAR | 61.70% | 145 |  | <id: 145 distinct> |
| `problem_id` | VARCHAR | 100.00% | 1 |  |  (2,000) |
| `short_description` | VARCHAR | 0.00% | 621 |  | <text: length min 13 / median 25 / max 50> |
| `description` | VARCHAR | 0.00% | 9 |  | <text: length min 31 / median 40 / max 65> |
| `close_notes` | VARCHAR | 5.65% | 19 |  | <text: length min 0 / median 49 / max 66> |

Full table: `dict/archive__demo__data__monthly_pull.jsonl.columns.csv`.

## Anything odd

- `resolved_at`: 5.7% blank strings (not null)
- `closed_at`: 5.7% blank strings (not null)
- `close_code`: 5.7% blank strings (not null)
- `u_serial_number`: 67.0% blank strings (not null)
- `parent_incident`: 61.7% blank strings (not null)
- `problem_id`: constant column (one distinct value, 0.0% null)
- `problem_id`: 100.0% blank strings (not null)
- `close_notes`: 5.7% blank strings (not null)
- NOTE: source was loaded once into a temporary table (free-text columns excluded and replaced by one row hash) so that all statistics run on the full data without re-parsing the files; text columns are summarised in their own single scan
