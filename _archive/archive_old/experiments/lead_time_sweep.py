#!/usr/bin/env python3
"""LEAD-TIME SWEEP - how many days AHEAD can we warn?

The watchlist stops 3 days before the incident. The operational question is: how
early can we still predict? We use a fixed-width trailing telemetry window that ENDS
`gap` days before the incident and slide that gap outward. If AUC holds as the gap
grows, we can warn further ahead; where it decays tells us the usable lead time.

Fixed window WIDTH isolates lead time from 'how much data' (a shrinking window would
confound the two). Telemetry is streamed once, then windows are recomputed per gap.

Output: outputs/predict/lead_time_report.txt
"""

from datetime import timedelta

import numpy as np
from sklearn.metrics import roc_auc_score

import build_temporal_features as tf
import time_validation as tv

WIDTH = 14                      # days of telemetry used in each window
GAPS = [1, 3, 7, 10, 14]        # days before the incident that the window ends


def vector_for(series_for_host, ref, gap, width):
    start, end = ref - timedelta(days=gap + width), ref - timedelta(days=gap)
    vec, any_data = [], False
    for metric in tf.METRICS:
        window = [(d, v) for d, v in series_for_host.get(metric, []) if start <= d <= end]
        if window:
            any_data = True
        feats = tf.temporal_features(window)
        vec.extend(round(feats[f], 6) for f in tv.FEATS)
    return vec, any_data


def rows_for_gap(targets, series, label, gap):
    rows = []
    for host, ref in targets.items():
        if host not in series:
            continue
        vec, any_data = vector_for(series[host], ref, gap, WIDTH)
        if any_data:
            iso = ref.isocalendar()
            rows.append((host, (iso[0], iso[1]), label, vec))
    return rows


def evaluate(pos_rows, neg_rows):
    rows = pos_rows + neg_rows
    weeks = [r[1] for r in rows]
    y = np.array([r[2] for r in rows])
    x = np.array([r[3] for r in rows], dtype=float)
    uniq = sorted(set(weeks))
    test_mask = np.array([w == uniq[-1] for w in weeks])
    train_mask = ~test_mask
    model = tv.tuned_rf()
    model.fit(x[train_mask], y[train_mask])
    risk = model.predict_proba(x[test_mask])[:, 1]
    return {
        "auc": roc_auc_score(y[test_mask], risk),
        "prec": tv.precision_at_k(y[test_mask], risk, ks=(10, 25, 50)),
        "base": float(y[test_mask].mean()),
        "n_pos": int(y.sum()),
    }


def main():
    print("Streaming telemetry once (positives + controls)...")
    incident_targets = tf.load_incident_targets()
    pos_series = tf.stream_series(incident_targets, base="orion_week_*")
    neg_targets = tv.control_targets(list(incident_targets.values()))
    neg_series = tf.stream_series(neg_targets, base="controls")

    results = {}
    for gap in GAPS:
        pos = rows_for_gap(incident_targets, pos_series, 1, gap)
        neg = rows_for_gap(neg_targets, neg_series, 0, gap)
        results[gap] = evaluate(pos, neg)
        r = results[gap]
        print(f"  gap {gap:>2}d ahead: AUC {r['auc']:.3f}  (pos={r['n_pos']}, base {r['base']:.1%})")

    write_report(results)
    print("\nWrote outputs/predict/lead_time_report.txt")


def write_report(results):
    lines = []
    add = lines.append
    add("=" * 84)
    add("LEAD-TIME SWEEP - HOW MANY DAYS AHEAD CAN WE WARN?")
    add("=" * 84)
    add(f"Each model uses a {WIDTH}-day telemetry window ending 'gap' days before the incident,")
    add("tested on the latest unseen week. Bigger gap = warn earlier. Watch where AUC decays.")

    add("\nLEAD TIME vs FORECAST QUALITY")
    add(f"  {'days ahead':>11}{'AUC':>8}{'P@10':>8}{'P@25':>8}{'P@50':>8}")
    base = results[GAPS[0]]["auc"]
    for gap in GAPS:
        r = results[gap]
        p = r["prec"]
        add(f"  {gap:>9}d {r['auc']:>7.3f}"
            f"{_pct(p, 10):>8}{_pct(p, 25):>8}{_pct(p, 50):>8}")

    worst = results[GAPS[-1]]["auc"]
    add("")
    add(f"  From {GAPS[0]}-day to {GAPS[-1]}-day lead time, AUC moves {base:.3f} -> {worst:.3f} "
        f"({worst - base:+.3f}).")
    usable = [g for g in GAPS if results[g]["auc"] >= 0.70]
    if usable:
        add(f"  Forecast stays useful (AUC >= 0.70) out to ~{max(usable)} days before the incident.")
    else:
        add("  AUC drops below 0.70 quickly - reliable warning is only a few days ahead.")

    add("\nWHAT THIS MEANS (plain English)")
    add("  This is the 'how early is the warning worth acting on' curve. If AUC is flat across")
    add("  gaps, the degradation shows up well before the ticket and we get real lead time. If it")
    add("  falls off fast, the signal only appears right before failure, so warnings are short-fuse.")

    add("\nHONEST LIMITATIONS")
    add(f"  - Only ~30 days of telemetry, so gaps beyond ~{WIDTH + max(GAPS)} days can't be tested yet.")
    add("  - Small future test week; treat the curve as directional until more weeks are pulled.")

    with open("outputs/predict/lead_time_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def _pct(prec, k):
    return f"{prec[k]:.0%}" if k in prec else "-"


if __name__ == "__main__":
    main()
