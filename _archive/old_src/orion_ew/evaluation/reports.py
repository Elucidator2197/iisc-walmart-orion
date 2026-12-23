"""Thesis result reports built from the saved prediction exports (THESIS_GAPS T15 onwards). No retraining.

Each report writes markdown + CSVs to outputs/thesis/results/ and a JSON of every number, so later steps
(RESULTS.json, figures, tables) read the same values.
"""

import json

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.reports")["RESULTS"]
N_DAYS = _cfg("evaluation", "reports")["N_DAYS"]
CAPACITY = _cfg("evaluation", "reports")["CAPACITY"]
MODEL = f"Model ({C.PREDICTOR['algorithm']})"
NAMES = _cfg("evaluation", "reports")["NAMES"]


def _name(col):
    if col in NAMES:
        return NAMES[col]
    return "Runner-up: " + col[4:].replace("_", " ").title() if col.startswith("alt_") else col


def _save(df, name):
    df.to_csv(RESULTS / f"{name}.csv", index=False)


def load_predictions():
    test = sorted(C.EVAL.glob("w*_predictions.parquet"))[-1]
    return pd.read_parquet(test), pd.read_parquet(C.EVAL / "oof_predictions.parquet")


def fleet_fraction(n_neg):
    """Share of one week's eligible no-ticket fleet that the week's sampled negatives stand for.

    Each control appears in ONE reference week, but in deployment every fleet device is scored every week, so the
    week's negatives are compared with the whole eligible fleet (devices passing the same min-coverage filter).
    """
    if not C.FLEET_NO_TICKET_DEVICES:
        return None, {}
    tr = pd.read_parquet(C.TRAINING_SET, columns=["host", "label_any"])
    dev = pd.read_parquet(C.DEVICES, columns=["host", "pool"])
    ticketed = set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna())
    clean = set(dev.loc[dev["pool"] == "control_pull", "host"]) - ticketed
    eligible_share = float(tr.loc[tr["label_any"] == 0, "host"].isin(clean).sum() / len(clean))
    eligible_fleet = C.FLEET_NO_TICKET_DEVICES * eligible_share
    info = {"fleet_orion_devices": C.FLEET_ORION_DEVICES, "fleet_no_ticket": C.FLEET_NO_TICKET_DEVICES,
            "eligible_share": eligible_share, "eligible_fleet": eligible_fleet, "negatives_in_week": int(n_neg),
            "neg_fraction": n_neg / eligible_fleet}
    return n_neg / eligible_fleet, info


def fleet_rows(y, other=None):
    """(control fraction, per-row negative fractions, info). D11: other-ticket negatives are all in the sample,
    so they stand for themselves (fraction 1); only the clean controls are a sample of the no-ticket fleet."""
    y = np.asarray(y)
    other = np.zeros(len(y), bool) if other is None else np.asarray(other, bool) & (y == 0)
    nf, info = fleet_fraction(int(((y == 0) & ~other).sum()))
    if nf is None:
        return None, None, info
    info["other_ticket_negatives"] = int(other.sum())
    return nf, np.where(other, 1.0, nf), info


def _other(df):
    return df["other_ticket"].to_numpy(bool) if "other_ticket" in df else None


def rq1_core(log=print, n_boot=2000):
    """RQ1: how well does the predictor rank and calibrate on the locked week, against baselines?"""
    RESULTS.mkdir(parents=True, exist_ok=True)
    df, oof = load_predictions()
    y, s, p = df["y"].to_numpy(int), df["score"].to_numpy(float), df["prob"].to_numpy(float)
    nf, nfw, finfo = fleet_rows(y, _other(df))
    log(f"[rq1] {len(y):,} devices, {y.sum()} positives ({df['fold'].iat[0]})")

    auc = EV.auc_with_ci(y, s, n_boot)
    ap = EV.pr_auc_with_ci(y, s, n_boot, neg_fraction=nfw)
    pk = EV.precision_at_k(y, s)
    cal_raw, rel_raw = EV.calibration_report(y, s)
    cal, rel = EV.calibration_report(y, p)
    tiers = EV.tier_report(y, p, n_days=N_DAYS, neg_fraction=nfw)
    others = [c for c in df.columns if c.startswith(("base_", "alt_"))]
    cmp = EV.compare_scores(y, {MODEL: s, **{_name(c): df[c].to_numpy(float) for c in others}},
                            reference=MODEL, n_boot=n_boot)
    by_issue = EV.recall_by_group(y, s, df["issue_type"].where(df["y"] == 1), top_k=int(y.sum()))

    # Subgroups need >= 30 positives; one week has too few, so the three out-of-sample weeks are pooled.
    pooled = pd.concat([oof, df], ignore_index=True)
    sub = []
    for col in ("hardware_model", "os"):
        for g, part in pooled.groupby(col):
            if part["y"].sum() >= 30 and (part["y"] == 0).sum() >= 30:
                a = EV.auc_with_ci(part["y"], part["score"], n_boot=1000)
                sub.append({"attribute": col, "group": g, "positives": int(part["y"].sum()),
                            "negatives": int((part["y"] == 0).sum()), "roc_auc": a["value"],
                            "ci_low": a["ci_low"], "ci_high": a["ci_high"]})
    sub = pd.DataFrame(sub)
    overall = EV.auc_with_ci(pooled["y"], pooled["score"], n_boot=1000)

    fleet_lines = []
    if nf:
        fp = EV.fleet_adjusted_precision(y, s, nfw, ks=(10, 25, 50, 100, 200, 500, 1000),
                                         thresholds=[t for t in EV.DEFAULT_TIERS.values()])
        cap = EV.precision_at_capacity(y, s, N_DAYS, alerts_per_day=CAPACITY, neg_fraction=nfw, n_boot=n_boot)
        pf = EV.prior_shift_adjust(p, EV.effective_neg_fraction(y, nfw))
        _save(fp, "rq1_fleet_precision")
        _save(cap, "rq1_capacity_fleet")
        n_other = finfo.get("other_ticket_negatives", 0)
        fleet_lines = ["## Fleet scale", "", f"Orion fleet {finfo['fleet_orion_devices']:,} devices, "
                       f"{finfo['fleet_no_ticket']:,} without a ticket; {finfo['eligible_share']:.1%} pass the "
                       f"min-coverage filter -> {finfo['eligible_fleet']:,.0f} eligible no-ticket devices per week. "
                       f"The week's {finfo['negatives_in_week']:,} sampled clean controls stand for them: negative "
                       f"sampling fraction {nf:.4f} (each control = {1 / nf:,.0f} fleet devices). All ticket devices "
                       "are included, so the positive fraction is 1"
                       + (f", and the week's {n_other:,} other-ticket negatives (D11) each stand for themselves."
                          if n_other else "."), "",
                       f"- Fleet PR-AUC {ap['fleet_value']:.4f} ({ap['fleet_ci_low']:.4f}-{ap['fleet_ci_high']:.4f}) vs "
                       f"fleet base rate {ap['fleet_base_rate']:.5f} = {ap['fleet_value'] / ap['fleet_base_rate']:.1f}x random.",
                       f"- Mean fleet probability after prior-shift correction: {pf.mean():.5f} (sample-calibrated "
                       f"mean {p.mean():.4f}).", "",
                       "**Precision among the top-k FLEET devices and at the tier cut-offs**", "",
                       EV._md(fp, index=False), "",
                       "**Precision at team capacity, fleet scale**", "", EV._md(cap, index=False), ""]

    for t, n in ((pk, "rq1_precision_at_k"), (rel_raw, "rq1_reliability_raw"), (rel, "rq1_reliability_platt"),
                 (tiers, "rq1_tiers"), (cmp, "rq1_model_vs_baselines"), (by_issue, "rq1_by_issue_type"),
                 (sub, "rq1_subgroups")):
        _save(t, n)

    beaten = cmp[(cmp["model"] != MODEL)]
    pcol = f"delong_p_vs_{MODEL}"
    sig = beaten[(beaten[pcol] < 0.05) & (beaten["roc_auc"] < auc["value"])]["model"].tolist()
    tied = beaten[beaten[pcol] >= 0.05]["model"].tolist()
    numbers = {"test": df["fold"].iat[0], "n": int(len(y)), "positives": int(y.sum()), "base_rate": float(y.mean()),
               "roc_auc": auc, "pr_auc": ap,
               "precision_at_k": pk.set_index("k").to_dict("index"),
               "calibration_raw": cal_raw, "calibration_platt": cal,
               "tiers": tiers.set_index("tier").to_dict("index"),
               "comparison": cmp.set_index("model").to_dict("index"),
               "significantly_beaten": sig, "not_significantly_different": tied,
               "by_issue_type": by_issue.set_index("group").to_dict("index"),
               "subgroups": sub.to_dict("records"), "pooled_out_of_sample_auc": overall,
               "fleet_scale": nf is not None, "fleet": finfo}
    (RESULTS / "rq1_core.json").write_text(json.dumps(numbers, indent=2, default=str))

    p25 = pk[pk["k"] == 25].iloc[0]
    lines = [
        "# RQ1 - Can device telemetry predict a device-health ticket before it is filed?", "",
        f"*Locked week {df['fold'].iat[0]}. Every number has a 95% CI (stratified bootstrap, {n_boot} resamples; "
        "Wilson for proportions). Scale: " + ("sample (test set) and fleet (all Orion devices), see the last section."
                                            if nf else
                                            "**sample** (case-control: all ticket devices + 10,000 healthy devices). "
                                            "Fleet-scale numbers need `FLEET_NO_TICKET_DEVICES` (T10).") + "*", "",
        "## Headline", "",
        f"- **ROC-AUC {auc['value']:.3f}** (95% CI {auc['ci_low']:.3f}-{auc['ci_high']:.3f}; DeLong "
        f"{auc['delong_ci_low']:.3f}-{auc['delong_ci_high']:.3f}); {auc['n_pos']} positives, {auc['n_neg']:,} controls.",
        f"- **PR-AUC {ap['value']:.3f}** (95% CI {ap['ci_low']:.3f}-{ap['ci_high']:.3f}) vs base rate "
        f"{ap['base_rate']:.3f} = {ap['value'] / ap['base_rate']:.1f}x random.",
        f"- **Top 25: {int(p25['true_positives'])}/25 correct = {p25['precision']:.0%}** (Wilson {p25['ci_low']:.0%}-"
        f"{p25['ci_high']:.0%}), lift {p25['lift']:.1f}x.",
        f"- Calibration (Platt): Brier {cal_raw['brier']:.4f} -> {cal['brier']:.4f}; ECE {cal_raw['ece']:.3f} -> "
        f"{cal['ece']:.3f}; mean predicted {cal['mean_predicted']:.3f} vs observed {cal['observed_rate']:.3f}.",
        f"- Significantly better than (DeLong p < 0.05): {', '.join(sig) or 'none'}.",
        f"- Not significantly different from: {', '.join(tied) or 'none'}.", "",
        "## Ranking vs baselines and the runner-up model", "",
        EV._md(cmp, index=False), "",
        "## Precision at k (sample)", "", EV._md(pk, index=False), "",
        "## Calibration", "", "Quantile bins (10).", "",
        f"- Raw score: Brier {cal_raw['brier']:.4f}, log loss {cal_raw['log_loss']:.4f}, ECE {cal_raw['ece']:.4f}, "
        f"MCE {cal_raw['mce']:.4f}",
        f"- Platt: Brier {cal['brier']:.4f}, log loss {cal['log_loss']:.4f}, ECE {cal['ece']:.4f}, MCE {cal['mce']:.4f}", "",
        "**Reliability, raw score**", "", EV._md(rel_raw, index=False), "",
        "**Reliability, Platt**", "", EV._md(rel, index=False), "",
        "## Risk tiers (calibrated probability bands)", "",
        f"`keeps_promise` = the tier's Wilson lower bound is at or above its cut-off. Alerts per day over {N_DAYS} days.", "",
        EV._md(tiers, index=False), "",
        "## By issue type (positives only; operating point = top-k with k = number of positives)", "",
        EV._md(by_issue, index=False), "",
        "## Subgroups (hardware model, OS) with >= 30 positives", "",
        "Pooled out-of-sample predictions from all three weeks (W35 and W36 cross-week, plus the locked week), "
        f"because one week has too few positives per group. Pooled overall AUC {overall['value']:.3f} "
        f"({overall['ci_low']:.3f}-{overall['ci_high']:.3f}).", "",
        EV._md(sub, index=False) if len(sub) else "_No group reaches 30 positives._", "",
        *fleet_lines,
    ]
    (RESULTS / "rq1_core.md").write_text("\n".join(lines), encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/rq1_core.md (+ CSVs, JSON)")
    return numbers


def capacity(log=print):
    """T18: if the team can work N alerts a day, how many are real and what share of tickets is caught?"""
    RESULTS.mkdir(parents=True, exist_ok=True)
    df, _ = load_predictions()
    y, s = df["y"].to_numpy(int), df["score"].to_numpy(float)
    nf, nfw, _ = fleet_rows(y, _other(df))
    parts = [EV.precision_at_capacity(y, s, N_DAYS, CAPACITY).assign(scale="sample")]
    if nf:
        parts.append(EV.precision_at_capacity(y, s, N_DAYS, CAPACITY, neg_fraction=nfw, n_boot=2000)
                     .assign(scale="fleet"))
    cap = pd.concat(parts, ignore_index=True)
    for i, r in cap.iterrows():   # Wilson CI on the sample rows behind each operating point
        n = min(int(r["alerts_total"]), len(y)) if r["scale"] == "sample" else None
        if n:
            k = int(round(r["precision"] * n))
            cap.loc[i, "ci_low"], cap.loc[i, "ci_high"] = EV.wilson_ci(k, n)
    _save(cap, "capacity")
    note = ("\nFleet rows: 'N alerts a day' means N real fleet devices; each sampled negative stands for "
            f"{1 / nf:,.0f} fleet devices, so fleet CIs are a stratified bootstrap (2000) and are wide. "
            "Sample rows use Wilson CIs.\n" if nf else
            "\n**Sample scale only.** Here 'N alerts a day' means N rows of the case-control sample (all ticket devices + "
            "10,000 healthy devices), which is far richer in tickets than the fleet. Fleet-scale rows appear once "
            "`FLEET_NO_TICKET_DEVICES` is set (T10).\n")
    text = ("# T18 - Capacity curve\n\n"
            f"*Locked week {df['fold'].iat[0]}, {N_DAYS} days. Precision = share of the alerts sent that were followed "
            "by a device-health ticket (Wilson 95% CI); recall = share of all such tickets caught.*\n" + note + "\n"
            + EV._md(cap, index=False) + "\n")
    (RESULTS / "capacity.md").write_text(text, encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/capacity.csv (+ .md)")
    return cap


def stability(log=print, n_boot=2000):
    """T19: does performance hold from one week to another?"""
    RESULTS.mkdir(parents=True, exist_ok=True)
    test, oof = load_predictions()
    rows = []
    for fold, part in list(oof.groupby("fold", sort=True)) + [(test["fold"].iat[0], test)]:
        y, s = part["y"].to_numpy(int), part["score"].to_numpy(float)
        a, ap = EV.auc_with_ci(y, s, n_boot), EV.pr_auc_with_ci(y, s, n_boot)
        rows.append({"train -> test": fold, "positives": int(y.sum()), "negatives": int((y == 0).sum()),
                     "roc_auc": a["value"], "roc_ci_low": a["ci_low"], "roc_ci_high": a["ci_high"],
                     "pr_auc": ap["value"], "pr_ci_low": ap["ci_low"], "pr_ci_high": ap["ci_high"],
                     "base_rate": ap["base_rate"], "pr_lift": ap["value"] / ap["base_rate"]})
    tab = pd.DataFrame(rows)
    _save(tab, "stability")
    spread = tab["roc_auc"].max() - tab["roc_auc"].min()
    text = ("# T19 - Week-pair stability\n\n*Same model and settings, trained on one period and tested on another. "
            f"95% CIs by stratified bootstrap ({n_boot} resamples).*\n\n" + EV._md(tab, index=False) +
            f"\n\nROC-AUC ranges over {spread:.3f} across the three pairs. "
            + ("The confidence intervals overlap, so the differences between weeks are within sampling noise.\n"
               if tab["roc_ci_low"].max() <= tab["roc_ci_high"].min() else
               "At least two intervals do not overlap: performance differs between weeks beyond sampling noise.\n"))
    (RESULTS / "stability.md").write_text(text, encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/stability.csv (+ .md)")
    return tab


def lead_time(log=print, gaps=range(1, 15), n_boot=2000):
    """T21: how far ahead can we warn? Retrain with the window ending N days before the reference date."""
    from orion_ew.features import features as F
    from orion_ew.models import model as M
    RESULTS.mkdir(parents=True, exist_ok=True)
    store = F.TelemetryStore()
    df, label = M.target_frame(pd.read_parquet(C.TRAINING_SET), M.PRIMARY)
    tr, te, weeks = M.time_split(df)
    y = df[label].to_numpy()
    mats = {}
    for g in gaps:
        x, cov = F.feature_matrix(store, df["host"].tolist(), [F.to_day(r) - g for r in df["ref_date"]],
                                  C.LEAD_TIME_WIDTH)
        mats[g] = (np.hstack([x, df[C.PROFILE_COLS].to_numpy()]) if C.PROFILE else x, cov >= C.MIN_COVERAGE // 2)
    common = te & np.logical_and.reduce([ok for _, ok in mats.values()])   # same test devices at every gap
    rows = []
    for g, (x, ok) in mats.items():
        s = M.fit(x[tr & ok], y[tr & ok]).predict_proba(x[common])[:, 1]
        a, ap = EV.auc_with_ci(y[common], s, n_boot), EV.pr_auc_with_ci(y[common], s, n_boot)
        rows.append({"days_ahead": g, "train_rows": int((tr & ok).sum()), "test_rows": int(common.sum()),
                     "test_positives": int(y[common].sum()),
                     "roc_auc": a["value"], "roc_ci_low": a["ci_low"], "roc_ci_high": a["ci_high"],
                     "pr_auc": ap["value"], "pr_ci_low": ap["ci_low"], "pr_ci_high": ap["ci_high"],
                     "pr_lift": ap["value"] / ap["base_rate"]})
        log(f"    {g:>2} days ahead: AUC {a['value']:.3f} ({a['ci_low']:.3f}-{a['ci_high']:.3f})")
    tab = pd.DataFrame(rows)
    _save(tab, "lead_time")
    best = tab.loc[tab["roc_auc"].idxmax()]
    held = tab[tab["roc_ci_high"] >= best["roc_auc"]]["days_ahead"]
    text = (f"# T21 - Lead time\n\n*Train {'+'.join(weeks[:-1])}, test {weeks[-1]}. For each N the model is retrained "
            f"with a {C.LEAD_TIME_WIDTH}-day telemetry window ending N days before the reference date. Every row is "
            f"scored on the same {int(common.sum()):,} test devices ({int(y[common].sum())} positives: those with enough "
            f"telemetry at every N), so rows are comparable. 95% CIs by stratified bootstrap ({n_boot}).*\n\n"
            + EV._md(tab, index=False) +
            f"\n\nBest ROC-AUC {best['roc_auc']:.3f} at {int(best['days_ahead'])} days ahead. "
            f"{len(held)} of {len(tab)} horizons have a CI that reaches it, i.e. are not distinguishable from the best. "
            f"At {int(tab['days_ahead'].max())} days ahead: {tab['roc_auc'].iat[-1]:.3f} "
            f"({tab['roc_ci_low'].iat[-1]:.3f}-{tab['roc_ci_high'].iat[-1]:.3f}).\n")
    (RESULTS / "lead_time.md").write_text(text, encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/lead_time.csv (+ .md)")
    return tab


def learning_curve(log=print, fracs=(0.25, 0.5, 0.75, 1.0), seeds=5, n_boot=2000):
    """T26: would more labelled weeks help? Train on stratified subsets of the training weeks, score the locked week."""
    from sklearn.metrics import average_precision_score, roc_auc_score
    from sklearn.model_selection import train_test_split
    from orion_ew.models import model as M
    RESULTS.mkdir(parents=True, exist_ok=True)
    df, label = M.target_frame(pd.read_parquet(C.TRAINING_SET), M.PRIMARY)
    df = df[df["source"] != "feedback"].reset_index(drop=True)
    tr, te, weeks = M.time_split(df)
    y = df[label].to_numpy()
    tr_idx = np.flatnonzero(tr)
    variants = ({"Full model (telemetry + profile)": (C.MODEL_COLS, True), "Telemetry only": (C.FEATURE_COLS, False)}
                if C.PROFILE else {"Full model (telemetry only; profile not adopted)": (C.FEATURE_COLS, False)})
    rows = []
    for name, (cols, profile) in variants.items():
        x = df[cols].to_numpy()
        for frac in fracs:
            for k in range(seeds):
                idx = tr_idx if frac == 1.0 else train_test_split(
                    tr_idx, train_size=frac, stratify=y[tr_idx], random_state=C.RANDOM_STATE + k)[0]
                s = M.fit(x[idx], y[idx], profile=profile).predict_proba(x[te])[:, 1]
                rows.append({"variant": name, "fraction": frac, "seed": k, "train_rows": len(idx),
                             "train_positives": int(y[idx].sum()), "roc_auc": roc_auc_score(y[te], s),
                             "pr_auc": average_precision_score(y[te], s), "_s": s})
                if frac == 1.0:
                    break   # the full set is the same for every seed
            r = [v for v in rows if v["variant"] == name and v["fraction"] == frac]
            log(f"    {name:<34} {frac:>4.0%}: AUC {np.mean([v['roc_auc'] for v in r]):.3f}")
    long = pd.DataFrame(rows)
    full = {n: long[(long["variant"] == n) & (long["fraction"] == 1.0)]["_s"].iat[0] for n in variants}
    ci = {n: EV.auc_with_ci(y[te], s, n_boot) for n, s in full.items()}
    long = long.drop(columns="_s")
    tab = (long.groupby(["variant", "fraction"])
           .agg(train_rows=("train_rows", "mean"), train_positives=("train_positives", "mean"),
                runs=("seed", "count"), roc_auc=("roc_auc", "mean"), roc_sd=("roc_auc", "std"),
                roc_min=("roc_auc", "min"), roc_max=("roc_auc", "max"),
                pr_auc=("pr_auc", "mean"), pr_sd=("pr_auc", "std")).reset_index())
    tab.to_csv(RESULTS / "learning_curve.csv", index=False)
    long.to_csv(RESULTS / "learning_curve_runs.csv", index=False)
    lines = [f"# T26 - Learning curve\n\n*Train on a stratified {', '.join(f'{f:.0%}' for f in fracs)} of the training "
             f"weeks ({'+'.join(weeks[:-1])}), {seeds} random subsets each, and score the locked week {weeks[-1]} "
             "(analysis only; nothing is selected). Same algorithm and settings as the product. sd = spread over the "
             f"subsets; the 100% row has one run. 95% CI at 100%: stratified bootstrap ({n_boot}).*\n",
             EV._md(tab, index=False), ""]
    for n in variants:
        t = tab[tab["variant"] == n].set_index("fraction")
        g_half, g_last = t["roc_auc"].iat[-1] - t["roc_auc"].iat[1], t["roc_auc"].iat[-1] - t["roc_auc"].iat[-2]
        lines.append(f"- **{n}:** 100% data AUC {ci[n]['value']:.3f} ({ci[n]['ci_low']:.3f}-{ci[n]['ci_high']:.3f}). "
                     f"Gain from 50% to 100%: {g_half:+.3f}; from 75% to 100%: {g_last:+.3f}. "
                     + ("Still rising at 100%: more labelled weeks should help."
                        if g_last > max(0.005, 2 * t["roc_sd"].iat[-2]) else
                        "Flat at the top: more weeks of the same data are unlikely to move ROC-AUC much."))
    (RESULTS / "learning_curve.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/learning_curve.csv (+ .md)")
    return tab
