#!/usr/bin/env python3
"""Log Prompt 13 study results (items 0-11 plus pull/retired) to all_results.csv."""

import csv
import json
import os
from pathlib import Path

DATE = "2026-10-24"
ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "outputs" / "results" / "all_results.csv"
HEADER = [
    "date", "prompt", "study", "what_was_tried", "setting_and_value",
    "population", "fold_or_week", "metric", "score", "decision",
    "source_file", "seed",
]


def load(relpath):
    p = ROOT / relpath
    with open(p) as f:
        return json.load(f)


def r(prompt, study, what, setting, pop, fold, metric, score, decision, src, seed=""):
    """Build one row dict."""
    return {
        "date": DATE,
        "prompt": prompt,
        "study": study,
        "what_was_tried": what,
        "setting_and_value": setting,
        "population": pop,
        "fold_or_week": str(fold) if fold != "" else "",
        "metric": metric,
        "score": score,
        "decision": decision,
        "source_file": src,
        "seed": seed,
    }


# ── Item 0: caller link ─────────────────────────────────────────────
def item0():
    src = "runs/2026-10-24_caller_link/caller_link_results.json"
    d = load(src)
    rows = []
    prompt = "13 caller link"
    decision = "not adopted"

    # match rates
    for form, vals in d["match_rates_on_name_linked"].items():
        rows.append(r(prompt, "0 caller link match rates", "match rate by form",
                       form, "name-linked tickets", "",
                       "match_rate", vals["rate"], decision, src))
        rows.append(r(prompt, "0 caller link match rates", "match rate by form",
                       form, "name-linked tickets", "",
                       "total_name_linked", vals["total_name_linked"], decision, src))
        rows.append(r(prompt, "0 caller link match rates", "match rate by form",
                       form, "name-linked tickets", "",
                       "matches_some_user", vals["matches_some_user"], decision, src))

    # experiments
    for exp_name, exp in d["experiments"].items():
        rows.append(r(prompt, "0 caller link experiments", f"link strategy: {exp_name}",
                       exp_name, "all tickets", "",
                       "total_linked", exp["total_linked"], decision, src))
        rows.append(r(prompt, "0 caller link experiments", f"link strategy: {exp_name}",
                       exp_name, "all tickets", "",
                       "precision_vs_name", exp["precision_vs_name"]["precision"], decision, src))
        rows.append(r(prompt, "0 caller link experiments", f"link strategy: {exp_name}",
                       exp_name, "all tickets", "",
                       "new_links", exp["new_links"], decision, src))
        rows.append(r(prompt, "0 caller link experiments", f"link strategy: {exp_name}",
                       exp_name, "all tickets", "",
                       "dh_linked", exp["dh_linked"], decision, src))
        rows.append(r(prompt, "0 caller link experiments", f"link strategy: {exp_name}",
                       exp_name, "all tickets", "",
                       "dh_new", exp["dh_new"], decision, src))
        # form precision
        for form, fp in exp.get("form_precision", {}).items():
            rows.append(r(prompt, "0 caller link experiments",
                           f"link strategy: {exp_name} form precision",
                           f"{exp_name}/{form}", "all tickets", "",
                           "precision", fp["precision"], decision, src))

    # device health per week
    for wk in d["device_health_per_week"]:
        rows.append(r(prompt, "0 caller link DH per week", "DH tickets with caller link",
                       "caller_new_closest", "DH tickets", wk["iso_week"],
                       "caller_new_closest", wk["caller_new_closest"], decision, src))
        rows.append(r(prompt, "0 caller link DH per week", "DH tickets with caller link",
                       "total_dh", "DH tickets", wk["iso_week"],
                       "total_dh", wk["total_dh"], decision, src))

    return rows


# ── Item 1: data checks ─────────────────────────────────────────────
def item1():
    src = "runs/2026-10-24_studies/item1_data_checks.json"
    d = load(src)
    rows = []
    prompt = "13 data checks"
    decision = "checks passed"

    # 1a time zones
    tz = d["1a_time_zones"]
    rows.append(r(prompt, "1a time zones", "window violation count",
                   "telemetry vs ticket alignment", "all examples", "",
                   "window_violation_count", tz["window_violation_count"], decision, src))
    rows.append(r(prompt, "1a time zones", "gap leak count",
                   "telemetry vs ticket alignment", "all examples", "",
                   "gap_leak_count", tz["gap_leak_count"], decision, src))

    # 1b value ranges
    vr = d["1b_value_ranges"]
    rows.append(r(prompt, "1b value ranges", "telemetry value range check",
                   f"week={vr['week']}", "sampled fleet", "",
                   "total_rows", vr["total_rows"], decision, src))
    rows.append(r(prompt, "1b value ranges", "telemetry value range check",
                   f"week={vr['week']}", "sampled fleet", "",
                   "metrics_checked", vr["metrics_checked"], decision, src))
    for mname, mdata in vr["per_metric"].items():
        rows.append(r(prompt, "1b value ranges", f"metric range: {mname}",
                       mname, "sampled fleet", "",
                       "pct_missing", mdata["pct_missing"], decision, src))
        rows.append(r(prompt, "1b value ranges", f"metric range: {mname}",
                       mname, "sampled fleet", "",
                       "observed_mean", mdata["observed_mean"], decision, src))
        rows.append(r(prompt, "1b value ranges", f"metric range: {mname}",
                       mname, "sampled fleet", "",
                       "observed_min", mdata["observed_min"], decision, src))
        rows.append(r(prompt, "1b value ranges", f"metric range: {mname}",
                       mname, "sampled fleet", "",
                       "observed_max", mdata["observed_max"], decision, src))
        ab = mdata.get("above_physical_max", 0)
        rows.append(r(prompt, "1b value ranges", f"metric range: {mname}",
                       mname, "sampled fleet", "",
                       "above_physical_max", ab, decision, src))

    # 1c macs/vms
    mv = d["1c_macs_vms"]
    for k, v in mv.items():
        if isinstance(v, (int, float)):
            rows.append(r(prompt, "1c macs and VMs", "mac/vm population check",
                           k, "fleet", "",
                           k, v, decision, src))

    return rows


# ── Item 2: label horizon ───────────────────────────────────────────
def item2():
    src = "runs/2026-10-24_studies/item2_label_horizon.json"
    d = load(src)
    rows = []
    prompt = "13 label horizon"
    best = d["best_horizon"]
    decision = f"best horizon={best}d; current not best"

    for hkey, hdata in d["horizons"].items():
        for fd in hdata["folds"]:
            if fd.get("skip"):
                continue
            for m in ["auc", "p@50", "p@100"]:
                if m in fd:
                    rows.append(r(prompt, "2 label horizon", f"horizon={hkey}d",
                                   f"horizon={hkey}d gap={d['gap_days']}d",
                                   "sampled examples", f"fold {fd['fold']}",
                                   m, fd[m], decision, src))
        rows.append(r(prompt, "2 label horizon", f"horizon={hkey}d mean",
                       f"horizon={hkey}d gap={d['gap_days']}d",
                       "sampled examples", "mean",
                       "mean_auc", hdata["mean_auc"], decision, src))
    return rows


# ── Item 3: warning gap ─────────────────────────────────────────────
def item3():
    src = "runs/2026-10-24_studies/item3_warning_gap.json"
    d = load(src)
    rows = []
    prompt = "13 warning gap"
    best = d["best_gap"]
    decision = f"best gap={best}d; current not best"

    for gkey, gdata in d["gaps"].items():
        for fd in gdata["folds"]:
            if fd.get("skip"):
                continue
            for m in ["auc", "p@50", "p@100"]:
                if m in fd:
                    rows.append(r(prompt, "3 warning gap", f"gap={gkey}d",
                                   f"gap={gkey}d horizon={d['horizon_days']}d",
                                   "sampled examples", f"fold {fd['fold']}",
                                   m, fd[m], decision, src))
        rows.append(r(prompt, "3 warning gap", f"gap={gkey}d mean",
                       f"gap={gkey}d horizon={d['horizon_days']}d",
                       "sampled examples", "mean",
                       "mean_auc", gdata["mean_auc"], decision, src))
    return rows


# ── Item 4: sampling ────────────────────────────────────────────────
def item4():
    src = "runs/2026-10-24_studies/item4_sampling.json"
    d = load(src)
    rows = []
    prompt = "13 sampling"
    best = d["best_ratio"]
    decision = f"best ratio={best}:1; current not best"

    for rkey, rdata in d["ratios"].items():
        for fd in rdata["folds"]:
            for m in ["auc", "p@50", "p@100"]:
                if m in fd:
                    rows.append(r(prompt, "4 sampling ratio", f"ratio={rkey}:1",
                                   f"healthy:failure={rkey}:1",
                                   "sampled examples", f"fold {fd['fold']}",
                                   m, fd[m], decision, src))
        rows.append(r(prompt, "4 sampling ratio", f"ratio={rkey}:1 mean",
                       f"healthy:failure={rkey}:1",
                       "sampled examples", "mean",
                       "mean_auc", rdata["mean_auc"], decision, src))

    # all_pcs baseline
    ap = d["all_pcs"]
    for m in ["auc", "p@50", "p@100"]:
        if m in ap:
            rows.append(r(prompt, "4 sampling ratio", "all PCs (no sampling)",
                           f"effective_ratio={ap['effective_ratio']:.1f}:1",
                           "sampled examples", f"fold {ap['fold']}",
                           m, ap[m], decision, src))
    return rows


# ── Item 5: selection metric ────────────────────────────────────────
def item5():
    src = "runs/2026-10-24_studies/item5_selection_metric.json"
    d = load(src)
    rows = []
    prompt = "13 selection metric"
    decision = "AUC and AP winners differ; rank corr strong (0.93)"

    # top5 by AUC
    for entry in d["top5_by_auc"]:
        rows.append(r(prompt, "5 selection metric", f"top by AUC rank {entry['rank']}",
                       f"{entry['family']} rank={entry['rank']}",
                       "all tuning settings", "",
                       "mean_auc", entry["mean_auc"], decision, src))
        rows.append(r(prompt, "5 selection metric", f"top by AUC rank {entry['rank']}",
                       f"{entry['family']} rank={entry['rank']}",
                       "all tuning settings", "",
                       "mean_ap", entry["mean_ap"], decision, src))

    # top5 by AP
    for entry in d["top5_by_ap"]:
        rows.append(r(prompt, "5 selection metric", f"top by AP rank {entry['rank']}",
                       f"{entry['family']} rank={entry['rank']}",
                       "all tuning settings", "",
                       "mean_ap", entry["mean_ap"], decision, src))
        rows.append(r(prompt, "5 selection metric", f"top by AP rank {entry['rank']}",
                       f"{entry['family']} rank={entry['rank']}",
                       "all tuning settings", "",
                       "mean_auc", entry["mean_auc"], decision, src))

    # family level
    for entry in d["family_level"]["top5_by_auc"]:
        rows.append(r(prompt, "5 selection metric family level", f"family best AUC rank {entry['rank']}",
                       entry["family"], "family best settings", "",
                       "mean_auc", entry["mean_auc"], decision, src))

    # rank correlation
    rc = d["rank_correlation"]
    rows.append(r(prompt, "5 selection metric", "rank correlation AUC vs AP",
                   "spearman", "all tuning settings", "",
                   "spearman_rho", rc["spearman_rho"], decision, src))

    # total settings
    rows.append(r(prompt, "5 selection metric", "tuning grid size",
                   "total_settings", "all tuning settings", "",
                   "total_settings_evaluated", d["total_settings_evaluated"], decision, src))

    return rows


# ── Item 6: baselines ───────────────────────────────────────────────
def item6():
    src = "runs/2026-10-24_studies/item6_baselines.json"
    d = load(src)
    rows = []
    prompt = "13 baselines"
    decision = "model beats all rule baselines"

    # per-fold per-rule AUC
    for fdata in d["per_fold_auc"]:
        fold = fdata["fold"]
        for rule_name, rule_vals in fdata["rules"].items():
            if "auc" in rule_vals:
                rows.append(r(prompt, "6 baselines", f"rule: {rule_name}",
                               rule_name, "sampled examples", f"fold {fold}",
                               "auc", rule_vals["auc"], decision, src))

    # mean AUC across folds
    for rule_name, mean_auc in d["mean_auc_across_folds"].items():
        rows.append(r(prompt, "6 baselines", f"rule: {rule_name} mean",
                       rule_name, "sampled examples", "mean",
                       "mean_auc", mean_auc, decision, src))

    # model gain over rules
    for rule_name, gain in d["model_gain_over_rules"].items():
        rows.append(r(prompt, "6 baselines", f"model gain over {rule_name}",
                       rule_name, "sampled examples", "",
                       "model_gain_auc", gain["model_gain"], decision, src))
        rows.append(r(prompt, "6 baselines", f"model gain over {rule_name}",
                       rule_name, "sampled examples", "",
                       "rule_auc", gain["rule_auc"], decision, src))

    # upper bound (any ticket)
    ub = d["upper_bound_any_ticket"]
    for i, auc in enumerate(ub["per_fold_auc"]):
        rows.append(r(prompt, "6 baselines", "upper bound: any ticket predicts hw",
                       "label_any -> label_hw", "sampled examples", f"fold {i}",
                       "auc", auc, decision, src))
    rows.append(r(prompt, "6 baselines", "upper bound: any ticket predicts hw mean",
                   "label_any -> label_hw", "sampled examples", "mean",
                   "mean_auc", ub["mean_auc"], decision, src))

    # list-level top50 precision by rule per fold
    for fdata in d["list_level_top50"]:
        fold = fdata["fold"]
        for rule_name, rule_vals in fdata["rules"].items():
            rows.append(r(prompt, "6 baselines list-level", f"top-50 precision: {rule_name}",
                           rule_name, "sampled examples", f"fold {fold}",
                           "precision_at_50", rule_vals["precision_at_50"], decision, src))
            if "lift_over_random" in rule_vals:
                rows.append(r(prompt, "6 baselines list-level", f"top-50 lift: {rule_name}",
                               rule_name, "sampled examples", f"fold {fold}",
                               "lift_over_random", rule_vals["lift_over_random"], decision, src))

    # quota vs plain top50
    for fdata in d["quota_vs_plain"]:
        fold = fdata["fold"]
        rows.append(r(prompt, "6 baselines quota", "quota list precision",
                       "quota_list", "sampled examples", f"fold {fold}",
                       "precision_at_50", fdata["quota_list"]["precision"], decision, src))
        rows.append(r(prompt, "6 baselines quota", "plain top-50 precision",
                       "plain_top50", "sampled examples", f"fold {fold}",
                       "precision_at_50", fdata["plain_top50"]["precision"], decision, src))

    return rows


# ── Item 7: segment models ──────────────────────────────────────────
def item7():
    src = "runs/2026-10-24_studies/item7_segment_models.json"
    d = load(src)
    rows = []
    prompt = "13 segment models"
    decision = "keep single model; segments not helpful"

    # one model baseline
    base = d["one_model_baseline"]
    for i, auc in enumerate(base["fold_aucs"]):
        rows.append(r(prompt, "7 segment models", "one model baseline",
                       "single model no segments", "sampled examples", f"fold {i}",
                       "auc", auc, decision, src))
    rows.append(r(prompt, "7 segment models", "one model baseline mean",
                   "single model no segments", "sampled examples", "mean",
                   "mean_auc", base["mean_auc"], decision, src))

    # one model with segment features
    seg = d["one_model_with_segments"]
    for i, auc in enumerate(seg["fold_aucs"]):
        rows.append(r(prompt, "7 segment models", "one model + segment features",
                       "single model + chassis/mfr/model", "sampled examples", f"fold {i}",
                       "auc", auc, decision, src))
    rows.append(r(prompt, "7 segment models", "one model + segment features mean",
                   "single model + chassis/mfr/model", "sampled examples", "mean",
                   "mean_auc", seg["mean_auc"], decision, src))

    # one model with profiles
    prof = d["one_model_with_profiles"]
    for i, auc in enumerate(prof["fold_aucs"]):
        rows.append(r(prompt, "7 segment models", "one model + profile features",
                       "single model + profile columns", "sampled examples", f"fold {i}",
                       "auc", auc, decision, src))
    rows.append(r(prompt, "7 segment models", "one model + profile features mean",
                   "single model + profile columns", "sampled examples", "mean",
                   "mean_auc", prof["mean_auc"], decision, src))

    # separate by chassis
    for chassis, cdata in d["separate_models"]["by_chassis"].items():
        for i, auc in enumerate(cdata["fold_aucs"]):
            rows.append(r(prompt, "7 segment models", f"separate model: {chassis}",
                           f"chassis={chassis}", "sampled examples", f"fold {i}",
                           "auc", auc, decision, src))
        rows.append(r(prompt, "7 segment models", f"separate model: {chassis} mean",
                       f"chassis={chassis}", "sampled examples", "mean",
                       "mean_auc", cdata["mean_auc"], decision, src))

    # per-segment chassis from one model (Desktop/Laptop AUC)
    for chassis, cdata in base["per_segment_chassis"].items():
        rows.append(r(prompt, "7 segment models", f"one model on {chassis}",
                       f"single model eval on {chassis}", "sampled examples", "mean",
                       "mean_auc", cdata["mean_auc"], decision, src))

    # summary deltas
    sm = d["summary"]
    rows.append(r(prompt, "7 segment models", "delta segments vs baseline",
                   "segment features", "sampled examples", "",
                   "delta_auc", sm["delta_segments_vs_baseline"], decision, src))
    rows.append(r(prompt, "7 segment models", "delta profiles vs baseline",
                   "profile features", "sampled examples", "",
                   "delta_auc", sm["delta_profiles_vs_baseline"], decision, src))

    return rows


# ── Item 8: known problem window ────────────────────────────────────
def item8():
    src = "runs/2026-10-24_studies/item8_known_problem.json"
    d = load(src)
    rows = []
    prompt = "13 known problem"
    decision = "14d default is fine; negligible impact"

    for wkey, wdata in d["per_window"].items():
        for fd in wdata["folds"]:
            fold = fd["fold"]
            for m in ["auc_after", "p@50_after", "p@100_after", "recall"]:
                if m in fd:
                    rows.append(r(prompt, "8 known problem window", f"window={wkey}d",
                                   f"exclusion_window={wkey}d",
                                   "sampled examples", f"fold {fold}",
                                   m, fd[m], decision, src))
        rows.append(r(prompt, "8 known problem window", f"window={wkey}d mean",
                       f"exclusion_window={wkey}d",
                       "sampled examples", "mean",
                       "mean_auc_after", wdata["mean_auc_after"], decision, src))
        rows.append(r(prompt, "8 known problem window", f"window={wkey}d mean",
                       f"exclusion_window={wkey}d",
                       "sampled examples", "mean",
                       "mean_recall", wdata["mean_recall"], decision, src))
        rows.append(r(prompt, "8 known problem window", f"window={wkey}d mean",
                       f"exclusion_window={wkey}d",
                       "sampled examples", "mean",
                       "pct_dh_hidden", wdata["pct_dh_hidden"], decision, src))

    # no window baseline
    nw = d["no_window"]
    for fd in nw["folds"]:
        rows.append(r(prompt, "8 known problem window", "no window (baseline)",
                       "no exclusion window", "sampled examples", f"fold {fd['fold']}",
                       "auc", fd["auc"], decision, src))
    rows.append(r(prompt, "8 known problem window", "no window (baseline) mean",
                   "no exclusion window", "sampled examples", "mean",
                   "mean_auc", nw["mean_auc"], decision, src))

    # fleet level
    fl = d["fleet_level_analysis"]
    for wkey in ["7d", "14d", "30d"]:
        wd = fl[wkey]
        rows.append(r(prompt, "8 known problem fleet level", f"fleet window={wkey}",
                       f"exclusion_window={wkey}", f"fleet ({fl['population_size']} PCs)", "",
                       "pcs_with_recent_dh_ticket", wd["pcs_with_recent_dh_ticket"], decision, src))
        rows.append(r(prompt, "8 known problem fleet level", f"fleet window={wkey}",
                       f"exclusion_window={wkey}", f"fleet ({fl['population_size']} PCs)", "",
                       "repeat_offenders_next_14d", wd["repeat_offenders_next_14d"], decision, src))
        rows.append(r(prompt, "8 known problem fleet level", f"fleet window={wkey}",
                       f"exclusion_window={wkey}", f"fleet ({fl['population_size']} PCs)", "",
                       "repeat_rate_pct", wd["repeat_rate"], decision, src))

    return rows


# ── Item 9: noise level ─────────────────────────────────────────────
def item9():
    src = "runs/2026-10-24_studies/item9_noise_level.json"
    d = load(src)
    rows = []
    prompt = "13 noise level"
    decision = "switching threshold too small; profile gain significant but below +0.02 hurdle"

    # marginal noise
    mn = d["marginal_noise"]
    rows.append(r(prompt, "9 noise level", "marginal noise across folds",
                   f"n_tree_settings={mn['n_tree_settings']}", "all tuning settings", "",
                   "median_se", mn["median_se"], decision, src))
    rows.append(r(prompt, "9 noise level", "marginal noise across folds",
                   f"n_tree_settings={mn['n_tree_settings']}", "all tuning settings", "",
                   "median_ci_width", mn["median_ci_width"], decision, src))

    # paired noise
    pn = d["paired_noise"]
    rows.append(r(prompt, "9 noise level", "paired noise (difference between settings)",
                   f"n_pairs_top20={pn['n_pairs_top20']}", "top-20 settings", "",
                   "median_paired_se", pn["median_paired_se"], decision, src))
    rows.append(r(prompt, "9 noise level", "paired noise (difference between settings)",
                   f"profile_addon", "add-on experiment", "",
                   "profile_addon_se", pn["profile_addon_se"], decision, src))
    rows.append(r(prompt, "9 noise level", "paired noise (difference between settings)",
                   f"onset_addon", "add-on experiment", "",
                   "onset_addon_se", pn["onset_addon_se"], decision, src))

    # winner bootstrap
    wb = d["winner_bootstrap"]
    rows.append(r(prompt, "9 noise level", f"winner bootstrap ({wb['family']})",
                   wb["family"], "winner setting", "",
                   "mean_auc", wb["mean_auc"], decision, src))
    rows.append(r(prompt, "9 noise level", f"winner bootstrap ({wb['family']})",
                   wb["family"], "winner setting", "",
                   "bootstrap_se", wb["bootstrap_se"], decision, src))
    rows.append(r(prompt, "9 noise level", f"winner bootstrap ({wb['family']})",
                   wb["family"], "winner setting", "",
                   "bootstrap_ci95_lo", wb["bootstrap_ci95"][0], decision, src))
    rows.append(r(prompt, "9 noise level", f"winner bootstrap ({wb['family']})",
                   wb["family"], "winner setting", "",
                   "bootstrap_ci95_hi", wb["bootstrap_ci95"][1], decision, src))

    # winner vs runner up
    wvr = d["winner_vs_runner_up"]
    rows.append(r(prompt, "9 noise level", f"{wvr['winner']} vs {wvr['runner_up']}",
                   f"{wvr['winner']} - {wvr['runner_up']}", "top-2 settings", "",
                   "auc_difference", wvr["difference"], decision, src))
    rows.append(r(prompt, "9 noise level", f"{wvr['winner']} vs {wvr['runner_up']}",
                   f"{wvr['winner']} - {wvr['runner_up']}", "top-2 settings", "",
                   "se_of_difference", wvr["se_of_difference"], decision, src))
    rows.append(r(prompt, "9 noise level", f"{wvr['winner']} vs {wvr['runner_up']}",
                   f"{wvr['winner']} - {wvr['runner_up']}", "top-2 settings", "",
                   "significant", 1 if wvr["significant"] else 0, decision, src))

    # threshold validation
    for tk, tv in d["threshold_validation"].items():
        rows.append(r(prompt, "9 noise level", f"threshold check: {tk}",
                       f"threshold={tv['threshold']}", "all tuning settings", "",
                       "ratio_to_se", tv["ratio_to_se"], decision, src))

    # profile gain test
    pg = d["profile_gain_test"]
    rows.append(r(prompt, "9 noise level", "profile gain statistical test",
                   "profile features add-on", "add-on experiment", "",
                   "mean_gain", pg["mean_gain"], decision, src))
    rows.append(r(prompt, "9 noise level", "profile gain statistical test",
                   "profile features add-on", "add-on experiment", "",
                   "se_gain", pg["se_gain"], decision, src))
    rows.append(r(prompt, "9 noise level", "profile gain statistical test",
                   "profile features add-on", "add-on experiment", "",
                   "significant_at_95pct", 1 if pg["significant_at_95pct"] else 0, decision, src))
    rows.append(r(prompt, "9 noise level", "profile gain statistical test",
                   "profile features add-on", "add-on experiment", "",
                   "meets_addon_threshold", 1 if pg["meets_addon_threshold"] else 0, decision, src))

    # onset gain test
    og = d["onset_gain_test"]
    rows.append(r(prompt, "9 noise level", "onset gain statistical test",
                   "onset features add-on", "add-on experiment", "",
                   "mean_gain", og["mean_gain"], decision, src))
    rows.append(r(prompt, "9 noise level", "onset gain statistical test",
                   "onset features add-on", "add-on experiment", "",
                   "significant_at_95pct", 1 if og["significant_at_95pct"] else 0, decision, src))

    return rows


# ── Item 10: summaries ──────────────────────────────────────────────
def item10():
    src = "runs/2026-10-24_studies/item10_summaries.json"
    d = load(src)
    rows = []
    prompt = "13 summaries"
    decision = "no add-on adopted; slope and cusum most important"

    # baseline
    bl = d["baseline"]
    for i, auc in enumerate(bl["fold_aucs"]):
        rows.append(r(prompt, "10 summaries", "baseline (all 135 features)",
                       f"n_features={bl['n_features']}", "sampled examples", f"fold {i}",
                       "auc", auc, decision, src))
    rows.append(r(prompt, "10 summaries", "baseline (all 135 features) mean",
                   f"n_features={bl['n_features']}", "sampled examples", "mean",
                   "mean_auc", bl["mean_auc"], decision, src))

    # ablation
    for entry in d["ablation"]["ranking"]:
        rows.append(r(prompt, "10 summaries ablation", f"remove {entry['summary_type']}",
                       f"rank={entry['rank']} removed={entry['summary_type']}",
                       "sampled examples", "",
                       "auc_drop", entry["auc_drop"], decision, src))
        rows.append(r(prompt, "10 summaries ablation", f"remove {entry['summary_type']}",
                       f"rank={entry['rank']} removed={entry['summary_type']}",
                       "sampled examples", "",
                       "mean_auc", entry["mean_auc"], decision, src))

    # add-ons
    for addon_name, adata in d["addons"].items():
        for i, auc in enumerate(adata["fold_aucs"]):
            rows.append(r(prompt, "10 summaries add-on", f"add-on: {addon_name}",
                           f"added={adata['features_added']} features",
                           "sampled examples", f"fold {i}",
                           "auc", auc, decision, src))
        rows.append(r(prompt, "10 summaries add-on", f"add-on: {addon_name}",
                       f"added={adata['features_added']} features",
                       "sampled examples", "mean",
                       "mean_auc", adata["mean_auc"], decision, src))
        rows.append(r(prompt, "10 summaries add-on", f"add-on: {addon_name}",
                       f"added={adata['features_added']} features",
                       "sampled examples", "",
                       "mean_gain", adata["mean_gain"], decision, src))
        rows.append(r(prompt, "10 summaries add-on", f"add-on: {addon_name}",
                       f"added={adata['features_added']} features",
                       "sampled examples", "",
                       "passes_addon_rule", 1 if adata["passes_addon_rule"] else 0, decision, src))

    return rows


# ── Item 11: model age ──────────────────────────────────────────────
def item11():
    src = "runs/2026-10-24_studies/item11_model_age.json"
    d = load(src)
    rows = []
    prompt = "13 model age"
    decision = "decay detected; weekly/biweekly retraining recommended"

    # aged model results
    for entry in d["aged_model_results"]:
        rows.append(r(prompt, "11 model age", f"aged model (train {entry['last_train_week']})",
                       f"train={entry['train_weeks']} weeks_after={entry['weeks_after_training']}",
                       "sampled examples", entry["score_week"],
                       "auc", entry["auc"], decision, src))

    # fresh model results
    for entry in d["fresh_model_results"]:
        rows.append(r(prompt, "11 model age", f"fresh model (train {entry['last_train_week']})",
                       f"train={entry['train_weeks']} weeks_after={entry['weeks_after_training']}",
                       "sampled examples", entry["score_week"],
                       "auc", entry["auc"], decision, src))

    # AUC by weeks after training
    for age, stats in d["auc_by_weeks_after_training"].items():
        rows.append(r(prompt, "11 model age", f"mean AUC at age {age} weeks",
                       f"weeks_after_training={age}", "sampled examples", "",
                       "mean_auc", stats["mean_auc"], decision, src))

    # aged vs fresh comparison
    for comp in d["aged_vs_fresh_comparison"]:
        rows.append(r(prompt, "11 model age", f"aged vs fresh delta",
                       f"train={comp['train_weeks']} age={comp['weeks_after_training']}w",
                       "sampled examples", comp["score_week"],
                       "delta_auc", comp["delta_auc"], decision, src))

    # decay trajectories
    for tset, tdata in d["decay_trajectories"].items():
        rows.append(r(prompt, "11 model age", f"decay trajectory (train {tset})",
                       f"train={tset}", "sampled examples", "",
                       "slope_per_week", tdata["slope_per_week"], decision, src))

    # summary
    sm = d["summary"]
    rows.append(r(prompt, "11 model age", "overall decay summary",
                   "all trajectories", "sampled examples", "",
                   "mean_auc_slope_per_week", sm["mean_auc_slope_per_week"], decision, src))
    rows.append(r(prompt, "11 model age", "overall decay summary",
                   "all trajectories", "sampled examples", "",
                   "mean_delta_aged_vs_fresh", sm["mean_delta_aged_vs_fresh_age_ge_2"], decision, src))

    return rows


# ── Item 0d: retired PCs check ──────────────────────────────────────
def item0d():
    src = "runs/2026-10-24_pull/retired_pcs_check.json"
    d = load(src)
    rows = []
    prompt = "13 retired PCs"
    decision = "action needed: pull retired PCs history"

    rows.append(r(prompt, "0d retired PCs check", "fleet vs DH ticket hosts",
                   "total", "DH PC tickets W23-W34", "",
                   "fleet_hosts", d["fleet_hosts"], decision, src))
    rows.append(r(prompt, "0d retired PCs check", "fleet vs DH ticket hosts",
                   "total", "DH PC tickets W23-W34", "",
                   "dh_pc_total", d["dh_pc_total"], decision, src))
    rows.append(r(prompt, "0d retired PCs check", "fleet vs DH ticket hosts",
                   "on fleet", "DH PC tickets W23-W34", "",
                   "dh_pc_on_fleet", d["dh_pc_on_fleet"], decision, src))
    rows.append(r(prompt, "0d retired PCs check", "fleet vs DH ticket hosts",
                   "off fleet real hostname", "DH PC tickets W23-W34", "",
                   "dh_pc_off_fleet_real_hostname", d["dh_pc_off_fleet_real_hostname"], decision, src))
    rows.append(r(prompt, "0d retired PCs check", "fleet vs DH ticket hosts",
                   "off fleet junk name", "DH PC tickets W23-W34", "",
                   "dh_pc_off_fleet_junk_name", d["dh_pc_off_fleet_junk_name"], decision, src))
    rows.append(r(prompt, "0d retired PCs check", "fleet vs DH ticket hosts",
                   "empty host", "DH PC tickets W23-W34", "",
                   "dh_pc_empty_host", d["dh_pc_empty_host"], decision, src))
    rows.append(r(prompt, "0d retired PCs check", "off-fleet rate",
                   "real named only", "DH PC tickets W23-W34", "",
                   "off_fleet_pct_real_named", d["off_fleet_pct_real_named"], decision, src))
    rows.append(r(prompt, "0d retired PCs check", "off-fleet rate",
                   "all named", "DH PC tickets W23-W34", "",
                   "off_fleet_pct_all_named", d["off_fleet_pct_all_named"], decision, src))
    rows.append(r(prompt, "0d retired PCs check", "off-fleet rate",
                   "unique_off_fleet_real_hosts", "DH PC tickets W23-W34", "",
                   "unique_off_fleet_real_hosts", d["unique_off_fleet_real_hosts"], decision, src))

    # per-week stats
    for wk, ws in d["week_stats"].items():
        rows.append(r(prompt, "0d retired PCs check", f"week breakdown",
                       "off_fleet_real", "DH PC tickets", wk,
                       "off_real", ws["off_real"], decision, src))
        rows.append(r(prompt, "0d retired PCs check", f"week breakdown",
                       "dh_pc", "DH PC tickets", wk,
                       "dh_pc", ws["dh_pc"], decision, src))

    return rows


# ── Item 0e: fleet history 2 dry run ────────────────────────────────
def item0e_dryrun():
    src = "runs/2026-10-24_pull/dryrun_fleet_history_2.json"
    d = load(src)
    rows = []
    prompt = "13 fleet history 2"
    decision = "approved; within standing approval"

    rows.append(r(prompt, "0e fleet history 2 dry run", "BQ dry run estimate",
                   f"window={d['window']}", "Orion tables", "",
                   "dry_run_gb", d["dry_run_gb"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 dry run", "BQ dry run estimate",
                   f"window={d['window']}", "Orion tables", "",
                   "cost_usd", d["cost_usd_at_6.25_per_tb"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 dry run", "BQ dry run estimate",
                   f"window={d['window']}", "Orion tables", "",
                   "est_output_gb", d["est_output_gb"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 dry run", "BQ dry run estimate",
                   f"window={d['window']}", "Orion tables", "",
                   "days", d["days"], decision, src))

    return rows


# ── Item 0e: fleet history 2 pull state ─────────────────────────────
def item0e_state():
    src = "runs/2026-10-24_pull/state_fleet_history_2.json"
    p = ROOT / src
    if not p.exists():
        return []
    d = load(src)
    rows = []
    prompt = "13 fleet history 2"
    decision = "pull complete"

    sm = d["summary"]
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "total_rows_downloaded", sm["total_rows_downloaded"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "dropped_not_in_fleet", sm["dropped_not_in_fleet"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "weeks_written", sm["weeks_written"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "total_disk_mb", sm["total_disk_mb"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "billed_gb", sm["billed_gb"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "cost_usd", sm["cost_usd"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "elapsed_seconds", sm["elapsed_seconds"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "fleet_hosts", sm["fleet_hosts"], decision, src))
    rows.append(r(prompt, "0e fleet history 2 pull", "pull completed",
                   f"window={sm['window']}", "Orion tables", "",
                   "retired_pcs_included", sm["retired_pcs_included"], decision, src))

    # per-week download stats
    for wk in d["weeks"]:
        rows.append(r(prompt, "0e fleet history 2 pull", "week downloaded",
                       f"window={sm['window']}", "Orion tables", wk["week"],
                       "rows", wk["rows"], decision, src))
        rows.append(r(prompt, "0e fleet history 2 pull", "week downloaded",
                       f"window={sm['window']}", "Orion tables", wk["week"],
                       "pcs", wk["pcs"], decision, src))

    return rows


# ── Main ─────────────────────────────────────────────────────────────
def main():
    all_new = []
    all_new.extend(item0())
    all_new.extend(item1())
    all_new.extend(item2())
    all_new.extend(item3())
    all_new.extend(item4())
    all_new.extend(item5())
    all_new.extend(item6())
    all_new.extend(item7())
    all_new.extend(item8())
    all_new.extend(item9())
    all_new.extend(item10())
    all_new.extend(item11())
    all_new.extend(item0d())
    all_new.extend(item0e_dryrun())
    all_new.extend(item0e_state())

    print(f"Total new rows generated: {len(all_new)}")

    # Read existing rows for deduplication
    existing = set()
    if CSV_PATH.exists():
        with open(CSV_PATH, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = tuple(row.get(h, "") for h in HEADER)
                existing.add(key)

    # Filter out duplicates
    deduped = []
    for row in all_new:
        key = tuple(str(row.get(h, "")) for h in HEADER)
        if key not in existing:
            deduped.append(row)

    print(f"After dedup: {len(deduped)} new rows to append (skipped {len(all_new) - len(deduped)} duplicates)")

    if not deduped:
        print("Nothing to append.")
        return

    # Append
    write_header = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
    with open(CSV_PATH, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=HEADER)
        if write_header:
            writer.writeheader()
        for row in deduped:
            writer.writerow(row)

    print(f"Appended {len(deduped)} rows to {CSV_PATH}")

    # Verify
    with open(CSV_PATH, newline="") as f:
        total = sum(1 for _ in f) - 1  # minus header
    print(f"Total rows in CSV now: {total}")


if __name__ == "__main__":
    main()
