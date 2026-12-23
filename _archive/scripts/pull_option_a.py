#!/usr/bin/env python3
"""S0 - Option A data pull: every Orion table, one pass each, for the monitored devices over 27 Jul - 9 Oct.

Default = DRY RUN (free): prints the bytes each query would scan and the list-price cost, writes
outputs/s0_pull_plan.json, and pulls nothing. A real pull needs --approved (decision D4, spend confirmed).

Design (THESIS_STATUS section 7, S0):
  * one query per table over the whole window, so each column is scanned once (the views are unpartitioned, so
    BigQuery scans the full column history whatever the date filter; the old per-week, per-1,500-host chunking
    repeated those scans);
  * devices = the monitored set (artifacts/devices.parquet: ticket devices + 10,000 controls) plus every SNOW ticket
    device found in Orion by short hostname or serial (resolved with one query on device_daily_detail);
  * log tables keep Critical / Error / Warning on the System, Application, Storage and Kernel channels (most disk
    errors are in Storage-ClassPnP); --message adds the event text for Drain3 templates (S1; larger scan);
  * installed applications and drivers are pulled as first / last day seen per (device, name, version): same scan,
    a fraction of the rows, and the version history the S4 graph needs;
  * real runs: maximum_bytes_billed per query = dry run + 10%; one query per table, rows split by ISO week of
    load_date into option_a/orion_week_YYYY-Www/<table>.jsonl.gz with a <table>.done marker (row count) per week,
    as in the earlier weekly pulls; option_a/<table>.done marks a finished table (resume), stop if the
    pull folder passes --max-gb on disk.
Usage:
  python3 scripts/pull_option_a.py                  # dry run, free
  python3 scripts/pull_option_a.py --message        # dry run including system-event messages
  python3 scripts/pull_option_a.py --approved       # REAL pull (costs money; confirm first)
"""

import argparse
import gzip
import json
import math
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402
from google.cloud import bigquery  # noqa: E402

from orion_ew.common.config import cfg  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data.acquire import incident_identity  # noqa: E402
from orion_ew.common.config import module_settings as _cfg  # noqa: E402

QUERY_PROJECT, SOURCE_DATASET = cfg("bigquery")["QUERY_PROJECT"], cfg("bigquery")["SOURCE_DATASET"]

START, END = _cfg("scripts", "pull_option_a")["START"], _cfg("scripts", "pull_option_a")["END"]
from orion_ew.data import store as ST  # noqa: E402
# New pulls land in data/incoming/ (old folder layout); scripts/move_raw_to_store.py --incoming files them into
# data/raw/. Lists from earlier pulls are read from the store (raw/orion/_pulls/<pull>/) when they exist there.
OUT = ST.incoming() / "option_a"
TOPUP = ST.incoming() / "option_a_topup"


def earlier(pull, name):
    """A pull-level file of an earlier pull: the store copy if filed, else the one in the incoming folder."""
    p = ST.pull_file(pull, name)
    return p if p.exists() else ST.incoming() / pull / name
CORE = _cfg("scripts", "pull_option_a")["CORE"]
PLAN = ROOT / "outputs" / "s0_pull_plan.json"
USD_PER_TB = _cfg("scripts", "pull_option_a")["USD_PER_TB"]
HOST = _cfg("scripts", "pull_option_a")["HOST"]
LOG_FILTER = _cfg("scripts", "pull_option_a")["LOG_FILTER"]

# table -> (columns, extra WHERE, GROUP BY mode). Cheap, high-value tables first; giants last.
TABLES = {
    "device_daily_detail": ("computer_name, load_date, operating_system, os_version, operating_system_build_number, "
                            "os_release_id, bios_version, device_uptime_days, disk_used_percent, disk_free_space_gb, "
                            "disk_total_space_gb, ram_gb, cpu, model, manufacturer, chassis_type, is_virtual, country, "
                            "device_role_type, serial_number, reboot_required, domain", "", None),
    "device_performance_daily_summary": ("computer_name, load_date, performance_overall_score, avg_cpu_utilization, "
                                         "avg_cpu_kernel_utilization, avg_cpu_queue_length, avg_memory_utilization, "
                                         "memory_pressure_avg", "", None),
    "device_performance_category_daily_detail": ("computer_name, load_date, performance_key, performance_value, "
                                                 "health_status", "", None),
    "device_performance_event_daily_summary": ("computer_name, load_date, event_category, event_match_count", "", None),
    "application_crash_daily_log": ("computer_name, load_date, process_name, application_version, crash_count", "",
                                    None),
    "device_driver_errors_daily_detail": ("computer_name, load_date, driver_error_name, driver_id, "
                                          "config_manager_error_code", "", None),
    "battery_daily_detail": ("computer_name, load_date, battery_model, battery_cycle_count, capacity_remaining, "
                             "designed_capacity_mwh, current_full_charge_capacity_mwh, battery_condition", "", None),
    "network_adapter_daily_detail": ("computer_name, load_date, adapter_name, adapter_type, adapter_speed, "
                                     "network_connection_id", "", None),
    "wireless_network_daily_detail": ("computer_name, load_date, ssid, signal_strength", "", None),
    "dhcp_interface_daily_detail": ("computer_name, load_date, interface_alias, dhcp_lease_expiration_ts", "", None),
    "application_performance_daily_summary": ("computer_name, load_date, application_name, metric_name, metric_value",
                                              "", None),
    "hygiene_checks_daily_summary": ("computer_name, load_date, check_type, status, status_message, additional_data",
                                     "", None),
    "top_process_metric_daily_detail": ("computer_name, load_date, metric_category, process_name, metric", "", None),
    "device_drivers_daily_detail": ("driver_name, driver_version, driver_date", "", "versions"),
    "event_details_daily_log": ("computer_name, load_date, event_category, event_evidence, start_time_utc, "
                                "end_time_utc", "", None),
    "system_events_daily_log": ("computer_name, load_date, time_created, log_name, level, source, event_id",
                                LOG_FILTER, None),
    "installed_application_daily_detail": ("application_name, application_version, application_vendor", "",
                                            "versions"),
}


def sql_for(table, message):
    cols, extra, mode = TABLES[table]
    if table == "system_events_daily_log" and message:
        cols += ", message"
    where = f"load_date BETWEEN @start AND @end AND {HOST} IN UNNEST(@hosts)" + (f" AND {extra}" if extra else "")
    src = f"`{SOURCE_DATASET}.{table}`"
    if mode == "versions":   # first / last day seen per device, name+version and ISO week
        wk = "FORMAT_DATE('%G-W%V', SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10)))"
        return (f"SELECT {HOST} AS host, {cols}, {wk} AS week, MIN(load_date) AS first_seen, "
                f"MAX(load_date) AS last_seen, COUNT(DISTINCT load_date) AS days_seen FROM {src} WHERE {where} "
                f"GROUP BY host, {cols}, week")
    return f"SELECT {cols} FROM {src} WHERE {where}"


def resolve_sql():
    return (f"SELECT DISTINCT {HOST} AS host, LOWER(TRIM(serial_number)) AS serial "
            f"FROM `{SOURCE_DATASET}.device_daily_detail` WHERE load_date BETWEEN @start AND @end "
            f"AND ({HOST} IN UNNEST(@snow_hosts) OR LOWER(TRIM(serial_number)) IN UNNEST(@snow_serials))")


def params(hosts=None, snow_hosts=None, snow_serials=None):
    p = [bigquery.ScalarQueryParameter("start", "STRING", START), bigquery.ScalarQueryParameter("end", "STRING", END)]
    if hosts is not None:
        p.append(bigquery.ArrayQueryParameter("hosts", "STRING", sorted(hosts)))
    if snow_hosts is not None:
        p += [bigquery.ArrayQueryParameter("snow_hosts", "STRING", sorted(snow_hosts)),
              bigquery.ArrayQueryParameter("snow_serials", "STRING", sorted(snow_serials))]
    return p


def dry(client, sql, p):
    cfg = bigquery.QueryJobConfig(query_parameters=p, dry_run=True, use_query_cache=False)
    return client.query(sql, job_config=cfg).total_bytes_processed


def folder_gb():
    return sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) / 1e9 if OUT.exists() else 0.0


def iso_week(row):
    if row.get("week"):
        return row["week"]
    y, w, _ = date.fromisoformat(str(row.get("load_date"))[:10]).isocalendar()
    return f"{y}-W{w:02d}"


class WeeklyWriter:
    """Rows of one table -> option_a/orion_week_YYYY-Www/<table>.jsonl.gz, plus <table>.done (row count) per week."""

    def __init__(self, name):
        self.name, self.files, self.counts = name, {}, {}
        for old in OUT.glob(f"orion_week_*/{name}.*"):   # leftovers of an interrupted run
            old.unlink()

    def write(self, rows):
        by_week = {}
        for r in rows:
            by_week.setdefault(iso_week(r), []).append(json.dumps(r, default=str) + "\n")
        for wk, lines in by_week.items():
            if wk not in self.files:
                d = OUT / f"orion_week_{wk}"
                d.mkdir(parents=True, exist_ok=True)
                self.files[wk] = gzip.open(d / f"{self.name}.jsonl.gz", "wt", encoding="utf-8")
            self.files[wk].writelines(lines)
            self.counts[wk] = self.counts.get(wk, 0) + len(lines)

    def close(self):
        for wk, f in self.files.items():
            f.close()
            (OUT / f"orion_week_{wk}" / f"{self.name}.done").write_text(f"{self.counts[wk]} rows\n")
        return dict(sorted(self.counts.items()))


def split_existing(name, log=print):
    """A table pulled before the weekly layout (one file) -> weekly folders; the single file is removed."""
    path = OUT / f"{name}.jsonl.gz"
    if not path.exists():
        return
    w = WeeklyWriter(name)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        batch = []
        for line in f:
            batch.append(json.loads(line))
            if len(batch) == 100_000:
                w.write(batch)
                batch = []
        w.write(batch)
    counts = w.close()
    path.unlink()
    log(f"  {name:<44} split into {len(counts)} weeks ({sum(counts.values()):,} rows)")


def pull(client, name, sql, p, scan_bytes, max_gb, log=print):
    done = OUT / f"{name}.done"
    if done.exists():
        split_existing(name, log)
        log(f"  {name:<44} already done ({done.read_text().strip()})")
        return
    cfg = bigquery.QueryJobConfig(query_parameters=p, maximum_bytes_billed=int(math.ceil(scan_bytes * 1.1)) + 10**7)
    job = client.query(sql, job_config=cfg)
    result = job.result()
    try:   # Storage Read API: ~20x faster than REST paging
        from google.cloud import bigquery_storage
        batches = (b.to_pylist() for b in result.to_arrow_iterable(
            bqstorage_client=bigquery_storage.BigQueryReadClient()))
    except Exception:
        batches = ([dict(r) for r in page] for page in job.result(page_size=50_000).pages)
    n, step = 0, 1_000_000
    out = WeeklyWriter(name)
    for rows in batches:
        out.write(rows)
        n += len(rows)
        if n >= step:
            step += 1_000_000
            gb = folder_gb()
            log(f"    {name}: {n:,} rows, folder {gb:.1f} GB")
            if gb > max_gb:
                raise SystemExit(f"stopped: pull folder passed {max_gb} GB (resume after freeing space)")
    weeks = out.close()
    billed = (job.total_bytes_billed or 0) / 1e9
    done.write_text(f"{n} rows, {billed:.1f} GB billed, weeks {', '.join(f'{k}: {v}' for k, v in weeks.items())}\n")
    log(f"  {name:<44} {n:,} rows, {billed:.1f} GB billed -> {len(weeks)} weekly folders")


def topup(a):
    """Resolve every SNOW ticket device again (the SNOW pull grew) and pull the core tables for the new ones only."""
    global OUT
    client = bigquery.Client(project=QUERY_PROJECT)
    old = set(pd.read_parquet(C.DEVICES, columns=["host"])["host"].dropna()) | \
        set(pd.read_csv(earlier("option_a", "resolved_ticket_devices.csv"))["host"].dropna())
    snow_hosts, snow_serials, _ = incident_identity()
    rp = params(snow_hosts=snow_hosts, snow_serials=snow_serials)
    scans = {"resolve_ticket_devices": dry(client, resolve_sql(), rp)}
    tp = params(hosts=old)   # scan size does not depend on the host list (unpartitioned views)
    scans.update({t: dry(client, sql_for(t, False), tp) for t in CORE})
    total = sum(scans.values())
    for name, b in scans.items():
        print(f"  {name:<44} {b / 1e9:9.1f} GB  ${b / 1e12 * USD_PER_TB:6.2f}")
    print(f"  {'TOTAL':<44} {total / 1e9:9.1f} GB  ${total / 1e12 * USD_PER_TB:6.2f}")
    if not a.approved:
        print("Dry run only. Re-run with --approved to pull.")
        return
    OUT = TOPUP
    OUT.mkdir(parents=True, exist_ok=True)
    res = OUT / "resolved_ticket_devices.csv"
    if not res.exists():
        cfg = bigquery.QueryJobConfig(query_parameters=rp,
                                      maximum_bytes_billed=int(scans["resolve_ticket_devices"] * 1.1) + 10**7)
        rows = client.query(resolve_sql(), job_config=cfg).result()
        pd.DataFrame([dict(r) for r in rows], columns=["host", "serial"]).to_csv(res, index=False)
    new = set(pd.read_csv(res)["host"].dropna()) - old
    print(f"SNOW ticket devices in Orion: {pd.read_csv(res)['host'].nunique():,}; new (not pulled before): {len(new):,}")
    if not new:
        return
    np_ = params(hosts=new)
    for t in CORE:
        pull(client, t, sql_for(t, False), np_, scans[t], a.max_gb)
    print(f"Done. Top-up folder {folder_gb():.2f} GB at {OUT.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--approved", action="store_true", help="Run the real pull (costs money).")
    ap.add_argument("--message", action="store_true", help="Include system-event message text (for Drain3).")
    ap.add_argument("--max-gb", type=float, default=18.0, help="Stop if the pull folder passes this size.")
    ap.add_argument("--topup", action="store_true",
                    help="Core telemetry tables only, for SNOW ticket devices not in the main pull (new SNOW weeks).")
    a = ap.parse_args()
    if a.topup:
        return topup(a)

    client = bigquery.Client(project=QUERY_PROJECT)
    monitored = set(pd.read_parquet(C.DEVICES, columns=["host"])["host"].dropna())
    snow_hosts, snow_serials, _ = incident_identity()
    rp = params(snow_hosts=snow_hosts, snow_serials=snow_serials)
    plan = {"window": [START, END], "monitored_devices": len(monitored), "snow_hosts": len(snow_hosts),
            "snow_serials": len(snow_serials), "message": a.message, "queries": {}}
    plan["queries"]["resolve_ticket_devices"] = dry(client, resolve_sql(), rp)

    if a.approved:
        OUT.mkdir(parents=True, exist_ok=True)
        res = OUT / "resolved_ticket_devices.csv"
        if not res.exists():
            cfg = bigquery.QueryJobConfig(query_parameters=rp, maximum_bytes_billed=int(
                plan["queries"]["resolve_ticket_devices"] * 1.1) + 10**7)
            rows = client.query(resolve_sql(), job_config=cfg).result()
            pd.DataFrame([dict(r) for r in rows], columns=["host", "serial"]).to_csv(res, index=False)
        hosts = monitored | set(pd.read_csv(res)["host"].dropna())
    else:
        hosts = monitored   # dry-run scan does not depend on the host list (unpartitioned views)
    plan["devices_to_pull"] = len(hosts)
    tp = params(hosts=hosts)
    for t in TABLES:
        plan["queries"][t] = dry(client, sql_for(t, a.message), tp)

    total = sum(plan["queries"].values())
    plan["total_gb"], plan["usd_list_price"] = total / 1e9, total / 1e12 * USD_PER_TB
    print(f"Window {START}..{END} | devices {len(hosts):,} (monitored {len(monitored):,}"
          + (")" if not a.approved else f" + resolved ticket devices)") + f" | message text: {a.message}")
    for name, b in plan["queries"].items():
        print(f"  {name:<44} {b / 1e9:9.1f} GB  ${b / 1e12 * USD_PER_TB:6.2f}")
    print(f"  {'TOTAL':<44} {total / 1e9:9.1f} GB  ${plan['usd_list_price']:6.2f} (list price ${USD_PER_TB}/TB)")
    PLAN.parent.mkdir(parents=True, exist_ok=True)
    PLAN.write_text(json.dumps(plan, indent=2))
    print(f"Plan written to {PLAN.relative_to(ROOT)}")
    if not a.approved:
        print("Dry run only. Nothing was pulled or billed. Re-run with --approved after the spend is confirmed.")
        return

    for t in TABLES:
        pull(client, t, sql_for(t, a.message), tp, plan["queries"][t], a.max_gb)
    print(f"Done. Pull folder {folder_gb():.1f} GB at {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
