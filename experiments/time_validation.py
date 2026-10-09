#!/usr/bin/env python3
"""TIME-BASED VALIDATION - does the predictor actually forecast the future?

The watchlist model was validated with a RANDOM train/test split, which lets the
model "see" devices from the same period it is scored on. A forecast claim needs a
TIME split: train on the earlier weeks, then test on the latest week the model has
never seen. If it still ranks well there, we can honestly say it predicts.

Both classes are built through the identical code path (no rounding fingerprint), and
each row keeps its reference date so we can bucket devices into ISO weeks.

Output: outputs/predict/time_validation_report.txt
"""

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
REPORT = "outputs/predict/time_validation_report.txt"
RANDOM_STATE = 42

FEATS = ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum", "n")
FEATURE_COLS = [f"{m}_{f}" for m in tf.METRICS for f in FEATS]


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


def build_dated(targets, base, label):
    """Return list of (host, iso_week, ref_date, label, vec) for devices with data."""
    series = tf.stream_series(targets, base=base)
    rows = []
    for host, ref in targets.items():
        if host not in series:
            continue
        vec, any_data = feature_vector(series[host], ref)
        if any_data:
            iso = ref.isocalendar()
            rows.append((host, (iso[0], iso[1]), ref, label, vec))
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


def tuned_rf():
    return RandomForestClassifier(n_estimators=400, max_depth=20, max_features="sqrt",
                                  min_samples_leaf=5, class_weight="balanced",
                                  n_jobs=-1, random_state=RANDOM_STATE)


def precision_at_k(y_true, risk, ks=(10, 25, 50, 100, 200)):
    order = np.argsort(-risk)
    y_sorted = y_true[order]
    return {k: float(y_sorted[:k].mean()) for k in ks if k <= len(y_sorted)}


def main():
    print("Building positive (incident) features...")
    incident_targets = tf.load_incident_targets()
    pos = build_dated(incident_targets, "orion_week_*", 1)
    print(f"  positives: {len(pos):,}")

    print("Building negative (control) features...")
    neg = build_dated(control_targets(list(incident_targets.values())), "controls", 0)
    print(f"  negatives: {len(neg):,}")

    rows = pos + neg
    weeks = [r[1] for r in rows]  # list of (year, iso_week) tuples
    y = np.array([r[3] for r in rows])
    x = np.array([r[4] for r in rows], dtype=float)

    uniq_weeks = sorted(set(weeks))
    test_week = uniq_weeks[-1]
    train_weeks = uniq_weeks[:-1]
    test_mask = np.array([w == test_week for w in weeks])
    train_mask = ~test_mask

    # Per-week class counts for transparency.
    week_counts = {}
    for w in uniq_weeks:
        wm = np.array([wk == w for wk in weeks])
        week_counts[w] = (int(y[wm].sum()), int((y[wm] == 0).sum()))

    # ---- Forecast split: train on earlier weeks, test on the latest week ----
    model = tuned_rf()
    model.fit(x[train_mask], y[train_mask])
    risk_future = model.predict_proba(x[test_mask])[:, 1]
    auc_future = roc_auc_score(y[test_mask], risk_future)
    prec_future = precision_at_k(y[test_mask], risk_future)
    base_future = float(y[test_mask].mean())

    # ---- Random split baseline (apples-to-apples with the watchlist) ----
    idx = np.arange(len(y))
    tr, te = train_test_split(idx, test_size=0.30, stratify=y, random_state=RANDOM_STATE)
    rmodel = tuned_rf()
    rmodel.fit(x[tr], y[tr])
    risk_rand = rmodel.predict_proba(x[te])[:, 1]
    auc_rand = roc_auc_score(y[te], risk_rand)
    prec_rand = precision_at_k(y[te], risk_rand)
    base_rand = float(y[te].mean())

    print(f"  random-split ROC-AUC : {auc_rand:.3f}")
    print(f"  future-week ROC-AUC  : {auc_future:.3f}")

    write_report(week_counts, test_week, train_weeks,
                 auc_rand, base_rand, prec_rand,
                 auc_future, base_future, prec_future,
                 int(train_mask.sum()), int(test_mask.sum()))
    print(f"\nWrote {REPORT}")


def fmt_week(w):
    return f"{w[0]}-W{w[1]:02d}"


def write_report(week_counts, test_week, train_weeks,
                 auc_rand, base_rand, prec_rand,
                 auc_future, base_future, prec_future,
                 n_train, n_test):
    lines = []
    add = lines.append
    add("=" * 84)
    add("TIME-BASED VALIDATION - DOES THE PREDICTOR FORECAST THE FUTURE?")
    add("=" * 84)
    add("Question: if we train ONLY on earlier weeks and test on a later week the model")
    add("never saw, does it still rank at-risk devices well? That is a real forecast.")

    add("\n1. DATA BY WEEK (positives = real incidents, negatives = clean controls)")
    for w in sorted(week_counts):
        p, n = week_counts[w]
        tag = "  <- TEST (held-out future)" if w == test_week else "  <- train"
        add(f"    {fmt_week(w)}:  {p:>5} incidents / {n:>5} controls{tag}")
    add(f"  Train weeks: {', '.join(fmt_week(w) for w in train_weeks)}  ({n_train:,} devices)")
    add(f"  Test week  : {fmt_week(test_week)}  ({n_test:,} devices)")

    add("\n2. HEADLINE - RANDOM SPLIT vs FUTURE-WEEK SPLIT")
    add(f"  {'':22}{'ROC-AUC':>10}{'base rate':>12}")
    add(f"  {'Random split':22}{auc_rand:>10.3f}{base_rand:>11.1%}")
    add(f"  {'Future-week split':22}{auc_future:>10.3f}{base_future:>11.1%}")
    drop = auc_rand - auc_future
    add(f"  Change when forced to forecast: {drop:+.3f} ROC-AUC")
    if auc_future >= 0.65:
        add("  VERDICT: holds up on unseen future week - this is a genuine forecast.")
    elif auc_future >= 0.55:
        add("  VERDICT: partial - some real signal, but weaker on the future than random split.")
    else:
        add("  VERDICT: does NOT generalise to the future - random split was optimistic.")

    add("\n3. PRECISION@K ON THE FUTURE WEEK (of the top-K flagged, how many really filed)")
    add(f"  {'K':>5}{'random split':>16}{'future week':>16}")
    for k in sorted(set(prec_rand) | set(prec_future)):
        r = f"{prec_rand[k]:.1%}" if k in prec_rand else "-"
        fpk = f"{prec_future[k]:.1%}" if k in prec_future else "-"
        add(f"  {k:>5}{r:>16}{fpk:>16}")

    add("\n4. WHAT THIS MEANS (plain English)")
    if auc_future >= 0.65:
        add("  Trained on the earlier weeks alone, the model still separates the devices that go")
        add("  on to file incidents in the NEXT week - so it forecasts, it does not just memorise.")
    else:
        add("  The model is weaker on a truly unseen week than the random split suggested, so the")
        add("  headline number should quote the future-week result, not the random split.")

    add("\n5. HONEST LIMITATIONS")
    add("  - Only ~2.5 weeks of incident data, so the future test week is small; treat as a")
    add("    directional check, not a final number - more weeks of data will firm it up.")
    add("  - Control reference dates are sampled from the incident date distribution, so the")
    add("    per-week control counts are synthetic, not real ticket timing.")

    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
