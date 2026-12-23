"""Q0: dataset metadata only (INFORMATION_SCHEMA): tables, columns with types, descriptions. No data row is read.
Run: .venv/bin/python -I _mac_check/q0_metadata.py"""

import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402

ds = bqx.settings()["dataset"]

Q = {
    "q0_tables": (f"SELECT table_name, table_type FROM `{ds}.INFORMATION_SCHEMA.TABLES` ORDER BY table_name", ["table_name", "table_type"]),
    "q0_columns": (f"SELECT table_name, column_name, ordinal_position, data_type FROM `{ds}.INFORMATION_SCHEMA.COLUMNS` ORDER BY table_name, ordinal_position",
                   ["table_name", "column_name", "ordinal_position", "data_type"]),
    "q0_table_options": (f"SELECT table_name, option_name, option_value FROM `{ds}.INFORMATION_SCHEMA.TABLE_OPTIONS` WHERE option_name IN ('description', 'labels')",
                         ["table_name", "option_name", "option_value"]),
    "q0_column_descriptions": (f"SELECT table_name, column_name, description FROM `{ds}.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS` WHERE description IS NOT NULL AND TRIM(description) != ''",
                               ["table_name", "column_name", "description"]),
}

for name, (sql, cols) in Q.items():
    try:
        bqx.run(sql, name, cols)
    except Exception as e:      # noqa: BLE001
        print(f"  {name}: {type(e).__name__}: {str(e)[:500]}")

print("totals so far:", bqx.totals())
