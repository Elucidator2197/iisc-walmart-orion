"""B12: the Mac fields of the hardware-inventory table of the Tanium test dataset 1 (an EXTERNAL table of April 2025; the metadata lists no size for it, so 0 rows in __TABLES__ means 'unknown', not 'empty').
Found by the name search (b3) for FileVault, battery, OS version, chip and disk. Counts only: for each non-identifier column, the number of Mac devices with a usable value and the fill rate.
No identifier (ID, Name, SerialNumber, IP, MAC, user, location) is selected, grouped or written.
  .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b12_tanium_test1.py plan|run [NAME ...]
Results (aggregates) -> results/mac_signals_v1/_tmp/bq/b12_<name>.csv."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b5_sql as S  # noqa: E402
import bqx  # noqa: E402

s = bqx.settings()
bqx.register_names(s["dataset"], s["project"])
T = f"{s['project']}.{bqx.sandbox_name('tanium_test_1')}.hardware_inventory"      # dataset names are read from a scratch file, never kept in the code

IDENT = {"ID", "Name", "SerialNumber", "IPv4Address", "MAC", "PrimaryUser", "AdapterMAC", "PrimaryIPAddress", "DHCPServer", "NetworkGateway", "DNSServer", "PrimarySSID", "LocationCountry",
         "LocationState", "LocationCity", "LocationStreet", "LocationNumber", "OUPath", "TagValue", "AdapterConnectionID", "Locale", "TimeZone", "TimeZoneOffset", "Domain", "TagCategory", "TagName"}
COLS = ["WindowsMajorVersion", "MacVersion", "WindowsReleaseId", "Manufacturer", "ChassisType", "CPU", "CPUArchitecture", "RAM", "LastReboot", "FirstSeen", "LastSeen", "VirtualPlatform", "Model",
        "OSInstall", "AdapterName", "AdapterManufacturer", "AdapterType", "AdapterSpeed", "BatteryModel", "BatteryManufacturer", "BatteryDesignedCapacitymWh", "BatteryCurrentCapacitymWh",
        "BatteryCycleCount", "BatteryHealth", "BIOSVersion", "EncryptionStatus", "BitLockerDrive", "BitLockerEncryptionMethod", "BitLockerProtectionStatus", "BitLockerConversionStatus",
        "BitLockerEncryptionPercentage", "BitLockerLockStatus", "BitLockerKeyProtectorType", "FileVaultAvailability", "FileVaultFullySecure", "FileVaultStatus", "DiskFreeSpace"]
assert not (set(COLS) & IDENT)
MAC = "(LOWER(IFNULL(CAST(OsPlatform AS STRING), '')) LIKE 'mac%' OR LOWER(IFNULL(CAST(OsPlatform AS STRING), '')) LIKE 'darwin%' OR LOWER(IFNULL(CAST(Manufacturer AS STRING), '')) = 'apple')"


def platforms():
    """The labels of OsPlatform with the number of rows and devices."""
    sql = f"SELECT CAST(OsPlatform AS STRING) AS platform, COUNT(*) AS rows_n, COUNT(DISTINCT ID) AS devices FROM `{T}` GROUP BY platform"
    return sql, ["platform", "rows_n", "devices"]


def fields():
    flags = ", ".join(f"COUNTIF({S.usable(c)}) AS u{j}" for j, c in enumerate(COLS))
    sql = f"""SELECT COUNT(*) AS mac_rows, COUNT(DISTINCT ID) AS mac_devices, MIN(SUBSTR(CAST(LastSeen AS STRING), 1, 10)) AS last_seen_min, MAX(SUBSTR(CAST(LastSeen AS STRING), 1, 10)) AS last_seen_max,
       COUNT(DISTINCT SUBSTR(CAST(LastSeen AS STRING), 1, 10)) AS last_seen_days, {flags}
FROM `{T}` WHERE {MAC}"""
    return sql, ["mac_rows", "mac_devices", "last_seen_min", "last_seen_max", "last_seen_days"] + [f"u{j}" for j in range(len(COLS))]


def devices_with_value():
    """Mac devices (distinct ID) with a usable value, per column."""
    flags = ", ".join(f"COUNT(DISTINCT IF({S.usable(c)}, ID, NULL)) AS d{j}" for j, c in enumerate(COLS))
    sql = f"SELECT COUNT(DISTINCT ID) AS mac_devices, {flags} FROM `{T}` WHERE {MAC}"
    return sql, ["mac_devices"] + [f"d{j}" for j in range(len(COLS))]


JOBS = {"platforms": platforms(), "fields": fields(), "devices_with_value": devices_with_value()}

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "plan"
    names = sys.argv[2:] or list(JOBS)
    for n in names:
        sql, exp = JOBS[n]
        try:
            if mode == "plan":
                bqx.dry(sql, f"b12_{n}")
            else:
                bqx.run(sql, f"b12_{n}", exp)
        except bqx.NeedApproval as e:
            print("  STOP, approval needed:", e)
            break
        except Exception as e:      # noqa: BLE001
            print(f"  {n}: {type(e).__name__}: {bqx.scrub(e)[:700]}")
    print("totals so far:", bqx.totals())
