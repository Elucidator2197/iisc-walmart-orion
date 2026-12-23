"""Q2 (check 4 support): which log names do Macs have in system_events_daily_log, compared with Windows, on the sample days (3 weekdays in each window)?
Counts of rows and approximate devices per device class, log_name and level. The back-fill pull of system events keeps log_name 'System', 'Application' or names containing 'Storage' / 'Kernel'
(ew.vpn.wholefleet.LOG_FILTER); this shows what that filter would keep for a Mac. At most the 60 largest (log_name, level) groups per class are returned.
Run: .venv/bin/python -I _mac_check/q2_sysevents_logs.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402
import build as B  # noqa: E402
from common import HOST, day_ranges  # noqa: E402

ds = bqx.settings()["dataset"]
SQL = f"""
WITH {B.dev_cte(ds)},
t AS (SELECT {HOST} AS x_host, log_name, level FROM `{ds}.system_events_daily_log` WHERE {day_ranges(B.FILL_DAYS3)}),
g AS (SELECT IFNULL(dev.os, 'no device row') AS os_class, t.log_name AS log_name, t.level AS level, COUNT(*) AS n_rows, APPROX_COUNT_DISTINCT(t.x_host) AS devices_approx
      FROM t LEFT JOIN dev ON t.x_host = dev.host GROUP BY os_class, log_name, level)
SELECT os_class, log_name, level, n_rows, devices_approx FROM g
QUALIFY ROW_NUMBER() OVER (PARTITION BY os_class ORDER BY n_rows DESC) <= 60 ORDER BY os_class, n_rows DESC"""

if __name__ == "__main__":
    try:
        bqx.run(SQL, "q2_sysevents_logs", ["os_class", "log_name", "level", "n_rows", "devices_approx"])
    except Exception as e:      # noqa: BLE001
        print(f"  q2_sysevents_logs: {type(e).__name__}: {str(e)[:700]}")
