#!/usr/bin/env python3
"""Prompt D3: free dry-run probe of a few SQL statements (argv: name=SQL pairs read from a file, one per line 'name|sql').
Prints bytes only. Nothing is executed."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-24_D3"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_bq_D3.json", K.RUN / "pull_bq_D3.log", K.RUN / "query_log_D3.csv"
import bq as B  # noqa: E402
from google.cloud import bigquery  # noqa: E402

cl = B.client()
for line in Path(sys.argv[1]).read_text().splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    name, sql = line.split("|", 1)
    sql = sql.replace("{SRC}", B.SOURCE_DATASET)
    try:
        b = cl.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)).total_bytes_processed
        print(f"{name}: {b / 1e9:,.3f} GB")
        K.query_log({"name": "probe:" + name, "kind": "dry", "dry_run_bytes": b, "dry_run_cost_usd": f"{b / 1e12 * K.USD_PER_TB:.4f}", "status": "dry run"})
    except Exception as e:  # noqa: BLE001
        print(f"{name}: ERROR {type(e).__name__}: {str(e)[:260]}")
