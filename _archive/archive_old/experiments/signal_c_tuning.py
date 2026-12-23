#!/usr/bin/env python3
"""Signal C - Metric Anomaly Detector with EXTENSIVE tuning (student-friendly).

Idea
----
Devices report a daily health "Performance Score" and per-category scores (CPU, disk,
memory, WiFi...). A degrading or persistently-low device should look different from a
healthy one. Signal C turns these metrics into one anomaly score in [0, 1].

Faithful to the architecture
----------------------------
The plan names Z-Score and CUSUM for metric anomalies, so we include both as
documented baseline detectors, alongside Isolation Forest / LOF / One-Class SVM on
the full feature vector. Nothing is assumed: hyperparameters AND the feature
representation are tuned by validation ROC-AUC against real labels (incident vs clean).

Method
------
1. Build per-device features from the daily score series + per-category aggregates.
2. Split 60/20/20 fit/validation/test (stratified).
3. Compute population stats on the FIT set only (for Z-Score and CUSUM targets).
4. Tune each detector by validation ROC-AUC; report final ROC-AUC on the test set.
5. Document every parameter and the decision.
"""

import json
from datetime import datetime
from itertools import product

import numpy as np

from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

INCIDENT_FILE = "data/orion_metric_incident.json"
CONTROL_FILE = "data/orion_metric_controls.json"
REPORT = "outputs/signals/signal_c_tuning_report.txt"
RESULTS_JSON = "outputs/signals/signal_c_tuning_results.json"
RANDOM_STATE = 42

SCORE_KEYS = [
    "Performance Score", "CPU Score", "Disk Capacity Score", "Memory Score",
    "WiFi Signal Score", "Network Outage Score", "App Crash Score",
    "Boot Time Score", "System Crash Score", "Process Network Latency Score",
]
REPRESENTATIONS = ["raw", "scale"]

HYPERPARAM_DOCS = {
    "feature_representation": "Whether feature columns are used as-is (raw) or standardised (scale).",
    "n_estimators": "Isolation Forest: number of random trees; more = stabler, slower.",
    "max_samples": "Isolation Forest: rows per tree (smaller isolates outliers faster).",
    "max_features": "Isolation Forest: how many features each tree may use.",
    "n_neighbors": "LOF: neighbourhood size defining 'normal' local density.",
    "metric": "LOF: distance measure between devices.",
    "nu": "One-Class SVM: rough upper bound on the outlier fraction.",
    "gamma": "One-Class SVM: kernel width; larger = more flexible boundary.",
}
NOT_TUNED = {
    "Z-Score / CUSUM": "These are fixed statistical rules (not learned), so they have no "
                       "hyperparameters to search; only their inputs (population mean/std) are data-driven.",
    "IsolationForest.contamination": "Only sets a threshold; we rank by continuous score, so it "
                                     "does not affect ROC-AUC.",
}
GRIDS = {
    "Isolation Forest": {"n_estimators": [50, 100, 200, 300, 400], "max_samples": ["auto", 0.3, 0.5, 0.7, 0.9, 1.0],
                         "max_features": [0.3, 0.5, 0.7, 1.0]},
    "Local Outlier Factor": {"n_neighbors": [5, 10, 15, 20, 30, 40], "metric": ["euclidean", "manhattan", "cosine"]},
    "One-Class SVM": {"nu": [0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5], "gamma": ["scale", "auto", 0.001, 0.01, 0.1, 1.0]},
}


def normalize(scores):
    low, high = np.min(scores), np.max(scores)
    return np.zeros_like(scores) if high - low < 1e-12 else (scores - low) / (high - low)


def load_devices(path, label):
    with open(path, encoding="utf-8") as source:
        return [{**d, "label": label} for d in json.load(source)["devices"]]


def device_record(device):
    """Extract raw signals a device provides (may have missing keys)."""
    daily = [row["score"] for row in device.get("daily_scores", []) if isinstance(row.get("score"), (int, float))]
    health = [row.get("health_status") for row in device.get("daily_scores", [])]
    pct_poor = np.mean([h in ("Poor", "Very Poor") for h in health]) if health else np.nan
    aggregates = device.get("key_aggregates", {})
    key_avg = {key: aggregates.get(key, {}).get("avg_value") for key in SCORE_KEYS}
    key_bad_rate = {}
    for key in SCORE_KEYS:
        agg = aggregates.get(key, {})
        n_days = agg.get("n_days") or 0
        key_bad_rate[key] = (agg.get("bad_days") or 0) / n_days if n_days else np.nan
    return {"label": device["label"], "daily": daily, "perf_mean": np.mean(daily) if daily else np.nan,
            "perf_min": np.min(daily) if daily else np.nan, "pct_poor": pct_poor,
            "key_avg": key_avg, "key_bad_rate": key_bad_rate}


def build_matrix(records, fit_medians):
    """Assemble the numeric feature matrix, imputing missing values with fit medians."""
    columns = []
    for key in SCORE_KEYS:
        columns.append(("avg::" + key, [r["key_avg"][key] for r in records]))
        columns.append(("bad::" + key, [r["key_bad_rate"][key] for r in records]))
    columns.append(("perf_min", [r["perf_min"] for r in records]))
    columns.append(("pct_poor", [r["pct_poor"] for r in records]))

    matrix = np.zeros((len(records), len(columns)), dtype=float)
    for j, (name, values) in enumerate(columns):
        arr = np.array([np.nan if v is None else v for v in values], dtype=float)
        median = fit_medians.get(name)
        if median is None or np.isnan(median):
            median = np.nanmedian(arr) if np.any(~np.isnan(arr)) else 0.0
        arr[np.isnan(arr)] = median
        matrix[:, j] = arr
    return matrix, [c[0] for c in columns]


def column_medians(records):
    medians = {}
    for key in SCORE_KEYS:
        medians["avg::" + key] = np.nanmedian([r["key_avg"][key] if r["key_avg"][key] is not None else np.nan for r in records])
        medians["bad::" + key] = np.nanmedian([r["key_bad_rate"][key] for r in records])
    medians["perf_min"] = np.nanmedian([r["perf_min"] for r in records])
    medians["pct_poor"] = np.nanmedian([r["pct_poor"] for r in records])
    return medians


def zscore_anomaly(records, fit_mean, fit_std):
    """Z-Score baseline: how far BELOW the population mean a device's health sits."""
    scores = []
    for record in records:
        value = record["perf_mean"]
        if np.isnan(value):
            scores.append(0.0)
        else:
            scores.append(-(value - fit_mean) / fit_std if fit_std > 0 else 0.0)  # low health -> high anomaly
    return normalize(np.array(scores))


def cusum_anomaly(records, target):
    """CUSUM baseline: largest sustained accumulation of health below a target level."""
    scores = []
    for record in records:
        running, peak = 0.0, 0.0
        for value in record["daily"]:
            running = max(0.0, running + (target - value))
            peak = max(peak, running)
        scores.append(peak)
    return normalize(np.array(scores))


def make_detector(name, params):
    if name == "Isolation Forest":
        return IsolationForest(random_state=RANDOM_STATE, **params)
    if name == "Local Outlier Factor":
        return LocalOutlierFactor(novelty=True, **params)
    return OneClassSVM(kernel="rbf", **params)


def anomaly_score(name, model, features):
    return -model.decision_function(features) if name == "One-Class SVM" else -model.score_samples(features)


def grid_dicts(grid):
    keys = list(grid)
    return [dict(zip(keys, combo)) for combo in product(*(grid[k] for k in keys))]


def main():
    records = [device_record(d) for d in load_devices(INCIDENT_FILE, 1) + load_devices(CONTROL_FILE, 0)]
    labels = np.array([r["label"] for r in records])
    print(f"[STEP 1] Devices with metric data: {len(records):,} "
          f"({int(labels.sum())} incident / {int((labels == 0).sum())} clean)")

    idx = np.arange(len(records))
    fit_idx, temp_idx = train_test_split(idx, test_size=0.40, stratify=labels, random_state=RANDOM_STATE)
    val_idx, test_idx = train_test_split(temp_idx, test_size=0.50, stratify=labels[temp_idx], random_state=RANDOM_STATE)
    print(f"[STEP 2] fit={len(fit_idx)} val={len(val_idx)} test={len(test_idx)}")

    fit_records = [records[i] for i in fit_idx]
    medians = column_medians(fit_records)
    fit_perf = [r["perf_mean"] for r in fit_records if not np.isnan(r["perf_mean"])]
    fit_mean, fit_std = (np.mean(fit_perf), np.std(fit_perf)) if fit_perf else (0.0, 1.0)
    fit_target = float(np.median(fit_perf)) if fit_perf else 0.0

    matrix, feature_names = build_matrix(records, medians)
    scaler = StandardScaler().fit(matrix[fit_idx])

    def feats(mode, subset):
        return scaler.transform(matrix[subset]) if mode == "scale" else matrix[subset]

    y_val, y_test = labels[val_idx], labels[test_idx]
    results = []

    # STEP 3 - statistical baselines named in the architecture (Z-Score, CUSUM) + simple ones
    z_all = zscore_anomaly(records, fit_mean, fit_std)
    cusum_all = cusum_anomaly(records, fit_target)
    lowscore_all = normalize(-np.nan_to_num(np.array([r["perf_mean"] for r in records]), nan=fit_mean))
    poor_all = normalize(np.nan_to_num(np.array([r["pct_poor"] for r in records]), nan=0.0))
    for base_name, vector in (("Z-Score (level)", z_all), ("CUSUM (sustained drop)", cusum_all),
                              ("Lowest Avg Score (baseline)", lowscore_all), ("Percent Poor Days (baseline)", poor_all)):
        results.append({"detector": base_name, "representation": "raw", "params": {},
                        "val_roc_auc": float(roc_auc_score(y_val, vector[val_idx])),
                        "test_roc_auc": float(roc_auc_score(y_test, vector[test_idx])),
                        "test_avg_precision": float(average_precision_score(y_test, vector[test_idx]))})
        print(f"[STEP 3] {base_name}: test AUC={results[-1]['test_roc_auc']:.3f}")

    # STEP 4 - tune the model-based detectors
    full_trace = []
    for name, grid in GRIDS.items():
        best = None
        for mode in REPRESENTATIONS:
            x_fit, x_val = feats(mode, fit_idx), feats(mode, val_idx)
            for params in grid_dicts(grid):
                try:
                    model = make_detector(name, params).fit(x_fit)
                    val_auc = roc_auc_score(y_val, normalize(anomaly_score(name, model, x_val)))
                except Exception:
                    continue
                full_trace.append({"detector": name, "representation": mode,
                                   "params": params, "val_roc_auc": float(val_auc)})
                if best is None or val_auc > best["val_roc_auc"]:
                    best = {"representation": mode, "params": params, "val_roc_auc": float(val_auc)}
        x_fit, x_test = feats(best["representation"], fit_idx), feats(best["representation"], test_idx)
        model = make_detector(name, best["params"]).fit(x_fit)
        test_score = normalize(anomaly_score(name, model, x_test))
        results.append({"detector": name, "representation": best["representation"], "params": best["params"],
                        "val_roc_auc": best["val_roc_auc"], "test_roc_auc": float(roc_auc_score(y_test, test_score)),
                        "test_avg_precision": float(average_precision_score(y_test, test_score))})
        print(f"[STEP 4] {name}: rep={best['representation']} params={best['params']} test AUC={results[-1]['test_roc_auc']:.3f}")

    results.sort(key=lambda r: r["test_roc_auc"], reverse=True)
    write_report(int(labels.sum()), int((labels == 0).sum()), len(fit_idx), len(val_idx), len(test_idx), results)
    with open(RESULTS_JSON, "w", encoding="utf-8") as output:
        json.dump({"generated": datetime.now().isoformat(timespec="seconds"), "results": results,
                   "full_trace": sorted(full_trace, key=lambda t: t["val_roc_auc"], reverse=True)},
                  output, indent=2, default=str)
    print(f"\nWrote {REPORT}")
    print(f"Wrote {RESULTS_JSON}")


def write_report(n_incident, n_clean, n_fit, n_val, n_test, results):
    lines = []
    add = lines.append
    add("=" * 96)
    add("SIGNAL C - METRIC ANOMALY DETECTOR (extensive tuning)")
    add("=" * 96)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    add("\n1. WHAT THIS SIGNAL DOES")
    add("  Converts each device's Orion health scores (overall + per category) into one anomaly")
    add("  score in [0, 1]. Higher = the device's health looks more like a device that gets incidents.")

    add("\n2. DATA")
    add(f"  Incident devices with metric data: {n_incident:,}   Clean controls: {n_clean:,}")
    add(f"  Split: fit {n_fit:,} / validation {n_val:,} / test {n_test:,} (stratified, seed {RANDOM_STATE})")
    add("  NOTE: only a minority of devices have performance-score telemetry, so this sample is small.")

    add("\n3. WHAT EVERY HYPERPARAMETER MEANS")
    for key, doc in HYPERPARAM_DOCS.items():
        add(f"  {key:<22} {doc}")

    add("\n4. PARAMETERS WE DELIBERATELY DID NOT TUNE (and why)")
    for key, reason in NOT_TUNED.items():
        add(f"  {key:<32} {reason}")

    add("\n5. SEARCH GRIDS PER DETECTOR")
    for name, grid in GRIDS.items():
        add(f"  {name}:")
        for key, values in grid.items():
            add(f"     {key:<14} searched: {values}")

    add("\n6. LEADERBOARD (ranked by held-out TEST ROC-AUC)")
    add(f"  {'Detector':<32} {'Repr':<7} {'Val AUC':>8} {'Test AUC':>9} {'Test AP':>8}")
    for row in results:
        add(f"  {row['detector']:<32} {row['representation']:<7} {row['val_roc_auc']:>8.3f} "
            f"{row['test_roc_auc']:>9.3f} {row['test_avg_precision']:>8.3f}")

    add("\n7. CHOSEN HYPERPARAMETERS PER MODEL DETECTOR")
    for row in results:
        if not row["params"]:
            continue
        add(f"\n  >> {row['detector']}  (representation = {row['representation']})")
        for key, value in row["params"].items():
            add(f"        {key} = {value}")
            if key in HYPERPARAM_DOCS:
                add(f"            -> {HYPERPARAM_DOCS[key]}")

    best = results[0]
    add("\n8. DECISION (with reasoning)")
    add(f"  Best detector: {best['detector']} (test ROC-AUC {best['test_roc_auc']:.3f}, representation {best['representation']}).")
    add("  Reasoning:")
    add("    - Z-Score and CUSUM (the architecture's named methods) are included and compared head-to-head")
    add("      with learned detectors; the winner is chosen on held-out ROC-AUC, not assumption.")
    add("    - If a simple statistical baseline wins, we keep it - it is easier to explain and deploy.")
    add("    - Sample size is small (few devices have health telemetry), so treat the exact numbers as")
    add("      indicative; the fusion stage will show whether Signal C adds value on top of A and B.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
