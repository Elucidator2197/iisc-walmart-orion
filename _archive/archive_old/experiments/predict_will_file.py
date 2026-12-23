#!/usr/bin/env python3
"""Predict WILL-FILE-INCIDENT from pre-incident temporal telemetry (the early-warning test).

Question: does a device's degradation trend in the days BEFORE a ticket predict that a
ticket is coming? This is telemetry's natural job (no ticket text exists yet), so the
earlier hardware/software ablation's null result does not apply here.

  Positive (label 1): incident devices, temporal features from before their ticket
                      (data/temporal_features_incidents.csv).
  Negative (label 0): clean control devices, same temporal features over a comparable
                      window (reference date sampled from the incident date distribution).

We train tuned classifiers, evaluate on a held-out test set with ROC-AUC / PR-AUC, and
report which degradation features matter most.
"""

import csv
import json
import os
import random

import numpy as np

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

import build_temporal_features as tf

INCIDENT_CSV = "data/temporal_features_incidents.csv"
CONTROLS_DIR = os.path.join(tf.MONTHLY, "controls")
REPORT = "outputs/predict/predict_will_file_report.txt"
RANDOM_STATE = 42

FEATURE_COLS = [f"{m}_{f}" for m in tf.METRICS
                for f in ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum", "n")]


def load_positives():
    rows = []
    with open(INCIDENT_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(([float(r[c]) for c in FEATURE_COLS], tf.parse_date(r["opened_at"])))
    features = [x for x, _ in rows]
    opened = [d for _, d in rows if d]
    return np.array(features, dtype=float), opened


def control_hosts():
    hosts = set()
    path = os.path.join(CONTROLS_DIR, "device_daily_detail.jsonl")
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                hosts.add(tf.short_host(json.loads(line).get("computer_name")))
            except json.JSONDecodeError:
                continue
    hosts.discard("")
    return sorted(hosts)


def build_control_features(opened_dates):
    """Assign each control a reference date sampled from the incident date distribution."""
    random.seed(RANDOM_STATE)
    hosts = control_hosts()
    targets = {h: random.choice(opened_dates) for h in hosts}
    series = tf.stream_series(targets, base="controls")
    rows = []
    from datetime import timedelta
    for host, ref in targets.items():
        if host not in series:
            continue
        start, end = ref - timedelta(days=tf.LOOKBACK), ref - timedelta(days=tf.GAP)
        vec, any_data = [], False
        for metric in tf.METRICS:
            window = [(d, v) for d, v in series[host].get(metric, []) if start <= d <= end]
            if window:
                any_data = True
            feats = tf.temporal_features(window)
            vec.extend(feats[f] for f in ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum", "n"))
        if any_data:
            rows.append(vec)
    return np.array(rows, dtype=float)


def main():
    print("Loading positives (incident devices)...")
    x_pos, opened = load_positives()
    print(f"  positives: {len(x_pos):,}")

    print("Building control (negative) temporal features...")
    x_neg = build_control_features(opened)
    print(f"  negatives: {len(x_neg):,}")

    x = np.vstack([x_pos, x_neg])
    y = np.array([1] * len(x_pos) + [0] * len(x_neg))
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.30, stratify=y, random_state=RANDOM_STATE)

    scaler = StandardScaler().fit(x_train)
    xtr, xte = scaler.transform(x_train), scaler.transform(x_test)

    results = {}
    # Logistic Regression (interpretable) and Random Forest (nonlinear) - both class-balanced.
    logreg = LogisticRegression(max_iter=2000, class_weight="balanced").fit(xtr, y_train)
    results["Logistic Regression"] = {
        "roc_auc": float(roc_auc_score(y_test, logreg.predict_proba(xte)[:, 1])),
        "pr_auc": float(average_precision_score(y_test, logreg.predict_proba(xte)[:, 1])),
    }
    rf = RandomForestClassifier(n_estimators=300, class_weight="balanced", n_jobs=-1, random_state=RANDOM_STATE).fit(x_train, y_train)
    rf_proba = rf.predict_proba(x_test)[:, 1]
    results["Random Forest"] = {
        "roc_auc": float(roc_auc_score(y_test, rf_proba)),
        "pr_auc": float(average_precision_score(y_test, rf_proba)),
    }

    importances = sorted(zip(FEATURE_COLS, rf.feature_importances_), key=lambda kv: kv[1], reverse=True)

    write_report(len(x_pos), len(x_neg), len(y_train), len(y_test), results, importances)
    print(f"\nWrote {REPORT}")
    for name, m in results.items():
        print(f"  {name:<22} ROC-AUC={m['roc_auc']:.3f}  PR-AUC={m['pr_auc']:.3f}")


def write_report(n_pos, n_neg, n_train, n_test, results, importances):
    lines = []
    add = lines.append
    add("=" * 92)
    add("EARLY-WARNING TEST - does pre-incident telemetry predict incident-filing?")
    add("=" * 92)
    from datetime import datetime
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    add("\n1. SETUP")
    add(f"  Positives (incident devices): {n_pos:,}   Negatives (clean controls): {n_neg:,}")
    add(f"  Train/test: {n_train:,}/{n_test:,} (stratified, seed {RANDOM_STATE})")
    add(f"  Features: temporal trend/slope/CUSUM/volatility for {', '.join(tf.METRICS)}")
    add(f"  Window: [{tf.LOOKBACK}d before, {tf.GAP}d before] the incident (no leakage from the incident itself).")

    add("\n2. RESULTS (held-out test)")
    add(f"  {'Model':<22} {'ROC-AUC':>9} {'PR-AUC':>9}")
    for name, m in results.items():
        add(f"  {name:<22} {m['roc_auc']:>9.3f} {m['pr_auc']:>9.3f}")

    best = max(results.values(), key=lambda m: m["roc_auc"])["roc_auc"]
    add("\n3. TOP DEGRADATION FEATURES (Random Forest importance)")
    for name, imp in importances[:12]:
        add(f"  {name:<22} {imp:.4f}")

    add("\n4. INTERPRETATION")
    if best >= 0.70:
        add(f"  Telemetry DOES carry early-warning signal (ROC-AUC {best:.2f}). Pre-incident degradation")
        add("  trends separate soon-to-file devices from healthy ones - this justifies the Predict stage.")
    elif best >= 0.60:
        add(f"  Telemetry carries MODERATE early-warning signal (ROC-AUC {best:.2f}) - useful in combination,")
        add("  better than the snapshot signals, but not a standalone predictor yet.")
    else:
        add(f"  Even with temporal features, telemetry is a WEAK predictor here (ROC-AUC {best:.2f}). Honest")
        add("  finding: for this device population, degradation trends do not strongly precede tickets.")
    add("  Note: control reference dates are sampled from the incident date distribution; a device-matched")
    add("  design would tighten this further.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
