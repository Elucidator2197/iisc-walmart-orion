"""C1: size of the OPTIONAL gap-fill that Part C would download if the rule were read as "not local for the weeks the Mac model needs" instead of "not local by column name".
No row is downloaded and nothing is stored: the query is only DRY-RUN (free), its bytes and the estimated row count are printed and logged.

Why it exists: by name, every Orion field with 70% or more coverage of Macs on most days is already local (reports/mac_signals_v1/c_screening.csv), so Part C downloads nothing. But three of those
fields (os_version, operating_system_build_number, cpu) are local only in raw device_daily_detail for W30..W43 plus 2 backfill files (W43..W44): the weeks before W30 are not local.
  .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/c1_plan.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b5_sql as S  # noqa: E402
import bqx  # noqa: E402

ds = bqx.settings()["dataset"]
bqx.register_names(ds)
FIRST, LAST = "2026-04-01", "2026-07-19"          # the range of the brief up to the Sunday before the Monday of W30 (2026-07-20)
COLS = ["computer_name", "load_date", "operating_system", "os_version", "operating_system_build_number", "cpu", "cpu_architecture"]

sql = f"""SELECT {", ".join(f"`{c}`" for c in COLS)}
FROM `{ds}.device_daily_detail`
WHERE computer_name IS NOT NULL AND {S.day_range(FIRST, LAST)} AND {S.MAC_ROW}"""
b = bqx.dry(sql, "c1_gapfill_os_chip")

# estimated rows: the Mac rows per day already counted in b6 (device table job), summed over the days of the range
rows = 0.0
days = 0
for r in S.load_rows(bqx.RES / "b6_device_daily_detail.csv"):
    if r["kind"] == "day" and FIRST <= r["dkey"] <= LAST:
        rows += S.fnum(r["rows_n"])
        days += 1
print(f"estimated rows: {rows:,.0f} Mac rows over {days} days ({FIRST}..{LAST}); columns {len(COLS)}")
print(f"estimated scan: {b / 1e9:,.2f} GB = ${bqx.cost_usd(b):.3f}; spent so far ${bqx.totals()['usd']:.3f} (nothing is run)")

import common  # noqa: E402
import pandas as pd  # noqa: E402
common.write_csv(pd.DataFrame([{
    "table": "device_daily_detail", "columns": ", ".join(c for c in COLS if c not in ("computer_name", "load_date")) + " (+ key and day)",
    "estimated_rows": int(rows), "first_day": FIRST, "last_day": LAST, "dry_run_bytes": b, "estimated_query_cost_usd": round(bqx.cost_usd(b), 4),
    "estimated_parquet_mb": "under 150", "status": "proposed, NOT run: nothing is eligible under the by-name rule; waits for approval"}]), "c_gapfill_proposal.csv")
