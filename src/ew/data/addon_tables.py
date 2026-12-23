"""The disk-health (SMART) and battery daily tables of the add-on groups health_smart and health_battery (STEP 3C check 10e).

The 25 Oct store (data/store/fleet/extra) has no table for them (decision AG5-3), but the raw Orion pulls do: data/raw/orion/hygiene_checks_daily_summary (one row per PC, day and
hygiene check: status and a JSON text with the disk error counts) and data/raw/orion/battery_daily_detail (one row per PC, day and battery). They exist from 2026-07-25 (weeks W30 to
W43); nothing earlier was pulled. The store is read only, so the daily tables are written to data/features/addon_tables/<pull>__<table>/<week>.parquet, the same layout as the
store's extra tables (ew.cases.addons.table_dir looks in the store first, then there); one file per ISO week, columns pc_key (salted), date, and the daily metrics:

  hygiene_daily   hyg_disk_errors, hyg_smart_errors, hyg_bad_block_pct (maximum over the day's checks of totalDiskErrors, smartErrors, badBlockPercent of the JSON text), hyg_noncompliant
                  (number of checks with status Non-Compliant)
  battery_daily   bat_health_pct (lowest full-charge capacity as a share of the design capacity over the day's batteries), bat_cycles (highest cycle count)

The definitions are those of the earlier project (_archive/old_src/orion_ew/data/store.py extra_metrics_v5, _archive/scripts/build_features_fleet.py health_smart and
health_battery), so the metrics are the same ones the v6 add-on study used. Only the pulls not selected by tickets are read (`addons.raw_tables.pulls`: the uniform fleet pull and
option_a, backfill_extra, oct_extend; the pulls chosen because their PCs had tickets are never read), only days on or before the frame cut-off and only week files up to
addons.last_week; PC names are mapped to salted keys inside the build and only keys are written. Settings: the `addons` block of configs/contests/addons.yaml.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.core import config, paths

# ingest.parse_value as SQL (the earlier project's rule): range buckets -> midpoint, "less than X" -> X / 2, units stripped, sentinels -> NULL.
# Step 14 (29 Oct 2026): the rule now reads the SIGN ('-5' is -5, it was read as 5) and the source's 'no reading' marker -99999 (and 99999) is NULL. The sign-less rule had read the marker
# -99999 as 99999: battery cycles, battery capacities and five performance columns of the session-1 back-fill (see docs/build_log/SENTINEL_SCAN.md).
NO_READING = (-99999, 99999)
NUM = """NULLIF(NULLIF(CASE WHEN {c} IS NULL OR lower(trim({c})) IN ('', 'none', 'nan', 'null', '[no results]', 'no data', 'n/a')
      OR starts_with(lower(trim({c})), 'not available') OR strpos(lower({c}), 'error') > 0 THEN NULL
    WHEN starts_with(lower(trim({c})), 'less than') THEN TRY_CAST(regexp_extract({c}, '(\\d+(?:\\.\\d+)?)', 1) AS DOUBLE) / 2
    WHEN regexp_matches(trim({c}), '^\\s*\\d+(\\.\\d+)?\\s*-\\s*\\d+(\\.\\d+)?\\s*$') THEN
      (TRY_CAST(regexp_extract({c}, '^\\s*(\\d+(?:\\.\\d+)?)', 1) AS DOUBLE)
       + TRY_CAST(regexp_extract({c}, '-\\s*(\\d+(?:\\.\\d+)?)\\s*$', 1) AS DOUBLE)) / 2
    ELSE (CASE WHEN regexp_matches(trim({c}), '^-\\s*\\d') THEN -1.0 ELSE 1.0 END) * TRY_CAST(regexp_extract({c}, '(\\d+(?:\\.\\d+)?)', 1) AS DOUBLE) END, -99999), 99999)"""


def _js(key: str) -> str:
    return ("CASE WHEN starts_with(trim(additional_data), '{') THEN " + NUM.format(c=f"json_extract_string(trim(additional_data), '$.{key}')") + " END")


# table -> (raw table, columns read, SELECT list over the day, metric names)
TABLES: Dict[str, Dict[str, Any]] = {
    "hygiene_daily": {
        "raw": "hygiene_checks_daily_summary", "columns": ["computer_name", "load_date", "check_type", "status", "additional_data"],
        "select": f"max({_js('totalDiskErrors')}) AS hyg_disk_errors, max({_js('smartErrors')}) AS hyg_smart_errors, max({_js('badBlockPercent')}) AS hyg_bad_block_pct, "
                  f"count(*) FILTER (WHERE trim(status) = 'Non-Compliant') AS hyg_noncompliant",
        "metrics": ["hyg_disk_errors", "hyg_smart_errors", "hyg_bad_block_pct", "hyg_noncompliant"], "distinct": True},
    "battery_daily": {
        "raw": "battery_daily_detail", "columns": ["computer_name", "load_date", "current_full_charge_capacity_mwh", "designed_capacity_mwh", "battery_cycle_count"],
        "select": f"min(100 * {NUM.format(c='current_full_charge_capacity_mwh')} / nullif({NUM.format(c='designed_capacity_mwh')}, 0)) AS bat_health_pct, "
                  f"max({NUM.format(c='battery_cycle_count')}) AS bat_cycles",
        "metrics": ["bat_health_pct", "bat_cycles"], "distinct": False},
}


def settings() -> Dict[str, Any]:
    return config.load_contest_config("addons")["addons"]["raw_tables"]


def out_dir(table: str) -> Path:
    return paths.get_features_dir() / "addon_tables" / f"{settings()['pull']}__{table}"


def raw_weeks(raw_table: str, first: str, last: str, raw_dir: Optional[Path] = None) -> List[str]:
    root = (raw_dir or paths.get_raw_dir() / "orion") / raw_table
    return sorted(p.name for p in root.glob("2026-W*") if first <= p.name <= last)


def _day_query(files: List[str], spec: Dict[str, Any], cutoff: str) -> str:
    cols = spec["columns"]
    types = ", ".join(f"'{c}': '{'DATE' if c == 'load_date' else 'VARCHAR'}'" for c in cols)
    base = f"SELECT {', '.join(cols)} FROM read_json({files}, format='newline_delimited', columns={{{types}}}, ignore_errors=true) WHERE load_date <= DATE '{cutoff}'"
    if spec["distinct"]:                                    # the same check row can sit in two pulls: count it once
        base = base.replace("SELECT ", "SELECT DISTINCT ", 1)
    return f"SELECT lower(trim(computer_name)) AS name, load_date AS date, {spec['select']} FROM ({base}) GROUP BY ALL"


def build_week(table: str, week: str, con, keymap_fn, raw_dir: Optional[Path] = None, out: Optional[Path] = None) -> Optional[Path]:
    """Write one week file of a daily table; returns the path, or None when the week has no rows."""
    st, spec = settings(), TABLES[table]
    from ew.cases import folds as FO
    cutoff = str(st["cutoff_day"])
    FO.assert_day_readable(pd.Timestamp(cutoff))
    if week > config.load_section("frame")["addons"]["last_week"]:
        raise ValueError(f"{week} is after addons.last_week: never read")
    root = (raw_dir or paths.get_raw_dir() / "orion") / spec["raw"] / week
    files = sorted(str(root / f"{p}.jsonl.gz") for p in st["pulls"] if (root / f"{p}.jsonl.gz").is_file())
    if not files:
        return None
    df = con.execute(_day_query(files, spec, cutoff)).df()
    if df.empty:
        return None
    df["pc_key"] = df["name"].map(keymap_fn(df["name"].unique().tolist()))
    df = df.dropna(subset=["pc_key"]).drop(columns="name")
    df["date"] = pd.to_datetime(df["date"])
    metrics = spec["metrics"]
    df = df.groupby(["pc_key", "date"], as_index=False)[metrics].max()           # two names of one PC: the larger value
    df["day"] = df["date"]
    for m in metrics:
        df[m] = pd.to_numeric(df[m], errors="coerce").astype("float64")
    df = df[["pc_key", "date", "day"] + metrics].sort_values(["pc_key", "date"], kind="mergesort").reset_index(drop=True)
    dest = (out or out_dir(table))
    dest.mkdir(parents=True, exist_ok=True)
    p = dest / f"{week}.parquet"
    tmp = p.with_name(p.name + ".tmp")
    df.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(p)
    return p


def build(tables: Optional[List[str]] = None, weeks: Optional[List[str]] = None, log=print, raw_dir: Optional[Path] = None, force: bool = False) -> Dict[str, List[str]]:
    """Build the week files that do not exist yet (a file is never overwritten unless force is given, and then the old one is copied to _archive/ by the caller)."""
    from ew.data.build_store import connect
    from ew.detectors.log import l0
    st = settings()
    last = config.load_section("frame")["addons"]["last_week"]
    reg = l0.registry_groups()
    keys = set(reg["pc_key"])

    def keymap(names: List[str]) -> pd.Series:
        m = l0.names_to_pc_keys(names, reg)
        return m.where(m.isin(keys))

    con = connect(None, memory="6GB")
    done: Dict[str, List[str]] = {}
    for t in tables or list(TABLES):
        done[t] = []
        for w in weeks or raw_weeks(TABLES[t]["raw"], st["first_week"], last, raw_dir):
            dest = out_dir(t) / f"{w}.parquet"
            if dest.exists() and not force:
                log(f"{t} {w}: exists")
                continue
            p = build_week(t, w, con, keymap, raw_dir)
            log(f"{t} {w}: {'no rows' if p is None else str(p.name)}")
            if p is not None:
                done[t].append(w)
    con.close()
    return done
