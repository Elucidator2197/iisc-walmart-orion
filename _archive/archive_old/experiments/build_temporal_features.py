#!/usr/bin/env python3
"""Build temporal DEGRADATION features per device from the monthly Orion pull.

Hypothesis to test later: a device that is about to file an incident shows a
worsening trend in the days before the ticket. Snapshot features can't see a trend,
so here we build features from each device's DAILY time series over a pre-incident
window: slope (is it getting worse?), net change, volatility, CUSUM drift, and simple
stats - for health score, CPU, memory, disk, event rate, and crashes.

Leakage control: for incident devices we use only telemetry from
[opened - LOOKBACK, opened - GAP], i.e. we STOP a few days before the incident so the
features reflect the run-up, not the incident itself.

Output: data/temporal_features_incidents.csv  (one row per incident device, label=1)
"""

import csv
import glob
import json
import os
import re
from collections import defaultdict
from datetime import datetime, timedelta

import numpy as np

MONTHLY = "data/monthly_pull"
OUT = "data/temporal_features_incidents.csv"
LOOKBACK = 30   # days of history before the incident
GAP = 3         # stop this many days before the incident (avoid leakage)

# Which daily series we build, and where each value comes from.
# (table, value_field, feature_name, aggregate_per_day)
PERF_SUMMARY = "device_performance_daily_summary"
EVENT_SUMMARY = "device_performance_event_daily_summary"
CRASH_LOG = "application_crash_daily_log"
DEVICE_DETAIL = "device_daily_detail"

METRICS = [
    "perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util", "mem_pressure",
    "disk_pct", "disk_free", "uptime",
    "event_total", "event_netlat", "event_appcrash", "event_mem", "event_netoutage",
    "crash_count",
]

# event_category values we track as their own series (rest fold into event_total).
EVENT_CATS = {"netlat": "event_netlat", "appcrash": "event_appcrash",
              "mem": "event_mem", "netoutage": "event_netoutage"}


def short_host(name):
    return str(name or "").strip().lower().split(".")[0]


def to_number(value):
    m = re.findall(r"-?\d+(?:\.\d+)?", str(value))
    if not m:
        return None
    nums = [float(x) for x in m]
    return (nums[0] + nums[1]) / 2 if len(nums) >= 2 else nums[0]  # bucket midpoint or value


def parse_date(value):
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def load_incident_targets():
    """short_host -> earliest incident opened_at (datetime)."""
    targets = {}
    for path in glob.glob(os.path.join(MONTHLY, "snow_incidents_week_*.jsonl")):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    inc = json.loads(line)
                except json.JSONDecodeError:
                    continue
                host = short_host(inc.get("cmdb_ci"))
                opened = parse_date(inc.get("opened_at") or inc.get("sys_created_on"))
                if host and opened:
                    if host not in targets or opened < targets[host]:
                        targets[host] = opened
    return targets


def stream_series(targets, base="orion_week_*"):
    """Build series[host][metric] = list of (date, value) for target devices.

    base selects the source: 'orion_week_*' (incident weeks) or 'controls'.
    """
    series = defaultdict(lambda: defaultdict(list))
    # daily aggregates that need summing per (host, date)
    event_daily = defaultdict(lambda: defaultdict(float))  # (host,date) -> metric -> sum
    crash_daily = defaultdict(float)

    def files(table):
        return glob.glob(os.path.join(MONTHLY, base, f"{table}.jsonl"))

    for path in files(PERF_SUMMARY):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                host = short_host(r.get("computer_name"))
                if host not in targets:
                    continue
                d = parse_date(r.get("load_date"))
                if not d:
                    continue
                for metric, field in (("perf_score", "performance_overall_score"),
                                      ("cpu_util", "avg_cpu_utilization"),
                                      ("cpu_kernel", "avg_cpu_kernel_utilization"),
                                      ("cpu_queue", "avg_cpu_queue_length"),
                                      ("mem_util", "avg_memory_utilization"),
                                      ("mem_pressure", "memory_pressure_avg")):
                    v = to_number(r.get(field))
                    if v is not None:
                        series[host][metric].append((d, v))

    for path in files(DEVICE_DETAIL):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                host = short_host(r.get("computer_name"))
                if host not in targets:
                    continue
                d = parse_date(r.get("load_date"))
                if not d:
                    continue
                for metric, field in (("disk_pct", "disk_used_percent"),
                                      ("disk_free", "disk_free_space_gb"),
                                      ("uptime", "device_uptime_days")):
                    v = to_number(r.get(field))
                    if v is not None:
                        series[host][metric].append((d, v))

    for path in files(EVENT_SUMMARY):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                host = short_host(r.get("computer_name"))
                if host not in targets:
                    continue
                d = parse_date(r.get("load_date"))
                v = to_number(r.get("event_match_count"))
                if d and v is not None:
                    event_daily[(host, d)]["event_total"] += v
                    cat = str(r.get("event_category") or "").lower()
                    if cat in EVENT_CATS:
                        event_daily[(host, d)][EVENT_CATS[cat]] += v

    for path in files(CRASH_LOG):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                host = short_host(r.get("computer_name"))
                if host not in targets:
                    continue
                d = parse_date(r.get("load_date"))
                v = to_number(r.get("crash_count"))
                if d and v is not None:
                    crash_daily[(host, d)] += v

    for (host, d), metrics in event_daily.items():
        for metric, v in metrics.items():
            series[host][metric].append((d, v))
    for (host, d), v in crash_daily.items():
        series[host]["crash_count"].append((d, v))
    return series


def temporal_features(points):
    """Given [(date, value)], return trend/degradation features."""
    if not points:
        return {k: 0.0 for k in ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum", "n")}
    points = sorted(points)
    days = np.array([(d - points[0][0]).days for d, _ in points], dtype=float)
    vals = np.array([v for _, v in points], dtype=float)
    slope = float(np.polyfit(days, vals, 1)[0]) if len(vals) >= 2 and np.ptp(days) > 0 else 0.0
    target = float(np.median(vals))
    running, peak = 0.0, 0.0
    for v in vals:  # sustained deviation below the device's own median
        running = max(0.0, running + (target - v))
        peak = max(peak, running)
    return {"mean": float(vals.mean()), "min": float(vals.min()), "max": float(vals.max()),
            "std": float(vals.std()), "first": float(vals[0]), "last": float(vals[-1]),
            "delta": float(vals[-1] - vals[0]), "slope": slope, "cusum": peak, "n": float(len(vals))}


def main():
    print("Loading incident targets...")
    targets = load_incident_targets()
    print(f"  unique incident devices: {len(targets):,}")

    print("Streaming daily telemetry series...")
    series = stream_series(targets)
    print(f"  devices with telemetry: {len(series):,}")

    fieldnames = ["hostname", "opened_at", "label"]
    for metric in METRICS:
        for feat in ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum", "n"):
            fieldnames.append(f"{metric}_{feat}")

    written = 0
    with open(OUT, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=fieldnames)
        writer.writeheader()
        for host, opened in targets.items():
            if host not in series:
                continue
            start = opened - timedelta(days=LOOKBACK)
            end = opened - timedelta(days=GAP)  # stop before the incident (no leakage)
            row = {"hostname": host, "opened_at": opened.strftime("%Y-%m-%d"), "label": 1}
            any_data = False
            for metric in METRICS:
                window = [(d, v) for d, v in series[host].get(metric, []) if start <= d <= end]
                if window:
                    any_data = True
                feats = temporal_features(window)
                for feat, val in feats.items():
                    row[f"{metric}_{feat}"] = round(val, 4)
            if any_data:
                writer.writerow(row)
                written += 1

    print(f"Wrote {OUT}: {written:,} incident devices with pre-incident temporal features.")


if __name__ == "__main__":
    main()
