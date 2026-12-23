# data__store__tickets__labels__W.parquet

- **Source id:** `data__store__tickets__labels__W.parquet`  | **zone:** store_tickets  | **format:** parquet (.parquet)
- **Files:** 39 (total 27.7 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/tickets/labels` (stem `<W>`)
- **Rows:** 7,909,834  | **Columns:** 7
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.7 s)

## What one row is

no tested key is unique. Closest: number -> 7,909,834 rows, 3,954,917 distinct, 3,954,917 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 7,909,834 | 3,954,917 | 3,954,917 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Pull / file-name breakdown

| pull | rows | files |
|---|---|---|
| <W> | 7,909,834 | 39 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 3,954,917 |  | <id: 3,954,917 distinct> |
| `label_version` | VARCHAR | 0.00% | 2 |  | v4 (3,954,917) ; v5 (3,954,917) |
| `issue_type` | VARCHAR | 0.00% | 12 |  | Software / Application (3,089,159) ; Other (1,031,636) ; Access / Account (933,951) ; Peripheral / Accessory (794,070) ; Hardware Fault (773,377) |
| `is_device_health` | BOOLEAN | 0.00% | 2 |  | true=1,223,128 ; false=6,686,706 |
| `label_rule` | VARCHAR | 95.50% | 3 |  |  (7,553,713) ; not the PC: store device (342,530) ; physical damage (13,591) |
| `physical_damage` | BOOLEAN | 0.00% | 2 |  | true=13,591 ; false=7,896,243 |
| `ticket_side_hardware` | BOOLEAN | 0.00% | 2 |  | true=1,579,249 ; false=6,330,585 |

Full table: `dict/data__store__tickets__labels__W.parquet.columns.csv`.

## Anything odd

- `label_rule`: 95.5% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
