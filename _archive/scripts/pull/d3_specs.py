"""Prompt D3 - the query specs (steps 3-5). Every spec: SQL, output columns, source columns used, output table / pull folder,
expected rows and columns for the size model. Domain lists (pivot values) come from runs/2026-10-24_D3/domains/*.json
(written by the small domain queries) when present, else a provisional list (the scan cost does not depend on the list).
Summaries follow the D3 rule: numbers max and mean (max only where a table has one row per PC and day), categories the value
or one count per value, timestamps days-since or a count per day (never raw time). Keys kept: computer_name, host,
computer_id, serial (where the table has it)."""

import json
import re
from pathlib import Path

from d3_env import B, D0, D1, K, SRC  # noqa: F401

from orion_ew.data import ingest as I

MISSING = sorted(I._MISSING)
MISSING_SQL = ", ".join("'" + m + "'" for m in MISSING)
WS = " \\t\\r\\n"
_T = f"TRIM(v, '{WS}')"
_S = f"LOWER(TRIM(v, '{WS}'))"
_NUMRE = "r'\\d+(?:\\.\\d+)?'"
# ingest.parse_value as a SQL function (same text as scripts/pull/fleet_history.py PV)
PV = f"""
CREATE TEMP FUNCTION pv(v STRING) RETURNS FLOAT64 AS (
  CASE
    WHEN v IS NULL THEN NULL
    WHEN {_S} IN ({MISSING_SQL}) OR STARTS_WITH({_S}, 'not available') OR STRPOS({_S}, 'error') > 0 THEN NULL
    WHEN STARTS_WITH({_S}, 'less than') THEN SAFE_CAST(REGEXP_EXTRACT({_T}, {_NUMRE}) AS FLOAT64) / 2
    WHEN REGEXP_CONTAINS({_T}, r'^\\d+(?:\\.\\d+)?\\s*-\\s*\\d+(?:\\.\\d+)?$')
      THEN (SAFE_CAST(REGEXP_EXTRACT({_T}, r'^(\\d+(?:\\.\\d+)?)\\s*-') AS FLOAT64)
            + SAFE_CAST(REGEXP_EXTRACT({_T}, r'-\\s*(\\d+(?:\\.\\d+)?)$') AS FLOAT64)) / 2
    ELSE SAFE_CAST(REGEXP_EXTRACT({_T}, {_NUMRE}) AS FLOAT64) END);
"""
# date part of a text timestamp / date: ISO 'YYYY-MM-DD...', 'YYYYMMDD...', 'MM/DD/YYYY ...'; anything else -> NULL
PDATE = """
CREATE TEMP FUNCTION pdate(s STRING) RETURNS DATE AS (
  CASE WHEN s IS NULL THEN NULL ELSE COALESCE(
    SAFE_CAST(SUBSTR(TRIM(s), 1, 10) AS DATE),                                             -- 2026-10-23 [ 14:22:11]
    DATE(SAFE.PARSE_TIMESTAMP('%a, %d %b %Y %H:%M:%S %z', TRIM(s))),                        -- Fri, 23 Oct 2026 14:22:11 +0000 (RFC 2822)
    SAFE.PARSE_DATE('%m/%d/%Y', SPLIT(TRIM(s), ' ')[SAFE_OFFSET(0)]),                       -- 3/4/2019 [ 14:22:11]
    SAFE.PARSE_DATE('%Y%m%d', SUBSTR(TRIM(s), 1, 8))) END);                                 -- 20190314000000.000000+000
"""
DAYD = "PARSE_DATE('%Y-%m-%d', d)"
WHERE = (f"computer_name IS NOT NULL AND TRIM(computer_name) != '' AND LENGTH(SUBSTR(load_date, 1, 10)) = 10 "
         f"AND SUBSTR(load_date, 1, 10) BETWEEN '{D0}' AND '{D1}'")
KEYS_R = "LOWER(TRIM(computer_name)) AS n, SUBSTR(load_date, 1, 10) AS d"
OUT_KEYS = ("n AS computer_name, LOWER(SPLIT(n, '.')[OFFSET(0)]) AS host, d AS day, "
            "FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', d)) AS wk")
ORDER_PCDAY = "ORDER BY wk DESC, computer_name, day"
KM = (f"km AS (SELECT LOWER(TRIM(computer_name)) AS n, MAX(computer_id) AS computer_id, MAX(LOWER(TRIM(serial_number))) AS serial "
      f"FROM `{SRC}.device_daily_detail` WHERE computer_name IS NOT NULL GROUP BY n)")
P_CORE = 85_900_000          # PC-days of the fleet store (85.25 M to 21 Oct) + 2 days; upper bound for any per-PC-day table
DOM_DIR = K.RUN / "domains"


def slug(v, n=28):
    return re.sub(r"[^a-z0-9]+", "_", str(v).lower()).strip("_")[:n] or "x"


def dom(name, default):
    p = DOM_DIR / f"{name}.json"
    if p.exists():
        v = json.loads(p.read_text())
        return v if v else default
    return default


def sq(v):
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'") + "'"


def catv(c, n=80):
    return f"MAX(SUBSTR(NULLIF(LOWER(TRIM({c})), ''), 1, {n}))"


def dsince(c):
    return f"MIN(DATE_DIFF({DAYD}, pdate({c}), DAY))"


SPECS = {}


def add(name, **kw):
    kw.setdefault("phase_hint", "")
    kw.setdefault("src_cols", [])
    kw.setdefault("est_rows", P_CORE)
    kw["name"] = name
    SPECS[name] = kw


def cols_of(items):
    """items: list of (alias, kind) -> outputs."""
    return items


# ---------------------------------------------------------------------------------------------------------------- 0 / domain
def domain_specs():
    t = f"`{SRC}."
    add("dom_disk_latency_metric_type", kind="domain", table="device_disk_latency_daily_detail", src_cols=["metric_type"],
        sql=f"SELECT LOWER(TRIM(metric_type)) AS v, COUNT(*) AS n FROM {t}device_disk_latency_daily_detail` GROUP BY v ORDER BY n DESC LIMIT 60",
        purpose="values of metric_type (pivot list for disk latency)")
    add("dom_netadapter_manufacturer", kind="domain", table="network_adapter_daily_detail", src_cols=["adapter_manufacturer"],
        sql=f"SELECT LOWER(TRIM(adapter_manufacturer)) AS v, COUNT(*) AS n FROM {t}network_adapter_daily_detail` GROUP BY v ORDER BY n DESC LIMIT 80",
        purpose="values of adapter_manufacturer (pivot list)")
    add("dom_intune_values", kind="domain", table="intune_mdm_certificate_status_daily_detail",
        src_cols=["status", "store_location", "store_name", "has_private_key"],
        sql=" UNION ALL ".join(
            f"SELECT {sq(c)} AS c, LOWER(TRIM({c})) AS v, COUNT(*) AS n FROM {t}intune_mdm_certificate_status_daily_detail` GROUP BY v"
            for c in ("status", "store_location", "store_name", "has_private_key")),
        purpose="values of the four category columns of the certificate table")
    add("dom_pred_reasons", kind="domain", table="storage/stability/slowness_predictions_daily",
        src_cols=["storage_reasons", "risk_reasons"],
        sql=" UNION ALL ".join(
            f"(SELECT {sq(tb)} AS c, {col} AS v, COUNT(*) AS n FROM {t}{tb}` GROUP BY v ORDER BY n DESC LIMIT 300)"
            for tb, col in (("storage_predictions_daily", "storage_reasons"), ("stability_predictions_daily", "risk_reasons"),
                            ("slowness_predictions_daily", "risk_reasons"))),
        purpose="the distinct reason strings (format of the short code lists) -> flags")
    for tb in ("stability", "slowness"):
        add(f"dom_context_keys_{tb}", kind="domain", table=f"{tb}_predictions_daily", src_cols=["context_json"],
            sql=f"SELECT k AS v, COUNT(*) AS n FROM {t}{tb}_predictions_daily`, UNNEST(JSON_KEYS(SAFE.PARSE_JSON(context_json), 3)) AS k "
                f"GROUP BY k ORDER BY n DESC LIMIT 300",
            purpose=f"what context_json of the {tb} predictions holds (key paths; no values)")
    add("dom_app_names", kind="domain", table="application_performance_daily_summary", src_cols=["application_name"],
        sql=(f"WITH c AS (SELECT LOWER(TRIM(application_name)) AS v, COUNT(*) AS n FROM {t}application_performance_daily_summary` GROUP BY v) "
             "SELECT v, n FROM (SELECT v, n FROM c ORDER BY n DESC LIMIT 150) "
             "UNION ALL SELECT '__distinct_names__', COUNT(*) FROM c UNION ALL SELECT '__rows__', SUM(n) FROM c"),
        purpose="how many application names exist and how concentrated they are (is a per-application pivot possible?)")
    add("dom_remediation_templates", kind="domain", table="remediation_action_log",
        src_cols=["precondition_detail", "error", "action", "status", "remediation_tag", "os"],
        sql=" UNION ALL ".join(
            [f"(SELECT {sq(c)} AS c, REGEXP_REPLACE(IFNULL(CAST({c} AS STRING), ''), r'[0-9]+', 'N') AS v, COUNT(*) AS n "
             f"FROM {t}remediation_action_log` GROUP BY v ORDER BY n DESC LIMIT 40)" for c in ("precondition_detail", "error")] +
            [f"(SELECT {sq(c)} AS c, LOWER(TRIM({c})) AS v, COUNT(*) AS n FROM {t}remediation_action_log` GROUP BY v ORDER BY n DESC LIMIT 40)"
             for c in ("action", "status", "remediation_tag", "os")]),
        purpose="templates of precondition_detail / error (digits -> N) and values of the category columns: code or prose?")
    ts = []
    for tb, ex in (("user_profile_daily_detail", ""), ("gpu_utilization_daily_detail", ""),
                   ("device_disk_latency_daily_detail", ""), ("device_daily_detail", "")):
        ts.append(f"(SELECT {sq(tb)} AS t, DATE_DIFF(DATE(tanium_collected_ts), SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(load_date, 1, 10)), DAY) AS lag_collected, "
                  f"DATE_DIFF(DATE(dataproc_processed_ts), SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(load_date, 1, 10)), DAY) AS lag_processed, COUNT(*) AS n "
                  f"FROM {t}{tb}` WHERE LENGTH(SUBSTR(load_date, 1, 10)) = 10 GROUP BY lag_collected, lag_processed ORDER BY n DESC LIMIT 12)")
    add("chk_ts_lag", kind="domain", table="4 tables", src_cols=["tanium_collected_ts", "dataproc_processed_ts", "load_date"],
        sql=" UNION ALL ".join(ts), purpose="do tanium_collected_ts / dataproc_processed_ts only repeat the load date? (lag in days)")
    small = ["application_crash_daily_log", "battery_daily_detail", "device_driver_errors_daily_detail", "device_performance_daily_summary",
             "device_performance_event_daily_summary", "dhcp_interface_daily_detail", "hygiene_checks_daily_summary", "network_adapter_daily_detail",
             "top_process_metric_daily_detail", "wireless_network_daily_detail", "intune_mdm_certificate_status_daily_detail"]
    ld = "SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10))"
    add("chk_ts_lag_small", kind="domain", table="11 smaller tables", src_cols=["tanium_collected_ts", "dataproc_processed_ts", "load_date"],
        sql=" UNION ALL ".join(
            f"SELECT {sq(tb)} AS t, COUNT(*) AS n, COUNTIF(DATE(tanium_collected_ts) = {ld}) AS collected_same_day, "
            f"COUNTIF(DATE(dataproc_processed_ts) = {ld}) AS processed_same_day, COUNTIF({ld} IS NULL) AS bad_load_date FROM {t}{tb}`" for tb in small),
        purpose="same check as chk_ts_lag on 11 more tables: do the two pipeline timestamps only repeat the load date? (share of rows with the same day)")
    fm = []
    for tb, c in (("device_daily_detail", "device_last_online_ts"), ("device_daily_detail", "device_last_reboot_ts"),
                  ("device_daily_detail", "os_install_date"), ("device_daily_detail", "device_first_seen_ts"),
                  ("device_daily_detail", "bios_release_date"), ("device_daily_detail", "last_managed_reboot_triggered_ts"),
                  ("gpu_utilization_daily_detail", "time_period_start"), ("intune_mdm_certificate_status_daily_detail", "not_after")):
        fm.append(f"(SELECT {sq(tb + '.' + c)} AS c, REGEXP_REPLACE({c}, r'[0-9]', 'N') AS v, COUNT(*) AS n FROM {t}{tb}` "
                  f"GROUP BY v ORDER BY n DESC LIMIT 6)")
    add("chk_ts_formats", kind="domain", table="device_daily_detail (+gpu, intune)", src_cols=["device_last_online_ts", "device_last_reboot_ts",
        "os_install_date", "device_first_seen_ts", "bios_release_date", "last_managed_reboot_triggered_ts", "time_period_start", "not_after"],
        sql=" UNION ALL ".join(fm), purpose="text formats (digits -> N) of the timestamp columns, so days-since parses them")
    # 25 Oct (user question after phase A): one scan of the event_id column only (68 GB), one result row of three numbers, no event id is returned
    add("chk_event_ids", kind="domain", table="system_events_daily_log", src_cols=["event_id"],
        sql=(f"SELECT COUNT(DISTINCT event_id) AS distinct_event_ids, COUNT(*) AS rows_total, "
             f"COUNTIF(event_id IS NULL OR event_id = '') AS rows_without_event_id FROM {t}system_events_daily_log`"),
        purpose="how many distinct event ids does system_events_daily_log hold (the user asked on 25 Oct)")
    # 25 Oct (user approval of d3_system_events with one count per event id): the list of the 27 ids, one scan of the event_id column (68 GB)
    add("chk_event_id_counts", kind="domain", table="system_events_daily_log", src_cols=["event_id"],
        sql=f"SELECT NULLIF(TRIM(event_id), '') AS v, COUNT(*) AS n FROM {t}system_events_daily_log` GROUP BY v ORDER BY n DESC",
        purpose="the distinct event ids with their row counts: the pivot list of d3_system_events (one count per id per PC-day)")


# ---------------------------------------------------------------------------------------------------------------- phase A / small
def pred_flags(col, alias, codes):
    """short code list ('SLOW_BOOT(8/7d) | DISK_LOW(0GB/CRITICAL)') -> one 0/1 flag per code name + the number of codes in the list."""
    return ([f"IF(STRPOS(IFNULL({col}, ''), {sq(c + '(')}) > 0, 1, 0) AS {alias}_{slug(c, 24)}" for c in codes] +
            [f"ARRAY_LENGTH(REGEXP_EXTRACT_ALL(IFNULL({col}, ''), r'[A-Za-z_]+\\(')) AS {alias}_n_codes"])


def pred_specs():
    st_codes = dom("pred_codes_storage", ["DISK_LOW", "SMART_FAILURE", "DISK_CAP_EVENT", "DISK_LATENCY", "SLOW_BOOT", "CROSS_STABILITY"])
    sb_codes = dom("pred_codes_stability", ["SCORE", "SHUTDOWN", "CRASH"])
    sl_codes = dom("pred_codes_slowness", ["SCORE", "CPU", "MEM"])
    keys = ("LOWER(TRIM(computer_name)) AS computer_name, LOWER(SPLIT(TRIM(computer_name), '.')[OFFSET(0)]) AS host, "
            "LOWER(TRIM(serial_number)) AS serial, computer_id, CAST(prediction_date AS STRING) AS day, "
            "FORMAT_DATE('%G-W%V', prediction_date) AS wk")
    # storage
    flags = ["is_newly_flagged", "flag_disk_low", "flag_smart_failure", "flag_disk_capacity_event", "flag_disk_latency",
             "flag_slow_boot", "flag_disk_decline", "disk_low_worsening", "cross_stability_signal", "data_is_stale"]
    sel = [keys, "storage_risk_level", "overall_severity", "disk_severity", "smart_severity",
           "days_in_current_state", "disk_free_gb", "disk_delta_7d", "smart_days_in_window", "diskcap_event_count_7d",
           "disklat_event_count_7d", "slow_boot_count_7d",
           "DATE_DIFF(prediction_date, first_flagged_date, DAY) AS days_since_first_flagged",
           "DATE_DIFF(prediction_date, smart_first_seen_in_window, DAY) AS days_since_smart_first_seen",
           "DATE_DIFF(prediction_date, disk_last_seen, DAY) AS days_since_disk_last_seen",
           "DATE_DIFF(prediction_date, source_data_date, DAY) AS source_lag_days",
           "DATE_DIFF(load_date, prediction_date, DAY) AS load_lag_days"]
    sel += [f"CAST({f} AS INT64) AS {f}" for f in flags]
    sel += pred_flags("storage_reasons", "reason", st_codes)
    add("d3_pred_storage", kind="raw", table="storage_predictions_daily", pull="d3_predictions", out_table="storage_predictions",
        src_cols=["computer_id", "computer_name", "serial_number", "prediction_date", "storage_risk_level", "overall_severity", "storage_reasons",
                  "first_flagged_date", "days_in_current_state", "is_newly_flagged", "flag_disk_low", "flag_smart_failure",
                  "flag_disk_capacity_event", "flag_disk_latency", "flag_slow_boot", "flag_disk_decline", "disk_low_worsening",
                  "cross_stability_signal", "disk_severity", "smart_severity", "disk_free_gb", "disk_delta_7d", "smart_days_in_window",
                  "smart_first_seen_in_window", "diskcap_event_count_7d", "disklat_event_count_7d", "slow_boot_count_7d", "disk_last_seen",
                  "source_data_date", "data_is_stale", "load_date"],
        sql=f"SELECT {', '.join(sel)} FROM `{SRC}.storage_predictions_daily` ORDER BY wk DESC, computer_name, day",
        est_rows=3_900_000, est=dict(num=7, cat=4, cnt=len(flags) + len(st_codes) + 1, days=5),
        purpose="Orion storage predictions per PC-day (item 1): baseline and inputs; reasons -> flags")
    # stability / slowness
    for tb, codes in (("stability", sb_codes), ("slowness", sl_codes)):
        sel = [keys, "model", "risk_level", "risk_score", "days_in_current_state", "total_scored", "flag_rate",
               "DATE_DIFF(prediction_date, first_flagged_date, DAY) AS days_since_first_flagged",
               "DATE_DIFF(prediction_date, source_data_date, DAY) AS source_lag_days",
               "DATE_DIFF(load_date, prediction_date, DAY) AS load_lag_days",
               "CAST(is_newly_flagged AS INT64) AS is_newly_flagged", "CAST(data_is_stale AS INT64) AS data_is_stale"]
        sel += pred_flags("risk_reasons", "reason", codes)
        ctx = dom(f"ctx_numeric_{tb}", [])
        for key in ctx:      # every key path of context_json is a flat raw_* reading (listed by the key query); numbers, one boolean
            v = f"JSON_VALUE(j, '$.{key}')"
            sel.append(f"COALESCE(SAFE_CAST({v} AS FLOAT64), CASE {v} WHEN 'true' THEN 1.0 WHEN 'false' THEN 0.0 END) AS ctx_{slug(key, 44)}")
        body = ", ".join(sel)
        add(f"d3_pred_{tb}", kind="raw", table=f"{tb}_predictions_daily", pull="d3_predictions", out_table=f"{tb}_predictions",
            src_cols=["computer_id", "computer_name", "serial_number", "model", "prediction_date", "risk_level", "risk_score", "risk_reasons",
                      "first_flagged_date", "days_in_current_state", "is_newly_flagged", "context_json", "source_data_date",
                      "data_is_stale", "total_scored", "flag_rate", "load_date"],
            sql=(f"WITH t AS (SELECT *, SAFE.PARSE_JSON(context_json) AS j FROM `{SRC}.{tb}_predictions_daily`) "
                 f"SELECT {body} FROM t ORDER BY wk DESC, computer_name, day"),
            est_rows=1_200_000 if tb == "stability" else 2_400_000,
            est=dict(num=3 + len(ctx), cat=2, cnt=2 + len(codes) + 1, days=3),
            purpose=f"Orion {tb} predictions per PC-day (item 1); context_json = {len(ctx)} raw_* readings (event counts, EWMAs, z-scores) as columns")
    # remediation (raw rows)
    sel = ["LOWER(TRIM(computer_name)) AS computer_name, LOWER(SPLIT(TRIM(computer_name), '.')[OFFSET(0)]) AS host, "
           "LOWER(TRIM(serial_number)) AS serial, computer_id, CAST(run_date AS STRING) AS day, FORMAT_DATE('%G-W%V', run_date) AS wk",
           "action", "action_version", "model_version", "os", "remediation_tag", "status", "retry_count", "disk_total_gb_before",
           "disk_free_gb_before", "disk_total_gb_after", "disk_free_gb_after", "freed_mb", "cleanup_error_count",
           "CAST(user_profile_resolved AS INT64) AS user_profile_resolved",
           "TIMESTAMP_DIFF(completed_ts, dispatched_ts, SECOND) AS duration_s",
           "DATE_DIFF(load_date, run_date, DAY) AS load_lag_days",
           "SUBSTR(precondition_detail, 1, 200) AS precondition_detail", "SUBSTR(error, 1, 200) AS error"]
    add("d3_remediation", kind="raw", table="remediation_action_log", pull="d3_remediation", out_table="remediation_actions",
        src_cols=["load_date", "run_date", "action", "action_version", "model_version", "computer_id", "computer_name", "serial_number", "os",
                  "remediation_tag", "dispatched_ts", "completed_ts", "status", "retry_count", "disk_total_gb_before", "disk_free_gb_before",
                  "disk_total_gb_after", "disk_free_gb_after", "freed_mb", "precondition_detail", "error", "user_profile_resolved",
                  "cleanup_error_count"],
        sql=f"SELECT {', '.join(sel)} FROM `{SRC}.remediation_action_log` ORDER BY wk DESC, computer_name, day",
        est_rows=300_000, est=dict(num=8, cat=7, cnt=1, days=1),
        purpose="remediation actions per run (item 2): confounder of disk readings; PCs Orion acts on")
    for tb in ("tanium_targets_daily", "slowness_tanium_targets_daily", "stability_tanium_targets_daily"):
        short = tb.replace("_daily", "")
        add(f"d3_{short}", kind="raw", table=tb, pull="d3_targets", out_table=short,
            src_cols=["serial_number", "computer_name", "tag_1", "tag_count", "load_date"],
            sql=("SELECT LOWER(TRIM(computer_name)) AS computer_name, LOWER(SPLIT(TRIM(computer_name), '.')[OFFSET(0)]) AS host, "
                 "LOWER(TRIM(serial_number)) AS serial, CAST(load_date AS STRING) AS day, FORMAT_DATE('%G-W%V', load_date) AS wk, "
                 f"LOWER(TRIM(tag_1)) AS tag_1, tag_count FROM `{SRC}.{tb}` ORDER BY wk DESC, computer_name, day"),
            est_rows={"tanium_targets_daily": 143_000, "slowness_tanium_targets_daily": 391_000, "stability_tanium_targets_daily": 271_000}[tb],
            est=dict(num=1, cat=1, cnt=0, days=0), purpose="Orion action targets per day (item 2): PCs Orion is acting on")


def pcday_specs():
    # GPU
    add("d3_gpu", kind="pcday", table="gpu_utilization_daily_detail", pull="d3_gpu_disk", out_table="gpu_daily",
        src_cols=["computer_id", "gpu_index", "gpu_name", "avg_utilization", "min_utilization", "max_utilization", "sample_count",
                  "time_period_start", "load_date", "computer_name"],
        sql=PV + f"""
WITH r AS (SELECT {KEYS_R}, computer_id, gpu_index, gpu_name, avg_utilization, min_utilization, max_utilization, sample_count, time_period_start
           FROM `{SRC}.gpu_utilization_daily_detail` WHERE {WHERE})
SELECT {OUT_KEYS}, MAX(computer_id) AS computer_id, COUNT(*) AS gpu_rows, COUNT(DISTINCT gpu_index) AS gpus,
       COUNT(DISTINCT LOWER(TRIM(gpu_name))) AS gpu_names, {catv('gpu_name')} AS gpu_name,
       MAX(pv(avg_utilization)) AS avg_utilization_max, AVG(pv(avg_utilization)) AS avg_utilization_mean,
       MAX(pv(min_utilization)) AS min_utilization_max, AVG(pv(min_utilization)) AS min_utilization_mean,
       MAX(pv(max_utilization)) AS max_utilization_max, AVG(pv(max_utilization)) AS max_utilization_mean,
       SUM(pv(sample_count)) AS sample_count_sum, MAX(pv(sample_count)) AS sample_count_max,
       COUNT(DISTINCT time_period_start) AS periods
FROM r GROUP BY n, d {ORDER_PCDAY}""",
        est_rows=int(0.6 * 190 * 340_000), est=dict(num=10, cat=1, cnt=4, days=0),
        purpose="GPU use per PC-day (item 3; from 16 Apr)")
    # disk latency
    mts = dom("disk_latency_metric_type", ["read latency avg", "read latency max", "write latency avg", "write latency max"])
    piv = []
    for m in mts:
        piv += [f"MAX(IF(mt = {sq(m)}, pv(latency_ms), NULL)) AS lat_{slug(m)}_max", f"AVG(IF(mt = {sq(m)}, pv(latency_ms), NULL)) AS lat_{slug(m)}_mean"]
    add("d3_disk_latency", kind="pcday", table="device_disk_latency_daily_detail", pull="d3_gpu_disk", out_table="disk_latency_daily",
        src_cols=["computer_id", "disk", "metric_type", "latency_ms", "load_date", "computer_name"],
        sql=PV + f"""
WITH r AS (SELECT {KEYS_R}, computer_id, disk, LOWER(TRIM(metric_type)) AS mt, latency_ms
           FROM `{SRC}.device_disk_latency_daily_detail` WHERE {WHERE})
SELECT {OUT_KEYS}, MAX(computer_id) AS computer_id, COUNT(*) AS latency_rows, COUNT(DISTINCT disk) AS disks,
       {', '.join(piv)}
FROM r GROUP BY n, d {ORDER_PCDAY}""",
        est_rows=int(73 * 340_000), est=dict(num=2 * len(mts), cat=0, cnt=2, days=0),
        purpose="disk latency per PC-day: max and mean over the PC's disks of each of the four metric types (read / write x avg / max) (item 3; from 12 Aug)")
    # intune
    piv = ["COUNTIF(st = 'valid') AS status_valid", "COUNTIF(st = 'expired') AS status_expired", "COUNTIF(st = 'missing') AS status_missing",
           "COUNTIF(st = 'notyetvalid') AS status_notyetvalid",
           "COUNTIF(STARTS_WITH(IFNULL(st, ''), 'tse-error') OR STARTS_WITH(IFNULL(st, ''), 'error')) AS status_error",
           "COUNTIF(st IS NULL OR st IN ('none', '[no results]')) AS status_none",
           "COUNTIF(loc = 'localmachine') AS store_location_localmachine", "COUNTIF(sn = 'my') AS store_name_my",
           "COUNTIF(pk = 'true') AS has_private_key_true", "COUNTIF(pk = 'false') AS has_private_key_false"]
    add("d3_intune", kind="pcday", table="intune_mdm_certificate_status_daily_detail", pull="d3_intune_profile", out_table="intune_cert_daily",
        src_cols=["computer_id", "status", "store_location", "store_name", "not_before", "not_after", "days_remaining", "has_private_key", "load_date", "computer_name"],
        sql=PV + PDATE + f"""
WITH r AS (SELECT {KEYS_R}, computer_id, NULLIF(LOWER(TRIM(status)), '') AS st, LOWER(TRIM(store_location)) AS loc, LOWER(TRIM(store_name)) AS sn,
                  LOWER(TRIM(has_private_key)) AS pk, days_remaining, not_before, not_after
           FROM `{SRC}.intune_mdm_certificate_status_daily_detail` WHERE {WHERE})
SELECT {OUT_KEYS}, MAX(computer_id) AS computer_id, COUNT(*) AS certs, {', '.join(piv)},
       MIN(pv(days_remaining)) AS days_remaining_min, MAX(pv(days_remaining)) AS days_remaining_max, AVG(pv(days_remaining)) AS days_remaining_mean,
       MIN(DATE_DIFF(pdate(not_after), {DAYD}, DAY)) AS cert_expires_in_days_min,
       MAX(DATE_DIFF({DAYD}, pdate(not_before), DAY)) AS cert_age_days_max
FROM r GROUP BY n, d {ORDER_PCDAY}""",
        est_rows=10 * 340_000, est=dict(num=3, cat=0, cnt=len(piv) + 1, days=2),
        purpose="MDM certificate status per PC-day: certificates, count per status, private key, days remaining / to expiry / age (never pulled; since 14 Oct)")
    # user profile
    add("d3_user_profile", kind="pcday", table="user_profile_daily_detail", pull="d3_intune_profile", out_table="user_profile_daily",
        src_cols=["computer_id", "cache_size_bytes", "staleness_days", "load_date", "computer_name"],
        sql=PV + f"""
WITH r AS (SELECT {KEYS_R}, computer_id, cache_size_bytes, staleness_days FROM `{SRC}.user_profile_daily_detail` WHERE {WHERE})
SELECT {OUT_KEYS}, MAX(computer_id) AS computer_id, COUNT(*) AS profiles,
       MAX(pv(cache_size_bytes)) AS cache_size_bytes_max, AVG(pv(cache_size_bytes)) AS cache_size_bytes_mean, SUM(pv(cache_size_bytes)) AS cache_size_bytes_sum,
       MAX(pv(staleness_days)) AS staleness_days_max, AVG(pv(staleness_days)) AS staleness_days_mean
FROM r GROUP BY n, d {ORDER_PCDAY}""",
        est_rows=10 * 340_000, est=dict(num=5, cat=0, cnt=1, days=0),
        purpose="user profiles per PC-day: count, cache size, staleness (never pulled; since 14 Oct)")
    # every logged-in user per PC and week
    add("d3_users_all", kind="pcweek", table="device_daily_detail", pull="d3_users_all", out_table="device_user_all_weekly",
        src_cols=["last_logged_in_user", "computer_id", "serial_number", "load_date", "computer_name"],
        sql=f"""
WITH r AS (SELECT {KEYS_R}, computer_id, LOWER(TRIM(serial_number)) AS serial, LOWER(TRIM(last_logged_in_user)) AS u
  FROM `{SRC}.device_daily_detail`
  WHERE {WHERE} AND last_logged_in_user IS NOT NULL AND TRIM(last_logged_in_user) != ''
    AND LOWER(TRIM(last_logged_in_user)) NOT IN ({MISSING_SQL})
    AND STRPOS(LOWER(last_logged_in_user), 'error') = 0 AND STRPOS(LOWER(last_logged_in_user), 'no results') = 0)
SELECT n AS computer_name, LOWER(SPLIT(n, '.')[OFFSET(0)]) AS host, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', d)) AS wk, u AS user,
       COUNT(DISTINCT d) AS days, MAX(computer_id) AS computer_id, MAX(serial) AS serial
FROM r GROUP BY n, wk, u ORDER BY wk DESC, computer_name, days DESC, user""",
        est_rows=int(38 * 345_000 * 1.35), est=dict(num=0, cat=1, cnt=1, days=0),
        purpose="every logged-in user per PC and ISO week with days seen (step 5; the earlier pulls kept only the top user)")
    # network adapter manufacturer
    fams = ["microsoft", "intel", "realtek", "cisco", "broadcom", "vmware", "mellanox", "asix", "nutanix", "fortinet", "displaylink",
            "mediatek", "qualcomm", "wwan", "dell", "hp", "marvell", "other", "missing"]
    famcase = ("CASE WHEN man IS NULL OR man IN ('unavailable', '[no results]', 'none') THEN 'missing' "
               "WHEN STRPOS(man, 'microsoft') > 0 THEN 'microsoft' WHEN STRPOS(man, 'intel') > 0 THEN 'intel' WHEN STRPOS(man, 'realtek') > 0 THEN 'realtek' "
               "WHEN STRPOS(man, 'cisco') > 0 THEN 'cisco' WHEN STRPOS(man, 'broadcom') > 0 THEN 'broadcom' WHEN STRPOS(man, 'vmware') > 0 THEN 'vmware' "
               "WHEN STRPOS(man, 'mellanox') > 0 THEN 'mellanox' WHEN STRPOS(man, 'asix') > 0 THEN 'asix' WHEN STRPOS(man, 'nutanix') > 0 THEN 'nutanix' "
               "WHEN STRPOS(man, 'fortinet') > 0 THEN 'fortinet' WHEN STRPOS(man, 'displaylink') > 0 THEN 'displaylink' "
               "WHEN STRPOS(man, 'mediatek') > 0 THEN 'mediatek' WHEN STRPOS(man, 'qualcomm') > 0 THEN 'qualcomm' "
               "WHEN REGEXP_CONTAINS(man, r'sierra|fibocom|quectel|telit') THEN 'wwan' WHEN STRPOS(man, 'dell') > 0 THEN 'dell' "
               "WHEN REGEXP_CONTAINS(man, r'hewlett|^hp') THEN 'hp' WHEN STRPOS(man, 'marvell') > 0 THEN 'marvell' ELSE 'other' END")
    piv = [f"COUNTIF(fam = {sq(v)}) AS man_{v}" for v in fams]
    add("d3_netadapter", kind="pcday", table="network_adapter_daily_detail", pull="d3_netadapter", out_table="netadapter_daily",
        src_cols=["computer_id", "adapter_manufacturer", "load_date", "computer_name"],
        sql=f"""
WITH r0 AS (SELECT {KEYS_R}, computer_id, NULLIF(LOWER(TRIM(adapter_manufacturer)), '') AS man
            FROM `{SRC}.network_adapter_daily_detail` WHERE {WHERE}),
r AS (SELECT n, d, computer_id, {famcase} AS fam FROM r0)
SELECT {OUT_KEYS}, MAX(computer_id) AS computer_id, COUNT(*) AS adapters, {', '.join(piv)}
FROM r GROUP BY n, d {ORDER_PCDAY}""",
        est_rows=P_CORE, est=dict(num=0, cat=0, cnt=len(fams) + 1, days=0),
        purpose="adapters per PC-day by manufacturer family (count per value; 80 raw spellings grouped into 17 families + other + missing)")
    # performance summary extras
    pf = ["memory_pressure_sample_count", "memory_pressure_min", "memory_pressure_max", "memory_pressure_lookback_hours",
          "max_cpu_queue_length", "max_cpu_kernel_utilization", "avg_cpu_interrupt", "max_cpu_interrupt", "avg_cpu_dpc", "max_cpu_utilization"]
    add("d3_perf_extra", kind="pcday", table="device_performance_daily_summary", pull="d3_perf_extra", out_table="perf_extra_daily",
        src_cols=["computer_id"] + pf + ["load_date", "computer_name"],
        sql=PV + f"""
WITH r AS (SELECT {KEYS_R}, computer_id, {', '.join(pf)} FROM `{SRC}.device_performance_daily_summary` WHERE {WHERE})
SELECT {OUT_KEYS}, MAX(computer_id) AS computer_id, {', '.join(f'MAX(pv({c})) AS {c}' for c in pf)}
FROM r GROUP BY n, d {ORDER_PCDAY}""",
        est_rows=P_CORE, est=dict(num=len(pf), cat=0, cnt=0, days=0),
        purpose="the ten performance-summary columns not yet pulled (memory pressure range, CPU queue / interrupt / DPC / kernel / max)")
    # device detail extras (item 4 + every filled 'part' / 'no' column)
    cats = ["cpu_architecture", "provisioning_method", "provisioning_role", "win11_tpm_compatible", "win11_secure_boot_compatible",
            "win11_processor_compatible", "win11_memory_compatible", "cpu_system_type", "action_lock_status", "hardware_model", "managed_by",
            "tpm_ready", "tpm_activated", "secure_boot_certificate_status", "tpm_enabled", "tpm_owned", "tpm_version", "tpm_present"]
    nums = ["primary_disk_total_space_gb", "primary_disk_free_space_gb", "os_available_ram_gb", "cpu_total_cores", "ram_slots_unused",
            "ram_slots_used", "cpu_speed", "cpu_logical_processors", "ram_max_capacity_gb", "cpu_physical_processors"]
    tsc = {"device_last_online_ts": "last_online_days_ago", "device_last_reboot_ts": "last_reboot_days_ago",
           "os_install_date": "os_install_days_ago", "device_first_seen_ts": "first_seen_days_ago",
           "bios_release_date": "bios_release_days_ago", "last_managed_reboot_triggered_ts": "managed_reboot_days_ago"}
    named = ["ad_primary_user", "custom_tags", "network_gateway"]
    sel = ["MAX(computer_id) AS computer_id", "MAX(LOWER(TRIM(serial_number))) AS serial"]
    sel += [f"{catv(c)} AS {c}" for c in cats]
    sel += [f"{catv('ad_primary_user')} AS ad_primary_user", f"{catv('custom_tags', 400)} AS custom_tags", f"{catv('network_gateway')} AS network_gateway"]
    sel += [f"MAX(pv({c})) AS {c}" for c in nums]
    sel += [f"{dsince(c)} AS {a}" for c, a in tsc.items()]
    raw = ["computer_id", "serial_number"] + cats + named + nums + list(tsc)
    add("d3_device_extra", kind="pcday", table="device_daily_detail", pull="d3_device_extra", out_table="device_extra_daily",
        src_cols=raw + ["load_date", "computer_name"],
        sql=PV + PDATE + f"""
WITH r AS (SELECT {KEYS_R}, {', '.join(raw)} FROM `{SRC}.device_daily_detail` WHERE {WHERE})
SELECT {OUT_KEYS}, {', '.join(sel)}
FROM r GROUP BY n, d {ORDER_PCDAY}""",
        est_rows=P_CORE, est=dict(num=len(nums), cat=len(cats) + len(named), cnt=0, days=len(tsc)),
        purpose="device-detail columns never pulled (item 4): hardware, TPM / Windows 11, provisioning, tags, gateway, primary user, "
                "days since install / reboot / online / first seen / BIOS")
    # application performance, all PCs
    mets = {"daily application crashes": "crashes", "average daily cpu": "cpu", "average daily memory": "mem"}
    sel = []
    for m, a in mets.items():
        sel += [f"COUNTIF(m = {sq(m)}) AS app_{a}_rows", f"MAX(IF(m = {sq(m)}, v, NULL)) AS app_{a}_max", f"AVG(IF(m = {sq(m)}, v, NULL)) AS app_{a}_mean"]
    sel.append("SUM(IF(m = 'daily application crashes', v, NULL)) AS app_crashes_sum")
    sel.append("COUNTIF(m IS NOT NULL AND m NOT IN ('daily application crashes', 'average daily cpu', 'average daily memory', '[no results]', 'none')) AS app_other_rows")
    add("d3_app_perf", kind="pcday", table="application_performance_daily_summary", pull="d3_app_perf", out_table="app_perf_daily",
        src_cols=["computer_name", "computer_id", "metric_name", "metric_value", "load_date"],
        sql=PV + f"""
WITH {KM},
r AS (SELECT {KEYS_R}, NULLIF(LOWER(TRIM(metric_name)), '') AS m, pv(metric_value) AS v
      FROM `{SRC}.application_performance_daily_summary` WHERE {WHERE}),
a AS (SELECT n, d, {', '.join(sel)} FROM r GROUP BY n, d)
SELECT a.n AS computer_name, LOWER(SPLIT(a.n, '.')[OFFSET(0)]) AS host, a.d AS day, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', a.d)) AS wk,
       km.computer_id, km.serial, a.* EXCEPT (n, d)
FROM a LEFT JOIN km USING (n) {ORDER_PCDAY}""",
        est_rows=P_CORE, est=dict(num=7, cat=0, cnt=5, days=0),
        purpose="application performance for ALL PCs, summarised per PC-day (rows, max, mean per metric: crashes, CPU, memory)")


# ---------------------------------------------------------------------------------------------------------------- phase B candidates
def big_specs():
    cats = ["boot time", "cpu", "app crash", "disk capacity", "disk latency", "logon time", "memory", "network outage", "wifi signal",
            "system crash", "process network latency"]
    sel = []
    for c in cats:
        s = slug(c)
        sel += [f"MAX(IF(k = {sq(c + ' score')}, v, NULL)) AS cat_{s}_score",
                f"MAX(IF(k = {sq(c + ' score')}, hs, NULL)) AS cat_{s}_status",
                f"MAX(IF(k = {sq(c + ' weight')}, v, NULL)) AS cat_{s}_weight"]
    sel.append("MAX(IF(k = 'lookback seconds', v, NULL)) AS cat_lookback_seconds")
    add("d3_perf_category", kind="pcday", table="device_performance_category_daily_detail", pull="d3_perf_category", out_table="perf_category_daily",
        src_cols=["computer_name", "computer_id", "performance_key", "performance_value", "health_status", "load_date"],
        sql=PV + f"""
WITH {KM},
r AS (SELECT {KEYS_R}, LOWER(TRIM(performance_key)) AS k, pv(performance_value) AS v,
             CASE LOWER(TRIM(health_status)) WHEN 'good' THEN 0 WHEN 'fair' THEN 1 WHEN 'poor' THEN 2 WHEN 'very poor' THEN 3 END AS hs
      FROM `{SRC}.device_performance_category_daily_detail` WHERE {WHERE}),
a AS (SELECT n, d, {', '.join(sel)} FROM r GROUP BY n, d)
SELECT a.n AS computer_name, LOWER(SPLIT(a.n, '.')[OFFSET(0)]) AS host, a.d AS day, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', a.d)) AS wk,
       km.computer_id, km.serial, a.* EXCEPT (n, d)
FROM a LEFT JOIN km USING (n) {ORDER_PCDAY}""",
        est_rows=P_CORE, est=dict(num=len(cats) * 2 + 1, cat=0, cnt=len(cats), days=0),
        purpose="Orion's category scores (value, status, weight per category) for the whole fleet (item 5)")
    apps = dom("app_top", [])
    if apps:
        am = {"daily application crashes": "crash", "average daily cpu": "cpu", "average daily memory": "mem"}
        sel = [f"MAX(IF(app = {sq(a)} AND m = {sq(m)}, v, NULL)) AS app_{slug(a, 22)}_{al}" for a in apps for m, al in am.items()]
        sel.append("COUNT(DISTINCT app) AS apps_listed")
        add("d3_app_perf_by_app", kind="pcday", table="application_performance_daily_summary", pull="d3_app_perf_by_app", out_table="app_perf_by_app_daily",
            src_cols=["computer_name", "computer_id", "application_name", "metric_name", "metric_value", "load_date"],
            sql=PV + f"""
WITH {KM},
r AS (SELECT {KEYS_R}, LOWER(TRIM(application_name)) AS app, NULLIF(LOWER(TRIM(metric_name)), '') AS m, pv(metric_value) AS v
      FROM `{SRC}.application_performance_daily_summary` WHERE {WHERE}),
a AS (SELECT n, d, {', '.join(sel)} FROM r GROUP BY n, d)
SELECT a.n AS computer_name, LOWER(SPLIT(a.n, '.')[OFFSET(0)]) AS host, a.d AS day, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', a.d)) AS wk,
       km.computer_id, km.serial, a.* EXCEPT (n, d)
FROM a LEFT JOIN km USING (n) {ORDER_PCDAY}""",
            est_rows=P_CORE, est=dict(num=len(apps) * 3, cat=0, cnt=1, days=0),
            purpose=f"application performance per application: crashes, CPU, memory of the {len(apps)} applications that hold at least 3% of the rows each (294 names in all)")
    add("d3_drivers", kind="events", table="device_drivers_daily_detail", pull="d3_drivers", out_table="driver_class_daily",
        src_cols=["computer_name", "computer_id", "driver_class", "driver_name", "driver_version", "driver_provider", "driver_date", "load_date"],
        sql=PV + PDATE + f"""
WITH {KM},
r AS (SELECT {KEYS_R}, LOWER(TRIM(driver_class)) AS cls, LOWER(TRIM(driver_provider)) AS prov, driver_name AS nm, driver_version AS ver,
             pdate(driver_date) AS ddate
      FROM `{SRC}.device_drivers_daily_detail` WHERE {WHERE}),
vf AS (SELECT n, cls, prov, nm, ver, MIN(d) AS first_day, MAX(ddate) AS ddate FROM r GROUP BY n, cls, prov, nm, ver),
hf AS (SELECT n, MIN(first_day) AS d0 FROM vf GROUP BY n),
ev AS (SELECT vf.n, vf.first_day AS d, IF(vf.first_day = hf.d0, 'baseline', 'first_seen') AS kind, vf.cls AS driver_class, vf.prov AS driver_provider,
              COUNT(*) AS n_versions, COUNT(DISTINCT vf.nm) AS n_drivers,
              MIN(DATE_DIFF(PARSE_DATE('%Y-%m-%d', vf.first_day), vf.ddate, DAY)) AS driver_age_days_min,
              MAX(DATE_DIFF(PARSE_DATE('%Y-%m-%d', vf.first_day), vf.ddate, DAY)) AS driver_age_days_max
       FROM vf JOIN hf USING (n) GROUP BY vf.n, d, kind, driver_class, driver_provider)
SELECT ev.n AS computer_name, LOWER(SPLIT(ev.n, '.')[OFFSET(0)]) AS host, ev.d AS day, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', ev.d)) AS wk,
       km.computer_id, km.serial, ev.* EXCEPT (n, d)
FROM ev LEFT JOIN km USING (n) ORDER BY wk DESC, computer_name, day, driver_class""",
        est_rows=int(0.06 * P_CORE) + 340_000 * 25, est=dict(num=2, cat=2, cnt=2, days=0),
        purpose="driver class / provider of driver changes and driver age (item 6 extended): baseline per class on a PC's first day, then first-seen versions")
    evc = ["process network latency", "app crash", "memory", "wifi signal", "network outage", "cpu", "disk capacity", "disk latency", "boot time",
           "logon time", "system crash"]
    sel = [f"COUNTIF(c = {sq(v)}) AS ev_{slug(v)}" for v in evc]
    sel += ["COUNTIF(c = '[no results]') AS ev_no_results",
            "COUNTIF(c IS NOT NULL AND c != '[no results]' AND c NOT IN (" + ", ".join(sq(v) for v in evc) + ")) AS ev_other_text", "COUNT(*) AS ev_rows"]
    add("d3_events", kind="pcday", table="event_details_daily_log", pull="d3_events", out_table="events_daily",
        src_cols=["computer_name", "computer_id", "event_category", "load_date"],
        sql=f"""
WITH {KM},
r AS (SELECT {KEYS_R}, NULLIF(LOWER(TRIM(event_category)), '') AS c FROM `{SRC}.event_details_daily_log` WHERE {WHERE}),
a AS (SELECT n, d, {', '.join(sel)} FROM r GROUP BY n, d)
SELECT a.n AS computer_name, LOWER(SPLIT(a.n, '.')[OFFSET(0)]) AS host, a.d AS day, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', a.d)) AS wk,
       km.computer_id, km.serial, a.* EXCEPT (n, d)
FROM a LEFT JOIN km USING (n) {ORDER_PCDAY}""",
        est_rows=P_CORE, est=dict(num=0, cat=0, cnt=len(sel), days=0),
        purpose="event details for ALL PCs: events per PC-day by category (one count per value); text and times left out")
    lv = ["critical", "error", "warning", "information", "verbose"]
    sel = [f"COUNTIF(lv = {sq(v)}) AS all_{v}" for v in lv] + ["COUNTIF(lv IS NULL OR lv NOT IN (" + ", ".join(sq(v) for v in lv) + ")) AS all_other_level"]
    for tag, cond in (("system", "lg = 'system'"), ("storage", "STARTS_WITH(lg, 'microsoft-windows-storage-classpnp')")):
        sel += [f"COUNTIF({cond} AND lv = {sq(v)}) AS {tag}_{v}" for v in lv]
    sel += ["COUNT(*) AS sys_rows", "COUNT(DISTINCT lg) AS logs"]
    # 25 Oct (user approval: d3_system_events WITH one count per event id per PC-day, 1,187 GB / $7.42): 25 numeric ids from the value count
    # chk_event_id_counts + rows without an id (NULL or '') + the placeholder '[no results]' + any other value
    eids = dom("event_ids", ["507", "1010", "19", "17", "20", "219", "37", "500", "505", "502", "7026", "20003", "0", "41", "504", "503", "13", "506",
                             "10111", "501", "4101", "510", "10110", "86", "18"])
    sel += [f"COUNTIF(ei = {sq(i)}) AS evid_{slug(i, 12)}" for i in eids]
    sel += ["COUNTIF(ei IS NULL) AS evid_none", "COUNTIF(ei = '[no results]') AS evid_no_results",
            "COUNTIF(ei IS NOT NULL AND ei != '[no results]' AND ei NOT IN (" + ", ".join(sq(i) for i in eids) + ")) AS evid_other"]
    add("d3_system_events", kind="pcday", table="system_events_daily_log", pull="d3_system_events", out_table="system_events_daily",
        src_cols=["computer_name", "computer_id", "log_name", "level", "event_id", "load_date"],
        sql=f"""
WITH {KM},
r AS (SELECT {KEYS_R}, LOWER(TRIM(log_name)) AS lg, LOWER(TRIM(level)) AS lv, NULLIF(TRIM(event_id), '') AS ei FROM `{SRC}.system_events_daily_log` WHERE {WHERE}),
a AS (SELECT n, d, {', '.join(sel)} FROM r GROUP BY n, d)
SELECT a.n AS computer_name, LOWER(SPLIT(a.n, '.')[OFFSET(0)]) AS host, a.d AS day, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', a.d)) AS wk,
       km.computer_id, km.serial, a.* EXCEPT (n, d)
FROM a LEFT JOIN km USING (n) {ORDER_PCDAY}""",
        est_rows=int(215 * 340_000), est=dict(num=0, cat=0, cnt=len(sel), days=0),
        purpose="system events for EVERY log and level: counts per PC-day by level (all logs, System, Storage), number of logs (step 5), plus one count per event id (25 ids, none, no results, other)")
    ven = ["microsoft", "google", "adobe", "intel", "dell", "hp", "lenovo", "cisco", "oracle", "vmware", "zoom", "citrix", "mozilla", "apple", "walmart"]
    sel = [f"COUNTIF(STRPOS(vd, {sq(v)}) > 0) AS vendor_{slug(v)}" for v in ven]
    sel += ["COUNT(*) AS app_rows", "COUNTIF(vd IS NOT NULL) AS app_rows_with_vendor", "COUNT(DISTINCT vd) AS vendors"]
    add("d3_installed_vendor", kind="pcday", table="installed_application_daily_detail", pull="d3_installed_vendor", out_table="installed_vendor_daily",
        src_cols=["computer_name", "computer_id", "application_vendor", "load_date"],
        sql=f"""
WITH {KM},
r AS (SELECT {KEYS_R}, NULLIF(LOWER(TRIM(application_vendor)), '') AS vd FROM `{SRC}.installed_application_daily_detail` WHERE {WHERE}),
a AS (SELECT n, d, {', '.join(sel)} FROM r GROUP BY n, d)
SELECT a.n AS computer_name, LOWER(SPLIT(a.n, '.')[OFFSET(0)]) AS host, a.d AS day, FORMAT_DATE('%G-W%V', PARSE_DATE('%Y-%m-%d', a.d)) AS wk,
       km.computer_id, km.serial, a.* EXCEPT (n, d)
FROM a LEFT JOIN km USING (n) {ORDER_PCDAY}""",
        est_rows=P_CORE, est=dict(num=0, cat=0, cnt=len(sel), days=0),
        purpose="installed applications per PC-day by vendor (count per vendor; vendor was never pulled) - low expected value")


def build():
    SPECS.clear()
    domain_specs()
    pred_specs()
    pcday_specs()
    big_specs()
    return SPECS


build()
