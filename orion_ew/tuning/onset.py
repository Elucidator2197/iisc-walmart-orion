"""Study 9 - Onset features: can the model see a problem STARTING, not just a device that is always unhealthy?

Evidence that motivated it: the predictor scores peripheral tickets almost as high as device-health tickets
(AUC 0.70 vs 0.73 against healthy devices) and its accuracy is flat from 1 to 14 days ahead - both signs it ranks
chronic state. Onset = per metric, (mean of the last 3 readings - mean of the earlier ones) / the device's own std.
Protocol: train on one development week, test on the other, both ways. Adopt only if base+onset gains >= +0.02
mean AUC AND wins on both weeks. The untouched week is reported once.
"""

import time

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from .. import config as C
from .. import estimators as E
from .. import features as F
from .common import Report, p_at, save_json, week_split

MIN_GAIN = 0.02
BOOT = 1000


def paired_diff_ci(y, a, b, seed=C.RANDOM_STATE):
    """95% CI of AUC(b) - AUC(a) on the same rows (stratified bootstrap)."""
    rng = np.random.default_rng(seed)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    d = []
    for _ in range(BOOT):
        i = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
        d.append(roc_auc_score(y[i], b[i]) - roc_auc_score(y[i], a[i]))
    return [float(v) for v in np.percentile(d, [2.5, 97.5])]


def score(pred, x, y, tr, te):
    return E.build_predictor(pred).fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]


def run(ctx):
    ctx.log("[tune 9] onset features: base 135 vs base + 15 onset (adopt only on +0.02 and both weeks)")
    t0 = time.time()
    lb, mc = ctx.window()
    pred = ctx.decisions.get("predictor", C.PREDICTOR)
    full = ctx.training_set(lb, mc)
    hw_rows = ((full["label_hw"] == 1) | (full["label_any"] == 0)).to_numpy()
    other_rows = ((full["label_any"] == 1) & (full["label_hw"] == 0)).to_numpy()
    ends = np.array([F.to_day(r) for r in full["ref_date"]]) - C.GAP
    onset = F.onset_matrix(ctx.store, full["host"].tolist(), ends, lb - C.GAP)
    base = full[C.FEATURE_COLS].to_numpy()
    sets = {"Base (135)": base, "Base + onset (150)": np.hstack([base, onset]), "Onset only (15)": onset}

    df = full[hw_rows].reset_index(drop=True)
    y, wk = df["label_hw"].to_numpy(), df["week"].to_numpy()
    dev, test, dev_weeks, test_week = week_split(df)
    folds = [(f"{a} -> {b}", wk == a, wk == b) for a, b in ((dev_weeks[0], dev_weeks[1]), (dev_weeks[1], dev_weeks[0]))]
    final = (f"{'+'.join(dev_weeks)} -> {test_week} (untouched)", dev, test)

    rows, scores = [], {}
    for name, xs in sets.items():
        x = xs[hw_rows]
        row = {"set": name}
        for i, (label, tr, te) in enumerate(folds + [final]):
            s = score(pred, x, y, tr, te)
            scores[(name, label)] = s
            key = "test" if i == len(folds) else f"fold{i}"
            row[f"{key}_auc"] = float(roc_auc_score(y[te], s))
            row[f"{key}_ap"] = float(average_precision_score(y[te], s))
            row[f"{key}_p25"] = p_at(y[te], s, 25)
        row["dev_auc"] = float(np.mean([row["fold0_auc"], row["fold1_auc"]]))
        rows.append(row)
        ctx.log(f"    {name:<20} dev AUC {row['fold0_auc']:.4f} / {row['fold1_auc']:.4f} | untouched {row['test_auc']:.4f}")

    b, o = rows[0], rows[1]
    gain = o["dev_auc"] - b["dev_auc"]
    both = o["fold0_auc"] > b["fold0_auc"] and o["fold1_auc"] > b["fold1_auc"]
    adopt = bool(gain >= MIN_GAIN and both)
    yt = y[test]
    ci = paired_diff_ci(yt, scores[("Base (135)", final[0])], scores[("Base + onset (150)", final[0])])

    # Specificity: device-health model should NOT score non-device tickets (e.g. peripherals) as risky.
    spec = []
    other_te = other_rows & (full["week"] == test_week).to_numpy()
    ctl_te = (full["label_any"] == 0).to_numpy() & (full["week"] == test_week).to_numpy()
    tr_rows = hw_rows & (full["week"] != test_week).to_numpy()
    y_full = full["label_hw"].to_numpy()
    for name in ("Base (135)", "Base + onset (150)"):
        m = E.build_predictor(pred).fit(sets[name][tr_rows], y_full[tr_rows])
        for grp, sel in (("Device-health tickets", hw_rows & (full["label_hw"] == 1).to_numpy()
                          & (full["week"] == test_week).to_numpy()),
                         ("Peripheral tickets", other_te & (full["issue_type"] == "Peripheral / Accessory").to_numpy()),
                         ("All non-device-health tickets", other_te)):
            idx = sel | ctl_te
            s = m.predict_proba(sets[name][idx])[:, 1]
            spec.append({"set": name, "group": grp, "n": int(sel.sum()),
                         "auc": float(roc_auc_score(sel[idx].astype(int), s))})

    # Lead time on the untouched week, with and without onset.
    lead = []
    for gap in C.LEAD_TIME_GAPS:
        e = np.array([F.to_day(r) for r in df["ref_date"]]) - gap
        xb, cov = F.feature_matrix(ctx.store, df["host"].tolist(), e, C.LEAD_TIME_WIDTH)
        xo = F.onset_matrix(ctx.store, df["host"].tolist(), e, C.LEAD_TIME_WIDTH)
        ok = cov >= C.MIN_COVERAGE // 2
        rec = {"days_ahead": gap}
        for name, x in (("base", xb), ("onset", np.hstack([xb, xo]))):
            s = score(pred, x, y, dev & ok, test & ok)
            rec[name] = float(roc_auc_score(y[test & ok], s))
        lead.append(rec)
        ctx.log(f"    lead {gap:>2}d: base {rec['base']:.4f} | + onset {rec['onset']:.4f}")

    decision = {"onset": adopt}
    ctx.decisions["features"] = decision
    ctx.log(f"    gain {gain:+.4f} (needs +{MIN_GAIN}), wins both weeks: {both} -> "
            f"{'ADOPT onset features' if adopt else 'keep base features'}")
    write_report(df, dev_weeks, test_week, rows, gain, both, adopt, ci, spec, lead, time.time() - t0)
    save_json("9_onset", {"rows": rows, "gain": gain, "wins_both_weeks": both, "decision": decision,
                          "test_auc_diff_ci": ci, "specificity": spec, "lead_time": lead,
                          "dev_weeks": dev_weeks, "test_week": test_week})
    return decision


def write_report(df, dev_weeks, test_week, rows, gain, both, adopt, ci, spec, lead, secs):
    rep = Report("STUDY 9 - ONSET FEATURES (IS A PROBLEM STARTING?)",
                 "Does adding 'last 3 days vs the device's own earlier days' help predict device-health tickets?",
                 f"{len(df):,} devices ({int(df['label_hw'].sum())} positives). Selection: train on one of "
                 f"{', '.join(dev_weeks)}, test on the other, both ways. Adopt only if mean AUC gain >= +{MIN_GAIN} AND "
                 f"better on both weeks. {test_week} untouched, reported once.")
    rep.h("WHY THIS STUDY")
    rep.para("Two findings suggest the predictor mostly ranks chronic device state: (1) devices that filed PERIPHERAL "
             "tickets score almost as high as device-health ones; (2) accuracy is the same 1 and 14 days ahead. Onset "
             "features measure change against the device's own recent baseline, which chronic state does not explain.")
    rep.h("RESULTS")
    rep.table(rows, [("Feature set", "set", 22, None), ("W35->W36", "fold0_auc", 10, "{:.4f}"),
                     ("W36->W35", "fold1_auc", 10, "{:.4f}"), ("dev mean", "dev_auc", 10, "{:.4f}"),
                     ("untouched", "test_auc", 10, "{:.4f}"), ("AP", "test_ap", 8, "{:.4f}"),
                     ("P@25", "test_p25", 7, "{:.0%}")])
    rep.para(f"Untouched-week AUC difference (base+onset minus base): 95% CI [{ci[0]:+.4f}, {ci[1]:+.4f}] "
             f"(paired stratified bootstrap, {BOOT} resamples).")
    rep.h("SPECIFICITY ON THE UNTOUCHED WEEK (each group vs healthy devices)")
    rep.para("A device-HEALTH model should score device-health tickets high and other tickets near 0.5.")
    rep.table(spec, [("Feature set", "set", 22, None), ("Group", "group", 32, None), ("n", "n", 7, "{}"),
                     ("AUC", "auc", 8, "{:.4f}")])
    rep.h("LEAD TIME ON THE UNTOUCHED WEEK (14-day windows ending N days before the ticket)")
    rep.table(lead, [("Days ahead", "days_ahead", 12, "{}"), ("Base AUC", "base", 10, "{:.4f}"),
                     ("+ onset AUC", "onset", 12, "{:.4f}")])
    rep.h("DECISION")
    rep.para(f"Mean development gain {gain:+.4f} (required +{MIN_GAIN}); better on both weeks: {both}. "
             f"{'ADOPTED: onset features are switched on in the pipeline.' if adopt else 'NOT ADOPTED: base features kept; the result is recorded.'}")
    rep.para(f"Runtime {secs / 60:.1f} min.")
    rep.write("9_onset")
