# MAC_JAMF_SCHEMA: Jamf and other Mac tables, column names only (1 Nov 2026)

`MAC_SIGNALS_V1.md` (section 2.8, and point 2 of "What would change the answer") named three groups of tables outside Orion: the device-management tables (Jamf, Intune, SCCM; {{N_DM}} tables), the Mac engineering dataset ({{N_ENG}} tables) and the Mac app-install dataset ({{N_APP}} tables). This check reads **INFORMATION_SCHEMA only**: table names, column names, types, partition information, row counts, sizes and write times. **No table row was read**, not even a LIMIT or a sample, and nothing was downloaded. The files hold dataset roles, table names and column names only: no device, user, serial, address or ticket value, and no project or dataset name. Files: `reports/mac_jamf_schema/` (index in `README.md`) and `docs/build_log/MAC_JAMF_SCHEMA_scripts/`.

## 0. The answer in short

- **No Mac failure sensor by name.** In the {{N_TABLES}} tables ({{N_COLUMNS}} columns, {{N_DISTINCT}} distinct names) no column name says kernel panic, crash or hang, shutdown cause, SMART or APFS, FileVault or encryption, or thermal state: strong name matches {{STRONG_PANIC}} for panic, {{STRONG_CRASH}} crash, {{STRONG_SHUTDOWN}} shutdown, {{STRONG_DISK}} disk health, {{STRONG_FILEVAULT}} FileVault, {{STRONG_THERMAL}} thermal. None says boot or logon duration, swap, or a macOS update status either. What matches are specs, restart times and averages that Orion already holds by name (section 5). Point 2 of "What would change the answer" in `MAC_SIGNALS_V1.md` is answered **no**, by column names; point 3 (a Mac enrollment date) is **met by name** (section 6).
- **Three things these tables hold that Orion lacks for Macs** (section 6): the MDM state of a Mac (`mac_application_reporting`: `mdm_capable`, `user_approved_mdm`, `mdm_profile_expiration`, `supervised`, `declarative_device_management`; Jamf: `managed`, `last_check_in`, `last_inventory_update`); the version of each installed application against a minimum, a current and a 30-days-ago version; and an enrollment or install date (`last_enrollment` in Jamf, `install_date`, `assigned_date` and `warranty_expire_date` in the asset records). None is a fault sensor.
- **Dates are not in the metadata.** All {{N_DM}} device-management tables are views and none of the {{N_BASE_WITH_COLS}} base tables with columns is partitioned, so there is no first or last partition. The one time they carry is the last write. {{W_ENG_BEFORE}} of the {{N_ENG}} Mac engineering tables and {{W_APP_BEFORE}} of the {{N_APP}} app-install tables were last written before 2026-04-01 and cannot hold a day of 2026-04-01 to 2026-10-28; the newest write in the Mac engineering dataset is {{ENG_LAST_WRITE_MAX}}. **Five tables could cover the window** (all app-install, written 2026-10-31 or 2026-11-01); their first day is not in the metadata. The {{W_VIEW}} views are unknown (section 7).
- **Cost {{COST_USD}}**: {{N_RUN}} queries, {{BILLED_MB}} billed, every query dry-run first, against a stop at $1.
- **No recommendation to download yet; the owner decides.** Two open points that need your go-ahead are in section 7.

## 1. Scope, method and cost

- **Which tables.** The three groups were found by their table names (a free listing of datasets and tables): {{N_DM}}, {{N_ENG}} and {{N_APP}} tables, the same names as in `MAC_SIGNALS_V1.md` section 2.8, none missing and none new. The device-management dataset is in the production project, the other two in the query project.
- **What was read, per group (5 queries).** `TABLES` (type, creation time), `COLUMNS` (name, type, position, partition and clustering flags), `COLUMN_FIELD_PATHS` (nested fields: none exist), `TABLE_OPTIONS` (partition expiry, table expiry, partition filter: none set) and `PARTITIONS` (rows, logical bytes, last write and partition ids of each table).
- **Not run: `TABLE_STORAGE`.** Its dry run for the query project is {{STORAGE_GB}} ({{STORAGE_USD}} a query) because the view scans the storage metadata of the whole project, and `PARTITIONS` already gives rows, size and last write for all {{N_BASE_WITH_COLS}} base tables with columns. For the production project the `TABLE_STORAGE` dry run was refused (access denied, 9 regions tried), and its 14 tables are views, which have no storage.
- **Guard.** `jbq.py` refuses any statement whose FROM or JOIN target is not one of six INFORMATION_SCHEMA views (a table, a view, `__TABLES__`, a LIMIT sample) before any call. `j5_guard_test.py`: 10 such statements refused without a call, the 6 query kinds accepted. The job names of the query log carry roles only.
- **Rows and size.** A table that is not partitioned has one `PARTITIONS` entry with no partition id: {{N_ONE_ENTRY}} of the {{N_BASE_WITH_COLS}} base tables with columns have exactly that. Two Mac engineering tables (`mac_os_adoption`, `testing_table_1`) have no columns and no entry: nothing is stored. A view has no rows or size in the metadata.

{{COST}}

How to read the group tables in sections 2 to 4: *rows* and *size* (logical bytes) are from `PARTITIONS`; *date column* is the best date-like column by name and type, and *range not in metadata* means the table is not partitioned (or is a view), so only a read of that column could give the range; *device keys* are the columns that could identify a Mac (section 8); *flagged columns* are the strong name matches of section 5, with the count of weak ones (`flags.csv` has every match); *same flags as* means the flagged columns (strong and weak) are the same as in the earlier table named.

## 2. The device-management dataset ({{N_DM}} views, {{COLS_DM}} columns)

{{GROUP_DM}}

- **All 14 are views**, created {{DM_CREATED_MIN}} to {{DM_CREATED_MAX}}: rows, size, partitions and write time are not in the metadata. They are 5 Jamf views, 4 Intune views (3 Autopilot, 1 managed device), 3 SCCM views, `alm_hardware_detail` (asset records) and `entraid_devices`.
- **`jamf_device_data` (32 columns)** holds the 15 Jamf fields of the inventory snapshots of `MAC_SIGNALS_V1.md` section 2.8 (OS version and build, processor type, cores, speed, RAM, battery cycle count, condition and capacity, free disk, drive capacity, managed flag, last check-in, last inventory update, last enrollment), plus keys, a user id and load stamps. The battery, disk, RAM and date fields are text (STRING). No fault sensor.
- **`jamf_applications` and `jamf_software_data_catalog` (14 names each)** are installed-application lists by name (`udid`, application name, version, bundle id, path, Mac App Store flag, `is_deleted`). `jamf_app_version_compliance` (per application) and `jamf_patch_releases` (per patch title) are catalogs with no device key.
- **Intune, Autopilot and SCCM** are Windows device-management tooling by name; the Intune fields were empty for Macs in the inventory snapshots (`MAC_SIGNALS_V1.md` section 2.8). No row was read here to test that again.
- **`alm_hardware_detail`** holds asset records: assignment, install, warranty and disposal dates, install status and device condition, with `serial_number` and `computer_name` as keys.

## 3. The Mac engineering dataset ({{N_ENG}} tables, {{COLS_ENG}} columns, {{ROWS_ENG}} rows, {{SIZE_ENG}})

{{GROUP_ENG}}

- **Written once.** The {{N_ENG_COLS}} tables with columns were each written once (created = last written), between {{ENG_LAST_WRITE_MIN}} and {{ENG_LAST_WRITE_MAX}}; none is partitioned.
- **Orion device names.** {{FAM_ORION_SAME}} have the same {{N_ORION_NAMES}} column names ({{ORION_READ}} are Orion device fields read in `MAC_SIGNALS_V1.md` section 2.3, the other {{ORION_OTHER}} are keys, identifiers and timestamps); {{FAM_ORION_SUB}} has 31 of them; {{FAM_ORION_SUP}} hold all of them (`performance_data` adds {{EXTRA_PERF_COLS}}, four names of Orion's performance summary; `full_outer_join` adds the 32 Jamf device names, with three renamed duplicates).
- **Jamf names.** {{FAM_JDEV}} have the same 32 device names; {{FAM_JAPP}} have the same 14 application names.
- **Event, performance and application rows with Orion names.** `daily_event_details`, `daily_performance_detail` and `app_performance` carry event category and evidence, performance key and value, and metric name and value as row values. **`cpu_events` (4 columns: serial number, CPU, event category, event evidence)** is the CPU events table: the events are in the row values, as in Orion.
- **Application-version lists.** {{FAM_SIX}} have the same 6 names (serial number, last user, application name and version, report date, rank); `Slack_Info` is a variant with the OS name and a load date.
- **Two with new names.** `cascade_data` (19) has the Cascade catalog fields (device id, model, OS, CPU, RAM, available storage, battery condition, cost, last connection). `mac_application_reporting` (28) joins Jamf application and device names with the MDM flags and application-version columns: **the one table of the dataset with the MDM flags**, last written 2026-06-23.
- **Empty.** `mac_os_adoption` and `testing_table_1` have no columns.

## 4. The Mac app-install dataset ({{N_APP}} tables, {{COLS_APP}} columns, {{ROWS_APP}} rows, {{SIZE_APP}})

{{GROUP_APP}}

- **Application versus minimum version, per Mac.** {{FAM_CMP}} have the same 22 names: serial number, `udid`, application name, bundle id, path, version, OS version, check-in and inventory times, and the minimum, current and 30-days-ago versions with their numeric forms. `mac_hitorical_application_info` (spelling as in the name) was written once, on 2026-07-30.
- **Aggregates.** `mac_compliance_trends` (per report date and application: Macs with the app, compliant Macs, compliance percent, versions below minimum) and `first_seen_test` (enrollment month, total enrolled that month, application status, device count) have no device key.
- **Application-version lists.** `slack_0220`, `slack_4_48_95` and `slack_info` have the 6 names of section 3; `slack_4_48_95` was written on 2026-10-31.
- **Five tables were written in the last days**, on 2026-10-31 or 2026-11-01, and created from 2026-02-20 to 2026-07-31 (`first_seen_test`, `mac_compliance_trends`, `mac_daily_application_info`, `mac_historical_application_info`, `slack_4_48_95`).

## 5. The 13 topics: what the names say

A column is flagged when its name matches the topic and its type can carry it (a free-space column that is a BOOL or a DATE would not count; the type test rejected {{N_POOR}} of the {{N_FLAG_ROWS}} name matches: every matched column is text, a number, a date or a timestamp, which can carry the signal). **Strong** means the name says it; **weak** means a spec or related field (an OS version, a total size, a restart time with no cause, a CPU type). The Windows 11 readiness fields (`win11_*`: TPM, secure boot, memory, processor) are Windows-only and not flagged. Generic key / value and event columns are listed last: their row values can carry any signal and the names say nothing. `signal_columns.csv` has every name with its tables.

{{SIGNALS}}

Types in the three groups are STRING, INT64, FLOAT64, BOOL, DATE and TIMESTAMP. The Jamf and Orion-copy columns are text, so a number such as free disk space is a STRING there.

## 6. Signals Orion lacks for Macs that these tables appear to hold

"Appear to hold" means a column of that name exists; whether it has a value for a Mac is not known (no row was read).

1. **MDM and profile status of a Mac.** `mac_application_reporting`: `mdm_capable`, `user_approved_mdm`, `mdm_profile_expiration`, `supervised`, `declarative_device_management`, `managed`. Jamf (`jamf_device_data` and its copies `jamf_data_lake`, `jamf_data_lookup`, `full_outer_join`): `managed`, `last_check_in`, `last_inventory_update`, `last_enrollment`. Orion has no MDM state for Macs (`MAC_SIGNALS_V1.md` section 2.4). All are configuration state, not a fault reading.
2. **Application version against a minimum version, per Mac.** `application_version` with `minimum_version`, `current_version` and `version_30_days_ago` (and numeric forms) in `mac_daily_application_info`, `mac_historical_application_info` and `mac_application_reporting`; the pair of views `jamf_applications` and `jamf_app_version_compliance` holds the same parts. Orion holds the OS version and build only. This is application patch status, not a macOS update status.
3. **A Mac enrollment or install date.** `last_enrollment` (Jamf, a STRING), `install_date`, `assigned_date`, `warranty_expire_date`, `disposal_date` with `install_status` and `device_condition` (`alm_hardware_detail`, keyed by `serial_number` and `computer_name`). Orion has the first-seen time only; `MAC_SIGNALS_V1.md` section 5 named a Mac enrollment date as one thing that would change the answer.

**Not found by name in any of the {{N_TABLES}} tables:** kernel panic, crash or hang, shutdown cause or an unexpected-restart flag, SMART or APFS, FileVault or encryption, thermal or throttling, boot or logon duration, swap, and a macOS update status (pending or last update). These are the same gaps as in Orion.

## 7. Which tables cover 2026-04-01 to 2026-10-28

No table is partitioned and the views have no metadata, so no first or last day can be read. The last write gives one certain thing: **a table cannot hold a day later than its last write** (a day of the window cannot have been written before it happened). On that rule:

{{COVERAGE}}

- **Confirmed to cover the window: none.** Only a read of the date column of a table (a minimum and a maximum of `load_date` or `report_date`) can show the first day; the brief did not allow it.
- **One estimate, for the five that could.** `mac_historical_application_info` has {{HIST_ROWS}} rows against {{DAILY_ROWS}} in `mac_daily_application_info`: about {{HIST_DAYS}} times the size of the daily table. If the daily table is one day of data and the history adds one such day at a time, the history holds about {{HIST_DAYS}} days, which fits its creation on 2026-07-30 and not a start on 2026-04-01. This is an estimate from row counts, not a date read.
- **Open, each needs your go-ahead (none is a download):** (1) read the text of the 14 views (`INFORMATION_SCHEMA.VIEWS`; it names the base tables, whose partitions would then give rows and dates; about $0.0001 for the views; not done because the brief lists `TABLES`, `TABLE_STORAGE` and `PARTITIONS` only and the view text carries dataset names); (2) one minimum and maximum of the date column of each of the five live tables (a read of one column, no value leaves BigQuery; priced first with a free dry run).

## 8. Device keys that could join to the Orion tables

The Orion tables are keyed by `computer_name` (the short host name, `LOWER(SPLIT(computer_name, '.')[OFFSET(0)])`) and `computer_id`, and the device table also holds `serial_number` and `load_date`. Names only:

{{KEYS}}

- **Jamf device tables** (`jamf_device_data` and its copies) have `computer_name`, `serial_number` and `udid` together, so a `udid` can be mapped to a host name through them. **The application tables** (`mac_*_application_info`, `mac_application_reporting`) have `serial_number` and `udid` and no host name: they meet Orion by serial number, which the ticket links already use (575 of the 934 Mac tickets are tied to their PC by serial number, `MAC_SIGNALS_V1.md` section 1.8).
- A match on a serial number or a host name is a name match; its rate is not known without reading rows.

## 9. Checks, cost, caveats, files

- **Checks.** (1) The three groups hold {{N_DM}}, {{N_ENG}} and {{N_APP}} tables, the names of `MAC_SIGNALS_V1.md` section 2.8, none missing, none new. (2) {{N_COLUMNS}} columns = the sum of the per-table counts; {{N_DISTINCT}} distinct names; 0 nested fields; 0 table options set. (3) {{N_ONE_ENTRY}} of {{N_BASE_WITH_COLS}} base tables with columns have exactly one `PARTITIONS` entry and no partition id. (4) The guard test refused 10 of 10 statements that could read a table row or change data, and accepted the 6 query kinds. (5) {{N_CHECKS}} statements of this file about tables, column names and dates are asserted in `j4_md.py` against the report files, and the build stops if one fails. (6) Privacy scan: {{SCAN}}.
- **Cost.** Table in section 1: {{N_RUN}} queries, {{BILLED_MB}} billed ({{COST_USD}} at $6.25 per TiB, 10 MiB minimum per query); {{N_DRY_OK}} dry runs passed and {{N_DRY_FAILED}} failed (the `TABLE_STORAGE` region probes of the production project, access denied; a failed dry run bills nothing); the two `TABLE_STORAGE` dry runs of the query project ({{STORAGE_GB}} each, {{STORAGE_USD}} a query) were priced and not run. No query was near the $1 stop.
- **Caveats.** A column name is not a value: a flagged column may be empty for Macs (the Intune fields were). Text columns (all Jamf fields and the Orion-copy fields) could hold anything. A view's base tables, rows and dates are unknown. "Last write" is the last time data was written to the table, taken from `PARTITIONS`. The `slack_*` tables are named for an application; by columns they are application-version lists. A weak match is a related or spec column, not a signal.
- **Files.** `reports/mac_jamf_schema/`: `tables.csv` (42 tables), `columns.csv` ({{N_COLUMNS}} columns), `flags.csv` (every name match), `signal_columns.csv`, `device_keys.csv`, `window_coverage.csv`, `bq_query_log.csv`, `README.md`. Scripts in `docs/build_log/MAC_JAMF_SCHEMA_scripts/`: `jbq.py` (metadata-only helper and guard), `j1_discover.py` (free listing), `j2_metadata.py` (the queries), `jflags.py` (the flag rules), `j3_tables.py` (the report files), `j4_md.py`, `j4_doc.py`, `j4_template.md` (this file), `j5_guard_test.py`, `j6_privacy_scan.py`, `jcommon.py`. The scratch folder `results/mac_jamf_schema/` (dataset names, raw metadata) was deleted at the end; free disk {{FREE_DISK}}.
