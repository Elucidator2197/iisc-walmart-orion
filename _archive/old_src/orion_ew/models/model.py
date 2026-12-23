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
import re
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

from orion_ew.models import calibration as CAL
from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.common.config import module_settings as _cfg

PRIMARY = _cfg("model", "model")["PRIMARY"]
KS = _cfg("model", "model")["KS"]


def target_frame(train, target):
    if target == "hw":   # positives = device-health tickets vs clean controls (+ other-ticket devices, D11)
        if C.OTHER_TICKETS_AS_NEGATIVES:
            return train.reset_index(drop=True), "label_hw"
        return train[(train["label_hw"] == 1) | (train["label_any"] == 0)].reset_index(drop=True), "label_hw"
    return train, "label_any"


def time_split(df):
    # Engineer feedback always trains; the held-out week is chosen from historical tickets only.
    hist = (df["source"] != "feedback").values
    weeks = sorted(df.loc[hist, "week"].unique())
    test = (df["week"] == weeks[-1]).values & hist
    return ~test, test, weeks


def fit(x, y, profile=None):
    return E.build_predictor(profile=profile).fit(x, y)


def model_x(df):
    """Predictor input: telemetry features (+ device-profile codes when study 10 adopted them)."""
    return df[C.MODEL_COLS].to_numpy()


def calibrated_fit(x, y):
    """(calibrated model, raw model, calibrated out-of-fold scores of the training rows for learning cut-offs)."""
    base = fit(x, y)
    oof, folds = CAL.inner_oof(x, y, fit)
    cm = CAL.CalibratedModel(C.CALIBRATION["method"], base, oof, y, folds)
    return cm, base, cm.calibrated_oof(oof, folds)


def precision_at_k(y, s):
    order = EV._desc_order(s)     # V6: one tie-break everywhere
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
    hist_tr = tr & (df["source"] != "feedback").values
    assert not (tr & te).any() and weeks[-1] not in set(df.loc[hist_tr, "week"]), "test week reached training/calibration"
    x = model_x(df)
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
           "calibration_fit": f"5-fold out-of-fold scores of the training weeks ({', '.join(weeks[:-1])}) only; "
                              f"{weeks[-1]} never reaches the calibrator. The deployed model is recalibrated the "
                              "same way on all labelled weeks.",
           "tier_method": CAL.CUTOFF_METHODS[C.CALIBRATION["tiers"]][0], "roc": curve_points(y[te], s),
           "budget_tiers": budget_precision(y[te], s, other=df["label_any"].to_numpy()[te] == 1)}

    ablation = {}
    for fam, stats in (("Levels only", C.LEVEL_STATS), ("Trends only", C.TREND_STATS)):
        cols = [i for i, c in enumerate(C.FEATURE_COLS) if c.rsplit("_", 1)[1] in stats]
        mm = fit(x[tr][:, cols], y[tr], profile=False)
        ablation[fam] = float(roc_auc_score(y[te], mm.predict_proba(x[te][:, cols])[:, 1]))
    ablation["All features"] = res["auc"]
    res["ablation"] = ablation
    log(f"  [{name}] future-week AUC {res['auc']:.3f} | AP {res['avg_precision']:.3f} | "
        f"P@25 {res['precision_at_k'].get(25, {}).get('precision', 0):.0%} | "
        f"trends-only {ablation['Trends only']:.3f}")
    return res, (x[te], y[te], raw, s, base)


def runner_up():
    """Best other algorithm family from the predictor study, or None if the study has not run."""
    path = C.TUNING_OUT / "2_predictor_results.json"
    if not path.exists():
        return None
    fams = json.loads(path.read_text())["families"]
    ranked = sorted(((n, f) for n, f in fams.items() if n != C.PREDICTOR["algorithm"]),
                    key=lambda kv: -np.nan_to_num(kv[1]["cv_auc"], nan=-1))
    name, f = ranked[0]
    return name, {"algorithm": name, "params": f["best_params"]}


def export_predictions(df, label, raw, prob, log):
    """THESIS_GAPS T13: test-week and cross-week out-of-fold predictions + baselines -> artifacts/eval/."""
    from orion_ew.common import anonymise as A
    from orion_ew.evaluation import baselines as BL
    C.EVAL.mkdir(exist_ok=True)
    dev = pd.read_parquet(C.DEVICES).drop_duplicates("host").set_index("host")
    x, y = model_x(df), df[label].to_numpy()
    tr, te, weeks = time_split(df)
    hist = (df["source"] != "feedback").to_numpy()
    alt = runner_up()

    def frame(tr_m, te_m, raw_s, prob_s, fold):
        d = df[te_m]
        hw_test = d["host"].map(dev["model"]).to_numpy()
        out = pd.DataFrame({"device_key": [A.key(h) for h in d["host"]], "y": y[te_m], "score": raw_s, "prob": prob_s,
                            "ref_date": d["ref_date"].dt.strftime("%Y-%m-%d").to_numpy(), "week": d["week"].to_numpy(),
                            "fold": fold, "issue_type": np.where(y[te_m] == 1, d["issue_type"].to_numpy(), None),
                            "other_ticket": (y[te_m] == 0) & (d["label_any"].to_numpy() == 1),
                            "hardware_model": hw_test, "os": d["host"].map(dev["operating_system"]).to_numpy()})
        for k, v in BL.scores(df[tr_m], d, y[tr_m], df.loc[tr_m, "host"].map(dev["model"]).to_numpy(), hw_test).items():
            out[k] = v
        if alt:
            slug = re.sub(r"[^a-z0-9]+", "_", alt[0].lower()).strip("_")
            out[f"alt_{slug}"] = E.build_predictor(alt[1]).fit(x[tr_m], y[tr_m]).predict_proba(x[te_m])[:, 1]
        for c in ("hardware_model", "os", "issue_type"):
            out[c] = out[c].astype("string")
        return out

    test_name = weeks[-1].split("-")[-1].lower()
    frame(tr, te, raw, prob, f"{'+'.join(weeks[:-1])} -> {weeks[-1]}").to_parquet(
        C.EVAL / f"{test_name}_predictions.parquet", index=False)
    parts = []
    for w in weeks[:-1]:
        trm = hist & ~te & (df["week"] != w).to_numpy()
        tem = hist & (df["week"] == w).to_numpy()
        cm, base, _ = calibrated_fit(x[trm], y[trm])
        others = "+".join(sorted(set(df.loc[trm, "week"])))
        parts.append(frame(trm, tem, base.predict_proba(x[tem])[:, 1], cm.score(x[tem]), f"{others} -> {w}"))
    pd.concat(parts, ignore_index=True).to_parquet(C.EVAL / "oof_predictions.parquet", index=False)
    log(f"  exported predictions + baselines -> {C.EVAL.relative_to(C.ROOT)}/{test_name}_predictions.parquet, "
        "oof_predictions.parquet")


def lead_time(store, df, label, log):
    out = []
    tr, te, _ = time_split(df)
    y = df[label].to_numpy()
    for gap in C.LEAD_TIME_GAPS:
        end_days = [F.to_day(r) - gap for r in df["ref_date"]]
        x, cov = F.feature_matrix(store, df["host"].tolist(), end_days, C.LEAD_TIME_WIDTH)
        if C.PROFILE:
            x = np.hstack([x, df[C.PROFILE_COLS].to_numpy()])
        ok = cov >= C.MIN_COVERAGE // 2
        m = fit(x[tr & ok], y[tr & ok])
        s = m.predict_proba(x[te & ok])[:, 1]
        pk = precision_at_k(y[te & ok], s)
        out.append({"days_ahead": gap, "auc": float(roc_auc_score(y[te & ok], s)),
                    "p_at_25": pk.get(25, {}).get("precision")})
        log(f"    warn {gap:>2} days ahead: AUC {out[-1]['auc']:.3f}")
    return out


def importances(model, x_test, y_test, feature_repeats=5):
    """Permutation importance (ROC-AUC drop) of the training-weeks model on the unseen week (THESIS_GAPS T23)."""
    from orion_ew.explain import importance as IMP
    feat = IMP.permutation(model, x_test, y_test, IMP.groups(C.MODEL_COLS), n_repeats=feature_repeats)
    met = IMP.permutation(model, x_test, y_test, IMP.groups(C.MODEL_COLS, "metric"))
    feat, met = feat.sort_values("mean", ascending=False), met.sort_values("mean", ascending=False)
    return ({r.name: float(r.mean) for r in feat.head(25).itertuples()},
            {r.name: float(r.mean) for r in met.itertuples()},
            {r.name: [float(r.ci_low), float(r.ci_high)] for r in met.itertuples()})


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
        res, (x_te, y_te, raw_te, prob_te, eval_model) = evaluate(df, label, log, target)
        if target == PRIMARY:
            log("  lead-time sweep (device-health target)")
            res["lead_time"] = lead_time(store, df, label, log)
            export_predictions(df, label, raw_te, prob_te, log)
        x_all, y_all = model_x(df), df[label].to_numpy()
        final, _, learn = calibrated_fit(x_all, y_all)
        # Production cut-offs are learned on every labelled week, not only the training weeks.
        hist = (df["source"] != "feedback").to_numpy()
        prod_tiers[target] = CAL.cutoffs(C.CALIBRATION["tiers"], y_all[hist], learn[hist])
        res["production_tiers"] = prod_tiers[target]
        (res["top_features"], res["importance_by_metric"],
         res["importance_ci"]) = importances(eval_model, x_te, y_te)
        res["importance_method"] = (f"Permutation: ROC-AUC drop on {res['test_week']} when a metric's features are "
                                    "shuffled (model trained on the earlier weeks)")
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


def capacity_tiers(risk, known):
    """P2 + P4: tiers are alert budgets, not probability cut-offs. Among devices with no open or recent ticket, the
    top N by risk are High / Elevated (C.ALERT_CAPACITY, cumulative). Devices with an open or recent ticket that score
    at least the last Elevated device are 'Known problem' and do not use the budget. Returns (tiers, edge risk)."""
    risk, known = np.asarray(risk, float), np.asarray(known, bool)
    tier = np.full(len(risk), "Normal", dtype=object)
    new = np.flatnonzero(~known & ~np.isnan(risk))
    new = new[EV._desc_order(risk[new])]     # V6: one tie-break everywhere
    for name, n in reversed(C.ALERT_CAPACITY):
        tier[new[:n]] = name
    budget = new[:C.ALERT_CAPACITY[-1][1]]
    edge = float(risk[budget[-1]]) if len(budget) else np.inf
    tier[known & (risk >= edge)] = C.KNOWN_PROBLEM
    return tier, edge


def budget_precision(y, s, n_days=7, n_boot=1000, other=None):
    """Precision and recall of each alert budget on the unseen week: sample and fleet scale (95% bootstrap CI)."""
    from orion_ew.evaluation.reports import fleet_rows
    _, nf, _ = fleet_rows(y, other)
    out = {name: {"alerts_per_day": n} for name, n in C.ALERT_CAPACITY}
    for scale, frac in (("sample", None), ("fleet", nf)):
        cap = EV.precision_at_capacity(y, s, n_days, [n for _, n in C.ALERT_CAPACITY], neg_fraction=frac,
                                       n_boot=n_boot)
        for (name, _), r in zip(C.ALERT_CAPACITY, cap.itertuples()):
            out[name][scale] = {"precision": float(r.precision), "ci": [float(r.ci_low), float(r.ci_high)],
                                "recall": float(r.recall), "true_alerts_per_day": float(r.true_alerts_per_day)}
    return out
