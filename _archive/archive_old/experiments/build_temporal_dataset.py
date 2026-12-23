#!/usr/bin/env python3
"""Cache the full early-warning dataset (positives + negatives) with enriched features.

IMPORTANT: both classes are built through the SAME code path (stream_series +
temporal_features) with identical rounding. Reading pre-rounded incident features from a
CSV while computing controls at full precision created a processing "fingerprint" that
gradient boosting exploited (fake ROC-AUC ~0.97). Building both here identically fixes it.

Output: data/temporal_dataset.csv  (label + 150 features per device)
"""

import csv
import json
import os
import random
from datetime import timedelta

import build_temporal_features as tf

CONTROLS_DIR = os.path.join(tf.MONTHLY, "controls")
OUT = "data/temporal_dataset.csv"
RANDOM_STATE = 42

FEATS = ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum", "n")
FEATURE_COLS = [f"{m}_{f}" for m in tf.METRICS for f in FEATS]


def feature_vector(series_for_host, ref_date):
    """Compute the 150-feature vector for one device over its pre-incident window."""
    start, end = ref_date - timedelta(days=tf.LOOKBACK), ref_date - timedelta(days=tf.GAP)
    vec, any_data = [], False
    for metric in tf.METRICS:
        window = [(d, v) for d, v in series_for_host.get(metric, []) if start <= d <= end]
        if window:
            any_data = True
        feats = tf.temporal_features(window)
        vec.extend(round(feats[f], 6) for f in FEATS)  # identical rounding for BOTH classes
    return vec, any_data


def build_rows(targets, base, label):
    series = tf.stream_series(targets, base=base)
    rows = []
    for host, ref in targets.items():
        if host not in series:
            continue
        vec, any_data = feature_vector(series[host], ref)
        if any_data:
            rows.append([label] + vec)
    return rows


def control_targets(opened_dates):
    hosts = set()
    with open(os.path.join(CONTROLS_DIR, "device_daily_detail.jsonl"), encoding="utf-8") as f:
        for line in f:
            try:
                hosts.add(tf.short_host(json.loads(line).get("computer_name")))
            except json.JSONDecodeError:
                continue
    hosts.discard("")
    random.seed(RANDOM_STATE)
    return {h: random.choice(opened_dates) for h in sorted(hosts)}


def main():
    print("Building POSITIVE (incident) features from raw telemetry...")
    incident_targets = tf.load_incident_targets()
    pos = build_rows(incident_targets, base="orion_week_*", label=1)
    print(f"  positives: {len(pos):,}")

    print("Building NEGATIVE (control) features from raw telemetry (same code path)...")
    opened = list(incident_targets.values())
    neg = build_rows(control_targets(opened), base="controls", label=0)
    print(f"  negatives: {len(neg):,}")

    with open(OUT, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["label"] + FEATURE_COLS)
        writer.writerows(pos + neg)
    print(f"Wrote {OUT}: {len(pos) + len(neg):,} rows x {len(FEATURE_COLS)} features "
          f"({len(pos):,} positive / {len(neg):,} negative).")


if __name__ == "__main__":
    main()
