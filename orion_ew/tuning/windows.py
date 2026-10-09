"""Study 1 - Telemetry window: how much history to use and how much data a device must have."""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from .. import config as C
from .. import estimators as E
from .common import Report, blocked_folds, hw_frame, save_json, week_split

LOOKBACKS = [14, 21, 30]
MIN_COVERAGES = [3, 7, 14]


def run(ctx):
    ctx.log("[tune 1/6] telemetry window sweep")
    rows = []
    for lb in LOOKBACKS:
        for mc in MIN_COVERAGES:
            if mc > lb - C.GAP:
                continue
            df = hw_frame(ctx.training_set(lb, mc))
            dev, _, dev_weeks, _ = week_split(df)
            d = df[dev].reset_index(drop=True)
            x, y, wk = d[C.FEATURE_COLS].to_numpy(), d["label_hw"].to_numpy(), d["week"].to_numpy()
            aucs, aps = [], []
            for tr, va in blocked_folds(wk, dev_weeks):
                s = E.build_predictor().fit(x[tr], y[tr]).predict_proba(x[va])[:, 1]
                aucs.append(roc_auc_score(y[va], s))
                aps.append(average_precision_score(y[va], s))
            rows.append({"lookback": lb, "min_coverage": mc, "devices": int(len(d)), "positives": int(y.sum()),
                         "cv_auc": float(np.mean(aucs)), "cv_auc_std": float(np.std(aucs)),
                         "cv_ap": float(np.mean(aps)), "fold_aucs": [float(a) for a in aucs]})
            ctx.log(f"    lookback {lb:>2}d, min coverage {mc:>2}d -> CV AUC {rows[-1]['cv_auc']:.4f}")

    rows.sort(key=lambda r: -r["cv_auc"])
    best = rows[0]
    ctx.decisions["window"] = {"lookback": best["lookback"], "min_coverage": best["min_coverage"]}
    baseline = next(r for r in rows if r["lookback"] == 30 and r["min_coverage"] == 7)

    rep = Report("STUDY 1 - TELEMETRY WINDOW", "How many days of history should each device window use, and how "
                 "many days of data must a device have to be scored?",
                 "Device-health target. Blocked-by-week CV on the development weeks (latest week untouched). "
                 f"Model fixed to the pre-tuning default ({C.PREDICTOR['algorithm']}) so only the window varies.")
    rep.h("WHAT WAS COMPARED")
    rep.para(f"Lookback {LOOKBACKS} days x minimum coverage {MIN_COVERAGES} days = {len(rows)} valid combinations. "
             "Longer lookback sees slower degradation; higher minimum coverage keeps only well-monitored devices "
             "(cleaner signal, fewer devices).")
    rep.h("LEADERBOARD (every combination)")
    rep.table(rows, [("Lookback", "lookback", 10, "{}d"), ("Min cov", "min_coverage", 9, "{}d"),
                     ("Devices", "devices", 9, "{:,}"), ("Positives", "positives", 11, "{:,}"),
                     ("CV AUC", "cv_auc", 9, "{:.4f}"), ("± std", "cv_auc_std", 8, "{:.4f}"),
                     ("CV AP", "cv_ap", 8, "{:.4f}")])
    rep.h("DECISION")
    rep.para(f"Chosen: lookback {best['lookback']} days, minimum coverage {best['min_coverage']} days "
             f"(CV AUC {best['cv_auc']:.4f}). Previous product setting 30d / 7d scored {baseline['cv_auc']:.4f} "
             f"({best['cv_auc'] - baseline['cv_auc']:+.4f}).")
    rep.write("1_windows")
    save_json("1_windows", {"rows": rows, "decision": ctx.decisions["window"]})
    return ctx.decisions["window"]
