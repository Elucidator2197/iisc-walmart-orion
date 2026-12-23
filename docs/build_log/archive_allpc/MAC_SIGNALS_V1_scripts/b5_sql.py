"""SQL builders for Part B (Mac coverage of Orion fields) and the reading of their result files. Everything here builds text or reads small aggregate files; nothing runs a query by itself.

Range of the brief: 2026-04-01 .. 2026-10-28 (counts only).

Device class: the rule of the earlier Mac check (docs/build_log/mac_bigquery_check.md, check 1): a short host name is a Mac when, on any day of the range, a row of the device table
has a macOS operating system / Apple manufacturer / Mac chassis, and it never has a Windows row. HOST and DAY are the pulls' own expressions.

One pass per table. The table is read once, joined to the Mac hosts, collapsed to (host, day), then grouped with GROUPING SETS ((host), (day), ()) so that three things come out of the same scan:
  kind 'host': one row per Mac with the number of days with a usable value per field   -> Macs with values, days per Mac (quartiles)
  kind 'day' : one row per day with the number of Macs with a usable value per field   -> daily coverage
  kind 'all' : one row with the usable and total row counts                             -> fill rate
A value is usable when it is not NULL and not a missing marker of the source (No Results, Sensor Error, Not Collected, N/A, TSE-Error ..., -99999).
"""

from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

RANGE = ("2026-04-01", "2026-10-28")
HOST = "LOWER(SPLIT(computer_name, '.')[OFFSET(0)])"
DAY = "SUBSTR(CAST(load_date AS STRING), 1, 10)"
MAC_ROW = ("(LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%' "
           "OR LOWER(IFNULL(manufacturer, '')) = 'apple' OR REGEXP_CONTAINS(IFNULL(chassis_type, ''), r'^(Mac|MacBook)'))")
WIN_ROW = "LOWER(IFNULL(operating_system, '')) LIKE 'windows%'"

MARKERS = ("", "[no results]", "no results", "n/a", "na", "nan", "no data", "none", "null", "-99999", "-99999.0", "99999", "not collected", "sensor error", "not available", "unknown", "not provided")
MARKER_SQL = ", ".join(f"'{m}'" for m in MARKERS)

ADMIN = {"computer_name", "computer_id", "load_date", "dataproc_processed_ts", "tanium_collected_ts"}


def day_range(a: str, b: str) -> str:
    hi = (dt.date.fromisoformat(b) + dt.timedelta(days=1)).isoformat()
    return f"load_date >= '{a}' AND load_date < '{hi}'"


def day_list(days: Sequence[str]) -> str:
    return "load_date IN (" + ", ".join(f"'{d}'" for d in days) + ")"


def usable(col: str, dtype: str = "") -> str:
    """Type-agnostic: the declared type of a view column can differ from the type the query sees (the view's schema is cached), so every value is read as text:
    usable = not NULL and not a missing marker (-99999 and 99999 are in the marker list, as text)."""
    c = f"`{col}`"
    t = f"LOWER(TRIM(CAST({c} AS STRING)))"
    return f"({c} IS NOT NULL AND {t} NOT IN ({MARKER_SQL}) AND NOT STARTS_WITH({t}, 'tse-error') AND NOT STARTS_WITH({t}, 'sensor error') AND NOT STARTS_WITH({t}, 'not available'))"


def mac_hosts_cte(ds: str, a: str = RANGE[0], b: str = RANGE[1]) -> str:
    return f"""devrows AS (
  SELECT {HOST} AS host, {MAC_ROW} AS is_mac, {WIN_ROW} AS is_win
  FROM `{ds}.device_daily_detail` WHERE computer_name IS NOT NULL AND {day_range(a, b)}
),
dev AS (SELECT host FROM devrows GROUP BY host HAVING LOGICAL_OR(is_mac) AND NOT LOGICAL_OR(is_win))"""


def coverage_sql(ds: str, table: str, cols: Sequence[Tuple[str, str]], where_days: str) -> Tuple[str, List[str]]:
    """One-pass coverage query for the (column, type) fields of `table` over the days selected by `where_days`. Returns (sql, expected result columns).
    Result columns: kind, dkey, n_groups, rows_n, hostdays, then for each field j: x{j}, q1_{j}, q2_{j}, q3_{j} (see the module text)."""
    n = len(cols)
    flags = ", ".join(f"{usable(c, t)} AS f{j}" for j, (c, t) in enumerate(cols))
    us = ", ".join(f"COUNTIF(f{j}) AS u{j}" for j in range(n))
    gs_cols = ", ".join(f"COUNTIF(u{j} > 0) AS d{j}, SUM(u{j}) AS r{j}" for j in range(n))
    sel = []
    for j in range(n):
        sel.append(f"CASE kind WHEN 'host' THEN COUNTIF(d{j} > 0) WHEN 'day' THEN MAX(d{j}) ELSE MAX(r{j}) END AS x{j}")
        for q, k in ((1, "q1"), (2, "q2"), (3, "q3")):
            sel.append(f"IF(kind = 'host', APPROX_QUANTILES(IF(d{j} > 0, d{j}, NULL), 4)[SAFE_OFFSET({q})], NULL) AS {k}_{j}")
    sql = f"""WITH {mac_hosts_cte(ds)},
t AS (
  SELECT {HOST} AS host, {DAY} AS day, {flags}
  FROM `{ds}.{table}` WHERE computer_name IS NOT NULL AND {where_days}
),
hd AS (
  SELECT t.host AS host, t.day AS day, COUNT(*) AS n, {us}
  FROM t JOIN dev ON t.host = dev.host GROUP BY t.host, t.day
),
gs AS (
  SELECT host, day, GROUPING(host) AS gh, GROUPING(day) AS gd, SUM(n) AS n, COUNT(*) AS hd_n, {gs_cols}
  FROM hd GROUP BY GROUPING SETS ((host), (day), ())
)
SELECT kind, dkey, COUNT(*) AS n_groups, SUM(n) AS rows_n, SUM(hd_n) AS hostdays, {", ".join(sel)}
FROM (SELECT *, IF(gh = 0 AND gd = 1, 'host', IF(gh = 1 AND gd = 0, 'day', 'all')) AS kind, IF(gh = 1 AND gd = 0, day, '') AS dkey FROM gs)
GROUP BY kind, dkey"""
    expect = ["kind", "dkey", "n_groups", "rows_n", "hostdays"]
    for j in range(n):
        expect += [f"x{j}", f"q1_{j}", f"q2_{j}", f"q3_{j}"]
    return sql, expect


def load_rows(path: Path) -> List[Dict[str, str]]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fnum(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def summarise(rows: List[Dict[str, str]], cols: Sequence[Tuple[str, str]], reg_by_day: Dict[str, float], n_registry_macs: float, thr: float = 0.70) -> List[Dict[str, object]]:
    """From the result rows of coverage_sql to one summary row per field. reg_by_day = Macs with a device-table row on each day (the denominator of the daily coverage)."""
    host = next((r for r in rows if r["kind"] == "host"), None)
    allr = next((r for r in rows if r["kind"] == "all"), None)
    days = {r["dkey"]: r for r in rows if r["kind"] == "day"}
    out = []
    tot_rows = fnum(allr["rows_n"]) if allr else 0.0
    mac_hosts = fnum(host["n_groups"]) if host else 0.0
    table_days = sorted(d for d, r in days.items() if fnum(r["hostdays"]) > 0)
    for j, (c, t) in enumerate(cols):
        cov = []
        for d in table_days:
            den = reg_by_day.get(d, 0.0)
            if den > 0:
                cov.append(fnum(days[d][f"x{j}"]) / den)
        cov_sorted = sorted(cov)
        med = cov_sorted[len(cov_sorted) // 2] if cov_sorted else 0.0
        ge = sum(1 for v in cov if v >= thr)
        out.append({
            "column": c, "type": t,
            "macs_with_rows_in_table": int(mac_hosts),
            "macs_with_values": int(fnum(host[f"x{j}"])) if host else 0,
            "days_per_mac_q1": fnum(host[f"q1_{j}"]) if host else 0.0,
            "days_per_mac_median": fnum(host[f"q2_{j}"]) if host else 0.0,
            "days_per_mac_q3": fnum(host[f"q3_{j}"]) if host else 0.0,
            "mac_rows": int(tot_rows),
            "usable_rows": int(fnum(allr[f"x{j}"])) if allr else 0,
            "fill_rate": (fnum(allr[f"x{j}"]) / tot_rows) if allr and tot_rows else 0.0,
            "days_table_has_mac_rows": len(table_days),
            "median_daily_coverage": med,
            "days_at_or_above_70pct": ge,
            "share_of_table_days_at_or_above_70pct": (ge / len(cov)) if cov else 0.0,
        })
    return out
