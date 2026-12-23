"""Job E: whole-fleet back-fill of the Orion tables that are not whole fleet for every day 2026-04-11 .. 2026-10-27 (step 10c, written, not run).

Which days: for every table the days that no local form holds for the whole fleet (ew.vpn.local_coverage: the raw copies must have at least 95% of the source's PCs of the week, the D3 per-PC-day
aggregates of the store count as a local form, and a day with fewer than 80% of the usual PCs is missing). The list is docs/build_log/VPN2_MISSING_DAYS.json.

Three modes (SPECS):
  raw        the columns of the local copy (fleet_uniform pull), one jsonl.gz file per day, rows as the source has them (the style of job C). Used for every table whose local copy has about one row per PC and day,
             and for the days after the session-1 back-fill.
  aggregate  tables with several rows per PC and day (top processes, application performance, event details): an aggregate per PC per day computed IN BigQuery, one row per PC per day: counts, maxima,
             means, numbers of distinct items, and the fleet-wide top-N named items as counts (columns top1..topN; the names are written once per run to top_names_<run>.json). Numbers in text columns are parsed
             with the project's rule (ingest.parse_value as the SQL function pv, the text of the D3 pull). No free text and no user name is selected. One CSV per day (gzip), header host,day,<columns>.
  system     system events as the local fleet_agg copy: host, day, log_name, level, event_id, n (count), with the October filter; one jsonl.gz per day.
One query per table over the missing days (the load_date range first, so the scan shrinks with the days asked, then the exact days), rows split by day, one manifest row per day file with both hashes,
resumable (a finished table is skipped; a day with a finished file is not asked again; a finished query result is re-read for free), a table that fails does not stop the next. Order = expected value
(Wi-Fi signal, app crashes, top processes, driver errors first) and a table is pulled only if its size estimate + the spare fits the free disk.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ew.vpn import bq
from ew.vpn import core as K
from ew.vpn import estimates as E

E_FIELDS = ["table", "day", "file", "rows", "size_bytes", "sha256_gz", "sha256_plain_before_gzip", "verified", "bytes_scanned", "cost_usd", "query_job", "pulled_at", "notes"]
DAY_EXPR = "SUBSTR(CAST(load_date AS STRING), 1, 10)"
WIN = "load_date >= @lo AND load_date < @hi"          # a plain range on load_date first (the scan of the 10b dry runs shrank with the days asked), then the exact days
LOG_FILTER = "level IN ('Critical', 'Error', 'Warning') AND (log_name IN ('System', 'Application') OR log_name LIKE '%Storage%' OR log_name LIKE '%Kernel%')"      # the October pull's filter
MISSING_SENTINELS = ["", "[no results]", "n/a", "nan", "no data", "none", "null", "-99999", "-99999.0"]            # configs/data.yaml ingest._MISSING; 10g: + the source's own -99999 for 'no reading' (the rule has no sign, it was read as 99999 in top_process_metric_daily_detail)

# (column, SQL expression over the cleaned base columns, meaning in plain words)
Metric = Tuple[str, str, str]

SPECS: Dict[str, Dict[str, Any]] = {
    # ---- R: the columns of the local copy (fleet_uniform pull), one jsonl.gz per day, rows as they are in the source (jobs C style) ----
    "wireless_network_daily_detail": {"rank": 1, "mode": "raw", "pull": "fleet_uniform", "why": "Wi-Fi signal and network name (weak issue: Wi-Fi)"},
    "application_crash_daily_log": {"rank": 2, "mode": "raw", "pull": "fleet_uniform", "why": "crashes per process (Crash / blue screen, Slow)"},
    # ---- A: aggregate per PC and day computed in BigQuery (multi-row tables): counts, maxima, means, distinct counts, fleet-wide top-N items as counts ----
    "top_process_metric_daily_detail": {
        "rank": 3, "mode": "aggregate", "range": "all", "why": "top processes by CPU kernel time (Slow, Freezing); the whole range in ONE definition (raw copy would be 2.9 GB)",
        "base": "SELECT {host} AS host, {day} AS d, LOWER(TRIM(CAST(metric_category AS STRING))) AS cat, LOWER(TRIM(CAST(process_name AS STRING))) AS item, pv(CAST(metric AS STRING)) AS m FROM `{ds}.{table}` WHERE computer_name IS NOT NULL AND {win} AND {day} IN UNNEST(@days)",
        "metrics": [("n_rows", "COUNT(*)", "top-process records of the PC that day"),
                    ("n_processes", "COUNT(DISTINCT item)", "different processes listed"),
                    ("n_categories", "COUNT(DISTINCT cat)", "different metric categories listed (the local copy has one: average CPU kernel time)"),
                    ("metric_max", "MAX(m)", "largest value among the listed processes (percent of CPU)"),
                    ("metric_mean", "AVG(m)", "mean value"),
                    ("metric_sum", "SUM(m)", "sum of the values")],
        "top": {"key": "item", "weight": "m", "n": 10, "prefix": "metric_top", "meaning": "value that day of the k-th largest process of the whole fleet (by total over the pulled days)"}},
    "device_driver_errors_daily_detail": {"rank": 4, "mode": "raw", "pull": "fleet_uniform", "why": "driver errors (Driver reinstall, Boot, Crash)"},
    "dhcp_interface_daily_detail": {"rank": 5, "mode": "raw", "pull": "fleet_uniform", "why": "network interfaces and DHCP lease (Wi-Fi, outages)"},
    "device_performance_event_daily_summary": {"rank": 6, "mode": "raw", "pull": "fleet_uniform", "why": "performance events by category: every category (the core readings of the store hold the total and four categories)"},
    "device_daily_detail": {"rank": 7, "mode": "raw", "pull": "fleet_uniform", "why": "device facts (the 22 columns of the local copy); the days D3 device_extra and the core readings do not hold"},
    "network_adapter_daily_detail": {"rank": 8, "mode": "raw", "pull": "fleet_uniform", "why": "adapter type and speed (D3 netadapter_daily holds counts by maker to 23 Oct)"},
    # ---- gpu: no raw copy anywhere; D3 gpu_daily holds it from 16 Apr to 23 Oct; the days after: the columns the source has, rows as they are ----
    "gpu_utilization_daily_detail": {"rank": 9, "mode": "raw", "cols": ["computer_name", "load_date", "gpu_index", "gpu_name", "avg_utilization", "min_utilization", "max_utilization", "sample_count"],
                                     "why": "graphics load; D3 gpu_daily holds 16 Apr - 23 Oct (columns proposed: the numeric readings, the adapter number and name; no time-period text)"},
    "application_performance_daily_summary": {
        "rank": 10, "mode": "aggregate", "why": "per-application crashes, CPU and memory; D3 app_perf holds the days to 23 Oct (this adds the top-10 applications)",
        "base": "SELECT {host} AS host, {day} AS d, LOWER(TRIM(CAST(application_name AS STRING))) AS item, LOWER(TRIM(CAST(metric_name AS STRING))) AS metric, pv(CAST(metric_value AS STRING)) AS v FROM `{ds}.{table}` WHERE computer_name IS NOT NULL AND {win} AND {day} IN UNNEST(@days)",
        "metrics": [("n_rows", "COUNT(*)", "application metric records"), ("n_apps", "COUNT(DISTINCT item)", "different applications"),
                    ("crashes_sum", "SUM(IF(metric LIKE '%crash%', v, NULL))", "application crashes that day"), ("crashes_max_app", "MAX(IF(metric LIKE '%crash%', v, NULL))", "crashes of the application that crashed most"),
                    ("cpu_max", "MAX(IF(metric LIKE '%cpu%', v, NULL))", "highest average CPU of an application"), ("cpu_mean", "AVG(IF(metric LIKE '%cpu%', v, NULL))", "mean of the applications' average CPU"),
                    ("mem_max", "MAX(IF(metric LIKE '%memory%', v, NULL))", "highest average memory of an application"), ("mem_mean", "AVG(IF(metric LIKE '%memory%', v, NULL))", "mean of the applications' average memory")],
        "top": {"key": "item", "weight": "IF(metric LIKE '%crash%', v, 0)", "n": 10, "prefix": "crashes_top", "meaning": "crashes that day of the k-th most crashing application of the whole fleet"}},
    "event_details_daily_log": {
        "rank": 11, "mode": "aggregate", "why": "performance event details by category; D3 events_daily holds the days to 23 Oct (raw copy would be 2.3 GB for 4 days)",
        "base": "SELECT {host} AS host, {day} AS d, LOWER(TRIM(CAST(event_category AS STRING))) AS item FROM `{ds}.{table}` WHERE computer_name IS NOT NULL AND {win} AND {day} IN UNNEST(@days)",
        "metrics": [("n_rows", "COUNT(*)", "detailed event records of the PC that day"), ("n_categories", "COUNT(DISTINCT item)", "different event categories")],
        "top": {"key": "item", "weight": "1", "n": 12, "prefix": "events_top", "meaning": "records that day of the k-th most frequent event category of the whole fleet"}},
    # ---- S: system events as the local fleet_agg copy: one row per PC, day, log, level, event number with a count ----
    "system_events_daily_log": {"rank": 12, "mode": "system", "why": "Critical, Error and Warning events of the System and Storage logs; D3 system_events_daily holds the days to 23 Oct"},
    "battery_daily_detail": {"rank": 13, "mode": "raw", "pull": "fleet_uniform", "why": "battery health: the days after the session-1 back-fill (22-27 Oct)"},
    "hygiene_checks_daily_summary": {"rank": 14, "mode": "raw", "pull": "fleet_uniform", "why": "disk SMART and failure counts: the days after the session-1 back-fill (22-27 Oct)"},
    "device_performance_daily_summary": {"rank": 15, "mode": "raw", "pull": "fleet_uniform", "why": "CPU, memory and performance score: the days after the session-1 back-fill"},
}
ORDER = sorted(SPECS, key=lambda t: SPECS[t]["rank"])


# The parse rule, written once: the SQL function and its pure-Python twin are built from these patterns (configs/data.yaml `_NUM`, `_RANGE`; ingest.parse_value of the October code).
NUM_PATTERN = r"\d+(?:\.\d+)?"
RANGE_PATTERN = r"^\d+(?:\.\d+)?\s*-\s*\d+(?:\.\d+)?$"
RANGE_LEFT, RANGE_RIGHT = r"^(\d+(?:\.\d+)?)\s*-", r"-\s*(\d+(?:\.\d+)?)$"
SCI_PATTERN = r"^\d+(?:\.\d+)?[eE][+-]?\d+$"      # 10e: the ONE addition - a number written in scientific notation (what CAST(<FLOAT64> AS STRING) gives below 1e-4 or from 1e15) is read as that number


def pv_function(sentinels: Optional[List[str]] = None) -> str:
    """ingest.parse_value as a BigQuery temporary function (the text of the D3 pull): sentinels and errors -> NULL, 'less than X' -> X / 2, 'a-b' -> the midpoint, units dropped.
    It takes a STRING; the generated queries call it as pv(CAST(<column> AS STRING)) so a column of any type works (10e: top_process_metric_daily_detail.metric is FLOAT64 and
    application_performance_daily_summary.metric_value is INT64 in the source). A number cast to text is read back exactly: '12.5' -> 12.5, '12' -> 12, '1e-05' -> 1e-05 (the scientific branch)."""
    sent = ", ".join("'" + m + "'" for m in sorted(sentinels or MISSING_SENTINELS))
    ws = " \\t\\r\\n"
    t, lo = f"TRIM(v, '{ws}')", f"LOWER(TRIM(v, '{ws}'))"
    return f"""
CREATE TEMP FUNCTION pv(v STRING) RETURNS FLOAT64 AS (
  CASE
    WHEN v IS NULL THEN NULL
    WHEN {lo} IN ({sent}) OR STARTS_WITH({lo}, 'not available') OR STRPOS({lo}, 'error') > 0 THEN NULL
    WHEN STARTS_WITH({lo}, 'less than') THEN SAFE_CAST(REGEXP_EXTRACT({t}, r'{NUM_PATTERN}') AS FLOAT64) / 2
    WHEN REGEXP_CONTAINS({t}, r'{SCI_PATTERN}') THEN SAFE_CAST({t} AS FLOAT64)
    WHEN REGEXP_CONTAINS({t}, r'{RANGE_PATTERN}')
      THEN (SAFE_CAST(REGEXP_EXTRACT({t}, r'{RANGE_LEFT}') AS FLOAT64)
            + SAFE_CAST(REGEXP_EXTRACT({t}, r'{RANGE_RIGHT}') AS FLOAT64)) / 2
    ELSE SAFE_CAST(REGEXP_EXTRACT({t}, r'{NUM_PATTERN}') AS FLOAT64) END);
"""


def parse_rule(raw: Any, sentinels: Optional[List[str]] = None) -> Optional[float]:
    """The pure-Python twin of pv(CAST(<column> AS STRING)), same branches in the same order. A number goes through its text form (what the cast gives) and comes out equal to itself
    (the project's parse_value returns float(raw) for a number); a text is parsed by the rule. Signs are not read (the text rule of the project has none)."""
    import re
    if raw is None:
        return None
    if isinstance(raw, bool):
        raw = int(raw)
    if isinstance(raw, float) and raw != raw:
        return None
    v = repr(raw) if isinstance(raw, (int, float)) else str(raw)
    t, low = v.strip(" \t\r\n"), v.strip(" \t\r\n").lower()
    if low in set(sentinels or MISSING_SENTINELS) or low.startswith("not available") or "error" in low:
        return None
    if low.startswith("less than"):
        m = re.search(NUM_PATTERN, t)
        return float(m.group()) / 2 if m else None
    if re.search(SCI_PATTERN, t):
        return float(t)
    if re.search(RANGE_PATTERN, t):
        return (float(re.search(RANGE_LEFT, t).group(1)) + float(re.search(RANGE_RIGHT, t).group(1))) / 2
    m = re.search(NUM_PATTERN, t)
    return float(m.group()) if m else None


def columns_of(table: str) -> List[str]:
    """The result columns after host and day: the metrics, then the top-N columns."""
    sp = SPECS[table]
    cols = [m[0] for m in sp.get("metrics", [])]
    if sp.get("top"):
        cols += [f"{sp['top']['prefix']}{k}" for k in range(1, sp["top"]["n"] + 1)]
    return cols


def sql_aggregate(ds: str, table: str, host: str) -> str:
    """The aggregate query of an `aggregate` table: one row per PC per day (tag D, payload = JSON of the columns) and, with a top-N, the names of the top items once (tag T)."""
    sp = SPECS[table]
    base = sp["base"].format(host=host, day=DAY_EXPR, win=WIN, ds=ds, table=table)
    metrics = ",\n    ".join(f"{expr} AS {name}" for name, expr, _ in sp["metrics"])
    top = sp.get("top")
    if top:
        k, w, n, pre = top["key"], top["weight"], top["n"], top["prefix"]
        tops = ",\n    ".join(f"SUM(IF(rk = {i}, {w}, 0)) AS {pre}{i}" for i in range(1, n + 1))
        body = f"""r AS ({base}),
topn AS (
  SELECT {k} AS item, SUM({w}) AS total, ROW_NUMBER() OVER (ORDER BY SUM({w}) DESC, {k}) AS rk
  FROM r WHERE {k} IS NOT NULL GROUP BY {k}
  QUALIFY ROW_NUMBER() OVER (ORDER BY SUM({w}) DESC, {k}) <= {n}
),
rj AS (SELECT r.*, topn.rk FROM r LEFT JOIN topn ON r.{k} = topn.item),
agg AS (
  SELECT host, d,
    {metrics},
    {tops}
  FROM rj GROUP BY host, d
)"""
    else:
        body = f"""r AS ({base}),
agg AS (
  SELECT host, d,
    {metrics}
  FROM r GROUP BY host, d
)"""
    cols = columns_of(table)
    payload = ", ".join(f"{c} AS {c}" for c in cols)          # explicit field names: the JSON keys are the column names
    union_top = "\nUNION ALL\nSELECT 'T', CAST(rk AS STRING), item, CAST(total AS STRING) FROM topn" if top else ""
    return f"""{pv_function()}
WITH {body}
SELECT 'D' AS tag, host AS c1, d AS c2, TO_JSON_STRING(STRUCT({payload})) AS c3 FROM agg{union_top}"""


def sql_raw(ds: str, table: str, cols: List[str]) -> str:
    return f"SELECT {', '.join(cols)} FROM `{ds}.{table}` WHERE computer_name IS NOT NULL AND {WIN} AND {DAY_EXPR} IN UNNEST(@days)"


def sql_system(ds: str, host: str, table: str = "system_events_daily_log") -> str:
    """System events as the local fleet_agg copy (fleet_agg.py of 23 Oct: the October filter narrowed to the System log's Critical/Error/Warning and the Storage-ClassPnP errors)."""
    groups = ("((log_name = 'System' AND level IN ('Critical', 'Error', 'Warning')) "
              "OR (log_name = 'Microsoft-Windows-Storage-ClassPnP/Operational' AND level = 'Error'))")
    return (f"SELECT {host} AS host, {DAY_EXPR} AS day, log_name, level, event_id, COUNT(*) AS n FROM `{ds}.{table}` "
            f"WHERE computer_name IS NOT NULL AND {WIN} AND {DAY_EXPR} IN UNNEST(@days) AND {LOG_FILTER} AND {groups} GROUP BY host, day, log_name, level, event_id")


def all_days() -> List[str]:
    cfg = K.settings()["wholefleet"]
    return [str(x) for x in K.days_between(cfg["from_day"], cfg["to_day"])]


def missing_days(table: str, path: Optional[Path] = None) -> List[str]:
    """The days to pull, from docs/build_log/VPN2_MISSING_DAYS.json (written by ew.vpn.local_coverage); every day of the range for a table with range 'all' (one definition for the whole series)
    and when the file is not there."""
    if SPECS.get(table, {}).get("range") == "all":
        return all_days()
    p = path or K.ROOT / K.settings()["wholefleet"]["missing_days_file"]
    if p.is_file():
        d = json.loads(p.read_text())
        if table in d:
            return list(d[table])
    return all_days()


def pending_days(table: str, root: Optional[Path] = None) -> List[str]:
    """The days job E would ask for now: the missing days minus those with a finished day file (a finished table has none left to ask)."""
    ext = "csv.gz" if SPECS[table]["mode"] == "aggregate" else "jsonl.gz"
    return [d for d in missing_days(table) if not (Path(root or out_root()) / table / f"{d}.{ext}").exists()]


def done_tables(root: Optional[Path] = None) -> List[str]:
    """Tables job E has finished (`tables/<t>/done` in its state file), in the order of the run."""
    p = Path(root or out_root()) / "_state_wholefleet_E.json"
    st = json.loads(p.read_text()).get("tables", {}) if p.exists() else {}
    return [t for t in ORDER if st.get(t, {}).get("done")]


def reset_table(table: str, folder: str, root: Optional[Path] = None) -> Dict[str, Any]:
    """Put one job E table back to 'not pulled' so the next run pulls it again (step 10h). Nothing is deleted:
      - every file in <root>/<table>/ (the day files and the top_names JSON) moves to <root>/_superseded/<folder>/ (the folder must not exist);
      - copies of _state_wholefleet_E.json and MANIFEST_wholefleet_E.csv as they were are saved there as *.before;
      - only this table's entries change: `tables/<table>` and the finished query job `jobs/E:<table>` are removed from the state file (a left-over job id would re-attach to the OLD query and its
        result), and its rows are removed from the manifest. Every other table, job and row stays byte for byte as it was (the state is rewritten as the same JSON, the manifest keeps its header and order).
    Returns the counts."""
    import os
    import shutil
    root = Path(root or out_root())
    dest = root / "_superseded" / folder
    if dest.exists():
        raise SystemExit(f"{dest} exists: refusing to overwrite")
    state_p, man_p, tdir = root / "_state_wholefleet_E.json", root / "MANIFEST_wholefleet_E.csv", root / table
    state = json.loads(state_p.read_text())
    with open(man_p, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        fields, rows = list(rd.fieldnames or []), list(rd)
    dest.mkdir(parents=True)
    shutil.copy2(state_p, dest / (state_p.name + ".before"))
    shutil.copy2(man_p, dest / (man_p.name + ".before"))
    files = sorted(p for p in tdir.iterdir() if p.is_file()) if tdir.is_dir() else []
    for p in files:
        shutil.move(str(p), str(dest / p.name))
    state.get("tables", {}).pop(table, None)
    state.get("jobs", {}).pop(f"E:{table}", None)
    keep = [r for r in rows if r["table"] != table]
    tmp = state_p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, default=str))
    os.replace(tmp, state_p)
    tmp = man_p.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(keep)
    os.replace(tmp, man_p)
    return {"files_moved": len(files), "manifest_rows_removed": len(rows) - len(keep), "manifest_rows_kept": len(keep), "destination": str(dest)}


class SystemRouter:
    """Rows of the system-events aggregate -> one jsonl.gz per day (key `day`), as the raw DayRouter does by load_date."""

    def __init__(self, job: K.Job, table: str, root: Path):
        from ew.vpn.backfill import DayRouter

        class _R(DayRouter):
            def add(self_, row: Dict[str, Any]) -> None:      # noqa: N805
                day = str(row.get("day"))[:10]
                w = self_.w.get(day)
                if w is None:
                    w = self_.w[day] = K.GzWriter(self_.dir / f"{day}.jsonl.gz")
                w.write(json.dumps(row, default=str) + "\n")
                self_.n += 1
        self._r = _R(job, table, root)
        self.n = 0

    def add(self, row: Dict[str, Any]) -> None:
        self._r.add(row)
        self.n = self._r.n

    def abort(self) -> None:
        self._r.abort()

    def close(self, billed: int, job_id: str, usd_per_tb: float) -> Dict[str, int]:
        return self._r.close(billed, job_id, usd_per_tb)


class CsvDayRouter:
    """Aggregate rows -> one gzip CSV per day (header host,day,<columns>), files finished together at the end of the stream; the top names are collected for top_names.json."""

    def __init__(self, job: K.Job, table: str, root: Path, columns: List[str]):
        self.job, self.table, self.dir, self.columns = job, table, root / table, columns
        self.w: Dict[str, K.GzWriter] = {}
        self.n = 0
        self.names: List[Dict[str, Any]] = []
        for p in self.dir.glob("*.csv.gz.partial"):
            p.unlink()

    def _line(self, values: List[Any]) -> str:
        b = io.StringIO()
        csv.writer(b, lineterminator="\n").writerow(values)
        return b.getvalue()

    def add(self, row: Dict[str, Any]) -> None:
        if row["tag"] == "T":
            self.names.append({"rank": int(row["c1"]), "item": row["c2"], "total": float(row["c3"] or 0)})
            return
        day = str(row["c2"])
        w = self.w.get(day)
        if w is None:
            w = self.w[day] = K.GzWriter(self.dir / f"{day}.csv.gz")
            w.write(self._line(["host", "day"] + self.columns))
        payload = json.loads(row["c3"])
        w.write(self._line([row["c1"], day] + [("" if payload.get(c) is None else (round(payload[c], 4) if isinstance(payload[c], float) else payload[c])) for c in self.columns]))
        self.n += 1

    def abort(self) -> None:
        for w in self.w.values():
            w.abort()

    def close(self, billed: int, job_id: str, usd_per_tb: float) -> Dict[str, int]:
        res = {}
        total = max(1, sum(w.rows - 1 for w in self.w.values()))
        for day, w in sorted(self.w.items()):
            rows = w.rows - 1
            r = w.close()
            self.job.manifest_add({"table": self.table, "day": day, "file": f"{self.table}/{day}.csv.gz", **{**r, "rows": rows}, "bytes_scanned": int(billed * rows / total),
                                   "cost_usd": round(billed * rows / total / 1e12 * usd_per_tb, 4), "query_job": job_id[:12], "pulled_at": K.now(),
                                   "notes": "aggregate per PC per day computed in BigQuery; scan cost split by row share"})
            res[day] = rows
        if self.names:
            days = sorted(self.w)
            (self.dir / f"top_names_{self.job.run_tag}.json").write_text(json.dumps({"days": [days[0], days[-1]], "names": sorted(self.names, key=lambda x: x["rank"])}, indent=1))
        return res


def out_root() -> Path:
    return K.ROOT / "data" / "raw" / "orion" / "backfill_vpn2"


def estimate_gb(table: str, days: List[str], pcs_per_day: float, csv_bytes_per_row: Optional[float] = None) -> Dict[str, float]:
    """Rows and compressed GB of the missing days: PCs per day x days (aggregate: one row per PC-day, bytes from the measured CSV rate; raw: the local copy's rate per row)."""
    sp = SPECS[table]
    if sp["mode"] == "aggregate":
        rows = len(days) * pcs_per_day
        bpr = csv_bytes_per_row or (8 + 0.9 * len(columns_of(table)))
        return {"rows": rows, "gb": rows * bpr / 1e9}
    if sp["mode"] == "system":
        r = E.local_rate(table, "fleet_agg")
        return {"rows": len(days) * r["rows_per_day"], "gb": len(days) * r["rows_per_day"] * r["bytes_per_row"] / 1e9}
    if "cols" in sp:
        return {"rows": len(days) * pcs_per_day * 1.2, "gb": len(days) * pcs_per_day * 1.2 * 14.0 / 1e9}
    r = E.local_rate(table, sp["pull"])
    return {"rows": len(days) * r["rows_per_day"], "gb": len(days) * r["rows_per_day"] * r["bytes_per_row"] / 1e9}


def run(sess: Optional[bq.Session] = None, free_gb: Optional[float] = None, tables: Optional[List[str]] = None, root: Optional[Path] = None, pcs_per_day: float = 380_000.0) -> Dict[str, Any]:
    """Pull the tables in order of value. A table is skipped when it has no missing day, or when its estimate + the spare does not fit; the status says which and why."""
    cfg = K.settings()
    job = K.Job("wholefleet_E", Path(root or out_root()), E_FIELDS)
    sess = sess or bq.Session(job)
    ds, host, usd = bq.dataset(), bq.host_expr(), float(cfg["bigquery"]["usd_per_tb"])
    spare = float(cfg["spare_gb"])
    free = K.free_gb() if free_gb is None else free_gb
    pulled, skipped, failed = [], {}, {}
    for t in [x for x in ORDER if not tables or x in tables]:
        if job.load_state().get("tables", {}).get(t, {}).get("done"):
            pulled.append(t)
            continue
        days = pending_days(t, root)
        if not days:
            skipped[t] = "no missing day"
            continue
        est = estimate_gb(t, days, pcs_per_day)
        free_now = K.free_gb() if free_gb is None else free
        if est["gb"] + spare > free_now:
            skipped[t] = f"does not fit: {est['gb']:.2f} GB + {spare:.0f} GB spare > {free_now:.1f} GB free"
            job.log(f"{t}: {skipped[t]}")
            continue
        try:
            sp = SPECS[t]
            if sp["mode"] == "aggregate":
                sql, cols = sql_aggregate(ds, t, host), columns_of(t)
            elif sp["mode"] == "system":
                sql, cols = sql_system(ds, host, t), ["host", "day", "log_name", "level", "event_id", "n"]
            else:
                cols = sp.get("cols") or E.local_columns(t, sp["pull"])
                sql = sql_raw(ds, t, cols)
            params = bq.scalars(lo=min(days), hi=str(date.fromisoformat(max(days)) + timedelta(days=1))) + bq.arrays(days=days)
            name = f"E:{t}"
            nb = sess.dry(sql, params, name)
            j = sess.start(sql, params, name, nb)
            sess.finish(j, name, nb)
            if sp["mode"] == "aggregate":
                rt: Any = CsvDayRouter(job, t, out_root() if root is None else Path(root), cols)
            elif sp["mode"] == "system":
                rt = SystemRouter(job, t, out_root() if root is None else Path(root))
            else:
                from ew.vpn.backfill import DayRouter
                rt = DayRouter(job, t, out_root() if root is None else Path(root))
            try:
                for batch in sess.batches(j):
                    for r in batch:
                        rt.add(r)
                    job.check_disk()
                res = rt.close(j.total_bytes_billed or 0, j.job_id, usd)
            except BaseException:
                rt.abort()
                raise
            job.update_state(f"tables/{t}", {"done": True, "rows": rt.n, "days_asked": len(days), "days_with_rows": len(res), "days_without_rows": [d for d in days if d not in res], "finished": K.now()})
            job.log(f"{t}: {rt.n:,} rows on {len(res)} of {len(days)} days asked; free {K.free_gb():.1f} GB")
            pulled.append(t)
        except bq.NeedApproval as e:
            failed[t] = str(e)
            job.log(f"{t}: {e}")
        except SystemExit:
            raise
        except Exception as e:      # noqa: BLE001  one failing table must not stop the next
            failed[t] = K.scrub_error(f"{type(e).__name__}: {str(e)[:300]}")
            job.log(f"{t}: FAILED {failed[t]}")
    state = "failed" if failed else ("done" if pulled else "skipped")
    K.set_status("wholefleet_E", {"state": state, "pulled": pulled, "skipped": skipped, "failed": failed})
    return {"state": state, "pulled": pulled, "skipped": skipped, "failed": failed}


# ---------------------------------------------------------------------------------------------------------------- G: PCs per day of the driver table

G_FIELDS = ["day", "pcs", "name_rows", "pc_names"]


def sql_g(ds: str, host: str, table: str) -> str:
    """Counts only: PCs, rows and (PC, driver) pairs per day of the driver table, to tell a real fall in driver changes (21-30 Jun) from a gap in the source: if the PCs per day stay at the usual
    level the table was loaded as usual."""
    return (f"SELECT {DAY_EXPR} AS day, COUNT(DISTINCT {host}) AS pcs, COUNT(*) AS name_rows, COUNT(DISTINCT CONCAT({host}, '|', IFNULL(driver_name, ''))) AS pc_names "
            f"FROM `{ds}.{table}` WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi GROUP BY day ORDER BY day")


def run_g(sess: Optional[bq.Session] = None) -> Dict[str, Any]:
    cfg = K.settings()
    g = cfg["g_driver_daily"]
    job = K.Job("check_G", out_root(), G_FIELDS)
    out = out_root() / "_checks" / "G_driver_daily_pcs.csv"
    if out.exists():
        return {"state": "done", "failed": {}}
    sess = sess or bq.Session(job)
    try:
        hi = str(date.fromisoformat(g["to_day"]) + timedelta(days=1))
        rows = sess.small(sql_g(bq.dataset(), bq.host_expr(), g["table"]), bq.scalars(lo=g["from_day"], hi=hi), "G:driver_daily_pcs")
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, G_FIELDS)
            w.writeheader()
            for r in rows or []:
                w.writerow({k: r.get(k, "") for k in G_FIELDS})
        K.set_status("check_G", {"state": "done", "rows": len(rows or [])})
        return {"state": "done", "failed": {}}
    except bq.NeedApproval as e:
        K.set_status("check_G", {"state": "failed", "failed": str(e)})
        return {"state": "failed", "failed": {"G": str(e)}}
    except SystemExit:
        raise
    except Exception as e:      # noqa: BLE001
        msg = K.scrub_error(f"{type(e).__name__}: {str(e)[:300]}")
        K.set_status("check_G", {"state": "failed", "failed": msg})
        return {"state": "failed", "failed": {"G": msg}}
