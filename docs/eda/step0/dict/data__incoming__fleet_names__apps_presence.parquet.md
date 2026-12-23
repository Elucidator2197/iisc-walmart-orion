# data__incoming__fleet_names__apps_presence.parquet

- **Source id:** `data__incoming__fleet_names__apps_presence.parquet`  | **zone:** incoming  | **format:** parquet (.parquet)
- **Files:** 1 (total 20.9 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/fleet_names` (stem `apps_presence`)
- **Rows:** 4,649,352  | **Columns:** 102
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 6.3 s)

## What one row is

one row per host + week (day) (all 4,649,352 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 4,649,352 | 377,227 | 4,272,125 | no |
| host + week (day) | 4,649,352 | 4,649,352 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `week` (primary) | weekstr | 2026-W31 | 2026-W43 | 4,649,352 | 0 | 13 | 13 | 344,733 / 358,114 / 369,943 | none |

Rows per ISO week for every date column: `dict/data__incoming__fleet_names__apps_presence.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 377,227 |  | <id: 377,227 distinct> |
| `week` | VARCHAR | 0.00% | 13 |  | 2026-W43 (369,943) ; 2026-W42 (369,425) ; 2026-W41 (367,278) ; 2026-W40 (365,358) ; 2026-W39 (361,977) |
| `r1` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r2` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r3` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r4` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r5` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r6` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r7` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r8` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r9` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r10` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r11` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r12` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r13` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r14` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r15` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r16` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r17` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r18` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r19` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r20` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r21` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r22` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r23` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r24` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r25` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r26` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r27` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r28` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r29` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r30` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r31` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r32` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r33` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r34` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r35` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r36` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r37` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r38` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r39` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r40` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r41` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r42` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r43` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r44` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r45` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r46` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r47` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r48` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r49` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r50` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r51` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r52` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r53` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r54` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r55` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r56` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r57` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r58` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r59` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r60` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r61` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r62` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r63` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r64` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r65` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r66` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r67` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r68` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r69` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r70` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r71` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r72` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r73` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r74` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r75` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r76` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r77` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r78` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r79` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r80` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r81` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r82` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r83` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r84` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r85` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r86` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r87` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r88` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r89` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r90` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r91` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r92` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r93` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r94` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r95` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r96` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r97` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r98` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r99` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r100` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |

Full table: `dict/data__incoming__fleet_names__apps_presence.parquet.columns.csv`.

## Anything odd

- `r21` and `r22` are identical in the sample but differ in 51 rows
- `r26` and `r27` are identical in the sample but differ in 135 rows
- `r88` and `r89` are identical in every row
- `r88` and `r90` are identical in every row

## Schema variation between files

All files have the same column names and types.
