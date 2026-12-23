#!/usr/bin/env python3
"""Prompt D3 step 4: write the decision for every Orion column of docs/COLUMN_LEDGER.csv that was marked 'no', 'only for some PCs or days'
or 'only summarised' (and a one-line status for the 'yes' rows) into new columns of the ledger:
  d3_prompt, d3_decision, d3_query, d3_output_columns, d3_how, d3_reason
Decisions: pulled / pulled (partial) / waiting (phase B) / waiting (disk) / deferred / key kept / left out / already pulled (before D3).
Statuses come from runs/2026-10-24_D3/state_bq_D3.json (done/<query>) and plan.csv, so the script can be re-run after every change.
The original file is copied once to runs/2026-10-24_D3/COLUMN_LEDGER_before_D3.csv. Prints rows that have no decision (must be 0)."""
import fnmatch
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_specs import SPECS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
LEDGER = ROOT / "docs" / "COLUMN_LEDGER.csv"
BACKUP = RUN / "COLUMN_LEDGER_before_D3.csv"
GB = 1e9
PROMPT = "Prompt D3"

state = json.loads((RUN / "state_bq_D3.json").read_text())
DONE = state.get("done", {})
APPROVED = set(json.loads((RUN / "approvals_D3.json").read_text())) if (RUN / "approvals_D3.json").exists() else set()
plan = pd.read_csv(RUN / "plan.csv", dtype=str, keep_default_na=False).set_index("query")
colb = pd.read_csv(RUN / "column_bytes.csv")
COLGB = {(r.table, r.column): r.bytes / GB for r in colb.itertuples()}
DOMD = RUN / "domains"


def qstatus(q):
    """-> (decision, note)"""
    d = DONE.get(q) or {}
    p = plan.loc[q] if q in plan.index else None
    scan = f"scan {float(p.scan_gb):,.0f} GB, ${float(p.cost_usd):.2f}" if p is not None and p.scan_gb != "" else ""
    if d.get("complete"):
        return "pulled", f"complete: {int(d.get('rows_kept', 0)):,} rows, {len(d.get('weeks', []))} weeks, {float(d.get('gz_bytes', 0)) / GB:.2f} GB gz"
    if d.get("partial") or d.get("stopped"):
        wk = d.get("weeks", [])
        return "pulled (partial)", (f"PARTIAL: {len(wk)} weeks ({wk[-1] if wk else '-'} to {wk[0] if wk else '-'}), {int(d.get('rows_kept', 0)):,} rows; "
                                    f"{d.get('stopped') or ''}")
    if d.get("skipped"):
        sk = str(d["skipped"])
        if sk.startswith("deferred"):
            return "deferred", f"{sk}; {scan}"
        room = f"; room {d['room_gb']} GB, needs {d['needed_gb']} GB at the check of {str(d.get('checked', ''))[:16]}" if d.get("room_gb") is not None else ""
        appr = "; approved by the user on 25 Oct" if q in APPROVED else ""
        return "waiting (disk)", f"{'' if sk.startswith('waiting') else 'not run: '}{sk}; {scan}{room}{appr}"
    if d.get("failed"):
        return "waiting (disk)", f"failed: {d['failed'][:120]}"
    if p is not None and p.phase == "B":
        return "waiting (phase B)", f"{scan}; needs the user's approval"
    return "waiting (disk)", "not run yet"


def jl(name, default=None):
    f = DOMD / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else (default or [])


# ---- how a source column appears in a query's output: (numbers, categories, timestamps)
RAW1 = ("value as stored (one row per PC and prediction day)", "value as stored (flags as 0/1)", "days between this date and prediction_date, or lag in days")
Q = {
    "d3_pred_storage": RAW1, "d3_pred_stability": RAW1, "d3_pred_slowness": RAW1,
    "d3_remediation": ("value as stored (one row per remediation action run)", "value as stored", "seconds between dispatch and completion; days between run_date and load_date"),
    "d3_tanium_targets": ("value as stored (one row per target PC and day)",) * 3,
    "d3_stability_tanium_targets": ("value as stored (one row per target PC and day)",) * 3,
    "d3_slowness_tanium_targets": ("value as stored (one row per target PC and day)",) * 3,
    "d3_gpu": ("max and mean per PC-day over the PC's GPUs (sample_count: sum and max)", "value (gpu_name) and counts of GPUs / names per PC-day",
               "number of distinct sampling periods per PC-day (raw time not kept)"),
    "d3_disk_latency": ("max and mean per PC-day over the PC's disks, one pair per metric type (read / write x avg / max)",
                        "one column pair per metric_type value; disks = count of distinct disks", "-"),
    "d3_intune": ("min, max and mean per PC-day over the PC's certificates", "one count per value (status, store location, store name, private key)",
                  "days to expiry (minimum) and certificate age in days (maximum); raw time not kept"),
    "d3_user_profile": ("max, mean and sum per PC-day over the PC's profiles (+ number of profiles)", "-", "-"),
    "d3_users_all": ("-", "one row per PC, ISO week and user with the number of days seen (all users, not only the top one)", "-"),
    "d3_netadapter": ("-", "one count per manufacturer family per PC-day (80 spellings grouped into 17 families + other + missing)", "-"),
    "d3_perf_extra": ("max per PC-day (the table has one row per PC and day)", "-", "-"),
    "d3_device_extra": ("max per PC-day (one row per PC and day)", "value per PC-day (non-empty, lower-cased, first 80 characters)",
                        "days since the timestamp (minimum over the day's rows); raw time not kept"),
    "d3_app_perf": ("rows, max and mean per PC-day and metric over all applications (crashes also sum)",
                    "metric_name -> one block per metric (crashes, CPU, memory) + count of rows of any other metric", "-"),
    "d3_app_perf_by_app": ("value per PC-day for each of the top applications and metric", "application_name -> one column per top application (>= 3% of rows) and metric",
                           "-"),
    "d3_perf_category": ("score and weight per PC-day for each of the 11 categories", "health_status -> 0 good, 1 fair, 2 poor, 3 very poor, one column per category",
                         "-"),
    "d3_events": ("-", "one count per category per PC-day (11 categories + no results + other); text and times not kept", "events per PC-day (ev_rows)"),
    "d3_drivers": ("-", "one row per PC, first-seen day, class and provider: baseline on the PC's first day, then changes", "driver age in days at first sight (min, max)"),
    "d3_installed_vendor": ("-", "one count per vendor (15 vendors) per PC-day + vendors count", "-"),
    "d3_system_events": ("-", "one count per level per PC-day (all logs, System, Storage) + number of logs + one count per event id (25 numeric ids, none, '[no results]', other)",
                         "events per PC-day (sys_rows)"),
}
KIND_IDX = {"numeric measure": 0, "category or flag": 1, "timestamp": 2, "free text": 1, "identifier or address": 1, "other": 1}
KEYS = {"computer_name": "key: computer_name (lower-cased) and host (short name) on every output row",
        "computer_id": "key: computer_id on every output row (the table's own column, or the device_daily_detail map for tables over 1 billion rows)",
        "serial_number": "key: serial (lower-cased) on the output rows where the table has it",
        "load_date": "day key: one output row per PC and day", "prediction_date": "day key", "run_date": "day key"}
HOW_COL = {
    ("storage_predictions_daily", "storage_reasons"): "short code list -> one 0/1 flag per code (" + ", ".join(jl("pred_codes_storage")) + ") + number of codes",
    ("stability_predictions_daily", "risk_reasons"): "short code list -> one 0/1 flag per code (" + ", ".join(jl("pred_codes_stability")) + ") + number of codes",
    ("slowness_predictions_daily", "risk_reasons"): "short code list -> one 0/1 flag per code (" + ", ".join(jl("pred_codes_slowness")) + ") + number of codes",
    ("stability_predictions_daily", "context_json"): f"JSON of flat raw readings -> {len(jl('ctx_numeric_stability'))} numeric columns ctx_<key> (values, one boolean as 0/1)",
    ("slowness_predictions_daily", "context_json"): f"JSON of flat raw readings -> {len(jl('ctx_numeric_slowness'))} numeric columns ctx_<key> (values, one boolean as 0/1)",
    ("remediation_action_log", "precondition_detail"): "first 200 characters (short message templates, see dom_remediation_templates)",
    ("remediation_action_log", "error"): "first 200 characters (short message templates, see dom_remediation_templates)",
    ("device_daily_detail", "custom_tags"): "value, first 400 characters (named exception of the rule)",
    ("device_daily_detail", "ad_primary_user"): "value (named exception of the rule)",
    ("device_daily_detail", "network_gateway"): "value (named exception of the rule)",
    ("device_daily_detail", "last_logged_in_user"): "every distinct user per PC and ISO week with days seen (d3_users_all); the top user per week was pulled before",
    ("device_drivers_daily_detail", "driver_name"): "count of distinct driver names per class and provider (n_drivers); the names are not kept (top-100 name flags exist from Prompt 11c; 175 GB column)",
    ("device_drivers_daily_detail", "driver_version"): "count of versions per class and provider (n_versions); the strings are not kept",
    ("remediation_action_log", "dispatched_ts"): "not kept as a time: duration_s = completed_ts - dispatched_ts",
    ("remediation_action_log", "completed_ts"): "not kept as a time: duration_s = completed_ts - dispatched_ts",
    ("remediation_action_log", "load_date"): "days between run_date and load_date (load_lag_days)",
    ("storage_predictions_daily", "load_date"): "days between prediction_date and load_date (load_lag_days)",
    ("stability_predictions_daily", "load_date"): "days between prediction_date and load_date (load_lag_days)",
    ("slowness_predictions_daily", "load_date"): "days between prediction_date and load_date (load_lag_days)",
}
PIPE_TS = {"dataproc_processed_ts", "tanium_collected_ts"}
KEY_OUT = {"computer_name": "computer_name;host", "computer_id": "computer_id", "serial_number": "serial", "load_date": "day", "prediction_date": "day", "run_date": "day"}
_REASON = {"d3_pred_storage": "storage_reasons", "d3_pred_stability": "risk_reasons", "d3_pred_slowness": "risk_reasons"}
OUT_PAT = {}
for _q in ("d3_pred_storage", "d3_pred_stability", "d3_pred_slowness"):
    OUT_PAT[(_q, _REASON[_q])] = ["reason_*"]
    OUT_PAT[(_q, "first_flagged_date")] = ["days_since_first_flagged"]
    OUT_PAT[(_q, "source_data_date")] = ["source_lag_days"]
    OUT_PAT[(_q, "load_date")] = ["load_lag_days"]
    OUT_PAT[(_q, "context_json")] = ["ctx_*"]
OUT_PAT.update({
    ("d3_pred_storage", "smart_first_seen_in_window"): ["days_since_smart_first_seen"], ("d3_pred_storage", "disk_last_seen"): ["days_since_disk_last_seen"],
    ("d3_remediation", "dispatched_ts"): ["duration_s"], ("d3_remediation", "completed_ts"): ["duration_s"], ("d3_remediation", "load_date"): ["load_lag_days"],
    ("d3_gpu", "gpu_index"): ["gpus"], ("d3_gpu", "time_period_start"): ["periods"], ("d3_gpu", "gpu_name"): ["gpu_name", "gpu_names"],
    ("d3_disk_latency", "metric_type"): ["lat_*"], ("d3_disk_latency", "latency_ms"): ["lat_*"], ("d3_disk_latency", "disk"): ["disks"],
    ("d3_intune", "status"): ["status_*"], ("d3_intune", "store_location"): ["store_location_*"], ("d3_intune", "store_name"): ["store_name_*"],
    ("d3_intune", "has_private_key"): ["has_private_key_*"], ("d3_intune", "not_before"): ["cert_age_days_max"], ("d3_intune", "not_after"): ["cert_expires_in_days_min"],
    ("d3_users_all", "last_logged_in_user"): ["user", "days"], ("d3_netadapter", "adapter_manufacturer"): ["man_*", "adapters"],
    ("d3_device_extra", "device_last_online_ts"): ["last_online_days_ago"], ("d3_device_extra", "device_last_reboot_ts"): ["last_reboot_days_ago"],
    ("d3_device_extra", "os_install_date"): ["os_install_days_ago"], ("d3_device_extra", "device_first_seen_ts"): ["first_seen_days_ago"],
    ("d3_device_extra", "bios_release_date"): ["bios_release_days_ago"], ("d3_device_extra", "last_managed_reboot_triggered_ts"): ["managed_reboot_days_ago"],
    ("d3_app_perf", "metric_name"): ["app_*"], ("d3_app_perf", "metric_value"): ["app_*"],
    ("d3_app_perf_by_app", "application_name"): ["app_*"], ("d3_app_perf_by_app", "metric_name"): ["app_*"], ("d3_app_perf_by_app", "metric_value"): ["app_*"],
    ("d3_perf_category", "performance_key"): ["cat_*"], ("d3_perf_category", "performance_value"): ["cat_*_score", "cat_*_weight", "cat_lookback_seconds"],
    ("d3_perf_category", "health_status"): ["cat_*_status"], ("d3_events", "event_category"): ["ev_*"],
    ("d3_drivers", "driver_class"): ["driver_class"], ("d3_drivers", "driver_provider"): ["driver_provider"], ("d3_drivers", "driver_name"): ["n_drivers"],
    ("d3_drivers", "driver_version"): ["n_versions"], ("d3_drivers", "driver_date"): ["driver_age_days_*"],
    ("d3_installed_vendor", "application_vendor"): ["vendor_*", "app_rows*", "vendors"],
    ("d3_system_events", "log_name"): ["system_*", "storage_*", "logs"], ("d3_system_events", "level"): ["all_*", "system_*", "storage_*"],
    ("d3_system_events", "time_created"): ["sys_rows"], ("d3_events", "start_time_utc"): ["ev_rows"],
    ("d3_system_events", "event_id"): ["evid_*"],
})


def lag_text():
    n_coll, n_proc, rows = [], [], 0
    f = DOMD / "chk_ts_lag_raw.json"
    if f.exists():
        d = pd.DataFrame(json.loads(f.read_text()))
        for c in ("lag_collected", "lag_processed", "n"):
            d[c] = d[c].astype(float)
        for t, g in d.groupby("t"):
            tot = g.n.sum()
            rows += tot
            n_coll.append(g[g.lag_collected == 0].n.sum() / tot)
            n_proc.append(g[g.lag_processed == 0].n.sum() / tot)
    f = DOMD / "chk_ts_lag_small_raw.json"
    if f.exists():
        d = pd.DataFrame(json.loads(f.read_text()))
        for c in ("n", "collected_same_day", "processed_same_day"):
            d[c] = d[c].astype(float)
        rows += d.n.sum()
        n_coll += list(d.collected_same_day / d.n)
        n_proc += list(d.processed_same_day / d.n)
    k = len(n_coll)
    rng = lambda v: (f"{100 * min(v):.1f}%" if max(v) - min(v) < 0.0005 else f"{100 * min(v):.1f}-{100 * max(v):.1f}%") if v else ""
    return (f"pipeline timestamp that only repeats the load date: checked on {k} tables ({rows / 1e9:.2f} billion rows): tanium_collected_ts is on the load day in "
            f"{rng(n_coll)} of rows, dataproc_processed_ts in {rng(n_proc)} (the rest one or two days later)"
            if k else "pipeline timestamp that repeats the load date")


LEFT_COL = {
    ("*", "domain"): "the AD domain (user rule: left out)",
    ("*", "target_id"): "identifier of the action target (user rule: identifiers left out); the PC is keyed by computer_name / serial",
    ("remediation_action_log", "target_key"): "identifier of the action target (user rule); the PC is keyed by computer_name / computer_id / serial",
    ("remediation_action_log", "user_context"): "user data (the account the cleanup ran under): prose / user data left out",
    ("remediation_action_log", "target_results"): "free-text / JSON results of the cleanup targets (prose); freed_mb and disk before / after carry the numbers",
    ("remediation_action_log", "raw_result"): "raw JSON text of the action result (prose); its numbers are the numeric columns",
    ("device_daily_detail", "device_ipv4_address"): "IP address (user rule: addresses left out)",
    ("device_daily_detail", "network_dns_server"): "IP address (user rule)",
    ("device_daily_detail", "fqdn"): "host name identifier (user rule); computer_name and host are kept",
    ("device_drivers_daily_detail", "hardware_id"): "identifier (user rule)",
    ("device_drivers_daily_detail", "driver_id"): "identifier (user rule)",
    ("network_adapter_daily_detail", "mac_address"): "address (user rule)",
    ("dhcp_interface_daily_detail", "ip_address"): "IP address (user rule)",
    ("dhcp_interface_daily_detail", "dhcp_server"): "address of the DHCP server (user rule)",
    ("wireless_network_daily_detail", "ip_address"): "IP address (user rule)",
    ("user_profile_daily_detail", "profile_identifier"): "user profile identifier = account name / SID (identifier and user data)",
    ("intune_mdm_certificate_status_daily_detail", "cert_user"): "account name of the certificate owner (identifier / user data)",
    ("intune_mdm_certificate_status_daily_detail", "subject"): "certificate subject text (identifier)",
    ("intune_mdm_certificate_status_daily_detail", "issuer"): "certificate issuer text (identifier)",
    ("intune_mdm_certificate_status_daily_detail", "thumbprint"): "certificate thumbprint (identifier)",
    ("event_details_daily_log", "event_evidence"): "free text evidence strings (prose, 280 GB column)",
    ("event_details_daily_log", "start_time_utc"): "timestamp: events per PC-day (ev_rows) are kept instead; the raw times were not scanned (108 GB per column)",
    ("event_details_daily_log", "end_time_utc"): "timestamp: events per PC-day (ev_rows) are kept instead; the raw times were not scanned (107 GB per column)",
    ("system_events_daily_log", "message"): "free-text message (prose, 893 GB column)",
    ("system_events_daily_log", "source"): "event provider names: very many values (378 GB column), no one-count-per-value list is possible; the level counts carry the severity",
    ("system_events_daily_log", "time_created"): "timestamp: events per PC-day (sys_rows) are kept instead; the raw times were not scanned (288 GB column)",
    ("gpu_utilization_daily_detail", "time_period_end"): "timestamp: the end of the window whose start is counted (periods per PC-day); raw time not kept",
    ("installed_application_daily_detail", "application_version"): "version strings, one per application (289 GB column, thousands of values); application presence is in the top-100 flags of Prompt 11c",
    ("installed_application_daily_detail", "application_name"): "top-100 name flags exist (Prompt 11c); a full one-count-per-name pivot needs a 632 GB column scan and has no list of names (403 in the 10,000-row sample)",
}
TABLE_LEFT = "table not pulled: the only columns left are the key (computer_id), the two pipeline timestamps and address columns"


def decide(r, qs_by_col, tables_with_spec):
    t, c, kind = r["table"], r["column"], r["kind"]
    qs = qs_by_col.get((t, c), [])
    if qs:
        sts = [qstatus(q) for q in qs]
        decs = {s[0] for s in sts}
        worst = "waiting (disk)" if "waiting (disk)" in decs else "waiting (phase B)" if "waiting (phase B)" in decs else \
            "pulled (partial)" if "pulled (partial)" in decs else "deferred" if decs == {"deferred"} else "pulled"
        note = "; ".join(f"{q}: {s[1]}" for q, s in zip(qs, sts))
        if c in KEYS and (t, c) not in HOW_COL:
            dec = "key kept" if worst == "pulled" else worst
            return dec, ", ".join(qs), KEYS[c], f"join key / day key; {note}"
        how = HOW_COL.get((t, c))
        if how is None:
            i = KIND_IDX.get(kind, 1)
            how = "; ".join(f"{q}: {Q[q][i]}" for q in qs if q in Q)
        why = "; ".join(SPECS[q]["purpose"] for q in qs)
        return worst, ", ".join(qs), how, f"{why} [{note}]"
    # not read by any query
    if t not in tables_with_spec:
        if c == "computer_id":
            return "left out", "", "-", f"{TABLE_LEFT}; computer_id of this table is the same key as in device_daily_detail"
        if c in PIPE_TS:
            return "left out", "", "-", lag_text()
        return "left out", "", "-", f"{TABLE_LEFT}: {LEFT_COL.get((t, c), kind)}"
    if c in PIPE_TS:
        return "left out", "", "-", lag_text()
    for key in ((t, c), ("*", c)):
        if key in LEFT_COL:
            return "left out", "", "-", LEFT_COL[key]
    return "", "", "", ""


def main():
    L = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
    if not BACKUP.exists():
        shutil.copy(LEDGER, BACKUP)
        L0 = L
    else:
        L0 = pd.read_csv(BACKUP, dtype=str, keep_default_na=False)
        L = L0.copy()
    qs_by_col, tables_with_spec = {}, set()
    for q, s in SPECS.items():
        if s["kind"] == "domain":
            continue
        tables_with_spec.add(s["table"])
        for c in s["src_cols"]:
            qs_by_col.setdefault((s["table"], c), []).append(q)
    outcols = {q: str(r.get("output_columns", "")).split(";") for q, r in plan.iterrows() if str(r.get("output_columns", ""))}
    new = {k: [] for k in ("d3_prompt", "d3_decision", "d3_query", "d3_output_columns", "d3_how", "d3_reason")}
    undecided = []
    for r in L.to_dict("records"):
        if r["source"].startswith("ServiceNow"):
            dec, q, how, why = ("already pulled (before D3)", "snow_history_2, snow_repull_D3", "same fields, one row per ticket",
                                "D3 adds the tickets of 1 Feb-31 May 2026 and a whole-day re-pull of 23 Oct; same columns as before")
        elif r["pulled"] == "yes":
            dec, q, how, why = "already pulled (before D3)", "", "", ""
        else:
            dec, q, how, why = decide(r, qs_by_col, tables_with_spec)
            if not dec:
                undecided.append((r["table"], r["column"], r["kind"]))
        oc = ""
        if q:
            names = []
            col = r["column"]
            for qq in q.split(", "):
                if col in KEY_OUT and (r["table"], col) not in HOW_COL and dec in ("key kept", "waiting (phase B)", "waiting (disk)", "deferred") and not OUT_PAT.get((qq, col)):
                    names += [KEY_OUT[col]]
                    continue
                pats = OUT_PAT.get((qq, col))
                outs = outcols.get(qq, [])
                if pats:
                    names += [o for o in outs if any(fnmatch.fnmatch(o, p) for p in pats)]
                else:
                    names += [o for o in outs if col in o][:12]
            oc = ";".join(dict.fromkeys(names))
        for k, v in zip(new, (PROMPT, dec, q, oc, how, why)):
            new[k].append(v)
    for k, v in new.items():
        L[k] = v
    L.to_csv(LEDGER, index=False)
    ne = L[(L.source.str.startswith("Orion")) & (L.pulled != "yes")]
    print("Orion rows not 'yes':", len(ne))
    print(ne.d3_decision.value_counts().to_string())
    print("rows without a decision:", len(undecided))
    for u in undecided:
        print("  UNDECIDED", u)


if __name__ == "__main__":
    main()
