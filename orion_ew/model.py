"""Stage 4a - Train, validate (future-week split) and persist the incident predictor.

Two targets:
  hw  : will this device file a DEVICE-HEALTH ticket (disk, crash, slowness, boot, hardware)?
  any : will this device file any ticket?
The primary alerting model is 'hw' - it is what telemetry can actually see and what an
engineer can act on. The algorithm and hyperparameters come from the predictor tuning study
(artifacts/tuned_params.json). The score is calibrated and the risk-tier cut-offs are set with the
methods chosen by study 8, learned from 5-fold out-of-fold scores on the training rows only; the
latest week is used purely to report how they perform unseen.
"""

import json
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

from . import calibration as CAL
from . import config as C
from . import estimators as E
from . import features as F

PRIMARY = "hw"
KS = (10, 25, 50, 100, 200)


def target_frame(train, target):
    if target == "hw":   # positives = device-health tickets vs clean controls
        return train[(train["label_hw"] == 1) | (train["label_any"] == 0)].reset_index(drop=True), "label_hw"
    return train, "label_any"


def time_split(df):
    # Engineer feedback always trains; the held-out week is chosen from historical tickets only.
    hist = (df["source"] != "feedback").values
    weeks = sorted(df.loc[hist, "week"].unique())
    test = (df["week"] == weeks[-1]).values & hist
    return ~test, test, weeks


def fit(x, y):
    return E.build_predictor().fit(x, y)


def calibrated_fit(x, y):
    """(calibrated model, raw model, calibrated out-of-fold scores of the training rows for learning cut-offs)."""
    base = fit(x, y)
    oof, folds = CAL.inner_oof(x, y, fit)
    cm = CAL.CalibratedModel(C.CALIBRATION["method"], base, oof, y, folds)
    return cm, base, cm.calibrated_oof(oof, folds)


def precision_at_k(y, s):
    order = np.argsort(-s)
    ys = y[order]
    base = y.mean()
    return {k: {"precision": float(ys[:k].mean()), "lift": float(ys[:k].mean() / base) if base else 0.0}
            for k in KS if k <= len(ys)}


def tier_report(tiers, y, s):
    """Apply cut-offs to unseen-week scores: precision and volume actually achieved per tier."""
    out = {}
    for name, t in tiers.items():
        thr = t["threshold"]
        flagged = s >= thr if thr is not None else np.zeros(len(s), bool)
        out[name] = {**t, "test_precision": float(y[flagged].mean()) if flagged.any() else None,
                     "test_flagged": int(flagged.sum())}
    return out


def calibration(y, s, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(s, edges) - 1, 0, bins - 1)
    return [{"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "mean_score": float(s[idx == b].mean()),
             "observed_rate": float(y[idx == b].mean()), "n": int((idx == b).sum())}
            for b in range(bins) if (idx == b).any()]


def curve_points(y, s, n=120):
    fpr, tpr, _ = roc_curve(y, s)
    pick = np.unique(np.linspace(0, len(fpr) - 1, min(n, len(fpr))).astype(int))
    return [{"fpr": float(fpr[i]), "tpr": float(tpr[i])} for i in pick]


def evaluate(df, label, log, name):
    tr, te, weeks = time_split(df)
    x = df[C.FEATURE_COLS].to_numpy()
    y = df[label].to_numpy()
    cm, base, learn = calibrated_fit(x[tr], y[tr])
    s = cm.score(x[te])
    raw = base.predict_proba(x[te])[:, 1]
    hist = (df["source"] != "feedback").values[tr]
    tiers = CAL.cutoffs(C.CALIBRATION["tiers"], y[tr][hist], learn[hist], s)
    res = {"train_weeks": weeks[:-1], "test_week": weeks[-1],
           "n_train": int(tr.sum()), "n_test": int(te.sum()),
           "pos_train": int(y[tr].sum()), "pos_test": int(y[te].sum()),
           "base_rate": float(y[te].mean()),
           "auc": float(roc_auc_score(y[te], s)), "avg_precision": float(average_precision_score(y[te], s)),
           "precision_at_k": precision_at_k(y[te], s), "tiers": tier_report(tiers, y[te], s),
           "calibration": calibration(y[te], s), "calibration_raw": calibration(y[te], raw),
           "calibration_metrics": {"raw": CAL.cal_metrics(y[te], raw), "calibrated": CAL.cal_metrics(y[te], s)},
           "calibration_method": CAL.NAMES[C.CALIBRATION["method"]],
           "tier_method": CAL.CUTOFF_METHODS[C.CALIBRATION["tiers"]][0], "roc": curve_points(y[te], s)}

    ablation = {}
    for fam, stats in (("Levels only", C.LEVEL_STATS), ("Trends only", C.TREND_STATS)):
        cols = [i for i, c in enumerate(C.FEATURE_COLS) if c.rsplit("_", 1)[1] in stats]
        mm = fit(x[tr][:, cols], y[tr])
        ablation[fam] = float(roc_auc_score(y[te], mm.predict_proba(x[te][:, cols])[:, 1]))
    ablation["All features"] = res["auc"]
    res["ablation"] = ablation
    log(f"  [{name}] future-week AUC {res['auc']:.3f} | AP {res['avg_precision']:.3f} | "
        f"P@25 {res['precision_at_k'].get(25, {}).get('precision', 0):.0%} | "
        f"trends-only {ablation['Trends only']:.3f}")
    return res, (x[te], y[te])


def lead_time(store, df, label, log):
    out = []
    tr, te, _ = time_split(df)
    y = df[label].to_numpy()
    for gap in C.LEAD_TIME_GAPS:
        end_days = [F.to_day(r) - gap for r in df["ref_date"]]
        x, cov = F.feature_matrix(store, df["host"].tolist(), end_days, C.LEAD_TIME_WIDTH)
        ok = cov >= C.MIN_COVERAGE // 2
        m = fit(x[tr & ok], y[tr & ok])
        s = m.predict_proba(x[te & ok])[:, 1]
        pk = precision_at_k(y[te & ok], s)
        out.append({"days_ahead": gap, "auc": float(roc_auc_score(y[te & ok], s)),
                    "p_at_25": pk.get(25, {}).get("precision")})
        log(f"    warn {gap:>2} days ahead: AUC {out[-1]['auc']:.3f}")
    return out


def importances(model, x_test, y_test):
    """Tree importances, |coefficients|, or permutation importance - whichever the model supports."""
    est = model.calibrated_classifiers_[0].estimator if hasattr(model, "calibrated_classifiers_") else model
    clf = est.named_steps["clf"] if hasattr(est, "named_steps") else est
    if hasattr(clf, "feature_importances_"):
        raw = np.asarray(clf.feature_importances_, float)
    elif hasattr(clf, "coef_"):
        raw = np.abs(np.ravel(clf.coef_))
    else:
        raw = permutation_importance(model, x_test, y_test, n_repeats=3, scoring="roc_auc",
                                     random_state=C.RANDOM_STATE, n_jobs=-1).importances_mean.clip(min=0)
    raw = raw / raw.sum() if raw.sum() else raw
    imp = pd.Series(raw, index=C.FEATURE_COLS)
    by_metric = imp.groupby(lambda c: c.rsplit("_", 1)[0]).sum().sort_values(ascending=False)
    return ({k: float(v) for k, v in imp.sort_values(ascending=False).head(25).items()},
            {k: float(v) for k, v in by_metric.items()})


def run(store, log=print):
    log(f"[model] training {C.PREDICTOR['algorithm']} + validating on the unseen future week")
    train = pd.read_parquet(C.TRAINING_SET)
    card = {"generated_at": datetime.now().isoformat(timespec="seconds"), "primary_target": PRIMARY,
            "algorithm": C.PREDICTOR["algorithm"], "params": C.PREDICTOR["params"], "tuned": C.TUNED.exists(),
            "window": {"lookback_days": C.LOOKBACK, "gap_days": C.GAP, "min_coverage_days": C.MIN_COVERAGE},
            "targets": {}}
    models, prod_tiers = {}, {}
    for target in ("hw", "any"):
        df, label = target_frame(train, target)
        res, (x_te, y_te) = evaluate(df, label, log, target)
        if target == PRIMARY:
            log("  lead-time sweep (device-health target)")
            res["lead_time"] = lead_time(store, df, label, log)
        x_all, y_all = df[C.FEATURE_COLS].to_numpy(), df[label].to_numpy()
        final, final_raw, learn = calibrated_fit(x_all, y_all)
        # Production cut-offs are learned on every labelled week, not only the training weeks.
        hist = (df["source"] != "feedback").to_numpy()
        prod_tiers[target] = CAL.cutoffs(C.CALIBRATION["tiers"], y_all[hist], learn[hist])
        res["production_tiers"] = prod_tiers[target]
        res["top_features"], res["importance_by_metric"] = importances(final_raw, x_te, y_te)
        res["n_rows"] = int(len(df))
        res["n_positive"] = int(df[label].sum())
        card["targets"][target] = res
        models[target] = final

    joblib.dump({"models": models, "feature_cols": C.FEATURE_COLS, "tiers": prod_tiers[PRIMARY],
                 "tier_method": C.CALIBRATION["tiers"], "calibration": C.CALIBRATION["method"]}, C.MODEL, compress=3)
    text = joblib.load(C.TEXT_MODEL)["metrics"]
    card["text_model"] = text
    card["data"] = {"devices_in_training": int(len(train)),
                    "devices_with_ticket": int(train["label_any"].sum()),
                    "device_health_tickets": int(train["label_hw"].sum()),
                    "feedback_rows": int((train["source"] == "feedback").sum())}
    card["limitations"] = [
        "Only devices monitored by Orion can be scored; tickets are linked to devices by hostname or serial number.",
        "Control reference dates are sampled from the ticket-date distribution.",
        "About 3 weeks of telemetry: the unseen test week is small, so metrics are directional.",
        "Device-health labels come from a transparent keyword taxonomy over ticket text.",
        "Risk is calibrated to the training mix (incident devices + a fleet sample), which is richer in incidents "
        "than the whole fleet; tiers and ranking are unaffected.",
    ]
    with open(C.MODEL_CARD, "w") as f:
        json.dump(card, f, indent=2, default=str)
    log(f"  saved models + model card -> {C.MODEL.name}, {C.MODEL_CARD.name}")
    return card


def load():
    return joblib.load(C.MODEL)


def load_card():
    with open(C.MODEL_CARD) as f:
        return json.load(f)


def tier_for(score, tiers):
    for name in ("Critical", "High", "Elevated"):
        t = tiers.get(name, {}).get("threshold")
        if t is not None and score >= t:
            return name
    return "Normal"
