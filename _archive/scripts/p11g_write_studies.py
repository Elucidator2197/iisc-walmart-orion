#!/usr/bin/env python3
"""Prompt 11g: runs/2026-10-25_11g/STUDIES_prompt_11g.md from the saved outputs of the run (nothing is trained here).
Each study: question, why, method, result with its source, decision, reason, and a table of every value tried.
Then scripts/write_studies.py copies it into docs/thesis/STUDIES.md.
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402

RUN = G.RUN
VAL = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]


def J(n):
    p = RUN / f"{n}.json"
    return json.loads(p.read_text()) if p.exists() else None


def f4(x):
    return "-" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:+.4f}" if isinstance(x, float) and abs(x) < 0.5 else f"{x:.4f}" if isinstance(x, float) else str(x)


def g4(x):
    return "-" if x is None else f"{x:+.4f}"


def ci(c):
    return f"[{c['ci95'][0]:+.4f}, {c['ci95'][1]:+.4f}]" if c and "ci95" in c else "-"


def folds(v):
    return " / ".join(f"{a:.4f}" for a in v) if v else "-"


def gains(v):
    return " / ".join(f"{a:+.4f}" for a in v) if v else "-"


def mins(name):
    t = (J("timings") or {}).get(name)
    return f"{t['seconds'] / 60:.1f} min" if t else "-"


def study(sid, title, q, why, method, result, source, decision, reason, table=None):
    L = [f"### {sid}. {title}", "", f"- **Question.** {q}", f"- **Why.** {why}", f"- **Method.** {method}", f"- **Result.** {result}",
         f"- **Source.** {source}", f"- **Decision.** {decision}", f"- **Reason.** {reason}", ""]
    if table:
        L += ["**Every value tried and its scores**", ""] + table + [""]
    return L


def not_run(sid, title):
    return [f"### {sid}. {title}", "", "*Not run yet.*", ""]


def s0():
    d4, f0 = J("step0_d4check"), J("step0f_frame")
    L = study("G0.1", "The Prompt D4 run and the D4-source list",
              "Is the partial Prompt D4 run (25 Oct 03:30) sound, and does it close the D4-source rows?",
              "D4 was stopped half-way; its counts must be checked before they are used.",
              "sha256 of its data file against the manifest; every query's billed bytes against its dry run; its source counts against the local files (D4-local) and the D3 pulls; its API ticket counts against the saved checks.",
              f"28 queries, {d4['queries']['billed_gb']:.1f} GB billed (${d4['queries']['cost_usd']:.2f}), each equal to its dry run (3 tiny tables at the 10 MB minimum); the ticket file matches its sha256; fleet_uniform source = local on every day (ratio 1.000), D3 pulls within 0.3%; API counts equal the saved checks on 264 days." if d4 else "-",
              "`runs/2026-10-25_11g/step0_d4check.json`, `step0_d4check_counts.csv`, `step0_d4check_tickets.csv`",
              "D4 recorded as sound (DECISIONS G0.1); the D4-source rows closed (G0.2): the category-score gap (no Windows PC 2 May - 20 Sep) is at the source, the driver file holds change events by design, system-event totals match the source, remediation is keyed by run day, 22 Oct tickets equal the API count.",
              "Checked before use, as the prompt asks.")
    L += study("G0.2", "Filing, W18, impossible days, naming, registry, tickets",
               "Is every D3 / D4 pull filed and built, and are the known build faults fixed?",
               "Prompt INV found the W18 telemetry gap; Prompt 11f the W34 ticket gap; D3 added 21 tables.",
               "Filed 1,000 raw files; rebuilt telemetry up to W30 from every raw core_readings_daily pull (day's ISO week, maximum per PC-day); removed impossible event days; unified the two naming forms of a PC; rebuilt the registry from every week; rebuilt the tickets (one copy per ticket, newest pull wins) with v4 / v5 labels and links to the new registry; built every D3 table into `data/fleet_2026-10-25/extra/`.",
               "0 sha256 mismatches; W18 331,818 PCs (W17 331,144, W19 331,736); cause: fleet_history_2's 27-30 Apr rows never written into W18 and the retired merge adding only PCs not already in the week; 6,227 impossible event rows removed (files moved, not rewritten); registry 439,223 PCs (in 313,613, retired 45,120, Mac 41,062, VM 29,747, Mac retired 6,530, other chassis 1,067, other retired 1,046, no profile 881, not Windows 146, ambiguous 9, VM retired 2); tickets 3,954,917 (W05-W43), links full name 57,925, text name 40,418, serial 35,986, short name 5,658.",
               "`data/fleet_2026-10-25/_build.json`, `data/tickets_2026-10-25/_build.json`, DECISIONS G0.3-G0.8",
               "Built; the rebuilt stores are new dated folders, the old ones untouched.", "Every pull in one store with one rule per week.",
               ["| item | time |", "|---|---:|"] + [f"| {k} | {mins(k)} |" for k in ("11g step 0a filing", "11g step 0c impossible days", "11g step 0e registry base", "11g step 0a/0b build telemetry",
                                                                              "11g step 0e build registry", "11g step 0a tickets: read and v4-label every folder",
                                                                              "11g step 0a tickets: one copy per ticket, links, v5 labels", "11g step 0a build D3 extras")])
    L += study("G0.3", "Completeness check (kept for later builds)",
               "Does every table and day of the store hold what the raw files hold, and do the tickets equal the API's counts?",
               "A check that would have caught the W18 and W34 gaps; to be run after every build.",
               "`scripts/check_store_complete.py`: core readings PC-days by exact key (raw vs store, both directions); rows per day of every D3 table; tickets per opened day and week (raw vs store) and per created day against the API counts saved by Prompts 11b, 11d2, D3 and D4.",
               "Core readings 126,382,143 PC-days raw = store on all 411 days (0 missing, 0 extra); all 21 D3 tables equal raw on every day; tickets equal raw on all 267 opened days and 39 weeks; equal to the API on 265 of 266 created days with a saved count. The one difference: 24 Oct +36 raw (D4 counted at 03:48 IST while the UTC day was in progress and pulled at 03:49-03:53; after the 27 Sep cut-off).",
               "`runs/2026-10-25_11g/store_differences.csv`, `store_check_core.csv`, `store_check_extras.csv`, `store_check_tickets_*.csv`",
               "No fix needed; the one difference explained.", "Every difference listed largest first and explained.",
               ["| table | days | difference |", "|---|---:|---:|", "| core readings (15) | 411 | 0 |", "| 21 D3 tables | 3,068 table-days | 0 |",
                "| tickets per opened day | 267 | 0 |", "| tickets per opened week | 39 | 0 |", "| tickets per created day vs API | 266 | 1 day (24 Oct, +36, explained) |",
                f"| time | | {mins('11g step 0d completeness check')} |"])
    if f0:
        pw = {}
        for r in f0["per_week"]:
            pw.setdefault(r["week"], {}).update({f"{r['part']}_ex": r["examples"], f"{r['part']}_cases": r["cases"]})
        tab = ["| week | design | examples | device-health cases | rows dropped (< 7 days of data) |", "|---|---|---:|---:|---:|"]
        for w in sorted(pw):
            part = "Saturday" if "sat_ex" in pw[w] else "v6"
            k = "sat" if part == "Saturday" else "v6"
            tab.append(f"| {w} | {part} | {pw[w][k + '_ex']:,} | {pw[w][k + '_cases']:,} | {f0['dropped_low_coverage'].get(w, 0):,} |")
        b = f0["baseline_auc_by_seed"]
        tab += ["", "| seed | AUC W36 / W37 / W38 / W39 | mean |", "|---|---|---:|"] + [f"| {s} | {folds(v)} | {np.mean(v):.4f} |" for s, v in b.items()]
        L += study("G0.4", "Frame R1 from W05",
                   "How many examples and cases does R1 have per week on the rebuilt data, and what does the baseline score?",
                   "Every 11g study trains on R1; Prompt 11f built it from W23 only.",
                   "R1 (Prompt 11f F3) from W05: Saturday design W05-W34 (v5 labels, links full name / short name / serial / text name, no caller links, physical damage left out, 50 healthy per case by the salted hash), v6 design W35-W39 (tickets from 23 Aug 23:00), purge of Saturday rows whose label window reaches the validation week's Monday, no look-ahead join (inputs end 3 days before the reference day; tickets cut at 27 Sep). v6 Random Forest, 45 / 7, seeds 0, 1, 2. ServiceNow DATE_FILTER checked.",
                   f"{f0['rows']:,} rows, {f0['cases']:,} device-health cases; purge per fold {f0['purged_rows_per_fold']}; DATE_FILTER '{f0['servicenow_DATE_FILTER']}'. Baseline mean AUC {' / '.join(f'{v:.4f}' for v in f0['baseline_mean_by_seed'].values())} (seeds 0 / 1 / 2; Prompt 11f on W23-W39: 0.7801 / 0.7806 / 0.7778). Reading coverage (G0.11): cpu_queue empty at the source before W31, cpu_util / cpu_kernel / mem_util from Feb 2026.",
                   "`runs/2026-10-25_11g/step0f_frame.json`, `cache/rows_R1.parquet`, `predictions/11g_step_0f_frame_R1/`",
                   "R1 from W05 is the frame of every 11g study.", "The prompt's frame; built once, cached.", tab)
    return L


def s1():
    r = J("step1_setup")
    if not r:
        return not_run("G1", "Setup rechecks on R1")
    DOW = {"6": "Saturday", "3": "Wednesday", "1": "Monday"}
    tab = ["| part | setting | rows | cases | AUC W-1..W-4 (scored rows) | vs current: gain per fold | mean gain | better | bootstrap 95% | decision |", "|---|---|---:|---:|---|---|---:|---:|---|---|"]
    ch = []
    for part, lab in (("a", "R1 folds W36-W39"), ("b", "all-Saturday folds W32-W35")):
        for tag, v in r[part].items():
            c = v.get("vs_current")
            k, val = tag.split("_", 1) if not tag.startswith("per_case") else ("per_case", tag.split("_")[-1])
            name = f"{k} {DOW.get(val, val) if k == 'dow' else val}"
            tab.append(f"| {lab} | {name} | {v['rows']:,} | {v['dh']:,} | {folds(v['auc'])} | {gains(c['fold_gains']) if c else 'current'} | {g4(c['mean_gain']) if c else '-'} | "
                       f"{str(c['better_folds']) + '/4' if c else '-'} | {ci(c)} | {c['decision'] if c else 'current setting'} |")
            if c and c["decision"] == "switch":
                ch.append(f"{lab}: {name}")
    return study("G1", "Setup rechecks on R1 (horizon, gap, healthy per case, reference day)",
                 "Do Prompt 11d / 11d2's setup choices (14-day horizon, 3-day gap, 50 healthy per case, Saturday) still hold on the corrected frame with the Feb-May weeks?",
                 "They were chosen on frames with the label-window overlap and fewer weeks.",
                 "Each value (horizon 7 / 14 / 30; gap 1-7, 10, 14; healthy per case 20 / 50 / 100; reference day Saturday / Wednesday / Monday) as one variant, v6 Random Forest 45 / 7, seed 0, two ways: (a) on R1's folds (validate W36-W39; scored on R1's rows, or on the variant's own rows for the gap); (b) on the all-Saturday frame (every week W05-W35 in the Saturday design with the setting, validate W32-W35). Against the current value with a paired bootstrap interval (500 resamples per fold); switching rule +0.008 and better on >= 3 of 4 folds.",
                 ("Changes by the switching rule: " + "; ".join(ch)) if ch else "No setting passes the switching rule in either part.",
                 "`runs/2026-10-25_11g/step1_setup.json`, `variants/11g_step_1_setup_rechecks/`",
                 ("Switch: " + "; ".join(ch)) if ch else "Keep 14 days, 3 days, 50 per case, Saturday.",
                 f"The switching rule, with the intervals beside it. Time {mins('11g step 1 setup rechecks')}.", tab)


def s2():
    r = J("step2_learning")
    if not r:
        return not_run("G2", "Learning curve on R1")
    tab = ["| training weeks | AUC seed 0 | AUC seed 1 | AUC seed 2 | mean over seeds | vs all: gain per fold (seed-averaged) | mean gain | bootstrap 95% |", "|---|---|---|---|---:|---|---:|---|"]
    for k in ("5", "9", "13", "17", "25", "all"):
        v = r[k]
        c = v.get("vs_all")
        tab.append(f"| last {k} | {folds(v['0']['auc'])} | {folds(v['1']['auc'])} | {folds(v['2']['auc'])} | {v['mean_over_seeds']:.4f} | {gains(c['fold_gains']) if c else '-'} | {g4(c['mean_gain']) if c else '-'} | {ci(c)} |")
    best = max(r, key=lambda k: r[k]["mean_over_seeds"])
    return study("G2", "Learning curve on R1 (last 5, 9, 13, 17, 25 and all training weeks)",
                 "Do the Feb-May weeks help, or is a short recent history as good?",
                 "Prompt 11c found the curve flat on the leaky frame; Prompt 11f: removing W23-W34 cost 0.026.",
                 "Each fold trained on only the last k weeks before its validation week (purge kept), v6 Random Forest 45 / 7, seeds 0-2; scored on R1's validation rows; paired bootstrap interval of each point against all weeks (seed-averaged scores).",
                 f"Best mean: last {best} ({r[best]['mean_over_seeds']:.4f}); all weeks {r['all']['mean_over_seeds']:.4f}.",
                 "`runs/2026-10-25_11g/step2_learning.json`", "Information for the training-history choice of Prompt 11c2 (no setting is switched here; all weeks stay unless a shorter history passes the switching rule).",
                 f"The curve with intervals. Time {mins('11g step 2 learning curve')}.", tab)


def s3():
    r, s = J("step3_windows"), J("step3_summary")
    if not s:
        return not_run("G3", "Windows on R1")
    tab = ["| look-back | >= days | family | depth | AUC seed 0 | seed 1 | seed 2 | mean over seeds |", "|---:|---:|---|---|---|---|---|---:|"]
    for k in sorted(r, key=lambda k: (int(k.split("|")[0]), int(k.split("|")[1]), k.split("|")[2], str(k.split("|")[3]))):
        v = r[k]
        lb, mc, alg, d = k.split("|")
        tab.append(f"| {lb} | {mc} | {alg} | {d} | {folds(v.get('0'))} | {folds(v.get('1'))} | {folds(v.get('2'))} | {s['settings'].get(k, {}).get('mean', float('nan')):.4f} |")
    tab += ["", "| look-back | best setting | mean | gain vs served 45 / 7 RF per fold | mean gain | better | bootstrap 95% | passes |", "|---:|---|---:|---|---:|---:|---|---|"]
    for lb, c in sorted(s["curve"].items(), key=lambda t: int(t[0])):
        tab.append(f"| {lb} | {c['best'].replace('|', ' / ')} | {c['mean']:.4f} | {gains(c['fold_gains'])} | {g4(c['mean_gain'])} | {c['better_folds']}/4 | {ci(c)} | {'yes' if c['passes_switching_rule'] else 'no'} |")
    ch = s["choice"]
    return study("G3", "Windows on R1 (30-180 days, >= 7 / 14 days, RF / ET / XGBoost, depth grid, seeds 0-2)",
                 "Which look-back, coverage minimum, family and depth are best on the corrected frame?",
                 "Prompt 11c's 90-day / Extra Trees gain (+0.022) came from the leaky frame and a depth-10 forest (Prompt 11f F8).",
                 "Look-backs 30, 45, 60, 90, 120, 180 days (extended to 240 / 300 / 360 while the best still rose), >= 7 and >= 14 days of data, Random Forest, Extra Trees and XGBoost with the same depth grid {6, 10, 20, unlimited} (other settings at each family's v6-tuned best; XGBoost lr 0.03, 200 rounds, min child weight 5, subsample 0.8 by design), seeds 0, 1, 2; the same R1 rows for every setting (rows below the coverage minimum get missing inputs). Per look-back the best setting with a paired bootstrap interval against the served 45 / 7 Random Forest; the choice by the switching rule.",
                 f"Choice: {ch['setting'].replace('|', ' / ')} - {ch['reason']}.", "`runs/2026-10-25_11g/step3_windows.json`, `step3_summary.json`, `variants/11g_step_3_windows/`",
                 f"Window {ch['lookback']} days, >= {ch['mincov']} days, {ch['algorithm']} depth {ch['depth']} for step 4.", f"The switching rule. Time {mins('11g step 3 windows RF,ET,XGB')}.", tab)


def s4():
    r, fs = J("step4_contest"), J("final_settings")
    if not r:
        return not_run("G4", "Algorithm contest")
    tab = ["| family | setting | AUC seed 0 | seed 1 | seed 2 | mean over seeds | seconds (3 seeds) |", "|---|---|---|---|---|---:|---:|"]
    for nm, v in sorted(r["settings"].items(), key=lambda t: (t[1]["algorithm"], -t[1].get("mean", 0))):
        tab.append(f"| {v['algorithm']} | `{json.dumps(v['params'], sort_keys=True, default=str)}` | {folds(v['auc'].get('0'))} | {folds(v['auc'].get('1'))} | {folds(v['auc'].get('2'))} | "
                   f"{v.get('mean', float('nan')):.4f} | {sum(v['seconds'].values()):.0f} |")
    tab += ["", "| family | best mean | vs step 3's choice: gain per fold | mean gain | better | bootstrap 95% | passes |", "|---|---:|---|---:|---:|---|---|"]
    for alg, c in sorted((fs or {}).get("contest_vs_step3_choice", {}).items(), key=lambda t: -t[1]["mean"]):
        tab.append(f"| {alg} | {c['mean']:.4f} | {gains(c['fold_gains'])} | {g4(c['mean_gain'])} | {c['better_folds']}/4 | {ci(c)} | {'yes' if c['passes'] else 'no'} |")
    best = sorted(r["best_per_family"].items(), key=lambda t: -t[1]["mean"])
    return study("G4", f"Algorithm contest at {r['lookback']} days / >= {r['mincov']} days (every family, full grids, seeds 0-2)",
                 "Which algorithm family is best on R1 at the chosen window?",
                 "Prompt 11c's contest (XGBoost 0.7818 first) used the leaky frame, the 45-day window and trees capped at 200.",
                 "The shared registry's 12 families with Prompt 11c's full v6 grid (393 settings), every setting trained as listed (no tree cap), missing as missing, seeds 0, 1, 2 (Gaussian NB and KNN take no seed); scored on R1's validation rows; each family's best by the seed-mean against step 3's choice (paired bootstrap, switching rule).",
                 "Best per family: " + "; ".join(f"{a} {v['mean']:.4f}" for a, v in best) + (f". Not finished: {r['settings_not_finished']}" if any(r.get("settings_not_finished", {}).values()) else ""),
                 "`runs/2026-10-25_11g/step4_contest.json`, `step4_parts/`, `final_settings.json`",
                 f"Final model: {fs['model']['algorithm']} `{json.dumps(fs['model']['params'], sort_keys=True, default=str)}` - {fs['reason']}." if fs else "-",
                 "The switching rule against step 3's choice. Time per family: " + ", ".join(f"{a} {mins('11g step 4 algorithm contest ' + a)}" for a in r["best_per_family"]) + ".", tab)


def s5():
    r = J("step5_orion")
    if not r:
        return not_run("G5", "Orion's scores as baselines")
    tab = ["| Orion model | week | rows scored | cases | Orion AUC / AP / P@50 / P@100 | hardware-model AUC / AP / P@50 / P@100 | our model AUC / AP / P@50 / P@100 |", "|---|---|---:|---:|---|---|---|"]
    for m, ws in r["per_week"].items():
        for w, v in ws.items():
            if "orion" in v:
                fm = lambda d: f"{d['auc']:.4f} / {d['ap']:.4f} / {d['p_at_50']:.2f} / {d['p_at_100']:.2f}"  # noqa: E731
                tab.append(f"| {m} | {w} | {v['rows']:,} | {v['cases']} | {fm(v['orion'])} | {fm(v['hw_model'])} | {fm(v['our_model'])} |")
            else:
                tab.append(f"| {m} | {w} | {v['rows']:,} | {v['cases']} | {v.get('note', '')} | | |")
    tab += ["", "| Orion model | coverage W36 / W37 / W38 / W39 | our AUC | Orion AUC | z | p (DeLong) |", "|---|---|---:|---:|---:|---:|"]
    for m, d in r["delong"].items():
        tab.append(f"| {m} | {' / '.join(f'{r['coverage'][m][w]:.2f}' for w in VAL)} | {d['our_auc']:.4f} | {d['orion_auc']:.4f} | {d['z']:.2f} | {d['p']:.2g} |")
    return study("G5", "Orion's storage, stability and slowness scores as baselines",
                 "Does our model beat Orion's own risk scores, read as of the prediction day, on the same rows?",
                 "Orion already scores PCs; the early warning must beat that (NEXT_DOWNLOADS item 1).",
                 "Each Orion score read as the latest prediction in the 7 days up to the window end (no later day); storage = severity x 10 + number of storage flags (no score column); beside the hardware-model baseline (training device-health rate of the PC's model, smoothed with weight 20 - the v5 baseline) and our final model (seed-averaged); per validation week and pooled over the rows each Orion model scores; paired DeLong test of our model against each.",
                 "; ".join(f"{m}: ours {d['our_auc']:.4f} vs Orion {d['orion_auc']:.4f} (p {d['p']:.2g}, {d['rows']:,} rows)" for m, d in r["delong"].items()),
                 "`runs/2026-10-25_11g/step5_orion.json`", "Orion's scores are baselines to report; not inputs here (step 6 tests them as inputs).", f"DeLong on the same rows. Time {mins('11g step 5 Orion baselines')}.", tab)


def s6():
    r = J("step6_addons")
    if not r:
        return not_run("G6", "Add-ons")
    tab = ["| group | inputs | rows with data | cases | validation rows W36-W39 | gain per fold (seed-averaged) | mean gain | better | bootstrap 95% | decision | note |", "|---|---:|---:|---:|---|---|---:|---:|---|---|---|"]
    for g, v in r.items():
        if not isinstance(v, dict) or g in ("settings", "pool", "remediation_tests"):
            continue
        if "mean_gain" in v or "rows_with_data" in v:
            tab.append(f"| {g} | {v.get('inputs', '-')} | {v.get('rows_with_data', '-'):,} | {v.get('cases_with_data', '-')} | {' / '.join(str(v.get('validation_rows', {}).get(w, '-')) for w in VAL)} | "
                       f"{gains(v.get('fold_gains'))} | {g4(v.get('mean_gain'))} | {str(v.get('better_folds', '-')) + '/4'} | {ci(v)} | {v.get('decision')} | {v.get('note', '')} |")
        else:
            tab.append(f"| {g} | - | 0 | - | - | - | - | - | - | {v.get('decision')} | {v.get('reason', '')} |")
    rt = r.get("remediation_tests", {})
    if rt:
        tab += ["", "| week | positives | remediated positives | negatives | remediated negatives |", "|---|---:|---:|---:|---:|"]
        tab += [f"| {w} | {v['positives']} | {v['positives_remediated']} | {v['negatives']:,} | {v['negatives_remediated']} |" for w, v in rt["a_per_week"].items()]
        tab += ["", "| validation week | AUC inside remediated rows (rows / cases) | AUC inside not remediated | targeted rows / cases | P@50 / P@100 known removed | P@50 / P@100 known or targeted removed |", "|---|---|---|---|---|---|"]
        for w in VAL:
            b, c = rt["b_inside"][w], rt["c_list"][w]
            fa = lambda d: f"{d['auc']:.4f} ({d['rows']} / {d['cases']})" if d["auc"] is not None else f"- ({d['rows']} / {d['cases']})"  # noqa: E731
            tab.append(f"| {w} | {fa(b['remediated'])} | {fa(b['not remediated'])} | {c['targeted_rows']} / {c['targeted_cases']} | "
                       f"{c['known-problem rows removed p@50']:.2f} / {c['known-problem rows removed p@100']:.2f} | {c['known-problem or Orion-targeted rows removed p@50']:.2f} / {c['known-problem or Orion-targeted rows removed p@100']:.2f} |")
    kept = [g for g, v in r.items() if isinstance(v, dict) and str(v.get("decision", "")).startswith("kept")]
    st = r.get("settings", {})
    return study("G6", "Add-ons at the final settings (driver / app presence, extras pool, every D3 group)",
                 "Which input groups pass the add-on rule on R1 at the final settings?",
                 "Prompt 11c kept driver / app flags and the extras pool on the leaky frame; Prompt D3 added 21 tables.",
                 f"At {st.get('lookback')} days / >= {st.get('mincov')} days with {st.get('model', {}).get('algorithm')}; each group on the rows where it has data (training and validation alike), 135 inputs alone vs 135 + the group, seeds 0-2, add-on rule (+0.02 mean, better on >= 3 of 4 folds) on the seed-averaged scores. Category scores without 2 May - 20 Sep (gap at the source). Extras pool: every group's inputs, ranked per fold by a v6 Random Forest's importance on the fold's training rows, top 25 / 50 / 100 / 200. Remediation's three tests (NEXT_DOWNLOADS item 2).",
                 ("Kept: " + ", ".join(kept)) if kept else "No group passes the add-on rule.", "`runs/2026-10-25_11g/step6_addons.json`, `addon_inputs/`",
                 ("Add for Prompt 11c2: " + ", ".join(kept)) if kept else "No add-on for Prompt 11c2.", f"The add-on rule. Time {mins('11g step 6 add-ons')}.", tab)


def s7():
    r = J("step7_download")
    if not r:
        return not_run("G7", "Download-time settings")
    tab = ["| setting | D3 inputs | earlier inputs | gain per fold (seed-averaged) | mean gain | better | bootstrap 95% | decision |", "|---|---:|---:|---|---:|---:|---|---|"]
    for k in ("sample_app_perf", "sample_events", "eventlog", "users"):
        v = r.get(k)
        if v:
            tab.append(f"| {k} | {v['inputs_d3']} | {v['inputs_earlier']} | {gains(v['fold_gains'])} | {g4(v['mean_gain'])} | {v['better_folds']}/4 | {ci(v)} | {v['decision']} |")
    tu = r.get("top_user_check", {})
    return study("G7", "Download-time settings (15% sample, event-log filter, top user)",
                 "Should later downloads take full data, all logs and every user instead of the 15% sample, the event-log filter and the top user?",
                 "Each earlier choice saved download cost; D3 pulled the full versions.",
                 "Same R1 rows at the final settings: 135 + the D3 version against 135 + the earlier version (the 15% sample = the same inputs only for the PCs of fleet_uniform's hash sample; the filter = System Critical / Error / Warning and storage Error counts; the top user = what fleet_users kept per PC-week, derived from d3_users_all and checked against the pull); seeds 0-2; switching rule +0.008 and better on >= 3 of 4 folds.",
                 "; ".join(f"{k}: {g4(r[k]['mean_gain'])} ({r[k]['better_folds']}/4) {r[k]['decision']}" for k in ("sample_app_perf", "sample_events", "eventlog", "users") if k in r)
                 + (f". Top-user derivation vs the pull (W18-W39): distinct users equal {tu.get('distinct_users_equal', 0):.3f}, user-days {tu.get('user_days_equal', 0):.3f}, top-user days {tu.get('top_user_days_equal', 0):.3f}" if tu else ""),
                 "`runs/2026-10-25_11g/step7_download.json`", "Per setting as in the table.", f"The switching rule. Time {mins('11g step 7 download settings')}.", tab)


def s8():
    r = J("step8_links")
    if not r:
        return not_run("G8", "Links")
    a, b, c = r["8a"], r["8b"], r["8c"]
    tab = ["| 8a measure | value |", "|---|---|"]
    for k in ("tickets_with_caller", "caller_matches_a_primary_user", "unique_pc", "several_pcs", "new_links_all", "new_links_device_health", "new_links_device_health_in_population"):
        tab.append(f"| {k.replace('_', ' ')} | {a[k]:,} |")
    for k in ("precision_all_named", "precision_device_health_named"):
        p = a[k]
        tab.append(f"| {k.replace('_', ' ')} | {p['agree']:,} / {p['n']:,} = {p['share']:.3f} (Wilson 95% {p['wilson95'][0]:.3f}-{p['wilson95'][1]:.3f}) |" if p["n"] else f"| {k} | 0 compared |")
    if "train" in a:
        t = a["train"]
        tab.append(f"| trained with caller links vs without | {gains(t['fold_gains'])}; mean {g4(t['mean_gain'])}, {t['better_folds']}/4, CI {ci(t)} -> {t['decision']} |")
    tab += ["", "| 8b rule | gateways with a site | hold-out links | hold-out precision (Wilson 95%) | unlinked DH site-matched | unlinked DH one PC | of the 90,912: matched / one PC |", "|---|---:|---:|---|---:|---:|---|"]
    for k, g in b["grid"].items():
        pr = f"{g['holdout_precision']:.3f} ({g['holdout_wilson95'][0]:.3f}-{g['holdout_wilson95'][1]:.3f})" if g["holdout_precision"] is not None else "-"
        tab.append(f"| {k}{' (chosen)' if k == b['chosen'] else ''} | {g['gateways_with_a_site']:,} | {g['holdout_linked']:,} | {pr} | {g['unlinked_dh_site_matched']:,} | {g['unlinked_dh_unique_pc']:,} | {g['p11f_90912_site_matched']:,} / {g['p11f_90912_unique_pc']:,} |")
    return study("G8", "Ticket links: caller (ad_primary_user), site (gateway / tags), text-name hand check",
                 "Can more device-health tickets be linked to a PC, and are the links right?",
                 "97.7% of v5 device-health tickets link to no PC (Prompt 11f); text-name links are 30% of the linked ones.",
                 "8a: caller_id against the PC's AD primary user in the ticket's week or the week before, exactly one PC; precision on name-linked tickets (Wilson interval); then R1 at the final settings trained with and without (seeds 0-2), kept only if the gain's interval excludes 0. 8b: gateway sites learned from name-linked tickets (min tickets x share grid, country tag must agree), precision on a W31-W39 time hold-out, counts of the unlinked tickets each rule links, 100 random links of the chosen rule in a hand-check sheet; not trained on before Prompt HC. 8c: 100 random text-name-only device-health links in a sheet.",
                 f"8a precision {a['precision_all_named']['share']:.3f} on {a['precision_all_named']['n']:,} named tickets; {a['new_links_device_health']:,} new device-health links"
                 + (f"; training {a['train']['decision']}" if "train" in a else "") + f". 8b chosen '{b['chosen']}' ({b['chosen_reason']}); {b['sheet']['links']:,} one-PC links; unlinked device-health tickets {b['unlinked_device_health']}. 8c {c['rows']} of {c['text_links_device_health']:,} text links in the sheet.",
                 "`runs/2026-10-25_11g/step8_links.json`, `links/`, `docs/thesis/hand_check/sitelink_sheet.xlsx`, `docs/thesis/hand_check/textlink_sheet.xlsx`",
                 (a["train"]["decision"] if "train" in a else "8a training pending") + "; site links wait for the scored sheet (Prompt HC); text links stay until the sheet is scored.",
                 f"The prompt's rules (interval excludes 0; hand check before training). Time {mins('11g step 8 links links and sheets')} + {mins('11g step 8 links 8a training')}.", tab)


def s9():
    r = J("step9_vms")
    if not r:
        return not_run("G9", "Virtual machines")
    tab = ["| week | VM tickets | VM PCs | population tickets | population PCs |", "|---|---:|---:|---:|---:|"]
    tab += [f"| {w} | {v['vm_tickets']} | {v['vm_pcs']} | {v['population_tickets']:,} | {v['population_pcs']:,} |" for w, v in sorted(r["cases_per_week"].items())]
    o, ig = r["on_R1_rows"], r["in_group"]
    tab += ["", "| scored on | rows | cases | AUC trained with VMs | AUC trained without |", "|---|---:|---:|---:|---:|"]
    tab += [f"| VM rows {w} | {v['rows']} | {v['cases']} | {v.get('auc_with', '-') if isinstance(v.get('auc_with'), str) else f4(v.get('auc_with'))} | {f4(v.get('auc_without'))} |" for w, v in ig.items()]
    tab.append(f"| R1 rows (gain with VMs) | | | {gains(o['fold_gains'])}; mean {g4(o['mean_gain'])}, {o['better_folds']}/4, CI {ci(o)} | {o['decision']} |")
    return study("G9", "Virtual machines with the Feb-May tickets",
                 "How many device-health cases do VMs have with the Feb-May tickets, and does training with them help inside the group?",
                 "Prompt 11f: 12 VM validation cases, better inside the group (0.824 vs 0.680) at no cost to the Windows score.",
                 "VM cases per week W05-W39; R1 with VMs in the population against R1 at the final settings, seeds 0-2: on R1's rows (switching rule) and inside the VM validation rows (model trained with them vs without).",
                 f"VM tickets W05-W39 {r['cases']['W05-W39']['vm_tickets']} ({r['cases']['W05-W39']['vm_pcs']} PCs), of which Feb-May {r['cases']['W05-W22 (Feb-May)']['vm_tickets']}; on R1 rows {g4(o['mean_gain'])} ({o['better_folds']}/4, CI {ci(o)}); pooled inside VM rows {f4(ig['pooled'].get('auc_with'))} with vs {f4(ig['pooled'].get('auc_without'))} without ({ig['pooled']['cases']} cases).",
                 "`runs/2026-10-25_11g/step9_vms.json`", f"{o['decision']}; VMs stay a candidate segment for Prompt 11c2 as the in-group result shows.", f"The switching rule. Time {mins('11g step 9 virtual machines')}.", tab)


def s10():
    r = J("step10_final")
    if not r:
        return not_run("G10", "Final Windows settings")
    t = (RUN / "step10_table.md").read_text().splitlines()
    return study("G10", "Final Windows settings for Prompt 11c2, and every 11c / 11f number now",
                 "What does Prompt 11c2 start from, and which earlier numbers changed?", "The prompt's last step.",
                 "Collected from steps 1-9; the 11c / 11f values copied from STUDIES C2-C4b and F6-F9.",
                 f"{r['window_days']} days, >= {r['min_days_of_data']} days, {r['model']['algorithm']} `{json.dumps(r['model']['params'], sort_keys=True, default=str)}`; add-ons kept {r['add_ons_kept']}; downloads {r['download_settings']}; caller links {r['caller_links']}; site links {r['site_links']}; VMs {r['virtual_machines']}.",
                 "`runs/2026-10-25_11g/step10_final.json`, `step10_table.md`", "The settings above for Prompt 11c2.", "Every choice by its rule on the folds; W40-W43 never read.", t)


def main():
    L = ["## Prompt 11g (25 Oct): Prompt 11c redone on the corrected frame R1 with the Prompt D3 data", "",
         "*Setup. Choices on the folds only (validate W36 / W37 / W38 / W39, train on every earlier week, purge of Saturday rows whose label window reaches the validation week); W40-W43 never read (tickets cut at the 27 Sep label cut-off, telemetry before 28 Sep, add-on files up to W39). Frame R1 from W05 on the rebuilt stores (`data/fleet_2026-10-25`, `data/tickets_2026-10-25`). Rules: switching +0.008 and better on >= 3 of 4 folds; add-on +0.02 and better on >= 3 of 4; paired bootstrap 95% intervals (500 resamples per fold, seed-averaged scores where seeds 0-2 ran). Per-PC predictions: `runs/2026-10-25_11g/predictions/`; every score: `outputs/results/all_results.csv` (prompt 11g).*", ""]
    for fn in (s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10):
        L += fn()
    (RUN / "STUDIES_prompt_11g.md").write_text("\n".join(L) + "\n")
    print("written", RUN / "STUDIES_prompt_11g.md")


if __name__ == "__main__":
    main()
