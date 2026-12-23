"""Local coverage of the source tables (step 10c, NO NETWORK): for each source table, from the local raw copies (data/raw/orion/<table>/<week>/<pull>.jsonl.gz), the first back-fill
(data/raw/orion/backfill_vpn1), the D3 per-PC-day aggregates and the telemetry in the store, the first and last day held locally, the distinct PCs per day and ISO week, and the share of the
source's weekly PCs (b3_weekly_by_table.csv of the 10b session). A week is "whole fleet" when the local raw copy has at least 95% of the source's PCs of that week.

Reads only the two columns computer_name and load_date of the raw files (DuckDB) and pc_key and date of the store files. Writes docs/build_log/VPN2_LOCAL_COVERAGE.csv (per table and week),
VPN2_LOCAL_DAYS.csv (per table and day, union of the raw copies) and VPN2_LOCAL_PULLS.csv (per table, pull and week: rows and PCs, to see which pulls were subsets).

  python -m ew.vpn.local_coverage
"""

from __future__ import annotations

import csv
import json
import shutil
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from ew.vpn import core as K

TABLES = ["wireless_network_daily_detail", "network_adapter_daily_detail", "application_crash_daily_log", "application_performance_daily_summary", "top_process_metric_daily_detail",
          "device_driver_errors_daily_detail", "device_performance_event_daily_summary", "gpu_utilization_daily_detail", "dhcp_interface_daily_detail", "device_daily_detail", "battery_daily_detail",
          "hygiene_checks_daily_summary", "device_performance_daily_summary", "device_drivers_daily_detail", "installed_application_daily_detail", "system_events_daily_log", "event_details_daily_log"]
CORE_STORE = ["device_daily_detail", "device_performance_daily_summary", "device_performance_event_daily_summary", "application_crash_daily_log"]     # the 15 core readings of the store telemetry
STORE_AGG = {   # D3 per-PC-day aggregates in data/store/fleet/extra (not the raw rows: other columns)
    "gpu_utilization_daily_detail": ["d3_gpu_disk__gpu_daily"], "network_adapter_daily_detail": ["d3_netadapter__netadapter_daily"], "device_performance_daily_summary": ["d3_perf_extra__perf_extra_daily"],
    "device_daily_detail": ["d3_device_extra__device_extra_daily"], "application_performance_daily_summary": ["d3_app_perf__app_perf_daily", "d3_app_perf_by_app__app_perf_by_app_daily"],
    "device_drivers_daily_detail": ["d3_drivers__driver_class_daily"], "event_details_daily_log": ["d3_events__events_daily"], "system_events_daily_log": ["d3_system_events__system_events_daily"]}
WHOLE_SHARE = 0.95
FIRST_WEEK, LAST_WEEK = "2026-W15", "2026-W44"
RAW = K.ROOT / "data" / "raw" / "orion"
STORE = K.ROOT / "data" / "store" / "fleet"
OUT = K.ROOT / "docs" / "build_log"
HOST = "lower(split_part(computer_name, '.', 1))"


def load_source_weekly(path: Optional[Path] = None) -> Dict[str, Dict[str, int]]:
    """{table: {week: PCs}} from the 10b B3 CSV."""
    p = path or RAW / "_checks_vpn1" / "b3_weekly_by_table.csv"
    out: Dict[str, Dict[str, int]] = {}
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["table"], {})[r["wk"]] = int(float(r["n_pcs"]))
    return out


def scan_raw_file(con, file: Path, pull: str) -> int:
    """Insert the distinct (pull, day, hashed host) and the rows per day of one raw file into the temporary tables `s` and `r`. Two layouts: raw rows (computer_name, load_date) and the
    aggregated fleet_agg rows (host, day)."""
    import gzip
    with gzip.open(file, "rt", encoding="utf-8") as fh:
        first = fh.readline()
    keys = set(json.loads(first).keys()) if first.strip() else set()
    if "computer_name" in keys:
        sel, cols, where = f"TRY_CAST(substr(load_date, 1, 10) AS DATE) AS day, hash({HOST}) AS h", "{'computer_name': 'VARCHAR', 'load_date': 'VARCHAR'}", "computer_name IS NOT NULL"
    elif {"host", "day"} <= keys:
        sel, cols, where = "TRY_CAST(substr(day, 1, 10) AS DATE) AS day, hash(lower(split_part(host, '.', 1))) AS h", "{'host': 'VARCHAR', 'day': 'VARCHAR'}", "host IS NOT NULL"
    else:
        return 0
    con.execute(f"CREATE OR REPLACE TEMP TABLE f AS SELECT {sel} FROM read_json(['{file}'], format='newline_delimited', columns={cols}, ignore_errors=true) WHERE {where}")
    con.execute(f"INSERT INTO s SELECT '{pull}', day, h FROM f GROUP BY ALL")
    con.execute(f"INSERT INTO r SELECT '{pull}', day, count(*) FROM f GROUP BY ALL")
    return 1


def raw_files(table: str) -> List[Dict[str, Any]]:
    """Every local raw file of a table: weekly pulls, the 10b back-fill day files."""
    out = []
    for f in sorted((RAW / table).glob("2026-W*/*.jsonl.gz")):
        out.append({"file": f, "pull": f.name.replace(".jsonl.gz", ""), "week": f.parent.name})
    for f in sorted((RAW / "backfill_vpn1" / table).glob("20??-??-??.jsonl.gz")):
        d = date.fromisoformat(f.name[:10])
        out.append({"file": f, "pull": "backfill_vpn1", "week": K.iso_week(d)})
    return out


def scan(log: Callable[[str], None] = print, tables: Optional[List[str]] = None) -> Dict[str, pd.DataFrame]:
    """One table at a time (the host names are hashed, so memory stays small): per table the distinct PCs per day, per ISO week of the day and per (pull, week), and the rows."""
    import duckdb
    tmp = K.ROOT / "logs" / "vpn2" / "duckdb_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("PRAGMA threads=4")
    con.execute("SET memory_limit='6GB'")
    con.execute(f"SET temp_directory='{tmp}'")
    con.execute("SET max_temp_directory_size='4GB'")
    days_l, weeks_l, pulls_l = [], [], []
    for t in tables or TABLES:
        con.execute("CREATE OR REPLACE TEMP TABLE s (pull VARCHAR, day DATE, h UBIGINT)")
        con.execute("CREATE OR REPLACE TEMP TABLE r (pull VARCHAR, day DATE, n BIGINT)")
        fs = raw_files(t)
        for r in fs:
            scan_raw_file(con, r["file"], r["pull"])
        log(f"{t}: {len(fs)} raw files scanned")
        if not fs:
            continue
        d = con.execute("SELECT CAST(day AS VARCHAR) AS day, count(DISTINCT h) AS pcs FROM s WHERE day IS NOT NULL GROUP BY 1").df()
        d["rows"] = con.execute("SELECT CAST(day AS VARCHAR) AS day, sum(n) AS rows FROM r WHERE day IS NOT NULL GROUP BY 1").df().set_index("day")["rows"].reindex(d["day"]).to_numpy()
        d.insert(0, "table_name", t)
        days_l.append(d)
        w = con.execute("SELECT strftime(day, '%G-W%V') AS week, count(DISTINCT h) AS raw_pcs FROM s WHERE day IS NOT NULL GROUP BY 1").df()
        w.insert(0, "table_name", t)
        weeks_l.append(w)
        p = con.execute("SELECT pull, strftime(day, '%G-W%V') AS week, count(DISTINCT h) AS pcs FROM s WHERE day IS NOT NULL GROUP BY 1, 2").df()
        p["rows"] = con.execute("SELECT pull, strftime(day, '%G-W%V') AS week, sum(n) AS rows FROM r WHERE day IS NOT NULL GROUP BY 1, 2").df().set_index(["pull", "week"])["rows"].reindex(pd.MultiIndex.from_frame(p[["pull", "week"]])).to_numpy()
        p.insert(0, "table_name", t)
        pulls_l.append(p)
    con.close()
    shutil.rmtree(tmp, ignore_errors=True)
    cat = lambda xs, cols: pd.concat(xs, ignore_index=True) if xs else pd.DataFrame(columns=cols)      # noqa: E731
    return {"days": cat(days_l, ["table_name", "day", "pcs", "rows"]), "weeks": cat(weeks_l, ["table_name", "week", "raw_pcs"]), "pulls": cat(pulls_l, ["table_name", "pull", "week", "pcs", "rows"])}


def store_telemetry_weekly() -> pd.DataFrame:
    """Distinct pc_key per ISO week and per day of the store telemetry (the 15 core readings)."""
    import duckdb
    con = duckdb.connect()
    files = sorted(str(p) for p in (STORE / "telemetry").glob("20*-W*.parquet"))
    return con.execute(f"SELECT CAST(date AS DATE) AS day, count(DISTINCT pc_key) AS pcs FROM read_parquet({files}) GROUP BY 1 ORDER BY 1").df()


def store_agg_daily(tables: List[str]) -> pd.DataFrame:
    import duckdb
    con = duckdb.connect()
    parts = []
    for t in tables:
        fs = sorted(str(p) for p in (STORE / "extra" / t).glob("20*-W*.parquet"))
        if fs:
            parts.append(con.execute(f"SELECT '{t}' AS agg, CAST(date AS DATE) AS day, count(DISTINCT pc_key) AS pcs FROM read_parquet({fs}) GROUP BY 1, 2").df())
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["agg", "day", "pcs"])


def history_local(label: str) -> Dict[str, Any]:
    """Driver and application history held locally outside the raw rows: the 24 Oct fleet_names tables (weekly presence of the top-100 names, daily version changes) and the 10b presence."""
    import pyarrow.parquet as pq
    out: Dict[str, Any] = {}
    p = K.ROOT / "data" / "incoming" / "fleet_names" / f"{label}_presence.parquet"
    if p.exists():
        t = pq.read_table(p, columns=["host", "week"]).to_pandas().drop_duplicates()
        out["presence_week_pcs"] = t.groupby("week")["host"].nunique().to_dict()
    p = K.ROOT / "data" / "incoming" / "fleet_names" / f"{label}_changes.parquet"
    if p.exists():
        t = pq.read_table(p, columns=["host", "date"]).to_pandas()
        out["changes_first"], out["changes_last"] = str(t["date"].min()), str(t["date"].max())
    return out


def weeks_between(a: str, b: str) -> List[str]:
    y0, w0 = a.split("-W")
    y1, w1 = b.split("-W")
    d, end, out = date.fromisocalendar(int(y0), int(w0), 1), date.fromisocalendar(int(y1), int(w1), 1), []
    while d <= end:
        out.append(K.iso_week(d))
        d += timedelta(days=7)
    return out


def build(scanned: Dict[str, pd.DataFrame], source: Dict[str, Dict[str, int]], log: Callable[[str], None] = print) -> Dict[str, pd.DataFrame]:
    """The result tables from the scan, the store files and the source weekly PCs. The three tables whose B3 query was over the cap (event details, system events, installed applications) have
    no source weekly PCs: the fleet table's (device_daily_detail) are used as the reference for them, and the column says so."""
    weeks = weeks_between(FIRST_WEEK, LAST_WEEK)
    pulls, days = scanned["pulls"], scanned["days"].copy()
    days["week"] = [K.iso_week(date.fromisoformat(d)) for d in days["day"]]
    tele = store_telemetry_weekly()
    tele["week"] = [K.iso_week(d.date()) for d in tele["day"]]
    tele_w = tele.groupby("week")["pcs"].max().to_dict()
    rows = []
    for t in TABLES:
        src = source.get(t)
        ref = "" if src else "fleet table"
        src = src or source.get("device_daily_detail", {})
        agg = store_agg_daily(STORE_AGG.get(t, []))
        agg["week"] = [K.iso_week(d) for d in pd.to_datetime(agg["day"]).dt.date] if len(agg) else []
        aggw = agg.groupby("week")["pcs"].max().to_dict() if len(agg) else {}
        # union of hosts per ISO week of the day (the folder week can differ from the day's week at the edges)
        uw = scanned["weeks"][scanned["weeks"]["table_name"] == t].set_index("week")["raw_pcs"].to_dict()
        hist = history_local({"device_drivers_daily_detail": "drivers", "installed_application_daily_detail": "apps"}[t]) if t in ("device_drivers_daily_detail", "installed_application_daily_detail") else {}
        for w in weeks:
            s = src.get(w)
            raw = int(uw.get(w, 0))
            r = {"table": t, "week": w, "source_pcs": s if s is not None else "", "reference": ref or "own table", "raw_pcs": raw, "raw_share": round(raw / s, 3) if s else "", "raw_whole_fleet": bool(s and raw >= WHOLE_SHARE * s),
                 "store_aggregate_pcs": int(aggw.get(w, 0)) if aggw else "", "store_aggregate_share": round(aggw.get(w, 0) / s, 3) if (aggw and s) else "",
                 "store_core_telemetry_pcs": int(tele_w.get(w, 0)) if t in CORE_STORE else "", "store_core_share": round(tele_w.get(w, 0) / s, 3) if (t in CORE_STORE and s) else "",
                 "history_presence_pcs": hist.get("presence_week_pcs", {}).get(w, "") if hist else ""}
            rows.append(r)
    cov = pd.DataFrame(rows)
    return {"weekly": cov, "days": days, "pulls": pulls}


def reference_day_pcs(days: pd.DataFrame, weekly: pd.DataFrame, table: str) -> float:
    """The usual number of PCs on a day of a whole-fleet week of the table (the median over the days of those weeks); 0 when no week is whole fleet."""
    whole = set(weekly[(weekly["table"] == table) & weekly["raw_whole_fleet"]]["week"])
    d = days[(days["table_name"] == table) & days["week"].isin(whole)]
    return float(d["pcs"].median()) if len(d) else 0.0


def missing_days(days: pd.DataFrame, weekly: pd.DataFrame, table: str, a: str, b: str, day_share: float = 0.8, agg_days: Optional[pd.DataFrame] = None) -> List[str]:
    """Days from a to b the table has to be pulled for: every day of a week that is not whole fleet, and in a whole-fleet week every day with fewer than `day_share` of the usual PCs (a day after the
    last pull, or a gap). A day that the D3 per-PC-day aggregates of the table (data/store/fleet/extra, whole fleet in weeks where they hold at least 95% of the source's PCs) already hold for
    at least `day_share` of their usual PCs is not missing: the readings are in the store in another form."""
    ref = reference_day_pcs(days, weekly, table)
    have = days[days["table_name"] == table].set_index("day")["pcs"].to_dict()
    whole = set(weekly[(weekly["table"] == table) & weekly["raw_whole_fleet"]]["week"])
    held: Dict[str, bool] = {}
    if agg_days is not None and STORE_AGG.get(table):
        wk = weekly[weekly["table"] == table]
        sh = pd.to_numeric(wk["store_aggregate_share"], errors="coerce")
        base = float(sh.median()) if (wk["reference"] == "fleet table").any() and sh.notna().any() else 1.0      # event-driven tables: a share of the fleet table's PCs is the steady level
        good = set(wk[sh >= WHOLE_SHARE * base]["week"])
        a_d = agg_days[agg_days["agg"].isin(STORE_AGG[table])].groupby("day")["pcs"].max()
        a_d.index = [str(x)[:10] for x in a_d.index]
        ref_a = float(a_d[[d for d in a_d.index if K.iso_week(date.fromisoformat(d)) in good]].median()) if good and len(a_d) else 0.0
        held = {d: bool(ref_a and v >= day_share * ref_a) for d, v in a_d.items()}
    out = []
    for d in K.days_between(a, b):
        w = K.iso_week(d)
        if (w not in whole or have.get(str(d), 0) < day_share * ref) and not held.get(str(d)):
            out.append(str(d))
    return out


def source_first_days(path: Optional[Path] = None) -> Dict[str, str]:
    """{table: first day with rows in the source} from b3_tables.csv (10b); a day before it is not missing, the source has no row."""
    p = path or RAW / "_checks_vpn1" / "b3_tables.csv"
    with open(p, encoding="utf-8") as f:
        return {r["table"]: r["first_day"] for r in csv.DictReader(f) if r.get("first_day")}


def trim_to_source(md: Dict[str, List[str]]) -> Dict[str, List[str]]:
    first = source_first_days()
    return {t: [d for d in v if d >= first.get(t, "0000-00-00")] for t, v in md.items()}


def run(log: Callable[[str], None] = print) -> None:
    source = load_source_weekly()
    res = build(scan(log), source, log)
    OUT.mkdir(parents=True, exist_ok=True)
    res["weekly"].to_csv(OUT / "VPN2_LOCAL_COVERAGE.csv", index=False)
    res["days"].to_csv(OUT / "VPN2_LOCAL_DAYS.csv", index=False)
    res["pulls"].to_csv(OUT / "VPN2_LOCAL_PULLS.csv", index=False)
    agg_days = store_agg_daily(sorted({x for v in STORE_AGG.values() for x in v}))
    agg_days.to_csv(OUT / "VPN2_LOCAL_AGG_DAYS.csv", index=False)
    md = {t: missing_days(res["days"], res["weekly"], t, "2026-04-11", "2026-10-27", agg_days=agg_days) for t in TABLES}
    (OUT / "VPN2_MISSING_DAYS.json").write_text(json.dumps(trim_to_source(md), indent=1))
    log("written VPN2_LOCAL_COVERAGE.csv, VPN2_LOCAL_DAYS.csv, VPN2_LOCAL_PULLS.csv, VPN2_MISSING_DAYS.json")


def missing_only() -> Dict[str, List[str]]:
    """Recompute VPN2_MISSING_DAYS.json from the CSV files already written (no raw scan)."""
    days = pd.read_csv(OUT / "VPN2_LOCAL_DAYS.csv", dtype={"day": str})
    weekly = pd.read_csv(OUT / "VPN2_LOCAL_COVERAGE.csv")
    agg_days = store_agg_daily(sorted({x for v in STORE_AGG.values() for x in v}))
    agg_days.to_csv(OUT / "VPN2_LOCAL_AGG_DAYS.csv", index=False)
    if "week" not in days:
        days["week"] = [K.iso_week(date.fromisoformat(d)) for d in days["day"]]
    md = {t: missing_days(days, weekly, t, "2026-04-11", "2026-10-27", agg_days=agg_days) for t in TABLES}
    md = trim_to_source(md)
    (OUT / "VPN2_MISSING_DAYS.json").write_text(json.dumps(md, indent=1))
    return md


if __name__ == "__main__":
    import sys
    missing_only() if "--missing-only" in sys.argv else run()
