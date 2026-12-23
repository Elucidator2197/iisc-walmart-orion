"""Scan of every numeric column of the feature, store and frame tables for "no reading" stand-in values (step 14, 29 Oct 2026; local data only, nothing is pulled).

For each table and numeric column: the number of rows equal to each marker (-99999, 99999, -9999, 9999, 999999, -1, 65535, 4294967295), and every single value held by more than 1% of the
rows with a value that lies more than 10 times away from the 99th percentile of the other values of the column (|v - p99| > 10 * max(|p99|, 1); p99 is an approximate quantile of the column
without that value). Counts are split by chassis type of the PC (Desktop, Notebook, Mini PC, other = every other chassis text and PCs without a registry row). Only week files up to W36
and days up to 6 Sep 2026 are opened (the contest rule of issue_b2: no reading of W37 or later is read). Output: docs/build_log/SENTINEL_SCAN.csv (+ the md written by `write_md`).
"""

from __future__ import annotations

import glob
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths

MARKERS = [-99999, 99999, -9999, 9999, 999999, -1, 65535, 4294967295]
GROUPS = ["Desktop", "Notebook", "Mini PC", "other"]
LAST_DAY = "2026-09-06"
LAST_WEEK = 36
NUMERIC = ("DOUBLE", "BIGINT", "INTEGER", "FLOAT", "HUGEINT", "SMALLINT", "TINYINT", "UBIGINT", "UINTEGER", "UTINYINT", "USMALLINT", "REAL")
SKIP_COLUMNS = {"sentinel_day"}


def chassis_table(con) -> None:
    con.execute(f"""CREATE OR REPLACE TEMP TABLE chassis AS SELECT pc_key,
        any_value(CASE chassis_type WHEN 'Desktop' THEN 'Desktop' WHEN 'Notebook' THEN 'Notebook' WHEN 'Mini PC' THEN 'Mini PC' ELSE 'other' END) AS grp
        FROM read_parquet('{paths.get_fleet_store() / 'pcs.parquet'}') GROUP BY pc_key""")


def _week_ok(f: str) -> bool:
    m = re.search(r"2026-W(\d\d)", os.path.basename(f))
    return m is None or int(m.group(1)) <= LAST_WEEK


def table_list() -> List[Tuple[str, str, List[str]]]:
    """(scope, table name, files) of every table: core telemetry and fleet D3 tables (data/store/fleet), session-1 and session-2 backfill tables, add-on tables, fix_extra."""
    root = paths.get_root()
    out: List[Tuple[str, str, List[str]]] = []

    def add(scope: str, d: Path, name: Optional[str] = None):
        fs = sorted(glob.glob(str(d / "*.parquet"))) if d.is_dir() else [str(d)]
        fs = [f for f in fs if _week_ok(f)]
        if fs:
            out.append((scope, name or d.name, fs))

    fleet = paths.get_fleet_store()
    add("core telemetry", fleet / "telemetry", "telemetry")
    for d in sorted((fleet / "extra").iterdir()):
        add("fleet D3 tables", d)
    for scope, sub in (("backfill_vpn1_tables", "backfill_vpn1_tables"), ("backfill_vpn2_tables", "backfill_vpn2_tables"), ("addon_tables", "addon_tables")):
        for d in sorted((root / "data" / "features" / sub).iterdir()):
            add(scope, d)
    add("fix_extra", root / "data" / "features" / "fix_extra", "fix_extra")
    return out


def numeric_columns(files: List[str]) -> List[str]:
    c = duckdb.connect()
    seen: Dict[str, int] = {}
    for f in files:
        try:
            for r in c.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall():
                if (r[1] in NUMERIC or r[1].startswith("DECIMAL")) and r[0] not in SKIP_COLUMNS:
                    seen[r[0]] = 1
        except duckdb.Error:
            continue
    c.close()
    return list(seen)


def _date_filter(files: List[str]) -> str:
    c = duckdb.connect()
    cols = {r[0] for r in c.execute(f"DESCRIBE SELECT * FROM read_parquet({files}, union_by_name=true)").fetchall()}
    c.close()
    for dc in ("date", "day"):
        if dc in cols:
            return f"WHERE TRY_CAST(t.{dc} AS DATE) <= DATE '{LAST_DAY}'"
    return ""


def _marker_pred(col: str, v: int) -> str:
    if v == 4294967295:
        return f'(abs("{col}" - {v}) <= 1)'           # a FLOAT column stores 4294967296
    return f'("{col}" = {v})'


def scan_source(con, scope: str, name: str, from_sql: str, cols: List[str], log=print, chunk: int = 60) -> pd.DataFrame:
    """Columns in chunks (one query of many hundreds of aggregates runs out of memory)."""
    parts = [_scan_chunk(con, scope, name, from_sql, cols[i:i + chunk], log) for i in range(0, len(cols), chunk)]
    parts = [p for p in parts if len(p)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def _scan_chunk(con, scope: str, name: str, from_sql: str, cols: List[str], log=print) -> pd.DataFrame:
    """Scan `from_sql` (must expose the numeric columns as DOUBLE and `grp`). Returns the long table (one row per column x check with count > 0, or flagged)."""
    sel = []
    for i, c in enumerate(cols):
        sel.append(f'count("{c}") AS nn{i}')
        for j, v in enumerate(MARKERS):
            sel.append(f'count(*) FILTER (WHERE {_marker_pred(c, v)}) AS m{i}_{j}')
    q = f"SELECT grp, count(*) AS n, {', '.join(sel)} FROM ({from_sql}) GROUP BY ROLLUP(grp)"
    r = con.execute(q).df()
    tot = r[r["grp"].isna()].iloc[0]
    by = {g: r[r["grp"] == g].iloc[0] if (r["grp"] == g).any() else None for g in GROUPS}
    n_all = int(tot["n"])
    rows: List[Dict] = []
    for i, c in enumerate(cols):
        nn = int(tot[f"nn{i}"])
        for j, v in enumerate(MARKERS):
            cnt = int(tot[f"m{i}_{j}"])
            if cnt == 0:
                continue
            rec = {"scope": scope, "table": name, "column": c, "check": "marker", "value": v, "rows_table": n_all, "rows_with_value": nn, "count": cnt,
                   "share_of_rows": cnt / n_all, "share_of_rows_with_value": cnt / max(nn, 1)}
            for g in GROUPS:
                x = by[g]
                ng = int(x["n"]) if x is not None else 0
                cg = int(x[f"m{i}_{j}"]) if x is not None else 0
                rec[f"rows_{g}"], rec[f"count_{g}"], rec[f"share_{g}"] = ng, cg, (cg / ng if ng else np.nan)
            rows.append(rec)
    # frequent single values far from the rest
    tk = ", ".join(f'approx_top_k("{c}", 3) AS k{i}' for i, c in enumerate(cols))
    cand = con.execute(f"SELECT {tk} FROM ({from_sql})").df().iloc[0]
    pairs = []
    for i, c in enumerate(cols):
        kv = cand[f"k{i}"]
        for v in (list(kv) if (kv is not None and kv is not pd.NA) else []):
            if v is not None and not (isinstance(v, float) and np.isnan(v)):
                pairs.append((i, c, float(v)))
    if pairs:
        parts = []
        for k, (i, c, v) in enumerate(pairs):
            parts.append(f'count(*) FILTER (WHERE "{c}" = {v!r}) AS c{k}, approx_quantile("{c}", 0.99) FILTER (WHERE "{c}" <> {v!r}) AS q{k}')
        ex = con.execute(f"SELECT {', '.join(parts)} FROM ({from_sql})").df().iloc[0]
        for k, (i, c, v) in enumerate(pairs):
            cnt, q99 = int(ex[f"c{k}"]), ex[f"q{k}"]
            nn = int(tot[f"nn{i}"])
            if nn == 0 or cnt / nn <= 0.01 or q99 is None or np.isnan(q99):
                continue
            if abs(v - q99) > 10 * max(abs(q99), 1.0):
                if any(r["column"] == c and r["check"] == "marker" and r["value"] == v for r in rows):
                    for r in rows:
                        if r["column"] == c and r["check"] == "marker" and r["value"] == v:
                            r["also_far_from_p99"], r["p99_of_others"] = True, float(q99)
                    continue
                rec = {"scope": scope, "table": name, "column": c, "check": "frequent value far from p99", "value": v, "rows_table": n_all, "rows_with_value": nn, "count": cnt,
                       "share_of_rows": cnt / n_all, "share_of_rows_with_value": cnt / nn, "p99_of_others": float(q99), "also_far_from_p99": True}
                x_cnt = con.execute(f'SELECT grp, count(*) FILTER (WHERE "{c}" = {v!r}) FROM ({from_sql}) GROUP BY grp').fetchall()
                xm = {g: n for g, n in x_cnt}
                for g in GROUPS:
                    x = by[g]
                    ng = int(x["n"]) if x is not None else 0
                    rec[f"rows_{g}"], rec[f"count_{g}"], rec[f"share_{g}"] = ng, int(xm.get(g, 0)), (int(xm.get(g, 0)) / ng if ng else np.nan)
                rows.append(rec)
    log(f"scanned {scope} / {name}: {len(cols)} columns, {n_all:,} rows, {len(rows)} hits")
    return pd.DataFrame(rows)


def scan_feature_tables(con, log=lambda m: print(m, flush=True)) -> Tuple[pd.DataFrame, pd.DataFrame]:
    chassis_table(con)
    res, inv = [], []
    for scope, name, files in table_list():
        cols = numeric_columns(files)
        if not cols:
            log(f"{scope} / {name}: no numeric column")
            continue
        sel = ", ".join(f'TRY_CAST(t."{c}" AS DOUBLE) AS "{c}"' for c in cols)
        flt = _date_filter(files)
        from_sql = f"SELECT {sel}, coalesce(g.grp, 'other') AS grp FROM read_parquet({files}, union_by_name=true) t LEFT JOIN chassis g ON g.pc_key = t.pc_key {flt}"
        r = scan_source(con, scope, name, from_sql, cols, log)
        res.append(r)
        inv.append({"scope": scope, "table": name, "files": len(files), "numeric_columns": len(cols)})
    return pd.concat(res, ignore_index=True), pd.DataFrame(inv)


def scan_frame(con, gap_dir: Path, name: str, log=print) -> pd.DataFrame:
    """The frame inputs of one frame (train + validation rows, raw scaling; PROFILE and HISTORY are the same for both scalings). Chassis from the rows file."""
    chassis_table(con)
    res = []
    for g in ("CORE", "EVENTS", "NEW", "PROFILE", "HISTORY"):
        cols0 = None
        qs = []
        for b in ("train", "validation"):
            f = gap_dir / f"inputs_{b}_raw_{g}.parquet"
            if not f.exists():
                continue
            if cols0 is None:
                cols0 = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall() if r[0] != "row"]
            sel = ", ".join(f'TRY_CAST(i."{c}" AS DOUBLE) AS "{c}"' for c in cols0)
            qs.append(f"SELECT {sel}, coalesce(g.grp, 'other') AS grp FROM read_parquet('{f}') i JOIN (SELECT row_number() OVER () - 1 AS row, pc_key FROM read_parquet('{gap_dir / f'rows_{b}.parquet'}')) r "
                      f"ON r.row = i.row LEFT JOIN chassis g ON g.pc_key = r.pc_key")
        if cols0:
            res.append(scan_source(con, f"{name} frame", f"inputs {g}", " UNION ALL ".join(qs), cols0, log))
    return pd.concat(res, ignore_index=True)
