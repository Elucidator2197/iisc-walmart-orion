#!/usr/bin/env python3
"""FLEET SCORING - the real deployment path: score EVERY monitored device as of now.

The watchlist so far scored held-out INCIDENT devices retrospectively. A live system
instead scores the whole monitored fleet as of today, from each device's most recent
trailing telemetry, and ranks who looks most at risk RIGHT NOW - regardless of whether
they have ever filed a ticket.

  - Train the tuned model on all labeled history (incident positives + clean controls).
  - Define 'now' = the latest telemetry date in the pull.
  - Score every device on a window ending at 'now' (same geometry as training), rank them.

Outputs:
  outputs/predict/fleet_watchlist.csv     - every scored device, ranked, with evidence
  outputs/predict/fleet_scoring_report.txt - how the fleet run looks + how to use it
"""

import csv
import glob
import json
import os
from datetime import timedelta

import numpy as np

import build_temporal_features as tf
import time_validation as tv

WATCHLIST = "outputs/predict/fleet_watchlist.csv"
REPORT = "outputs/predict/fleet_scoring_report.txt"

FEATURE_COLS = tv.FEATURE_COLS
COL_IDX = {c: i for i, c in enumerate(FEATURE_COLS)}
EVIDENCE = ["disk_pct_last", "disk_pct_slope", "mem_util_mean", "crash_count_mean",
            "event_total_mean", "perf_score_last"]

PERF_SUMMARY = "device_performance_daily_summary"


def fleet_hosts_and_now(base):
    """All monitored hosts + the latest telemetry date in one pool's perf summary."""
    hosts, now = set(), None
    for path in glob.glob(os.path.join(tf.MONTHLY, base, f"{PERF_SUMMARY}.jsonl")):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                h = tf.short_host(r.get("computer_name"))
                d = tf.parse_date(r.get("load_date"))
                if h:
                    hosts.add(h)
                if d and (now is None or d > now):
                    now = d
    hosts.discard("")
    return hosts, now


def score_pool(base, model, incident_targets):
    """Score every device in one telemetry pool as of that pool's latest date."""
    hosts, now = fleet_hosts_and_now(base)
    ref_live = now + timedelta(days=tf.GAP)   # window ends at 'now' with training geometry
    print(f"  [{base}] devices: {len(hosts):,}   now = {now.date()}")
    series = tf.stream_series({h: ref_live for h in hosts}, base=base)
    scored = []
    for host in hosts:
        if host not in series:
            continue
        vec, any_data = tv.feature_vector(series[host], ref_live)
        if any_data:
            scored.append((host, vec, int(host in incident_targets)))
    return scored, now


def main():
    print("Training on labeled history (incident positives + controls)...")
    incident_targets = tf.load_incident_targets()
    pos = tv.build_dated(incident_targets, "orion_week_*", 1)
    neg = tv.build_dated(tv.control_targets(list(incident_targets.values())), "controls", 0)
    x = np.array([r[4] for r in pos + neg], dtype=float)
    y = np.array([r[3] for r in pos + neg])
    model = tv.tuned_rf()
    model.fit(x, y)
    print(f"  trained on {len(y):,} devices ({int(y.sum()):,} positive)")

    print("Scoring the whole monitored fleet as of now (both telemetry pools)...")
    inc_scored, now_inc = score_pool("orion_week_*", model, incident_targets)
    ctl_scored, now_ctl = score_pool("controls", model, incident_targets)
    scored = inc_scored + ctl_scored
    now = max(now_inc, now_ctl)
    print(f"  devices with scorable telemetry: {len(scored):,} "
          f"({sum(1 for s in scored if s[2] == 0):,} never-filed / clean)")

    xs = np.array([vec for _, vec, _ in scored], dtype=float)
    risk = model.predict_proba(xs)[:, 1]
    order = np.argsort(-risk)

    with open(WATCHLIST, "w", newline="", encoding="utf-8") as out:
        w = csv.writer(out)
        w.writerow(["rank", "hostname", "risk_score", "known_incident_in_window"] + EVIDENCE)
        for rank, j in enumerate(order, 1):
            host, vec, known = scored[j]
            ev = [round(float(vec[COL_IDX[c]]), 2) for c in EVIDENCE]
            w.writerow([rank, host, round(float(risk[j]), 4), known] + ev)

    write_report(len(y), int(y.sum()), len(scored), now, risk, order, scored)
    print(f"\nWrote {WATCHLIST}\nWrote {REPORT}")


def write_report(n_train, n_pos, n_scored, now, risk, order, scored):
    hi = int((risk >= 0.5).sum())
    n_clean = sum(1 for s in scored if s[2] == 0)
    top100_clean = sum(1 for j in order[:100] if scored[j][2] == 0)
    lines = []
    add = lines.append
    add("=" * 84)
    add("FLEET SCORING - LIVE-STYLE RUN OVER THE WHOLE MONITORED FLEET")
    add("=" * 84)
    add(f"Trained on {n_train:,} labeled devices ({n_pos:,} incident / {n_train - n_pos:,} control).")
    add(f"Scored the fleet as of {now.date()} from each device's trailing 27-day telemetry window.")

    add("\n1. THE RUN")
    add(f"  Devices scored               : {n_scored:,}")
    add(f"  Never-filed (clean) devices  : {n_clean:,}  <- the forward-looking candidates")
    add(f"  Flagged elevated risk (>=0.5): {hi:,} ({hi / max(n_scored,1):.1%} of the fleet)")
    add(f"  Of the top 100 flagged, {top100_clean} are CLEAN devices (never filed) - these are the")
    add("  early-warning catches to act on before a ticket appears.")

    add("\n2. HOW TO USE fleet_watchlist.csv")
    add("  rank, hostname, risk_score (0-1), known_incident_in_window (1 = already filed here),")
    add("  then evidence: disk_pct_last / disk_pct_slope (disk filling?), mem_util_mean,")
    add("  crash_count_mean, event_total_mean, perf_score_last. Work top-down; the")
    add("  known_incident_in_window=0 rows are the true early-warning candidates to act on.")

    add("\n3. HOW THIS DIFFERS FROM THE EARLIER WATCHLIST")
    add("  Earlier: scored held-out INCIDENT devices after the fact (a validation view).")
    add("  Here   : scored EVERY monitored device as of today (the deployment view) - this is")
    add("  the run you would schedule daily to feed an engineer's triage queue.")

    add("\n4. HONEST LIMITATIONS")
    add("  - Incident devices seen in training are scored in-sample, so their scores are")
    add("    optimistic; the forward value is the clean devices near the top.")
    add("  - Only devices Orion actually monitors can be scored (~14% coverage today).")
    add("  - Retrain on a rolling window in production so the model tracks current behavior.")

    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
