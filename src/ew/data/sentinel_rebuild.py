"""Rebuild of the feature tables that held the sign-less "no reading" marker (step 14, 29 Oct 2026; local raw files only, nothing is pulled).

The session-1 back-fill tables built with ew.data.addon_tables.NUM before the sign fix are moved to _archive/sentinel_fix_2026-10-29/ (not deleted) and built again from the same raw files with
the signed rule (-99999 and 99999 are missing):
  data/features/addon_tables/backfill_vpn1__battery_daily/        bat_health_pct, bat_cycles   (W15-W30)
  data/features/backfill_vpn1_tables/device_performance_daily/    six performance columns      (W15-W30)
Rows before and after are written to docs/build_log/SENTINEL_REBUILD.csv. Weeks W37 and later (the August tail tables) are never opened.
    PYTHONPATH=src python -m ew.data.sentinel_rebuild
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

import duckdb
import pandas as pd

from ew.core import paths

TABLES = {"backfill_vpn1__battery_daily": ("addon_tables", "backfill_vpn1__battery_daily", ["bat_health_pct", "bat_cycles"]),
          "device_performance_daily": ("backfill_vpn1_tables", "device_performance_daily",
                                       ["performance_overall_score", "avg_cpu_utilization", "avg_cpu_kernel_utilization", "avg_cpu_queue_length", "avg_memory_utilization", "memory_pressure_avg"])}
ARCHIVE = "sentinel_fix_2026-10-29"


def counts(folder: Path, cols: List[str]) -> Dict[str, Any]:
    c = duckdb.connect()
    fs = sorted(str(p) for p in folder.glob("2026-W*.parquet"))
    sel = ", ".join(f'count("{x}") AS nn_{x}, count(*) FILTER (WHERE "{x}" = 99999) AS m_{x}' for x in cols)
    r = c.execute(f"SELECT count(*) AS rows, count(DISTINCT pc_key) AS pcs, {sel} FROM read_parquet({fs}, union_by_name=true)").df().iloc[0]
    c.close()
    return {k: int(v) for k, v in r.items()} | {"files": len(fs)}


def run(log=print) -> pd.DataFrame:
    from ew.data import addon_tables as AT
    from ew.vpn import rebuild_orion as RO
    root = paths.get_features_dir()
    arch = paths.get_root() / "_archive" / ARCHIVE
    rows = []
    for name, (grp, sub, cols) in TABLES.items():
        folder = root / grp / sub
        before = counts(folder, cols)
        dest = arch / grp / sub
        if dest.exists():
            sys.exit(f"{dest} exists: the table was already archived")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(folder), str(dest))
        log(f"{name}: archived {before['files']} files to {dest}")
        if name == "device_performance_daily":
            RO.build_perf_summary(log)
        else:
            orig = AT.settings
            AT.settings = lambda: {**orig(), "pull": "backfill_vpn1", "pulls": ["backfill_vpn1"], "first_week": RO.FIRST_WEEK, "cutoff_day": RO.CUTOFF}
            try:
                AT.build(["battery_daily"], None, log, raw_dir=RO.features_dir() / "backfill_vpn1_raw")
            finally:
                AT.settings = orig
        after = counts(folder, cols)
        for tag, d in (("before", before), ("after", after)):
            rows.append({"table": name, "state": tag, **d})
        log(f"{name}: rows {before['rows']:,} -> {after['rows']:,}")
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = run()
    out = paths.get_build_log_dir() / "SENTINEL_REBUILD.csv"
    df.to_csv(out, index=False)
    print(df.to_string())
