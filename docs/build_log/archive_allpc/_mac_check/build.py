"""SQL builders of the Mac check (text only).

A  sql_coverage(table, scan)  one row per (device class, window, days-with-rows): number of devices, mean rows per device-day.   Windows: E, L (43 days each) and A (all scanned days).
                              Device class comes from the device table by short host name (CTE `dev`); only the class leaves BigQuery, never a name.
B  sql_fill(table, cols)      per (device class, day) of two sample weeks: rows, approx. distinct devices, and per column the count of non-NULL values and of usable values
                              (not NULL and not a missing / error marker). Counts only.
Allowed aggregates only: COUNT (incl. COUNT(IF(..)) for conditional counts), AVG, APPROX_COUNT_DISTINCT.
"""

from __future__ import annotations

import csv
from typing import Dict, List, Tuple

import bqx
from common import *  # noqa: F401,F403
from common import day_range, day_ranges, DAY, HOST, E, L, FE, FL, RANGE

# Device class from the OS name alone: q1b showed that every device with an Apple manufacturer or a Mac chassis also has an OS name starting with 'macOS',
# so the three-signal rule of d4_mac_check.py gives the same Mac set (43,765 devices) from one column.
MAC_OS = "(LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%')"
WIN_OS = "LOWER(IFNULL(operating_system, '')) LIKE 'windows%'"

# whole-value markers of 'no reading' in this source (seen in the OS column: 'Sensor Error', 'No Results', 'Not Collected', 'TSE-Error: ...', 'N/A') + the project's list (configs/data.yaml, wholefleet.MISSING_SENTINELS)
MARKERS = ["", "[no results]", "no results", "n/a", "na", "nan", "no data", "none", "null", "-99999", "-99999.0", "not collected", "sensor error", "not available"]
MARKER_PREFIXES = ["not available", "tse-error", "sensor error"]


def dev_cte(ds: str, name: str = "dev") -> str:
    return f"""{name} AS (
  SELECT host, IF(is_mac AND NOT is_win, 'mac', IF(is_win AND NOT is_mac, 'windows', IF(is_mac AND is_win, 'both', 'other'))) AS os
  FROM (SELECT {HOST} AS host, {any_(MAC_OS)} AS is_mac, {any_(WIN_OS)} AS is_win
        FROM `{ds}.device_daily_detail` WHERE computer_name IS NOT NULL AND {day_range(*RANGE)} GROUP BY host)
)"""


def sql_coverage(ds: str, table: str, scan: List[Tuple[str, str]]) -> str:
    e0, e1, l0, l1 = E[0], E[1], L[0], L[1]
    return f"""
WITH {dev_cte(ds)},
pd AS (
  SELECT {HOST} AS host, {DAY} AS d, COUNT(*) AS n_rows
  FROM `{ds}.{table}` WHERE computer_name IS NOT NULL AND {day_ranges(scan)} GROUP BY host, d),
ph AS (
  SELECT pd.host AS host, IFNULL(dev.os, 'no device row') AS os,
         COUNT(IF(d BETWEEN '{e0}' AND '{e1}', 1, NULL)) AS days_e, COUNT(IF(d BETWEEN '{l0}' AND '{l1}', 1, NULL)) AS days_l, COUNT(*) AS days_a,
         AVG(IF(d BETWEEN '{e0}' AND '{e1}', n_rows, NULL)) AS rows_e, AVG(IF(d BETWEEN '{l0}' AND '{l1}', n_rows, NULL)) AS rows_l, AVG(n_rows) AS rows_a
  FROM pd LEFT JOIN dev ON pd.host = dev.host GROUP BY host, os)
SELECT os, w.win AS win, w.k AS days, COUNT(*) AS devices, AVG(w.r) AS mean_rows_per_device_day
FROM ph, UNNEST([STRUCT('E' AS win, days_e AS k, rows_e AS r), STRUCT('L', days_l, rows_l), STRUCT('A', days_a, rows_a)]) AS w
GROUP BY os, win, days ORDER BY os, win, days"""


COVERAGE_COLS = ["os", "win", "days", "devices", "mean_rows_per_device_day"]


def load_columns(path: str) -> Dict[str, List[Tuple[str, str]]]:
    by: Dict[str, List[Tuple[int, str, str]]] = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        by.setdefault(r["table_name"], []).append((int(r["ordinal_position"]), r["column_name"], r["data_type"]))
    return {t: [(c, d) for _, c, d in sorted(v)] for t, v in by.items()}


def usable(col: str) -> str:
    lo = f"LOWER(TRIM(CAST({col} AS STRING)))"
    marks = ", ".join("'" + m + "'" for m in MARKERS)
    pref = " AND ".join(f"NOT STARTS_WITH({lo}, '{p}')" for p in MARKER_PREFIXES)
    return f"{lo} NOT IN ({marks}) AND {pref}"


# sample days for the column fill rates: a whole week in each window; the four widest tables use three weekdays (Tue-Thu) per window to keep each scan small
FILL_WEEKS = [FE, FL]
FILL_DAYS3 = [("2026-05-19", "2026-05-21"), ("2026-09-01", "2026-09-03")]
FILL_SHORT = {"installed_application_daily_detail", "system_events_daily_log", "event_details_daily_log", "device_drivers_daily_detail"}


def fill_windows(table: str) -> List[Tuple[str, str]]:
    return FILL_DAYS3 if table in FILL_SHORT else FILL_WEEKS


def sql_fill(ds: str, table: str, cols: List[str]) -> str:
    sel = ", ".join(cols)
    agg = []
    for i, c in enumerate(cols):
        agg.append(f"COUNT(t.{c}) AS nn_{i}")
        agg.append(f"COUNT(IF({usable('t.' + c)}, 1, NULL)) AS ok_{i}")
    return f"""
WITH {dev_cte(ds)},
t AS (SELECT {HOST} AS x_host, {DAY} AS x_day, {sel} FROM `{ds}.{table}` WHERE {day_ranges(fill_windows(table))})
SELECT IFNULL(dev.os, 'no device row') AS os_class, t.x_day AS x_day, COUNT(*) AS n_rows, APPROX_COUNT_DISTINCT(t.x_host) AS devices_approx,
       {", ".join(agg)}
FROM t LEFT JOIN dev ON t.x_host = dev.host GROUP BY os_class, x_day ORDER BY os_class, x_day"""


def fill_expect(cols: List[str]) -> List[str]:
    return ["os_class", "x_day", "n_rows", "devices_approx"] + [f"{p}_{i}" for i in range(len(cols)) for p in ("nn", "ok")]
