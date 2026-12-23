#!/usr/bin/env python3
"""v5.1 checks (Prompt 8d, 23 Oct): store-PC population only (ORION_VARIANT=v5.1, the default in configs/splits.yaml).

  python3 scripts/v5_1_checks.py folds [--run DIR]          # step 6: serving decision on the 4 clean forward folds
  python3 scripts/v5_1_checks.py short_history [--run DIR]  # step 10: history cut to 7 / 14 / 21 days

folds: ROC-AUC on each forward fold (device health; examples of splits.cv_folds, development weeks W35-W39 only) for
  * v4 settings retrained on the clean folds (Random Forest depth 10, sqrt, leaf 5, balanced; window 30/3; 135 inputs),
  * v5 settings retrained on the clean folds (Extra Trees leaf 5, balanced; window 30/7; 135 inputs),
  * the v5.1 settings (artifacts/v5.1/tuned_params.json + addons.json: window, predictor, kept input groups).
  Tuning tree count (400) for all three. Serve v5.1 only if its fold mean beats the v4 settings' fold mean.
  Writes reports/v5.1/serving_decision.json.
short_history: the store-PC locked-test examples (W40-W41, known problems left out, as the locked-test stage), inputs
  recomputed from only the last 7, 14 or 21 days of data before each window end (the 3-day gap kept), scored with the
  frozen v5.1 model; examples with fewer than 7 days of data in the cut window get 'not enough data yet' (no score).
  Reports ROC-AUC and the mean score (all, device health, others) by history length next to the full window, on the
  same examples. Analysis of the already-scored test (the locked-test stage opened it once); nothing is tuned on it.
  Writes reports/v5.1/short_history.json.
v52 (step 11; run with ORION_VARIANT=v5 so new_pcs / text_pcs are loaded): v5.1's settings (not retuned), training
  rows from every pull plus a short-history copy of every healthy store-PC training example cut to 7, 14 and 21 days
  (at least 7 days of data). Pull check (new_or_text negatives vs store negatives, the quick check model of
  build_splits) before and after adding the copies; clean fold mean = the 4 forward folds validated on store-PC rows
  only, with v5.1 (store-PC training rows) on the same validation rows. Keep v5.2 only if the pull check falls to 0.55 or
  below and its clean fold mean is at least v5.1's. Writes reports/v5.1/v5.2.json.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.models import model as M  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

OUT = SP.outputs()
V4_SET = {"window": {"lookback": 30, "min_coverage": 3},
          "predictor": {"algorithm": "Random Forest", "params": {**C.PREDICTOR["params"], "clf__n_estimators": 400}}}
V5_SET = {"window": {"lookback": 30, "min_coverage": 7},
          "predictor": {"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced", "clf__max_depth": None,
                                                               "clf__min_samples_leaf": 5, "clf__n_estimators": 400}}}
HISTORY = (7, 14, 21)
MIN_DAYS = 7


def settings51():
    """v5.1's chosen settings: artifacts/v5.1/tuned_params.json, or (while tuning is still running) the decisions of
    the finished window / predictor / onset / profile studies in the latest v5.1 tuning run; plus addons.json."""
    o = SP.outputs("v5.1")
    a = json.loads((o["tuned_params"].parent / "addons.json").read_text())
    if o["tuned_params"].exists():
        return json.loads(o["tuned_params"].read_text()), a
    r = sorted((o["tuning"] / "runs").glob("*"))[-1]
    rj = lambda n: json.loads((r / f"{n}_results.json").read_text())["decision"]      # noqa: E731
    return {"window": rj("1_windows"), "predictor": rj("2_predictor"),
            "features": {**rj("10_profile"), **rj("9_onset")}, "from_tuning_run": str(r.relative_to(ROOT))}, a


def fold_aucs(frame, cols, cfg, profile=False):
    d, _ = M.target_frame(frame[frame["role"] == "train"], "hw")
    d = d.reset_index(drop=True)
    SP.check_population(d, "v5_1_checks.folds")
    x, y = d[cols].to_numpy(float), d["label_hw"].to_numpy(int)
    out = []
    for tr, va in SP.cv_folds(d["week"].to_numpy()):
        m = E.build_predictor(cfg, profile=profile).fit(x[tr], y[tr])
        out.append(float(roc_auc_score(y[va], m.predict_proba(x[va])[:, 1])))
    return {"fold_aucs": out, "mean": float(np.mean(out)), "rows": int(len(d)), "device_health": int(y.sum())}


def folds(run):
    import v5_production as VP
    res = {"population": SP.population(), "variant": SP.VARIANT}
    for name, s in (("v4 settings", V4_SET), ("v5 settings", V5_SET)):
        w = s["window"]
        f, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=False, log=lambda *x: None)
        res[name] = {**s, **fold_aucs(f, C.FEATURE_COLS, s["predictor"])}
        print(name, res[name]["fold_aucs"], round(res[name]["mean"], 4), flush=True)
    t, a = settings51()
    f, cols, _ = VP.examples(t, a, include_test=False)
    profile = bool(t.get("features", {}).get("profile"))
    res["v5.1 settings"] = {"window": t["window"], "predictor": t["predictor"], "kept_groups": a.get("kept_groups", []),
                            "combined_model": bool(a.get("combined_model")),
                            **fold_aucs(f, cols, t["predictor"], profile)}
    print("v5.1 settings", res["v5.1 settings"]["fold_aucs"], round(res["v5.1 settings"]["mean"], 4), flush=True)
    serve = res["v5.1 settings"]["mean"] > res["v4 settings"]["mean"]
    res["decision"] = {"serve": "v5.1" if serve else "v4",
                       "rule": "serve v5.1 if its clean fold mean beats the v4 settings retrained on the same clean "
                               "folds; decided on the folds, not on the test",
                       "margin": res["v5.1 settings"]["mean"] - res["v4 settings"]["mean"]}
    OUT["reports"].mkdir(parents=True, exist_ok=True)
    for p in (OUT["reports"] / "serving_decision.json", run / "serving_decision.json"):
        p.write_text(json.dumps(res, indent=1, default=str))
    print(res["decision"])


def short_history(run):
    import v5_production as VP
    bundle, mdir = VP.current_model()
    t, a = bundle["settings"], bundle["addons"]
    frame, cols, _ = VP.examples(t, a, include_test=True)
    ev = frame[(frame["role"] == "test") & ~frame["known_problem"]].reset_index(drop=True)
    SP.check_population(ev, "v5_1_checks.short_history")
    ev = ev[ev["pull"] == "store"].reset_index(drop=True)
    y = ev["label_hw"].to_numpy(int)
    full = bundle["model"].predict_proba(ev[cols].to_numpy(float))[:, 1]
    store = F.TelemetryStore(ST.telemetry_v5(until=None, pools=("main",)))
    ends = [F.to_day(r) - C.GAP for r in ev["ref_date"]]

    def summary(s, ok):
        yy, ss = y[ok], s[ok]
        return {"scored": int(ok.sum()), "device_health": int(yy.sum()),
                "roc_auc": float(roc_auc_score(yy, ss)) if 0 < yy.sum() < len(yy) else None,
                "mean_score": float(ss.mean()), "mean_score_device_health": float(ss[yy == 1].mean()),
                "mean_score_others": float(ss[yy == 0].mean()),
                "share_above_full_window_p90": float((ss >= np.quantile(full, 0.9)).mean())}

    res = {"model_folder": VP.rel(mdir), "examples": int(len(ev)), "device_health": int(y.sum()),
           "rule": f"fewer than {MIN_DAYS} days of data in the cut window -> 'not enough data yet' (no score)",
           "note": "telemetry inputs (135) recomputed from the cut window; extra input groups, if any, left as built",
           "full window": {"days": t["window"]["lookback"] - C.GAP, **summary(full, np.ones(len(y), bool))},
           "by_history": {}}
    for h in HISTORY:
        x, cov = F.feature_matrix(store, ev["host"].tolist(), ends, h)
        cut = ev.copy()
        cut[C.FEATURE_COLS] = x
        ok = cov >= MIN_DAYS
        s = np.full(len(ev), np.nan)
        s[ok] = bundle["model"].predict_proba(cut.loc[ok, cols].to_numpy(float))[:, 1]
        r = {**summary(s, ok), "not_enough_data_yet": int((~ok).sum()),
             "not_enough_data_yet_device_health": int(y[~ok].sum()),
             "full_window_on_same_examples": summary(full, ok)}
        if ok.sum() and 0 < y[ok].sum() < ok.sum():
            dl = EV.delong_test(y[ok], s[ok], full[ok])
            r["delong_cut_vs_full_p"] = dl.get("p_value", dl.get("p"))
        r["mean_score_change_vs_full"] = float(np.mean(s[ok] - full[ok]))
        res["by_history"][f"{h} days"] = r
        print(h, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                  if k != "full_window_on_same_examples"}, flush=True)
    OUT["reports"].mkdir(parents=True, exist_ok=True)
    for p in (OUT["reports"] / "short_history.json", run / "short_history.json"):
        p.write_text(json.dumps(res, indent=1, default=str))


def v52(run):
    from build_splits import pull_check
    if SP.population() != "all":
        sys.exit("run v52 with ORION_VARIANT=v5 (it needs the new_pcs / text_pcs PCs)")
    o51 = SP.outputs("v5.1")
    t, a = settings51()
    w, cfg = t["window"], t["predictor"]
    f, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=False, log=lambda *x: None)
    d, _ = M.target_frame(f[f["role"] == "train"], "hw")
    d = d.reset_index(drop=True).assign(copy_days=0)
    store = F.TelemetryStore(ST.telemetry_v5(until=SP.label_cutoff(), pools=("main",)))
    healthy = d[(d["pull"] == "store") & (d["label_any"] == 0)]
    ends = [F.to_day(r) - C.GAP for r in healthy["ref_date"]]
    copies = []
    for h in HISTORY:
        x, cov = F.feature_matrix(store, healthy["host"].tolist(), ends, h)
        c = healthy.copy()
        c[C.FEATURE_COLS] = x
        copies.append(c[cov >= MIN_DAYS].assign(copy_days=h))
    cp = pd.concat(copies, ignore_index=True)
    neg = d[d["label_hw"] == 0]
    res = {"settings": {"window": w, "predictor": cfg, "kept_groups_ignored": a.get("kept_groups", [])},
           "rows": {k: int(v) for k, v in d["pull"].value_counts().items()}, "short_copies": int(len(cp)),
           "short_copies_by_days": {int(k): int(v) for k, v in cp["copy_days"].value_counts().sort_index().items()}}
    res["pull_check_before"] = pull_check(neg[neg["pull"] == "new_or_text"], neg[neg["pull"] == "store"])
    res["pull_check_after"] = pull_check(neg[neg["pull"] == "new_or_text"],
                                         pd.concat([neg[neg["pull"] == "store"], cp]))
    print("pull check before / after:", res["pull_check_before"]["roc_auc_out_of_fold"],
          res["pull_check_after"]["roc_auc_out_of_fold"], flush=True)
    wk = d["week"].to_numpy()
    st = (d["pull"] == "store").to_numpy()
    x, y = d[C.FEATURE_COLS].to_numpy(float), d["label_hw"].to_numpy(int)
    xc, yc, wc = cp[C.FEATURE_COLS].to_numpy(float), cp["label_hw"].to_numpy(int), cp["week"].to_numpy()
    a52, a51 = [], []
    for tr, va in SP.cv_folds(wk):
        va = va[st[va]]                                                      # clean validation rows: store PCs
        tw = np.unique(wk[tr])
        cm = np.isin(wc, tw)
        m52 = E.build_predictor(cfg).fit(np.vstack([x[tr], xc[cm]]), np.r_[y[tr], yc[cm]])
        m51 = E.build_predictor(cfg).fit(x[tr[st[tr]]], y[tr[st[tr]]])
        a52.append(float(roc_auc_score(y[va], m52.predict_proba(x[va])[:, 1])))
        a51.append(float(roc_auc_score(y[va], m51.predict_proba(x[va])[:, 1])))
        print("fold", tw[-1], round(a52[-1], 4), round(a51[-1], 4), flush=True)
    res["clean_folds"] = {"v5.2": a52, "v5.1": a51, "v5.2_mean": float(np.mean(a52)), "v5.1_mean": float(np.mean(a51))}
    keep = res["pull_check_after"]["roc_auc_out_of_fold"] <= 0.55 and np.mean(a52) >= np.mean(a51)
    res["decision"] = {"keep_v5.2": bool(keep), "rule": "pull check after <= 0.55 and clean fold mean >= v5.1's"}
    for p_ in (o51["reports"] / "v5.2.json", run / "v5.2.json"):
        p_.parent.mkdir(parents=True, exist_ok=True)
        p_.write_text(json.dumps(res, indent=1, default=str))
    print(res["clean_folds"], res["decision"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["folds", "short_history", "v52"])
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_v5.1_checks"))
    a = ap.parse_args()
    run = Path(a.run)
    run.mkdir(parents=True, exist_ok=True)
    {"folds": folds, "short_history": short_history, "v52": v52}[a.what](run)


if __name__ == "__main__":
    main()
