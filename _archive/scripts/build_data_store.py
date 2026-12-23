#!/usr/bin/env python3
"""Build the data layers of the store from data/raw/ (raw files are only read):

  data/daily/telemetry/<week>.parquet          one row per PC per day, the 15 readings (ingest's own parsing code)
  data/daily/extra/<table>/<week>.parquet      every extra Orion table, every column (see docs/DATA_CATALOG.md)
  data/tickets/<week>.parquet                  every SNOW column, de-duplicated, linked to PCs, labelled (current rule)
  data/daily/pcs.parquet                       one row per PC: pc_key (salted hash of the full computer name), host,
                                               pool, ambiguity flag, serials, latest profile
  data/_build/*.json                           counts, duplicates removed, supersession of the September pulls, checks

Pull precedence: the October pulls (option_a, option_a_topup, fresh_controls) win; a September row (sep_incident_pull,
sep_controls) is kept only when no October row has the same values on the shared columns ("unique"); otherwise it is
"superseded" and only its September-only columns (e.g. last_logged_in_user) are joined onto the October row.
Weeks are ISO weeks of the row's own day (load_date; events: their event time; tickets: opened_at).

  python3 scripts/build_data_store.py [--only telemetry,extra,tickets]
"""

import argparse
import gzip
import json
import os
import re
import shutil
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import ingest as I  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402

BUILD = C.DATA / "_build"
CORE = ["device_performance_daily_summary", "device_daily_detail", "device_performance_event_daily_summary",
        "application_crash_daily_log"]
GENERIC = ["device_daily_detail", "device_performance_category_daily_detail", "hygiene_checks_daily_summary",
           "battery_daily_detail", "device_driver_errors_daily_detail", "application_performance_daily_summary",
           "top_process_metric_daily_detail", "wireless_network_daily_detail", "network_adapter_daily_detail",
           "dhcp_interface_daily_detail"]
CHECK_ONLY = ["device_performance_daily_summary", "device_performance_event_daily_summary", "application_crash_daily_log"]
VERSIONS = {"device_drivers_daily_detail": ("driver_name", "driver_version"),
            "installed_application_daily_detail": ("application_name", "application_version")}
EVENTS = {"system_events_daily_log": ["time_created", "log_name", "source", "level", "event_id", "message"],
          "event_details_daily_log": ["event_category", "start_time_utc", "end_time_utc", "event_evidence"]}
EVENT_TIME = {"system_events_daily_log": "time_created", "event_details_daily_log": "start_time_utc"}
# Day of an event (SQL). event_details times are month-first ("MM/DD/YYYY HH:MM:SS"); the few without a start time
# ("Ongoing" / empty) use the first day the event was reported.
EVENT_DAY = {"system_events_daily_log": "substr(time_created, 1, 10)",
             "event_details_daily_log": "coalesce(strftime(try_strptime(start_time_utc, '%m/%d/%Y %H:%M:%S'), "
                                        "'%Y-%m-%d'), first_load_date)"}
IMPOSSIBLE_BEFORE = "2025-09-01"     # Prompt 11g: no Orion table starts before 8 Sep 2025 (Prompt D catalogue)
NOISE = {"computer_id", "dataproc_processed_ts", "tanium_collected_ts"}   # pull bookkeeping, not row identity


def log(*a):
    print(*a, flush=True)


def write_week(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), path, compression="zstd")


# ------------------------------------------------------------------------------------------------- daily telemetry
def _build_rows(present, daily, counts):
    """Exactly ingest.ingest_telemetry's row builder."""
    rows = []
    for host, day in present:
        vals = daily.get((host, day), {})
        row = {"host": host, "date": day}
        row.update({m: vals.get(m, np.nan) for m in list(I.PERF_FIELDS) + list(I.DETAIL_FIELDS)})
        evt = counts.get((host, day), {})
        row["event_total"] = sum(v for (kind, _), v in evt.items() if kind == "evt")
        for cat, metric in I.EVENT_CATS.items():
            row[metric] = evt.get(("evt", cat), 0.0)
        row["crash_count"] = sum(v for (kind, _), v in evt.items() if kind == "crash")
        rows.append(row)
    return pd.DataFrame(rows)


def telemetry():
    t0 = time.time()
    jobs = [(pull, p, t) for pull in ST.PULLS for t in CORE for p in ST.orion_files(t, pull)]
    jobs.sort(key=lambda j: -os.path.getsize(j[1]))
    acc = {g: {"daily": {}, "counts": defaultdict(dict), "present": set()} for g in ("oct", "sep")}
    pulls_of = defaultdict(set)
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        for (pull, path, _), (table, d, c, a, pres) in zip(jobs, ex.map(I._read_table, [(str(p), t) for _, p, t in jobs])):
            g = acc["oct" if pull in ST.OCT_PULLS else "sep"]
            for key, vals in d.items():
                g["daily"].setdefault(key, {}).update(vals)
            for key, vals in c.items():
                slot = g["counts"][key]
                for k, v in vals.items():
                    slot[k] = max(slot.get(k, 0.0), v)
            g["present"] |= pres
            for key in pres:
                pulls_of[key].add(pull)
    oct_keys, sep_keys = acc["oct"]["present"], acc["sep"]["present"]
    only_sep = sep_keys - oct_keys
    both = oct_keys & sep_keys
    o = _build_rows(oct_keys, acc["oct"]["daily"], acc["oct"]["counts"])
    s = _build_rows(only_sep, acc["sep"]["daily"], acc["sep"]["counts"])
    # September rows that duplicate an October PC-day: do their readings agree?
    so = _build_rows(both, acc["sep"]["daily"], acc["sep"]["counts"]).set_index(["host", "date"]).sort_index()
    oo = o.set_index(["host", "date"]).loc[so.index].sort_index()
    differ = int((~np.isclose(so[C.METRICS].to_numpy(float), oo[C.METRICS].to_numpy(float), equal_nan=True)).any(axis=1).sum())
    tel = pd.concat([o, s], ignore_index=True)
    tel["pulls"] = ["+".join(sorted(pulls_of[(h, d)])) for h, d in zip(tel["host"], tel["date"])]
    tel["date"] = pd.to_datetime(tel["date"], errors="coerce")
    tel = tel.dropna(subset=["date"]).sort_values(["host", "date"]).reset_index(drop=True)
    for m in C.METRICS:
        tel[m] = tel[m].astype("float32")
    iso = tel["date"].dt.isocalendar()
    tel["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    out = C.DAILY / "telemetry"
    shutil.rmtree(out, ignore_errors=True)
    for wk, part in tel.groupby("week"):
        write_week(part.drop(columns="week").reset_index(drop=True), out / f"{wk}.parquet")
    stats = {"rows": len(tel), "pcs": int(tel["host"].nunique()), "pc_days_october": len(oct_keys),
             "pc_days_only_in_september": len(only_sep), "pc_days_in_both": len(both),
             "pc_days_in_both_with_different_readings": differ, "seconds": round(time.time() - t0)}
    log("[telemetry]", stats)
    return stats


# ------------------------------------------------------------------------------------------------------ daily extra
def _keys(files):
    keys = []
    for f in files:
        with ST.open_text(f) as fh:
            for line in fh:
                if line.strip():
                    for k in json.loads(line):
                        if k not in keys:
                            keys.append(k)
                    break
    return keys


def _read(con, name, files, cols):
    """All columns as text + pull (from the file name) + host_ = the short hostname (the store's PC key)."""
    spec = "{" + ", ".join(f"'{c}': 'VARCHAR'" for c in cols) + "}"
    flist = "[" + ", ".join(f"'{f}'" for f in files) + "]"
    host = "lower(split_part(computer_name, '.', 1))" if "computer_name" in cols else "lower(host)"
    con.execute(f"CREATE OR REPLACE TEMP TABLE {name} AS SELECT *, regexp_extract(filename, '/([a-z_]+)\\.jsonl', 1) AS pull, "
                f"{host} AS host_ FROM read_json({flist}, format='newline_delimited', columns={spec}, filename=true)")
    return con.execute(f"SELECT count(*) FROM {name}").fetchone()[0]


def _key(cols):
    return "md5(concat_ws(chr(31), " + ", ".join(f"coalesce(\"{c}\", chr(0))" for c in cols) + "))"




def _week(expr):
    return (f"CASE WHEN TRY_CAST({expr} AS DATE) IS NULL THEN 'unknown' ELSE "
            f"isoyear(TRY_CAST({expr} AS DATE)) || '-W' || lpad(CAST(week(TRY_CAST({expr} AS DATE)) AS VARCHAR), 2, '0') END")


def _supersession(con, table, sep_files, key_sql_sep, oct_keys_table):
    rows = con.execute(f"""SELECT filename, count(*) AS n, count(*) FILTER (WHERE k IN (SELECT k FROM {oct_keys_table})) AS m
                           FROM (SELECT filename, {key_sql_sep} AS k FROM s) GROUP BY filename""").fetchall()
    return {str(Path(f).relative_to(ROOT)): {"rows": n, "matched": m, "unique": n - m,
                                              "verdict": "superseded" if n == m else "unique"} for f, n, m in rows}


def _export(con, sql, table):
    out = C.DAILY / "extra" / table
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    con.execute(f"CREATE OR REPLACE TEMP TABLE final AS {sql}")
    weeks = [w for (w,) in con.execute("SELECT DISTINCT week FROM final ORDER BY 1").fetchall()]
    for w in weeks:
        con.execute(f"COPY (SELECT * EXCLUDE (week) FROM final WHERE week = '{w}' ORDER BY ALL) "
                    f"TO '{out / (w + '.parquet')}' (FORMAT parquet, COMPRESSION zstd)")
    n = con.execute("SELECT count(*) FROM final").fetchone()[0]
    return n, weeks


def _generic_sql(con, table, ocols, sep_only, n_o, n_s, has_sep):
    """Generic / event tables: October rows de-duplicated, September rows joined (superseded) or kept (unique).
    Reads the temp tables o and s; returns (final SQL, stats)."""
    st = {}
    if table in EVENTS:
        group_cols = ["host_"] + EVENTS[table]
    else:
        group_cols = ["host_"] + [c for c in ocols if c not in NOISE]
    ko = _key(group_cols)
    extra_aggs = (", min(substr(load_date, 1, 10)) AS first_load_date, max(substr(load_date, 1, 10)) AS last_load_date"
                  if table in EVENTS else "")
    keep = [c for c in ocols if c not in group_cols and not (table in EVENTS and c in ("computer_name", "load_date"))]
    con.execute(f"""CREATE OR REPLACE TEMP TABLE od AS SELECT {', '.join(f'"{c}"' for c in group_cols)},
            {''.join(f'any_value("{c}") AS "{c}", ' for c in keep)} {ko} AS k, string_agg(DISTINCT pull, '+') AS pulls,
            count(*) AS n_raw {extra_aggs} FROM o GROUP BY ALL""")
    n_od = con.execute("SELECT count(*) FROM od").fetchone()[0]
    st["october_duplicates_removed"] = n_o - n_od
    if has_sep:
        st["supersession"] = _supersession(con, table, None, _key(group_cols), "od")
        add = [c for c in sep_only if c not in NOISE and not (table in EVENTS and c in ("computer_name", "load_date"))]
        con.execute(f"""CREATE OR REPLACE TEMP TABLE sd AS SELECT {_key(group_cols)} AS k,
                {''.join(f'any_value("{c}") AS "{c}", ' for c in group_cols)}
                {''.join(f'any_value("{c}") AS "{c}", CASE WHEN min("{c}") IS DISTINCT FROM max("{c}") THEN 2 ELSE 1 END AS "__nd_{c}", ' for c in add + keep)}
                string_agg(DISTINCT pull, '+') AS spulls, count(*) AS n_raw {extra_aggs}
                FROM s GROUP BY k""")
        st["september_duplicates_removed"] = n_s - con.execute("SELECT count(*) FROM sd").fetchone()[0]
        nd = con.execute("SELECT " + (", ".join(f'count(*) FILTER (WHERE "__nd_{c}" > 1)' for c in add) or "0")
                         + " FROM sd").fetchone()
        st["september_only_values_conflicting_between_september_files"] = dict(zip(add, nd)) if add else {}
        sql = f"""SELECT od.* EXCLUDE (k, pulls), {''.join(f'sd."{c}", ' for c in add)}
                     CASE WHEN sd.k IS NULL THEN od.pulls ELSE od.pulls || '+' || sd.spulls END AS pulls
                  FROM od LEFT JOIN sd USING (k)
                  UNION ALL BY NAME
                  SELECT sd.* EXCLUDE (k, spulls{''.join(f', "__nd_{c}"' for c in add + keep)}), sd.spulls AS pulls
                  FROM sd ANTI JOIN od USING (k)"""
    else:
        sql = "SELECT * EXCLUDE (k) FROM od"
    day = EVENT_DAY[table] if table in EVENTS else "substr(load_date, 1, 10)"
    sql = f"SELECT host_ AS host, {day} AS day, * EXCLUDE (host_), {_week(day)} AS week FROM ({sql})"
    if table in EVENTS:
        # Prompt 11g: an event's own time can be impossible (device clock 1970 / 2027-2047, or a sensor error such as
        # 'TSE-Error' or '[no result'); such rows got impossible days. They are left out (counted in the build stats).
        sql = (f"SELECT * FROM ({sql}) WHERE TRY_CAST(day AS DATE) BETWEEN DATE '{IMPOSSIBLE_BEFORE}' AND current_date")
    return sql, st


def _add_stats(total, part):
    """Sum per-partition stats (event tables are built in host partitions)."""
    for k, v in part.items():
        if k == "supersession":
            sup = total.setdefault(k, {})
            for f, x in v.items():
                y = sup.setdefault(f, {"rows": 0, "matched": 0, "unique": 0})
                for kk in ("rows", "matched", "unique"):
                    y[kk] += x[kk]
                y["verdict"] = "superseded" if y["unique"] == 0 else "unique"
        elif isinstance(v, dict):
            d = total.setdefault(k, {})
            for kk, vv in v.items():
                d[kk] = d.get(kk, 0) + vv
        else:
            total[k] = total.get(k, 0) + v


def extra_events(table, parts=16):
    """Event tables in host partitions: stage the raw rows once as Parquet split by hash(host) % parts, de-duplicate
    each partition (every row of one event is in one partition), then assemble one Parquet file per week."""
    import duckdb
    t0 = time.time()
    tmp = Path(os.environ.get("ORION_DUCKDB_TMP", "/tmp")) / "orion_duckdb"
    stage = tmp / f"stage_{table}"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    con = duckdb.connect(config={"memory_limit": "16GB", "temp_directory": str(tmp), "threads": 8,
                                 "preserve_insertion_order": False})
    oct_files = [f for p in ST.OCT_PULLS for f in ST.orion_files(table, p)]
    sep_files = [f for p in ST.SEP_PULLS for f in ST.orion_files(table, p)]
    ocols, scols = _keys(oct_files), _keys(sep_files)
    st = {"table": table, "october_columns": len(ocols), "september_only_columns": [c for c in scols if c not in ocols],
          "partitions": parts}
    for name, files, cols in (("o", oct_files, ocols), ("s", sep_files, scols)):
        if not files:
            continue
        spec = "{" + ", ".join(f"'{c}': 'VARCHAR'" for c in cols) + "}"
        flist = "[" + ", ".join(f"'{f}'" for f in files) + "]"
        hx = ("lower(split_part(computer_name, '.', 1))" if "computer_name" in cols else "lower(host)")   # as _read
        con.execute(f"""COPY (SELECT *, regexp_extract(filename, '/([a-z_]+)\\.jsonl', 1) AS pull,
                        {hx} AS host_,
                        hash({hx}) % {parts} AS part
                        FROM read_json({flist}, format='newline_delimited', columns={spec}, filename=true))
                        TO '{stage / name}' (FORMAT parquet, PARTITION_BY (part), COMPRESSION zstd)""")
    final = stage / "final"
    final.mkdir()
    for p in range(parts):
        n_o = n_s = 0
        for name in ("o", "s"):
            src = stage / name / f"part={p}"
            if src.exists():
                con.execute(f"CREATE OR REPLACE TEMP TABLE {name} AS SELECT * EXCLUDE (part) FROM read_parquet('{src}/*.parquet')")
                n = con.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
                if name == "o":
                    n_o = n
                else:
                    n_s = n
            elif name == "s":
                con.execute("DROP TABLE IF EXISTS s")
        has_s = bool(sep_files) and (stage / "s" / f"part={p}").exists()
        if table in VERSIONS:
            sql, part = _versions_sql(con, table, ocols, scols, n_o, has_s)
        else:
            sql, part = _generic_sql(con, table, ocols, st["september_only_columns"], n_o, n_s, has_s)
        part.update({"october_rows": n_o, "september_rows": n_s})
        part.pop("september_only_values_conflicting_between_september_files", None)
        _add_stats(st, part)
        con.execute(f"COPY ({sql}) TO '{final / f'{p}.parquet'}' (FORMAT parquet, COMPRESSION zstd)")
    out = C.DAILY / "extra" / table
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    weeks = [w for (w,) in con.execute(f"SELECT DISTINCT week FROM read_parquet('{final}/*.parquet') ORDER BY 1").fetchall()]
    for w in weeks:
        order = "host" if table in VERSIONS else "host, day"
        con.execute(f"COPY (SELECT * EXCLUDE (week) FROM read_parquet('{final}/*.parquet') WHERE week = '{w}' "
                    f"ORDER BY {order}) TO '{out / (w + '.parquet')}' (FORMAT parquet, COMPRESSION zstd)")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{final}/*.parquet')").fetchone()[0]
    con.close()
    shutil.rmtree(stage, ignore_errors=True)
    st.update({"rows_written": n, "weeks": weeks, "seconds": round(time.time() - t0)})
    log(f"[extra] {table}: {n:,} rows in {len(weeks)} weeks ({st['seconds']}s, {parts} host partitions); "
        f"october duplicates removed {st.get('october_duplicates_removed')}; september files: "
        + ", ".join(f"{v['verdict']}" for v in st.get("supersession", {}).values()))
    return st


def _versions_sql(con, table, ocols, scols, n_o, has_sep):
    """Versioned tables (drivers, installed apps): October rows per (host, name, version, week) with first / last day
    seen, merged over pulls; September rows joined or kept. Reads the temp tables o and s; returns (SQL, stats)."""
    st = {}
    sep_files = has_sep
    name, ver = VERSIONS[table]
    # October rows are already per (host, name, version, week) with first / last day seen.
    ident = ["host_"] + [c for c in ocols if c not in ("host", "first_seen", "last_seen", "days_seen")]
    con.execute(f"CREATE OR REPLACE TEMP TABLE od AS SELECT {', '.join(ident)}, min(first_seen) AS first_seen, "
                f"max(last_seen) AS last_seen, max(TRY_CAST(days_seen AS INTEGER)) AS days_seen, "
                f"string_agg(DISTINCT pull, '+') AS pulls, count(*) AS n_raw FROM o GROUP BY ALL")
    st["october_duplicates_removed"] = n_o - con.execute("SELECT count(*) FROM od").fetchone()[0]
    if has_sep:
        con.execute(f"""CREATE OR REPLACE TEMP TABLE sx AS SELECT *, host_ AS h, substr(load_date, 1, 10) AS d,
                        {_week('substr(load_date, 1, 10)')} AS w FROM s""")
        cov = con.execute(f"""SELECT filename, count(*), count(*) FILTER (WHERE EXISTS (SELECT 1 FROM od
                WHERE od.host_ = sx.h AND od.{name} IS NOT DISTINCT FROM sx.{name}
                AND od.{ver} IS NOT DISTINCT FROM sx.{ver} AND od.week = sx.w
                AND sx.d BETWEEN od.first_seen AND od.last_seen)) FROM sx GROUP BY filename""").fetchall()
        st["supersession"] = {str(Path(f).relative_to(ROOT)): {"rows": n, "matched": m, "unique": n - m,
                              "verdict": "superseded" if n == m else "unique"} for f, n, m in cov}
        skip = {"computer_name", "load_date", name, ver} | NOISE
        attrs = [c for c in scols if c not in skip]                      # every other September column
        sep_attrs = [c for c in attrs if c not in ocols]                 # September-only (joined onto October rows)
        con.execute(f"""CREATE OR REPLACE TEMP TABLE sg AS SELECT h AS host_, {name}, {ver}, w AS week,
                {''.join(f'any_value({c}) AS {c}, ' for c in attrs)} min(d) AS first_seen, max(d) AS last_seen,
                CAST(count(DISTINCT d) AS INTEGER) AS days_seen, count(*) AS n_raw FROM sx GROUP BY h, {name}, {ver}, w""")
        on = (f"od.host_ = sg.host_ AND od.{name} IS NOT DISTINCT FROM sg.{name} "
              f"AND od.{ver} IS NOT DISTINCT FROM sg.{ver} AND od.week = sg.week")
        sql = f"""SELECT od.*, {''.join(f'sg.{c}, ' for c in sep_attrs)}
                    CASE WHEN sg.host_ IS NULL THEN od.pulls ELSE od.pulls || '+sep_incident_pull' END AS pulls_
                  FROM od LEFT JOIN sg ON {on}
                  UNION ALL BY NAME
                  SELECT sg.*, 'sep_incident_pull' AS pulls_ FROM sg ANTI JOIN od ON {on}"""
        sql = f"SELECT * EXCLUDE (host_, pulls, pulls_), host_ AS host, pulls_ AS pulls FROM ({sql})"
    else:
        sql = "SELECT * EXCLUDE (host_, pulls), host_ AS host, pulls FROM od"
    return sql, st


def extra_table(table, write=True):
    import duckdb
    t0 = time.time()
    tmp = Path(os.environ.get("ORION_DUCKDB_TMP", "/tmp")) / "orion_duckdb"
    tmp.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(config={"memory_limit": "28GB", "temp_directory": str(tmp), "threads": 10,
                                 "preserve_insertion_order": False})
    oct_files = [f for p in ST.OCT_PULLS for f in ST.orion_files(table, p)]
    sep_files = [f for p in ST.SEP_PULLS for f in ST.orion_files(table, p)]
    ocols, scols = _keys(oct_files), _keys(sep_files)
    n_o = _read(con, "o", oct_files, ocols)
    n_s = _read(con, "s", sep_files, scols) if sep_files else 0
    st = {"table": table, "october_rows": n_o, "september_rows": n_s, "october_columns": len(ocols),
          "september_only_columns": [c for c in scols if c not in ocols]}
    sep_only = st["september_only_columns"]
    if table in VERSIONS:
        sql, part = _versions_sql(con, table, ocols, scols, n_o, bool(sep_files))
        st.update(part)
    else:
        sql, part = _generic_sql(con, table, ocols, sep_only, n_o, n_s, bool(sep_files))
        st.update(part)
    if not write:
        con.close()
        st["seconds"] = round(time.time() - t0)
        return st
    n, weeks = _export(con, sql, table)
    st.update({"rows_written": n, "weeks": weeks, "seconds": round(time.time() - t0)})
    con.close()
    log(f"[extra] {table}: {n:,} rows in {len(weeks)} weeks ({st['seconds']}s); october duplicates removed "
        f"{st.get('october_duplicates_removed')}; september files: "
        + ", ".join(f"{v['verdict']}" for v in st.get("supersession", {}).values()))
    return st


def extra(tables=None):
    """Builds each table and saves its stats to data/_build/extra.json right away (a later failure loses nothing)."""
    path = BUILD / "extra.json"
    out = json.load(open(path)) if path.exists() else {}
    todo = tables or (GENERIC + list(VERSIONS) + list(EVENTS) + CHECK_ONLY)
    for t in todo:
        if t in CHECK_ONLY and not tables:
            out[t] = extra_table(t, write=False)  # supersession of the September core files only (layer: telemetry)
        else:
            # big tables are merged in host partitions (staged once as compressed Parquet), so the merge never
            # spills tens of GB to the temp folder (22 Oct: the October extension + backfill doubled them)
            out[t] = extra_events(t, parts=PARTS.get(t, 16)) if t in EVENTS or t in PARTS else extra_table(t)
        json.dump(out, open(path, "w"), indent=1, default=str)
    return out


PARTS = {"installed_application_daily_detail": 32, "application_performance_daily_summary": 32, "device_daily_detail": 16, "system_events_daily_log": 48,
         "event_details_daily_log": 48, "device_performance_category_daily_detail": 16}


# ---------------------------------------------------------------------------------------------------------- tickets
REFRESH_FROM = "2026-09-28"     # first day of the locked test: refreshed copies replace tickets opened on or after it


def tickets():
    from orion_ew.labels import labels as L
    t0 = time.time()
    files = ST.snow_files()
    kept, src_week, per_file, rank_of = {}, {}, {}, {}
    refresh_skipped = 0
    for f in files:
        wk = ST.week_of(f)
        kind = Path(f).name.split(".")[0]
        # which copy of a ticket wins: a refreshed week's fresh copy (tickets opened 28 Sep or later only, so training
        # weeks keep their copies) > the weekly pulls (last copy wins, as in ingest) > gap-day pulls (only tickets no
        # other file has: the missing days)
        rank = 2 if kind.startswith("snow_refresh_") else 0 if kind.startswith("snow_gap_days") else 1
        n = dup_in_file = replaced = 0
        seen_here = set()
        with ST.open_text(f) as fh:
            for line in fh:
                if not line.strip():
                    continue
                d = json.loads(line)
                num = d.get("number")
                n += 1
                if rank == 2 and str(d.get("opened_at") or "")[:10] < REFRESH_FROM:
                    refresh_skipped += 1
                    continue
                if num in seen_here:
                    dup_in_file += 1
                elif num in kept:
                    replaced += 1
                seen_here.add(num)
                if rank >= rank_of.get(num, -1):
                    kept[num] = d
                    src_week[num] = wk
                    rank_of[num] = rank
        per_file[str(Path(f).relative_to(ROOT))] = {"rows": n, "duplicate_rows_in_file": dup_in_file,
                                                     "already_in_an_earlier_week_file": replaced}
    cols = []
    for d in kept.values():
        for k in d:
            if k not in cols:
                cols.append(k)
    df = pd.DataFrame.from_records(list(kept.values()), columns=cols)
    for c in cols:
        df[c] = df[c].astype("string")
    df["source_week"] = pd.Series([src_week[n] for n in df["number"]], dtype="string")
    # parsed + linked + labelled exactly as ingest + labels do (same truncation of description / close_notes)
    inc = pd.DataFrame([{**{k: d.get(k) for k in I.INCIDENT_FIELDS}, "host": I.short_host(d.get("cmdb_ci"))}
                        for d in kept.values()])
    for k in ("description", "close_notes"):
        inc[k] = inc[k].map(lambda v: str(v or "")[:1500])
    for col in ("opened_at", "resolved_at", "closed_at"):
        inc[col] = pd.to_datetime(inc[col], errors="coerce")
    for col in inc.columns:
        if inc[col].dtype == object:
            inc[col] = inc[col].astype("string")
    inc = I.link_serials(inc, pd.read_parquet(C.DEVICES))
    inc = L.label_incidents(inc)
    df["opened_at_ts"] = inc["opened_at"].to_numpy()
    df["linked_host"] = inc["host"].astype("string").to_numpy()
    df["ci_host"] = inc["ci_host"].astype("string").to_numpy()
    df["link_match"] = inc["match"].astype("string").to_numpy()
    df["linked"] = df["link_match"].isin(["hostname", "serial"]).to_numpy()
    df["issue_type"] = inc["issue_type"].astype("string").to_numpy()
    df["resolution"] = inc["resolution"].astype("string").to_numpy()
    df["is_device_health"] = inc["is_hardware"].astype(bool).to_numpy()
    iso = df["opened_at_ts"].dt.isocalendar()
    df["week"] = (iso["year"].astype("string") + "-W" + iso["week"].astype("string").str.zfill(2)).fillna("unknown")
    out = C.TICKETS_STORE
    shutil.rmtree(out, ignore_errors=True)
    for wk, part in df.groupby("week"):
        write_week(part.drop(columns="week").sort_values("opened_at_ts").reset_index(drop=True), out / f"{wk}.parquet")
    stats = {"unique_tickets": len(df), "columns": len(cols), "files": per_file,
             "refresh_rows_skipped_opened_before_28_sep": refresh_skipped,
             "copies_kept_by_source": pd.Series(list(rank_of.values())).map({0: "gap days", 1: "weekly pull",
                                                                             2: "refreshed week"}).value_counts().to_dict(),
             "duplicate_rows_removed": sum(v["rows"] for v in per_file.values()) - len(df),
             "seconds": round(time.time() - t0)}
    log("[tickets]", {k: v for k, v in stats.items() if k != "files"})
    return stats


# ------------------------------------------------------------------------------------------------ PC keys (v5)
def pc_keys():
    """PC registry data/daily/pcs.parquet and a pc_key column in every daily / ticket layer file.

    pc_key = salted hash of the full computer name, lower-cased and trimmed (common.anonymise.key(name, "pc")), so it
    survives the final cleanup of names. Letter-case variants of one name are one PC (they share a serial in all but a
    few cases); a name whose case variants report disjoint serial numbers is flagged `ambiguous` (could be two
    machines) and v5 neither links tickets to it nor uses it. Tickets get the v5 link: an exact full-name match, else a
    short name or a serial number that matches exactly one non-ambiguous machine (v4's link is kept alongside)."""
    import duckdb
    from orion_ew.common import anonymise as A
    t0 = time.time()
    con = duckdb.connect()
    src = f"'{C.DAILY / 'extra' / 'device_daily_detail'}/*.parquet'"
    v = con.execute(f"""SELECT host, lower(trim(computer_name)) AS name_l, computer_name AS exact,
            list(DISTINCT lower(trim(serial_number))) AS serials, min(day) AS first_day, max(day) AS last_day,
            arg_max(is_virtual, day) AS is_virtual, arg_max(model, day) AS model, arg_max(manufacturer, day) AS manufacturer,
            arg_max(chassis_type, day) AS chassis_type, arg_max(operating_system, day) AS operating_system,
            bool_or(pulls LIKE '%fresh_controls%') AS fresh, bool_or(pulls LIKE '%option_a%') AS main
            FROM {src} GROUP BY host, name_l, exact""").df()
    junk = set(I.JUNK_SERIALS)
    v["serials"] = v["serials"].map(lambda xs: sorted({x for x in xs if x and x not in junk}))
    rows = []
    for (host, name_l), g in v.groupby(["host", "name_l"], sort=False):
        sets = [set(x) for x in g["serials"] if x]
        disjoint = any(not (a & b) for i, a in enumerate(sets) for b in sets[i + 1:])
        last = g.sort_values("last_day").iloc[-1]
        rows.append({"pc_key": A.key(name_l, "pc"), "host": host, "case_variants": len(g),
                     "ambiguous": bool(disjoint), "serials": sorted(set().union(*sets)) if sets else [],
                     "first_day": g["first_day"].min(), "last_day": g["last_day"].max(),
                     "is_virtual": last["is_virtual"], "model": last["model"], "manufacturer": last["manufacturer"],
                     "chassis_type": last["chassis_type"], "operating_system": last["operating_system"],
                     "pool": "fresh" if g["fresh"].any() and not g["main"].any() else "main"})
    reg = pd.DataFrame(rows)
    reg["names_for_short_host"] = reg.groupby("host")["pc_key"].transform("nunique")
    if reg["pc_key"].duplicated().any():
        raise RuntimeError("pc_key collision")
    write_week(reg, C.DAILY / "pcs.parquet")
    host_key = reg.drop_duplicates("host").set_index("host")["pc_key"]
    if reg["names_for_short_host"].max() > 1:
        log("  note: some short hostnames have several full names; layer rows are keyed by their own computer_name")
    # pc_key into every daily layer file
    n_files = 0
    for f in sorted(C.DAILY.rglob("*.parquet")):
        if f.name == "pcs.parquet":
            continue
        t = pq.read_table(f)
        if "pc_key" in t.column_names:
            t = t.drop(["pc_key"])
        hosts = t.column("host").to_pandas()
        if "computer_name" in t.column_names and reg["names_for_short_host"].max() > 1:
            keys = t.column("computer_name").to_pandas().map(lambda n: A.key(n, "pc") if isinstance(n, str) else None)
        else:
            keys = hosts.map(host_key)
        t = t.append_column("pc_key", pa.array(keys.astype(object).where(keys.notna(), None).tolist(), pa.string()))
        tmp = f.with_suffix(".tmp")
        pq.write_table(t, tmp, compression="zstd")
        os.replace(tmp, f)
        n_files += 1
    # tickets: v4 link -> pc_key, and the v5 link (unique machine)
    ok = reg[~reg["ambiguous"]]
    short_to = ok.groupby("host")["pc_key"].agg(list)
    serial_to = ok.explode("serials").dropna(subset=["serials"]).groupby("serials")["pc_key"].agg(lambda x: sorted(set(x)))
    keys_ok, keys_amb = set(ok["pc_key"]), set(reg.loc[reg["ambiguous"], "pc_key"])
    # text links (22 Oct, precision 50/50 on already-linked tickets, runs/2026-10-22_features/text_links.json): an
    # unlinked ticket whose title or description names exactly one non-ambiguous PC (short name of at least 6
    # characters with a digit, unique to one machine) links to it, flagged link_v5 = "text name"
    nm = ok.assign(h=ok["host"].str.lower())
    nm = nm[(nm["h"].str.len() >= 6) & nm["h"].str.contains(r"\d")]
    uniq = nm.groupby("h")["pc_key"].nunique()
    name2pc = nm[nm["h"].isin(uniq[uniq == 1].index)].drop_duplicates("h").set_index("h")["pc_key"].to_dict()
    token = re.compile(r"[a-z0-9][a-z0-9-]{4,}[a-z0-9]")
    stats = defaultdict(int)
    for f in sorted(C.TICKETS_STORE.glob("*.parquet")):
        t = pd.read_parquet(f)
        v4_key = t["linked_host"].map(host_key)
        t["pc_key_v4"] = v4_key.where(t["linked"], None).astype("string")
        link, kind = [], []
        for ci, sn in zip(t["cmdb_ci"].fillna(""), t["u_serial_number"].fillna("")):
            ci_l = str(ci).strip().lower()
            k, why = None, "none"
            if ci_l:
                full = A.key(ci_l, "pc")
                if full in keys_ok:
                    k, why = full, "full name"
                elif full in keys_amb:
                    why = "ambiguous machine"
                else:
                    cands = short_to.get(ci_l.split(".")[0], [])
                    if len(cands) == 1:
                        k, why = cands[0], "short name"
                    elif len(cands) > 1:
                        why = "short name matches several machines"
            if k is None and why in ("none",):
                sn_l = str(sn).strip().lower()
                if sn_l and sn_l not in junk:
                    cands = serial_to.get(sn_l, [])
                    if len(cands) == 1:
                        k, why = cands[0], "serial"
                    elif len(cands) > 1:
                        why = "serial matches several machines"
            link.append(k)
            kind.append(why)
        text = (t["short_description"].fillna("").astype(str) + " " + t["description"].fillna("").astype(str)).str.lower()
        for i, (k, x) in enumerate(zip(link, text)):
            if k is None and kind[i] == "none":
                named = {name2pc[w] for w in token.findall(x) if w in name2pc}
                if len(named) == 1:
                    link[i], kind[i] = named.pop(), "text name"
                    stats["text_links"] += 1
        t["pc_key_v5"] = pd.Series(link, dtype="string")
        t["link_v5"] = pd.Series(kind, dtype="string")
        for a, b, dh in zip(t["pc_key_v4"].fillna(""), t["pc_key_v5"].fillna(""), t["is_device_health"]):
            stats["tickets"] += 1
            stats["v4_linked"] += a != ""
            stats["v5_linked"] += b != ""
            if a != b:
                stats["changed"] += 1
                stats["changed_device_health"] += bool(dh)
        tmp = f.with_suffix(".tmp")
        write_week(t, tmp)
        os.replace(tmp, f)
    out = {"pcs": len(reg), "main_pcs": int((reg["pool"] == "main").sum()), "fresh_pcs": int((reg["pool"] == "fresh").sum()),
           "pcs_with_case_variants": int((reg["case_variants"] > 1).sum()), "ambiguous_pcs": int(reg["ambiguous"].sum()),
           "short_hosts_with_several_names": int((reg["names_for_short_host"] > 1).sum()),
           "layer_files_keyed": n_files, "tickets": dict(stats), "seconds": round(time.time() - t0)}
    log("[pc_keys]", out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="telemetry,extra,tickets,pc_keys")
    ap.add_argument("--tables", default="")
    a = ap.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    steps = a.only.split(",")
    if "telemetry" in steps:
        json.dump(telemetry(), open(BUILD / "telemetry.json", "w"), indent=1)
    if "tickets" in steps:
        json.dump(tickets(), open(BUILD / "tickets.json", "w"), indent=1)
    if "extra" in steps:
        extra(a.tables.split(",") if a.tables else None)
    if "pc_keys" in steps:            # last: adds pc_key to the files the steps above wrote
        json.dump(pc_keys(), open(BUILD / "pc_keys.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
