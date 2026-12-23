"""Q4: the 56 days between window E and window L (2026-05-30 .. 2026-07-23) for the seven tables that had no Mac rows in E and L, so that 'no Mac rows' holds for all 143 days of the range.
Same coverage query as check 2 over that one period; the 'A' rows are the devices with at least one row in the period, by device class.
Run: .venv/bin/python -I _mac_check/q4_middle.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402
import build as B  # noqa: E402

ds = bqx.settings()["dataset"]
M = ("2026-05-30", "2026-07-23")
TABLES = ["device_driver_errors_daily_detail", "dhcp_interface_daily_detail", "gpu_utilization_daily_detail", "hygiene_checks_daily_summary", "wireless_network_daily_detail",
          "device_drivers_daily_detail", "system_events_daily_log"]

if __name__ == "__main__":
    for t in TABLES:
        name = f"a_mid__{t}"
        if (bqx.RES / f"{name}.csv").exists():
            print(f"  {name}: already done, skipped")
            continue
        try:
            bqx.run(B.sql_coverage(ds, t, [M]), name, B.COVERAGE_COLS)
        except Exception as e:      # noqa: BLE001
            print(f"  {name}: {type(e).__name__}: {str(e)[:600]}")
    print("totals so far:", bqx.totals())
