#!/usr/bin/env python3
"""Prompt D3 step 1 (free): dry-run `SELECT <column> FROM <view>` for every Orion column of docs/COLUMN_LEDGER.csv.
A dry run costs nothing and returns the exact bytes a query would scan; NULLs cost 0 bytes, so bytes ~ 0 means the column is
empty over the whole history, and the bytes of any query are the SUM of its columns' bytes (BigQuery bills each referenced
column once). Output runs/2026-10-24_D3/column_bytes.csv (table, column, type, table_rows, bytes, bytes_per_row)."""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-24_D3"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_bq_D3.json", K.RUN / "pull_bq_D3.log", K.RUN / "query_log_D3.csv"
import bq as B  # noqa: E402

import pandas as pd  # noqa: E402
from google.cloud import bigquery  # noqa: E402

L = pd.read_csv(K.ROOT / "docs" / "COLUMN_LEDGER.csv", dtype=str, keep_default_na=False)
L = L[L.source.str.startswith("Orion")]
CAT = pd.read_csv(K.ROOT / "docs" / "source_catalog.csv", dtype=str, keep_default_na=False)
ROWS = CAT.groupby("table_name")["table_row_count"].first().to_dict()
cl = B.client()


def one(r):
    sql = f"SELECT `{r.column}` FROM `{B.SOURCE_DATASET}.{r.table}`"
    for attempt in range(4):
        try:
            cfg = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
            return r.table, r.column, r.type, cl.query(sql, job_config=cfg).total_bytes_processed
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {str(e)[:150]}"
    return r.table, r.column, r.type, err


def main():
    rows = list(L.itertuples())
    K.log(f"[columns_dry] {len(rows)} columns, one dry run each (free)")
    out, bad = [], []
    with ThreadPoolExecutor(8) as ex:
        for t, c, ty, b in ex.map(one, rows):
            if isinstance(b, str):
                bad.append((t, c, b))
                continue
            n = ROWS.get(t, "")
            n = float(n) if n not in ("", "nan") else None
            out.append({"table": t, "column": c, "type": ty, "table_rows": n or "", "bytes": b,
                        "bytes_per_row": round(b / n, 2) if n else ""})
    pd.DataFrame(out).to_csv(K.RUN / "column_bytes.csv", index=False)
    for t, c, e in bad:
        K.log(f"[columns_dry] FAILED {t}.{c}: {e}")
    K.query_log({"name": "columns_dry_all", "kind": "dry", "dry_run_bytes": sum(o["bytes"] for o in out),
                 "dry_run_cost_usd": "0", "status": f"{len(out)} dry runs ok, {len(bad)} failed (no cost: dry runs are free)",
                 "note": "per-column bytes for the cost model; nothing was executed"})
    K.log(f"[columns_dry] done: {len(out)} ok, {len(bad)} failed")


if __name__ == "__main__":
    main()
