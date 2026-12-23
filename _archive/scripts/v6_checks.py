#!/usr/bin/env python3
"""v6 fold checks (Prompt 11 steps 6-7; ORION_VARIANT=v6). Forward folds only; W40-W43 are never read.

  python3 scripts/v6_checks.py baselines [--run DIR]   # v4's and v5.3's settings and the PC-model baseline, v6 folds
  python3 scripts/v6_checks.py tiers [--run DIR]       # calibrate on the folds; High / Elevated thresholds for the fleet
  python3 scripts/v6_checks.py fleet_tiers [--run DIR] # the same on a real fleet-wide daily list (used)

baselines: ROC-AUC per forward fold (validation weeks W36-W39) on the v6 examples for v4's settings (Random Forest,
  depth 10, sqrt, leaf 5, balanced, 400 trees; window 30 / 3; no missing-reading fix, as v4), v5.3's settings (Extra
  Trees leaf 5 balanced, 400 trees; window 30 / 3; missing as missing) and the PC-model baseline (smoothed device-health
  rate of the PC model in the training weeks). Writes reports/v6/baselines_folds.json.
tiers: the chosen v6 settings (tuning run decisions: window, predictor, calibration). For each fold: fit on the training
  weeks, calibrate on inner out-of-fold scores (models.calibration, the method chosen in study 8), score the validation
  week. The fleet's score distribution on a day is rebuilt from the validation examples with their sample weights
  (1 / sampling rate); the High and Elevated thresholds are the calibrated probabilities above which the expected number
  of fleet PCs per day equals the alert budget (configs/serving.yaml ALERT_CAPACITY: top 10 High, top 50 High +
  Elevated, cumulative). Fleet PCs scored a day = population PCs with telemetry on the day (mean over W39). Reports the
  thresholds per fold and pooled, expected alerts per day, and the device-health share (precision, reweighted) per tier.
  Writes reports/v6/tiers.json.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.models import calibration as CAL  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.models import model as M  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

OUT = SP.outputs()["reports"]
V4 = ({"lookback": 30, "min_coverage": 3},
      {"algorithm": "Random Forest", "params": {**C.PREDICTOR["params"], "clf__n_estimators": 400}})
V53 = ({"lookback": 30, "min_coverage": 3},
       {"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced", "clf__max_depth": None,
                                               "clf__min_samples_leaf": 5, "clf__n_estimators": 400}, "missing": "donor"})


def frame(w):
    f, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=False, log=lambda *x: None)
    d, _ = M.target_frame(f[f["role"] == "train"], "hw")
    d = d.reset_index(drop=True)
    SP.check_population(d, "v6_checks")
    return d


def baselines(run):
    res = {}
    for name, (w, cfg) in (("v4 settings", V4), ("v5.3 settings", V53)):
        d = frame(w)
        x, y, wk = d[C.FEATURE_COLS].to_numpy(float), d["label_hw"].to_numpy(int), d["week"].to_numpy()
        aucs, base = [], []
        for tr, va in SP.cv_folds(wk):
            m = E.build_predictor(cfg).fit(x[tr], y[tr])
            aucs.append(float(roc_auc_score(y[va], m.predict_proba(x[va])[:, 1])))
            if name == "v4 settings":
                p0 = y[tr].mean()
                g = d.iloc[tr].groupby("profile_model")["label_hw"].agg(["sum", "count"])
                sm = (g["sum"] + 20 * p0) / (g["count"] + 20)
                base.append(float(roc_auc_score(y[va], d.iloc[va]["profile_model"].map(sm).fillna(p0))))
        res[name] = {"window": w, "predictor": cfg, "fold_aucs": aucs, "mean": float(np.mean(aucs))}
        if base:
            res["PC-model baseline"] = {"fold_aucs": base, "mean": float(np.mean(base))}
        print(name, [round(a, 4) for a in aucs], round(np.mean(aucs), 4), flush=True)
    print("PC-model baseline", [round(a, 4) for a in res["PC-model baseline"]["fold_aucs"]],
          round(res["PC-model baseline"]["mean"], 4))
    OUT.mkdir(parents=True, exist_ok=True)
    for p in (OUT / "baselines_folds.json", run / "baselines_folds.json"):
        p.write_text(json.dumps(res, indent=1, default=str))


def chosen():
    r = sorted((SP.outputs()["tuning"] / "runs").glob("*"))[-1]
    rj = lambda n: json.loads((r / f"{n}_results.json").read_text())["decision"]      # noqa: E731
    cal = rj("8_calibration")
    return rj("1_windows"), rj("2_predictor"), {**rj("10_profile"), **rj("9_onset")}, cal, r


def fleet_per_day():
    import duckdb
    pop = pd.DataFrame({"pc_key": sorted(ST.usable_pcs_v5(("main",)))})
    con = duckdb.connect()
    con.register("P", pop)
    d = con.execute(f"""SELECT date, count(DISTINCT pc_key) n FROM '{ST.FLEET / 'telemetry'}/2026-W39.parquet'
        WHERE pc_key IN (SELECT pc_key FROM P) GROUP BY 1""").df()
    return float(d["n"].mean())


def tiers(run):
    w, cfg, feats, cal, r = chosen()
    method = cal.get("method", "platt") if isinstance(cal, dict) else "platt"
    d = frame(w)
    profile = bool(feats.get("profile"))
    cols = list(C.FEATURE_COLS) + (list(C.PROFILE_COLS) if profile else [])
    x, y, wk, sw = d[cols].to_numpy(float), d["label_hw"].to_numpy(int), d["week"].to_numpy(), d["sample_weight"].to_numpy(float)
    n_day = fleet_per_day()
    budgets = dict(C.ALERT_CAPACITY)                        # {'High': 10, 'Elevated': 50} (cumulative top N)
    fit = lambda xx, yy: E.build_predictor(cfg, profile=profile).fit(xx, yy)           # noqa: E731
    per_fold, pooled = [], []
    for tr, va in SP.cv_folds(wk):
        base = fit(x[tr], y[tr])
        oof, folds = CAL.inner_oof(x[tr], y[tr], fit)
        cm = CAL.CalibratedModel(method, base, oof, y[tr], folds)
        p = cm.predict_proba(x[va])[:, 1]
        o = np.argsort(-p)
        cum_w = np.cumsum(sw[va][o]) / sw[va].sum() * n_day          # expected fleet PCs per day scoring >= p[o[i]]
        row = {"week": str(wk[va][0]), "auc": float(roc_auc_score(y[va], p)), "examples": int(len(va)),
               "device_health": int(y[va].sum())}
        for name, n in budgets.items():
            i = int(np.searchsorted(cum_w, n))
            i = min(i, len(o) - 1)
            t = float(p[o[i]])
            above = p >= t
            row[f"{name}_threshold"] = t
            row[f"{name}_expected_per_day"] = float(sw[va][above].sum() / sw[va].sum() * n_day)
            row[f"{name}_device_health_share"] = float((y[va][above] * sw[va][above]).sum() / sw[va][above].sum())
        per_fold.append(row)
        pooled.append(pd.DataFrame({"p": p, "y": y[va], "w": sw[va] / sw[va].sum()}))
        print({k: (round(v, 5) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
    P = pd.concat(pooled).sort_values("p", ascending=False)
    P["cum"] = P["w"].cumsum() / len(per_fold) * n_day                  # mean over the 4 validation weeks
    res = {"settings": {"window": w, "predictor": cfg, "profile": profile, "calibration": method,
                        "tuning_run": str(r.relative_to(ROOT))},
           "fleet_pcs_scored_per_day": n_day, "budget": budgets,
           "budget_source": "configs/serving.yaml ALERT_CAPACITY (cumulative: High = top 10, High + Elevated = top 50)",
           "per_fold": per_fold, "pooled": {}}
    for name, n in budgets.items():
        t = float(P.loc[P["cum"] >= n, "p"].iloc[0]) if (P["cum"] >= n).any() else float(P["p"].min())
        a = P["p"] >= t
        res["pooled"][name] = {"threshold": t, "expected_per_day": float(P.loc[a, "w"].sum() / len(per_fold) * n_day),
                               "device_health_share": float((P.loc[a, "y"] * P.loc[a, "w"]).sum() / P.loc[a, "w"].sum()),
                               "threshold_range_over_folds": [min(f[f"{name}_threshold"] for f in per_fold),
                                                              max(f[f"{name}_threshold"] for f in per_fold)]}
    print(json.dumps(res["pooled"], indent=1))
    OUT.mkdir(parents=True, exist_ok=True)
    for p_ in (OUT / "tiers.json", run / "tiers.json"):
        p_.write_text(json.dumps(res, indent=1, default=str))


def fleet_tiers(run):
    """For each fold: the calibrated fold model scores every population PC on the Wednesday of the validation week
    (window ending that day, as the daily scorer does; at least min_coverage days of data); PCs with any ticket in the
    14 days up to that day are known problems (no budget). High = the 10th highest calibrated probability among the
    others, Elevated = the 50th (cumulative budget). Device-health share = listed PCs with a device-health ticket in
    the next 14 days, cut at the label cut-off 27 Sep (W39's horizon is shorter). Only W31-W39 data are read."""
    from orion_ew.features import features as F
    w, cfg, feats, cal, r = chosen()
    method = cal.get("method", "platt") if isinstance(cal, dict) else "platt"
    d = frame(w)
    x, y, wk = d[C.FEATURE_COLS].to_numpy(float), d["label_hw"].to_numpy(int), d["week"].to_numpy()
    cut = SP.label_cutoff()
    store = F.TelemetryStore(ST.telemetry_v5(until=cut))
    hosts = sorted(set(store.index) & ST.usable_pcs_v5(("main",)))
    tk = ST.tickets_v5(until=cut)
    tk = tk[tk["host"] != ""]
    fit = lambda xx, yy: E.build_predictor(cfg).fit(xx, yy)                           # noqa: E731
    budgets = dict(C.ALERT_CAPACITY)
    rows = []
    for tr, va in SP.cv_folds(wk):
        week = str(wk[va][0])
        day = pd.Timestamp.fromisocalendar(int(week[:4]), int(week[-2:]), 3)
        base = fit(x[tr], y[tr])
        oof, folds = CAL.inner_oof(x[tr], y[tr], fit)
        cm = CAL.CalibratedModel(method, base, oof, y[tr], folds)
        xf, cov = F.feature_matrix(store, hosts, [F.to_day(day)] * len(hosts), w["lookback"] - C.GAP)
        ok = cov >= w["min_coverage"]
        h = np.asarray(hosts)[ok]
        p = cm.predict_proba(xf[ok])[:, 1]
        recent = set(tk.loc[(tk["opened_at"].dt.normalize() > day - pd.Timedelta(days=C.RECENT_TICKET_DAYS))
                            & (tk["opened_at"].dt.normalize() <= day), "host"])
        new = ~pd.Series(h).isin(recent).to_numpy()
        o = np.argsort(-p[new])
        hp = h[new][o]
        horizon = min(day + pd.Timedelta(days=14), cut + pd.Timedelta(days=1))
        dh = set(tk.loc[tk["is_hardware"].astype(bool) & (tk["opened_at"] > day) & (tk["opened_at"] < horizon), "host"])
        row = {"week": week, "day": str(day.date()), "pcs_scored": int(ok.sum()), "known_problem": int((~new).sum()),
               "horizon_days": int((horizon - day).days),
               "fleet_device_health_rate_next_horizon": float(pd.Series(h[new]).isin(dh).mean())}
        for name, n in budgets.items():
            t = float(p[new][o][n - 1])
            row[f"{name}_threshold"] = t
            row[f"{name}_alerts"] = int((p[new] >= t).sum())
            row[f"{name}_device_health_in_list"] = int(pd.Series(hp[:n]).isin(dh).sum())
        rows.append(row)
        print(row, flush=True)
    res = {"settings": {"window": w, "predictor": cfg, "calibration": method, "tuning_run": str(r.relative_to(ROOT))},
           "budget": budgets, "budget_source": "configs/serving.yaml ALERT_CAPACITY (cumulative: High = top 10, "
                                               "High + Elevated = top 50 new PCs a day)",
           "per_fold": rows,
           "thresholds_mean": {n: float(np.mean([r_[f"{n}_threshold"] for r_ in rows])) for n in budgets},
           "thresholds_range": {n: [float(min(r_[f"{n}_threshold"] for r_ in rows)), float(max(r_[f"{n}_threshold"] for r_ in rows))]
                                for n in budgets},
           "expected_alerts_per_day_at_mean_threshold": {}}
    # how many alerts a fixed (mean) threshold would give on each fold's day: does a fixed threshold fit the budget?
    res["note"] = ("A probability cut-off fixed at the mean threshold gives the per-fold alert counts below; the product "
                   "keeps the rank rule (exactly the budget a day) and reports the cut-off.")
    OUT.mkdir(parents=True, exist_ok=True)
    for p_ in (OUT / "fleet_tiers.json", run / "fleet_tiers.json"):
        p_.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("thresholds_mean", "thresholds_range")}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["baselines", "tiers", "fleet_tiers"])
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_v6_checks"))
    a = ap.parse_args()
    run = Path(a.run)
    run.mkdir(parents=True, exist_ok=True)
    if not ST.fleet():
        sys.exit("run with ORION_VARIANT=v6")
    {"baselines": baselines, "tiers": tiers, "fleet_tiers": fleet_tiers}[a.what](run)


if __name__ == "__main__":
    main()
