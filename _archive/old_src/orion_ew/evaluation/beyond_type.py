"""M1 - What does telemetry add beyond device type?

The model ties the hardware-model ticket rate on ROC-AUC and the profile is the top Shapley reason for most alerts,
so this separates the two signals:
  1. hardware-model rate vs profile only vs telemetry only vs full model, on the locked week and pooled over the
     three out-of-sample folds (W35 -> W36, W36 -> W35, W35+W36 -> W37), with paired tests against the full model;
  2. WITHIN-model ROC-AUC: only (positive, negative) pairs on the same hardware model are compared. Device type is
     constant inside a pair, so the hardware-model rate scores exactly 0.5 and anything above 0.5 is telemetry.
Run: python3 -m orion_ew.evaluation.beyond_type
"""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from orion_ew.evaluation import baselines as BL
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.models import model as M
from orion_ew.evaluation.ablation import selection_folds
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.beyond_type")["RESULTS"]
N_BOOT = _cfg("evaluation", "beyond_type")["N_BOOT"]
VARIANTS = {"Full model (telemetry + profile)": (C.FEATURE_COLS, True),
            "Telemetry only": (C.FEATURE_COLS, False),
            "Profile only": ([], True)}
HW = _cfg("evaluation", "beyond_type")["HW"]


def within_auc(y, s, g):
    """ROC-AUC over (positive, negative) pairs that share a group; NaN if no group has both classes."""
    num = den = 0.0
    for _, idx in pd.Series(np.arange(len(y))).groupby(g):
        yy, ss = y[idx.to_numpy()], s[idx.to_numpy()]
        p, n = int(yy.sum()), int((1 - yy).sum())
        if p and n:
            num += roc_auc_score(yy, ss) * p * n
            den += p * n
    return num / den if den else np.nan


def boot_within(y, s, g, n_boot=N_BOOT):
    rng = np.random.default_rng(C.RANDOM_STATE)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    vals = [within_auc(y[i], s[i], g[i]) for i in (np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
                                                    for _ in range(n_boot))]
    return np.nanpercentile(vals, [2.5, 97.5])


def predictions():
    """Out-of-sample scores of every variant on every fold -> long frame (fold, y, hardware model, variant scores)."""
    df, label = M.target_frame(pd.read_parquet(C.TRAINING_SET), M.PRIMARY)
    df = df[df["source"] != "feedback"].reset_index(drop=True)
    y = df[label].to_numpy()
    hw = df["host"].map(pd.read_parquet(C.DEVICES).drop_duplicates("host").set_index("host")["model"]) \
        .fillna("unknown").astype(str).to_numpy()
    folds, _ = selection_folds(df)
    parts = []
    for name, tr, te in folds:
        out = pd.DataFrame({"fold": name, "y": y[te], "hardware_model": hw[te]})
        for v, (cols, profile) in VARIANTS.items():
            x = df[cols + (C.PROFILE_COLS if profile else [])].to_numpy()
            out[v] = M.fit(x[tr], y[tr], profile=profile).predict_proba(x[te])[:, 1]
        out[HW] = BL.scores(df[tr], df[te], y[tr], hw[tr], hw[te])["base_hw_model_rate"]
        parts.append(out)
    return pd.concat(parts, ignore_index=True), folds[-1][0]


def compare(d, n_boot):
    y, full = d["y"].to_numpy(), d[list(VARIANTS)[0]].to_numpy()
    g = (d["fold"] + " | " + d["hardware_model"]).to_numpy()   # pairs share fold AND model (scores differ by fold)
    rows = []
    for v in [*VARIANTS, HW]:
        s = d[v].to_numpy()
        a, ap = EV.auc_with_ci(y, s, n_boot), EV.pr_auc_with_ci(y, s, n_boot)
        r = {"score": v, "positives": int(y.sum()), "roc_auc": a["value"], "roc_ci": (a["ci_low"], a["ci_high"]),
             "pr_auc": ap["value"], "pr_ci": (ap["ci_low"], ap["ci_high"]),
             "within_model_auc": within_auc(y, s, g), "within_ci": tuple(boot_within(y, s, g, n_boot))}
        if v != list(VARIANTS)[0]:
            r["delong_p_vs_full"] = EV.delong_test(y, full, s)["p_value"]
            r["pr_diff_vs_full"] = EV.paired_bootstrap(average_precision_score, y, full, s, n_boot)
        rows.append(r)
    return rows


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[M1] scoring hardware-model rate, profile only, telemetry only and full model on 3 out-of-sample folds")
    d, locked = predictions()
    d.to_parquet(C.EVAL / "m1_predictions.parquet", index=False)
    res = {"locked": compare(d[d["fold"] == locked], n_boot), "pooled": compare(d, n_boot)}
    g = d.groupby("hardware_model").agg(devices=("y", "size"), positives=("y", "sum"))
    usable = g[(g["positives"] > 0) & (g["positives"] < g["devices"])]
    write_md(res, locked, d, usable, n_boot)
    for k, rows in res.items():
        log(f"  {k}: " + " | ".join(f"{r['score'].split(' (')[0]} AUC {r['roc_auc']:.3f} within-model "
                                    f"{r['within_model_auc']:.3f}" for r in rows))
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/m1_beyond_device_type.md")
    return res


def _table(rows):
    f = lambda v, ci, fmt="{:.3f}": f"{fmt.format(v)} ({fmt.format(ci[0])}-{fmt.format(ci[1])})"
    out = []
    for r in rows:
        pd_ = r.get("pr_diff_vs_full")
        out.append({"score": r["score"], "ROC-AUC": f(r["roc_auc"], r["roc_ci"]), "PR-AUC": f(r["pr_auc"], r["pr_ci"]),
                    "DeLong p vs full": "-" if "delong_p_vs_full" not in r else f"{r['delong_p_vs_full']:.3g}",
                    "PR-AUC: full minus this": "-" if pd_ is None else
                    f"{pd_['diff']:+.3f} ({pd_['ci_low']:+.3f} to {pd_['ci_high']:+.3f})",
                    "within-model ROC-AUC": f(r["within_model_auc"], r["within_ci"])})
    return pd.DataFrame(out)


def write_md(res, locked, d, usable, n_boot):
    pooled = {r["score"]: r for r in res["pooled"]}
    tel, full = pooled["Telemetry only"], pooled[list(VARIANTS)[0]]
    lines = ["# M1 - What telemetry adds beyond device type", "",
             "*Four scores, each trained on the training fold only: the hardware-model ticket rate (m-estimate, "
             "training weeks), the device profile alone (model, manufacturer, chassis, OS, target-encoded), the 135 "
             "telemetry features alone, and the full model. Same algorithm and settings as production. Paired tests "
             f"against the full model: DeLong (ROC-AUC) and stratified paired bootstrap (PR-AUC, {n_boot}).*", "",
             "**Within-model ROC-AUC** compares only (ticket, no-ticket) pairs on the **same hardware model**. Device "
             "type is constant inside such a pair, so the hardware-model rate scores exactly 0.5 there by "
             "construction, and whatever is above 0.5 comes from telemetry (or from manufacturer / chassis / OS "
             f"differences within a model name, for the profile score). {len(usable)} hardware models have both "
             "classes in the pooled data.", "",
             f"## Locked week ({locked})", "", EV._md(_table(res["locked"]), index=False), "",
             "## Pooled over the three out-of-sample folds", "",
             f"{len(d):,} scored rows, {int(d['y'].sum())} positives.", "", EV._md(_table(res["pooled"]), index=False), "",
             "## Reading", "",
             f"- Within the same hardware model, telemetry alone ranks devices at ROC-AUC {tel['within_model_auc']:.3f} "
             f"({tel['within_ci'][0]:.3f}-{tel['within_ci'][1]:.3f}) and the full model at "
             f"{full['within_model_auc']:.3f}. "
             + ("The CI excludes 0.5: telemetry carries a real signal beyond device type."
                if tel["within_ci"][0] > 0.5 else
                "The CI includes 0.5: telemetry adds no measurable ranking beyond device type."),
             "- The hardware-model rate's within-model AUC is 0.5 by construction (a check that the pairing works).",
             "- Overall ROC-AUC mixes both signals; the within-model number is the one that answers \"does telemetry "
             "matter?\". RQ2's fusion results must be read the same way.", ""]
    (RESULTS / "m1_beyond_device_type.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
