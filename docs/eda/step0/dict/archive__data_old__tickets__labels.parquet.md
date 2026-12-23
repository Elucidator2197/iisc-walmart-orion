# archive__data_old__tickets__labels.parquet

- **Source id:** `archive__data_old__tickets__labels.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 21 (total 14.9 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `_archive/data_old/tickets/labels`
- **Rows:** 4,218,512  | **Columns:** 7
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.1 s)

## What one row is

no tested key is unique. Closest: number -> 4,218,512 rows, 2,109,256 distinct, 2,109,256 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 4,218,512 | 2,109,256 | 2,109,256 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Pull / file-name breakdown

| pull | rows | files |
|---|---|---|
| <W> | 4,218,512 | 21 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 2,109,256 |  | <id: 2,109,256 distinct> |
| `label_version` | VARCHAR | 0.00% | 2 |  | v4 (2,109,256) ; v5 (2,109,256) |
| `issue_type` | VARCHAR | 0.00% | 12 |  | Software / Application (1,690,487) ; Other (550,578) ; Peripheral / Accessory (429,714) ; Access / Account (426,810) ; Hardware Fault (425,024) |
| `is_device_health` | BOOLEAN | 0.00% | 2 |  | true=676,804 ; false=3,541,708 |
| `label_rule` | VARCHAR | 95.26% | 3 |  |  (4,018,618) ; not the PC: store device (192,620) ; physical damage (7,274) |
| `physical_damage` | BOOLEAN | 0.00% | 2 |  | true=7,274 ; false=4,211,238 |
| `ticket_side_hardware` | BOOLEAN | 0.00% | 2 |  | true=876,698 ; false=3,341,814 |

Full table: `dict/archive__data_old__tickets__labels.parquet.columns.csv`.

## Anything odd

- `label_rule`: 95.3% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
