#!/usr/bin/env python3
"""Prompt D3: free metadata + free table preview (tabledata.list) of the BASE tables behind the data_oasis_orion_raw_vw
views (the views are 'SELECT * FROM wmt-ebs-ade-prod.data_oasis_orion.<table>'; tabledata.list refuses views).
Prints only metadata and success/failure text, never rows."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-24_D3"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_bq_D3.json", K.RUN / "pull_bq_D3.log", K.RUN / "query_log_D3.csv"
import bq as B  # noqa: E402

BASE = "wmt-ebs-ade-prod.data_oasis_orion"
cl = B.client()
for t in sys.argv[1:]:
    ref = f"{BASE}.{t}"
    try:
        tb = cl.get_table(ref)
        print(t, "| type", tb.table_type, "| rows", tb.num_rows, "| bytes", tb.num_bytes, "| ncols", len(tb.schema),
              "| partition", tb.time_partitioning.type_ if tb.time_partitioning else None,
              (tb.time_partitioning.field if tb.time_partitioning else None), "| cluster", tb.clustering_fields)
    except Exception as e:  # noqa: BLE001
        print(t, "get_table failed:", type(e).__name__, str(e)[:250])
        continue
    try:
        rows = list(cl.list_rows(ref, max_results=3))
        print("   preview ok:", len(rows), "rows,", len(rows[0].keys()) if rows else 0, "columns")
    except Exception as e:  # noqa: BLE001
        print("   preview failed:", type(e).__name__, str(e)[:300])
