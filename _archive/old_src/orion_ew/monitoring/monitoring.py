"""T36 - Drift and monitoring: is the model still seeing the world it was trained on?

Weekly report, written to outputs/monitoring/:
  * feature drift  - PSI of every feature, week over week, on week-end snapshots of every monitored device
                     (< 0.1 stable, 0.1-0.25 moderate, > 0.25 shifted);
  * score drift    - PSI and summary of the risk score between the same snapshots;
  * alert budget   - risk needed to enter each capacity tier for every day (the product scores daily), known
                     problems, new alerts per day, and fleet devices above the edge (clean controls weighted);
  * freshness      - last day with data per Orion source table and devices reporting on it;
  * calibration    - the latest labelled week (locked-week predictions export).
Run: python3 -m orion_ew.monitoring.monitoring
"""

import json
from datetime import datetime

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.data import ingest as I
from orion_ew.models import model as M
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

OUT = _paths("monitoring.monitoring")["OUT"]
DAYS = _cfg("monitoring", "monitoring")["DAYS"]
TABLES = {"device_performance_daily_summary": list(I.PERF_FIELDS),
          "device_daily_detail": list(I.DETAIL_FIELDS),
          "device_performance_event_daily_summary": [m for m in I.COUNT_METRICS if m.startswith("event_")],
          "application_crash_daily_log": ["crash_count"]}


def snapshot(store, model, hosts, day, devices):
    x, cov = F.feature_matrix(store, hosts, [day] * len(hosts), C.LOOKBACK - C.GAP)
    ok = cov >= C.MIN_COVERAGE
    xm = np.hstack([x, F.profile_codes(hosts, devices, [day] * len(hosts))]) if C.PROFILE else x
    p = np.full(len(hosts), np.nan)
    p[ok] = model.predict_proba(xm[ok])[:, 1]
    return pd.DataFrame(x, columns=C.FEATURE_COLS).assign(host=hosts, risk=p, ok=ok)


def known_on(inc, hosts, day):
    """Devices with a ticket in the RECENT_TICKET_DAYS up to `day` (V6: the shared 'known problem' rule)."""
    return np.isin(hosts, list(F.recent_ticket_hosts(inc, day)))


def freshness(store_last):
    tel = pd.read_parquet(C.TELEMETRY)
    rows = []
    for table, metrics in TABLES.items():
        has = tel[metrics].notna().any(axis=1)
        days = tel.loc[has, "date"]
        last = days.max()
        per_day = tel.loc[has].groupby("date")["host"].nunique()
        recent = per_day[per_day.index > last - pd.Timedelta(days=14)]
        rows.append({"source": table, "metrics": ", ".join(metrics), "last_day": last.date(),
                     "days_behind_telemetry": (store_last - last).days, "devices_last_day": int(per_day.get(last, 0)),
                     "median_devices_per_day_14d": float(recent.median()),
                     "last_day_vs_median": float(per_day.get(last, 0) / recent.median()) if len(recent) else np.nan})
    inc = pd.read_parquet(C.INCIDENTS, columns=["opened_at"])
    rows.append({"source": "ServiceNow incidents", "metrics": "tickets", "last_day": inc["opened_at"].max().date(),
                 "days_behind_telemetry": (store_last - inc["opened_at"].max().normalize()).days,
                 "devices_last_day": np.nan, "median_devices_per_day_14d": np.nan, "last_day_vs_median": np.nan})
    return pd.DataFrame(rows)


def run(log=print, days=DAYS):
    OUT.mkdir(parents=True, exist_ok=True)
    store = F.TelemetryStore()
    bundle = M.load()
    model = bundle["models"][M.PRIMARY]
    devices = pd.read_parquet(C.DEVICES).drop_duplicates("host")
    hosts = store.hosts()
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "opened_at"]).dropna()
    ticketed = set(inc["host"])
    clean = set(devices.loc[devices["pool"] == "control_pull", "host"]) - ticketed
    is_ctrl = np.isin(hosts, list(clean))
    n_vm = len(clean & F.virtual_hosts()) if C.EXCLUDE_VIRTUAL else 0   # D10: excluded VMs are not part of the fleet scored
    w = np.where(is_ctrl, C.FLEET_NO_TICKET_DEVICES / (is_ctrl.sum() + n_vm), 1.0) if C.FLEET_NO_TICKET_DEVICES else np.ones(len(hosts))

    last = store.last_day
    day_list = list(range(last - days + 1, last + 1))
    log(f"[monitoring] scoring {len(hosts):,} devices for each of {days} days "
        f"({F.from_day(day_list[0]).date()} .. {F.from_day(last).date()})")
    daily, snaps, prev = [], {}, set()
    for d in day_list:
        s = snapshot(store, model, hosts, d, devices)
        t, edge = M.capacity_tiers(s["risk"].to_numpy(), known_on(inc, hosts, d))
        t = np.where(s["ok"], t, "Not scored")
        budget = [n for n, _ in C.ALERT_CAPACITY]
        alert = set(np.array(hosts)[np.isin(t, budget)])
        row = {"date": F.from_day(d).date(), "scored": int(s["ok"].sum()),
               "fleet_scored": float(w[s["ok"].to_numpy()].sum()), "mean_risk": float(s["risk"].mean()),
               "edge_risk": edge, "new_alerts": len(alert - prev) if prev else np.nan}
        for name, n in C.ALERT_CAPACITY:
            row[f"edge_{name}"] = float(np.sort(s.loc[np.isin(t, budget[:budget.index(name) + 1]), "risk"])[0])
        row[C.KNOWN_PROBLEM] = int((t == C.KNOWN_PROBLEM).sum())
        row["fleet_above_edge"] = float(w[(s["risk"] >= edge).to_numpy() & is_ctrl].sum())
        daily.append(row)
        prev = alert
        if F.from_day(d).weekday() == 6:   # Sunday = week end
            iso = F.from_day(d).isocalendar()
            snaps[f"{iso.year}-W{iso.week:02d}"] = s[s["ok"]]
    daily = pd.DataFrame(daily)

    weeks = sorted(snaps)
    psi_rows, score_rows = [], []
    for a, b in zip(weeks, weeks[1:]):
        t = EV.psi_table(snaps[a][C.FEATURE_COLS], snaps[b][C.FEATURE_COLS])
        psi_rows.append(t.assign(pair=f"{a} -> {b}"))
        score_rows.append({"pair": f"{a} -> {b}", "score_psi": EV.psi(snaps[a]["risk"], snaps[b]["risk"]),
                           "mean_risk_from": snaps[a]["risk"].mean(), "mean_risk_to": snaps[b]["risk"].mean(),
                           "p90_risk_from": snaps[a]["risk"].quantile(0.9), "p90_risk_to": snaps[b]["risk"].quantile(0.9),
                           "devices_from": len(snaps[a]), "devices_to": len(snaps[b]),
                           "features_shifted": int((t["status"] == "shifted").sum()),
                           "features_moderate": int((t["status"] == "moderate").sum())})
    psi = pd.concat(psi_rows, ignore_index=True) if psi_rows else pd.DataFrame()
    psi["metric"] = psi["feature"].str.rsplit("_", n=1).str[0]
    score = pd.DataFrame(score_rows)

    fresh = freshness(F.from_day(last))
    pred = sorted(C.EVAL.glob("w*_predictions.parquet"))[-1]
    p = pd.read_parquet(pred)
    cal, rel = EV.calibration_report(p["y"], p["prob"])
    cal.update({"week": p["week"].iat[0], "n": len(p), "positives": int(p["y"].sum())})

    daily.to_csv(OUT / "daily_alerts.csv", index=False)
    psi.to_csv(OUT / "feature_psi.csv", index=False)
    score.to_csv(OUT / "score_drift.csv", index=False)
    fresh.to_csv(OUT / "freshness.csv", index=False)
    rel.to_csv(OUT / "calibration_reliability.csv", index=False)
    summary = {"generated_at": datetime.now().isoformat(timespec="seconds"), "weeks": weeks,
               "latest_day": str(F.from_day(last).date()), "calibration": cal,
               "score_drift": score.to_dict("records"), "status": status(psi, score, fresh, cal)}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    write_md(daily, psi, score, fresh, cal, rel, summary)
    log(f"  {summary['status']['overall']}: " + "; ".join(summary["status"]["notes"]))
    log(f"  wrote {OUT.relative_to(C.ROOT)}/report.md (+ CSVs, summary.json)")
    return summary


def status(psi, score, fresh, cal):
    notes, level = [], 0
    if len(psi):
        latest = psi[psi["pair"] == psi["pair"].iloc[-1]]
        sh = latest.loc[latest["status"] == "shifted", "feature"].tolist()
        if sh:
            level = max(level, 1)
            notes.append(f"{len(sh)} features shifted (PSI > 0.25) in {latest['pair'].iat[0]}: {', '.join(sh[:5])}"
                         + (" ..." if len(sh) > 5 else ""))
    if len(score) and score["score_psi"].iat[-1] > 0.25:
        level = 2
        notes.append(f"risk score distribution shifted (PSI {score['score_psi'].iat[-1]:.2f})")
    stale = fresh[(fresh["days_behind_telemetry"] > 1) & fresh["source"].str.startswith("device")]
    if len(stale):
        level = 2
        notes.append("stale sources: " + ", ".join(stale["source"]))
    thin = fresh[fresh["last_day_vs_median"] < 0.8]
    if len(thin):
        level = max(level, 1)
        notes.append("fewer devices than usual on the last day: " + ", ".join(thin["source"]))
    if cal["ece"] > 0.05:
        level = max(level, 1)
        notes.append(f"calibration error {cal['ece']:.3f} on {cal['week']}")
    return {"overall": ["OK", "WATCH", "ACT"][level], "notes": notes or ["no drift, freshness or calibration issue"]}


def raw_weekly(metrics):
    """Daily values per ISO week for the given metrics: share of device-days above 0 and the mean."""
    if not metrics:
        return pd.DataFrame()
    tel = pd.read_parquet(C.TELEMETRY, columns=["date", *metrics])
    iso = tel["date"].dt.isocalendar()
    tel["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    parts = []
    for m in metrics:
        g = tel.groupby("week")[m]
        parts.append(pd.DataFrame({f"{m} share > 0": g.apply(lambda s: (s > 0).mean()), f"{m} mean": g.mean()}))
    return pd.concat(parts, axis=1).tail(8).reset_index()


def write_md(daily, psi, score, fresh, cal, rel, summary):
    worst = (psi.sort_values("psi", ascending=False).groupby("pair").head(10)
             if len(psi) else pd.DataFrame())
    by_metric = (psi.groupby(["pair", "metric"])["psi"].max().unstack(0).sort_values(psi["pair"].iloc[-1],
                                                                                      ascending=False)
                 if len(psi) else pd.DataFrame())
    lines = [f"# Monitoring report - {summary['latest_day']}", "",
             f"*Generated {summary['generated_at']} by `src/orion_ew/monitoring/monitoring.py`. Deployed model; every monitored "
             "device rescored for each day. Snapshots are week ends (Sunday). The deployed model was trained on "
             "these weeks, so this report shows drift and volume, not performance.*", "",
             f"**Status: {summary['status']['overall']}**", "", *[f"- {n}" for n in summary["status"]["notes"]], "",
             "## Score drift", "", EV._md(score, index=False), "",
             "## Feature drift (PSI)", "",
             f"Status counts per pair: " + "; ".join(
                 f"{p}: {(g['status'] == 'shifted').sum()} shifted, {(g['status'] == 'moderate').sum()} moderate, "
                 f"{(g['status'] == 'stable').sum()} stable" for p, g in psi.groupby("pair")) + ".", "",
             "**Highest PSI per metric (max over its statistics)**", "", EV._md(by_metric, index=True), "",
             "**Top 10 features per pair**", "", EV._md(worst[["pair", "feature", "psi", "status"]], index=False), "",
             "**Raw daily values per week for the shifted metrics** (window statistics move when a spike enters or "
             f"leaves the {C.WINDOW_DAYS}-day window, even if the latest days look normal)", "",
             EV._md(raw_weekly(sorted(psi.loc[psi["status"] == "shifted", "metric"].unique())), index=False), "",
             "## Alert budget per day", "",
             f"Tiers are alert budgets ({', '.join(f'{n}: top {k}' for n, k in C.ALERT_CAPACITY)} a day among devices "
             f"with no ticket in the last {C.RECENT_TICKET_DAYS} days), so the counts are fixed; what moves is the risk "
             "needed to enter each budget (edge_*). A rising edge means more devices look risky (drift or a real "
             "incident wave). Known problem = devices with a recent ticket that score at least the Elevated edge. "
             "fleet_above_edge = clean controls above the edge weighted to the no-ticket Orion fleet: how many fleet "
             "devices would compete for the same budget. New alerts = devices entering the budget that were not in "
             "it the day before.", "",
             EV._md(daily, index=False, floatfmt=".1f"), "",
             "## Data freshness", "", EV._md(fresh, index=False, floatfmt=".2f"), "",
             f"## Calibration on the latest labelled week ({cal['week']})", "",
             f"Brier {cal['brier']:.4f}, ECE {cal['ece']:.4f}, MCE {cal['mce']:.4f}; mean predicted "
             f"{cal['mean_predicted']:.3f} vs observed {cal['observed_rate']:.3f} ({cal['n']:,} devices, "
             f"{cal['positives']} positives).", "", EV._md(rel, index=False), ""]
    (OUT / "report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
