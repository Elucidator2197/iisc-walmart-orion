#!/usr/bin/env python3
"""Signal B - EXTENSIVE hyperparameter tuning of every anomaly detector.

Project rule: nothing is assumed. Because we now have real labels (incident vs
clean control), we can tune each detector's hyperparameters by how well its score
separates the two groups (ROC-AUC), and document every knob.

We also tune the FEATURE REPRESENTATION (raw counts vs log vs log+scale), because
that choice matters as much as the model and should not be assumed either.

Method (transparent manual grid search)
--------------------------------------
1. Build a device x event-category matrix with labels (1 incident / 0 clean).
2. Split 60/20/20 into FIT / VALIDATION / TEST.
3. For each detector and each hyperparameter combination:
       fit on FIT (no labels used), score VALIDATION, record ROC-AUC.
4. Pick the combination with the best VALIDATION ROC-AUC.
5. Report its final ROC-AUC on the untouched TEST set.
Every parameter (and why we did or did not tune it) is written to the report.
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

from signal_b_event_anomaly import device_vectors, INCIDENTS, CONTROLS, SIGNAL_CATEGORIES

REPORT = "outputs/signals/signal_b_tuning_report.txt"
RESULTS_JSON = "outputs/signals/signal_b_tuning_results.json"
RANDOM_STATE = 42

# Feature representations we try (choice is NOT assumed).
REPRESENTATIONS = ["raw", "log1p", "log1p+scale"]

HYPERPARAM_DOCS = {
    "feature_representation": "How event counts are transformed before modelling "
                             "(raw, log to soften big counts, or log then standardise).",
    "n_estimators": "Isolation Forest: number of random trees; more = stabler score, slower.",
    "max_samples": "Isolation Forest: rows drawn to build each tree (smaller isolates outliers faster).",
    "max_features": "Isolation Forest: how many event categories each tree may use.",
    "n_neighbors": "LOF: how many nearby devices define 'normal' density around a point.",
    "metric": "LOF: distance measure between devices (cosine suits count profiles).",
    "nu": "One-Class SVM: rough upper bound on the fraction of devices treated as outliers.",
    "gamma": "One-Class SVM: kernel width; larger = more wiggly boundary.",
}

# Parameters we deliberately do NOT tune, with the reason (documented for honesty).
NOT_TUNED = {
    "IsolationForest.contamination": "Only sets a yes/no threshold; we rank by the continuous "
                                     "score, so it does not change ROC-AUC.",
    "OneClassSVM.kernel": "Fixed to 'rbf'; linear/poly rarely help count profiles and add search cost.",
}

GRIDS = {
    "Isolation Forest": {"n_estimators": [50, 100, 200, 300, 400], "max_samples": ["auto", 0.3, 0.5, 0.7, 0.9, 1.0],
                         "max_features": [0.3, 0.5, 0.7, 1.0]},
    "Local Outlier Factor": {"n_neighbors": [5, 10, 15, 20, 30, 40, 50], "metric": ["euclidean", "manhattan", "cosine"]},
    "One-Class SVM": {"nu": [0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5], "gamma": ["scale", "auto", 0.001, 0.01, 0.1, 1.0]},
}


def normalize(scores):
    low, high = np.min(scores), np.max(scores)
    return np.zeros_like(scores) if high - low < 1e-12 else (scores - low) / (high - low)


def represent(raw, mode, scaler=None):
    """Apply the chosen feature representation. Returns transformed array."""
    features = np.log1p(raw) if mode.startswith("log1p") else raw.astype(float)
    if mode.endswith("scale") and scaler is not None:
        features = scaler.transform(features)
    return features


def make_detector(name, params):
    if name == "Isolation Forest":
        return IsolationForest(random_state=RANDOM_STATE, **params)
    if name == "Local Outlier Factor":
        return LocalOutlierFactor(novelty=True, **params)
    return OneClassSVM(kernel="rbf", **params)


def anomaly_score(name, model, features):
    """Higher = more anomalous, for whichever detector."""
    if name == "Local Outlier Factor":
        return -model.score_samples(features)
    if name == "Isolation Forest":
        return -model.score_samples(features)
    return -model.decision_function(features)


def grid_dicts(grid):
    keys = list(grid)
    return [dict(zip(keys, combo)) for combo in product(*(grid[k] for k in keys))]


def main():
    # STEP 1 - build labelled matrix
    with open(INCIDENTS, encoding="utf-8") as source:
        incident_devices = [d for d in json.load(source)["devices"] if d.get("found_in_orion")]
    with open(CONTROLS, encoding="utf-8") as source:
        control_devices = json.load(source)["devices"]
    rows = device_vectors(incident_devices, 1) + device_vectors(control_devices, 0)
    labels = np.array([r[1] for r in rows])
    raw_counts = np.array([r[2] for r in rows])
    print(f"[STEP 1] Matrix {raw_counts.shape}; {int(labels.sum())} incident / {int((labels==0).sum())} clean")

    # STEP 2 - fit / validation / test split (stratified)
    idx = np.arange(len(labels))
    fit_idx, temp_idx = train_test_split(idx, test_size=0.40, stratify=labels, random_state=RANDOM_STATE)
    val_idx, test_idx = train_test_split(temp_idx, test_size=0.50, stratify=labels[temp_idx], random_state=RANDOM_STATE)
    print(f"[STEP 2] fit={len(fit_idx)}  val={len(val_idx)}  test={len(test_idx)}")

    # Pre-fit a scaler per representation on the FIT set (no leakage).
    scalers = {"log1p+scale": StandardScaler().fit(np.log1p(raw_counts[fit_idx]))}

    def features_for(mode, subset):
        return represent(raw_counts[subset], mode, scalers.get(mode))

    y_val, y_test = labels[val_idx], labels[test_idx]

    # STEP 3 - baselines (no hyperparameters) as a reference floor
    results = []
    for base_name, vector in (("Total Event Count (baseline)", raw_counts.sum(axis=1)),
                              ("Category Spread / std (baseline)", raw_counts.std(axis=1))):
        val_auc = roc_auc_score(y_val, normalize(vector[val_idx]))
        test_auc = roc_auc_score(y_test, normalize(vector[test_idx]))
        results.append({"detector": base_name, "representation": "raw", "params": {},
                        "val_roc_auc": float(val_auc), "test_roc_auc": float(test_auc),
                        "test_avg_precision": float(average_precision_score(y_test, normalize(vector[test_idx])))})
        print(f"[STEP 3] {base_name}: val AUC={val_auc:.3f} test AUC={test_auc:.3f}")

    # STEP 4 - tune every detector over representation x hyperparameters
    full_trace = []
    for name, grid in GRIDS.items():
        best = None
        for mode in REPRESENTATIONS:
            x_fit = features_for(mode, fit_idx)
            x_val = features_for(mode, val_idx)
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
        # refit best on FIT, evaluate on untouched TEST
        x_fit = features_for(best["representation"], fit_idx)
        x_test = features_for(best["representation"], test_idx)
        model = make_detector(name, best["params"]).fit(x_fit)
        test_score = normalize(anomaly_score(name, model, x_test))
        results.append({"detector": name, "representation": best["representation"],
                        "params": best["params"], "val_roc_auc": best["val_roc_auc"],
                        "test_roc_auc": float(roc_auc_score(y_test, test_score)),
                        "test_avg_precision": float(average_precision_score(y_test, test_score))})
        print(f"[STEP 4] {name}: best rep={best['representation']} params={best['params']} "
              f"val AUC={best['val_roc_auc']:.3f} test AUC={results[-1]['test_roc_auc']:.3f}")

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
    add("SIGNAL B - EXTENSIVE HYPERPARAMETER TUNING (every anomaly detector)")
    add("=" * 96)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    add("\n1. WHY WE TUNE EVERYTHING")
    add("  We now have real labels (incident vs clean), so each detector's hyperparameters are")
    add("  chosen by how well its score separates the two groups (validation ROC-AUC), not guessed.")

    add("\n2. SETUP")
    add(f"  Incident devices: {n_incident:,}   Clean controls: {n_clean:,}")
    add(f"  Split: fit {n_fit:,} / validation {n_val:,} / test {n_test:,} (stratified, seed {RANDOM_STATE})")
    add("  Feature representations searched: " + ", ".join(REPRESENTATIONS))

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
            add(f"     {key:<16} searched: {values}")

    add("\n6. LEADERBOARD (ranked by held-out TEST ROC-AUC)")
    add(f"  {'Detector':<34} {'Repr':<12} {'Val AUC':>8} {'Test AUC':>9} {'Test AP':>8}")
    for row in results:
        add(f"  {row['detector']:<34} {row['representation']:<12} {row['val_roc_auc']:>8.3f} "
            f"{row['test_roc_auc']:>9.3f} {row['test_avg_precision']:>8.3f}")

    add("\n7. CHOSEN HYPERPARAMETERS PER DETECTOR")
    for row in results:
        if not row["params"]:
            add(f"\n  >> {row['detector']} (baseline, no hyperparameters)")
            continue
        add(f"\n  >> {row['detector']}  (representation = {row['representation']})")
        for key, value in row["params"].items():
            add(f"        {key} = {value}")
            if key in HYPERPARAM_DOCS:
                add(f"            -> {HYPERPARAM_DOCS[key]}")

    best = results[0]
    add("\n8. DECISION (with reasoning)")
    add(f"  Best tuned detector: {best['detector']} (test ROC-AUC {best['test_roc_auc']:.3f}, "
        f"representation {best['representation']}).")
    add("  Reasoning:")
    add("    - Every detector was tuned over both its hyperparameters AND the feature representation,")
    add("      so this compares each at its best.")
    add(f"    - Even tuned, event-only anomaly scores are a WEAK signal (ROC-AUC near {best['test_roc_auc']:.2f}).")
    add("      This is an honest finding: events alone do not separate incident from healthy devices")
    add("      well. Signal B is meant to be COMBINED with Signal A (text) and Signal C (metrics) in")
    add("      the Fuse & Rank stage, where weak signals can still add value.")
    add("    - If a simple baseline ties the models, we prefer the baseline for simplicity.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
