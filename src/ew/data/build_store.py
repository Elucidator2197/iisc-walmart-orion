"""Build the Orion telemetry store, the PC registry and the extra tables from the raw files (steps D1, D2, D4).

Ported from _archive/scripts/p11g_build_store.py and build_fleet_store.py. The real stores were built and checked
on 25 Oct; the real-data entry point `rebuild_real_stores` refuses to run without rebuild=True and was NOT run in
AG3. Everything here takes its folders as arguments, so it is tested on a tiny raw fixture only.

  telemetry  one file per ISO week: one row per PC (pc_key) and day with the 15 readings. Weeks before the uniform
             fleet pull come from every core_readings_daily pull (rows filed under the ISO week of their own day,
             duplicates of a PC-day merged by the maximum of each reading); the uniform weeks come from the four
             fleet_uniform core tables (parsing rules as an SQL macro).
  registry   one row per PC: salted key of the lower-cased full name, short host, case variants, ambiguity, serials,
             latest profile, population flag and reason.
  extras     every extra pull -> <out>/extra/<pull>__<table>/<week>.parquet.
Names: Orion named PCs by their full domain name in Sep-Oct 2025 and by the short name later, so a name whose
full-name key is not a registry PC takes the key of the registry PC with the same short host (unify).
Settings: configs/data.yaml (ingest, readings, store).
"""

from __future__ import annotations

import glob
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.core.privacy import key as pc_key

_DATA = config.load_section("data")
METRICS: List[str] = list(_DATA["readings"]["METRICS"])
_ING = _DATA["ingest"]


def connect(tmp_dir: Optional[Path] = None, threads: int = 8, memory: str = "8GB"):
    """A DuckDB connection with bounded memory (spill folder inside the output tree)."""
    import duckdb
    con = duckdb.connect(config={"threads": threads, "memory_limit": memory, "max_temp_directory_size": "6GB"})
    if tmp_dir is not None:
        tmp_dir.mkdir(parents=True, exist_ok=True)
        con.execute(f"SET temp_directory='{tmp_dir}'")
    con.execute("SET preserve_insertion_order=false")
    return con


def weeks_between(a: str, b: str) -> List[str]:
    """ISO week labels from a to b inclusive (a, b like '2025-W37')."""
    d = pd.date_range(pd.Timestamp.fromisocalendar(int(a[:4]), int(a[-2:]), 1),
                      pd.Timestamp.fromisocalendar(int(b[:4]), int(b[-2:]), 1), freq="7D")
    return [f"{x.isocalendar()[0]}-W{x.isocalendar()[1]:02d}" for x in d]


def iso_week_of(day) -> str:
    iso = pd.Timestamp(day).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


# ------------------------------------------------------------------------------------------------ names
def namemap(con, files: List[str], col: str = "computer_name") -> pd.DataFrame:
    """Distinct lower-cased trimmed names in the raw files and their salted PC keys."""
    n = con.execute(
        f"SELECT DISTINCT lower(trim(CAST({col} AS VARCHAR))) AS n FROM read_json({files}, format='newline_delimited', "
        f"columns={{'{col}': 'VARCHAR'}}, ignore_errors=true) WHERE {col} IS NOT NULL AND trim({col}) != ''").df()
    n["k"] = [pc_key(x, "pc") for x in n["n"]]
    return n


def unify(nk: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """Give every name the key of the one registry PC with the same short host (see module text).

    base: the registry built from device details (pc_key, host, ambiguous).
    """
    keys = set(base["pc_key"])
    ok = base[~base["ambiguous"]]
    cnt = base.groupby("host")["pc_key"].nunique()
    uniq = ok[ok["host"].isin(cnt[cnt == 1].index)].set_index("host")["pc_key"]
    uniq = uniq[~uniq.index.duplicated()]
    sh = nk["n"].str.split(".").str[0]
    move = ~nk["k"].isin(keys) & sh.isin(uniq.index)
    nk = nk.copy()
    nk["k_full"] = nk["k"]
    nk.loc[move, "k"] = sh[move].map(uniq)
    nk["unified"] = move
    rest = ~nk["k"].isin(keys) & (nk["n"] != sh)
    nk.loc[rest, "k"] = [pc_key(x, "pc") for x in sh[rest]]
    nk.loc[rest, "unified"] = True
    dom = nk.loc[~nk["k_full"].isin(keys)].assign(sh=sh, dom=nk["n"].str.partition(".")[2])
    nk.attrs["short_hosts_with_several_domains"] = int((dom.groupby("sh")["dom"].nunique() > 1).sum())
    return nk


# ------------------------------------------------------------------------------------------------ telemetry
def telemetry_core_week(con, files: List[str], nk: pd.DataFrame, wk: str, out: Path) -> Dict[str, Any]:
    """One telemetry week from the core_readings_daily pulls: rows filed by the ISO week of their own day."""
    con.register("NK", nk)
    spec = ", ".join([f"'{c}': 'VARCHAR'" for c in ("computer_name", "load_date")] + [f"'{m}': 'DOUBLE'" for m in METRICS])
    y, w = int(wk[:4]), int(wk[-2:])
    mon = pd.Timestamp.fromisocalendar(y, w, 1)
    near = {iso_week_of(mon + pd.Timedelta(days=k)) for k in (-7, 0, 7)}
    fl = [f for f in files if Path(f).parts[-2] in near]
    if not fl:
        return {"rows": 0, "pcs": 0, "source": "raw core_readings_daily"}
    q = (f"""SELECT NK.k AS pc_key, split_part(NK.n, '.', 1) AS host, CAST(substr(r.load_date, 1, 10) AS DATE) AS date,
             {', '.join('r.' + m for m in METRICS)}, regexp_extract(r.filename, '/([a-z_0-9]+)\\.jsonl', 1) AS pulls
             FROM read_json({fl}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true, filename=true) r
             JOIN NK ON NK.n = lower(trim(r.computer_name))
             WHERE TRY_CAST(substr(r.load_date, 1, 10) AS DATE) IS NOT NULL
               AND strftime(CAST(substr(r.load_date, 1, 10) AS DATE), '%G-W%V') = '{wk}'""")
    return _write_week(con, q, out, wk, "raw core_readings_daily")


def _write_week(con, query: str, out: Path, wk: str, source: str) -> Dict[str, Any]:
    dst = out / f"{wk}.parquet"
    agg = ", ".join(f"CAST(max({m}) AS FLOAT) AS {m}" for m in METRICS)
    con.execute(f"""COPY (SELECT pc_key, first(host) AS host, CAST(date AS TIMESTAMP) AS date, {agg},
                          string_agg(DISTINCT pulls, '+') AS pulls
                          FROM ({query}) GROUP BY pc_key, date ORDER BY pc_key, date)
                    TO '{dst}' (FORMAT PARQUET, COMPRESSION ZSTD)""")
    n = con.execute(f"SELECT count(*), count(DISTINCT pc_key) FROM read_parquet('{dst}')").fetchone()
    return {"rows": int(n[0]), "pcs": int(n[1]), "source": source}


def register_value_macro(con) -> None:
    """The SQL macro pv(): sentinels and errors -> NULL, 'less than N' -> N/2, 'a-b' -> midpoint, else the first number with its sign; the 'no reading' marker -99999 (and 99999) -> NULL (step 14)."""
    miss = ", ".join("'" + m.replace("'", "''") + "'" for m in sorted(_ING["_MISSING"]))
    con.execute(f"""CREATE OR REPLACE MACRO pv(v) AS NULLIF(NULLIF(CASE
        WHEN v IS NULL THEN NULL
        WHEN lower(trim(v)) IN ({miss}) OR lower(trim(v)) LIKE 'not available%' OR lower(v) LIKE '%error%' THEN NULL
        WHEN lower(trim(v)) LIKE 'less than%' THEN TRY_CAST(NULLIF(regexp_extract(v, '\\d+(?:\\.\\d+)?'), '') AS DOUBLE) / 2
        WHEN regexp_matches(v, '^\\s*(\\d+(?:\\.\\d+)?)\\s*-\\s*(\\d+(?:\\.\\d+)?)\\s*$') THEN
            (CAST(regexp_extract(v, '^\\s*(\\d+(?:\\.\\d+)?)\\s*-\\s*(\\d+(?:\\.\\d+)?)\\s*$', 1) AS DOUBLE)
             + CAST(regexp_extract(v, '^\\s*(\\d+(?:\\.\\d+)?)\\s*-\\s*(\\d+(?:\\.\\d+)?)\\s*$', 2) AS DOUBLE)) / 2
        ELSE (CASE WHEN regexp_matches(trim(v), '^-\\s*\\d') THEN -1.0 ELSE 1.0 END) * TRY_CAST(NULLIF(regexp_extract(v, '\\d+(?:\\.\\d+)?'), '') AS DOUBLE) END, -99999), 99999)""")


def _src(raw_orion: Path, table: str, wk: str, cols: List[str], pull: str):
    f = raw_orion / table / wk / f"{pull}.jsonl.gz"
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in cols)
    return f"read_json('{f}', format='newline_delimited', columns={{{spec}}}, ignore_errors=true)"


def telemetry_uniform_week(con, raw_orion: Path, wk: str, out: Path, pull: str = "fleet_uniform") -> Dict[str, Any]:
    """One telemetry week from the four core tables of the uniform fleet pull."""
    register_value_macro(con)
    pf, df, ev = _ING["PERF_FIELDS"], _ING["DETAIL_FIELDS"], _ING["EVENT_CATS"]
    key = "lower(trim(computer_name)) AS n, substr(load_date, 1, 10) AS d"
    ok = "computer_name IS NOT NULL AND trim(computer_name) != '' AND length(substr(load_date, 1, 10)) = 10"
    perf = ", ".join(f"max(pv({f})) AS {m}" for m, f in pf.items())
    det = ", ".join(f"max(pv({f})) AS {m}" for m, f in df.items())
    cats = ", ".join(f"coalesce(sum(v) FILTER (WHERE cat = '{c}'), 0) AS {m}" for c, m in ev.items())
    sql = f"""
    WITH perf AS (SELECT {key}, {perf} FROM {_src(raw_orion, 'device_performance_daily_summary', wk, ['computer_name', 'load_date'] + list(pf.values()), pull)}
                  WHERE {ok} GROUP BY 1, 2),
         det AS (SELECT {key}, {det} FROM {_src(raw_orion, 'device_daily_detail', wk, ['computer_name', 'load_date'] + list(df.values()), pull)}
                 WHERE {ok} GROUP BY 1, 2),
         ev0 AS (SELECT {key}, lower(coalesce(event_category, '')) AS cat, max(pv(event_match_count)) AS v
                 FROM {_src(raw_orion, 'device_performance_event_daily_summary', wk, ['computer_name', 'load_date', 'event_category', 'event_match_count'], pull)}
                 WHERE {ok} GROUP BY 1, 2, 3),
         ev AS (SELECT n, d, coalesce(sum(v) FILTER (WHERE v IS NOT NULL AND cat != '' AND NOT starts_with(cat, '[')), 0) AS event_total,
                {cats} FROM ev0 GROUP BY 1, 2),
         cr0 AS (SELECT {key}, coalesce(process_name, '') AS p, max(pv(crash_count)) AS v
                 FROM {_src(raw_orion, 'application_crash_daily_log', wk, ['computer_name', 'load_date', 'process_name', 'crash_count'], pull)}
                 WHERE {ok} GROUP BY 1, 2, 3),
         cr AS (SELECT n, d, coalesce(sum(v), 0) AS crash_count FROM cr0 GROUP BY 1, 2),
         pres AS (SELECT n, d FROM perf UNION SELECT n, d FROM det UNION SELECT n, d FROM ev0 UNION SELECT n, d FROM cr0)
    SELECT pres.n, split_part(pres.n, '.', 1) AS host, CAST(pres.d AS DATE) AS date,
           {', '.join(f'CAST(perf.{m} AS FLOAT) AS {m}' for m in pf)},
           {', '.join(f'CAST(det.{m} AS FLOAT) AS {m}' for m in df)},
           CAST(coalesce(ev.event_total, 0) AS FLOAT) AS event_total,
           {', '.join(f'CAST(coalesce(ev.{m}, 0) AS FLOAT) AS {m}' for m in ev.values())},
           CAST(coalesce(cr.crash_count, 0) AS FLOAT) AS crash_count
    FROM pres LEFT JOIN perf USING (n, d) LEFT JOIN det USING (n, d) LEFT JOIN ev USING (n, d) LEFT JOIN cr USING (n, d)
    WHERE TRY_CAST(pres.d AS DATE) IS NOT NULL"""
    t = con.execute(sql).df()
    t.insert(0, "pc_key", t["n"].map({n: pc_key(n, "pc") for n in t["n"].unique()}))
    t = t.drop(columns="n")
    t["pulls"] = pull
    t = t[["pc_key", "host", "date"] + METRICS + ["pulls"]]
    t["date"] = pd.to_datetime(t["date"])
    out.mkdir(parents=True, exist_ok=True)
    t.sort_values(["pc_key", "date"]).to_parquet(out / f"{wk}.parquet", index=False, compression="zstd")
    return {"rows": int(len(t)), "pcs": int(t["pc_key"].nunique()), "source": f"raw {pull}"}


# ------------------------------------------------------------------------------------------------ registry
def registry_from_device_detail(con, raw_orion: Path, wks: List[str], kept_chassis: List[str],
                                pull: str = "fleet_uniform") -> pd.DataFrame:
    """One row per PC from the device-detail files of the given weeks (build_fleet_store.registry)."""
    cols = ["computer_name", "load_date", "serial_number", "is_virtual", "model", "manufacturer", "chassis_type", "operating_system"]
    union = " UNION ALL ".join(f"SELECT * FROM {_src(raw_orion, 'device_daily_detail', wk, cols, pull)}" for wk in wks
                               if (raw_orion / 'device_daily_detail' / wk / f'{pull}.jsonl.gz').exists())
    v = con.execute(f"""SELECT lower(trim(computer_name)) AS n, computer_name AS exact,
          list(DISTINCT lower(trim(serial_number))) AS serials, min(substr(load_date, 1, 10)) AS first_day,
          max(substr(load_date, 1, 10)) AS last_day, arg_max(is_virtual, load_date) AS is_virtual,
          arg_max(model, load_date) AS model, arg_max(manufacturer, load_date) AS manufacturer,
          arg_max(chassis_type, load_date) AS chassis_type, arg_max(operating_system, load_date) AS operating_system
        FROM ({union}) WHERE computer_name IS NOT NULL AND trim(computer_name) != '' GROUP BY 1, 2""").df()
    junk = set(_ING["JUNK_SERIALS"])
    v["serials"] = v["serials"].map(lambda xs: sorted({x for x in xs if x and x not in junk}))
    rows = []
    for n, g in v.groupby("n", sort=False):
        sets = [set(x) for x in g["serials"] if x]
        disjoint = any(not (a & b) for i, a in enumerate(sets) for b in sets[i + 1:])
        last = g.sort_values("last_day").iloc[-1]
        rows.append({"pc_key": pc_key(n, "pc"), "host": n.split(".")[0], "case_variants": len(g), "ambiguous": bool(disjoint),
                     "serials": sorted(set().union(*sets)) if sets else [], "first_day": g["first_day"].min(),
                     "last_day": g["last_day"].max(),
                     **{c: last[c] for c in ("is_virtual", "model", "manufacturer", "chassis_type", "operating_system")}})
    reg = pd.DataFrame(rows)
    reg["names_for_short_host"] = reg.groupby("host")["pc_key"].transform("nunique")
    os_ = reg["operating_system"].fillna("").str.lower()
    reason = np.select(
        [reg["ambiguous"], reg["is_virtual"].fillna("").eq("Yes"),
         os_.str.contains("mac") | reg["manufacturer"].fillna("").str.lower().str.contains("apple"),
         ~os_.str.contains("windows"), ~reg["chassis_type"].fillna("").isin(kept_chassis)],
        ["ambiguous name (case variants with disjoint serials)", "virtual machine", "Mac", "not Windows",
         "chassis type not among store PCs"], default="in")
    reg["exclusion"] = reason
    reg["in_population"] = reason == "in"
    return reg


def add_retired_pcs(con, reg: pd.DataFrame, telemetry_dir: Path, retired: pd.DataFrame, all_retired: pd.DataFrame) -> pd.DataFrame:
    """Add every other PC key of the telemetry: retired Windows PCs (in the population), retired Macs / VMs / others
    (their type, not in the population) and PCs with no profile anywhere."""
    tel = sorted(glob.glob(str(telemetry_dir / "*.parquet")))
    k = con.execute(f"SELECT pc_key, first(host) AS host, min(date) AS first_day, max(date) AS last_day, "
                    f"string_agg(DISTINCT pulls, '+') AS pulls FROM read_parquet({tel}) GROUP BY pc_key").df()
    miss = k[~k["pc_key"].isin(set(reg["pc_key"]))].copy()
    rp = retired.copy()
    rp["host"] = rp["host"].astype(str).str.lower().str.strip()
    ar = all_retired.copy()
    ar["host"] = ar["host"].astype(str).str.lower().str.strip()
    ar = ar.drop_duplicates("host").set_index("host")
    rph = set(rp["host"])

    def group(h):
        if h in rph:
            return "retired"
        if h in ar.index:
            r = ar.loc[h]
            os_, ch = str(r["operating_system"]).lower(), str(r["chassis_type"])
            if "mac" in os_ or ch.startswith(("Mac", "iMac")):
                return "Mac (retired)"
            if str(r["is_virtual"]) == "Yes" or ch == "Virtual":
                return "virtual machine (retired)"
            return "other (retired)"
        return "no profile (seen only before 1 Feb or only in history pulls)"

    miss["exclusion"] = [group(h) for h in miss["host"]]
    for c in ("chassis_type", "operating_system", "is_virtual"):
        miss[c] = miss["host"].map(ar[c]) if c in ar.columns else None
    miss["in_population"] = miss["exclusion"].eq("retired")
    miss["ambiguous"] = False
    miss["case_variants"] = 1
    miss["first_day"] = pd.to_datetime(miss["first_day"]).dt.strftime("%Y-%m-%d")
    miss["last_day"] = pd.to_datetime(miss["last_day"]).dt.strftime("%Y-%m-%d")
    miss["serials"] = [[] for _ in range(len(miss))]
    out = pd.concat([reg, miss.drop(columns=["pulls"])], ignore_index=True)
    out["names_for_short_host"] = out.groupby("host")["pc_key"].transform("nunique")
    return out


def profile_history(con, raw_orion: Path, wks: List[str], pull: str = "fleet_uniform") -> pd.DataFrame:
    """(pc_key, day, model, manufacturer, chassis_type, operating_system) per change of the device profile."""
    cols = ["computer_name", "load_date", "serial_number", "is_virtual", "model", "manufacturer", "chassis_type", "operating_system"]
    union = " UNION ALL ".join(f"SELECT * FROM {_src(raw_orion, 'device_daily_detail', wk, cols, pull)}" for wk in wks
                               if (raw_orion / 'device_daily_detail' / wk / f'{pull}.jsonl.gz').exists())
    h = con.execute(f"""SELECT lower(trim(computer_name)) AS n, model, manufacturer, chassis_type, operating_system,
          min(substr(load_date, 1, 10)) AS day FROM ({union}) WHERE computer_name IS NOT NULL GROUP BY 1, 2, 3, 4, 5""").df()
    h["host"] = h["n"].map(lambda n: pc_key(n, "pc"))
    h = h.drop(columns="n")
    h["day"] = pd.to_datetime(h["day"], errors="coerce")
    return h.dropna(subset=["day"])


# ------------------------------------------------------------------------------------------------ extras
def build_extras(con, raw_orion: Path, out: Path, nk: pd.DataFrame) -> Dict[str, Any]:
    """Every extra pull -> out/extra/<pull>__<table>/<week>.parquet (names replaced by salted PC keys)."""
    groups: Dict[Any, List[str]] = {}
    for f in glob.glob(str(raw_orion / "*" / "*" / "d3_*.jsonl.gz")):
        p = Path(f)
        groups.setdefault((p.name.split(".")[0], p.parts[-3]), []).append(f)
    con.register("NK", nk)
    stats = {}
    for (pull, tab), fl in sorted(groups.items()):
        d = out / "extra" / f"{pull}__{tab}"
        d.mkdir(parents=True, exist_ok=True)
        for f in sorted(fl):
            wk = Path(f).parts[-2]
            dst = d / f"{wk}.parquet"
            if dst.exists():
                continue
            per = "week" if tab == "device_user_all_weekly" else "date"
            dexpr = "r.wk AS week" if per == "week" else "CAST(substr(CAST(r.day AS VARCHAR), 1, 10) AS DATE) AS date"
            keep_id = tab in ("device_extra_daily", "storage_predictions", "stability_predictions", "slowness_predictions",
                              "remediation_actions", "tanium_targets", "slowness_tanium_targets", "stability_tanium_targets")
            drop = ["computer_name", "host"] + ([] if keep_id else ["computer_id", "serial"])
            have = list(con.execute(f"DESCRIBE SELECT * FROM read_json('{f}', format='newline_delimited', sample_size=20000)").df()["column_name"])
            ex = ", ".join(c for c in drop if c in have)
            con.execute(f"""COPY (SELECT NK.k AS pc_key, {dexpr}, r.* EXCLUDE ({ex})
                                  FROM read_json('{f}', format='newline_delimited', union_by_name=true, sample_size=20000) r
                                  LEFT JOIN NK ON NK.n = lower(trim(CAST(r.computer_name AS VARCHAR))))
                            TO '{dst}' (FORMAT PARQUET, COMPRESSION ZSTD)""")
        n = con.execute(f"SELECT count(*), count(DISTINCT pc_key) FROM read_parquet('{d}/*.parquet')").fetchone()
        stats[f"{pull}/{tab}"] = {"files": len(fl), "rows": int(n[0]), "pcs": int(n[1])}
    return stats


# ------------------------------------------------------------------------------------------------ orchestration
def build_fleet_store(raw_dir: Path, out_dir: Path, first_week: str, last_week: str, uniform_first: str,
                      kept_chassis: List[str], retired: pd.DataFrame, all_retired: pd.DataFrame, log=print) -> Dict[str, Any]:
    """Telemetry weeks, registry and profile history into out_dir (a fleet store folder). Returns the build record."""
    raw_orion = raw_dir / "orion"
    tel = out_dir / "telemetry"
    tel.mkdir(parents=True, exist_ok=True)
    con = connect(out_dir / "_tmp")
    wks = weeks_between(first_week, last_week)
    uniform = [w for w in wks if w >= uniform_first]
    base = registry_from_device_detail(con, raw_orion, uniform, kept_chassis)
    base.to_parquet(out_dir / "pcs_base.parquet", index=False)
    core_files = sorted(glob.glob(str(raw_orion / "core_readings_daily" / "*" / "*.jsonl.gz")))
    nk = unify(namemap(con, core_files), base) if core_files else pd.DataFrame(columns=["n", "k", "unified"])
    stats: Dict[str, Any] = {}
    for wk in wks:
        t0 = time.time()
        if wk in uniform:
            stats[wk] = telemetry_uniform_week(con, raw_orion, wk, tel)
        else:
            stats[wk] = telemetry_core_week(con, core_files, nk, wk, tel) if core_files else {"rows": 0, "pcs": 0}
        stats[wk]["seconds"] = round(time.time() - t0, 2)
        log(wk, stats[wk])
    reg = add_retired_pcs(con, base, tel, retired, all_retired)
    reg.to_parquet(out_dir / "pcs.parquet", index=False)
    profile_history(con, raw_orion, uniform).to_parquet(out_dir / "profile_history.parquet", index=False)
    record = {"telemetry": stats, "pcs": int(len(reg)), "in_population": int(reg["in_population"].sum()),
              "by_exclusion": {k: int(v) for k, v in reg["exclusion"].value_counts().items()}}
    (out_dir / "_build.json").write_text(json.dumps(record, indent=1, default=str))
    con.close()
    return record


def rebuild_real_stores(rebuild: bool = False) -> None:
    """The real-data command. It refuses to run without rebuild=True; AG3 did not run it (the 25 Oct stores are final)."""
    if not rebuild:
        raise RuntimeError("refusing to rebuild the 25 Oct stores: pass rebuild=True (--rebuild) only if you mean it; "
                           "the real stores were built and checked on 25 Oct")
    raise NotImplementedError("the real rebuild needs the retired-PC files of data/incoming; use build_fleet_store() "
                              "with explicit folders. It is not part of AG3.")
