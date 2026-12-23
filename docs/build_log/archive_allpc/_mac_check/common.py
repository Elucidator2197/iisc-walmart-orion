"""Shared SQL pieces of the Mac check. Everything here builds text; nothing runs.

Windows of days (all inside the allowed range 2026-04-17 .. 2026-09-06; nothing later is ever asked):
  RANGE  2026-04-17 .. 2026-09-06   (training + validation days; the 43-day windows of the first and the last Saturday S sit inside it)
  E      2026-04-17 .. 2026-05-29   43 days ending S-1 for the first training Saturday S = 2026-05-30 (W22)
  L      2026-07-24 .. 2026-09-04   43 days ending S-1 for the last validation Saturday S = 2026-09-05 (W36)
  FE     2026-05-18 .. 2026-05-24   one whole week inside E, for the column fill rates
  FL     2026-08-31 .. 2026-09-06   the last whole week of the range, for the column fill rates
"""

from __future__ import annotations

from typing import Dict, List

RANGE = ("2026-04-17", "2026-09-06")
E = ("2026-04-17", "2026-05-29")
L = ("2026-07-24", "2026-09-04")
FE = ("2026-05-18", "2026-05-24")
FL = ("2026-08-31", "2026-09-06")

HOST = "LOWER(SPLIT(computer_name, '.')[OFFSET(0)])"                  # ew.vpn host expression (configs/vpn_pull.yaml bigquery.host)
DAY = "SUBSTR(CAST(load_date AS STRING), 1, 10)"                      # load_date is STRING in the main tables, DATE in the newer ones

# Missing markers: configs/data.yaml ingest._MISSING + the source's own -99999 (wholefleet.MISSING_SENTINELS) and 'not available...' (ew.vpn.wholefleet.pv_function)
SENTINELS = ["", "[no results]", "n/a", "nan", "no data", "none", "null", "-99999", "-99999.0"]


def day_range(a: str, b: str) -> str:
    """Plain range on load_date first (what lets the scan shrink), end exclusive: the day after b. Valid for STRING and DATE load_date."""
    import datetime as dt
    hi = (dt.date.fromisoformat(b) + dt.timedelta(days=1)).isoformat()
    return f"load_date >= '{a}' AND load_date < '{hi}'"


def day_ranges(pairs: List[tuple]) -> str:
    return "(" + " OR ".join("(" + day_range(a, b) + ")" for a, b in pairs) + ")"


def any_(cond: str) -> str:
    """'at least one row satisfies cond' with COUNT only."""
    return f"COUNT(IF({cond}, 1, NULL)) > 0"


# ---- how a device row is classified (the project's own rule, scripts/pull/d4_mac_check.py RANK, 25 Oct; checked against the observed values in q1)
MAC_ROW = ("(LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%' "
           "OR LOWER(IFNULL(manufacturer, '')) = 'apple' OR REGEXP_CONTAINS(IFNULL(chassis_type, ''), r'^(Mac|MacBook)'))")
WIN_ROW = "LOWER(IFNULL(operating_system, '')) LIKE 'windows%'"


def registry_cte(ds: str, a: str = RANGE[0], b: str = RANGE[1], name: str = "dev") -> str:
    """CTE `dev`: one row per device (short host name, lower case) with its class over the days a..b: mac, windows, both, other. Only the class leaves this CTE;
    no name is ever selected by the final queries."""
    return f"""{name} AS (
  SELECT host, IF(is_mac AND NOT is_win, 'mac', IF(is_win AND NOT is_mac, 'windows', IF(is_mac AND is_win, 'both', 'other'))) AS os
  FROM (SELECT {HOST} AS host, {any_(MAC_ROW)} AS is_mac, {any_(WIN_ROW)} AS is_win
        FROM `{ds}.device_daily_detail` WHERE computer_name IS NOT NULL AND {day_range(a, b)} GROUP BY host)
)"""
