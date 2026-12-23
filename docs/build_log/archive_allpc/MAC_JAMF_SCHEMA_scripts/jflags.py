"""Flag rules of MAC_JAMF_SCHEMA: which column names (and types) could carry a Mac fault or health signal, and which could join to the Orion tables.
Names and types only: no value of any column is read anywhere. A flag says "the name suggests it"; it is not proof that the column holds the signal, and a generic key / value
column (an event category, a performance key) can carry any signal in its row values without the name saying so.

Strength: strong = the name says the signal; weak = a related or spec field (a version, a total size, a restart time without cause, a CPU type).
Type: STRING, INT64, FLOAT64, BOOL, DATE and TIMESTAMP occur in the three groups. Each signal lists the types that cannot carry it ("poor" fit: a free-space column that is a BOOL or a
DATE); such a match is kept in flags.csv with fit = poor and is not counted.
Not flagged on purpose: the Windows 11 readiness fields (`win11_*`: TPM, secure boot, memory, processor) are Windows-only.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple


def norm(name: str) -> str:
    """lower-case snake form: camelCase is split, every other character becomes an underscore."""
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(name))
    return re.sub(r"[^A-Za-z0-9]+", "_", s).lower().strip("_")


def W(word: str) -> str:
    """a whole word: the neighbours are underscores, digits or the ends, never letters (so `fault` does not match `default`)."""
    return rf"(?<![a-z]){word}(?![a-z])"


NOT_TIME = {"BOOL"}
NOT_NUMBER = {"BOOL", "DATE", "TIMESTAMP", "DATETIME", "TIME", "BYTES"}
TIME_TYPES = {"DATE", "TIMESTAMP", "DATETIME", "TIME"}

GLOBAL_EXCLUDE = r"^win11_"

# signal key -> label, strong pattern, weak pattern, exclude pattern, poor types
SIGNALS: Dict[str, dict] = {
    "panic": dict(label="kernel panic",
                  strong=r"panic|kext|bugcheck|sysdiagnose|core_?dump|mini_?dump|crash_?dump|diagnostic_?report",
                  weak=r"kernel", exclude=None, poor=set()),
    "crash": dict(label="crash or hang",
                  strong=r"crash|hang|hung|not_?respond|unrespons|freez|frozen|beachball|spinning|force_?quit|watchdog|abnormal",
                  weak=r"exception|" + W("fault"), exclude=None, poor=set()),
    "shutdown": dict(label="shutdown cause or unexpected restart",
                     strong=r"shut_?down|power_?(off|cycle|loss|failure|event)|unexpected|unclean|improper|(restart|reboot)_?(reason|cause|count)",
                     weak=r"reboot|restart|re_boot|" + W("sleep") + "|" + W("wake"), exclude=None, poor=set()),
    "disk": dict(label="disk health, SMART, APFS",
                 strong=r"smart|apfs|bad_?(block|sector)|reallocated|wear|ssd_?life|disk_?(health|status|error|fail|latency)|drive_?(health|status|fail)|fsck|nvme|media_?error|io_?error|volume_?(health|error)|file_?system|filesystem|(read|write)_?latency|" + W("ssd"),
                 weak=r"storage_?type|disk_?type|drive_?type", exclude=None, poor=NOT_NUMBER - {"BOOL"}),
    "space": dict(label="free space",
                  strong=r"free_?(disk|space|storage)|disk_?(free|used)|used_?percent|available_?storage|storage_?available|(disk|drive|storage|volume)_?.*(avail|free)|(avail|free)_?.*(disk|drive|storage|space)",
                  weak=r"total_?(space|storage)|(storage|drive|disk)_?(capacity|total)|capacity_?(mb|gb)|disk_?total", exclude=r"ram", poor=NOT_NUMBER),
    "thermal": dict(label="thermal or throttling",
                    strong=r"thermal|throttl|temperature|overheat|fan_?speed|cooling|heat|" + W("fan") + "|" + W("temp"),
                    weak=r"cpu_?speed|processor_?speed|clock|frequency|mhz|ghz", exclude=None, poor=NOT_NUMBER),
    "battery": dict(label="battery condition",
                    strong=r"batter|cycle_?count|" + W("charg\\w*") + r"|power_?adapter|ac_?power",
                    weak=None, exclude=None, poor={"DATE", "TIMESTAMP", "DATETIME", "TIME", "BYTES"}),
    "filevault": dict(label="FileVault or encryption",
                      strong=r"file_?vault|" + W("fv") + r"|encrypt|bit_?locker|crypt|escrow|recovery_?key|secure_?token|bootstrap_?token",
                      weak=None, exclude=None, poor=set()),
    "mdm": dict(label="MDM or profile status",
                strong=r"mdm|profile|enroll|supervis|managed|declarative|compliance_?(state|expire)|check_?in|last_?sync|last_?contact|last_?inventory|inventory_?update|registration|management_?agent|provisioning|device_?owner|user_?approved|cert_?expire|certificate",
                weak=r"lock_?status|custom_?tags|group_?tag|trust_?type", exclude=r"managed_?device_?(id|name)|^managed_by$|managed_?reboot|autopilot_deployment_profile", poor=set()),
    "update": dict(label="macOS update or patch status",
                   strong=r"patch|software_?update|security_?update|pending_?update|update_?(status|available|required|pending)|needs_?update|out_?of_?date|outdated|minimum_?(operating_?system|version)|version_?30|below_?minimum|" + W("rsr"),
                   weak=r"compliance_?percent|compliant_|(?<![a-z])os_?version|operating_?system_?version|(?<![a-z])os_?build|operating_?system_?build|build_?number|(?<![a-z])os_?release|release_?id|(?<![a-z])os_?install|bios_?version|bios_?release|application_?version|current_?version|current_?release|minimum_?release|release_?date",
                   exclude=r"upgrade_?code", poor=set()),
    "boot": dict(label="boot or login time",
                 strong=r"(?<![a-z])boot|last_?reboot|reboot_?(ts|time|date)|logon|login|log_?in_|sign_?in|startup|start_?up|uptime|session",
                 weak=r"first_?seen|last_?online|last_?seen|last_?check_?in|last_?connection", exclude=r"user|^name$", poor=NOT_TIME),
    "memory": dict(label="memory pressure or swap",
                   strong=r"swap|pressure|paging|page_?(in|out|fault)|compress|wired|memory_?util|mem_?(util|used|free|usage)",
                   weak=r"(?<![a-z])ram(?![a-z])|memory", exclude=None, poor=NOT_NUMBER),
    "cpu": dict(label="CPU events",
                strong=r"cpu_?event|cpu_?(util|usage|load|percent|time|spike)|avg_?cpu|load_?average|loadavg|process_?cpu",
                weak=r"cpu|processor|cores", exclude=None, poor=set()),
    # not one of the 13 topics of the brief: the Mac age gap named in MAC_SIGNALS_V1 (an enrollment or install date to replace "first seen")
    "age": dict(label="Mac age or enrollment date (extra)",
                strong=r"last_?enrollment|enrolled_?ts|enrollment_?month|install_?date|assigned_?date|warranty|disposal_?date|device_?condition|install_?status|device_?registered",
                weak=None, exclude=r"^os_install|^bios", poor=set()),
}
# a software install date (SCCM installed software) is not the install date of a device
TABLE_EXCLUDE = {"age": {"sccm_installed_software"}}
ORDER = list(SIGNALS)
BRIEF_SIGNALS = [k for k in ORDER if k != "age"]

# generic key / value or event columns: the signal is in the row values, so no name can say which one
GENERIC = re.compile(r"^(event_category|event_evidence|performance_key|performance_value|health_status|metric_name|metric_value|performance_overall_score|start_time_utc|end_time_utc)$")

SERIAL = r"serial|(?<![a-z])sn(?![a-z])"
HOST = r"computer_?name|host_?name|machine_?name|device_?name|resource_?name|fqdn|netbios"
DEVICE_ID = r"^device_?id$|(^|_)(managed_device|intune_device|azure_ad_device|azure_active_directory_device|eas_device)_id$|resource_id$|asset_?tag|uuid"


def key_of(col: str, table_cols: List[str]) -> Optional[Tuple[str, str]]:
    """(key kind, join note) when the column could be a device key, else None. The join note says which Orion column it can meet, by name."""
    n = norm(col)
    ids = [norm(c) for c in table_cols]
    if re.search(SERIAL, n):
        return "serial", ("Orion device table serial number (same column name `serial_number`)" if n == "serial_number"
                          else "serial number, other column name: compare with the Orion device table serial number")
    if n == "computer_name":
        return "host name", "Orion computer_name (same name; short-host rule)"
    if n == "computer_id":
        return "device id", "Orion computer_id (same name)"
    if "udid" in n:
        return "device id", "Jamf hardware id: no Orion column of this name; reach Orion through a table that also holds a serial number or host name"
    if re.search(DEVICE_ID, n):
        return "device id", "device id of another system (Intune, Entra, SCCM): no Orion column of this name"
    if re.search(HOST, n):
        return "host name", "host name, other column name: compare with Orion computer_name (short-host rule)"
    has_key = any(re.search(SERIAL, x) or "udid" in x or x in {"computer_id", "device_id"} for x in ids)
    if n == "id" and has_key:
        return "device id", "record id of the source system: no Orion column of this name"
    if n in {"name", "display_name"} and has_key:
        return "host name", "name column of a device table (may be the host name; not confirmed)"
    return None


def flags_of(col: str, dtype: str, table: str = "") -> List[Tuple[str, str, str]]:
    """[(signal key, strength, fit)] for one column. fit = 'ok' or 'poor' (the type cannot carry the signal)."""
    n = norm(col)
    if re.search(GLOBAL_EXCLUDE, n):
        return []
    out = []
    for key, s in SIGNALS.items():
        if table in TABLE_EXCLUDE.get(key, ()):
            continue
        if s["exclude"] and re.search(s["exclude"], n):
            continue
        strength = None
        if s["strong"] and re.search(s["strong"], n):
            strength = "strong"
        elif s["weak"] and re.search(s["weak"], n):
            strength = "weak"
        if strength:
            out.append((key, strength, "poor" if dtype in s["poor"] else "ok"))
    return out
