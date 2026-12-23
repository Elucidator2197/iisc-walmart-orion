#!/usr/bin/env python3
"""Prompt D4 steps 2 and 5 - tickets (ServiceNow API only, no BigQuery cost).

  api      API count per created day (limit=1 calls, date_filter "Last 365 days") for 1 Feb .. 24 Oct, plus the current partial day
           (25 Oct, counted for the record, never pulled)            -> runs/2026-10-25_D4/tickets_api_counts.csv
  held     per day the tickets in the pulled files: raw (data/raw/snow), incoming (data/incoming/snow_*), D4 re-pulls (data/incoming/D4_tickets)
           and the union of the three (distinct ticket numbers, by sys_created_on day, as the API filter), plus the built store
           (data/tickets/*.parquet)                                  -> runs/2026-10-25_D4/tickets_held_counts.csv
  compare  API against the union of the files, per day, and the store against the files -> tickets_compare.csv
  repull   every day whose files differ from the API: whole day re-pulled (the Prompt 11b / 11d2 method: paged day, API total must equal
           the rows, gunzip sha256 check) into data/incoming/D4_tickets/, manifest data/incoming/PULL_MANIFEST_D4.csv. A day that still
           differs after the re-pull is pulled once more (file *_try2) and then listed as failed with the reason.
Files are only added; nothing is deleted or edited.

Usage: PYTHONPATH=src .venv/bin/python3 -I scripts/pull/d4_tickets.py api|held|compare|repull"""

import argparse
import csv
import glob
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d4_env import D0, D1, PULL_DATE, K  # noqa: E402

K.MANIFEST = K.INCOMING / "PULL_MANIFEST_D4.csv"          # tickets manifest (the BigQuery pulls write PULL_MANIFEST_D4_orion.csv), as D3 did
import snow_pull as S  # noqa: E402  (its STAGE is runs/2026-10-25_D4/staging_snow)

import duckdb  # noqa: E402
import pandas as pd  # noqa: E402

S.SN["DATE_FILTER"] = "Last 365 days"
RUN = K.RUN
ROOT = K.ROOT
WORKERS = 7


def days(a, b):
    a, b = date.fromisoformat(a), date.fromisoformat(b)
    return [a + timedelta(days=i) for i in range((b - a).days + 1)]


def api_one(d):
    try:
        res = S.request({"filter": S.day_filter(d), "date_filter": S.SN["DATE_FILTER"], "offset": "0", "limit": "1"})
        return str(d), int(res.get("next", [{}])[0].get("totalRowCount", 0)), ""
    except BaseException as e:      # noqa: BLE001
        return str(d), None, f"{type(e).__name__}: {e}"


def do_api(extra_name="tickets_api_counts.csv"):
    ds = days(D0, PULL_DATE)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        rows = list(ex.map(api_one, ds))
    df = pd.DataFrame(rows, columns=["day", "api_total", "error"])
    df["counted_at"] = K.now()
    df.to_csv(RUN / extra_name, index=False)
    print(f"api counts: {len(df)} days, {int(df.error.ne('').sum())} errors, {time.time() - t0:.0f}s -> {extra_name}")


def ticket_files():
    inc = [f for f in glob.glob(str(K.INCOMING / "snow_*" / "**" / "*.jsonl.gz"), recursive=True)] + glob.glob(str(K.INCOMING / "snow_*.jsonl.gz"))
    raw = glob.glob(str(ROOT / "data" / "raw" / "snow" / "incidents" / "**" / "*.jsonl.gz"), recursive=True)
    d4 = glob.glob(str(K.INCOMING / "D4_tickets" / "*.jsonl.gz"))
    return {"raw": sorted(raw), "incoming": sorted(set(inc)), "d4": sorted(d4)}


def con():
    c = duckdb.connect()
    tmp = RUN / "duckdb_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    c.execute("SET threads=8")
    c.execute("SET memory_limit='16GB'")
    c.execute(f"SET temp_directory='{tmp}'")
    c.execute("SET max_temp_directory_size='4GB'")
    return c


def do_held():
    c = con()
    fl = ticket_files()
    allf = [(loc, f) for loc, fs in fl.items() for f in fs]
    cols = "{number:'VARCHAR', sys_created_on:'VARCHAR'}"
    src = " UNION ALL ".join(
        f"SELECT '{loc}' AS loc, number, substr(sys_created_on, 1, 10) AS day FROM read_json({fs!r}, format='newline_delimited', columns={cols}, compression='gzip')"
        for loc, fs in fl.items() if fs)
    sql = f"""
    WITH r AS ({src}),
    per AS (SELECT loc, day, count(*) AS rows, count(DISTINCT number) AS tickets FROM r GROUP BY loc, day),
    u AS (SELECT 'files_union' AS loc, day, count(*) AS rows, count(DISTINCT number) AS tickets FROM r GROUP BY day)
    SELECT * FROM per UNION ALL SELECT * FROM u ORDER BY loc, day"""
    df = c.execute(sql).df()
    st = c.execute(f"""SELECT 'store' AS loc, substr(sys_created_on, 1, 10) AS day, count(*) AS rows, count(DISTINCT number) AS tickets
                       FROM read_parquet('{ROOT / "data" / "tickets" / "*.parquet"}', union_by_name=true) GROUP BY day ORDER BY day""").df()
    out = pd.concat([df, st], ignore_index=True)
    out.to_csv(RUN / "tickets_held_counts.csv", index=False)
    print(f"held counts: {len(allf)} files ({', '.join(f'{k} {len(v)}' for k, v in fl.items())}); {len(out)} rows")


def compare():
    api = pd.read_csv(RUN / "tickets_api_counts.csv", dtype={"day": str})
    h = pd.read_csv(RUN / "tickets_held_counts.csv", dtype={"day": str})
    w = h.pivot_table(index="day", columns="loc", values="tickets", aggfunc="sum").reset_index()
    for k in ("raw", "incoming", "d4", "files_union", "store"):
        if k not in w:
            w[k] = 0
    m = api.merge(w, on="day", how="outer").fillna({"raw": 0, "incoming": 0, "d4": 0, "files_union": 0, "store": 0})
    m = m[(m.day >= D0) & (m.day <= PULL_DATE)].sort_values("day")
    m["api_total"] = m["api_total"]
    m["files_minus_api"] = m.files_union - m.api_total
    m["store_minus_files"] = m.store - m.files_union
    m["status"] = "equal"
    m.loc[m.files_minus_api < 0, "status"] = "files_short"
    m.loc[m.files_minus_api > 0, "status"] = "files_over"
    m.loc[m.day == PULL_DATE, "status"] = "partial_day_left_out"
    m.loc[m.api_total.isna(), "status"] = "api_error"
    m["store_status"] = "equal"
    m.loc[m.store_minus_files < 0, "store_status"] = "store_short (class B)"
    m.loc[m.store_minus_files > 0, "store_status"] = "store_over"
    cols = ["day", "api_total", "raw", "incoming", "d4", "files_union", "store", "files_minus_api", "store_minus_files", "status", "store_status", "error"]
    m[cols].to_csv(RUN / "tickets_compare.csv", index=False)
    s = m.groupby("status").size().to_dict()
    sb = m.groupby("store_status").size().to_dict()
    print("files vs API:", s, "| store vs files:", sb)


def repull(only=None):
    cmp = pd.read_csv(RUN / "tickets_compare.csv", dtype={"day": str})
    todo = cmp[(cmp.status.isin(["files_short", "files_over"])) & (cmp.day <= D1)].day.tolist()
    if only:
        todo = [d for d in todo if d in only]
    K.log(f"[tickets] {len(todo)} days differ from the API: {todo[:12]}{' ...' if len(todo) > 12 else ''}")
    if not todo:
        return
    K.check_disk()
    fails = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for d, st, err in ex.map(S.safe_fetch, [date.fromisoformat(d) for d in todo]):
            if err:
                fails[str(d)] = err
    for d in todo:
        if d in fails:
            K.log(f"[tickets] {d}: fetch failed ({fails[d]}); re-run resumes")
            continue
        f = {"key": f"D4_{d}", "out": f"D4_tickets/snow_incidents_{d}.jsonl.gz", "days": [date.fromisoformat(d)],
             "notes": f"Prompt D4 step 5: day re-pulled whole because the files differed from the API count ({int(cmp.loc[cmp.day == d, 'files_union'].iloc[0])} files vs {int(cmp.loc[cmp.day == d, 'api_total'].iloc[0])} API)"}
        S.assemble(f)
    if fails:
        raise SystemExit(f"{len(fails)} days failed: {sorted(fails)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["api", "held", "compare", "repull"])
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    {"api": do_api, "held": do_held, "compare": compare, "repull": lambda: repull(a.only)}[a.cmd]()
