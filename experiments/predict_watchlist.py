#!/usr/bin/env python3
"""PREDICT STAGE - early-warning watchlist of at-risk devices with evidence.

Trains the tuned early-warning model on the monthly temporal features, scores devices,
and outputs a RANKED watchlist: which devices look most likely to file an incident soon,
each with the telemetry evidence behind the score. Both classes are built through the
identical code path (no rounding fingerprint), so the risk scores are honest.

Outputs:
  outputs/early_warning_watchlist.csv   - ranked devices + risk + evidence
  outputs/early_warning_report.txt      - how good the watchlist is (precision@K, AUC)
"""

import csv
import json
import os
import random
from datetime import timedelta

import numpy as np

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

import build_temporal_features as tf

CONTROLS_DIR = os.path.join(tf.MONTHLY, "controls")
WATCHLIST = "outputs/predict/early_warning_watchlist.csv"
REPORT = "outputs/predict/early_warning_report.txt"
RANDOM_STATE = 42

FEATS = ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum", "n")
FEATURE_COLS = [f"{m}_{f}" for m in tf.METRICS for f in FEATS]
COL_IDX = {c: i for i, c in enumerate(FEATURE_COLS)}

# Interpretable evidence columns shown in the watchlist.
EVIDENCE = ["disk_pct_last", "disk_pct_slope", "mem_util_mean", "crash_count_mean",
            "event_total_mean", "perf_score_last"]


def feature_vector(series_for_host, ref_date):
    start, end = ref_date - timedelta(days=tf.LOOKBACK), ref_date - timedelta(days=tf.GAP)
    vec, any_data = [], False
    for metric in tf.METRICS:
        window = [(d, v) for d, v in series_for_host.get(metric, []) if start <= d <= end]
        if window:
            any_data = True
        feats = tf.temporal_features(window)
        vec.extend(round(feats[f], 6) for f in FEATS)
    return vec, any_data


def build_named(targets, base, label):
    series = tf.stream_series(targets, base=base)
    rows = []
    for host, ref in targets.items():
        if host not in series:
            continue
        vec, any_data = feature_vector(series[host], ref)
        if any_data:
            rows.append((host, label, vec))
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
    print("Building positive (incident) features...")
    incident_targets = tf.load_incident_targets()
    pos = build_named(incident_targets, "orion_week_*", 1)
    print(f"  positives: {len(pos):,}")

    print("Building negative (control) features...")
    neg = build_named(control_targets(list(incident_targets.values())), "controls", 0)
    print(f"  negatives: {len(neg):,}")

    rows = pos + neg
    hosts = np.array([r[0] for r in rows], dtype=object)
    y = np.array([r[1] for r in rows])
    x = np.array([r[2] for r in rows], dtype=float)

    idx = np.arange(len(y))
    tr, te = train_test_split(idx, test_size=0.30, stratify=y, random_state=RANDOM_STATE)

    # Tuned Random Forest (from the monthly detailed tuning).
    model = RandomForestClassifier(n_estimators=400, max_depth=20, max_features="sqrt",
                                   min_samples_leaf=5, class_weight="balanced",
                                   n_jobs=-1, random_state=RANDOM_STATE)
    model.fit(x[tr], y[tr])
    risk = model.predict_proba(x[te])[:, 1]
    test_auc = roc_auc_score(y[te], risk)
    print(f"  test ROC-AUC: {test_auc:.3f}")

    # Rank the held-out devices by risk = the watchlist.
    order = np.argsort(-risk)
    with open(WATCHLIST, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["rank", "hostname", "risk_score", "actually_filed_incident"] + EVIDENCE)
        for rank, j in enumerate(order, 1):
            device = te[j]
            evidence = [round(float(x[device, COL_IDX[c]]), 2) for c in EVIDENCE]
            writer.writerow([rank, hosts[device], round(float(risk[j]), 4), int(y[device])] + evidence)

    # Precision@K: of the top-K flagged devices, how many really filed an incident.
    y_sorted = y[te][order]
    ks = [10, 25, 50, 100, 200]
    prec = {k: float(y_sorted[:k].mean()) for k in ks if k <= len(y_sorted)}
    base_rate = float(y[te].mean())

    write_report(len(pos), len(neg), len(tr), len(te), test_auc, base_rate, prec, model, order, y_sorted)
    print(f"\nWrote {WATCHLIST}\nWrote {REPORT}")


def write_report(n_pos, n_neg, n_tr, n_te, auc, base_rate, prec, model, order, y_sorted):
    importances = sorted(zip(FEATURE_COLS, model.feature_importances_), key=lambda kv: kv[1], reverse=True)
    lines = []
    add = lines.append
    add("=" * 84)
    add("EARLY-WARNING WATCHLIST - PREDICT STAGE REPORT")
    add("=" * 84)
    add(f"Model: tuned Random Forest on 30-day pre-incident telemetry trends.")
    add(f"Data: {n_pos:,} incident devices + {n_neg:,} clean controls (train {n_tr:,} / test {n_te:,}).")

    add("\n1. HOW GOOD IS THE WATCHLIST?")
    add(f"  Test ROC-AUC: {auc:.3f} (0.5 = random, 1.0 = perfect ranking).")
    add(f"  Base rate (share of devices that actually filed): {base_rate:.1%}")
    add("  Precision@K - of the top-K devices we flag, how many really filed an incident:")
    for k, p in prec.items():
        lift = p / base_rate if base_rate else 0
        add(f"    Top {k:>3}: {p:.1%}  ({lift:.1f}x better than random)")

    add("\n2. WHAT THIS MEANS (plain English)")
    top_k = next(iter(prec)) if prec else 0
    if prec:
        add(f"  If an engineer works the top {list(prec)[0]} flagged devices, ~{list(prec.values())[0]:.0%} of")
        add("  them genuinely go on to file a ticket - far better than picking devices at random.")
    add("  Each flagged device comes with its evidence (disk trend, memory, crashes, events) so the")
    add("  engineer can see WHY it was flagged and act before the user complains.")

    add("\n3. TOP EARLY-WARNING SIGNALS (feature importance)")
    for name, imp in importances[:12]:
        add(f"  {name:<22} {imp:.4f}")

    add("\n4. HOW TO READ THE WATCHLIST CSV")
    add("  rank, hostname, risk_score (0-1), actually_filed_incident (1=yes), then the evidence:")
    add("  disk_pct_last / disk_pct_slope (is disk filling up?), mem_util_mean, crash_count_mean,")
    add("  event_total_mean, perf_score_last. Higher risk_score = more urgent.")

    add("\n5. HONEST LIMITATIONS")
    add("  - Only endpoints Orion monitors can be scored (~14% of incident devices).")
    add("  - This is a triage aid feeding a human, not an automatic action.")
    add("  - Control reference dates are sampled from the incident date distribution.")

    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
