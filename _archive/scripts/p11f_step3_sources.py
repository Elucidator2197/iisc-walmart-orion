#!/usr/bin/env python3
"""Prompt 11f step 3: what the sources hold that the project never took.

Orion: every table and column of docs/source_catalog.csv (Prompt D: 28 views, 380 columns of
wmt-ebs-ade-prod.data_oasis_orion_raw_vw; fill rates from a 10,000-row sample of the latest day) against what the pulls
selected: scripts/pull_option_a.py TABLES (store pulls; the fleet pull fleet_uniform uses the same column lists for
its 4 core + 9 extra tables), scripts/pull/fleet_agg.py (daily counts of drivers, installed apps, system events),
scripts/pull/pull_fleet_names.py (driver / app names), scripts/pull/fleet_users.py (top logged-in user per week),
Prompt D (core readings only). Status per column: pulled for the fleet / pulled for store PCs only / pulled as counts
or names only / not pulled. For every column not pulled: what it holds, its likely use here, take or not and why.
macOS logs: the tables with log rows are checked for Mac PCs (W35 raw files).
ServiceNow: every field of the stored incidents (the API's default field set) with its fill rate (W30) and its use.
Writes runs/2026-10-24_11f/step3_source_gaps.csv, step3_servicenow_fields.csv, step3_sources.json.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11f_common as P  # noqa: E402

RUN = P.RUN
FLEET_TABLES = ["device_daily_detail", "device_performance_daily_summary", "device_performance_event_daily_summary",
                "application_crash_daily_log", "wireless_network_daily_detail", "battery_daily_detail",
                "device_driver_errors_daily_detail", "dhcp_interface_daily_detail", "top_process_metric_daily_detail",
                "hygiene_checks_daily_summary", "network_adapter_daily_detail", "application_performance_daily_summary",
                "event_details_daily_log"]
AGG = {"device_drivers_daily_detail": {"driver_name": "names (top 100 per fleet) + daily counts", "driver_version": "daily change counts"},
       "installed_application_daily_detail": {"application_name": "names (top 100) + daily counts",
                                              "application_version": "daily change counts", "application_vendor": "store PCs only"},
       "system_events_daily_log": {"log_name": "daily counts per log / level / event id", "level": "daily counts",
                                   "event_id": "daily counts", "source": "store PCs only", "time_created": "store PCs only"},
       "device_daily_detail": {"last_logged_in_user": "top user per PC-week (fleet_users)"}}

COMMON = {
    "computer_id": ("Tanium's stable machine id", "would fix name changes and the 10 ambiguous names; tickets do not carry it",
                    "take with the device_daily_detail extras (cheap there); not per table", "take (once)"),
    "dataproc_processed_ts": ("when the row was processed", "data freshness checks only", "no model use", "no"),
    "tanium_collected_ts": ("when Tanium collected the row", "could flag stale days; load_date already dates rows",
                            "little use", "no"),
}
NOTES = {
    ("device_daily_detail", "os_install_date"): ("date the OS was installed (a reimage resets it)",
        "days since (re)install: a recent reimage marks a PC that was just repaired; PC age proxy", "clear use", "take"),
    ("device_daily_detail", "device_last_reboot_ts"): ("last reboot time", "reboot pattern beside uptime (crash reboots)",
        "small gain expected over uptime", "take (same query)"),
    ("device_daily_detail", "device_last_online_ts"): ("last time online", "connectivity gaps; coverage", "low", "take (same query)"),
    ("device_daily_detail", "ad_primary_user"): ("Active Directory primary user", "a second route for the caller link "
        "(the id.suffix callers did not match last_logged_in_user)", "clear use for linking", "take"),
    ("device_daily_detail", "custom_tags"): ("Tanium custom tags", "site / function groups; known-target tags", "unknown content: "
        "read the free preview first", "take (same query)"),
    ("device_daily_detail", "cpu_architecture"): ("x64 / arm64", "segment", "4 values; cheap", "take (same query)"),
    ("device_daily_detail", "network_gateway"): ("default gateway", "store / site of the PC: site-level ticket rates, a link "
        "from tickets' department to PCs", "identifier-like (location)", "take (same query; privacy scan in Prompt 14)"),
    ("device_daily_detail", "network_dns_server"): ("DNS server", "site proxy", "duplicate of gateway", "no"),
    ("device_daily_detail", "device_ipv4_address"): ("IP address", "identity", "identifier, no model use", "no"),
}
ZERO = ("empty on the sampled day (fill 0.00)", "hardware facts (TPM, cores, RAM slots, BIOS date, Windows 11 readiness) "
        "if they are filled on other days", "fill unknown before a free preview of several days", "check with the free preview, "
        "take only if filled")
TABLE_NOTES = {
    "device_disk_latency_daily_detail": ("disk latency (ms) per disk and day, from 12 Aug 2026", "disk / slowness failures; "
        "not covered by any pulled reading", "clear use; from 12 Aug only (W33-: windows of W35-W39 partly covered)", "take"),
    "gpu_utilization_daily_detail": ("GPU utilisation per GPU and day, from 16 Apr, 51% filled", "slowness / display faults",
        "moderate use", "take (aggregated per PC-day)"),
    "intune_mdm_certificate_status_daily_detail": ("Intune certificate status, from 14 Oct; content columns empty in the sample",
        "none for device health", "empty and after the cut-off", "no"),
    "remediation_action_log": ("Orion's automatic remediation actions (disk cleanup): before / after disk sizes, status",
        "a cleanup changes the disk readings (a label and input confounder) and marks PCs Orion already acts on",
        "clear use (small table)", "take"),
    "slowness_predictions_daily": ("Orion's own slowness risk score per PC and day, from 9 Sep", "baseline to beat; possible input",
        "clear use (small)", "take"),
    "stability_predictions_daily": ("Orion's own stability risk score, from 9 Sep", "baseline; possible input", "clear use (small)", "take"),
    "storage_predictions_daily": ("Orion's own storage risk flags (disk low, SMART, latency, slow boot), from 30 Jul",
        "baseline for disk failures; possible inputs", "clear use (small)", "take"),
    "slowness_tanium_targets_daily": ("PCs Orion targets for slowness actions, from 13 Sep", "known-target flag", "small", "take"),
    "stability_tanium_targets_daily": ("PCs targeted for stability actions, from 13 Sep", "known-target flag", "small", "take"),
    "tanium_targets_daily": ("PCs targeted by Tanium actions, from 3 Aug", "known-target flag", "small", "take"),
    "user_profile_daily_detail": ("user profile cache size and staleness, from 14 Oct", "disk usage by profiles",
        "starts after the 27 Sep cut-off: no training use yet", "not now (revisit when it has history)"),
}
OTHER_NOTES = {
    ("device_drivers_daily_detail", "driver_class"): ("device class of the driver (DiskDrive, Display, Net ...)",
        "group driver changes by device class (storage driver updates before disk tickets)", "the drivers table is 5.2B rows: "
        "the names pull scanned 420 GB", "take only after asking (> 200 GB)"),
    ("device_drivers_daily_detail", "driver_provider"): ("driver vendor", "segment of driver changes", "as driver_class", "with driver_class"),
    ("device_drivers_daily_detail", "hardware_id"): ("PnP hardware id", "device inventory (disk model)", "as driver_class", "with driver_class"),
    ("device_drivers_daily_detail", "driver_id"): ("driver id", "key", "names are enough", "no"),
    ("device_performance_daily_summary", None): ZERO,
    ("system_events_daily_log", "message"): ("event text", "Drain3 templates", "0% filled in the sample", "no"),
    ("dhcp_interface_daily_detail", "ip_address"): ("IP address", "identity", "identifier", "no"),
    ("dhcp_interface_daily_detail", "dhcp_server"): ("DHCP server", "site proxy", "gateway covers it", "no"),
    ("network_adapter_daily_detail", "adapter_manufacturer"): ("NIC vendor", "segment for network faults", "low", "no"),
    ("network_adapter_daily_detail", "mac_address"): ("MAC address", "identity", "identifier", "no"),
    ("wireless_network_daily_detail", "ip_address"): ("IP address", "identity", "3% filled", "no"),
    ("installed_application_daily_detail", "computer_name"): ("key", "-", "pulled as host", "-"),
    ("device_drivers_daily_detail", "computer_name"): ("key", "-", "pulled as host", "-"),
    ("installed_application_daily_detail", "load_date"): ("key", "-", "pulled as first / last day", "-"),
    ("device_drivers_daily_detail", "load_date"): ("key", "-", "pulled as first / last day", "-"),
}


def pulled_cols():
    src = (ROOT / "scripts/pull_option_a.py").read_text()
    blk = src[src.index("TABLES = {"):src.index("def sql_for")]
    tabs = {}
    for m in re.finditer(r'"(\w+)": \(((?:"[^"]*"\s*)+)', blk):
        cols = "".join(re.findall(r'"([^"]*)"', m.group(2)))
        tabs[m.group(1)] = [c.strip() for c in cols.split(",") if c.strip()]
    return tabs


def main():
    tm = P.Timer("11f step 3 sources")
    cat = pd.read_csv(ROOT / "docs/source_catalog.csv")
    tabs = pulled_cols()
    out = []
    for r in cat.itertuples():
        t, c = r.table_name, r.column_name
        if t in AGG and c in AGG[t]:
            status = "pulled as counts / names: " + AGG[t][c]
        elif t in tabs and c in tabs[t]:
            status = "pulled for the fleet" if t in FLEET_TABLES else "pulled for store PCs only (October pulls)"
            if t in ("application_performance_daily_summary", "event_details_daily_log"):
                status += " (15% hash sample of the fleet)"
        elif t in tabs and t not in FLEET_TABLES and c in ("computer_name", "load_date"):
            status = "pulled for store PCs only (October pulls)"
        else:
            status = "not pulled"
        holds = use = why = take = ""
        if status == "not pulled":
            if c in COMMON:
                holds, use, why, take = COMMON[c]
            elif (t, c) in NOTES:
                holds, use, why, take = NOTES[(t, c)]
            elif (t, c) in OTHER_NOTES:
                holds, use, why, take = OTHER_NOTES[(t, c)]
            elif t in TABLE_NOTES:
                holds, use, why, take = TABLE_NOTES[t]
                holds = f"{holds} [column {c}]"
            elif r.fill_rate == 0 and (t, None) in OTHER_NOTES:
                holds, use, why, take = OTHER_NOTES[(t, None)]
            elif r.fill_rate == 0:
                holds, use, why, take = ZERO
            else:
                holds, use, why, take = ("see table note", "-", "-", "no")
        out.append({"table": t, "column": c, "type": r.data_type, "fill_rate_sample": r.fill_rate,
                    "table_rows": r.table_row_count, "first_day": r.table_min_load_date, "status": status,
                    "what_it_holds": holds, "likely_use": use, "reason": why, "take": take})
    g = pd.DataFrame(out)
    g.to_csv(RUN / "step3_source_gaps.csv", index=False)
    summ = g.groupby(["table", "status"]).size().unstack(fill_value=0)
    tables_not = sorted(set(cat["table_name"]) - set(tabs) - set(FLEET_TABLES))
    # macOS logs: Mac rows in the W35 raw files of the log / event tables (counted by hand in this step; see step3 log)
    mac = {"system_events_daily_log (fleet_agg, W35)": "0 of 39,996 Macs (Windows event log: no macOS rows)",
           "device_driver_errors_daily_detail (W35)": "0 Macs", "hygiene_checks_daily_summary (W35)": "0 Macs (Windows disk checks)",
           "event_details_daily_log (15% sample, W35)": "5,653 Macs, 3.1M rows (performance-event evidence: network latency, "
           "Wi-Fi, app crash, CPU)", "device_performance_event_daily_summary (W35)": "37,327 Macs",
           "application_crash_daily_log (W35)": "37,327 Macs", "top_process_metric_daily_detail (W35)": "37,329 Macs",
           "battery_daily_detail (W35)": "37,325 Macs",
           "catalog": "no table in data_oasis_orion_raw_vw holds macOS logs (unified log, crash reports, kernel panics); "
                      "other datasets of the project were not listed (needs INFORMATION_SCHEMA on the VPN: NEXT_DOWNLOADS)"}
    # ServiceNow fields
    sn = pd.read_parquet(ROOT / "data/tickets/2026-W30.parquet")
    used = {"number": "key", "opened_at": "label date, reference day", "resolved_at": "ticket side", "closed_at": "ticket side",
            "state": "known problem (open ticket)", "priority": "ticket side", "category": "labels", "subcategory": "labels",
            "short_description": "labels, text model", "description": "labels, text model", "close_notes": "labels (fix)",
            "close_code": "labels (fix)", "work_notes": "labels (hardware work)", "assignment_group": "ticket side",
            "u_ci_class_name": "triage (hardware categories)", "u_serial_number": "link (serial)", "cmdb_ci": "link (name)",
            "caller_id": "caller link (tested, dropped)", "comments": "label-only field", "parent_incident": "ticket side (duplicates)",
            "problem_id": "ticket side (vector store links)", "sys_id": "key"}
    idea = {"u_department_id": "store / department of the ticket: store-level base rates; with the PC's site (gateway) a "
            "route to link tickets that name no PC", "u_department_city": "as u_department_id",
            "u_resolution_type": "structured fix type (93% filled): a check on the keyword resolution label",
            "u_knowledge_id": "knowledge article used (72%): fix type", "u_issue_start": "when the user says the issue began "
            "(24%): a truer warning-time measure than opened_at", "reopened_time": "reopened (2%): label quality",
            "correlation_id": "correlation with monitoring events (40%): tickets raised by tools, not users",
            "opened_by": "who opened it (automated vs user)", "sys_created_by": "automated creation", "contact_type":
            "channel (phone / self-service / monitoring)", "u_record_producer": "form used", "u_opened_from": "where opened",
            "impact": "severity", "urgency": "severity", "affected_application": "application named (33%)",
            "u_service_restored_time": "restore time (23%)", "assigned_to": "technician (identifier)"}
    rows = []
    for c in [c for c in sn.columns if c not in ("source_week", "opened_at_ts", "linked_host", "ci_host", "link_match", "linked",
                                                  "issue_type", "resolution", "is_device_health", "pc_key_v4", "pc_key_v5", "link_v5")]:
        s = sn[c].astype(str).str.strip()
        fill = float((~s.isin(["", "None", "nan", "<NA>"])).mean())
        rows.append({"field": c, "fill_rate_W30": round(fill, 3), "used_for": used.get(c, ""),
                     "unused_but_useful": idea.get(c, "") if c not in used else "",
                     "take": "already downloaded (in data/tickets); use in Prompt 11c2 / 14 if tested" if c in idea and c not in used
                     else ("in use" if c in used else "no clear use")})
    snf = pd.DataFrame(rows)
    snf.to_csv(RUN / "step3_servicenow_fields.csv", index=False)
    res = {"prompt": "Prompt 11f", "catalog_tables": int(cat["table_name"].nunique()), "catalog_columns": int(len(cat)),
           "by_status": g["status"].map(lambda s: s.split(":")[0].split(" (")[0]).value_counts().to_dict(),
           "tables_never_pulled": tables_not, "take": g.loc[g["take"].str.startswith("take"), ["table", "column", "take"]]
           .to_dict("records"), "macos_logs": mac,
           "servicenow": {"fields_stored": int(len(snf)), "used": int((snf["used_for"] != "").sum()),
                          "unused_with_a_use": snf.loc[snf["unused_but_useful"] != "", "field"].tolist(),
                          "not_reachable": "only /api/wms/incident/list is reachable: requests (sc_req_item), problems, "
                                           "changes and the user table are not (Prompt 11b: 400 on other routes)",
                          "date_limit": "tickets from 1 Jun 2026 (cap of Prompt 11b); the API reaches back to 2016-10-11"}}
    P.save("step3_sources", res)
    P.add_rows([P.row("11f step 3 sources", "Orion catalog columns by pull status", k, "catalog (Prompt D)", "columns", int(v),
                      "measured", "runs/2026-10-24_11f/step3_source_gaps.csv", pop="Orion source") for k, v in res["by_status"].items()]
               + [P.row("11f step 3 sources", "Orion column not pulled: take?", f"{r['table']}.{r['column']}", "catalog (Prompt D)",
                        "decision", 1, r["take"], "runs/2026-10-24_11f/step3_source_gaps.csv", pop="Orion source")
                  for r in res["take"]]
               + [P.row("11f step 3 sources", "macOS log check", k, "W35", "finding", 1, v, "runs/2026-10-24_11f/step3_sources.json",
                        pop="Macs") for k, v in mac.items()]
               + [P.row("11f step 3 sources", "ServiceNow field", r["field"], "W30", "fill_rate", r["fill_rate_W30"],
                        r["used_for"] or r["take"], "runs/2026-10-24_11f/step3_servicenow_fields.csv", pop="ServiceNow incidents")
                  for r in rows])
    print(summ.to_string())
    print(json.dumps({k: v for k, v in res.items() if k not in ("take",)}, indent=1)[:3000])
    tm.done()


if __name__ == "__main__":
    main()
