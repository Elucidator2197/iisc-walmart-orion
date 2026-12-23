# data__raw__phase1__orion_clean_controls.json

- **Source id:** `data__raw__phase1__orion_clean_controls.json`  | **zone:** raw_phase1  | **format:** JSON
- **Files:** 1 (total 93.44 MB); modified 2026-09-13 .. 2026-09-13
- **Location:** `data/raw/phase1`
- **Computed by:** `scripts/b2_profile_other.py` (Python json walk; key names, types and counts only; run 2026-10-27)

## What one document / row is

Top-level types over files: object: 1

## Files

| file | size MB | top-level type | items at top | arrays of objects (path: items) |
|---|---:|---|---:|---|
| orion_clean_controls.json | 93.439 | object | 5 | `devices[].tables.device_performance_event_daily_summary`: 132; `devices[].tables.device_performance_event_daily_summary`: 149; `devices[].tables.device_performance_event_daily_summary`: 111; `devices[].tables.device_performance_event_daily_summary`: 103; `devices[].tables.device_performance_event_daily_summary`: 98; `devices[].tables.device_performance_event_daily_summary`: 107 |

## Key paths (union over files)

`[]` = array element. Types are counts of occurrences. Values are not shown.

| key path | occurrences | types | array length min..max | id-like name |
|---|---:|---|---|---|
| `<root>` | 1 | object:1 |  |  |
| `devices` | 1 | list:1 | 5000..5000 |  |
| `devices[]` | 300 | object:300 |  |  |
| `devices[].found_in_orion` | 300 | bool:300 |  |  |
| `devices[].hostname` | 300 | str:300 |  | yes |
| `devices[].incident_count` | 300 | int:300 |  | yes |
| `devices[].tables` | 300 | object:300 |  |  |
| `devices[].tables.device_performance_event_daily_summary` | 300 | list:300 | 4..327 | yes |
| `devices[].tables.device_performance_event_daily_summary[]` | 34,036 | object:34,036 |  | yes |
| `devices[].tables.device_performance_event_daily_summary[].computer_name` | 34,036 | str:34,036 |  | yes |
| `devices[].tables.device_performance_event_daily_summary[].event_category` | 34,036 | str:34,036 |  |  |
| `devices[].tables.device_performance_event_daily_summary[].event_match_count` | 34,036 | str:34,036 |  |  |
| `devices[].tables.device_performance_event_daily_summary[].load_date` | 34,036 | str:34,036 |  |  |
| `generated` | 1 | str:1 |  |  |
| `n_devices` | 1 | int:1 |  |  |
| `n_event_rows` | 1 | int:1 |  |  |
| `window` | 1 | list:1 | 2..2 |  |
| `window[]` | 2 | str:2 |  |  |

## Anything odd

- nothing flagged by the automatic checks
- NOTE: table profile of array `devices` failed: ReadError: IOException: IO Error: Could not read from file "<project>/data/raw/phase1/orion_clean_controls.json": Invalid argument  LINE 1: ....json' AS __file FROM (SELECT unnest("devices") AS r FROM read_json('<project>/data...                
