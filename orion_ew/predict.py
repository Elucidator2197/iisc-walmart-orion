"""Stage 4b - Score the whole monitored fleet as of today and generate explained alerts."""

import json

import numpy as np
import pandas as pd

from . import calibration as CAL
from . import config as C
from . import features as F
from . import graph as G
from . import memory as MEM
from . import model as M

EVIDENCE = ["disk_pct_last", "disk_pct_slope", "disk_free_last", "mem_util_mean", "cpu_util_mean",
            "crash_count_mean", "event_total_mean", "perf_score_last", "uptime_last"]
DEVICE_COLS = ["model", "manufacturer", "chassis_type", "operating_system", "country", "ram_gb"]

ACTIONS = {
    "Disk cleanup": "Free disk space remotely (temp files, caches, old profiles) before the drive fills.",
    "Restart / power cycle": "Schedule a remote restart; check pending updates and uptime.",
    "Hardware replaced / repaired": "Run hardware diagnostics; prepare a replacement or depot swap.",
    "Reimage / rebuild": "Plan a reimage with the user; back up the profile first.",
    "Driver / patch update": "Push pending driver / BIOS / OS patches.",
    "Software fix / reinstall": "Repair or reinstall the crashing application.",
    "Network fix": "Check NIC, cabling and wireless signal quality.",
    "Auto-cleared / monitoring": "Watch closely; the condition has self-cleared before.",
    "Access / account fix": "Check account / password / VPN credential status before dispatching.",
    "User guidance / no fault": "Contact the user first - past look-alikes needed guidance, not a fix.",
    "Known problem / workaround": "Check open problem records - past look-alikes were a known issue.",
}
ISSUE_ACTIONS = {
    "Disk / Storage": "Free disk space remotely before the drive fills.",
    "Crash / Freeze": "Review crash logs; update or repair the failing application.",
    "Performance / Slowness": "Check top processes, memory pressure and pending restarts.",
    "Boot / Power": "Check battery / power health and schedule a restart.",
    "Hardware Fault": "Run hardware diagnostics and check peripherals / drivers.",
}


def recommended_action(fix, issue):
    return ACTIONS.get(fix) or ISSUE_ACTIONS.get(issue) or "Review device health trends with the user."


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
    recent = now - pd.Timedelta(days=C.RECENT_TICKET_DAYS)
    last["status"] = np.where(last["open_ticket"].notna(), "Open ticket",
                              np.where(last["last_ticket"] >= recent, "Recent ticket", "Earlier ticket"))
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
    explainer = G.Explainer.load()

    now_day = store.last_day
    now = F.from_day(now_day)
    hosts = store.hosts()
    x, cov = F.feature_matrix(store, hosts, [now_day] * len(hosts), C.LOOKBACK - C.GAP)
    keep = cov >= C.MIN_COVERAGE
    hosts = [h for h, k in zip(hosts, keep) if k]
    feat = pd.DataFrame(x[keep], columns=C.FEATURE_COLS)
    risk = bundle["models"]["hw"].predict_proba(feat.to_numpy())[:, 1]
    risk_any = bundle["models"]["any"].predict_proba(feat.to_numpy())[:, 1]
    tiers = (CAL.cutoffs("expected", None, None, risk) if bundle.get("tier_method") == "expected"
             else bundle["tiers"])

    sym = G.symptoms_frame(feat, pop["feature_quantiles"])
    sym_lists = G.symptom_lists(sym)
    weights = card["targets"][M.PRIMARY]["importance_by_metric"]
    status = ticket_status(inc, now)
    horizon = lead_time_hint(card)
    rc = MEM.load().explain("C", x[keep]) if C.MEMORY.exists() else [None] * len(hosts)

    rows = []
    feat_records = feat.to_dict("records")
    for i, h in enumerate(hosts):
        ex = explainer.explain(sym_lists[i])
        tier = M.tier_for(risk[i], tiers)
        st = status.loc[h] if h in status.index else None
        fix, issue = ex["likely_fix"], ex["likely_issue"]
        d = devices.loc[h] if h in devices.index else None
        r = rc[i]
        rows.append({
            "host": h, "risk": float(risk[i]), "risk_any": float(risk_any[i]), "tier": tier,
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
            "root_cause": r["root_cause"] if r else None,
            "root_cause_conf": r["confidence"] if r else None,
            "root_cause_top3": json.dumps(r["top3"]) if r else "[]",
            "references": json.dumps(r["references"]) if r else "[]",
            "action": recommended_action(r["root_cause"] if r else fix, issue),
            "drivers": json.dumps(drivers(feat_records[i], pop, weights)),
            "horizon_days": horizon,
            **{e: feat_records[i].get(e) for e in EVIDENCE},
            **{c: (None if d is None or pd.isna(d.get(c)) else d.get(c)) for c in DEVICE_COLS},
        })

    alerts = pd.DataFrame(rows).sort_values("risk", ascending=False).reset_index(drop=True)
    alerts.insert(0, "rank", np.arange(1, len(alerts) + 1))
    alerts["scored_at"] = now
    alerts["window_end"] = now
    for c in DEVICE_COLS[:-1]:
        alerts[c] = alerts[c].astype("string")
    alerts.to_parquet(C.ALERTS, index=False)

    early = alerts[(alerts["tier"] != "Normal") & (alerts["status"] == "No ticket")]
    log(f"  scored {len(alerts):,} devices as of {now.date()} | "
        f"{int((alerts['tier'] != 'Normal').sum()):,} at elevated+ risk | "
        f"{len(early):,} early warnings on devices with no ticket")
    return alerts
