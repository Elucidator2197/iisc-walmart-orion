#!/usr/bin/env python3
"""Step 7f (Prompt 11d2): Segments - per-segment AUC and precision.

Joins v6 examples with fleet PC metadata (country, device_role_type, manufacturer,
model, chassis_type). Leave-one-week-out CV across W35-W39.

For each fold:
  1. Train v6 model on 4 weeks, score the held-out week
  2. For each segment category: compute AUC and precision@k
  3. Train separate models per segment vs one model
  4. Train model with segment features as label-encoded inputs
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import LabelEncoder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.evaluation import evaluation as EV

EXAMPLES_DIR = ROOT / "data" / "examples_v6_11d2"
FLEET_PATH = ROOT / "data" / "fleet" / "pcs.parquet"
OUT = ROOT / "runs" / "2026-10-24_studies_11d2" / "step7f_segments.json"


def load_all_folds():
    parts = []
    for f in sorted(EXAMPLES_DIR.glob("*.parquet")):
        parts.append(pd.read_parquet(f))
    return pd.concat(parts, ignore_index=True)


def build_predictor():
    return E.build_predictor(C.PREDICTOR, profile=False)


def model_x(df):
    return df[C.FEATURE_COLS].to_numpy()


def desc_order(s, seed=42):
    s = np.asarray(s)
    return np.lexsort((np.random.default_rng(seed).random(len(s)), -s))


def precision_at_k(y, s, k=50):
    if len(y) < k:
        k = len(y)
    if k == 0:
        return float("nan")
    order = desc_order(s)
    return float(y[order[:k]].mean())


def safe_auc(y, s):
    if len(np.unique(y)) < 2:
        return float("nan")
    return float(roc_auc_score(y, s))


def segment_metrics(y, scores, min_examples=20):
    """Compute AUC and P@k for a segment."""
    n = len(y)
    n_pos = int(y.sum())
    if n < min_examples or n_pos < 3 or n_pos == n:
        return None
    auc = safe_auc(y, scores)
    # P@50 for large segments, P@10 for small
    k = 50 if n >= 200 else 10
    p_at_k = precision_at_k(y, scores, k)
    base_rate = float(y.mean())
    return {
        "n": n,
        "n_pos": n_pos,
        "base_rate": base_rate,
        "auc": auc,
        f"p_at_{k}": p_at_k,
        "k": k,
        "lift": p_at_k / base_rate if base_rate > 0 else 0.0,
    }


def run():
    print("Step 7f: Segments - per-segment AUC and precision")
    print("=" * 60)

    df = load_all_folds()
    weeks = sorted(df["week"].unique())
    print(f"Loaded {len(df)} examples across weeks: {weeks}")

    # Join with fleet metadata
    # Examples use pc_key as host; fleet has pc_key and host as separate columns
    fleet = pd.read_parquet(FLEET_PATH,
                            columns=["pc_key", "country", "device_role_type",
                                     "manufacturer", "model", "chassis_type"])
    fleet = fleet.drop_duplicates("pc_key").rename(columns={"pc_key": "host", "model": "hw_model"})
    df = df.merge(fleet, on="host", how="left")

    df["hw_model"] = df["hw_model"].fillna("unknown")

    df["country"] = df["country"].fillna("unknown").replace("", "unknown")
    df["device_role_type"] = df["device_role_type"].fillna("unknown").replace("", "unknown")
    df["manufacturer"] = df["manufacturer"].fillna("unknown").replace("", "unknown")
    df["chassis_type"] = df["chassis_type"].fillna("unknown").replace("", "unknown")

    # Simplify chassis_type to Desktop / Laptop / Other
    chassis_map = {}
    for v in df["chassis_type"].unique():
        vl = str(v).lower()
        if "desktop" in vl or "mini" in vl:
            chassis_map[v] = "Desktop"
        elif "notebook" in vl or "laptop" in vl or "convertible" in vl or "portable" in vl:
            chassis_map[v] = "Laptop"
        else:
            chassis_map[v] = "Other"
    df["chassis_group"] = df["chassis_type"].map(chassis_map)

    segment_categories = {
        "country": ("country", 50),       # min 50 examples
        "device_role_type": ("device_role_type", 50),
        "manufacturer": ("manufacturer", 50),
        "hardware_model": ("hw_model", 50),
        "chassis_group": ("chassis_group", 50),
    }

    results = {
        "description": "Step 7f: Segments (Prompt 11d2)",
        "protocol": "Leave-one-week-out CV across 5 weeks (W35-W39)",
        "folds": [],
        "segment_summary": {},
        "separate_model_comparison": {},
        "segment_features_comparison": {},
    }

    # Accumulators across folds
    all_seg_metrics = {}   # {category: {segment: [per-fold dicts]}}
    all_separate = {}      # {segment_category: [{"segment": ..., "separate_auc": ..., "single_auc": ...}]}
    all_single_auc = []
    all_augmented_auc = []

    for test_week in weeks:
        train_weeks = [w for w in weeks if w != test_week]
        train_mask = df["week"].isin(train_weeks).to_numpy()
        test_mask = (df["week"] == test_week).to_numpy()

        train_df = df[train_mask].reset_index(drop=True)
        test_df = df[test_mask].reset_index(drop=True)

        y_train = train_df["label_hw"].to_numpy()
        y_test = test_df["label_hw"].to_numpy()

        print(f"\nFold: train on {train_weeks}, test on {test_week}")
        print(f"  Train: {len(train_df)} ({int(y_train.sum())} hw+), "
              f"Test: {len(test_df)} ({int(y_test.sum())} hw+)")

        # --- 1. Train v6 model (single model for all segments) ---
        x_train = model_x(train_df)
        x_test = model_x(test_df)
        mdl = build_predictor()
        mdl.fit(x_train, y_train)
        v6_scores = mdl.predict_proba(x_test)[:, 1]
        single_auc = safe_auc(y_test, v6_scores)
        print(f"  Single model AUC: {single_auc:.3f}")
        all_single_auc.append(single_auc)

        fold_result = {
            "test_week": test_week,
            "single_model_auc": single_auc,
            "segments": {},
        }

        # --- 2-4. Per-segment metrics ---
        for cat_name, (col, min_n) in segment_categories.items():
            fold_result["segments"][cat_name] = {}

            # For hardware_model, filter to models with >= 20 DH cases in training
            if cat_name == "hardware_model":
                hw_dh = train_df[train_df["label_hw"] == 1].groupby(col).size()
                eligible_models = set(hw_dh[hw_dh >= 20].index)
            else:
                eligible_models = None

            for seg_val, seg_idx in test_df.groupby(col).groups.items():
                if eligible_models is not None and seg_val not in eligible_models:
                    continue

                seg_test = test_df.loc[seg_idx]
                seg_y = seg_test["label_hw"].to_numpy()
                seg_scores = v6_scores[seg_idx.to_numpy()]

                if len(seg_test) < min_n:
                    continue

                sm = segment_metrics(seg_y, seg_scores, min_examples=min_n)
                if sm is None:
                    continue

                seg_key = str(seg_val)
                fold_result["segments"][cat_name][seg_key] = sm

                if cat_name not in all_seg_metrics:
                    all_seg_metrics[cat_name] = {}
                if seg_key not in all_seg_metrics[cat_name]:
                    all_seg_metrics[cat_name][seg_key] = []
                all_seg_metrics[cat_name][seg_key].append(sm)

        # --- 5. Separate models per segment ---
        for seg_cat in ["chassis_group", "device_role_type", "country"]:
            col = segment_categories[seg_cat][0]

            for seg_val in test_df[col].unique():
                seg_train = train_df[train_df[col] == seg_val]
                seg_test_mask = (test_df[col] == seg_val).to_numpy()
                seg_test_rows = test_df[seg_test_mask]

                if len(seg_train) < 30 or len(seg_test_rows) < 30:
                    continue
                y_seg_train = seg_train["label_hw"].to_numpy()
                y_seg_test = seg_test_rows["label_hw"].to_numpy()

                if y_seg_train.sum() < 5 or len(np.unique(y_seg_test)) < 2:
                    continue

                # Separate model: trained only on this segment's training data
                x_seg_train = model_x(seg_train)
                x_seg_test = model_x(seg_test_rows)
                try:
                    seg_mdl = build_predictor()
                    seg_mdl.fit(x_seg_train, y_seg_train)
                    seg_scores_sep = seg_mdl.predict_proba(x_seg_test)[:, 1]
                    sep_auc = safe_auc(y_seg_test, seg_scores_sep)
                except Exception:
                    sep_auc = float("nan")

                # Single model on same PCs
                single_seg_scores = v6_scores[seg_test_mask]
                single_seg_auc = safe_auc(y_seg_test, single_seg_scores)

                entry = {
                    "segment": str(seg_val),
                    "n_train": len(seg_train),
                    "n_test": len(seg_test_rows),
                    "n_pos_train": int(y_seg_train.sum()),
                    "n_pos_test": int(y_seg_test.sum()),
                    "separate_auc": sep_auc,
                    "single_auc": single_seg_auc,
                    "delta": sep_auc - single_seg_auc if not (np.isnan(sep_auc) or np.isnan(single_seg_auc)) else float("nan"),
                }

                key = f"{seg_cat}"
                if key not in all_separate:
                    all_separate[key] = []
                all_separate[key].append(entry)

                if not np.isnan(sep_auc):
                    print(f"  Separate model [{seg_cat}={seg_val}]: "
                          f"sep AUC={sep_auc:.3f} vs single={single_seg_auc:.3f} "
                          f"(delta={entry['delta']:+.3f})")

        # --- 6. Model with segment features as label-encoded inputs ---
        seg_cols_to_add = ["country", "device_role_type", "manufacturer"]
        encoders = {}
        x_train_aug = x_train.copy()
        x_test_aug = x_test.copy()

        for sc in seg_cols_to_add:
            le = LabelEncoder()
            # Fit on the union of train and test to avoid unseen labels
            all_vals = pd.concat([train_df[sc], test_df[sc]]).astype(str)
            le.fit(all_vals)
            encoders[sc] = le
            train_enc = le.transform(train_df[sc].astype(str)).reshape(-1, 1).astype(float)
            test_enc = le.transform(test_df[sc].astype(str)).reshape(-1, 1).astype(float)
            x_train_aug = np.hstack([x_train_aug, train_enc])
            x_test_aug = np.hstack([x_test_aug, test_enc])

        aug_mdl = build_predictor()
        aug_mdl.fit(x_train_aug, y_train)
        aug_scores = aug_mdl.predict_proba(x_test_aug)[:, 1]
        aug_auc = safe_auc(y_test, aug_scores)
        all_augmented_auc.append(aug_auc)
        delta_aug = aug_auc - single_auc
        print(f"  Augmented model (+ segment features): AUC={aug_auc:.3f} "
              f"(delta vs baseline: {delta_aug:+.3f})")

        fold_result["augmented_model"] = {
            "auc": aug_auc,
            "delta_vs_single": delta_aug,
            "added_features": seg_cols_to_add,
        }

        results["folds"].append(fold_result)

    # --- Summaries ---
    print("\n" + "=" * 60)
    print("Summary across folds:")

    # Segment summary
    for cat_name, segs in all_seg_metrics.items():
        results["segment_summary"][cat_name] = {}
        print(f"\n  {cat_name}:")
        for seg_key, vals in sorted(segs.items()):
            if len(vals) < 2:
                continue
            aucs = [v["auc"] for v in vals if not np.isnan(v["auc"])]
            ns = [v["n"] for v in vals]
            n_pos_list = [v["n_pos"] for v in vals]
            base_rates = [v["base_rate"] for v in vals]
            summary_entry = {
                "mean_auc": float(np.mean(aucs)) if aucs else float("nan"),
                "std_auc": float(np.std(aucs)) if aucs else float("nan"),
                "mean_n": float(np.mean(ns)),
                "mean_n_pos": float(np.mean(n_pos_list)),
                "mean_base_rate": float(np.mean(base_rates)),
                "n_folds": len(vals),
                "per_fold_auc": aucs,
            }
            results["segment_summary"][cat_name][seg_key] = summary_entry
            if aucs:
                print(f"    {seg_key:30s}: AUC={np.mean(aucs):.3f} +/- {np.std(aucs):.3f} "
                      f"(n~{np.mean(ns):.0f}, pos~{np.mean(n_pos_list):.0f}, "
                      f"rate={np.mean(base_rates):.3f}, {len(vals)} folds)")

    # Separate model comparison
    print("\n  Separate vs single model:")
    for seg_cat, entries in all_separate.items():
        seg_df = pd.DataFrame(entries)
        results["separate_model_comparison"][seg_cat] = {}
        for seg_val, grp in seg_df.groupby("segment"):
            deltas = grp["delta"].dropna()
            if len(deltas) == 0:
                continue
            sep_aucs = grp["separate_auc"].dropna()
            single_aucs = grp["single_auc"].dropna()
            entry = {
                "mean_separate_auc": float(sep_aucs.mean()),
                "mean_single_auc": float(single_aucs.mean()),
                "mean_delta": float(deltas.mean()),
                "n_folds": len(deltas),
                "separate_wins": int((deltas > 0).sum()),
            }
            results["separate_model_comparison"][seg_cat][seg_val] = entry
            print(f"    [{seg_cat}] {seg_val:20s}: "
                  f"sep={sep_aucs.mean():.3f} vs single={single_aucs.mean():.3f} "
                  f"(delta={deltas.mean():+.3f}, wins {(deltas > 0).sum()}/{len(deltas)})")

    # Augmented model summary
    mean_single = float(np.mean(all_single_auc))
    mean_aug = float(np.mean(all_augmented_auc))
    results["segment_features_comparison"] = {
        "baseline_mean_auc": mean_single,
        "augmented_mean_auc": mean_aug,
        "delta": mean_aug - mean_single,
        "per_fold_baseline": all_single_auc,
        "per_fold_augmented": all_augmented_auc,
        "added_features": ["country", "device_role_type", "manufacturer"],
    }
    print(f"\n  Augmented model: {mean_aug:.3f} vs baseline {mean_single:.3f} "
          f"(delta: {mean_aug - mean_single:+.3f})")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\nSaved -> {OUT}")
    return results


if __name__ == "__main__":
    run()
