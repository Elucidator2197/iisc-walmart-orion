#!/usr/bin/env python3
"""Prompt 11c Step 0e: Pull driver and app names from BigQuery.

For each of device_drivers_daily_detail and installed_application_daily_detail:
  6a  Top-100 most common names (training weeks W31-W39), pivoted presence per PC per week
  6b  Version changes: per PC per day, the names whose version changed from the previous day
  6c  Snapshots: one per PC on 3 dates (W31, W35, W39 Mondays), (name, version) pairs with >= 100 PCs

Each table is scanned exactly once (single combined query per table).
Fleet PCs only (385K from fleet_uniform), filtered client-side.

Budget: 2,100 GB / ~$13 (approved).  Dry-run confirmed: 1,989 GB / $12.43.

Output: data/incoming/fleet_names/
  {label}_top_names.json       [{rank, name, n_pcs}, ...]
  {label}_presence.parquet     host, week, r1..r100 (int8 binary flags for top-100 names)
  {label}_changes.parquet      host, date, changed_names (pipe-separated names)
  {label}_snapshots.parquet    host, snap_date, name, version

Log:     runs/2026-10-24_11c/query_log_11c.csv
Results: runs/2026-10-24_11c/step0e_fleet_names.json

  .venv/bin/python3 scripts/pull/pull_fleet_names.py plan   # dry run (free)
  .venv/bin/python3 scripts/pull/pull_fleet_names.py run    # real pull
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-24_11c"
K.STATE = K.RUN / "state_fleet_names.json"
K.LOG = K.RUN / "pull_fleet_names.log"
K.QUERY_LOG = K.RUN / "query_log_11c.csv"
K.BUDGET_TOTAL_BYTES = 2.1e12          # 2,100 GB approval
K.BUDGET_PER_QUERY_BYTES = 2.1e12

import bq as B  # noqa: E402

B.APPROVALS = K.RUN / "approvals_fleet_names.json"

import pandas as pd  # noqa: E402
import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

import pull_option_a as PA  # noqa: E402  (HOST expression)

HOST = PA.HOST                      # LOWER(SPLIT(computer_name, '.')[OFFSET(0)])
SRC = B.SOURCE_DATASET
START, END = "2026-07-27", "2026-10-21"
TRAIN_W0, TRAIN_W1 = "2026-W31", "2026-W39"
SNAP_DATES = ("2026-07-27", "2026-08-24", "2026-09-21")   # W31, W35, W39 Mondays
TOP_N = 100
POP_MIN_PCS = 100
FLEET = K.ROOT / "data" / "raw" / "orion" / "_pulls" / "2026-10-23" / "pc_lists" / "fleet_uniform" / "fleet_pcs.csv.gz"
OUT = K.INCOMING / "fleet_names"

# Source tables: (BQ table, name column, version column, short label)
TABLES = [
    ("device_drivers_daily_detail", "driver_name", "driver_version", "drivers"),
    ("installed_application_daily_detail", "application_name", "application_version", "apps"),
]


def fleet_hosts():
    return set(pd.read_csv(FLEET, dtype=str, usecols=["host"])["host"])


def sp():
    return B.scalars(start=START, end=END)


def combined_sql(table, name_col, ver_col):
    """Single query per table: top-100 names (T), presence (P), version changes (C), snapshots (S).

    The base CTE scans the source table once.  All four outputs are returned as a tagged UNION ALL so that
    BigQuery materialises the shared CTEs once and the source columns are scanned only once.
    """
    snap_in = ", ".join(f"'{d}'" for d in SNAP_DATES)
    return f"""
WITH base AS (
  SELECT
    {HOST} AS host,
    SUBSTR(CAST(load_date AS STRING), 1, 10) AS d,
    {name_col} AS name,
    IFNULL({ver_col}, '') AS ver
  FROM `{SRC}.{table}`
  WHERE load_date BETWEEN @start AND @end
    AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
    AND {name_col} IS NOT NULL AND TRIM({name_col}) != ''
),
-- one row per (host, day, name) with the MAX version (deterministic dedup)
day_ver AS (
  SELECT host, d, name, MAX(ver) AS ver
  FROM base GROUP BY host, d, name
),
-- add ISO week for presence and top-N counting
with_wk AS (
  SELECT *, FORMAT_DATE('%G-W%V', SAFE.PARSE_DATE('%Y-%m-%d', d)) AS wk
  FROM day_ver
),
-- top 100 names by distinct-PC count during training weeks
top100 AS (
  SELECT name, COUNT(DISTINCT host) AS n_pcs,
    ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) AS rk
  FROM with_wk
  WHERE wk >= '{TRAIN_W0}' AND wk <= '{TRAIN_W1}'
  GROUP BY name
  QUALIFY ROW_NUMBER() OVER (ORDER BY COUNT(DISTINCT host) DESC, name) <= {TOP_N}
),
-- 6a: per (host, week), the set of top-100 ranks present (comma-separated string)
pres AS (
  SELECT w.host, w.wk,
    STRING_AGG(DISTINCT CAST(t.rk AS STRING)) AS ranks
  FROM with_wk w
  JOIN top100 t ON w.name = t.name
  WHERE w.wk IS NOT NULL
  GROUP BY w.host, w.wk
),
-- 6b: version changes between consecutive days (LAG per host+name)
chg_raw AS (
  SELECT host, d, name, ver,
    LAG(ver) OVER (PARTITION BY host, name ORDER BY d) AS prev_ver,
    LAG(d) OVER (PARTITION BY host, name ORDER BY d) AS prev_d
  FROM day_ver
),
chg AS (
  SELECT host, d, STRING_AGG(name, '|' ORDER BY name) AS changed
  FROM chg_raw
  WHERE prev_ver IS NOT NULL
    AND ver != prev_ver
    AND DATE_DIFF(SAFE.PARSE_DATE('%Y-%m-%d', d),
                  SAFE.PARSE_DATE('%Y-%m-%d', prev_d), DAY) = 1
  GROUP BY host, d
),
-- 6c: (name, version) pairs present on >= {POP_MIN_PCS} distinct PCs fleet-wide
pop AS (
  SELECT name, ver
  FROM day_ver
  GROUP BY name, ver
  HAVING COUNT(DISTINCT host) >= {POP_MIN_PCS}
),
-- snapshots on 3 dates, restricted to popular pairs
snap AS (
  SELECT dv.host, dv.d AS snap_date, dv.name, dv.ver
  FROM day_ver dv
  JOIN pop ON dv.name = pop.name AND dv.ver = pop.ver
  WHERE dv.d IN ({snap_in})
)
-- tagged union: T=top names, P=presence, C=changes, S=snapshots
SELECT 'T' AS tag, CAST(rk AS STRING) AS c1, name AS c2,
       CAST(n_pcs AS STRING) AS c3, '' AS c4
FROM top100
UNION ALL
SELECT 'P', host, wk, ranks, '' FROM pres
UNION ALL
SELECT 'C', host, d, changed, '' FROM chg
UNION ALL
SELECT 'S', host, snap_date, name, ver FROM snap"""


# ── plan ─────────────────────────────────────────────────────────────

def plan():
    """Dry-run both queries, print scan sizes, and estimate output."""
    cl = B.client()
    results = {}
    total = 0
    for table, name_col, ver_col, label in TABLES:
        sql = combined_sql(table, name_col, ver_col)
        nb = B.dry(cl, sql, sp(), f"fleet_names:{label}", "data")
        cost = nb / 1e12 * K.USD_PER_TB
        results[label] = {"table": table, "scan_gb": round(nb / 1e9, 1),
                          "cost_usd": round(cost, 2), "scan_bytes": nb}
        total += nb

    total_cost = total / 1e12 * K.USD_PER_TB
    results["total"] = {"scan_gb": round(total / 1e9, 1), "cost_usd": round(total_cost, 2)}
    results["budget_gb"] = 2100
    results["under_budget"] = total / 1e9 < 2100
    results["free_disk_gb"] = round(K.free_gb(), 1)
    # Conservative output estimate: presence ~100 MB, changes ~200 MB, snapshots ~5 GB
    results["est_output_gb"] = 7.0
    results["disk_safe"] = K.free_gb() - 7.0 > K.MIN_FREE_GB

    (K.RUN / "plan_fleet_names.json").write_text(json.dumps(results, indent=1))
    K.log(f"[plan] total scan {total / 1e9:,.1f} GB (${total_cost:.2f}); budget 2,100 GB; "
          f"under budget: {results['under_budget']}; free {K.free_gb():.1f} GB; "
          f"est output ~7 GB; disk safe: {results['disk_safe']}")
    for label in ("drivers", "apps"):
        r = results.get(label, {})
        print(f"  {r.get('table', label):<44} {r.get('scan_gb', 0):9.1f} GB  ${r.get('cost_usd', 0):6.2f}")
    print(f"  {'TOTAL':<44} {results['total']['scan_gb']:9.1f} GB  ${results['total']['cost_usd']:6.2f}")
    print(f"\n  Free disk {results['free_disk_gb']:.1f} GB, est output ~{results['est_output_gb']:.0f} GB, "
          f"safe: {results['disk_safe']}")


# ── output helpers ────────────────────────────────────────────────────

def save_presence(label, pres_rows, top_names):
    """Pivot (host, week, ranks_string) into binary columns r1..r{TOP_N} and save as parquet."""
    if not pres_rows:
        K.log(f"[{label}] WARNING: no presence rows")
        return 0, 0
    records = []
    for row in pres_rows:
        present = set()
        for r in row["ranks"].split(","):
            r = r.strip()
            if r:
                present.add(int(r))
        rec = {"host": row["host"], "week": row["week"]}
        for rk in range(1, TOP_N + 1):
            rec[f"r{rk}"] = 1 if rk in present else 0
        records.append(rec)
    df = pd.DataFrame(records).sort_values(["host", "week"]).reset_index(drop=True)
    for rk in range(1, TOP_N + 1):
        df[f"r{rk}"] = df[f"r{rk}"].astype("int8")
    path = OUT / f"{label}_presence.parquet"
    df.to_parquet(str(path), index=False, compression="snappy")
    sz = path.stat().st_size
    K.log(f"[{label}] presence: {len(df):,} rows x {len(df.columns)} cols -> {sz / 1e6:.1f} MB")
    return len(df), sz


def save_changes(label, chg_rows):
    """Save version-change rows as parquet."""
    if not chg_rows:
        K.log(f"[{label}] no version changes")
        return 0, 0
    df = pd.DataFrame(chg_rows).sort_values(["host", "date"]).reset_index(drop=True)
    path = OUT / f"{label}_changes.parquet"
    df.to_parquet(str(path), index=False, compression="snappy")
    sz = path.stat().st_size
    K.log(f"[{label}] changes: {len(df):,} rows -> {sz / 1e6:.1f} MB")
    return len(df), sz


# ── per-table processing ─────────────────────────────────────────────

def process_table(cl, table, name_col, ver_col, label, hosts):
    """Run the combined query for one table and save all four outputs."""
    if K.load_state().get("tables", {}).get(label, {}).get("done"):
        K.log(f"[{label}] already done; skipping")
        return K.load_state()["tables"][label]

    sql = combined_sql(table, name_col, ver_col)
    nb = B.dry(cl, sql, sp(), f"fleet_names:{label}", "data")

    # Pre-approve (user gave standing approval for up to 2,100 GB)
    ap = json.loads(B.APPROVALS.read_text()) if B.APPROVALS.exists() else {}
    ap[f"fleet_names:{label}"] = {
        "approved_by": "user (Prompt 11c standing approval: total under 2,100 GB / ~$13)",
        "when": K.now(),
        "dry_run": f"{nb / 1e9:,.1f} GB; running total "
                   f"{(K.billed_total() + nb) / 1e9:,.0f} GB",
    }
    B.APPROVALS.write_text(json.dumps(ap, indent=1))

    K.check_disk(extra_gb=5.0)

    job = B.start(cl, sql, sp(), f"fleet_names:{label}", nb)
    K.log(f"[{label}] query started/attached; waiting for completion")
    B.finish(job, f"fleet_names:{label}", nb)
    billed = job.total_bytes_billed or 0
    K.log(f"[{label}] query done; billed {billed / 1e9:,.1f} GB "
          f"(${billed / 1e12 * K.USD_PER_TB:.2f}); reading results")

    # Clean up previous partial outputs
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob(f"{label}_*"):
        f.unlink()

    # ── stream results: separate by tag, keep only fleet PCs ──────
    top_names = []
    pres_rows = []
    chg_rows = []

    snap_schema = pa.schema([
        ("host", pa.string()), ("snap_date", pa.string()),
        ("name", pa.string()), ("version", pa.string()),
    ])
    snap_path = OUT / f"{label}_snapshots.parquet"
    snap_buffer = []
    snap_writer = None
    n_top = n_pres = n_chg = n_snap = n_dropped = n_total = 0

    try:
        for batch in B.arrow_batches(job):
            for row in batch:
                n_total += 1
                tag = row["tag"]

                if tag == "T":
                    top_names.append({"rank": int(row["c1"]),
                                      "name": row["c2"],
                                      "n_pcs": int(row["c3"])})
                    n_top += 1

                elif tag == "P":
                    h = row["c1"]
                    if h not in hosts:
                        n_dropped += 1
                        continue
                    pres_rows.append({"host": h, "week": row["c2"],
                                      "ranks": row["c3"]})
                    n_pres += 1

                elif tag == "C":
                    h = row["c1"]
                    if h not in hosts:
                        n_dropped += 1
                        continue
                    chg_rows.append({"host": h, "date": row["c2"],
                                     "changed_names": row["c3"]})
                    n_chg += 1

                elif tag == "S":
                    h = row["c1"]
                    if h not in hosts:
                        n_dropped += 1
                        continue
                    snap_buffer.append({"host": h, "snap_date": row["c2"],
                                        "name": row["c3"],
                                        "version": row["c4"]})
                    n_snap += 1
                    if len(snap_buffer) >= 500_000:
                        if snap_writer is None:
                            snap_writer = pq.ParquetWriter(
                                str(snap_path), snap_schema,
                                compression="snappy")
                        snap_writer.write_table(
                            pa.Table.from_pylist(snap_buffer,
                                                 schema=snap_schema))
                        snap_buffer.clear()

            if n_total % 10_000_000 == 0:
                K.log(f"[{label}] {n_total:,} rows "
                      f"(T:{n_top} P:{n_pres:,} C:{n_chg:,} "
                      f"S:{n_snap:,} drop:{n_dropped:,})")
                K.check_disk()

        # flush remaining snapshot buffer
        if snap_buffer:
            if snap_writer is None:
                snap_writer = pq.ParquetWriter(
                    str(snap_path), snap_schema, compression="snappy")
            snap_writer.write_table(
                pa.Table.from_pylist(snap_buffer, schema=snap_schema))
            snap_buffer.clear()

    finally:
        if snap_writer is not None:
            snap_writer.close()

    K.log(f"[{label}] result scan done: {n_total:,} total  "
          f"T:{n_top} P:{n_pres:,} C:{n_chg:,} S:{n_snap:,}  "
          f"dropped:{n_dropped:,}")

    # ── save top names ────────────────────────────────────────────
    top_names.sort(key=lambda x: x["rank"])
    (OUT / f"{label}_top_names.json").write_text(
        json.dumps(top_names, indent=1))

    # ── save 6a: pivoted presence ─────────────────────────────────
    n_pres_out, sz_pres = save_presence(label, pres_rows, top_names)
    del pres_rows

    # ── save 6b: version changes ──────────────────────────────────
    n_chg_out, sz_chg = save_changes(label, chg_rows)
    del chg_rows

    snap_sz = snap_path.stat().st_size if snap_path.exists() else 0
    K.log(f"[{label}] all saved; pres {sz_pres / 1e6:.1f} MB, "
          f"chg {sz_chg / 1e6:.1f} MB, snap {snap_sz / 1e6:.1f} MB; "
          f"free {K.free_gb():.1f} GB")

    result = {
        "done": True, "table": table,
        "billed_bytes": billed,
        "billed_gb": round(billed / 1e9, 1),
        "cost_usd": round(billed / 1e12 * K.USD_PER_TB, 2),
        "top_names": n_top,
        "presence_rows": n_pres_out, "presence_bytes": sz_pres,
        "change_rows": n_chg_out, "change_bytes": sz_chg,
        "snapshot_rows": n_snap, "snapshot_bytes": snap_sz,
        "total_result_rows": n_total,
        "dropped_not_in_fleet": n_dropped,
        "finished": K.now(),
    }
    K.update_state(f"tables/{label}", result)
    return result


# ── run ──────────────────────────────────────────────────────────────

def run():
    cl = B.client()
    hosts = fleet_hosts()
    K.log(f"[run] fleet {len(hosts):,} PCs; free {K.free_gb():.1f} GB")

    results = {}
    for table, name_col, ver_col, label in TABLES:
        K.log(f"[{label}] starting: {table}")
        try:
            result = process_table(cl, table, name_col, ver_col,
                                   label, hosts)
            results[label] = result
        except Exception as e:                          # noqa: BLE001
            K.log(f"[{label}] FAILED: {type(e).__name__}: "
                  f"{str(e)[:500]}")
            results[label] = {"failed": True,
                              "error": f"{type(e).__name__}: "
                                       f"{str(e)[:500]}"}

    summary = {
        "tables": results,
        "total_billed_gb": round(
            sum(r.get("billed_gb", 0) for r in results.values()), 1),
        "total_cost_usd": round(
            sum(r.get("cost_usd", 0) for r in results.values()), 2),
        "fleet_pcs": len(hosts),
        "output_files": sorted(
            str(p) for p in OUT.iterdir() if p.is_file()
        ) if OUT.exists() else [],
        "output_total_bytes": sum(
            p.stat().st_size for p in OUT.iterdir() if p.is_file()
        ) if OUT.exists() else 0,
        "finished": K.now(),
    }
    (K.RUN / "step0e_fleet_names.json").write_text(
        json.dumps(summary, indent=1, default=str))
    K.log(f"[run] finished; total billed "
          f"{summary['total_billed_gb']:.1f} GB "
          f"(${summary['total_cost_usd']:.2f}); "
          f"output {summary['output_total_bytes'] / 1e6:.1f} MB; "
          f"free {K.free_gb():.1f} GB")


# ── main ─────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["plan", "run"])
    a = ap.parse_args()
    K.RUN.mkdir(parents=True, exist_ok=True)
    {"plan": plan, "run": run}[a.step]()


if __name__ == "__main__":
    main()
