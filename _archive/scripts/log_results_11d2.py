#!/usr/bin/env python3
"""Log Prompt 11d2 study results (steps 2a-7h) to all_results.csv."""

import csv
import json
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


# -- Step 2a: ticket completeness -------------------------------------------
def step2a():
    src = "runs/2026-10-24_pull/ticket_completeness.json"
    d = load(src)
    rows = []
    prompt = "11d2 step2a"
    decision = "complete; 11 missing tickets on 1 day repulled"

    rows.append(r(prompt, "2a ticket completeness", "count check Jun-Oct",
                   f"range={d['check_range']}", "ServiceNow tickets", "",
                   "total_days_checked", d["total_days_checked"], decision, src))
    rows.append(r(prompt, "2a ticket completeness", "count check Jun-Oct",
                   f"range={d['check_range']}", "ServiceNow tickets", "",
                   "api_error_days", d["api_error_days"], decision, src))
    rows.append(r(prompt, "2a ticket completeness", "count check Jun-Oct",
                   f"range={d['check_range']}", "ServiceNow tickets", "",
                   "short_days_count", d["short_days_count"], decision, src))
    rows.append(r(prompt, "2a ticket completeness", "count check Jun-Oct",
                   f"range={d['check_range']}", "ServiceNow tickets", "",
                   "total_missing_tickets", d["total_missing_tickets"], decision, src))

    return rows


# -- Step 2b/c: ticket pull -------------------------------------------------
def step2bc():
    src = "runs/2026-10-24_pull/step2_tickets.json"
    d = load(src)
    rows = []
    prompt = "11d2 step2bc"
    decision = "tickets up to date"

    # Step 2a repull
    s2a = d["step2a"]
    rows.append(r(prompt, "2a repull", "repull short days",
                   f"days={s2a['short_days_count']}", "ServiceNow tickets", "",
                   "total_missing_tickets", s2a["total_missing_tickets"], decision, src))

    # Step 2b weeks
    s2b = d["step2b"]
    for wk_key, wk_rows in s2b["tickets_per_week"].items():
        rows.append(r(prompt, "2b refresh weeks", f"re-pull {wk_key}",
                       wk_key, "ServiceNow tickets", wk_key,
                       "rows", wk_rows, decision, src))

    # Step 2c extension
    s2c = d["step2c"]
    rows.append(r(prompt, "2c extend W43", "pull Oct 22-24",
                   "W43 extension", "ServiceNow tickets", "",
                   "rows", s2c["rows"], decision, src))
    for day, cnt in s2c["rows_by_day"].items():
        rows.append(r(prompt, "2c extend W43", f"daily count {day}",
                       day, "ServiceNow tickets", day,
                       "rows", cnt, decision, src))

    # Total
    rows.append(r(prompt, "2bc total", "all new tickets pulled",
                   "steps 2a-2c combined", "ServiceNow tickets", "",
                   "total_new_tickets_pulled", d["total_new_tickets_pulled"], decision, src))

    return rows


# -- Step 3: retired PCs ----------------------------------------------------
def step3():
    src = "runs/2026-10-24_pull/step3_retired_pcs.json"
    d = load(src)
    rows = []
    prompt = "11d2 step3"
    decision = "46421 retired Windows PCs discovered and readings pulled"

    rows.append(r(prompt, "3 retired PCs", "discover retired PCs",
                   "BQ query", "Orion fleet Feb-Jul", "",
                   "total_hosts_feb_jul", d["total_hosts_feb_jul"], decision, src))
    rows.append(r(prompt, "3 retired PCs", "discover retired PCs",
                   "BQ query", "Orion fleet Feb-Jul", "",
                   "fleet_hosts", d["fleet_hosts"], decision, src))
    rows.append(r(prompt, "3 retired PCs", "discover retired PCs",
                   "BQ query", "Orion fleet Feb-Jul", "",
                   "retired_hosts_total", d["retired_hosts_total"], decision, src))
    rows.append(r(prompt, "3 retired PCs", "discover retired PCs",
                   "Windows desktops/laptops", "retired hosts", "",
                   "retired_windows_desktops_laptops", d["retired_windows_desktops_laptops"], decision, src))
    rows.append(r(prompt, "3 retired PCs", "query cost",
                   "discovery query", "Orion tables", "",
                   "query_scan_gb", d["query_scan_gb"], decision, src))
    rows.append(r(prompt, "3 retired PCs", "query cost",
                   "discovery query", "Orion tables", "",
                   "query_cost_usd", d["query_cost_usd"], decision, src))

    # Readings pull
    rows.append(r(prompt, "3 retired PCs readings", "pull readings for retired PCs",
                   "BQ query", "retired PCs", "",
                   "readings_total_rows", d["readings_total_rows"], decision, src))
    rows.append(r(prompt, "3 retired PCs readings", "pull readings for retired PCs",
                   "BQ query", "retired PCs", "",
                   "readings_total_pcs", d["readings_total_pcs"], decision, src))
    rows.append(r(prompt, "3 retired PCs readings", "pull readings for retired PCs",
                   "BQ query", "retired PCs", "",
                   "readings_total_unique_days", d["readings_total_unique_days"], decision, src))
    rows.append(r(prompt, "3 retired PCs readings", "pull readings for retired PCs",
                   "BQ query", "retired PCs", "",
                   "readings_query_scan_gb", d["readings_query_scan_gb"], decision, src))
    rows.append(r(prompt, "3 retired PCs readings", "pull readings for retired PCs",
                   "BQ query", "retired PCs", "",
                   "readings_query_cost_usd", d["readings_query_cost_usd"], decision, src))

    # Top chassis
    for chassis, cnt in list(d["chassis_distribution"].items())[:5]:
        rows.append(r(prompt, "3 retired PCs chassis", f"chassis distribution",
                       chassis, "retired hosts", "",
                       "count", cnt, decision, src))

    return rows


# -- Step 4: fleet details --------------------------------------------------
def step4():
    src = "runs/2026-10-24_pull/step4_fleet_details.json"
    d = load(src)
    rows = []
    prompt = "11d2 step4"
    decision = "fleet details pulled; 100% coverage"

    rows.append(r(prompt, "4 fleet details", "pull fleet details",
                   "BQ query", "fleet", "",
                   "total_hosts_returned", d["total_hosts_returned"], decision, src))
    rows.append(r(prompt, "4 fleet details", "pull fleet details",
                   "BQ query", "fleet", "",
                   "fleet_hosts_matched", d["fleet_hosts_matched"], decision, src))
    rows.append(r(prompt, "4 fleet details", "pull fleet details",
                   "BQ query", "fleet", "",
                   "coverage_pct", d["coverage_pct"], decision, src))
    rows.append(r(prompt, "4 fleet details", "query cost",
                   "BQ query", "Orion tables", "",
                   "query_scan_gb", d["query_scan_gb"], decision, src))
    rows.append(r(prompt, "4 fleet details", "query cost",
                   "BQ query", "Orion tables", "",
                   "query_cost_usd", d["query_cost_usd"], decision, src))

    # Top device roles
    for role, cnt in list(d["top_device_roles"].items())[:5]:
        rows.append(r(prompt, "4 fleet details roles", f"device role distribution",
                       role, "fleet", "",
                       "count", cnt, decision, src))

    # Top manufacturers
    for mfr, cnt in list(d["top_manufacturers"].items())[:5]:
        rows.append(r(prompt, "4 fleet details manufacturers", f"manufacturer distribution",
                       mfr, "fleet", "",
                       "count", cnt, decision, src))

    return rows


# -- Step 6: caller link training -------------------------------------------
def step6_training():
    src = "runs/2026-10-24_caller_link/step6_caller_link_training.json"
    d = load(src)
    rows = []
    prompt = "11d2 step6"
    decision = "bare_14d_maxany adopted (delta +0.0116)"

    # Baseline
    bl = d["baseline"]
    for fd in bl["folds"]:
        rows.append(r(prompt, "6 caller link baseline", "name-only baseline",
                       "name link only", "sampled examples", f"fold {fd['fold']}",
                       "auc_name", fd["auc_name"], decision, src))
    rows.append(r(prompt, "6 caller link baseline", "name-only baseline mean",
                   "name link only", "sampled examples", "mean",
                   "mean_auc_name", bl["mean_auc_name"], decision, src))

    # Variants
    for vname, vdata in d["variants"].items():
        for fd in vdata["fold_results"]:
            rows.append(r(prompt, "6 caller link variant", f"variant: {vname}",
                           f"{vname} w={vdata['window_days']}d max={vdata['max_users']}",
                           "sampled examples", f"fold {fd['fold']}",
                           "auc_variant", fd["auc_variant"], decision, src))
            rows.append(r(prompt, "6 caller link variant", f"variant: {vname}",
                           f"{vname} w={vdata['window_days']}d max={vdata['max_users']}",
                           "sampled examples", f"fold {fd['fold']}",
                           "auc_name", fd["auc_name"], decision, src))
        rows.append(r(prompt, "6 caller link variant", f"variant: {vname} mean",
                       f"{vname} w={vdata['window_days']}d max={vdata['max_users']}",
                       "sampled examples", "mean",
                       "mean_auc_variant", vdata["mean_auc_variant"], decision, src))
        rows.append(r(prompt, "6 caller link variant", f"variant: {vname} mean",
                       f"{vname} w={vdata['window_days']}d max={vdata['max_users']}",
                       "sampled examples", "mean",
                       "mean_auc_name", vdata["mean_auc_name"], decision, src))
        rows.append(r(prompt, "6 caller link variant", f"variant: {vname} delta",
                       f"{vname} w={vdata['window_days']}d max={vdata['max_users']}",
                       "sampled examples", "",
                       "delta_vs_baseline", vdata["delta_vs_baseline"], decision, src))
        rows.append(r(prompt, "6 caller link variant", f"variant: {vname} stats",
                       f"{vname} w={vdata['window_days']}d max={vdata['max_users']}",
                       "all tickets", "",
                       "total_linked", vdata["total_linked"], decision, src))
        rows.append(r(prompt, "6 caller link variant", f"variant: {vname} stats",
                       f"{vname} w={vdata['window_days']}d max={vdata['max_users']}",
                       "all tickets", "",
                       "precision_vs_name", vdata["precision_vs_name"], decision, src))

    return rows


# -- Step 6 apply: apply caller link ----------------------------------------
def step6_apply():
    src = "runs/2026-10-24_caller_link/apply_caller_link.json"
    d = load(src)
    rows = []
    prompt = "11d2 step6 apply"
    decision = "caller link applied; +95 positives"

    tl = d["ticket_links"]
    rows.append(r(prompt, "6 apply caller link", "ticket links computed",
                   f"variant={d['adopted_variant']}", "all tickets", "",
                   "total_caller_links_computed", tl["total_caller_links_computed"], decision, src))
    rows.append(r(prompt, "6 apply caller link", "ticket links computed",
                   f"variant={d['adopted_variant']}", "all tickets", "",
                   "caller_links_new_unlinked", tl["caller_links_new_unlinked"], decision, src))
    rows.append(r(prompt, "6 apply caller link", "ticket links computed",
                   f"variant={d['adopted_variant']}", "DH tickets", "",
                   "dh_caller_tickets_new", tl["dh_caller_tickets_new"], decision, src))

    ex = d["examples"]
    rows.append(r(prompt, "6 apply caller link", "example positives before/after",
                   f"variant={d['adopted_variant']}", "training examples", "",
                   "total_positives_before", ex["total_positives_before"], decision, src))
    rows.append(r(prompt, "6 apply caller link", "example positives before/after",
                   f"variant={d['adopted_variant']}", "training examples", "",
                   "total_positives_after", ex["total_positives_after"], decision, src))
    rows.append(r(prompt, "6 apply caller link", "example positives before/after",
                   f"variant={d['adopted_variant']}", "training examples", "",
                   "total_delta", ex["total_delta"], decision, src))
    rows.append(r(prompt, "6 apply caller link", "unique PCs gaining labels",
                   f"variant={d['adopted_variant']}", "training examples", "",
                   "unique_pcs_gaining_caller_tickets", ex["unique_pcs_gaining_caller_tickets"], decision, src))

    for pw in d["per_week"]:
        wk = pw["week"]
        rows.append(r(prompt, "6 apply caller link per week", f"week {wk}",
                       f"variant={d['adopted_variant']}", "training examples", wk,
                       "name_only_pos", pw["name_only_pos"], decision, src))
        rows.append(r(prompt, "6 apply caller link per week", f"week {wk}",
                       f"variant={d['adopted_variant']}", "training examples", wk,
                       "name_plus_caller_pos", pw["name_plus_caller_pos"], decision, src))
        rows.append(r(prompt, "6 apply caller link per week", f"week {wk}",
                       f"variant={d['adopted_variant']}", "training examples", wk,
                       "delta", pw["delta"], decision, src))

    return rows


# -- Step 7a: warning gap ---------------------------------------------------
def step7a():
    src = "runs/2026-10-24_studies_11d2/step7a_warning_gap.json"
    d = load(src)
    rows = []
    prompt = "11d2 step7a"
    best = d["best_gap"]
    decision = f"best gap={best}d; current gap={d['current_gap']}d"

    for gkey, gdata in d["gaps"].items():
        for fd in gdata["folds"]:
            for m in ["auc", "p@50", "p@100"]:
                if m in fd:
                    rows.append(r(prompt, "7a warning gap", f"gap={gkey}d",
                                   f"gap={gkey}d horizon={d['horizon_days']}d",
                                   "sampled examples", f"fold {fd['fold']}",
                                   m, fd[m], decision, src))
        rows.append(r(prompt, "7a warning gap", f"gap={gkey}d mean",
                       f"gap={gkey}d horizon={d['horizon_days']}d",
                       "sampled examples", "mean",
                       "mean_auc", gdata["mean_auc"], decision, src))
        rows.append(r(prompt, "7a warning gap", f"gap={gkey}d std",
                       f"gap={gkey}d horizon={d['horizon_days']}d",
                       "sampled examples", "std",
                       "std_auc", gdata["std_auc"], decision, src))
        rows.append(r(prompt, "7a warning gap", f"gap={gkey}d total cases",
                       f"gap={gkey}d horizon={d['horizon_days']}d",
                       "sampled examples", "",
                       "total_cases", gdata["total_cases"], decision, src))

    return rows


# -- Step 7b: label horizon -------------------------------------------------
def step7b():
    src = "runs/2026-10-24_studies_11d2/step7b_label_horizon.json"
    d = load(src)
    rows = []
    prompt = "11d2 step7b"
    best = d["best_horizon"]
    decision = f"best horizon={best}d; current={d['current_horizon']}d"

    for hkey, hdata in d["horizons"].items():
        for fd in hdata["folds"]:
            for m in ["auc", "p@50", "p@100"]:
                if m in fd:
                    rows.append(r(prompt, "7b label horizon", f"horizon={hkey}d",
                                   f"horizon={hkey}d gap={d['gap_days']}d",
                                   "sampled examples", f"fold {fd['fold']}",
                                   m, fd[m], decision, src))
        rows.append(r(prompt, "7b label horizon", f"horizon={hkey}d mean",
                       f"horizon={hkey}d gap={d['gap_days']}d",
                       "sampled examples", "mean",
                       "mean_auc", hdata["mean_auc"], decision, src))
        rows.append(r(prompt, "7b label horizon", f"horizon={hkey}d std",
                       f"horizon={hkey}d gap={d['gap_days']}d",
                       "sampled examples", "std",
                       "std_auc", hdata["std_auc"], decision, src))
        rows.append(r(prompt, "7b label horizon", f"horizon={hkey}d total cases",
                       f"horizon={hkey}d gap={d['gap_days']}d",
                       "sampled examples", "",
                       "total_cases", hdata["total_cases"], decision, src))

    return rows


# -- Step 7c: sampling ------------------------------------------------------
def step7c():
    src = "runs/2026-10-24_studies_11d2/step7c_sampling.json"
    d = load(src)
    rows = []
    prompt = "11d2 step7c"
    best = d["best_ratio"]
    decision = f"best ratio={best}:1; AUC stable (range {d['stability']['auc_range']})"

    for rkey, rdata in d["ratios"].items():
        label = f"ratio={rkey}:1" if rkey != "all" else f"ratio=all ({rdata['healthy_per_failure']}:1)"
        for fd in rdata["folds"]:
            for m in ["auc", "ap", "p@50", "p@100"]:
                if m in fd:
                    rows.append(r(prompt, "7c sampling", label,
                                   f"healthy:failure={rdata['healthy_per_failure']}:1 method={rdata['method']}",
                                   "sampled examples", f"fold {fd['fold']}",
                                   m, fd[m], decision, src))
        rows.append(r(prompt, "7c sampling", f"{label} mean",
                       f"healthy:failure={rdata['healthy_per_failure']}:1 method={rdata['method']}",
                       "sampled examples", "mean",
                       "mean_auc", rdata["mean_auc"], decision, src))
        rows.append(r(prompt, "7c sampling", f"{label} mean",
                       f"healthy:failure={rdata['healthy_per_failure']}:1 method={rdata['method']}",
                       "sampled examples", "mean",
                       "mean_ap", rdata["mean_ap"], decision, src))

    return rows


# -- Step 7d: selection metric -----------------------------------------------
def step7d():
    src = "runs/2026-10-24_studies_11d2/step7d_selection_metric.json"
    d = load(src)
    rows = []
    prompt = "11d2 step7d"
    decision = "AUC winner=Extra_Trees; AP winner=Random_Forest; recommend AUC"

    rows.append(r(prompt, "7d selection metric", "total tuning settings",
                   "grid size", "all tuning settings", "",
                   "total_tuning_settings", d["total_tuning_settings"], decision, src))
    rows.append(r(prompt, "7d selection metric", "candidates retrained",
                   "retrained top candidates", "top candidates", "",
                   "candidates_retrained", d["candidates_retrained"], decision, src))

    # Rankings by each metric
    for metric_name in ["by_auc", "by_ap", "by_p@50", "by_p@100"]:
        ranking = d["rankings"][metric_name]
        for entry in ranking["ranking"]:
            rows.append(r(prompt, f"7d selection {metric_name}", f"rank {entry['rank']} ({entry['family']})",
                           f"{entry['family']} rank={entry['rank']}",
                           "retrained candidates", "",
                           "auc", entry["auc"], decision, src))
            rows.append(r(prompt, f"7d selection {metric_name}", f"rank {entry['rank']} ({entry['family']})",
                           f"{entry['family']} rank={entry['rank']}",
                           "retrained candidates", "",
                           "ap", entry["ap"], decision, src))
            rows.append(r(prompt, f"7d selection {metric_name}", f"rank {entry['rank']} ({entry['family']})",
                           f"{entry['family']} rank={entry['rank']}",
                           "retrained candidates", "",
                           "p@50", entry["p@50"], decision, src))
            rows.append(r(prompt, f"7d selection {metric_name}", f"rank {entry['rank']} ({entry['family']})",
                           f"{entry['family']} rank={entry['rank']}",
                           "retrained candidates", "",
                           "p@100", entry["p@100"], decision, src))

    # Candidate fold-level details
    for cand in d["candidate_details"]:
        fam = cand["family"]
        for fd in cand["folds"]:
            for m in ["auc", "ap", "p@50", "p@100"]:
                if m in fd:
                    rows.append(r(prompt, "7d candidate folds", f"candidate: {fam}",
                                   f"{fam} tuning_auc={cand['tuning_mean_auc']}",
                                   "sampled examples", f"fold {fd['fold']}",
                                   m, fd[m], decision, src))
        rows.append(r(prompt, "7d candidate folds", f"candidate: {fam} mean",
                       f"{fam} tuning_auc={cand['tuning_mean_auc']}",
                       "sampled examples", "mean",
                       "retrained_mean_auc", cand["retrained_mean_auc"], decision, src))
        rows.append(r(prompt, "7d candidate folds", f"candidate: {fam} mean",
                       f"{fam} tuning_auc={cand['tuning_mean_auc']}",
                       "sampled examples", "mean",
                       "retrained_mean_ap", cand["retrained_mean_ap"], decision, src))

    return rows


# -- Step 7e: baselines -----------------------------------------------------
def step7e():
    src = "runs/2026-10-24_studies_11d2/step7e_baselines.json"
    d = load(src)
    rows = []
    prompt = "11d2 step7e"
    decision = "v6 model beats all rule baselines"

    sm = d["summary"]

    # Per-fold per-rule AUC
    for fd in d["folds"]:
        wk = fd["test_week"]
        # v6 model
        rows.append(r(prompt, "7e baselines", "v6 model",
                       "v6_model", "sampled examples", wk,
                       "auc", fd["v6_model"]["auc"], decision, src))
        rows.append(r(prompt, "7e baselines", "v6 model",
                       "v6_model", "sampled examples", wk,
                       "p_at_50", fd["v6_model"]["p_at_50"], decision, src))
        rows.append(r(prompt, "7e baselines", "v6 model",
                       "v6_model", "sampled examples", wk,
                       "lift_at_50", fd["v6_model"]["lift_at_50"], decision, src))

        # Rules
        for rule_name, rule_vals in fd["rules"].items():
            rows.append(r(prompt, "7e baselines", f"rule: {rule_name}",
                           rule_name, "sampled examples", wk,
                           "auc", rule_vals["auc"], decision, src))
            rows.append(r(prompt, "7e baselines", f"rule: {rule_name}",
                           rule_name, "sampled examples", wk,
                           "p_at_50", rule_vals["p_at_50"], decision, src))
            rows.append(r(prompt, "7e baselines", f"rule: {rule_name}",
                           rule_name, "sampled examples", wk,
                           "lift_at_50", rule_vals["lift_at_50"], decision, src))

        # Quota
        rows.append(r(prompt, "7e baselines quota", "quota list",
                       "quota_list", "sampled examples", wk,
                       "precision", fd["quota_list"]["precision"], decision, src))
        rows.append(r(prompt, "7e baselines quota", "quota list",
                       "quota_list", "sampled examples", wk,
                       "lift", fd["quota_list"]["lift"], decision, src))

        # Any ticket upper bound
        ub = fd["any_ticket_upper_bound"]
        rows.append(r(prompt, "7e baselines upper bound", "any ticket predicts hw",
                       "any_ticket -> hw", "sampled examples", wk,
                       "auc_any_predicts_hw", ub["auc_any_predicts_hw"], decision, src))
        rows.append(r(prompt, "7e baselines upper bound", "any ticket predicts hw",
                       "any_ticket -> hw", "sampled examples", wk,
                       "p_at_50", ub["p_at_50"], decision, src))

    # Summary means
    for rule_name in ["disk_pct_max", "crash_count_sum", "crash_count_max", "uptime_min_neg", "hw_model_rate"]:
        rows.append(r(prompt, "7e baselines mean", f"rule: {rule_name} mean",
                       rule_name, "sampled examples", "mean",
                       "mean_auc", sm[rule_name]["auc"]["mean"], decision, src))
        rows.append(r(prompt, "7e baselines mean", f"rule: {rule_name} mean",
                       rule_name, "sampled examples", "mean",
                       "mean_p_at_50", sm[rule_name]["p_at_50"]["mean"], decision, src))

    rows.append(r(prompt, "7e baselines mean", "v6 model mean",
                   "v6_model", "sampled examples", "mean",
                   "mean_auc", sm["v6_model"]["auc"]["mean"], decision, src))
    rows.append(r(prompt, "7e baselines mean", "v6 model mean",
                   "v6_model", "sampled examples", "mean",
                   "mean_p_at_50", sm["v6_model"]["p_at_50"]["mean"], decision, src))
    rows.append(r(prompt, "7e baselines mean", "quota mean",
                   "quota_list", "sampled examples", "mean",
                   "mean_precision", sm["quota"]["precision"]["mean"], decision, src))
    rows.append(r(prompt, "7e baselines mean", "any ticket mean",
                   "any_ticket -> hw", "sampled examples", "mean",
                   "mean_auc", sm["any_ticket"]["auc"]["mean"], decision, src))

    # Model gain over rules
    for rule_name in ["disk_pct_max", "crash_count_sum", "crash_count_max", "uptime_min_neg", "hw_model_rate"]:
        gain = sm["v6_model"]["auc"]["mean"] - sm[rule_name]["auc"]["mean"]
        rows.append(r(prompt, "7e baselines gain", f"v6 model gain over {rule_name}",
                       rule_name, "sampled examples", "",
                       "model_gain_auc", round(gain, 6), decision, src))

    return rows


# -- Step 7f: segments -------------------------------------------------------
def step7f():
    src = "runs/2026-10-24_studies_11d2/step7f_segments.json"
    d = load(src)
    rows = []
    prompt = "11d2 step7f"
    sfc = d["segment_features_comparison"]
    decision = f"segment features delta={sfc['delta']:.4f}; keep single model"

    # Single model vs augmented per fold
    for fd in d["folds"]:
        wk = fd["test_week"]
        rows.append(r(prompt, "7f segments", "single model",
                       "single model no segments", "sampled examples", wk,
                       "auc", fd["single_model_auc"], decision, src))
        rows.append(r(prompt, "7f segments", "augmented model",
                       "single model + segment features", "sampled examples", wk,
                       "auc", fd["augmented_model"]["auc"], decision, src))
        rows.append(r(prompt, "7f segments", "augmented vs single delta",
                       "segment features add-on", "sampled examples", wk,
                       "delta_auc", fd["augmented_model"]["delta_vs_single"], decision, src))

    # Summary comparison
    rows.append(r(prompt, "7f segments comparison", "baseline vs augmented mean",
                   "single model", "sampled examples", "mean",
                   "baseline_mean_auc", sfc["baseline_mean_auc"], decision, src))
    rows.append(r(prompt, "7f segments comparison", "baseline vs augmented mean",
                   "augmented model", "sampled examples", "mean",
                   "augmented_mean_auc", sfc["augmented_mean_auc"], decision, src))
    rows.append(r(prompt, "7f segments comparison", "baseline vs augmented delta",
                   "segment features", "sampled examples", "",
                   "delta", sfc["delta"], decision, src))

    # Segment summary: chassis_group
    for seg_name, seg_data in d["segment_summary"].get("chassis_group", {}).items():
        rows.append(r(prompt, "7f segment chassis", f"chassis: {seg_name}",
                       f"chassis={seg_name}", "sampled examples", "mean",
                       "mean_auc", seg_data["mean_auc"], decision, src))
        rows.append(r(prompt, "7f segment chassis", f"chassis: {seg_name}",
                       f"chassis={seg_name}", "sampled examples", "",
                       "mean_n_pos", seg_data["mean_n_pos"], decision, src))

    # Segment summary: manufacturer
    for seg_name, seg_data in d["segment_summary"].get("manufacturer", {}).items():
        rows.append(r(prompt, "7f segment manufacturer", f"manufacturer: {seg_name}",
                       f"mfr={seg_name}", "sampled examples", "mean",
                       "mean_auc", seg_data["mean_auc"], decision, src))

    # Segment summary: device_role_type
    for seg_name, seg_data in d["segment_summary"].get("device_role_type", {}).items():
        rows.append(r(prompt, "7f segment role", f"role: {seg_name}",
                       f"role={seg_name}", "sampled examples", "mean",
                       "mean_auc", seg_data["mean_auc"], decision, src))

    # Separate model comparison
    for seg_type, seg_cmp in d["separate_model_comparison"].items():
        for seg_name, seg_data in seg_cmp.items():
            rows.append(r(prompt, "7f separate models", f"separate: {seg_type}/{seg_name}",
                           f"{seg_type}={seg_name}", "sampled examples", "mean",
                           "mean_separate_auc", seg_data["mean_separate_auc"], decision, src))
            rows.append(r(prompt, "7f separate models", f"separate: {seg_type}/{seg_name}",
                           f"{seg_type}={seg_name}", "sampled examples", "mean",
                           "mean_single_auc", seg_data["mean_single_auc"], decision, src))
            rows.append(r(prompt, "7f separate models", f"separate: {seg_type}/{seg_name}",
                           f"{seg_type}={seg_name}", "sampled examples", "",
                           "mean_delta", seg_data["mean_delta"], decision, src))

    return rows


# -- Step 7g: noise ----------------------------------------------------------
def step7g():
    src = "runs/2026-10-24_studies_11d2/step7g_noise.json"
    d = load(src)
    rows = []
    prompt = "11d2 step7g"
    ans = d["answer"]
    decision = f"profile gain above noise: {ans['is_profile_gain_above_noise']}"

    # V6 11d2 fold results
    v = d["v6_11d2_results"]
    for fd in v["folds"]:
        rows.append(r(prompt, "7g noise folds", f"fold {fd['fold']}",
                       f"validate={fd['validate_week']}", "sampled examples", f"fold {fd['fold']}",
                       "auc_no_profile", fd["auc_no_profile"], decision, src))
        rows.append(r(prompt, "7g noise folds", f"fold {fd['fold']}",
                       f"validate={fd['validate_week']}", "sampled examples", f"fold {fd['fold']}",
                       "auc_with_profile", fd["auc_with_profile"], decision, src))
        rows.append(r(prompt, "7g noise folds", f"fold {fd['fold']}",
                       f"validate={fd['validate_week']}", "sampled examples", f"fold {fd['fold']}",
                       "gain", fd["gain"], decision, src))

    rows.append(r(prompt, "7g noise means", "mean AUC no profile",
                   "no profile features", "sampled examples", "mean",
                   "mean_auc_no_profile", v["mean_auc_no_profile"], decision, src))
    rows.append(r(prompt, "7g noise means", "mean AUC with profile",
                   "with profile features", "sampled examples", "mean",
                   "mean_auc_with_profile", v["mean_auc_with_profile"], decision, src))
    rows.append(r(prompt, "7g noise means", "mean gain",
                   "profile gain", "sampled examples", "",
                   "mean_gain", v["mean_gain"], decision, src))

    # Noise analysis
    na = d["noise_analysis"]
    rows.append(r(prompt, "7g noise analysis", "analytical SE of gain",
                   "paired analysis", "sampled examples", "",
                   "analytical_se_gain", na["analytical_se_gain"], decision, src))
    rows.append(r(prompt, "7g noise analysis", "analytical CI95 lower",
                   "paired analysis", "sampled examples", "",
                   "analytical_ci95_lo", na["analytical_ci95"][0], decision, src))
    rows.append(r(prompt, "7g noise analysis", "analytical CI95 upper",
                   "paired analysis", "sampled examples", "",
                   "analytical_ci95_hi", na["analytical_ci95"][1], decision, src))
    rows.append(r(prompt, "7g noise analysis", "bootstrap SE of gain",
                   "bootstrap", "sampled examples", "",
                   "bootstrap_se_gain", na["bootstrap_se_gain"], decision, src))
    rows.append(r(prompt, "7g noise analysis", "bootstrap CI95 lower",
                   "bootstrap", "sampled examples", "",
                   "bootstrap_ci95_lo", na["bootstrap_ci95"][0], decision, src))
    rows.append(r(prompt, "7g noise analysis", "bootstrap CI95 upper",
                   "bootstrap", "sampled examples", "",
                   "bootstrap_ci95_hi", na["bootstrap_ci95"][1], decision, src))
    rows.append(r(prompt, "7g noise analysis", "CI lower above zero",
                   "bootstrap", "sampled examples", "",
                   "ci_lower_above_zero", 1 if na["ci_lower_above_zero"] else 0, decision, src))
    rows.append(r(prompt, "7g noise analysis", "marginal SE no profile",
                   "marginal", "sampled examples", "",
                   "marginal_se_no_profile", na["marginal_se_no_profile"], decision, src))
    rows.append(r(prompt, "7g noise analysis", "marginal SE with profile",
                   "marginal", "sampled examples", "",
                   "marginal_se_with_profile", na["marginal_se_with_profile"], decision, src))

    # Threshold validation
    for tk, tv in d["threshold_validation"].items():
        rows.append(r(prompt, "7g threshold check", f"threshold: {tk}",
                       f"threshold={tv['threshold']}", "sampled examples", "",
                       "ratio_to_se", tv["ratio_to_se"], decision, src))

    # Original v6 gain
    rows.append(r(prompt, "7g noise original v6", "original v6 gain",
                   "v6 original data", "sampled examples", "",
                   "original_gain_v6", d["original_gain_v6"], decision, src))
    rows.append(r(prompt, "7g noise original v6", "original v6 CI lower",
                   "v6 original data", "sampled examples", "",
                   "original_ci_lo", d["original_ci_v6"][0], decision, src))
    rows.append(r(prompt, "7g noise original v6", "original v6 CI upper",
                   "v6 original data", "sampled examples", "",
                   "original_ci_hi", d["original_ci_v6"][1], decision, src))

    return rows


# -- Step 7h: data checks ---------------------------------------------------
def step7h():
    src = "runs/2026-10-24_studies_11d2/step7h_data_checks.json"
    d = load(src)
    rows = []
    prompt = "11d2 step7h"
    decision = "data checks passed; timestamps consistent UTC"

    # Timezone checks
    for wk, wk_data in d["timezone_check"].items():
        rows.append(r(prompt, "7h timezone check", f"timezone check {wk}",
                       wk, "ServiceNow tickets", wk,
                       "n_tickets", wk_data["n_tickets"], decision, src))
        for ts_field in ["opened_at_ts", "sys_created_on", "sys_updated_on"]:
            ts = wk_data[ts_field]
            rows.append(r(prompt, "7h timezone check", f"timezone {wk} {ts_field}",
                           f"{wk}/{ts_field}", "ServiceNow tickets", wk,
                           "peak_hour_utc", ts["peak_hour_utc"], decision, src))
            rows.append(r(prompt, "7h timezone check", f"timezone {wk} {ts_field}",
                           f"{wk}/{ts_field}", "ServiceNow tickets", wk,
                           "midnight_pct", ts["midnight_pct"], decision, src))
            rows.append(r(prompt, "7h timezone check", f"timezone {wk} {ts_field}",
                           f"{wk}/{ts_field}", "ServiceNow tickets", wk,
                           "consistent_utc", 1 if ts["consistent_utc"] else 0, decision, src))

    # Value ranges
    for wk, vr in d["value_ranges"].items():
        rows.append(r(prompt, "7h value ranges", f"value ranges {wk}",
                       wk, "telemetry readings", wk,
                       "total_rows", vr["total_rows"], decision, src))
        rows.append(r(prompt, "7h value ranges", f"value ranges {wk}",
                       wk, "telemetry readings", wk,
                       "retired_rows", vr["retired_rows"], decision, src))
        rows.append(r(prompt, "7h value ranges", f"value ranges {wk}",
                       wk, "telemetry readings", wk,
                       "retired_pcs", vr["retired_pcs"], decision, src))

    # Coverage summary
    cs = d["coverage_summary"]
    rows.append(r(prompt, "7h coverage summary", "coverage summary",
                   "all weeks", "fleet", "",
                   "total_weeks", cs["total_weeks"], decision, src))
    rows.append(r(prompt, "7h coverage summary", "coverage summary",
                   "all weeks", "fleet", "",
                   "median_telemetry_pcs", cs["median_telemetry_pcs"], decision, src))
    rows.append(r(prompt, "7h coverage summary", "coverage summary",
                   "all weeks", "fleet", "",
                   "median_population_pcs", cs["median_population_pcs"], decision, src))
    rows.append(r(prompt, "7h coverage summary", "coverage summary",
                   "all weeks", "fleet", "",
                   "median_retired_pcs", cs["median_retired_pcs"], decision, src))

    # Coverage per week (training weeks only: W35-W43)
    for cpw in d["coverage_per_week"]:
        wk = cpw["week"]
        if cpw["dh_tickets"] > 0 and wk >= "2026-W35":
            rows.append(r(prompt, "7h coverage per week", f"coverage {wk}",
                           wk, "fleet", wk,
                           "telemetry_pcs", cpw["telemetry_pcs"], decision, src))
            rows.append(r(prompt, "7h coverage per week", f"coverage {wk}",
                           wk, "fleet", wk,
                           "dh_tickets", cpw["dh_tickets"], decision, src))
            rows.append(r(prompt, "7h coverage per week", f"coverage {wk}",
                           wk, "fleet", wk,
                           "pcs_with_dh_tickets", cpw["pcs_with_dh_tickets"], decision, src))
            rows.append(r(prompt, "7h coverage per week", f"coverage {wk}",
                           wk, "fleet", wk,
                           "pct_pcs_with_dh", cpw["pct_pcs_with_dh"], decision, src))

    return rows


# -- Main --------------------------------------------------------------------
def main():
    all_new = []
    all_new.extend(step2a())
    all_new.extend(step2bc())
    all_new.extend(step3())
    all_new.extend(step4())
    all_new.extend(step6_training())
    all_new.extend(step6_apply())
    all_new.extend(step7a())
    all_new.extend(step7b())
    all_new.extend(step7c())
    all_new.extend(step7d())
    all_new.extend(step7e())
    all_new.extend(step7f())
    all_new.extend(step7g())
    all_new.extend(step7h())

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
