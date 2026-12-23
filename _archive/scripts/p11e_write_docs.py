#!/usr/bin/env python3
"""Prompt 11e: the STUDIES section (runs/2026-10-24_11e/STUDIES_prompt_11e.md, kept by scripts/write_studies.py), the
DECISIONS rows and the timing table, from the saved result files only.

  python3 scripts/p11e_write_docs.py
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "2026-10-24_11e"


def j(name):
    p = RUN / name
    return json.loads(p.read_text()) if p.exists() else None


def f4(x):
    return "-" if x is None or (isinstance(x, float) and x != x) else f"{x:.4f}"


def contest_table(items):
    """items: [(label, result dict from contest / contest_folds)]"""
    L = ["| setting | inputs added | fold AUC (with) W36 / W37 / W38 / W39 | mean AUC | gain per fold | mean gain | better | "
         "mean precision top 100 | mean fleet precision top 0.5% | decision |", "|---|---:|---|---:|---|---:|---:|---:|---:|---|"]
    b = j("baseline_folds.json")
    if b:
        L.append(f"| baseline: the 135 inputs | 0 | {' / '.join(f4(a['auc']) for a in b)} | {f4(float(np.mean([a['auc'] for a in b])))} | - | - | - | "
                 f"{f4(float(np.mean([a['p_at_100'] for a in b])))} | {f4(float(np.mean([a['fleet_p_top_0.5pct'] for a in b])))} | reference |")
    for lab, r in items:
        if not r or "with" not in r:
            continue
        w = r["with"]
        L.append(f"| {lab} | {r.get('inputs_added', '-')} | {' / '.join(f4(a['auc']) for a in w)} | "
                 f"{f4(float(np.mean([a['auc'] for a in w])))} | {' / '.join(f'{g:+.4f}' for g in r['gains'])} | "
                 f"{r['mean_gain']:+.4f} | {r['better_folds']}/4 | {f4(float(np.mean([a['p_at_100'] for a in w])))} | "
                 f"{f4(float(np.mean([a['fleet_p_top_0.5pct'] for a in w])))} | {'kept' if r['kept'] else 'not kept'} |")
    return L


def study(sid, title, q, why, method, result, src, decision, reason, table):
    return [f"### {sid}. {title}", "", f"- **Question.** {q}", f"- **Why.** {why}", f"- **Method.** {method}",
            f"- **Result.** {result}", f"- **Source.** {src}", f"- **Decision.** {decision}", f"- **Reason.** {reason}", "",
            "**Every value tried and its scores**", ""] + table + [""]


def best(items):
    items = [(k, v) for k, v in items if v and "mean_gain" in v]
    return max(items, key=lambda kv: kv[1]["mean_gain"]) if items else (None, None)


def main():
    base = j("baseline_folds.json")
    bf = j("base_frame.json")
    tim = j("timings.json") or {}
    L = ["## Prompt 11e (24 Oct): other ways to build the inputs (fleet folds only)", "",
         f"*Setup (Prompts 11d / 11d2): rows and labels of `data/examples_v6_11d2` (uniform fleet, v5 labels with name + caller "
         f"links, device-health ticket within 14 days, 3-day gap, 50:1 sampling); the 135 inputs recomputed for the v6 window "
         f"(45 / 7): {bf['rows_kept']:,} examples, {bf['device_health']} device health ({bf['dropped_low_coverage']} rows with "
         f"< 7 days of data dropped). Model: the v6 Random Forest (balanced, no depth limit, sqrt, leaf 5, 400 trees, missing "
         f"readings count as missing), seed 42; 4 forward folds; W40-W43 never read. Baseline (135 inputs): "
         f"{' / '.join(f4(b['auc']) for b in base)}, mean {f4(float(np.mean([b['auc'] for b in base])))}. Add-on rule: +0.02 on the "
         f"mean and better on >= 3 of 4 folds (Prompt 11d's noise test: ~5x the paired SE). Every fold's per-PC predictions: "
         f"`runs/2026-10-24_11e/predictions/`; every score: `outputs/results/all_results.csv` (prompt 11e).*", ""]
    # step 1
    mp = j("11e_step1_mem_pressure.json")
    s1 = j("step1_columns_summary.json")
    if s1 and mp:
        L += study("E1", "Every column", "For every column of every downloaded table: type, kind, coverage, conversion "
                   "failures, how it becomes numbers, and its tested decision?",
                   "Inputs may be missing because a column was never looked at.",
                   "Full scan of every fleet raw file (one DuckDB query per table and weekly file), coverage over population "
                   "PCs and PC-days; curated map of readers and tested decisions; memory pressure: keep vs drop on the folds.",
                   f"{s1['columns']} columns in {s1['tables']} tables; {s1['untested_non_id']} columns (not IDs or dates) had no "
                   f"tested decision and joined step 7. {mp['finding']}",
                   "`docs/DATA_CATALOG.md` (column table), `runs/2026-10-24_11e/step1_columns.csv`, "
                   "`runs/2026-10-24_11e/11e_step1_mem_pressure.json`", mp["decision"],
                   "Dropping memory pressure changes nothing (identical predictions); it is a Mac reading.",
                   ["| memory pressure | fold AUC W36 / W37 / W38 / W39 | mean | decision |", "|---|---|---:|---|",
                    f"| keep (as now) | {' / '.join(f4(b['auc']) for b in mp['keep_folds'])} | {f4(float(np.mean([b['auc'] for b in mp['keep_folds']])))} | kept |",
                    f"| drop | {' / '.join(f4(b['auc']) for b in mp['drop_folds'])} | {f4(float(np.mean([b['auc'] for b in mp['drop_folds']])))} | no change |",
                    "", "Untested columns: " + ", ".join(f"{x['table']}.{x['column']}" for x in s1["untested_list"]) + "."])
    for sid, name, title, q, why, method, tag in (
        ("E2", "11e_step2_two_windows.json", "Two windows together", "Do summaries of the last 3, 7 or 14 days beside the full window add?",
         "Recent change may be hidden in 42-day summaries.", "9 summaries x 15 readings over the last k days, beside the 135 inputs.", "last"),
        ("E3", "11e_step3_similar_pcs.json", "Compared with similar PCs", "Does each reading's latest value and trend as a z-score "
         "against PCs of the same hardware model add?", "A reading normal for one model may be odd for another.",
         "z of last and slope vs the hardware model's training-row mean and SD; models below a minimum fall back to the fleet; "
         "minimum tested 5, 20, 50.", "min"),
        ("E4", "11e_step4_ratios.json", "Ratios", "Do crashes and error events per day of uptime, disk free / disk size and "
         "memory pressure / use add?", "Ratios normalise for PC size and uptime.", "Daily ratios, 9 summaries each; each alone "
         "and all five together; uptime below 1 day counts as 1.", "")):
        r = j(name)
        if not r:
            continue
        items = [(k, v) for k, v in r.items() if isinstance(v, dict) and "gains" in v]
        bk, bv = best(items)
        L += study(sid, title, q, why, method, f"best: {bk} {bv['mean_gain']:+.4f} ({bv['better_folds']}/4); none passes the rule"
                   if not any(v["kept"] for _, v in items) else "; ".join(f"{k} kept" for k, v in items if v["kept"]),
                   f"`runs/2026-10-24_11e/{name}`", "Kept: " + (", ".join(k for k, v in items if v["kept"]) or "none"),
                   "Add-on rule.", contest_table(items))
    r = j("11e_step5_tsfresh.json")
    if r:
        items = list(r["settings"].items())
        bk, bv = best(items)
        t = contest_table(items) + ["", "| fdr | features selected per fold | selected features alone: fold AUC |", "|---|---|---|"]
        t += [f"| {k} | {list(v['selected_per_fold'].values())} | {' / '.join(f4(a) for a in v['selected_alone_fold_aucs'])} |" for k, v in items]
        L += study("E5", "Automatic summaries (tsfresh)", "Do tsfresh's efficient features, selected on the training weeks, add?",
                   "Hand-made summaries may miss shapes of the series.",
                   f"tsfresh 0.21.2 EfficientFCParameters on each example's 42-day series of each reading "
                   f"({r['extraction']['features_extracted']:,} features, {r['extraction']['features_non_constant']:,} not constant); "
                   "per fold select_features (Benjamini-Hochberg) on training rows, fdr 0.01 / 0.05 / 0.10.",
                   f"best: {bk} {bv['mean_gain']:+.4f} ({bv['better_folds']}/4)", "`runs/2026-10-24_11e/11e_step5_tsfresh.json`",
                   "Kept: " + (", ".join(k for k, v in items if v["kept"]) or "none"), "Add-on rule.", t)
    r6, r6r, r6l = j("11e_step6_names.json"), j("11e_step6_names_rates_crossfit.json"), j("11e_step6_names_with_loo_rates.json")
    if r6 and r6r:
        items = [(k, v) for k, v in r6.items() if k.startswith("os builds")] + [(k + " (cross-fitted)", v) for k, v in r6r.items()
                                                                              if k.startswith("rates")]
        loo = [(k + " (leave-one-out: FAILED approach)", v) for k, v in (r6l or {}).items() if k.startswith("rates")]
        bk, bv = best(items)
        L += study("E6", "Names as inputs", "Do OS-build flags, driver / app name flags and training-week ticket rates of model, "
                   "make, chassis and OS add?", "Names only fed counts and the knowledge graph.",
                   "(a) flags for the top 20 / 50 / 100 OS builds (training rows); drivers and apps, (b) and (c): could not be run "
                   "(no names on the fleet; see not-possible notes); ticket rates with rare cut-off 5 / 10 / 20 / 50 / 100 and "
                   "smoothing m 0 / 20, training rows cross-fitted (5-fold) - leave-one-out was tried first and inverts the "
                   "signal (all ten settings -0.10 to -0.12).",
                   f"best: {bk} {bv['mean_gain']:+.4f} ({bv['better_folds']}/4). Not possible: "
                   + "; ".join(f"{k}: {v}" for k, v in r6["not_possible"].items()),
                   "`runs/2026-10-24_11e/11e_step6_names.json`, `11e_step6_names_rates_crossfit.json`, `names_dryrun.log`",
                   "Kept: " + (", ".join(k for k, v in items if v["kept"]) or "none"), "Add-on rule.",
                   contest_table(items + loo))
    r7, r7c2 = j("11e_step7_near_misses.json"), j("11e_step7_near_misses_C2.json")
    if r7:
        items = [(k, v) for k, v in r7.items() if isinstance(v, dict) and "gains" in v] + \
                [(k, v) for k, v in (r7c2 or {}).items() if isinstance(v, dict) and "gains" in v]
        bk, bv = best(items)
        L += study("E7", "Near misses together", "Do the near misses help together: profile + versions + names; event-log "
                   "templates on the 15% sample; all extra groups with training-week selection; the untested columns?",
                   "Each near miss alone gave +0.005 to +0.019.",
                   f"A: profile + versions + step 6's best names ({r7['step6_bests_used']}); B: event-log templates + event-detail "
                   f"categories on the sample rows only (vs the 135 inputs on the same rows); C: pool of {r7.get('C_pool_inputs')} "
                   "extras, per fold ranked by a v6 forest's importance on the training rows, top 25 / 50 / 100 / 200 / all; C2: "
                   "C + tsfresh features selected per fold; D: the untested columns of step 1 as one group.",
                   f"best: {bk} {bv['mean_gain']:+.4f} ({bv['better_folds']}/4)",
                   "`runs/2026-10-24_11e/11e_step7_near_misses.json`, `11e_step7_near_misses_C2.json`",
                   "Kept: " + (", ".join(k for k, v in items if v["kept"]) or "none"), "Add-on rule.", contest_table(items))
    kc, dc = j("11e_kept_checks.json"), j("11e_domain_checks.json")
    if kc and dc:
        dd = [(k, v) for k, v in kc.items() if k.startswith("device_daily_detail ")]
        nd = [(k, v) for k, v in dc.items() if isinstance(v, dict) and "gains" in v]
        t = contest_table(dd + nd)
        t += ["", "| seed | candidate | gain per fold | mean gain | better | passes |", "|---|---|---|---:|---:|---|"]
        for sd, d in kc["seeds"].items():
            for name, v in d.items():
                if name == "baseline":
                    continue
                t.append(f"| {sd} | {name} | {' / '.join(f'{g:+.4f}' for g in v['gains'])} | {v['mean_gain']:+.4f} | {v['better']}/4 | "
                         f"{'yes' if v['passes'] else 'no'} |")
        t += ["", "| AD domain code | examples W35-W38 | device-health rate | linked-ticket rate |", "|---|---:|---:|---:|"]
        t += [f"| {r['domain']} | {r['examples']:,} | {r['device_health_rate']:.4f} | {r['linked_ticket_rate']:.4f} |"
              for r in dc["rates_by_domain_code_W35_W38"]]
        t += ["", "Inputs selected in all 4 folds (7C top 200): " + str(len(kc["selected_in_all_4_folds"])) + "; by source per fold: "
              + "; ".join(f"{lab[-8:]}: " + ", ".join(f"{k} {n}" for k, n in sorted(v.items(), key=lambda kv: -kv[1])[:8])
                          for lab, v in kc["selected_top200_by_source"].items())]
        L += study("E7b", "Checks of the inputs that passed", "Which column carries the untested group's gain, does the gain hold "
                   "without it and with other seeds, and what does the selection pick?",
                   "Large gains need a leak and robustness check before they are used.",
                   "Each untested device_daily_detail column alone; step 7C / 7D without the AD domain inputs; seeds 1 and 2 for "
                   "the passing sets; the top-200 inputs per fold with names; device-health and linked-ticket rates per domain.",
                   "The AD domain alone gives +0.0206 (4/4) and carries all of 7D's gain (7D without it: +0.0058); its values split "
                   "the fleet into business units whose device-health and linked-ticket rates differ widely (a base-rate prior, "
                   "not a device reading). 7C without the domain still passes at every k (+0.0254 to +0.0326). Every passing "
                   "set passes again with seeds 1 and 2. A first run of 7D / 7C was superseded: weekly user rows dated by their "
                   "Monday let a window see days after its end (fixed: dated by Sunday; the users group then gives -0.0047).",
                   "`runs/2026-10-24_11e/11e_kept_checks.json`, `11e_domain_checks.json`, `step7_run1_users_leak.log`",
                   "Gains confirmed; domain flagged as a business-unit prior", "Robustness and leak checks.", t)
    r8 = j("11e_step8_nn.json")
    if r8:
        t = ["| configuration | fold AUC W36 / W37 / W38 / W39 | mean AUC | mean precision top 100 | epochs per fold |", "|---|---|---:|---:|---|"]
        for k, v in r8["configs"].items():
            t.append(f"| {k} | {' / '.join(f4(r['auc']) for r in v['folds'])} | {f4(v['mean_auc'])} | "
                     f"{f4(float(np.mean([r['p_at_100'] for r in v['folds']])))} | {[r['epochs'] for r in v['folds']]} |")
        t += ["", "| best of each | NN mean AUC | tree mean AUC | combined mean AUC | combined gain per fold | mean gain | better | "
              "NN / tree / combined precision top 100 | decision |", "|---|---:|---:|---:|---|---:|---:|---|---|"]
        for a in ("cnn", "gru"):
            b = r8[f"best {a}"]
            m = lambda rows, k="auc": float(np.mean([x[k] for x in rows]))                # noqa: E731
            t.append(f"| {b['config']} | {f4(m(b['nn']))} | {f4(m(b['tree']))} | {f4(m(b['combined']))} | "
                     f"{' / '.join(f'{g:+.4f}' for g in b['combined_gain_vs_tree'])} | {b['mean_gain']:+.4f} | {b['better_folds']}/4 | "
                     f"{f4(m(b['nn'], 'p_at_100'))} / {f4(m(b['tree'], 'p_at_100'))} / {f4(m(b['combined'], 'p_at_100'))} | "
                     f"{'kept' if b['kept'] else 'not kept'} |")
        bc, bg = r8["best cnn"], r8["best gru"]
        L += study("E8", "The raw days (neural networks)", "Do small networks reading the 42 x 15 daily readings beat or add to "
                   "the tree model?", "Summaries may lose the order of events.", r8["design"].split("\n\n")[0].replace("\n", " ")[:900],
                   f"best CNN {bc['config']} {bc['nn_minus_tree_mean_auc']:+.4f} vs tree, combined {bc['mean_gain']:+.4f} "
                   f"({bc['better_folds']}/4); best GRU {bg['config']} {bg['nn_minus_tree_mean_auc']:+.4f}, combined "
                   f"{bg['mean_gain']:+.4f} ({bg['better_folds']}/4)", "`runs/2026-10-24_11e/11e_step8_nn.json`",
                   "Not kept" if not (bc["kept"] or bg["kept"]) else "kept", "Add-on rule (combination vs the tree).", t)
    concl = j("11e_step9_conclusion.json")
    if concl:
        L += ["### E9. Input set for Prompt 11c", "", f"- **Decision.** {concl['decision']}", f"- **Reason.** {concl['reason']}", "",
              "| item | best setting | mean gain | better | kept |", "|---|---|---:|---:|---|"]
        L += [f"| {x['item']} | {x['best']} | {x['mean_gain']:+.4f} | {x['better']}/4 | {x['kept']} |" for x in concl["items"]]
        L.append("")
    L += ["### Time per item", "", "| item | minutes |", "|---|---:|"]
    L += [f"| {k} | {v['seconds'] / 60:.1f} |" if v.get("seconds") is not None else f"| {k} | - ({v.get('note', '')}) |"
          for k, v in tim.items()]
    L.append("")
    (RUN / "STUDIES_prompt_11e.md").write_text("\n".join(L) + "\n")
    print("runs/2026-10-24_11e/STUDIES_prompt_11e.md written")


if __name__ == "__main__":
    main()
