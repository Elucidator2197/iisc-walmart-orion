# data__raw__phase1__orion_incident_events.json

- **Source id:** `data__raw__phase1__orion_incident_events.json`  | **zone:** raw_phase1  | **format:** JSON
- **Files:** 1 (total 55.69 MB); modified 2026-09-13 .. 2026-09-13
- **Location:** `data/raw/phase1`
- **Computed by:** `scripts/b2_profile_other.py` (Python json walk; key names, types and counts only; run 2026-10-27)

## What one document / row is

Top-level types over files: object: 1

## Files

| file | size MB | top-level type | items at top | arrays of objects (path: items) |
|---|---:|---|---:|---|
| orion_incident_events.json | 55.695 | object | 5 | `devices[].tables.device_performance_event_daily_summary`: 114; `devices[].tables.device_performance_event_daily_summary`: 118; `devices[].tables.device_performance_event_daily_summary`: 105; `devices[].tables.device_performance_event_daily_summary`: 147; `devices[].tables.device_performance_event_daily_summary`: 104; `devices[].tables.device_performance_event_daily_summary`: 103 |

## Key paths (union over files)

`[]` = array element. Types are counts of occurrences. Values are not shown.

| key path | occurrences | types | array length min..max | id-like name |
|---|---:|---|---|---|
| `<root>` | 1 | object:1 |  |  |
| `devices` | 1 | list:1 | 2373..2373 |  |
| `devices[]` | 300 | object:300 |  |  |
| `devices[].found_in_orion` | 300 | bool:300 |  |  |
| `devices[].hostname` | 300 | str:300 |  | yes |
| `devices[].incident_count` | 300 | int:300 |  | yes |
| `devices[].tables` | 300 | object:300 |  |  |
| `devices[].tables.device_performance_event_daily_summary` | 300 | list:300 | 6..394 | yes |
| `devices[].tables.device_performance_event_daily_summary[]` | 41,807 | object:41,807 |  | yes |
| `devices[].tables.device_performance_event_daily_summary[].computer_name` | 41,807 | str:41,807 |  | yes |
| `devices[].tables.device_performance_event_daily_summary[].event_category` | 41,807 | str:41,807 |  |  |
| `devices[].tables.device_performance_event_daily_summary[].event_match_count` | 41,807 | str:41,807 |  |  |
| `devices[].tables.device_performance_event_daily_summary[].load_date` | 41,807 | str:41,807 |  |  |
| `generated` | 1 | str:1 |  |  |
| `n_devices` | 1 | int:1 |  |  |
| `n_event_rows` | 1 | int:1 |  |  |
| `window` | 1 | list:1 | 2..2 |  |
| `window[]` | 2 | str:2 |  |  |

## Anything odd

- nothing flagged by the automatic checks
- NOTE: table profile of array `devices` failed: ReadError: IOException: IO Error: Could not read from file "<project>/data/raw/phase1/orion_incident_events.json": Invalid argument  LINE 1: ....json' AS __file FROM (SELECT unnest("devices") AS r FROM read_json('<project>/data...               
