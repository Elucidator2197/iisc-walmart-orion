"""Step 94: INPUT_COLUMNS.md / INPUT_COLUMNS.csv. Reads only existing outputs (docs/eda/orion/*.csv, docs/eda/step0), configs/data.yaml and the small
event-ID lookup data/_build/event_id_lookup.csv (event ID meanings). No big table is scanned. Numbers are the 1-in-20 PC sample numbers of
2_column_stats.csv / 2_column_weekly_empty_zero_median_p95.csv (share empty, first week with values).
Run from the project root: python3 -I docs/eda/orion/scripts/94_input_columns.py"""
import re
import numpy as np, pandas as pd
import yaml

O = "docs/eda/orion/"
cs = pd.read_csv(O + "2_column_stats.csv"); wk = pd.read_csv(O + "2_column_weekly_empty_zero_median_p95.csv"); dup = pd.read_csv(O + "2_duplicate_columns.csv")
cov = pd.read_csv(O + "1_coverage_weekly.csv"); lookup = pd.read_csv("data/_build/event_id_lookup.csv")
cfg = yaml.safe_load(open("configs/data.yaml"))["readings"]
METRICS, STATS = cfg["METRICS"], cfg["STATS"]
T = {"telemetry": "telemetry", "cat": "d3_perf_category__perf_category_daily", "sys": "d3_system_events__system_events_daily", "ev": "d3_events__events_daily"}
WEEKS = [f"2026-W{w:02d}" for w in range(22, 42)]

# ------------------------------------------------------------------ meanings
READ = {  # name: (meaning, raw source table(s) the telemetry store was built from)
 "perf_score": ("Orion's overall health score of the PC for the day (low = bad)", "device_performance_daily_summary (performance_overall_score)"),
 "cpu_util": ("How busy the CPU is, % (average of the day)", "device_performance_daily_summary (avg_cpu_utilization)"),
 "cpu_kernel": ("Share of CPU time spent in Windows and drivers, %", "device_performance_daily_summary (avg_cpu_kernel_utilization)"),
 "cpu_queue": ("Average number of tasks waiting for the CPU", "device_performance_daily_summary (avg_cpu_queue_length)"),
 "mem_util": ("RAM in use, %", "device_performance_daily_summary (avg_memory_utilization)"),
 "mem_pressure": ("How short of RAM the PC is (Orion's memory-pressure average)", "device_performance_daily_summary (memory_pressure_avg)"),
 "disk_pct": ("How full the disk is, %", "device_daily_detail (disk_used_percent)"),
 "disk_free": ("Free disk space, GB (low = bad)", "device_daily_detail (disk_free_space_gb)"),
 "uptime": ("Days since the last restart", "device_daily_detail (device_uptime_days)"),
 "event_total": ("All Orion performance events counted that day", "event_details_daily_log (event_category, event_match_count)"),
 "event_netlat": ("Network-latency performance events that day", "event_details_daily_log (one category)"),
 "event_appcrash": ("App-crash performance events that day", "event_details_daily_log (one category)"),
 "event_mem": ("Memory performance events that day", "event_details_daily_log (one category)"),
 "event_netoutage": ("Network-outage performance events that day", "event_details_daily_log (one category)"),
 "crash_count": ("Application crashes that day, all apps added up", "application_crash_daily_log (process_name, crash_count)"),
}
SUMM = {"mean": "average over the window", "min": "lowest day in the window", "max": "highest day in the window", "std": "how jumpy the reading is (standard deviation over the days)",
        "first": "value on the first day with a reading", "last": "value on the latest day with a reading", "delta": "last minus first",
        "slope": "straight-line trend per day (least squares)", "cusum": "how long and how far the reading kept moving the bad way against the PC's own median (down for disk_free and perf_score, up for the rest)"}
CATS = {"boot_time": "boot time", "cpu": "CPU", "app_crash": "application crashes", "disk_capacity": "disk capacity", "disk_latency": "disk latency", "logon_time": "logon time", "memory": "memory",
        "network_outage": "network outages", "wifi_signal": "Wi-Fi signal", "system_crash": "system crashes", "process_network_latency": "process network latency"}
elk = lookup.set_index("column")
def meaning(table, c):
    if table == "telemetry":
        if c in READ: return READ[c][0]
        return {"pc_key": "Salted PC identifier (join key)", "host": "PC short name (identifier, not an input)", "date": "Day of the reading", "pulls": "Label of the data pull this row came from (data lineage, not a reading)"}[c]
    if table == "cat":
        m = re.match(r"cat_(.+)_(score|status|weight)$", c)
        if m:
            what = {"score": "score of Orion's health category (0-100, low = bad)", "status": "status code of the category (0 to 3, higher = worse)", "weight": "weight of the category in Orion's overall score"}[m.group(2)]
            return f"{CATS[m.group(1)].capitalize()}: {what}"
        return {"cat_lookback_seconds": "Look-back period in seconds that Orion used to score the categories", "pc_key": "Salted PC identifier (join key)", "date": "Day", "day": "Day"}[c]
    if table == "sys":
        if c in elk.index: return f"Windows event ID {int(elk.loc[c, 'event_id'])} ({elk.loc[c, 'source']}, {elk.loc[c, 'level']}): {elk.loc[c, 'meaning']}"[:230] + ", count per day"
        fixed = {"evid_none": "Event-log lines with no event ID, count per day", "evid_no_results": "Placeholder lines meaning the log query returned nothing, count per day", "evid_other": "All event IDs not listed as their own column, count per day",
                 "sys_rows": "Number of event-log summary rows the PC had that day", "logs": "Number of different Windows logs with entries that day"}
        if c in fixed: return fixed[c]
        m = re.match(r"(all|system|storage)_(critical|error|warning|information|verbose|other_level)$", c)
        if m: return f"Entries at level {m.group(2).replace('_', ' ')} per day ({'all logs' if m.group(1) == 'all' else m.group(1) + ' log'})"
        m = re.match(r"evid_(\d+)$", c)
        if m: return f"Windows event ID {m.group(1)}, count per day (meaning not in the project's event-ID lookup)"
        return {"pc_key": "Salted PC identifier (join key)", "date": "Day", "day": "Day"}[c]
    if table == "ev":
        m = re.match(r"ev_(.+)$", c)
        if m and c not in ("ev_rows", "ev_no_results", "ev_other_text"):
            return f"Orion performance events of category '{m.group(1).replace('_', ' ')}' counted that day"
        return {"ev_rows": "Number of event rows the PC had that day", "ev_no_results": "Placeholder lines meaning the event query returned nothing", "ev_other_text": "Events whose category text is not one of the 11 named categories",
                "pc_key": "Salted PC identifier (join key)", "date": "Day", "day": "Day"}[c]
OTHER = {  # item 4 names: (table, meaning)
 "last_reboot_days_ago": ("d3_device_extra__device_extra_daily", "Days since the PC last rebooted (device profile)"),
 "first_seen_days_ago": ("d3_device_extra__device_extra_daily", "Days since the PC was first seen by Orion"),
 "app_cpu_rows": ("d3_app_perf__app_perf_daily", "Number of application CPU measurements that day"),
 "app_mem_rows": ("d3_app_perf__app_perf_daily", "Number of application memory measurements that day"),
 "app_cisco_secure_client_cpu": ("d3_app_perf_by_app__app_perf_by_app_daily", "CPU use of the Cisco Secure Client application that day"),
 "man_cisco": ("d3_netadapter__netadapter_daily", "Number of network adapters made by Cisco"),
 "max_cpu_queue_length": ("d3_perf_extra__perf_extra_daily", "Highest CPU queue length of the day"),
 "max_cpu_utilization": ("d3_perf_extra__perf_extra_daily", "Highest CPU utilisation of the day, %"),
 "max_cpu_kernel_utilization": ("d3_perf_extra__perf_extra_daily", "Highest kernel CPU utilisation of the day, %"),
 "ev_process_network_latency": ("d3_events__events_daily", "Orion process-network-latency events counted that day"),
}

# ------------------------------------------------------------------ facts per column
cs_i = cs.set_index(["table", "column"])
wk_i = {k: g.set_index("week") for k, g in wk.groupby(["table", "column"])}
copies = {}
for r in dup.itertuples(): copies.setdefault((r.table, r.column_b), r.column_a)
first_week_table = cov.groupby("table")["week"].min()
IDS = {"pc_key", "host", "date", "day", "pulls"}
TABLE_NOTE = {T["cat"]: "Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week"}

def facts(table, c):
    full = T.get(table, table)
    key = (full, c)
    if c in IDS:
        return dict(type="string/date key", share_empty=0.0, share_zero=np.nan, first_week=first_week_table.get(full, ""), weeks_missing="", constant=False, copy=None, key=True)
    r = cs_i.loc[key]; w = wk_i[key]
    ne = w["nonempty"]
    has = ne[ne > 0]
    first = has.index.min() if len(has) else "none"
    miss = [x for x in WEEKS if x not in ne.index or ne.get(x, 0) == 0]
    return dict(type=r["type"], share_empty=r["share_empty"], share_zero=r.get("share_zero", np.nan), first_week=first, weeks_missing=miss, constant=bool(r["constant"]) or bool(r["all_empty"]), copy=copies.get(key), key=False)

def verdict(table, c, f):
    if f["key"]:
        return "n/a", "key, date or lineage column, not an input"
    full = T.get(table, table); why = []
    if f["constant"]: why.append("constant (one value)")
    if f["share_empty"] > 0.9: why.append(f"over 90% empty ({100 * f['share_empty']:.0f}%)")
    if f["copy"]: why.append(f"copy of {f['copy']}")
    if f["weeks_missing"]: why.append("no values in " + (f"{len(f['weeks_missing'])} of 20 weeks W22-W41 (first missing {f['weeks_missing'][0][-3:]})"))
    if full in TABLE_NOTE: why.append("table-level: " + TABLE_NOTE[full])
    # ticket-selected pulls: none of the four tables nor the named d3 tables (fleet pulls); see 0a_telemetry_rows_by_pull_and_week.csv and 0b_manifest_by_table_and_pull.csv
    return ("DROP", "; ".join(why)) if why else ("KEEP", "")

rows = []
tel_cols = ["pc_key", "host", "date"] + METRICS + ["pulls"]
parts = [("telemetry", "fleet/telemetry", tel_cols), ("cat", "performance-category table (d3_perf_category)", None), ("sys", "system-events table (d3_system_events)", None), ("ev", "events table (d3_events)", None)]
for tkey, tlabel, cols in parts:
    full = T[tkey]
    if cols is None:
        cols = list(dict.fromkeys(["pc_key", "date"] + cs[cs["table"] == full]["column"].tolist()))
    for c in cols:
        if c == "date" and tkey != "telemetry":
            c_ = "date"
        f = facts(tkey, c) if (c in IDS or (full, c) in cs_i.index) else None
        if f is None:
            continue
        v, why = verdict(tkey, c, f)
        rows.append(dict(part=tlabel, table=full, column=c, plain_meaning=meaning(tkey, c), type=f["type"], share_empty_pct=round(100 * f["share_empty"], 1), share_zero_pct=(round(100 * f["share_zero"], 1) if f["share_zero"] == f["share_zero"] else ""),
                         first_week_with_values=f["first_week"], weeks_without_values_W22_W41=len(f["weeks_missing"]) if f["weeks_missing"] != "" else "",
                         in_current_direct_model=("yes: 9 summaries" if (tkey == "telemetry" and c in METRICS) else "no"), verdict=v, reason=why, listed_in_item_4=""))
for c, (tab, mean_) in OTHER.items():
    f = facts(tab, c); v, why = verdict(tab, c, f)
    rows.append(dict(part="item 4 names", table=tab, column=c, plain_meaning=mean_, type=f["type"], share_empty_pct=round(100 * f["share_empty"], 1), share_zero_pct=(round(100 * f["share_zero"], 1) if f["share_zero"] == f["share_zero"] else ""),
                     first_week_with_values=f["first_week"], weeks_without_values_W22_W41=len(f["weeks_missing"]), in_current_direct_model="no", verdict=v, reason=why, listed_in_item_4="yes"))
D = pd.DataFrame(rows)
D.loc[(D["part"] != "item 4 names") & D["column"].isin(OTHER) & D["table"].isin([o[0] for o in OTHER.values()]), "listed_in_item_4"] = "yes"
D.to_csv(O + "INPUT_COLUMNS.csv", index=False)

# ------------------------------------------------------------------ markdown
core = D[D["part"] != "item 4 names"]
keep = core[core["verdict"] == "KEEP"]
cnt = core.groupby(["part", "verdict"]).size().unstack(fill_value=0)
L = ["# Input columns of the Orion tables (read-only list from existing outputs)", "",
     "Sources: docs/eda/orion/ (2_column_stats.csv, 2_column_weekly_empty_zero_median_p95.csv, 2_duplicate_columns.csv, 1_coverage_weekly.csv, 0a_*.csv, 0b_*.csv), docs/PLAN.md 2.1 and 2.7, configs/data.yaml, configs/frame.yaml, src/ew/cases/features.py, src/ew/freeze/model_b.py, data/_build/event_id_lookup.csv. Shares and first weeks are 1-in-20 PC sample numbers; no big table was scanned again.", "",
     "## 1. What the current direct model reads",
     "- **Telemetry store** (`data/store/fleet/telemetry/<week>.parquet`, read by `ew.cases.features.load_telemetry`): exactly the 15 readings below, for the days of each 43-day window (45 days back to 3 days before the reference day). Nothing else from Orion is an input of the served direct model.",
     "- **Registry** (`data/store/fleet/pcs.parquet`): only for the four optional profile codes (model, manufacturer, chassis, operating system, hashed). They are a candidate setting (`profile_codes`); the reference setting is false and the smoke winner file also says false. No full-scale winner file exists under results/predictor.",
     "- **Add-on groups** (performance categories, system-events and events tables, and others) are tested one at a time in the add-on contest; PLAN 2.7 says none is in the served model.", "",
     "| # | Reading (telemetry column) | Meaning | Raw Orion table it was built from |", "|---|---|---|---|"]
for i, m in enumerate(METRICS, 1):
    L.append(f"| {i} | {m} | {READ[m][0]} | {READ[m][1]} |")
L += ["", "Note: the store column `pulls` shows telemetry rows of W31-W42 come from the fleet_uniform pull (built from device_performance_daily_summary, device_daily_detail, event_details_daily_log and application_crash_daily_log), see 0a_telemetry_rows_by_pull_and_week.csv.", "",
      "## 2. The 9 summaries computed per reading over the window (15 x 9 = 135 inputs)", "", "| Summary | Meaning |", "|---|---|"]
L += [f"| {s} | {SUMM[s]} |" for s in STATS]
L += ["", "Input name = reading + summary, e.g. `disk_pct_slope`. A reading missing for the whole window is filled by rule C6 (random training row that has it).", "",
      "## 3 and 5. Every column of the four tables, with verdict",
      "Verdict rules: DROP if constant, over 90% empty, a copy of another column, or without values in some week of W22-W41; DROP if the table was pulled for ticket-selected PCs (none of these four tables was: they come from fleet pulls, see 0b_manifest_by_table_and_pull.csv); otherwise KEEP. 'Without values in every week W22-W41' is read as: KEEP needs values in every one of those 20 weeks. Key, date and lineage columns are marked n/a. The verdict is applied to every column, including the 15 readings the model already uses.", ""]
for part in core["part"].unique():
    g = core[core["part"] == part]
    L += [f"### {part}  ({len(g)} columns; KEEP {int((g['verdict']=='KEEP').sum())}, DROP {int((g['verdict']=='DROP').sum())}, n/a {int((g['verdict']=='n/a').sum())})", "",
          "| column | meaning | type | empty % | first week with values | in model | verdict | reason |", "|---|---|---|---|---|---|---|---|"]
    for r in g.itertuples():
        L.append(f"| {r.column} | {r.plain_meaning} | {r.type} | {r.share_empty_pct} | {str(r.first_week_with_values)[-3:] if r.first_week_with_values not in ('', 'none') else r.first_week_with_values} ({str(r.first_week_with_values)[:4]}) | {r.in_current_direct_model} | {r.verdict} | {r.reason} |")
    L.append("")
o = D[D["part"] == "item 4 names"]
L += ["## 4. Table of each named column", "", "| column | table | plain meaning | empty % | first week | verdict | reason |", "|---|---|---|---|---|---|---|"]
for r in o.itertuples():
    L.append(f"| {r.column} | {r.table} | {r.plain_meaning} | {r.share_empty_pct} | {r.first_week_with_values} | {r.verdict} | {r.reason} |")
L += ["", "Raw table of the same names: max_cpu_utilization, max_cpu_kernel_utilization and max_cpu_queue_length also exist in raw device_performance_daily_summary (from 25 Jul); the d3_perf_extra copies are 73-76% empty with first values in W33, so they fail the every-week rule (see the verdict).", "",
      "## KEEP count per table"] + [f"- {p}: KEEP {int(cnt.loc[p].get('KEEP', 0))} of {int(cnt.loc[p].sum())}" for p in cnt.index]
open(O + "INPUT_COLUMNS.md", "w").write("\n".join(L) + "\n")
print(cnt)
print(keep[["table", "column"]].groupby("table").size())
