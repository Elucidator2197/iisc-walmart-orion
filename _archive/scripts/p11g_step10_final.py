#!/usr/bin/env python3
"""Prompt 11g step 10: the final Windows settings for Prompt 11c2 (runs/2026-10-25_11g/final_settings.json plus the
add-ons, download settings, links and segments decided in steps 5-9), and a table of every Prompt 11c and 11f number
beside its value now (Prompt 11g, frame R1 from W05, D3 data). The 11c / 11f values are copied from
docs/thesis/STUDIES.md (sections C2-C4b, F6-F9); the 11g values are read from this run's outputs.
Writes runs/2026-10-25_11g/step10_final.json, runs/2026-10-25_11g/step10_table.md and results rows.
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402

STUDY = "11g step 10 final settings"
SRC = "runs/2026-10-25_11g/step10_final.json"
SEEDS = (0, 1, 2)
S3 = "11g step 3 windows"


def J(name):
    p = G.RUN / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else {}


def s3mean(key):
    v = J("step3_windows").get(key)
    return float(np.mean([np.mean(x) for x in v.values()])) if v and len(v) == 3 else None


def s3gain(a, b="L45_c7_RF_dNone"):
    try:
        c = R.paired_ci(S3, a, b, seeds=SEEDS)
        return f"{c['mean_gain']:+.4f} ({sum(g > 0 for g in c['fold_gains'])}/4, CI [{c['ci95'][0]:+.4f}, {c['ci95'][1]:+.4f}])"
    except FileNotFoundError:
        return "not run"


def fam(alg):
    b = J("step4_contest").get("best_per_family", {}).get(alg)
    return f"{b['mean']:.4f}" if b else "not run"


def addon(g):
    r = J("step6_addons").get(g)
    if not r:
        return "not run"
    if "mean_gain" not in r:
        return r.get("decision", "")
    return f"{r['mean_gain']:+.4f} ({r['better_folds']}/4, CI [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}]) {r['decision']}"


def lc(k):
    r = J("step2_learning").get(str(k))
    return f"{r['mean_over_seeds']:.4f}" if r else "not run"


def main():
    tm = G.Timer(STUDY)
    f0 = J("step0f_frame")
    fs = J("final_settings")
    s1 = J("step1_setup")
    rows_t = [
        # (prompt, study, what, value then, value now)
        ("11f", "F6 R1", "R1 rows / device-health cases", "257,882 / 5,116 (W23-W39)", f"{f0.get('rows', 0):,} / {f0.get('cases', 0):,} (W05-W39)"),
        ("11f", "F6 R1", "R1 mean AUC seed 0 / 1 / 2 (v6 Random Forest, 45 / 7)", "0.7801 / 0.7806 / 0.7778",
         " / ".join(f"{v:.4f}" for v in f0.get("baseline_mean_by_seed", {}).values())),
        ("11c", "C2 learning curve", "last 5 weeks", "0.7639", lc(5)),
        ("11c", "C2 learning curve", "last 9 weeks", "0.7614", lc(9)),
        ("11c", "C2 learning curve", "last 13 weeks", "0.7602", lc(13)),
        ("11c", "C2 learning curve", "all weeks", "0.7641", lc("all")),
        ("11g", "step 2", "last 17 / last 25 weeks (new points)", "-", f"{lc(17)} / {lc(25)}"),
        ("11f", "F7", "no W23-W34 rows (Saturday weeks) vs R1", "-0.0260 (CI [-0.038, -0.015])",
         (lambda r: f"last 5 vs all {r['vs_all']['mean_gain']:+.4f} (CI [{r['vs_all']['ci95'][0]:+.4f}, {r['vs_all']['ci95'][1]:+.4f}])" if r and "vs_all" in r else "not run")(J("step2_learning").get("5"))),
        ("11c", "C3 windows", "best window (90 d / >= 7 / Extra Trees)", "0.7859 (+0.0221 vs 45 / 7 / RF 0.7638)",
         (lambda c: f"{c.get('setting', '').replace('|', ' / ')}: {c.get('reason', '')}" if c else "not run")(J("step3_summary").get("choice"))),
        ("11c", "C3 windows", "RF mean AUC at 30 / 45 / 60 / 90 days (>= 7, 11c: depth 10)", "0.7641 / 0.7659 / 0.7671 / 0.7676",
         " / ".join(str(round(s3mean(f"{lb}|7|RF|10") or float("nan"), 4)) for lb in (30, 45, 60, 90)) + " (depth 10); "
         + " / ".join(str(round(s3mean(f"{lb}|7|RF|None") or float("nan"), 4)) for lb in (30, 45, 60, 90)) + " (unlimited)"),
        ("11c", "C3 windows", "ET mean AUC at 30 / 45 / 60 / 90 days (>= 7)", "0.7649 / 0.7700 / 0.7766 / 0.7827",
         " / ".join(str(round(s3mean(f"{lb}|7|ET|None") or float("nan"), 4)) for lb in (30, 45, 60, 90))),
        ("11f", "F8", "RF depth 10, 45 d vs RF unlimited 45 d", "-0.0029", s3gain("L45_c7_RF_d10")),
        ("11f", "F8", "ET 45 d vs RF 45 d", "+0.0022", s3gain("L45_c7_ET_dNone")),
        ("11f", "F8", "RF 90 d vs RF 45 d", "+0.0041 (CI [-0.0071, +0.0159])", s3gain("L90_c7_RF_dNone")),
        ("11f", "F8", "ET 90 d vs RF 45 d", "+0.0083 (3/4, CI [-0.0013, +0.0184])", s3gain("L90_c7_ET_dNone")),
    ]
    for alg, v in [("XGBoost", "0.7818"), ("Extra Trees", "0.7805"), ("Random Forest", "0.7768"), ("LightGBM", "0.7740"), ("Hist Gradient Boosting", "0.7736"),
                   ("Logistic Regression", "0.7666"), ("SGD", "0.7594"), ("Linear SVM", "0.7445"), ("Decision Tree", "0.7107"), ("K-Nearest Neighbors", "0.6979"),
                   ("Gaussian NB", "0.6865"), ("Baseline (most frequent)", "0.5000")]:
        rows_t.append(("11c", "C4a contest", f"{alg}: best setting, mean AUC (11c at 45 d; 11g at the step 3 window)", v, fam(alg)))
    for g, v, n in [("driver_app_presence", "+0.0217 (4/4) kept", "11c 6a_all_top100; 11f safe week, caller-free +0.0221 kept"),
                    ("pool_top25", "+0.0223 (3/4) kept", "11c 7C_top25; 11f without the domain, caller-free +0.0250 kept"),
                    ("pool_top50", "+0.0223 (3/4) kept", "11c 7C_top50"), ("pool_top100", "+0.0257 (4/4) kept", "11c 7C_top100"),
                    ("pool_top200", "+0.0294 (4/4) kept", "11c 7C_top200"),
                    ("ledger_app_perf", "+0.0003 (2/4)", "11c fleet_health_app_perf (15% sample) -> D3 all PCs"),
                    ("ledger_system_events", "+0.0049 (2/4)", "11c fleet_health_system_events (filtered logs) -> D3 all logs"),
                    ("ledger_netadapter", "+0.0114 (4/4)", "11c fleet_network_adapter -> D3 adapter families"),
                    ("ledger_events", "-0.0010 (2/4)", "11c fleet_health_event_details (15% sample) -> D3 all PCs"),
                    ("device_detail", "+0.0034 (2/4)", "11c fleet_static -> D3 device-detail columns")]:
        rows_t.append(("11c", "C4b add-ons", f"{g} ({n})", v, addon(g)))
    vm = J("step9_vms")
    rows_t += [("11f", "F7", "virtual machines in the population vs R1", "-0.0010 (CI [-0.0075, +0.0059])",
                (lambda r: f"{r['mean_gain']:+.4f} ({r['better_folds']}/4, CI [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}])" if r else "not run")(vm.get("on_R1_rows"))),
               ("11f", "F7", "AUC inside the VM validation rows: trained with / without VMs", "0.824 / 0.680 (12 cases)",
                (lambda r: f"{r.get('auc_with', float('nan')):.3f} / {r.get('auc_without', float('nan')):.3f} ({r['cases']} cases)" if r else "not run")(vm.get("in_group", {}).get("pooled")))]
    s8 = J("step8_links")
    rows_t += [("11d2", "D2.6", "caller link precision on name-linked tickets", "83.6% (caller_id forms, dropped by 11c)",
                (lambda a: f"{a['precision_all_named']['share']:.3f} (Wilson {a['precision_all_named']['wilson95'][0]:.3f}-{a['precision_all_named']['wilson95'][1]:.3f}) via ad_primary_user" if a else "not run")(s8.get("8a"))),
               ("11d2", "D2.6", "caller links in training", "+0.0116 (adopted, then dropped as leaky in 11c)",
                (lambda a: f"{a['train']['mean_gain']:+.4f} (CI [{a['train']['ci95'][0]:+.4f}, {a['train']['ci95'][1]:+.4f}]) {a['train']['decision']}" if a and "train" in a else "not run")(s8.get("8a"))),
               ("11f", "ASSUMPTIONS 7 item 2", "unlinked v5 device-health tickets W23-W39 with no CI", "90,912",
                (lambda b: f"{b['unlinked_device_health'].get('W23-W39 no CI (Prompt 11f' + chr(39) + 's 90,912)', 'n/a'):,}; site-linked to one PC by the chosen rule: {b['sheet']['links']:,}" if b else "not run")(s8.get("8b")))]
    for kind, base in (("horizon", 14), ("gap", 3), ("per_case", 50), ("dow", 6)):
        ch = [t for t, v in s1.get("a", {}).items() if t.startswith(kind) and v.get("vs_current", {}).get("decision") == "switch"]
        chb = [t for t, v in s1.get("b", {}).items() if t.startswith(kind) and v.get("vs_current", {}).get("decision") == "switch"]
        rows_t.append(("11d / 11d2", "setup", f"{kind} (current {base})", f"kept {base}", f"(a) {'switch: ' + ', '.join(ch) if ch else 'kept'}; (b) {'switch: ' + ', '.join(chb) if chb else 'kept'}" if s1 else "not run"))
    md = ["| prompt | study | what | value then | value now (Prompt 11g) |", "|---|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} | {e} |" for a, b, c, d, e in rows_t]
    (G.RUN / "step10_table.md").write_text("\n".join(md) + "\n")
    s6 = J("step6_addons")
    kept = [g for g, r in s6.items() if isinstance(r, dict) and str(r.get("decision", "")).startswith("kept")]
    s7 = J("step7_download")
    final = {"window_days": fs.get("lookback"), "min_days_of_data": fs.get("mincov"), "model": fs.get("model"), "reason": fs.get("reason"),
             "frame": "R1 (v5 labels W05-W39, links full name / short name / serial / text name, no caller links unless step 8a keeps them, physical damage left out, purge, no look-ahead join)",
             "setup": {k: "see step 1" for k in ("horizon", "gap", "per_case", "dow")},
             "add_ons_kept": kept, "download_settings": {k: v.get("decision") for k, v in s7.items() if isinstance(v, dict) and "decision" in v},
             "caller_links": s8.get("8a", {}).get("train", {}).get("decision"), "site_links": "hand check first (Prompt HC)",
             "virtual_machines": vm.get("on_R1_rows", {}).get("decision"), "table": "runs/2026-10-25_11g/step10_table.md"}
    G.save("step10_final", final)
    G.add_rows([G.row(STUDY, "Prompt 11c / 11f number beside its value now", f"{a} {b}: {c}", "", "text", f"then {d} | now {e}", "", "runs/2026-10-25_11g/step10_table.md")
                for a, b, c, d, e in rows_t])
    G.log("final", final)
    tm.done()


if __name__ == "__main__":
    main()
