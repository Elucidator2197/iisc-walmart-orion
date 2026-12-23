"""After the Orion back-fill: new tables from the pulled raw files and a coverage and availability check (written in the planning step, NOT run there).

Nothing under data/store or data/raw is changed. New files only:
  data/features/backfill_vpn1_raw/<table>/<week>/backfill_vpn1.jsonl.gz   the day files of data/raw/orion/backfill_vpn1/<table>/ joined by ISO week (the layout ew.data.addon_tables reads)
  data/features/addon_tables/backfill_vpn1__battery_daily|hygiene_daily/<week>.parquet   built by ew.data.addon_tables.build_week with its settings pointed at the back-fill weeks
      (pull name, first week W15, cut-off 2026-07-26): same columns and definitions as the add-on tables of 27 Jul onward (pc_key salted, date, bat_health_pct, bat_cycles, hyg_*)
  data/features/backfill_vpn1_tables/device_performance_daily/<week>.parquet   the device performance daily summary per PC and day (numbers parsed with the add-on rule)
  data/features/backfill_vpn1_tables/<label>_{top_names,presence,changes,snapshots}.parquet   driver and application history, host names replaced by salted pc_key
  docs/build_log/ORION_BACKFILL_COVERAGE.md / .csv   weekly PCs per table against the fleet, and for each training Saturday W22-W31 the share of PCs with data among the PCs that get a ticket of
      the 8 issues in the next 14 days and among healthy PCs matched on the number of days with readings in the 43-day window (the check of the add-on groups: a gap above 2 points = not neutral)

Session 2 (10c) adds, from the files of data/raw/orion/backfill_vpn2 (jobs E, D2, D-extension):
  data/features/backfill_vpn2_tables/<table>/<week>.parquet     job E, aggregate tables: the per-PC-day CSV files (host, day, counts, maxima, means, top-N counts) with pc_key and date
  data/features/backfill_vpn2_raw/<table>/<week>/backfill_vpn2.jsonl.gz and addon_tables/backfill_vpn2__battery_daily|hygiene_daily   job E, raw-copy tables, same builders as above
  data/features/backfill_vpn2_tables/device_performance_daily/, device_daily/   numeric per-PC-day tables of the raw-copy performance and device tables
  data/features/backfill_vpn2_tables/{apps,drivers_ext}_{presence,changes,snapshots,daily_counts}.parquet   job D2 and D-extension (pc_key, week or date, rank columns)
  coverage on every new table: weekly PCs against the fleet, and for each training/validation Saturday W22-W36 the share of PCs with data among the PCs that get a ticket of the 8 issues in the
  next 14 days against matched healthy PCs (flag above 2 points). Nothing from W37 on is read for the check.

  python -m ew.vpn rebuild-orion
"""

from __future__ import annotations

import gzip
import json
import shutil
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from ew.vpn import core as K

NEUTRALITY_LIMIT_POINTS = 2.0
FLAG_POINTS = 10.0
WINDOW_DAYS, GAP_DAYS, HORIZON_DAYS, MIN_DAYS = 45, 3, 14, 7
FIRST_WEEK, CUTOFF = "2026-W15", "2026-07-26"
PER_CASE = 50
SEED = 7
LAST_CHECK_WEEK = "2026-W36"      # Saturdays W22-W36 are checked; the locked weeks W37-W43 (configs/frame.yaml) are not read


def raw_dir() -> Path:
    return K.ROOT / "data" / "raw" / "orion" / "backfill_vpn1"


def features_dir() -> Path:
    return K.ROOT / "data" / "features"


def raw_dir2() -> Path:
    return K.ROOT / "data" / "raw" / "orion" / "backfill_vpn2"


def assemble_weekly(table: str, src: Path, out_root: Path, pull: str = "backfill_vpn1") -> Dict[str, int]:
    """Join the day files <src>/<day>.jsonl.gz into <out_root>/<table>/<week>/<pull>.jsonl.gz (gzip members are concatenated: the result is a valid gzip file) and write the
    `.done` row count. A week file that exists is left as it is. Returns rows per week."""
    by_week: Dict[str, List[Path]] = {}
    for p in sorted(Path(src).glob("*.jsonl.gz")):
        by_week.setdefault(K.iso_week(date.fromisoformat(p.name[:10])), []).append(p)
    rows: Dict[str, int] = {}
    for wk, files in by_week.items():
        d = out_root / table / wk
        final = d / f"{pull}.jsonl.gz"
        if final.exists():
            continue
        d.mkdir(parents=True, exist_ok=True)
        tmp = final.with_name(final.name + ".partial")
        n = 0
        with open(tmp, "wb") as out:
            for p in files:
                with open(p, "rb") as f:
                    shutil.copyfileobj(f, out)
                with gzip.open(p, "rt", encoding="utf-8") as g:
                    n += sum(1 for _ in g)
        tmp.replace(final)
        (d / f"{pull}.done").write_text(f"{n} rows\n")
        rows[wk] = n
    return rows


def build_addon_tables(log: Callable[..., None] = print, pull: str = "backfill_vpn1", cutoff: str = CUTOFF) -> Dict[str, List[str]]:
    """battery_daily and hygiene_daily for the back-fill weeks with the add-on builder (its settings pointed at the back-fill pull, first week and cut-off)."""
    from ew.data import addon_tables as AT
    orig = AT.settings
    AT.settings = lambda: {**orig(), "pull": pull, "pulls": [pull], "first_week": FIRST_WEEK, "cutoff_day": cutoff}
    try:
        return AT.build(["battery_daily", "hygiene_daily"], None, log, raw_dir=features_dir() / f"{pull}_raw")
    finally:
        AT.settings = orig


def build_perf_summary(log: Callable[..., None] = print, pull: str = "backfill_vpn1", table: str = "device_performance_daily_summary", out_name: str = "device_performance_daily",
                       numeric: Optional[List[str]] = None) -> List[str]:
    """device_performance_daily_summary: one parquet per ISO week with pc_key, date, day and the numeric columns (max over the day's rows, parsed with the add-on rule). The same function builds
    device_daily from the raw-copy device table of job E (`numeric` = the numeric columns to keep)."""
    from ew.data import addon_tables as AT
    from ew.data.build_store import connect
    from ew.detectors.log import l0
    root = features_dir() / f"{pull}_raw" / table
    out = features_dir() / f"{pull}_tables" / out_name
    out.mkdir(parents=True, exist_ok=True)
    reg = l0.registry_groups()
    keys = set(reg["pc_key"])
    con = connect(None, memory="6GB")
    done = []
    for wd in sorted(root.glob("2026-W*")):
        dest = out / f"{wd.name}.parquet"
        f = wd / f"{pull}.jsonl.gz"
        if dest.exists() or not f.is_file():
            continue
        cols = [c for c in con.execute(f"SELECT * FROM read_json(['{f}'], format='newline_delimited', ignore_errors=true) LIMIT 0").df().columns]
        num = [c for c in cols if (c in numeric if numeric else c not in ("computer_name", "load_date"))]
        types = ", ".join(f"'{c}': 'VARCHAR'" for c in cols)
        sel = ", ".join(f"max({AT.NUM.format(c=c)}) AS {c}" for c in num)
        df = con.execute(f"SELECT lower(trim(computer_name)) AS name, TRY_CAST(substr(load_date, 1, 10) AS DATE) AS date, {sel} FROM read_json(['{f}'], format='newline_delimited', columns={{{types}}}, ignore_errors=true) GROUP BY ALL").df()
        df["pc_key"] = df["name"].map(l0.names_to_pc_keys(df["name"].unique().tolist(), reg).where(lambda m: m.isin(keys)))
        df = df.dropna(subset=["pc_key", "date"]).drop(columns="name")
        df["day"] = pd.to_datetime(df["date"])
        df = df.groupby(["pc_key", "date", "day"], as_index=False)[num].max()
        tmp = dest.with_name(dest.name + ".tmp")
        df.to_parquet(tmp, index=False, compression="zstd")
        tmp.replace(dest)
        done.append(wd.name)
        log(f"device_performance_daily {wd.name}: {len(df):,} PC-days")
    con.close()
    return done


def convert_history(log: Callable[..., None] = print) -> List[str]:
    """Driver and application history (job D): host names -> salted pc_key, one parquet per part (top names keep their names)."""
    from ew.detectors.log import l0
    reg = l0.registry_groups()
    keys = set(reg["pc_key"])
    out = features_dir() / "backfill_vpn1_tables"
    out.mkdir(parents=True, exist_ok=True)
    done = []
    for tdir in sorted(p for p in raw_dir().iterdir() if p.is_dir() and any(p.glob("presence.jsonl.gz"))):
        label = "drivers" if "driver" in tdir.name else "apps"
        for part in ("top_names", "presence", "changes", "snapshots"):
            src = tdir / f"{part}.jsonl.gz"
            dest = out / f"{label}_{part}.parquet"
            if not src.exists() or dest.exists():
                continue
            with gzip.open(src, "rt", encoding="utf-8") as fh:
                df = pd.DataFrame([json.loads(x) for x in fh if x.strip()])
            if "host" in df:
                m = l0.names_to_pc_keys(df["host"].unique().tolist(), reg)
                df["pc_key"] = df["host"].map(m.where(m.isin(keys)))
                df = df.dropna(subset=["pc_key"]).drop(columns="host")
            tmp = dest.with_name(dest.name + ".tmp")
            df.to_parquet(tmp, index=False, compression="zstd")
            tmp.replace(dest)
            done.append(dest.name)
            log(f"{dest.name}: {len(df):,} rows")
    return done


# ---------------------------------------------------------------------------------------------------------------- coverage

def match_healthy(case_strata: Dict[int, int], healthy_by_stratum: Dict[int, Sequence[str]], per_case: int = PER_CASE, seed: int = SEED) -> Dict[int, List[str]]:
    """Healthy PCs matched on the stratum (number of days with readings): per_case healthy PCs for every case of the stratum, drawn without replacement with a seeded generator (all of
    them when fewer exist). Strata with no healthy PC give nothing."""
    rng = np.random.RandomState(seed)
    out: Dict[int, List[str]] = {}
    for k, n in sorted(case_strata.items()):
        pool = list(healthy_by_stratum.get(k, []))
        take = min(len(pool), per_case * n)
        out[k] = [pool[i] for i in rng.permutation(len(pool))[:take]] if take else []
    return out


def neutrality(case_has: Dict[int, List[bool]], healthy_has: Dict[int, List[bool]]) -> Dict[str, float]:
    """Share with data among the cases, and among the healthy PCs re-weighted to the case strata (each stratum counts as often as it has cases): the gap in points. A stratum with cases
    and no matched healthy PC is left out of both shares."""
    num_c = num_h = den = 0.0
    for k, c in case_has.items():
        h = healthy_has.get(k, [])
        if not c or not h:
            continue
        num_c += float(sum(c))
        num_h += float(np.mean(h)) * len(c)
        den += len(c)
    if not den:
        return {"cases": 0, "share_cases": float("nan"), "share_healthy_matched": float("nan"), "gap_points": float("nan")}
    sc, sh = num_c / den, num_h / den
    return {"cases": int(den), "share_cases": sc, "share_healthy_matched": sh, "gap_points": 100 * (sc - sh)}


def saturday_of_week(week: str) -> pd.Timestamp:
    y, w = week.split("-W")
    return pd.Timestamp.fromisocalendar(int(y), int(w), 6)


def history_have(label: str, tables_dir: Path) -> Dict[str, pd.DataFrame]:
    """Driver / application history as {week: DataFrame(pc_key, date)}: the weekly presence (dated on the Wednesday of its week) and the daily changes. Small inputs only (tests, drivers);
    the coverage check itself reads the same through SQL (coverage_sources)."""
    out: Dict[str, List[pd.DataFrame]] = {}
    pr = tables_dir / f"{label}_presence.parquet"
    if pr.exists():
        t = pd.read_parquet(pr, columns=["pc_key", "week"]).drop_duplicates()
        t["date"] = [saturday_of_week(w) - pd.Timedelta(days=3) for w in t["week"]]
        for w, g in t.groupby("week"):
            out.setdefault(w, []).append(g[["pc_key", "date"]])
    ch = tables_dir / f"{label}_changes.parquet"
    if ch.exists():
        t = pd.read_parquet(ch, columns=["pc_key", "date"]).drop_duplicates()
        t["date"] = pd.to_datetime(t["date"])
        t["w"] = t["date"].dt.strftime("%G-W%V")
        for w, g in t.groupby("w"):
            out.setdefault(w, []).append(g[["pc_key", "date"]])
    return {w: pd.concat(v, ignore_index=True) for w, v in out.items()}


def coverage_sources() -> Dict[str, str]:
    """Every table the coverage check looks at, as {name: SQL that gives (pc_key, date)}: the session-1 tables and, when they exist, the session-2 tables. The tables are read by DuckDB
    (about 30 weeks x 2.3 M PC-days each), never held as DataFrames."""
    out: Dict[str, str] = {}
    dirs = {"battery_daily": features_dir() / "addon_tables" / "backfill_vpn1__battery_daily", "hygiene_daily": features_dir() / "addon_tables" / "backfill_vpn1__hygiene_daily",
            "device_performance_daily": features_dir() / "backfill_vpn1_tables" / "device_performance_daily"}
    t2 = features_dir() / "backfill_vpn2_tables"
    if t2.is_dir():
        for d in sorted(t2.iterdir()):
            if d.is_dir():
                dirs[f"E {d.name}"] = d
    for name, d in dirs.items():
        if d.is_dir() and any(d.glob("2026-W*.parquet")):
            out[name] = f"SELECT pc_key, CAST(date AS DATE) AS date FROM read_parquet('{d}/2026-W*.parquet', union_by_name=true)"

    def history(label: str, root: Path) -> Optional[str]:
        parts = []
        if (root / f"{label}_presence.parquet").exists():
            parts.append(f"SELECT DISTINCT p.pc_key, w.d AS date FROM read_parquet('{root / (label + '_presence.parquet')}') p JOIN weekdates w ON p.week = w.week")
        if (root / f"{label}_changes.parquet").exists():
            parts.append(f"SELECT DISTINCT pc_key, CAST(date AS DATE) AS date FROM read_parquet('{root / (label + '_changes.parquet')}')")
        return " UNION ".join(parts) if parts else None
    for name, label, root in (("history drivers (session 1)", "drivers", features_dir() / "backfill_vpn1_tables"), ("history apps", "apps", t2), ("history drivers_ext", "drivers_ext", t2)):
        q = history(label, root)
        if q:
            out[name] = q
    return out


def source_fleet_pcs() -> "pd.Series":
    """PCs of the fleet table (device_daily_detail) per ISO week at the source, from the 10b B3 file."""
    t = pd.read_csv(K.ROOT / "data" / "raw" / "orion" / "_checks_vpn1" / "b3_weekly_by_table.csv")
    t = t[t["table"] == "device_daily_detail"]
    return t.set_index("wk")["n_pcs"].astype(float)


def week_dates() -> pd.DataFrame:
    """Week label -> the Wednesday of the week (where a weekly presence row is dated)."""
    ws = [f"2026-W{w:02d}" for w in range(1, 54)]
    return pd.DataFrame({"week": ws, "d": [(saturday_of_week(w) - pd.Timedelta(days=3)).date() for w in ws]})


def coverage(log: Callable[..., None] = print) -> Dict[str, pd.DataFrame]:
    """Weekly PCs per new table against the fleet, and the neutrality check per Saturday W22-W36 (see the module docstring). Reads the telemetry store only for the number of days with
    readings (no values) and population P for the tickets; the new tables are read through DuckDB (PC keys and dates only)."""
    import duckdb
    from ew.core import paths
    from ew.issue_b import population
    tele = sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("2026-W*.parquet") if "2026-W15" <= p.stem <= LAST_CHECK_WEEK)
    con = duckdb.connect()
    con.register("weekdates", week_dates())
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    sources = coverage_sources()
    fleet = source_fleet_pcs()          # the fleet table's PCs per ISO week at the source (10b B3): counts only, so the locked weeks are not read from the telemetry
    weekly: List[Dict[str, Any]] = []
    for name, q in sources.items():
        w = con.execute(f"SELECT strftime(date, '%G-W%V') AS week, count(DISTINCT pc_key) AS pcs, count(*) AS pc_days FROM ({q}) GROUP BY 1 ORDER BY 1").df()
        for r in w.itertuples(index=False):
            weekly.append({"table": name, "week": r.week, "pcs": int(r.pcs), "pc_days": int(r.pc_days), "fleet_pcs": int(fleet.get(r.week, 0)),
                           "share_of_fleet_pcs": round(r.pcs / fleet.get(r.week, np.nan), 3) if fleet.get(r.week) else np.nan})
        log(f"weekly PCs: {name}")
    P = population.load()
    P = P[P["any_target"]]
    P["day"] = pd.to_datetime(P["opened"]).dt.normalize()
    rows: List[Dict[str, Any]] = []
    for w in range(22, 37):
        wk = f"2026-W{w:02d}"
        S = saturday_of_week(wk)
        a, b = S - pd.Timedelta(days=WINDOW_DAYS), S - pd.Timedelta(days=GAP_DAYS)
        days = con.execute(f"SELECT pc_key, count(DISTINCT CAST(date AS DATE)) AS n FROM read_parquet({tele}) WHERE CAST(date AS DATE) BETWEEN DATE '{a.date()}' AND DATE '{b.date()}' GROUP BY 1").df()
        days = days[days["pc_key"].isin(pop) & (days["n"] >= MIN_DAYS)].set_index("pc_key")["n"]
        cases = set(P.loc[(P["day"] >= S) & (P["day"] < S + pd.Timedelta(days=HORIZON_DAYS)), "pc"]) & set(days.index)
        strata = days.clip(upper=WINDOW_DAYS - GAP_DAYS + 1).astype(int)
        case_strata = strata[list(cases)].value_counts().to_dict()
        healthy = strata[~strata.index.isin(cases)]
        pool = {int(k): list(g.index) for k, g in healthy.groupby(healthy)}
        matched = match_healthy({int(k): int(v) for k, v in case_strata.items()}, pool)
        for name, q in sources.items():
            data_pcs = set(con.execute(f"SELECT DISTINCT pc_key FROM ({q}) WHERE date BETWEEN DATE '{a.date()}' AND DATE '{b.date()}'").df()["pc_key"])
            ch = {int(k): [p in data_pcs for p in strata[strata == k].index.intersection(list(cases))] for k in case_strata}
            hh = {k: [p in data_pcs for p in v] for k, v in matched.items()}
            r = neutrality(ch, hh)
            rows.append({"table": name, "saturday week": wk, "eligible PCs": int(len(days)), "PCs with data": int(len(data_pcs & set(days.index))), "share of eligible PCs with data": round(len(data_pcs & set(days.index)) / max(1, len(days)), 3),
                         **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, "usable as an input (gap within 2 points)": bool(abs(r["gap_points"]) <= NEUTRALITY_LIMIT_POINTS) if r["cases"] else False,
                         "FLAG: gap over 10 points": bool(abs(r["gap_points"]) > FLAG_POINTS) if r["cases"] else False})
        log(f"{wk}: {len(cases)} cases, {len(days):,} eligible PCs")
    wk_df, nt_df = pd.DataFrame(weekly), pd.DataFrame(rows)
    return {"summary per table": coverage_summary(wk_df, nt_df), "weekly PCs per table": wk_df, "neutrality per Saturday": nt_df}


def pretty_tables(t: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Shares as percentages with one decimal and gaps with two (the report writer prints floats with one decimal, which turns 0.972 into 1.0)."""
    out = {}
    for k, df in t.items():
        d = df.rename(columns={"table": "data table"})          # write_compare adds a column `table` (the section name) to the CSV: the data table keeps its own name
        for c in d.columns:
            if c.startswith("share") or c in ("share_of_fleet_pcs", "share_cases", "share_healthy_matched", "share of eligible PCs with data"):
                d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{100 * float(v):.1f}%")
            elif c in ("gap_points", "largest gap, points"):
                d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{float(v):+.2f}" if c == "gap_points" else f"{float(v):.2f}")
        out[k] = d
    return out


def coverage_summary(weekly: pd.DataFrame, neut: pd.DataFrame) -> pd.DataFrame:
    """One row per table: weeks covered, PCs per week, share of the fleet, and the coverage gap between the PCs with a ticket of the 8 issues and the matched PCs without (Saturdays W22-W36)."""
    out = []
    for t, g in weekly.groupby("table", sort=False):
        n = neut[neut["table"] == t] if len(neut) else neut
        ok = n[n["cases"] > 0] if len(n) else n
        out.append({"table": t, "first week": g["week"].min(), "last week": g["week"].max(), "weeks": int(len(g)), "PCs per week min": int(g["pcs"].min()), "median": int(g["pcs"].median()), "max": int(g["pcs"].max()),
                    "share of fleet min": round(float(g["share_of_fleet_pcs"].min()), 3), "share max": round(float(g["share_of_fleet_pcs"].max()), 3),
                    "Saturdays checked": int(len(ok)), "largest gap, points": (round(float(ok["gap_points"].abs().max()), 2) if len(ok) else None),
                    "Saturdays over 10 points": int(ok["FLAG: gap over 10 points"].sum()) if len(ok) else 0, "Saturdays over 2 points": int((ok["gap_points"].abs() > NEUTRALITY_LIMIT_POINTS).sum()) if len(ok) else 0})
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------------------------------------------- session 2 (jobs E, D2, D-extension)

E_RAW_TABLES = {"battery_daily_detail": "addon", "hygiene_checks_daily_summary": "addon", "device_performance_daily_summary": "perf", "device_daily_detail": "device"}
DEVICE_NUMERIC = ["device_uptime_days", "disk_used_percent", "disk_free_space_gb", "disk_total_space_gb", "ram_gb"]      # numeric columns of the raw-copy device table kept per PC-day


def build_aggregate_tables(log: Callable[..., None] = print, src: Optional[Path] = None, out: Optional[Path] = None, last_week: Optional[str] = None,
                           notes: Optional[List[Dict[str, Any]]] = None, d3_dir: Optional[Path] = None) -> List[str]:
    """Job E, aggregate tables: <src>/<table>/<day>.csv.gz (host, day, counts, maxima, means, top-N counts per PC and day) -> <out>/<table>/<ISO week>.parquet with pc_key, date, day and the same
    numeric columns (empty = no value = NULL). Hosts that are not in the registry are dropped. A week file that exists is left as it is."""
    import duckdb
    from ew.detectors.log import l0
    src, out = Path(src or raw_dir2()), Path(out or features_dir() / "backfill_vpn2_tables")
    reg = l0.registry_groups()
    keys = set(reg["pc_key"])
    con = duckdb.connect()
    done = []
    from ew.vpn import rebuild_tables as RT
    for tdir in sorted(p for p in src.iterdir() if p.is_dir() and any(p.glob("*.csv.gz"))):
        drop: List[str] = []
        if tdir.name in ("application_performance_daily_summary", "event_details_daily_log"):          # the top-N columns of the 24-27 Oct tail rank over four days only
            dec = RT.rank_columns_usable(tdir.name, RT.top_names_of(tdir), RT.d3_names(tdir.name, d3_dir))
            if notes is not None:
                notes.append(dec)
            log(f"{tdir.name}: top names in both {dec['in_both']} of {dec['e_top_names']} (D3 {dec['d3_names']}); same names in the same order: {dec['same_names_same_order']}")
            drop = [] if dec["rank_columns_kept"] else ["crashes_top" if tdir.name.startswith("application") else "events_top"]
        by_week: Dict[str, List[str]] = {}
        for f in sorted(tdir.glob("20??-??-??.csv.gz")):
            by_week.setdefault(K.iso_week(date.fromisoformat(f.name[:10])), []).append(str(f))
        for wk, files in by_week.items():
            if last_week and wk > last_week:
                continue
            dest = out / tdir.name / f"{wk}.parquet"
            if dest.exists():
                continue
            df = con.execute(f"SELECT * FROM read_csv({files}, header=true, union_by_name=true, all_varchar=false, sample_size=-1)").df()
            mp = l0.names_to_pc_keys(df["host"].unique().tolist(), reg)
            df["pc_key"] = df["host"].map(mp.where(mp.isin(keys)))
            df = df.dropna(subset=["pc_key"]).drop(columns="host")
            df["date"] = pd.to_datetime(df["day"]).dt.date
            df["day"] = pd.to_datetime(df["day"])
            num = [c for c in df.columns if c not in ("pc_key", "date", "day")]
            df[num] = df[num].apply(pd.to_numeric, errors="coerce")
            if tdir.name == "top_process_metric_daily_detail":
                df = RT.repair_top_process(df)
                num = [c for c in df.columns if c not in ("pc_key", "date", "day")]
            if drop:
                df = df[[c for c in df.columns if not any(c.startswith(d) for d in drop)]]
                num = [c for c in df.columns if c not in ("pc_key", "date", "day")]
            df = df.groupby(["pc_key", "date", "day"], as_index=False)[num].max()
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_name(dest.name + ".tmp")
            df[["pc_key", "date", "day"] + num].to_parquet(tmp, index=False, compression="zstd")
            tmp.replace(dest)
            done.append(f"{tdir.name}/{wk}")
            log(f"{tdir.name} {wk}: {len(df):,} PC-days")
    con.close()
    return done


def convert_history2(log: Callable[..., None] = print, src: Optional[Path] = None, out: Optional[Path] = None) -> List[str]:
    """Jobs D2 (applications) and D-extension (drivers): host -> pc_key, one parquet per part. The ranks are those of the local fleet_names pull (top_names.json holds rank -> name). The parts
    with a host column are joined to the host -> pc_key table and written by DuckDB, streaming (the one snapshot date of the applications is 49 M rows: never held in a DataFrame)."""
    import duckdb
    from ew.detectors.log import l0
    src, out = Path(src or raw_dir2()), Path(out or features_dir() / "backfill_vpn2_tables")
    reg = l0.registry_groups()
    keys = set(reg["pc_key"])
    out.mkdir(parents=True, exist_ok=True)
    tmpdir = out.parent / "_duck_tmp"
    tmpdir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='4GB'; SET temp_directory='{tmpdir}'; SET max_temp_directory_size='4GB'; SET preserve_insertion_order=false")
    done = []
    for tdir in sorted(p for p in src.iterdir() if p.is_dir() and (p / "presence.jsonl.gz").exists()):
        label = "drivers_ext" if "driver" in tdir.name else "apps"
        for part in ("presence", "changes", "snapshots", "daily_counts"):
            f = tdir / f"{part}.jsonl.gz"
            dest = out / f"{label}_{part}.parquet"
            if not f.exists() or dest.exists():
                continue
            tmp = dest.with_name(dest.name + ".tmp")
            has_host = part != "daily_counts"
            if has_host:
                hosts = con.execute(f"SELECT DISTINCT host FROM read_json('{f}', format='newline_delimited', columns={{'host': 'VARCHAR'}}, ignore_errors=true)").df()["host"].tolist()
                m = l0.names_to_pc_keys(hosts, reg)
                mp = pd.DataFrame({"host": hosts, "pc_key": [m[h] if m[h] in keys else None for h in hosts]}).dropna()
                con.register("hostmap", mp)
                con.execute(f"COPY (SELECT h.pc_key, t.* EXCLUDE (host) FROM read_json('{f}', format='newline_delimited', ignore_errors=true) t JOIN hostmap h ON t.host = h.host) "
                            f"TO '{tmp}' (FORMAT PARQUET, COMPRESSION ZSTD)")
                con.unregister("hostmap")
            else:
                con.execute(f"COPY (SELECT * FROM read_json('{f}', format='newline_delimited', ignore_errors=true)) TO '{tmp}' (FORMAT PARQUET, COMPRESSION ZSTD)")
            tmp.replace(dest)
            n = con.execute(f"SELECT count(*) FROM read_parquet('{dest}')").fetchone()[0]
            done.append(dest.name)
            log(f"{dest.name}: {n:,} rows")
    con.close()
    import shutil
    shutil.rmtree(tmpdir, ignore_errors=True)
    return done


def g_check() -> Dict[str, Any]:
    """Check G (PCs per day of the driver table, 8 Jun - 10 Jul): PCs on 21-30 Jun against the other days of the window."""
    p = raw_dir2() / "_checks" / "G_driver_daily_pcs.csv"
    if not p.is_file():
        return {}
    g = pd.read_csv(p, dtype={"day": str})
    w = g[(g["day"] >= "2026-06-21") & (g["day"] <= "2026-06-30")]
    o = g[~g["day"].isin(w["day"])]
    return {"days": int(len(g)), "pcs_21_30_jun_min": int(w["pcs"].min()), "pcs_21_30_jun_max": int(w["pcs"].max()), "pcs_other_days_min": int(o["pcs"].min()), "pcs_other_days_max": int(o["pcs"].max()),
            "share_of_usual_min": round(float(w["pcs"].min() / o["pcs"].median()), 3)}


def write_notes_and_flags(log: Callable[..., None] = print, rank_notes: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """docs/build_log/ORION_DATA_NOTES.csv (the rules applied) and ORION_DAY_FLAGS.csv / .md (every day of every table more than 25% away from its same-weekday neighbours)."""
    from ew.core import paths
    from ew.vpn import rebuild_tables as RT
    docs = paths.get_build_log_dir()
    notes = [{"table": t, "day": d, "rule": r} for t, v in RT.KNOWN_MISSING.items() for d, r in v.items()]
    g = g_check()
    notes.append({"table": "device_drivers_daily_detail", "day": "2026-06-21..2026-06-30", "rule": "driver changes are low; check G: the driver table held " + (f"{g['pcs_21_30_jun_min']:,}-{g['pcs_21_30_jun_max']:,} PCs a day on those days against {g['pcs_other_days_min']:,}-{g['pcs_other_days_max']:,} on the other days of 8 Jun - 10 Jul "
                  f"(at least {100 * g['share_of_usual_min']:.1f}% of the usual) - kept, a change freeze" if g else "G file missing")})
    notes.append({"table": "top_process_metric_daily_detail", "day": "all", "rule": "job E aggregate (11 Apr - 27 Oct) for the whole period; PC-days with the -99999 sentinel read as 99999 have value columns set to missing and sentinel_day = 1"})
    for r in rank_notes or []:
        notes.append({"table": r["table"], "day": "2026-10-24..2026-10-27", "rule": f"top-N columns rank over four days: {r['in_both']} of {r['e_top_names']} names are among the {r['d3_names']} D3 names, same names in the same order: {r['same_names_same_order']} -> "
                                                                                    + ("kept" if r["rank_columns_kept"] else "dropped; n_rows, n_apps/n_categories and the non-ranking columns kept")})
    notes.append({"table": "battery_daily (backfill_vpn1), device_performance_daily (backfill_vpn1)", "day": "all", "rule": "the source's -99999 'no reading' had been read as 99999 (no sign): rebuilt 29 Oct 2026 with the signed rule, -99999 and 99999 are missing (docs/build_log/SENTINEL_SCAN.md)"})
    notes.append({"table": "battery_daily_detail, hygiene_checks_daily_summary", "day": "2026-10-22..2026-10-27", "rule": "tail not built: weeks 43-44 are locked and the add-on builder refuses them; the raw day files are on disk"})
    pd.DataFrame(notes).to_csv(docs / "ORION_DATA_NOTES.csv", index=False)
    series = RT.all_day_pcs()
    fl = RT.day_flags(series)
    known = {(t, d) for t, v in RT.KNOWN_MISSING.items() for d in v}
    fl["known note"] = [("applied: " + RT.KNOWN_MISSING[t][d]) if (t, d) in known else "" for t, d in zip(fl["table"], fl["day"])]
    fl.to_csv(docs / "ORION_DAY_FLAGS.csv", index=False)
    (docs / "ORION_DAY_FLAGS.md").write_text("# Days more than 25% away from the same weekday of the weeks around them (PCs per day, every table)\n\n" + "| " + " | ".join(fl.columns) + " |\n|" + "---|" * len(fl.columns) + "\n"
                                           + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in fl.itertuples(index=False)) + "\n", encoding="utf-8")
    log(f"day flags: {len(fl)} rows over {fl['table'].nunique() if len(fl) else 0} tables")
    return {"notes": len(notes), "flags": len(fl), "g": g}


def build_session2(log: Callable[..., None] = print) -> Dict[str, Any]:
    """Everything the second session pulled, into new tables."""
    from ew.vpn import rebuild_tables as RT
    done: Dict[str, Any] = {}
    src = raw_dir2()
    if not src.is_dir():
        return {"session 2": "no data/raw/orion/backfill_vpn2 yet"}
    for t, kind in E_RAW_TABLES.items():
        if kind in ("perf", "device") and (src / t).is_dir() and any((src / t).glob("*.jsonl.gz")):
            done[f"weekly raw {t}"] = assemble_weekly(t, src / t, features_dir() / "backfill_vpn2_raw", pull="backfill_vpn2")
    if (features_dir() / "backfill_vpn2_raw" / "device_performance_daily_summary").is_dir():
        done["E device performance"] = build_perf_summary(log, pull="backfill_vpn2")
    if (features_dir() / "backfill_vpn2_raw" / "device_daily_detail").is_dir():
        done["E device"] = build_perf_summary(log, pull="backfill_vpn2", table="device_daily_detail", out_name="device_daily", numeric=DEVICE_NUMERIC)
    done["E raw tables"] = RT.build_raw_tables(log)
    rank_notes: List[Dict[str, Any]] = []
    done["E aggregate tables"] = build_aggregate_tables(log, notes=rank_notes)
    done["D2 and D-extension history"] = convert_history2(log)
    done["notes and day flags"] = write_notes_and_flags(log, rank_notes or _rank_notes_from_disk())
    return done


def _rank_notes_from_disk() -> List[Dict[str, Any]]:
    """The rank-column decision of the two tail tables when their week files already exist (a second run)."""
    from ew.vpn import rebuild_tables as RT
    return [RT.rank_columns_usable(t, RT.top_names_of(raw_dir2() / t), RT.d3_names(t)) for t in ("application_performance_daily_summary", "event_details_daily_log")]


def run() -> Dict[str, Any]:
    """The command `python -m ew.vpn rebuild-orion`."""
    from ew.core import paths
    from ew.vpn import refresh_compare as RC
    done: Dict[str, Any] = {}
    for t in ("battery_daily_detail", "hygiene_checks_daily_summary", "device_performance_daily_summary"):
        src = raw_dir() / t
        if src.is_dir():
            done[f"weekly raw {t}"] = assemble_weekly(t, src, features_dir() / "backfill_vpn1_raw")
    if (features_dir() / "backfill_vpn1_raw" / "battery_daily_detail").is_dir() or (features_dir() / "backfill_vpn1_raw" / "hygiene_checks_daily_summary").is_dir():
        done["addon tables"] = build_addon_tables()
    if (features_dir() / "backfill_vpn1_raw" / "device_performance_daily_summary").is_dir():
        done["device performance"] = build_perf_summary()
    done["history"] = convert_history()
    done.update(build_session2())
    tables = pretty_tables(coverage())
    docs = paths.get_build_log_dir()
    RC.write_compare(tables, docs / "ORION_BACKFILL_COVERAGE.md", docs / "ORION_BACKFILL_COVERAGE.csv",
                     "Coverage and availability of the back-fill tables (session 1: W15-W30; session 2, tables with the prefix E or history: April to October, checked up to W36). 'Neutrality': among the PCs with enough readings, the share that have data in the 45-day window before the Saturday, for the PCs that "
                     "get a ticket of the 8 issues in the next 14 days (cases) and for healthy PCs matched on the number of days with readings (50 per case, seed 7); a gap above 2 points means the table is "
                     "not neutral and cannot be used as an input without matching; a gap above 10 points is flagged. Weeks after W36 are listed with their PC counts only (the locked weeks are not used for the check). Fleet = the fleet table's PCs per ISO week at the source.", title="Orion back-fill: coverage and availability")
    return done
