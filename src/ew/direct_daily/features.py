"""Input matrix of (PC, alert day) pairs for direct_daily_v1.

Columns are the kept inputs of the frame (results/frame_v3b/frame/gap1/frame.json: CORE, EVENTS, NEW, PRESENCE, PROFILE, HISTORY, with the names of the frame) computed for any alert day with the
numba kernels (ew.direct_daily.kernels), plus the recent-change inputs (group RC) for every CORE and NEW reading kept in the frame:
  rc_<table>__<column>_<1|3|7>d = (mean of the last 1, 3 or 7 days of the 43-day window - the PC's median over the window) / its median absolute deviation, missing with fewer than 7 days of values.
Only week files up to W36 and days up to 6 Sep 2026 are read. The Wi-Fi inputs are not part of the frame (step 0(a): not kept).
"""

from __future__ import annotations

import json
from datetime import timedelta
from typing import Any, Dict, List, Optional, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct_daily import kernels as K
from ew.direct_daily import settings as S
from ew.frame_v3b import build as BD
from ew.frame_v3b import features as FE
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

STAT = {"mean": 0, "min": 1, "max": 2, "std": 3, "first": 4, "last": 5, "delta": 6, "slope": 7, "cusum": 8, "trend": 7, "ndays": 9}
READING_GROUPS = ("CORE", "EVENTS", "NEW")
NAN_ZERO_NDAYS = ("battery", "wifi")                 # no reading in the window: the number of days is missing, not 0 (as in the frame)


class Plan:
    """Which source columns and statistics make the kept inputs of the frame, and the recent-change inputs."""

    def __init__(self, gap: int = 1):
        self.gap = gap
        rec = json.loads((BD.RW.gap_dir(gap) / "frame.json").read_text())
        self.kept = rec["kept"]
        tab = pd.read_csv(BD.RW.gap_dir(gap) / "inputs_table.csv")
        tab = tab[tab["decision"] == "kept"]
        self.specs = FE.specs()
        label2name = {sp.label: n for n, sp in self.specs.items()}
        self.spec_names: List[str] = []
        self.cols: Dict[str, List[str]] = {}
        self.src: Dict[str, Tuple[str, str, int]] = {}                 # input name -> (spec, column, stat index)
        for r in tab[tab["group"].isin(READING_GROUPS) & tab["source_column"].notna() & tab["summary"].notna()].itertuples():
            sn = label2name.get(r.source_table)
            if sn is None or r.summary not in STAT:
                continue
            if sn not in self.cols:
                self.cols[sn] = []
                self.spec_names.append(sn)
            if r.source_column not in self.cols[sn]:
                self.cols[sn].append(r.source_column)
            self.src[r.input] = (sn, r.source_column, STAT[r.summary])
        self.sign = {sn: np.array([-1.0 if c in set(FS.fv()["bad_low"]) else 1.0 for c in cs]) for sn, cs in self.cols.items()}
        # recent-change inputs: every CORE and NEW reading
        self.rc: List[Tuple[str, str, str, int]] = []                   # (name, spec, column, stat index)
        for sn in self.spec_names:
            if self.specs[sn].group not in ("CORE", "NEW"):
                continue
            for c in self.cols[sn]:
                for w, j in ((1, 10), (3, 11), (7, 12)):
                    self.rc.append((f"rc_{sn}__{c}_{w}d", sn, c, j))
        self.rc_names = [x[0] for x in self.rc]
        self.group_cols = {g: list(self.kept[g]) for g in ("CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY")}
        self.caps = json.loads((FS.frame_dir() / "top_process_caps.json").read_text())["caps"]

    def base_names(self) -> List[str]:
        return [c for g in ("CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY") for c in self.group_cols[g]]

    def all_names(self) -> List[str]:
        return self.base_names() + self.rc_names

    def group_of(self, name: str) -> str:
        if name.startswith("rc_"):
            return "RC"
        for g, cs in self.group_cols.items():
            if name in cs:
                return g
        raise KeyError(name)


def connect() -> duckdb.DuckDBPyConnection:
    tmp = S.sub("_tmp")
    con = duckdb.connect()
    con.execute(f"SET memory_limit='12GB'; SET threads=8; SET temp_directory='{tmp}'; SET max_temp_directory_size='8GB'; SET preserve_insertion_order=false")
    return con


def load_arrays(con, plan: Plan, pc_keys: np.ndarray, first: pd.Timestamp, last: pd.Timestamp) -> Dict[str, np.ndarray]:
    """{spec: float32 [PC, days first..last, needed columns]} for the PCs (NaN where a day has no value)."""
    last = min(pd.Timestamp(last), FS.LAST_READ_DAY)
    T = (last - first).days + 1
    pcs = pd.Index(pc_keys)
    con.register("pcs_df", pd.DataFrame({"pc_key": pcs}))
    con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT * FROM pcs_df")
    out: Dict[str, np.ndarray] = {}
    for sn in plan.spec_names:
        sp = plan.specs[sn]
        cols = plan.cols[sn]
        df = FE.read_days(con, sp, cols, first, last, "pcs")
        if sp.clip:
            for c in cols:
                df[c] = df[c].where(~(df[c] > plan.caps[c]), plan.caps[c])
        A = np.full((len(pcs), T, len(cols)), np.nan, dtype=np.float32)
        if len(df):
            i = pcs.get_indexer(df["pc_key"])
            o = (pd.to_datetime(df["day"]) - first).dt.days.to_numpy()
            ok = (i >= 0) & (o >= 0) & (o < T)
            A[i[ok], o[ok], :] = df[cols].to_numpy(dtype=np.float64)[ok].astype(np.float32)
        out[sn] = A
    return out


def window_stats(plan: Plan, arrays: Dict[str, np.ndarray], pair_pc: np.ndarray, pair_end: np.ndarray) -> Dict[str, np.ndarray]:
    return {sn: K.run(arrays[sn], pair_pc, pair_end, plan.sign[sn]) for sn in plan.spec_names}


def assemble(plan: Plan, stats: Dict[str, np.ndarray], m: int, with_rc: bool = True) -> Tuple[np.ndarray, List[str]]:
    """Float32 matrix [pairs, names] of the reading-derived kept inputs of the frame (and the recent-change inputs); names in plan order."""
    names, cols = [], []
    for g in READING_GROUPS:
        for nme in plan.group_cols[g]:
            if nme in plan.src:
                sn, c, j = plan.src[nme]
                v = stats[sn][:, plan.cols[sn].index(c), j]
                if j == 9 and sn in NAN_ZERO_NDAYS:
                    v = np.where(v == 0, np.nan, v)
                names.append(nme)
                cols.append(v)
    if with_rc:
        for nme, sn, c, j in plan.rc:
            names.append(nme)
            cols.append(stats[sn][:, plan.cols[sn].index(c), j])
    return (np.column_stack(cols).astype(np.float32) if cols else np.zeros((m, 0), np.float32)), names


def history_battery_cache(con) -> pd.Series:
    """First day with a battery reading per PC (for pf_has_battery_reading), computed once per process."""
    if not hasattr(history_battery_cache, "_s"):
        import glob
        fs = sorted(f for g in SC.cfg_battery_globs() for f in glob.glob(str(paths.get_root() / g)) if int(f.split("2026-W")[1][:2]) <= FS.LAST_READ_WEEK)
        v = lambda c: FE.num(c, c)
        history_battery_cache._s = con.execute(f"SELECT pc_key, min(CAST(date AS DATE)) AS d FROM read_parquet({fs}, union_by_name=true) WHERE CAST(date AS DATE) <= DATE '{FS.LAST_READ_DAY.date()}' "
                                              f"AND ({v('bat_cycles')} IS NOT NULL OR {v('bat_health_pct')} IS NOT NULL) GROUP BY pc_key").df().set_index("pc_key")["d"]
    return history_battery_cache._s


def static_features(plan: Plan, con, rows: pd.DataFrame, L: pd.DataFrame, gap: int = 1) -> pd.DataFrame:
    """PROFILE, HISTORY, PRESENCE and the change counts (the hc_ inputs of NEW) for rows (pc_key, ref_day = the alert day), in the frame's column names, kept columns only.
    PRESENCE is read once per ISO week of the alert day (it is the flag of the last full week before the window end: constant over Monday to Sunday)."""
    rows = rows.reset_index(drop=True)
    parts: Dict[str, pd.DataFrame] = {}
    reg = SC.registry_profile()
    base = reg.reindex(rows["pc_key"].to_numpy()).reset_index(drop=True).astype(np.float32)
    dev = SC.device_extra_profile(con, rows, gap)
    first = pd.to_datetime(rows["pc_key"].map(history_battery_cache(con))).reset_index(drop=True)
    end = (pd.to_datetime(rows["ref_day"]) - pd.Timedelta(days=gap)).reset_index(drop=True)
    flag = (first <= end).astype(np.float32).rename("pf_has_battery_reading")
    parts["PROFILE"] = pd.concat([base, dev.astype(np.float32), flag], axis=1)
    parts["HISTORY"] = SC.history(rows, L)
    wk = pd.DatetimeIndex(rows["ref_day"]).to_period("W-SUN")
    pres = np.full((len(rows), 200), np.nan, dtype=np.float32)
    pres_cols = None
    for w in wk.unique():
        idx = np.flatnonzero(wk == w)
        mon = w.start_time
        sub = pd.DataFrame({"pc_key": rows.loc[idx, "pc_key"].drop_duplicates().to_numpy()})
        sub["ref_day"] = mon
        pdf = SC.presence(sub, gap, con)
        pres_cols = list(pdf.columns)
        pos = pd.Series(np.arange(len(sub)), index=sub["pc_key"].to_numpy())
        pres[idx] = pdf.to_numpy(np.float32)[pos.reindex(rows.loc[idx, "pc_key"].to_numpy()).to_numpy()]
    parts["PRESENCE"] = pd.DataFrame(pres, columns=pres_cols)
    parts["CHANGE"] = SC.change_counts(rows, gap, con)
    return pd.concat([parts[k] for k in ("PROFILE", "HISTORY", "PRESENCE", "CHANGE")], axis=1)


def build_pairs(plan: Plan, con, pc_keys: np.ndarray, days: pd.DatetimeIndex, L: pd.DataFrame, with_rc: bool = True, arrays: Optional[Dict[str, np.ndarray]] = None,
                first: Optional[pd.Timestamp] = None, local_pc: Optional[np.ndarray] = None) -> pd.DataFrame:
    """The input matrix for pairs (pc_keys[i], days[i]) as a DataFrame in plan.all_names() order (RC last). Arrays are read for the PCs and the whole day range unless given."""
    pc_keys = np.asarray(pc_keys)
    days = pd.DatetimeIndex(days)
    uniq, local = np.unique(pc_keys, return_inverse=True)
    if arrays is None:
        first = days.min() - timedelta(days=S.SPAN)
        arrays = load_arrays(con, plan, uniq, first, days.max() - timedelta(days=1))
    end = (days - first).days.to_numpy()
    st = window_stats(plan, arrays, local, end)
    read, names = assemble(plan, st, len(pc_keys), with_rc)
    rows = pd.DataFrame({"pc_key": pc_keys, "ref_day": days})
    stat = static_features(plan, con, rows, L)
    df = pd.concat([pd.DataFrame(read, columns=names), stat], axis=1)
    cols = [c for c in plan.all_names() if c in df.columns] if with_rc else [c for c in plan.base_names()]
    return df[cols]
