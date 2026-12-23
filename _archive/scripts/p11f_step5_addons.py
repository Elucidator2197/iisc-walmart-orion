#!/usr/bin/env python3
"""Prompt 11f step 5 (add-on recheck): do the input sets Prompt 11c kept still pass once two flaws are removed?

1. Labels. Prompt 11e's base frame - on which 11e chose 'top 25 extras' and 11c tested the driver / app names - takes its
   labels from data/examples_v6_11d2, i.e. WITH the caller link that Prompt 11c then dropped. The same rows with the
   caller-free labels of data/examples_v6 (identical rows; only labels differ) are the corrected frame.
2. Week of the driver / app presence flags. Prompt 11c's step 0e joins data/incoming/fleet_names/*_presence.parquet
   (a name present on ANY day of an ISO week) on the example's own week; the reference day lies in that week, so the
   flags can see up to 6 days after the window end (= reference day - 3), the ticket and its fix (a reinstalled app,
   an updated driver). The leak-free join uses the last ISO week that ends on or before the window end
   (the week of window end - 6 days).
Contests (Prompt 11e's harness: the 135 inputs + the extra inputs, v6 Random Forest, 4 forward folds, add-on rule):
  6a all drivers + apps top 100 presence flags: {caller labels, caller-free labels} x {same week, week before}.
  11e's 7C top 25 (no AD domain) selection: caller-free labels (11e's pool, selection on each fold's training weeks).
Writes runs/2026-10-24_11f/addon_recheck/*.json and results rows. W40-W43 are never read (presence weeks used: W31-W39).
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as E  # noqa: E402
import p11e_kept_checks as K  # noqa: E402
import p11f_common as P  # noqa: E402
from orion_ew.common import config as C  # noqa: E402

OUT = P.RUN / "addon_recheck"
OUT.mkdir(parents=True, exist_ok=True)
STUDY = "11f step 5 add-on recheck"
FLEET_NAMES = ROOT / "data/incoming/fleet_names"


def iso_week_of_day(days):
    d = pd.to_datetime(np.asarray(days, dtype="int64"), unit="D")
    iso = d.isocalendar()
    return (iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)).to_numpy()


def presence(f, kind, weeks, top_k=100):
    reg = pd.read_parquet(ROOT / "data/fleet/pcs.parquet", columns=["pc_key", "host"])
    h2k = dict(zip(reg["host"], reg["pc_key"]))
    pq = pd.read_parquet(FLEET_NAMES / f"{kind}_presence.parquet")
    pq = pq[pq["week"] <= "2026-W39"]
    pq["pc_key"] = pq["host"].map(h2k)
    pq = pq.dropna(subset=["pc_key"]).drop(columns=["host"]).drop_duplicates(["pc_key", "week"]).set_index(["pc_key", "week"])
    cols = [f"r{i}" for i in range(1, top_k + 1)]
    look = pd.DataFrame({"pc_key": f["host"].to_numpy(), "week": weeks}).set_index(["pc_key", "week"])
    j = look.join(pq[cols], how="left")
    return np.nan_to_num(j[cols].to_numpy(dtype=np.float32, na_value=0.0), nan=0.0), float((j[cols].notna().any(axis=1)).mean())


def main():
    tm = P.Timer("11f step 5 add-on recheck")
    f_c = pd.read_parquet(ROOT / "runs/2026-10-24_11e/base_frame.parquet")       # 11e base frame (caller labels)
    # pool of 11e (built from 11e's run folder, read-only) before the run folder is switched
    X, names, per_fold, G, U = K.pool(f_c)
    keep_nd = [i for i, n in enumerate(names) if "domain" not in n]
    X_nd = X[:, keep_nd]
    # caller-free labels: data/examples_v6 (same rows)
    v6 = pd.concat([pd.read_parquet(p, columns=["host", "week", "ref_date", "label_hw"]) for p in sorted((ROOT / "data/examples_v6").glob("*.parquet"))])
    v6["ref_date"] = pd.to_datetime(v6["ref_date"])
    m = f_c[["host", "week", "ref_date"]].merge(v6, on=["host", "week", "ref_date"], how="left")
    assert m["label_hw"].notna().all(), "rows of the 11e base frame missing from data/examples_v6"
    f_n = f_c.copy()
    f_n["label_hw"] = m["label_hw"].astype(int).to_numpy()
    info = {"rows": int(len(f_c)), "device_health_caller_labels": int(f_c["label_hw"].sum()),
            "device_health_caller_free": int(f_n["label_hw"].sum()),
            "rows_whose_label_differs": int((f_c["label_hw"].to_numpy() != f_n["label_hw"].to_numpy()).sum())}
    # switch the 11e harness to this run's folder (its caches and predictions stay apart from 11e's)
    E.RUN, E.PRED, E.PROMPT = OUT, OUT / "predictions", "11f"
    E.PRED.mkdir(exist_ok=True)
    E.POP = "uniform fleet (Prompt 11e base frame rows, W35-W39, 45/7)"
    same_wk = f_c["week"].to_numpy()
    safe_wk = iso_week_of_day(f_c["end_day"].to_numpy() - 6)
    res = {"info": info}
    x0 = f_c[C.FEATURE_COLS].to_numpy(float)
    for lab, fr in (("caller labels", f_c), ("caller-free labels", f_n)):
        base = E.fold_scores(fr, x0, f"baseline_135_{lab.replace(' ', '_')}", STUDY)
        res[f"baseline {lab}"] = base
        E.add_rows([E.row(STUDY, "baseline (135 inputs)", lab, r["fold"], "auc", r["auc"], "reference",
                          "runs/2026-10-24_11f/addon_recheck/addon_recheck.json") for r in base])
        for wk_name, wk in (("same week (as 11c)", same_wk), ("last full week before the window end", safe_wk)):
            d, cd = presence(fr, "drivers", wk)
            a, ca = presence(fr, "apps", wk)
            ex = np.column_stack([d, a])
            nm = f"6a_all_top100 | {lab} | {wk_name}"
            r = E.contest(fr, ex, E._safe(nm), STUDY, f"drivers + apps top 100 presence flags, {wk_name}, {lab}",
                          base=base, src="runs/2026-10-24_11f/addon_recheck/addon_recheck.json")
            r["coverage_drivers"], r["coverage_apps"] = cd, ca
            res[nm] = r
            P.log(f"{nm}: gains {[round(g, 4) for g in r['gains']]} mean {r['mean_gain']:+.4f} {r['better_folds']}/4 "
                  f"{'kept' if r['kept'] else 'not kept'}")
    # 11e's 7C top 25 without the domain on caller-free labels (selection by a forest on each fold's training rows)
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    for lab, fr in (("caller labels", f_c), ("caller-free labels", f_n)):
        y = fr["label_hw"].to_numpy(int)
        cache = {}

        def fn(tr, y=y, cache=cache):
            pf, _ = per_fold(tr)
            Xf = np.column_stack([X_nd, pf])
            k = int(tr.sum())
            if k not in cache:
                xx = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(np.column_stack([x0, Xf])[tr])
                rf = RandomForestClassifier(n_estimators=400, max_features="sqrt", min_samples_leaf=5, class_weight="balanced",
                                            n_jobs=-1, random_state=E.SEED).fit(xx, y[tr])
                cache[k] = np.argsort(-rf.feature_importances_[x0.shape[1]:])[:25]
            return Xf[:, cache[k]]
        # contest_folds uses E.baseline (cached per run folder): compute with this label's baseline instead
        base = res[f"baseline {lab}"]
        out, gains = [], []
        for (fold, tr, va), b in zip(E.folds(fr), base):
            ex = fn(tr)
            s = E.fit_predict(np.column_stack([x0, ex])[tr], y[tr], np.column_stack([x0, ex])[va])
            from sklearn.metrics import roc_auc_score
            auc = float(roc_auc_score(y[va], s))
            out.append({"fold": fold, "auc": auc})
            gains.append(auc - b["auc"])
        adopt, mean, nb, rule = E.SP.addon_adopt(gains)
        nm = f"7C_top25_no_domain | {lab}"
        res[nm] = {"with": out, "gains": gains, "mean_gain": mean, "better_folds": nb, "kept": bool(adopt)}
        E.add_rows([E.row(STUDY, "11e 7C top 25 extras without the AD domain", lab, o["fold"], "auc", o["auc"],
                          "kept" if adopt else "not kept", "runs/2026-10-24_11f/addon_recheck/addon_recheck.json") for o in out]
                   + [E.row(STUDY, "11e 7C top 25 extras without the AD domain", lab, "mean of 4 folds", "auc_gain", mean,
                            "kept" if adopt else "not kept", "runs/2026-10-24_11f/addon_recheck/addon_recheck.json")])
        P.log(f"{nm}: gains {[round(g, 4) for g in gains]} mean {mean:+.4f} {nb}/4 {'kept' if adopt else 'not kept'}")
    (OUT / "addon_recheck.json").write_text(json.dumps(res, indent=1, default=str))
    tm.done(info)


if __name__ == "__main__":
    main()
