#!/usr/bin/env python3
"""CONTROL SANITY CHECK - are we detecting DEGRADATION or just DEVICE TYPE?

The top features are disk/uptime levels, which could be a device-type fingerprint
(servers vs laptops) rather than 'this device is getting worse'. Two honest checks:

  A. Feature-family ablation. Split the 150 features into:
       LEVELS  (mean/min/max/first/last)  = what state the device is in now
       TRENDS  (slope/delta/cusum/std)    = is it changing / degrading
       COUNT   (n)                        = how much data we had
     If TRENDS-only still ranks well, real degradation is being detected. If only
     LEVELS work and TRENDS collapse to ~0.5, we are mostly reading device state/type.

  B. Hostname-population overlap. If incident vs control devices are different host
     families, the model can cheat by learning the population, not the health trend.

Output: outputs/predict/control_sanity_report.txt
"""

import re
from collections import Counter

import numpy as np
from sklearn.metrics import roc_auc_score

import build_temporal_features as tf
import time_validation as tv

FEATURE_COLS = tv.FEATURE_COLS

LEVEL_FEATS = {"mean", "min", "max", "first", "last"}
TREND_FEATS = {"slope", "delta", "cusum", "std"}
COUNT_FEATS = {"n"}


def family_columns(family):
    return [i for i, c in enumerate(FEATURE_COLS) if c.rsplit("_", 1)[1] in family]


def auc_for_columns(x, y, weeks, cols):
    """Time-split (latest week = test), train on the given feature columns, return future AUC."""
    uniq = sorted(set(weeks))
    test_week = uniq[-1]
    test_mask = np.array([w == test_week for w in weeks])
    train_mask = ~test_mask
    model = tv.tuned_rf()
    model.fit(x[np.ix_(train_mask, cols)], y[train_mask])
    risk = model.predict_proba(x[np.ix_(test_mask, cols)])[:, 1]
    return roc_auc_score(y[test_mask], risk)


def host_prefix(host):
    m = re.match(r"[a-z]+", str(host))
    return m.group(0) if m else "?"


def main():
    print("Building features...")
    incident_targets = tf.load_incident_targets()
    pos = tv.build_dated(incident_targets, "orion_week_*", 1)
    neg = tv.build_dated(tv.control_targets(list(incident_targets.values())), "controls", 0)

    rows = pos + neg
    hosts = [r[0] for r in rows]
    weeks = [r[1] for r in rows]
    y = np.array([r[3] for r in rows])
    x = np.array([r[4] for r in rows], dtype=float)

    print("Ablating feature families (time-based split)...")
    families = {
        "ALL (150)": list(range(len(FEATURE_COLS))),
        "LEVELS only": family_columns(LEVEL_FEATS),
        "TRENDS only": family_columns(TREND_FEATS),
        "COUNT only": family_columns(COUNT_FEATS),
    }
    aucs = {name: auc_for_columns(x, y, weeks, cols) for name, cols in families.items()}
    for name, a in aucs.items():
        print(f"  {name:<14} AUC {a:.3f}")

    # Hostname-population overlap.
    pos_pref = Counter(host_prefix(h) for h, r in zip(hosts, rows) if r[3] == 1)
    neg_pref = Counter(host_prefix(h) for h, r in zip(hosts, rows) if r[3] == 0)

    write_report(len(pos), len(neg), families, aucs, pos_pref, neg_pref)
    print("\nWrote outputs/predict/control_sanity_report.txt")


def write_report(n_pos, n_neg, families, aucs, pos_pref, neg_pref):
    lines = []
    add = lines.append
    add("=" * 84)
    add("CONTROL SANITY CHECK - DEGRADATION vs DEVICE-TYPE FINGERPRINT")
    add("=" * 84)
    add(f"Positives (incident devices): {n_pos:,}   Negatives (controls): {n_neg:,}")

    add("\nA. FEATURE-FAMILY ABLATION (future-week AUC by what the model is allowed to see)")
    add(f"    {'family':<14}{'#feats':>8}{'AUC':>8}")
    for name in families:
        add(f"    {name:<14}{len(families[name]):>8}{aucs[name]:>8.3f}")
    trends, levels = aucs["TRENDS only"], aucs["LEVELS only"]
    allf, count = aucs["ALL (150)"], aucs["COUNT only"]
    add("")
    if trends >= 0.60:
        add(f"  TRENDS-only AUC = {trends:.3f} -> a REAL degradation signal: change over time")
        add("  predicts incidents on its own, above random. The 'device getting worse' idea holds.")
    elif trends >= 0.55:
        add(f"  TRENDS-only AUC = {trends:.3f} -> some degradation signal, but weak.")
    else:
        add(f"  TRENDS-only AUC = {trends:.3f} (~random) -> mostly device STATE/TYPE, not a trend.")

    add("")
    if levels >= allf - 0.005:
        add(f"  BUT levels-only ({levels:.3f}) is as strong as all features ({allf:.3f}) -> the")
        add("  DOMINANT signal is the device's CURRENT STATE (e.g. disk already nearly full), not")
        add("  the rate of change. Honest framing: 'current health state + a secondary real trend'.")
    else:
        add(f"  Levels-only ({levels:.3f}) < all ({allf:.3f}) -> trends add real lift on top of state.")

    add("")
    if count >= 0.60:
        add(f"  FLAG: count-only (data density) AUC = {count:.3f} is high on its own. How MANY days")
        add("  of telemetry a device has should not be a health cause - this hints at a coverage/")
        add("  activity confound (busier or better-monitored devices file more). Worth normalising")
        add("  the count features or matching controls on telemetry density before trusting it fully.")

    add("\nB. HOSTNAME-POPULATION OVERLAP (are incident vs control devices the same families?)")
    add("  If the two classes are different host families, the model could learn the population.")
    add(f"    {'prefix':<10}{'incident':>10}{'control':>10}")
    for pref in sorted(set(pos_pref) | set(neg_pref), key=lambda p: -(pos_pref[p] + neg_pref[p]))[:12]:
        add(f"    {pref:<10}{pos_pref.get(pref, 0):>10}{neg_pref.get(pref, 0):>10}")
    shared = set(pos_pref) & set(neg_pref)
    pos_in_shared = sum(pos_pref[p] for p in shared) / max(sum(pos_pref.values()), 1)
    neg_in_shared = sum(neg_pref[p] for p in shared) / max(sum(neg_pref.values()), 1)
    add("")
    add(f"  Incident devices in shared host families: {pos_in_shared:.0%}")
    add(f"  Control devices in shared host families : {neg_in_shared:.0%}")
    if pos_in_shared > 0.7 and neg_in_shared > 0.7:
        add("  -> Populations overlap well; the model is not simply separating host families.")
    else:
        add("  -> Populations differ noticeably; some of the signal may be device-family, not")
        add("     health. Worth matching controls to incident devices by host family later.")

    add("\nWHAT THIS MEANS (plain English)")
    add("  This is the honesty test behind the headline number: we want the model catching a")
    add("  device getting WORSE over time, not just noticing 'this is the kind of box that")
    add("  files tickets'. The TRENDS-only AUC is the key line - if it stands up, degradation")
    add("  detection is real; the hostname table confirms we are not just splitting populations.")

    with open("outputs/predict/control_sanity_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
