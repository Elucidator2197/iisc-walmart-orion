#!/usr/bin/env python3
"""Prompt D4 step 6 - Mac and log check.

  meta    free metadata only (list_datasets / list_tables / get_table, no query): every table and column of every dataset of
          wmt-ebs-ade-prod and wmt-ebs-ade-sandbox whose NAME or DESCRIPTION mentions mac, macos, darwin, unified log, syslog, crash or kernel
          -> runs/2026-10-25_D4/mac_search_hits.csv (hits) and mac_search_tables.csv (every table searched)
  week    rows by device type (windows_desktop, windows_laptop, mac, vm, other, unmatched; zeros included) for one recent week
          (12-18 Oct, ISO W42), for every Orion log / event table: dry run first, run only inside the standing approval
          -> runs/2026-10-25_D4/mac_week_by_type.csv
  local   the two log tables whose scan would need > 200 GB (event_details 149 GB + 7 GB join, system_events 403 GB + 7 GB):
          rows by device type from the D3 files (events_daily.ev_rows, system_events_daily.sys_rows) for the same week, joined to the device
          type of the raw device_daily_detail files (fleet_uniform, same week)   -> appended to mac_week_by_type.csv

Device type (one per PC and week, the lowest rank over the week's days): mac (operating_system 'macos...' or manufacturer 'apple' or
chassis_type 'Mac...'/'MacBook...'), vm (is_virtual 'Yes' or chassis_type 'Virtual'), windows_laptop (OS 'windows...' and chassis
notebook / laptop / convertible / detachable / tablet), windows_desktop (OS 'windows...' and chassis desktop / mini pc / all-in-one /
mini tower / space saving / lunch box / tower), other (everything else, incl. sensor errors), unmatched (log rows of PCs with no
device_daily_detail row in the week).

Usage: PYTHONPATH=src .venv/bin/python3 -I scripts/pull/d4_mac_check.py meta|week|local"""

import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d4_env import B, K, SRC  # noqa: E402

import pandas as pd  # noqa: E402

RUN = K.RUN
WK0, WK1 = "2026-10-12", "2026-10-18"
TYPES = ["windows_desktop", "windows_laptop", "mac", "vm", "other", "unmatched"]
KW = {"mac": r"(?<![a-z])mac(?![a-z])", "macos": r"macos|mac os|os x|osx", "darwin": r"darwin", "unified log": r"unified[ _]?log",
      "syslog": r"syslog", "crash": r"crash", "kernel": r"kernel"}
KWX = {k: re.compile(v, re.I) for k, v in KW.items()}
PROJECTS = ["wmt-ebs-ade-prod", "wmt-ebs-ade-sandbox"]
LOG_TABLES = ["application_crash_daily_log", "device_performance_event_daily_summary", "remediation_action_log",
              "event_details_daily_log", "system_events_daily_log"]
BIG = {"event_details_daily_log", "system_events_daily_log"}


def hits_in(text):
    return [k for k, rx in KWX.items() if text and rx.search(text)]


def flatten(fields, prefix=""):
    for f in fields:
        yield prefix + f.name, f
        if f.fields:
            yield from flatten(f.fields, prefix + f.name + ".")


def do_meta():
    cl = B.client()
    refs, errors = [], {}
    for p in PROJECTS:
        try:
            for d in cl.list_datasets(project=p):
                try:
                    for t in cl.list_tables(f"{p}.{d.dataset_id}"):
                        refs.append((p, d.dataset_id, t.table_id, t.table_type))
                except Exception as e:      # noqa: BLE001
                    errors[f"{p}.{d.dataset_id}"] = f"list_tables: {type(e).__name__}: {str(e)[:120]}"
        except Exception as e:      # noqa: BLE001
            errors[p] = f"list_datasets: {type(e).__name__}: {str(e)[:120]}"

    def one(r):
        p, d, t, ty = r
        try:
            tb = cl.get_table(f"{p}.{d}.{t}")
        except Exception as e:      # noqa: BLE001
            return r, None, f"{type(e).__name__}: {str(e)[:120]}"
        return r, tb, ""

    hits, tabs = [], []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for r, tb, err in ex.map(one, refs):
            p, d, t, ty = r
            if tb is None:
                tabs.append({"project": p, "dataset": d, "table": t, "table_type": ty, "columns": "", "columns_with_description": "",
                             "table_description": "", "error": err})
                continue
            cols = list(flatten(tb.schema))
            tabs.append({"project": p, "dataset": d, "table": t, "table_type": ty, "columns": len(cols),
                         "columns_with_description": sum(1 for _, f in cols if f.description), "table_description": "yes" if tb.description else "no",
                         "error": ""})
            for where, text in (("table_name", f"{d}.{t}"), ("table_description", tb.description or ""), ("table_labels", " ".join(f"{k}={v}" for k, v in (tb.labels or {}).items()))):
                for k in hits_in(text):
                    hits.append({"project": p, "dataset": d, "table": t, "table_type": ty, "column": "", "where": where, "keyword": k, "text": text[:160]})
            for path, f in cols:
                for where, text in (("column_name", path), ("column_description", f.description or "")):
                    for k in hits_in(text):
                        hits.append({"project": p, "dataset": d, "table": t, "table_type": ty, "column": path, "where": where, "keyword": k, "text": text[:160]})
    h = pd.DataFrame(hits, columns=["project", "dataset", "table", "table_type", "column", "where", "keyword", "text"])
    h.to_csv(RUN / "mac_search_hits.csv", index=False)
    pd.DataFrame(tabs).to_csv(RUN / "mac_search_tables.csv", index=False)
    pd.DataFrame([{"scope": k, "error": v} for k, v in errors.items()], columns=["scope", "error"]).to_csv(RUN / "mac_search_errors.csv", index=False)
    print(f"{len(refs)} tables in {len({(r[0], r[1]) for r in refs})} datasets; {len(h)} hits in {h[['dataset', 'table']].drop_duplicates().shape[0]} tables; {len(errors)} listing errors")
    if len(h):
        print(h.groupby(["dataset", "keyword"]).size().unstack(fill_value=0).to_string())


# ---------------------------------------------------------------------------------------------------------------- week by type
RANK = ("CASE WHEN LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(manufacturer, '')) = 'apple' "
        "OR REGEXP_CONTAINS(IFNULL(chassis_type, ''), r'^(Mac|MacBook)') THEN 1 "
        "WHEN LOWER(IFNULL(is_virtual, '')) = 'yes' OR LOWER(IFNULL(chassis_type, '')) = 'virtual' THEN 2 "
        "WHEN LOWER(IFNULL(operating_system, '')) LIKE 'windows%' AND REGEXP_CONTAINS(LOWER(IFNULL(chassis_type, '')), r'notebook|laptop|convertible|detachable|tablet') THEN 3 "
        "WHEN LOWER(IFNULL(operating_system, '')) LIKE 'windows%' AND REGEXP_CONTAINS(LOWER(IFNULL(chassis_type, '')), r'desktop|mini pc|all-in-one|mini tower|space saving|lunch box|tower') THEN 4 "
        "ELSE 9 END")
TYPE_OF = "CASE r WHEN 1 THEN 'mac' WHEN 2 THEN 'vm' WHEN 3 THEN 'windows_laptop' WHEN 4 THEN 'windows_desktop' WHEN 9 THEN 'other' ELSE 'unmatched' END"


def sql_week(t):
    return f"""
WITH dev AS (
  SELECT LOWER(TRIM(computer_name)) AS n, MIN({RANK}) AS r
  FROM `{SRC}.device_daily_detail`
  WHERE SUBSTR(CAST(load_date AS STRING), 1, 10) BETWEEN '{WK0}' AND '{WK1}' AND computer_name IS NOT NULL AND TRIM(computer_name) != ''
  GROUP BY n),
l AS (
  SELECT LOWER(TRIM(computer_name)) AS n FROM `{SRC}.{t}`
  WHERE SUBSTR(CAST(load_date AS STRING), 1, 10) BETWEEN '{WK0}' AND '{WK1}' AND computer_name IS NOT NULL AND TRIM(computer_name) != '')
SELECT {TYPE_OF} AS device_type, COUNT(*) AS log_rows, COUNT(DISTINCT l.n) AS log_pcs
FROM l LEFT JOIN dev USING (n) GROUP BY device_type"""


def sql_dev_pcs():
    return f"""
SELECT {TYPE_OF} AS device_type, COUNT(*) AS log_rows, COUNT(*) AS log_pcs FROM (
  SELECT LOWER(TRIM(computer_name)) AS n, MIN({RANK}) AS r FROM `{SRC}.device_daily_detail`
  WHERE SUBSTR(CAST(load_date AS STRING), 1, 10) BETWEEN '{WK0}' AND '{WK1}' AND computer_name IS NOT NULL AND TRIM(computer_name) != '' GROUP BY n)
GROUP BY device_type"""


def fill(df, table, how):
    d = {r.device_type: r for r in df.itertuples()}
    out = []
    for ty in TYPES:
        out.append({"table": table, "week": f"{WK0}..{WK1}", "device_type": ty, "log_rows": int(d[ty].log_rows) if ty in d else 0,
                    "log_pcs": int(d[ty].log_pcs) if ty in d else 0, "how": how})
    return out


def do_week():
    cl = B.client()
    res = []
    jobs = [("mac_week_device_daily_detail", "device_daily_detail (the fleet itself: PCs by type)", sql_dev_pcs())] + \
           [(f"mac_week_{t}", t, sql_week(t)) for t in LOG_TABLES if t not in BIG]
    plan = []
    for name, t, sql in jobs:
        nb = B.dry(cl, sql, [], name, "mac_week")
        plan.append((name, t, sql, nb))
    for t in sorted(BIG):
        sql = sql_week(t)
        nb = B.dry(cl, sql, [], f"mac_week_{t}", "mac_week")
        K.log(f"  mac_week_{t}: {nb / 1e9:,.1f} GB -> {'run' if nb <= K.BUDGET_PER_QUERY_BYTES else 'NOT run (over 200 GB): local derivation from the D3 files'}")
    for name, t, sql, nb in plan:
        job = B.start(cl, sql, [], name, nb)
        B.finish(job, name, nb)
        df = pd.DataFrame([x for b in B.arrow_batches(job) for x in b])
        res += fill(df, t, "BigQuery, join to device_daily_detail of the same week")
        K.log(f"[mac_week] {t}: {int(df.log_rows.sum()):,} rows, billed {(job.total_bytes_billed or 0) / 1e9:,.1f} GB")
    pd.DataFrame(res).to_csv(RUN / "mac_week_by_type.csv", index=False)


def do_local():
    import duckdb
    root = K.ROOT
    c = duckdb.connect()
    c.execute("SET threads=8")
    c.execute("SET memory_limit='12GB'")
    dev = f"""SELECT lower(split_part(lower(trim(computer_name)), '.', 1)) AS h,
                     min(CASE WHEN lower(coalesce(operating_system, '')) LIKE 'macos%' OR lower(coalesce(manufacturer, '')) = 'apple'
                                   OR regexp_matches(coalesce(chassis_type, ''), '^(Mac|MacBook)') THEN 1
                              WHEN lower(coalesce(is_virtual, '')) = 'yes' OR lower(coalesce(chassis_type, '')) = 'virtual' THEN 2
                              WHEN lower(coalesce(operating_system, '')) LIKE 'windows%' AND regexp_matches(lower(coalesce(chassis_type, '')), 'notebook|laptop|convertible|detachable|tablet') THEN 3
                              WHEN lower(coalesce(operating_system, '')) LIKE 'windows%' AND regexp_matches(lower(coalesce(chassis_type, '')), 'desktop|mini pc|all-in-one|mini tower|space saving|lunch box|tower') THEN 4
                              ELSE 9 END) AS r
              FROM read_json({str(root / 'data/raw/orion/device_daily_detail/2026-W42/fleet_uniform.jsonl.gz')!r}, format='newline_delimited', compression='gzip',
                   columns={{computer_name:'VARCHAR', load_date:'VARCHAR', operating_system:'VARCHAR', manufacturer:'VARCHAR', chassis_type:'VARCHAR', is_virtual:'VARCHAR'}})
              WHERE substr(load_date, 1, 10) BETWEEN '{WK0}' AND '{WK1}' AND computer_name IS NOT NULL AND trim(computer_name) != ''
              GROUP BY h"""
    c.execute(f"CREATE TABLE dev AS {dev}")
    res = []
    for t, stem, col, pull in (("event_details_daily_log", "events_daily", "ev_rows", "d3_events"), ("system_events_daily_log", "system_events_daily", "sys_rows", "d3_system_events")):
        fs = sorted((root / "data/incoming" / pull).glob(f"orion_week_2026-W4[12]/{stem}.jsonl.gz")) or sorted((root / "data/incoming" / pull).glob(f"**/{stem}.jsonl.gz"))
        fs = [str(f) for f in fs if re.search(r"2026-W4[12]", str(f))]
        sql = f"""SELECT CASE d.r WHEN 1 THEN 'mac' WHEN 2 THEN 'vm' WHEN 3 THEN 'windows_laptop' WHEN 4 THEN 'windows_desktop' WHEN 9 THEN 'other' ELSE 'unmatched' END AS device_type,
                         sum(x.{col}) AS log_rows, count(DISTINCT x.host) AS log_pcs
                  FROM (SELECT lower(split_part(lower(trim(coalesce(computer_name, host))), '.', 1)) AS host, {col}, day
                        FROM read_json({fs!r}, format='newline_delimited', compression='gzip', columns={{computer_name:'VARCHAR', host:'VARCHAR', day:'VARCHAR', {col}:'BIGINT'}})
                        WHERE day BETWEEN '{WK0}' AND '{WK1}') x LEFT JOIN dev d ON d.h = x.host GROUP BY 1"""
        df = c.execute(sql).df()
        res += fill(df, t, f"D3 files ({pull}/{stem}: {col}) joined to the device type of raw device_daily_detail fleet_uniform, same week; the BigQuery scan would be over 200 GB")
        K.log(f"[mac_week local] {t}: {len(fs)} files, {int(df.log_rows.sum()):,} rows")
    p = RUN / "mac_week_by_type.csv"
    old = pd.read_csv(p) if p.exists() else pd.DataFrame()
    pd.concat([old[~old["table"].isin([r["table"] for r in res])], pd.DataFrame(res)], ignore_index=True).to_csv(p, index=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["meta", "week", "local"])
    a = ap.parse_args()
    {"meta": do_meta, "week": do_week, "local": do_local}[a.cmd]()
