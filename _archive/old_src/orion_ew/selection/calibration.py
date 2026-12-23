"""Study 8 - Risk-score calibration + risk-tier cut-offs.

Q1  Which calibration turns the predictor's score into an honest probability? 8 methods.
Q2  Which way of setting the Critical / High / Elevated cut-offs keeps each tier's precision on a new week? 5 methods.
Protocol: outer folds = each development week predicted by a model trained on the other development week.
Inside the training part, 5-fold out-of-fold scores fit the calibrator and learn the cut-offs (nothing is fitted
on the rows it is judged on). Selection on the development folds only; the untouched week is scored once.
"""

import time

import numpy as np

from orion_ew.models import calibration as CAL
from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.models import model as M
from orion_ew.selection import splits as SP
from orion_ew.selection.common import Report
from orion_ew.selection.common import hw_frame
from orion_ew.selection.common import model_matrix
from orion_ew.selection.common import save_json
from orion_ew.selection.common import use_profile
from orion_ew.selection.common import week_split
from orion_ew.common.config import module_settings as _cfg

CAL_KEYS = _cfg("selection", "calibration")["CAL_KEYS"]
TIE = _cfg("selection", "calibration")["TIE"]   # calibrators within 1% of the best Brier count as tied -> simplest wins


def tier_eval(tiers, y, p):
    """Per tier: precision actually achieved, devices flagged, shortfall vs target (a silent tier = full shortfall)."""
    out = {}
    for name, t in tiers.items():
        thr = t["threshold"]
        flag = p >= thr if thr is not None else np.zeros(len(p), bool)
        prec = float(y[flag].mean()) if flag.any() else None
        out[name] = {**t, "test_precision": prec, "flagged": int(flag.sum()),
                     "shortfall": t["target_precision"] if prec is None else max(0.0, t["target_precision"] - prec)}
    return out


def objective(evals):
    """Mean precision shortfall over tiers and folds (lower = tiers keep their promise), mean devices flagged."""
    sf = [t["shortfall"] for e in evals for t in e.values()]
    fl = [t["flagged"] for e in evals for t in e.values()]
    return float(np.mean(sf)), float(np.mean(fl))


def run_split(x, y, tr, te, pred, profile=False):
    fit = lambda a, b: E.build_predictor(pred, profile=profile).fit(a, b)   # noqa: E731
    base = fit(x[tr], y[tr])
    raw = base.predict_proba(x[te])[:, 1]
    oof, fms = CAL.inner_oof(x[tr], y[tr], fit)
    cal, tiers = {}, {}
    for key in CAL.SIMPLICITY:
        cm = CAL.CalibratedModel(key, base, oof, y[tr], fms)
        p = cm.score(x[te])
        learn = cm.calibrated_oof(oof, fms)
        cal[key] = CAL.cal_metrics(y[te], p)
        cal[key]["reliability"] = M.calibration(y[te], p)
        tiers[key] = {m: tier_eval(CAL.cutoffs(m, y[tr], learn, p), y[te], p) for m in CAL.CUTOFF_METHODS}
        if key == "none":
            cal[key]["spread"] = CAL.threshold_spread(y[tr], learn)
    return cal, tiers, raw


def run(ctx):
    ctx.log("[tune 8] calibration (8 methods) x tier cut-off rules (5 methods)")
    t0 = time.time()
    lb, mc = ctx.window()
    pred = ctx.decisions.get("predictor", C.PREDICTOR)
    df = hw_frame(ctx.training_set(lb, mc))
    dev, test, dev_weeks, test_week = week_split(df)
    prof = use_profile(ctx)
    x, y, wk = model_matrix(df, prof), df["label_hw"].to_numpy(), df["week"].to_numpy()

    folds, raw_oof = [], np.full(len(y), np.nan)
    for w, tr, te in SP.dev_folds(wk, dev, dev_weeks):    # v4: as before; v5: 4 forward folds
        cal, tiers, raw = run_split(x, y, tr, te, pred, prof)
        raw_oof[te] = raw
        folds.append({"week": w, "cal": cal, "tiers": tiers})
        ctx.log(f"    fold {w}: Brier none {cal['none']['brier']:.4f} | " +
                " | ".join(f"{k} {cal[k]['brier']:.4f}" for k in ("platt", "isotonic", "beta")))
    rep_label, rep_tr, rep_te = SP.report_split(wk, dev, test, test_week)
    final_cal, final_tiers, raw_test = run_split(x, y, rep_tr, rep_te, pred, prof)

    # Q1 - calibration: lowest mean development Brier; ties within 1% -> simplest method.
    cal_rows = []
    for key in CAL.SIMPLICITY:
        row = {"key": key, "method": CAL.NAMES[key], "why": CAL.WHY[key]}
        for k in CAL_KEYS:
            row["dev_" + k] = float(np.mean([f["cal"][key][k] for f in folds]))
            row["test_" + k] = final_cal[key][k]
        row["dev_fold_brier"] = [f["cal"][key]["brier"] for f in folds]
        cal_rows.append(row)
    best_brier = min(r["dev_brier"] for r in cal_rows)
    chosen_cal = next(r for r in cal_rows if r["dev_brier"] <= best_brier * (1 + TIE))

    # Q2 - cut-offs for the chosen calibration: lowest mean shortfall, then most devices flagged.
    pair_rows = []
    for key in CAL.SIMPLICITY:
        for m, (mname, _) in CAL.CUTOFF_METHODS.items():
            dsf, dfl = objective([f["tiers"][key][m] for f in folds])
            tsf, tfl = objective([final_tiers[key][m]])
            pair_rows.append({"cal": key, "cal_name": CAL.NAMES[key], "cut": m, "cut_name": mname,
                              "dev_shortfall": dsf, "dev_flagged": dfl, "test_shortfall": tsf, "test_flagged": tfl,
                              "test_tiers": final_tiers[key][m]})
    cands = [r for r in pair_rows if r["cal"] == chosen_cal["key"]]
    min_sf = min(r["dev_shortfall"] for r in cands)
    chosen_cut = max((r for r in cands if r["dev_shortfall"] <= min_sf + 0.01), key=lambda r: r["dev_flagged"])

    # Reference: the previous product rule (raw score, cut-offs from week-blocked OOF, cumulative precision).
    ok = dev & ~np.isnan(raw_oof)
    prev = tier_eval(CAL.cutoffs("cumulative", y[ok], raw_oof[ok]), y[rep_te], raw_test)
    prev_sf, prev_fl = objective([prev])

    decision = {"method": chosen_cal["key"], "tiers": chosen_cut["cut"]}
    ctx.decisions["calibration"] = decision
    ctx.log(f"    chosen calibration: {chosen_cal['method']} (dev Brier {chosen_cal['dev_brier']:.4f} vs raw "
            f"{cal_rows[0]['dev_brier']:.4f}) | cut-offs: {chosen_cut['cut_name']} "
            f"(untouched shortfall {chosen_cut['test_shortfall']:.3f} vs previous {prev_sf:.3f})")
    write_reports(df, dev_weeks, test_week, cal_rows, chosen_cal, pair_rows, chosen_cut, prev, prev_sf, prev_fl,
                  folds, final_cal, time.time() - t0)
    save_json("8_calibration", {"calibration": cal_rows, "pairs": pair_rows, "decision": decision,
                                "previous_tiers": prev, "reliability_test": {k: v["reliability"] for k, v in final_cal.items()},
                                "threshold_spread": [f["cal"]["none"]["spread"] for f in folds],
                                "dev_weeks": dev_weeks, "test_week": test_week})
    return decision


def write_reports(df, dev_weeks, test_week, cal_rows, chosen_cal, pair_rows, chosen_cut, prev, prev_sf, prev_fl,
                  folds, final_cal, secs):
    y = df["label_hw"].to_numpy()
    rep = Report("STUDY 8 - RISK-SCORE CALIBRATION + RISK-TIER CUT-OFFS",
                 "Does a risk of 0.7 really mean ~70%? And where should Critical / High / Elevated start so each tier "
                 "keeps its promised precision on a new week?",
                 f"{len(df):,} devices ({int(y.sum())} device-health positives). " + (
                     f"Outer folds: {SP.describe()}; inside the training part, 5-fold out-of-fold scores fit the "
                     f"calibrator and learn the cut-offs. Chosen on the forward folds only; report columns = {test_week}."
                     if SP.v5() else
                     f"Outer folds: each of {', '.join(dev_weeks)} predicted by a model trained on the other; inside the "
                     "training part, 5-fold out-of-fold scores fit the calibrator and learn the cut-offs. Chosen on "
                     f"development folds only; untouched {test_week} reported once."))
    rep.h("METRICS")
    rep.para("Brier = mean squared error of the probability (selection metric; proper scoring rule, stable on small "
             "samples). Log-loss = penalises confident mistakes. ECE = average gap between predicted and observed "
             "rate over 10 score bins (equal-width; 'mass' = equal-count bins). Slope/intercept: logistic fit of the "
             "outcome on the predicted log-odds - perfect = 1 / 0; slope < 1 means over-confident. AUC shows the "
             "ranking is unchanged by monotone calibration.")
    rep.h("Q1 - CALIBRATION METHODS (development mean | untouched week)")
    rep.table(cal_rows, [("Method", "method", 44, None), ("dev Brier", "dev_brier", 10, "{:.4f}"),
                         ("dev LL", "dev_log_loss", 8, "{:.4f}"), ("dev ECE", "dev_ece", 8, "{:.4f}"),
                         ("test Brier", "test_brier", 11, "{:.4f}"), ("test ECE", "test_ece", 9, "{:.4f}"),
                         ("ECE mass", "test_ece_mass", 9, "{:.4f}"), ("slope", "test_slope", 7, "{:.2f}"),
                         ("mean p", "test_mean_pred", 8, "{:.3f}"), ("obs", "test_observed", 7, "{:.3f}"),
                         ("AUC", "test_auc", 7, "{:.4f}")])
    rep.h("WHY EACH CALIBRATION METHOD WAS A CANDIDATE")
    for r in cal_rows:
        rep.add(f"  {r['method']:<44} {r['why']}")
    rep.para(f"DECISION: {chosen_cal['method']} - dev Brier {chosen_cal['dev_brier']:.4f} (per week "
             f"{' / '.join(f'{b:.4f}' for b in chosen_cal['dev_fold_brier'])}) vs raw {cal_rows[0]['dev_brier']:.4f}; "
             f"untouched Brier {chosen_cal['test_brier']:.4f} vs raw {cal_rows[0]['test_brier']:.4f}, ECE "
             f"{chosen_cal['test_ece']:.4f} vs {cal_rows[0]['test_ece']:.4f}. Rule: lowest development Brier; methods "
             f"within {TIE:.0%} of it count as tied and the simplest wins (fewer parameters = less to go wrong).")
    rep.h("RELIABILITY ON THE UNTOUCHED WEEK (predicted vs observed rate per score bin)")
    raw_rel = {b["bin"]: b for b in final_cal["none"]["reliability"]}
    cal_rel = {b["bin"]: b for b in final_cal[chosen_cal["key"]]["reliability"]}
    rows = []
    for b in sorted(set(raw_rel) | set(cal_rel)):
        r, c = raw_rel.get(b, {}), cal_rel.get(b, {})
        rows.append({"bin": b, "rp": r.get("mean_score"), "ro": r.get("observed_rate"), "rn": r.get("n"),
                     "cp": c.get("mean_score"), "co": c.get("observed_rate"), "cn": c.get("n")})
    rep.table(rows, [("Score bin", "bin", 11, None), ("raw pred", "rp", 10, "{:.3f}"), ("raw obs", "ro", 9, "{:.3f}"),
                     ("raw n", "rn", 7, "{}"), ("cal pred", "cp", 10, "{:.3f}"), ("cal obs", "co", 9, "{:.3f}"),
                     ("cal n", "cn", 7, "{}")])
    rep.h("WHY CUT-OFFS SET ON TWO WEEKS ARE FRAGILE (bootstrap of the previous rule, raw score)")
    sp = []
    for f in folds:
        for tier, v in f["cal"]["none"]["spread"].items():
            sp.append({"fold": f"learned without {f['week']}", "tier": tier, "sd": v["sd"], "found": v["found"]})
    rep.table(sp, [("Fold", "fold", 26, None), ("Tier", "tier", 10, None), ("cut-off SD", "sd", 12, "{:.3f}"),
                   ("tier exists in", "found", 16, "{:.0%}")])
    rep.para("'cut-off SD' = how much the cut-off moves when the same training rows are resampled; 'tier exists in' = "
             "share of resamples where the target precision is reachable at all.")
    rep.h(f"Q2 - CUT-OFF METHODS ON THE CHOSEN CALIBRATION ({chosen_cal['method']})")
    for m, (name, why) in CAL.CUTOFF_METHODS.items():
        rep.add(f"  {name:<58} {why}"[:400])
    rep.add("")
    cut_rows = [r for r in pair_rows if r["cal"] == chosen_cal["key"]]
    rep.table(cut_rows + [{"cut_name": "Previous product rule (raw score, week-blocked OOF, cumulative)",
                           "test_shortfall": prev_sf, "test_flagged": prev_fl}],
              [("Cut-off method", "cut_name", 64, None), ("dev shortfall", "dev_shortfall", 14, "{:.3f}"),
               ("dev flagged", "dev_flagged", 12, "{:.0f}"), ("test shortfall", "test_shortfall", 15, "{:.3f}"),
               ("test flagged", "test_flagged", 13, "{:.0f}")])
    rep.para("shortfall = how far a tier's precision falls below its target (0 = promise kept), averaged over the "
             "three tiers; a tier that flags nobody counts as a full miss. flagged = devices per tier on average.")
    rep.h("PER-TIER RESULT ON THE UNTOUCHED WEEK")
    trows = []
    for label, tiers in ((chosen_cut["cut_name"] + " (chosen)", chosen_cut["test_tiers"]), ("Previous product rule", prev)):
        for tier, t in tiers.items():
            trows.append({"m": label, "tier": tier, **t})
    rep.table(trows, [("Method", "m", 50, None), ("Tier", "tier", 10, None), ("target", "target_precision", 8, "{:.0%}"),
                      ("cut-off", "threshold", 9, "{:.3f}"), ("learned prec", "validated_precision", 13, "{:.0%}"),
                      ("test prec", "test_precision", 10, "{:.0%}"), ("flagged", "flagged", 8, "{}")])
    rep.h("EVERY CALIBRATION x CUT-OFF PAIR (development objective | untouched)")
    rep.table(sorted(pair_rows, key=lambda r: (r["dev_shortfall"], -r["dev_flagged"])),
              [("Calibration", "cal_name", 44, None), ("Cut-off", "cut_name", 52, None),
               ("dev sf", "dev_shortfall", 8, "{:.3f}"), ("dev n", "dev_flagged", 7, "{:.0f}"),
               ("test sf", "test_shortfall", 8, "{:.3f}"), ("test n", "test_flagged", 7, "{:.0f}")])
    rep.h("DECISION + HONEST READING")
    rep.para(f"Calibration: {chosen_cal['method']}. Cut-offs: {chosen_cut['cut_name']} - lowest development "
             f"shortfall {chosen_cut['dev_shortfall']:.3f} (ties within 0.01 broken by more devices flagged). On the "
             f"untouched week its shortfall is {chosen_cut['test_shortfall']:.3f} with {chosen_cut['test_flagged']:.0f} "
             f"devices per tier, vs {prev_sf:.3f} with {prev_fl:.0f} for the previous rule. The trade-off is explicit: "
             "a stricter rule flags fewer devices but keeps each tier's promise on more weeks.")
    rep.para("What the probability means: it is calibrated to the TRAINING MIX (all incident devices + a random fleet "
             "sample), which is richer in incidents than the whole fleet. Ranking is unaffected; to read it "
             "as a fleet-wide chance, apply a prior-shift correction once the fleet size and weekly ticket rate are "
             "known: odds_fleet = odds_model x (fleet rate / training rate) / ((1 - fleet rate) / (1 - training rate)).")
    rep.para("Only two development weeks exist, so every development number rests on two folds. Treat differences "
             "in the third decimal as noise; the gains that matter are large, consistent across both weeks, and "
             "repeated on the untouched week.")
    rep.para(f"Runtime {secs / 60:.1f} min.")
    rep.write("8_calibration")
