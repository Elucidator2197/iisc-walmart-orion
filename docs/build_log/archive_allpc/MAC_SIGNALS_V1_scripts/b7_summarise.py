"""B7: from the aggregate result files of b6 to one summary row per field (scratch: results/mac_signals_v1/_tmp/b7_coverage_all.csv; the report version is made by b9).
The denominator of the daily coverage is the number of Macs with a device-table row on that day (from the device-table job).
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b7_summarise.py"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b5_sql as S  # noqa: E402
import b6_coverage as B  # noqa: E402
import bqx  # noqa: E402

dd = S.load_rows(bqx.RES / "b6_device_daily_detail.csv")
reg_by_day = {r["dkey"]: S.fnum(r["hostdays"]) for r in dd if r["kind"] == "day"}
n_reg = S.fnum(next(r for r in dd if r["kind"] == "host")["n_groups"])
all_days = sorted(reg_by_day)
print(f"device table: {len(all_days)} days with Mac rows ({all_days[0]}..{all_days[-1]}); Macs in the range {int(n_reg):,}; Macs per day min/median/max "
      f"{int(min(reg_by_day.values())):,}/{int(sorted(reg_by_day.values())[len(reg_by_day) // 2]):,}/{int(max(reg_by_day.values())):,}")

out = []
for job, (table, cols, where, label) in B.JOBS.items():
    p = bqx.RES / f"b6_{job}.csv"
    if not p.exists():
        continue
    rows = S.load_rows(p)
    # the sample-day jobs use only the days they read as denominators
    for s in S.summarise(rows, cols, reg_by_day, n_reg):
        s.update({"table": table, "days_read": label, "macs_in_registry": int(n_reg)})
        out.append(s)

fields = ["table", "column", "type", "days_read", "macs_in_registry", "macs_with_rows_in_table", "macs_with_values", "days_per_mac_q1", "days_per_mac_median", "days_per_mac_q3",
          "mac_rows", "usable_rows", "fill_rate", "days_table_has_mac_rows", "median_daily_coverage", "days_at_or_above_70pct", "share_of_table_days_at_or_above_70pct"]
with open(bqx.RES.parent / "b7_coverage_all.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fields)
    w.writeheader()
    for r in out:
        w.writerow({k: r.get(k, "") for k in fields})
print(len(out), "field rows written")
