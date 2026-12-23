#!/usr/bin/env python3
"""Step 5 add-on contests (v5 forward folds): one contest per input group of data/features/, then a combined model
of the risk score with the PC model's past device-health rate.

  python3 scripts/v5_addon_contests.py [--run runs/<date>_addons]

Every contest uses the chosen window and predictor (artifacts/v5/tuned_params.json, at the tuned tree count), the 4
forward folds of configs/splits.yaml (score = mean over W36-W39) and the add-on rule (keep only with a mean gain of
at least +0.02 and better on at least 3 of 4 weeks; splits.addon_adopt). A group whose share of examples with data
moves by more than 0.20 between training weeks is unstable: it is tested only on its covered rows (has_data = 1), with
the baseline refitted on the same rows, so the model cannot learn the week from missing data. Performance categories
are left out (full coverage only from W39). Progress is saved after every contest (resume skips finished ones).
Writes artifacts/v5/addons.json (kept groups, combined model) and the run folder report.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.models import calibration as CAL  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

OUT = SP.outputs()
TUNED = OUT["tuned_params"]
ADDONS = TUNED.parent / "addons.json"
FEATURES = OUT.get("features", C.DATA / "features")
LEFT_OUT = {"health_perf_category"}
# Inputs that encode how the examples are built, not the PC's health (23 Oct): an other-ticket negative is referenced at
# its first ticket and a clean negative has no ticket by the cut-off, so only a device-health positive can have earlier
# tickets - "earlier tickets from the same callers" nearly equals the label in training. Never used as inputs.
LEAKY = {"personal__earlier_callers", "personal__earlier_caller_tickets"}
M_PRIOR = 20.0


def fold_scores(x, y, wk, cfg, profile, *, keys=None, study=None, family=None):
    from orion_ew.selection import predictions as PR
    out = []
    for lab, tr, va in SP.fold_masks(wk):
        if y[va].min() == y[va].max() or y[tr].min() == y[tr].max():
            out.append(np.nan)
            continue
        s = E.build_predictor(cfg, profile=profile).fit(x[tr], y[tr]).predict_proba(x[va])[:, 1]
        out.append(float(roc_auc_score(y[va], s)))
        if keys is not None and study is not None:
            PR.save_fold_predictions(keys[va], s, y[va], lab, wk[va], study, family)
    return out


def load_group(g):
    f = pd.concat([pd.read_parquet(p) for p in sorted((FEATURES / g).glob("*.parquet"))], ignore_index=True)
    f = f.drop(columns=["week"]).drop_duplicates(["host", "ref_date", "role"])
    f["ref_date"] = pd.to_datetime(f["ref_date"])
    num = [c for c in f.columns if c not in ("host", "ref_date", "role") and pd.api.types.is_numeric_dtype(f[c])]
    v = f[num].to_numpy(dtype="float64")
    v[~np.isfinite(v) | (np.abs(v) > 1e30)] = np.nan          # garbage values beyond float range -> missing (v6 fleet)
    f[num] = v
    return f


def store_subpull():
    """pc_key -> the store sub-pull it came from (sep_incident_pull, sep_controls, option_a_topup, option_a; else the
    pull kind). Coverage of the extra tables depends on it."""
    import duckdb
    p = duckdb.connect().execute(f"SELECT pc_key, string_agg(DISTINCT pulls, '+') AS pulls FROM "
                                 f"'{C.DAILY / 'telemetry'}/*.parquet' GROUP BY 1").df().set_index("pc_key")["pulls"]

    def one(s_):
        s_ = set(str(s_).split("+"))
        return next((k for k in ("sep_incident_pull", "sep_controls", "option_a_topup", "option_a") if k in s_), "other")
    return p.map(one)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_addons"))
    ap.add_argument("--tuning-run", help="read the chosen window / predictor / profile from this tuning run folder "
                                        "(its study results) instead of artifacts/v5/tuned_params.json")
    a = ap.parse_args()
    run = Path(a.run).resolve()
    run.mkdir(parents=True, exist_ok=True)
    prog = run / "progress.json"
    done = json.loads(prog.read_text()) if prog.exists() else {}
    if a.tuning_run:
        r = Path(a.tuning_run)
        rj = lambda n: json.loads((r / f"{n}_results.json").read_text())["decision"]      # noqa: E731
        t = {"window": rj("1_windows"), "predictor": rj("2_predictor"), "features": {**rj("10_profile"), **rj("9_onset")}}
    else:
        t = json.loads(TUNED.read_text())
    (run / "settings_used.json").write_text(json.dumps(t, indent=1))
    cfg, profile = t["predictor"], bool(t.get("features", {}).get("profile"))
    w = t["window"]
    frame, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=False, log=lambda *x: None)
    base_cols = list(C.FEATURE_COLS) + (list(C.PROFILE_COLS) if profile else [])
    y, wk = frame["label_hw"].to_numpy(int), frame["week"].to_numpy()
    hosts = frame["host"].to_numpy()
    if "baseline" not in done:
        done["baseline"] = {"fold_aucs": fold_scores(frame[base_cols].to_numpy(float), y, wk, cfg, profile,
                                                     keys=hosts, study="addon", family="baseline")}
        prog.write_text(json.dumps(done, indent=1))
    base = done["baseline"]["fold_aucs"]
    print(f"baseline (core inputs) mean {np.nanmean(base):.4f} folds {[round(v, 4) for v in base]}", flush=True)
    groups = sorted(p.name for p in FEATURES.iterdir() if p.is_dir() and p.name not in LEFT_OUT)

    sub = frame["host"].map(store_subpull()).fillna("other").to_numpy()

    def contest(g):
        f = load_group(g)
        jn = frame.merge(f, on=["host", "ref_date", "role"], how="left")
        gcols = [c for c in f.columns if c not in ("host", "ref_date", "role") and c not in LEAKY]
        has_cols = [c for c in gcols if c.endswith(("has_data", "__days"))]
        has = jn[f"{g}__has_data"].fillna(0).to_numpy() == 1
        share = pd.Series(has).groupby(wk).mean()
        by_class = pd.Series(has).groupby(y).mean()            # has-data share of healthy (0) and device-health (1)
        by_pull = pd.Series(has).groupby(sub).mean()           # has-data share per store sub-pull (v5.1, 23 Oct)
        # unstable = coverage moves by > 0.20 across training weeks OR between device-health and other examples
        # (23 Oct: logged-in users exist for ~98% of healthy but 47-71% of device-health examples - a pull artefact)
        # v5.1: OR between store sub-pulls (DHCP rows exist only for option_a_topup / sep_incident_pull PCs, and the
        # device-health rate differs ~18x between sub-pulls, so a has-data flag can stand in for the pull)
        unstable = bool(share.max() - share.min() > 0.20 or abs(by_class.get(1, 0) - by_class.get(0, 0)) > 0.20
                        or by_pull.max() - by_pull.min() > 0.20
                        or has.mean() < 0.5)       # v6: groups of the 15% sample are tested inside the sample
        rows = has if unstable else np.ones(len(jn), bool)
        xb = jn.loc[rows, base_cols].to_numpy(float)
        use = [c for c in gcols if not (unstable and c in has_cols)]   # on covered rows the flags are constant
        xg = jn.loc[rows, base_cols + use].to_numpy(float)
        yb, wb = y[rows], wk[rows]
        b = fold_scores(xb, yb, wb, cfg, profile) if unstable else base
        sc = fold_scores(xg, yb, wb, cfg, profile)
        gains = [sv - bv for sv, bv in zip(sc, b)]
        adopt, mean, n_better, rule = SP.addon_adopt([g_ for g_ in gains if not np.isnan(g_)])
        return g, {"inputs": len(use), "unstable": unstable,
                   "coverage_by_class": {"healthy": round(float(by_class.get(0, 0)), 3),
                                         "device_health": round(float(by_class.get(1, 0)), 3)},
                   "coverage_by_store_pull": by_pull.round(3).to_dict(), "rows": int(rows.sum()), "device_health": int(yb.sum()),
                   "coverage_per_week": share.round(3).to_dict(), "baseline_fold_aucs": b, "with_group_fold_aucs": sc,
                   "gains": gains, "mean_gain": mean, "better_weeks": n_better, "kept": bool(adopt), "rule": rule}

    from joblib import Parallel, delayed
    todo = [g for g in groups if g not in done]
    for g, r in Parallel(n_jobs=min(8, max(1, len(todo))), return_as="generator_unordered")(delayed(contest)(g) for g in todo):
        done[g] = r                                     # saved as soon as each contest finishes
        prog.write_text(json.dumps(done, indent=1, default=str))
        print(f"{g:<24} {'unstable (covered rows only)' if r['unstable'] else 'stable':<28} rows {r['rows']:>6} "
              f"gain {r['mean_gain']:+.4f} better {r['better_weeks']}/4 -> {'KEPT' if r['kept'] else 'not kept'}", flush=True)
    # combined model: risk score + PC-model device-health rate (stacked), vs the PC-model baseline and the risk alone
    if "combined" not in done:
        x = frame[base_cols].to_numpy(float)
        r_auc, c_auc, m_auc = [], [], []
        for lab, tr, va in SP.fold_masks(wk):
            fit = lambda xx, yy: E.build_predictor(cfg, profile=profile).fit(xx, yy)   # noqa: E731
            oof, _ = CAL.inner_oof(x[tr], y[tr], fit)
            model = fit(x[tr], y[tr])
            s_va = model.predict_proba(x[va])[:, 1]
            trf = frame[tr]
            p0 = trf["label_hw"].mean()
            g = trf.groupby("profile_model")["label_hw"].agg(["sum", "count"])
            sm = (g["sum"] + M_PRIOR * p0) / (g["count"] + M_PRIOR)
            r_tr = trf["profile_model"].map(sm).fillna(p0).to_numpy()
            r_va = frame.loc[va, "profile_model"].map(sm).fillna(p0).to_numpy()
            stack = LogisticRegression().fit(np.column_stack([oof, r_tr]), y[tr])
            c_va = stack.predict_proba(np.column_stack([s_va, r_va]))[:, 1]
            r_auc.append(float(roc_auc_score(y[va], s_va)))
            c_auc.append(float(roc_auc_score(y[va], c_va)))
            m_auc.append(float(roc_auc_score(y[va], r_va)))
        gains = [c - r for c, r in zip(c_auc, r_auc)]
        adopt, mean, n_better, rule = SP.addon_adopt(gains)
        done["combined"] = {"risk_fold_aucs": r_auc, "combined_fold_aucs": c_auc, "pc_model_baseline_fold_aucs": m_auc,
                            "gain_vs_risk": gains, "mean_gain_vs_risk": mean, "better_weeks": n_better,
                            "gain_vs_pc_model_baseline": float(np.mean(c_auc) - np.mean(m_auc)), "kept": bool(adopt),
                            "rule": rule}
        prog.write_text(json.dumps(done, indent=1, default=str))
    c = done["combined"]
    print(f"combined: risk {np.mean(c['risk_fold_aucs']):.4f}, PC-model baseline {np.mean(c['pc_model_baseline_fold_aucs']):.4f}, "
          f"combined {np.mean(c['combined_fold_aucs']):.4f} (gain vs risk {c['mean_gain_vs_risk']:+.4f}, "
          f"{c['better_weeks']}/4) -> {'KEPT' if c['kept'] else 'not kept'}")
    # v5.1 (23 Oct): a group that passes must pass again when both models are also told the PC's store sub-pull
    # (one-hot). The device-health rate differs ~18x between sub-pulls and extra-table coverage / values differ by
    # sub-pull, so a gain that disappears once the pull is known was pull identification, not device health.
    if SP.population() == "store":
        oh = pd.get_dummies(pd.Series(sub), prefix="pull").astype(float).to_numpy()
        for g in [g for g in groups if done.get(g, {}).get("kept") and "pull_known" not in done[g]]:
            f = load_group(g)
            jn = frame.merge(f, on=["host", "ref_date", "role"], how="left")
            r = done[g]
            gcols = [c for c in f.columns if c not in ("host", "ref_date", "role") and c not in LEAKY]
            use = [c for c in gcols if not (r["unstable"] and c.endswith(("has_data", "__days")))]
            rows = jn[f"{g}__has_data"].fillna(0).to_numpy() == 1 if r["unstable"] else np.ones(len(jn), bool)
            xb = np.column_stack([jn.loc[rows, base_cols].to_numpy(float), oh[rows]])
            xg = np.column_stack([xb, jn.loc[rows, use].to_numpy(float)])
            b = fold_scores(xb, y[rows], wk[rows], cfg, profile)
            sc = fold_scores(xg, y[rows], wk[rows], cfg, profile)
            gains = [sv - bv for sv, bv in zip(sc, b)]
            adopt, mean, n_better, rule = SP.addon_adopt([g_ for g_ in gains if not np.isnan(g_)])
            r["pull_known"] = {"baseline_fold_aucs": b, "with_group_fold_aucs": sc, "gains": gains, "mean_gain": mean,
                               "better_weeks": n_better, "passes": bool(adopt)}
            r["kept"] = bool(adopt)
            prog.write_text(json.dumps(done, indent=1, default=str))
            print(f"{g:<24} with the sub-pull known: gain {mean:+.4f} better {n_better}/4 -> "
                  f"{'KEPT' if adopt else 'not kept (gain was pull identification)'}", flush=True)
    kept = [g for g in groups if done.get(g, {}).get("kept")]
    ADDONS.parent.mkdir(parents=True, exist_ok=True)
    ADDONS.write_text(json.dumps({"kept_groups": kept, "combined_model": bool(c["kept"]), "left_out": sorted(LEFT_OUT),
                                  "run": str(run.relative_to(ROOT)), "decided": str(date.today())}, indent=1))
    (run / "addons.json").write_text(json.dumps(done, indent=1, default=str))
    print(f"kept groups: {kept or 'none'}; combined model: {c['kept']} -> {ADDONS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
