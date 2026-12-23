#!/usr/bin/env python3
"""Prompt 10b item 3 - for store PCs on 3 sample weeks, the fleet_agg counts must equal the counts recomputed from the rows
already in data/raw (option_a + oct_extend pulls). Writes runs/2026-10-23_pull/check_fleet_agg.csv (every difference) and
check_fleet_agg_summary.csv. Read only on data/."""

import glob
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "orion"
AGG = ROOT / "data" / "incoming" / "fleet_agg"
RUN = ROOT / "runs" / "2026-10-23_pull"
WEEKS = ["2026-W34", "2026-W37", "2026-W40"]        # inside the option_a window, early / middle / late
START, END = "2026-07-27", "2026-10-21"
con = duckdb.connect()
con.execute("SET threads TO 4")


def raw_files(table, pulls=("option_a", "oct_extend")):
    return sorted(f for p in pulls for f in glob.glob(str(RAW / table / "2026-W*" / f"{p}.jsonl.gz")))


def agg_files(table, weeks=None):
    return sorted(glob.glob(str(AGG / f"orion_week_{'*' if weeks is None else weeks}" / f"{table}.jsonl.gz")))


def day10(c):
    return f"substr(CAST({c} AS VARCHAR), 1, 10)"


def versions(table, name, ver):
    """New / changed counts per (host, day) from the version rows (first_seen / last_seen per host, name, version, week)."""
    fs = raw_files(table)
    con.execute(f"""CREATE OR REPLACE TEMP TABLE v AS SELECT lower(split_part(host, '.', 1)) AS host, {name} AS name, {ver} AS ver,
        {day10('first_seen')} AS f, {day10('last_seen')} AS l
        FROM read_json({fs}, format='newline_delimited', columns={{host:'VARCHAR', {name}:'VARCHAR', {ver}:'VARCHAR',
        first_seen:'VARCHAR', last_seen:'VARCHAR'}}) WHERE f BETWEEN '{START}' AND '{END}'""")
    oa = raw_files(table, ("option_a",))        # PCs pulled for the whole window; others (8-21 Oct only) have no history here
    con.execute(f"""DELETE FROM v WHERE host NOT IN (SELECT DISTINCT lower(split_part(host, '.', 1))
        FROM read_json({oa}, format='newline_delimited', columns={{host:'VARCHAR'}}))""")
    con.execute("""CREATE OR REPLACE TEMP TABLE hf AS SELECT host, min(f) d0, max(l) d1 FROM v GROUP BY host;
        CREATE OR REPLACE TEMP TABLE nf AS SELECT host, name, min(f) n0, max(l) n1 FROM v GROUP BY host, name;
        CREATE OR REPLACE TEMP TABLE vf AS SELECT host, name, ver, min(f) v0 FROM v GROUP BY host, name, ver""")


def compare(table, expected, cols):
    """expected: DataFrame host, day, <cols>; compare with the aggregated files for WEEKS and the same hosts."""
    hosts = set(expected["host"])
    rows = []
    for wk in WEEKS:
        fs = agg_files(table, wk)
        if not fs:
            continue
        got = con.execute(f"""SELECT * REPLACE (CAST(day AS VARCHAR) AS day) FROM read_json({fs}, format='newline_delimited')""").df()
        got = got[got["host"].isin(hosts)]
        exp = expected[expected["day"].map(lambda d: _wk(d) == wk)]
        m = exp.merge(got[["host", "day"] + [c for c in cols if c in got.columns]], on=["host", "day"], how="outer",
                      suffixes=("_store", "_agg"))
        for c in cols:
            a = m[f"{c}_store"].fillna(0)
            b = m[f"{c}_agg"].fillna(0)
            d = m[a != b]
            rows.append({"table": table, "week": wk, "column": c, "store_pcs": len(hosts), "keys_compared": len(m),
                         "store_total": int(a.sum()), "agg_total": int(b.sum()), "keys_different": len(d)})
            if len(d):
                d = d.assign(table=table, week=wk, column=c, store=a[d.index], agg=b[d.index])
                d[["table", "week", "column", "host", "day", "store", "agg"]].to_csv(RUN / "check_fleet_agg.csv", mode="a",
                                                                                      header=not (RUN / "check_fleet_agg.csv").exists(), index=False)
    return rows


def _wk(d):
    from datetime import date
    y, w, _ = date.fromisoformat(str(d)[:10]).isocalendar()
    return f"{y}-W{w:02d}"


def check_drivers():
    versions("device_drivers_daily_detail", "driver_name", "driver_version")
    exp = con.execute("""
        SELECT vf.host, vf.v0 AS day,
               count(DISTINCT CASE WHEN vf.v0 = nf.n0 AND vf.v0 > hf.d0 THEN vf.name END) AS drv_new,
               count(DISTINCT CASE WHEN vf.v0 > nf.n0 THEN vf.name END) AS drv_changed
        FROM vf JOIN nf USING (host, name) JOIN hf USING (host) GROUP BY vf.host, vf.v0""").df()
    return compare("device_drivers_daily_detail", exp, ["drv_new", "drv_changed"])


def check_apps():
    versions("installed_application_daily_detail", "application_name", "application_version")
    new = con.execute("SELECT nf.host, nf.n0 AS day, count(*) app_new FROM nf JOIN hf USING (host) WHERE nf.n0 > hf.d0 GROUP BY 1, 2").df()
    rem = con.execute("SELECT nf.host, nf.n1 AS day, count(*) app_removed FROM nf JOIN hf USING (host) WHERE nf.n1 < hf.d1 GROUP BY 1, 2").df()
    chg = con.execute("""SELECT vf.host, vf.v0 AS day, count(DISTINCT vf.name) app_changed FROM vf JOIN nf USING (host, name)
                         WHERE vf.v0 > nf.n0 GROUP BY 1, 2""").df()
    exp = new.merge(rem, on=["host", "day"], how="outer").merge(chg, on=["host", "day"], how="outer").fillna(0)
    return compare("installed_application_daily_detail", exp, ["app_new", "app_removed", "app_changed"])


def check_sys():
    fs = [f for wk in WEEKS for f in glob.glob(str(RAW / "system_events_daily_log" / wk / "option_a.jsonl.gz"))]
    exp = con.execute(f"""SELECT lower(split_part(computer_name, '.', 1)) AS host, load_date AS day, log_name, level, event_id, count(*) AS n
        FROM read_json({fs}, format='newline_delimited', columns={{computer_name:'VARCHAR', load_date:'VARCHAR', log_name:'VARCHAR',
        level:'VARCHAR', event_id:'VARCHAR'}})
        WHERE (log_name = 'System' AND level IN ('Critical', 'Error', 'Warning'))
           OR (log_name = 'Microsoft-Windows-Storage-ClassPnP/Operational' AND level = 'Error') GROUP BY ALL""").df()
    hosts = set(exp["host"])
    out = []
    for wk in WEEKS:
        fa = agg_files("system_events_daily_log", wk)
        got = con.execute(f"SELECT host, CAST(day AS VARCHAR) AS day, log_name, level, event_id, n FROM read_json({fa}, format='newline_delimited')").df()
        got = got[got["host"].isin(hosts)]
        e = exp[exp["day"].map(lambda d: _wk(d) == wk)]
        m = e.merge(got, on=["host", "day", "log_name", "level", "event_id"], how="outer", suffixes=("_store", "_agg"))
        a, b = m["n_store"].fillna(0), m["n_agg"].fillna(0)
        d = m[a != b]
        out.append({"table": "system_events_daily_log", "week": wk, "column": "n", "store_pcs": len(hosts), "keys_compared": len(m),
                    "store_total": int(a.sum()), "agg_total": int(b.sum()), "keys_different": len(d)})
        if len(d):
            d.assign(table="system_events_daily_log", week=wk, column="n", store=a[d.index], agg=b[d.index])[
                ["table", "week", "column", "host", "day", "log_name", "level", "event_id", "store", "agg"]].to_csv(
                RUN / "check_fleet_agg.csv", mode="a", header=not (RUN / "check_fleet_agg.csv").exists(), index=False)
    return out


def main():
    (RUN / "check_fleet_agg.csv").unlink(missing_ok=True)
    only = sys.argv[1:] or ["drivers", "sys", "apps"]
    rows = []
    for k in only:
        rows += {"drivers": check_drivers, "sys": check_sys, "apps": check_apps}[k]()
        print(pd.DataFrame(rows).tail(9).to_string(index=False), flush=True)
    pd.DataFrame(rows).to_csv(RUN / "check_fleet_agg_summary.csv", index=False)


if __name__ == "__main__":
    main()
