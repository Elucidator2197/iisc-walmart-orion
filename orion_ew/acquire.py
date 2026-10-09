"""Stage 0 - Acquire: pull device-day telemetry from BigQuery for incident AND control devices.

Every table is aggregated INSIDE BigQuery to one row per (device, day), with the SAME query for
incident devices and clean controls. Pulling raw rows per group with different table coverage
would let the model learn "has this table = filed a ticket" - a leak; identical aggregation
removes it. Value parsing (range buckets "1-4" -> 2.5, units "C: 34%", sentinels) mirrors
ingest.parse_value so old and new data agree.

Outputs (data/bq/): telemetry_base.parquet, telemetry_extra.parquet, devices.parquet,
serial_map.parquet, hosts.json. Each step is skipped when its output exists (crash-safe).
"""

import glob
import json
import os
from datetime import date, timedelta

import pandas as pd
from google.cloud import bigquery

from . import config as C
from .ingest import short_host

OUT = C.DATA / "bq"
# Orion views are not partitioned by date, so each query scans the whole table: send all hosts at once.
CHUNK = 60000
HOST = "LOWER(SPLIT(computer_name, '.')[OFFSET(0)])"


def num(col):
    """SQL twin of ingest.parse_value."""
    v = f"LOWER(TRIM(CAST({col} AS STRING)))"
    rng = r"^\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*$"
    return f"""(CASE
      WHEN {col} IS NULL OR {v} IN ('', 'none', 'nan', 'null', '[no results]', 'no data', 'n/a')
           OR STARTS_WITH({v}, 'not available') OR STRPOS({v}, 'error') > 0 THEN NULL
      WHEN STARTS_WITH({v}, 'less than') THEN SAFE_CAST(REGEXP_EXTRACT({v}, r'(\\d+(?:\\.\\d+)?)') AS FLOAT64) / 2
      WHEN REGEXP_CONTAINS({v}, r'{rng}') THEN
           (SAFE_CAST(REGEXP_EXTRACT({v}, r'^\\s*(\\d+(?:\\.\\d+)?)') AS FLOAT64)
            + SAFE_CAST(REGEXP_EXTRACT({v}, r'-\\s*(\\d+(?:\\.\\d+)?)\\s*$') AS FLOAT64)) / 2
      ELSE SAFE_CAST(REGEXP_EXTRACT({v}, r'(\\d+(?:\\.\\d+)?)') AS FLOAT64) END)"""


BAD = "(CASE TRIM(health_status) WHEN 'Good' THEN 0 WHEN 'Fair' THEN 1 WHEN 'Poor' THEN 2 WHEN 'Very Poor' THEN 3 END)"
CATEGORY_KEYS = {"cat_boot": "Boot Time Score", "cat_disk_latency": "Disk Latency Score", "cat_logon": "Logon Time Score",
                 "cat_system_crash": "System Crash Score", "cat_wifi": "WiFi Signal Score",
                 "cat_app_crash": "App Crash Score", "cat_net_outage": "Network Outage Score",
                 "cat_net_latency": "Process Network Latency Score"}
SYSTEM_EVENTS = {
    "sys_storage_err": "source = 'Microsoft-Windows-StorDiag' AND level = 'Error'",
    "sys_whea": "source = 'Microsoft-Windows-WHEA-Logger'",
    "sys_unexpected_shutdown": "source = 'Microsoft-Windows-Kernel-Power' AND event_id = '41'",
    "sys_update_fail": "source = 'Microsoft-Windows-WindowsUpdateClient' AND event_id = '20'",
    "sys_pnp_warn": "source = 'Microsoft-Windows-Kernel-PnP' AND level = 'Warning'",
    "sys_cpu_throttle": "source = 'Microsoft-Windows-Kernel-Processor-Power' AND event_id = '37'",
    "sys_acpi_err": "source = 'ACPI'",
    "sys_driver_critical": "source = 'Microsoft-Windows-DriverFrameworks-UserMode' AND level = 'Critical'",
    "sys_errors_total": "level IN ('Error', 'Critical')",
}


def queries(src):
    perf = f"""
      SELECT {HOST} AS host, load_date AS date,
        MAX({num('performance_overall_score')}) AS perf_score, MAX({num('avg_cpu_utilization')}) AS cpu_util,
        MAX({num('avg_cpu_kernel_utilization')}) AS cpu_kernel, MAX({num('avg_cpu_queue_length')}) AS cpu_queue,
        MAX({num('avg_memory_utilization')}) AS mem_util, MAX({num('memory_pressure_avg')}) AS mem_pressure
      FROM `{src}.device_performance_daily_summary` WHERE {{where}} GROUP BY 1, 2"""
    detail = f"""
      SELECT {HOST} AS host, load_date AS date, MAX({num('disk_used_percent')}) AS disk_pct,
        MAX({num('disk_free_space_gb')}) AS disk_free, MAX({num('device_uptime_days')}) AS uptime
      FROM `{src}.device_daily_detail` WHERE {{where}} GROUP BY 1, 2"""
    events = f"""
      WITH d AS (SELECT {HOST} AS host, load_date AS date, LOWER(event_category) AS cat,
                        MAX({num('event_match_count')}) AS v
                 FROM `{src}.device_performance_event_daily_summary`
                 WHERE {{where}} AND NOT STARTS_WITH(IFNULL(event_category, '['), '[') GROUP BY 1, 2, 3)
      SELECT host, date, SUM(v) AS event_total, SUM(IF(cat = 'netlat', v, 0)) AS event_netlat,
             SUM(IF(cat = 'appcrash', v, 0)) AS event_appcrash, SUM(IF(cat = 'mem', v, 0)) AS event_mem,
             SUM(IF(cat = 'netoutage', v, 0)) AS event_netoutage
      FROM d GROUP BY 1, 2"""
    crash = f"""
      WITH d AS (SELECT {HOST} AS host, load_date AS date, process_name, MAX({num('crash_count')}) AS v
                 FROM `{src}.application_crash_daily_log` WHERE {{where}} GROUP BY 1, 2, 3)
      SELECT host, date, SUM(v) AS crash_count FROM d GROUP BY 1, 2"""
    cat = ",\n        ".join(f"MAX(IF(TRIM(performance_key) = '{k}', {BAD}, NULL)) AS {m}" for m, k in CATEGORY_KEYS.items())
    category = f"""
      SELECT {HOST} AS host, load_date AS date,
        {cat}
      FROM `{src}.device_performance_category_daily_detail` WHERE {{where}} GROUP BY 1, 2"""
    sev = ",\n        ".join(f"COUNT(DISTINCT IF({cond}, k, NULL)) AS {m}" for m, cond in SYSTEM_EVENTS.items())
    # Event logs repeat recent history across days: dedupe by event identity, count on the event's own date.
    system = f"""
      WITH e AS (SELECT {HOST} AS host, source, level, event_id,
                        CONCAT(IFNULL(time_created, ''), '|', IFNULL(event_id, ''), '|', IFNULL(source, '')) AS k,
                        CAST(SAFE.PARSE_DATETIME('%Y-%m-%d %H:%M:%S', time_created) AS DATE) AS ev_date
                 FROM `{src}.system_events_daily_log` WHERE {{where}})
      SELECT host, CAST(ev_date AS STRING) AS date,
        {sev}
      FROM e WHERE ev_date BETWEEN DATE(@start) AND DATE(@end) GROUP BY 1, 2"""
    hygiene = f"""
      SELECT {HOST} AS host, load_date AS date,
        MAX(SAFE_CAST(JSON_VALUE(TRIM(additional_data), '$.totalDiskErrors') AS FLOAT64)) AS hyg_disk_errors,
        MAX(SAFE_CAST(JSON_VALUE(TRIM(additional_data), '$.smartErrors') AS FLOAT64)) AS hyg_smart_errors,
        MAX(SAFE_CAST(JSON_VALUE(TRIM(additional_data), '$.badBlockPercent') AS FLOAT64)) AS hyg_bad_block_pct,
        COUNTIF(TRIM(status) = 'Non-Compliant') AS hyg_noncompliant
      FROM `{src}.hygiene_checks_daily_summary` WHERE {{where}} GROUP BY 1, 2"""
    battery = f"""
      SELECT {HOST} AS host, load_date AS date,
        MIN(100 * SAFE_DIVIDE({num('current_full_charge_capacity_mwh')}, {num('designed_capacity_mwh')})) AS bat_health_pct,
        MAX({num('battery_cycle_count')}) AS bat_cycles
      FROM `{src}.battery_daily_detail` WHERE {{where}} GROUP BY 1, 2"""
    drivers = f"""
      SELECT {HOST} AS host, load_date AS date,
        COUNT(DISTINCT IF(driver_id IS NULL OR driver_id IN ('', '[no results]'), NULL, driver_id)) AS drv_errors
      FROM `{src}.device_driver_errors_daily_detail` WHERE {{where}} GROUP BY 1, 2"""
    apps = f"""
      SELECT {HOST} AS host, load_date AS date,
        COUNT(DISTINCT IF(metric_name = 'Daily Application Crashes' AND {num('metric_value')} > 0, application_name, NULL))
          AS app_crashing_apps,
        MAX(IF(metric_name = 'Average Daily Memory', {num('metric_value')}, NULL)) AS app_max_mem
      FROM `{src}.application_performance_daily_summary` WHERE {{where}} GROUP BY 1, 2"""
    procs = f"""
      SELECT {HOST} AS host, load_date AS date, MAX({num('metric')}) AS proc_max_kernel
      FROM `{src}.top_process_metric_daily_detail` WHERE {{where}} AND metric_category = 'Avg CPU Kernel' GROUP BY 1, 2"""
    wifi = f"""
      SELECT {HOST} AS host, load_date AS date, MIN({num('signal_strength')}) AS wifi_signal
      FROM `{src}.wireless_network_daily_detail` WHERE {{where}} AND ssid != ':Wired:' GROUP BY 1, 2"""
    return {"base": {"perf": perf, "detail": detail, "events": events, "crash": crash},
            "extra": {"category": category, "system": system, "hygiene": hygiene, "battery": battery,
                      "drivers": drivers, "apps": apps, "procs": procs, "wifi": wifi}}


DEVICE_ATTRS = """
  SELECT host, model, manufacturer, chassis_type, operating_system, os_version, is_virtual, country, serial_number,
         ram_gb, reboot_required, date AS last_detail_date
  FROM (SELECT {host} AS host, model, manufacturer, chassis_type, operating_system, os_version, is_virtual, country,
               serial_number, ram_gb, reboot_required, load_date AS date,
               ROW_NUMBER() OVER (PARTITION BY {host} ORDER BY load_date DESC) AS rn
        FROM `{src}.device_daily_detail` WHERE {where})
  WHERE rn = 1"""

SERIAL_MAP = """
  SELECT DISTINCT LOWER(TRIM(serial_number)) AS serial, {host} AS host
  FROM `{src}.device_daily_detail`
  WHERE load_date BETWEEN @start AND @end AND LOWER(TRIM(serial_number)) IN UNNEST(@serials)"""

WHERE = f"load_date BETWEEN @start AND @end AND {HOST} IN UNNEST(@hosts)"


def _run(client, sql, params, log, label):
    cfg = bigquery.QueryJobConfig(query_parameters=params)
    job = client.query(sql, job_config=cfg)
    rows = job.result()
    try:
        df = rows.to_dataframe(create_bqstorage_client=True)
    except Exception:  # Storage Read API may be denied; fall back to paged REST
        df = client.query(sql, job_config=cfg).result().to_dataframe(create_bqstorage_client=False)
    gb = (job.total_bytes_processed or 0) / 1e9
    log(f"      {label}: {len(df):,} rows ({gb:.1f} GB scanned)")
    return df


def estimate(log=print):
    """Dry-run every query for one host chunk: bytes BigQuery would scan, without running anything."""
    from orion_config import QUERY_PROJECT, SOURCE_DATASET
    client = bigquery.Client(project=QUERY_PROJECT)
    inc_hosts, _, first = incident_identity()
    start = (date.fromisoformat(first) - timedelta(days=C.LOOKBACK + 2)).isoformat()
    end = date.today().isoformat()
    sample = sorted(inc_hosts)[:CHUNK]
    params = [bigquery.ScalarQueryParameter("start", "STRING", start),
              bigquery.ScalarQueryParameter("end", "STRING", end),
              bigquery.ArrayQueryParameter("hosts", "STRING", sample)]
    total = 0.0
    for group, qs in queries(SOURCE_DATASET).items():
        for name, sql in qs.items():
            cfg = bigquery.QueryJobConfig(query_parameters=params, dry_run=True, use_query_cache=False)
            gb = client.query(sql.format(where=WHERE), job_config=cfg).total_bytes_processed / 1e9
            total += gb
            log(f"  {group:<5} {name:<10} {gb:10.1f} GB per chunk")
    log(f"  TOTAL {total:.1f} GB per chunk of {CHUNK:,} hosts, window {start}..{end}")
    return total


def _chunked(client, sql, hosts, start, end, log, label):
    parts = []
    for i in range(0, len(hosts), CHUNK):
        params = [bigquery.ScalarQueryParameter("start", "STRING", start),
                  bigquery.ScalarQueryParameter("end", "STRING", end),
                  bigquery.ArrayQueryParameter("hosts", "STRING", hosts[i:i + CHUNK])]
        parts.append(_run(client, sql, params, log, f"{label} [{i // CHUNK + 1}/{-(-len(hosts) // CHUNK)}]"))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def incident_identity():
    """Hostnames + serial numbers of every device that filed a ticket in the SNOW pulls."""
    hosts, serials, first = set(), set(), None
    for path in glob.glob(str(C.MONTHLY / "snow_incidents_week_*.jsonl")):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                h = short_host(r.get("cmdb_ci"))
                if h:
                    hosts.add(h)
                s = str(r.get("u_serial_number") or "").strip().lower()
                if s:
                    serials.add(s)
                d = str(r.get("opened_at") or "")[:10]
                if len(d) == 10 and (first is None or d < first):
                    first = d
    return hosts, serials, first


def control_hosts():
    """The fixed sample of clean control devices (chosen once by experiments/pull_temporal_controls.py)."""
    path = OUT / "control_hosts.json"
    if path.exists():
        return json.load(open(path))
    hosts = set()
    with open(C.MONTHLY / "controls" / "device_daily_detail.jsonl", encoding="utf-8") as f:
        for line in f:
            try:
                hosts.add(short_host(json.loads(line).get("computer_name")))
            except json.JSONDecodeError:
                continue
    hosts.discard("")
    out = sorted(hosts)
    json.dump(out, open(path, "w"))
    return out


def run(end=None, log=print, refresh=False):
    OUT.mkdir(parents=True, exist_ok=True)
    from orion_config import QUERY_PROJECT, SOURCE_DATASET
    client = bigquery.Client(project=QUERY_PROJECT)
    inc_hosts, serials, first = incident_identity()
    start = (date.fromisoformat(first) - timedelta(days=C.LOOKBACK + 2)).isoformat()
    end = end or date.today().isoformat()
    ctrl = control_hosts()
    log(f"[acquire] window {start}..{end} | {len(inc_hosts):,} ticket hostnames | {len(serials):,} serials | "
        f"{len(ctrl):,} controls")

    smap_path = OUT / "serial_map.parquet"
    if refresh or not smap_path.exists():
        log("    serial number -> Orion device map")
        sl = sorted(serials)
        parts = [_run(client, SERIAL_MAP.format(host=HOST, src=SOURCE_DATASET),
                      [bigquery.ScalarQueryParameter("start", "STRING", start),
                       bigquery.ScalarQueryParameter("end", "STRING", end),
                       bigquery.ArrayQueryParameter("serials", "STRING", sl[i:i + CHUNK])], log, "serial map")
                 for i in range(0, len(sl), CHUNK)]
        pd.concat(parts, ignore_index=True).to_parquet(smap_path, index=False)
    smap = pd.read_parquet(smap_path)
    hosts = sorted(inc_hosts | set(smap["host"]) | set(ctrl))
    json.dump({"start": start, "end": end, "n_hosts": len(hosts), "n_controls": len(ctrl)}, open(OUT / "hosts.json", "w"))
    log(f"    requesting telemetry for {len(hosts):,} hostnames ({len(set(smap['host']) - inc_hosts):,} found only via serial)")

    for group, qs in queries(SOURCE_DATASET).items():
        path = OUT / f"telemetry_{group}.parquet"
        if path.exists() and not refresh:
            log(f"    {path.name} exists - skipping")
            continue
        merged = None
        for name, sql in qs.items():
            part_path = OUT / f"part_{name}.parquet"
            if part_path.exists() and not refresh:
                df = pd.read_parquet(part_path)
            else:
                df = _chunked(client, sql.format(where=WHERE), hosts, start, end, log, name)
                df.to_parquet(part_path, index=False)
            df = df.groupby(["host", "date"], as_index=False).max()
            merged = df if merged is None else merged.merge(df, on=["host", "date"], how="outer")
        merged.to_parquet(path, index=False)
        log(f"    wrote {path.name}: {len(merged):,} device-days")

    dpath = OUT / "devices.parquet"
    if refresh or not dpath.exists():
        _chunked(client, DEVICE_ATTRS.format(host=HOST, src=SOURCE_DATASET, where=WHERE), hosts, start, end, log,
                 "device attributes").drop_duplicates("host").to_parquet(dpath, index=False)
    log("[acquire] done")


if __name__ == "__main__":
    run()
