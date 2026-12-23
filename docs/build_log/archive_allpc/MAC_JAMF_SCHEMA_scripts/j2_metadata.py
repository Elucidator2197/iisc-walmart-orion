"""J2: table and column metadata of the three groups, from INFORMATION_SCHEMA only (COLUMNS, COLUMN_FIELD_PATHS, TABLES, TABLE_STORAGE, PARTITIONS, TABLE_OPTIONS).
No table is read: jbq.py refuses any FROM / JOIN target that is not one of those views. Every query is dry-run first; the whole set is dry-run, priced and checked against the $1 cap
before the first one runs. Results (names, counts, dates) go to results/mac_jamf_schema/_tmp/bq/ (scratch); the query log is reports/mac_jamf_schema/bq_query_log.csv (role names only).
Run from the project root: .venv/bin/python -I -B docs/build_log/MAC_JAMF_SCHEMA_scripts/j2_metadata.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jbq  # noqa: E402

WIN_LO, WIN_HI = "20260401", "20261028"          # the Orion window of the brief: 2026-04-01 to 2026-10-28 (211 days)
SPECIAL = "partition_id IS NULL OR partition_id IN ('__NULL__', '__UNPARTITIONED__')"
REGIONS = ["region-us", "region-eu", "region-us-central1", "region-us-east1", "region-us-east4", "region-us-west1", "region-us-west2", "region-europe-west1", "region-europe-west4"]

COLS = {
    "tables": ["table_name", "table_type", "creation_time"],
    "columns": ["table_name", "column_name", "ordinal_position", "data_type", "is_partitioning_column", "clustering_ordinal_position"],
    "fields": ["table_name", "column_name", "field_path", "data_type"],
    "options": ["table_name", "option_name", "option_value"],
    "partitions": ["table_name", "partition_rows", "special_partitions", "first_partition", "last_partition", "min_id_length", "max_id_length", "sum_rows", "sum_bytes", "last_modified",
                   "daily_ids", "days_in_window", "rows_in_window", "months_in_window", "hours_in_window"],
    "storage": ["table_name", "table_type", "total_rows", "total_partitions", "total_logical_bytes", "storage_last_modified_time"],
}


def sql_for(kind: str, project: str, dataset: str, region: str = "") -> str:
    path = f"{project}.{dataset}"
    if kind == "tables":
        return f"SELECT table_name, table_type, creation_time FROM `{path}.INFORMATION_SCHEMA.TABLES` ORDER BY table_name"
    if kind == "columns":
        return ("SELECT table_name, column_name, ordinal_position, data_type, is_partitioning_column, clustering_ordinal_position "
                f"FROM `{path}.INFORMATION_SCHEMA.COLUMNS` ORDER BY table_name, ordinal_position")
    if kind == "fields":
        return (f"SELECT table_name, column_name, field_path, data_type FROM `{path}.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS` "
                "WHERE field_path != column_name ORDER BY table_name, field_path")
    if kind == "options":
        return (f"SELECT table_name, option_name, option_value FROM `{path}.INFORMATION_SCHEMA.TABLE_OPTIONS` "
                "WHERE option_name IN ('partition_expiration_days', 'expiration_timestamp', 'require_partition_filter') ORDER BY table_name, option_name")
    if kind == "partitions":
        return ("SELECT table_name, COUNT(*) AS partition_rows, "
                f"COUNTIF({SPECIAL}) AS special_partitions, "
                f"MIN(IF({SPECIAL}, NULL, partition_id)) AS first_partition, "
                f"MAX(IF({SPECIAL}, NULL, partition_id)) AS last_partition, "
                "MIN(LENGTH(partition_id)) AS min_id_length, MAX(LENGTH(partition_id)) AS max_id_length, "
                "SUM(total_rows) AS sum_rows, SUM(total_logical_bytes) AS sum_bytes, MAX(last_modified_time) AS last_modified, "
                "COUNTIF(LENGTH(partition_id) = 8) AS daily_ids, "
                f"COUNTIF(LENGTH(partition_id) = 8 AND partition_id BETWEEN '{WIN_LO}' AND '{WIN_HI}') AS days_in_window, "
                f"SUM(IF(LENGTH(partition_id) = 8 AND partition_id BETWEEN '{WIN_LO}' AND '{WIN_HI}', total_rows, 0)) AS rows_in_window, "
                f"COUNTIF(LENGTH(partition_id) = 6 AND partition_id BETWEEN '{WIN_LO[:6]}' AND '{WIN_HI[:6]}') AS months_in_window, "
                f"COUNTIF(LENGTH(partition_id) = 10 AND SUBSTR(partition_id, 1, 8) BETWEEN '{WIN_LO}' AND '{WIN_HI}') AS hours_in_window "
                f"FROM `{path}.INFORMATION_SCHEMA.PARTITIONS` GROUP BY table_name ORDER BY table_name")
    if kind == "storage":
        return ("SELECT table_name, table_type, total_rows, total_partitions, total_logical_bytes, storage_last_modified_time "
                f"FROM `{project}.{region}.INFORMATION_SCHEMA.TABLE_STORAGE` WHERE table_schema = '{dataset}' AND NOT deleted ORDER BY table_name")
    raise KeyError(kind)


roles = jbq.load_roles()
jobs = {}
for role, info in roles.items():
    for kind in ("tables", "columns", "fields", "options", "partitions"):
        jobs[f"j2_{role}_{kind}"] = (sql_for(kind, info["project"], info["dataset"]), COLS[kind])

# TABLE_STORAGE is a region view: find the region of each dataset by dry runs (free); no region -> the PARTITIONS totals stand in
storage_region = {}
for role, info in roles.items():
    for region in REGIONS:
        name = f"j2_{role}_storage"
        try:
            sql = sql_for("storage", info["project"], info["dataset"], region)
            jbq.dry(sql, name)          # free, logged; a failed dry run (wrong region) bills nothing
            storage_region[role] = region
            jobs[name] = (sql, COLS["storage"])
            print(f"  {role}: TABLE_STORAGE reachable (region of the dataset found)")
            break
        except Exception as e:      # noqa: BLE001
            last = f"{type(e).__name__}: {jbq.scrub(e)[:160]}"
    else:
        print(f"  {role}: TABLE_STORAGE not reachable ({last})")

sizes = jbq.plan(jobs)              # dry-runs all (free, logged), prints the projected cost, stops if over $1
for name, (sql, cols) in jobs.items():
    jbq.guard_budget(name, sizes[name])
    jbq.run_dry_checked(sql, name, cols, sizes[name])

t = jbq.totals()
print(f"queries run {t['queries_run']}, dry runs {t['dry_runs']}, billed {t['billed_bytes'] / 1e6:,.1f} MB, ${t['usd']:.5f}")
