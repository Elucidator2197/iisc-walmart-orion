"""Stage 4b - Score the whole monitored fleet as of today and generate explained alerts."""

import json

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.features import features as F
from orion_ew.explain import graph as G
from orion_ew.models import model as M
from orion_ew.common.config import module_settings as _cfg

EVIDENCE = _cfg("serving", "predict")["EVIDENCE"]
DEVICE_COLS = _cfg("serving", "predict")["DEVICE_COLS"]

ACTIONS = _cfg("serving", "predict")["ACTIONS"]
ISSUE_ACTIONS = _cfg("serving", "predict")["ISSUE_ACTIONS"]


def recommended_action(fix, issue):
    return (ACTIONS.get(fix) or ISSUE_ACTIONS.get(issue) or
            "Review the unusual readings with the user; the issue type cannot be told from telemetry.")


def drivers(feat_row, pop, metric_weight, top=3):
    """Metrics pushing this device furthest from the healthy fleet, weighted by model importance."""
    q = pop["feature_quantiles"]
    out = []
    for m in C.METRICS:
        lvl, trd = feat_row.get(f"{m}_mean"), feat_row.get(f"{m}_slope")
        if lvl is None or np.isnan(lvl):
            continue
        lq, tq = q[f"{m}_mean"], q[f"{m}_slope"]
        p10, p50, p90 = lq["10"], lq["50"], lq["90"]
        spread = (p90 - p10) or 1.0
        sign = -1 if m in C.BAD_LOW else 1
        z_lvl = sign * (lvl - p50) / spread
        t10, t50, t90 = tq["10"], tq["50"], tq["90"]
        z_trd = sign * ((trd or 0) - t50) / ((t90 - t10) or 1.0)
        score = max(z_lvl, z_trd, 0) * metric_weight.get(m, 0)
        if score > 0:
            label, unit = C.METRIC_LABELS[m]
            out.append({"metric": m, "label": label, "unit": unit, "score": float(score),
                        "value": float(feat_row.get(f"{m}_last", lvl)), "slope": float(trd or 0),
                        "normal_low": float(p10), "normal_high": float(p90),
                        "kind": "trend" if z_trd > z_lvl else "level"})
    return sorted(out, key=lambda d: -d["score"])[:top]


def ticket_status(inc, now):
    inc = inc[inc["host"].fillna("").str.len() > 0]
    last = inc.groupby("host").agg(last_ticket=("opened_at", "max"), tickets=("number", "count"))
    active = inc[inc["state"].isin(C.ACTIVE_STATES)].groupby("host")["number"].first()
    last["open_ticket"] = active
    recent = F.recent_ticket_hosts(inc, now)     # V6: shared rule; an open ticket is a live-only extra
    last["status"] = np.where(last["open_ticket"].notna(), "Open ticket",
                              np.where(last.index.isin(recent), "Recent ticket", "Earlier ticket"))
    return last


def lead_time_hint(card):
    lt = card["targets"][M.PRIMARY].get("lead_time", [])
    ok = [r["days_ahead"] for r in lt if r["auc"] >= 0.70]
    return max(ok) if ok else C.GAP


def run(store, log=print):
    log("[predict] scoring the monitored fleet")
    bundle, card = M.load(), M.load_card()
    pop = F.load_population()
    inc = pd.read_parquet(C.INCIDENTS)
    devices = pd.read_parquet(C.DEVICES).set_index("host")
    train_hosts = set(pd.read_parquet(C.TRAINING_SET, columns=["host"])["host"])
    explainer = G.Explainer.load(replicated_only=True)

    now_day = store.last_day
    now = F.from_day(now_day)
    hosts = store.hosts()
    x, cov = F.feature_matrix(store, hosts, [now_day] * len(hosts), C.LOOKBACK - C.GAP)
    keep = cov >= C.MIN_COVERAGE
    hosts = [h for h, k in zip(hosts, keep) if k]
    feat = pd.DataFrame(x[keep], columns=C.FEATURE_COLS)
    xm = feat.to_numpy()
    if C.PROFILE:
        xm = np.hstack([xm, F.profile_codes(hosts, pd.read_parquet(C.DEVICES))])
    risk = bundle["models"]["hw"].predict_proba(xm)[:, 1]
    risk_any = bundle["models"]["any"].predict_proba(xm)[:, 1]

    sym = G.symptoms_frame(feat, pop["feature_quantiles"])
    sym_lists = G.symptom_lists(sym)
    weights = card["targets"][M.PRIMARY]["importance_by_metric"]
    status = ticket_status(inc, now)
    horizon = lead_time_hint(card)
    # P3: telemetry recognises only disk issues (L13) and its root-cause guesses match the baseline (L14), so alerts
    # name an issue only when the disk is nearly full and carry no telemetry root cause or look-alike references.

    rows = []
    feat_records = feat.to_dict("records")
    for i, h in enumerate(hosts):
        ex = explainer.explain(sym_lists[i])
        st = status.loc[h] if h in status.index else None
        disk = feat_records[i].get("disk_pct_last", 0) >= C.DISK_FULL_PCT
        issue, fix = ("Disk / Storage", "Disk cleanup") if disk else ("Unknown", "Unknown")
        d = devices.loc[h] if h in devices.index else None
        rows.append({
            "host": h, "risk": float(risk[i]), "risk_any": float(risk_any[i]),
            "status": "No ticket" if st is None else st["status"],
            "open_ticket": None if st is None or pd.isna(st["open_ticket"]) else str(st["open_ticket"]),
            "last_ticket": None if st is None else st["last_ticket"],
            "tickets_in_window": 0 if st is None else int(st["tickets"]),
            "in_training": h in train_hosts,
            "coverage_days": int(cov[keep][i]),
            "symptoms": [G.CATALOG[s]["label"] for s in sym_lists[i]],
            "symptom_ids": list(sym_lists[i]),
            "n_symptoms": len(sym_lists[i]),
            "pattern": ex["pattern"], "pattern_lift": ex["pattern_lift"],
            "pattern_support": ex["pattern_support"], "pattern_rate": ex["pattern_rate"],
            "likely_issue": issue, "likely_fix": fix,
            "pattern_issue": ex["likely_issue"], "pattern_fix": ex["likely_fix"],
            "root_cause": None, "root_cause_conf": None, "root_cause_top3": "[]", "references": "[]",
            "action": recommended_action(fix, issue),
            "drivers": json.dumps(drivers(feat_records[i], pop, weights)),
            "horizon_days": horizon,
            **{e: feat_records[i].get(e) for e in EVIDENCE},
            **{c: (None if d is None or pd.isna(d.get(c)) else d.get(c)) for c in DEVICE_COLS},
        })

    alerts = pd.DataFrame(rows).sort_values("risk", ascending=False).reset_index(drop=True)
    alerts.insert(0, "rank", np.arange(1, len(alerts) + 1))
    alerts["tier"], edge = M.capacity_tiers(alerts["risk"], alerts["status"].isin(C.KNOWN_STATES))
    alerts["scored_at"] = now
    alerts["window_end"] = now
    for c in DEVICE_COLS[:-1]:
        alerts[c] = alerts[c].astype("string")
    alerts.to_parquet(C.ALERTS, index=False)

    from orion_ew.explain import shapley as SH
    flagged = alerts.loc[alerts["tier"] != "Normal", "host"].tolist()
    if flagged:
        pos = {h: i for i, h in enumerate(hosts)}
        phi, _, _, base = SH.explain(bundle["models"]["hw"], xm[[pos[h] for h in flagged]])
        phi.insert(0, "host", flagged)
        phi.assign(background_risk=base).to_parquet(C.SHAP_ALERTS, index=False)

    early = alerts[alerts["tier"].isin([n for n, _ in C.ALERT_CAPACITY])]
    log(f"  scored {len(alerts):,} devices as of {now.date()} | {len(early):,} early warnings (budget "
        f"{C.ALERT_CAPACITY[-1][1]} a day, edge risk {edge:.3f}) | "
        f"{int((alerts['tier'] == C.KNOWN_PROBLEM).sum()):,} known problems (open or recent ticket)")
    return alerts
