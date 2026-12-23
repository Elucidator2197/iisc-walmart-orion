"""The two labels reported beside the R1 label for the log detectors (PLAN 5.3), per row, relative to the window end:
  critical      a Critical-level event on one of the days end + 1 .. end + 3 (whole-fleet event table, column all_critical);
  ticket_3_9    a device-health ticket (v5 label, linked to the PC) opened on one of the days end + 3 .. end + 9.
These days are label days, not input days: no detector score uses them. Tickets opened on or after the frame cut-off are never read
(the label is right-censored there). Settings: the `detectors.labels` block of the log contest YAML.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.cases import addons as AD
from ew.cases import features as F
from ew.cases import frame as FR
from ew.detectors.log.counts import source_for


def critical_label(table: pd.DataFrame, cfg: Dict[str, Any]) -> np.ndarray:
    """1 where the PC had a Critical event 1 to 3 days after the window end (NaN-free: no row of the table counts as no event)."""
    from ew.data.build_store import connect
    lab = cfg["labels"]["critical"]
    src = source_for(cfg)
    files = AD.week_files(src["pull"], src["table"])
    n = len(table)
    if not files or lab["column"] not in AD.schemas(src["pull"], src["table"]).get(files[0], {}):
        return np.zeros(n, dtype=int)
    q = pd.DataFrame({"i": np.arange(n), "host": table["pc_key"].astype(str).to_numpy(),
                      "s": pd.to_datetime(table["end_day"].astype(int) + int(lab["from_day"]), unit="D"),
                      "e": pd.to_datetime(table["end_day"].astype(int) + int(lab["to_day"]), unit="D")})
    con = connect(None, memory="4GB")
    con.register("Q", q)
    con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))
    out = con.execute(f"""SELECT Q.i, sum(CAST(t.{lab['column']} AS DOUBLE)) AS c
        FROM Q JOIN (SELECT pc_key, date, {lab['column']} FROM read_parquet({files}, union_by_name=true) WHERE pc_key IN (SELECT pc_key FROM H)) t
          ON t.pc_key = Q.host AND CAST(t.date AS DATE) BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE) GROUP BY Q.i""").df()
    con.close()
    y = np.zeros(n, dtype=int)
    y[out["i"].to_numpy()] = (out["c"].to_numpy() > 0).astype(int)
    return y


def ticket_label(table: pd.DataFrame, cfg: Dict[str, Any], tickets: pd.DataFrame = None) -> np.ndarray:
    """1 where a linked device-health ticket opens 3 to 9 days after the window end."""
    lab = cfg["labels"]["ticket_3_9"]
    t = tickets if tickets is not None else FR.load_tickets()
    t = t[t["dh_v5"] & t["link"].isin(["full name", "short name", "serial", "text name"])][["pc_key", "day"]]
    t = t.assign(d=(t["day"] - pd.Timestamp("1970-01-01")).dt.days.astype("int64"))
    q = pd.DataFrame({"i": np.arange(len(table)), "pc_key": table["pc_key"].to_numpy(), "e": table["end_day"].to_numpy(np.int64)})
    m = q.merge(t[["pc_key", "d"]], on="pc_key")
    hit = m[(m["d"] >= m["e"] + int(lab["from_day"])) & (m["d"] <= m["e"] + int(lab["to_day"]))]["i"].unique()
    y = np.zeros(len(table), dtype=int)
    y[hit] = 1
    return y
