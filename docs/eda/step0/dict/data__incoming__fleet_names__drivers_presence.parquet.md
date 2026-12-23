# data__incoming__fleet_names__drivers_presence.parquet

- **Source id:** `data__incoming__fleet_names__drivers_presence.parquet`  | **zone:** incoming  | **format:** parquet (.parquet)
- **Files:** 1 (total 13.0 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/fleet_names` (stem `drivers_presence`)
- **Rows:** 3,868,946  | **Columns:** 102
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 7.8 s)

## What one row is

one row per host + week (day) (all 3,868,946 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 3,868,946 | 335,381 | 3,533,565 | no |
| host + week (day) | 3,868,946 | 3,868,946 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `week` (primary) | weekstr | 2026-W31 | 2026-W43 | 3,868,946 | 0 | 13 | 13 | 293,052 / 298,588 / 300,651 | none |

Rows per ISO week for every date column: `dict/data__incoming__fleet_names__drivers_presence.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 335,381 |  | <id: 335,381 distinct> |
| `week` | VARCHAR | 0.00% | 13 |  | 2026-W31 (300,651) ; 2026-W32 (300,609) ; 2026-W33 (300,387) ; 2026-W34 (300,052) ; 2026-W35 (299,940) |
| `r1` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r2` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r3` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r4` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r5` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r6` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r7` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r8` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r9` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r10` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r11` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r12` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r13` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r14` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r15` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r16` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r17` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r18` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r19` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r20` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r21` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r22` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r23` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r24` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r25` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r26` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r27` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r28` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r29` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r30` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r31` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r32` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r33` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r34` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r35` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r36` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r37` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r38` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r39` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r40` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r41` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r42` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r43` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r44` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r45` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r46` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r47` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r48` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r49` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r50` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r51` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r52` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r53` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r54` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r55` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r56` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r57` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r58` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r59` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r60` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r61` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r62` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r63` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r64` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r65` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r66` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r67` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r68` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r69` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r70` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r71` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r72` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r73` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r74` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r75` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r76` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r77` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r78` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r79` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r80` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r81` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r82` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r83` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r84` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r85` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r86` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r87` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r88` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r89` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r90` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r91` | TINYINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `r92` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r93` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r94` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r95` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r96` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r97` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r98` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r99` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `r100` | TINYINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |

Full table: `dict/data__incoming__fleet_names__drivers_presence.parquet.columns.csv`.

## Anything odd

- `r32` and `r33` are identical in the sample but differ in 360 rows
- `r32` and `r34` are identical in the sample but differ in 381 rows
- `r49` and `r50` are identical in every row
- `r49` and `r51` are identical in the sample but differ in 35 rows
- `r80` and `r81` are identical in the sample but differ in 11 rows
- `r84` and `r85` are identical in every row
- `r84` and `r86` are identical in the sample but differ in 9 rows
- `r84` and `r87` are identical in the sample but differ in 7 rows
- `r89` and `r90` are identical in the sample but differ in 34 rows

## Schema variation between files

All files have the same column names and types.
