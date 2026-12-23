# data__raw__phase1__orion_metric_incident.json

- **Source id:** `data__raw__phase1__orion_metric_incident.json`  | **zone:** raw_phase1  | **format:** JSON
- **Files:** 1 (total 4.48 MB); modified 2026-09-13 .. 2026-09-13
- **Location:** `data/raw/phase1`
- **Computed by:** `scripts/b2_profile_other.py` (Python json walk; key names, types and counts only; run 2026-10-27)

## What one document / row is

Top-level types over files: object: 1

## Files

| file | size MB | top-level type | items at top | arrays of objects (path: items) |
|---|---:|---|---:|---|
| orion_metric_incident.json | 4.477 | object | 5 | `devices[].daily_scores`: 75; `devices[].daily_scores`: 93; `devices[].daily_scores`: 9; `devices[].daily_scores`: 1; `devices[].daily_scores`: 15; `devices[].daily_scores`: 68 |

## Key paths (union over files)

`[]` = array element. Types are counts of occurrences. Values are not shown.

| key path | occurrences | types | array length min..max | id-like name |
|---|---:|---|---|---|
| `<root>` | 1 | object:1 |  |  |
| `devices` | 1 | list:1 | 484..484 |  |
| `devices[]` | 300 | object:300 |  |  |
| `devices[].daily_scores` | 300 | list:300 | 1..17496 |  |
| `devices[].daily_scores[]` | 21,385 | object:21,385 |  |  |
| `devices[].daily_scores[].health_status` | 21,385 | str:21,385 |  |  |
| `devices[].daily_scores[].load_date` | 21,385 | str:21,385 |  |  |
| `devices[].daily_scores[].score` | 21,385 | float:21,385 |  |  |
| `devices[].hostname` | 300 | str:300 |  | yes |
| `devices[].key_aggregates` | 300 | object:300 |  |  |
| `devices[].key_aggregates.App Crash Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.App Crash Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.App Crash Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.App Crash Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.App Crash Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Boot Time Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.Boot Time Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Boot Time Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Boot Time Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Boot Time Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.CPU Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.CPU Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.CPU Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.CPU Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.CPU Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Disk Capacity Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.Disk Capacity Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Disk Capacity Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Disk Capacity Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Disk Capacity Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Memory Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.Memory Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Memory Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Memory Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Memory Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Network Outage Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.Network Outage Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Network Outage Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Network Outage Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Network Outage Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Performance Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.Performance Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Performance Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Performance Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Performance Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Process Network Latency Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.Process Network Latency Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Process Network Latency Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.Process Network Latency Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.Process Network Latency Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.System Crash Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.System Crash Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.System Crash Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.System Crash Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.System Crash Score.n_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.WiFi Signal Score` | 300 | object:300 |  |  |
| `devices[].key_aggregates.WiFi Signal Score.avg_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.WiFi Signal Score.bad_days` | 300 | int:300 |  |  |
| `devices[].key_aggregates.WiFi Signal Score.min_value` | 300 | float:300 |  |  |
| `devices[].key_aggregates.WiFi Signal Score.n_days` | 300 | int:300 |  |  |
| `devices[].label` | 300 | str:300 |  |  |
| `generated` | 1 | str:1 |  |  |
| `n_devices` | 1 | int:1 |  |  |
| `score_keys` | 1 | list:1 | 10..10 |  |
| `score_keys[]` | 10 | str:10 |  |  |
| `window` | 1 | list:1 | 2..2 |  |
| `window[]` | 2 | str:2 |  |  |

## Anything odd

- nothing flagged by the automatic checks
