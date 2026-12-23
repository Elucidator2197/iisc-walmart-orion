"""B2: table and column metadata (INFORMATION_SCHEMA and __TABLES__ only: no data row is read) of the Orion dataset and of the Tanium / Orion-named datasets of the query project.
Scope of the brief: "the Orion and Tanium datasets". A dataset is in scope when its own name, or the name of one of its tables, contains orion or tanium (found in b0), plus the one
copy of the Orion device table. Dataset names are not kept in the code (bqx.sandbox_name reads them from a scratch file); one dataset carries a personal ID in its name and is looked up at run time.
Results go to results/mac_signals_v1/_tmp/bq/ (scratch); the log of every query is reports/mac_signals_v1/bq_query_log.csv.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b2_metadata.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402

s = bqx.settings()
ORION = s["dataset"]                    # <prod project>.<orion dataset>
SBX = s["project"]                      # the query (sandbox) project
bqx.register_names(ORION)

# label -> dataset path. Labels are what reports may show; the second element says why the dataset is in scope.
SOURCES = {
    "orion": (ORION, "the Orion dataset the pulls read"),
    "tanium_test_1": (f"{SBX}.{bqx.sandbox_name('tanium_test_1')}", "dataset name has tanium"),
    "tanium_test_2": (f"{SBX}.{bqx.sandbox_name('tanium_test_2')}", "dataset name has tanium"),
    "orion_copy": (f"{SBX}.{bqx.sandbox_name('orion_copy')}", "a copy of the Orion device table"),
    "orion_test_view": (f"{SBX}.{bqx.sandbox_name('orion_test_view')}", "table name has ORION"),
    "orion_inventory": (f"{SBX}.{bqx.sandbox_name('orion_inventory')}", "table names have ORION"),
    "tanium_app_list": (f"{SBX}.{bqx.sandbox_name('tanium_app_list')}", "table name has tanium"),
}


def _personal_tanium_dataset() -> str:
    """The personal sandbox dataset with tanium in its name. Its name carries a user ID, so it is looked up when the script runs (an API call, free) and is never written into this file."""
    known = {bqx.sandbox_name("tanium_test_1"), bqx.sandbox_name("tanium_test_2")}
    hits = [d.dataset_id for d in bqx.client().list_datasets(max_results=500) if "tanium" in d.dataset_id.lower() and d.dataset_id not in known]
    return hits[0] if len(hits) == 1 else ""


_personal = _personal_tanium_dataset()
if _personal:
    SOURCES["tanium_personal"] = (f"{SBX}.{_personal}", "dataset name has tanium (personal sandbox, name withheld)")
for _lab, (_p, _w) in SOURCES.items():
    bqx.register_names(_p)

for lab, (path, why) in SOURCES.items():
    print(f"== {lab}: {why}")
    jobs = {
        f"b2_{lab}_tables": (f"SELECT table_name, table_type, creation_time FROM `{path}.INFORMATION_SCHEMA.TABLES` ORDER BY table_name",
                             ["table_name", "table_type", "creation_time"]),
        f"b2_{lab}_columns": (f"SELECT table_name, column_name, ordinal_position, data_type FROM `{path}.INFORMATION_SCHEMA.COLUMNS` ORDER BY table_name, ordinal_position",
                              ["table_name", "column_name", "ordinal_position", "data_type"]),
    }
    if lab == "orion":
        jobs["b2_orion_table_options"] = (f"SELECT table_name, option_name, option_value FROM `{path}.INFORMATION_SCHEMA.TABLE_OPTIONS` WHERE option_name IN ('description', 'labels')",
                                          ["table_name", "option_name", "option_value"])
        jobs["b2_orion_column_descriptions"] = (f"SELECT table_name, column_name, description FROM `{path}.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS` WHERE description IS NOT NULL AND TRIM(description) != ''",
                                                ["table_name", "column_name", "description"])
    else:
        jobs[f"b2_{lab}_sizes"] = (f"SELECT table_id AS table_name, row_count, size_bytes, TIMESTAMP_MILLIS(last_modified_time) AS last_modified FROM `{path}.__TABLES__`",
                                   ["table_name", "row_count", "size_bytes", "last_modified"])
    for name, (sql, cols) in jobs.items():
        try:
            bqx.run(sql, name, cols)
        except bqx.NeedApproval as e:
            print("  STOP, approval needed:", e)
            raise
        except Exception as e:      # noqa: BLE001
            print(f"  {name}: {type(e).__name__}: {bqx.scrub(e)[:400]}")

print("totals so far:", bqx.totals())
