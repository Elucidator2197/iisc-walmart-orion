"""Add-on input groups beyond the 135 core inputs (PLAN 2.7, C5): window summaries of the extra daily tables.

For a row with window end E (reference day - gap) and span S, a group's inputs are computed over the table's days
[E - S, E] only (the same window as the 135 inputs): per numeric column mean, max and last value, plus the number of
days with data ('<group>__days'; 0 = no data in the window, and the inputs are then NaN, never filled with 0).
Weekly tables (users) use the ISO weeks that end on or before E. Text columns are coded: ordinal for risk / severity
levels, 0 / 1 for flags, a stable crc32 code for other categories (latest value in the window). Week files after
addons.last_week (W39) are never read, so no locked-test week can reach a group.
Ported from _archive/scripts/p11g_addons_lib.py and p11g_step6_addons.py (group builders). Which group reads which
table, and every setting, is in configs/frame.yaml (addons). One group is added to B's winner at a time and kept only
if it passes the add-on rule (+0.02, better on 3 of 4 folds); that contest is run by a later prompt.
"""

from __future__ import annotations

import glob
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew.cases import folds as FO
from ew.core import config, paths

_FRAME = config.load_section("frame")
_AD = _FRAME["addons"]
LAST_WEEK = _AD["last_week"]
NUMERIC = ("INT", "DOUBLE", "FLOAT", "DECIMAL", "BIGINT", "HUGEINT", "BOOLEAN")


def _con():
    from ew.data.build_store import connect
    return connect(None, memory="6GB")


def table_dir(pull: str, tab: str) -> Path:
    """The store's extra table, or (STEP 3C check 10e) a daily table built from the raw pulls under data/features/addon_tables/ when the store has none."""
    d = paths.get_fleet_store() / "extra" / f"{pull}__{tab}"
    if d.is_dir():
        return d
    built = paths.get_features_dir() / "addon_tables" / f"{pull}__{tab}"
    return built if built.is_dir() else d


def week_files(pull: str, tab: str, last_week: Optional[str] = None) -> List[str]:
    """Week files of one extra table up to `last_week` (default LAST_WEEK, W39; later weeks are never listed).

    Only the frozen models, after the freeze marker exists, ask for a later week (the locked test and the live check read the counts of W40 to W43)."""
    last = last_week or LAST_WEEK
    return sorted(str(x) for x in table_dir(pull, tab).glob("*.parquet") if x.stem <= last)


def schemas(pull: str, tab: str, last_week: Optional[str] = None) -> Dict[str, Dict[str, str]]:
    """{file: {column: type}} (types differ between weeks when a column is empty)."""
    import duckdb
    con = duckdb.connect()
    out = {}
    for f in week_files(pull, tab, last_week):
        d = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").df()
        out[f] = dict(zip(d["column_name"], d["column_type"]))
    con.close()
    return out


def column_kinds(pull: str, tab: str) -> Dict[str, str]:
    """column -> 'num' if numeric in any week file, else 'txt'."""
    ty: Dict[str, str] = {}
    for sc in schemas(pull, tab).values():
        for c, t in sc.items():
            ty[c] = "num" if ty.get(c) == "num" or any(n in t for n in NUMERIC) else "txt"
    return ty


def _queries(frame: pd.DataFrame, span: int) -> pd.DataFrame:
    q = pd.DataFrame({"i": np.arange(len(frame)), "host": frame["pc_key"].astype(str).to_numpy(),
                      "e": pd.to_datetime(frame["end_day"].astype(int), unit="D").to_numpy()})
    q["s"] = q["e"] - pd.to_timedelta(span, unit="D")
    return q


CHUNK_ROWS = 50_000          # frame rows per DuckDB query: the full frame (485,056 rows) in one join ran out of memory at the 6 GB limit (ROUNDS step 0c)


def window(frame: pd.DataFrame, pull: str, tab: str, span: int, cols: Optional[Sequence[str]] = None, group: Optional[str] = None,
           aggs: Sequence[str] = ("mean", "max", "last"), where: Optional[str] = None) -> Tuple[np.ndarray, List[str]]:
    """Matrix (one row per frame row) and names. frame needs pc_key and end_day (days since 1970-01-01).

    The rows are queried CHUNK_ROWS at a time (every row is independent of the others, so the matrix is the same as one query over all rows)."""
    if len(frame) <= CHUNK_ROWS:
        return _window(frame, pull, tab, span, cols, group, aggs, where)
    parts, names = [], None
    for a in range(0, len(frame), CHUNK_ROWS):
        X, n = _window(frame.iloc[a:a + CHUNK_ROWS].reset_index(drop=True), pull, tab, span, cols, group, aggs, where)
        if names is None:
            names = n
        assert n == names, "the add-on columns of two chunks differ"
        parts.append(X)
    return np.vstack(parts), names


def _window(frame: pd.DataFrame, pull: str, tab: str, span: int, cols: Optional[Sequence[str]] = None, group: Optional[str] = None,
            aggs: Sequence[str] = ("mean", "max", "last"), where: Optional[str] = None) -> Tuple[np.ndarray, List[str]]:
    FO.assert_readable([LAST_WEEK])
    group = group or f"{pull}__{tab}"
    sch = schemas(pull, tab)
    types = column_kinds(pull, tab)
    skip = set(_AD["skip_columns"])
    cols = list(cols) if cols else [c for c in types if c not in skip]
    num = [c for c in cols if types.get(c) == "num"]
    txt = [c for c in cols if c not in num]
    con = _con()
    q = _queries(frame, span)
    con.register("Q", q)
    con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))

    def one(f):  # per week file: its own types cast to one schema
        have = sch[f]
        parts = [f"TRY_CAST(t.\"{c}\" AS DOUBLE) AS \"{c}\"" if c in have else f"CAST(NULL AS DOUBLE) AS \"{c}\"" for c in num]
        parts += [f"lower(trim(CAST(t.\"{c}\" AS VARCHAR))) AS \"{c}\"" if c in have else f"CAST(NULL AS VARCHAR) AS \"{c}\"" for c in txt]
        return (f"SELECT t.pc_key AS pc_key, t.date AS date{', ' + ', '.join(parts) if parts else ''} "
                f"FROM read_parquet('{f}') t WHERE t.pc_key IN (SELECT pc_key FROM H)")

    src = "(" + " UNION ALL ".join(one(f) for f in sorted(sch)) + ")"
    sel = ", ".join(f"t.\"{c}\"" for c in num + txt)
    cond = f" AND ({where})" if where else ""
    T = (f"(SELECT t.pc_key AS pc_key, CAST(t.date AS DATE) AS d{', ' + sel if sel else ''} FROM {src} t "
         f"WHERE t.pc_key IN (SELECT pc_key FROM H){cond})")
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
    aliases = [p.rsplit(" AS ", 1)[1].strip('"') for p in parts] + [f"{group}__days"]
    out = con.execute(f"""SELECT Q.i, {agg} FROM Q JOIN {T} T ON T.pc_key = Q.host AND T.d BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE)
                          GROUP BY Q.i""").df()
    con.close()
    out = out.reindex(columns=["i"] + aliases)                       # a chunk with no data at all still has every column (all NaN, days 0)
    full = pd.DataFrame({"i": np.arange(len(frame))}).merge(out, on="i", how="left").drop(columns="i")
    ordinal = _AD["ordinal_words"]
    for c in [c for c in full.columns if c.endswith("__last_txt")]:
        v = full[c]
        o = v.map(ordinal)
        full[c.replace("__last_txt", "__code")] = np.where(
            o.notna(), o, [np.nan if pd.isna(x) else float(zlib.crc32(str(x).encode()) % 100003) for x in v])
        full = full.drop(columns=c)
    full[f"{group}__days"] = full[f"{group}__days"].fillna(0)
    X = full.to_numpy(float)
    X[~np.isfinite(X)] = np.nan
    return X, list(full.columns)


def group_table(frame: pd.DataFrame, span: int, name: str, spec: Dict[str, Any]) -> Tuple[np.ndarray, List[str]]:
    where = _AD[spec["where"]] if spec.get("where") else None
    return window(frame, spec["pull"], spec["table"], span, cols=spec.get("cols"), group=name,
                  aggs=tuple(spec.get("aggs", ("mean", "max", "last"))), where=where)


def group_targets(frame: pd.DataFrame, span: int, name: str, spec: Dict[str, Any]) -> Tuple[np.ndarray, List[str]]:
    parts = [window(frame, spec["pull"], t, span, cols=["tag_count"], group=f"targets_{t}", aggs=("max",)) for t in spec["tables"]]
    return np.column_stack([p[0] for p in parts]), [n for p in parts for n in p[1]]


def group_presence(frame: pd.DataFrame, span: int, name: str, spec: Dict[str, Any]) -> Tuple[np.ndarray, List[str]]:
    """Top-100 driver and app presence flags on the last full ISO week before the window end ('safe week')."""
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "host", "ambiguous"])
    ok = reg[~reg["ambiguous"].astype(bool)]
    n = ok.groupby("host")["pc_key"].nunique()
    hk = ok[ok["host"].isin(n[n == 1].index)].drop_duplicates("host").set_index("host")["pc_key"]
    e = pd.to_datetime(frame["end_day"].astype(int), unit="D")
    last_sunday = e - pd.to_timedelta((e.dt.weekday + 1) % 7, unit="D")
    iso = last_sunday.dt.isocalendar()
    safe = (iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)).to_numpy()
    top = int(_AD["presence_top"])
    out, names = [], []
    for kind in ("drivers", "apps"):
        p = pd.read_parquet(paths.get_root() / _AD["presence_dir"] / f"{kind}_presence.parquet")
        p = p[p["week"] <= LAST_WEEK]
        p["pc_key"] = p["host"].map(hk)
        p = p.dropna(subset=["pc_key"]).drop(columns="host").drop_duplicates(["pc_key", "week"]).set_index(["pc_key", "week"])
        cols = [f"r{i}" for i in range(1, top + 1)]
        j = pd.DataFrame({"pc_key": frame["pc_key"].to_numpy(), "week": safe}).join(p[cols], on=["pc_key", "week"])
        out.append(j[cols].to_numpy(float))
        names += [f"presence_{kind}__{c}" for c in cols]
    X = np.column_stack(out)
    d = np.isfinite(X).any(axis=1).astype(float)
    X = np.nan_to_num(X, nan=0.0)
    X[d == 0] = np.nan
    return np.column_stack([X, d]), names + ["presence__days"]


def has_data(X: np.ndarray, names: Sequence[str]) -> np.ndarray:
    """Rows where the group has data in the window (a '__days' column above 0, else any finite input)."""
    d = [i for i, n in enumerate(names) if n.endswith("__days")]
    if d:
        return (np.nan_to_num(X[:, d]) > 0).any(axis=1)
    return np.isfinite(X).any(axis=1)


BUILDERS = {"table": group_table, "targets": group_targets, "presence": group_presence}


def group_names() -> List[str]:
    """The groups of configs/frame.yaml (the pool of the extra inputs is made of these)."""
    return list(_AD["groups"])


def extra_groups() -> Dict[str, Dict[str, Any]]:
    """Groups of the add-on contest YAML (`addons.extra_groups`): disk health (SMART) and battery, built from the raw pulls (ew.data.addon_tables). Not in the pool."""
    return dict(config.load_contest_config("addons")["addons"].get("extra_groups") or {})


def all_group_names() -> List[str]:
    return group_names() + [g for g in extra_groups() if g not in _AD["groups"]]


def build_group(frame: pd.DataFrame, span: int, name: str) -> Tuple[np.ndarray, List[str]]:
    """Inputs of one named group for every frame row. Kinds device_detail, drivers and users: see build_special."""
    spec = _AD["groups"].get(name) or extra_groups()[name]
    if spec["kind"] in BUILDERS:
        return BUILDERS[spec["kind"]](frame, span, name, spec)
    return build_special(frame, span, name, spec)


def build_special(frame: pd.DataFrame, span: int, name: str, spec: Dict[str, Any]) -> Tuple[np.ndarray, List[str]]:
    """The three groups that need more than a column summary: device detail with tag flags, driver classes, users."""
    import duckdb
    kind = spec["kind"]
    q = _queries(frame, span)
    con = _con()
    con.register("Q", q)
    con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))
    fl = week_files(spec["pull"], spec["table"])
    if kind == "device_detail":
        X, names = window(frame, spec["pull"], spec["table"], span,
                          cols=[c for c in column_kinds(spec["pull"], spec["table"]) if c not in set(_AD["skip_columns"]) | set(_AD["id_text_columns"])],
                          group="device_detail", aggs=("last", "max"))
        top = con.execute(f"""SELECT tag FROM (SELECT DISTINCT pc_key, trim(unnest(string_split(lower(CAST(custom_tags AS VARCHAR)), ','))) AS tag
                               FROM read_parquet({fl}) WHERE date < DATE '2026-09-28') GROUP BY 1 ORDER BY count(*) DESC LIMIT {int(_AD['top_tags'])}""").df()["tag"].tolist()
        lt = con.execute(f"""WITH t AS (SELECT pc_key, date, lower(CAST(custom_tags AS VARCHAR)) AS tags FROM read_parquet({fl}) WHERE pc_key IN (SELECT pc_key FROM H))
                             SELECT Q.i, arg_max(t.tags, t.date) AS tags FROM Q JOIN t ON t.pc_key = Q.host AND t.date BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE)
                             GROUP BY Q.i""").df()
        con.close()
        tags = pd.Series([None] * len(frame), dtype=object)
        tags.loc[lt["i"].to_numpy()] = lt["tags"].to_numpy()
        sets = tags.map(lambda s: {x.strip() for x in s.split(",")} if isinstance(s, str) else None)
        flags = np.array([[np.nan if s is None else float(t in s) for t in top] for s in sets]).reshape(len(frame), len(top))
        return np.column_stack([X, flags]), names + [f"device_detail__tag_{t}" for t in top]
    if kind == "drivers":
        top = con.execute(f"""SELECT driver_class FROM read_parquet({fl}) WHERE kind = 'first_seen' AND date < DATE '2026-09-28'
                               GROUP BY 1 ORDER BY count(DISTINCT pc_key) DESC LIMIT {int(_AD['top_driver_classes'])}""").df()["driver_class"].tolist()
        con.execute(f"CREATE TABLE T AS SELECT pc_key, date, kind, driver_class, n_versions, n_drivers, driver_age_days_min, driver_age_days_max "
                    f"FROM read_parquet({fl}) WHERE pc_key IN (SELECT pc_key FROM H)")
        piv = ", ".join(f"sum(n_versions) FILTER (WHERE kind = 'first_seen' AND driver_class = '{c.replace(chr(39), chr(39) * 2)}') "
                        f"AS \"drivers__new_versions__{c}\"" for c in top)
        out = con.execute(f"""SELECT Q.i, {piv + ', ' if piv else ''}sum(n_versions) FILTER (WHERE kind = 'first_seen') AS drivers__new_versions__all,
                                     count(DISTINCT driver_class) FILTER (WHERE kind = 'first_seen') AS drivers__classes_changed,
                                     min(driver_age_days_min) AS drivers__age_min, max(driver_age_days_max) AS drivers__age_max,
                                     count(DISTINCT date) AS drivers__days
                              FROM Q JOIN T ON T.pc_key = Q.host AND T.date BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE) GROUP BY Q.i""").df()
        base = con.execute("SELECT Q.i FROM Q JOIN T ON T.pc_key = Q.host AND T.kind = 'baseline' AND T.date <= CAST(Q.e AS DATE) GROUP BY Q.i").df()["i"]
        con.close()
        full = pd.DataFrame({"i": np.arange(len(frame))}).merge(out, on="i", how="left")
        seen = full["i"].isin(set(base))
        for c in full.columns:
            if c.startswith("drivers__new_versions") or c == "drivers__classes_changed":
                full.loc[seen, c] = full.loc[seen, c].fillna(0)
        full["drivers__days"] = np.where(seen | full["drivers__days"].notna(), full["drivers__days"].fillna(0) + seen.astype(int), 0)
        full = full.drop(columns="i")
        return full.to_numpy(float), list(full.columns)
    if kind == "users":
        con.execute(f"""CREATE TABLE T AS SELECT pc_key, CAST(strptime(week || '-7', '%G-W%V-%u') AS DATE) AS wend, lower(CAST("user" AS VARCHAR)) AS u, days
                        FROM read_parquet({fl}) WHERE pc_key IN (SELECT pc_key FROM H)""")
        con.execute("""CREATE TABLE W AS SELECT pc_key, wend, arg_max(u, days) AS top_u, max(days) AS top_days, count(DISTINCT u) AS distinct_users,
                       sum(days) AS user_days FROM T GROUP BY 1, 2""")
        nm = name
        out = con.execute(f"""SELECT Q.i, avg(top_days) AS {nm}__top_user_days_mean, max(top_days) AS {nm}__top_user_days_max,
                                     avg(distinct_users) AS {nm}__distinct_users_mean, max(distinct_users) AS {nm}__distinct_users_max,
                                     avg(user_days) AS {nm}__user_days_mean, max(user_days) AS {nm}__user_days_max,
                                     count(DISTINCT top_u) AS {nm}__distinct_top_users, count(*) AS {nm}__days
                              FROM Q JOIN W ON W.pc_key = Q.host AND W.wend BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE) GROUP BY Q.i""").df()
        con.close()
        full = pd.DataFrame({"i": np.arange(len(frame))}).merge(out, on="i", how="left").drop(columns="i")
        full[f"{nm}__days"] = full[f"{nm}__days"].fillna(0)
        return full.to_numpy(float), list(full.columns)
    con.close()
    raise ValueError(f"unknown add-on group kind '{kind}'")
