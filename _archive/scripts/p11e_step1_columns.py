#!/usr/bin/env python3
"""Prompt 11e step 1: every column of every fleet table we downloaded - stored type, kind, share of PCs and PC-days
it covers, values that failed to convert to a number, how it becomes numbers today, and whether it was tested as an
input (with the result). Writes runs/2026-10-24_11e/step1_columns.csv/.json and the column table section of
docs/DATA_CATALOG.md (between the markers <!-- 11e column table -->).

Tables: the fleet pulls in data/raw/orion (fleet_uniform: 13 Orion tables, W31-W43; fleet_agg: drivers, apps, system
events daily counts; fleet_history / fleet_history_2: core readings W05-W30; fleet_users: weekly logged-in users) and
the 11d2 fleet details (country, device role, manufacturer, model in data/fleet/pcs.parquet). Run 2 (24 Oct): both
coverage shares count population PCs only (run 1 counted every PC's days against population days). Full scan, one DuckDB
query per table and weekly file (bounded memory). Coverage: PCs = share of the 349,720 population PCs with at least
one non-empty value; PC-days = share of the population's telemetry PC-days of the same weeks with a non-empty value.
Failed conversions: non-empty values that are not a missing marker ([no results], n/a, 'Not Available...', errors)
and give no number under ingest.parse_value.
"""

import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import p11e_common as P  # noqa: E402
from orion_ew.data import ingest as I  # noqa: E402

RAW = ROOT / "data/raw/orion"
PULLS = ("fleet_uniform", "fleet_agg", "fleet_history", "fleet_history_2", "fleet_users")
MISSING = sorted(I._MISSING)
NUM = r"\d+(?:\.\d+)?"


def con_():
    c = duckdb.connect(config={"threads": 8, "memory_limit": "6GB", "max_temp_directory_size": "2GB"})
    c.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    miss = ", ".join("'" + m.replace("'", "''") + "'" for m in MISSING)
    c.execute(f"""CREATE MACRO is_marker(v) AS lower(trim(v)) IN ({miss}) OR lower(trim(v)) LIKE 'not available%'
                  OR lower(v) LIKE '%error%' OR lower(trim(v)) LIKE 'tanium reports no results%'""")
    c.execute(f"""CREATE MACRO pv(v) AS CASE WHEN v IS NULL OR is_marker(v) THEN NULL
        WHEN lower(trim(v)) LIKE 'less than%' THEN TRY_CAST(NULLIF(regexp_extract(v, '{NUM}'), '') AS DOUBLE) / 2
        ELSE TRY_CAST(NULLIF(regexp_extract(v, '{NUM}'), '') AS DOUBLE) END""")
    return c


def columns_of(f):
    """Column names and JSON value types from the first 2,000 rows."""
    import gzip
    types = defaultdict(set)
    order = []
    with gzip.open(f, "rt") as fh:
        for i, line in enumerate(fh):
            if i >= 2000:
                break
            for k, v in json.loads(line).items():
                if k not in order:
                    order.append(k)
                if v is not None:
                    types[k].add(type(v).__name__)
    return order, {k: "+".join(sorted(types[k])) or "null" for k in order}


def scan(table, pull, files, pop_keys):
    """Per column: non-empty values, markers, failed conversions, PC-days with a value, PCs with a value."""
    cols, jtypes = columns_of(files[0])
    keycol = "host" if pull == "fleet_agg" else "computer_name"
    daycol = "wk" if pull == "fleet_users" else ("day" if pull == "fleet_agg" else "load_date")
    agg = defaultdict(lambda: defaultdict(int))
    pcs = defaultdict(set)
    c = con_()
    pop = pd.DataFrame({"n": sorted(pop_keys)})
    c.register("POP", pop)
    for f in files:
        spec = ", ".join(f"'{k}': 'VARCHAR'" for k in cols)
        src = f"read_json('{f}', format='newline_delimited', columns={{{spec}}}, ignore_errors=true)"
        ne = lambda k: f"({k} IS NOT NULL AND trim({k}) != '')"                     # noqa: E731
        sel = ", ".join(f"count(*) FILTER (WHERE {ne(k)}) AS nn_{i}, count(*) FILTER (WHERE {ne(k)} AND is_marker({k})) AS mk_{i}, "
                        f"count(*) FILTER (WHERE {ne(k)} AND NOT is_marker({k}) AND pv({k}) IS NULL) AS fail_{i}"
                        for i, k in enumerate(cols))
        r = c.execute(f"SELECT count(*) AS rows, {sel} FROM {src}").df().iloc[0]
        agg["_rows"]["rows"] += int(r["rows"])
        for i, k in enumerate(cols):
            for m in ("nn", "mk", "fail"):
                agg[k][m] += int(r[f"{m}_{i}"])
        flags = ", ".join(f"bool_or({ne(k)} AND NOT is_marker({k})) AS v_{i}" for i, k in enumerate(cols))
        pk = f"lower(trim({keycol}))"
        g = c.execute(f"""SELECT n, d, {', '.join(f'v_{i}' for i in range(len(cols)))} FROM (
                SELECT {pk} AS n, substr({daycol}, 1, 10) AS d, {flags} FROM {src} GROUP BY 1, 2) t""").df()
        g = g[g["n"].str.split(".").str[0].isin(pop_keys)]      # population PCs only (run 2: Macs / VMs left out)
        for i, k in enumerate(cols):
            agg[k]["pcdays"] += int(g[f"v_{i}"].sum())
            pcs[k] |= set(g.loc[g[f"v_{i}"], "n"])
        agg["_rows"]["pcdays_any"] += int(len(g))
        pcs["_any"] |= set(g["n"])
    c.close()
    return cols, jtypes, agg, pcs


KIND = [  # (regex on column name, kind) - first match wins; overrides below
    (r"^(computer_name|host|computer_id|serial_number|driver_id|pc_key|fqdn|device_ipv4_address|ip_address|network_dns_server|network_gateway|interface_alias|network_connection_id|top_user)$", "ID"),
    (r"(_ts|_date|load_date|^day$|^wk$|first_seen|last_seen|time_created|start_time_utc|end_time_utc)$", "date"),
    (r"(version|build|release_id|bios)", "date or version"),
    (r"(message|evidence|additional_data|status_message|custom_tags)", "free text"),
    (r"(application_name|process_name|driver_name|driver_error_name|adapter_name|battery_model|ssid|cpu$|model$|hardware_model)", "list of names"),
]
NUMERIC_HINT = re.compile(r"(_percent|_gb|_days|_count|_mwh|score|utilization|queue|pressure|^n_|_new$|_changed|_removed|"
                          r"capacity|speed|signal|metric_value|^metric$|event_match_count|crash_count|^n$|users|cores|"
                          r"processors|ram_|_mb|perf_score|cpu_util|cpu_kernel|cpu_queue|mem_util|mem_pressure|disk_pct|"
                          r"disk_free|uptime|event_)")

# how each column becomes numbers today, and its tested decision (sources: v6 add-on contests runs/2026-10-23_v6_addons,
# Prompt 11d / 11d2 studies, docs/DECISIONS.md). Columns not listed: "not used".
READ = "one of the 15 daily readings -> 9 summaries over the window (the 135 core inputs)"
G = lambda g: f"fleet input group '{g}' (scripts/build_features_fleet.py)"                     # noqa: E731
ADD = {"health_smart": 0.0031, "health_battery": 0.0073, "health_driver_errors": -0.0004, "health_top_process": 0.0094,
       "health_wifi": -0.0026, "health_app_perf": 0.0172, "network_adapter": 0.0073, "network_dhcp": 0.0013,
       "health_system_events": -0.0030, "eventlog": 0.0051, "health_event_details": 0.0172, "versions": 0.0077,
       "static": -0.0026, "profile": 0.0096}
T = lambda g: f"tested in the v6 add-on contest (Prompt 11): {g} {ADD[g]:+.4f}, not kept"      # noqa: E731
HOW = {
    ("device_performance_daily_summary", "performance_overall_score"): (READ, "in the model (core input)"),
    ("device_performance_daily_summary", "avg_cpu_utilization"): (READ, "in the model (core input)"),
    ("device_performance_daily_summary", "avg_cpu_kernel_utilization"): (READ, "in the model (core input)"),
    ("device_performance_daily_summary", "avg_cpu_queue_length"): (READ, "in the model (core input)"),
    ("device_performance_daily_summary", "avg_memory_utilization"): (READ, "in the model (core input)"),
    ("device_performance_daily_summary", "memory_pressure_avg"): (READ, "in the model (core input); 89% of PC-days missing: tested in step 1 (drop vs keep)"),
    ("device_daily_detail", "disk_used_percent"): (READ, "in the model (core input)"),
    ("device_daily_detail", "disk_free_space_gb"): (READ, "in the model (core input)"),
    ("device_daily_detail", "device_uptime_days"): (READ, "in the model (core input)"),
    ("device_performance_event_daily_summary", "event_category"): ("event readings (total and 4 named categories) -> summaries", "in the model (core input)"),
    ("device_performance_event_daily_summary", "event_match_count"): ("event readings -> summaries", "in the model (core input)"),
    ("application_crash_daily_log", "crash_count"): (READ + " (crash_count)", "in the model (core input)"),
    ("application_crash_daily_log", "process_name"): ("de-duplication key of crash counts", "used (key)"),
    ("device_daily_detail", "operating_system_build_number"): (G("static") + ": OS build as of the window end", T("static")),
    ("device_daily_detail", "os_release_id"): (G("static") + ": OS release (23H2 -> 23.5)", T("static")),
    ("device_daily_detail", "disk_total_space_gb"): (G("static") + ": disk size", T("static")),
    ("device_daily_detail", "model"): ("profile code (crc32) and the model's training-week device-health rate", T("profile") + "; 11d2: profile +0.005"),
    ("device_daily_detail", "manufacturer"): ("profile code", T("profile")),
    ("device_daily_detail", "chassis_type"): ("profile code; population filter", T("profile")),
    ("device_daily_detail", "operating_system"): ("profile code; population filter (Windows)", T("profile")),
    ("device_daily_detail", "is_virtual"): ("population filter (virtual machines out)", "decision: population rule"),
    ("device_daily_detail", "serial_number"): ("ticket linking", "linking"),
    ("hygiene_checks_daily_summary", "status"): (G("health_smart") + ": non-compliant checks per day", T("health_smart")),
    ("hygiene_checks_daily_summary", "additional_data"): (G("health_smart") + ": disk errors, SMART errors, bad-block % from the JSON", T("health_smart")),
    ("hygiene_checks_daily_summary", "check_type"): ("not used directly (all checks counted together)", "-"),
    ("battery_daily_detail", "current_full_charge_capacity_mwh"): (G("health_battery") + ": health % = full / designed", T("health_battery")),
    ("battery_daily_detail", "designed_capacity_mwh"): (G("health_battery"), T("health_battery")),
    ("battery_daily_detail", "battery_cycle_count"): (G("health_battery") + ": cycles", T("health_battery")),
    ("device_driver_errors_daily_detail", "driver_id"): (G("health_driver_errors") + ": distinct erroring drivers per day", T("health_driver_errors")),
    ("top_process_metric_daily_detail", "metric_category"): (G("health_top_process") + ": filter 'Avg CPU Kernel'", T("health_top_process")),
    ("top_process_metric_daily_detail", "metric"): (G("health_top_process") + ": max kernel CPU of any process", T("health_top_process")),
    ("wireless_network_daily_detail", "signal_strength"): (G("health_wifi") + ": weakest Wi-Fi signal", T("health_wifi")),
    ("wireless_network_daily_detail", "ssid"): (G("health_wifi") + ": wired rows left out", T("health_wifi")),
    ("application_performance_daily_summary", "application_name"): (G("health_app_perf") + ": crashing apps (15% sample)", T("health_app_perf")),
    ("application_performance_daily_summary", "metric_name"): (G("health_app_perf"), T("health_app_perf")),
    ("application_performance_daily_summary", "metric_value"): (G("health_app_perf") + ": crashing apps, max app memory", T("health_app_perf")),
    ("network_adapter_daily_detail", "adapter_name"): (G("network_adapter") + ": adapters, wired present, changes", T("network_adapter")),
    ("network_adapter_daily_detail", "adapter_type"): (G("network_adapter"), T("network_adapter")),
    ("network_adapter_daily_detail", "adapter_speed"): (G("network_adapter") + ": max / min speed, speed changes", T("network_adapter")),
    ("dhcp_interface_daily_detail", "interface_alias"): (G("network_dhcp") + ": interfaces, interface changes", T("network_dhcp")),
    ("event_details_daily_log", "event_category"): (G("health_event_details") + ": events, categories (15% sample)", T("health_event_details")),
    ("system_events_daily_log", "log_name"): (G("health_system_events") + " and event-log templates (log | level | event ID)", T("health_system_events") + "; eventlog " + f"{ADD['eventlog']:+.4f}"),
    ("system_events_daily_log", "level"): (G("health_system_events"), T("health_system_events")),
    ("system_events_daily_log", "event_id"): (G("health_system_events") + " and templates", T("eventlog")),
    ("system_events_daily_log", "n"): (G("health_system_events") + ": counts", T("health_system_events")),
    ("device_drivers_daily_detail", "drv_new"): (G("versions") + ": new drivers 7 / 14 / 30 days", T("versions")),
    ("device_drivers_daily_detail", "drv_changed"): (G("versions"), T("versions")),
    ("device_drivers_daily_detail", "os_build"): (G("versions") + ": OS build changes", T("versions")),
    ("device_drivers_daily_detail", "n_drivers"): ("not used (count of drivers)", "-"),
    ("installed_application_daily_detail", "app_new"): (G("versions"), T("versions")),
    ("installed_application_daily_detail", "app_removed"): (G("versions"), T("versions")),
    ("installed_application_daily_detail", "app_changed"): (G("versions"), T("versions")),
    ("installed_application_daily_detail", "n_apps"): ("not used (count of apps)", "-"),
    ("device_user_weekly", "top_user"): ("caller link (Prompt 11d2: bare_14d_maxany adopted)", "linking"),
    ("device_user_weekly", "top_user_days"): ("caller link", "linking"),
    ("fleet_details", "country"): ("segment feature (Prompt 11d2 step 7f: +0.001)", "tested: segment features +0.001 (11d2), not kept"),
    ("fleet_details", "device_role_type"): ("segment feature (11d2 step 7f)", "tested: segment features +0.001 (11d2), not kept"),
    ("fleet_details", "manufacturer"): ("profile code", T("profile")),
    ("fleet_details", "model"): ("profile code, model rate", T("profile")),
}
for m in ("perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util", "mem_pressure", "disk_pct", "disk_free", "uptime",
          "event_total", "event_netlat", "event_appcrash", "event_mem", "event_netoutage", "crash_count"):
    HOW[("core_readings_daily", m)] = (READ + " (history weeks W05-W30, for windows reaching before 27 Jul)", "in the model (core input)")


def kind_of(table, col, conv_share, jtype):
    if (table, col) in (("device_daily_detail", "is_virtual"), ("device_daily_detail", "reboot_required")):
        return "category"
    for pat, k in KIND:
        if re.search(pat, col):
            return k
    if "int" in jtype or "float" in jtype or conv_share >= 0.9 or NUMERIC_HINT.search(col):
        return "number"
    return "category"


def main():
    t0 = P.Timer("11e step 1 column table (run 2, population PCs only)")
    reg = pd.read_parquet(ROOT / "data/fleet/pcs.parquet")
    popset = set(reg.loc[reg["in_population"], "host"].str.lower())
    names_pop = None
    rows = []
    tables = sorted(p.name for p in RAW.iterdir() if p.is_dir() and not p.name.startswith("_"))
    # denominators: population PC-days per week span, from the fleet telemetry store
    dc = duckdb.connect()
    dc.register("PK", reg.loc[reg["in_population"], ["pc_key"]])
    tel_days = dc.execute(f"""SELECT strftime(date, '%G-W%V') w, count(*) n
        FROM '{ROOT}/data/fleet/telemetry/*.parquet' WHERE pc_key IN (SELECT pc_key FROM PK) GROUP BY 1""").df().set_index("w")["n"]
    for t in tables:
        for pull in PULLS:
            files = sorted(str(f) for f in RAW.glob(f"{t}/*/{pull}.jsonl.gz"))
            if not files:
                continue
            tt = time.time()
            cols, jt, agg, pcs = scan(t, pull, files, popset)
            weeks = sorted({Path(f).parent.name for f in files})
            denom_days = int(tel_days.reindex(weeks).fillna(0).sum())
            keyset = pcs["_any"]
            # computer_name in fleet tables is the full name; population keys here are short hosts (fleet_agg uses
            # the short host; full names are reduced to the short host for the PC share)
            short = lambda s: {x.split(".")[0] for x in s}                                  # noqa: E731
            for k in cols:
                a = agg[k]
                nonmk = a["nn"] - a["mk"]
                conv = 1 - a["fail"] / nonmk if nonmk else 0.0
                how, tested = HOW.get((t, k), ("key" if k in ("computer_name", "host", "load_date", "day", "wk") else "not used",
                                               "-" if k in ("computer_name", "host", "load_date", "day", "wk") else "NO tested decision"))
                kd = kind_of(t, k, conv, jt[k])
                rows.append({"table": t, "pull": pull, "column": k, "stored_type": f"JSON {jt[k]}", "kind": kd,
                             "weeks": f"{weeks[0]}..{weeks[-1]} ({len(weeks)})", "raw_rows": agg["_rows"]["rows"],
                             "non_empty_values": a["nn"], "missing_markers": a["mk"], "failed_to_number": a["fail"],
                             "share_converts_to_number": round(conv, 4),
                             "share_pcs": round(len(short(pcs[k]) & popset) / len(popset), 4),
                             "share_pc_days": (round(a["pcdays"] / agg["_rows"]["pcdays_any"], 4) if pull == "fleet_users"
                                               else round(a["pcdays"] / denom_days, 4) if denom_days else None),
                             "how_it_becomes_numbers": how, "tested_as_input": tested})
            P.log(t, pull, len(cols), "columns", round(time.time() - tt), "s")
    # 11d2 fleet details (per PC, stored in data/fleet/pcs.parquet)
    pop = reg[reg["in_population"]]
    for k in ("country", "device_role_type", "manufacturer", "model"):
        v = pop[k].astype("string")
        ok = v.notna() & (v.str.strip() != "") & ~v.str.lower().str.startswith(("not available", "[no results]", "empty string",
                                                                                "not provided", "tanium reports"))
        how, tested = HOW[("fleet_details", k)]
        rows.append({"table": "fleet_details (11d2, data/fleet/pcs.parquet)", "pull": "11d2 step 4 query", "column": k,
                     "stored_type": "parquet string", "kind": "category", "weeks": "per PC (latest)", "raw_rows": int(len(pop)),
                     "non_empty_values": int((v.notna() & (v.str.strip() != "")).sum()),
                     "missing_markers": int(((v.notna() & (v.str.strip() != "")) & ~ok).sum()), "failed_to_number": "",
                     "share_converts_to_number": 0.0, "share_pcs": round(float(ok.mean()), 4), "share_pc_days": "",
                     "how_it_becomes_numbers": how, "tested_as_input": tested})
    df = pd.DataFrame(rows)
    df.to_csv(P.RUN / "step1_columns.csv", index=False)
    untested = df[(df["tested_as_input"] == "NO tested decision") & (df["kind"] != "ID") & (df["kind"] != "date")]
    untested.to_csv(P.RUN / "step1_untested_columns.csv", index=False)
    P.add_rows([P.row("1 column table", f"{r.table} / {r.column}", f"kind {r.kind}", r.weeks, m, getattr(r, m),
                      r.tested_as_input, "runs/2026-10-24_11e/step1_columns.csv", pop="fleet PCs", seed="")
                for r in df.itertuples() for m in ("share_pcs", "share_pc_days", "failed_to_number")])
    P.save("step1_columns_summary", {"columns": int(len(df)), "tables": int(df["table"].nunique()),
                                     "untested_non_id": int(len(untested)),
                                     "untested_list": untested[["table", "column", "kind", "share_pcs"]].to_dict("records")})
    t0.done({"columns": int(len(df))})
    print(df.groupby("kind").size().to_string())
    print(untested[["table", "column", "kind", "share_pcs", "share_pc_days"]].to_string())


if __name__ == "__main__":
    main()
