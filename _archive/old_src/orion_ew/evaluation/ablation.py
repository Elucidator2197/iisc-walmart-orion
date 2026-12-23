"""T22 - Ablation study: retrain without groups of features and measure what each one is worth.

Selection protocol: cross-week folds (W35 -> W36, W36 -> W35) plus the locked week (W35+W36 -> W37, reporting only).
Every variant keeps the full model's algorithm and settings; only the input columns change. Differences to the full
model are paired (same rows): DeLong 95% CI for ROC-AUC, stratified paired bootstrap for PR-AUC.
Run: python3 -m orion_ew.evaluation.ablation
"""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.models import model as M
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.ablation")["RESULTS"]
N_BOOT = _cfg("evaluation", "ablation")["N_BOOT"]
FAMILIES = _cfg("evaluation", "ablation")["FAMILIES"]


def variants():
    """{name: (telemetry feature columns, use profile)}; profile codes are always appended last."""
    stat = lambda c: c.rsplit("_", 1)[1]
    metric = lambda c: c.rsplit("_", 1)[0]
    full = list(C.FEATURE_COLS)
    out = {"Full model": (full, True), "Telemetry only (no profile)": (full, False), "Profile only": ([], True),
           "Levels only": ([c for c in full if stat(c) in C.LEVEL_STATS], True),
           "Trends only": ([c for c in full if stat(c) in C.TREND_STATS], True),
           "No CUSUM": ([c for c in full if stat(c) != "cusum"], True)}
    for fam, ms in FAMILIES.items():
        out[f"Drop family: {fam}"] = ([c for c in full if metric(c) not in ms], True)
    for m in C.METRICS:
        out[f"Drop metric: {C.METRIC_LABELS.get(m, (m,))[0]}"] = ([c for c in full if metric(c) != m], True)
    return out


def _delong_delta(y, s_var, s_full):
    aucs, cov = EV._fast_delong(np.vstack([s_var, s_full]), y)
    d = aucs[0] - aucs[1]
    se = np.sqrt(max(cov[0, 0] + cov[1, 1] - 2 * cov[0, 1], 0.0))
    return d, d - 1.96 * se, d + 1.96 * se


def selection_folds(df):
    """[(name, train mask, test mask)]: both cross-week folds over the selection weeks, then the locked week."""
    weeks = sorted(df["week"].unique())
    dev, test = weeks[:-1], weeks[-1]
    folds = [(f"{a} -> {b}", (df["week"] == a).to_numpy(), (df["week"] == b).to_numpy())
             for a in dev for b in dev if a != b]
    folds.append((f"{'+'.join(dev)} -> {test}", df["week"].isin(dev).to_numpy(), (df["week"] == test).to_numpy()))
    return folds, test


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    assert set(sum(FAMILIES.values(), [])) == set(C.METRICS), "every metric belongs to exactly one family"
    df, label = M.target_frame(pd.read_parquet(C.TRAINING_SET), M.PRIMARY)
    df = df[df["source"] != "feedback"].reset_index(drop=True)
    y = df[label].to_numpy()
    folds, test = selection_folds(df)

    scores = {}
    for name, (cols, profile) in variants().items():
        x = df[cols + (C.PROFILE_COLS if profile else [])].to_numpy()
        scores[name] = [M.fit(x[tr], y[tr], profile=profile).predict_proba(x[te])[:, 1] for _, tr, te in folds]
        log(f"  {name:<40} " + " | ".join(f"{roc_auc_score(y[te], s):.3f}" for (_, _, te), s in zip(folds, scores[name])))

    full = scores["Full model"]
    y_te = [y[te] for _, _, te in folds]
    rows = []
    for name, ss in scores.items():
        cols, profile = variants()[name]
        row = {"variant": name, "n_features": len(cols) + (len(C.PROFILE_COLS) if profile else 0)}
        for (fold, _, _), yy, s, sf in zip(folds, y_te, ss, full):
            row[f"auc {fold}"] = roc_auc_score(yy, s)
            row[f"d_auc {fold}"] = roc_auc_score(yy, s) - roc_auc_score(yy, sf)
        cw = row[f"auc {folds[0][0]}"], row[f"auc {folds[1][0]}"]
        row["cross_week_auc"] = float(np.mean(cw))
        yc, sc, fc = np.concatenate(y_te[:-1]), np.concatenate(ss[:-1]), np.concatenate(full[:-1])
        row["cross_week_d_auc"], row["cross_week_d_ci_low"], row["cross_week_d_ci_high"] = _delong_delta(yc, sc, fc)
        yt, st, ft = y_te[-1], ss[-1], full[-1]
        a, ap = EV.auc_with_ci(yt, st, n_boot), EV.pr_auc_with_ci(yt, st, n_boot)
        row.update({"test_auc": a["value"], "test_auc_ci_low": a["ci_low"], "test_auc_ci_high": a["ci_high"],
                    "test_pr_auc": ap["value"], "test_pr_ci_low": ap["ci_low"], "test_pr_ci_high": ap["ci_high"]})
        row["test_d_auc"], row["test_d_ci_low"], row["test_d_ci_high"] = _delong_delta(yt, st, ft)
        if name != "Full model":
            dp = EV.paired_bootstrap(average_precision_score, yt, st, ft, n_boot)
            row.update({"test_d_pr": dp["diff"], "test_d_pr_ci_low": dp["ci_low"], "test_d_pr_ci_high": dp["ci_high"]})
        # Ground rule: a variant would replace the full model only with >= +0.02 on BOTH selection folds.
        row["meets_adoption_rule"] = all(row[f"d_auc {f}"] >= 0.02 for f, _, _ in folds[:-1])
        rows.append(row)
    tab = pd.DataFrame(rows)
    tab.to_csv(RESULTS / "ablation.csv", index=False)
    write_md(tab, folds, test, n_boot)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/ablation.csv (+ .md)")
    return tab


def _ci(v, lo, hi, signed=False):
    f = "{:+.3f}" if signed else "{:.3f}"
    return "" if pd.isna(v) else f"{f.format(v)} ({f.format(lo)} to {f.format(hi)})"


def _verdict(r):
    if r["variant"] == "Full model":
        return "reference"
    if r["test_d_ci_high"] < 0 and r["cross_week_d_ci_high"] < 0:
        return "worse (both)"
    if r["test_d_ci_low"] > 0 and r["cross_week_d_ci_low"] > 0:
        return "better (both)"
    if r["test_d_ci_high"] < 0 or r["cross_week_d_ci_high"] < 0:
        return "worse (one)"
    return "no detectable difference"


def write_md(tab, folds, test, n_boot):
    t = tab.assign(**{
        "features": tab["n_features"],
        "cross-week AUC (mean of 2)": tab["cross_week_auc"].map("{:.3f}".format),
        "cross-week dAUC": [_ci(*r, signed=True) for r in tab[["cross_week_d_auc", "cross_week_d_ci_low",
                                                                "cross_week_d_ci_high"]].to_numpy()],
        f"{test} AUC": [_ci(*r) for r in tab[["test_auc", "test_auc_ci_low", "test_auc_ci_high"]].to_numpy()],
        f"{test} dAUC": [_ci(*r, signed=True) for r in tab[["test_d_auc", "test_d_ci_low", "test_d_ci_high"]].to_numpy()],
        f"{test} PR-AUC": [_ci(*r) for r in tab[["test_pr_auc", "test_pr_ci_low", "test_pr_ci_high"]].to_numpy()],
        f"{test} dPR-AUC": [_ci(*r, signed=True) for r in tab[["test_d_pr", "test_d_pr_ci_low",
                                                               "test_d_pr_ci_high"]].to_numpy()],
        "verdict": tab.apply(_verdict, axis=1)})
    cols = ["variant", "features", "cross-week AUC (mean of 2)", "cross-week dAUC", f"{test} AUC", f"{test} dAUC",
            f"{test} PR-AUC", f"{test} dPR-AUC", "verdict"]
    adopt = tab.loc[tab["meets_adoption_rule"], "variant"].tolist()
    worse = t.loc[t["verdict"] == "worse (both)", "variant"].tolist()
    half = float(((tab["test_d_ci_high"] - tab["test_d_ci_low"]) / 2).iloc[1:].median())
    lines = [
        "# T22 - Ablation study", "",
        f"*Each variant is retrained with the full model's algorithm and settings; only the inputs change. "
        f"Cross-week = {folds[0][0]} and {folds[1][0]} (selection weeks); {test} = locked week, reporting only. "
        f"dAUC = variant minus full model on the same rows, DeLong 95% CI (cross-week: the two folds' predictions "
        f"pooled). dPR-AUC: paired stratified bootstrap ({n_boot}). Verdict 'worse (both)' = the dAUC CI is below 0 "
        "on the selection weeks and on the locked week.*", "",
        "Metric families: " + "; ".join(f"**{k}** = {', '.join(v)}" for k, v in FAMILIES.items()) + ".", "",
        EV._md(t[cols], index=False), "",
        "## Reading", "",
        f"- Removing these hurts on both the selection weeks and the locked week: {', '.join(worse) or 'none'}.",
        f"- Variants meeting the adoption rule (>= +0.02 AUC on both selection folds): {', '.join(adopt) or 'none'}.",
        f"- Everything else: no difference the data can detect (median {test} dAUC CI half-width {half:.3f}). "
        "Read 'no detectable difference' as 'redundant with the remaining features', not 'useless'.", "",
        "## Per-fold AUC", "",
        EV._md(tab[["variant"] + [c for c in tab.columns if c.startswith("auc ")]], index=False), "",
    ]
    (RESULTS / "ablation.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
