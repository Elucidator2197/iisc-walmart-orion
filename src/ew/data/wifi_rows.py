"""Wi-Fi per-PC-day table from the wireless rows only (frame_v3b, 29 Oct 2026; local raw files only, nothing is pulled).

About 98% of the raw Wi-Fi rows of a day are the text ':wired:' with an empty signal (the PC is on a cable), a few are the sensor text 'Sensor Error' or 'No Results'. The table
`wireless_daily` counted them in wl_rows and wl_ssids (a wired PC had wl_rows = 1). This table has the same columns (wl_rows, wl_ssids, wl_signal_max, wl_signal_min, wl_signal_mean,
wl_signal_n) from the wireless rows only: a row whose ssid is not ':wired:', empty, 'Sensor Error', 'No Results' / '[no results]' or a sensor error text ('TSE-Error: ...', about 0.04% of the rows). A PC-day with only such rows has NO row in the table, so every
Wi-Fi input of a window without a wireless day is missing. The old table is not touched (earlier contests keep reading it).
Same raw files and the same name -> pc_key mapping as ew.vpn.rebuild_tables.build_raw_tables; weeks W15 to W36 only (nothing dated W37 or later is opened).
    PYTHONPATH=src .venv/bin/python -m ew.data.wifi_rows
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable, Dict

import pandas as pd

from ew.core import paths
from ew.vpn import rebuild_tables as RT

FIRST_WEEK, LAST_WEEK = 15, 36
TABLE = "wireless_rows_daily"
NOT_WIRELESS = r"^(:wired:|sensor error|\[?no results\]?|tse-error.*|)$"


def out_dir() -> Path:
    return RT.out_root() / TABLE


def query(files, missing_days) -> str:
    spec = RT.SPECS["wireless_daily"]
    cols = spec["cols"]
    types = ", ".join(f"'{c}': 'VARCHAR'" for c in cols)
    day = "TRY_CAST(substr(load_date, 1, 10) AS DATE)"
    skip = f" AND {day} NOT IN ({', '.join('DATE ' + repr(d) for d in missing_days)})" if missing_days else ""
    wireless = f"NOT regexp_matches(lower(trim(coalesce(ssid, ''))), '{NOT_WIRELESS}')"
    return (f"SELECT name, date, {spec['select']} FROM (SELECT lower(trim(computer_name)) AS name, {day} AS date, * FROM read_json({files}, format='newline_delimited', columns={{{types}}}, ignore_errors=true)) "
            f"WHERE name IS NOT NULL AND name != '' AND date IS NOT NULL AND {wireless}{skip} GROUP BY name, date")


def count_query(files) -> str:
    """All rows and the wireless rows of the same files (for the before / after counts), by day."""
    spec = RT.SPECS["wireless_daily"]
    types = ", ".join(f"'{c}': 'VARCHAR'" for c in spec["cols"])
    day = "TRY_CAST(substr(load_date, 1, 10) AS DATE)"
    wireless = f"NOT regexp_matches(lower(trim(coalesce(ssid, ''))), '{NOT_WIRELESS}')"
    return (f"SELECT count(*) AS rows_all, count(*) FILTER (WHERE {wireless}) AS rows_wireless, count(DISTINCT lower(trim(computer_name))) AS names_all, "
            f"count(DISTINCT lower(trim(computer_name))) FILTER (WHERE {wireless}) AS names_wireless "
            f"FROM read_json({files}, format='newline_delimited', columns={{{types}}}, ignore_errors=true) WHERE {day} IS NOT NULL")


def build(log: Callable[..., None] = print) -> Dict[str, int]:
    import duckdb
    from ew.detectors.log import l0
    reg = l0.registry_groups()
    keys = set(reg["pc_key"])
    spec = RT.SPECS["wireless_daily"]
    miss = sorted(RT.KNOWN_MISSING.get(spec["raw"], {}))
    con = duckdb.connect()
    dest_dir = out_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    rec: Dict[str, int] = {}
    for w in range(FIRST_WEEK, LAST_WEEK + 1):
        wk = f"2026-W{w:02d}"
        files = RT.week_files(spec, wk)
        dest = dest_dir / f"{wk}.parquet"
        if not files or dest.exists():
            continue
        df = con.execute(query(files, miss)).df()
        mp = l0.names_to_pc_keys(df["name"].unique().tolist(), reg) if len(df) else pd.Series(dtype=object)
        df["pc_key"] = df["name"].map(mp.where(mp.isin(keys))) if len(df) else []
        df = df.dropna(subset=["pc_key"]).drop(columns="name")
        df["date"] = pd.to_datetime(df["date"])
        num = [c for c in df.columns if c not in ("pc_key", "date")]
        df[num] = df[num].apply(pd.to_numeric, errors="coerce").astype("float64")
        df = df.groupby(["pc_key", "date"], as_index=False)[num].max()
        df["day"] = df["date"]
        df = df[["pc_key", "date", "day"] + num].sort_values(["pc_key", "date"], kind="mergesort").reset_index(drop=True)
        tmp = dest.with_name(dest.name + ".tmp")
        df.to_parquet(tmp, index=False, compression="zstd")
        tmp.replace(dest)
        rec[wk] = len(df)
        log(f"{TABLE} {wk}: {len(df):,} PC-days with a wireless row from {len(files)} file(s)")
    con.close()
    return rec


if __name__ == "__main__":
    r = build()
    print(f"{sum(r.values()):,} PC-days in {len(r)} week files", file=sys.stderr)
