"""B10: Mac content of the Orion-named / Tanium-named tables of the query (sandbox) project that are not the Orion views: the device inventory snapshots (Orion + Intune + Jamf + Cascade columns),
the copy of the Orion device table and the Tanium test device table. Counts only; no host name, serial or user is selected.
  .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b10_sandbox.py plan|run [NAME ...]"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b5_sql as S  # noqa: E402
import bqx  # noqa: E402

s = bqx.settings()
SBX = s["project"]
bqx.register_names(s["dataset"], SBX)
INV = f"{SBX}.{bqx.sandbox_name('orion_inventory')}"      # dataset names are read from a scratch file, never kept in the code

# Mac fields of the inventory snapshot, by source system (columns named in the b2 metadata)
FIELDS = [
    "orion_os_version", "orion_operating_system_build_number", "orion_cpu", "orion_cpu_architecture", "orion_device_uptime_days", "orion_disk_free_space_gb",
    "jamf_operating_system_version", "jamf_operating_system_build", "jamf_processor_type", "jamf_total_number_of_cores", "jamf_processor_speed_mhz", "jamf_total_ram_mb",
    "jamf_battery_cycle_count", "jamf_battery_condition", "jamf_battery_capacity", "jamf_free_disk_space_mb", "jamf_drive_capacity_mb", "jamf_managed", "jamf_last_check_in", "jamf_last_inventory_update",
    "jamf_last_enrollment",
    "intune_compliance_state", "intune_enrollment_type", "intune_last_sync_ts", "intune_os_version", "intune_free_storage_bytes", "intune_registration_state", "intune_management_agent",
    "cascade_cpu_type", "cascade_cpu_architecture", "cascade_battery_condition", "cascade_OS_version_number", "cascade_device_type",
]


def inventory(table):
    flags = ", ".join(f"{S.usable(c)} AS f{j}" for j, c in enumerate(FIELDS))
    aggs = ", ".join(f"COUNTIF(is_mac AND f{j}) AS mac_f{j}" for j in range(len(FIELDS)))
    sql = f"""WITH m AS (
  SELECT LOWER(SPLIT(CAST(orion_computer_name AS STRING), '.')[OFFSET(0)]) AS host, SUBSTR(CAST(orion_load_date AS STRING), 1, 10) AS d, SUBSTR(CAST(jamf_load_date AS STRING), 1, 10) AS jd,
         (LOWER(IFNULL(CAST(orion_operating_system AS STRING), '')) LIKE 'macos%') AS is_mac, (jamf_id IS NOT NULL) AS in_jamf, {flags}
  FROM `{INV}.{table}`
)
SELECT COUNT(*) AS rows_all, COUNT(DISTINCT host) AS hosts_all, MIN(d) AS min_orion_day, MAX(d) AS max_orion_day, COUNT(DISTINCT d) AS orion_days, MIN(jd) AS min_jamf_day, MAX(jd) AS max_jamf_day,
       COUNTIF(is_mac) AS mac_rows, COUNT(DISTINCT IF(is_mac, host, NULL)) AS mac_hosts, COUNTIF(in_jamf) AS jamf_rows, COUNTIF(is_mac AND in_jamf) AS mac_rows_in_jamf, {aggs}
FROM m"""
    exp = ["rows_all", "hosts_all", "min_orion_day", "max_orion_day", "orion_days", "min_jamf_day", "max_jamf_day", "mac_rows", "mac_hosts", "jamf_rows", "mac_rows_in_jamf"] + [f"mac_f{j}" for j in range(len(FIELDS))]
    return sql, exp


def copy_range(path, label):
    sql = f"""SELECT SUBSTR(CAST(load_date AS STRING), 1, 7) AS month, COUNT(*) AS rows_all,
       COUNTIF({S.MAC_ROW}) AS mac_rows, COUNT(DISTINCT IF({S.MAC_ROW}, {S.HOST}, NULL)) AS mac_hosts, COUNT(DISTINCT SUBSTR(CAST(load_date AS STRING), 1, 10)) AS days
FROM `{path}` WHERE computer_name IS NOT NULL GROUP BY month"""
    return sql, ["month", "rows_all", "mac_rows", "mac_hosts", "days"]


JOBS = {
    "inv_latest": inventory("maser_device_inventory_ORION_latest"),
    "inv_60days": inventory("master_device_inventory_60daysORION"),
    "inv_30days": inventory("master_inventory_ORION_30days"),
    "orion_copy_months": copy_range(f"{SBX}.{bqx.sandbox_name('orion_copy')}.device_daily_detail_2026_01_01_to_2026_07_31", "copy"),
    "tanium_test_2_months": copy_range(f"{SBX}.{bqx.sandbox_name('tanium_test_2')}.testing_device_daily_detail", "test 2"),
}

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "plan"
    names = sys.argv[2:] or list(JOBS)
    for n in names:
        sql, exp = JOBS[n]
        try:
            if mode == "plan":
                bqx.dry(sql, f"b10_{n}")
            else:
                bqx.run(sql, f"b10_{n}", exp)
        except bqx.NeedApproval as e:
            print("  STOP, approval needed:", e)
            break
        except Exception as e:      # noqa: BLE001
            print(f"  {n}: {type(e).__name__}: {bqx.scrub(e)[:700]}")
    print("totals so far:", bqx.totals())
