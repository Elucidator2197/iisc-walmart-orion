#!/usr/bin/env python3
"""v5.3 checks (24 Oct prompt, run 23 Oct): store PCs only (ORION_VARIANT=v5.1 population). Choices on the forward folds.

  python3 scripts/v5_3_checks.py pullcheck      [--run DIR]   # step 2: which inputs give the store sub-pull away
  python3 scripts/v5_3_checks.py within_pull    [--run DIR]   # step 3: fold AUC inside the ticket-PC pull
  python3 scripts/v5_3_checks.py windows        [--run DIR]   # step 4: window contest, Extra Trees and Random Forest
  python3 scripts/v5_3_checks.py addon          [--run DIR]   # step 5: unused columns in every store pull, one group

pullcheck: training examples W35-W39, device-health negatives only (label_hw == 0), store sub-pull of each PC
  (sep_incident_pull, sep_controls, option_a_topup, option_a). Quick check model (Hist Gradient Boosting, 5-fold CV),
  pairwise ROC-AUC of telling two sub-pulls apart on the 135 inputs, and per reading the drop in AUC when its 9
  summaries are permuted together. Collection diagnostics per reading: share of examples with the reading missing for
  the whole window, per sub-pull, and the reading's days of data. Run three times: as built; with whole-window-missing
  readings filled from random donors (models.estimators.MissingAsMissing); and that plus cpu_queue / mem_pressure left
  out. Writes reports/v5.3/pull_check.json.
within_pull: the ticket-PC pull = PCs whose store sub-pull is sep_incident_pull (pulled for their September tickets);
  also option_a_topup (ticket devices missing from option_a; the other pull selected only by tickets).
  Device-health examples against examples with other tickets (label_any == 1, label_hw == 0) inside that pull, where
  knowing the pull cannot help. Fold ROC-AUC for the given settings, the PC-model baseline and v4's settings.
windows: lookback 14 / 30 / 45 x minimum days 3 / 7, Extra Trees (v5.1's settings) and Random Forest (v4's), 135
  inputs, with and without the missing-as-missing fix; the 4 forward folds on store PCs.
addon: country, device_role_type, domain (device_daily_detail; the only unused Orion columns with values in every
  store pull and week, docs/DATA_CATALOG.md) as one group of category codes, latest value on or before the window end;
  +0.02 rule, has-data rules and the gain with the sub-pull known (scripts/v5_addon_contests.py).
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

OUT = ROOT / "reports" / "v5.3"
PAIRS = (("option_a_topup", "sep_incident_pull"), ("option_a", "sep_controls"), ("option_a_topup", "sep_controls"),
         ("option_a", "sep_incident_pull"), ("option_a", "option_a_topup"), ("sep_controls", "sep_incident_pull"))
COLLECTION = ("cpu_queue", "mem_pressure")
V4_CFG = {"algorithm": "Random Forest", "params": {**C.PREDICTOR["params"], "clf__n_estimators": 400}}


def subpull():
    import v5_addon_contests as A
    return A.store_subpull()


def blocks():
    n = len(C.STATS)
    return {m: list(range(i * n, (i + 1) * n)) for i, m in enumerate(C.METRICS)}


def donor_fill(x, seed=C.RANDOM_STATE):
    w = E.MissingAsMissing(None)
    w.donors_ = [x[~np.isnan(x[:, b]).all(axis=1)][:, b] for b in w.blocks()]
    return w._fill(x, np.random.default_rng(seed))


def pair_check(x, y, cols_blocks, seed=0):
    """5-fold CV ROC-AUC and per-block permutation drop (computed on the held-out folds)."""
    oof = np.zeros(len(y))
    drops = {k: 0.0 for k in cols_blocks}
    rng = np.random.default_rng(seed)
    for tr, va in StratifiedKFold(5, shuffle=True, random_state=seed).split(x, y):
        m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, random_state=seed).fit(x[tr], y[tr])
        oof[va] = m.predict_proba(x[va])[:, 1]
        base = roc_auc_score(y[va], oof[va])
        for k, b in cols_blocks.items():
            xp = x[va].copy()
            xp[:, b] = xp[rng.permutation(len(va))][:, b]
            drops[k] += (base - roc_auc_score(y[va], m.predict_proba(xp)[:, 1])) / 5
    return float(roc_auc_score(y, oof)), drops


def pullcheck(run):
    f, _ = V5.build(lookback=30, min_coverage=3, include_test=False, log=lambda *x: None)
    f = f[f["label_hw"] == 0].reset_index(drop=True)
    f["sub"] = f["host"].map(subpull()).fillna("other")
    x0 = f[C.FEATURE_COLS].to_numpy(float)
    bl = blocks()
    diag = {}
    for m, b in bl.items():
        miss = pd.Series(np.isnan(x0[:, b]).all(axis=1)).groupby(f["sub"].to_numpy()).mean()
        diag[m] = {"missing_whole_window_by_subpull": miss.round(3).to_dict(),
                   "spread": round(float(miss.max() - miss.min()), 3)}
    res = {"examples": int(len(f)), "by_subpull": f["sub"].value_counts().to_dict(), "collection_diagnostics": diag,
           "variants": {}}
    keep_all = list(range(len(C.FEATURE_COLS)))
    drop_cols = [i for m in COLLECTION for i in bl[m]]
    for name, x, cols in (("as built", x0, keep_all), ("missing as missing", donor_fill(x0), keep_all),
                          ("missing as missing, cpu_queue and mem_pressure left out", donor_fill(x0),
                           [i for i in keep_all if i not in drop_cols])):
        cb = {m: [cols.index(i) for i in b if i in cols] for m, b in bl.items()}
        cb = {m: b for m, b in cb.items() if b}
        v = {}
        for a, b in PAIRS:
            sel = f["sub"].isin([a, b]).to_numpy()
            auc, drops = pair_check(x[sel][:, cols], (f.loc[sel, "sub"] == a).to_numpy(int), cb)
            v[f"{a} vs {b}"] = {"auc": round(auc, 4),
                                "top5_readings": sorted(((k, round(d, 4)) for k, d in drops.items()), key=lambda t: -t[1])[:5]}
            print(name, a, "vs", b, round(auc, 4), v[f"{a} vs {b}"]["top5_readings"][:3], flush=True)
        v["mean_auc"] = round(float(np.mean([v[k]["auc"] for k in v])), 4)
        res["variants"][name] = v
    OUT.mkdir(parents=True, exist_ok=True)
    for p in (OUT / "pull_check.json", run / "pull_check.json"):
        p.write_text(json.dumps(res, indent=1, default=str))


# ------------------------------------------------------------------------------------------------ step 3 and 4 helpers
def fold_eval(f, cols, cfg, rows=None):
    """Forward-fold ROC-AUC, training on all store rows of the earlier weeks, validating on `rows` (default: all) of
    the validation week; also the PC-model baseline on the same validation rows."""
    from orion_ew.models import model as M
    d, _ = M.target_frame(f[f["role"] == "train"], "hw")
    d = d.reset_index(drop=True)
    SP.check_population(d, "v5_3_checks")
    x, y, wk = d[cols].to_numpy(float), d["label_hw"].to_numpy(int), d["week"].to_numpy()
    sel = np.ones(len(d), bool) if rows is None else rows(d)
    out, base = [], []
    for tr, va in SP.cv_folds(wk):
        va = va[sel[va]]
        m = E.build_predictor(cfg).fit(x[tr], y[tr])
        out.append(float(roc_auc_score(y[va], m.predict_proba(x[va])[:, 1])) if 0 < y[va].sum() < len(va) else np.nan)
        p0 = y[tr].mean()
        g = d.iloc[tr].groupby("profile_model")["label_hw"].agg(["sum", "count"])
        sm = (g["sum"] + 20 * p0) / (g["count"] + 20)
        r = d.iloc[va]["profile_model"].map(sm).fillna(p0).to_numpy()
        base.append(float(roc_auc_score(y[va], r)) if 0 < y[va].sum() < len(va) else np.nan)
    return {"fold_aucs": out, "mean": float(np.nanmean(out)), "baseline_fold_aucs": base,
            "baseline_mean": float(np.nanmean(base)), "validation_rows": int(sum(sel[va].sum() for _, va in SP.cv_folds(wk))),
            "validation_device_health": int(sum(y[va][sel[va]].sum() for _, va in SP.cv_folds(wk)))}


def ticket_pc_rows(pull="sep_incident_pull"):
    def rows(d):
        sub = d["host"].map(subpull()).fillna("other")
        return ((sub == pull) & (d["label_any"] == 1)).to_numpy()
    return rows


def within_pull(run, cfgs=None):
    t51 = json.loads((ROOT / "artifacts/v5.1/tuned_params.json").read_text())
    cfgs = cfgs or {"v5.1 settings": (t51["window"], t51["predictor"]), "v4 settings": ({"lookback": 30, "min_coverage": 3}, V4_CFG)}
    extra = OUT / "chosen.json"
    if extra.exists():
        ch = json.loads(extra.read_text())
        cfgs["v5.3 settings"] = (ch["window"], ch["predictor"])
    res = {"definition": "inside the ticket-PC pull (sep_incident_pull PCs): device-health examples vs examples with "
                         "other tickets; trained on all store rows of the earlier weeks"}
    for name, (w, cfg) in cfgs.items():
        f, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=False, log=lambda *x: None)
        res[name] = {"window": w, "predictor": cfg,
                     "inside ticket-PC pull": fold_eval(f, C.FEATURE_COLS, cfg, ticket_pc_rows("sep_incident_pull")),
                     "inside option_a_topup (also ticket-selected)": fold_eval(f, C.FEATURE_COLS, cfg,
                                                                              ticket_pc_rows("option_a_topup")),
                     "all store PCs": fold_eval(f, C.FEATURE_COLS, cfg)}
        r = res[name]
        print(name, "topup", round(r["inside option_a_topup (also ticket-selected)"]["mean"], 4), flush=True)
        print(name, "inside", [round(a, 4) for a in r["inside ticket-PC pull"]["fold_aucs"]],
              round(r["inside ticket-PC pull"]["mean"], 4), "baseline", round(r["inside ticket-PC pull"]["baseline_mean"], 4),
              "| all", round(r["all store PCs"]["mean"], 4), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for p in (OUT / "within_pull_folds.json", run / "within_pull_folds.json"):
        p.write_text(json.dumps(res, indent=1, default=str))


def windows(run):
    et = json.loads((ROOT / "artifacts/v5.1/tuned_params.json").read_text())["predictor"]
    res = {"rows": []}
    for lb in (14, 30, 45):
        for mc in (3, 7):
            f, _ = V5.build(lookback=lb, min_coverage=mc, include_test=False, log=lambda *x: None)
            for alg, cfg in (("Extra Trees", et), ("Random Forest", V4_CFG)):
                for miss in (False, True):
                    c = {**cfg, **({"missing": "donor"} if miss else {})}
                    r = fold_eval(f, C.FEATURE_COLS, c)
                    row = {"lookback": lb, "min_coverage": mc, "algorithm": alg, "missing_as_missing": miss,
                           "fold_aucs": r["fold_aucs"], "mean": r["mean"],
                           "rows": int((f["role"] == "train").sum()), "device_health": int(f.loc[f["role"] == "train", "label_hw"].sum())}
                    res["rows"].append(row)
                    print(lb, mc, alg, miss, [round(a, 4) for a in r["fold_aucs"]], round(r["mean"], 4), flush=True)
    best = max(res["rows"], key=lambda r: r["mean"])
    res["best"] = best
    OUT.mkdir(parents=True, exist_ok=True)
    for p in (OUT / "windows.json", run / "windows.json"):
        p.write_text(json.dumps(res, indent=1, default=str))
    print("best", best)


ADDON_COLS = ("country", "device_role_type", "domain")


def addon(run):
    import duckdb
    import v5_addon_contests as A
    from orion_ew.features.groups import code
    t51 = json.loads((ROOT / "artifacts/v5.1/tuned_params.json").read_text())
    ch = json.loads((OUT / "chosen.json").read_text()) if (OUT / "chosen.json").exists() else None
    w, cfg = (ch["window"], ch["predictor"]) if ch else (t51["window"], t51["predictor"])
    f, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=False, log=lambda *x: None)
    f = f[f["role"] == "train"].reset_index(drop=True)
    keys = pd.DataFrame({"id": np.arange(len(f)), "pc_key": f["host"],
                         "end_date": pd.to_datetime(f["ref_date"]) - pd.Timedelta(days=C.GAP)})
    con = duckdb.connect()
    con.register("K", keys)
    sel = ", ".join(f"arg_max({c}, d.day) FILTER (WHERE {c} IS NOT NULL AND trim({c}) != '') AS {c}" for c in ADDON_COLS)
    g = con.execute(f"""SELECT K.id, {sel} FROM K JOIN (SELECT pc_key, TRY_CAST(day AS DATE) AS day, {', '.join(ADDON_COLS)}
          FROM '{C.DAILY / 'extra' / 'device_daily_detail'}/*.parquet') d ON d.pc_key = K.pc_key
        WHERE d.day <= K.end_date AND d.day > K.end_date - INTERVAL 30 DAY GROUP BY 1""").df().set_index("id").reindex(keys["id"])
    gcols = []
    for c in ADDON_COLS:
        f[f"site__{c}"] = code(g[c].tolist()).to_numpy()
        gcols.append(f"site__{c}")
    f["site__has_data"] = f[gcols].notna().any(axis=1).astype(int)
    y, wk = f["label_hw"].to_numpy(int), f["week"].to_numpy()
    sub = f["host"].map(subpull()).fillna("other").to_numpy()
    has = f["site__has_data"].to_numpy() == 1
    share, by_class, by_pull = (pd.Series(has).groupby(k).mean() for k in (wk, y, sub))
    unstable = bool(share.max() - share.min() > 0.20 or abs(by_class.get(1, 0) - by_class.get(0, 0)) > 0.20
                    or by_pull.max() - by_pull.min() > 0.20)
    rows = has if unstable else np.ones(len(f), bool)
    use = gcols + ([] if unstable else ["site__has_data"])
    base = list(C.FEATURE_COLS)
    b = A.fold_scores(f.loc[rows, base].to_numpy(float), y[rows], wk[rows], cfg, False)
    sc = A.fold_scores(f.loc[rows, base + use].to_numpy(float), y[rows], wk[rows], cfg, False)
    gains = [a - c for a, c in zip(sc, b)]
    adopt, mean, nb, rule = SP.addon_adopt(gains)
    res = {"columns": list(ADDON_COLS), "settings": {"window": w, "predictor": cfg}, "unstable": unstable,
           "coverage_by_week": share.round(3).to_dict(), "coverage_by_class": by_class.round(3).to_dict(),
           "coverage_by_store_pull": by_pull.round(3).to_dict(), "rows": int(rows.sum()),
           "baseline_fold_aucs": b, "with_group_fold_aucs": sc, "gains": gains, "mean_gain": mean, "better_weeks": nb,
           "passes_rule": adopt, "rule": rule,
           "distinct_values": {c: int(g[c].nunique()) for c in ADDON_COLS}}
    oh = pd.get_dummies(pd.Series(sub), prefix="pull").astype(float).to_numpy()
    xb = np.column_stack([f.loc[rows, base].to_numpy(float), oh[rows]])
    xg = np.column_stack([xb, f.loc[rows, use].to_numpy(float)])
    pb, ps = A.fold_scores(xb, y[rows], wk[rows], cfg, False), A.fold_scores(xg, y[rows], wk[rows], cfg, False)
    pg = [a - c for a, c in zip(ps, pb)]
    a2, m2, n2, _ = SP.addon_adopt(pg)
    res["pull_known"] = {"baseline_fold_aucs": pb, "with_group_fold_aucs": ps, "gains": pg, "mean_gain": m2,
                         "better_weeks": n2, "passes": a2}
    res["kept"] = bool(adopt and a2)
    print({k: v for k, v in res.items() if k not in ("baseline_fold_aucs", "with_group_fold_aucs")}, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for p_ in (OUT / "addon_unused_columns.json", run / "addon_unused_columns.json"):
        p_.write_text(json.dumps(res, indent=1, default=str))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["pullcheck", "within_pull", "windows", "addon"])
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_v5.3_checks"))
    a = ap.parse_args()
    run = Path(a.run)
    run.mkdir(parents=True, exist_ok=True)
    if SP.population() != "store":
        sys.exit("run with the v5.1 population (ORION_VARIANT=v5.1 or v5.3)")
    {"pullcheck": pullcheck, "within_pull": within_pull, "windows": windows, "addon": addon}[a.what](run)


if __name__ == "__main__":
    main()
