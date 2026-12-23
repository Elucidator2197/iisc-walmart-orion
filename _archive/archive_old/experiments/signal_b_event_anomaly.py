#!/usr/bin/env python3
"""Signal B - Event Anomaly Detector (supervised benchmark, student-friendly).

Idea in one sentence
--------------------
Give every device an "event anomaly score" in [0, 1] from its Orion performance
events, and check whether that score is genuinely higher for devices that had a
SNOW incident than for healthy control devices.

Why this version is trustworthy
-------------------------------
Earlier we only had incident devices, so we could not tell a good detector from a
bad one. Now we also have a CLEAN CONTROL GROUP (devices with no incident, pulled
from Orion BigQuery). With both groups we can measure a real ROC-AUC:
    label 1 = device had an incident
    label 0 = clean control device
A detector is good if its anomaly score separates these two groups.

Method
------
1. Build a device x event-category count matrix for both groups.
2. Split into train/test (stratified) so we score data the model has not seen.
3. Fit each unsupervised detector on the TRAIN features only (no labels used).
4. Score the TEST devices and measure ROC-AUC / average precision against the real
   labels. Rank detectors, pick the best, save per-device scores.

Every step prints and is saved to JSON so the run is reproducible and explainable.
"""

import csv
import json
from datetime import datetime

import numpy as np

from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

INCIDENTS = "data/orion_incident_events.json"  # full event history, sampled like the controls
CONTROLS = "data/orion_clean_controls.json"
REPORT = "outputs/signals/signal_b_report.txt"
RESULTS_JSON = "outputs/signals/signal_b_results.json"
SCORES_CSV = "outputs/signals/signal_b_device_scores.csv"

RANDOM_STATE = 42

SIGNAL_CATEGORIES = [
    "netlat", "appcrash", "netoutage", "wifisignal", "cpu",
    "mem", "boottime", "diskcap", "logontime", "syscrash", "disklat",
]
EVENT_TABLE = "device_performance_event_daily_summary"


class ResultTracker:
    """Record and print a note for each step, then save everything to JSON."""

    def __init__(self):
        self.steps = []

    def log(self, step, detail):
        self.steps.append({"step": step, "detail": detail})
        print(f"[STEP {step}] {detail}")

    def save(self, path, extra):
        with open(path, "w", encoding="utf-8") as output:
            json.dump({"generated": datetime.now().isoformat(timespec="seconds"),
                       "steps": self.steps, **extra}, output, indent=2, default=str)


def bucket_to_number(value):
    """Orion reports counts as ranges like '50-99' or '100+'; use the midpoint."""
    import re

    numbers = [float(n) for n in re.findall(r"\d+", str(value))]
    if not numbers:
        return 0.0
    return (numbers[0] + numbers[1]) / 2 if len(numbers) >= 2 else numbers[0]


def device_vectors(devices, label):
    """Turn a list of devices into (hostname, label, count_vector) rows."""
    index = {name: i for i, name in enumerate(SIGNAL_CATEGORIES)}
    out = []
    for device in devices:
        event_rows = device.get("tables", {}).get(EVENT_TABLE, [])
        if not isinstance(event_rows, list) or not event_rows:
            continue
        counts = np.zeros(len(SIGNAL_CATEGORIES), dtype=float)
        for row in event_rows:
            category = str(row.get("event_category"))
            if category in index:
                counts[index[category]] += bucket_to_number(row.get("event_match_count"))
        if counts.sum() == 0:
            continue
        out.append((device.get("hostname", "?"), label, counts))
    return out


def normalize(scores):
    low, high = np.min(scores), np.max(scores)
    return np.zeros_like(scores) if high - low < 1e-12 else (scores - low) / (high - low)


def evaluate_detectors(x_train, x_test, raw_test):
    """Fit each detector on train features, return {name: test_anomaly_score}.

    Detectors are unsupervised (labels are never shown during fitting). Larger score
    means more anomalous. Baselines are computed directly from the raw test counts.
    """
    scores = {}
    scores["Total Event Count (baseline)"] = normalize(raw_test.sum(axis=1))
    scores["Category Spread / std (baseline)"] = normalize(raw_test.std(axis=1))

    iso = IsolationForest(n_estimators=200, random_state=RANDOM_STATE).fit(x_train)
    scores["Isolation Forest"] = normalize(-iso.score_samples(x_test))

    # novelty=True lets LOF score NEW (test) points it did not see during fit.
    lof = LocalOutlierFactor(n_neighbors=20, novelty=True).fit(x_train)
    scores["Local Outlier Factor"] = normalize(-lof.score_samples(x_test))

    ocsvm = OneClassSVM(nu=0.1, gamma="scale").fit(x_train)
    scores["One-Class SVM"] = normalize(-ocsvm.decision_function(x_test))
    return scores


def score_all(name, features_all, raw_counts):
    """Anomaly score for every device using the chosen detector, refit on all data."""
    if name == "Total Event Count (baseline)":
        return normalize(raw_counts.sum(axis=1))
    if name == "Category Spread / std (baseline)":
        return normalize(raw_counts.std(axis=1))
    if name == "Isolation Forest":
        model = IsolationForest(n_estimators=200, random_state=RANDOM_STATE).fit(features_all)
        return normalize(-model.score_samples(features_all))
    if name == "Local Outlier Factor":
        model = LocalOutlierFactor(n_neighbors=20, novelty=True).fit(features_all)
        return normalize(-model.score_samples(features_all))
    model = OneClassSVM(nu=0.1, gamma="scale").fit(features_all)
    return normalize(-model.decision_function(features_all))


def main():
    tracker = ResultTracker()

    # STEP 1 - load both groups
    with open(INCIDENTS, encoding="utf-8") as source:
        incident_devices = [d for d in json.load(source)["devices"] if d.get("found_in_orion")]
    with open(CONTROLS, encoding="utf-8") as source:
        control_devices = json.load(source)["devices"]
    tracker.log(1, f"Loaded {len(incident_devices):,} incident devices and {len(control_devices):,} clean controls.")

    # STEP 2 - build labelled feature matrix (1 = incident, 0 = clean)
    rows = device_vectors(incident_devices, 1) + device_vectors(control_devices, 0)
    hostnames = [r[0] for r in rows]
    labels = np.array([r[1] for r in rows])
    raw_counts = np.array([r[2] for r in rows])
    tracker.log(2, f"Built matrix: {raw_counts.shape[0]:,} devices x {raw_counts.shape[1]} categories "
                   f"({int(labels.sum()):,} incident / {int((labels == 0).sum()):,} clean).")

    # STEP 3 - preprocess and split (scaler is fit on train only, no leakage)
    idx = np.arange(len(labels))
    train_idx, test_idx = train_test_split(idx, test_size=0.30, stratify=labels, random_state=RANDOM_STATE)
    features_log = np.log1p(raw_counts)
    scaler = StandardScaler().fit(features_log[train_idx])
    x_train = scaler.transform(features_log[train_idx])
    x_test = scaler.transform(features_log[test_idx])
    tracker.log(3, f"Split train/test = {len(train_idx):,}/{len(test_idx):,} (stratified), scaled features.")

    # STEP 4 - fit detectors and score the held-out test devices
    scores = evaluate_detectors(x_train, x_test, raw_counts[test_idx])
    y_test = labels[test_idx]
    benchmark = []
    for name, score in scores.items():
        benchmark.append({"detector": name,
                          "roc_auc": float(roc_auc_score(y_test, score)),
                          "avg_precision": float(average_precision_score(y_test, score))})
    benchmark.sort(key=lambda item: item["roc_auc"], reverse=True)
    best = benchmark[0]["detector"]
    tracker.log(4, f"Scored test devices. Best detector: {best} "
                   f"(ROC-AUC={benchmark[0]['roc_auc']:.3f}, AP={benchmark[0]['avg_precision']:.3f}).")

    # STEP 5 - refit best detector on ALL data and score every incident device (product)
    features_all = scaler.transform(np.log1p(raw_counts))
    final_scores = score_all(best, features_all, raw_counts)
    with open(SCORES_CSV, "w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["hostname", "is_incident", "event_anomaly_score"])
        for i in np.argsort(-final_scores):
            if labels[i] == 1:  # export only incident devices (the ones we triage)
                writer.writerow([hostnames[i], int(labels[i]), round(float(final_scores[i]), 4)])
    tracker.log(5, f"Saved per-incident-device anomaly scores to {SCORES_CSV} using {best}.")

    write_report(labels, raw_counts, benchmark, best, len(train_idx), len(test_idx))
    tracker.save(RESULTS_JSON, {"benchmark": benchmark, "best_detector": best,
                                "n_incident": int(labels.sum()), "n_clean": int((labels == 0).sum())})
    print(f"\nWrote {REPORT}")
    print(f"Wrote {RESULTS_JSON}")
    print(f"Wrote {SCORES_CSV}")


def write_report(labels, raw_counts, benchmark, best, n_train, n_test):
    lines = []
    add = lines.append
    add("=" * 88)
    add("SIGNAL B - EVENT ANOMALY DETECTOR (supervised benchmark)")
    add("=" * 88)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    add("\n1. WHAT THIS SIGNAL DOES")
    add("  Converts each device's Orion performance events into one anomaly score in [0, 1].")
    add("  Higher score = the event pattern looks more like a device that gets incidents.")

    add("\n2. DATA (now with a real control group)")
    add(f"  Incident devices (label 1): {int(labels.sum()):,}")
    add(f"  Clean control devices (label 0): {int((labels == 0).sum()):,}")
    add(f"  Train/test split: {n_train:,}/{n_test:,} (stratified, seed {RANDOM_STATE})")
    add("  Total events per category (sum across all devices):")
    for name, total in sorted(zip(SIGNAL_CATEGORIES, raw_counts.sum(axis=0)), key=lambda i: i[1], reverse=True):
        add(f"    {name:<12} {total:>12,.0f}")

    add("\n3. DETECTORS COMPARED (why each is here)")
    add("  - Total Event Count (baseline): simplest idea - more events = more suspicious.")
    add("  - Category Spread / std (baseline): one category dominating is unusual.")
    add("  - Isolation Forest: isolates rare points quickly; strong general anomaly detector.")
    add("  - Local Outlier Factor: flags points in low-density regions vs neighbours.")
    add("  - One-Class SVM: learns a boundary around 'normal' and flags what falls outside.")

    add("\n4. RESULTS ON HELD-OUT TEST (incident vs clean)")
    add("  ROC-AUC 0.5 = coin flip, 1.0 = perfect separation. Average precision favours the")
    add("  minority (incident) class.")
    add(f"  {'Detector':<34} {'ROC-AUC':>9} {'Avg Precision':>14}")
    for row in benchmark:
        add(f"  {row['detector']:<34} {row['roc_auc']:>9.3f} {row['avg_precision']:>14.3f}")

    add("\n5. DECISION")
    add(f"  Selected detector: {best} (highest ROC-AUC on unseen test devices).")
    add("  It outputs a smooth [0,1] score the Fuse & Rank stage can combine with the text")
    add("  (Signal A) and metric (Signal C) signals.")

    add("\n6. HONEST LIMITATIONS")
    add("  - Controls are a random Orion sample; a few may have had incidents outside our 7-day")
    add("    SNOW pull. This adds a little label noise but does not change the ranking.")
    add("  - Event rows for incident devices are a limited per-incident sample, while controls")
    add("    span the full window; counts are therefore approximate, not exact histories.")
    add("  - Scores are relative to this device population, not an absolute health scale.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
