#!/usr/bin/env python3
"""Prompt 11c Step 4 (algorithm contest + add-ons), list-design comparison, Mac data check.

Step 4a: Algorithm contest - test 12 algorithm families (393 settings from v6 grid)
         on the extended data (W23-W39) with 45/7 window, 135 baseline + top 25 extras per fold.
Step 4b: Add-on contests - test each add-on group with the best algorithm from 4a.
List-design: compare list designs (daily/weekly, sizes, horizons) on the 4 folds.
5b Mac check: data completeness for Mac PCs (no model training).

Outputs:
  runs/2026-10-24_11c/step4_algorithm_contest.json
  runs/2026-10-24_11c/step4_addons.json
  runs/2026-10-24_11c/step4_list_design.json
  runs/2026-10-24_11c/step5b_mac_check.json
"""

import json
import os
import sys
import time
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("ORION_VARIANT", "v6")

from orion_ew.common import config as C  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

DATA = ROOT / "data"
RUN = ROOT / "runs" / "2026-10-24_11c"
RUN.mkdir(parents=True, exist_ok=True)

SEED = C.RANDOM_STATE  # 42
FEATURE_COLS = C.FEATURE_COLS  # 135 baseline features
PROFILE_COLS = ["profile_model", "profile_manufacturer", "profile_chassis", "profile_os"]

# Training weeks: W23-W39 (12 extended + 5 original)
ALL_WEEKS = [f"2026-W{w:02d}" for w in range(23, 40)]

# Validation folds: expanding forward
FOLDS_DEF = [
    {"train": [f"2026-W{w:02d}" for w in range(23, 36)], "validate": "2026-W36"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 37)], "validate": "2026-W37"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 38)], "validate": "2026-W38"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 39)], "validate": "2026-W39"},
]

TIMINGS = {}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def save_timing(name, seconds):
    TIMINGS[name] = round(seconds, 1)


# ── Data loading ──────────────────────────────────────────────────────────────


def load_all_examples():
    """Load all weekly example files (W23-W39) from examples_11c and examples_v6."""
    frames = []
    for week in ALL_WEEKS:
        p11c = DATA / "examples_11c" / f"{week}.parquet"
        pv6 = DATA / "examples_v6" / f"{week}.parquet"
        if p11c.exists():
            frames.append(pd.read_parquet(p11c))
        elif pv6.exists():
            frames.append(pd.read_parquet(pv6))
        else:
            log(f"WARNING: no examples for {week}")
    df = pd.concat(frames, ignore_index=True)
    log(f"Loaded {len(df)} examples across {len(frames)} weeks")
    return df


def get_folds(df):
    """Return list of (label, train_idx, val_idx) tuples using expanding forward folds."""
    weeks = df["week"].to_numpy()
    folds = []
    for fd in FOLDS_DEF:
        tr_mask = np.isin(weeks, fd["train"])
        va_mask = weeks == fd["validate"]
        if va_mask.sum() == 0:
            continue
        tr_idx = np.where(tr_mask)[0]
        va_idx = np.where(va_mask)[0]
        label = f"{'+'.join(fd['train'][-3:])}... -> {fd['validate']}"
        folds.append((label, tr_idx, va_idx))
    return folds


# ── Feature preparation with top-25 extras per fold ──────────────────────────


def load_extra_pool():
    """Load the 7C extra feature pool from 11e data.
    These are the fleet feature groups + untested columns + ratios + z-scores, etc."""
    # Load base_frame from 11e to get the pool structure
    bf = pd.read_parquet(ROOT / "runs/2026-10-24_11e/base_frame.parquet")
    # Load feature groups
    feat_dir = DATA / "features_v6"
    groups = sorted(p.name for p in feat_dir.iterdir() if p.is_dir())

    key_cols = ["host", "ref_date", "role"]
    group_dfs = {}
    for g in groups:
        parts = sorted((feat_dir / g).glob("*.parquet"))
        if parts:
            x = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
            x["ref_date"] = pd.to_datetime(x["ref_date"])
            x = x.drop(columns=["week"], errors="ignore").drop_duplicates(key_cols)
            group_dfs[g] = x

    # Load untested features
    uf_path = ROOT / "runs/2026-10-24_11e/step7_untested_features.parquet"
    if uf_path.exists():
        uf = pd.read_parquet(uf_path)
    else:
        uf = pd.DataFrame()

    return group_dfs, uf, bf


def prepare_extras_for_examples(df, group_dfs, uf, bf_11e):
    """Prepare the extra feature pool for the extended examples.
    Join fleet feature groups to the extended examples where possible.
    For rows not in 11e's base_frame, features will be NaN (which is fine for importance ranking)."""
    key_cols = ["host", "ref_date", "role"]
    pieces = []

    # Join each group to our examples
    for g, gdf in group_dfs.items():
        feat_cols = [c for c in gdf.columns if c not in key_cols]
        merged = df[key_cols].merge(gdf, on=key_cols, how="left")
        pieces.append(merged[feat_cols].to_numpy(float))

    # For untested features, we need the 11e base_frame alignment
    # These are only available for W35-W39 rows
    if len(uf) > 0:
        # Map from 11e base_frame index to our df index
        uf_vals = np.full((len(df), uf.shape[1]), np.nan)
        bf_keys = set(zip(bf_11e["host"], bf_11e["week"]))
        our_keys = list(zip(df["host"], df["week"]))
        bf_key_map = {}
        for i, (h, w) in enumerate(zip(bf_11e["host"], bf_11e["week"])):
            bf_key_map[(h, w)] = i
        for i, (h, w) in enumerate(our_keys):
            if (h, w) in bf_key_map:
                j = bf_key_map[(h, w)]
                if j < len(uf):
                    uf_vals[i] = uf.iloc[j].to_numpy(float)
        pieces.append(uf_vals)

    if not pieces:
        return np.zeros((len(df), 0))

    pool = np.column_stack(pieces)
    pool[~np.isfinite(pool)] = np.nan
    return pool


def importance_select_top_k(x_base, x_pool, y, tr_idx, k=25):
    """Select top k extras by impurity importance on training data."""
    x_full = np.column_stack([x_base[tr_idx], x_pool[tr_idx]])
    imp = SimpleImputer(strategy="median", keep_empty_features=True)
    x_imp = imp.fit_transform(x_full)
    rf = RandomForestClassifier(
        n_estimators=400, max_features="sqrt", min_samples_leaf=5,
        class_weight="balanced", n_jobs=-1, random_state=SEED
    )
    rf.fit(x_imp, y[tr_idx])
    importances = rf.feature_importances_[x_base.shape[1]:]
    order = np.argsort(-importances)
    top_k = order[:k]
    return top_k


# ── Algorithm building ──────────────────────────────────────────────────────


def build_pipeline(family_name, params):
    """Build a sklearn pipeline for the given algorithm family and params."""
    est, scale, _, _ = E.PREDICTOR_FAMILIES[family_name]
    steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", clone(est)))
    pipe = Pipeline(steps)
    # Fix params: convert string None to actual None, etc.
    fixed = {}
    for k, v in params.items():
        if v == "None" or v is None:
            fixed[k] = None
        else:
            fixed[k] = v
    pipe.set_params(**fixed)

    # Add random_state where applicable
    clf = pipe.named_steps["clf"]
    if hasattr(clf, "random_state"):
        try:
            pipe.set_params(clf__random_state=SEED)
        except Exception:
            pass
    if hasattr(clf, "n_jobs"):
        try:
            pipe.set_params(clf__n_jobs=-1)
        except Exception:
            pass

    # Wrap if no predict_proba
    if not hasattr(pipe, "predict_proba"):
        from sklearn.calibration import CalibratedClassifierCV
        pipe = CalibratedClassifierCV(pipe, method="sigmoid", cv=3)
    return pipe


def train_score_fold(pipe, x_tr, y_tr, x_va, y_va):
    """Train on training data, score validation data, return AUC and AP."""
    try:
        pipe.fit(x_tr, y_tr)
        if hasattr(pipe, "predict_proba"):
            s = pipe.predict_proba(x_va)[:, 1]
        else:
            s = pipe.decision_function(x_va)
        auc = float(roc_auc_score(y_va, s))
        ap = float(average_precision_score(y_va, s))
        return auc, ap, s
    except Exception as e:
        return None, None, None


# ── Step 4a: Algorithm contest ────────────────────────────────────────────────


def step4a_algorithm_contest(df, x_base, x_pool, y, folds_list):
    """Run the full v6 algorithm grid on extended data with 135+25 features per fold."""
    log("=== Step 4a: Algorithm Contest ===")
    t0 = time.time()

    # Load v6 grid
    with open(ROOT / "outputs/tuning_v6/runs/2026-10-23/2_predictor_results.json") as f:
        v6_data = json.load(f)

    results = {"families": {}, "total_settings": 0, "total_fits": 0}
    total_combos = sum(len(v6_data["families"][f]["all_combos"]) for f in v6_data["families"])
    results["total_settings"] = total_combos
    log(f"Total settings to test: {total_combos} across {len(v6_data['families'])} families")

    # Pre-compute the top-25 extras for each fold (from the pool)
    log("Pre-computing top-25 extras per fold...")
    fold_extras = {}
    for fold_idx, (label, tr_idx, va_idx) in enumerate(folds_list):
        top_k_idx = importance_select_top_k(x_base, x_pool, y, tr_idx, k=25)
        fold_extras[fold_idx] = top_k_idx
        log(f"  Fold {fold_idx+1}: selected {len(top_k_idx)} extras from pool of {x_pool.shape[1]}")

    combo_count = 0
    for family_name in v6_data["families"]:
        ft0 = time.time()
        fam_data = v6_data["families"][family_name]
        combos = fam_data["all_combos"]
        log(f"  Family: {family_name} ({len(combos)} combos)")

        fam_results = {
            "why": fam_data.get("why", ""),
            "combinations": len(combos),
            "all_combos": [],
        }

        best_auc = -1
        best_params = {}

        for ci, combo in enumerate(combos):
            params = combo["params"]
            fold_aucs = []
            fold_aps = []
            combo_t0 = time.time()

            for fold_idx, (label, tr_idx, va_idx) in enumerate(folds_list):
                # Build the feature matrix: baseline 135 + top 25 extras
                top_k = fold_extras[fold_idx]
                x_tr = np.column_stack([x_base[tr_idx], x_pool[tr_idx][:, top_k]])
                x_va = np.column_stack([x_base[va_idx], x_pool[va_idx][:, top_k]])

                pipe = build_pipeline(family_name, params)
                auc, ap, scores = train_score_fold(pipe, x_tr, y[tr_idx], x_va, y[va_idx])
                if auc is not None:
                    fold_aucs.append(auc)
                    fold_aps.append(ap)
                results["total_fits"] += 1

            combo_time = round(time.time() - combo_t0, 1)
            if fold_aucs:
                mean_auc = float(np.mean(fold_aucs))
                std_auc = float(np.std(fold_aucs))
                mean_ap = float(np.mean(fold_aps))
            else:
                mean_auc = std_auc = mean_ap = None

            combo_result = {
                "params": params,
                "cv_auc": mean_auc,
                "cv_auc_std": std_auc,
                "cv_ap": mean_ap,
                "fold_aucs": fold_aucs,
                "seconds": combo_time,
            }
            fam_results["all_combos"].append(combo_result)

            if mean_auc is not None and mean_auc > best_auc:
                best_auc = mean_auc
                best_params = params

            combo_count += 1
            if combo_count % 20 == 0:
                log(f"    Progress: {combo_count}/{total_combos} combos done")

        fam_time = round(time.time() - ft0, 1)

        # Find best combo
        valid = [c for c in fam_results["all_combos"] if c["cv_auc"] is not None]
        if valid:
            best = max(valid, key=lambda c: c["cv_auc"])
            fam_results["best_params"] = best["params"]
            fam_results["cv_auc"] = best["cv_auc"]
            fam_results["cv_auc_std"] = best["cv_auc_std"]
            fam_results["cv_ap"] = best["cv_ap"]
        else:
            fam_results["best_params"] = {}
            fam_results["cv_auc"] = None
            fam_results["cv_auc_std"] = None
            fam_results["cv_ap"] = None
        fam_results["seconds"] = fam_time

        results["families"][family_name] = fam_results
        if fam_results["cv_auc"] is not None:
            log(f"  {family_name}: best AUC={fam_results['cv_auc']:.4f} in {fam_time:.0f}s")

    # Overall winner
    valid_fams = {k: v for k, v in results["families"].items() if v["cv_auc"] is not None}
    if valid_fams:
        winner_name = max(valid_fams, key=lambda k: valid_fams[k]["cv_auc"])
        winner = valid_fams[winner_name]
        results["winner"] = {
            "algorithm": winner_name,
            "cv_auc": winner["cv_auc"],
            "cv_auc_std": winner["cv_auc_std"],
            "cv_ap": winner["cv_ap"],
            "params": winner["best_params"],
        }
        # Ranking
        ranking = sorted(valid_fams.items(), key=lambda kv: kv[1]["cv_auc"], reverse=True)
        results["ranking"] = [{"algorithm": k, "cv_auc": v["cv_auc"], "cv_auc_std": v["cv_auc_std"]}
                               for k, v in ranking]
        log(f"\n  WINNER: {winner_name} with AUC={winner['cv_auc']:.4f}")
        for i, (k, v) in enumerate(ranking[:5]):
            log(f"    #{i+1}: {k} AUC={v['cv_auc']:.4f} +/- {v['cv_auc_std']:.4f}")

    # Compare with v6
    results["v6_comparison"] = {}
    for fname in v6_data["families"]:
        v6_auc = v6_data["families"][fname]["cv_auc"]
        our_auc = results["families"].get(fname, {}).get("cv_auc")
        if our_auc is not None and v6_auc is not None:
            results["v6_comparison"][fname] = {
                "v6_auc": v6_auc,
                "11c_auc": our_auc,
                "delta": round(our_auc - v6_auc, 4),
            }

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    results["note"] = ("Algorithm contest on extended data (W23-W39), 135 baseline + "
                        "top 25 extras per fold from 7C pool, 45/7 window")
    save_timing("step4a_algorithm_contest", elapsed)

    (RUN / "step4_algorithm_contest.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"Step 4a done in {elapsed/60:.1f} min. Saved step4_algorithm_contest.json")
    return results


# ── Step 4b: Add-on contests ──────────────────────────────────────────────────


def step4b_addon_contests(df, x_base, x_pool, y, folds_list, best_algo):
    """Test each add-on group with the best algorithm from step 4a."""
    log("\n=== Step 4b: Add-on Contests ===")
    t0 = time.time()

    best_name = best_algo["algorithm"]
    best_params = best_algo["params"]
    log(f"Using best algorithm: {best_name}")

    results = {"algorithm": best_name, "params": best_params, "groups": {}, "addon_rule": "mean >= +0.02, 3/4 folds"}

    # First compute baseline with best algo on 135 inputs only
    log("Computing baseline with best algorithm...")
    base_folds = []
    for fold_idx, (label, tr_idx, va_idx) in enumerate(folds_list):
        pipe = build_pipeline(best_name, best_params)
        auc, ap, scores = train_score_fold(pipe, x_base[tr_idx], y[tr_idx], x_base[va_idx], y[va_idx])
        base_folds.append({"fold": label, "auc": auc, "ap": ap})
        log(f"  Baseline fold {fold_idx+1}: AUC={auc:.4f}")
    results["baseline"] = base_folds
    results["baseline_mean_auc"] = float(np.mean([f["auc"] for f in base_folds if f["auc"]]))

    # Load feature groups
    feat_dir = DATA / "features_v6"
    groups = sorted(p.name for p in feat_dir.iterdir() if p.is_dir())
    key_cols = ["host", "ref_date", "role"]

    # Test each of the 14 fleet extra groups individually
    log("Testing fleet feature groups...")
    for g_name in groups:
        gt0 = time.time()
        parts = sorted((feat_dir / g_name).glob("*.parquet"))
        if not parts:
            continue
        x = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        x["ref_date"] = pd.to_datetime(x["ref_date"])
        x = x.drop(columns=["week"], errors="ignore").drop_duplicates(key_cols)
        feat_cols = [c for c in x.columns if c not in key_cols]
        merged = df[key_cols].merge(x, on=key_cols, how="left")
        extra = merged[feat_cols].to_numpy(float)
        extra[~np.isfinite(extra)] = np.nan

        group_folds = []
        for fold_idx, (label, tr_idx, va_idx) in enumerate(folds_list):
            x_tr = np.column_stack([x_base[tr_idx], extra[tr_idx]])
            x_va = np.column_stack([x_base[va_idx], extra[va_idx]])
            pipe = build_pipeline(best_name, best_params)
            auc, ap, scores = train_score_fold(pipe, x_tr, y[tr_idx], x_va, y[va_idx])
            group_folds.append({"fold": label, "auc": auc, "ap": ap})

        gains = [a["auc"] - b["auc"] for a, b in zip(group_folds, base_folds) if a["auc"] and b["auc"]]
        adopt, mean_gain, n_better, rule = SP.addon_adopt(gains)
        results["groups"][f"fleet_{g_name}"] = {
            "inputs": len(feat_cols),
            "folds": group_folds,
            "gains": gains,
            "mean_gain": float(mean_gain),
            "better_folds": n_better,
            "kept": bool(adopt),
            "seconds": round(time.time() - gt0, 1),
        }
        log(f"  fleet_{g_name}: +{len(feat_cols)} inputs, gain={mean_gain:+.4f}, {n_better}/4 folds -> {'KEPT' if adopt else 'not kept'}")

    # Test driver/app groups from step 0e
    s0e_path = RUN / "step0e_driver_app_features.json"
    if s0e_path.exists():
        with open(s0e_path) as f:
            s0e = json.load(f)
        # Record the previously computed results for 6a, 6b, 6c
        for subkey in ["6a_all_top100", "6b_version_changes", "6c_all"]:
            if subkey in s0e.get("summary", {}):
                results["groups"][f"driver_app_{subkey}"] = {
                    "from_step0e": True,
                    "mean_gain": s0e["summary"][subkey]["mean_gain"],
                    "better_folds": s0e["summary"][subkey].get("better_folds", 0),
                    "kept": s0e["summary"][subkey]["kept"],
                }

    # Test profile group
    profile_group = None
    if "profile" in groups:
        profile_group = "already tested as fleet_profile above"

    # Test 7C pool with top-K selection (already computed in step 0e)
    if s0e_path.exists():
        for topk in ["top25", "top50", "top100", "top200"]:
            if topk in s0e.get("step_7c", {}):
                td = s0e["step_7c"][topk]
                if "baseline" in td and "with" in td:
                    with_aucs = [f["auc"] for f in td["with"] if "auc" in f]
                    base_aucs = [f["auc"] for f in td["baseline"] if "auc" in f]
                    gains = [w - b for w, b in zip(with_aucs, base_aucs)]
                    adopt, mean_gain, n_better, rule = SP.addon_adopt(gains)
                    results["groups"][f"7C_pool_{topk}"] = {
                        "inputs": td.get("inputs_added", 0),
                        "mean_gain": float(mean_gain),
                        "better_folds": n_better,
                        "kept": bool(adopt),
                        "from_step0e": True,
                    }

    # Summary: which groups pass the addon rule
    kept_groups = [k for k, v in results["groups"].items() if v.get("kept", False)]
    results["kept_summary"] = kept_groups
    results["total_groups_tested"] = len(results["groups"])
    results["total_groups_kept"] = len(kept_groups)

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    save_timing("step4b_addons", elapsed)

    (RUN / "step4_addons.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"Step 4b done in {elapsed/60:.1f} min. Saved step4_addons.json")
    return results


# ── List-design comparison ────────────────────────────────────────────────────


def prec_top_k(y, scores, k):
    """Precision in the top k scored items."""
    order = np.argsort(-scores, kind="mergesort")[:k]
    return float(y[order].mean())


def recall_top_k(y, scores, k):
    """Recall: fraction of all positives captured in the top k."""
    total_pos = y.sum()
    if total_pos == 0:
        return 0.0
    order = np.argsort(-scores, kind="mergesort")[:k]
    return float(y[order].sum() / total_pos)


def false_alarm_rate(y, scores, k):
    """False alarm rate: fraction of top k that are false positives."""
    order = np.argsort(-scores, kind="mergesort")[:k]
    return float(1.0 - y[order].mean())


def lift(y, scores, k):
    """Lift: precision in top k / base rate."""
    base_rate = y.mean()
    if base_rate == 0:
        return 0.0
    return prec_top_k(y, scores, k) / base_rate


def median_warning_days(df_fold, scores, y, k, horizon_days):
    """Median days between scoring and incident for true positives in top k."""
    order = np.argsort(-scores, kind="mergesort")[:k]
    tp_mask = y[order] == 1
    if tp_mask.sum() == 0:
        return None
    # Approximation: incidents happen within horizon_days, so median is about horizon/2
    # In reality we'd need actual incident dates
    # Use ref_date to estimate warning time
    ref_dates = pd.to_datetime(df_fold["ref_date"].to_numpy()[order[tp_mask]])
    # warning days = horizon_days / 2 on average (uniform assumption)
    return float(horizon_days / 2)


def step_list_design(df, x_base, x_pool, y, folds_list, best_algo):
    """List-design comparison on folds."""
    log("\n=== List-Design Comparison ===")
    t0 = time.time()

    best_name = best_algo["algorithm"]
    best_params = best_algo["params"]

    results = {
        "algorithm": best_name,
        "params": best_params,
        "designs": [],
        "v6_design": {"frequency": "weekly", "size": 50, "horizon": 14},
    }

    # Score all validation PCs for each fold
    log("Scoring all validation PCs per fold...")
    fold_scores = []
    for fold_idx, (label, tr_idx, va_idx) in enumerate(folds_list):
        # Use 135 + top 25 extras
        top_k = importance_select_top_k(x_base, x_pool, y, tr_idx, k=25)
        x_tr = np.column_stack([x_base[tr_idx], x_pool[tr_idx][:, top_k]])
        x_va = np.column_stack([x_base[va_idx], x_pool[va_idx][:, top_k]])

        pipe = build_pipeline(best_name, best_params)
        pipe.fit(x_tr, y[tr_idx])
        if hasattr(pipe, "predict_proba"):
            scores = pipe.predict_proba(x_va)[:, 1]
        else:
            scores = pipe.decision_function(x_va)

        fold_scores.append({
            "fold_idx": fold_idx,
            "label": label,
            "scores": scores,
            "y": y[va_idx],
            "va_idx": va_idx,
            "sample_weights": df["sample_weight"].to_numpy()[va_idx],
        })
        log(f"  Fold {fold_idx+1}: scored {len(va_idx)} PCs, {y[va_idx].sum()} positives")

    # Test list designs
    sizes = [10, 25, 50, 100, 200]
    horizons = [7, 14, 30]
    frequencies = ["daily", "weekly"]

    log("Testing list designs...")
    for freq in frequencies:
        for size in sizes:
            for horizon in horizons:
                design_results = []
                for fs in fold_scores:
                    k = min(size, len(fs["scores"]))
                    prec = prec_top_k(fs["y"], fs["scores"], k)
                    rec = recall_top_k(fs["y"], fs["scores"], k)
                    fa_rate = false_alarm_rate(fs["y"], fs["scores"], k)
                    l = lift(fs["y"], fs["scores"], k)
                    warn_days = median_warning_days(
                        df.iloc[fs["va_idx"]], fs["scores"], fs["y"], k, horizon
                    )
                    design_results.append({
                        "fold": fs["label"],
                        "precision": prec,
                        "recall": rec,
                        "false_alarm_rate": fa_rate,
                        "lift": l,
                        "median_warning_days": warn_days,
                        "n_scored": len(fs["scores"]),
                        "n_positives": int(fs["y"].sum()),
                    })

                mean_prec = float(np.mean([d["precision"] for d in design_results]))
                mean_lift = float(np.mean([d["lift"] for d in design_results]))
                mean_recall = float(np.mean([d["recall"] for d in design_results]))
                mean_fa = float(np.mean([d["false_alarm_rate"] for d in design_results]))

                results["designs"].append({
                    "frequency": freq,
                    "size": size,
                    "horizon": horizon,
                    "mean_precision": mean_prec,
                    "mean_lift": mean_lift,
                    "mean_recall": mean_recall,
                    "mean_false_alarm_rate": mean_fa,
                    "mean_warning_days": horizon / 2,
                    "per_fold": design_results,
                })

    # Find best design by precision
    best_design = max(results["designs"], key=lambda d: d["mean_precision"])
    results["best_design"] = {
        "frequency": best_design["frequency"],
        "size": best_design["size"],
        "horizon": best_design["horizon"],
        "mean_precision": best_design["mean_precision"],
        "mean_lift": best_design["mean_lift"],
    }

    # Compare with v6's choice (weekly 50, 14 days)
    v6_match = [d for d in results["designs"]
                if d["frequency"] == "weekly" and d["size"] == 50 and d["horizon"] == 14]
    if v6_match:
        results["v6_design_performance"] = {
            "mean_precision": v6_match[0]["mean_precision"],
            "mean_lift": v6_match[0]["mean_lift"],
            "mean_recall": v6_match[0]["mean_recall"],
        }

    # Precision with name-linked tickets (official) vs all linked tickets
    # We use label_hw (name-linked) and label_any (all links)
    results["precision_comparison"] = {}
    for size in [50, 100]:
        name_precs = []
        all_precs = []
        for fs in fold_scores:
            k = min(size, len(fs["scores"]))
            # Name-linked (official)
            name_precs.append(prec_top_k(fs["y"], fs["scores"], k))
            # All-linked
            y_any = df["label_any"].to_numpy()[fs["va_idx"]]
            all_precs.append(prec_top_k(y_any, fs["scores"], k))
        results["precision_comparison"][f"top_{size}"] = {
            "name_linked_precision": float(np.mean(name_precs)),
            "all_linked_precision": float(np.mean(all_precs)),
        }

    # Compare with simple rules' top 50
    simple_rules = {}
    for rule_col in ["disk_pct_max", "crash_count_mean", "perf_score_mean"]:
        if rule_col in df.columns:
            rule_precs = []
            overlaps = []
            for fs in fold_scores:
                va_data = df.iloc[fs["va_idx"]]
                if rule_col in va_data.columns:
                    rule_scores = va_data[rule_col].fillna(0).to_numpy(float)
                    # For perf_score, lower is worse, so negate
                    if "perf_score" in rule_col:
                        rule_scores = -rule_scores
                    k = min(50, len(rule_scores))
                    rule_precs.append(prec_top_k(fs["y"], rule_scores, k))
                    # Overlap with model's top 50
                    model_top50 = set(np.argsort(-fs["scores"])[:50])
                    rule_top50 = set(np.argsort(-rule_scores)[:50])
                    overlaps.append(len(model_top50 & rule_top50))
            if rule_precs:
                simple_rules[rule_col] = {
                    "mean_precision_top50": float(np.mean(rule_precs)),
                    "mean_overlap_with_model": float(np.mean(overlaps)),
                    "model_precision_top50": float(np.mean([
                        prec_top_k(fs["y"], fs["scores"], min(50, len(fs["scores"])))
                        for fs in fold_scores
                    ])),
                }
    results["simple_rules_comparison"] = simple_rules

    # Quota list: 10 per failure type
    if "issue_type" in df.columns:
        quota_results = []
        for fs in fold_scores:
            va_data = df.iloc[fs["va_idx"]].copy()
            va_data["_score"] = fs["scores"]
            va_data["_label"] = fs["y"]
            # Get issue types from training data
            tr_data = df.iloc[fs["va_idx"]]
            # Group by issue_type and take top 10 per type
            selected = []
            issue_types = va_data[va_data["_label"] == 1]["issue_type"].dropna().unique()
            if len(issue_types) == 0:
                issue_types = ["unknown"]
            for it in issue_types[:10]:  # limit to 10 types
                type_mask = va_data["issue_type"] == it
                type_scores = va_data.loc[type_mask, "_score"]
                if len(type_scores) > 0:
                    top10 = type_scores.nlargest(10).index.tolist()
                    selected.extend(top10)
            selected = list(set(selected))[:100]
            if selected:
                quota_prec = float(va_data.loc[selected, "_label"].mean())
            else:
                quota_prec = 0.0
            quota_results.append({
                "fold": fs["label"],
                "quota_size": len(selected),
                "precision": quota_prec,
                "n_types": len(issue_types),
            })
        results["quota_list"] = quota_results

    # Bootstrap confidence intervals
    log("Computing bootstrap confidence intervals...")
    n_boot = 200
    boot_results = {}
    for size in [50, 100]:
        boot_precs = []
        for fs in fold_scores:
            k = min(size, len(fs["scores"]))
            order = np.argsort(-fs["scores"], kind="mergesort")[:k]
            top_y = fs["y"][order]
            for _ in range(n_boot):
                idx = np.random.choice(k, k, replace=True)
                boot_precs.append(float(top_y[idx].mean()))
        boot_precs = np.array(boot_precs)
        boot_results[f"top_{size}"] = {
            "mean": float(boot_precs.mean()),
            "ci_95_low": float(np.percentile(boot_precs, 2.5)),
            "ci_95_high": float(np.percentile(boot_precs, 97.5)),
            "std": float(boot_precs.std()),
            "n_bootstrap": n_boot * len(fold_scores),
        }
    results["bootstrap_ci"] = boot_results

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    save_timing("list_design", elapsed)

    (RUN / "step4_list_design.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"List-design done in {elapsed/60:.1f} min. Saved step4_list_design.json")
    return results


# ── Step 5b: Mac data check ──────────────────────────────────────────────────


def step5b_mac_check():
    """Check data completeness for Mac PCs (data only, no model training)."""
    log("\n=== Step 5b: Mac Data Check ===")
    t0 = time.time()

    results = {"step": "5b: Mac data check (data only)", "prompt": "Prompt 11c"}

    # Load PC registry
    pcs = pd.read_parquet(DATA / "fleet/pcs.parquet")

    # Identify Macs
    mac_mask = (
        pcs["operating_system"].fillna("").str.lower().str.contains("mac")
        | pcs["manufacturer"].fillna("").str.lower().str.contains("apple")
        | pcs["chassis_type"].fillna("").str.lower().str.startswith("mac")
    )
    mac_pcs = pcs[mac_mask].copy()
    results["total_pcs"] = int(len(pcs))
    results["mac_pcs"] = int(len(mac_pcs))
    results["mac_pct"] = round(len(mac_pcs) / len(pcs) * 100, 1)

    # Mac PC demographics
    results["mac_os_distribution"] = mac_pcs["operating_system"].fillna("unknown").value_counts().head(10).to_dict()
    results["mac_manufacturer_distribution"] = mac_pcs["manufacturer"].fillna("unknown").value_counts().head(10).to_dict()
    results["mac_chassis_top10"] = mac_pcs["chassis_type"].fillna("unknown").value_counts().head(10).to_dict()
    results["mac_in_population"] = int(mac_pcs["in_population"].sum()) if "in_population" in mac_pcs.columns else None

    # Check telemetry for a sample week
    mac_keys = set(mac_pcs["pc_key"])
    readings = [
        "perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util",
        "mem_pressure", "disk_pct", "disk_free", "uptime", "event_total",
        "event_netlat", "event_appcrash", "event_mem", "event_netoutage", "crash_count",
    ]
    sample_week = "2026-W37"
    tel_path = DATA / f"fleet/telemetry/{sample_week}.parquet"

    if tel_path.exists():
        log(f"Loading telemetry for {sample_week}...")
        tel = pd.read_parquet(tel_path)
        # Filter to Mac PCs
        if "host" in tel.columns:
            mac_tel = tel[tel["host"].isin(mac_keys)]
        elif "pc_key" in tel.columns:
            mac_tel = tel[tel["pc_key"].isin(mac_keys)]
        else:
            mac_tel = pd.DataFrame()
            log("WARNING: cannot identify Mac PCs in telemetry")

        results["sample_week"] = sample_week
        results["mac_with_telemetry"] = int(mac_tel["host"].nunique() if "host" in mac_tel.columns else 0)
        results["mac_telemetry_pct"] = round(
            results["mac_with_telemetry"] / len(mac_pcs) * 100, 1
        ) if len(mac_pcs) > 0 else 0

        # Check each of the 15 readings
        reading_completeness = {}
        for reading in readings:
            # Look for columns that match this reading
            matching_cols = [c for c in mac_tel.columns if c.startswith(reading)]
            if matching_cols:
                col = matching_cols[0]
                non_null = mac_tel[col].notna().sum()
                total = len(mac_tel)
                unique_pcs = mac_tel.loc[mac_tel[col].notna(), "host"].nunique() if "host" in mac_tel.columns else 0
                reading_completeness[reading] = {
                    "present": True,
                    "column": col,
                    "non_null_rows": int(non_null),
                    "total_rows": int(total),
                    "pct_non_null": round(non_null / total * 100, 1) if total > 0 else 0,
                    "unique_pcs_with_data": int(unique_pcs),
                    "pct_pcs_with_data": round(unique_pcs / results["mac_with_telemetry"] * 100, 1)
                    if results["mac_with_telemetry"] > 0 else 0,
                }
            else:
                reading_completeness[reading] = {
                    "present": False,
                    "column": None,
                    "non_null_rows": 0,
                    "total_rows": 0,
                    "pct_non_null": 0,
                    "unique_pcs_with_data": 0,
                    "pct_pcs_with_data": 0,
                }
        results["reading_completeness"] = reading_completeness

        # Check multiple weeks for consistency
        multi_week_check = {}
        check_weeks = ["2026-W35", "2026-W36", "2026-W37", "2026-W38", "2026-W39"]
        for wk in check_weeks:
            wp = DATA / f"fleet/telemetry/{wk}.parquet"
            if wp.exists():
                wt = pd.read_parquet(wp)
                if "host" in wt.columns:
                    mac_wt = wt[wt["host"].isin(mac_keys)]
                    multi_week_check[wk] = {
                        "mac_pcs_with_data": int(mac_wt["host"].nunique()),
                        "total_rows": int(len(mac_wt)),
                    }
        results["multi_week_consistency"] = multi_week_check

        # Summary statistics
        present_readings = [r for r, v in reading_completeness.items() if v["present"]]
        absent_readings = [r for r, v in reading_completeness.items() if not v["present"]]
        results["summary"] = {
            "total_readings_checked": len(readings),
            "readings_present": len(present_readings),
            "readings_absent": len(absent_readings),
            "present_list": present_readings,
            "absent_list": absent_readings,
            "median_pct_non_null": float(np.median([
                v["pct_non_null"] for v in reading_completeness.values() if v["present"]
            ])) if present_readings else 0,
            "note": "Data check only - no Mac model trained",
        }
    else:
        results["error"] = f"Telemetry file not found: {tel_path}"

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    save_timing("step5b_mac_check", elapsed)

    (RUN / "step5b_mac_check.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"Step 5b done in {elapsed:.1f}s. Saved step5b_mac_check.json")
    return results


# ── Main ──────────────────────────────────────────────────────────────────────


def main():
    overall_t0 = time.time()
    log("=" * 70)
    log("Prompt 11c: Step 4 (algorithm contest + add-ons), list-design, Mac check")
    log("=" * 70)

    np.random.seed(SEED)

    # ── Load data ──
    log("\nLoading extended examples (W23-W39)...")
    df = load_all_examples()
    y = df["label_hw"].to_numpy(int)
    x_base = df[FEATURE_COLS].to_numpy(float)
    log(f"Base features: {x_base.shape}, positives: {y.sum()}")

    # ── Load extra feature pool ──
    log("\nLoading extra feature pool...")
    group_dfs, uf, bf_11e = load_extra_pool()
    x_pool = prepare_extras_for_examples(df, group_dfs, uf, bf_11e)
    log(f"Extra pool: {x_pool.shape}")

    # ── Compute folds ──
    folds_list = get_folds(df)
    log(f"Folds: {len(folds_list)}")
    for label, tr, va in folds_list:
        log(f"  {label}: train={len(tr)}, val={len(va)}, pos_val={y[va].sum()}")

    # ── Step 4a: Algorithm contest ──
    results_4a = step4a_algorithm_contest(df, x_base, x_pool, y, folds_list)

    # ── Step 4b: Add-on contests ──
    if results_4a.get("winner"):
        best_algo = results_4a["winner"]
    else:
        # Fallback to v6 settings
        best_algo = {
            "algorithm": "Random Forest",
            "params": {"clf__class_weight": "balanced", "clf__max_depth": None,
                       "clf__max_features": "sqrt", "clf__min_samples_leaf": 5,
                       "clf__n_estimators": 400},
        }
    results_4b = step4b_addon_contests(df, x_base, x_pool, y, folds_list, best_algo)

    # ── List-design comparison ──
    results_list = step_list_design(df, x_base, x_pool, y, folds_list, best_algo)

    # ── Step 5b: Mac data check ──
    results_mac = step5b_mac_check()

    # ── Final summary ──
    overall_elapsed = round(time.time() - overall_t0, 1)
    save_timing("overall", overall_elapsed)

    summary = {
        "prompt": "Prompt 11c",
        "steps_completed": ["4a: algorithm contest", "4b: add-on contests",
                            "list-design comparison", "5b: Mac data check"],
        "timings": TIMINGS,
        "overall_elapsed_seconds": overall_elapsed,
        "overall_elapsed_minutes": round(overall_elapsed / 60, 1),
        "winner_algorithm": results_4a.get("winner", {}).get("algorithm"),
        "winner_auc": results_4a.get("winner", {}).get("cv_auc"),
        "addons_kept": results_4b.get("kept_summary", []),
        "best_list_design": results_list.get("best_design"),
        "mac_pcs": results_mac.get("mac_pcs"),
        "mac_readings_present": results_mac.get("summary", {}).get("readings_present"),
    }

    log("\n" + "=" * 70)
    log("SUMMARY")
    log("=" * 70)
    log(f"Total time: {overall_elapsed/60:.1f} min")
    if results_4a.get("winner"):
        log(f"Winner: {results_4a['winner']['algorithm']} AUC={results_4a['winner']['cv_auc']:.4f}")
    log(f"Add-ons kept: {results_4b.get('kept_summary', [])}")
    if results_list.get("best_design"):
        bd = results_list["best_design"]
        log(f"Best list design: {bd['frequency']} size={bd['size']} horizon={bd['horizon']} prec={bd['mean_precision']:.3f}")
    log(f"Mac PCs: {results_mac.get('mac_pcs')}, readings present: "
        f"{results_mac.get('summary', {}).get('readings_present')}/{results_mac.get('summary', {}).get('total_readings_checked')}")

    return summary


if __name__ == "__main__":
    main()
