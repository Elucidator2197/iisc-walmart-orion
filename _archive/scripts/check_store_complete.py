#!/usr/bin/env python3
"""Completeness check of a built store against the raw files (Prompt 11g step 0d; keep and run after every build).
It would have caught the W34 ticket gap (Prompt 11f) and the W18 telemetry gap (Prompt INV).

For every table and every day:
  * core readings: the PC-days of every raw core_readings_daily pull and of fleet_uniform's four core tables, keyed
    exactly as the store keys them (the unify rule of scripts/p11g_build_store.py), against the store's PC-days:
    raw PC-days missing from the store, and store PC-days with no raw row;
  * every built extra (Prompt D3 pulls): rows and PCs per day in the raw files against the store;
  * tickets: distinct ticket numbers per opened day and per opened ISO week in all raw ServiceNow files against the
    store, and per created day against the API's counts saved by Prompts 11b, 11d2, D3 (all_results) and D4
    (runs/2026-10-25_D4/tickets_api_counts.csv).
Every differing day is listed, largest first, in <out>/store_differences.csv; the full tables in <out>/store_check_*.csv.

  check_store_complete.py --fleet data/fleet_2026-10-25 --tickets data/tickets_2026-10-25 --out runs/2026-10-25_11g
"""

import argparse
import glob
import json
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from orion_ew.common import anonymise as A  # noqa: E402

CORE4 = ["device_daily_detail", "device_performance_daily_summary", "device_performance_event_daily_summary", "application_crash_daily_log"]


def con_():
    c = duckdb.connect(config={"threads": 8, "memory_limit": "8GB", "max_temp_directory_size": "6GB"})
    c.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    return c


def core(con, fleet):
    import p11g_build_store as B
    B.OUT = fleet
    rd = lambda fl: (f"SELECT lower(trim(computer_name)) AS n, CAST(substr(load_date, 1, 10) AS DATE) AS d FROM read_json({fl}, format='newline_delimited', "  # noqa: E731
                     "columns={'computer_name': 'VARCHAR', 'load_date': 'VARCHAR'}, ignore_errors=true) WHERE computer_name IS NOT NULL AND trim(computer_name) != '' "
                     "AND TRY_CAST(substr(load_date, 1, 10) AS DATE) IS NOT NULL")
    core_f = sorted(glob.glob(str(ROOT / "data/raw/orion/core_readings_daily/*/*.jsonl.gz")))
    uni = [f for t in CORE4 for f in glob.glob(str(ROOT / f"data/raw/orion/{t}/*/fleet_uniform.jsonl.gz"))]
    nk = B.unify(B.namemap(con, core_f))                 # history names: unified as the store builder does
    nu = B.namemap(con, uni)                              # fleet_uniform names: their own full-name key (as the store)
    nk = pd.concat([nu[["n", "k"]].assign(src="u"), nk[["n", "k"]].assign(src="h")])
    con.register("NKU", nk[nk["src"] == "u"])
    con.register("NKH", nk[nk["src"] == "h"])
    con.execute(f"""CREATE OR REPLACE TABLE RAWK AS
        SELECT DISTINCT NKH.k AS k, x.d FROM ({rd(core_f)}) x JOIN NKH USING (n)
        UNION SELECT DISTINCT NKU.k AS k, x.d FROM ({rd(uni)}) x JOIN NKU USING (n)""")
    st = sorted(glob.glob(str(fleet / "telemetry/*.parquet")))
    con.execute(f"CREATE OR REPLACE TABLE ST AS SELECT DISTINCT pc_key AS k, CAST(date AS DATE) AS d FROM read_parquet({st})")
    d = con.execute("""SELECT coalesce(r.d, s.d) AS day, count(r.k) AS raw_pc_days, count(s.k) AS store_pc_days,
                              count(*) FILTER (WHERE s.k IS NULL) AS raw_missing_from_store, count(*) FILTER (WHERE r.k IS NULL) AS store_without_raw
                       FROM RAWK r FULL OUTER JOIN ST s ON r.k = s.k AND r.d = s.d GROUP BY 1 ORDER BY 1""").df()
    d.insert(0, "table", "core readings (15)")
    return d


def extras(con, fleet):
    out = []
    for d in sorted((fleet / "extra").glob("*__*")):
        pull, tab = d.name.split("__")
        raw = sorted(glob.glob(str(ROOT / f"data/raw/orion/{tab}/*/{pull}.jsonl.gz")))
        if not raw:
            continue
        with __import__("gzip").open(raw[0], "rt") as fh:
            cols = list(json.loads(fh.readline()).keys())
        per = "wk" if "wk" in cols else "day"
        sper = "week" if per == "wk" else "CAST(date AS VARCHAR)"
        r = con.execute(f"""SELECT substr(CAST({per} AS VARCHAR), 1, 10) AS day, count(*) AS raw_rows FROM read_json({raw}, format='newline_delimited',
                            columns={{'{per}': 'VARCHAR'}}, ignore_errors=true) GROUP BY 1""").df()
        s = con.execute(f"SELECT substr({sper}, 1, 10) AS day, count(*) AS store_rows FROM read_parquet('{d}/*.parquet') GROUP BY 1").df()
        m = r.merge(s, on="day", how="outer").fillna(0)
        m.insert(0, "table", f"{tab} [{pull}]")
        out.append(m)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def tickets(con, tdir):
    raw = sorted(glob.glob(str(ROOT / "data/raw/snow/incidents/*/*.jsonl.gz")))
    r = con.execute(f"""SELECT number, min(substr(opened_at, 1, 10)) AS od, min(substr(sys_created_on, 1, 10)) AS cd FROM read_json({raw}, format='newline_delimited',
                        columns={{'number': 'VARCHAR', 'opened_at': 'VARCHAR', 'sys_created_on': 'VARCHAR'}}, ignore_errors=true) GROUP BY 1""").df()
    st = sorted(glob.glob(str(tdir / "2026-W*.parquet")))
    s = con.execute(f"SELECT number, substr(CAST(opened_at AS VARCHAR), 1, 10) AS od, substr(CAST(sys_created_on AS VARCHAR), 1, 10) AS cd FROM read_parquet({st})").df()
    rd = r.groupby("od")["number"].nunique().rename("raw_tickets")
    sd = s.groupby("od")["number"].nunique().rename("store_tickets")
    day = pd.concat([rd, sd], axis=1).fillna(0).reset_index().rename(columns={"index": "day", "od": "day"})
    day["missing_from_store"] = len(day) and day["raw_tickets"] - day["store_tickets"]
    wk = lambda x: pd.to_datetime(x, errors="coerce").dt.strftime("%G-W%V")  # noqa: E731
    r["w"], s["w"] = wk(r["od"]), wk(s["od"])
    week = pd.concat([r.groupby("w")["number"].nunique().rename("raw_tickets"), s.groupby("w")["number"].nunique().rename("store_tickets")], axis=1).fillna(0).reset_index()
    week["missing_from_store"] = week["raw_tickets"] - week["store_tickets"]
    # API counts (per created day)
    api = {}
    h = json.loads((ROOT / "runs/2026-10-23_pull/state_snow_history.json").read_text())["snow"]
    for v in h.values():
        for d_, n in (v.get("api_totals") or {}).items():
            api[d_] = (int(n), "Prompt 11b")
    for d_, v in json.loads((ROOT / "runs/2026-10-24_pull/ticket_completeness.json").read_text())["per_day"].items():
        if v.get("api_total") is not None:
            api[d_] = (int(v["api_total"]), "Prompt 11d2")
    ar = pd.read_csv(ROOT / "outputs/results/all_results.csv", low_memory=False)
    for x in ar[(ar["prompt"].astype(str) == "Prompt D3") & (ar["study"] == "D3 check: ServiceNow per-day count")].itertuples():
        m = re.search(r"rows written=(\d+)", str(x.setting_and_value))
        if m:
            api[str(x.what_was_tried)] = (int(m.group(1)) - int(float(x.score)), "Prompt D3")
    p4 = ROOT / "runs/2026-10-25_D4/tickets_api_counts.csv"
    if p4.exists():
        for x in pd.read_csv(p4).itertuples():
            if str(x.day) not in api and pd.notna(x.api_total):
                api[str(x.day)] = (int(x.api_total), "Prompt D4")
    cday = pd.concat([r.groupby("cd")["number"].nunique().rename("raw_tickets"), s.groupby("cd")["number"].nunique().rename("store_tickets")], axis=1).fillna(0).reset_index()
    cday = cday.rename(columns={cday.columns[0]: "created_day"})
    cday["api_count"] = cday["created_day"].map(lambda x: api.get(x, (None, ""))[0])
    cday["api_checked_by"] = cday["created_day"].map(lambda x: api.get(x, (None, "no saved check"))[1])
    return day, week, cday


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fleet", default="data/fleet_2026-10-25")
    ap.add_argument("--tickets", default="data/tickets_2026-10-25")
    ap.add_argument("--out", default="runs/2026-10-25_11g")
    a = ap.parse_args()
    fleet, tdir, out = ROOT / a.fleet, ROOT / a.tickets, ROOT / a.out
    con = con_()
    c = core(con, fleet)
    c.to_csv(out / "store_check_core.csv", index=False)
    e = extras(con, fleet)
    e.to_csv(out / "store_check_extras.csv", index=False)
    td, tw, tc = tickets(con, tdir)
    td.to_csv(out / "store_check_tickets_day.csv", index=False)
    tw.to_csv(out / "store_check_tickets_week.csv", index=False)
    tc.to_csv(out / "store_check_tickets_api.csv", index=False)
    diff = []
    for r in c.itertuples():
        if r.raw_missing_from_store or r.store_without_raw:
            diff.append(("core readings (15)", str(r.day), "raw PC-days missing from the store", int(r.raw_missing_from_store), int(r.store_without_raw)))
    for r in e.itertuples() if len(e) else []:
        if r.raw_rows != r.store_rows:
            diff.append((r.table, str(r.day), "rows raw - store", int(r.raw_rows - r.store_rows), 0))
    for r in td.itertuples():
        if r.missing_from_store:
            diff.append(("tickets (opened day)", str(r.day), "raw tickets missing from the store", int(r.missing_from_store), 0))
    for r in tw.itertuples():
        if r.missing_from_store:
            diff.append(("tickets (opened week)", str(r.w), "raw tickets missing from the store", int(r.missing_from_store), 0))
    for r in tc.itertuples():
        if pd.notna(r.api_count) and r.raw_tickets != r.api_count:
            diff.append(("tickets (created day) vs API", str(r.created_day), f"raw - API ({r.api_checked_by})", int(r.raw_tickets - r.api_count), 0))
        elif pd.isna(r.api_count) and r.created_day >= "2026-02-01":
            diff.append(("tickets (created day) vs API", str(r.created_day), "no saved API count", 0, 0))
    D = pd.DataFrame(diff, columns=["table", "day", "what", "difference", "store_without_raw"])
    D = D.reindex(D["difference"].abs().sort_values(ascending=False).index)
    D.to_csv(out / "store_differences.csv", index=False)
    print(D.head(40).to_string())
    print(len(D), "differing days")


if __name__ == "__main__":
    main()
