#!/usr/bin/env python3
"""Prompt D4-local step 4: rows by device type in every log and event table we hold, for one recent week (2026-W42,
12-18 Oct, the last whole week every pull holds), zeros included. Local files only.

Device type of a short host (the rule of Prompt INV, from data/fleet/pcs.parquet and the retired-host list): Mac
(macOS / Apple / Mac model chassis), VM (is_virtual Yes or chassis Virtual), Windows desktop (Desktop, Mini PC,
All-in-One, Mini Tower, Space Saving, Lunch Box, Low Profile Desktop, Tower), Windows laptop (Notebook, Laptop,
Convertible, Detachable, docking variants, Tablet), other (any other chassis, sensor errors, or a host in neither list).
Fleet PCs per type come from the fleet list's W42 device rows, so a zero means 'no row', not 'no PC'.
Writes runs/2026-10-25_D4local/mac_logs_W42.csv.
"""

import glob
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "2026-10-25_D4local"
WK = "2026-W42"
DESK = {"Desktop", "Mini PC", "All-in-One", "Mini Tower", "Space Saving", "Lunch Box", "Low Profile Desktop", "Tower"}
LAP = {"Notebook", "Laptop", "Convertible", "Detachable", "Notebook, Docking Station", "Convertible, Docking Station",
       "Detachable, Docking Station", "Tablet"}
TYPES = ["Windows desktop", "Windows laptop", "Mac", "VM", "other"]


def typ(ex, ch, virt, os_):
    os_, ch = str(os_).lower(), str(ch)
    if ex == "Mac" or "mac" in os_ or ch.startswith(("Mac", "iMac")):
        return "Mac"
    if ex == "virtual machine" or str(virt) == "Yes" or ch == "Virtual":
        return "VM"
    if ch in DESK:
        return "Windows desktop"
    if ch in LAP:
        return "Windows laptop"
    return "other"


def main():
    reg = pd.read_parquet(ROOT / "data/fleet/pcs.parquet", columns=["host", "exclusion", "chassis_type", "is_virtual", "operating_system"])
    ret = pd.read_csv(ROOT / "data/incoming/retired_pcs/all_retired_hosts.csv.gz")
    T = {}
    for r in ret.itertuples():
        T[str(r.host).lower().strip()] = typ("", r.chassis_type, r.is_virtual, r.operating_system)
    for r in reg.itertuples():
        T[r.host] = typ(r.exclusion, r.chassis_type, r.is_virtual, r.operating_system)
    tt = pd.DataFrame({"h": list(T), "t": list(T.values())})
    con = duckdb.connect(config={"threads": 8, "memory_limit": "6GB"})
    con.register("TT", tt)
    jobs = [  # (table, pull, files, host column, what one row is)
        ("system_events_daily_log", "fleet_agg", f"data/raw/orion/system_events_daily_log/{WK}/fleet_agg.jsonl.gz", "host", "PC-day-log-level-event id count"),
        ("system_events_daily_log", "oct_extend", f"data/raw/orion/system_events_daily_log/{WK}/oct_extend.jsonl.gz", "computer_name", "raw event row (store PCs)"),
        ("system_events_daily_log", "d3_system_events", f"data/incoming/d3_system_events/orion_week_{WK}/*.jsonl.gz", "host", "PC-day counts by level and event id"),
        ("event_details_daily_log", "fleet_uniform (15% sample)", f"data/raw/orion/event_details_daily_log/{WK}/fleet_uniform.jsonl.gz", "computer_name", "raw event row"),
        ("event_details_daily_log", "d3_events", f"data/incoming/d3_events/orion_week_{WK}/*.jsonl.gz", "host", "PC-day counts per event category"),
        ("device_performance_event_daily_summary", "fleet_uniform", f"data/raw/orion/device_performance_event_daily_summary/{WK}/fleet_uniform.jsonl.gz", "computer_name", "PC-day-event category"),
        ("application_crash_daily_log", "fleet_uniform", f"data/raw/orion/application_crash_daily_log/{WK}/fleet_uniform.jsonl.gz", "computer_name", "PC-day-process"),
        ("device_driver_errors_daily_detail", "fleet_uniform", f"data/raw/orion/device_driver_errors_daily_detail/{WK}/fleet_uniform.jsonl.gz", "computer_name", "PC-day-driver error"),
        ("hygiene_checks_daily_summary", "fleet_uniform", f"data/raw/orion/hygiene_checks_daily_summary/{WK}/fleet_uniform.jsonl.gz", "computer_name", "PC-day-check"),
        ("device_daily_detail (reference: all PCs)", "fleet_uniform", f"data/raw/orion/device_daily_detail/{WK}/fleet_uniform.jsonl.gz", "computer_name", "PC-day"),
    ]
    out = []
    for t, pl, pat, hc, one in jobs:
        fl = sorted(glob.glob(str(ROOT / pat)))
        if not fl:
            out.append({"table": t, "pull": pl, "week": WK, "one_row_is": one, "files": 0, **{f"rows {k}": "no file" for k in TYPES}})
            continue
        d = con.execute(f"""SELECT coalesce(TT.t, 'other') AS t, count(*) AS rows, count(DISTINCT x.h) AS pcs FROM
            (SELECT lower(split_part(trim(CAST({hc} AS VARCHAR)), '.', 1)) AS h FROM read_json({fl}, format='newline_delimited',
             columns={{'{hc}': 'VARCHAR'}}, ignore_errors=true)) x LEFT JOIN TT ON TT.h = x.h GROUP BY 1""").df().set_index("t")
        rec = {"table": t, "pull": pl, "week": WK, "one_row_is": one, "files": len(fl)}
        for k in TYPES:
            rec[f"rows {k}"] = int(d.loc[k, "rows"]) if k in d.index else 0
            rec[f"PCs {k}"] = int(d.loc[k, "pcs"]) if k in d.index else 0
        out.append(rec)
        print(t, pl, {k: rec[f"rows {k}"] for k in TYPES}, flush=True)
    pd.DataFrame(out).to_csv(RUN / "mac_logs_W42.csv", index=False)


if __name__ == "__main__":
    main()
