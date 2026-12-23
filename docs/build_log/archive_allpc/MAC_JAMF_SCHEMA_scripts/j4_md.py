"""J4 (tables): every table and number of docs/build_log/MAC_JAMF_SCHEMA.md, built from the files of reports/mac_jamf_schema/ (nothing is read from BigQuery).
all_values() returns {PLACEHOLDER: text}; j4_doc.py fills j4_template.md with them. The checks at the end stop the build if a statement of the template no longer matches the files."""

import csv
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import jcommon as C  # noqa: E402
import jflags as F  # noqa: E402

OUT = C.OUT
ROOT_B2 = C.ROOT / "reports" / "mac_signals_v1" / "b2_field_coverage.csv"
SHORT = {"panic": "panic", "crash": "crash/hang", "shutdown": "restart", "disk": "disk health", "space": "free space", "thermal": "thermal", "battery": "battery", "filevault": "FileVault",
         "mdm": "MDM", "update": "update/patch", "boot": "boot/login", "memory": "memory", "cpu": "CPU", "age": "age", "generic": "generic key/value"}


def code(x) -> str:
    return f"`{x}`"


def md_table(header, rows, align=None) -> str:
    """align: '---' (left, written :---), '---:' (right)."""
    align = [":---" if a == "---" else a for a in (align or ["---"] * len(header))]
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join(align) + " |"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def load():
    t = pd.read_csv(OUT / "tables.csv", keep_default_na=False)
    c = pd.read_csv(OUT / "columns.csv", keep_default_na=False)
    f = pd.read_csv(OUT / "flags.csv", keep_default_na=False)
    k = pd.read_csv(OUT / "device_keys.csv", keep_default_na=False)
    s = pd.read_csv(OUT / "signal_columns.csv", keep_default_na=False)
    return t, c, f, k, s


def flag_sets(f: pd.DataFrame):
    """{table: {signal: (strong names tuple, weak names tuple)}} for fit == ok."""
    ok = f[f["fit"] == "ok"]
    out = defaultdict(dict)
    for (tab, sig), g in ok.groupby(["table", "signal"]):
        strong = tuple(sorted(set(g[g["strength"].isin(["strong", "generic"])]["column"])))
        weak = tuple(sorted(set(g[g["strength"] == "weak"]["column"])))
        out[tab][sig] = (strong, weak)
    return out


def date_cell(r) -> str:
    if r["table_type"] == "VIEW":
        base = "range n/a (view)"
    else:
        base = "range not in metadata"
    if r["date_column"]:
        return f"{code(r['date_column'])} ({r['date_column_type']}); {base}"
    return f"no date column; {base}"


def written_cell(r) -> str:
    if r["table_type"] == "VIEW":
        return f"view, created {r['created_utc'][:10]}"
    if r["columns"] == 0:
        return f"created {r['created_utc'][:10]}; nothing stored"
    c, m = r["created_utc"][:10], r["last_modified_utc"][:10]
    return f"created and last written {c}" if c == m else f"created {c}; last written {m}"


def group_table(label: str, t, k, fsets, firsts) -> str:
    rows = []
    for _, r in t[t["group"] == label].iterrows():
        kk = k[(k["group"] == label) & (k["table"] == r["table"])]
        keys = ", ".join(code(x) for x in list(kk[kk["key_kind"] == "serial"]["column"]) + list(kk[kk["key_kind"] == "host name"]["column"]) + list(kk[kk["key_kind"] == "device id"]["column"])) or "none"
        fs = fsets.get(r["table"], {})
        sig = tuple(sorted((s, v) for s, v in fs.items()))
        if r["columns"] == 0:
            flags = "no columns"
        elif not fs:
            flags = "none"
        elif sig in firsts:
            flags = f"same flags as {code(firsts[sig])}"
        else:
            firsts[sig] = r["table"]
            parts = []
            nweak = 0
            for s in F.ORDER + ["generic"]:
                if s in fs:
                    strong, weak = fs[s]
                    nweak += len(weak)
                    if strong:
                        parts.append(f"{SHORT[s]}: " + ", ".join(code(x) for x in strong))
            flags = "; ".join(parts) if parts else "no strong match"
            if nweak:
                flags += f"; weak: {nweak}"
        rows_txt = "n/a (view)" if r["table_type"] == "VIEW" else ("none stored" if r["rows"] == "" else C.fmt_int(float(r["rows"])))
        size_txt = "n/a" if r["size_bytes"] == "" else C.fmt_gb(float(r["size_bytes"]))
        ttype = "view" if r["table_type"] == "VIEW" else "table"
        rows.append([code(r["table"]), ttype, r["columns"], rows_txt, size_txt, date_cell(r), written_cell(r), keys, flags])
    return md_table(["table", "type", "columns", "rows", "size", "date column; range", "created; last written", "device keys", "flagged columns by signal (strong; weak = count)"], rows,
                    ["---", "---", "---:", "---:", "---:", "---", "---", "---", "---"])


def signals_table(f: pd.DataFrame, t: pd.DataFrame) -> str:
    ok = f[f["fit"] == "ok"]
    verdict = {
        "panic": "no panic field; the only match is the kernel share of CPU time (also an Orion performance-summary field)",
        "crash": "no crash or hang column by name (see the generic key/value columns below)",
        "shutdown": "restart time and a reboot-needed flag only; no shutdown cause, no unexpected-restart flag",
        "disk": "no SMART, APFS or disk-health column; the one match is an SCCM (Windows) storage type code",
        "space": "free space exists: the Jamf and Cascade columns repeat what Orion holds for Macs (Intune and SCCM ones are Windows tooling); nothing about disk health",
        "thermal": "no thermal or throttling column; the matches are CPU speed specs",
        "battery": "the same 3 Jamf battery fields Orion already has for Macs, plus the Cascade condition",
        "filevault": "no FileVault, encryption, escrow or recovery-key column",
        "mdm": "MDM state exists here and not in Orion: enrollment, supervision, user approval, profile expiry, Jamf check-in; the Intune names are Windows tooling",
        "update": "no per-Mac macOS update status; app versions against a minimum / current / 30-days-ago version exist per Mac",
        "boot": "uptime, last reboot and last online as in Orion; no boot-duration or logon-duration column",
        "memory": "one memory-utilization average (`performance_data`; the name of an Orion performance-summary field); no swap or pressure column",
        "cpu": "CPU utilization averages and the CPU events table (event category and evidence, keyed by serial number)",
        "age": "enrollment, install, assignment and warranty dates and an asset condition exist (Jamf, asset records, Intune): the Mac age gap of MAC_SIGNALS_V1",
        "generic": "event, performance-key and metric columns: any signal can sit in their row values; the names say nothing",
    }
    rows = []
    for s in F.ORDER + ["generic"]:
        g = ok[ok["signal"] == s]
        strong = sorted(set(g[g["strength"].isin(["strong", "generic"])]["column"]))
        weak = sorted(set(g[g["strength"] == "weak"]["column"]))
        ntab = g["table"].nunique()
        rows.append([("*" + F.SIGNALS[s]["label"] + "*") if s in F.SIGNALS else "*" + SHORT[s] + "*",
                     (", ".join(code(x) for x in strong) or "none"), (", ".join(code(x) for x in weak) or "none"), ntab, verdict[s]])
    return md_table(["topic", "strong (the name says it)", "weak (a spec or related field)", "tables", "what it means"], rows, ["---", "---", "---", "---:", "---"])


def coverage_table(t: pd.DataFrame) -> str:
    cls = [("before", "last written before 2026-04-01: **cannot hold a row of the window**"),
           ("inside", "last written inside the window, before 2026-10-28: **cannot reach the last day**"),
           ("could", "last written on or after 2026-10-28: **could cover it**; the first day is not in the metadata"),
           ("view", "views: rows, partitions and write time are not in the metadata: **unknown**"),
           ("empty", "no columns, nothing stored: **no**")]
    rows = []
    for key, text in cls:
        g = t[t["window_class"] == key]
        by = []
        for lab in C.ROLE_ORDER:
            names = list(g[g["group"] == C.ROLE_LABEL[lab]]["table"])
            if names:
                by.append(f"{C.ROLE_LABEL[lab]} ({len(names)}): " + ", ".join(code(n) for n in names))
        rows.append([text, len(g), "; ".join(by)])
    return md_table(["what the metadata proves", "tables", "which"], rows, ["---", "---:", "---"])


def keys_table(k: pd.DataFrame, t: pd.DataFrame) -> str:
    by_table = k.groupby("table")["column"].apply(set)
    n_all = len(t)

    def tabs(pred):
        return sorted(tab for tab in t["table"] if tab in by_table.index and pred(by_table[tab]))
    has_host = tabs(lambda c: "computer_name" in c)
    has_serial = tabs(lambda c: "serial_number" in c or "device_serial_number" in c)
    has_cid = tabs(lambda c: "computer_id" in c)
    direct = set(has_host) | set(has_serial) | set(has_cid)
    has_udid = tabs(lambda c: any("udid" in x.lower() for x in c))
    udid_only = [x for x in has_udid if x not in direct]
    other = [x for x in tabs(lambda c: True) if x not in direct and x not in has_udid]
    none = sorted(tab for tab in t["table"] if tab not in by_table.index)

    def cell(names):
        return f"{len(names)}: " + ", ".join(code(n) for n in names) if names else "0"
    rows = [["`computer_name`", "Orion `computer_name` (short host name)", cell(has_host)],
            ["`serial_number` (or `device_serial_number`)", "the serial number of the Orion device table (the ticket links already use it)", cell(has_serial)],
            ["`computer_id`", "Orion `computer_id` (the Tanium ID; only in the Orion copies)", cell(has_cid)],
            ["`udid` and no other key", "no Orion column of this name: reach Orion through a table that also holds a serial number or host name", cell(udid_only)],
            ["a key of another system only (Entra, Intune, SCCM ids)", "no Orion column of this name", cell(other)],
            ["no device key (catalogs and aggregates)", "cannot be joined to a Mac", cell(none)]]
    assert len(direct) + len(udid_only) + len(other) + len(none) == n_all
    return md_table(["column name", "Orion column it can meet", "tables (count: names)"], rows, ["---", "---", "---"])


def families(c: pd.DataFrame) -> dict:
    """Column-name families (case-insensitive sets). Every claim is checked; the bullets and the table lists come from the sets."""
    S = {t: {x.lower() for x in g["column"]} for t, g in c.groupby("table", sort=False)}
    orion, jdev, japp = S["active_macs"], S["jamf_device_data"], S["jamf_applications"]
    six = {"serial_number", "last_logged_in_user", "application_name", "application_version", "report_date", "rank_id"}
    same_orion = sorted(t for t in S if S[t] == orion)
    sub_orion = sorted(t for t in S if S[t] < orion and len(S[t]) >= 30)
    sup_orion = sorted(t for t in S if S[t] > orion)
    same_jdev = sorted(t for t in S if S[t] == jdev)
    same_japp = sorted(t for t in S if S[t] == japp)
    same_six = sorted(t for t in S if S[t] == six)
    same_cmp = sorted(t for t in S if S[t] == S["mac_daily_application_info"])
    return dict(S=S, same_orion=same_orion, sub_orion=sub_orion, sup_orion=sup_orion, same_jdev=same_jdev, same_japp=same_japp, same_six=same_six, same_cmp=same_cmp)


def names(xs) -> str:
    return ", ".join(code(x) for x in xs)


def cost_table() -> str:
    log = pd.read_csv(OUT / "bq_query_log.csv", keep_default_na=False)
    run = log[(log["kind"] == "run") & (log["status"] == "done")].copy()
    run["billed_bytes"] = run["billed_bytes"].astype(float)
    rows = []
    for role in C.ROLE_ORDER:
        g = run[run["name"].str.startswith(f"j2_{role}_")]
        rows.append([C.ROLE_LABEL[role], "INFORMATION_SCHEMA TABLES, COLUMNS, COLUMN_FIELD_PATHS, TABLE_OPTIONS, PARTITIONS", len(g), f"{g['billed_bytes'].sum() / 1e6:,.1f} MB", f"${g['billed_bytes'].sum() / 2 ** 40 * 6.25:.4f}"])
    tot = run["billed_bytes"].sum()
    rows.append(["**total**", "", f"**{len(run)}**", f"**{tot / 1e6:,.1f} MB**", f"**${tot / 2 ** 40 * 6.25:.4f}**"])
    return md_table(["group", "what it read", "queries run", "billed", "cost"], rows, ["---", "---", "---:", "---:", "---:"])


def all_values() -> dict:
    t, c, f, k, s = load()
    v = {}
    fsets = flag_sets(f)
    firsts = {}
    v["GROUP_DM"] = group_table(C.ROLE_LABEL["device_management"], t, k, fsets, firsts)
    v["GROUP_ENG"] = group_table(C.ROLE_LABEL["mac_engineering"], t, k, fsets, firsts)
    v["GROUP_APP"] = group_table(C.ROLE_LABEL["mac_app_install"], t, k, fsets, firsts)
    v["SIGNALS"] = signals_table(f, t)
    v["COVERAGE"] = coverage_table(t)
    v["KEYS"] = keys_table(k, t)
    v["COST"] = cost_table()
    log = pd.read_csv(OUT / "bq_query_log.csv", keep_default_na=False)
    run = log[(log["kind"] == "run") & (log["status"] == "done")]
    billed = run["billed_bytes"].astype(float).sum()
    dry = log[log["kind"] == "dry"]
    not_run = log[log["status"].str.startswith("NOT RUN")]
    failed = dry[dry["status"].str.startswith("dry run failed")]
    ok_dry = dry[~dry["status"].str.startswith("dry run failed")]
    v["N_RUN"] = str(len(run))
    v["BILLED_MB"] = f"{billed / 1e6:,.0f} MB"
    v["COST_USD"] = f"${billed / 2 ** 40 * 6.25:.4f}"
    v["N_DRY_OK"] = str(len(ok_dry))
    v["N_DRY_FAILED"] = str(len(failed))
    st = log[(log["kind"] == "dry") & (log["name"].str.contains("_storage")) & (log["dry_run_bytes"] != "")]
    sb = float(st["dry_run_bytes"].astype(float).max()) if len(st) else 0.0
    v["STORAGE_GB"] = f"{sb / 1e9:,.1f} GB"
    v["STORAGE_USD"] = f"${sb / 2 ** 40 * 6.25:.3f}"
    # numbers of the tables
    v["N_TABLES"] = str(len(t))
    v["N_COLUMNS"] = f"{len(c):,}"
    v["N_DISTINCT"] = str(c["column"].nunique())
    for lab, key in (("DM", "device_management"), ("ENG", "mac_engineering"), ("APP", "mac_app_install")):
        g = t[t["group"] == C.ROLE_LABEL[key]]
        v[f"N_{lab}"] = str(len(g))
        v[f"COLS_{lab}"] = f"{int(g['columns'].sum()):,}"
        rows = pd.to_numeric(g["rows"], errors="coerce").sum()
        size = pd.to_numeric(g["size_bytes"], errors="coerce").sum()
        v[f"ROWS_{lab}"] = f"{rows:,.0f}"
        v[f"SIZE_{lab}"] = C.fmt_gb(size) if size else "n/a"
    # window classes
    wc = t["window_class"].value_counts().to_dict()
    for key in ("before", "inside", "could", "view", "empty"):
        v[f"W_{key.upper()}"] = str(wc.get(key, 0))
    # a rough estimate for the historical application table: rows of the history over rows of the daily table
    h = float(t[t["table"] == "mac_historical_application_info"]["rows"].iloc[0])
    d = float(t[t["table"] == "mac_daily_application_info"]["rows"].iloc[0])
    v["HIST_DAYS"] = f"{h / d:,.0f}"
    # counts per signal (distinct column names, strong / weak)
    ok = f[f["fit"] == "ok"]
    for sg in F.ORDER:
        g = ok[ok["signal"] == sg]
        v[f"STRONG_{sg.upper()}"] = str(g[g["strength"] == "strong"]["column"].nunique())
        v[f"WEAK_{sg.upper()}"] = str(g[g["strength"] == "weak"]["column"].nunique())
    # ---- families of column names (the Mac engineering and app-install datasets against Orion and the Jamf views)
    fm = families(c)
    S = fm["S"]
    v["FAM_ORION_SAME"] = names(fm["same_orion"])
    v["FAM_ORION_SUB"] = names(fm["sub_orion"])
    v["FAM_ORION_SUP"] = names(fm["sup_orion"])
    v["FAM_JDEV"] = names(fm["same_jdev"])
    v["FAM_JAPP"] = names(fm["same_japp"])
    v["FAM_SIX"] = names(fm["same_six"])
    v["FAM_CMP"] = names(fm["same_cmp"])
    v["N_FAM_SIX"] = str(len(fm["same_six"]))
    v["EXTRA_PERF_COLS"] = names(sorted(S["performance_data"] - S["active_macs"]))
    # ---- date and write-time facts
    eng = t[t["group"] == C.ROLE_LABEL["mac_engineering"]]
    eng_w = eng[eng["last_modified_utc"] != ""]
    v["ENG_LAST_WRITE_MAX"] = str(eng_w["last_modified_utc"].max())[:10]
    v["ENG_LAST_WRITE_MIN"] = str(eng_w["last_modified_utc"].min())[:10]
    v["ENG_CREATED_MIN"] = str(eng["created_utc"].min())[:10]
    for lab, key in (("DM", "device_management"), ("ENG", "mac_engineering"), ("APP", "mac_app_install")):
        g = t[t["group"] == C.ROLE_LABEL[key]]
        for ck in ("before", "inside", "could", "view", "empty"):
            v[f"W_{lab}_{ck.upper()}"] = str(int((g["window_class"] == ck).sum()))
    withcols = t[t["columns"] > 0]
    base = withcols[withcols["table_type"] != "VIEW"]
    v["N_BASE_WITH_COLS"] = str(len(base))
    v["N_ONE_ENTRY"] = str(int(((base["partition_entries"] == 1) & (base["entries_without_partition_id"] == 1)).sum()))
    nm = f[f["strength"].isin(["strong", "weak"])]
    v["N_FLAG_ROWS"] = str(len(nm))
    v["N_POOR"] = str(int((nm["fit"] == "poor").sum()))
    v["HIST_ROWS"] = f"{h:,.0f}"
    v["DAILY_ROWS"] = f"{d:,.0f}"
    # ---- more facts for the text
    dm = t[t["group"] == C.ROLE_LABEL["device_management"]]
    v["DM_CREATED_MIN"] = str(dm["created_utc"].min())[:7]
    v["DM_CREATED_MAX"] = str(dm["created_utc"].max())[:7]
    eng_cols = eng[eng["columns"] > 0]
    v["ENG_WRITTEN_ONCE"] = str(int((eng_cols["created_utc"] == eng_cols["last_modified_utc"]).sum()))
    v["N_ENG_COLS"] = str(len(eng_cols))
    b2 = pd.read_csv(ROOT_B2, keep_default_na=False)
    dd = {x.lower() for x in b2[b2["table"] == "device_daily_detail"]["column"]}
    v["ORION_READ"] = str(sum(1 for x in S["active_macs"] if x in dd))
    v["ORION_OTHER"] = str(len(S["active_macs"]) - int(v["ORION_READ"]))
    v["N_ORION_NAMES"] = str(len(S["active_macs"]))
    v["N_APP_LISTS"] = str(len(fm["same_six"]))
    # ---- checks: every claim of the template that depends on the files
    n_checks = [0]

    def need(cond, msg):
        n_checks[0] += 1
        if not cond:
            raise SystemExit("CHECK FAILED: " + msg)
    need(len(t) == 42 and (t.groupby("group").size().to_dict() == {C.ROLE_LABEL["device_management"]: 14, C.ROLE_LABEL["mac_engineering"]: 20, C.ROLE_LABEL["mac_app_install"]: 8}), "42 tables = 14 + 20 + 8")
    need(len(c) == 917, "917 columns")
    need(c["column"].nunique() == 309, "309 distinct column names")
    need(int((t["partitioned"] == "yes").sum()) == 0, "no partitioned table")
    need(set(t[t["columns"] == 0]["table"]) == {"mac_os_adoption", "testing_table_1"}, "the two tables without columns")
    need(set(t[t["window_class"] == "could"]["table"]) == {"first_seen_test", "mac_compliance_trends", "mac_daily_application_info", "mac_historical_application_info", "slack_4_48_95"}, "the five tables that could cover the window")
    need(set(t[t["window_class"] == "inside"]["table"]) == {"mac_application_reporting", "mac_hitorical_application_info"}, "the two tables written inside the window")
    for sg in ("crash", "filevault"):
        need(ok[ok["signal"] == sg].empty, f"no {sg} column by name")
    for sg in ("panic", "disk", "thermal"):
        need(ok[(ok["signal"] == sg) & (ok["strength"] == "strong")].empty, f"no strong {sg} column")
    need(set(ok[(ok["signal"] == "battery")]["column"]) == {"battery_capacity", "battery_condition", "battery_cycle_count"}, "3 battery columns")
    need({"mdm_capable", "user_approved_mdm", "mdm_profile_expiration", "supervised", "declarative_device_management"} <= set(ok[ok["signal"] == "mdm"]["column"]), "MDM columns")
    need(set(f[f["column"] == "mdm_capable"]["table"]) == {"mac_application_reporting"}, "mdm_capable only in mac_application_reporting")
    need(set(f[f["column"] == "last_enrollment"]["table"]) == {"jamf_device_data", "full_outer_join", "jamf_data_lake", "jamf_data_lookup"}, "last_enrollment tables")
    need(fm["same_orion"] == ["active_macs", "daily_device_detail", "testing_2"], "three tables with the 57 Orion device names")
    need(fm["sub_orion"] == ["testing_table"] and fm["sup_orion"] == ["full_outer_join", "performance_data"], "testing_table subset; performance_data and full_outer_join supersets")
    need(S["full_outer_join"] == S["jamf_device_data"] | S["active_macs"] | {"computer_name_1", "serial_number_1", "load_date_1"}, "full_outer_join = Jamf device + Orion device names, 3 renamed")
    need(S["performance_data"] - S["active_macs"] == {"performance_overall_score", "avg_memory_utilization", "avg_cpu_kernel_utilization", "avg_cpu_utilization"}, "performance_data adds 4 names")
    need(fm["same_jdev"] == ["jamf_data_lake", "jamf_data_lookup", "jamf_device_data"], "Jamf device names in three tables")
    need(fm["same_japp"] == ["jamf_applications", "jamf_data_mar26", "jamf_software_data_catalog"], "Jamf application names in three tables")
    need(fm["same_six"] == ["Slack_Info1", "slack_0220", "slack_4_48_95", "slack_info", "slack_info2"], "five application-version lists")
    need(set(S["slack_info"]) == set(S["slack_0220"]) and S["slack_info"] == {"serial_number", "last_logged_in_user", "application_name", "application_version", "report_date", "rank_id"}, "six names")
    need(S["Slack_Info"] == {"serial_number", "last_logged_in_user", "operating_system", "application_name", "application_version", "load_date"}, "Slack_Info variant")
    need(fm["same_cmp"] == ["mac_daily_application_info", "mac_historical_application_info", "mac_hitorical_application_info"], "three 22-name application tables")
    need({"event_category", "event_evidence", "start_time_utc", "end_time_utc"} <= S["daily_event_details"] and {"performance_key", "performance_value", "health_status"} <= S["daily_performance_detail"]
         and {"application_name", "metric_name", "metric_value"} <= S["app_performance"] and S["cpu_events"] == {"serial_number", "cpu", "event_category", "event_evidence"}, "event, performance, application and CPU event tables")
    need(v["ENG_WRITTEN_ONCE"] == v["N_ENG_COLS"] == "18", "the 18 Mac engineering tables with columns were written once (created = last written)")
    need(v["ORION_READ"] == "45" and v["ORION_OTHER"] == "12" and v["N_ORION_NAMES"] == "57", "57 Orion device names: 45 read as fields, 12 keys and stamps")
    need({"operating_system_version", "operating_system_build", "processor_type", "total_number_of_cores", "processor_speed_mhz", "total_ram_mb", "battery_cycle_count", "battery_condition", "battery_capacity",
          "free_disk_space_mb", "drive_capacity_mb", "managed", "last_check_in", "last_inventory_update", "last_enrollment"} <= S["jamf_device_data"], "the 15 Jamf fields of the inventory snapshots are in jamf_device_data")
    need(int(v["N_ONE_ENTRY"]) == 26 and int(v["N_BASE_WITH_COLS"]) == 26, "26 base tables with columns, each with one partition entry and no partition id")
    v["N_CHECKS"] = str(n_checks[0])
    return v


if __name__ == "__main__":
    vals = all_values()
    print(f"{len(vals)} values built; checks passed")
