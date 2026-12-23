"""Predictor estimate WITHOUT full-scale probes (PREPLAN step 4, instruction of 26 Oct 2026).
Read only: reads the stored probe rows of results/predictor/_rows (run predictor_plan_probe_20261026_181511: 34 dev jobs, 9 full jobs), builds no model.
dev seconds per setting = plan.fit_line on that candidate's dev probes (plan.units); full seconds = dev seconds x a factor (low, high), see FACTORS.
Output: docs/build_log/PREPLAN_predictor_estimate.csv (per family) and the settings-level sums printed."""
import glob, json, math, sys
import pandas as pd
from ew.contest.grid import expand_grid
from ew.core import config
from ew.orchestrate import plan as P

RUN = "predictor_plan_probe_20261026_181511"
project = config.load_project_config()
pc = project["plan"]
rows = pd.DataFrame([json.load(open(f)) for f in glob.glob("results/predictor/_rows/*.json")])
rows = rows[(rows.run_id == RUN) & (rows.status == "ok")]
rows["setting"] = rows.params_json.map(lambda s: json.loads(s)["setting"])
dev = rows[rows.scale == "dev"]

# dev -> full factor (low, high). MEASURED = from the 9 finished full jobs of this attempt (same setting, fold W36, seed 0); the rest is reasoned, marked GUESS.
LIN = (2.2, 2.9)            # MEASURED for random_forest 2.85/2.83, linear_svm 2.77, decision_tree 2.43, sgd 2.18, gaussian_nb 2.44, dummy 2.42; row ratio 439,995/180,787 = 2.43
FACTORS = {
    "logistic_regression:l1": (5.0, 12.0),       # MEASURED 7.17 on one setting (C=0.1, liblinear); liblinear L1 is super-linear in rows and slower with a larger C
    "logistic_regression:l2": (2.5, 6.0),        # GUESS: lbfgs, not timed at either scale
    "logistic_regression:elasticnet": (4.0, 15.0),   # GUESS: saga, many passes, not timed at either scale
    "knn": (1.0, 1.5),                           # MEASURED 1.04: train_sample 50000 caps the fit set at both scales (the predict set is the validation week, equal)
    "rbf_svm": (1.0, 1.5),                       # GUESS from the cap: train_sample 5k-50k < dev rows, so both scales fit the same sample size; not timed at full
}
DEFAULT_GUESS = (2.2, 3.5)                        # families not timed at full (boosting, forests variants, adaboost, bagging, mlp, ensembles ...): linear range, wider top

def family_key(cand, params):
    if cand == "logistic_regression":
        return "logistic_regression:" + params.get("penalty", "l2")
    return cand

def extra_mult(cand, params):
    """Cost of a setting relative to the probe of its candidate that the plan.units line does not capture (low, high). GUESS unless said."""
    if cand == "logistic_regression" and params.get("penalty") == "l1":
        c = float(params["C"])                    # liblinear L1: time grows with C (probe was C=0.1)
        return (1.0, 1.0) if c <= 0.1 else (1.0, max(1.0, min(8.0, c / 0.1 * 0.5))) if c <= 100 else (2.0, 10.0)
    if cand == "logistic_regression" and params.get("penalty") == "l2":
        return (0.05, 0.3)                        # lbfgs L2 is much cheaper than the L1 probe: GUESS
    if cand == "logistic_regression":
        return (0.5, 4.0)
    if cand == "rbf_svm":
        ts = float(params.get("train_sample", 20000)) / 20000.0
        return (ts ** 2, ts ** 3) if ts != 1 else (1.0, 1.0)     # SVC fit is between n^2 and n^3
    if cand == "mlp":
        h = params.get("hidden", [64]); w = sum(a * b for a, b in zip([135] + h[:-1], h)) / (135 * 64)
        return (max(0.3, w * 0.5), max(1.0, w * 1.5)) if h != [64] else (1.0, 1.0)
    return (1.0, 1.0)

lines = {}
for cand, g in dev.groupby("candidate"):
    pts = [(P.units(pc, cand, r.setting), float(r.seconds)) for r in g.itertuples()]
    lines[cand] = P.fit_line(pts)

settings = expand_grid(config.load_contest_config("predictor"))
out = []
for s in settings:
    base = P.predict(lines[s.candidate_name], P.units(pc, s.candidate_name, s.params)) if s.candidate_name in lines else None
    out.append(dict(candidate=s.candidate_name, tier=s.tier, reference=bool(s.reference), dev_base=base))
d = pd.DataFrame(out)
res = []
for i, s in enumerate(settings):
    b = d.dev_base[i]
    em = extra_mult(s.candidate_name, s.params)
    fl, fh = FACTORS.get(family_key(s.candidate_name, s.params), FACTORS.get(s.candidate_name, DEFAULT_GUESS if s.candidate_name not in ("dummy_prior","gaussian_nb","decision_tree","random_forest","linear_svm","sgd") else LIN))
    dev_lo, dev_hi = b * em[0], b * em[1]
    # a setting with extra_mult low < 1 is a lower bound, so the dev range is [b*em0, b*em1]; for "1,1" it is the plan.units line
    res.append((s.candidate_name, s.tier, dev_lo, dev_hi, dev_lo * fl, dev_hi * fh))
r = pd.DataFrame(res, columns=["candidate", "tier", "dev_lo", "dev_hi", "full_lo", "full_hi"])
nf_dev, nf_full = 4, 4
fam = []
for cand, g in r.groupby("candidate", sort=False):
    t1, t2 = g[g.tier == 1], g[g.tier == 2]
    n1 = len(t1)
    fin_lo, fin_hi = min(n1, 2), min(n1, 4)                    # finalists.per_family 2 ... max_per_family 4
    mean_full_lo, mean_full_hi = t1.full_lo.mean(), t1.full_hi.mean()
    fam.append(dict(candidate=cand, settings_t1=n1, settings_t2=len(t2),
                    dev_s_per_setting_t1_lo=t1.dev_lo.mean(), dev_s_per_setting_t1_hi=t1.dev_hi.mean(),
                    t1_dev_4folds_h_lo=t1.dev_lo.sum() * nf_dev / 3600, t1_dev_4folds_h_hi=t1.dev_hi.sum() * nf_dev / 3600,
                    t1_finalists_full_4folds_h_lo=fin_lo * mean_full_lo * nf_full / 3600, t1_finalists_full_4folds_h_hi=fin_hi * mean_full_hi * nf_full / 3600,
                    t2_full_4folds_h_lo=t2.full_lo.sum() * nf_full / 3600, t2_full_4folds_h_hi=t2.full_hi.sum() * nf_full / 3600,
                    mean_full_s_t1_lo=mean_full_lo, mean_full_s_t1_hi=mean_full_hi))
f = pd.DataFrame(fam)
# the 2 extra seeds of the best 3 candidates (plan.best_for_seeds): the 3 slowest families' finalist time x 2 seeds x 4 folds
top = f.sort_values("mean_full_s_t1_hi", ascending=False).head(int(pc["best_for_seeds"]))
seeds_lo = (top.mean_full_s_t1_lo * 2 * 4).sum() / 3600
seeds_hi = (top.mean_full_s_t1_hi * 2 * 4).sum() / 3600
f.round(3).to_csv("docs/build_log/PREPLAN_predictor_estimate.csv", index=False)
num = f.select_dtypes("number")
tot = num.sum()
print(f.round(2).to_string())
print()
print(f"T1 at dev, all T1 settings x 4 folds:      {tot.t1_dev_4folds_h_lo:.1f} - {tot.t1_dev_4folds_h_hi:.1f} h")
print(f"T1 finalists at full (2-4/family) x 4 folds: {tot.t1_finalists_full_4folds_h_lo:.1f} - {tot.t1_finalists_full_4folds_h_hi:.1f} h; + 2 extra seeds of the top 3: {seeds_lo:.1f} - {seeds_hi:.1f} h")
print(f"T2 at full, all T2 settings x 4 folds:      {tot.t2_full_4folds_h_lo:.1f} - {tot.t2_full_4folds_h_hi:.1f} h  (settings T1 {int(tot.settings_t1)}, T2 {int(tot.settings_t2)})")
json.dump(dict(seeds_lo=seeds_lo, seeds_hi=seeds_hi, **{k: float(v) for k, v in tot.items()}), open("docs/build_log/PREPLAN_predictor_estimate_totals.json", "w"), indent=1)
