#!/usr/bin/env python3
"""Log Prompt 11c results to all_results.csv."""

import csv
import json
from pathlib import Path

DATE = "2026-10-24"
ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "outputs" / "results" / "all_results.csv"
RUNS = ROOT / "runs" / "2026-10-24_11c"
HEADER = [
    "date", "prompt", "study", "what_was_tried", "setting_and_value",
    "population", "fold_or_week", "metric", "score", "decision",
    "source_file", "seed",
]


def load(name):
    p = RUNS / name
    with open(p) as f:
        return json.load(f)


def r(prompt, study, what, setting, pop, fold, metric, score, decision, src, seed=""):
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
        "source_file": f"runs/2026-10-24_11c/{src}",
        "seed": seed,
    }


# -- Step 0b: Caller link confirmation ----------------------------------------
def step0b():
    src = "step0_checks.json"
    d = load(src)
    s = d["step_0b"]
    rows = []
    prompt = "11c C0b"
    decision = "drop; CI includes 0"

    for fold in s["folds"]:
        fi = fold["fold"]
        rows.append(r(prompt, "C0b caller link", "caller link confirmation",
                       f"fold={fi}", "fleet v6 (11d2)", f"fold {fi}",
                       "auc_caller", fold["auc_caller"], decision, src))
        rows.append(r(prompt, "C0b caller link", "caller link confirmation",
                       f"fold={fi}", "fleet v6 (11d2)", f"fold {fi}",
                       "auc_name", fold["auc_name"], decision, src))
        rows.append(r(prompt, "C0b caller link", "caller link confirmation",
                       f"fold={fi}", "fleet v6 (11d2)", f"fold {fi}",
                       "gain", fold["gain"], decision, src))

    rows.append(r(prompt, "C0b caller link", "caller link confirmation",
                   "mean", "fleet v6 (11d2)", "",
                   "mean_gain", s["mean_gain"], decision, src))
    rows.append(r(prompt, "C0b caller link", "caller link confirmation",
                   "bootstrap", "fleet v6 (11d2)", "",
                   "ci_95_low", s["bootstrap"]["ci_95_low"], decision, src))
    rows.append(r(prompt, "C0b caller link", "caller link confirmation",
                   "bootstrap", "fleet v6 (11d2)", "",
                   "ci_95_high", s["bootstrap"]["ci_95_high"], decision, src))
    rows.append(r(prompt, "C0b caller link", "caller link confirmation",
                   "bootstrap", "fleet v6 (11d2)", "",
                   "folds_improved", s["folds_improved"], decision, src))
    return rows


# -- Step 0a: Dup sheet -------------------------------------------------------
def step0a():
    src = "step0_checks.json"
    d = load(src)
    s = d["step_0a"]
    rows = []
    prompt = "11c C0a"
    decision = "rebuilt"
    rows.append(r(prompt, "C0a dup sheet", "duplicate pair sheet rebuilt",
                   f"threshold={s['threshold']}", "fleet v6 (11d2)", s["week"],
                   "same_group_pairs", s["same_group_pairs"], decision, src))
    rows.append(r(prompt, "C0a dup sheet", "duplicate pair sheet rebuilt",
                   f"threshold={s['threshold']}", "fleet v6 (11d2)", s["week"],
                   "below_threshold_pairs", s["below_threshold_pairs"], decision, src))
    rows.append(r(prompt, "C0a dup sheet", "duplicate pair sheet rebuilt",
                   f"threshold={s['threshold']}", "fleet v6 (11d2)", s["week"],
                   "total_pairs", s["total_pairs"], decision, src))
    rows.append(r(prompt, "C0a dup sheet", "duplicate pair sheet rebuilt",
                   f"threshold={s['threshold']}", "fleet v6 (11d2)", s["week"],
                   "groups_of_2plus", s["groups_of_2plus"], decision, src))
    return rows


# -- Step 0c: AUC discrepancy -------------------------------------------------
def step0c():
    src = "step0_checks.json"
    d = load(src)
    s = d["step_0c"]
    rows = []
    prompt = "11c C0c"
    decision = "explained"
    rows.append(r(prompt, "C0c AUC discrepancy", "discrepancy between 11d2 step6 and v6",
                   "step6 baseline", "fleet (name-linked)", "",
                   "auc", s["step6_baseline_auc"], decision, src))
    for i, a in enumerate(s["step6_fold_aucs"], 1):
        rows.append(r(prompt, "C0c AUC discrepancy", "discrepancy between 11d2 step6 and v6",
                       f"step6 fold {i}", "fleet (name-linked)", f"fold {i}",
                       "auc", a, decision, src))
    rows.append(r(prompt, "C0c AUC discrepancy", "discrepancy between 11d2 step6 and v6",
                   "v6 step7e baseline", "fleet v6 (11d2)", "",
                   "auc", s["v6_baselines_11d2_step7e_auc"], decision, src))
    rows.append(r(prompt, "C0c AUC discrepancy", "discrepancy between 11d2 step6 and v6",
                   "gap", "fleet", "",
                   "discrepancy", s["discrepancy"], decision, src))
    return rows


# -- Step 0d: Upper bound -----------------------------------------------------
def step0d():
    src = "step0_checks.json"
    d = load(src)
    s = d["step_0d"]
    rows = []
    prompt = "11c C0d"
    decision = "reported; unknowable at scoring time"
    ub = s["upper_bound_auc"]
    rows.append(r(prompt, "C0d upper bound", "any-ticket AUC",
                   "item6 4-fold", "fleet v6 (11d2)", "",
                   "auc", ub["item6_4fold"], decision, src))
    for i, a in enumerate(ub["item6_per_fold"], 1):
        rows.append(r(prompt, "C0d upper bound", "any-ticket AUC",
                       f"item6 fold {i}", "fleet v6 (11d2)", f"fold {i}",
                       "auc", a, decision, src))
    rows.append(r(prompt, "C0d upper bound", "any-ticket AUC",
                   "step7e 5-fold", "fleet v6 (11d2)", "",
                   "auc", ub["step7e_5fold"], decision, src))
    rows.append(r(prompt, "C0d upper bound", "any-ticket AUC",
                   "hw_among_any_ticket", "fleet v6 (11d2)", "",
                   "rate", s["hw_among_any_ticket"], decision, src))
    for k, v in s["list_level_comparison"].items():
        rows.append(r(prompt, "C0d upper bound", "list-level comparison",
                       k, "fleet v6 (11d2)", "",
                       "p_at_50", v, decision, src))
    for k, v in s["auc_comparison"].items():
        rows.append(r(prompt, "C0d upper bound", "AUC comparison",
                       k, "fleet v6 (11d2)", "",
                       "auc", v, decision, src))
    return rows


# -- Step 0e: Fleet names (BigQuery costs) ------------------------------------
def step0e_fleet():
    src = "step0e_fleet_names.json"
    d = load(src)
    rows = []
    prompt = "11c C0e"
    decision = "pull completed"
    for tbl_name, tbl in d["tables"].items():
        rows.append(r(prompt, "C0e fleet names pull", f"BigQuery pull {tbl_name}",
                       f"table={tbl['table']}", "fleet", "",
                       "billed_gb", tbl["billed_gb"], decision, src))
        rows.append(r(prompt, "C0e fleet names pull", f"BigQuery pull {tbl_name}",
                       f"table={tbl['table']}", "fleet", "",
                       "cost_usd", tbl["cost_usd"], decision, src))
        rows.append(r(prompt, "C0e fleet names pull", f"BigQuery pull {tbl_name}",
                       f"table={tbl['table']}", "fleet", "",
                       "total_result_rows", tbl["total_result_rows"], decision, src))
    rows.append(r(prompt, "C0e fleet names pull", "BigQuery pull total",
                   "all tables", "fleet", "",
                   "total_billed_gb", d["total_billed_gb"], decision, src))
    rows.append(r(prompt, "C0e fleet names pull", "BigQuery pull total",
                   "all tables", "fleet", "",
                   "total_cost_usd", d["total_cost_usd"], decision, src))
    return rows


# -- Step 0e: Driver/app features ---------------------------------------------
def step0e_driver_app():
    src = "step0e_driver_app_features.json"
    d = load(src)
    rows = []
    prompt = "11c C0e"

    # Step 6a variants
    for group_key in ["drivers_top20", "drivers_top50", "drivers_top100",
                      "apps_top20", "apps_top50", "apps_top100", "all_top100"]:
        if group_key in d.get("step_6a", {}):
            g = d["step_6a"][group_key]
            decision = "kept" if g.get("kept") else "not kept"
            study = f"C0e 6a {group_key}"
            for i, gain in enumerate(g["gains"], 1):
                rows.append(r(prompt, study, f"driver/app {g['what']}",
                               f"{group_key}", "fleet v6 (11d2)", f"fold {i}",
                               "gain", gain, decision, src))
            rows.append(r(prompt, study, f"driver/app {g['what']}",
                           f"{group_key}", "fleet v6 (11d2)", "",
                           "mean_gain", g["mean_gain"], decision, src))
            rows.append(r(prompt, study, f"driver/app {g['what']}",
                           f"{group_key}", "fleet v6 (11d2)", "",
                           "mean_auc_with", g["mean_auc_with"], decision, src))
            for i, f_data in enumerate(g["with"], 1):
                rows.append(r(prompt, study, f"driver/app {g['what']}",
                               f"{group_key}", "fleet v6 (11d2)", f"fold {i}",
                               "auc_with", f_data["auc"], decision, src))

    # Step 6b
    g = d["step_6b"]
    decision = "not kept"
    study = "C0e 6b version_changes"
    for i, gain in enumerate(g["gains"], 1):
        rows.append(r(prompt, study, f"driver/app {g['what']}",
                       "version_changes", "fleet v6 (11d2)", f"fold {i}",
                       "gain", gain, decision, src))
    rows.append(r(prompt, study, f"driver/app {g['what']}",
                   "version_changes", "fleet v6 (11d2)", "",
                   "mean_gain", g["mean_gain"], decision, src))

    # Step 6c
    for sub_key in ["all", "drivers", "apps"]:
        if sub_key in d.get("step_6c", {}):
            g = d["step_6c"][sub_key]
            decision = "not kept"
            study = f"C0e 6c {g['name']}"
            for i, gain in enumerate(g["gains"], 1):
                rows.append(r(prompt, study, f"driver/app {g['what']}",
                               g["name"], "fleet v6 (11d2)", f"fold {i}",
                               "gain", gain, decision, src))
            rows.append(r(prompt, study, f"driver/app {g['what']}",
                           g["name"], "fleet v6 (11d2)", "",
                           "mean_gain", g["mean_gain"], decision, src))

    # Step 7A
    for key in ["step_7a", "step_7a_base"]:
        if key in d:
            g = d[key]
            decision = "kept" if g.get("kept") else "not kept"
            study = f"C0e {g['name']}"
            for i, gain in enumerate(g["gains"], 1):
                rows.append(r(prompt, study, f"driver/app {g['what']}",
                               g["name"], "fleet v6 (11d2)", f"fold {i}",
                               "gain", gain, decision, src))
            rows.append(r(prompt, study, f"driver/app {g['what']}",
                           g["name"], "fleet v6 (11d2)", "",
                           "mean_gain", g["mean_gain"], decision, src))
            rows.append(r(prompt, study, f"driver/app {g['what']}",
                           g["name"], "fleet v6 (11d2)", "",
                           "mean_auc_with", g["mean_auc_with"], decision, src))

    # Step 7C
    for sub_key in ["top25", "top50", "top100", "top200"]:
        if sub_key in d.get("step_7c", {}):
            g = d["step_7c"][sub_key]
            decision = "kept" if g.get("kept") else "not kept"
            study = f"C0e 7C {g['name']}"
            for i, gain in enumerate(g["gains"], 1):
                rows.append(r(prompt, study, f"pool {g['what']}",
                               g["name"], "fleet v6 (11d2)", f"fold {i}",
                               "gain", gain, decision, src))
            rows.append(r(prompt, study, f"pool {g['what']}",
                           g["name"], "fleet v6 (11d2)", "",
                           "mean_gain", g["mean_gain"], decision, src))
            rows.append(r(prompt, study, f"pool {g['what']}",
                           g["name"], "fleet v6 (11d2)", "",
                           "mean_auc_with", g.get("mean_auc_with", ""), decision, src))

    return rows


# -- Step 1: Extended training examples ----------------------------------------
def step1():
    src = "step1_extended_examples.json"
    d = load(src)
    rows = []
    prompt = "11c C1"
    decision = "built"
    total_dh = sum(w["dh_cases"] for w in d["per_week"])
    rows.append(r(prompt, "C1 extended examples", "extended training data W23-W34",
                   "total", "fleet v6 (11d2)", "",
                   "total_dh_cases", total_dh, decision, src))
    rows.append(r(prompt, "C1 extended examples", "extended training data W23-W34",
                   "total", "fleet v6 (11d2)", "",
                   "weeks_built", len(d["weeks_built"]), decision, src))
    for w in d["per_week"]:
        rows.append(r(prompt, "C1 extended examples", "extended training data",
                       f"week={w['week']}", "fleet v6 (11d2)", w["week"],
                       "dh_cases", w["dh_cases"], decision, src))
        rows.append(r(prompt, "C1 extended examples", "extended training data",
                       f"week={w['week']}", "fleet v6 (11d2)", w["week"],
                       "total_examples", w["total"], decision, src))
    return rows


# -- Step 2: Learning curve ---------------------------------------------------
def step2():
    src = "step2_learning_curve.json"
    d = load(src)
    rows = []
    prompt = "11c C2"
    decision = "flat; more data does not help"
    for cfg_name, cfg in d["configs"].items():
        n_weeks = cfg["n_training_weeks"]
        for fold_week, fold_data in cfg["folds"].items():
            rows.append(r(prompt, "C2 learning curve", f"training weeks={n_weeks}",
                           f"config={cfg_name}", "fleet v6 (11d2)", fold_week,
                           "auc", fold_data["auc"], decision, src))
        rows.append(r(prompt, "C2 learning curve", f"training weeks={n_weeks}",
                       f"config={cfg_name}", "fleet v6 (11d2)", "",
                       "mean_auc", cfg["mean_auc"], decision, src))
    return rows


# -- Step 3: Wide windows -----------------------------------------------------
def step3():
    src = "step3_wide_windows.json"
    d = load(src)
    rows = []
    prompt = "11c C3"
    decision = "90d/7/ET best (0.7859)"
    for row in d["rows"]:
        if row["cv_auc"] is None:
            continue
        setting = f"lookback={row['lookback']},min_cov={row['min_coverage']},alg={row['algorithm']}"
        rows.append(r(prompt, "C3 wide windows", f"{row['lookback']}d/{row['min_coverage']}/{row['algorithm']}",
                       setting, "fleet v6 (11d2)", "",
                       "cv_auc", row["cv_auc"], decision, src))
        rows.append(r(prompt, "C3 wide windows", f"{row['lookback']}d/{row['min_coverage']}/{row['algorithm']}",
                       setting, "fleet v6 (11d2)", "",
                       "cv_auc_std", row["cv_auc_std"], decision, src))
        for i, a in enumerate(row["fold_aucs"], 1):
            rows.append(r(prompt, "C3 wide windows", f"{row['lookback']}d/{row['min_coverage']}/{row['algorithm']}",
                           setting, "fleet v6 (11d2)", f"fold {i}",
                           "auc", a, decision, src))
    return rows


# -- Step 4a: Algorithm contest -----------------------------------------------
def step4a():
    src = "step4_algorithm_contest.json"
    d = load(src)
    rows = []
    prompt = "11c C4a"
    decision = "XGBoost winner (0.7818)"
    for family_name, fam in d["families"].items():
        rows.append(r(prompt, "C4a algorithm contest", f"family={family_name}",
                       f"best_params", "fleet v6 (11d2)", "",
                       "best_auc", fam["cv_auc"], decision, src))
        if fam.get("best_fold_aucs"):
            for i, a in enumerate(fam["best_fold_aucs"], 1):
                rows.append(r(prompt, "C4a algorithm contest", f"family={family_name}",
                               f"best_params", "fleet v6 (11d2)", f"fold {i}",
                               "auc", a, decision, src))

    # winner
    w = d["winner"]
    rows.append(r(prompt, "C4a algorithm contest", f"winner={w['algorithm']}",
                   json.dumps(w["params"]), "fleet v6 (11d2)", "",
                   "cv_auc", w["cv_auc_full"], decision, src))
    for i, a in enumerate(w["fold_aucs_full"], 1):
        rows.append(r(prompt, "C4a algorithm contest", f"winner={w['algorithm']}",
                       json.dumps(w["params"]), "fleet v6 (11d2)", f"fold {i}",
                       "auc", a, decision, src))

    # v6 comparison
    for alg, comp in d.get("v6_comparison", {}).items():
        rows.append(r(prompt, "C4a algorithm contest", f"v6 comparison {alg}",
                       f"v6={comp['v6_auc']}, 11c={comp['11c_auc']}", "fleet v6", "",
                       "delta", comp["delta"], decision, src))
    return rows


# -- Step 4b: Add-on contests -------------------------------------------------
def step4b():
    src = "step4_addons.json"
    d = load(src)
    rows = []
    prompt = "11c C4b"
    for group_name, grp in d["groups"].items():
        decision = "kept" if grp.get("kept") else "not kept"
        study = f"C4b addon {group_name}"
        mg = grp.get("mean_gain", "")
        bf = grp.get("better_folds", "")
        rows.append(r(prompt, study, f"add-on {group_name}",
                       f"inputs={grp.get('inputs', 'from_step0e')}", "fleet v6 (11d2)", "",
                       "mean_gain", mg, decision, src))
        rows.append(r(prompt, study, f"add-on {group_name}",
                       f"inputs={grp.get('inputs', 'from_step0e')}", "fleet v6 (11d2)", "",
                       "better_folds", bf, decision, src))
        if "folds" in grp:
            for fi, fold_data in enumerate(grp["folds"], 1):
                rows.append(r(prompt, study, f"add-on {group_name}",
                               f"inputs={grp.get('inputs', '')}", "fleet v6 (11d2)", f"fold {fi}",
                               "auc", fold_data["auc"], decision, src))
        if "gains" in grp:
            for fi, gain in enumerate(grp["gains"], 1):
                rows.append(r(prompt, study, f"add-on {group_name}",
                               f"inputs={grp.get('inputs', '')}", "fleet v6 (11d2)", f"fold {fi}",
                               "gain", gain, decision, src))
    return rows


# -- Step 4c: List design comparison ------------------------------------------
def step4c():
    src = "step4_list_design.json"
    d = load(src)
    rows = []
    prompt = "11c C-list"
    decision = "daily/10/7d best precision (0.200)"
    for design in d["designs"]:
        setting = f"freq={design['frequency']},size={design['size']},horizon={design['horizon']}"
        rows.append(r(prompt, "C-list design", f"{design['frequency']}/{design['size']}/{design['horizon']}d",
                       setting, "fleet v6 (11d2)", "",
                       "mean_precision", design["mean_precision"], decision, src))
        rows.append(r(prompt, "C-list design", f"{design['frequency']}/{design['size']}/{design['horizon']}d",
                       setting, "fleet v6 (11d2)", "",
                       "mean_lift", design["mean_lift"], decision, src))
        rows.append(r(prompt, "C-list design", f"{design['frequency']}/{design['size']}/{design['horizon']}d",
                       setting, "fleet v6 (11d2)", "",
                       "mean_recall", design["mean_recall"], decision, src))
        for fi, pf in enumerate(design["per_fold"], 1):
            rows.append(r(prompt, "C-list design", f"{design['frequency']}/{design['size']}/{design['horizon']}d",
                           setting, "fleet v6 (11d2)", f"fold {fi}",
                           "precision", pf["precision"], decision, src))

    # Precision comparisons
    for k, v in d.get("precision_comparison", {}).items():
        rows.append(r(prompt, "C-list design", f"precision comparison {k}",
                       f"top {k}", "fleet v6 (11d2)", "",
                       "name_linked_prec", v["name_linked"], decision, src))
        rows.append(r(prompt, "C-list design", f"precision comparison {k}",
                       f"top {k}", "fleet v6 (11d2)", "",
                       "all_linked_prec", v["all_linked"], decision, src))

    # Simple rules
    for rule, rv in d.get("simple_rules_comparison", {}).items():
        rows.append(r(prompt, "C-list design", f"simple rule {rule}",
                       rule, "fleet v6 (11d2)", "",
                       "rule_prec50", rv["rule_prec50"], decision, src))

    # Quota list
    for qi, ql in enumerate(d.get("quota_list", []), 1):
        rows.append(r(prompt, "C-list design", f"quota list",
                       f"fold {qi}", "fleet v6 (11d2)", ql["fold"],
                       "precision", ql["precision"], decision, src))

    return rows


# -- Step 5b: Mac check -------------------------------------------------------
def step5b():
    src = "step5b_mac_check.json"
    d = load(src)
    rows = []
    prompt = "11c C5b"
    decision = "data sufficient for a model (14/15 readings)"
    rows.append(r(prompt, "C5b Mac check", "Mac data completeness",
                   "total_pcs", "Mac fleet", "",
                   "mac_pcs", d["mac_pcs"], decision, src))
    rows.append(r(prompt, "C5b Mac check", "Mac data completeness",
                   "telemetry_coverage", "Mac fleet", "",
                   "mac_telemetry_pct", d["mac_telemetry_pct"], decision, src))
    for reading, rd in d["reading_completeness"].items():
        rows.append(r(prompt, "C5b Mac check", f"Mac reading {reading}",
                       reading, "Mac fleet", d["sample_week"],
                       "pct_pcs_with_data", rd["pct_pcs_with_data"], decision, src))
    s = d["summary"]
    rows.append(r(prompt, "C5b Mac check", "Mac data completeness",
                   "summary", "Mac fleet", "",
                   "readings_present", s["readings_present"], decision, src))
    rows.append(r(prompt, "C5b Mac check", "Mac data completeness",
                   "summary", "Mac fleet", "",
                   "readings_absent", s["readings_absent"], decision, src))
    return rows


# -- Main ---------------------------------------------------------------------
def main():
    all_rows = []
    all_rows.extend(step0a())
    all_rows.extend(step0b())
    all_rows.extend(step0c())
    all_rows.extend(step0d())
    all_rows.extend(step0e_fleet())
    all_rows.extend(step0e_driver_app())
    all_rows.extend(step1())
    all_rows.extend(step2())
    all_rows.extend(step3())
    all_rows.extend(step4a())
    all_rows.extend(step4b())
    all_rows.extend(step4c())
    all_rows.extend(step5b())

    # Read existing rows for deduplication
    existing = set()
    if CSV_PATH.exists():
        with open(CSV_PATH, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = (row.get("date", ""), row.get("prompt", ""),
                       row.get("study", ""), row.get("setting_and_value", ""),
                       row.get("fold_or_week", ""), row.get("metric", ""))
                existing.add(key)

    new_rows = []
    for row in all_rows:
        key = (row["date"], row["prompt"], row["study"],
               row["setting_and_value"], row["fold_or_week"], row["metric"])
        if key not in existing:
            new_rows.append(row)
            existing.add(key)

    if new_rows:
        write_header = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
        with open(CSV_PATH, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=HEADER)
            if write_header:
                writer.writeheader()
            writer.writerows(new_rows)

    print(f"Prompt 11c: {len(all_rows)} total rows, {len(new_rows)} new (deduplicated).")
    # Count total
    with open(CSV_PATH, newline="") as f:
        total = sum(1 for _ in f) - 1
    print(f"all_results.csv now has {total} rows.")


if __name__ == "__main__":
    main()
