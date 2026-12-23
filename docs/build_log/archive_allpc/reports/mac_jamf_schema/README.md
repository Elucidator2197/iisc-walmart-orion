# reports/mac_jamf_schema

Column names, types, row counts, partitions and write times of three groups of tables outside Orion: the **device-management dataset** (Jamf, Intune, SCCM; 14 tables), the **Mac engineering dataset** (20 tables) and the **Mac app-install dataset** (8 tables). Read from INFORMATION_SCHEMA only: no table row was read and nothing was downloaded. Dataset roles, table names and column names only; no project or dataset name, no device, user, serial, address or ticket value. The write-up is `docs/build_log/MAC_JAMF_SCHEMA.md`; the scripts are in `docs/build_log/MAC_JAMF_SCHEMA_scripts/`.

| file | what it holds |
| :--- | :--- |
| `tables.csv` | one row per table (42): group, table, type (view or table), columns, rows, size in bytes, partitioning, date column and type, creation and last-write time, the class for the window 2026-04-01 to 2026-10-28 |
| `columns.csv` | one row per column (917): group, table, column, position, data type, date-like, partition and clustering flags |
| `flags.csv` | every column whose name and type could carry a Mac fault or health signal: group, table, column, type, signal (13 topics, `age`, `generic`), strength (strong, weak, generic), fit |
| `signal_columns.csv` | the same by distinct column name: signal, strength, column, type, number of tables, groups |
| `device_keys.csv` | the columns that could identify a Mac (serial, host name, device id) with the Orion column each can meet, by name |
| `window_coverage.csv` | per table: what the last-write time proves about 2026-04-01 to 2026-10-28 (before, inside, could, view, empty) |
| `bq_query_log.csv` | every dry run and run of the check: time, job name (a role, never a dataset), bytes, status, rows |

Strength: *strong* = the name says the signal; *weak* = a spec or related field; *generic* = an event or key / value column whose row values can carry any signal. `fit = poor` would mean the type cannot carry the signal (none occurs).
