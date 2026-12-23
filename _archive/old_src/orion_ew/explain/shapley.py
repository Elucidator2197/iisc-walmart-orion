"""T24 - Shapley drivers per alert and agreement with the dashboard's "top risk drivers".

The `shap` package cannot be installed here (no package index), so Shapley values are estimated directly with
permutation sampling (Strumbelj & Kononenko, 2014), the estimator behind shap's PermutationExplainer. Players are
the 16 signal groups (15 metrics, each with its 9 statistics, plus the device profile), the level at which the
dashboard explains a device. Absent groups take the values of a background device drawn from the healthy controls
(interventional Shapley). Each sampled permutation telescopes from f(background) to f(device), so the values add up
to f(device) - mean f(background) exactly; the sampling error is reported.
Run: python3 -m orion_ew.explain.shapley
"""

import json

import numpy as np
import pandas as pd

from orion_ew.common import anonymise as A
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.models import model as M
from orion_ew.explain.importance import groups
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

N_PERM = _cfg("explain", "shapley")["N_PERM"]
N_BACKGROUND = _cfg("explain", "shapley")["N_BACKGROUND"]
TOP = _cfg("explain", "shapley")["TOP"]
RESULTS = _paths("explain.shapley")["RESULTS"]


def shapley(f, x, background, grp, n_perm=N_PERM, seed=C.RANDOM_STATE):
    """phi [n_devices x n_groups], its standard error, f(x) and mean f(background)."""
    rng = np.random.default_rng(seed)
    names, idx = list(grp), list(grp.values())
    g = len(names)
    phi, se, fx = np.zeros((len(x), g)), np.zeros((len(x), g)), f(x)
    for i, row in enumerate(x):
        z = np.repeat(background[rng.integers(0, len(background), n_perm)][:, None, :], g + 1, axis=1)
        orders = np.array([rng.permutation(g) for _ in range(n_perm)])
        for step in range(g):
            for p in range(n_perm):
                cols = idx[orders[p, step]]
                z[p, step + 1:][:, cols] = row[cols]
        out = f(z.reshape(-1, x.shape[1])).reshape(n_perm, g + 1)
        gains = np.diff(out, axis=1)
        contrib = np.zeros((n_perm, g))
        np.put_along_axis(contrib, orders, gains, axis=1)
        phi[i], se[i] = contrib.mean(0), contrib.std(0, ddof=1) / np.sqrt(n_perm)
    return pd.DataFrame(phi, columns=names), pd.DataFrame(se, columns=names), fx, f(background).mean()


def background_matrix():
    train = pd.read_parquet(C.TRAINING_SET)
    clean = train[train["label_any"] == 0]
    return M.model_x(clean.sample(min(N_BACKGROUND, len(clean)), random_state=C.RANDOM_STATE))


def explain(model, x, n_perm=N_PERM):
    """(phi, se, f(x), background risk) for rows x of the model's input matrix."""
    return shapley(lambda z: model.predict_proba(z)[:, 1], x, background_matrix(), groups(C.MODEL_COLS, "metric"),
                   n_perm)


def alert_matrix(store, alerts, devices):
    hosts = alerts["host"].tolist()
    x, _ = F.feature_matrix(store, hosts, [store.last_day] * len(hosts), C.LOOKBACK - C.GAP)
    return np.hstack([x, F.profile_codes(hosts, devices)]) if C.PROFILE else x


def run(log=print, n_perm=N_PERM):
    RESULTS.mkdir(parents=True, exist_ok=True)
    store = F.TelemetryStore()
    model = M.load()["models"][M.PRIMARY]
    alerts = pd.read_parquet(C.ALERTS)
    alerts = alerts[alerts["tier"] != "Normal"].reset_index(drop=True)
    devices = pd.read_parquet(C.DEVICES).drop_duplicates("host")
    x = alert_matrix(store, alerts, devices)
    gap = float(np.abs(model.predict_proba(x)[:, 1] - alerts["risk"].to_numpy()).max())
    assert gap < 1e-6, f"recomputed alert features do not reproduce the saved risk (max diff {gap})"

    grp = groups(C.MODEL_COLS, "metric")
    log(f"[shapley] {len(alerts)} alerts x {len(grp)} signal groups x {n_perm} permutations, "
        f"{N_BACKGROUND} healthy background devices")
    phi, se, fx, base = explain(model, x, n_perm)
    resid = float(np.abs(phi.sum(1) - (fx - base)).max())

    tel = [g for g in grp if g != "profile"]
    rows = []
    for i, a in alerts.iterrows():
        drv = [d["metric"] for d in json.loads(a["drivers"])][:TOP]
        p = phi.iloc[i]
        top_all = [g for g in p.sort_values(ascending=False).index[:TOP] if p[g] > 0]
        top_tel = [g for g in p[tel].sort_values(ascending=False).index[:TOP] if p[g] > 0]
        rows.append({"device_key": A.key(a["host"]), "tier": a["tier"], "risk": a["risk"],
                     "shap_top": ", ".join(top_all), "shap_top_telemetry": ", ".join(top_tel),
                     "dashboard_drivers": ", ".join(drv), "n_drivers": len(drv),
                     "profile_share": p["profile"] / p.clip(lower=0).sum()
                     if "profile" in p.index and p.clip(lower=0).sum() else np.nan,
                     "profile_is_top1": bool(top_all[:1] == ["profile"]),
                     "overlap_all": len(set(top_all) & set(drv)), "overlap_telemetry": len(set(top_tel) & set(drv)),
                     "top1_match": bool(drv[:1] and top_tel[:1] == drv[:1]),
                     "max_se": float(se.iloc[i].max())})
    per = pd.DataFrame(rows)
    per.to_csv(RESULTS / "shap_agreement.csv", index=False)
    summary = pd.DataFrame({"signal": [C.METRIC_LABELS.get(g, (g,))[0] for g in grp],
                            "mean_phi": phi.mean().to_numpy(), "mean_abs_phi": phi.abs().mean().to_numpy(),
                            "share_top1": [(phi.idxmax(axis=1) == g).mean() for g in grp],
                            "share_in_top3": [per["shap_top"].str.split(", ").map(lambda s, g=g: g in s).mean()
                                              for g in grp],
                            "share_in_dashboard_top3": [per["dashboard_drivers"].str.split(", ").map(
                                lambda s, g=g: g in s).mean() for g in grp]}).sort_values("mean_abs_phi",
                                                                                         ascending=False)
    summary.to_csv(RESULTS / "shap_signals.csv", index=False)
    write_md(per, summary, len(tel), n_perm, float(base), resid, has_profile="profile" in grp)
    log(f"  mean overlap (telemetry top-{TOP} vs dashboard): {per['overlap_telemetry'].mean():.2f} of {TOP} | "
        f"profile is the #1 driver for {per['profile_is_top1'].mean():.0%} of alerts")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/shap_agreement.md (+ CSVs)")
    return per, summary


def _agree(per, col):
    n = per["n_drivers"].clip(upper=TOP)
    ks = per[col]
    k_shap = per["shap_top_telemetry" if col == "overlap_telemetry" else "shap_top"].str.split(", ").map(
        lambda s: len([v for v in s if v]))
    return ks, n, k_shap


def write_md(per, summary, n_tel, n_perm, base, resid, has_profile=True):
    n = len(per)
    rows = []
    for col, label, pool in ((("overlap_telemetry", "Shapley top-3 telemetry signals vs dashboard top-3", n_tel),)
                             + ((("overlap_all", "Shapley top-3 (incl. profile) vs dashboard top-3", n_tel + 1),)
                                if has_profile else ())):
        ks, nd, k_shap = _agree(per, col)
        chance = float((nd * k_shap / pool).mean())   # expected overlap of two random picks from the pool
        any_lo, any_hi = EV.wilson_ci(int((ks > 0).sum()), n)
        rows.append({"comparison": label, "mean overlap (of 3)": ks.mean(), "chance overlap": chance,
                     "share with >= 1 shared": (ks > 0).mean(), "ci_low": any_lo, "ci_high": any_hi,
                     "share with all 3 shared": (ks == TOP).mean()})
    top1 = per["top1_match"].mean()
    t1_lo, t1_hi = EV.wilson_ci(int(per["top1_match"].sum()), n)
    tab = pd.DataFrame(rows)
    verdict = ("LOW" if tab["mean overlap (of 3)"].iat[0] < 1.5 else "MODERATE" if tab["mean overlap (of 3)"].iat[0]
               < 2.2 else "HIGH")
    lines = [
        "# T24 - Shapley drivers and explanation agreement", "",
        f"*{n} alerted devices (Elevated or High) from the latest scoring run. Shapley values of the deployed model's "
        f"calibrated risk, by permutation sampling ({n_perm} permutations per device), with {n_tel + has_profile} "
        f"players: {n_tel} telemetry signals (all 9 statistics each)"
        + (" and the device profile" if has_profile else " (the device profile is not a model input)")
        + f". Absent signals take values from {N_BACKGROUND} "
        f"healthy control devices (mean background risk {base:.3f}). Additivity check: max |sum(phi) - (f(x) - "
        f"background)| = {resid:.1e}. Median per-value sampling SE {per['max_se'].median():.4f}. The `shap` package "
        "was not available offline; this is the same estimator as its PermutationExplainer.*", "",
        "The dashboard's 'top risk drivers' rank the 15 telemetry signals by how far the device sits outside the "
        "healthy range, weighted by permutation importance. They never include the device profile.", "",
        "## Agreement", "",
        EV._md(tab, index=False), "",
        f"- Top-1 telemetry driver matches the dashboard's first driver: {top1:.0%} ({t1_lo:.0%}-{t1_hi:.0%}).",
        (f"- The device profile is the single largest Shapley driver for {per['profile_is_top1'].mean():.0%} of "
         f"alerts and on average carries {per['profile_share'].mean():.0%} of the positive Shapley mass."
         if has_profile else "- The device profile is not a model input (tuning study 10 did not adopt it)."), "",
        f"**Verdict: {verdict} agreement.** "
        + ("The dashboard's drivers explain where a device is abnormal, not why the model scored it high. "
           "Present them as 'unusual readings', and show the model's own (Shapley) reasons next to them."
           if verdict != "HIGH" else "The dashboard's drivers are a fair summary of the model's reasons."), "",
        "## Which signals drive alerts", "",
        "`mean_phi` = average contribution to risk across alerts; `share_top1` = alerts where the signal is the "
        "single largest driver.", "",
        EV._md(summary, index=False, floatfmt=".3f"), "",
    ]
    (RESULTS / "shap_agreement.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
