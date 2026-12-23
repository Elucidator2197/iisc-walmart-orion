"""Daily event counts per PC for the event-rate detectors (EXTENDED_GRIDS): a [rows x (span + 1)] matrix of the total event-ID count of each day of the window
[end - span, end] (end = 3 days before the reference day, as everywhere), read from the same whole-fleet table as ew.detectors.log.counts. A day with no row of the table is
NaN; a row whose PC has no row at all in the window has no log data (its score is declared missing). `series` is "total" (sum of all event-ID columns) or "critical" (the
Critical-level column of the contest YAML). No day after `end` is read.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

from ew.cases import addons as AD
from ew.cases import folds as FO
from ew.detectors.log.counts import columns_of, source_for


def daily_totals(table: pd.DataFrame, cfg: Dict[str, Any], span: int, series: str = "total") -> Tuple[np.ndarray, np.ndarray]:
    from ew.data.build_store import connect
    src = source_for(cfg)
    cols = columns_of(src)
    use = [c for c in cols if c.startswith(src["prefix"])] if series == "total" else [cfg["critical_column"]]
    use = [c for c in use if c in cols]
    n = len(table)
    last = cfg.get("last_week") or AD.LAST_WEEK
    files = AD.week_files(src["pull"], src["table"], last)
    FO.assert_readable([last])
    out = np.full((n, span + 1), np.nan)
    if not files or not n or not use:
        return out, np.zeros(n, bool)
    q = pd.DataFrame({"i": np.arange(n), "host": table["pc_key"].astype(str).to_numpy(), "e": pd.to_datetime(table["end_day"].astype(int), unit="D").to_numpy()})
    q["s"] = q["e"] - pd.to_timedelta(span, unit="D")
    con = connect(None, memory="4GB")
    con.register("Q", q)
    con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))
    total = " + ".join(f'COALESCE(CAST(t."{c}" AS DOUBLE), 0)' for c in use)
    res = con.execute(f"""
        SELECT Q.i, CAST(t.date AS DATE) AS d, Q.s AS s, sum({total}) AS v
        FROM Q JOIN (SELECT * FROM read_parquet({files}, union_by_name=true) WHERE pc_key IN (SELECT pc_key FROM H)) t
          ON t.pc_key = Q.host AND CAST(t.date AS DATE) BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE)
        GROUP BY Q.i, CAST(t.date AS DATE), Q.s""").df()
    con.close()
    if len(res):
        off = (pd.to_datetime(res["d"]) - pd.to_datetime(res["s"])).dt.days.to_numpy()
        out[res["i"].to_numpy(), off] = res["v"].to_numpy(float)
    has = ~np.isnan(out).all(axis=1)
    return out, has


def prepared(views, span: int, series: str) -> Tuple[np.ndarray, np.ndarray]:
    """[rows, span + 1, 1] series for the score functions of the metric detectors (a missing day takes the median of the row's own days), and the has-log-data mask."""
    raw, has = views.cached(f"daily_counts_{span}_{series}", lambda t: daily_totals(t, views.cfg, span, series))
    a = np.array(raw, dtype=float)
    with np.errstate(all="ignore"):
        med = np.nanmedian(a, axis=1)
    a = np.where(np.isnan(a), np.nan_to_num(med)[:, None], a)
    return a[:, :, None], has
