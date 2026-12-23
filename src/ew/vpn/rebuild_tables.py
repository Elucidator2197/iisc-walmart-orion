"""Per-PC-day store tables from the raw files of jobs E (session 2), the local whole-fleet copies and the data notes of 28 Oct 2026 (step 10g; no network).

Raw-copy tables (job E mode raw/system): the day files of data/raw/orion/backfill_vpn2/<table>/ and, for the same ISO week, the local whole-fleet pull (`fleet_uniform`, for the system
events `fleet_agg`) are read with ONE aggregation, so the series 11 Apr - 27 Oct has one definition. Output data/features/backfill_vpn2_tables/<name>/<ISO week>.parquet with pc_key, date, day
and the metrics. Numbers are read with the add-on rule (ew.data.addon_tables.NUM) with ONE addition: the source now writes -99999 (or -99999.0) for 'no reading' where the October
copy had an empty text or '[no results]'; the rule has no sign and would read it as 99999, so it is a missing value here.

Data notes applied (docs/build_log/ORION_DATA_NOTES.csv):
  - device_performance_event_daily_summary on 2026-06-07 is a partial day at the source (95,168 PCs against about 332,000): the day is left out of the table (missing, not zero events);
  - the driver changes of 21-30 Jun are low but check G shows the usual PCs in the driver table every day: kept;
  - top processes: the job E aggregate (11 Apr - 27 Oct, one definition) is used for the whole period, not the local raw copy; on the PC-days where it holds the sentinel (metric_max = 99999.0:
    the BigQuery function read -99999 as 99999) its value columns are set to missing and `sentinel_day` is 1 - the job must be pulled again with the fixed function to get them back;
  - application performance and event details, 24-27 Oct tail: the top-N columns rank over the four days only; they are dropped unless the top names equal the D3 ones.
"""

from __future__ import annotations

import gzip
import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from ew.data.addon_tables import NUM
from ew.vpn import core as K

SENTINELS = ("-99999", "-99999.0", "-99999.00")
KNOWN_MISSING: Dict[str, Dict[str, str]] = {
    "device_performance_event_daily_summary": {"2026-06-07": "partial day at the source (95,168 PCs against about 332,000): left out, treated as missing, not as zero events"}}
EVENT_CATEGORIES = ["netlat", "appcrash", "netoutage", "wifisignal", "mem", "cpu", "boottime", "diskcap", "logontime", "disklat", "syscrash"]
FIRST_WEEK, LAST_WEEK = "2026-W15", "2026-W44"
SENTINEL_VALUE = 99999.0


def numx(c: str) -> str:
    """The add-on number rule with the -99999 sentinel as a missing value (see the module text)."""
    return f"(CASE WHEN trim({c}) IN ({', '.join(repr(s) for s in SENTINELS)}) THEN NULL ELSE {NUM.format(c=c)} END)"


def _pe_select() -> str:
    cat = "lower(trim(event_category))"
    cols = [f"count(*) FILTER (WHERE {cat} IN ({', '.join(repr(c) for c in EVENT_CATEGORIES)})) AS pe_rows"]
    cols += [f"max({numx('event_match_count')}) FILTER (WHERE {cat} = '{c}') AS pe_{c}" for c in EVENT_CATEGORIES]
    return ", ".join(cols)


# name -> source table, columns read, local pull whose same-week file is added, SELECT list over (name, date)
SPECS: Dict[str, Dict[str, Any]] = {
    "wireless_daily": {"raw": "wireless_network_daily_detail", "cols": ["computer_name", "load_date", "ssid", "signal_strength"], "local": "fleet_uniform",
                       "select": f"count(*) AS wl_rows, count(DISTINCT lower(trim(ssid))) AS wl_ssids, max({numx('signal_strength')}) AS wl_signal_max, min({numx('signal_strength')}) AS wl_signal_min, "
                                 f"avg({numx('signal_strength')}) AS wl_signal_mean, count({numx('signal_strength')}) AS wl_signal_n"},
    "crash_daily": {"raw": "application_crash_daily_log", "cols": ["computer_name", "load_date", "process_name", "crash_count"], "local": "fleet_uniform",
                    "select": f"count(*) AS cr_rows, coalesce(sum({numx('crash_count')}), 0) AS cr_total, max({numx('crash_count')}) AS cr_max, "
                              f"count(DISTINCT CASE WHEN {numx('crash_count')} > 0 THEN lower(trim(process_name)) END) AS cr_processes"},
    "driver_errors_daily": {"raw": "device_driver_errors_daily_detail", "cols": ["computer_name", "load_date", "driver_id", "config_manager_error_code"], "local": "fleet_uniform",
                            "select": "count(*) AS de_rows, count(*) FILTER (WHERE " + numx("config_manager_error_code") + " > 0) AS de_error_rows, count(DISTINCT driver_id) AS de_drivers, "
                                      + ", ".join(f"count(*) FILTER (WHERE {numx('config_manager_error_code')} = {c}) AS de_code_{c}" for c in (10, 14, 22, 24, 28, 43))
                                      + ", count(*) FILTER (WHERE " + numx("config_manager_error_code") + " > 0 AND " + numx("config_manager_error_code") + " NOT IN (10, 14, 22, 24, 28, 43)) AS de_code_other"},
    "dhcp_daily": {"raw": "dhcp_interface_daily_detail", "cols": ["computer_name", "load_date", "interface_alias"], "local": "fleet_uniform",
                   "select": "count(*) AS dh_interfaces, count(*) FILTER (WHERE regexp_matches(lower(interface_alias), 'wi-?fi|wireless|wlan')) AS dh_wifi, "
                             "count(*) FILTER (WHERE regexp_matches(lower(interface_alias), 'ethernet|local area')) AS dh_ethernet"},
    "perf_event_daily": {"raw": "device_performance_event_daily_summary", "cols": ["computer_name", "load_date", "event_category", "event_match_count"], "local": "fleet_uniform",
                         "select": _pe_select()},
    "netadapter_daily": {"raw": "network_adapter_daily_detail", "cols": ["computer_name", "load_date", "adapter_name", "adapter_type", "adapter_speed"], "local": "fleet_uniform",
                         "select": f"count(*) AS na_adapters, count(*) FILTER (WHERE regexp_matches(lower(coalesce(adapter_type, '') || ' ' || coalesce(adapter_name, '')), 'wireless|airport|wi-?fi|wlan|802\\.11|inal')) AS na_wireless, "
                                   f"count(*) FILTER (WHERE regexp_matches(lower(adapter_type), 'ethernet|802\\.3')) AS na_ethernet, max({numx('adapter_speed')}) AS na_speed_max, "
                                   f"count(*) FILTER (WHERE {numx('adapter_speed')} IS NULL) AS na_speed_unknown"},
    "gpu_daily_tail": {"raw": "gpu_utilization_daily_detail", "cols": ["computer_name", "load_date", "gpu_index", "avg_utilization", "min_utilization", "max_utilization", "sample_count"], "local": None,
                       "select": f"count(*) AS gp_rows, count(DISTINCT gpu_index) AS gp_gpus, avg({numx('avg_utilization')}) AS gp_avg_mean, max({numx('max_utilization')}) AS gp_max_max, "
                                 f"min({numx('min_utilization')}) AS gp_min_min, sum({numx('sample_count')}) AS gp_samples"},
    "system_events_daily": {"raw": "system_events_daily_log", "cols": ["host", "day", "log_name", "level", "event_id", "n"], "local": "fleet_agg", "system": True,
                            "select": "sum(TRY_CAST(n AS BIGINT)) AS se_events, sum(TRY_CAST(n AS BIGINT)) FILTER (WHERE lower(level) = 'critical') AS se_critical, "
                                      "sum(TRY_CAST(n AS BIGINT)) FILTER (WHERE lower(level) = 'error') AS se_error, sum(TRY_CAST(n AS BIGINT)) FILTER (WHERE lower(level) = 'warning') AS se_warning, "
                                      "sum(TRY_CAST(n AS BIGINT)) FILTER (WHERE lower(log_name) = 'system') AS se_system, sum(TRY_CAST(n AS BIGINT)) FILTER (WHERE lower(log_name) LIKE '%storage%') AS se_storage, "
                                      "count(DISTINCT event_id) AS se_event_ids"},
}


def raw_root() -> Path:
    return K.ROOT / "data" / "raw" / "orion"


def out_root() -> Path:
    return K.ROOT / "data" / "features" / "backfill_vpn2_tables"


def week_files(spec: Dict[str, Any], week: str, e_root: Optional[Path] = None, local_root: Optional[Path] = None) -> List[str]:
    """The job E day files of the ISO week and the local whole-fleet file of the same week."""
    e_root, local_root = Path(e_root or raw_root() / "backfill_vpn2"), Path(local_root or raw_root())
    files = [str(p) for p in sorted((e_root / spec["raw"]).glob("20??-??-??.jsonl.gz")) if K.iso_week(date.fromisoformat(p.name[:10])) == week]
    if spec.get("local"):
        p = local_root / spec["raw"] / week / f"{spec['local']}.jsonl.gz"
        if p.is_file():
            files.append(str(p))
    return files


def week_query(spec: Dict[str, Any], files: List[str], missing_days: List[str]) -> str:
    cols = spec["cols"]
    types = ", ".join(f"'{c}': 'VARCHAR'" for c in cols)
    if spec.get("system"):
        name, day = "lower(trim(host))", "TRY_CAST(substr(day, 1, 10) AS DATE)"
    else:
        name, day = "lower(trim(computer_name))", "TRY_CAST(substr(load_date, 1, 10) AS DATE)"
    skip = f" AND {day} NOT IN ({', '.join('DATE ' + repr(d) for d in missing_days)})" if missing_days else ""
    return (f"SELECT name, date, {spec['select']} FROM (SELECT {name} AS name, {day} AS date, * FROM read_json({files}, format='newline_delimited', columns={{{types}}}, ignore_errors=true)) "
            f"WHERE name IS NOT NULL AND name != '' AND date IS NOT NULL{skip} GROUP BY name, date")


def build_raw_tables(log: Callable[..., None] = print, names: Optional[List[str]] = None, e_root: Optional[Path] = None, local_root: Optional[Path] = None, out: Optional[Path] = None) -> Dict[str, List[str]]:
    """One parquet per table and ISO week that does not exist yet."""
    import duckdb
    from ew.detectors.log import l0
    reg = l0.registry_groups()
    keys = set(reg["pc_key"])
    out = Path(out or out_root())
    con = duckdb.connect()
    done: Dict[str, List[str]] = {}
    weeks = [f"2026-W{w:02d}" for w in range(int(FIRST_WEEK[-2:]), int(LAST_WEEK[-2:]) + 1)]
    for name in names or list(SPECS):
        spec = SPECS[name]
        done[name] = []
        miss = sorted(KNOWN_MISSING.get(spec["raw"], {}))
        for wk in weeks:
            dest = out / name / f"{wk}.parquet"
            files = week_files(spec, wk, e_root, local_root)
            if dest.exists() or not files:
                continue
            df = con.execute(week_query(spec, files, miss)).df()
            if df.empty:
                continue
            mp = l0.names_to_pc_keys(df["name"].unique().tolist(), reg)
            df["pc_key"] = df["name"].map(mp.where(mp.isin(keys)))
            df = df.dropna(subset=["pc_key"]).drop(columns="name")
            df["date"] = pd.to_datetime(df["date"])
            num = [c for c in df.columns if c not in ("pc_key", "date")]
            df[num] = df[num].apply(pd.to_numeric, errors="coerce").astype("float64")
            df = df.groupby(["pc_key", "date"], as_index=False)[num].max()          # two names of one PC: the larger value (as the add-on builder)
            df["day"] = df["date"]
            df = df[["pc_key", "date", "day"] + num].sort_values(["pc_key", "date"], kind="mergesort").reset_index(drop=True)
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_name(dest.name + ".tmp")
            df.to_parquet(tmp, index=False, compression="zstd")
            tmp.replace(dest)
            done[name].append(wk)
            log(f"{name} {wk}: {len(df):,} PC-days from {len(files)} file(s)")
    con.close()
    return done


# ---------------------------------------------------------------------------------------------------------------- aggregate tables: repairs and the rank rule

TOP_VALUE_COLUMNS = ["metric_max", "metric_mean", "metric_sum"] + [f"metric_top{k}" for k in range(1, 11)]


def repair_top_process(df: pd.DataFrame) -> pd.DataFrame:
    """PC-days with the sentinel (metric_max exactly 99999.0 = -99999 read without its sign): the value columns become missing, `sentinel_day` = 1. n_rows, n_processes, n_categories stay."""
    d = df.copy()
    bad = d["metric_max"] == SENTINEL_VALUE
    d["sentinel_day"] = bad.astype("int64")
    for c in TOP_VALUE_COLUMNS:
        if c in d:
            d.loc[bad, c] = float("nan")
    return d


def slug(v: str, n: int = 28) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(v).lower()).strip("_")[:n] or "x"


def d3_names(table: str, extra_dir: Optional[Path] = None) -> List[str]:
    """The names the D3 aggregate of the table is split by, in its column order: applications from `app_<name>_crash` columns, event categories from `ev_<name>`."""
    import pyarrow.parquet as pq
    root = Path(extra_dir or K.ROOT / "data" / "store" / "fleet" / "extra")
    d = root / ("d3_app_perf_by_app__app_perf_by_app_daily" if table == "application_performance_daily_summary" else "d3_events__events_daily")
    files = sorted(d.glob("2026-W*.parquet"))
    if not files:
        return []
    cols = pq.ParquetFile(files[-1]).schema_arrow.names
    if table == "application_performance_daily_summary":
        return [c[len("app_"):-len("_crash")] for c in cols if c.startswith("app_") and c.endswith("_crash")]
    return [c[len("ev_"):] for c in cols if c.startswith("ev_")]


def top_names_of(table_dir: Path) -> List[str]:
    """The ranked names of the newest top_names_<run>.json of a job E table."""
    fs = sorted(Path(table_dir).glob("top_names_*.json"))
    if not fs:
        return []
    return [x["item"] for x in sorted(json.loads(fs[-1].read_text())["names"], key=lambda r: int(r["rank"]))]


def rank_columns_usable(table: str, e_names: List[str], d3: List[str]) -> Dict[str, Any]:
    """The top-N columns of the 24-27 Oct tail rank over those four days only: usable only when the ranked names are the D3 names in the same order."""
    mine = [slug(x) for x in e_names]
    k = len(mine)
    overlap = len(set(mine) & set(d3))
    same = bool(mine) and mine == d3[:k]
    return {"table": table, "e_top_names": len(mine), "d3_names": len(d3), "in_both": overlap, "same_names_same_order": same, "rank_columns_kept": same}


# ---------------------------------------------------------------------------------------------------------------- days that are far from their same-weekday neighbours

FLAG_SHARE = 0.25
# tables whose D3 aggregate counts other PCs than the raw/E rows (drivers: a subset of 2-22% of the PCs; system events: all PCs, the raw rows only the PCs that have events): not mixed into the day series
NO_D3_SERIES = {"device_drivers_daily_detail", "system_events_daily_log"}
MIN_NEIGHBOURS = 2


def day_flags(series: pd.DataFrame, share: float = FLAG_SHARE) -> pd.DataFrame:
    """series: table, day, pcs. A day is flagged when its PCs are more than `share` away from EACH of the same weekdays around it (up to two weeks before and two after, at least two present);
    `neighbours_median` is their median. Returns table, day, weekday, pcs, neighbours (their median), deviation_pct."""
    rows: List[Dict[str, Any]] = []
    for t, g in series.groupby("table"):
        s = g.assign(day=pd.to_datetime(g["day"])).groupby("day")["pcs"].max()
        for d, x in s.items():
            nb = [s.get(d + pd.Timedelta(days=k)) for k in (-14, -7, 7, 14)]
            nb = [v for v in nb if v is not None and v == v]
            if len(nb) < MIN_NEIGHBOURS:
                continue
            ref = float(pd.Series(nb).median())
            if ref > 0 and all(n > 0 and abs(x - n) / n > share for n in nb):          # far from EVERY neighbour: a day next to a flagged one is not flagged because of it
                rows.append({"table": t, "day": str(d.date()), "weekday": d.strftime("%a"), "pcs": int(x), "neighbours_median": int(ref), "deviation_pct": round(100 * (x - ref) / ref, 1)})
    return pd.DataFrame(rows, columns=["table", "day", "weekday", "pcs", "neighbours_median", "deviation_pct"])


def e_day_pcs(e_root: Optional[Path] = None) -> pd.DataFrame:
    """PCs per day of every job E / D2 / D-extension table from the pulled day files (a CSV aggregate has one row per PC-day)."""
    import duckdb
    e_root = Path(e_root or raw_root() / "backfill_vpn2")
    con = duckdb.connect()
    parts: List[pd.DataFrame] = []
    for d in sorted(p for p in e_root.iterdir() if p.is_dir() and not p.name.startswith("_") and p.name != "users"):
        js = sorted(str(p) for p in d.glob("20??-??-??.jsonl.gz"))
        cs = sorted(str(p) for p in d.glob("20??-??-??.csv.gz"))
        if js:
            col = "host" if d.name == "system_events_daily_log" else "computer_name"
            df = con.execute(f"SELECT regexp_extract(filename, '(\\d{{4}}-\\d{{2}}-\\d{{2}})', 1) AS day, count(DISTINCT lower(split_part({col}, '.', 1))) AS pcs "
                             f"FROM read_json({js}, format='newline_delimited', columns={{'{col}': 'VARCHAR'}}, filename=true, ignore_errors=true) GROUP BY 1").df()
        elif cs:
            df = pd.DataFrame([{"day": Path(p).name[:10], "pcs": con.execute(f"SELECT count(*) FROM read_csv('{p}', header=true, all_varchar=true)").fetchone()[0]} for p in cs])
        elif (d / "daily_counts.jsonl.gz").is_file():
            with gzip.open(d / "daily_counts.jsonl.gz", "rt", encoding="utf-8") as fh:
                rows = [json.loads(x) for x in fh if x.strip()]
            df = pd.DataFrame([{"day": r["day"], "pcs": int(float(r["pcs"]))} for r in rows])
        else:
            continue
        df.insert(0, "table", d.name)
        parts.append(df)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["table", "day", "pcs"])


def local_day_pcs(docs: Optional[Path] = None) -> pd.DataFrame:
    """PCs per day from the local copies: the raw days (VPN2_LOCAL_DAYS.csv; the hash-subset tables application performance and event details are left out, they are not whole fleet) and the D3
    aggregates (VPN2_LOCAL_AGG_DAYS.csv) for the tables that have them."""
    from ew.vpn import local_coverage as LC
    docs = Path(docs or K.ROOT / "docs" / "build_log")
    d = pd.read_csv(docs / "VPN2_LOCAL_DAYS.csv", dtype={"day": str})
    d = d[~d["table_name"].isin(["application_performance_daily_summary", "event_details_daily_log"])].rename(columns={"table_name": "table"})[["table", "day", "pcs"]]
    a = pd.read_csv(docs / "VPN2_LOCAL_AGG_DAYS.csv", dtype={"day": str})
    parts = [d]
    g = Path(K.ROOT / "data" / "raw" / "orion" / "backfill_vpn2" / "_checks" / "G_driver_daily_pcs.csv")
    if g.is_file():                                                  # check G: PCs per day of the driver table, 8 Jun - 10 Jul
        gd = pd.read_csv(g, dtype={"day": str})[["day", "pcs"]]
        gd.insert(0, "table", "device_drivers_daily_detail")
        parts.append(gd)
    for t, aggs in LC.STORE_AGG.items():
        if t in NO_D3_SERIES:
            continue
        x = a[a["agg"].isin(aggs)].groupby("day", as_index=False)["pcs"].max()
        x.insert(0, "table", t)
        parts.append(x)
    return pd.concat(parts, ignore_index=True)


def all_day_pcs(e_root: Optional[Path] = None, docs: Optional[Path] = None) -> pd.DataFrame:
    s = pd.concat([local_day_pcs(docs), e_day_pcs(e_root)], ignore_index=True)
    s["day"] = s["day"].astype(str).str[:10]
    return s.groupby(["table", "day"], as_index=False)["pcs"].max()
