#!/usr/bin/env python3
"""Prompt D3 step 1 (free): dry-run every query of d3_specs, write runs/2026-10-24_D3/plan.csv.
Expected size on disk = expected output rows x bytes per row (gzipped JSON lines, sorted by PC then day):
  rows  = PC-days of the fleet store (85.9 M kept PC-days, 1 Feb-23 Oct) x the table's coverage (upper bound 1.0), or the table's own
          row scale for the small tables (predictions, targets, certificates, profiles) and since-dates (GPU 16 Apr, disk latency 12 Aug,
          system events 23 Mar, certificates / profiles 14 Oct);
  bytes per row = 7 (keys: host, day, computer_id, serial) + 1.2 per numeric + 1.5 per category + 0.6 per count / flag + 1.0 per
          days-since column. Calibration: Prompt 11b's core readings (15 numbers + 2 keys) gzip to 17.4 B per row; Prompt 10b's aggregated
          counts to 6-16 B; static columns repeat day after day and compress better. Re-measured after the first part of every query.
Phase A = dry run <= 200 GB (domain / format checks included), phase B = above."""
import argparse
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_env import B, K  # noqa: E402,I001
from d3_specs import SPECS  # noqa: E402

import pandas as pd  # noqa: E402
from google.cloud import bigquery  # noqa: E402

GB = 1e9
OUTCOLS = {}


def est_bytes_per_row(s):
    e = s.get("est") or {}
    return 7 + 1.2 * e.get("num", 0) + 1.5 * e.get("cat", 0) + 0.6 * e.get("cnt", 0) + 1.0 * e.get("days", 0)


def dry_one(name):
    s = SPECS[name]
    cl = B.client()
    try:
        cfg = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
        job = cl.query(s["sql"], job_config=cfg)
        try:
            OUTCOLS[name] = [f.name for f in (job.schema or [])]        # free: the dry run also returns the result schema
        except Exception:  # noqa: BLE001
            OUTCOLS[name] = []
        return name, job.total_bytes_processed, ""
    except Exception as e:  # noqa: BLE001
        return name, None, f"{type(e).__name__}: {str(e)[:300]}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    names = [n for n in SPECS if (not a.only or a.only in n)]
    res = {}
    with ThreadPoolExecutor(6) as ex:
        for n, b, err in ex.map(dry_one, names):
            res[n] = (b, err)
            if b is not None:
                K.query_log({"name": n, "kind": "dry", "dry_run_bytes": b, "dry_run_cost_usd": f"{b / 1e12 * K.USD_PER_TB:.4f}", "status": "dry run"})
            K.log(f"[plan] {n}: " + (f"{b / GB:,.2f} GB ${b / 1e12 * K.USD_PER_TB:.3f}" if b is not None else f"ERROR {err}"))
    rows = []
    for n in names:
        s, (b, err) = SPECS[n], res[n]
        bpr = est_bytes_per_row(s) if s["kind"] != "domain" else 0
        rows_est = s["est_rows"] if s["kind"] != "domain" else 0
        gz = rows_est * bpr / GB
        e = s.get("est") or {}
        rows.append({
            "query": n, "kind": s["kind"], "table": s["table"], "columns": ";".join(s.get("src_cols", [])),
            "n_output_columns": (len(OUTCOLS.get(n) or []) or (7 + sum(e.get(k, 0) for k in ("num", "cat", "cnt", "days")))) if s["kind"] != "domain" else "",
            "output_columns": ";".join(OUTCOLS.get(n) or []),
            "bytes_scanned": b if b is not None else "", "scan_gb": round(b / GB, 3) if b is not None else "",
            "cost_usd": round(b / 1e12 * K.USD_PER_TB, 3) if b is not None else "",
            "est_output_rows": int(rows_est) if rows_est else "", "est_bytes_per_row_gz": round(bpr, 1) if bpr else "",
            "est_output_gb_gz": round(gz, 3) if rows_est else "",
            "size_method": ("rows = PC-days x coverage (upper bound) or table scale; B/row = 7 keys + 1.2 num + 1.5 cat + 0.6 cnt + 1.0 days-since; "
                            "gzip JSON lines sorted by PC and day" if s["kind"] != "domain" else "result is a few KB (value counts)"),
            "phase": ("A" if (b is not None and b <= K.BUDGET_PER_QUERY_BYTES) else ("B" if b is not None else "ERROR")),
            "status": "dry run ok" if b is not None else err, "purpose": s.get("purpose", "")})
    df = pd.DataFrame(rows)
    out = K.RUN / ("plan.csv" if not a.only else "plan_partial.csv")
    df.to_csv(out, index=False, quoting=csv.QUOTE_MINIMAL)
    ok = df[df.bytes_scanned != ""]
    K.log(f"[plan] {len(df)} queries; phase A {int((df.phase == 'A').sum())} ({ok[ok.phase == 'A'].bytes_scanned.astype(float).sum() / GB:,.0f} GB), "
          f"phase B {int((df.phase == 'B').sum())} ({ok[ok.phase == 'B'].bytes_scanned.astype(float).sum() / GB:,.0f} GB), errors {int((df.phase == 'ERROR').sum())}")


if __name__ == "__main__":
    main()
