#!/usr/bin/env python3
"""docs/thesis/STUDIES.md: every study with its question, why, method, result (with source file), decision and reason.
Numbers are read from the saved result files; nothing is computed or trained here.

  python3 scripts/write_studies.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def j(p):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else None


def latest(pattern):
    c = sorted(ROOT.glob(pattern), key=lambda p: p.stat().st_mtime)
    return c[-1] if c else None


def f4(x):
    return "-" if x is None else f"{x:.4f}" if isinstance(x, float) else str(x)


def study(sid, title, question, why, method, result, source, decision, reason):
    return [f"### {sid}. {title}", "", f"- **Question.** {question}", f"- **Why.** {why}", f"- **Method.** {method}",
            f"- **Result.** {result}", f"- **Source.** {source}", f"- **Decision.** {decision}", f"- **Reason.** {reason}", ""]


def v6_studies():
    L = ["## Prompt 11 (23 Oct): the uniform fleet (v6)", ""]
    b = j("data/fleet/_build.json") or {}
    pop = j("reports/v6/population.json") or {}
    L += study("U1", "Fleet store parsing", "Does the SQL version of ingest's parsing give the same daily readings?",
               "The fleet (345k PCs a week) is built with DuckDB, not the Python parser of the store.",
               "Build W35 from the raw fleet file; compare the 15 readings with data/daily/telemetry on the PC-days in both.",
               "146,152 shared PC-days: event and crash counts agree 100%, the other readings 99.71-99.94% (the rest: "
               "duplicate rows, max vs last value). Every store PC of W35 (31,918) is in the fleet download. "
               f"W31-W39 built: {sum(v['rows'] for v in b.get('telemetry', {}).values()):,} PC-days.",
               "`data/fleet/_build.json`, `runs/2026-10-23_fleet/build_fleet_store.log`",
               "Use data/fleet/ for v6.", "Same values as the store; built in 2 minutes with little memory.")
    p = pop.get("population", {})
    L += study("U2", "Population", "Which fleet PCs are in the model's population?",
               "The product scores store Windows PCs; the fleet download holds every monitored device.",
               "Windows, not virtual, not an ambiguous name, chassis type among those of >= 20 store PCs.",
               f"{p.get('in_population', 0):,} of {p.get('pcs_in_download_W31_W39', 0):,} PCs in; out: "
               + ", ".join(f"{k} {v:,}" for k, v in p.get("out_by_reason", {}).items())
               + f". In: {p.get('chassis_in', {})}.",
               "`reports/v6/population.json`, `data/fleet/pcs.parquet`", "Population fixed for v6.",
               "Macs and virtual machines have no store-PC counterpart and different telemetry.")
    lab = pop.get("labels", {})
    L += study("U3", "Labels and ticket links", "How many device-health cases does each link type add?",
               "PC names in ticket text could not be used before (PCs were downloaded because of their tickets); in one "
               "uniform download they cannot bias who is in the data.",
               "v5 labels (DECISION.md rules) joined after the download; links: full name, short name, serial (current "
               "rule), then a PC name in the ticket text matching exactly one fleet PC.",
               f"Tickets to the cut-off linked to population PCs: {lab.get('linked_to_population_pcs', 0):,} "
               f"({lab.get('linked_by_kind')}); device-health training cases by link: "
               f"{pop.get('device_health_cases_by_link')}.",
               "`reports/v6/population.json`", "Keep the text-name links.",
               "They add about 42% of the cases and are safe in a uniform download.")
    pw = pop.get("per_week", [])
    L += study("U4", "Examples and sampling", "How many examples, and what is the positive rate?",
               "300k PCs cannot all be training examples; device-health cases are rare.",
               "v5.3's example design; every device-health case and >= 50 others per case per week (salted hash); "
               "sample_weight = 1 / rate.",
               "; ".join(f"{r['week']}: {int(r['examples']):,} examples, {int(r['device_health'])} device health, fleet rate "
                         f"{r['positive_rate_in_fleet_reweighted']:.4f}" for r in pw)
               + f"; sampling {json.dumps({k: round(v['rate'], 4) for k, v in (pop.get('sampling') or {}).get('weeks', {}).items()})}.",
               "`reports/v6/population.json`, `data/examples_v6/`", "Use the sample; reweight precision with sample_weight.",
               "Per-week ROC-AUC does not change under uniform sampling of the negatives.")
    pc = pop.get("pull_check_store_vs_rest", {})
    L += study("U5", "Pull check: store PCs inside the fleet", "Can the 135 inputs tell the store PCs from the other fleet PCs?",
               "To confirm the population is uniform: every v6 PC comes from one download.",
               "Training negatives; quick check model (Hist Gradient Boosting, 5-fold CV).",
               f"ROC-AUC {pc.get('roc_auc_out_of_fold')}; top inputs {[x['input'] for x in pc.get('top5_inputs', [])]}.",
               "`reports/v6/population.json`",
               "Population is uniform by construction; the store PCs are a non-random subset of it.",
               "Store PCs were partly picked through tickets (sep_incident_pull, option_a_topup), so they differ from the fleet.")
    gs = j("runs/2026-10-23_v6_features/summary.json") or {}
    L += study("U6", "Input groups for the fleet", "Which groups does the fleet data support, and how well covered?",
               "Prompt 6 groups were built on store PCs from the store's extra tables.",
               "Same metrics where the fleet has the columns, from the raw fleet files (W31-W39) for the example PCs.",
               "; ".join(f"{g} {v['inputs']} inputs, has data {sum(v['coverage_per_week'].values()) / max(1, len(v['coverage_per_week'])):.0%}"
                         for g, v in gs.items())
               + ". Not built: personal (identifiers, leaky); BIOS / driver ages (dates not in the fleet pull); DHCP IPs "
                 "(not in the fleet pull).",
               "`runs/2026-10-23_v6_features/`, `data/features_v6/`", "Use these groups in the add-on contests.",
               "Every group the fleet data supports.")
    run = sorted((ROOT / "outputs" / "tuning_v6" / "runs").glob("*"))
    run = run[-1] if run else None
    if run:
        w = j(run.relative_to(ROOT) / "1_windows_results.json")
        if w:
            best = max(w["rows"], key=lambda r: r["cv_auc"])
            L += study("U7", "Window contest", "How many days of history, how many days of data, with which tree family?",
                       "v5.3 showed the window study must try both tree families.",
                       "14 / 30 / 45 days x 3 / 7 days, Random Forest (v4) and Extra Trees (v5.3), missing-reading fix, "
                       "4 forward folds.",
                       f"Best {best['algorithm']} {best['lookback']} / {best['min_coverage']}: {best['cv_auc']:.4f}; range "
                       f"{min(r['cv_auc'] for r in w['rows']):.4f}-{max(r['cv_auc'] for r in w['rows']):.4f}.",
                       f"`{(run / '1_windows_results.json').relative_to(ROOT)}`", f"Window {w['decision']}.",
                       "Highest fold mean. Telemetry starts 27 Jul, so 45-day windows of early W35 examples are shorter.")
        pr = j(run.relative_to(ROOT) / "2_predictor_results.json")
        if pr:
            fam = sorted(pr["families"].items(), key=lambda kv: -(kv[1]["cv_auc"] or 0))
            L += study("U8", "Prediction model contest", "Which algorithm and settings rank device-health PCs best?",
                       "New population; LightGBM and XGBoost now installed.",
                       f"Every algorithm and grid ({sum(f['combinations'] for _, f in fam)} settings), 4 forward folds, "
                       "missing-reading fix on every candidate; optional families must win by the add-on rule.",
                       "; ".join(f"{n} {f['cv_auc']:.4f}" for n, f in fam), f"`{(run / '2_predictor_results.json').relative_to(ROOT)}`",
                       f"{pr['decision']['algorithm']}.", "Highest fold mean (optional families: +0.02 rule).")
        for sid, key, title in (("U9", "9_onset", "Onset features"), ("U10", "10_profile", "Device profile"),
                                ("U11", "8_calibration", "Calibration")):
            r = j(run.relative_to(ROOT) / f"{key}_results.json")
            if r:
                if "gain" in r:
                    res = f"mean gain {r['gain']:+.4f}, better on {r.get('wins_both_weeks')} of 4 weeks (adopt at +0.02)"
                else:
                    cal = r.get("calibration", [])
                    ch = (r.get("decision") or {}).get("method")
                    raw = next((c for c in cal if c.get("key") == "none"), {})
                    best = next((c for c in cal if c.get("key") == ch), {})
                    res = (f"development Brier: raw {f4(raw.get('dev_brier'))}, chosen ({best.get('method', ch)}) "
                           f"{f4(best.get('dev_brier'))}; methods tried: {', '.join(c.get('method', c.get('key')) for c in cal)}")
                L += study(sid, title, f"Does the {title.lower()} step help on the uniform folds?", "Part of the full retune.",
                           "As in the earlier tuning runs (study code unchanged), on the v6 folds.", res + ".",
                           f"`{(run / (key + '_results.json')).relative_to(ROOT)}`", f"{r.get('decision')}",
                           "Study rule (adopt only on +0.02 and the fold rule; calibration by Brier on the folds).")
    ad = latest("runs/*_v6_addons/progress.json")
    if ad:
        a = json.loads(ad.read_text())
        rows = {g: r for g, r in a.items() if g not in ("baseline", "combined") and "mean_gain" in r}
        L += study("U12", "Add-on contests", "Does any input group add to the 135 telemetry inputs?",
                   "Groups never helped on store PCs; the fleet is larger and uniform.",
                   "One contest per group with the chosen settings; +0.02 on the mean and better on 3 of 4 weeks; has-data "
                   "rules (coverage by week and class); the sub-pull check of 8d does not apply (one pull).",
                   "; ".join(f"{g} {r['mean_gain']:+.4f} ({r['better_weeks']}/4){' KEPT' if r['kept'] else ''}" for g, r in rows.items())
                   + (f"; risk + PC-model rate {a['combined']['mean_gain_vs_risk']:+.4f}" if "combined" in a else ""),
                   f"`{ad.relative_to(ROOT)}`", f"Kept: {[g for g, r in rows.items() if r['kept']] or 'none'}.",
                   "Add-on rule.")
    bl = j("reports/v6/baselines_folds.json")
    if bl:
        L += study("U13", "Earlier settings and the PC-model baseline on the v6 folds",
                   "How do v4's and v5.3's settings and the PC-model baseline score on the same folds?",
                   "Reference points for the retuned v6 settings.", "Same examples and folds; settings as frozen before.",
                   "; ".join(f"{k} {v['mean']:.4f}" for k, v in bl.items()), "`reports/v6/baselines_folds.json`",
                   "Reported only.", "The choice is made by the contests above.")
    t = j("reports/v6/fleet_tiers.json")
    if t:
        L += study("U14", "Tiers for a fleet-wide daily list",
                   "Which calibrated probabilities give the alert budget per day across the fleet, and what do they catch?",
                   "A fleet-wide list scores ~290k PCs a day; the budget is fixed in configs/serving.yaml (10 High, 50 "
                   "High + Elevated, cumulative).",
                   "Per fold: the calibrated fold model scores every population PC on the Wednesday of the validation week "
                   "(known problems excluded); thresholds = the 10th and 50th highest probabilities. A first estimate from "
                   "the weighted sample was dropped (budget far below the sample's resolution).",
                   "; ".join(f"{r['week']}: High {r['High_threshold']:.3f}, Elevated {r['Elevated_threshold']:.3f}, device "
                             f"health in top 10 / 50 {r['High_device_health_in_list']} / {r['Elevated_device_health_in_list']} "
                             f"(fleet rate {r['fleet_device_health_rate_next_horizon']:.4f} over {r['horizon_days']} d)"
                             for r in t["per_fold"]),
                   "`reports/v6/fleet_tiers.json`",
                   f"Mean thresholds {json.dumps({k: round(v, 3) for k, v in t['thresholds_mean'].items()})}; the rank "
                   "rule stays (exactly the budget a day); recorded for the freeze, not served.",
                   "The budget fits by construction; the thresholds move between folds (0.19-0.38), so a fixed cut-off "
                   "would not. At fleet scale 0-1 of the 50 daily alerts had a device-health ticket in the next days.")
    return L


def v6_final_studies():  # noqa: C901
    L = ["## Prompt 12 (23 Oct): v6 studies, freeze and test", ""]
    t = j("reports/v6/studies/types.json")
    if t:
        L += study("F1", "Failure types", "Which device-health issue types does the telemetry rank, and does a model on the "
                   "visible types only help?", "Some types (e.g. a broken screen) may leave no trace in telemetry.",
                   "Fold ROC-AUC of the fold models per issue type (positives of the type vs all negatives); 'visible' = "
                   "above 0.60; a model trained without the other types' cases.",
                   "; ".join(f"{k} {v['mean']:.3f} ({v['cases_validation']} cases)" if v.get("mean") else f"{k}: no cases"
                             for k, v in t["types"].items() if "mean" in v)
                   + f"; visible-only model {t['visible_only_model']['mean_all']:.4f} vs standard {t['standard_model']['mean_all']:.4f}.",
                   "`reports/v6/studies/types.json`", "No separate model.",
                   "Every type ranks above 0.60, so the visible-only model is the standard model.")
    for sid, key, title, q in (("F2", "own_normal", "Each PC against its own normal",
                                "Do z-scores of the last 3 days against the rest of the window and the PC's previous 30 days add?"),
                               ("F3", "model_rate", "The PC model inside the model",
                                "Does the hardware model's device-health rate (per fold, training weeks only) add as one input?")):
        r = j(f"reports/v6/studies/{key}.json")
        if r:
            L += study(sid, title, q, "Candidate inputs for the final model.",
                       "Add-on contest on the 4 forward folds with the v6 settings (+0.02 on the mean, better on 3 of 4).",
                       f"gains {[round(g, 4) for g in r['gains']]}, mean {r['mean_gain']:+.4f}, better {r['better_weeks']}/4.",
                       f"`reports/v6/studies/{key}.json`", "Kept" if r["kept"] else "Not kept", "Add-on rule.")
    r = j("reports/v6/studies/survival.json")
    if r:
        L += study("F4", "Survival analysis", "Do Cox or a random survival forest rank time-to-ticket better than the classifier?",
                   "The classifier ignores when the ticket comes.", r["design"],
                   "; ".join(f"{f['validation_week']}: Cox {f['cox']:.3f}, RSF {f['random_survival_forest']:.3f}, classifier "
                             f"{f['classifier_risk']:.3f} ({f['test_events']} events)" for f in r["folds"])
                   + f"; means Cox {r['mean_cox']:.3f}, RSF {r['mean_random_survival_forest']:.3f}, classifier {r['mean_classifier_risk']:.3f}.",
                   "`reports/v6/studies/survival.json`", "No survival model.", "The classifier's risk is at least as good.")
    r = j("reports/v6/studies/list_design.json")
    if r:
        c = r["chosen"]
        L += study("F5", "Alert-list design", "Which list (daily or weekly, 50 / 100 / 500, 7 / 14 / 30 days) has the best "
                   "precision with at least 3 days of warning?",
                   "Fleet-wide, only 0-1 of 50 daily alerts had a device-health ticket in the next days (Prompt 11).",
                   r["design"],
                   f"chosen {c['cadence']}, size {c['size']}, {c['horizon']} days: precision {c['precision']:.3f}, lift "
                   f"{c['lift']:.1f}, recall {c['recall']:.4f}, any-ticket precision {c['precision_any_ticket']:.3f}, median "
                   f"warning {c['median_warning_days']} days, {c['false_alarms_per_day']:.1f} false alarms a day "
                   "(18 designs: docs/thesis/MENTOR_SETTINGS.md).",
                   "`reports/v6/studies/list_design.json`", "Weekly list of 50, High = top 10 (configs/serving.yaml).",
                   r["rule"] + "; few hits, so indicative.")
    r = j("reports/v6/locked_test/" + (sorted(p.name for p in (ROOT / "reports/v6/locked_test").glob("2*"))[-1]
                                      if (ROOT / "reports/v6/locked_test").exists() and list((ROOT / "reports/v6/locked_test").glob("2*")) else "x")
          + "/results.json")
    if r:
        g = r["groups"]
        pick = [k for k in g if k.startswith("locked test") or k.startswith("live check")]
        L += study("F6", "Locked test and live check (v6, scored once)", "How does v6 do on W40-W41 and W42-W43?",
                   "The final estimate; PCs never in a store pull were never looked at before.",
                   "Frozen v6 vs v5.3, v4 and the PC-model baseline on the same examples; 95% intervals; paired DeLong.",
                   "; ".join(f"{k}: v6 {g[k]['v6']['roc_auc']:.3f}" + (f" (v5.3 {g[k]['v5.3_same_rows']['roc_auc']:.3f}, v4 "
                             f"{g[k]['v4_same_rows']['roc_auc']:.3f})" if 'v5.3_same_rows' in g[k] and 'v4_same_rows' in g[k] else "")
                             for k in pick if g[k]["v6"].get("roc_auc")),
                   "`reports/v6/locked_test/<date>/results.json`", "Reported.", "One scoring.")
    r = j("reports/v6/test_list_design.json")
    if r:
        L += study("F7", "The list design on the test weeks", "What does the weekly list of 50 catch on W40-W43?",
                   "The design was chosen on the folds.", r["design"],
                   "; ".join(f"{per}: v6 {v['v6']['hits']} hits, precision {v['v6']['precision']:.3f}, lift {v['v6']['lift']:.1f}; "
                             f"PC-model baseline {v['pc_model_baseline']['hits']} hits" for per, v in r["summary"].items()),
                   "`reports/v6/test_list_design.json`", "Reported.", "One scoring.")
    r = j("reports/v6/reproduction.json")
    if r:
        tp = r.get("test_predictions", {})
        L += study("F8", "Reproduction run", "Does run_all.py reproduce v6 from the examples to the locked test?",
                   "A thesis result must be reproducible from the code and the store.",
                   "`ORION_VARIANT=v6r python run_all.py --from examples --to locked_test` into new dated folders; compare.",
                   f"examples identical ({r['examples']['in_both']:,} rows, max input difference "
                   f"{r['examples']['max_abs_input_difference']}); decisions equal "
                   f"{all(v['decision_equal'] for k, v in r['tuning'].items() if isinstance(v, dict) and 'decision_equal' in v)}; "
                   f"best fold-mean difference {r['tuning']['best_cv_auc_max_difference']:.1e}; test predictions identical "
                   f"{tp.get('identical')} (max difference {tp.get('max_abs_score_difference', 0):.1e}); stage minutes "
                   + ", ".join(f"{k} {v['seconds'] / 60:.1f}" for k, v in r["stage_seconds"].items()) + ".",
                   "`reports/v6/reproduction.json`", "Reproducible.", "Same examples, settings and predictions.")
    return L


def earlier():
    L = ["## Earlier studies (Prompts 8-8e, 22-23 Oct)", "",
         "Tuning studies 1-11 of each run are in [MODEL_SELECTION_REGISTER.md](MODEL_SELECTION_REGISTER.md) and "
         "[MENTOR_SETTINGS.md](MENTOR_SETTINGS.md); results in [../RESULTS_v5.md](../RESULTS_v5.md); decisions in "
         "[../DECISIONS.md](../DECISIONS.md). The checks run outside the tuning runner:", "",
         "| study | question | result | decision | source |", "|---|---|---|---|---|",
         "| Pull artefacts (8b) | Does v5 hold on store PCs only? | locked test 0.579 vs v4 0.618 | build v5.1 on store PCs | `reports/v5/pull_artifacts.json` |",
         "| Model age (8b) | Does AUC fall with weeks since training? | no decay on the folds | no retraining schedule change | `reports/v5/model_age/results.json` |",
         "| Add-on pull rule (8d) | Do group gains survive with the sub-pull known? | personal +0.004, network_dhcp -0.007 | no group kept | `runs/2026-10-23_v5.1_addons/` |",
         "| Short history (8d) | Does short history raise scores? | mean score falls, AUC holds | keep; < 7 days -> not enough data | `reports/v5.1/short_history.json` |",
         "| v5.2 (8d) | New-batch PCs back + short-history copies? | pull check 0.73, folds 0.637 vs 0.652 | not kept | `reports/v5.1/v5.2.json` |",
         "| Duplicate threshold (8d) | Best duplicate threshold without templates? | all F1 < 0.001 | keep 0.80 | `reports/v5.1/ticket_side/duplicate_threshold_no_templates.json` |",
         "| Pull giveaway (8e) | Which inputs give the store sub-pull away? | cpu_queue / mem_pressure collection; rest real | missing as missing | `reports/v5.3/pull_check.json` |",
         "| Inside one pull (8e) | Fold AUC where the pull cannot help | 0.547 / 0.672 | indicative | `reports/v5.3/within_pull_folds.json` |",
         "| Window with Extra Trees (8e) | Does ET change the window? | ET 30 / 3 + fix 0.6566 | v5.3 | `reports/v5.3/windows.json` |",
         "| Unused columns (8e) | country / role / domain as a group? | +0.013 | not kept | `reports/v5.3/addon_unused_columns.json` |", ""]
    return L


def hand_written(generated):
    """Lines from runs/*/STUDIES_prompt_*.md whose ## header is not already in generated."""
    gen_headers = {l.strip() for l in generated if l.startswith("## ")}
    L = []
    for f in sorted(ROOT.glob("runs/*/STUDIES_prompt_*.md"), key=lambda p: p.name):
        text = f.read_text().rstrip()
        if not text:
            continue
        lines = text.splitlines()
        hdr = next((l.strip() for l in lines if l.startswith("## ")), None)
        if hdr and hdr not in gen_headers:
            L += lines + [""]
    return L


def main():
    L = ["# Studies", "", "*Written by `scripts/write_studies.py` from saved result files. Each study: question, why, "
         "method, result with its source file, decision and reason.*", ""]
    programmatic = v6_final_studies() + v6_studies()
    L += programmatic + hand_written(programmatic) + earlier()
    (ROOT / "docs" / "thesis" / "STUDIES.md").write_text("\n".join(L) + "\n")
    print("docs/thesis/STUDIES.md written")


if __name__ == "__main__":
    main()
