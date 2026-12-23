"""The 135 core inputs of a frame row and the missing-value rule C6 (PLAN 2.7).

Each of the 15 daily readings in the window becomes 9 numbers (mean, min, max, std, first, last, delta, slope,
cusum), so a row gets 15 x 9 = 135 inputs however many days it reported. The cusum is direction-aware: it adds up
movement in the worse direction (disk rising, free space falling) against the PC's own median.
Ported from _archive/old_src/orion_ew/features/features.py (window_stats, feature_matrix, profile_codes) and the
telemetry loading of _archive/scripts/p11g_frame.py. Readings are read week by week, only for the PCs and days a
batch of rows needs, so memory stays small.

Rule C6 (class DonorFill): a reading missing for the whole window is filled from a random training row that has
it (5 draws, averaged), so a gap does not look like risk; any other gap takes the training median (the pipeline's
imputer). Settings: configs/data.yaml (readings) and configs/frame.yaml (features).
"""

from __future__ import annotations

import warnings
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.utils.metaestimators import available_if

from ew.core import config, paths

_DATA = config.load_section("data")
_FRAME = config.load_section("frame")
METRICS: List[str] = list(_DATA["readings"]["METRICS"])
STATS: List[str] = list(_DATA["readings"]["STATS"])
BAD_LOW = set(_DATA["readings"]["BAD_LOW"])
PROFILE_ATTRS: Dict[str, str] = dict(_DATA["readings"]["PROFILE_ATTRS"])
FEATURE_COLS: List[str] = [f"{m}_{s}" for m in METRICS for s in STATS]
PROFILE_COLS: List[str] = list(PROFILE_ATTRS)
N_STATS = len(STATS)
SIGN = np.array([-1.0 if m in BAD_LOW else 1.0 for m in METRICS])
EPOCH = np.datetime64("1970-01-01", "D")


def to_day(ts) -> int:
    """Days since 1970-01-01 of a date-like value."""
    return int((np.datetime64(pd.Timestamp(ts).date(), "D") - EPOCH).astype(int))


def from_day(day: int) -> pd.Timestamp:
    """Inverse of to_day."""
    return pd.Timestamp(EPOCH + np.timedelta64(int(day), "D"))


# ------------------------------------------------------------------------------------------ window summaries
def window_stats(days: np.ndarray, vals: np.ndarray, sign: np.ndarray = SIGN) -> np.ndarray:
    """[n_days x n_metrics] -> flat vector of n_metrics * 9 summaries (NaN where a reading has no value)."""
    nm = vals.shape[1]
    out = np.full((nm, N_STATS), np.nan)
    n = len(days)
    if n == 0:
        return out.ravel()
    valid = ~np.isnan(vals)
    cnt = valid.sum(0)
    has = cnt > 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mean = np.nanmean(vals, 0)
        out[:, 0] = mean
        out[:, 1] = np.nanmin(vals, 0)
        out[:, 2] = np.nanmax(vals, 0)
        out[:, 3] = np.nanstd(vals, 0)
        med = np.nanmedian(vals, 0)
    first = vals[np.argmax(valid, 0), np.arange(nm)]
    last = vals[n - 1 - np.argmax(valid[::-1], 0), np.arange(nm)]
    out[:, 4] = np.where(has, first, np.nan)
    out[:, 5] = np.where(has, last, np.nan)
    out[:, 6] = out[:, 5] - out[:, 4]

    x = (days - days[0]).astype(float)[:, None] * valid
    xm = np.where(has, x.sum(0) / np.maximum(cnt, 1), 0.0)
    vz = np.where(valid, vals, 0.0)
    vm = np.where(has, mean, 0.0)
    dx = np.where(valid, x - xm, 0.0)
    sxx = (dx ** 2).sum(0)
    slope = np.where(sxx > 0, (dx * (vz - vm)).sum(0) / np.where(sxx > 0, sxx, 1), 0.0)
    out[:, 7] = np.where(has, slope, np.nan)

    dev = np.where(valid, sign * (vals - med), 0.0)
    running = np.zeros(nm)
    peak = np.zeros(nm)
    for row in dev:  # sustained deviation in the worse direction against the PC's own median
        running = np.maximum(0.0, running + row)
        peak = np.maximum(peak, running)
    out[:, 8] = np.where(has, peak, np.nan)
    return out.ravel()


class WindowStore:
    """Daily readings in memory, indexed by PC key for fast window slicing."""

    def __init__(self, tel: pd.DataFrame):
        tel = tel.sort_values(["pc_key", "date"], kind="mergesort")
        days = (tel["date"].values.astype("datetime64[D]") - EPOCH).astype(int)
        vals = tel[METRICS].to_numpy(dtype=np.float64)
        hosts = tel["pc_key"].to_numpy()
        bounds = np.flatnonzero(np.r_[True, hosts[1:] != hosts[:-1], True]) if len(hosts) else np.array([0])
        self.index = {hosts[a]: (days[a:b], vals[a:b]) for a, b in zip(bounds[:-1], bounds[1:])}

    def window(self, pc: str, end_day: int, span: int):
        days, vals = self.index[pc]
        m = (days >= end_day - span) & (days <= end_day)
        return days[m], vals[m]


def feature_matrix(store: WindowStore, pcs: Sequence[str], end_days: Sequence[int], span: int):
    """(inputs [n x 135], days with readings [n]) for each (PC, window end day); window = [end - span, end]."""
    feats = np.full((len(pcs), len(METRICS) * N_STATS), np.nan)
    coverage = np.zeros(len(pcs), dtype=int)
    for i, (h, end) in enumerate(zip(pcs, end_days)):
        if h not in store.index:
            continue
        d, v = store.window(h, int(end), span)
        coverage[i] = len(d)
        feats[i] = window_stats(d, v)
    return feats, coverage


# ------------------------------------------------------------------------------------------ reading the store
def telemetry_files(first_day: pd.Timestamp, last_day: pd.Timestamp) -> List[Path]:
    """Weekly telemetry files that can hold days between the two dates."""
    wk = set()
    for d in pd.date_range(first_day, last_day, freq="D"):
        iso = d.isocalendar()
        wk.add(f"{iso[0]}-W{iso[1]:02d}")
    base = paths.get_fleet_store() / "telemetry"
    return [base / f"{w}.parquet" for w in sorted(wk) if (base / f"{w}.parquet").exists()]


def load_telemetry(pcs: Sequence[str], first_day: pd.Timestamp, last_day: pd.Timestamp) -> pd.DataFrame:
    """Readings of the given PCs for days first_day..last_day (inclusive), from the 25 Oct telemetry store."""
    import duckdb
    from ew.cases import folds
    folds.assert_day_readable(last_day)
    files = [str(f) for f in telemetry_files(first_day, last_day)]
    if not files or not len(pcs):
        return pd.DataFrame(columns=["pc_key", "date"] + METRICS)
    con = duckdb.connect(config={"threads": 8, "memory_limit": "6GB"})
    con.register("H", pd.DataFrame({"pc_key": sorted(set(pcs))}))
    cols = ", ".join(f"t.{m}" for m in METRICS)
    df = con.execute(
        f"SELECT t.pc_key, t.date, {cols} FROM read_parquet({files}) t JOIN H USING (pc_key) "
        f"WHERE t.date >= TIMESTAMP '{first_day.date()}' AND t.date < TIMESTAMP '{(last_day + pd.Timedelta(days=1)).date()}'"
    ).df()
    con.close()
    return df


def compute_inputs(pairs: pd.DataFrame, span: int, last_allowed_day: Optional[pd.Timestamp] = None,
                   batch_days: int = 7) -> Tuple[np.ndarray, np.ndarray]:
    """135 inputs and day coverage for each (pc_key, end_day) row of `pairs`, batch by batch of end days.

    last_allowed_day: no reading after this day is ever loaded (the W40+ weeks stay unread).
    """
    n = len(pairs)
    x = np.full((n, len(FEATURE_COLS)), np.nan)
    cov = np.zeros(n, dtype=int)
    if n == 0:
        return x, cov
    end = pairs["end_day"].to_numpy(int)
    pcs = pairs["pc_key"].to_numpy(str)
    order = np.argsort(end, kind="mergesort")
    start = 0
    while start < n:
        first_end = end[order[start]]
        stop = start
        while stop < n and end[order[stop]] < first_end + batch_days:
            stop += 1
        idx = order[start:stop]
        d0, d1 = from_day(int(end[idx].min()) - span), from_day(int(end[idx].max()))
        if last_allowed_day is not None and d1 > last_allowed_day:
            raise ValueError(f"a window would read {d1.date()}, after the last allowed day {last_allowed_day.date()}")
        store = WindowStore(load_telemetry(sorted(set(pcs[idx])), d0, d1))
        fx, fc = feature_matrix(store, pcs[idx], end[idx], span)
        x[idx], cov[idx] = fx, fc
        start = stop
    return x, cov


# ------------------------------------------------------------------------------------------ profile codes
def profile_codes(pc_keys: Sequence[str], end_days: Sequence[int], history: Optional[pd.DataFrame] = None,
                  registry: Optional[pd.DataFrame] = None) -> np.ndarray:
    """[n x 4] stable crc32 codes of each PC's static attributes as of each window end.

    The latest profile row on or before the window end is used (the earliest row if the PC was first seen later),
    so a reimage after the window cannot leak in. Attributes: model, manufacturer, chassis, operating system.
    """
    if history is None:
        history = pd.read_parquet(paths.get_fleet_store() / "profile_history.parquet")
    if registry is None:
        registry = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet")
    attrs = list(PROFILE_ATTRS.values())
    h = history.rename(columns={"host": "pc_key"}) if "pc_key" not in history.columns else history
    h = h.assign(day=pd.to_datetime(h["day"]).dt.normalize().astype("datetime64[ns]")).sort_values("day")
    q = pd.DataFrame({"pc_key": np.asarray(pc_keys, dtype=str),
                      "day": pd.to_datetime(np.asarray(end_days, dtype="int64"), unit="D").astype("datetime64[ns]"),
                      "i": np.arange(len(pc_keys))}).sort_values("day")
    m = pd.merge_asof(q, h[["pc_key", "day"] + attrs], on="day", by="pc_key", direction="backward").sort_values("i")
    first = h.sort_values("day").drop_duplicates("pc_key").set_index("pc_key")
    latest = registry.drop_duplicates("pc_key").set_index("pc_key")
    out = np.zeros((len(pc_keys), len(attrs)))
    for j, a in enumerate(attrs):
        v = m[a].to_numpy(dtype=object)
        miss = pd.isna(v)
        if miss.any():
            v[miss] = m.loc[miss, "pc_key"].map(first[a]).to_numpy(dtype=object)
        miss = pd.isna(v)
        if miss.any() and a in latest.columns:
            v[miss] = m.loc[miss, "pc_key"].map(latest[a]).to_numpy(dtype=object)
        vals = pd.Series(v).where(pd.notna(v), "unknown").astype(str).str.strip().str.lower()
        out[:, j] = [zlib.crc32(s.encode()) for s in vals]
    return out


# ------------------------------------------------------------------------------------------ rule C6
class DonorFill(ClassifierMixin, BaseEstimator):
    """Rule C6. A reading with no value in the whole window (all 9 summaries NaN) counts as missing, never as risk.

    The first 135 columns must be FEATURE_COLS (15 readings x 9 summaries, in order). In fit, each such reading block
    is filled from a random training row that has the reading (seeded), so its absence carries no label information;
    predict_proba averages k fills (the expected risk given the readings the PC does have). Other NaNs (a summary
    undefined on one day of data) are left to the pipeline's median imputer.
    """

    def __init__(self, base, k: int = int(_FRAME["features"]["donor_draws"]), seed: int = int(_FRAME["features"]["donor_seed"])):
        self.base, self.k, self.seed = base, k, seed

    @staticmethod
    def blocks() -> List[List[int]]:
        return [list(range(i * N_STATS, (i + 1) * N_STATS)) for i in range(len(METRICS))]

    def _fill(self, x, rng):
        x = np.array(x, dtype=float, copy=True)
        if x.shape[1] < len(FEATURE_COLS):
            return x
        for b, donors in zip(self.blocks(), self.donors_):
            miss = np.isnan(x[:, b]).all(axis=1)
            if miss.any() and len(donors):
                x[np.ix_(np.flatnonzero(miss), b)] = donors[rng.integers(0, len(donors), miss.sum())]
        return x

    def fit(self, x, y):
        x = np.asarray(x, dtype=float)
        self.donors_ = [x[~np.isnan(x[:, b]).all(axis=1)][:, b] for b in self.blocks()] \
            if x.shape[1] >= len(FEATURE_COLS) else []
        self.base.fit(self._fill(x, np.random.default_rng(self.seed)), y)
        self.classes_ = getattr(self.base, "classes_", np.array([0, 1]))
        return self

    @available_if(lambda self: hasattr(self.base, "predict_proba"))
    def predict_proba(self, x):
        rng = np.random.default_rng(self.seed + 1)
        x = np.asarray(x, dtype=float)
        if x.shape[1] < len(FEATURE_COLS) or not any(np.isnan(x[:, b]).all(axis=1).any() for b in self.blocks()):
            return self.base.predict_proba(x)
        return np.mean([self.base.predict_proba(self._fill(x, rng)) for _ in range(self.k)], axis=0)

    def predict(self, x):
        return (self.predict_proba(x)[:, 1] >= 0.5).astype(int)
