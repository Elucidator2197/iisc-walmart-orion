"""J5: test of the guard of jbq.py, offline (no BigQuery call: the client is replaced by a function that fails if it is ever used).
Every statement that could read a table row, or anything but INFORMATION_SCHEMA metadata, must be refused before a call; the six query kinds of j2_metadata.py must pass the checks.
Run from the project root: .venv/bin/python -I -B docs/build_log/MAC_JAMF_SCHEMA_scripts/j5_guard_test.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jbq  # noqa: E402


def _no_client():
    raise AssertionError("the BigQuery client was used")


jbq.client = _no_client
P = "`proj.dset"
refused = {
    "a plain SELECT on a table": f"SELECT * FROM {P}.some_table`",
    "a LIMIT sample of a table": f"SELECT * FROM {P}.some_table` LIMIT 1",
    "the __TABLES__ meta-table": f"SELECT table_id, row_count FROM {P}.__TABLES__`",
    "a table through a JOIN": f"SELECT a.table_name FROM {P}.INFORMATION_SCHEMA.TABLES` a JOIN {P}.some_table` b ON TRUE",
    "an INFORMATION_SCHEMA view that is not on the list (JOBS)": f"SELECT query FROM {P}.INFORMATION_SCHEMA.JOBS`",
    "the view text (VIEWS)": f"SELECT view_definition FROM {P}.INFORMATION_SCHEMA.VIEWS`",
    "a table through UNNEST": "SELECT x FROM UNNEST([1, 2, 3]) AS x",
    "a statement with no FROM": "SELECT 1",
    "an INSERT": f"INSERT INTO {P}.some_table` VALUES (1)",
    "a CREATE TABLE AS SELECT": f"CREATE TABLE {P}.new_table` AS SELECT table_name FROM {P}.INFORMATION_SCHEMA.TABLES`",
}
passed = {
    "TABLES": f"SELECT table_name, table_type, creation_time FROM {P}.INFORMATION_SCHEMA.TABLES` ORDER BY table_name",
    "COLUMNS": f"SELECT table_name, column_name, data_type FROM {P}.INFORMATION_SCHEMA.COLUMNS` ORDER BY table_name",
    "COLUMN_FIELD_PATHS": f"SELECT table_name, field_path FROM {P}.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS` WHERE field_path != column_name",
    "TABLE_OPTIONS": f"SELECT table_name, option_name FROM {P}.INFORMATION_SCHEMA.TABLE_OPTIONS` WHERE option_name IN ('partition_expiration_days')",
    "PARTITIONS": f"SELECT table_name, COUNT(*) FROM {P}.INFORMATION_SCHEMA.PARTITIONS` GROUP BY table_name",
    "TABLE_STORAGE": "SELECT table_name, total_rows FROM `proj.region-us.INFORMATION_SCHEMA.TABLE_STORAGE` WHERE table_schema = 'dset'",
}
bad = 0
for what, sql in refused.items():
    try:
        jbq.dry(sql, "guard_test")
        print(f"  NOT REFUSED: {what}")
        bad += 1
    except ValueError:
        pass
    except AssertionError:
        print(f"  REACHED THE CLIENT: {what}")
        bad += 1
for what, sql in passed.items():
    try:
        jbq.check_read_only(sql)
        jbq.check_metadata_only(sql)
    except ValueError as e:
        print(f"  WRONGLY REFUSED: {what}: {e}")
        bad += 1
print(f"{len(refused)} statements refused before any call, {len(passed)} INFORMATION_SCHEMA queries accepted; failures: {bad}")
sys.exit(1 if bad else 0)
