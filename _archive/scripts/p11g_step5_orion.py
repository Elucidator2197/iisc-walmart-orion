#!/usr/bin/env python3
"""Prompt 11g step 5: Orion's own scores as baselines on R1's validation rows (W36-W39).

Each Orion model is read as of the prediction day: the latest prediction dated on or before the row's window end
(reference day - 3, the last day our inputs see) within the 7 days before it. Scores: stability and slowness
risk_score; storage (no score column): overall severity code, with the number of storage flags as tie-breaker
(severity x 10 + flags). Rows with no prediction in those 7 days are not scored by that model ('the weeks they cover').
Beside them: the hardware-model baseline (device-health rate of the PC's model in each fold's training rows, smoothed
towards the training rate with weight 20 - the v5 baseline) and our model (the final settings of steps 3-4,
seed-averaged scores of seeds 0-2). Per week and over the covered rows: ROC-AUC, average precision, precision in the top 50 / 100; the model
against the best Orion score with a paired DeLong test on the same rows.
Writes runs/2026-10-25_11g/step5_orion.json and results rows.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_addons_lib as AL  # noqa: E402
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402

STUDY = "11g step 5 Orion baselines"


def delong(y, s1, s2):
    """Paired DeLong test of two ROC-AUCs on the same rows: (auc1, auc2, z, p)."""
    y = np.asarray(y, int)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    m, n = len(pos), len(neg)

    def comps(s):
        from scipy.stats import rankdata
        allr = rankdata(np.r_[s[pos], s[neg]])
        rp, rn = rankdata(s[pos]), rankdata(s[neg])
        v10 = (allr[:m] - rp) / n
        v01 = 1 - (allr[m:] - rn) / m
        return v10.mean(), v10, v01
    a1, v10a, v01a = comps(np.asarray(s1, float))
    a2, v10b, v01b = comps(np.asarray(s2, float))
    s10 = np.cov(np.vstack([v10a, v10b]))
    s01 = np.cov(np.vstack([v01a, v01b]))
    var = (s10[0, 0] + s10[1, 1] - 2 * s10[0, 1]) / m + (s01[0, 0] + s01[1, 1] - 2 * s01[0, 1]) / n
    z = (a1 - a2) / np.sqrt(var) if var > 0 else np.nan
    return float(a1), float(a2), float(z), float(2 * (1 - norm.cdf(abs(z)))) if np.isfinite(z) else None


def ptop(y, s, k):
    o = np.argsort(-s, kind="mergesort")[:k]
    return float(y[o].mean())


def main():
    tm = G.Timer(STUDY)
    f, x, _ = R.build({}, "R1")
    val = f[f["week"].isin(R.VAL_WEEKS)].reset_index(drop=True)
    idm = AL.id_map()
    sc = {}
    for m, tab in (("stability", "stability_predictions"), ("slowness", "slowness_predictions"), ("storage", "storage_predictions")):
        cols = ["risk_score"] if m != "storage" else ["overall_severity", "flag_disk_low", "flag_smart_failure", "flag_disk_capacity_event",
                                                      "flag_disk_latency", "flag_slow_boot", "flag_disk_decline"]
        X, names = AL.window(val, "d3_predictions", tab, 6, cols=cols, group=m, id_map=idm, aggs=("last",))
        D = pd.DataFrame(X, columns=names)
        if m == "storage":
            flags = D[[c for c in names if c.startswith("storage__flag_")]].sum(axis=1, min_count=1)
            sev = D["storage__overall_severity__code"]
            sc[m] = (sev.fillna(0) * 10 + flags.fillna(0)).where(D["storage__days"] > 0)
        else:
            sc[m] = D[f"{m}__risk_score__last"].where(D[f"{m}__days"] > 0)
    # our model: the final settings (steps 3-4), seed-averaged
    fs = json.loads((G.RUN / "final_settings.json").read_text())
    d = R.PRED / fs["predictions"]["study"].replace(" ", "_")
    ps = [pd.read_parquet(d / f"{fs['predictions']['name']}__s{s}.parquet") for s in (0, 1, 2)]
    ours = ps[0][ps[0]["eval"] == "ref"].reset_index(drop=True)[["pc_key", "ref_date", "week", "label"]]
    ours["score"] = np.mean([p[p["eval"] == "ref"]["score"].to_numpy() for p in ps], axis=0)
    val = val.merge(ours.rename(columns={"pc_key": "host"}), on=["host", "ref_date", "week"], how="left")
    # hardware-model baseline per fold
    reg = R.registry().set_index("pc_key")["model"]
    f["hw_model"] = f["host"].map(reg).fillna("unknown")
    val["hw_model"] = val["host"].map(reg).fillna("unknown")
    hw = np.full(len(val), np.nan)
    for v in R.VAL_WEEKS:
        tr = f[(f["week"] < v)]
        prior = tr["label_hw"].mean()
        g = tr.groupby("hw_model")["label_hw"].agg(["sum", "count"])
        rate = (g["sum"] + 20 * prior) / (g["count"] + 20)
        mv = (val["week"] == v).to_numpy()
        hw[mv] = val.loc[mv, "hw_model"].map(rate).fillna(prior).to_numpy()
    val["hw_rate"] = hw
    for m in sc:
        val[f"orion_{m}"] = sc[m].to_numpy()
    res = {"coverage": {}, "per_week": {}, "pooled": {}, "delong": {}}
    rows = []
    for m in ("stability", "slowness", "storage"):
        col = f"orion_{m}"
        cov = val[col].notna()
        res["coverage"][m] = {w: float(cov[val["week"] == w].mean()) for w in R.VAL_WEEKS}
        q = val[cov]
        for w in R.VAL_WEEKS + ["covered rows, W36-W39"]:
            qq = q if w.startswith("covered") else q[q["week"] == w]
            if len(qq) < 50 or qq["label_hw"].sum() < 3 or qq["label_hw"].sum() == len(qq):
                res["per_week"].setdefault(m, {})[w] = {"rows": int(len(qq)), "cases": int(qq["label_hw"].sum()), "note": "too few cases"}
                continue
            y = qq["label_hw"].to_numpy(int)
            r = {"rows": int(len(qq)), "cases": int(y.sum())}
            for nm, s in (("orion", qq[col].to_numpy(float)), ("hw_model", qq["hw_rate"].to_numpy(float)), ("our_model", qq["score"].to_numpy(float))):
                r[nm] = {"auc": float(roc_auc_score(y, s)), "ap": float(average_precision_score(y, s)), "p_at_50": ptop(y, s, 50), "p_at_100": ptop(y, s, 100)}
                for k, val_ in r[nm].items():
                    rows.append(G.row(STUDY, f"Orion {m} prediction as a baseline (rows it scores)", f"{nm}", w, k, val_, "information",
                                      "runs/2026-10-25_11g/step5_orion.json"))
            res["per_week"].setdefault(m, {})[w] = r
    # DeLong: our model vs the best Orion score (pooled over the covered rows of each)
    best = max(("stability", "slowness", "storage"), key=lambda m: res["per_week"].get(m, {}).get("covered rows, W36-W39", {}).get("orion", {}).get("auc", 0))
    for m in ("stability", "slowness", "storage"):
        q = val[val[f"orion_{m}"].notna()]
        if q["label_hw"].sum() < 3:
            continue
        a1, a2, z, p = delong(q["label_hw"].to_numpy(int), q["score"].to_numpy(float), q[f"orion_{m}"].to_numpy(float))
        res["delong"][m] = {"our_auc": a1, "orion_auc": a2, "z": z, "p": p, "rows": int(len(q)), "cases": int(q["label_hw"].sum()), "best_orion": m == best}
        rows.append(G.row(STUDY, f"our model vs Orion {m} (DeLong, covered rows W36-W39)", f"ours {a1:.4f} vs Orion {a2:.4f}", "pooled", "p_value", p,
                          "best Orion score" if m == best else "", "runs/2026-10-25_11g/step5_orion.json"))
    res["best_orion"] = best
    G.add_rows(rows)
    G.save("step5_orion", res)
    print(res["coverage"], res["delong"])
    tm.done()


if __name__ == "__main__":
    main()
