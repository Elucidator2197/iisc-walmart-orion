#!/usr/bin/env python3
"""Prompt 11g add-on inputs: window summaries of a daily table for every row of a frame, with no look-ahead.

For a row with window end E (reference day - gap) and span S, the inputs are computed over the table's days
[E - S, E] only (the same window as the 135 inputs): per column mean, max and last value, plus the number of days
with data ('<group>__days'; 0 = no data in the window). Weekly tables (users) use the ISO weeks that end on or before E
(the week of E - 6). Text columns are coded: ordinal for risk / severity levels, 0 / 1 for flags, a stable crc32 code
for other categories (latest value in the window). The table is filtered to the frame's PCs first (bounded memory).
"""

import glob
import zlib
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXTRA = ROOT / "data/fleet_2026-10-25/extra"
LAST_WEEK = "2026-W39"
ORD = {"low": 1, "medium": 2, "moderate": 2, "high": 3, "critical": 4, "none": 0, "pass": 1, "fail": 0, "true": 1, "false": 0}


def con_():
    c = duckdb.connect(config={"threads": 8, "memory_limit": "6GB", "max_temp_directory_size": "3GB"})
    c.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    c.execute("SET preserve_insertion_order=false")
    return c


def table_dir(pull, tab):
    return EXTRA / f"{pull}__{tab}"


NUMERIC = ("INT", "DOUBLE", "FLOAT", "DECIMAL", "BIGINT", "HUGEINT", "BOOLEAN")


def schemas(pull, tab):
    """{file: {column: type}} for the table's week files up to W39 (types differ between weeks when a column is empty)."""
    con = duckdb.connect()
    out = {}
    for f in sorted(x for x in table_dir(pull, tab).glob("*.parquet") if x.stem <= LAST_WEEK):
        d = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").df()
        out[str(f)] = dict(zip(d["column_name"], d["column_type"]))
    con.close()
    return out


def columns(pull, tab):
    """column -> 'num' if it is numeric in any week file (an all-empty week may type it JSON / VARCHAR), else 'txt'."""
    ty = {}
    for sc in schemas(pull, tab).values():
        for c, t in sc.items():
            ty[c] = "num" if ty.get(c) == "num" or any(n in t for n in NUMERIC) else "txt"
    return ty


def window(frame, pull, tab, span, cols=None, group=None, id_map=None, aggs=("mean", "max", "last"), where=None):
    """Matrix (rows of `frame`) and names. frame needs host, end_day (int days since 1970-01-01). `where`: an extra SQL
    condition on the table's rows (alias t), e.g. to leave out days whose data are not full."""
    group = group or f"{pull}__{tab}"
    sch = schemas(pull, tab)
    types = columns(pull, tab)
    skip = {"pc_key", "date", "week", "wk", "day", "host", "computer_id", "serial", "computer_name"}
    cols = cols or [c for c in types if c not in skip]
    num = [c for c in cols if types[c] == "num"]
    txt = [c for c in cols if c not in num]
    con = con_()
    q = pd.DataFrame({"i": np.arange(len(frame)), "host": frame["host"].astype(str).to_numpy(),
                      "e": pd.to_datetime(frame["end_day"].astype(int), unit="D").to_numpy()})
    q["s"] = q["e"] - pd.to_timedelta(span, unit="D")
    con.register("Q", q)
    con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))
    fl = sorted(sch)                                                                       # W40-W43 never read
    if id_map is not None:
        con.register("M", id_map)

    def one(f):                                       # per week file: its own types cast to one schema
        have = sch[f]
        parts = [f"TRY_CAST(t.\"{c}\" AS DOUBLE) AS \"{c}\"" if c in have else f"CAST(NULL AS DOUBLE) AS \"{c}\"" for c in num]
        parts += [f"lower(trim(CAST(t.\"{c}\" AS VARCHAR))) AS \"{c}\"" if c in have else f"CAST(NULL AS VARCHAR) AS \"{c}\"" for c in txt]
        idc = "CAST(t.computer_id AS VARCHAR)" if "computer_id" in have else "CAST(NULL AS VARCHAR)"
        flt = "" if id_map is not None else " WHERE t.pc_key IN (SELECT pc_key FROM H)"       # the frame's PCs only (bounded memory)
        return (f"SELECT t.pc_key AS pc_key, {idc} AS computer_id, t.date AS date{', ' + ', '.join(parts) if parts else ''} FROM read_parquet('{f}') t{flt}")
    # streamed, never materialised: a full table (up to 88M rows) would spill to disk (Prompt 11g step 6)
    src = f"({' UNION ALL '.join(one(f) for f in fl)})"
    sel = ", ".join([f"t.\"{c}\"" for c in num + txt])
    key = "coalesce(t.pc_key, M.pc_key)" if id_map is not None else "t.pc_key"
    join_m = "LEFT JOIN M ON M.computer_id = t.computer_id" if id_map is not None else ""
    T = (f"(SELECT {key} AS pc_key, CAST(t.date AS DATE) AS d{', ' + sel if sel else ''} FROM {src} t {join_m} "
         f"WHERE {key} IN (SELECT pc_key FROM H){' AND (' + where + ')' if where else ''})")
    parts = []
    for c in num:
        if "mean" in aggs:
            parts.append(f"avg(\"{c}\") AS \"{group}__{c}__mean\"")
        if "max" in aggs:
            parts.append(f"max(\"{c}\") AS \"{group}__{c}__max\"")
        if "last" in aggs:
            parts.append(f"arg_max(\"{c}\", d) AS \"{group}__{c}__last\"")
    for c in txt:
        parts.append(f"arg_max(\"{c}\", d) AS \"{group}__{c}__last_txt\"")
    agg = ", ".join(parts + [f"count(DISTINCT d) AS \"{group}__days\""])
    out = con.execute(f"""SELECT Q.i, {agg} FROM Q JOIN {T} T ON T.pc_key = Q.host AND T.d BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE)
                          GROUP BY Q.i""").df()
    con.close()
    full = pd.DataFrame({"i": np.arange(len(frame))}).merge(out, on="i", how="left").drop(columns="i")
    for c in [c for c in full.columns if c.endswith("__last_txt")]:
        v = full[c]
        o = v.map(ORD)
        full[c.replace("__last_txt", "__code")] = np.where(o.notna(), o, [np.nan if pd.isna(x) else float(zlib.crc32(str(x).encode()) % 100003) for x in v])
        full = full.drop(columns=c)
    full[f"{group}__days"] = full[f"{group}__days"].fillna(0)
    X = full.to_numpy(float)
    X[~np.isfinite(X)] = np.nan
    return X, list(full.columns)


def id_map():
    """computer_id -> pc_key from the device extras (prediction rows without a PC name)."""
    d = table_dir("d3_device_extra", "device_extra_daily")
    con = con_()
    m = con.execute(f"""SELECT CAST(computer_id AS VARCHAR) AS computer_id, arg_max(pc_key, date) AS pc_key FROM read_parquet({sorted(str(x) for x in d.glob('*.parquet') if x.stem <= LAST_WEEK)})
                        WHERE computer_id IS NOT NULL AND pc_key IS NOT NULL GROUP BY 1""").df()
    con.close()
    return m
