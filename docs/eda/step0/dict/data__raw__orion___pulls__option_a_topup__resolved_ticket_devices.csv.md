# data__raw__orion___pulls__option_a_topup__resolved_ticket_devices.csv

- **Source id:** `data__raw__orion___pulls__option_a_topup__resolved_ticket_devices.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 0.4 MB on disk); first/last modified 2026-10-10 / 2026-10-10
- **Location:** `data/raw/orion/_pulls/option_a_topup` (stem `resolved_ticket_devices`)
- **Rows:** 14,542  | **Columns:** 2
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.5 s)

## What one row is

no tested key is unique. Closest: serial -> 14,541 rows, 13,973 distinct, 568 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 14,542 | 13,368 | 1,174 | no |
| serial | 14,541 | 13,973 | 568 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 13,368 |  | <id: 13,368 distinct> |
| `serial` | VARCHAR | 0.01% | 13,973 |  | <id: 13,973 distinct> |

Full table: `dict/data__raw__orion___pulls__option_a_topup__resolved_ticket_devices.csv.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
