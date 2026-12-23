#!/usr/bin/env python3
"""Prompt D4 step 1 - source counts: per table and per load day, the number of rows and distinct PCs (short host, lower case, the
D3 key) in the Orion source views, plus the first and last day the table has anything. Only the date and the key column are read
(computer_name + load_date), so the scan equals bytes(load_date) + bytes(computer_name) of the table (columns are billed whole, a
date filter does not reduce the scan: there is none here, the whole history is grouped so impossible days show up too).

  plan   free dry runs of every count query -> runs/2026-10-25_D4/source_plan.csv (scan GB, cost, decision)
  run    run the queries in the order of source_plan.csv (checks first, then smallest first) while the standing approval holds
         (<= 200 GB per query, <= 1,000 GB for all of D4); a query over 200 GB waits for the user's answer
  merge  results -> runs/2026-10-25_D4/source_counts.csv (+ source_first_last.csv)

Usage: PYTHONPATH=src .venv/bin/python3 -I scripts/pull/d4_source_counts.py plan|run|merge [--only name]"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d4_env import B, D0, D1, K, SRC  # noqa: E402,F401

import pandas as pd  # noqa: E402

RUN = K.RUN
OUT = RUN / "source_counts_raw"
GB = 1e9
CORE = ["device_performance_daily_summary", "device_daily_detail", "device_performance_event_daily_summary", "application_crash_daily_log"]
HOST = "LOWER(SPLIT(LOWER(TRIM(computer_name)), '.')[OFFSET(0)])"
NONAME = "(computer_name IS NULL OR TRIM(computer_name) = '')"
DAY = "SUBSTR(CAST(load_date AS STRING), 1, 10)"
# the three checks the user named come first; then smallest scan first
CHECKS = ["cnt_rows_system_events_daily_log", "cnt_event_details_daily_log", "cnt_device_performance_category_daily_detail"]


def tables():
    cb = pd.read_csv(K.ROOT / "runs" / "2026-10-24_D3" / "column_bytes.csv", dtype=str, keep_default_na=False)
    return sorted(cb["table"].unique())


def sql_pcs_rows(t):
    return (f"SELECT {DAY} AS day, COUNT(*) AS src_rows, COUNT(DISTINCT IF({NONAME}, NULL, {HOST})) AS src_pcs, COUNTIF({NONAME}) AS rows_no_name "
            f"FROM `{SRC}.{t}` GROUP BY day ORDER BY day")


def sql_rows_only(t):
    return f"SELECT {DAY} AS day, COUNT(*) AS src_rows FROM `{SRC}.{t}` GROUP BY day ORDER BY day"


def sql_core_union():
    parts = " UNION ALL ".join(f"SELECT {DAY} AS day, {HOST} AS h FROM `{SRC}.{t}` WHERE NOT {NONAME}" for t in CORE)
    return f"WITH u AS ({parts}) SELECT day, COUNT(DISTINCT h) AS src_pcs_union FROM u GROUP BY day ORDER BY day"


def queries():
    q = {f"cnt_{t}": ("pcs_rows", t, sql_pcs_rows(t)) for t in tables()}
    q["cnt_rows_system_events_daily_log"] = ("rows_only", "system_events_daily_log", sql_rows_only("system_events_daily_log"))
    q["cnt_rows_installed_application_daily_detail"] = ("rows_only", "installed_application_daily_detail", sql_rows_only("installed_application_daily_detail"))
    q["cnt_core_union"] = ("core_union", "core (4 tables)", sql_core_union())
    return q


def plan():
    cl = B.client()
    rows = []
    for name, (kind, t, sql) in queries().items():
        nb = B.dry(cl, sql, [], name, "count")
        rows.append({"name": name, "kind": kind, "table": t, "dry_run_bytes": nb, "scan_gb": round(nb / GB, 3), "cost_usd": round(nb / 1e12 * K.USD_PER_TB, 3)})
    p = pd.DataFrame(rows)
    p["priority"] = p.name.map(lambda n: CHECKS.index(n) if n in CHECKS else 10)
    p = p.sort_values(["priority", "dry_run_bytes"]).reset_index(drop=True)
    # decision: inside the standing approval (<= 200 GB per query, <= 1,000 GB in all) or waits for the user's answer
    tot, dec = 0.0, []
    for r in p.itertuples():
        if r.dry_run_bytes > K.BUDGET_PER_QUERY_BYTES:
            dec.append("WAITS: over 200 GB, needs the user's answer")
        elif tot + r.dry_run_bytes > K.BUDGET_TOTAL_BYTES:
            dec.append("WAITS: would take D4 past 1,000 GB")
        else:
            tot += r.dry_run_bytes
            dec.append("run")
    p["decision"] = dec
    p.drop(columns="priority").to_csv(RUN / "source_plan.csv", index=False)
    print(p[["name", "scan_gb", "cost_usd", "decision"]].to_string(index=False))
    print(f"to run: {sum(1 for d in dec if d == 'run')} queries, {tot / GB:,.1f} GB, ${tot / 1e12 * K.USD_PER_TB:.2f}")


def run(only=None):
    cl = B.client()
    OUT.mkdir(parents=True, exist_ok=True)
    p = pd.read_csv(RUN / "source_plan.csv", keep_default_na=False)
    qs = queries()
    for r in p.itertuples():
        if only and r.name != only:
            continue
        if r.decision != "run" or (OUT / f"{r.name}.csv").exists():
            continue
        kind, t, sql = qs[r.name]
        nb = B.dry(cl, sql, [], r.name, "count")
        job = B.start(cl, sql, [], r.name, nb)
        B.finish(job, r.name, nb)
        df = pd.DataFrame([x for b in B.arrow_batches(job) for x in b])
        df.to_csv(OUT / f"{r.name}.csv", index=False)
        K.log(f"[count] {r.name}: {len(df)} days, billed {(job.total_bytes_billed or 0) / GB:,.1f} GB")


def merge():
    parts, firstlast = [], []
    for f in sorted(OUT.glob("cnt_*.csv")):
        name = f.stem
        df = pd.read_csv(f, dtype={"day": str})
        if name == "cnt_core_union":
            df = df.rename(columns={"src_pcs_union": "src_pcs"}).assign(table="core_readings (union of 4 core tables)", src_rows="")
        else:
            tab = name.replace("cnt_rows_", "").replace("cnt_", "")
            df["table"] = tab
            if name.startswith("cnt_rows_"):
                df["src_pcs"], df["rows_no_name"] = "", ""
        df["query"] = name
        parts.append(df)
    if not parts:
        print("no results yet")
        return
    a = pd.concat(parts, ignore_index=True)
    a["day_ok"] = a.day.str.fullmatch(r"\d{4}-\d{2}-\d{2}")
    cols = ["table", "query", "day", "day_ok", "src_pcs", "src_rows", "rows_no_name"]
    a[cols].sort_values(["table", "day"]).to_csv(RUN / "source_counts_all_days.csv", index=False)
    w = a[(a.day >= D0) & (a.day <= D1) & a.day_ok]
    w[cols].sort_values(["table", "day"]).to_csv(RUN / "source_counts.csv", index=False)
    for (t, q), g in a[a.day_ok].groupby(["table", "query"]):
        firstlast.append({"table": t, "query": q, "first_day": g.day.min(), "last_day": g.day.max(), "days_all": g.day.nunique(),
                          "days_in_window": int(((g.day >= D0) & (g.day <= D1)).sum()), "bad_day_values": int((~a[(a.table == t) & (a['query'] == q)].day_ok).sum())})
    pd.DataFrame(firstlast).to_csv(RUN / "source_first_last.csv", index=False)
    print(f"source_counts.csv {len(w)} rows; all days {len(a)} rows; {len(firstlast)} queries")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "run", "merge"])
    ap.add_argument("--only")
    a = ap.parse_args()
    {"plan": plan, "run": lambda: run(a.only), "merge": merge}[a.cmd]()
