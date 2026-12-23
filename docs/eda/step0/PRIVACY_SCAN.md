# Privacy scan of docs/eda/step0/

- files scanned: 692; candidate strings checked: 2,375,234
- identifier columns whose hashed values were checked (PC/device, ticket, person; >= 1000 distinct values): 386
- identifier-value hits: **496**; pattern hits (ticket number / e-mail / IPv4 / MAC / 32-hex): **0**
- scanned file types: .md, .csv, .json, .log, .txt (the PNG chart contains only source names and week labels)
- the matched text is never written here; see `_work/privacy_hits.csv` for file:line and the matching column family

## Shapes of remaining identifier-value hits (a = letters, 9 = digits; the text itself is not stored)

- `9.9 a (len 6)`: 168
- `a 9 a (len 21)`: 60
- `a9a9a (len 7)`: 42
- `9 .. 9 (len 8)`: 36
- `a-a: a a a a (len 38)`: 24
- `9.9 (9 (len 8)`: 24
- `9.9 a) (len 6)`: 24
- `... 9 a a a a a (len 33)`: 22
- `9 .. 9 (len 7)`: 16
- `9.9.9 (9) (len 10)`: 16
- `a-a: a (len 16)`: 12
- `9.9 .. 9 (len 12)`: 12
- `a 9 (len 13)`: 8
- `9.9.9 (9 (len 9)`: 8
- `9.9 (9 (len 6)`: 8

## Hits by file

- `run.log`: 183
- `dict/data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet.md`: 23
- `dict/data__store__tickets.json.md`: 22
- `dict/archive__data_old__fleet.parquet.columns.csv`: 16
- `dict/data__store__fleet__profile_history.parquet.md`: 16
- `dict/data__store__fleet__profile_history.parquet.columns.csv`: 16
- `dict/archive__data_old__fleet.parquet.md`: 16
- `dict/data__incoming__retired_pcs__readings.jsonl_gz.md`: 12
- `dict/data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet.columns.csv`: 12
- `SURPRISES.md`: 11
- `dict/data__store__fleet__pcs.parquet.columns.csv`: 10
- `dict/data__store__fleet__pcs.parquet.md`: 10
- `dict/archive__data_old__daily__telemetry.parquet.md`: 8
- `dict/data__raw__orion__core_readings_daily.jsonl_gz.md`: 8
- `dict/data__raw__orion__device_extra_daily.jsonl_gz.md`: 8
- `dict/archive__artifacts.parquet_v2.md`: 8
- `dict/data__store__fleet__extra__d3_remediation__remediation_actions.parquet.md`: 8
- `dict/data__raw__orion__remediation_actions.jsonl_gz.md`: 8
- `dict/data__store__fleet__extra__d3_predictions__slowness_predictions.parquet.md`: 8
- `dict/data__raw__orion__slowness_predictions.jsonl_gz.md`: 8
- `dict/archive__artifacts.parquet_v3.md`: 6
- `dict/archive__artifacts.parquet_v3.columns.csv`: 6
- `dict/archive__artifacts.parquet_v8.md`: 4
- `dict/data__incoming__fleet_names__apps_changes.parquet.md`: 4
- `dict/data__raw__orion___pulls__D__pc_lists__fleet_uniform__fleet_pcs.csv_gz.md`: 4
- `dict/data__raw__orion__remediation_actions.jsonl_gz.columns.csv`: 4
- `dict/data__store__fleet__extra__d3_predictions__stability_predictions.parquet.md`: 4
- `dict/data__raw__phase1__SNOW_Data_1.csv.md`: 4
- `dict/data__raw__orion__stability_tanium_targets.jsonl_gz.md`: 4
- `dict/data__raw__orion__device_daily_detail.jsonl_gz.md`: 4
- `dict/archive__data_old__daily__extra__hygiene_checks_daily_summary.parquet.md`: 4
- `dict/archive__data_old__fleet__telemetry.parquet.md`: 4
- `dict/data__store__fleet__extra__d3_remediation__remediation_actions.parquet.columns.csv`: 4
- `dict/data__store__fleet__telemetry__W.parquet.md`: 4
- `dict/archive__data_old__daily__extra__battery_daily_detail.parquet.md`: 4
- `dict/data__raw__phase1__orion_incident_events.json.md`: 3
- `dict/data__raw__phase1__snow_incidents_raw.json.md`: 3
- `dict/data__raw__phase1__snow_incidents_orion_candidates.json.md`: 3
- `_work/stats/data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet.json`: 3
- `dict/data__raw__phase1__orion_match_results.json.md`: 3
- `dict/data__raw__phase1__orion_clean_controls.json.md`: 3
- `SURPRISES_AUTO.md`: 3
