#!/usr/bin/env python3
"""Backfill outputs/results/all_results.csv with every result from Prompts 2-12.

Reads tuning archives, report JSONs, run folders, add-on contests, label checks,
locked tests, and studies.  Each row: one metric measurement with its source file.

  .venv/bin/python3 scripts/backfill_all_results.py
"""

import csv
import json
import os
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "results" / "all_results.csv"
FIELDS = ["date", "prompt", "study", "what_was_tried", "setting_and_value",
          "population", "fold_or_week", "metric", "score", "decision", "source_file", "seed"]

rows = []
missing_sources = []


def add(date, prompt, study, what, setting, population, fold, metric, score, decision, source, seed=""):
    rows.append({
        "date": date, "prompt": prompt, "study": study, "what_was_tried": what,
        "setting_and_value": setting, "population": population, "fold_or_week": fold,
        "metric": metric, "score": score, "decision": decision, "source_file": source, "seed": seed
    })


def j(p):
    fp = ROOT / p if not isinstance(p, Path) else p
    if not fp.exists():
        return None
    return json.loads(fp.read_text())


def rel(p):
    if isinstance(p, Path):
        try:
            return str(p.relative_to(ROOT))
        except ValueError:
            return str(p)
    return p


def f4(x):
    if x is None:
        return ""
    return f"{x:.4f}" if isinstance(x, float) else str(x)


# ── Tuning archives ──────────────────────────────────────────────────────────

TUNING_DIRS = {
    # (directory, prompt, date, population)
    "outputs/tuning_pre_v4": ("pre-v4", "2-3 pre-v4 tuning", "2026-10-09", "store PCs"),
    "outputs/tuning": ("v4", "4 v4 tuning", None, "store PCs"),  # date from subdirs
    "outputs/tuning_v5_smoke": ("v5 smoke", "8 v5 tuning", "2026-10-22", "store PCs + new + text"),
    "outputs/tuning_v5": ("v5", "8 v5 tuning", "2026-10-23", "store PCs + new + text"),
    "outputs/tuning_v5.1": ("v5.1", "8d v5.1 tuning", "2026-10-23", "store PCs only"),
    "outputs/tuning_v6_smoke": ("v6 smoke", "11 v6 tuning", "2026-10-23", "fleet population"),
    "outputs/tuning_v6": ("v6", "11 v6 tuning", "2026-10-23", "fleet population"),
    "outputs/tuning_v6r_2026-10-23": ("v6r", "12 v6 reproduction", "2026-10-23", "fleet population"),
}


def process_tuning_dir(tdir, label, prompt, default_date, population):
    """Process a tuning directory (may have runs/ subdirs or files at root)."""
    td = ROOT / tdir
    if not td.exists():
        missing_sources.append(f"tuning dir {tdir}")
        return

    # Find run directories: either runs/<date>/ or files at root
    run_dirs = sorted(td.glob("runs/*/")) if (td / "runs").exists() else []
    if not run_dirs:
        # Files at root (pre-v4 style)
        run_dirs = [td]

    for run_dir in run_dirs:
        date = default_date or run_dir.name if run_dir != td else default_date or "2026-10-09"

        # 1. Windows contest
        wf = run_dir / "1_windows_results.json"
        if wf.exists():
            w = json.loads(wf.read_text())
            for r in w.get("rows", []):
                cv = r.get("cv_auc")
                alg = r.get("algorithm", "")
                lb = r.get("lookback", "")
                mc = r.get("min_coverage", "")
                setting = f"{alg} {lb}/{mc}"
                add(date, prompt, f"{label} windows", "window contest",
                    setting, population, "mean", "cv_auc", f4(cv),
                    "chosen" if w.get("decision", {}).get("lookback") == lb and w.get("decision", {}).get("min_coverage") == mc else "",
                    rel(wf), "")
                # Per-fold AUCs
                for i, fa in enumerate(r.get("fold_aucs", [])):
                    add(date, prompt, f"{label} windows", "window contest",
                        setting, population, f"fold_{i+1}", "roc_auc", f4(fa), "", rel(wf), "")

        # 2. Predictor contest (family summaries)
        pf = run_dir / "2_predictor_results.json"
        if pf.exists():
            pr = json.loads(pf.read_text())
            dec = pr.get("decision", {})
            for name, fam in pr.get("families", {}).items():
                cv = fam.get("cv_auc")
                bp = json.dumps(fam.get("best_params", {})) if fam.get("best_params") else ""
                is_chosen = name == dec.get("algorithm", "")
                add(date, prompt, f"{label} predictor", f"family best: {name}",
                    bp, population, "mean", "cv_auc", f4(cv),
                    "chosen" if is_chosen else "", rel(pf), "")
                if fam.get("cv_ap") is not None:
                    add(date, prompt, f"{label} predictor", f"family best: {name}",
                        bp, population, "mean", "cv_ap", f4(fam["cv_ap"]), "", rel(pf), "")
                if fam.get("test_auc") is not None:
                    add(date, prompt, f"{label} predictor", f"family best: {name}",
                        bp, population, "test", "test_auc", f4(fam["test_auc"]), "", rel(pf), "")

        # 2b. Per-setting fold data from progress files
        prog_dir = run_dir / "_progress"
        if prog_dir.exists():
            for pfile in sorted(prog_dir.glob("2_predictor__*.jsonl")):
                family_name = pfile.stem.replace("2_predictor__", "").replace("_", " ")
                with open(pfile) as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        s = json.loads(line)
                        params = s.get("params", {})
                        folds_auc = s.get("folds", {}).get("auc", [])
                        if folds_auc:
                            cv = mean(folds_auc)
                            params_str = json.dumps(params)
                            add(date, prompt, f"{label} predictor setting", f"{family_name}",
                                params_str, population, "mean", "cv_auc", f4(cv), "", rel(pfile), "")
                            for i, fa in enumerate(folds_auc):
                                add(date, prompt, f"{label} predictor setting", f"{family_name}",
                                    params_str, population, f"fold_{i+1}", "roc_auc", f4(fa), "", rel(pfile), "")

        # 3. Text model
        tf = run_dir / "3_text_results.json"
        if tf.exists():
            t = json.loads(tf.read_text())
            for k in ("gain", "wins_both_weeks"):
                if k in t:
                    add(date, prompt, f"{label} text model", "text model step",
                        json.dumps(t.get("decision", {})), population, "mean", k, f4(t[k]),
                        json.dumps(t.get("decision", {})), rel(tf), "")

        # 4. Knowledge graph
        kf = run_dir / "4_kg_results.json"
        if kf.exists():
            k = json.loads(kf.read_text())
            for key in ("gain", "wins_both_weeks"):
                if key in k:
                    add(date, prompt, f"{label} knowledge graph", "KG step",
                        json.dumps(k.get("decision", {})), population, "mean", key, f4(k[key]),
                        json.dumps(k.get("decision", {})), rel(kf), "")

        # 5. Fusion
        ff = run_dir / "5_fusion_results.json"
        if ff.exists():
            fu = json.loads(ff.read_text())
            for key in ("gain", "wins_both_weeks"):
                if key in fu:
                    add(date, prompt, f"{label} fusion", "fusion step",
                        json.dumps(fu.get("decision", {})), population, "mean", key, f4(fu[key]),
                        json.dumps(fu.get("decision", {})), rel(ff), "")

        # 7. Root cause
        rf = run_dir / "7_root_cause_results.json"
        if rf.exists():
            rc = json.loads(rf.read_text())
            for key in ("gain", "wins_both_weeks"):
                if key in rc:
                    add(date, prompt, f"{label} root cause", "root cause step",
                        json.dumps(rc.get("decision", {})), population, "mean", key, f4(rc[key]),
                        json.dumps(rc.get("decision", {})), rel(rf), "")

        # 8. Calibration
        cf = run_dir / "8_calibration_results.json"
        if cf.exists():
            c = json.loads(cf.read_text())
            dec_method = (c.get("decision") or {}).get("method", "")
            for cal in c.get("calibration", []):
                method = cal.get("method", cal.get("key", ""))
                for m in ("dev_brier", "test_brier"):
                    if m in cal and cal[m] is not None:
                        add(date, prompt, f"{label} calibration", f"calibration method: {method}",
                            method, population, "dev" if "dev" in m else "test", "brier", f4(cal[m]),
                            "chosen" if cal.get("key") == dec_method else "", rel(cf), "")

        # 9. Onset
        of = run_dir / "9_onset_results.json"
        if of.exists():
            o = json.loads(of.read_text())
            add(date, prompt, f"{label} onset", "onset features",
                json.dumps(o.get("decision", {})), population, "mean", "gain", f4(o.get("gain")),
                json.dumps(o.get("decision", {})), rel(of), "")
            for i, fa in enumerate(o.get("rows", [{}])[0].get("fold_aucs", o.get("rows", [{}])[0].get("folds", {}).get("auc", []))):
                pass  # fold data in rows if available

        # 10. Profile
        prf = run_dir / "10_profile_results.json"
        if prf.exists():
            p = json.loads(prf.read_text())
            add(date, prompt, f"{label} profile", "device profile",
                json.dumps(p.get("decision", {})), population, "mean", "gain", f4(p.get("gain")),
                json.dumps(p.get("decision", {})), rel(prf), "")

        # 11. Significance
        sf = run_dir / "11_significance_results.json"
        if sf.exists():
            s = json.loads(sf.read_text())
            if "pairs" in s:
                for pair in s["pairs"]:
                    add(date, prompt, f"{label} significance", f"{pair.get('a')} vs {pair.get('b')}",
                        f"p={pair.get('p_value')}", population, "test", "p_value",
                        f4(pair.get("p_value")), "", rel(sf), "")


# ── Add-on contests ──────────────────────────────────────────────────────────

ADDON_DIRS = [
    ("runs/2026-10-23_addons", "v5", "8 v5 addons", "2026-10-23", "store PCs + new + text"),
    ("runs/2026-10-23_v5.1_addons", "v5.1", "8d v5.1 addons", "2026-10-23", "store PCs only"),
    ("runs/2026-10-23_v6_addons", "v6", "11 v6 addons", "2026-10-23", "fleet population"),
]


def process_addons(adir, label, prompt, date, population):
    ad = ROOT / adir
    pf = ad / "progress.json"
    if not pf.exists():
        missing_sources.append(f"addon {adir}/progress.json")
        return
    d = json.loads(pf.read_text())
    for group, info in d.items():
        if not isinstance(info, dict) or "mean_gain" not in info:
            if group == "baseline" and "fold_aucs" in info:
                for i, fa in enumerate(info["fold_aucs"]):
                    add(date, prompt, f"{label} addons baseline", "baseline (no add-on)",
                        "", population, f"fold_{i+1}", "roc_auc", f4(fa), "", rel(pf), "")
            elif group == "combined" and isinstance(info, dict):
                for k in ("mean_gain_vs_risk", "mean_gain"):
                    if k in info:
                        add(date, prompt, f"{label} addons combined", "risk + PC-model rate",
                            "", population, "mean", k, f4(info[k]),
                            "kept" if info.get("kept") else "not kept", rel(pf), "")
            continue
        gains = info.get("gains", [])
        add(date, prompt, f"{label} addons", f"group: {group}",
            f"inputs={info.get('inputs')}", population, "mean", "mean_gain",
            f4(info["mean_gain"]),
            "kept" if info.get("kept") else "not kept", rel(pf), "")
        add(date, prompt, f"{label} addons", f"group: {group}",
            f"inputs={info.get('inputs')}", population, "mean", "better_weeks",
            str(info.get("better_weeks", "")), "", rel(pf), "")
        for i, g in enumerate(gains):
            add(date, prompt, f"{label} addons", f"group: {group}",
                f"inputs={info.get('inputs')}", population, f"fold_{i+1}", "gain",
                f4(g), "", rel(pf), "")
        # Per-fold AUCs
        for key in ("baseline_fold_aucs", "with_group_fold_aucs"):
            if key in info:
                for i, fa in enumerate(info[key]):
                    add(date, prompt, f"{label} addons", f"group: {group}",
                        key, population, f"fold_{i+1}", "roc_auc", f4(fa), "", rel(pf), "")


# ── Locked tests ──────────────────────────────────────────────────────────────

LOCKED_TESTS = [
    ("reports/v5/locked_test/2026-10-23/results.json", "v5", "8 v5 locked test", "2026-10-23", "store PCs + new + text"),
    ("reports/v5.1/locked_test/2026-10-23/results.json", "v5.1", "8d v5.1 locked test", "2026-10-23", "store PCs only"),
    ("reports/v5.3/locked_test/2026-10-23/results.json", "v5.3", "8e v5.3 locked test", "2026-10-23", "store PCs only"),
    ("reports/v6/locked_test/2026-10-23/results.json", "v6", "12 v6 locked test", "2026-10-23", "fleet population"),
]


def process_locked_test(path, label, prompt, date, population):
    d = j(path)
    if not d:
        missing_sources.append(f"locked test {path}")
        return
    for gname, gdata in d.get("groups", {}).items():
        for model in ("v6", "v5.3", "v4", "v5.3_same_rows", "v4_same_rows", "pc_model_baseline"):
            mdata = gdata.get(model, {})
            if not mdata or mdata.get("roc_auc") is None:
                continue
            add(date, prompt, f"{label} locked test", gname,
                model, population, gname, "roc_auc", f4(mdata["roc_auc"]), "", rel(path), "")
            if mdata.get("ci_low") is not None:
                add(date, prompt, f"{label} locked test", gname,
                    model, population, gname, "ci_low", f4(mdata["ci_low"]), "", rel(path), "")
                add(date, prompt, f"{label} locked test", gname,
                    model, population, gname, "ci_high", f4(mdata["ci_high"]), "", rel(path), "")
            if mdata.get("n") is not None:
                add(date, prompt, f"{label} locked test", gname,
                    model, population, gname, "n", str(mdata["n"]), "", rel(path), "")
        # DeLong p-values
        for dk in [k for k in gdata if k.startswith("delong_")]:
            dv = gdata[dk]
            if isinstance(dv, dict) and dv.get("p_value") is not None:
                add(date, prompt, f"{label} locked test", gname,
                    dk, population, gname, "p_value", f4(dv["p_value"]), "", rel(path), "")


# ── v4 reports ────────────────────────────────────────────────────────────────

def process_v4_reports():
    # Backtest
    bt = j("reports/v4/results/backtest.json")
    if bt:
        for wk, v in bt.get("weeks", {}).items():
            if isinstance(v, dict):
                for m in ("roc_auc", "ap", "precision_at_50", "precision_at_10"):
                    if m in v:
                        add("2026-10-12", "4 v4 backtest", "backtest", "v4 model on weekly folds",
                            "v4 frozen", "store PCs", wk, m, f4(v[m]), "", "reports/v4/results/backtest.json", "")

    # D10/D11 negatives
    dd = j("reports/v4/results/d10_d11_negatives.json")
    if dd:
        for k, v in dd.items():
            if isinstance(v, dict):
                for m, val in v.items():
                    add("2026-10-10", "3 d10 d11", f"D10/D11: {k}", k, "", "store PCs", "", m, f4(val) if isinstance(val, float) else str(val),
                        "", "reports/v4/results/d10_d11_negatives.json", "")

    # Fleet new weeks
    fn = j("reports/v4/results/fleet_new_weeks.json")
    if fn:
        for wk, v in fn.get("weeks", {}).items() if isinstance(fn, dict) and "weeks" in fn else []:
            if isinstance(v, dict):
                for m in ("roc_auc", "ap"):
                    if m in v:
                        add("2026-10-11", "3 fleet new weeks", "frozen model on new weeks", "13 Sep frozen model",
                            "", "store PCs", wk, m, f4(v[m]), "", "reports/v4/results/fleet_new_weeks.json", "")

    # Issue types
    it = j("reports/v4/results/issue_type.json")
    if it:
        for itype, v in it.items() if isinstance(it, dict) else []:
            if isinstance(v, dict):
                for m in ("roc_auc", "count"):
                    if m in v:
                        add("2026-10-12", "4 issue types", "issue type AUC", itype,
                            "", "store PCs", "", m, f4(v[m]) if isinstance(v[m], float) else str(v[m]),
                            "", "reports/v4/results/issue_type.json", "")

    # Sensitivity with fixed settings
    ss = j("reports/v4/results/sensitivity_fixed_settings.json")
    if ss:
        if isinstance(ss, list):
            for s in ss:
                if isinstance(s, dict):
                    add("2026-10-12", "4 sensitivity", "sensitivity fixed settings",
                        s.get("what", ""), s.get("setting", ""), "store PCs", s.get("fold", ""),
                        "roc_auc", f4(s.get("roc_auc")), "", "reports/v4/results/sensitivity_fixed_settings.json", "")
        elif isinstance(ss, dict):
            for k, v in ss.items():
                if isinstance(v, dict):
                    for m in ("roc_auc", "gain"):
                        if m in v:
                            add("2026-10-12", "4 sensitivity", "sensitivity fixed settings",
                                k, str(v.get("setting", "")), "store PCs", "", m, f4(v[m]),
                                "", "reports/v4/results/sensitivity_fixed_settings.json", "")


# ── v5 studies ────────────────────────────────────────────────────────────────

def process_v5_studies():
    # Pull artifacts (8b)
    pa = j("reports/v5/pull_artifacts.json")
    if pa:
        if isinstance(pa, dict):
            for k, v in pa.items():
                if isinstance(v, dict):
                    for m in ("roc_auc", "pull_check", "n", "positives"):
                        if m in v:
                            add("2026-10-23", "8b pull artifacts", "v5 on store PCs vs all", k,
                                "", "store PCs", "", m, f4(v[m]) if isinstance(v[m], float) else str(v[m]),
                                "build v5.1", "reports/v5/pull_artifacts.json", "")

    # Model age (8b)
    ma = j("reports/v5/model_age/results.json")
    if ma:
        if isinstance(ma, dict):
            for k, v in ma.items():
                if isinstance(v, dict) and "roc_auc" in v:
                    add("2026-10-23", "8b model age", "model age", k,
                        "", "store PCs + new + text", k, "roc_auc", f4(v["roc_auc"]),
                        "no decay", "reports/v5/model_age/results.json", "")
                elif isinstance(v, (int, float)):
                    add("2026-10-23", "8b model age", "model age", k,
                        "", "store PCs + new + text", "", k, f4(v) if isinstance(v, float) else str(v),
                        "no decay", "reports/v5/model_age/results.json", "")

    # v5.1 serving decision
    sd = j("reports/v5.1/serving_decision.json")
    if sd:
        for k, v in sd.items():
            if isinstance(v, (int, float)):
                add("2026-10-23", "8d v5.1 serving", "v5.1 vs v4 on clean folds", k,
                    "", "store PCs only", "", k, f4(v) if isinstance(v, float) else str(v),
                    "serve v5.1", "reports/v5.1/serving_decision.json", "")

    # Short history (8d)
    sh = j("reports/v5.1/short_history.json")
    if sh:
        if isinstance(sh, dict):
            for k, v in sh.items():
                if isinstance(v, dict):
                    for m in ("roc_auc", "mean_score", "examples", "above_threshold_share"):
                        if m in v:
                            add("2026-10-23", "8d short history", f"short history: {k}", k,
                                "", "store PCs only", "", m, f4(v[m]) if isinstance(v[m], float) else str(v[m]),
                                "keep", "reports/v5.1/short_history.json", "")

    # v5.2 (8d)
    v52 = j("reports/v5.1/v5.2.json")
    if v52:
        for k, v in v52.items():
            if isinstance(v, (int, float)):
                add("2026-10-23", "8d v5.2", "v5.2 not kept", k,
                    "", "store PCs + new + text", "", k, f4(v) if isinstance(v, float) else str(v),
                    "not kept", "reports/v5.1/v5.2.json", "")

    # Duplicate threshold (8d)
    dt = j("reports/v5.1/ticket_side/duplicate_threshold_no_templates.json")
    if dt:
        if isinstance(dt, dict):
            for k, v in dt.items():
                if isinstance(v, dict):
                    for m in ("f1", "precision", "recall"):
                        if m in v:
                            add("2026-10-23", "8d duplicate threshold", "duplicate threshold no templates",
                                k, k, "store PCs only", "", m, f4(v[m]) if isinstance(v[m], float) else str(v[m]),
                                "keep 0.80", "reports/v5.1/ticket_side/duplicate_threshold_no_templates.json", "")

    # v5.3 windows (8e)
    w53 = j("reports/v5.3/windows.json")
    if w53:
        if isinstance(w53, dict):
            for k, v in w53.items():
                if isinstance(v, dict):
                    for m in ("cv_auc", "fold_aucs"):
                        if m in v and m != "fold_aucs":
                            add("2026-10-23", "8e v5.3 windows", "v5.3 window contest", k,
                                k, "store PCs only", "mean", m, f4(v[m]) if isinstance(v[m], float) else str(v[m]),
                                "", "reports/v5.3/windows.json", "")
                elif isinstance(v, list):
                    for entry in v:
                        if isinstance(entry, dict) and "cv_auc" in entry:
                            setting = f"{entry.get('algorithm', '')} {entry.get('lookback', '')}/{entry.get('min_coverage', '')}"
                            add("2026-10-23", "8e v5.3 windows", "v5.3 window contest", setting,
                                setting, "store PCs only", "mean", "cv_auc", f4(entry["cv_auc"]),
                                "", "reports/v5.3/windows.json", "")

    # Pull check (8e)
    pc = j("reports/v5.3/pull_check.json")
    if pc:
        for k, v in pc.items():
            if isinstance(v, (int, float)):
                add("2026-10-23", "8e v5.3 pull check", "pull check", k,
                    "", "store PCs only", "", k, f4(v) if isinstance(v, float) else str(v),
                    "", "reports/v5.3/pull_check.json", "")

    # Within-pull folds (8e)
    wf = j("reports/v5.3/within_pull_folds.json")
    if wf:
        if isinstance(wf, dict):
            for pull, data in wf.items():
                if isinstance(data, dict):
                    for model, val in data.items():
                        if isinstance(val, (int, float)):
                            add("2026-10-23", "8e within-pull folds", f"within pull: {pull}",
                                model, pull, "store PCs only", pull, "roc_auc" if isinstance(val, float) else model,
                                f4(val) if isinstance(val, float) else str(val),
                                "indicative", "reports/v5.3/within_pull_folds.json", "")

    # Unused columns (8e)
    uc = j("reports/v5.3/addon_unused_columns.json")
    if uc:
        for k, v in uc.items():
            if isinstance(v, (int, float)):
                add("2026-10-23", "8e unused columns", "country/role/domain as a group",
                    k, "", "store PCs only", "", k, f4(v) if isinstance(v, float) else str(v),
                    "not kept", "reports/v5.3/addon_unused_columns.json", "")

    # Drop collection readings (8e)
    dr = j("reports/v5.3/drop_collection_readings.json")
    if dr:
        for k, v in dr.items():
            if isinstance(v, (int, float)):
                add("2026-10-23", "8e drop collection readings", "drop cpu_queue and mem_pressure",
                    k, "", "store PCs only", "", k, f4(v) if isinstance(v, float) else str(v),
                    "readings stay", "reports/v5.3/drop_collection_readings.json", "")


# ── v6 studies (Prompt 12) ────────────────────────────────────────────────────

def process_v6_studies():
    # Failure types
    t = j("reports/v6/studies/types.json")
    if t:
        for itype, v in t.get("types", {}).items():
            if isinstance(v, dict) and "mean" in v:
                add("2026-10-23", "12 failure types", f"type AUC: {itype}", itype,
                    "", "fleet population", "mean", "roc_auc", f4(v["mean"]),
                    "", "reports/v6/studies/types.json", "")
                if "cases_validation" in v:
                    add("2026-10-23", "12 failure types", f"type AUC: {itype}", itype,
                        "", "fleet population", "", "cases", str(v["cases_validation"]),
                        "", "reports/v6/studies/types.json", "")
        for k in ("visible_only_model", "standard_model"):
            m = t.get(k, {})
            if "mean_all" in m:
                add("2026-10-23", "12 failure types", k, k,
                    "", "fleet population", "mean", "roc_auc", f4(m["mean_all"]),
                    "no separate model", "reports/v6/studies/types.json", "")

    # Own-normal z-scores
    on = j("reports/v6/studies/own_normal.json")
    if on:
        add("2026-10-23", "12 own-normal", "z-scores of last 3 days", "own-normal z-scores",
            "", "fleet population", "mean", "mean_gain", f4(on.get("mean_gain")),
            "not kept", "reports/v6/studies/own_normal.json", "")
        for i, g in enumerate(on.get("gains", [])):
            add("2026-10-23", "12 own-normal", "z-scores of last 3 days", "own-normal z-scores",
                "", "fleet population", f"fold_{i+1}", "gain", f4(g),
                "", "reports/v6/studies/own_normal.json", "")

    # PC-model rate
    mr = j("reports/v6/studies/model_rate.json")
    if mr:
        add("2026-10-23", "12 PC-model rate", "hardware model rate as input", "PC-model rate",
            "", "fleet population", "mean", "mean_gain", f4(mr.get("mean_gain")),
            "not kept", "reports/v6/studies/model_rate.json", "")
        for i, g in enumerate(mr.get("gains", [])):
            add("2026-10-23", "12 PC-model rate", "hardware model rate as input", "PC-model rate",
                "", "fleet population", f"fold_{i+1}", "gain", f4(g),
                "", "reports/v6/studies/model_rate.json", "")

    # Survival analysis
    sv = j("reports/v6/studies/survival.json")
    if sv:
        for fold in sv.get("folds", []):
            wk = fold.get("validation_week", "")
            for m in ("cox", "random_survival_forest", "classifier_risk"):
                if m in fold:
                    add("2026-10-23", "12 survival", f"survival: {m}", m,
                        "", "fleet population", wk, "concordance", f4(fold[m]),
                        "no survival model", "reports/v6/studies/survival.json", "")
        for m in ("mean_cox", "mean_random_survival_forest", "mean_classifier_risk"):
            if m in sv:
                add("2026-10-23", "12 survival", f"survival: {m}", m.replace("mean_", ""),
                    "", "fleet population", "mean", "concordance", f4(sv[m]),
                    "no survival model", "reports/v6/studies/survival.json", "")

    # List design
    ld = j("reports/v6/studies/list_design.json")
    if ld:
        for design in ld.get("designs", []):
            if isinstance(design, dict):
                key = f"{design.get('cadence', '')} {design.get('size', '')} {design.get('horizon', '')}d"
                for m in ("precision", "lift", "recall", "false_alarms_per_day", "median_warning_days"):
                    if m in design:
                        add("2026-10-23", "12 list design", f"list design: {key}", key,
                            "", "fleet population", "mean", m, f4(design[m]) if isinstance(design[m], float) else str(design[m]),
                            "chosen" if design == ld.get("chosen") else "", "reports/v6/studies/list_design.json", "")

    # Baselines on folds
    bl = j("reports/v6/baselines_folds.json")
    if bl:
        for k, v in bl.items():
            if isinstance(v, dict) and "mean" in v:
                add("2026-10-23", "11 v6 baselines", f"baseline: {k}", k,
                    "", "fleet population", "mean", "roc_auc", f4(v["mean"]),
                    "", "reports/v6/baselines_folds.json", "")

    # Test list design
    tl = j("reports/v6/test_list_design.json")
    if tl:
        for period, v in tl.get("summary", {}).items():
            if isinstance(v, dict):
                v6d = v.get("v6", {})
                for m in ("hits", "precision", "lift"):
                    if m in v6d:
                        add("2026-10-23", "12 test list design", f"test list: {period}",
                            "v6", "", "fleet population", period, m,
                            f4(v6d[m]) if isinstance(v6d[m], float) else str(v6d[m]),
                            "", "reports/v6/test_list_design.json", "")

    # Reproduction
    rp = j("reports/v6/reproduction.json")
    if rp:
        add("2026-10-23", "12 reproduction", "v6r reproduction",
            f"examples identical: {rp.get('examples', {}).get('in_both', 0)}", "", "fleet population", "",
            "max_input_diff", str(rp.get("examples", {}).get("max_abs_input_difference", "")),
            "reproducible", "reports/v6/reproduction.json", "")
        add("2026-10-23", "12 reproduction", "v6r reproduction",
            "best fold-mean difference", "", "fleet population", "",
            "fold_mean_diff", f4(rp.get("tuning", {}).get("best_cv_auc_max_difference")),
            "reproducible", "reports/v6/reproduction.json", "")

    # Fleet tiers
    ft = j("reports/v6/fleet_tiers.json")
    if ft:
        for fold in ft.get("per_fold", []):
            wk = fold.get("week", "")
            for m in ("High_threshold", "Elevated_threshold", "High_device_health_in_list", "Elevated_device_health_in_list"):
                if m in fold:
                    add("2026-10-23", "11 fleet tiers", f"fleet tier: {wk}", m,
                        "", "fleet population", wk, m, f4(fold[m]) if isinstance(fold[m], float) else str(fold[m]),
                        "", "reports/v6/fleet_tiers.json", "")

    # Locked test by pull history
    bp = j("reports/v6/locked_test_by_pull_history.json")
    if bp:
        if isinstance(bp, dict):
            for k, v in bp.items():
                if isinstance(v, dict):
                    for m in ("roc_auc", "n", "positives"):
                        if m in v:
                            add("2026-10-23", "12 locked test by pull", k, k,
                                "", "fleet population", k, m,
                                f4(v[m]) if isinstance(v[m], float) else str(v[m]),
                                "", "reports/v6/locked_test_by_pull_history.json", "")


# ── v6 population ────────────────────────────────────────────────────────────

def process_v6_population():
    pop = j("reports/v6/population.json")
    if not pop:
        return
    p = pop.get("population", {})
    add("2026-10-23", "11 v6 population", "population", "PCs in population",
        "", "fleet population", "", "pcs", str(p.get("in_population", "")),
        "", "reports/v6/population.json", "")
    add("2026-10-23", "11 v6 population", "population", "PCs in download",
        "", "fleet population", "", "pcs", str(p.get("pcs_in_download_W31_W39", "")),
        "", "reports/v6/population.json", "")
    # Pull check
    pc = pop.get("pull_check_store_vs_rest", {})
    if pc.get("roc_auc_out_of_fold"):
        add("2026-10-23", "11 v6 pull check", "store vs rest", "pull check",
            "", "fleet population", "", "roc_auc", f4(pc["roc_auc_out_of_fold"]),
            "", "reports/v6/population.json", "")
    # Per-week examples
    for wk in pop.get("per_week", []):
        add("2026-10-23", "11 v6 examples", "examples per week", wk.get("week", ""),
            "", "fleet population", wk.get("week", ""), "examples", str(int(wk.get("examples", 0))),
            "", "reports/v6/population.json", "")
        add("2026-10-23", "11 v6 examples", "examples per week", wk.get("week", ""),
            "", "fleet population", wk.get("week", ""), "device_health", str(int(wk.get("device_health", 0))),
            "", "reports/v6/population.json", "")


# ── Label check (Prompt 7) ───────────────────────────────────────────────────

def process_label_check():
    lc = ROOT / "runs" / "2026-10-15_label_check"
    dec = lc / "DECISION.md"
    if dec.exists():
        add("2026-10-22", "7 label check", "label check decision", "v5 = v4 with store-device removal",
            "", "store PCs", "", "decision", "v5 adopted",
            "v5 = v4 + store-device removal", "runs/2026-10-15_label_check/DECISION.md", "")


# ── v5/v5.1/v5.3/v6 ticket side ──────────────────────────────────────────────

def process_ticket_side():
    for ver, prompt in [("v5", "8 v5"), ("v5.3", "8e v5.3"), ("v6", "12 v6")]:
        ts = j(f"reports/{ver}/ticket_side/results.json")
        if ts and isinstance(ts, dict):
            for k, v in ts.items():
                if isinstance(v, dict):
                    for m in ("f1", "precision", "recall", "accuracy"):
                        if m in v:
                            add("2026-10-23", f"{prompt} ticket side", f"{ver} ticket side", k,
                                "", "store PCs" if ver != "v6" else "fleet population", "", m,
                                f4(v[m]) if isinstance(v[m], float) else str(v[m]),
                                "", f"reports/{ver}/ticket_side/results.json", "")

    # Duplicate threshold (v5)
    dt = j("reports/v5/ticket_side/duplicate_threshold.json")
    if dt and isinstance(dt, dict):
        for k, v in dt.items():
            if isinstance(v, dict):
                for m in ("f1", "precision", "recall"):
                    if m in v:
                        add("2026-10-23", "8 v5 duplicate threshold", "duplicate threshold", k,
                            k, "store PCs", "", m, f4(v[m]) if isinstance(v[m], float) else str(v[m]),
                            "keep 0.80", "reports/v5/ticket_side/duplicate_threshold.json", "")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("Backfilling all_results.csv...")

    # Read existing rows to avoid duplicates
    existing = set()
    if OUT.exists():
        with open(OUT) as f:
            reader = csv.DictReader(f)
            for r in reader:
                # Use a tuple of key fields for dedup
                existing.add((r.get("prompt", ""), r.get("study", ""), r.get("setting_and_value", ""),
                              r.get("fold_or_week", ""), r.get("metric", ""), r.get("score", "")))
    print(f"Existing rows: {len(existing)}")

    # Process all sources
    for tdir, (label, prompt, date, pop) in TUNING_DIRS.items():
        print(f"  Processing tuning: {tdir} ({label})...")
        process_tuning_dir(tdir, label, prompt, date, pop)

    for adir, label, prompt, date, pop in ADDON_DIRS:
        print(f"  Processing addons: {adir} ({label})...")
        process_addons(adir, label, prompt, date, pop)

    for path, label, prompt, date, pop in LOCKED_TESTS:
        print(f"  Processing locked test: {path} ({label})...")
        process_locked_test(path, label, prompt, date, pop)

    print("  Processing v4 reports...")
    process_v4_reports()

    print("  Processing v5 studies...")
    process_v5_studies()

    print("  Processing v6 studies...")
    process_v6_studies()

    print("  Processing v6 population...")
    process_v6_population()

    print("  Processing label check...")
    process_label_check()

    print("  Processing ticket side...")
    process_ticket_side()

    # Filter out duplicates
    new_rows = []
    for r in rows:
        key = (r["prompt"], r["study"], r["setting_and_value"],
               r["fold_or_week"], r["metric"], r["score"])
        if key not in existing:
            new_rows.append(r)
            existing.add(key)

    print(f"\nTotal new rows: {len(new_rows)} (from {len(rows)} collected, {len(rows) - len(new_rows)} duplicates skipped)")

    if missing_sources:
        print(f"\nSources whose numbers could not be found ({len(missing_sources)}):")
        for s in missing_sources:
            print(f"  - {s}")

    # Append to CSV
    write_header = not OUT.exists() or OUT.stat().st_size == 0
    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        if write_header:
            w.writeheader()
        for r in new_rows:
            w.writerow(r)

    print(f"\nAppended {len(new_rows)} rows to {OUT.relative_to(ROOT)}")
    total = len(existing)
    print(f"Total rows now: {total}")


if __name__ == "__main__":
    main()
