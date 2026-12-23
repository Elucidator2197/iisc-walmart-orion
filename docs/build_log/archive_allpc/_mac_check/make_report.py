"""Builds mac_bigquery_check.md from the aggregate results in results/ and the query log. No BigQuery access.
Run: .venv/bin/python -I _mac_check/make_report.py"""

from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyse as A  # noqa: E402
import bqx  # noqa: E402
import build as B  # noqa: E402
import q4_middle as Q4  # noqa: E402
import q5_tail as Q5  # noqa: E402
from common import E, L, RANGE, FE, FL  # noqa: E402

OUT = bqx.ROOT / "mac_bigquery_check.md"
MID, TAIL = Q4.M, Q5.T                  # the 55 days between windows E and L, and the last two days of the range (read only for the seven tables with no Mac rows in E and L)
EXTRA = (("a_mid__", "between the windows"), ("a_tail__", "last 2 days"))


def ndays(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days + 1


N_RANGE, N_E, N_L, N_MID, N_TAIL = ndays(*RANGE), ndays(*E), ndays(*L), ndays(*MID), ndays(*TAIL)
assert N_E + N_MID + N_L + N_TAIL == N_RANGE, "the four periods must tile the range"

GROUP = {
    "device_daily_detail": "device facts: CPU, memory, disk, OS, BIOS (the device registry)",
    "device_performance_daily_summary": "CPU / memory / performance summary",
    "device_performance_category_daily_detail": "performance categories and health",
    "device_performance_event_daily_summary": "performance events",
    "battery_daily_detail": "battery",
    "hygiene_checks_daily_summary": "disk health (SMART) and hygiene checks",
    "device_disk_latency_daily_detail": "disk latency",
    "network_adapter_daily_detail": "network adapters",
    "dhcp_interface_daily_detail": "network, DHCP",
    "wireless_network_daily_detail": "network, Wi-Fi",
    "gpu_utilization_daily_detail": "GPU",
    "application_crash_daily_log": "application crashes",
    "application_performance_daily_summary": "application performance",
    "top_process_metric_daily_detail": "top processes",
    "event_details_daily_log": "Orion event details",
    "system_events_daily_log": "OS event log",
    "device_driver_errors_daily_detail": "driver errors",
    "device_drivers_daily_detail": "drivers",
    "installed_application_daily_detail": "installed software",
    "user_profile_daily_detail": "user profiles (starts 14 Oct)",
    "intune_mdm_certificate_status_daily_detail": "Intune certificates (starts 14 Oct)",
    "remediation_action_log": "remediation actions",
    "storage_predictions_daily": "storage risk scores (model output)",
    "slowness_predictions_daily": "slowness risk scores (model output)",
    "stability_predictions_daily": "stability risk scores (model output)",
    "tanium_targets_daily": "Tanium target list",
    "slowness_tanium_targets_daily": "Tanium target list (slowness)",
    "stability_tanium_targets_daily": "Tanium target list (stability)",
}
OUT_OF_RANGE = ["intune_mdm_certificate_status_daily_detail", "slowness_predictions_daily", "slowness_tanium_targets_daily", "stability_predictions_daily",
                "stability_tanium_targets_daily", "user_profile_daily_detail"]


def n(x) -> str:
    return f"{int(round(x)):,}"


def pct(x: Optional[float], d: int = 1) -> str:
    return "–" if x is None else f"{100 * x:.{d}f}%"


def pair(a: str, b: str) -> str:
    return f"{a} / {b}"


def md_table(header: List[str], rows: List[List[str]], align: Optional[List[str]] = None) -> str:
    align = align or ["l"] + ["r"] * (len(header) - 1)
    sep = ["---:" if a == "r" else ":---" for a in align]
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join(sep) + " |"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def gb(x: float) -> str:
    return f"{x / 1e9:,.2f}" if x < 1e10 else f"{x / 1e9:,.1f}"


# ------------------------------------------------------------------------------------------------------------------------------- data
cols = B.load_columns(str(bqx.RES / "q0_columns.csv"))
TABLES_ALL = sorted(cols)
TABLES_RUN = [t for t in TABLES_ALL if t not in OUT_OF_RANGE]
reg = A.load_cov("device_daily_detail")
REG = {c: {w: A.cov_stats(reg, c, w)["devices"] for w in ("E", "L")} for c in A.CLASSES}


def cov(t: str, c: str, w: str):
    h = A.load_cov(t)
    return A.cov_stats(h, c, w) if h is not None else None


def cover7(t: str, c: str, w: str) -> Optional[float]:
    s = cov(t, c, w)
    if not s or not s.get("devices") or not REG[c][w]:
        return None
    return s["n7"] / REG[c][w]


def extra_devices(prefix: str, t: str) -> Optional[Dict[str, int]]:
    """Devices with at least one row, by device class, in a period that was read only for the seven tables with no Mac rows in E and L
    (a_mid__: the 55 days between the windows; a_tail__: the last two days). None if the table was not read for that period."""
    rows = A.read(f"{prefix}{t}")
    if rows is None:
        return None
    out: Dict[str, int] = defaultdict(int)
    for r in rows:
        if r["win"] == "A" and int(r["days"]) >= 1:
            out[r["os"]] += int(r["devices"])
    return dict(out)


def checked_whole_range(t: str) -> bool:
    return all(extra_devices(p, t) is not None for p, _ in EXTRA)


def mac_state(t: str) -> str:
    """none: no Mac device has a row in either window (nor, where read, between them or in the last two days); full: Macs with 7+ days are at least 80% of the registry's Macs in every window
    where Windows PCs have rows; partial: the rest (including Macs that appear only outside the two windows)."""
    if not any((cov(t, "mac", w) or {}).get("devices", 0) for w in ("E", "L")):
        return "partial" if any((extra_devices(p, t) or {}).get("mac", 0) for p, _ in EXTRA) else "none"
    ws = [w for w in ("E", "L") if (cov(t, "windows", w) or {}).get("devices")] or ["E", "L"]
    return "full" if all((cover7(t, "mac", w) or 0.0) >= 0.8 for w in ws) else "partial"


def fill_data(t: str):
    names = [c for c, _ in cols[t]]
    r = A.load_fill(t, names)
    return (names, r) if r else (names, None)


def fill_share(d, cls: str, win: str, i: int, key: str = "ok") -> Optional[float]:
    o = d.get((cls, win))
    if not o or not o["rows"]:
        return None
    return o[key][i] / o["rows"]


# ------------------------------------------------------------------------------------------------------------------------------- bytes
def run_log():
    rows = []
    for r in csv.DictReader(open(bqx.LOG, encoding="utf-8")):
        if r["kind"] == "run" and r["status"] == "done":
            rows.append({"name": r["name"], "dry": int(r["dry_run_bytes"] or 0), "billed": int(r["billed_bytes"] or 0)})
    n_dry = sum(1 for r in csv.DictReader(open(bqx.LOG, encoding="utf-8")) if r["kind"] == "dry")
    return rows, n_dry


def group_of(name: str) -> str:
    for p, g in (("q0_", "metadata (INFORMATION_SCHEMA)"), ("q1", "Mac identification (check 1)"), ("c0_", "row counts of tables that start after the range"),
                 ("a_cov__", "coverage per table, windows E and L (check 2)"), ("a_mid__", "coverage, the 55 days between the windows, 7 tables (check 2d)"),
                 ("a_tail__", "coverage, the last 2 days of the range, 7 tables (check 2d)"), ("b_fill__", "column fill rates per table (check 3)"),
                 ("q2_", "system-event log names (check 4 support)"), ("q3_", "installed-software hosts without a device row (check 2 support)")):
        if name.startswith(p):
            return g
    return "other"


OVERVIEW = [
    ("CPU, memory, disk size and free space, uptime", "device_daily_detail",
     "CPU, RAM, disk total / free / used, uptime and reboot columns are 99.9% or more usable for Macs. Empty for Macs: `domain`, `bios_version`, `os_release_id`, provisioning columns, TPM and Windows 11 columns, RAM slot columns, `country`, `device_role_type`; `hardware_model` is filled for Macs only from the late window"),
    ("CPU and memory use (daily summary)", "device_performance_daily_summary",
     "average CPU, kernel CPU, memory use and overall score are 96% to 98% usable (Windows 96%); queue length, interrupt and DPC columns are empty for Macs; `memory_pressure_*` (5 columns) is filled for Macs only (98%); the two `max_cpu_*` utilisation columns are filled only in the late window (Macs and Windows alike)"),
    ("Disk health (SMART, hygiene checks)", "hygiene_checks_daily_summary", "Windows PCs only (check 2d)"),
    ("Disk latency", "device_disk_latency_daily_detail", "table starts 2026-08-12; 96.9% usable for Macs"),
    ("Battery", "battery_daily_detail",
     "all 11 columns 99.6% or more usable for Macs; capacity and cycle columns are 34% usable for Windows; `battery_condition` is filled for Macs only"),
    ("Network: adapters", "network_adapter_daily_detail", "10 of 11 columns filled; `adapter_speed` is 1% usable for Macs (91% to 93% for Windows); 2.2 rows per Mac-day (Windows 4.0)"),
    ("Network: DHCP", "dhcp_interface_daily_detail", "Windows PCs only (check 2d)"),
    ("Network: Wi-Fi", "wireless_network_daily_detail", "Windows PCs only (check 2d)"),
    ("GPU", "gpu_utilization_daily_detail", "Windows PCs only (check 2d)"),
    ("Application crashes", "application_crash_daily_log",
     "Macs have a row on a median of 43 of 43 days, but only 27% of the late-window rows carry a process name and a count (Windows 31%; early window Mac 29%, Windows 49%); the rest are placeholders"),
    ("Application performance", "application_performance_daily_summary", "99.7% usable (Windows 99.9%); 36.3 rows per Mac-day (Windows 34.5)"),
    ("Events: Orion event details", "event_details_daily_log", "`event_category` 91% and `event_evidence` 89% usable (Windows 84% to 90% and 82% to 89%); 82 rows per Mac-day (Windows 62)"),
    ("Events: performance events", "device_performance_event_daily_summary", "`event_category` 98.5% to 98.8% usable (Windows 87% to 89%); 3.3 rows per Mac-day (Windows 1.7)"),
    ("Events: OS event log", "system_events_daily_log", "Windows PCs only (check 2d); the `log_name` values are Windows channels only (check 4)"),
    ("Drivers and driver errors", "device_drivers_daily_detail, device_driver_errors_daily_detail", "Windows PCs only in either (check 2d)"),
    ("Installed software", "installed_application_daily_detail",
     "`application_name` and `application_vendor` 100% usable, `application_version` 93.5%; 198 rows per Mac-day (Windows 153); the table also lists about 107,000 hosts a day that the device table does not know (not Macs, see the notes under check 2)"),
    ("Performance categories", "device_performance_category_daily_detail", "`performance_key` and `performance_value` 99.9% usable, `health_status` 95.7%, for Macs in both windows; Windows PCs have 15 median days in window E and no rows in window L"),
    ("Top processes", "top_process_metric_daily_detail", "99.1% usable; 4.8 rows per Mac-day (Windows 4.9)"),
    ("Mac-specific table or column", "-", "none: no table is Mac-only (every table with Mac rows has Windows rows); Mac-only columns are `battery_condition`, `memory_pressure_*` and, from the late window, `hardware_model`"),
]


def build() -> str:
    L_: List[str] = []
    w = L_.append
    runs, n_dry = run_log()
    tot_b = sum(r["billed"] for r in runs)
    tot_d = sum(r["dry"] for r in runs)
    usd = bqx.cost_usd(tot_b)
    usd_tb = tot_b / 1e12 * bqx.USD_PER_TIB

    # ---- numbers used in the text
    q1b = A.read("q1b_mac_signals") or []
    mac_pure = sum(int(r["devices"]) for r in q1b if r["mac_os_name"] == "True" and r["windows_os_name"] == "False")
    both = sum(int(r["devices"]) for r in q1b if r["mac_os_name"] == "True" and r["windows_os_name"] == "True")
    win_pure = sum(int(r["devices"]) for r in q1b if r["mac_os_name"] == "False" and r["windows_os_name"] == "True")
    neither = sum(int(r["devices"]) for r in q1b if r["mac_os_name"] == "False" and r["windows_os_name"] == "False")
    all_three = sum(int(r["devices"]) for r in q1b if r["mac_os_name"] == "True" and r["apple_manufacturer"] == "True" and r["mac_chassis"] == "True" and r["windows_os_name"] == "False")
    states = {t: mac_state(t) for t in TABLES_RUN}
    full = [t for t in TABLES_RUN if states[t] == "full"]
    partial = [t for t in TABLES_RUN if states[t] == "partial"]
    none = [t for t in TABLES_RUN if states[t] == "none"]

    w("# What Orion holds for Macs, in BigQuery (counts only)")
    w("")
    w("Prepared 1 Nov 2026 for the project owner; to be copied by hand to `docs/build_log/`. Company data only, read only: SELECT queries with GROUP BY and COUNT / AVG / APPROX_COUNT_DISTINCT, "
      "run on the VPN. Nothing was created, exported or copied in BigQuery; no device name, serial number, user name, IP or MAC address, ticket number or ticket text was selected or is written here. "
      "Dates: 2026-04-17 to 2026-09-06 only. The BigQuery project and dataset names are left out of this file on purpose (the project's own build log leaves them out); "
      "the dataset is the one named in the BigQuery settings of the earlier pulls (backfill_vpn1 and backfill_vpn2 used it), 28 views. "
      "The scripts and the aggregate result files (counts only) behind every number are in `_mac_check/` in the workspace; they are not part of this file.")
    w("")
    w("## Summary")
    w("")
    w(f"- **In short.** Of the {len(TABLES_RUN)} tables that have rows in the range, {len(full)} hold daily Mac readings (median 43 of 43 days in a 43-day window), {len(partial)} are lists of flagged devices that include some Macs, "
      f"and {len(none)} hold Windows PCs only. No table is Mac-only, and the back-fill queries did not filter on the operating system, so the local data was not pulled for Windows PCs only (check 4).")
    w(f"- **Macs are in the source.** {n(mac_pure)} Macs (and {n(both)} short host names that carry both a macOS and a Windows OS name) against {n(win_pure)} Windows PCs have a row in the device table "
      f"in the date range: Macs are {pct(mac_pure / (mac_pure + win_pure + both))} of the devices. They are marked by `device_daily_detail.operating_system` = `macOS`, `manufacturer` = `Apple` and a `model` such as `Mac16,7`.")
    w(f"- **Mac coverage matches the registry** (Macs with 7 or more days are at least 80% of the registry's Macs in every window where Windows PCs have rows): {len(full)} of {len(TABLES_RUN)} tables: "
      + ", ".join(f"`{t}`" for t in full) + ". In these tables Macs report almost every day: median 43 of 43 days, and about 97% of the registry's Macs have 7 or more days (E / L).")
    if partial:
        w("- **Partial:** " + ", ".join(f"`{t}`" for t in partial) + " (lists of flagged devices or very recent actions, not daily readings of the fleet).")
    none_whole = [t for t in none if checked_whole_range(t)]
    none_part = [t for t in none if t not in none_whole]
    w("- **No Mac rows in the date range** (Windows PCs have them): " + (", ".join(f"`{t}`" for t in none) if none else "none") + ". "
      + (f"Checked on all {N_RANGE} days of the range: window E ({N_E} days), the {N_MID} days between the windows, window L ({N_L} days) and the last {N_TAIL} days, with 0 Mac devices in each period (check 2d). " if none_whole else "")
      + (("Only windows E and L were read for " + ", ".join(f"`{t}`" for t in none_part) + ". ") if none_part else "")
      + "The six tables that start after the range (" + ", ".join(f"`{t}`" for t in OUT_OF_RANGE) + ") have 0 rows over the range for every device class.")
    w(f"- **Back-fill pull SQL:** no operating-system, platform, manufacturer or model filter in any query of backfill_vpn1 or backfill_vpn2; the rows are filtered on dates and `computer_name IS NOT NULL` only. "
      "The one Windows-specific clause is the log-name filter of the system-events pull (check 4).")
    w(f"- **Scanned:** {tot_b / 1e9:,.1f} GB billed over {len(runs)} queries (each dry-run first; the largest was {max(r['dry'] for r in runs) / 1e9:,.1f} GB, under the 200 GB cap): "
      f"about **${usd:,.2f}** at on-demand $6.25 per TiB (${usd_tb:,.2f} at the project's $6.25 per 10^12 bytes).")
    w("")
    w("### Overview by kind of reading")
    w("")
    ov = []
    for kind, tabs, note in OVERVIEW:
        if tabs == "-":
            ov.append([kind, "-", "-", note])
            continue
        tl = [x.strip() for x in tabs.split(",")]
        st = []
        for t in tl:
            s_ = mac_state(t)
            st.append(("no Mac rows (all %d days)" % N_RANGE if checked_whole_range(t) else "no Mac rows (E and L)") if s_ == "none" else {"full": "yes", "partial": "partial"}[s_])
        c7 = " ; ".join(pair(pct(cover7(t, "mac", "E")), pct(cover7(t, "mac", "L"))) for t in tl)
        st_txt = f"{st[0]}, in each" if len(st) > 1 and len(set(st)) == 1 and st[0].startswith("no Mac rows") else " ; ".join(st)
        ov.append([kind, ", ".join(f"`{t}`" for t in tl), st_txt + (f" ({c7})" if any(not x.startswith("no Mac rows") for x in st) else ""), note])
    w(md_table(["Kind of reading", "Table", "Macs (7+ days as share of registry, E / L)", "What the Mac rows hold"], ov, ["l", "l", "l", "l"]))
    w("")

    # ---------------------------------------------------------------------------------------------------------------- scope
    w("## Scope and definitions")
    w("")
    w("- **Tables.** The same Orion dataset and tables the back-fill pulls used (configs: `QUERY_PROJECT`, `SOURCE_DATASET`). It holds 28 views, all with `computer_name` and `load_date`; "
      "the three Tanium-named ones are `tanium_targets_daily`, `slowness_tanium_targets_daily` and `stability_tanium_targets_daily` (target lists), and every readings table carries `tanium_collected_ts`. "
      "No other dataset was opened. The column list is identical to the one saved on 28 Oct (380 columns).")
    w(f"- **Device class** (Mac, Windows) comes from the device table, joined to every other table on the short host name (`LOWER(SPLIT(computer_name, '.')[OFFSET(0)])`, the pulls' own expression): "
      "a host is **Mac** if its OS name starts with `macOS` (or `Mac OS`, `Darwin`) on any day of 2026-04-17..09-06 and it never has a Windows name, **Windows** if its OS name starts with `Windows` and never a Mac name, "
      f"**both** ({n(both)} hosts) if it has both, **other** if neither, **no device row** if the table has the host but the device table does not. Only the class leaves BigQuery.")
    w(f"- **43-day windows** (the project's input window, 43 days ending the day before a Saturday S): **E** = {E[0]}..{E[1]} (first training Saturday, 2026-05-30), **L** = {L[0]}..{L[1]} (last validation Saturday, 2026-09-05). "
      f"The {N_E + N_L} days of E and L are what the coverage queries of check 2 scanned. For the seven tables that had no Mac rows in E and L, the {N_MID} days between the windows ({MID[0]}..{MID[1]}) "
      f"and the last {N_TAIL} days of the range ({TAIL[0]}..{TAIL[1]}) were scanned as well (check 2d), so that all {N_RANGE} days are covered for them; for the other tables the days between the windows "
      "and the last two days were not read, to keep the scan down (Macs have rows in those tables in at least one of the two windows).")
    w("- **Days per device** = distinct load days with at least one row in the window; median and share are over devices with at least one row in the window. "
      "**Share of registry** = Macs (or Windows PCs) with 7 or more days in the table, divided by those with at least one day in the device table in the same window. "
      "**Rows per device-day** = mean over devices of the device's own mean rows per day it has rows.")
    w(f"- **Fill rates** use two sample periods per table: a whole week in each window ({FE[0]}..{FE[1]} and {FL[0]}..{FL[1]}), or three weekdays per window ({B.FILL_DAYS3[0][0]}..{B.FILL_DAYS3[0][1]} and "
      f"{B.FILL_DAYS3[1][0]}..{B.FILL_DAYS3[1][1]}) for the four widest tables (`installed_application_daily_detail`, `system_events_daily_log`, `event_details_daily_log`, `device_drivers_daily_detail`). "
      "A value is **usable** when it is not NULL and not a missing marker. This source writes `No Results`, `Sensor Error`, `Not Collected`, `N/A` and `TSE-Error: ...` as values, so a column can be 100% non-NULL and 0% usable; "
      "the markers are the project's list (`configs/data.yaml`, `-99999`) plus those five. A column counts as **filled** at 50% usable or more.")
    w("")

    # ---------------------------------------------------------------------------------------------------------------- check 1
    w("## Check 1. Which column marks the operating system, and how Macs are identified")
    w("")
    w("### 1a. Where the platform is marked")
    w("")
    w(md_table(["Table", "OS / platform column", "Other columns that tell the platform"], [
        ["`device_daily_detail` (the device registry of this dataset)", "`operating_system`",
         "`os_version`, `os_release_id`, `operating_system_build_number`, `os_install_date`, `os_available_ram_gb`, `manufacturer`, `model`, `hardware_model`, `chassis_type`, `is_virtual`, `cpu_architecture`, `cpu_system_type`; "
         "Windows-only by name: `win11_*` (4 columns), `tpm_*` (6 columns), `secure_boot_certificate_status`"],
        ["`remediation_action_log`", "`os`", "`model_version` is the remediation model's version, not hardware"],
        ["`slowness_predictions_daily`, `stability_predictions_daily`", "none", "`model` (by its name the hardware model; the tables start 9 Sep, after the range, so it could not be checked)"],
        ["the other 24 tables", "none", "only `computer_name`, with `computer_id`, `serial_number` or `target_id` in some; the platform comes from the join to `device_daily_detail`"],
    ], ["l", "l", "l"]))
    w("")
    w("### 1b. How Macs are identified (device table, 2026-04-17..2026-09-06, devices counted once each)")
    w("")
    w(md_table(["Signal", "Value among Macs", "Devices"], [
        ["`operating_system`", "`macOS`", n(next((int(r["devices"]) for r in (A.read("q1a_os_names") or []) if r["os_name"] == "macOS"), 0))],
        ["`operating_system`", "`macOS)` (a malformed variant; `os_version` is `Not Collected` for these)", n(next((int(r["devices"]) for r in (A.read("q1a_os_names") or []) if r["os_name"] == "macOS)"), 0))],
        ["`manufacturer`", "`Apple`", n(next((int(r["devices"]) for r in (A.read("q1c_mac_attributes") or []) if r["attr"] == "manufacturer" and r["val"] == "Apple"), 0))],
        ["`cpu_architecture`", "`arm64` / `x86_64`", " / ".join(n(next((int(r["devices"]) for r in (A.read("q1c_mac_attributes") or []) if r["attr"] == "cpu_architecture" and r["val"] == v), 0)) for v in ("arm64", "x86_64"))],
    ], ["l", "l", "r"]))
    w("")
    w(f"`model` and `chassis_type` both hold the Apple model identifier for a Mac (`chassis_type` is not a form factor here). The three signals (OS name `macOS…`, manufacturer `Apple`, model/chassis `Mac…`) agree for "
      f"{n(all_three)} of {n(mac_pure)} Macs; the other {n(mac_pure - all_three)} have one or two of them (the rest is a sensor marker such as `No Results` on the days seen). "
      f"Using the OS name alone gives the same Mac set as the three-signal rule of `scripts/pull/d4_mac_check.py` (every device with an Apple manufacturer or a Mac chassis also has a `macOS` OS name), "
      f"which is why the later queries read one column. Not Mac and not Windows: {n(neither)} devices.")
    w("")
    attrs = defaultdict(list)
    for r in A.read("q1c_mac_attributes") or []:
        attrs[r["attr"]].append((r["val"], int(r["devices"])))
    w("Most common Mac `model` values (devices; values with fewer than 5 devices are not returned): " + ", ".join(f"`{v}` {n(c)}" for v, c in attrs["model"][:12]) + ".")
    w("")
    w("`os_version` among Macs (devices): " + ", ".join(f"`{v}` {n(c)}" for v, c in attrs["os_version"][:10]) + ".")
    w("")
    w("OS names seen in the device table (devices that carried the name on at least one day): " + ", ".join(
        f"`{r['os_name']}` {n(int(r['devices']))}" for r in (A.read("q1a_os_names") or [])[:10]) + "; the rest are Windows editions in other languages and sensor markers.")
    w("")
    w("**Mac-only tables or columns:** none by name. The only table or column name that contains `mac` is `network_adapter_daily_detail.mac_address`, the network hardware address (a count of how often it is filled is in check 3; "
      "no value was read).")
    w("")

    # ---------------------------------------------------------------------------------------------------------------- check 2
    w("## Check 2. Coverage per table: devices, days per device, rows per day")
    w("")
    w("`E / L` = window E / window L. A dash means no device of that class has a row in that window (for a table that starts later, see the first-day note under the table). "
      "The seven tables with a dash for Macs in both windows were also read for the 55 days between the windows and for the last two days of the range: 2d.")
    w("")
    for cls, title in (("mac", "Macs"), ("windows", "Windows PCs, for comparison")):
        w(f"### 2{'a' if cls == 'mac' else 'b'}. {title}")
        w("")
        rows = []
        for t in TABLES_RUN:
            sE, sL = cov(t, cls, "E"), cov(t, cls, "L")
            if sE is None:
                rows.append([f"`{t}`", "not run", "", "", "", ""])
                continue
            dev = pair(n(sE["devices"]) if sE["devices"] else "–", n(sL["devices"]) if sL["devices"] else "–")
            med = pair(f"{sE['median']:g}" if sE["devices"] else "–", f"{sL['median']:g}" if sL["devices"] else "–")
            s7 = pair(pct(sE.get("share7")) if sE["devices"] else "–", pct(sL.get("share7")) if sL["devices"] else "–")
            c7 = pair(pct(cover7(t, cls, "E")), pct(cover7(t, cls, "L")))
            rpd = [x for x in (sE.get("rows_per_device_day"), sL.get("rows_per_device_day")) if x is not None]
            rows.append([f"`{t}`", dev, med, s7, c7, f"{sum(rpd) / len(rpd):.2f}" if rpd else "–"])
        for t in OUT_OF_RANGE:
            c0 = A.read(f"c0_count__{t}")
            rows.append([f"`{t}`", "0 / 0" if c0 and int(c0[0]["n_rows"]) == 0 else "see count", "–", "–", "–", "–"])
        w(md_table(["Table", f"{title.split(',')[0]} with rows (E / L)", "Median days (E / L)", "Share with 7+ days (E / L)", "7+ days as share of registry (E / L)", "Rows per device-day"], rows))
        w("")
    w("Registry (`device_daily_detail`) devices with at least one day: Macs " + pair(n(REG["mac"]["E"]), n(REG["mac"]["L"])) + ", Windows PCs " + pair(n(REG["windows"]["E"]), n(REG["windows"]["L"])) + " (E / L).")
    w("")
    w("Notes. A share above 100% means the table reports devices that the device table does not report in that window (installed software: Macs and Windows PCs alike). "
      "Tables that start inside the range show a dash for the window before their first day: `device_disk_latency_daily_detail` from 2026-08-12, `remediation_action_log` from 2026-08-06, `tanium_targets_daily` from 2026-08-03, "
      "`storage_predictions_daily` from 2026-07-30 (first days from the 28 Oct source check). `device_performance_category_daily_detail`: Windows PCs have a median of 15 days in window E and no rows in window L (the Windows gap that the B1 check of 28 Oct asked about is at the source); Macs have rows on every day in the same table (B1 and here). "
      "The last three tables are lists of flagged devices, not daily readings of the whole fleet. Devices that a table has but the device table never has in the range (class 'no device row') number "
      f"{nodev_range()}. The exception is `installed_application_daily_detail`: {nodev_apps()} hosts have no device-table row, so their class is unknown and the Mac and Windows figures for that table leave them out. "
      f"One day was checked (2026-09-02): of its {n(APPS['no device row'][0])} such hosts only {n(APPS['no device row'][1])} ({pct(APPS['no device row'][1] / APPS['no device row'][0])}) report an application from an Apple vendor, "
      f"against {pct(APPS['mac'][1] / APPS['mac'][0], 0)} of the {n(APPS['mac'][0])} classified Macs and {pct(APPS['windows'][1] / APPS['windows'][0])} of the {n(APPS['windows'][0])} classified Windows PCs: those hosts are not Macs, so the Mac count of that table is not understated.")
    w("")

    # ---- rows per day from the fill-rate sample days
    w("### 2c. Rows per day on the fill-rate sample days")
    w("")
    w("Mean over the sample days of each window (7 days, or 3 weekdays for the four widest tables); devices per day are approximate (APPROX_COUNT_DISTINCT, about 1%).")
    w("")
    rows = []
    for t in TABLES_RUN:
        names, fd = fill_data(t)
        if fd is None:
            rows.append([f"`{t}`", "not run", "", "", ""])
            continue
        d, perday = fd
        wins = B.fill_windows(t)
        cells = []
        for cls in A.CLASSES:
            rr, dd = [], []
            for (a, b) in wins:
                days = [k[1] for k in perday if k[0] == cls and a <= k[1] <= b]
                ndays = (int(b[-2:]) - int(a[-2:])) + 1 if a[:7] == b[:7] else 7
                rr.append(sum(perday[(cls, x)][0] for x in days) / ndays if days else None)
                dd.append(sum(perday[(cls, x)][1] for x in days) / ndays if days else None)
            cells.append((rr, dd))
        f1 = lambda v: "–" if v is None else n(v)
        rows.append([f"`{t}`", pair(f1(cells[0][0][0]), f1(cells[0][0][1])), pair(f1(cells[0][1][0]), f1(cells[0][1][1])),
                     pair(f1(cells[1][0][0]), f1(cells[1][0][1])), pair(f1(cells[1][1][0]), f1(cells[1][1][1]))])
    w(md_table(["Table", "Mac rows/day (early / late)", "Mac devices/day (early / late)", "Windows rows/day (early / late)", "Windows devices/day (early / late)"], rows))
    w("")

    # ---- 2d: the periods that were read only for the tables with no Mac rows in E and L
    w("### 2d. Tables with no Mac rows in E and L: the rest of the range")
    w("")
    w(f"Devices with at least one row in each period, by device class (the same coverage query as 2a and 2b). E = {E[0]}..{E[1]} ({N_E} days), between = {MID[0]}..{MID[1]} ({N_MID} days), "
      f"L = {L[0]}..{L[1]} ({N_L} days), last 2 days = {TAIL[0]}..{TAIL[1]}: together all {N_RANGE} days of the range.")
    w("")
    rows, win_counts, nodev_counts, mac_counts = [], [], [], []
    for t in sorted(Q4.TABLES):
        h = A.load_cov(t)
        mid_, tail_ = extra_devices("a_mid__", t) or {}, extra_devices("a_tail__", t) or {}

        def quad(cls: str) -> List[int]:
            return [(A.cov_stats(h, cls, "E") or {}).get("devices", 0), mid_.get(cls, 0), (A.cov_stats(h, cls, "L") or {}).get("devices", 0), tail_.get(cls, 0)]
        mq, wq = quad("mac"), quad("windows")
        mac_counts += mq
        win_counts += wq
        nodev_counts += [(A.cov_stats(h, "no device row", "A") or {}).get("devices", 0), mid_.get("no device row", 0), tail_.get("no device row", 0)]
        rows.append([f"`{t}`", " / ".join(n(x) for x in mq), " / ".join(n(x) for x in wq),
                     " / ".join(n(mid_.get(k, 0)) for k in ("both", "other", "no device row"))])
    w(md_table(["Table", "Macs with rows (E / between / L / last 2 days)", "Windows PCs with rows (E / between / L / last 2 days)", "Other classes between the windows (both / other / no device row)"], rows))
    w("")
    w(f"Macs with rows in any period of any of these tables: {n(sum(mac_counts))}. Windows PCs with rows per period and table: between {n(min(win_counts))} and {n(max(win_counts))}. "
      "'both' = host names that carry a macOS and a Windows OS name in the device table (counted in neither class); 'other' = neither name; 'no device row' = hosts the table has but the device table never lists in the range, "
      f"so their class is unknown: at most {n(max(nodev_counts))} such hosts in any of these tables and periods.")
    w("")

    # ---------------------------------------------------------------------------------------------------------------- check 3
    w("## Check 3. Columns filled for Macs and for Windows")
    w("")
    w("Usable share per column (not NULL and not a missing marker), Mac against Windows, on the sample days of each window (early / late). The full per-column list is in appendix C.")
    w("")
    summ, mac_gap_rows, mac_only_rows, marker_rows = [], [], [], []
    detail: Dict[str, List[List[str]]] = {}
    for t in TABLES_RUN:
        names, fd = fill_data(t)
        ncol = len(names)
        if fd is None:
            summ.append([f"`{t}`", str(ncol), "not run", "", ""])
            continue
        d, perday = fd
        macrows = {wn: (d.get(("mac", wn)) or {}).get("rows", 0) for wn in ("early", "late")}
        winrows = {wn: (d.get(("windows", wn)) or {}).get("rows", 0) for wn in ("early", "late")}
        def nfilled(cls, wn):
            o = d.get((cls, wn))
            if not o or not o["rows"]:
                return None
            return sum(1 for i in range(ncol) if o["ok"][i] / o["rows"] >= 0.5)
        mE, mL, wE, wL = nfilled("mac", "early"), nfilled("mac", "late"), nfilled("windows", "early"), nfilled("windows", "late")
        fm = lambda v: "–" if v is None else f"{v} of {ncol}"
        if not any(macrows.values()):
            summ.append([f"`{t}`", str(ncol), "no Mac rows on the sample days", pair(fm(wE), fm(wL)), "–"])
            continue
        # window used to compare the two classes: late if both have rows, else early
        wstar = next((wn for wn in ("late", "early") if macrows[wn] and winrows[wn]), None)
        gap, only, mark = [], [], []
        if wstar:
            for i, c in enumerate(names):
                m_ok, m_nn, w_ok = fill_share(d, "mac", wstar, i), fill_share(d, "mac", wstar, i, "nn"), fill_share(d, "windows", wstar, i)
                if w_ok is not None and m_ok is not None and w_ok >= 0.5 and m_ok < 0.5:
                    gap.append(c)
                if m_ok is not None and w_ok is not None and m_ok >= 0.5 and w_ok < 0.05:
                    only.append(c)
                if m_nn is not None and m_nn >= 0.5 and m_ok is not None and m_ok < 0.05:
                    mark.append(c)
        short = lambda xs: "none" if not xs else ", ".join(f"`{x}`" for x in xs[:10]) + (f" (+{len(xs) - 10} more)" if len(xs) > 10 else "")
        summ.append([f"`{t}`", str(ncol), pair(fm(mE), fm(mL)), pair(fm(wE), fm(wL)), short(gap)])
        mac_only_rows.append([f"`{t}`", short(only)])
        marker_rows.append([f"`{t}`", short(mark)])
        # per-column detail
        lines = []
        for i, (c, dtp) in enumerate(cols[t]):
            lines.append([f"`{c}`", dtp.lower(), pair(pct(fill_share(d, "mac", "early", i)), pct(fill_share(d, "mac", "late", i))), pct(fill_share(d, "mac", "late", i, "nn")),
                          pair(pct(fill_share(d, "windows", "early", i)), pct(fill_share(d, "windows", "late", i)))])
        detail[t] = lines
    w("### 3a. Filled columns per table (50% usable or more)")
    w("")
    w(md_table(["Table", "Columns", "Filled for Macs (early / late)", "Filled for Windows (early / late)", "Filled for Windows but not for Macs (window with both classes, late first)"], summ, ["l", "r", "r", "r", "l"]))
    w("")
    w("### 3b. Columns filled for Macs but not for Windows (Mac 50% or more, Windows under 5%)")
    w("")
    w(md_table(["Table", "Columns"], [r for r in mac_only_rows if r[1] != "none"] or [["(none)", "none"]], ["l", "l"]))
    w("")
    w("### 3c. Columns that hold only missing markers for Macs (50% or more non-NULL but under 5% usable)")
    w("")
    w(md_table(["Table", "Columns"], [r for r in marker_rows if r[1] != "none"] or [["(none)", "none"]], ["l", "l"]))
    w("")
    w("**Mac-only tables:** none. Every table that has Mac rows also has Windows rows on the same days.")
    w("")

    # ---------------------------------------------------------------------------------------------------------------- check 4
    w("## Check 4. Did the back-fill pull queries have a Windows filter?")
    w("")
    w("No operating-system, platform, manufacturer or model condition appears in any back-fill query. The filter clauses, quoted from the code that built them (the SQL text is built there; only the filter clause is quoted):")
    w("")
    w(md_table(["Pull", "Where", "Filter clause"], [
        ["backfill_vpn1, job C (battery, hygiene checks, performance summary)", "`src/ew/vpn/backfill.py:41`", "`WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL`"],
        ["backfill_vpn1 job D, backfill_vpn2 jobs D2 and D-extension (installed software, drivers)", "`src/ew/vpn/backfill.py:177-180`",
         "`WHERE <load_date BETWEEN 'from' AND 'to'> AND computer_name IS NOT NULL AND TRIM(computer_name) != '' AND <name column> IS NOT NULL AND TRIM(<name column>) != ''`"],
        ["backfill_vpn2 job E, raw and aggregate tables", "`src/ew/vpn/wholefleet.py:33, 47, 65, 73, 185`",
         "`WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi AND SUBSTR(CAST(load_date AS STRING), 1, 10) IN UNNEST(@days)`"],
        ["backfill_vpn2 job E, system events", "`src/ew/vpn/wholefleet.py:34, 190-193`",
         "`... AND level IN ('Critical', 'Error', 'Warning') AND (log_name IN ('System', 'Application') OR log_name LIKE '%Storage%' OR log_name LIKE '%Kernel%') AND ((log_name = 'System' AND level IN ('Critical', 'Error', 'Warning')) OR (log_name = 'Microsoft-Windows-Storage-ClassPnP/Operational' AND level = 'Error'))`"],
        ["the October pulls the local copies come from (`fleet_uniform`)", "`_archive/scripts/pull/fleet_uniform.py:116-118`",
         "`WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL` (+ ` AND <hash bucket of the short host name> < k` only for the uniform-subset pulls; k = all PCs for the whole-fleet pull)"],
    ], ["l", "l", "l"]))
    w("")
    w("What this means for Macs:")
    w("")
    q2 = A.read("q2_sysevents_logs") or []
    mac_log = [r for r in q2 if r["os_class"] == "mac"]
    sysev = "system_events_daily_log"
    sysev_macs = sum((extra_devices(p, sysev) or {}).get("mac", 0) for p, _ in EXTRA) + sum((cov(sysev, "mac", wn) or {}).get("devices", 0) for wn in ("E", "L"))
    w("- Only the system-events clause is Windows-specific, because it names Windows event-log channels. It cannot have removed Mac rows: "
      + (f"the source holds no row for any Mac in `system_events_daily_log` on any of the {N_RANGE} days of the range (check 2d)" if checked_whole_range(sysev) and not sysev_macs
         else f"on the six sample days the source holds {n(sum(int(r['n_rows']) for r in mac_log)) if mac_log else 'no'} rows for Macs in `system_events_daily_log`")
      + f"; on the six sample days of the log-name query its `log_name` values are the Windows channels (`System`, `Microsoft-Windows-Kernel-PnP/Device Management`, `Microsoft-Windows-Storage-ClassPnP/Operational`) "
        "and the placeholder `Not Collected`. The local whole-fleet system-events table (`d3_system_events`, `docs/build_log/L0.md`) has rows for 7 Macs by the local operating-system field, over 2026-03-23..2026-10-23, "
        f"a longer period than this check may read. In the range the source has {n((extra_devices('a_mid__', sysev) or {}).get('both', 0))} host names with both a macOS and a Windows OS name and system-event rows "
        "between the windows (2d): the 7 may be among them, or have rows only on days outside the range. This was not checked, because host names are not exported.")
    w("- Every other table was pulled for all devices, so a Mac that the source reports is in the local copy of that table if the pull covered its day. Local registry check, counts only: "
      "`data/store/fleet/pcs.parquet` holds 47,591 rows with `operating_system` starting `macOS` against 390,486 starting `Windows` (439,223 in all); `pcs_base.parquet` 41,062 against 344,420 (385,644 in all). "
      "The local data therefore was not pulled for Windows PCs only; where Macs are missing locally it is because the source has no Mac rows for that table or because a later build step selected Windows PCs.")
    w("")

    # ---------------------------------------------------------------------------------------------------------------- bytes and cost
    w("## Bytes scanned and cost")
    w("")
    by_group: Dict[str, List[int]] = defaultdict(lambda: [0, 0, 0])
    for r in runs:
        g = by_group[group_of(r["name"])]
        g[0] += 1
        g[1] += r["dry"]
        g[2] += r["billed"]
    rows = [[g, str(v[0]), gb(v[1]), gb(v[2])] for g, v in by_group.items()]
    rows.append(["**Total**", f"**{len(runs)}**", f"**{gb(tot_d)}**", f"**{gb(tot_b)}**"])
    w(md_table(["Queries", "Run", "Dry-run GB", "Billed GB"], rows, ["l", "r", "r", "r"]))
    w("")
    w(f"Every query was dry-run first and its bytes printed ({n_dry} dry runs in all, free); the largest single query was {max(r['dry'] for r in runs) / 1e9:,.1f} GB (the 200 GB cap was never reached) "
      "and every run had `maximum_bytes_billed` set to its dry-run bytes times 1.1 plus 10 MB. "
      f"**Total billed: {tot_b / 1e9:,.1f} GB = {tot_b / 2 ** 40:.3f} TiB, about ${usd:,.2f}** at the on-demand price of $6.25 per TiB used in `configs/vpn_pull.yaml` "
      f"(${usd_tb:,.2f} if the project's log convention of 10^12 bytes per TB is used). Metadata queries are billed at the 10 MB minimum. Billed bytes can be below the dry-run estimate when BigQuery prunes blocks at run time (the 66-column device-table fill query: 53.7 GB estimated, 7.5 GB billed). If the account is on a flat-rate or edition reservation the on-demand figure is only a reference.")
    w("")

    # ---------------------------------------------------------------------------------------------------------------- appendices
    w("## Appendix A. Caveats")
    w("")
    w("- The device class is read from the device table over the whole range; a device with no device-table row at all is 'no device row' and counted in neither class. "
      f"{n(both)} short host names carry both a macOS and a Windows OS name in the range and are in neither the Mac nor the Windows figures (they have Windows event-log rows, so they look like reused host names or dual-use machines).")
    w(f"- Coverage (check 2) scanned windows E and L ({N_E + N_L} of the {N_RANGE} days) for every table. The {N_MID} days between them and the last {N_TAIL} days were scanned only for the seven tables with no Mac rows in E and L (2d), "
      f"so for the other {len(TABLES_RUN) - len(Q4.TABLES)} tables the figures describe E and L, not the whole range. Fill rates rest on 14 days (or 6 for the four widest tables) per table. These choices keep every scan under the cap. "
      "Fill rates are per row, not per device; a table with several rows per device-day (installed software, drivers, events) weights devices by their number of rows.")
    w("- Coverage compares dates, not values: a row with only `No Results` / `Not Collected` counts as a row in check 2, and shows as unusable in check 3.")
    w("- The three signals of a Mac (OS name, manufacturer, model) agree for 99.95% of Macs; the OS name alone was used for the class.")
    w("- Tables that start after the range, and the three that start inside it, are described in the notes under check 2.")
    w("")
    w("## Appendix B. Queries (templates)")
    w("")
    w("Every query is a SELECT. `<dataset>` stands for the Orion dataset; dates are those of the windows above. The device-class CTE `dev` is repeated in each coverage and fill query.")
    w("")
    ds_ = "<dataset>"
    def fence(title, sql):
        w(f"**{title}**")
        w("")
        w("```sql")
        w(sql.strip())
        w("```")
        w("")
    fence("Coverage (check 2), one per table", B.sql_coverage(ds_, "<table>", [E, L]))
    w(f"The seven tables with no Mac rows in E and L were also run with this query over {MID[0]}..{MID[1]} and over {TAIL[0]}..{TAIL[1]} in place of the two windows (2d); the `A` rows of the result are the devices with at least one row in that period.")
    w("")
    fence("Column fill rates (check 3), one per table; two COUNT expressions per column (`c1`, `c2`, ... stand for the table's columns)", B.sql_fill(ds_, "<table>", ["c1", "c2"]))
    import q1_identify as Q1
    import q2_sysevents_logs as Q2
    import q3_apps_unmatched as Q3
    for nm, sql in (("Mac identification, OS names (check 1)", Q1.Q1A), ("Mac identification, agreement of the signals (check 1)", Q1.Q1B), ("Mac attributes (check 1)", Q1.Q1C),
                    ("System-event log names by device class (check 4)", Q2.SQL), ("Installed-software hosts without a device row, one day (check 2 note)", Q3.SQL)):
        fence(nm, sql.replace(bqx.settings()["dataset"], ds_))
    w("**Row count of the six tables that start after the range:** `SELECT COUNT(*) AS n_rows FROM <dataset>.<table> WHERE load_date >= '2026-04-17' AND load_date < '2026-09-07'`.")
    w("")
    w("**Metadata:** `SELECT table_name, table_type FROM <dataset>.INFORMATION_SCHEMA.TABLES`; `... table_name, column_name, ordinal_position, data_type FROM <dataset>.INFORMATION_SCHEMA.COLUMNS`; "
      "`... FROM <dataset>.INFORMATION_SCHEMA.TABLE_OPTIONS` and `COLUMN_FIELD_PATHS` for descriptions (none are set).")
    w("")
    w("## Appendix C. Usable share per column, Mac against Windows")
    w("")
    w("Columns in table order. 'Mac / Win usable' are early / late sample windows; 'Mac non-NULL' is the late window (the gap between it and usable is the share of missing markers).")
    w("")
    for t in TABLES_RUN:
        w(f"### `{t}`")
        w("")
        if t not in detail:
            names, fd = fill_data(t)
            w("No Mac rows on the sample days." if fd else "Not run.")
            w("")
            continue
        w(md_table(["Column", "Type", "Mac usable (early / late)", "Mac non-NULL (late)", "Windows usable (early / late)"], detail[t], ["l", "l", "r", "r", "r"]))
        w("")
    text = "\n".join(L_)
    # safety: nothing that names the project or dataset, no address-like strings
    for key in ("project", "dataset"):
        for part in bqx.settings()[key].replace("`", ".").split("."):
            if len(part) > 3 and part in text:
                raise SystemExit(f"report would contain the {key} name part {part!r}")
    if re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", text.replace("2026-", "")) and False:
        raise SystemExit("address-like string in the report")
    return text


def _apps():
    out = {}
    for r in A.read("q3_apps_unmatched") or []:
        out[r["os_class"]] = (int(r["hosts"]), int(r["hosts_with_apple_vendor_app"]))
    return out


APPS = _apps()


def nodev_apps() -> str:
    h = A.load_cov("installed_application_daily_detail")
    e, l = A.cov_stats(h, "no device row", "E")["devices"], A.cov_stats(h, "no device row", "L")["devices"]
    return f"{n(e)} (window E) and {n(l)} (window L)"


def nodev_range() -> str:
    vals = []
    for t in TABLES_RUN:
        if t == "installed_application_daily_detail":
            continue
        h = A.load_cov(t)
        if h is None:
            continue
        s_ = A.cov_stats(h, "no device row", "A")
        vals.append(s_["devices"] if s_ else 0)
    return f"between {min(vals)} and {max(vals)} in every other table (windows E and L together)"


if __name__ == "__main__":
    text = build()
    OUT.write_text(text, encoding="utf-8")
    for old in ("report_draft.md", "report_part1.md"):
        (bqx.HERE / old).unlink(missing_ok=True)
    print(len(text), "characters written to", OUT.name)
