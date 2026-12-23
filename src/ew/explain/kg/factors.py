"""Factors of a PC as of a window (PLAN 9.1, 9.2): hardware model, operating system, drivers and apps at a version.

For a row (pc_key, window end day) the factor set holds `model:<name>`, `os:<name>`, `drv:<name>@<version>` and `app:<name>@<version>`. Model and OS come
from the profile history (as of the window end: the latest record on or before it). Drivers and apps come from the whole-fleet weekly snapshots
(data/incoming/fleet_names/{drivers,apps}_snapshots.parquet: host name, snapshot date, name, version) and count only if seen on a snapshot date inside the
window [end - span, end], so a later update cannot leak in. Host names are used inside the query only and never kept: the registry maps salted keys to hosts
and the result is keyed by row position. Log templates are not factors (AG6 decision 2). Settings: the `kg` block of configs/contests/kg.yaml.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.core import paths


def model_os(rows: pd.DataFrame, history: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """model and os as of each row's window end (NaN where the history has no record on or before it)."""
    h = history if history is not None else pd.read_parquet(paths.get_fleet_store() / "profile_history.parquet")
    h = h.rename(columns={"host": "pc_key", "operating_system": "os"})[["pc_key", "day", "model", "os"]].copy()
    h["day"] = pd.to_datetime(h["day"]).astype("datetime64[ns]")
    h = h.sort_values("day")
    q = pd.DataFrame({"pc_key": rows["pc_key"].to_numpy(), "d": pd.to_datetime(rows["end_day"].astype(int), unit="D").astype("datetime64[ns]"), "i": np.arange(len(rows))}).sort_values("d")
    out = pd.merge_asof(q, h, left_on="d", right_on="day", by="pc_key", direction="backward").sort_values("i")
    return out[["model", "os"]].reset_index(drop=True)


def host_map(pc_keys, registry: Optional[pd.DataFrame] = None) -> Dict[str, str]:
    """pc_key -> host for the unambiguous registry PCs (a host shared by several PCs is skipped)."""
    reg = registry if registry is not None else pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "host", "ambiguous"])
    ok = reg[~reg["ambiguous"].astype(bool)]
    n = ok.groupby("host")["pc_key"].nunique()
    ok = ok[ok["host"].isin(n[n == 1].index)].drop_duplicates("pc_key")
    want = set(pc_keys)
    return {k: h for k, h in zip(ok["pc_key"], ok["host"]) if k in want}


def snapshot_sets(rows: pd.DataFrame, kind: str, span: int, names_dir: Path, registry: Optional[pd.DataFrame] = None) -> List[frozenset]:
    """Drivers (kind 'drv') or apps ('app') seen on each row's PC inside [end - span, end]: sets of '<name>@<version>' (empty where unknown)."""
    import duckdb
    file = names_dir / ("drivers_snapshots.parquet" if kind == "drv" else "apps_snapshots.parquet")
    hm = host_map(rows["pc_key"].unique(), registry)
    end = pd.to_datetime(rows["end_day"].astype(int), unit="D")
    q = pd.DataFrame({"i": np.arange(len(rows)), "host": rows["pc_key"].map(hm), "s": end - pd.Timedelta(days=int(span)), "e": end}).dropna(subset=["host"])
    out: List[frozenset] = [frozenset()] * len(rows)
    if q.empty or not file.is_file():
        return out
    con = duckdb.connect(config={"threads": 8, "memory_limit": "6GB"})
    con.register("Q", q)
    con.register("H", pd.DataFrame({"host": q["host"].unique()}))
    df = con.execute(f"""
        SELECT Q.i, list(DISTINCT s.name || '@' || coalesce(s.version, '')) AS names
        FROM Q JOIN (SELECT * FROM read_parquet('{file}') WHERE host IN (SELECT host FROM H)) s
          ON s.host = Q.host AND CAST(s.snap_date AS DATE) BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE)
        GROUP BY Q.i""").df()
    con.close()
    prefix = f"{kind}:"
    for i, names in zip(df["i"], df["names"]):
        out[int(i)] = frozenset(prefix + n for n in names)
    return out


def factor_sets(rows: pd.DataFrame, span: int, names_dir: Path, history: Optional[pd.DataFrame] = None,
                registry: Optional[pd.DataFrame] = None, kinds=("model", "os", "drv", "app")) -> List[frozenset]:
    """Model, OS, driver and app factors of every row (sym factors are added by the caller from the symptoms)."""
    n = len(rows)
    base = [set() for _ in range(n)]
    if "model" in kinds or "os" in kinds:
        mo = model_os(rows, history)
        for i, (m, o) in enumerate(zip(mo["model"], mo["os"])):
            if "model" in kinds and isinstance(m, str):
                base[i].add(f"model:{m}")
            if "os" in kinds and isinstance(o, str):
                base[i].add(f"os:{o}")
    for kind in ("drv", "app"):
        if kind in kinds:
            for i, s in enumerate(snapshot_sets(rows, kind, span, names_dir, registry)):
                base[i] |= s
    return [frozenset(b) for b in base]


def availability_by_label(frame: pd.DataFrame, span: int, names_dir: Path, per_cell: int = 3000, seed: int = 42, registry: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Share of rows with at least one driver / one app seen in the window, by week and label (a seeded sample of `per_cell` rows per week and label).
    A leak check like the one on log data: the factors must be as available for healthy rows as for case rows."""
    parts = []
    for (week, label), g in frame.groupby(["week", "label"]):
        parts.append(g.sample(min(len(g), per_cell), random_state=seed))
    s = pd.concat(parts, ignore_index=True)
    drv = snapshot_sets(s, "drv", span, names_dir, registry)
    app = snapshot_sets(s, "app", span, names_dir, registry)
    s["has_driver"] = [len(x) > 0 for x in drv]
    s["has_app"] = [len(x) > 0 for x in app]
    g = s.groupby(["week", "label"]).agg(rows=("label", "size"), share_driver=("has_driver", "mean"), share_app=("has_app", "mean")).reset_index()
    w = g.pivot(index="week", columns="label", values=["share_driver", "share_app"])
    gap = pd.DataFrame({"week": w.index, "gap_driver": (w[("share_driver", 1)] - w[("share_driver", 0)]).to_numpy(), "gap_app": (w[("share_app", 1)] - w[("share_app", 0)]).to_numpy()})
    return g.merge(gap, on="week", how="left")
