#!/usr/bin/env python3
"""Step 7e (Prompt 11d2): Baselines at the list level.

Uses the updated examples from data/examples_v6_11d2/ and the v6 settings.
Leave-one-week-out CV across W35-W39 (5 folds).

For each fold:
  1. Train v6 RF model, get per-PC predictions
  2. Compute simple-rule scores: disk_pct_max, crash_count_sum, uptime_min (negated), hw_model_rate
  3. Compare each rule's top 50 against v6's top 50: overlap, precision, lift
  4. Quota list: 10 slots per failure type = 50 total
  5. "Any ticket" upper bound
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.evaluation import evaluation as EV

EXAMPLES_DIR = ROOT / "data" / "examples_v6_11d2"
OUT = ROOT / "runs" / "2026-10-24_studies_11d2" / "step7e_baselines.json"


def load_all_folds():
    """Load all weekly parquet files and concatenate."""
    parts = []
    for f in sorted(EXAMPLES_DIR.glob("*.parquet")):
        parts.append(pd.read_parquet(f))
    return pd.concat(parts, ignore_index=True)


def build_predictor():
    """Build the v6 RF predictor (no profile features)."""
    return E.build_predictor(C.PREDICTOR, profile=False)


def model_x(df):
    """Extract the v6 feature matrix (135 telemetry features)."""
    return df[C.FEATURE_COLS].to_numpy()


def desc_order(s, seed=42):
    """Indices by descending score; ties broken at random."""
    s = np.asarray(s)
    return np.lexsort((np.random.default_rng(seed).random(len(s)), -s))


def precision_at_k(y, s, k=50):
    order = desc_order(s)
    top = y[order[:k]]
    return float(top.mean())


def top_k_set(s, k=50):
    order = desc_order(s)
    return set(order[:k])


def hw_model_rate_scores(train_hosts, y_train, test_hosts, hw_col, smooth=20):
    """Per-fold leave-one-out hardware model rate baseline."""
    prior = float(np.mean(y_train))
    g = pd.DataFrame({"hw": train_hosts, "y": y_train}).groupby("hw")["y"].agg(["sum", "count"])
    rate = (g["sum"] + smooth * prior) / (g["count"] + smooth)
    return pd.Series(test_hosts).map(rate).fillna(prior).to_numpy(dtype=float)


def quota_top_k(df_test, scores, y_test, k_per_type=10):
    """Quota list: k_per_type slots per failure type, picking the highest-scored PCs of each type.

    Failure types: Disk, Crash, Boot/Power, Slowness, Hardware.
    For controls (no issue_type), we assign the type of the rule that scores them highest.
    Returns indices of the selected PCs and the achieved precision.
    """
    # Map each PC to its "likely failure type" based on which rule score is highest
    type_rules = {
        "Disk / Storage": "disk_pct_max",
        "Crash / Freeze": "crash_count_max",
        "Boot / Power": "uptime_min_neg",
        "Performance / Slowness": "disk_pct_max",  # proxy; no dedicated perf rule
        "Hardware Fault": "hw_model_rate",
    }

    # Use the v6 model score to rank within each type
    # For each test PC, assign failure type from issue_type if positive, else from highest-rule
    types = df_test["issue_type"].copy()
    # Normalise to the 5 categories
    type_map = {}
    for t in types.unique():
        if pd.isna(t) or t == "None" or t == "":
            type_map[t] = None
        elif "Disk" in str(t) or "Storage" in str(t):
            type_map[t] = "Disk / Storage"
        elif "Crash" in str(t) or "Freeze" in str(t):
            type_map[t] = "Crash / Freeze"
        elif "Boot" in str(t) or "Power" in str(t):
            type_map[t] = "Boot / Power"
        elif "Perf" in str(t) or "Slow" in str(t):
            type_map[t] = "Performance / Slowness"
        elif "Hardware" in str(t) or "Fault" in str(t):
            type_map[t] = "Hardware Fault"
        else:
            type_map[t] = None

    assigned = types.map(type_map)

    # For controls (None type), assign based on which rule gives them the highest rank
    # Use the model score to rank all PCs, then assign by the 5 buckets round-robin
    categories = ["Disk / Storage", "Crash / Freeze", "Boot / Power",
                   "Performance / Slowness", "Hardware Fault"]

    # Assign controls to the type with the highest corresponding rule score
    null_mask = assigned.isna()
    if null_mask.any():
        # For each control PC, assign a pseudo-type round-robin by model rank
        null_idx = np.flatnonzero(null_mask)
        model_order = desc_order(scores[null_idx])
        for i, pos in enumerate(model_order):
            assigned.iloc[null_idx[pos]] = categories[i % len(categories)]

    # Now pick top k_per_type per category by model score
    selected = []
    for cat in categories:
        cat_mask = (assigned == cat).to_numpy()
        cat_idx = np.flatnonzero(cat_mask)
        if len(cat_idx) == 0:
            continue
        cat_scores = scores[cat_idx]
        order = desc_order(cat_scores)
        pick = cat_idx[order[:k_per_type]]
        selected.extend(pick.tolist())

    selected = np.array(sorted(set(selected)))
    if len(selected) == 0:
        return 0.0, 0
    prec = float(y_test[selected].mean())
    return prec, len(selected)


def run():
    print("Step 7e: Baselines at the list level")
    print("=" * 60)

    df = load_all_folds()
    weeks = sorted(df["week"].unique())
    print(f"Loaded {len(df)} examples across weeks: {weeks}")

    # Join with fleet data for hardware model
    # Examples use pc_key as host; fleet has pc_key and host as separate columns
    fleet = pd.read_parquet(ROOT / "data" / "fleet" / "pcs.parquet",
                            columns=["pc_key", "model", "manufacturer"])
    fleet = fleet.drop_duplicates("pc_key")
    df = df.merge(fleet.rename(columns={"pc_key": "host", "model": "hw_model_fleet"}),
                  on="host", how="left")
    df["hw_model"] = df["hw_model_fleet"].fillna("unknown")

    results = {"description": "Step 7e: Baselines at the list level (Prompt 11d2)",
               "protocol": "Leave-one-week-out CV across 5 weeks (W35-W39)",
               "folds": [], "summary": {}}

    fold_metrics = {}  # {method: [per-fold dicts]}

    for test_week in weeks:
        train_weeks = [w for w in weeks if w != test_week]
        train_mask = df["week"].isin(train_weeks).to_numpy()
        test_mask = (df["week"] == test_week).to_numpy()

        train_df = df[train_mask].reset_index(drop=True)
        test_df = df[test_mask].reset_index(drop=True)

        y_train = train_df["label_hw"].to_numpy()
        y_test = test_df["label_hw"].to_numpy()
        y_any_test = test_df["label_any"].to_numpy()

        base_rate = float(y_test.mean())
        n_test = len(y_test)
        n_pos = int(y_test.sum())
        print(f"\nFold: train on {train_weeks}, test on {test_week}")
        print(f"  Train: {len(train_df)} rows ({int(y_train.sum())} hw+)")
        print(f"  Test:  {n_test} rows ({n_pos} hw+, base rate {base_rate:.4f})")

        # --- 1. Train v6 model ---
        x_train = model_x(train_df)
        x_test = model_x(test_df)
        mdl = build_predictor()
        mdl.fit(x_train, y_train)
        v6_scores = mdl.predict_proba(x_test)[:, 1]
        v6_auc = float(roc_auc_score(y_test, v6_scores))
        v6_p50 = precision_at_k(y_test, v6_scores, 50)
        v6_top50 = top_k_set(v6_scores, 50)

        print(f"  v6 model: AUC={v6_auc:.3f}, P@50={v6_p50:.3f}, lift={v6_p50/base_rate:.1f}x")

        # --- 2. Simple rule baselines ---
        rules = {}

        # 2a. disk_pct_max >= 90 (use actual max value as score)
        disk_scores = test_df["disk_pct_max"].fillna(
            train_df["disk_pct_max"].median()).to_numpy(dtype=float)
        rules["disk_pct_max"] = disk_scores

        # 2b. crash_count_sum (use sum = mean * coverage as proxy, or just max)
        crash_sum = test_df["crash_count_mean"].fillna(0).to_numpy(dtype=float) * \
                    test_df["coverage_days"].fillna(1).to_numpy(dtype=float)
        crash_max = test_df["crash_count_max"].fillna(0).to_numpy(dtype=float)
        rules["crash_count_sum"] = crash_sum
        rules["crash_count_max"] = crash_max

        # 2c. uptime_min (negated, so low uptime = high risk)
        uptime_neg = -test_df["uptime_min"].fillna(
            train_df["uptime_min"].median()).to_numpy(dtype=float)
        rules["uptime_min_neg"] = uptime_neg

        # 2d. HW model rate (leave-one-out on training)
        hw_rate = hw_model_rate_scores(
            train_df["hw_model"].to_numpy(), y_train,
            test_df["hw_model"].to_numpy(), "hw_model")
        rules["hw_model_rate"] = hw_rate

        # --- 3. Compare each rule's top 50 with v6's top 50 ---
        fold_result = {
            "test_week": test_week,
            "train_weeks": train_weeks,
            "n_test": n_test,
            "n_pos": n_pos,
            "base_rate": base_rate,
            "v6_model": {
                "auc": v6_auc,
                "p_at_50": v6_p50,
                "lift_at_50": v6_p50 / base_rate if base_rate > 0 else 0.0,
            },
            "rules": {},
        }

        for rname, rscores in rules.items():
            r_auc = float(roc_auc_score(y_test, rscores))
            r_p50 = precision_at_k(y_test, rscores, 50)
            r_top50 = top_k_set(rscores, 50)
            overlap = len(v6_top50 & r_top50)

            fold_result["rules"][rname] = {
                "auc": r_auc,
                "p_at_50": r_p50,
                "lift_at_50": r_p50 / base_rate if base_rate > 0 else 0.0,
                "overlap_with_v6_top50": overlap,
                "overlap_pct": overlap / 50,
            }
            print(f"  {rname:20s}: AUC={r_auc:.3f}, P@50={r_p50:.3f}, "
                  f"lift={r_p50/base_rate:.1f}x, overlap_with_v6={overlap}/50")

            if rname not in fold_metrics:
                fold_metrics[rname] = []
            fold_metrics[rname].append({
                "auc": r_auc, "p_at_50": r_p50,
                "lift_at_50": r_p50 / base_rate if base_rate > 0 else 0.0,
                "overlap": overlap})

        if "v6_model" not in fold_metrics:
            fold_metrics["v6_model"] = []
        fold_metrics["v6_model"].append({
            "auc": v6_auc, "p_at_50": v6_p50,
            "lift_at_50": v6_p50 / base_rate if base_rate > 0 else 0.0})

        # --- 4. Quota list: 10 per failure type = 50 total ---
        quota_prec, quota_n = quota_top_k(test_df, v6_scores, y_test, k_per_type=10)
        fold_result["quota_list"] = {
            "k_per_type": 10,
            "total_selected": quota_n,
            "precision": quota_prec,
            "lift": quota_prec / base_rate if base_rate > 0 else 0.0,
            "vs_plain_top50_precision": v6_p50,
        }
        print(f"  Quota (10/type): prec={quota_prec:.3f} (vs plain top50 {v6_p50:.3f})")

        if "quota" not in fold_metrics:
            fold_metrics["quota"] = []
        fold_metrics["quota"].append({
            "precision": quota_prec, "total": quota_n,
            "lift": quota_prec / base_rate if base_rate > 0 else 0.0})

        # --- 5. "Any ticket" upper bound ---
        # A PC is "positive" if it had ANY ticket (label_any==1), not just DH
        # Use label_any as a score to predict label_hw
        any_ticket_score = y_any_test.astype(float)
        # Add small random noise to break ties within the any-ticket group
        any_ticket_score = any_ticket_score + np.random.default_rng(42).random(len(any_ticket_score)) * 0.01
        any_auc = float(roc_auc_score(y_test, any_ticket_score))
        any_p50 = precision_at_k(y_test, any_ticket_score, 50)

        fold_result["any_ticket_upper_bound"] = {
            "description": "A PC is 'positive' if it had ANY ServiceNow incident linked to the PC, "
                           "regardless of type (not just device-health). This measures how much being "
                           "a ticket-submitter predicts device-health issues.",
            "what_counts": "any ServiceNow incident linked to the PC by hostname, regardless of "
                           "category or resolution - includes device-health, software, access, "
                           "network, and all other types",
            "auc_any_predicts_hw": any_auc,
            "p_at_50": any_p50,
            "n_any_ticket": int(y_any_test.sum()),
            "n_hw_ticket": n_pos,
            "hw_among_any_ticket": float(y_test[y_any_test == 1].mean()) if y_any_test.sum() > 0 else 0.0,
        }
        print(f"  Any-ticket upper bound: AUC={any_auc:.3f}, "
              f"HW|any={fold_result['any_ticket_upper_bound']['hw_among_any_ticket']:.3f}")

        if "any_ticket" not in fold_metrics:
            fold_metrics["any_ticket"] = []
        fold_metrics["any_ticket"].append({
            "auc": any_auc, "p_at_50": any_p50,
            "hw_among_any": fold_result["any_ticket_upper_bound"]["hw_among_any_ticket"]})

        results["folds"].append(fold_result)

    # --- Summary: per-fold and mean ---
    print("\n" + "=" * 60)
    print("Summary (mean across folds):")
    summary = {}
    for method, vals in fold_metrics.items():
        m = {}
        for key in vals[0]:
            arr = [v[key] for v in vals]
            m[key] = {"per_fold": arr, "mean": float(np.mean(arr)), "std": float(np.std(arr))}
        summary[method] = m
        if "auc" in m:
            print(f"  {method:20s}: AUC={m['auc']['mean']:.3f} +/- {m['auc']['std']:.3f}", end="")
        if "p_at_50" in m:
            print(f", P@50={m['p_at_50']['mean']:.3f} +/- {m['p_at_50']['std']:.3f}", end="")
        if "precision" in m:
            print(f", prec={m['precision']['mean']:.3f} +/- {m['precision']['std']:.3f}", end="")
        if "overlap" in m:
            print(f", overlap={m['overlap']['mean']:.1f}/50", end="")
        print()

    results["summary"] = summary

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\nSaved -> {OUT}")
    return results


if __name__ == "__main__":
    run()
