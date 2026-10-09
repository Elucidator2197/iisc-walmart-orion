"""Study 6 - Final check on the untouched week + the overall decision record.

The previous product configuration and the tuned configuration are each trained on the
development weeks and scored ONCE on the untouched latest week. Tier cut-offs come from
out-of-fold scores on the development weeks, then are applied unchanged to the untouched week.
"""

import json
from datetime import datetime

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from .. import calibration as CAL
from .. import config as C
from .. import estimators as E
from .. import model as M
from .common import Report, hw_frame, load_json, p_at, params_str, week_split

PREVIOUS = {"window": {"lookback": 30, "min_coverage": 7},
            "predictor": {"algorithm": "Random Forest",
                          "params": {"clf__n_estimators": 400, "clf__max_depth": 20, "clf__max_features": "sqrt",
                                     "clf__min_samples_leaf": 5, "clf__class_weight": "balanced"}}}


def score_config(ctx, window, pred, calib=None):
    """calib=None: previous product rule (raw score, cut-offs from week-blocked OOF, cumulative precision)."""
    df = hw_frame(ctx.training_set(window["lookback"], window["min_coverage"]))
    dev, test, dev_weeks, test_week = week_split(df)
    x, y, wk = df[C.FEATURE_COLS].to_numpy(), df["label_hw"].to_numpy(), df["week"].to_numpy()
    fit = lambda a, b: E.build_predictor(pred).fit(a, b)   # noqa: E731
    base = fit(x[dev], y[dev])
    if calib is None:
        s = base.predict_proba(x[test])[:, 1]
        oof = np.full(len(y), np.nan)
        for w in dev_weeks:
            hold, rest = dev & (wk == w), dev & (wk != w)
            oof[hold] = fit(x[rest], y[rest]).predict_proba(x[hold])[:, 1]
        ok = ~np.isnan(oof)
        tiers = CAL.cutoffs("cumulative", y[ok], oof[ok])
    else:
        oof, folds = CAL.inner_oof(x[dev], y[dev], fit)
        cm = CAL.CalibratedModel(calib["method"], base, oof, y[dev], folds)
        s = cm.score(x[test])
        tiers = CAL.cutoffs(calib["tiers"], y[dev], cm.calibrated_oof(oof, folds), s)
    cal = CAL.cal_metrics(y[test], s)
    return {"test_week": test_week, "devices": int(test.sum()), "positives": int(y[test].sum()),
            "auc": float(roc_auc_score(y[test], s)), "ap": float(average_precision_score(y[test], s)),
            "p10": p_at(y[test], s, 10), "p25": p_at(y[test], s, 25), "p50": p_at(y[test], s, 50),
            "p100": p_at(y[test], s, 100), "brier": cal["brier"], "ece": cal["ece"],
            "tiers": M.tier_report(tiers, y[test], s)}


def run(ctx):
    ctx.log("[tune final] final comparison on the untouched week")
    tuned = {"window": ctx.decisions["window"], "predictor": ctx.decisions["predictor"]}
    prev = score_config(ctx, PREVIOUS["window"], PREVIOUS["predictor"])
    new = score_config(ctx, tuned["window"], tuned["predictor"], ctx.decisions.get("calibration"))
    ctx.log(f"    previous config AUC {prev['auc']:.4f} -> tuned config AUC {new['auc']:.4f}")

    params = {"generated_at": datetime.now().isoformat(timespec="seconds"), **ctx.decisions,
              "provenance": "run_tuning.py - see outputs/tuning/*_summary.txt for the evidence behind each choice"}
    params.pop("fusion", None)
    with open(C.TUNED, "w") as f:
        json.dump(params, f, indent=2, default=str)

    rep = Report("STUDY 6 - FINAL CHECK ON THE UNTOUCHED WEEK + DECISION RECORD",
                 "Does the tuned configuration beat the previous product configuration on data nobody looked at?",
                 f"Both configurations trained on the development weeks, scored once on {new['test_week']}. "
                 "Previous: raw score, cut-offs from week-blocked OOF. Tuned: calibration + cut-off rule from study 8, "
                 "learned from 5-fold OOF on the development weeks, applied unchanged.")
    rep.h("PREVIOUS vs TUNED (device-health target, untouched week)")
    cols = [("Configuration", "name", 18, None), ("AUC", "auc", 8, "{:.4f}"), ("AP", "ap", 8, "{:.4f}"),
            ("P@10", "p10", 7, "{:.0%}"), ("P@25", "p25", 7, "{:.0%}"), ("P@50", "p50", 7, "{:.0%}"),
            ("P@100", "p100", 8, "{:.0%}"), ("Brier", "brier", 8, "{:.4f}"), ("ECE", "ece", 8, "{:.4f}")]
    rep.table([{"name": "Previous", **prev}, {"name": "Tuned", **new}], cols)
    rep.h("RISK TIERS ON THE UNTOUCHED WEEK (cut-offs set on development weeks)")
    trows = []
    for cfg_name, r in (("Previous", prev), ("Tuned", new)):
        for tier, t in r["tiers"].items():
            trows.append({"cfg": cfg_name, "tier": tier, "target": t["target_precision"], "thr": t["threshold"],
                          "dev": t["validated_precision"], "test": t["test_precision"], "n": t["test_flagged"]})
    rep.table(trows, [("Config", "cfg", 10, None), ("Tier", "tier", 10, None), ("Target", "target", 8, "{:.0%}"),
                      ("Cut-off", "thr", 9, "{:.3f}"), ("Dev prec", "dev", 10, "{:.0%}"),
                      ("Test prec", "test", 11, "{:.0%}"), ("Flagged", "n", 9, "{}")])
    rep.para("'Test prec' is the honest number: the precision those cut-offs actually achieved on unseen data.")
    rep.h("DECISION RECORD - WHAT WE CHOSE AND WHY")
    w = load_json("1_windows") or {}
    p = load_json("2_predictor") or {}
    t = load_json("3_text") or {}
    k = load_json("4_kg") or {}
    fz = load_json("5_fusion") or {}
    d = ctx.decisions
    rep.para(f"1. Window: {d['window']['lookback']}-day lookback, >= {d['window']['min_coverage']} days of data - "
             f"best of {len(w.get('rows', []))} window settings by CV AUC (1_windows_summary.txt).")
    pf = p.get("families", {}).get(d["predictor"]["algorithm"], {})
    rep.para(f"2. Predictor: {d['predictor']['algorithm']} ({params_str(d['predictor']['params'])}) - best of "
             f"{sum(f['combinations'] for f in p.get('families', {}).values())} combinations across "
             f"{len(p.get('families', {}))} algorithms, CV AUC {pf.get('cv_auc', float('nan')):.4f} "
             "(2_predictor_summary.txt, every combination in 2_predictor_detailed.txt).")
    tf = t.get("families", {}).get(d["text_model"]["algorithm"], {})
    rep.para(f"3. Text model: {d['text_model']['algorithm']} ({params_str(d['text_model']['params'])}) - best of "
             f"{sum(f['combinations'] for f in t.get('families', {}).values())} combinations; honest AUC on unseen "
             f"ticket templates {tf.get('unseen_template_auc', float('nan')):.4f} vs random-split "
             f"{t.get('random_split_auc', float('nan')):.4f} (3_text_summary.txt).")
    rep.para(f"4. Knowledge Graph: {d['kg']['method']} method, symptom threshold p{d['kg']['symptom_pct']}, support "
             f"{d['kg']['min_support']}, scoring {d['kg']['scoring']} - best of {len(k.get('rows', []))} settings by "
             "accuracy of likely issue + usual fix on the untouched week (4_kg_summary.txt).")
    rep.para(f"5. Fusion: {fz.get('decision', {}).get('method')} ({fz.get('decision', {}).get('description')}) - "
             "chosen from 16 methods by 25-fold device-grouped CV with the one-standard-error rule "
             "(5_fusion_summary.txt).")
    rc = load_json("7_root_cause") or {}
    if rc:
        for mode, tag in (("Cd", "7a"), ("B", "7b")):
            ch = rc["extra"][mode]["rules"]["chosen"]
            base = next(r for r in rc["boards"][mode] if r["label"] == "Baseline (class prior)")
            rep.para(f"{tag}. Root cause, mode {mode} "
                     f"({'predicted incident, device causes, telemetry only' if mode == 'Cd' else 'new ticket, text + telemetry'}): "
                     f"{ch['label']} - best dev macro-F1 {ch['dev_macro_f1']:.3f} of {len(rc['boards'][mode])} "
                     f"configurations among those whose top-1 and top-3 are at least the baseline's; untouched acc@1 "
                     f"{ch['test_acc1']:.1%}, acc@3 {ch['test_acc3']:.1%} (baseline {base['test_acc1']:.1%} / "
                     f"{base['test_acc3']:.1%}) (7_root_cause_summary.txt).")
        fs = rc["extra"].get("feature_sets")
        if fs:
            rep.para(f"7c. Extra Orion tables for root cause: "
                     f"{'adopted (' + ', '.join(fs['adopt']) + ')' if fs['adopt'] else 'not adopted'} - best with "
                     f"extras {fs['winner']}; wins every development week: {fs['wins_every_week']} "
                     f"({fs['n_cases']:,} identical cases).")
    cb = load_json("8_calibration") or {}
    on = load_json("9_onset") or {}
    if on:
        b, o = on["rows"][0], on["rows"][1]
        rep.para(f"9. Onset features: {'adopted' if on['decision']['onset'] else 'not adopted'} - development AUC "
                 f"{o['dev_auc']:.4f} vs {b['dev_auc']:.4f} ({on['gain']:+.4f}, needs +0.02 and a win on both weeks: "
                 f"{on['wins_both_weeks']}) (9_onset_summary.txt).")
    if cb:
        dc = cb["decision"]
        row = next(r for r in cb["calibration"] if r["key"] == dc["method"])
        raw = next(r for r in cb["calibration"] if r["key"] == "none")
        rep.para(f"8. Calibration: {row['method']} - lowest development Brier of {len(cb['calibration'])} methods "
                 f"({row['dev_brier']:.4f} vs raw {raw['dev_brier']:.4f}); tier cut-offs: "
                 f"{CAL.CUTOFF_METHODS[dc['tiers']][0]} - smallest development precision shortfall of "
                 f"{len(CAL.CUTOFF_METHODS)} rules (8_calibration_summary.txt).")
    rep.write("6_final")
    rep.write("0_TUNING", "SUMMARY")
    return {"previous": prev, "tuned": new}
