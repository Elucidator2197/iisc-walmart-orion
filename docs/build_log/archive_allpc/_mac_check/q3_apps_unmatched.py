"""Q3: installed_application_daily_detail has 120-150 thousand hosts with no row in the device table, so their device class is unknown. One sample day (2026-09-02, a Wednesday in window L):
per device class, the number of hosts and the number of hosts that report at least one application whose vendor starts with 'Apple' (a Mac signal; calibrated on the classified hosts).
Counts only. Run: .venv/bin/python -I _mac_check/q3_apps_unmatched.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402
import build as B  # noqa: E402
from common import HOST, any_, day_range  # noqa: E402

ds = bqx.settings()["dataset"]
DAY1 = "2026-09-02"
SQL = f"""
WITH {B.dev_cte(ds)},
a AS (SELECT {HOST} AS x_host, {any_("LOWER(IFNULL(application_vendor, '')) LIKE 'apple%'")} AS has_apple_vendor_app
      FROM `{ds}.installed_application_daily_detail` WHERE computer_name IS NOT NULL AND {day_range(DAY1, DAY1)} GROUP BY x_host)
SELECT IFNULL(dev.os, 'no device row') AS os_class, COUNT(*) AS hosts, COUNT(IF(a.has_apple_vendor_app, 1, NULL)) AS hosts_with_apple_vendor_app
FROM a LEFT JOIN dev ON a.x_host = dev.host GROUP BY os_class ORDER BY os_class"""

if __name__ == "__main__":
    try:
        bqx.run(SQL, "q3_apps_unmatched", ["os_class", "hosts", "hosts_with_apple_vendor_app"])
    except Exception as e:      # noqa: BLE001
        print(f"  q3_apps_unmatched: {type(e).__name__}: {str(e)[:700]}")
