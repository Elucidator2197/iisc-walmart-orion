"""Stage 1 - Ingest: raw SNOW + Orion JSONL -> compact, de-duplicated Parquet tables.

Fixes two issues found in the research scripts:
  * Orion reports counts as range buckets ("1-4", "100-199"); the old parser read the
    "-4" as a negative number. parse_value() returns the bucket midpoint.
  * Incident devices appear in several overlapping weekly pulls, so their days were
    counted repeatedly (the "data density" confound). Here every (device, day) is unique.
"""

import glob
import gzip
import json
import os
import re
import zlib
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.common.config import module_settings as _cfg

PERF_FIELDS = _cfg("data", "ingest")["PERF_FIELDS"]
DETAIL_FIELDS = _cfg("data", "ingest")["DETAIL_FIELDS"]
EVENT_CATS = _cfg("data", "ingest")["EVENT_CATS"]
COUNT_METRICS = _cfg("data", "ingest")["COUNT_METRICS"]
DEVICE_ATTRS = _cfg("data", "ingest")["DEVICE_ATTRS"]
INCIDENT_FIELDS = _cfg("data", "ingest")["INCIDENT_FIELDS"]
JUNK_SERIALS = _cfg("data", "ingest")["JUNK_SERIALS"]

_NUM = _cfg("data", "ingest")["_NUM"]
_RANGE = _cfg("data", "ingest")["_RANGE"]
_MISSING = _cfg("data", "ingest")["_MISSING"]


def parse_value(raw):
    """Orion value -> float. Handles buckets, units ('C: 34%', '157 GB') and sentinels."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw == raw else None
    s = str(raw).strip()
    low = s.lower()
    if low in _MISSING or low.startswith("not available") or "error" in low:
        return None
    if low.startswith("less than"):
        m = _NUM.search(s)
        return float(m.group()) / 2 if m else None
    m = _RANGE.match(s)
    if m:
        return (float(m.group(1)) + float(m.group(2))) / 2
    m = _NUM.search(s)
    return float(m.group()) if m else None


def short_host(name):
    return str(name or "").strip().lower().split(".")[0]


def _rows(path):
    path = str(path)
    with (gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")) as f:
        for line in f:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def _read_table(args):
    """Worker: parse one telemetry file into compact per-(host, day) dictionaries."""
    path, table = args
    daily, counts, attrs, present = {}, defaultdict(dict), {}, set()
    for r in _rows(path):
        host = short_host(r.get("computer_name"))
        day = str(r.get("load_date") or "")[:10]
        if not host or len(day) != 10:
            continue
        present.add((host, day))
        if table == "device_performance_daily_summary":
            vals = {m: parse_value(r.get(f)) for m, f in PERF_FIELDS.items()}
            daily.setdefault((host, day), {}).update({k: v for k, v in vals.items() if v is not None})
        elif table == "device_daily_detail":
            vals = {m: parse_value(r.get(f)) for m, f in DETAIL_FIELDS.items()}
            daily.setdefault((host, day), {}).update({k: v for k, v in vals.items() if v is not None})
            if host not in attrs or day >= attrs[host]["_day"]:
                attrs[host] = {"_day": day, **{a: r.get(a) for a in DEVICE_ATTRS},
                               "ram_gb": parse_value(r.get("ram_gb")),
                               "reboot_required": r.get("reboot_required")}
        elif table == "device_performance_event_daily_summary":
            v = parse_value(r.get("event_match_count"))
            cat = str(r.get("event_category") or "").lower()
            if v is not None and cat and not cat.startswith("["):
                key = ("evt", cat)
                counts[(host, day)][key] = max(counts[(host, day)].get(key, 0.0), v)
        elif table == "application_crash_daily_log":
            v = parse_value(r.get("crash_count"))
            proc = str(r.get("process_name") or "")
            if v is not None:
                key = ("crash", proc)
                counts[(host, day)][key] = max(counts[(host, day)].get(key, 0.0), v)
    return table, daily, dict(counts), attrs, present


def _read_incidents(path):
    out = []
    for r in _rows(path):
        rec = {k: r.get(k) for k in INCIDENT_FIELDS}
        rec["host"] = short_host(r.get("cmdb_ci"))
        for k in ("description", "close_notes"):
            rec[k] = str(rec[k] or "")[:1500]
        out.append(rec)
    return out


def telemetry_files():
    tables = ["device_performance_daily_summary", "device_daily_detail",
              "device_performance_event_daily_summary", "application_crash_daily_log"]
    from orion_ew.data import store as ST     # raw files under the data root (store or legacy layout)
    jobs = []
    if all(ST.pull_complete("option_a", t) for t in tables):
        # One pull for every device over 27 Jul - 9 Oct (S0); supersedes the older per-pool pulls.
        from orion_ew.data.acquire import control_hosts
        jobs = [(None, str(p), t) for t in tables for p in ST.orion_files(t, "option_a")]
        # core tables for ticket devices first seen in later SNOW weeks
        if all(ST.pull_complete("option_a_topup", t) for t in tables):
            jobs += [(None, str(p), t) for t in tables for p in ST.orion_files(t, "option_a_topup")]
        return sorted(jobs, key=lambda j: -os.path.getsize(j[1])), set(control_hosts())
    for pool, pull in (("incident_pull", "sep_incident_pull"), ("control_pull", "sep_controls")):
        for table in tables:
            for path in ST.orion_files(table, pull):
                jobs.append((pool, str(path), table))
    # Largest files first so the pool stays busy.
    return sorted(jobs, key=lambda j: -os.path.getsize(j[1])), None


def ingest_telemetry(log=print, jobs=None, tel_out=None, dev_out=None):
    """jobs/tel_out/dev_out: ingest another pull (e.g. the fresh controls) into separate files."""
    if jobs is None:
        jobs, controls = telemetry_files()
    else:
        controls = None
    tel_out, dev_out = tel_out or C.TELEMETRY, dev_out or C.DEVICES
    log(f"  parsing {len(jobs)} telemetry files in parallel" + (" (option-A weekly pull)" if controls else "") + "...")
    daily, counts, attrs, present, pool_of = {}, defaultdict(dict), {}, set(), {}
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        results = ex.map(_read_table, [(p, t) for _, p, t in jobs])
        for (pool, path, _), (table, d, c, a, pres) in zip(jobs, results):
            for key, vals in d.items():
                daily.setdefault(key, {}).update(vals)
            for key, vals in c.items():
                slot = counts[key]
                for k, v in vals.items():
                    slot[k] = max(slot.get(k, 0.0), v)
            for host, rec in a.items():
                if host not in attrs or rec["_day"] >= attrs[host]["_day"]:
                    attrs[host] = rec
            present |= pres
            for host, _ in pres:
                if controls is not None:
                    pool_of[host] = "control_pull" if host in controls else "incident_pull"
                elif pool_of.get(host) != "incident_pull":
                    pool_of[host] = pool
            log(f"    done {table} ({pool or os.path.basename(os.path.dirname(path))})")

    rows = []
    for host, day in present:
        vals = daily.get((host, day), {})
        row = {"host": host, "date": day}
        row.update({m: vals.get(m, np.nan) for m in list(PERF_FIELDS) + list(DETAIL_FIELDS)})
        evt = counts.get((host, day), {})
        row["event_total"] = sum(v for (kind, _), v in evt.items() if kind == "evt")
        for cat, metric in EVENT_CATS.items():
            row[metric] = evt.get(("evt", cat), 0.0)
        row["crash_count"] = sum(v for (kind, _), v in evt.items() if kind == "crash")
        rows.append(row)

    tel = pd.DataFrame(rows)
    tel["date"] = pd.to_datetime(tel["date"], errors="coerce")
    tel = tel.dropna(subset=["date"]).sort_values(["host", "date"]).reset_index(drop=True)
    for m in C.METRICS:
        tel[m] = tel[m].astype("float32")
    tel.to_parquet(tel_out, index=False)

    dev = pd.DataFrame([{"host": h, **{k: v for k, v in rec.items() if k != "_day"},
                         "last_detail_date": rec["_day"]} for h, rec in attrs.items()])
    known = pd.DataFrame({"host": list(pool_of), "pool": list(pool_of.values())})
    dev = known.merge(dev, on="host", how="left") if len(dev) else known
    span = tel.groupby("host")["date"].agg(first_seen="min", last_seen="max", days_reported="nunique")
    dev = dev.merge(span, on="host", how="left")
    for col in dev.columns:
        if dev[col].dtype == object:
            dev[col] = dev[col].astype("string")
    dev.to_parquet(dev_out, index=False)
    log(f"  telemetry: {len(tel):,} device-days across {tel['host'].nunique():,} devices")
    return tel, dev


def link_serials(inc, dev):
    """Tickets whose CI name is not a monitored hostname are linked by the device serial number."""
    sn = dev[["host", "serial_number"]].dropna()
    sn = sn.assign(sn=sn["serial_number"].str.strip().str.lower())
    sn = sn[~sn["sn"].isin(JUNK_SERIALS)]
    owners = sn.groupby("sn")["host"].nunique()
    s2h = sn[sn["sn"].isin(owners[owners == 1].index)].drop_duplicates("sn").set_index("sn")["host"]
    inc["ci_host"] = inc["host"]
    known = inc["host"].isin(set(dev["host"])).to_numpy()
    via = inc["u_serial_number"].fillna("").str.strip().str.lower().map(s2h)
    use = ~known & via.notna().to_numpy()
    inc.loc[use, "host"] = via[use]
    inc["match"] = np.where(known, "hostname", np.where(use, "serial", "none"))
    return inc


def ingest_incidents(log=print, dev=None, out=None):
    """out: write elsewhere than artifacts/incidents.parquet (checks)."""
    from orion_ew.data import store as ST
    paths = [str(p) for p in ST.snow_files()]
    with ProcessPoolExecutor(max_workers=min(4, len(paths) or 1)) as ex:
        records = [r for chunk in ex.map(_read_incidents, paths) for r in chunk]
    inc = pd.DataFrame(records).drop_duplicates(subset=["number"], keep="last")
    for col in ("opened_at", "resolved_at", "closed_at"):
        inc[col] = pd.to_datetime(inc[col], errors="coerce")
    inc = inc.dropna(subset=["opened_at"]).reset_index(drop=True)
    for col in inc.columns:
        if inc[col].dtype == object:
            inc[col] = inc[col].astype("string")
    if dev is None and C.DEVICES.exists():
        dev = pd.read_parquet(C.DEVICES)
    if dev is not None:
        inc = link_serials(inc, dev)
        by = inc["match"].value_counts()
        log(f"  linked to monitored devices: {by.get('hostname', 0):,} by hostname + {by.get('serial', 0):,} by "
            f"serial number ({inc.loc[inc['match'] == 'serial', 'host'].nunique():,} devices)")
    for col in ("ci_host", "match", "host"):
        if col in inc:
            inc[col] = inc[col].astype("string")
    inc.to_parquet(out or C.INCIDENTS, index=False)
    log(f"  incidents: {len(inc):,} unique tickets, {inc['host'].replace('', pd.NA).nunique():,} devices")
    return inc


# ------------------------------------------------------------------ extra Orion tables (local twin of acquire.py)
CATEGORY_KEYS = _cfg("data", "ingest")["CATEGORY_KEYS"]
HEALTH = _cfg("data", "ingest")["HEALTH"]


def _system_metrics(r):
    src, lvl, eid = r.get("source") or "", r.get("level") or "", str(r.get("event_id") or "")
    out = []
    if src == "Microsoft-Windows-StorDiag" and lvl == "Error":
        out.append("sys_storage_err")
    if src == "Microsoft-Windows-WHEA-Logger":
        out.append("sys_whea")
    if src == "Microsoft-Windows-Kernel-Power" and eid == "41":
        out.append("sys_unexpected_shutdown")
    if src == "Microsoft-Windows-WindowsUpdateClient" and eid == "20":
        out.append("sys_update_fail")
    if src == "Microsoft-Windows-Kernel-PnP" and lvl == "Warning":
        out.append("sys_pnp_warn")
    if src == "Microsoft-Windows-Kernel-Processor-Power" and eid == "37":
        out.append("sys_cpu_throttle")
    if src == "ACPI":
        out.append("sys_acpi_err")
    if src == "Microsoft-Windows-DriverFrameworks-UserMode" and lvl == "Critical":
        out.append("sys_driver_critical")
    if lvl in ("Error", "Critical"):
        out.append("sys_errors_total")
    return out


def _json_num(raw, key):
    s = str(raw or "").strip()
    if not s.startswith("{"):
        return None
    try:
        v = json.loads(s).get(key)
    except (json.JSONDecodeError, AttributeError):
        return None
    return parse_value(v)


def _read_extra(args):
    """Worker: one extra table -> {(host, day): {metric: value | set}} using the acquire.py aggregation."""
    path, table = args
    agg, present = defaultdict(dict), set()

    def put(key, metric, v, how):
        if v is None:
            return
        slot = agg[key]
        if how == "set":
            slot.setdefault(metric, set()).add(v)
        elif how == "sum":
            slot[metric] = slot.get(metric, 0.0) + v
        else:
            old = slot.get(metric)
            slot[metric] = v if old is None else (max(old, v) if how == "max" else min(old, v))

    for r in _rows(path):
        host = short_host(r.get("computer_name"))
        day = str(r.get("load_date") or "")[:10]
        if not host or len(day) != 10:
            continue
        present.add((host, day))
        key = (host, day)
        if table == "device_performance_category_daily_detail":
            m = CATEGORY_KEYS.get(str(r.get("performance_key") or "").strip())
            if m:
                put(key, m, HEALTH.get(str(r.get("health_status") or "").strip().lower()), "max")
        elif table == "system_events_daily_log":
            # Logs repeat recent history across days: dedupe by event identity, count on the event's own date.
            tc = str(r.get("time_created") or "")
            if len(tc) < 10 or not tc[:4].isdigit():
                continue
            ident = zlib.crc32(f"{tc}|{r.get('event_id')}|{r.get('source')}".encode())
            for m in _system_metrics(r):
                put((host, tc[:10]), m, ident, "set")
        elif table == "hygiene_checks_daily_summary":
            ad = r.get("additional_data")
            put(key, "hyg_disk_errors", _json_num(ad, "totalDiskErrors"), "max")
            put(key, "hyg_smart_errors", _json_num(ad, "smartErrors"), "max")
            put(key, "hyg_bad_block_pct", _json_num(ad, "badBlockPercent"), "max")
            if str(r.get("status") or "").strip() == "Non-Compliant":
                put(key, "hyg_noncompliant", 1.0, "sum")
        elif table == "battery_daily_detail":
            full, design = parse_value(r.get("current_full_charge_capacity_mwh")), parse_value(r.get("designed_capacity_mwh"))
            put(key, "bat_health_pct", 100 * full / design if full is not None and design else None, "min")
            put(key, "bat_cycles", parse_value(r.get("battery_cycle_count")), "max")
        elif table == "device_driver_errors_daily_detail":
            d = str(r.get("driver_id") or "")
            if d and d != "[no results]":
                put(key, "drv_errors", d, "set")
        elif table == "application_performance_daily_summary":
            name, v = r.get("metric_name"), parse_value(r.get("metric_value"))
            if name == "Daily Application Crashes" and v and v > 0:
                put(key, "app_crashing_apps", str(r.get("application_name")), "set")
            elif name == "Average Daily Memory":
                put(key, "app_max_mem", v, "max")
        elif table == "top_process_metric_daily_detail":
            if r.get("metric_category") == "Avg CPU Kernel":
                put(key, "proc_max_kernel", parse_value(r.get("metric")), "max")
        elif table == "wireless_network_daily_detail":
            if r.get("ssid") != ":Wired:":
                put(key, "wifi_signal", parse_value(r.get("signal_strength")), "min")
    return dict(agg), present


EXTRA_TABLES = _cfg("data", "ingest")["EXTRA_TABLES"]
COUNTED = _cfg("data", "ingest")["COUNTED"]   # 0 on a reported day with no rows


def ingest_extra(log=print):
    """Extra tables -> artifacts/telemetry_extra.parquet, from the September per-ticket-week pull only (as before the
    data store; the October option-A files of these tables are in data/daily/extra/ but are not used here, because
    switching would change tuning study 7's inputs - a decision, not a refactor)."""
    from orion_ew.data import store as ST
    jobs = sorted([(str(p), t) for t in EXTRA_TABLES for p in ST.orion_files(t, "sep_incident_pull")],
                  key=lambda j: -os.path.getsize(j[0]))
    log(f"  parsing {len(jobs)} extra-table files in parallel...")
    merged, present = defaultdict(dict), set()
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        for (path, table), (agg, pres) in zip(jobs, ex.map(_read_extra, jobs)):
            present |= pres
            for key, vals in agg.items():
                slot = merged[key]
                for m, v in vals.items():
                    old = slot.get(m)
                    if isinstance(v, set):
                        slot[m] = v if old is None else old | v
                    elif old is None:
                        slot[m] = v
                    elif m == "hyg_noncompliant":
                        slot[m] = max(old, v)   # the same day can appear in two weekly pulls
                    else:
                        slot[m] = min(old, v) if m in ("bat_health_pct", "wifi_signal") else max(old, v)
            log(f"    done {table} ({os.path.basename(os.path.dirname(path))})")
    sys_metrics = [m for m in C.EXTRA_METRICS if m.startswith("sys_")]
    rows = []
    for host, day in present:
        vals = merged.get((host, day), {})
        row = {"host": host, "date": day}
        for m in C.EXTRA_METRICS:
            v = vals.get(m)
            v = float(len(v)) if isinstance(v, set) else v
            row[m] = 0.0 if v is None and (m in COUNTED or m in sys_metrics) else (np.nan if v is None else v)
        rows.append(row)
    ext = pd.DataFrame(rows)
    ext["date"] = pd.to_datetime(ext["date"], errors="coerce")
    ext = ext.dropna(subset=["date"]).sort_values(["host", "date"]).reset_index(drop=True)
    for m in C.EXTRA_METRICS:
        ext[m] = ext[m].astype("float32").replace([np.inf, -np.inf], np.nan)
    ext.to_parquet(C.TELEMETRY_EXTRA, index=False)
    log(f"  extra telemetry: {len(ext):,} device-days across {ext['host'].nunique():,} devices")
    return ext


def _read_profiles(path):
    keys = ("model", "manufacturer", "chassis_type", "operating_system")
    out = {}
    for r in _rows(path):
        host = short_host(r.get("computer_name"))
        day = str(r.get("load_date") or "")[:10]
        if host and len(day) == 10:
            out[(host, day)] = tuple(r.get(k) for k in keys)
    return out


def profile_history(log=print, jobs=None, out_path=None):
    """V2: (host, day, model, manufacturer, chassis_type, operating_system), one row each time a device's profile
    changes, from every device_daily_detail row. features.profile_codes reads it as of each window end."""
    if jobs is None:
        jobs = [p for _, p, t in telemetry_files()[0] if t == "device_daily_detail"]
    seen = {}
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        for part in ex.map(_read_profiles, jobs):
            seen.update(part)
    df = pd.DataFrame([(h, d, *v) for (h, d), v in seen.items()],
                      columns=["host", "date", "model", "manufacturer", "chassis_type", "operating_system"])
    df["day"] = [int((np.datetime64(d, "D") - np.datetime64("1970-01-01", "D")).astype(int)) for d in df["date"]]
    df = df.sort_values(["host", "day"])
    cols = ["model", "manufacturer", "chassis_type", "operating_system"]
    prev = df.groupby("host")[cols].shift()
    changed = prev.isna().all(axis=1) | (df[cols].fillna("") != prev.fillna("")).any(axis=1)
    out = df.loc[changed, ["host", "day", *cols]].reset_index(drop=True)
    for c in ("host", *cols):
        out[c] = out[c].astype("string")
    out.to_parquet(out_path or C.PROFILE_HISTORY, index=False)
    n_change = int((out.groupby("host").size() > 1).sum())
    log(f"  profile history: {len(out):,} rows for {out['host'].nunique():,} devices ({n_change:,} change profile)")
    return out


def run(log=print):
    C.ARTIFACTS.mkdir(exist_ok=True)
    log("[ingest] Orion telemetry")
    _, dev = ingest_telemetry(log)
    profile_history(log)
    log("[ingest] SNOW incidents")
    ingest_incidents(log, dev)
