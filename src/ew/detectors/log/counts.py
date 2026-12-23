"""7-day event counts per row for the count-based log detectors (PLAN 5.2): sums over the days [end - 6, end] of the whole-fleet
event table (d3_system_events: counts per event ID and level; for Macs d3_events: counts per event category), where end is the window
end, 3 days before the reference day. No day after `end` is read (the week files after W39 are not even listed).
A row whose PC has no row of the table in the 7-day window has no log data: its counts are NaN and its detector score is declared
missing. Settings: the `detectors.count_sources` block of the log contest YAML.

STEP 3B: `count_matrix(..., events_source=True)` adds the columns of a second whole-fleet table (`detectors.count_extra_sources`: d3_events, the event-category counts ev_*) next to the
event-ID counts, summed over the same 7 days. A row has log data when it has event-ID rows (the first source), whatever the second source holds, so every setting of a contest
scores the same rows; a day or PC with no row in the second table adds NaN (read as 0 by the detectors, as every missing count). `with_groups(counts)` adds the meaning-group
columns of ew.detectors.log.event_lookup (sums of the event-ID counts; no text is read).
`cfg["last_week"]` (absent in every contest run) lets a frozen model read the files of later weeks, for the locked test and the live check
only: the files are listed up to that week and `ew.cases.folds.assert_readable` refuses a locked week until the freeze marker exists.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import addons as AD
from ew.cases import folds as FO


def source_for(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """The count source of the device group of this run (windows: d3_system_events; mac: d3_events)."""
    return cfg["count_sources"][cfg.get("group", "windows")]


def columns_of(src: Dict[str, Any]) -> List[str]:
    """Count columns of a source: those starting with the prefix plus the listed level columns, in file order."""
    sch = AD.schemas(src["pull"], src["table"])
    first = next(iter(sch.values()))
    return [c for c in first if c.startswith(src["prefix"])] + [c for c in src.get("extra_columns", []) if c in first]


def extra_source_for(cfg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The second count source of the device group of this run, or None when the group has none (Macs already read d3_events as their only source)."""
    return (cfg.get("count_extra_sources") or {}).get(cfg.get("group", "windows"))


def count_matrix(table: pd.DataFrame, cfg: Dict[str, Any], events_source: bool = False) -> Tuple[pd.DataFrame, np.ndarray]:
    """(counts [n x columns], has_log [n]) for the rows of `table` (needs pc_key and end_day). events_source adds the second source's columns; has_log stays that of the first."""
    counts, has = _read_source(table, cfg, source_for(cfg))
    if not events_source:
        return counts, has
    extra = extra_source_for(cfg)
    if extra is None:
        raise ValueError(f"group '{cfg.get('group', 'windows')}' has no second count source (detectors.count_extra_sources)")
    more, _ = _read_source(table, cfg, extra)
    return pd.concat([counts, more], axis=1), has


def with_groups(counts: pd.DataFrame, cfg: Dict[str, Any]) -> pd.DataFrame:
    """The counts with one column per meaning group appended (grp_<name>, the sum of the group's event-ID counts); needs the event-ID counts of the Windows source."""
    from ew.detectors.log import event_lookup as EL
    if cfg.get("group", "windows") != "windows":
        raise ValueError("meaning groups are sums of event-ID counts: only the windows group has them")
    return pd.concat([counts, EL.group_matrix(counts)], axis=1)


def _read_source(table: pd.DataFrame, cfg: Dict[str, Any], src: Dict[str, Any]) -> Tuple[pd.DataFrame, np.ndarray]:
    from ew.data.build_store import connect
    days = int(cfg["count_window_days"])
    cols = columns_of(src)
    last = cfg.get("last_week") or AD.LAST_WEEK
    files = AD.week_files(src["pull"], src["table"], last)
    FO.assert_readable([last])
    n = len(table)
    if not files or not n:
        return pd.DataFrame(np.full((n, len(cols)), np.nan), columns=cols), np.zeros(n, bool)
    q = pd.DataFrame({"i": np.arange(n), "host": table["pc_key"].astype(str).to_numpy(),
                      "e": pd.to_datetime(table["end_day"].astype(int), unit="D").to_numpy()})
    q["s"] = q["e"] - pd.to_timedelta(days - 1, unit="D")
    con = connect(None, memory="4GB")
    con.register("Q", q)
    con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))
    sums = ", ".join(f"sum(CAST(t.\"{c}\" AS DOUBLE)) AS \"{c}\"" for c in cols)
    out = con.execute(f"""
        SELECT Q.i, count(DISTINCT t.date) AS n_days, {sums}
        FROM Q JOIN (SELECT * FROM read_parquet({files}, union_by_name=true) WHERE pc_key IN (SELECT pc_key FROM H)) t
          ON t.pc_key = Q.host AND CAST(t.date AS DATE) BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE)
        GROUP BY Q.i""").df()
    con.close()
    full = pd.DataFrame({"i": np.arange(n)}).merge(out, on="i", how="left")
    has = full["n_days"].fillna(0).to_numpy() > 0
    return full[cols].astype(float).reset_index(drop=True), has
