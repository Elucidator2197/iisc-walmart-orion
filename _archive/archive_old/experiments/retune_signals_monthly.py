#!/usr/bin/env python3
"""Re-tune Signals B and C on the NEW monthly data (detailed, per-combination reports).

Signal B (events) and Signal C (metrics) are column-subsets of the leak-free monthly
temporal dataset (both classes built identically), so we tune each subset with the shared
exhaustive harness and get full per-combination reports.
"""

import csv
import numpy as np

import tune_numeric as tn

DATASET = "data/temporal_dataset.csv"

# Signal B = event / crash metrics; Signal C = health / utilisation metrics.
SIGNAL_B_METRICS = {"event_total", "event_netlat", "event_appcrash", "event_mem",
                    "event_netoutage", "crash_count"}
SIGNAL_C_METRICS = {"perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util",
                    "mem_pressure", "disk_pct", "disk_free", "uptime"}


def load():
    with open(DATASET, encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [list(map(float, r)) for r in reader]
    data = np.array(rows, dtype=float)
    return data[:, 0].astype(int), data[:, 1:], header[1:]


def metric_of(col):
    return col.rsplit("_", 1)[0]  # 'disk_pct_slope' -> 'disk_pct'


def subset(x, feature_names, metrics):
    idx = [i for i, c in enumerate(feature_names) if metric_of(c) in metrics]
    return x[:, idx], [feature_names[i] for i in idx]


def main():
    y, x, feature_names = load()

    xb, fb = subset(x, feature_names, SIGNAL_B_METRICS)
    tn.run(xb, y, fb, "SIGNAL B (EVENTS) - MONTHLY RE-TUNE",
           "outputs/signals/signal_b_monthly_report.txt",
           "outputs/signals/signal_b_monthly_detailed.txt",
           "outputs/signals/signal_b_monthly_results.json")

    xc, fc = subset(x, feature_names, SIGNAL_C_METRICS)
    tn.run(xc, y, fc, "SIGNAL C (METRICS) - MONTHLY RE-TUNE",
           "outputs/signals/signal_c_monthly_report.txt",
           "outputs/signals/signal_c_monthly_detailed.txt",
           "outputs/signals/signal_c_monthly_results.json")


if __name__ == "__main__":
    main()
