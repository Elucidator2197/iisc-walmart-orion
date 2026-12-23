"""MAC_CHECK_V1: generic Mac-versus-Windows analysis of one table (coverage, days per PC, fill per column, 43-day windows). Read only; aggregates only.

A table is described by a TableSpec: its files (week files W16-W36 and snapshot files), the key column (pc_key, or host for the host-keyed tables of data/incoming), the date column, the columns
to test (the frame's own numeric columns for the frame tables, every column for the others). A value is *filled* when it is a finite number after the frame's own reading rule (-99999 / 99999 are
no reading; battery health above 120 and cycles 65535 are no reading), or, for a text column, when it is not NULL and not a missing marker (No Results, Sensor Error, Not Collected, N/A, TSE-Error ...).
"""
from __future__ import annotations

import time
from datetime import date
from typing import Dict, List, Optional, Sequence

import duckdb
import numpy as np
import pandas as pd

import common as C

NUMERIC_TYPES = ("DOUBLE", "FLOAT", "REAL", "BIGINT", "INTEGER", "HUGEINT", "SMALLINT", "TINYINT", "UBIGINT", "UINTEGER", "UTINYINT", "USMALLINT", "DECIMAL")
SKIP_COLUMNS = {"date", "day", "week", "snap_date", "sentinel_day", "pc_key", "host"}
WINDOW_WEEKS = [22, 27, 32, 36]                        # Saturdays used for the window-level share of eligible PCs with a value (first, middle of train, first of validation, last)
LO_ALL = date(2026, 4, 13)                             # Monday of W16
LO_WIN = C.FIRST_WINDOW_DAY


class TableSpec:
    def __init__(self, tid: str, group: str, family: str, label: str, files: List[str], key: str = "pc_key", cols: Optional[Sequence[str]] = None, datecol: Optional[str] = None,
                 nan_days: Sequence[str] = (), unit: str = "day", windows: bool = False, folder: str = "", note: str = ""):
        self.tid, self.group, self.family, self.label, self.files = tid, group, family, label, files
        self.key, self.cols, self.datecol, self.nan_days, self.unit, self.windows = key, list(cols) if cols else None, datecol, tuple(nan_days), unit, windows
        self.folder, self.note = folder, note


def _is_num(t: str) -> bool:
    t = t.upper()
    return any(t.startswith(p) for p in NUMERIC_TYPES)


def build_view(con: duckdb.DuckDBPyConnection, spec: TableSpec, meta: duckdb.DuckDBPyConnection) -> List[dict]:
    """Create TEMP VIEW src(k, d, wk, v0..vn) for the spec and return the column records [{name, kind, idx}] (kind: num, text or flag).
    Every value column is aliased v<i> inside each file's SELECT, so a table column called k, d or wk cannot collide with the helper columns."""
    infos = []
    colrec: Dict[str, dict] = {}
    for f in spec.files:
        names = {r[0]: r[1] for r in meta.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
        if spec.key not in names:
            continue
        if spec.unit == "day":
            dc = spec.datecol or ("date" if "date" in names else "day" if "day" in names else None)
            if dc is None or dc not in names:
                continue
        cols = spec.cols if spec.cols is not None else [n for n in names if n not in SKIP_COLUMNS]
        for c in cols:
            if c in names and c not in colrec:
                t = names[c]
                colrec[c] = {"name": c, "kind": "num" if _is_num(t) else "text" if t.upper().startswith("VARCHAR") else "flag", "idx": len(colrec)}
        infos.append((f, names, cols))
    parts: List[str] = []
    for f, names, cols in infos:
        if spec.unit == "week":
            wcol = spec.datecol or "week"
            dexpr = "CAST(NULL AS DATE)"
            wk = f'try_cast(substr(CAST(t."{wcol}" AS VARCHAR), 7, 2) AS INTEGER)'
            yr = f'try_cast(substr(CAST(t."{wcol}" AS VARCHAR), 1, 4) AS INTEGER)'
            where = f"{yr} = 2026 AND {wk} BETWEEN 16 AND 36"
            wkexpr = wk
        else:
            dc = spec.datecol or ("date" if "date" in names else "day")
            dexpr = f'try_cast(t."{dc}" AS DATE)'
            where = f"{dexpr} BETWEEN DATE '{LO_ALL}' AND DATE '{C.LAST_READ_DAY}'"
            wkexpr = f"weekofyear({dexpr})"
        sel = []
        for c in cols:
            if c not in names:
                continue
            ref = f't."{c}"'
            kind = colrec[c]["kind"]
            t = names[c]
            if _is_num(t):
                e = C.num(ref, c)
            elif t.upper().startswith("VARCHAR"):
                e = f"(CASE WHEN {C.usable_text(ref)} THEN 1.0 ELSE NULL END)"
            else:
                e = f"(CASE WHEN {ref} IS NOT NULL THEN 1.0 ELSE NULL END)"
            if spec.nan_days and spec.unit == "day":
                days = ", ".join(f"DATE '{x}'" for x in spec.nan_days)
                e = f"(CASE WHEN {dexpr} IN ({days}) THEN NULL ELSE {e} END)"
            sel.append(f'{e} AS v{colrec[c]["idx"]}')
        extra = (", " + ", ".join(sel)) if sel else ""
        parts.append(f"SELECT t.\"{spec.key}\" AS k, {dexpr} AS d, {wkexpr} AS wk{extra} FROM read_parquet('{f}') t WHERE {where}")
    if not parts:
        raise RuntimeError(f"no usable file for {spec.tid}")
    recs = sorted(colrec.values(), key=lambda r: r["idx"])
    inner = " UNION ALL BY NAME ".join(parts)
    con.execute(f"CREATE OR REPLACE TEMP VIEW src AS SELECT * FROM ({inner})")
    return recs


def _join_cls(spec: TableSpec, alias: str = "p", col: str = "k") -> str:
    return f"cls.{'host' if spec.key == 'host' else 'pc_key'} = {alias}.{col}"


def coverage(con: duckdb.DuckDBPyConnection, spec: TableSpec) -> pd.DataFrame:
    """Per class: PCs with rows in W22-W36, days (or weeks) per PC, share of the eligible PCs with 1+ and 7+ days (weeks: a row in the presence week) in the windows of the Saturdays W22-W36."""
    weeks = range(C.FIRST_WEEK, C.LAST_WEEK + 1)
    if spec.unit == "day":
        sel = [f"count(*) FILTER (WHERE d BETWEEN DATE '{C.window(C.saturday(w))[0]}' AND DATE '{C.window(C.saturday(w))[1]}') AS c{w}" for w in weeks]
        con.execute(f"CREATE OR REPLACE TEMP TABLE pc_days AS SELECT k, count(*) FILTER (WHERE d BETWEEN DATE '{C.monday(C.FIRST_WEEK)}' AND DATE '{C.sunday(C.LAST_WEEK)}') AS n_period, "
                    f"{', '.join(sel)} FROM (SELECT DISTINCT k, d FROM src WHERE d BETWEEN DATE '{LO_WIN}' AND DATE '{C.LAST_READ_DAY}') GROUP BY k")
        per_k = ", ".join(f"count(*) FILTER (WHERE t.c{w} >= {C.MIN_DAYS}) AS e{w}, count(*) FILTER (WHERE t.c{w} >= {C.MIN_DAYS} AND coalesce(p.c{w}, 0) >= {C.MIN_DAYS}) AS d7_{w}, "
                          f"count(*) FILTER (WHERE t.c{w} >= {C.MIN_DAYS} AND coalesce(p.c{w}, 0) >= 1) AS d1_{w}" for w in weeks)
    else:
        # presence tables: one row per PC and ISO week; the frame reads the flag of the last full ISO week before the window end = week(S) - 1
        sel = [f"count(*) FILTER (WHERE wk = {w - 1}) AS c{w}" for w in weeks]
        con.execute(f"CREATE OR REPLACE TEMP TABLE pc_days AS SELECT k, count(*) FILTER (WHERE wk BETWEEN {C.FIRST_WEEK} AND {C.LAST_WEEK}) AS n_period, {', '.join(sel)} "
                    f"FROM (SELECT DISTINCT k, wk FROM src) GROUP BY k")
        per_k = ", ".join(f"count(*) FILTER (WHERE t.c{w} >= {C.MIN_DAYS}) AS e{w}, count(*) FILTER (WHERE t.c{w} >= {C.MIN_DAYS} AND coalesce(p.c{w}, 0) >= 1) AS d7_{w}, "
                          f"count(*) FILTER (WHERE t.c{w} >= {C.MIN_DAYS} AND coalesce(p.c{w}, 0) >= 1) AS d1_{w}" for w in weeks)
    cov = con.execute(f"""
    SELECT coalesce(cls.cls, 'not in registry') AS klass, count(*) AS pcs_covered, median(p.n_period) AS median_units, quantile_cont(p.n_period, 0.25) AS p25_units,
           quantile_cont(p.n_period, 0.75) AS p75_units, avg(p.n_period) AS mean_units
    FROM pc_days p LEFT JOIN cls ON {_join_cls(spec)} WHERE p.n_period > 0 GROUP BY 1""").df()
    el = con.execute(f"""
    SELECT cls.cls AS klass, {per_k} FROM cls JOIN tel_cnt t ON t.pc_key = cls.pc_key LEFT JOIN pc_days p ON {_join_cls(spec)} GROUP BY cls.cls""").df()
    rows = []
    for r in el.itertuples(index=False):
        d = r._asdict()
        s7 = [d[f"d7_{w}"] / d[f"e{w}"] if d[f"e{w}"] else np.nan for w in weeks]
        s1 = [d[f"d1_{w}"] / d[f"e{w}"] if d[f"e{w}"] else np.nan for w in weeks]
        rows.append({"klass": d["klass"], "eligible_pcs_mean_over_saturdays": float(np.mean([d[f"e{w}"] for w in weeks])), "share_7plus_days_mean": float(np.nanmean(s7)),
                     "share_7plus_days_min": float(np.nanmin(s7)), "share_7plus_days_max": float(np.nanmax(s7)), "share_1plus_days_mean": float(np.nanmean(s1)),
                     "share_1plus_days_min": float(np.nanmin(s1)), "share_1plus_days_max": float(np.nanmax(s1)),
                     "share_7plus_first_saturday": s7[0], "share_7plus_last_saturday": s7[-1]})
    out = cov.merge(pd.DataFrame(rows), on="klass", how="outer")
    return out


def fill(con: duckdb.DuckDBPyConnection, spec: TableSpec, recs: List[dict]) -> pd.DataFrame:
    """Per class and column: rows in W22-W36, filled share, weeks of W16-W36 with a value, min and max (numeric columns)."""
    if not recs:
        return pd.DataFrame()
    aggs = []
    for r in recs:
        i = r["idx"]
        aggs.append(f"count(*) FILTER (WHERE isfinite(v{i})) AS f{i}")
        if r["kind"] == "num":
            aggs.append(f"min(v{i}) FILTER (WHERE isfinite(v{i})) AS lo{i}")
            aggs.append(f"max(v{i}) FILTER (WHERE isfinite(v{i})) AS hi{i}")
    wcol = "wk"
    q = (f"SELECT coalesce(cls.cls, 'not in registry') AS klass, src.{wcol} AS w, count(*) AS n_rows, {', '.join(aggs)} FROM src LEFT JOIN cls ON {_join_cls(spec, 'src')} "
         f"WHERE src.{wcol} BETWEEN 16 AND 36 GROUP BY 1, 2")
    df = con.execute(q).df()
    out = []
    for klass, g in df.groupby("klass"):
        per = g[g["w"].between(C.FIRST_WEEK, C.LAST_WEEK)]
        n = int(per["n_rows"].sum())
        for r in recs:
            i = r["idx"]
            f_all = int(per[f"f{i}"].sum())
            weeks_with = int((g[f"f{i}"] > 0).sum())
            rec = {"klass": klass, "column": r["name"], "kind": r["kind"], "rows_W22_W36": n, "filled_rows": f_all, "fill": (f_all / n) if n else np.nan, "weeks_with_values_W16_W36": weeks_with}
            if r["kind"] == "num":
                lo, hi = g[f"lo{i}"].min(), g[f"hi{i}"].max()
                rec["min"], rec["max"] = lo, hi
            out.append(rec)
    return pd.DataFrame(out)


def windows(con: duckdb.DuckDBPyConnection, spec: TableSpec, recs: List[dict]) -> pd.DataFrame:
    """Per class and column: share of the eligible PCs (7+ telemetry days in the window) with at least one filled value in their 43-day window, for the Saturdays W22, W27, W32, W36."""
    if not recs:
        return pd.DataFrame()
    inner, outer = [], []
    for w in WINDOW_WEEKS:
        a, b = C.window(C.saturday(w))
        outer.append(f"count(*) FILTER (WHERE t.c{w} >= {C.MIN_DAYS}) AS e{w}")
        for r in recs:
            i = r["idx"]
            inner.append(f"max(CASE WHEN d BETWEEN DATE '{a}' AND DATE '{b}' AND isfinite(v{i}) THEN 1 ELSE 0 END) AS w{w}_{i}")
            outer.append(f"sum(coalesce(q.w{w}_{i}, 0)) FILTER (WHERE t.c{w} >= {C.MIN_DAYS}) AS s{w}_{i}")
    con.execute(f"CREATE OR REPLACE TEMP TABLE pc_win AS SELECT k, {', '.join(inner)} FROM src WHERE d BETWEEN DATE '{LO_WIN}' AND DATE '{C.LAST_READ_DAY}' GROUP BY k")
    df = con.execute(f"SELECT cls.cls AS klass, {', '.join(outer)} FROM cls JOIN tel_cnt t ON t.pc_key = cls.pc_key LEFT JOIN pc_win q ON {_join_cls(spec, 'q')} GROUP BY cls.cls").df()
    rows = []
    for r0 in df.itertuples(index=False):
        d = r0._asdict()
        for r in recs:
            rec = {"klass": d["klass"], "column": r["name"]}
            for w in WINDOW_WEEKS:
                rec[f"window_value_share_W{w}"] = d[f"s{w}_{r['idx']}"] / d[f"e{w}"] if d[f"e{w}"] else np.nan
            rows.append(rec)
    con.execute("DROP TABLE IF EXISTS pc_win")
    return pd.DataFrame(rows)


def analyze(con: duckdb.DuckDBPyConnection, meta: duckdb.DuckDBPyConnection, spec: TableSpec, with_fill: bool = True) -> dict:
    t0 = time.time()
    C.guard(spec.tid)
    recs = build_view(con, spec, meta)
    t1 = time.time()
    cov = coverage(con, spec)
    t2 = time.time()
    fl = fill(con, spec, recs) if with_fill else pd.DataFrame()
    t3 = time.time()
    wn = windows(con, spec, recs) if (spec.windows and spec.unit == "day") else pd.DataFrame()
    t4 = time.time()
    for df in (cov, fl, wn):
        if len(df):
            df.insert(0, "table_id", spec.tid)
    C.log(f"{spec.tid}: files {len(spec.files)}, columns {len(recs)}; coverage {t2 - t1:.0f}s, fill {t3 - t2:.0f}s, windows {t4 - t3:.0f}s")
    return {"coverage": cov, "fill": fl, "windows": wn, "seconds": {"view": t1 - t0, "coverage": t2 - t1, "fill": t3 - t2, "windows": t4 - t3, "total": t4 - t0}, "columns": len(recs), "files": len(spec.files)}
