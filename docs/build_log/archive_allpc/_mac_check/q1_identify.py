"""Q1 (check 1): which column marks the operating system, and how Macs are identified, in the device table (the device registry of the dataset).
Counts of devices by OS name, by agreement of the three Mac signals, and the values of model / manufacturer / chassis / OS / architecture among Macs (values with fewer than 5 devices are not returned).
Run: .venv/bin/python -I _mac_check/q1_identify.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bqx  # noqa: E402
from common import *  # noqa: E402,F401,F403

ds = bqx.settings()["dataset"]
T = f"`{ds}.device_daily_detail`"
W = f"computer_name IS NOT NULL AND {day_range(*RANGE)}"

Q1A = f"""
WITH hd AS (SELECT {HOST} AS host, {DAY} AS d, operating_system AS os_name FROM {T} WHERE {W} GROUP BY host, d, os_name),
hp AS (SELECT host, os_name, COUNT(*) AS days FROM hd GROUP BY host, os_name)
SELECT os_name, COUNT(*) AS devices, AVG(days) AS avg_days_with_this_name FROM hp GROUP BY os_name ORDER BY devices DESC LIMIT 100"""

Q1B = f"""
WITH h AS (
  SELECT {HOST} AS host,
         {any_("LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%'")} AS mac_os_name,
         {any_("LOWER(IFNULL(manufacturer, '')) = 'apple'")} AS apple_manufacturer,
         {any_("REGEXP_CONTAINS(IFNULL(chassis_type, ''), r'^(Mac|MacBook)')")} AS mac_chassis,
         {any_(WIN_ROW)} AS windows_os_name
  FROM {T} WHERE {W} GROUP BY host)
SELECT mac_os_name, apple_manufacturer, mac_chassis, windows_os_name, COUNT(*) AS devices FROM h GROUP BY mac_os_name, apple_manufacturer, mac_chassis, windows_os_name ORDER BY devices DESC"""

Q1C = f"""
WITH r AS (SELECT {HOST} AS host, model, manufacturer, chassis_type, operating_system AS os_name, os_version, cpu_architecture
           FROM {T} WHERE {W} AND {MAC_ROW}),
x AS (SELECT host, a.attr AS attr, a.val AS val
      FROM r, UNNEST([STRUCT('model' AS attr, model AS val), STRUCT('manufacturer', manufacturer), STRUCT('chassis_type', chassis_type),
                      STRUCT('os_name', os_name), STRUCT('os_version', os_version), STRUCT('cpu_architecture', cpu_architecture)]) AS a
      GROUP BY host, attr, val),
c AS (SELECT attr, val, COUNT(*) AS devices FROM x GROUP BY attr, val HAVING COUNT(*) >= 5)
SELECT attr, val, devices FROM c QUALIFY ROW_NUMBER() OVER (PARTITION BY attr ORDER BY devices DESC) <= 40 ORDER BY attr, devices DESC"""

JOBS = [("q1a_os_names", Q1A, ["os_name", "devices", "avg_days_with_this_name"]),
        ("q1b_mac_signals", Q1B, ["mac_os_name", "apple_manufacturer", "mac_chassis", "windows_os_name", "devices"]),
        ("q1c_mac_attributes", Q1C, ["attr", "val", "devices"])]

if __name__ == "__main__":
    for name, sql, cols in JOBS:
        try:
            bqx.run(sql, name, cols)
        except Exception as e:      # noqa: BLE001
            print(f"  {name}: {type(e).__name__}: {str(e)[:600]}")
    print("totals so far:", bqx.totals())
