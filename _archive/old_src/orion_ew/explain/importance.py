"""T23 - Permutation importance: how much ROC-AUC drops when one feature (or all of one metric's features) is
shuffled on a held-out week.

Replaces impurity importance, which is measured in-sample and favours high-cardinality columns such as the profile
codes. Grouped (per-metric) shuffling is the headline: the 9 statistics of one metric are strongly correlated, so
shuffling them one at a time understates what the metric is worth. CIs are the 2.5-97.5 percentiles over the
repeats (shuffle noise); fold-to-fold spread shows sampling noise.
Run: python3 -m orion_ew.explain.importance
"""

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.models import model as M
from orion_ew.evaluation.ablation import selection_folds
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

N_REPEATS = _cfg("explain", "importance")["N_REPEATS"]
TOP = _cfg("explain", "importance")["TOP"]
RESULTS = _paths("explain.importance")["RESULTS"]


def metric_of(col):
    return "profile" if col in C.PROFILE_COLS else col.rsplit("_", 1)[0]


def groups(cols, by="feature"):
    if by == "feature":
        return {c: [i] for i, c in enumerate(cols)}
    out = {}
    for i, c in enumerate(cols):
        out.setdefault(metric_of(c), []).append(i)
    return out


def permutation(model, x, y, grp, n_repeats=N_REPEATS, seed=C.RANDOM_STATE):
    """DataFrame [name, mean, sd, ci_low, ci_high] of ROC-AUC drops; the same shuffles are used for every group."""
    base = roc_auc_score(y, model.predict_proba(x)[:, 1])
    rng = np.random.default_rng(seed)
    perms = [rng.permutation(len(y)) for _ in range(n_repeats)]
    rows = []
    for name, idx in grp.items():
        xp, drops = x.copy(), []
        for p in perms:
            xp[:, idx] = x[p][:, idx]
            drops.append(base - roc_auc_score(y, model.predict_proba(xp)[:, 1]))
        d = np.array(drops)
        rows.append({"name": name, "mean": d.mean(), "sd": d.std(ddof=1),
                     "ci_low": np.percentile(d, 2.5), "ci_high": np.percentile(d, 97.5)})
    return pd.DataFrame(rows).assign(base_auc=base)


def impurity(model):
    """Impurity importance of the fitted pipeline, columns in MODEL_COLS order (for comparison only)."""
    clf = model.named_steps["model"].named_steps["clf"] if "profile" in model.named_steps else model.named_steps["clf"]
    raw = np.asarray(clf.feature_importances_, float)
    if "profile" in model.named_steps:   # the encoder outputs the profile columns first
        k = len(C.PROFILE_COLS)
        raw = np.r_[raw[k:], raw[:k]]
    return pd.Series(raw / raw.sum(), index=C.MODEL_COLS)


def run(log=print, n_repeats=N_REPEATS):
    RESULTS.mkdir(parents=True, exist_ok=True)
    df, label = M.target_frame(pd.read_parquet(C.TRAINING_SET), M.PRIMARY)
    df = df[df["source"] != "feedback"].reset_index(drop=True)
    x, y = M.model_x(df), df[label].to_numpy()
    folds, test = selection_folds(df)
    feats, mets, imp = [], [], None
    for name, tr, te in folds:
        model = M.fit(x[tr], y[tr])
        log(f"  {name}: shuffling {len(C.MODEL_COLS)} features and {len(groups(C.MODEL_COLS, 'metric'))} metric "
            f"groups x {n_repeats}")
        feats.append(permutation(model, x[te], y[te], groups(C.MODEL_COLS), n_repeats).assign(fold=name))
        mets.append(permutation(model, x[te], y[te], groups(C.MODEL_COLS, "metric"), n_repeats).assign(fold=name))
        imp = impurity(model)   # the last fold is the locked-week model
    feats, mets = pd.concat(feats), pd.concat(mets)

    def wide(long, last):
        out = long[long["fold"] == last].drop(columns="fold").set_index("name")
        for f in long["fold"].unique():
            if f != last:
                out[f"mean {f}"] = long[long["fold"] == f].set_index("name")["mean"]
        return out.sort_values("mean", ascending=False).reset_index()

    last = folds[-1][0]
    fw = wide(feats, last).assign(metric=lambda d: d["name"].map(metric_of))
    mw = wide(mets, last).assign(label=lambda d: d["name"].map(
        lambda m: C.METRIC_LABELS.get(m, (m,))[0]))
    mw["impurity_share"] = mw["name"].map(imp.groupby(metric_of).sum())
    fw["impurity_share"] = fw["name"].map(imp)
    fw.to_csv(RESULTS / "permutation_importance.csv", index=False)
    mw.to_csv(RESULTS / "permutation_importance_metrics.csv", index=False)
    rho = spearmanr(mw["mean"], mw["impurity_share"]).statistic
    top_perm = set(fw["name"].head(TOP))
    top_imp = set(imp.sort_values(ascending=False).head(TOP).index)
    write_md(fw, mw, folds, test, n_repeats, rho, len(top_perm & top_imp))
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/permutation_importance.csv (+ _metrics.csv, .md)")
    return fw, mw


def write_md(fw, mw, folds, test, n_repeats, rho, overlap):
    other = [f"mean {f}" for f, _, _ in folds[:-1]]
    ci = lambda d: [f"{m:.4f} ({lo:.4f} to {hi:.4f})" for m, lo, hi in d[["mean", "ci_low", "ci_high"]].to_numpy()]
    m = mw.assign(**{f"{test} AUC drop": ci(mw)})
    f = fw.head(TOP).assign(**{f"{test} AUC drop": ci(fw.head(TOP))})
    zero = mw.loc[mw["ci_low"] <= 0, "label"].tolist()
    lines = [
        "# T23 - Permutation importance", "",
        f"*ROC-AUC drop when a column (or all columns of one metric) is shuffled on the held-out week, {n_repeats} "
        f"repeats. Folds: {', '.join(f for f, _, _ in folds)}; the locked-week model ({folds[-1][0]}) is the "
        f"headline, the cross-week folds show whether the ranking holds. Base AUC {test}: "
        f"{mw['base_auc'].iat[0]:.3f}. CI = 2.5-97.5 percentile over repeats (shuffle noise only).*", "",
        "## By metric (all of a metric's statistics shuffled together)", "",
        EV._md(m[["label", f"{test} AUC drop", *other, "impurity_share"]], index=False, floatfmt=".4f"), "",
        f"- Metrics whose CI reaches 0 on {test} (no measurable use by the model): {', '.join(zero) or 'none'}.",
        f"- Agreement with impurity importance (Spearman, by metric): {rho:.2f}. Impurity is in-sample and was "
        "the importance shown before; permutation is now used in the model card and the dashboard.", "",
        f"## Top {TOP} single features", "",
        EV._md(f[["name", "metric", f"{test} AUC drop", *other, "impurity_share"]], index=False, floatfmt=".4f"), "",
        f"- {overlap} of the top {TOP} features are also in the impurity top {TOP}.",
        "- Single-feature drops are small because correlated statistics of the same metric stand in for the "
        "shuffled one; read the by-metric table for what each signal is worth.", "",
    ]
    (RESULTS / "permutation_importance.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
