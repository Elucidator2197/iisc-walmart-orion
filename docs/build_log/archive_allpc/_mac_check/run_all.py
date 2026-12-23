"""Runs the coverage (A) and fill-rate (B) queries for every table, smallest dry run first inside each group. Each query is dry-run and printed by bqx.run().
A finished query (results/<name>.csv exists) is not run again. A failing query is logged and the next one runs.
Run (background): nohup .venv/bin/python -I _mac_check/run_all.py > _mac_check/run.log 2>&1 &"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402
import build as B  # noqa: E402
from common import E, L, RANGE, day_range  # noqa: E402

ds = bqx.settings()["dataset"]
cols = B.load_columns(str(bqx.RES / "q0_columns.csv"))

# tables whose first day in the source is after 2026-09-06 (b3_tables.csv of 28 Oct): only a row count is asked, to confirm there is nothing in the range
OUT_OF_RANGE = ["intune_mdm_certificate_status_daily_detail", "slowness_predictions_daily", "slowness_tanium_targets_daily", "stability_predictions_daily",
                "stability_tanium_targets_daily", "user_profile_daily_detail"]
TABLES = [t for t in sorted(cols) if t not in OUT_OF_RANGE]


def done(name: str) -> bool:
    return (bqx.RES / f"{name}.csv").exists()


def go(name, sql, expect):
    if done(name):
        print(f"  {name}: already done, skipped", flush=True)
        return
    try:
        bqx.run(sql, name, expect)
    except Exception as e:      # noqa: BLE001
        print(f"  {name}: {type(e).__name__}: {str(e)[:700]}", flush=True)


print("== 0. row counts of the tables that start after the range", flush=True)
for t in OUT_OF_RANGE:
    go(f"c0_count__{t}", f"SELECT COUNT(*) AS n_rows FROM `{ds}.{t}` WHERE {day_range(*RANGE)}", ["n_rows"])

print("== A. coverage: devices, days per device in the windows E and L, rows per device-day", flush=True)
size = {}
import csv  # noqa: E402
for r in csv.DictReader(open(bqx.HERE / "plan_dry.csv")):
    size[r["table"]] = float(r["A_EL"] or 0)
for t in sorted(TABLES, key=lambda x: size.get(x, 0)):
    go(f"a_cov__{t}", B.sql_coverage(ds, t, [E, L]), B.COVERAGE_COLS)

print("== B. column fill rates, early and late sample days", flush=True)
for t in sorted(TABLES, key=lambda x: size.get(x, 0)):
    names = [c for c, _ in cols[t]]
    go(f"b_fill__{t}", B.sql_fill(ds, t, names), B.fill_expect(names))

print("== finished. totals:", bqx.totals(), flush=True)
