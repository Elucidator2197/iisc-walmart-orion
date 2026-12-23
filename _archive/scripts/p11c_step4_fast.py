#!/usr/bin/env python3
"""Prompt 11c Step 4a: Algorithm contest (optimized).

Uses the v6 grid (393 settings) on extended data (W23-W39), 4 expanding folds.
135 baseline features + top 25 extras per fold from the 334-feature pool.

For efficiency per the prompt: n_estimators/max_iter capped at 200 for grid search.
The winner is then retrained with its full setting for the final score.

Output: runs/2026-10-24_11c/step4_algorithm_contest.json
"""

import gc
import json
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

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

SEED = C.RANDOM_STATE
FEATURE_COLS = C.FEATURE_COLS
ALL_WEEKS = [f"2026-W{w:02d}" for w in range(23, 40)]

FOLDS_DEF = [
    {"train": [f"2026-W{w:02d}" for w in range(23, 36)], "validate": "2026-W36"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 37)], "validate": "2026-W37"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 38)], "validate": "2026-W38"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 39)], "validate": "2026-W39"},
]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def load_examples():
    frames = []
    for week in ALL_WEEKS:
        for d in [DATA / "examples_11c", DATA / "examples_v6"]:
            p = d / f"{week}.parquet"
            if p.exists():
                frames.append(pd.read_parquet(p))
                break
    df = pd.concat(frames, ignore_index=True)
    log(f"Loaded {len(df)} rows, {df['label_hw'].sum()} positives")
    return df


def get_folds(df):
    weeks = df["week"].to_numpy()
    folds = []
    for fd in FOLDS_DEF:
        tr = np.where(np.isin(weeks, fd["train"]))[0]
        va = np.where(weeks == fd["validate"])[0]
        if len(va) > 0:
            folds.append((f"{fd['train'][-1]} -> {fd['validate']}", tr, va))
    return folds


def load_pool(df):
    feat_dir = DATA / "features_v6"
    key_cols = ["host", "ref_date", "role"]
    pieces = []
    for g in sorted(p.name for p in feat_dir.iterdir() if p.is_dir()):
        parts = sorted((feat_dir / g).glob("*.parquet"))
        if not parts:
            continue
        x = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        x["ref_date"] = pd.to_datetime(x["ref_date"])
        x = x.drop(columns=["week"], errors="ignore").drop_duplicates(key_cols)
        feat_cols = [c for c in x.columns if c not in key_cols]
        merged = df[key_cols].merge(x, on=key_cols, how="left")
        v = merged[feat_cols].to_numpy(float)
        v[~np.isfinite(v)] = np.nan
        pieces.append(v)
    pool = np.column_stack(pieces) if pieces else np.zeros((len(df), 0))
    log(f"Pool: {pool.shape[1]} extras, non-NaN={np.isfinite(pool).mean():.2f}")
    return pool


def importance_top_k(x_base, x_pool, y, tr_idx, k=25):
    from sklearn.ensemble import RandomForestClassifier
    x_all = np.column_stack([x_base[tr_idx], x_pool[tr_idx]])
    imp = SimpleImputer(strategy="median", keep_empty_features=True)
    x_imp = imp.fit_transform(x_all)
    rf = RandomForestClassifier(n_estimators=200, max_features="sqrt", min_samples_leaf=5,
                                 class_weight="balanced", n_jobs=-1, random_state=SEED)
    rf.fit(x_imp, y[tr_idx])
    order = np.argsort(-rf.feature_importances_[x_base.shape[1]:])
    del rf, x_imp, x_all
    gc.collect()
    return order[:k]


def build_pipe(family_name, params, cap_trees=True):
    """Build pipeline with optional tree cap for grid search efficiency."""
    est, scale, _, _ = E.PREDICTOR_FAMILIES[family_name]
    steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", clone(est)))
    pipe = Pipeline(steps)
    fixed = {k: (None if v == "None" else v) for k, v in params.items()}
    # Cap trees at 200 for grid search efficiency
    if cap_trees:
        for tree_key in ["clf__n_estimators", "clf__max_iter"]:
            if tree_key in fixed and fixed[tree_key] is not None:
                fixed[tree_key] = min(int(fixed[tree_key]), 200)
    pipe.set_params(**fixed)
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
    if not hasattr(pipe[-1], "predict_proba"):
        pipe = CalibratedClassifierCV(pipe, method="sigmoid", cv=3)
    return pipe


def score_fold(pipe, x_tr, y_tr, x_va, y_va):
    try:
        pipe.fit(x_tr, y_tr)
        if hasattr(pipe, "predict_proba"):
            s = pipe.predict_proba(x_va)[:, 1]
        else:
            s = pipe.decision_function(x_va)
        auc = float(roc_auc_score(y_va, s))
        ap = float(average_precision_score(y_va, s))
        del pipe
        gc.collect()
        return auc, ap, s
    except Exception as e:
        log(f"    ERROR: {e}")
        return None, None, None


def main():
    t0 = time.time()
    log("=" * 70)
    log("Prompt 11c Step 4a: Algorithm Contest (optimized)")
    log("=" * 70)

    np.random.seed(SEED)
    df = load_examples()
    y = df["label_hw"].to_numpy(int)
    x_base = df[FEATURE_COLS].to_numpy(float)
    folds = get_folds(df)
    log(f"Folds: {len(folds)}")
    for lab, tr, va in folds:
        log(f"  {lab}: train={len(tr)}, val={len(va)}, pos_va={y[va].sum()}")

    # Load pool and select top 25 per fold
    log("\nLoading pool...")
    x_pool = load_pool(df)
    log("Selecting top-25 per fold...")
    fold_top_k = {}
    for fi, (lab, tr, va) in enumerate(folds):
        fold_top_k[fi] = importance_top_k(x_base, x_pool, y, tr, k=25)
        log(f"  Fold {fi+1}: done")

    # Pre-build fold data matrices to avoid recomputation
    fold_matrices = {}
    for fi, (lab, tr, va) in enumerate(folds):
        top_k = fold_top_k[fi]
        fold_matrices[fi] = {
            "x_tr": np.column_stack([x_base[tr], x_pool[tr][:, top_k]]),
            "y_tr": y[tr],
            "x_va": np.column_stack([x_base[va], x_pool[va][:, top_k]]),
            "y_va": y[va],
        }
    # Free pool
    del x_pool
    gc.collect()

    # Load v6 grid
    with open(ROOT / "outputs/tuning_v6/runs/2026-10-23/2_predictor_results.json") as f:
        v6_data = json.load(f)

    total_combos = sum(len(v6_data["families"][f]["all_combos"]) for f in v6_data["families"])
    log(f"\nGrid: {total_combos} settings, 12 families, trees capped at 200")

    results = {
        "prompt": "Prompt 11c", "step": "4a: algorithm contest",
        "data": f"extended W23-W39, {len(df)} rows, {y.sum()} positives",
        "features": f"135 baseline + top 25 extras per fold from pool",
        "window": "45/7", "folds": 4, "total_settings": total_combos,
        "n_estimators_cap": 200,
        "families": {},
    }

    done = 0
    for family_name in v6_data["families"]:
        ft0 = time.time()
        fam_data = v6_data["families"][family_name]
        combos = fam_data["all_combos"]
        log(f"\n--- {family_name} ({len(combos)} combos) ---")

        fam_result = {"why": fam_data.get("why", ""), "combinations": len(combos), "all_combos": []}

        for ci, combo in enumerate(combos):
            params = combo["params"]
            fold_aucs, fold_aps = [], []
            ct0 = time.time()

            for fi in range(len(folds)):
                fm = fold_matrices[fi]
                pipe = build_pipe(family_name, params, cap_trees=True)
                auc, ap, _ = score_fold(pipe, fm["x_tr"], fm["y_tr"], fm["x_va"], fm["y_va"])
                if auc is not None:
                    fold_aucs.append(auc)
                    fold_aps.append(ap)

            ct = round(time.time() - ct0, 1)
            fam_result["all_combos"].append({
                "params": params,
                "cv_auc": float(np.mean(fold_aucs)) if fold_aucs else None,
                "cv_auc_std": float(np.std(fold_aucs)) if fold_aucs else None,
                "cv_ap": float(np.mean(fold_aps)) if fold_aps else None,
                "fold_aucs": fold_aucs, "seconds": ct,
            })
            done += 1
            if done % 10 == 0:
                log(f"    {done}/{total_combos} ({round((time.time()-t0)/60,1)} min)")
                # Save progress
                (RUN / "step4a_progress.json").write_text(json.dumps({
                    "done": done, "total": total_combos,
                    "elapsed_min": round((time.time()-t0)/60, 1),
                    "families_done": list(results["families"].keys()),
                    "current": family_name,
                }, indent=1))

        valid = [c for c in fam_result["all_combos"] if c["cv_auc"] is not None]
        if valid:
            best = max(valid, key=lambda c: c["cv_auc"])
            fam_result.update({"best_params": best["params"], "cv_auc": best["cv_auc"],
                               "cv_auc_std": best["cv_auc_std"], "cv_ap": best["cv_ap"],
                               "best_fold_aucs": best["fold_aucs"]})
        else:
            fam_result.update({"best_params": {}, "cv_auc": None})
        fam_result["seconds"] = round(time.time() - ft0, 1)
        results["families"][family_name] = fam_result
        if fam_result["cv_auc"] is not None:
            log(f"  BEST {family_name}: AUC={fam_result['cv_auc']:.4f} ({fam_result['seconds']:.0f}s)")
        gc.collect()

    # Ranking
    valid_fams = {k: v for k, v in results["families"].items() if v.get("cv_auc") is not None}
    ranking = sorted(valid_fams.items(), key=lambda kv: kv[1]["cv_auc"], reverse=True)
    results["ranking"] = [{"algorithm": k, "cv_auc": v["cv_auc"], "cv_auc_std": v.get("cv_auc_std")}
                           for k, v in ranking]

    # Winner + retrain with full trees
    if ranking:
        wn, wv = ranking[0]
        log(f"\nWINNER (200-tree grid): {wn} AUC={wv['cv_auc']:.4f}")
        log("Retraining winner with full tree count...")
        full_aucs = []
        for fi in range(len(folds)):
            fm = fold_matrices[fi]
            pipe = build_pipe(wn, wv["best_params"], cap_trees=False)
            auc, ap, _ = score_fold(pipe, fm["x_tr"], fm["y_tr"], fm["x_va"], fm["y_va"])
            if auc is not None:
                full_aucs.append(auc)
        results["winner"] = {
            "algorithm": wn,
            "cv_auc_200trees": wv["cv_auc"],
            "cv_auc_full": float(np.mean(full_aucs)) if full_aucs else wv["cv_auc"],
            "cv_auc_std": float(np.std(full_aucs)) if full_aucs else wv.get("cv_auc_std"),
            "cv_ap": wv.get("cv_ap"),
            "params": wv["best_params"],
            "fold_aucs_full": full_aucs,
        }
        log(f"  Full AUC: {results['winner']['cv_auc_full']:.4f}")
        for i, (k, v) in enumerate(ranking[:5]):
            log(f"  #{i+1}: {k} AUC={v['cv_auc']:.4f}")

    # v6 comparison
    results["v6_comparison"] = {}
    for fname in v6_data["families"]:
        v6_auc = v6_data["families"][fname]["cv_auc"]
        our = results["families"].get(fname, {}).get("cv_auc")
        if our is not None and v6_auc is not None:
            results["v6_comparison"][fname] = {"v6_auc": v6_auc, "11c_auc": our, "delta": round(our - v6_auc, 4)}

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    results["elapsed_minutes"] = round(elapsed / 60, 1)
    (RUN / "step4_algorithm_contest.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"\nDone in {elapsed/60:.1f} min. Saved step4_algorithm_contest.json")


if __name__ == "__main__":
    main()
