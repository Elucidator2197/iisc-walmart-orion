#!/usr/bin/env python3
"""Prompt D4 step 2 - local counts: per table and day the rows and distinct PCs (short host) in
  (a) the raw pulled files   data/raw/orion/<table>/<week>/<pull>.jsonl.gz
  (b) the incoming files     data/incoming/<pull>/orion_week_<wk>/<out_table>.jsonl.gz (D3 pulls, later D4 pulls) and the copies of the
                             core pulls (older_readings, newest_readings, retired_*, newest_users)
  (c) the built stores       data/fleet/telemetry, data/daily/telemetry, data/daily/extra/<table>
Read only (DuckDB). Counts are by (pull, day) and over all pulls of the table ('union' rows: pull = '*'); rows are summed, PCs are the
distinct hosts. A second pair of columns counts only the 37,228 store PCs (data/daily/pcs.parquet) so the raw files can be compared with the
store of store PCs. Writes runs/2026-10-25_D4/local_counts_raw/<name>.csv (one file per table / group, skipped when present) and, with
`merge`, runs/2026-10-25_D4/local_counts.csv.

Usage: .venv/bin/python3 -I scripts/pull/d4_local_counts.py raw|incoming|stores|merge [--only table]"""

import argparse
import glob
import re
import sys
import time
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-25_D4"
RAW = ROOT / "data" / "raw" / "orion"
INC = ROOT / "data" / "incoming"
OUT = RUN / "local_counts_raw"
HOSTX = "lower(split_part(lower(trim(coalesce(computer_name, host))), '.', 1))"
PULLX = "regexp_extract(filename, '([^/]+)\\.jsonl\\.gz$', 1)"


def con():
    c = duckdb.connect()
    tmp = RUN / "duckdb_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    c.execute("SET threads=10")
    c.execute("SET memory_limit='22GB'")
    c.execute(f"SET temp_directory='{tmp}'")
    c.execute("SET max_temp_directory_size='6GB'")          # protect the disk floor: spills are capped
    hosts = pd.read_parquet(ROOT / "data" / "daily" / "pcs.parquet", columns=["host"]).drop_duplicates()
    hosts["h"] = hosts["host"].str.lower().str.split(".").str[0]
    sh = hosts[["h"]].drop_duplicates().assign(is_store=1)
    c.register("store_hosts_df", sh)
    c.execute("CREATE TABLE store_hosts AS SELECT * FROM store_hosts_df")
    return c


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# summarised D3 pulls carry the number of source rows behind each PC-day in one column: the sum of that column per day is comparable with the
# row count of the source view (file stem -> column)
ROWCOL = {"events_daily": "ev_rows", "system_events_daily": "sys_rows", "gpu_daily": "gpu_rows", "disk_latency_daily": "latency_rows",
          "intune_cert_daily": "certs", "user_profile_daily": "profiles", "netadapter_daily": "adapters"}


def read_json_sql(files, rowcol=None):
    extra = f", {rowcol}:'BIGINT'" if rowcol else ""
    cols = "{computer_name:'VARCHAR', host:'VARCHAR', load_date:'VARCHAR', day:'VARCHAR', wk:'VARCHAR'" + extra + "}"
    return f"read_json({[str(f) for f in files]!r}, format='newline_delimited', columns={cols}, compression='gzip', filename=true)"


def _count_one(c, files, daily, days=None, rowcol=None):
    key = "substr(coalesce(day, load_date), 1, 10)" if daily else "wk"
    rc_in = f", {rowcol} AS rc" if rowcol else ", CAST(NULL AS BIGINT) AS rc"
    where = "" if days is None else "WHERE p.day IN (" + ",".join("'" + d + "'" for d in days) + ")"
    sql = f"""
    SELECT p.pull, p.day, count(*) AS rows, count(DISTINCT p.h) AS pcs, sum(p.rc) AS src_rows_sum,
           count(*) FILTER (WHERE p.h IS NULL OR p.h = '') AS rows_no_host,
           count(*) FILTER (WHERE s.is_store = 1) AS rows_store_pcs, count(DISTINCT p.h) FILTER (WHERE s.is_store = 1) AS pcs_store_pcs
    FROM (SELECT {PULLX} AS pull, {key} AS day, {HOSTX} AS h{rc_in} FROM {read_json_sql(files, rowcol)}) p
    LEFT JOIN store_hosts s ON s.h = p.h
    {where}
    GROUP BY GROUPING SETS ((p.pull, p.day), (p.day))
    """
    df = c.execute(sql).df()
    df["pull"] = df["pull"].fillna("*")
    return df


def count_json(c, files, daily=True, rowcol=None):
    """per (pull, day) and over all pulls: rows, distinct PCs, same for store PCs. Counted one week folder at a time (keeps the DuckDB
    spill small); a day that sits in two folders is recounted from all folders it appears in, so the union row is exact."""
    by_dir = {}
    for f in files:
        by_dir.setdefault(str(Path(f).parent), []).append(f)
    parts = []
    for d, fs in sorted(by_dir.items()):
        df = _count_one(c, fs, daily, rowcol=rowcol)
        df["dir"] = d
        parts.append(df)
    a = pd.concat(parts, ignore_index=True)
    nd = a[a["pull"] == "*"].groupby("day")["dir"].nunique()
    multi = sorted(nd[nd > 1].index)
    pn = a[a["pull"] != "*"].groupby(["pull", "day"])["dir"].nunique()
    multi = sorted(set(multi) | {d for (_, d) in pn[pn > 1].index})
    if multi:
        dirs = sorted(a[a["day"].isin(multi)]["dir"].unique())
        fs = [f for d in dirs for f in by_dir[d]]
        fix = _count_one(c, fs, daily, days=multi, rowcol=rowcol)
        fix["dir"] = "multi"
        a = pd.concat([a[~a["day"].isin(multi)], fix], ignore_index=True)
        log(f"  {len(multi)} days sit in more than one week folder: recounted together")
    return a.drop(columns=["dir"])


def do_raw(only=None):
    c = con()
    OUT.mkdir(parents=True, exist_ok=True)
    for tdir in sorted(RAW.iterdir()):
        t = tdir.name
        if not tdir.is_dir() or t.startswith("_") or (only and t != only):
            continue
        out = OUT / f"raw__{t}.csv"
        if out.exists():
            continue
        files = sorted(glob.glob(str(tdir / "*" / "*.jsonl.gz")))
        t0 = time.time()
        df = count_json(c, files, daily=(t != "device_user_weekly"))
        df.insert(0, "table", t)
        df.insert(0, "location", "raw")
        df.to_csv(out, index=False)
        log(f"raw {t}: {len(files)} files, {len(df)} groups, {time.time() - t0:.0f}s")


def do_incoming(only=None):
    c = con()
    OUT.mkdir(parents=True, exist_ok=True)
    groups = {}
    for mf in sorted(INC.glob("PULL_MANIFEST_D*_orion.csv")):
        m = pd.read_csv(mf, dtype=str, keep_default_na=False)
        for (t, pull), g in m.groupby(["table", "pull"]):
            groups.setdefault((t, pull), set()).update(INC / f for f in g.file)
    for (t, pull), files in sorted(groups.items()):
        name = f"incoming__{pull}__{t}"
        if (only and only not in (t, pull)) or (OUT / f"{name}.csv").exists():
            continue
        files = sorted(f for f in files if f.exists())
        t0 = time.time()
        stem = re.sub(r"\.jsonl\.gz$", "", Path(files[0]).name) if files else ""
        df = count_json(c, files, daily=(pull != "d3_users_all"), rowcol=ROWCOL.get(stem))
        df.insert(0, "table", t)
        df.insert(0, "location", "incoming")
        df.to_csv(OUT / f"{name}.csv", index=False)
        log(f"incoming {pull} / {t}: {len(files)} files, {len(df)} groups, {time.time() - t0:.0f}s")
    # copies of the core pulls kept in data/incoming (same content as the filed raw files): counted separately, never added to the raw counts
    for pull, t, daily in (("older_readings", "core_readings_daily", True), ("newest_readings", "core_readings_daily", True),
                           ("retired_mac_other", "core_readings_daily", True), ("retired_pcs", "core_readings_daily", True),
                           ("newest_users", "device_user_weekly", False)):
        name = f"incoming_copy__{pull}__{t}"
        if (only and only not in (t, pull)) or (OUT / f"{name}.csv").exists():
            continue
        files = sorted(glob.glob(str(INC / pull / "**" / "*.jsonl.gz"), recursive=True))
        if not files:
            continue
        df = count_json(c, files, daily=daily)
        df.insert(0, "table", t)
        df.insert(0, "location", "incoming_copy")
        df.to_csv(OUT / f"{name}.csv", index=False)
        log(f"incoming copy {pull}: {len(files)} files, {len(df)} groups")


def store_counts(c, pattern, daykey, hostkey="host"):
    sql = f"""SELECT substr(cast({daykey} AS VARCHAR), 1, 10) AS day, count(*) AS rows, count(DISTINCT lower(split_part(lower(cast({hostkey} AS VARCHAR)), '.', 1))) AS pcs
              FROM read_parquet('{pattern}', union_by_name=true) GROUP BY day"""
    df = c.execute(sql).df()
    df.insert(0, "pull", "*")
    return df


def do_stores(only=None):
    c = con()
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [("fleet_telemetry", "core_readings_daily", ROOT / "data/fleet/telemetry/*.parquet", "date"),
            ("daily_telemetry", "core_readings_daily", ROOT / "data/daily/telemetry/*.parquet", "date")]
    for d in sorted((ROOT / "data/daily/extra").iterdir()):
        if d.is_dir():
            cols = c.execute(f"DESCRIBE SELECT * FROM read_parquet('{d}/**/*.parquet', union_by_name=true)").df()["column_name"].tolist()
            dk = "day" if "day" in cols else ("load_date" if "load_date" in cols else None)
            jobs.append((f"daily_extra", d.name, d / "**/*.parquet", dk))
    for name, t, pat, dk in jobs:
        out = OUT / f"store__{name}__{t}.csv"
        if (only and only not in (t, name)) or out.exists():
            continue
        if dk is None:
            log(f"store {name} {t}: no day column (first/last seen form): skipped")
            continue
        t0 = time.time()
        df = store_counts(c, str(pat), dk)
        df.insert(0, "table", t)
        df.insert(0, "location", f"store:{name}")
        df.to_csv(out, index=False)
        log(f"store {name} / {t}: {len(df)} days, {time.time() - t0:.0f}s")


def merge():
    parts = [pd.read_csv(f, dtype={"day": str}) for f in sorted(OUT.glob("*.csv"))]
    a = pd.concat(parts, ignore_index=True)
    a.to_csv(RUN / "local_counts.csv", index=False)
    print(f"local_counts.csv {len(a)} rows from {len(parts)} files")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["raw", "incoming", "stores", "merge"])
    ap.add_argument("--only")
    a = ap.parse_args()
    {"raw": lambda: do_raw(a.only), "incoming": lambda: do_incoming(a.only), "stores": lambda: do_stores(a.only), "merge": merge}[a.cmd]()
