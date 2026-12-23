#!/usr/bin/env python3
"""docs/RESULTS_v5.md (every number with its source file and that file's time, beside v4) and
docs/thesis/MENTOR_SETTINGS.md for the v5 run (every setting tried per algorithm, with its scores).

  python3 scripts/v5_report.py [--run DIR]

Reads saved files only; fits nothing. The v4 mentor page is kept as docs/old/MENTOR_SETTINGS_v4.md.
v5.1 (Prompt 8d, store PCs only): RESULTS_v5.md opens with a v5.1 section beside v5 and v4 (v5's own sections follow,
unchanged); MENTOR_SETTINGS.md is written for the v5.1 tuning run, and the v5 page is kept as
docs/old/MENTOR_SETTINGS_v5.md.
"""

import argparse
import json
import shutil
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.selection import splits as SP  # noqa: E402

OUT, OUT51 = SP.outputs("v5"), SP.outputs("v5.1")          # v5 sections read v5's folders whatever the variant
TUNING_V5, TUNING_V4 = OUT["tuning"], ROOT / "outputs" / "tuning" / "runs" / "2026-10-12"


def src(p):
    p = Path(p)
    if not p.exists():
        return f"`{p.relative_to(ROOT) if p.is_absolute() else p}` (NOT FOUND)"
    return f"`{p.relative_to(ROOT)}` ({datetime.fromtimestamp(p.stat().st_mtime):%Y-%m-%d %H:%M})"


def j(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def latest(pattern):
    c = sorted(ROOT.glob(pattern), key=lambda p: p.stat().st_mtime)
    return c[-1] if c else None


def f4(x):
    return "-" if x is None else f"{x:.4f}" if isinstance(x, float) else str(x)


def last_run(tuning):
    runs = sorted((tuning / "runs").glob("*")) if (tuning / "runs").exists() else []
    return runs[-1] if runs else tuning


def auc_ci(m):
    if not m or m.get("roc_auc") is None:
        return "-"
    return f"{m['roc_auc']:.3f} ({m['ci_low']:.3f}-{m['ci_high']:.3f})"


def p_of(d):
    return f4((d or {}).get("p_value", (d or {}).get("p")))


def pk_txt(pk):
    return f"{pk['mean_gain']:+.4f}, {pk['better_weeks']}/4" if pk else "-"


def v51_md():  # noqa: C901
    """The v5.1 section (store PCs only), beside v5 and v4."""
    L = ["## v5.1: store PCs only (23 Oct)", "",
         "**Why v5.1.** The 22 Oct pulls new_pcs and text_pcs downloaded PCs *because they had tickets*. Their telemetry "
         "differs from the store PCs' (different pull and collection), so v5 partly learned which pull a PC came from: on "
         "store PCs only, v5 scored 0.579 on the locked test against 0.618 for v4 (v5 section 10). v5.1 is built only "
         "from PCs pulled independently of their labels: the uniform store pulls (option_a, option_a_topup, "
         "sep_incident_pull, sep_controls, extended by oct_extend and backfill_extra). new_pcs / text_pcs are never used; "
         "fresh controls only in the fresh-PC test. Every example has a `pull` column, and the leak check stops any run "
         "with a row from a pull selected by tickets. v5 (below) is kept as it was.", "",
         "**The locked test is not untouched for v5.1.** It had been looked at before v5.1 was built (the smoke harness, "
         "the v5 scoring of Prompt 8, the store-PC split of Prompt 8b, which is why v5.1 exists). v5.1's settings were "
         "chosen on the forward folds only; read its test numbers as a confirmation check (`docs/DECISIONS.md`).", "",
         "**Caveat inside the store population.** The device-health rate differs ~18x between the store sub-pulls "
         "(option_a 8.3%, option_a_topup 4.5%, sep_incident_pull 4.9%, sep_controls 0.5% of training examples), and the "
         "core 135 inputs tell healthy PCs of different sub-pulls apart (ROC-AUC 0.74-0.84); telling a model the sub-pull "
         "adds +0.07-0.08 fold AUC. v5.1 may still learn part of that signature (`runs/2026-10-23_v5.1_addons/`).", ""]
    c = j(ROOT / "runs" / "2026-10-23_v5.1_splits" / "counts.json")
    if c:
        pc = c.get("pull_check", {})
        L += ["### Population", "", f"- Final training (W35-W39): {c['final_training']['examples']:,} examples, "
              f"{c['final_training'].get('device_health', '-')} device health. Examples by role / pull: "
              + ", ".join(f"{k} {v:,}" for k, v in c.get("population", {}).get("pulls_in_examples", {}).items()) + ".",
              f"- Pull check (fresh-control negatives vs unseen locked-test negatives on the 135 inputs): ROC-AUC "
              f"{f4(pc.get('roc_auc_out_of_fold'))} (flag above 0.60).",
              f"- Source: {src(ROOT / 'runs' / '2026-10-23_v5.1_splits' / 'counts.json')}.", ""]
    run51, run5 = last_run(OUT51["tuning"]), last_run(OUT["tuning"])
    t51, t5, t4 = j(OUT51["tuned_params"]), j(OUT["tuned_params"]), j(TUNING_V4 / "tuned_params.json")
    if t51:
        L += ["### Chosen settings", "", "| setting | v5.1 (store PCs) | v5 (all PCs) | v4 |", "|---|---|---|---|"]
        for k in ("window", "predictor", "features", "calibration", "text_model"):
            g = lambda t: f"`{json.dumps((t or {}).get(k), default=str)[:160]}`"           # noqa: E731
            L.append(f"| {k} | {g(t51)} | {g(t5)} | {g(t4)} |")
        L.append(f"\nSources: {src(OUT51['tuned_params'])}; {src(OUT['tuned_params'])}; v4 {src(TUNING_V4 / 'tuned_params.json')}.")
        L.append("")
    p51, p5 = j(run51 / "2_predictor_results.json"), j(run5 / "2_predictor_results.json")
    if p51:
        L += ["### Fold means: best setting of each algorithm (4 forward folds W36 / W37 / W38 / W39)", "",
              "| algorithm | v5.1 mean | v5.1 folds | v5 mean | v5 folds |", "|---|---:|---|---:|---|"]
        fo = lambda f: " / ".join(f4(a) for a in (f.get("all_combos") or [{}])[0].get("fold_aucs", []))  # noqa: E731
        for n, f in sorted(p51["families"].items(), key=lambda kv: -(kv[1]["cv_auc"] or 0)):
            g5 = (p5 or {}).get("families", {}).get(n, {})
            L.append(f"| {n} | {f4(f['cv_auc'])} | {fo(f)} | {f4(g5.get('cv_auc'))} | {fo(g5) if g5 else '-'} |")
        L.append(f"\nv5.1 is scored on store-PC folds, v5 on all-PC folds (different validation rows): the drop is mostly "
                 f"v5's pull signature leaving. Sources: {src(run51 / '2_predictor_results.json')}; "
                 f"{src(run5 / '2_predictor_results.json')}.")
        L.append("")
    sd = j(OUT51["reports"] / "serving_decision.json")
    if sd:
        L += ["### Serving decision (clean store-PC folds, not the test)", "",
              "| settings retrained on the clean folds | window | folds W36 / W37 / W38 / W39 | mean |", "|---|---|---|---:|"]
        for k in ("v5.1 settings", "v5 settings", "v4 settings"):
            r = sd[k]
            L.append(f"| {k} ({r['predictor']['algorithm']}) | {r['window']['lookback']} / {r['window']['min_coverage']} | "
                     f"{' / '.join(f4(a) for a in r['fold_aucs'])} | {f4(r['mean'])} |")
        L += ["", f"Decision: **serve {sd['decision']['serve']}** (v5.1 minus v4 settings: {sd['decision']['margin']:+.4f}, "
              "far inside the fold-to-fold spread; the rule is the prompt's). v5's settings (30 / 7 window) score a little "
              "higher on the clean folds; the window study fixes the model to Random Forest, so Extra Trees + 30 / 7 was "
              f"never a candidate. Source: {src(OUT51['reports'] / 'serving_decision.json')}.", ""]
    adp = OUT51["tuned_params"].parent / "addons.json"
    ad, prog = j(adp), j(ROOT / "runs" / "2026-10-23_v5.1_addons" / "progress.json")
    if ad:
        L += ["### Add-on contests (keep: mean gain >= +0.02 and better on 3 of 4 weeks; has-data rules)", ""]
        if prog:
            L += ["| group | tested on | mean gain | better | with the sub-pull known | kept |", "|---|---|---:|---:|---|---|"]
            for g, r in sorted(prog.items()):
                if g in ("baseline", "combined") or "mean_gain" not in r:
                    continue
                pk = r.get("pull_known")
                L.append(f"| {g} | {'covered rows' if r['unstable'] else 'all rows'} | {r['mean_gain']:+.4f} | "
                         f"{r['better_weeks']}/4 | {pk_txt(pk)} | "
                         f"{'yes' if r['kept'] else 'no'} |")
            cm = prog.get("combined", {})
            if cm:
                L.append(f"\nRisk + PC-model rate: mean gain {cm['mean_gain_vs_risk']:+.4f} ({cm['better_weeks']}/4), "
                         f"{'kept' if cm['kept'] else 'not kept'}.")
        L += ["", f"Kept groups: {ad.get('kept_groups') or 'none'}. Source: {src(adp)}; evidence "
              "`runs/2026-10-23_v5.1_addons/` (personal_ablation.json, group_pull_check.json, gain_with_pull_known.json).", ""]
    cur = j(OUT51["models"] / "CURRENT.json")
    if cur:
        card = j(OUT51["models"] / cur["folder"] / "model_card.json")
        L += ["### Frozen v5.1 model", "", f"- `{(OUT51['models'] / cur['folder']).relative_to(ROOT)}` (MANIFEST.md with "
              f"sha256): {card['rows']:,} training examples, {card['device_health']} device health, {card['inputs']} inputs, "
              f"{card['predictor']['algorithm']}, window {card['window']['lookback']} / {card['window']['min_coverage']}, "
              f"calibration {card['calibration']}, groups {card['input_groups'] or 'none'}, combined {card['combined_model']}.", ""]
    lt = latest("reports/v5.1/locked_test/*/results.json")
    if lt:
        r = j(lt)
        L += ["### Locked test W40-W41, live check W42-W43, fresh-PC test (store PCs; known problems left out)", "",
              "ROC-AUC with 95% bootstrap intervals; v5 and v4 are the saved models on the same examples (their own "
              "windows; examples without a v4 / v5 window are left out of that pair). DeLong p: paired.", "",
              "| group | n | device health | v5.1 | v5 | v4 | PC-model baseline | p v5.1 vs v4 | p v5.1 vs baseline | p v5.1 vs v5 |",
              "|---|---:|---:|---|---|---|---|---:|---:|---:|"]
        for g, v in r["groups"].items():
            m = v["v5.1"]
            L.append(f"| {g} | {m['n']:,} | {m['positives']} | {auc_ci(m)} | {auc_ci(v.get('v5_same_rows'))} | "
                     f"{auc_ci(v.get('v4_same_rows'))} | {auc_ci(v.get('pc_model_baseline'))} | {p_of(v.get('delong_v5.1_vs_v4'))} | "
                     f"{p_of(v.get('delong_v5.1_vs_pc_model_baseline'))} | {p_of(v.get('delong_v5.1_vs_v5'))} |")
        L += ["", "Fresh-PC test caveat: its negatives are fresh controls from a separate pull, so the score also reflects "
              "how the fresh pull differs from the store pulls (pull check above), not only device health. Source: "
              f"{src(lt)}.", ""]
    sh = j(OUT51["reports"] / "short_history.json")
    if sh:
        L += ["### Short-history check (store-PC locked-test examples, history cut before the window end)", "",
              "| history | scored | not enough data yet (< 7 days) | ROC-AUC | full window, same examples | mean score | "
              "mean score, full window | mean score device health / others | share above the full-window top 10% |",
              "|---|---:|---:|---:|---:|---:|---:|---|---:|"]
        fw = sh["full window"]
        L.append(f"| full ({fw['days']} days) | {fw['scored']:,} | - | {f4(fw['roc_auc'])} | - | {f4(fw['mean_score'])} | - | "
                 f"{f4(fw['mean_score_device_health'])} / {f4(fw['mean_score_others'])} | {f4(fw['share_above_full_window_p90'])} |")
        for h, x in sh["by_history"].items():
            L.append(f"| {h} | {x['scored']:,} | {x['not_enough_data_yet']:,} | {f4(x['roc_auc'])} | "
                     f"{f4(x['full_window_on_same_examples']['roc_auc'])} | {f4(x['mean_score'])} | "
                     f"{f4(x['full_window_on_same_examples']['mean_score'])} | {f4(x['mean_score_device_health'])} / "
                     f"{f4(x['mean_score_others'])} | {f4(x['share_above_full_window_p90'])} |")
        L += ["", f"Rule: {sh['rule']}. A model that scored PCs high only for short history would show the mean score and "
              "the share above the full-window top 10% rising as history shrinks; both fall. Source: "
              f"{src(OUT51['reports'] / 'short_history.json')}.", ""]
    v52 = j(OUT51["reports"] / "v5.2.json")
    if v52:
        cf = v52["clean_folds"]
        L += ["### v5.2: new-batch PCs back + short-history copies (v5.1 settings, not retuned)", "",
              f"- Training rows by pull: {v52['rows']}; short-history copies of healthy store examples: {v52['short_copies']:,} "
              f"{v52['short_copies_by_days']}.",
              f"- Pull check (new_or_text vs store negatives): {f4(v52['pull_check_before']['roc_auc_out_of_fold'])} before, "
              f"{f4(v52['pull_check_after']['roc_auc_out_of_fold'])} after the copies (bar <= 0.55).",
              f"- Clean folds (store-PC validation rows): v5.2 {f4(cf['v5.2_mean'])} ({' / '.join(f4(a) for a in cf['v5.2'])}) vs "
              f"v5.1 {f4(cf['v5.1_mean'])} ({' / '.join(f4(a) for a in cf['v5.1'])}; built with all PCs loaded, so a few "
              "store rows differ from the v5.1 tuning frame: 0.6521 here vs 0.6535 there).",
              f"- **{'Kept' if v52['decision']['keep_v5.2'] else 'Not kept'}** ({v52['decision']['rule']}). Source: "
              f"{src(OUT51['reports'] / 'v5.2.json')}.", ""]
    for name, p in (("Daily scoring, 21 Oct (served model)", latest("runs/*_v5.1_daily/daily.json")),
                    ("Alert explanations, 21 Oct list", latest("runs/*_v5.1_alerts/alert_explanations.json"))):
        if p and Path(p).exists():
            L += [f"### {name}", "", f"`{json.dumps(j(p), default=str)[:1200]}`", "", f"Source: {src(p)}.", ""]
    dt = j(OUT51["reports"] / "ticket_side" / "duplicate_threshold_no_templates.json")
    if dt:
        L += ["### Duplicate grouping (templated tickets left out, as v4)", "",
              f"{dt['templated_left_out']:,} templated tickets left out. W35-W39 F1 against parent links: "
              + ", ".join(f"{x['threshold']:.2f}: {x['f1']:.5f}" for x in dt["W35-W39"]["rows"])
              + f". Best {dt['chosen_threshold']:.2f}, but every F1 is below 0.001 (precision is a lower bound: most "
              f"duplicates have no parent link), so no threshold clearly wins: **0.80 kept**. W40-W41 at 0.80: precision "
              f"{dt['W40-W41_at_0.80']['precision']:.5f}, recall {dt['W40-W41_at_0.80']['recall']:.3f}. Source: "
              f"{src(OUT51['reports'] / 'ticket_side' / 'duplicate_threshold_no_templates.json')}.", ""]
    L += ["### Where the clean examples are (for Prompt 8c)", "",
          "- Examples: `data/examples_v5.1/<week>.parquet` (with `pull`, `role`, `seen`, `known_problem`).",
          "- Input groups: `data/features_v5.1/<group>/`.",
          "- Settings: `artifacts/v5.1/tuned_params.json`, `artifacts/v5.1/addons.json`; tuning run "
          "`outputs/tuning_v5.1/runs/2026-10-23/`.", ""]
    return L


def v53_md():  # noqa: C901
    """The v5.3 section: data catalogue, pull giveaway, within-pull comparison, window contest, unused-column add-on,
    the served v5.3 model."""
    R = ROOT / "reports" / "v5.3"
    L = ["## v5.3: missing readings count as missing; window contest with Extra Trees (23 Oct)", "",
         "**Served model: v5.3** (`SERVING_VERSION: v5.3`). Choices on the 4 clean forward folds (store PCs); the locked "
         "test and live check scored once at the end. Disclosure as for v5.1: the locked test had been looked at before "
         "(smoke harness, v5 scoring, v5.1 scoring and the 8b store-PC split), so v5.3's test numbers are a confirmation "
         "check, not an untouched estimate.", ""]
    L += ["### Data catalogue", "", "Every raw table and column, with pulls, weeks, coverage per week and use: "
          "[DATA_CATALOG.md](DATA_CATALOG.md) (numbers in [data_catalog_columns.csv](data_catalog_columns.csv)). Unused "
          "Orion columns with values in every store pull and week: `country`, `device_role_type`, `domain` "
          "(device_daily_detail); in every pull including new_pcs / text_pcs / fresh controls: only `application_vendor`.", ""]
    pc = j(R / "pull_check.json")
    if pc:
        L += ["### Which inputs give the store sub-pull away (healthy training examples, quick check model)", "",
              "| pair | as built | missing as missing | + cpu_queue, mem_pressure left out | top readings as built |",
              "|---|---:|---:|---:|---|"]
        vs = list(pc["variants"].values())
        for k in vs[0]:
            if k == "mean_auc":
                continue
            L.append(f"| {k} | {f4(vs[0][k]['auc'])} | {f4(vs[1][k]['auc'])} | {f4(vs[2][k]['auc'])} | "
                     + ", ".join(f"{m} {d:+.3f}" for m, d in vs[0][k]["top5_readings"][:4]) + " |")
        L.append(f"| **mean** | {f4(vs[0]['mean_auc'])} | {f4(vs[1]['mean_auc'])} | {f4(vs[2]['mean_auc'])} | |")
        cd = pc["collection_diagnostics"]
        L += ["", "Share of examples with a reading missing for the whole window, per sub-pull (collection differences "
              "have a large spread):", "", "| reading | option_a | option_a_topup | sep_controls | sep_incident_pull | spread |",
              "|---|---:|---:|---:|---:|---:|"]
        for m, d in cd.items():
            x = d["missing_whole_window_by_subpull"]
            L.append(f"| {m} | {x.get('option_a', 0):.3f} | {x.get('option_a_topup', 0):.3f} | {x.get('sep_controls', 0):.3f} | "
                     f"{x.get('sep_incident_pull', 0):.3f} | {d['spread']:.3f} |")
        L += ["", "- **Collection differences:** `cpu_queue` (no values anywhere in W31-W32; missing share 0.16-0.41 by "
              "pull after) and `mem_pressure` (0.62-0.88); missing CPU readings in every pull (~3%) scored as risk under "
              "median imputation. **Fix:** a reading missing for the whole window is filled from random training PCs "
              "that have it, and scoring averages 5 fills (`models.estimators.MissingAsMissing`); leaving the two readings "
              "out lowered the clean fold mean (0.6495 vs 0.6566) and was not adopted.",
              "- **Real population differences** remain: free disk (median 320 GB option_a vs 158 GB sep_controls), disk "
              "used, network-outage / latency event days, crashes per crash day (crash days 0.23-0.25 in every pull). The "
              "pull check barely moves (0.757 -> 0.753 -> 0.751): the sub-pulls are different fleets of PCs.",
              f"- Sources: {src(R / 'pull_check.json')}, {src(R / 'drop_collection_readings.json')}.", ""]
    wp = j(R / "within_pull_folds.json")
    if wp:
        L += ["### Inside one pull, where the pull cannot help (forward folds W36 / W37 / W38 / W39)", "",
              "Device-health examples against examples with other tickets, inside the ticket-PC pull (sep_incident_pull) "
              "and inside option_a_topup (also selected only by tickets); models trained on all store rows of the "
              "earlier weeks. `-` = no device-health or no other-ticket example in that week.", "",
              "| settings | inside sep_incident_pull (folds) | mean* | PC-model baseline* | inside option_a_topup (folds) | mean* | baseline* | all store PCs |",
              "|---|---|---:|---:|---|---:|---:|---:|"]
        fo = lambda a: " / ".join("-" if x != x else f"{x:.3f}" for x in a)          # noqa: E731
        cnt = (j(R / "within_pull_counts.json") or {}).get("rows_and_device_health_per_week", {})
        wks = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]

        def usable(key, a):
            c = cnt.get(key, {})
            ok = [i for i, w in enumerate(wks) if c.get(w, [0, 0])[1] >= 10 and c.get(w, [0, 0])[0] - c.get(w, [0, 0])[1] >= 10]
            v = [a[i] for i in ok if a[i] == a[i]]
            return (sum(v) / len(v) if v else None), "+".join(wks[i][-3:] for i in ok)
        K1, K2 = "inside ticket-PC pull", "inside option_a_topup (also ticket-selected)"
        for n in ("v5.3 settings", "v5.1 settings", "v4 settings"):
            if n not in wp:
                continue
            a, b = wp[n][K1], wp[n][K2]
            ua, wa = usable(K1, a["fold_aucs"])
            ub, wb = usable(K2, b["fold_aucs"])
            ba, _ = usable(K1, a["baseline_fold_aucs"])
            bb, _ = usable(K2, b["baseline_fold_aucs"])
            L.append(f"| {n} | {fo(a['fold_aucs'])} | {f4(ua)} | {f4(ba)} | {fo(b['fold_aucs'])} | {f4(ub)} | {f4(bb)} | "
                     f"{f4(wp[n]['all store PCs']['mean'])} |")
        L += ["", f"Means over the folds with at least 10 device-health and 10 other-ticket examples (sep_incident_pull: {wa}; "
              f"option_a_topup: {wb}); the other folds have 0-5 cases (`reports/v5.3/within_pull_counts.json`). Inside "
              "sep_incident_pull the models are barely above chance (0.54-0.55, PC-model baseline 0.50); inside "
              "option_a_topup they reach 0.65-0.67 against 0.65 for the baseline. Source: "
              f"{src(R / 'within_pull_folds.json')}.", ""]
    wn = j(R / "windows.json")
    if wn:
        L += ["### Window contest with Extra Trees and Random Forest (clean folds, 135 inputs)", "",
              "| window / min days | Extra Trees | Extra Trees, missing as missing | Random Forest | Random Forest, missing as missing |",
              "|---|---:|---:|---:|---:|"]
        tab = defaultdict(dict)
        for r in wn["rows"]:
            tab[(r["lookback"], r["min_coverage"])][(r["algorithm"], r["missing_as_missing"])] = r["mean"]
        for (lb, mc), d in tab.items():
            L.append(f"| {lb} / {mc} | {f4(d.get(('Extra Trees', False)))} | {f4(d.get(('Extra Trees', True)))} | "
                     f"{f4(d.get(('Random Forest', False)))} | {f4(d.get(('Random Forest', True)))} |")
        b = wn["best"]
        L += ["", f"Best: {b['algorithm']}, {b['lookback']} / {b['min_coverage']}, missing as missing: {f4(b['mean'])} "
              f"({' / '.join(f4(a) for a in b['fold_aucs'])}); every fold in docs/thesis/MENTOR_SETTINGS.md. "
              f"Source: {src(R / 'windows.json')}.", ""]
    ad = j(R / "addon_unused_columns.json")
    if ad:
        L += ["### Unused columns as one add-on group", "",
              f"`country`, `device_role_type`, `domain` (category codes, latest value before the window end; "
              f"{ad['distinct_values']} distinct values; has data for every example in every pull): mean gain "
              f"{ad['mean_gain']:+.4f} ({ad['better_weeks']}/4 weeks), with the sub-pull known {ad['pull_known']['mean_gain']:+.4f}: "
              f"**{'kept' if ad['kept'] else 'not kept'}** (+0.02 rule). Source: {src(R / 'addon_unused_columns.json')}.", ""]
    sd = j(R / "serving_decision.json")
    if sd:
        L += ["### Serving decision (folds, before the test)", "",
              f"v5.3 clean fold mean {f4(sd['v5.3']['mean'])} vs v5.1 {f4(sd['v5.1']['mean'])}: **serve {sd['serve']}** "
              f"(decided {sd['decided_at']}). Frozen model `models/v5.3/` (MANIFEST.md with sha256): Extra Trees, 2,000 "
              "trees, 30 / 3 window, 135 inputs, missing as missing, Platt. Source: "
              f"{src(R / 'serving_decision.json')}.", ""]
    lt = latest("reports/v5.3/locked_test/*/results.json")
    if lt:
        r = j(lt)
        L += ["### Locked test W40-W41, live check W42-W43 (store PCs, known problems left out; scored once)", "",
              "| group | n | device health | v5.3 | v5.1 | v5 | v4 | PC-model baseline | p vs v5.1 | p vs v4 | p vs baseline |",
              "|---|---:|---:|---|---|---|---|---|---:|---:|---:|"]
        for g, v in r["groups"].items():
            m = v["v5.3"]
            L.append(f"| {g} | {m['n']:,} | {m['positives']} | {auc_ci(m)} | {auc_ci(v.get('v5.1_same_rows'))} | "
                     f"{auc_ci(v.get('v5_same_rows'))} | {auc_ci(v.get('v4_same_rows'))} | {auc_ci(v.get('pc_model_baseline'))} | "
                     f"{p_of(v.get('delong_v5.3_vs_v5.1'))} | {p_of(v.get('delong_v5.3_vs_v4'))} | "
                     f"{p_of(v.get('delong_v5.3_vs_pc_model_baseline'))} |")
        L += ["", f"Fresh-PC test: its negatives come from a separate pull (pull caveat). Source: {src(lt)}.", ""]
    for name, p in (("Ticket side (served model's run)", R / "ticket_side" / "results.json"),
                    ("Knowledge graph", R / "kg" / "results.json"),
                    ("Daily scoring, 21 Oct", latest("runs/*_v5.3_daily/daily.json")),
                    ("Alert explanations, 21 Oct list", latest("runs/*_v5.3_alerts/alert_explanations.json")),
                    ("Monitoring", R / "monitoring" / "MONITORING.md")):
        if p and Path(p).exists():
            body = Path(p).read_text()[:1500] if str(p).endswith(".md") else f"`{json.dumps(j(p), default=str)[:1500]}`"
            L += [f"### {name}", "", body, "", f"Source: {src(p)}.", ""]
    L += ["### Where the clean examples are (for Prompt 8c)", "",
          "Unchanged: `data/examples_v5.1/` and `data/features_v5.1/` (v5.3 reads them); settings "
          "`artifacts/v5.3/tuned_params.json`.", ""]
    return L


def results_md():
    L = ["# Results v5", "", f"*Generated {datetime.now():%Y-%m-%d %H:%M} by `scripts/v5_report.py` from saved files only. "
         "Every number names its source file and that file's modified time. v5.3 (served) comes first, then v5.1 "
         "(store PCs only), then v5's sections, with v4 beside v5 where both exist.*", ""]
    L += v53_md()
    L += v51_md()
    L += ["# v5 (all PCs, 22-23 Oct)", ""]
    # data
    tel, tk, pk = (ROOT / "data/_build/telemetry.json", ROOT / "data/_build/tickets.json", ROOT / "data/_build/pc_keys.json")
    L += ["## 1. Data", ""]
    if j(tel):
        t = j(tel)
        L.append(f"- Telemetry: {t['rows']:,} PC-days on {t['pcs']:,} PCs (v4 store of 14 Oct: 2,259,849 PC-days on 33,108 PCs). Source: {src(tel)}.")
    if j(tk):
        t = j(tk)
        L.append(f"- Tickets: {t['unique_tickets']:,} unique; copies kept by source {t.get('copies_kept_by_source')}; refreshed "
                 f"copies of tickets opened before 28 Sep ignored: {t.get('refresh_rows_skipped_opened_before_28_sep')}. Source: {src(tk)}.")
    if j(pk):
        t = j(pk)
        L.append(f"- PCs: {t['pcs']:,} ({t['main_pcs']:,} main, {t['fresh_pcs']:,} fresh); ticket links {t['tickets']}. Source: {src(pk)}.")
    rr = latest("runs/*_label/refresh_report.json")
    if rr:
        L.append(f"- Fresh W40-W41 copies and open W42-W43 tickets: {json.dumps(j(rr))}. Source: {src(rr)}.")
    # labels and splits
    lc = latest("runs/*_label/counts.json")
    if lc:
        c = j(lc)
        a = c["per_week"]["linked"]
        L += ["", "## 2. Labels (v5 = DECISION.md)", "",
              f"- Usable-PC device-health tickets W35-W39: v4 {a['W35-W39']['device_health_v4']:,}, v5 {a['W35-W39']['device_health_v5']:,}; "
              f"W40-W41: v4 {a['W40-W41']['device_health_v4']:,}, v5 {a['W40-W41']['device_health_v5']:,}. Source: {src(lc)}."]
    sc = latest("runs/*_splits/counts.json")
    if sc:
        c = j(sc)
        L += ["", "## 3. Examples and splits", "", f"- Final training: {c['final_training']['examples']:,} examples, "
              f"{c['final_training']['device_health']:,} device health. Folds: " + "; ".join(
                  f"{f['fold']} validate {f['validate_examples']:,} ({f['validate_device_health']})" for f in c["folds"]) + ".",
              f"- Locked test (scored): all {c['locked_test']['all']['scored']}, unseen {c['locked_test']['unseen']['scored']}.",
              f"- Live check (scored): {c.get('live_check', {}).get('all', {}).get('scored')}. Leak check: {c.get('leak_check')}. Source: {src(sc)}."]
    # tuning
    tv5, tv4 = j(OUT["tuned_params"]), j(TUNING_V4 / "tuned_params.json")
    L += ["", "## 4. Chosen settings (v5 forward folds) vs v4", "", "| setting | v5 | v4 |", "|---|---|---|"]
    if tv5:
        for k in ("window", "predictor", "features", "calibration", "text_model", "kg"):
            L.append(f"| {k} | `{json.dumps(tv5.get(k))}` | `{json.dumps((tv4 or {}).get(k))}` |")
        L.append(f"\nSources: {src(OUT['tuned_params'])}; v4 {src(TUNING_V4 / 'tuned_params.json')}.")
    p5, p4 = j(TUNING_V5 / "2_predictor_results.json"), j(TUNING_V4 / "2_predictor_results.json")
    if p5:
        L += ["", "| algorithm | v5 mean of 4 folds | v5 folds W36 / W37 / W38 / W39 | v4 mean of 2 folds |", "|---|---:|---|---:|"]
        for n, f in sorted(p5["families"].items(), key=lambda kv: -(kv[1]["cv_auc"] or 0)):
            v4 = (p4 or {}).get("families", {}).get(n, {}).get("cv_auc")
            L.append(f"| {n} | {f4(f['cv_auc'])} | {' / '.join(f4(a) for a in f['all_combos'][0]['fold_aucs'])} | {f4(v4)} |")
        L.append(f"\nSources: {src(TUNING_V5 / '2_predictor_results.json')}; v4 {src(TUNING_V4 / '2_predictor_results.json')}.")
    ad = latest("runs/*_addons/addons.json")
    if ad:
        a = j(ad)
        L += ["", "## 5. Add-on contests (keep: mean gain >= +0.02 and better on 3 of 4 weeks)", "",
              "| group | coverage | rows | mean gain | better weeks | kept |", "|---|---|---:|---:|---:|---|"]
        for g, r in a.items():
            if g in ("baseline", "combined"):
                continue
            L.append(f"| {g} | {'unstable: covered rows only' if r['unstable'] else 'stable'} | {r['rows']:,} | "
                     f"{r['mean_gain']:+.4f} | {r['better_weeks']}/4 | {'yes' if r['kept'] else 'no'} |")
        c = a.get("combined", {})
        if c:
            import numpy as np
            L.append(f"\nCombined model (risk + PC-model rate): risk {np.mean(c['risk_fold_aucs']):.4f}, PC-model baseline "
                     f"{np.mean(c['pc_model_baseline_fold_aucs']):.4f}, combined {np.mean(c['combined_fold_aucs']):.4f} "
                     f"(gain vs risk {c['mean_gain_vs_risk']:+.4f}, {c['better_weeks']}/4): {'kept' if c['kept'] else 'not kept'}.")
        L.append(f"Source: {src(ad)}.")
    # frozen model
    cur = j(OUT["models"] / "CURRENT.json")
    if cur:
        card = OUT["models"] / cur["folder"] / "model_card.json"
        c = j(card)
        L += ["", "## 6. Frozen v5 model", "", f"- `{(OUT['models'] / cur['folder']).relative_to(ROOT)}`: {c['rows']:,} training "
              f"rows, {c['device_health']} device health, {c['inputs']} inputs, groups {c['input_groups']}, combined "
              f"{c['combined_model']}, predictor {c['predictor']['algorithm']}, calibration {c['calibration']}. Source: {src(card)}.",
              "- v4: Random Forest, 2,000 trees, 30-day window, 135 inputs, labels to 13 Sep (`models/v4/MANIFEST.md`)."]
    lt = latest("reports/v5/locked_test/*/results.json")
    if lt:
        r = j(lt)
        L += ["", "## 7. Locked test W40-W41 and live check W42-W43 (scored once)", "",
              "| group | n | device health | v5 ROC-AUC (95% CI) | v5 PR-AUC | PC-model baseline | v4 (same rows) | DeLong p (v5 vs v4) |",
              "|---|---:|---:|---|---:|---:|---:|---:|"]
        for g, v in r["groups"].items():
            m, b = v["v5"], v["pc_model_baseline"]
            v4 = v.get("v4_same_rows", {})
            dl = v.get("delong_v5_vs_v4", {})
            ci = f" ({m['ci_low']:.3f}-{m['ci_high']:.3f})" if m.get("roc_auc") is not None else ""
            L.append(f"| {g} | {m['n']:,} | {m['positives']} | {f4(m.get('roc_auc'))}{ci} | {f4(m.get('pr_auc'))} | "
                     f"{f4(b.get('roc_auc'))} | {f4(v4.get('roc_auc'))} | {f4(dl.get('p_value', dl.get('p')))} |")
        L.append(f"\nSource: {src(lt)}. v4 = the saved v4 model (`models/v4/model.joblib`, labels up to 13 Sep) on the same examples "
                 "with its own 30-day window; v4's own W37 locked week was 0.6834 (`models/v4/MANIFEST.md`).")
    ts = OUT["reports"] / "ticket_side" / "results.json"
    if j(ts):
        r = j(ts)
        L += ["", "## 8. Ticket side (trained W35-W39, scored W40-W41)", "",
              f"- Labels: {json.dumps(r['labels'])}",
              f"- Text model ROC-AUC {f4(r['text_model']['roc_auc'])} (CI {r['text_model']['ci']}) on {r['text_model']['score_tickets']:,} tickets "
              "(v4 headline: strict-template AUC 0.972, D1).",
              f"- Likely fix: top-1 {f4(r['likely_fix']['top1_accuracy'])} vs always '{r['likely_fix']['baseline_most_common_fix']}' "
              f"{f4(r['likely_fix']['baseline_top1_accuracy'])}; top-3 {f4(r['likely_fix']['top3_accuracy'])} vs {f4(r['likely_fix']['baseline_top3_accuracy'])}; "
              f"macro F1 {f4(r['likely_fix']['macro_f1'])} vs {f4(r['likely_fix']['baseline_macro_f1'])}.",
              f"- Similar tickets: precision@3 same fix {f4(r['similar_tickets']['precision_at_3'])} vs random {f4(r['similar_tickets']['random_precision'])}.",
              f"- Duplicate groups: {r['duplicate_groups']}.", f"Source: {src(ts)}."]
    kg = OUT["reports"] / "kg" / "results.json"
    if j(kg):
        r = j(kg)
        L += ["", "## 9. Knowledge graph (v5) - suggested fix vs the most common fix", "",
              f"- {r['cases']:,} training cases, {r['factor_nodes']:,} factor nodes, {r['edges']:,} edges; baseline = always "
              f"'{r['most_common_fix']}'."]
        for g, v in r["groups"].items():
            L.append(f"- {g}: {v['tickets']} tickets; graph {v['kg_accuracy']:.3f} ({v['kg_ci'][0]:.3f}-{v['kg_ci'][1]:.3f}) vs "
                     f"baseline {v['baseline_accuracy']:.3f}; McNemar {v['mcnemar']}.")
        L.append(f"Source: {src(kg)}. RQ1 (log anomaly) and RQ2 (log + metric fusion): v4 results kept "
                 "(`outputs/thesis/results/s2_log_anomaly.md`, `s3_fusion.md`); not rerun on the v5 splits.")
    pa = ROOT / "reports" / "v5" / "pull_artifacts.json"
    if j(pa):
        r = j(pa)
        L += ["", "## 10. Pull artefacts: store PCs only (from the saved predictions; nothing rescored)", "",
              "Store PCs = PCs in the pulls the training PCs come from (option_a, top-up, September pulls); the 22 Oct "
              "new_pcs and text_pcs pulls hold PCs pulled because they had new tickets. Examples / device health: "
              + "; ".join(f"{k} {v['examples']:,} / {v['device_health']}" for k, v in r["examples_by_role_and_pull"].items()) + ".", "",
              "| group | v5 (95% CI) | PC-model baseline | v4 | DeLong p (v5 vs v4) |", "|---|---|---|---|---:|"]
        for g, v in r["groups"].items():
            cell = lambda m: f"{v[m]['auc']:.3f} ({v[m]['ci'][0]:.3f}-{v[m]['ci'][1]:.3f})" if v.get(m) else "-"   # noqa: E731
            L.append(f"| {g} | {cell('v5')} | {cell('pc_model_baseline')} | {cell('v4')} | {f4(v.get('delong_v5_vs_v4_p'))} |")
        pc = r["live_pull_check"]
        L.append(f"\nLive-check pull check: a quick check model tells new_or_text negatives ({pc['new_or_text_negatives']:,}) "
                 f"from store negatives ({pc['store_negatives']:,}) with ROC-AUC **{pc['roc_auc_out_of_fold']:.3f}** "
                 f"({'above' if pc['flag_above_0.60'] else 'below'} 0.60); top inputs "
                 + ", ".join(t["input"] for t in pc["top5_inputs"]) + f". Source: {src(pa)}.")
    ma = ROOT / "reports" / "v5" / "model_age" / "results.json"
    if j(ma):
        r = j(ma)
        L += ["", "## 11. Model age (development weeks only, chosen v5 settings)", "",
              "| trained on | scored | weeks after training | ROC-AUC all PCs | ROC-AUC store PCs | device health |",
              "|---|---|---:|---:|---:|---:|"]
        for x in r["rows"]:
            L.append(f"| {x['train'].replace('2026-', '')} | {x['scored'][-3:]} | {x['weeks_after_training']} | {x['auc']:.3f} | "
                     f"{f4(x['auc_store_pcs'])} | {x['device_health']} |")
        L += ["", "| week | saved v4 model, all PCs | store PCs | device health | of which from new_pcs / text_pcs |",
              "|---|---:|---:|---:|---:|"]
        for x in r["v4_saved_model"]:
            L.append(f"| {x['week'][-3:]}{' (v4 training)' if x['in_v4_training'] else ''} | {x['auc']:.3f} | "
                     f"{x['auc_store_pcs']:.3f} | {x['device_health']} | {x['device_health_from_new_or_text_pulls']} |")
        L += ["", "Inputs that moved most from W35-W37 to W38-W39 (PSI): " + ", ".join(
            f"{d.get('feature')} {d.get('psi'):.3f}" for d in r["top10_drift_W35_W37_to_W38_W39"]) + ".",
              f"Figure: `reports/v5/model_age/model_age.png`. Source: {src(ma)}.",
              "", "**Why the saved v4 model drops to ~0.53 after W37:** no ageing - with the v5 settings AUC does not fall "
              "with the weeks since training (1 week: 0.65 / 0.73 / 0.70; 2 weeks: 0.72 / 0.69; 3 weeks: 0.69), and input "
              "drift is small (largest PSI 0.24). Two things make the v4 number fall: (1) W35-W37 are v4's own training "
              "weeks (store PCs 0.93-0.97 in-sample), so they are not a fair before; on store PCs after training it scores "
              "0.68 (W38) and 0.65 (W39), like its own locked week (0.68); (2) about 30% of each week's device-health "
              "examples come from PCs pulled only because they had new tickets (new_pcs / text_pcs), which v4 never saw and "
              "which carry pull-specific telemetry; on all PCs v4 then falls to 0.56 / 0.55."]
    ae = latest("runs/*_alert_explanations/alert_explanations.json")
    if ae:
        r = j(ae)
        L += ["", "## 12. Alert explanations (21 Oct list)", "",
              f"- {r['alerts_explained']} alerts above Normal explained: Shapley top-3 reasons of the frozen v5 model for "
              f"{r['with_reasons']}, a matching knowledge-graph pattern for {r['with_pattern']}, 'Disk / Storage' by the v4 "
              f"disk rule for {r['disk_issue']}; mean Shapley sampling error {r['shapley_mean_se']:.4f}; top reason "
              f"{r['most_common_top_reason']}. Dashboard and API read `reports/v5/alerts.parquet` and "
              f"`reports/v5/shap_alerts.parquet` (SERVING_VERSION v5); API check: every endpoint 200. Source: {src(ae)}."]
    dt = ROOT / "reports" / "v5" / "ticket_side" / "duplicate_threshold.json"
    if j(dt):
        r = j(dt)
        L += ["", "## 13. Duplicate-grouping threshold (chosen on W35-W39 parent links)", "",
              "| threshold | W35-W39 precision | recall | F1 | W40-W41 precision | recall | F1 |", "|---:|---:|---:|---:|---:|---:|---:|"]
        for a_, b_ in zip(r["W35-W39"]["rows"], r["W40-W41"]["rows"]):
            L.append(f"| {a_['threshold']:.2f} | {a_['precision']:.3f} | {a_['recall']:.3f} | {a_['f1']:.3f} | "
                     f"{b_['precision']:.3f} | {b_['recall']:.3f} | {b_['f1']:.3f} |")
        L.append(f"\nChosen {r['chosen_threshold']:.2f} (best W35-W39 F1; beats 0.80 there: {r['chosen_beats_0.80_on_W35-W39']}). "
                 f"W35-W39 parent pairs {r['W35-W39']['parent_pairs']:,}, W40-W41 {r['W40-W41']['parent_pairs']:,}. "
                 f"Precision is a lower bound (true duplicates without a parent link count as wrong). Source: {src(dt)}.")
        L.append("\n**Product setting kept at 0.80.** F1 is below 0.001 at every threshold: the rule (same group, CI class, "
                 "3 days) yields millions of candidate pairs, mostly templated automatic tickets, against ~15k parent links, "
                 "so precision is ~0.0001-0.0002 everywhere and best-F1 picks 0.95 by 0.00006 while recall of parent pairs "
                 "falls from 6.9% to 2.5% (W35-W39). The rule allows a change only when the chosen threshold beats 0.80; it "
                 "does not require one, and this margin is noise. A meaningful choice needs template exclusion (as v4's F8 "
                 "did) or a hand-labelled sample. The ticket-side figure 532 / 6,382 (top-5 neighbours) is approximate; the "
                 "exact count at 0.80 is 712 / 6,382 on W40-W41.")
    for name, p in (("Daily scoring", latest("runs/*_daily_scoring/daily.json") or latest("runs/*_v5*/daily.json")),
                    ("Monitoring", OUT["reports"] / "monitoring" / "MONITORING.md")):
        if p and Path(p).exists():
            L += ["", f"## {name}", "", f"Source: {src(p)}." + (f" {json.dumps(j(p))}" if str(p).endswith(".json") else "")]
    L += ["", "## Checks and caveats (v5 run of 22-23 Oct)", "",
          "- **Store PCs only:** v5's lead on all PCs comes from PCs pulled because they had new tickets; on store PCs "
          "v5 is not better than v4 (section 10).",
          "- **Locked test opened early by a development harness.** While testing the code of the locked-test stage "
          "(23 Oct ~00:35), a harness scored W40-W41 and W42-W43 with a provisional model fitted on the smoke-run settings "
          "(Logistic Regression), writing only to a scratch folder. No setting was chosen or changed from it: tuning was "
          "already running on the forward folds and the add-on contests use the folds only. The official one-time scoring "
          "(stamp `reports/v5/locked_test/SCORED.json`) used the frozen model. The locked test is therefore not fully "
          "untouched; the live check W42-W43 numbers carry the same caveat.",
          "- **Add-on contest artefacts removed before deciding:** caller ticket history (`personal__earlier_callers`, "
          "`personal__earlier_caller_tickets`) nearly equals the label by construction of the examples and is never "
          "an input; logged-in-user data exists for ~98% of healthy but 47-71% of device-health training examples (a "
          "pull artefact), so the personal group is tested on covered rows only (+0.011, not kept). Groups whose coverage "
          "differs by > 0.20 between classes or weeks are tested on covered rows (`runs/2026-10-23_addons/`).",
          "- **Tuning cut:** 2 Logistic Regression settings (C = 30 and 100, L1, balanced) did not finish after 31 min "
          "each and were cut under the time-budget rule (family behind in v4; those values scored ~0.58).",
          "- **Pull check flags:** fresh-control vs unseen locked-test negatives are separable at ROC-AUC 0.613 (> 0.60), "
          "so the fresh-PC test partly measures the pull.",
          "- **W42-W43 labels are incomplete:** 19% (W42) and 35% (W43) of tickets were still open on 22 Oct and their "
          "fix sections may be empty; live-check negatives are right-censored.",
          "- **v5 vs the PC-model baseline:** on the locked test v5 (0.631) is not significantly above the PC model's "
          "past device-health rate (0.627); on the live check it is (0.757 vs 0.701)."]
    (ROOT / "docs" / "RESULTS_v5.md").write_text("\n".join(L) + "\n")


# ------------------------------------------------------------------------------------------------- mentor settings
def grid_rows(name, combos, chosen, metric="cv_auc"):
    by = defaultdict(lambda: defaultdict(lambda: None))
    for c in combos:
        for k, v in c["params"].items():
            s = c.get(metric)
            key = json.dumps(v) if isinstance(v, (list, dict)) else str(v)
            if s is not None and (by[k][key] is None or s > by[k][key]):
                by[k][key] = s
    rows = []
    for k, vals in by.items():
        ch = chosen.get(k)
        rows.append(f"| {name} | {k.replace('clf__', '').replace('tfidf__', 'tfidf ')} | {', '.join(vals)} | "
                    f"{json.dumps(ch) if isinstance(ch, (list, dict)) else ch} | "
                    + "; ".join(f"{v}: {f4(s)}" for v, s in vals.items()) + " |")
    return rows or [f"| {name} | (no settings) | - | - | {f4(combos[0].get(metric)) if combos else '-'} |"]



def v6_mentor_lines():  # noqa: C901
    """Uniform-population section (v6, Prompt 11): every setting tried on the v6 forward folds."""
    O6 = SP.outputs("v6")
    run = last_run(O6["tuning"])
    R6 = O6["reports"]
    if not (run / "1_windows_results.json").exists():
        return []
    L = ["", "# Uniform population (v6): the fleet download, retuned (23 Oct, Prompt 11)", "",
         f"Tuning run `{run.relative_to(ROOT)}`. Population: Windows desktops and laptops of the uniform fleet download "
         "(one pull, fleet_uniform); every device-health case and >= 50 healthy examples per case per week "
         "(`data/examples_v6/`). Same 4 forward folds (validate W36, W37, W38, W39); every candidate with the "
         "missing-reading fix. W40-W43 never read. Not frozen or served.", ""]
    w = j(run / "1_windows_results.json")
    L += ["## U1. Window (14 / 30 / 45 days x 3 / 7 days), Random Forest and Extra Trees", "",
          "| window | minimum days | algorithm | rows | device health | mean | folds W36 / W37 / W38 / W39 |",
          "|---:|---:|---|---:|---:|---:|---|"]
    for r in sorted(w["rows"], key=lambda r: (r["lookback"], r["min_coverage"], r.get("algorithm", ""))):
        L.append(f"| {r['lookback']} | {r['min_coverage']} | {r.get('algorithm', '-')} | {r['devices']:,} | {r['positives']} | "
                 f"{f4(r['cv_auc'])} | {' / '.join(f4(a) for a in r['fold_aucs'])} |")
    L += ["", f"Chosen: `{json.dumps(w['decision'])}`.", ""]
    p = j(run / "2_predictor_results.json")
    if p:
        L += ["## U2. Prediction model: every algorithm and its full grid", "",
              "**Settings tried** (best mean score among settings with each value)", "",
              "| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score per value |", "|---|---|---|---|---|"]
        for n, f in p["families"].items():
            L += grid_rows(n, f["all_combos"], f["best_params"])
        L += ["", "**Best setting of each algorithm**", "", "| Algorithm | settings tried | Best setting | Mean of folds | Folds |",
              "|---|---:|---|---:|---|"]
        for n, f in sorted(p["families"].items(), key=lambda kv: -(kv[1]["cv_auc"] or 0)):
            folds = f["all_combos"][0].get("fold_aucs")
            L.append(f"| {n} | {f['combinations']} | `{json.dumps(f['best_params'])}` | {f4(f['cv_auc'])} | "
                     f"{' / '.join(f4(a) for a in folds) if folds else '-'} |")
        L += ["", f"Chosen: `{json.dumps(p['decision'])}`. Every setting with its fold scores: "
              f"`{(run / '2_predictor_results.json').relative_to(ROOT)}`.", ""]
    for key, title in (("9_onset", "U3. Onset features"), ("10_profile", "U4. Device profile"),
                       ("8_calibration", "U5. Calibration")):
        r = j(run / f"{key}_results.json")
        if not r:
            continue
        L += [f"## {title}", "", f"Decision: `{json.dumps(r.get('decision'), default=str)[:600]}`", ""]
        rows = r.get("rows") or r.get("results") or r.get("candidates")
        if isinstance(rows, list) and rows and isinstance(rows[0], dict):
            cols = [c for c in rows[0] if not isinstance(rows[0][c], (list, dict))][:8]
            L += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            for x in rows[:40]:
                L.append("| " + " | ".join(f4(x.get(c)) if isinstance(x.get(c), float) else str(x.get(c)) for c in cols) + " |")
            L.append("")
    ad = latest("runs/*_v6_addons/progress.json")
    if ad:
        a = j(ad)
        L += ["## U6. Add-on input groups (+0.02 on the mean and better on 3 of 4 weeks; has-data rules)", "",
              "| group | tested on | rows | baseline folds | with group folds | mean gain | better | kept |",
              "|---|---|---:|---|---|---:|---:|---|"]
        for g, r in sorted(a.items()):
            if g in ("baseline", "combined") or "baseline_fold_aucs" not in r:
                continue
            L.append(f"| {g} | {'covered rows' if r['unstable'] else 'all rows'} | {r['rows']:,} | "
                     f"{' / '.join(f4(x) for x in r['baseline_fold_aucs'])} | {' / '.join(f4(x) for x in r['with_group_fold_aucs'])} | "
                     f"{r['mean_gain']:+.4f} | {r['better_weeks']}/4 | {'yes' if r['kept'] else 'no'} |")
        c = a.get("combined", {})
        if c:
            L.append(f"\nRisk + PC-model rate: mean gain {c['mean_gain_vs_risk']:+.4f} ({c['better_weeks']}/4), "
                     f"{'kept' if c['kept'] else 'not kept'}.")
        L.append("")
    b = j(R6 / "baselines_folds.json")
    if b:
        L += ["## U7. Earlier settings and the PC-model baseline on the v6 folds", "", "| settings | mean | folds |", "|---|---:|---|"]
        L += [f"| {k} | {f4(v['mean'])} | {' / '.join(f4(a) for a in v['fold_aucs'])} |" for k, v in b.items()]
        L.append("")
    S6 = R6 / "studies"
    ty = j(S6 / "types.json")
    if ty:
        L += ["## U9. Failure types (fold ROC-AUC per issue type)", "", "| type | cases (validation) | folds | mean |", "|---|---:|---|---:|"]
        for k, v in ty["types"].items():
            if "fold_aucs" in v:
                L.append(f"| {k} | {v['cases_validation']} | {' / '.join('-' if a != a else f4(a) for a in v['fold_aucs'])} | {f4(v['mean'])} |")
        L += ["", f"Visible (> 0.60): {ty['visible_types']}; visible-only model {f4(ty['visible_only_model']['mean_all'])} vs "
              f"standard {f4(ty['standard_model']['mean_all'])}.", ""]
    for key, title in (("own_normal", "U10. Own-normal z-scores (add-on)"), ("model_rate", "U11. PC-model rate as one input (add-on)")):
        r = j(S6 / f"{key}.json")
        if r:
            L += [f"## {title}", "", f"Baseline folds {' / '.join(f4(a) for a in r['baseline_fold_aucs'])}; with "
                  f"{' / '.join(f4(a) for a in r['with_fold_aucs'])}; mean gain {r['mean_gain']:+.4f}, better {r['better_weeks']}/4; "
                  f"{'kept' if r['kept'] else 'not kept'}.", ""]
    sv = j(S6 / "survival.json")
    if sv:
        L += ["## U12. Survival models (concordance per fold)", "", "| validation week | events | Cox | random survival forest | classifier risk |",
              "|---|---:|---:|---:|---:|"]
        L += [f"| {f['validation_week']} | {f['test_events']} | {f4(f['cox'])} | {f4(f['random_survival_forest'])} | {f4(f['classifier_risk'])} |"
              for f in sv["folds"]]
        L += ["", f"Settings: {sv['design']}.", ""]
    ld = j(S6 / "list_design.json")
    if ld:
        L += ["## U13. Alert-list designs (fleet-wide lists on the folds)", "",
              "| cadence | horizon | size | precision | lift | recall | precision (any ticket) | median warning (days) | false alarms / day |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for r in ld["summary"]:
            L.append(f"| {r['cadence']} | {r['horizon']} | {r['size']} | {r['precision']:.4f} | {r['lift']:.1f} | {r['recall']:.4f} | "
                     f"{r['precision_any_ticket']:.4f} | {r['median_warning_days']} | {r['false_alarms_per_day']:.1f} |")
        L += ["", f"Chosen: {ld['chosen']['cadence']}, {ld['chosen']['size']}, {ld['chosen']['horizon']} days ({ld['rule']}).", ""]
    t = j(R6 / "fleet_tiers.json")
    if t:
        L += ["## U8. Tiers for a fleet-wide daily list (calibrated on the folds)", "",
              f"Budget {t['budget']} ({t['budget_source']}); calibration {t['settings']['calibration']}. Each fold's "
              "calibrated model scores every population PC on the Wednesday of its validation week; known problems "
              "(any ticket in the last 14 days) use no budget.", "",
              "| week | day | PCs scored | known problems | High threshold | Elevated threshold | device health in top 10 / top 50 (next days) | horizon | fleet rate |",
              "|---|---|---:|---:|---:|---:|---|---:|---:|"]
        for r in t["per_fold"]:
            L.append(f"| {r['week']} | {r['day']} | {r['pcs_scored']:,} | {r['known_problem']:,} | {r['High_threshold']:.4f} | "
                     f"{r['Elevated_threshold']:.4f} | {r['High_device_health_in_list']} / {r['Elevated_device_health_in_list']} | "
                     f"{r['horizon_days']} d | {r['fleet_device_health_rate_next_horizon']:.5f} |")
        L += ["", f"Mean thresholds {json.dumps({k: round(v, 4) for k, v in t['thresholds_mean'].items()})}; range "
              f"{json.dumps({k: [round(x, 4) for x in v] for k, v in t['thresholds_range'].items()})}. A sample-based "
              "estimate (`reports/v6/tiers_sample_estimate.json`) was dropped: the budget is far below the sample's "
              "resolution (one sampled healthy example stands for ~100 fleet PCs a day).", ""]
    return L


def mentor_md():
    old = ROOT / "docs" / "thesis" / "MENTOR_SETTINGS.md"
    keep = ROOT / "docs" / "old" / "MENTOR_SETTINGS_v4.md"
    if old.exists() and not keep.exists():
        shutil.copy2(old, keep)
    keep5 = ROOT / "docs" / "old" / "MENTOR_SETTINGS_v5.md"
    if old.exists() and not keep5.exists() and "v5.1" not in old.read_text()[:300]:
        shutil.copy2(old, keep5)                      # the v5 (all-PC) page, kept before the v5.1 page replaces it
    run = last_run(OUT51["tuning"])
    L = ["# Settings tried and chosen, v5.1 run and v5.3 contests: store PCs only (for mentor review)", "",
         "Served model: v5.3 = v5.1's tuned settings + missing readings count as missing (sections 15-17).", "",
         "v5.1 = v5's protocol on PCs pulled independently of their labels (no new_pcs / text_pcs; docs/RESULTS_v5.md). "
         "The v5 (all-PC) page is `docs/old/MENTOR_SETTINGS_v5.md`.", "",
         f"Copied from saved results only; nothing was rerun. Tuning run: `{run.relative_to(ROOT)}` (v5 forward folds: "
         "train W35 -> validate W36, W35-W36 -> W37, W35-W37 -> W38, W35-W38 -> W39; score = mean over the 4 validation "
         "weeks; the locked test W40-W41 and the live check W42-W43 are never used to choose). The v4 page (W35 <-> W36 "
         "folds, W37 held back) is `docs/old/MENTOR_SETTINGS_v4.md`. **NOT FOUND** = not saved.", ""]
    w = j(run / "1_windows_results.json")
    if w:
        L += ["## 1. History window and minimum days of data (study 1)", "", "| window (days) | minimum days | rows | device health | "
              "mean | folds W36 / W37 / W38 / W39 |", "|---:|---:|---:|---:|---:|---|"]
        for r in w["rows"]:
            L.append(f"| {r['lookback']} | {r['min_coverage']} | {r['devices']:,} | {r['positives']} | {f4(r['cv_auc'])} | "
                     f"{' / '.join(f4(a) for a in r['fold_aucs'])} |")
        L += ["", f"Chosen: {w['decision']}.", ""]
    for key, title in (("2_predictor", "2. Prediction model: every algorithm and its full grid (study 2)"),
                       ("3_text", "7. Text model: every algorithm and the word settings (study 3)")):
        p = j(run / f"{key}_results.json")
        if not p:
            continue
        L += [f"## {title}", "", "**Settings tried** (best mean score among settings with each value)", "",
              "| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score per value |", "|---|---|---|---|---|"]
        for n, f in p["families"].items():
            L += grid_rows(n, f["all_combos"], f["best_params"])
        L += ["", "**Best setting of each algorithm**", "", "| Algorithm | Best setting | Mean of folds | Folds |", "|---|---|---:|---|"]
        for n, f in sorted(p["families"].items(), key=lambda kv: -(kv[1]["cv_auc"] or 0)):
            folds = f["all_combos"][0].get("fold_aucs")
            L.append(f"| {n} | `{json.dumps(f['best_params'])}` | {f4(f['cv_auc'])} | "
                     f"{' / '.join(f4(a) for a in folds) if folds else '-'} |")
        L += ["", f"Chosen: `{json.dumps(p['decision'])}`.", ""]
    for key, title in (("9_onset", "3a. Onset features (study 9)"), ("10_profile", "3b. Device profile (study 10)"),
                       ("8_calibration", "4-5. Calibration and tiers (study 8)"), ("4_kg", "6. Knowledge graph (study 4)"),
                       ("5_fusion", "8. Text + health scores (study 5)"), ("7_root_cause", "9-10. Likely fix (study 7)"),
                       ("11_significance", "Tie tests (study 11)")):
        p = j(run / f"{key}_results.json")
        if not p:
            continue
        L += [f"## {title}", "", f"Decision: `{json.dumps(p.get('decision'), default=str)[:600]}`", ""]
        rows = p.get("rows") or p.get("results") or p.get("candidates")
        if isinstance(rows, list) and rows and isinstance(rows[0], dict):
            cols = [c for c in rows[0] if not isinstance(rows[0][c], (list, dict))][:8]
            L += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            for r in rows[:60]:
                L.append("| " + " | ".join(f4(r.get(c)) if isinstance(r.get(c), float) else str(r.get(c)) for c in cols) + " |")
            L.append("")
        L.append(f"Full record: `{(run / (key + '_results.json')).relative_to(ROOT)}` and `{key}_summary.txt`.")
        L.append("")
    ad = latest("runs/*_v5.1_addons/addons.json")
    if ad:
        a = j(ad)
        L += ["## 13. Add-on input groups (v5.1, 4 forward folds; keep: mean gain >= +0.02 and better on 3 of 4)", "",
              "| group | tested on | rows | baseline folds | with group folds | mean gain | better | kept |",
              "|---|---|---:|---|---|---:|---:|---|"]
        for g, r in a.items():
            if g in ("baseline", "combined") or "baseline_fold_aucs" not in r:
                continue
            L.append(f"| {g} | {'covered rows' if r['unstable'] else 'all rows'} | {r['rows']:,} | "
                     f"{' / '.join(f4(x) for x in r['baseline_fold_aucs'])} | {' / '.join(f4(x) for x in r['with_group_fold_aucs'])} | "
                     f"{r['mean_gain']:+.4f} | {r['better_weeks']}/4 | {'yes' if r['kept'] else 'no'} |")
        c = a.get("combined", {})
        if c:
            L.append(f"\nCombined risk + PC-model rate: risk {' / '.join(f4(x) for x in c['risk_fold_aucs'])}, combined "
                     f"{' / '.join(f4(x) for x in c['combined_fold_aucs'])}, PC-model baseline "
                     f"{' / '.join(f4(x) for x in c['pc_model_baseline_fold_aucs'])}; not kept. Source `{ad.relative_to(ROOT)}`.")
        L.append("")
    dt = OUT51["reports"] / "ticket_side" / "duplicate_threshold_no_templates.json"
    if j(dt):
        r = j(dt)
        L += ["## 14. Duplicate-grouping threshold (templated tickets left out; W35-W39 parent links)", "",
              "| threshold | candidate pairs | parent pairs found | precision | recall | F1 (W35-W39) |",
              "|---:|---:|---:|---:|---:|---:|"]
        L += [f"| {x['threshold']:.2f} | {x['pairs']:,} | {x['parent_pairs_found']} | {x['precision']:.5f} | {x['recall']:.3f} | "
              f"{x['f1']:.5f} |" for x in r["W35-W39"]["rows"]]
        L += ["", f"Best F1 at {r['chosen_threshold']:.2f}, but all F1 < 0.001: no threshold clearly wins, 0.80 kept. "
              f"W40-W41 at 0.80: {r['W40-W41_at_0.80']}.", ""]
    R3 = ROOT / "reports" / "v5.3"
    wn = j(R3 / "windows.json")
    if wn:
        L += ["## 15. v5.3: window contest with Extra Trees and Random Forest (clean folds, 135 inputs)", "",
              "Every setting tried; 'missing as missing' = a reading with no value in the window filled from random "
              "training PCs that have it (models.estimators.MissingAsMissing).", "",
              "| window | minimum days | algorithm | missing as missing | rows | device health | mean | folds W36 / W37 / W38 / W39 |",
              "|---:|---:|---|---|---:|---:|---:|---|"]
        for r in wn["rows"]:
            L.append(f"| {r['lookback']} | {r['min_coverage']} | {r['algorithm']} | {'yes' if r['missing_as_missing'] else 'no'} | "
                     f"{r['rows']:,} | {r['device_health']} | {f4(r['mean'])} | {' / '.join(f4(a) for a in r['fold_aucs'])} |")
        b = wn["best"]
        L += ["", f"Chosen (v5.3): {b['algorithm']}, {b['lookback']} / {b['min_coverage']}, missing as missing ({f4(b['mean'])}). "
              "Algorithm settings: v5.1's tuned Extra Trees (balanced, leaf 5) and v4's Random Forest (depth 10, sqrt, leaf 5, "
              "balanced), 400 trees.", ""]
    dr = j(R3 / "drop_collection_readings.json")
    if dr:
        L += ["## 16. v5.3: leave out the collection-difference readings (cpu_queue, mem_pressure)?", "",
              "| inputs | mean | folds |", "|---|---:|---|"]
        L += [f"| {k} | {f4(v['mean'])} | {' / '.join(f4(a) for a in v['fold_aucs'])} |" for k, v in dr.items()]
        L += ["", "Not left out (lower mean).", ""]
    ad = j(R3 / "addon_unused_columns.json")
    if ad:
        L += ["## 17. v5.3: unused columns as one add-on group (country, device_role_type, domain)", "",
              f"Baseline folds {' / '.join(f4(a) for a in ad['baseline_fold_aucs'])}; with the group "
              f"{' / '.join(f4(a) for a in ad['with_group_fold_aucs'])}; mean gain {ad['mean_gain']:+.4f}, better on "
              f"{ad['better_weeks']}/4; with the sub-pull known {ad['pull_known']['mean_gain']:+.4f}. "
              f"{'Kept' if ad['kept'] else 'Not kept'} (+0.02 rule).", ""]
    L += v6_mentor_lines()
    (ROOT / "docs" / "thesis" / "MENTOR_SETTINGS.md").write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_reports"))
    run = Path(ap.parse_args().run)
    run.mkdir(parents=True, exist_ok=True)
    results_md()
    mentor_md()
    (run / "reports.json").write_text(json.dumps({"written": ["docs/RESULTS_v5.md", "docs/thesis/MENTOR_SETTINGS.md"],
                                                  "at": datetime.now().isoformat(timespec="seconds")}))
    print("docs/RESULTS_v5.md and docs/thesis/MENTOR_SETTINGS.md written")


if __name__ == "__main__":
    main()
