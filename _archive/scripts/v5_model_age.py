#!/usr/bin/env python3
"""Model age (step 2 of 23 Oct): how ROC-AUC falls with the weeks between the end of training and the scored week,
on the development weeks only (W35-W39; never W40-W43), with the chosen v5 settings; plus the saved v4 model on the
same weeks, the inputs whose distribution moved most from W35-W37 to W38-W39, and the share of device-health examples
from PCs pulled only because they had new tickets (new_pcs / text_pcs).

  python3 scripts/v5_model_age.py [--run DIR]

Writes reports/v5/model_age/ (results.json, model_age.png) and the run folder.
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
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402

PLAN = [(["2026-W35", "2026-W36"], ["2026-W37", "2026-W38", "2026-W39"]),
        (["2026-W35", "2026-W36", "2026-W37"], ["2026-W38", "2026-W39"]),
        (["2026-W35", "2026-W36", "2026-W37", "2026-W38"], ["2026-W39"])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_model_age"))
    run = Path(ap.parse_args().run)
    run.mkdir(parents=True, exist_ok=True)
    out = ROOT / "reports" / "v5" / "model_age"
    out.mkdir(parents=True, exist_ok=True)
    t = json.loads((ROOT / "artifacts/v5/tuned_params.json").read_text())
    w, cfg = t["window"], t["predictor"]                      # tuned tree count (400), as in the tuning studies
    f, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=False, log=lambda *x: None)
    from v5_pull_artifacts import pull_kind
    f["pull"] = f["host"].map(pull_kind()).fillna("other")
    x, y, wk = f[C.FEATURE_COLS].to_numpy(float), f["label_hw"].to_numpy(int), f["week"].to_numpy()
    rows = []
    for tr_w, te_ws in PLAN:
        tr = np.isin(wk, tr_w)
        m = E.build_predictor(cfg).fit(x[tr], y[tr])
        for te_w in te_ws:
            te = wk == te_w
            gap = int(te_w[-2:]) - int(tr_w[-1][-2:])
            s = m.predict_proba(x[te])[:, 1]
            st = te & (f["pull"] == "store").to_numpy()
            rows.append({"train": "+".join(tr_w), "scored": te_w, "weeks_after_training": gap,
                         "auc": float(roc_auc_score(y[te], s)),
                         "auc_store_pcs": float(roc_auc_score(y[st], m.predict_proba(x[st])[:, 1])) if y[st].sum() else None,
                         "n": int(te.sum()), "device_health": int(y[te].sum())})
            print(rows[-1], flush=True)
    # the saved v4 model (trained on W35-W37 with v4 labels) on the same examples (its own 30-day window)
    v4 = joblib.load(ROOT / "models/v4/model.joblib")
    f4, _ = V5.build(lookback=30, min_coverage=3, include_test=False, log=lambda *x: None)
    f4["pull"] = f4["host"].map(pull_kind()).fillna("other")
    v4rows = []
    for wv in ["2026-W35", "2026-W36", "2026-W37", "2026-W38", "2026-W39"]:
        d = f4[f4["week"] == wv]
        s = v4["models"]["hw"].predict_proba(d[v4["feature_cols"]].to_numpy(float))[:, 1]
        st = (d["pull"] == "store").to_numpy()
        v4rows.append({"week": wv, "in_v4_training": wv <= "2026-W37", "auc": float(roc_auc_score(d["label_hw"], s)),
                       "auc_store_pcs": float(roc_auc_score(d["label_hw"].to_numpy()[st], s[st])),
                       "device_health": int(d["label_hw"].sum()),
                       "device_health_from_new_or_text_pulls": int(d.loc[d["pull"] == "new_or_text", "label_hw"].sum())})
    mix = (f.groupby("week").apply(lambda d: pd.Series({
        "device_health": int(d["label_hw"].sum()),
        "share_from_new_or_text_pulls": float((d.loc[d["label_hw"] == 1, "pull"] == "new_or_text").mean()),
        "examples_from_new_or_text_pulls": int((d["pull"] == "new_or_text").sum())}), include_groups=False)
           .reset_index().to_dict("records"))
    a, b = f[f["week"].isin(["2026-W35", "2026-W36", "2026-W37"])], f[f["week"].isin(["2026-W38", "2026-W39"])]
    psi = EV.psi_table(a[C.FEATURE_COLS], b[C.FEATURE_COLS], C.FEATURE_COLS)
    psi = psi.sort_values("psi", ascending=False).head(10)
    res = {"settings": {"window": w, "predictor": cfg}, "rows": rows, "v4_saved_model": v4rows, "week_mix": mix,
           "top10_drift_W35_W37_to_W38_W39": psi.to_dict("records")}
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    (run / "model_age.json").write_text(json.dumps(res, indent=1, default=str))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    r = pd.DataFrame(rows)
    for tr_name, g in r.groupby("train"):
        ax[0].plot(g["weeks_after_training"], g["auc"], marker="o", label=f"train {tr_name.replace('2026-', '')}")
    ax[0].set_xlabel("weeks between end of training and scored week")
    ax[0].set_ylabel("ROC-AUC (device health)")
    ax[0].set_title("v5 settings, forward folds (W35-W39 only)")
    ax[0].set_xticks([1, 2, 3])
    ax[0].legend(fontsize=8)
    v = pd.DataFrame(v4rows)
    ax[1].plot(v["week"].str[-3:], v["auc"], marker="o", label="saved v4 model, all PCs")
    ax[1].plot(v["week"].str[-3:], v["auc_store_pcs"], marker="s", label="saved v4 model, store PCs")
    ax[1].axvline(2.5, color="grey", ls=":")
    ax[1].text(2.6, ax[1].get_ylim()[0] + 0.01, "after v4 training", fontsize=8, color="grey")
    ax[1].set_title("saved v4 model (trained W35-W37)")
    ax[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "model_age.png", dpi=130)
    print("v4:", v4rows)
    print("mix:", mix)
    print("drift:", psi[["feature", "psi"]].round(3).to_dict("records") if "feature" in psi else psi.head(10))


if __name__ == "__main__":
    main()
