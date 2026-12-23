"""Daily reading tables -> window summaries (CORE, EVENTS, NEW groups of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits)).

- Every table is read through DuckDB, column by column with try_cast to DOUBLE, only the week files up to W36 and only days up to 6 Sep 2026 (nothing dated W37 or later is read).
- A window is the 43 days ending `gap` days before the Saturday S. The array [PC, 43 days, columns] holds the daily values (NaN where a day has no row).
- Two scalings: raw, and week-standardised. A daily value is standardised with the fleet mean and SD (registry-population PCs) of its own ISO week computed ONLY from the days of that week that are
  on or before the window end, so a Saturday never sees a reading dated after its window end (round 1 used the whole Monday-Sunday week). The fleet statistics are kept per day (count, mean, M2)
  and combined exactly (parallel variance formula).
- Summaries: CORE 9 (mean, min, max, std, first, last, delta, slope, cusum; as round 1), EVENTS 3 (mean, max, last; as round 1), NEW 5 (mean, max, last, trend = slope per day, ndays = days with a value).
- Top processes: every column is clipped at its 99.9th percentile over the PC-days of the training weeks W22-W31 (the sparse top-N columns, whose percentile is 0, use the cap of metric_max);
  the clipped PC-days are counted.
- Performance events: 7 Jun 2026 (partial day at the source) is set to missing.
"""

from __future__ import annotations

import glob
import os
from datetime import timedelta
from typing import Any, Dict, List, Optional, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.issue_b import frame as R1
from ew.frame_v3b import settings as ST

NUMERIC = ("DOUBLE", "BIGINT", "INTEGER", "FLOAT", "HUGEINT", "SMALLINT", "TINYINT", "UBIGINT", "UINTEGER", "UTINYINT", "USMALLINT")
KEYS = {"pc_key", "date", "day", "host", "sentinel_day"}
NO_READING = (-99999, 99999)       # the source's "no reading" marker (and its sign-less reading): missing in every table (step 14); the tables hold none after the rebuild, this is the second lock


# Values that cannot be real readings, per source column (frame_v3b, direct_v1 step 0b): battery health above 120 per cent (values up to 981 were seen) and a cycle count of exactly 65535 (the
# largest 16-bit number: an invalid reading) are missing. The rule is applied wherever a table is read (readers, fleet statistics, weekly coverage, the battery flag).
COLUMN_LIMITS = {"bat_health_pct": "> 120", "bat_cycles": "= 65535"}


def num(expr: str, col: Optional[str] = None) -> str:
    """SQL: a column as DOUBLE with the no-reading markers as NULL and, for a column in COLUMN_LIMITS, the impossible values as NULL."""
    base = f"NULLIF(NULLIF(try_cast({expr} AS DOUBLE), {NO_READING[0]}), {NO_READING[1]})"
    if col in COLUMN_LIMITS:
        return f"(CASE WHEN {base} {COLUMN_LIMITS[col]} THEN NULL ELSE {base} END)"
    return base

LAST_WEEK_FILE = 36


class Spec:
    """One daily table."""

    def __init__(self, name: str, group: str, globs: List[str], summaries: str, columns: Optional[List[str]] = None, clip: bool = False, nan_days: Optional[List[str]] = None, label: str = ""):
        self.name, self.group, self.globs, self.summaries, self.columns, self.clip = name, group, globs, summaries, columns, clip
        self.nan_days = nan_days or []
        self.label = label or name

    def files(self) -> List[str]:
        out = []
        for g in self.globs:
            for f in sorted(glob.glob(str(paths.get_root() / g))):
                b = os.path.basename(f)
                if b.startswith("2026-W") and int(b[6:8]) > ST.LAST_READ_WEEK:
                    continue                                  # nothing from W37 on is opened
                out.append(f)
        return out


def specs() -> Dict[str, Spec]:
    """All daily tables of the three reading groups. Paths from configs/contests/frame_v3b.yaml `sources`."""
    c = ST.fv()["sources"]
    keep = R1.keep_columns()
    out: Dict[str, Spec] = {}
    out["telemetry"] = Spec("telemetry", "CORE", c["telemetry"], "core9", keep["telemetry"], label="fleet telemetry (13 readings)")
    out["events"] = Spec("events", "EVENTS", c["events"], "ev3", keep["events"], label="D3 events")
    out["system_events"] = Spec("system_events", "EVENTS", c["system_events"], "ev3", keep["system_events"], label="D3 system events")
    for name, v in c["new"].items():
        out[name] = Spec(name, "NEW", v["globs"], "new5", v.get("columns"), clip=bool(v.get("clip", False)), nan_days=v.get("nan_days", []), label=v.get("label", name))
    return out


def _datecol(names: Dict[str, str]) -> str:
    return "date" if "date" in names else "day"


def numeric_columns(spec: Spec) -> List[str]:
    """Numeric columns of the table (union over its files), keys and flags left out; explicit columns of the spec otherwise."""
    if spec.columns:
        return list(spec.columns)
    c = duckdb.connect()
    seen: Dict[str, int] = {}
    for f in spec.files():
        for r in c.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall():
            if r[0] not in KEYS and (r[1] in NUMERIC or r[1].startswith("DECIMAL")):
                seen[r[0]] = 1
    c.close()
    return list(seen)


def week_of_file(f: str) -> Optional[int]:
    b = os.path.basename(f)
    return int(b[6:8]) if b.startswith("2026-W") else None


def read_days(con, spec: Spec, cols: List[str], lo: pd.Timestamp, hi: pd.Timestamp, pcs_table: Optional[str] = None) -> pd.DataFrame:
    """Daily rows (pc_key, day, cols as DOUBLE) of the table for days in [lo, hi] (hi never after 6 Sep 2026), optionally only for the PCs of the registered table `pcs_table`.
    One row per (PC, day): duplicates are combined with max."""
    hi = min(pd.Timestamp(hi), ST.LAST_READ_DAY)
    iso_lo, iso_hi = lo.isocalendar()[1], hi.isocalendar()[1]
    parts = []
    c2 = duckdb.connect()
    for f in spec.files():
        w = week_of_file(f)
        if w is not None and (w < iso_lo - 1 or w > iso_hi + 1):
            continue
        names = {r[0]: r[1] for r in c2.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
        dc = _datecol(names)
        have = [x for x in cols if x in names]
        if not have:
            continue
        sel = ", ".join(num('t."' + x + '"', x) + f' AS "{x}"' for x in have)
        join = f"JOIN {pcs_table} p USING (pc_key)" if pcs_table else ""
        parts.append(f"SELECT t.pc_key, CAST(t.{dc} AS DATE) AS day, {sel} FROM read_parquet('{f}') t {join} WHERE CAST(t.{dc} AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{hi.date()}'")
    c2.close()
    if not parts:
        return pd.DataFrame(columns=["pc_key", "day"] + cols)
    q = " UNION ALL BY NAME ".join(parts)
    agg = ", ".join(f'max("{x}") AS "{x}"' for x in cols)
    df = con.execute(f"SELECT pc_key, day, {agg} FROM ({q}) GROUP BY pc_key, day").df()
    for x in cols:
        if x not in df.columns:
            df[x] = np.nan
    for d in spec.nan_days:
        df.loc[df["day"] == pd.Timestamp(d), cols] = np.nan
    return df


def daily_stats(con, spec: Spec, cols: List[str], lo: pd.Timestamp, hi: pd.Timestamp, caps: Optional[Dict[str, float]], pop_table: str) -> pd.DataFrame:
    """Fleet statistics per day over the registry-population PCs: count, mean and M2 (sum of squared deviations) of each column (clipped values for the clipped table)."""
    hi = min(pd.Timestamp(hi), ST.LAST_READ_DAY)
    parts = []
    c2 = duckdb.connect()
    for f in spec.files():
        names = {r[0]: r[1] for r in c2.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
        dc = _datecol(names)
        have = [x for x in cols if x in names]
        if not have:
            continue
        sel = []
        for x in cols:
            if x in have:
                v = num(f't."{x}"', x)
                if caps is not None and x in caps:
                    v = f"(CASE WHEN {v} > {caps[x]!r} THEN {caps[x]!r} ELSE {v} END)"
            else:
                v = "CAST(NULL AS DOUBLE)"
            sel.append(f'{v} AS "{x}"')
        parts.append(f"SELECT CAST(t.{dc} AS DATE) AS day, {', '.join(sel)} FROM read_parquet('{f}') t JOIN {pop_table} p USING (pc_key) "
                     f"WHERE CAST(t.{dc} AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{hi.date()}'")
    c2.close()
    q = " UNION ALL BY NAME ".join(parts)
    agg = ", ".join(f'count("{x}") AS n__{i}, avg("{x}") AS m__{i}, var_pop("{x}") * count("{x}") AS q__{i}' for i, x in enumerate(cols))
    df = con.execute(f"SELECT day, {agg} FROM ({q}) GROUP BY day ORDER BY day").df()
    for d in spec.nan_days:
        df = df[df["day"] != pd.Timestamp(d)]
    return df.set_index("day")


def week_params(ds: pd.DataFrame, ncols: int, end: pd.Timestamp, days: List[pd.Timestamp]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For the days of a window: the index of each day's ISO week, and MU, SD [weeks, columns] of that week from its days on or before `end` only."""
    wk = [d.isocalendar()[:2] for d in days]
    uniq = list(dict.fromkeys(wk))
    MU = np.full((len(uniq), ncols), np.nan)
    SD = np.full((len(uniq), ncols), np.nan)
    for j, w in enumerate(uniq):
        sel = ds.loc[[d for d in ds.index if d.isocalendar()[:2] == w and d <= end]]
        if not len(sel):
            continue
        n = np.stack([sel[f"n__{i}"].to_numpy(float) for i in range(ncols)], axis=1)
        m = np.stack([sel[f"m__{i}"].to_numpy(float) for i in range(ncols)], axis=1)
        q = np.stack([sel[f"q__{i}"].to_numpy(float) for i in range(ncols)], axis=1)
        nt = np.nansum(n, 0)
        with np.errstate(all="ignore"):
            mean = np.nansum(n * m, 0) / nt
            M2 = np.nansum(q, 0) + np.nansum(n * (m - mean[None, :]) ** 2, 0)
            sd = np.sqrt(M2 / np.maximum(nt - 1, 1))
        MU[j], SD[j] = mean, sd
    idx = np.array([uniq.index(w) for w in wk])
    return idx, MU, SD


def to_array(df: pd.DataFrame, pcs: pd.Index, cols: List[str], a: pd.Timestamp) -> np.ndarray:
    """[PC, 43, column] float32 array of the daily values."""
    A = np.full((len(pcs), ST.SPAN, len(cols)), np.nan, dtype=np.float32)
    if len(df):
        idx = pcs.get_indexer(df["pc_key"])
        off = (pd.to_datetime(df["day"]) - a).dt.days.to_numpy()
        ok = (idx >= 0) & (off >= 0) & (off < ST.SPAN)
        A[idx[ok], off[ok], :] = df[cols].to_numpy(dtype=np.float64)[ok].astype(np.float32)
    return A


def standardise(A: np.ndarray, idx: np.ndarray, MU: np.ndarray, SD: np.ndarray) -> np.ndarray:
    """(value - week mean) / week SD per day; a week with SD 0 gives 0; a day without a week statistic stays missing."""
    mu, sd = MU[idx][None, :, :], SD[idx][None, :, :]
    with np.errstate(all="ignore"):
        Z = np.where(sd > 0, (A - mu) / np.where(sd > 0, sd, 1.0), np.where(np.isnan(sd), np.nan, 0.0))
    return np.where(np.isnan(A), np.nan, Z).astype(np.float32)


def summaries_new5(A: np.ndarray) -> np.ndarray:
    """[PC, column, 5]: mean, max, last, trend (least-squares slope per day), ndays (days with a value)."""
    n, T, k = A.shape
    valid = ~np.isnan(A)
    cnt = valid.sum(1)
    has = cnt > 0
    out = np.full((n, k, 5), np.nan, dtype=np.float32)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mean = np.nanmean(A, 1)
        out[:, :, 0] = mean
        out[:, :, 1] = np.nanmax(A, 1)
    last = A[np.arange(n)[:, None], T - 1 - np.argmax(valid[:, ::-1, :], 1), np.arange(k)[None, :]]
    out[:, :, 2] = np.where(has, last, np.nan)
    t = np.arange(T, dtype=np.float64)[None, :, None]
    xm = np.where(has, (t * valid).sum(1) / np.maximum(cnt, 1), 0.0)
    dx = np.where(valid, t - xm[:, None, :], 0.0)
    sxx = (dx ** 2).sum(1)
    vz = np.where(valid, A, 0.0).astype(np.float64)
    slope = np.where(sxx > 0, (dx * (vz - np.where(has, mean, 0.0)[:, None, :])).sum(1) / np.where(sxx > 0, sxx, 1.0), 0.0)
    out[:, :, 3] = np.where(has, slope, np.nan)
    out[:, :, 4] = cnt
    return out


SUMMARY_NAMES = {"core9": ["mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum"], "ev3": ["mean", "max", "last"], "new5": ["mean", "max", "last", "trend", "ndays"]}


def summarise(A: np.ndarray, kind: str, sign: Optional[np.ndarray] = None) -> np.ndarray:
    if kind == "core9":
        return R1.summaries9(A, sign)
    if kind == "ev3":
        return R1.summaries3(A)
    return summaries_new5(A)


def input_name(spec: Spec, col: str, summ: str) -> str:
    if spec.group == "CORE":
        return f"core__{col}_{summ}"
    if spec.group == "EVENTS":
        return f"{'ev' if spec.name == 'events' else 'se'}__{col}_{summ}"
    return f"nw_{spec.name}__{col}_{summ}"


# ------------------------------------------------------------------------------------------------ caps of the top-process table
def top_caps(con, spec: Spec, cols: List[str]) -> Dict[str, Any]:
    """99.9th percentile of each column over the PC-days of the training weeks W22-W31; the sparse columns (percentile 0) take the cap of metric_max."""
    tr = ST.fv()["blocks"]["train"]
    fs = [f for f in spec.files() if week_of_file(f) is not None and tr[0] <= week_of_file(f) <= tr[1]]
    q = ", ".join("quantile_cont(" + num('"' + c + '"', c) + f', 0.999) AS "{c}"' for c in cols)
    allv = {k: float(v) for k, v in con.execute(f"SELECT {q} FROM read_parquet({fs}, union_by_name=true)").df().iloc[0].items()}
    caps = {c: (allv[c] if allv[c] > 0 else allv["metric_max"]) for c in cols}
    n = con.execute(f"SELECT count(*), count(metric_max) FROM read_parquet({fs}, union_by_name=true)").fetchone()
    cl = con.execute("SELECT " + ", ".join("count(*) FILTER (WHERE " + num('"' + c + '"', c) + f' > {caps[c]!r}) AS "{c}"' for c in cols) + f" FROM read_parquet({fs}, union_by_name=true)").df().iloc[0]
    return {"caps": caps, "cap_all_values": allv, "pcdays": int(n[0]), "pcdays_with_metric_max": int(n[1]), "clipped_in_training_weeks": {c: int(cl[c]) for c in cols}}


def make_pop_table(con) -> str:
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    con.register("pop_df", reg[reg["in_population"]][["pc_key"]])
    con.execute("CREATE OR REPLACE TEMP TABLE pop AS SELECT * FROM pop_df")
    return "pop"


# ------------------------------------------------------------------------------------------------ the builder
class Builder:
    """Builds the window summaries of the reading groups for a set of (PC, Saturday) rows."""

    def __init__(self, con, columns: Dict[str, List[str]], caps: Dict[str, float], daystats_dir, gap: int):
        self.con, self.cols, self.caps, self.dir, self.gap = con, columns, caps, daystats_dir, gap
        self.specs = specs()
        self._ds: Dict[str, pd.DataFrame] = {}
        self.clipped: Dict[str, set] = {}

    def stats(self, name: str) -> pd.DataFrame:
        """Fleet daily statistics of a table (computed once, saved under the frame folder)."""
        if name in self._ds:
            return self._ds[name]
        p = self.dir / f"daystats_{name}.parquet"
        if p.exists():
            self._ds[name] = pd.read_parquet(p)
        else:
            sp = self.specs[name]
            pop = make_pop_table(self.con)
            lo = ST.window(ST.ref_day(int(ST.fv()["first_week"])), 3)[0]
            lo = lo - timedelta(days=lo.weekday())                  # whole ISO weeks: the first week of the first window keeps its earlier days
            ds = daily_stats(self.con, sp, self.cols[name], lo, ST.LAST_READ_DAY, self.caps if sp.clip else None, pop)
            ds.to_parquet(p)
            self._ds[name] = ds
        return self._ds[name]

    def build(self, rows: pd.DataFrame, groups: Tuple[str, ...], variants: Tuple[str, ...] = ("raw", "week"), chunk: int = 25000, log=print) -> Dict[str, Dict[str, pd.DataFrame]]:
        """{variant: {group: DataFrame of inputs aligned with `rows`}}. `rows` has pc_key and ref_day."""
        rows = rows.reset_index(drop=True)
        names: Dict[str, List[str]] = {}
        for sname, sp in self.specs.items():
            if sp.group in groups:
                kind_names = SUMMARY_NAMES[sp.summaries]
                names[sname] = [input_name(sp, c, s) for c in self.cols[sname] for s in kind_names]
        out = {v: {g: None for g in groups} for v in variants}
        store = {v: {s: np.full((len(rows), len(n)), np.nan, dtype=np.float32) for s, n in names.items()} for v in variants}
        sign_bad = set(ST.fv()["bad_low"])
        for S, sub_idx in rows.groupby("ref_day").groups.items():
            S = pd.Timestamp(S)
            a, end = ST.window(S, self.gap)
            days = [a + timedelta(days=i) for i in range(ST.SPAN)]
            sub_all = np.asarray(sub_idx)
            for c0 in range(0, len(sub_all), chunk):
                sel = sub_all[c0:c0 + chunk]
                pcs = pd.Index(rows.loc[sel, "pc_key"].to_numpy())
                self.con.register("pcs_df", pd.DataFrame({"pc_key": pcs}))
                self.con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT * FROM pcs_df")
                for sname in names:
                    sp = self.specs[sname]
                    cols = self.cols[sname]
                    df = read_days(self.con, sp, cols, a, end, "pcs")
                    if sp.clip:
                        for cname in cols:
                            hit = df[cname] > self.caps[cname]
                            if hit.any():
                                self.clipped.setdefault(cname, set()).update(zip(df.loc[hit, "pc_key"], df.loc[hit, "day"]))
                            df[cname] = df[cname].where(~hit, self.caps[cname])
                    A = to_array(df, pcs, cols, a)
                    del df
                    sign = np.array([-1.0 if c in sign_bad else 1.0 for c in cols])
                    for v in variants:
                        if v == "week":
                            idx, MU, SD = week_params(self.stats(sname), len(cols), end, days)
                            X = standardise(A, idx, MU, SD)
                        else:
                            X = A
                        S_ = summarise(X, sp.summaries, sign)
                        if sname in ("battery", "wifi"):          # no battery (or wireless) reading in the window: every input of the table is missing (also the number of days); for the battery the flag pf_has_battery_reading says it
                            S_[:, :, 4] = np.where(S_[:, :, 4] == 0, np.nan, S_[:, :, 4])
                        store[v][sname][sel, :] = S_.reshape(len(sel), -1)
                    del A
            log(f"inputs {S.date()} gap {self.gap}: {len(sub_all)} rows")
        for v in variants:
            for g in groups:
                cols_g, mats = [], []
                for sname, sp in self.specs.items():
                    if sp.group == g and sname in names:
                        cols_g += names[sname]
                        mats.append(store[v][sname])
                out[v][g] = pd.DataFrame(np.concatenate(mats, axis=1), columns=cols_g) if mats else pd.DataFrame(index=range(len(rows)))
        return out


# ------------------------------------------------------------------------------------------------ source coverage by week
def weekly_coverage(con, spec: Spec, cols: List[str]) -> pd.DataFrame:
    """Per ISO week W16-W36: number of non-missing values of each column over the whole table (fleet), for the input rule 'values in every week W16-W36'."""
    lo, hi = pd.Timestamp("2026-04-13"), ST.LAST_READ_DAY
    parts = []
    c2 = duckdb.connect()
    for f in spec.files():
        names = {r[0]: r[1] for r in c2.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
        dc = _datecol(names)
        have = [x for x in cols if x in names]
        sel = ", ".join(num('"' + x + '"', x) + f' AS "{x}"' if x in have else f'CAST(NULL AS DOUBLE) AS "{x}"' for x in cols)
        parts.append(f"SELECT CAST({dc} AS DATE) AS day, {sel} FROM read_parquet('{f}') WHERE CAST({dc} AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{hi.date()}'")
    c2.close()
    q = " UNION ALL BY NAME ".join(parts)
    agg = ", ".join(f'count("{x}") AS "{x}"' for x in cols)
    df = con.execute(f"SELECT strftime(day, '%G-W%V') AS wk, {agg} FROM ({q}) GROUP BY 1 ORDER BY 1").df()
    return df.set_index("wk")
