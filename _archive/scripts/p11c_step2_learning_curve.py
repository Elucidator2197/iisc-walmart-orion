#!/usr/bin/env python3
"""Prompt 11c Step 2: Learning curve with extended training examples.

Train the v6 settings (RF, balanced, sqrt, leaf 5, 400 trees, seed 42) on varying
amounts of training data and validate on W36-W39.

Training configurations:
  (a) Last 5 training weeks before each validation week
  (b) Last 9 training weeks
  (c) Last 13 training weeks
  (d) All available training weeks

Validation weeks: W36, W37, W38, W39 (from data/examples_v6/).

Training data comes from:
  - data/examples_11c/  (W23-W34, 12 new weeks)
  - data/examples_v6/   (W35-W39, existing weeks)

Output: runs/2026-10-24_11c/step2_learning_curve.json
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RUN_DIR = ROOT / "runs" / "2026-10-24_11c"

METRICS = [
    "perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util",
    "mem_pressure", "disk_pct", "disk_free", "uptime", "event_total",
    "event_netlat", "event_appcrash", "event_mem", "event_netoutage", "crash_count",
]
STATS = ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum")
FEATURE_COLS = [f"{m}_{s}" for m in METRICS for s in STATS]
PROFILE_COLS = ["profile_model", "profile_manufacturer", "profile_chassis", "profile_os"]
ALL_FEATURE_COLS = FEATURE_COLS + PROFILE_COLS  # 135 + 4 = 139

# v6 model settings
RF_PARAMS = {
    "n_estimators": 400,
    "max_features": "sqrt",
    "min_samples_leaf": 5,
    "class_weight": "balanced",
    "random_state": 42,
    "n_jobs": -1,
}

# All available training weeks (11c: W23-W34, v6: W35-W39)
ALL_WEEKS = [f"2026-W{w:02d}" for w in range(23, 40)]

# Folds: validation on W36-W39
FOLDS = [
    {"validate": "2026-W36", "fold_num": 1},
    {"validate": "2026-W37", "fold_num": 2},
    {"validate": "2026-W38", "fold_num": 3},
    {"validate": "2026-W39", "fold_num": 4},
]

# Training configurations: number of weeks before validation week
CONFIGS = {
    "a_last5": 5,
    "b_last9": 9,
    "c_last13": 13,
    "d_all": None,  # all available
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def load_week(week_str):
    """Load examples from 11c or v6 directory."""
    p11c = DATA / "examples_11c" / f"{week_str}.parquet"
    pv6 = DATA / "examples_v6" / f"{week_str}.parquet"
    if p11c.exists():
        return pd.read_parquet(p11c)
    elif pv6.exists():
        return pd.read_parquet(pv6)
    else:
        return None


def get_training_weeks(val_week, n_weeks):
    """Get the last n_weeks before val_week from ALL_WEEKS."""
    val_idx = ALL_WEEKS.index(val_week)
    if n_weeks is None:
        return ALL_WEEKS[:val_idx]
    start = max(0, val_idx - n_weeks)
    return ALL_WEEKS[start:val_idx]


def train_and_evaluate(train_weeks, val_week):
    """Train RF on train_weeks, evaluate on val_week. Returns AUC and stats."""
    # Load training data
    train_parts = []
    for w in train_weeks:
        df = load_week(w)
        if df is not None:
            train_parts.append(df)
    if not train_parts:
        return None

    train_df = pd.concat(train_parts, ignore_index=True)
    val_df = load_week(val_week)
    if val_df is None:
        return None

    X_train = train_df[ALL_FEATURE_COLS].to_numpy(dtype=np.float64)
    y_train = train_df["label_hw"].to_numpy()
    X_val = val_df[ALL_FEATURE_COLS].to_numpy(dtype=np.float64)
    y_val = val_df["label_hw"].to_numpy()

    # Handle NaN: replace with column medians from training data
    for j in range(X_train.shape[1]):
        col_train = X_train[:, j]
        med = np.nanmedian(col_train)
        if np.isnan(med):
            med = 0.0
        X_train[np.isnan(X_train[:, j]), j] = med
        X_val[np.isnan(X_val[:, j]), j] = med

    # Train
    clf = RandomForestClassifier(**RF_PARAMS)
    clf.fit(X_train, y_train)

    # Evaluate
    if len(np.unique(y_val)) < 2:
        return None

    y_prob = clf.predict_proba(X_val)[:, 1]
    auc = roc_auc_score(y_val, y_prob)

    return {
        "auc": round(float(auc), 4),
        "train_rows": int(len(train_df)),
        "train_dh": int(y_train.sum()),
        "val_rows": int(len(val_df)),
        "val_dh": int(y_val.sum()),
        "train_weeks_used": train_weeks,
        "n_train_weeks": len(train_weeks),
    }


def main():
    log("Prompt 11c Step 2: Learning curve")
    RUN_DIR.mkdir(parents=True, exist_ok=True)

    # Verify data availability
    log("Checking available weeks...")
    available = {}
    for w in ALL_WEEKS:
        df = load_week(w)
        if df is not None:
            dh = int(df["label_hw"].sum())
            available[w] = {"rows": len(df), "dh": dh}
            log(f"  {w}: {len(df):,} rows, {dh} DH")
        else:
            log(f"  {w}: NOT FOUND")

    # Reference: v6 DH counts
    v6_dh = {"2026-W35": 188, "2026-W36": 157, "2026-W37": 163, "2026-W38": 147, "2026-W39": 127}

    # Run learning curve
    results = {}
    for config_name, n_weeks in CONFIGS.items():
        log(f"\n{'='*60}")
        log(f"Config {config_name}: {n_weeks if n_weeks else 'all'} training weeks")
        config_results = {}

        for fold in FOLDS:
            val_week = fold["validate"]
            train_weeks = get_training_weeks(val_week, n_weeks)
            train_weeks = [w for w in train_weeks if w in available]

            log(f"  Fold {fold['fold_num']}: val={val_week}, train={train_weeks[0]}..{train_weeks[-1]} "
                f"({len(train_weeks)} weeks)")

            t0 = time.time()
            result = train_and_evaluate(train_weeks, val_week)
            elapsed = time.time() - t0

            if result:
                result["elapsed_seconds"] = round(elapsed, 1)
                config_results[val_week] = result
                log(f"    AUC={result['auc']:.4f}, train={result['train_rows']:,} "
                    f"({result['train_dh']} DH), val={result['val_rows']:,} "
                    f"({result['val_dh']} DH), {elapsed:.1f}s")
            else:
                log(f"    FAILED")

        # Compute mean AUC
        aucs = [r["auc"] for r in config_results.values()]
        mean_auc = round(np.mean(aucs), 4) if aucs else None
        results[config_name] = {
            "n_training_weeks": n_weeks if n_weeks else "all",
            "folds": config_results,
            "mean_auc": mean_auc,
        }
        log(f"  Mean AUC: {mean_auc}")

    # DH counts comparison
    log(f"\n{'='*60}")
    log("DH training cases comparison:")
    log(f"{'Week':10s} | {'v6':>5s} | {'11c':>5s}")
    log("-" * 30)
    for w in ["2026-W35", "2026-W36", "2026-W37", "2026-W38", "2026-W39"]:
        v6_n = v6_dh.get(w, "?")
        if w in available:
            c11_n = available[w]["dh"]
        else:
            c11_n = "?"
        log(f"{w:10s} | {v6_n:>5} | {c11_n:>5}")
    log("\n11c extended weeks DH counts:")
    for w in [f"2026-W{i:02d}" for i in range(23, 35)]:
        if w in available:
            log(f"  {w}: {available[w]['dh']} DH cases")

    # Learning curve summary
    log(f"\n{'='*60}")
    log("LEARNING CURVE SUMMARY:")
    log(f"{'Config':15s} | {'W36':>7s} | {'W37':>7s} | {'W38':>7s} | {'W39':>7s} | {'Mean':>7s}")
    log("-" * 60)
    for config_name, res in results.items():
        vals = []
        for w in ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]:
            if w in res["folds"]:
                vals.append(f"{res['folds'][w]['auc']:.4f}")
            else:
                vals.append("  N/A")
        line = f"{config_name:15s} | " + " | ".join(vals)
        line += f" | {res['mean_auc']:.4f}" if res["mean_auc"] else " |   N/A"
        log(line)

    # Check if learning curve is still rising
    mean_aucs = [(name, res["mean_auc"]) for name, res in results.items() if res["mean_auc"]]
    if len(mean_aucs) >= 2:
        last_diff = mean_aucs[-1][1] - mean_aucs[-2][1]
        log(f"\nLearning curve: last increment = {last_diff:+.4f} "
            f"({'still rising' if last_diff > 0.001 else 'plateauing' if last_diff > -0.001 else 'declining'})")

    # Save results
    output = {
        "prompt": "Prompt 11c",
        "step": "Step 2: Learning curve",
        "model_settings": RF_PARAMS,
        "validation_weeks": ["2026-W36", "2026-W37", "2026-W38", "2026-W39"],
        "v6_dh_reference": v6_dh,
        "available_weeks": available,
        "configs": results,
        "learning_curve_still_rising": last_diff > 0.001 if len(mean_aucs) >= 2 else None,
    }
    out_json = RUN_DIR / "step2_learning_curve.json"
    out_json.write_text(json.dumps(output, indent=1, default=str))
    log(f"\nResults -> {out_json}")


if __name__ == "__main__":
    main()
