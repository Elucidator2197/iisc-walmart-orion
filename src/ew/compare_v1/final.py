"""The comparison tables of the classifier and detector parts of compare_v1 (validation W32-W36), written to reports/compare_v1/.

For each part (classifiers in the direct architecture, classifiers as the mixed fusion, detectors) the algorithms with their CHOSEN setting (chosen on the training weeks only) and the built choice of the steps
16-19 (direct: XGBoost A4; mixed and detectors: mixed_v2 F3, robust z-score) are put through the measures of ew.compare_v1.maint: naming top 3 / top 1 (tickets, hours), right fix and right team of the built
knowledge graph, the fleet list at 1% and 5% (tickets, hours, days of warning), ROC-AUC and average precision per issue, fit time; and paired differences (naming, early warning, right fix, ROC-AUC) between the
algorithms and the built choice and between every two algorithms. The final setup of a part = the algorithm with the most validation tickets named correctly in the top 3, ties by hours.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.compare_v1 import clf as CL
from ew.compare_v1 import det as DT_
from ew.compare_v1 import maint as MT
from ew.compare_v1 import search as SR
from ew.compare_v1 import settings as S
from ew.direct import registry as RG
from ew.mixed import report as MXR


def built_arrays(experiment: str) -> Tuple[np.ndarray, np.ndarray]:
    """(raw, calibrated) validation scores of a registered run; the isotonic functions are fitted on the out-of-fold training scores of W28-W31 as in the pipelines."""
    r = MXR.latest_run(experiment)
    d = RG.runs_root() / r["run_id"]
    sv, so = pd.read_parquet(d / "scores_validation.parquet"), pd.read_parquet(d / "scores_oof.parquet")
    raw = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
    oof = so[[f"oof_{i}" for i in range(S.K)]].to_numpy(float)
    cals = MT.calibrate(oof, so)
    return raw, MT.apply_cal(cals, raw)


def chosen_classifier(arch: str, algo: str) -> Optional[Dict[str, Any]]:
    store = SR.Store("clf", arch, algo)
    recs = [store.get(f.stem) for f in sorted(store.dir.glob("*.json"))]
    if not recs:
        return None
    best = max(recs, key=lambda r: (r["cv"]["cv_top3_tickets"], r["cv"]["cv_top1_tickets"], r["cv"]["cv_roc_auc_mean"], -r["setting_index"]))
    best["_key"] = f"{best['setting_index']}_{SR.tag(best['setting'])}"
    best["_n_done"] = len(recs)
    return best


def table_rows(prefix: str, recs: List[Dict[str, Any]], chosen_key: str, cv: bool) -> List[Dict[str, Any]]:
    out = []
    for r in recs:
        h = r["validation_not_used_for_choosing"]
        row = {"algorithm": r["algorithm"], "setting_index": r["setting_index"], "setting": str(r["setting"]), "chosen_by_training_weeks": f"{r['setting_index']}_{SR.tag(r['setting'])}" == chosen_key,
               "validation_top3_tickets": h["top3_tickets"], "validation_top3_hours": h["top3_hours"], "validation_top1_tickets": h["top1_tickets"], "validation_alerts_1pct_tickets": h["alerts_1pct_tickets"],
               "validation_alerts_5pct_tickets": h["alerts_5pct_tickets"], "validation_roc_auc_mean": h["roc_auc_mean"], "note": "validation not used for choosing"}
        if cv:
            row.update({"cv_fold1": r["cv"]["fold_top3_tickets"][0], "cv_fold2": r["cv"]["fold_top3_tickets"][1], "cv_fold3": r["cv"]["fold_top3_tickets"][2], "cv_fold4": r["cv"]["fold_top3_tickets"][3],
                        "cv_fold5": r["cv"]["fold_top3_tickets"][4], "cv_top3_tickets": r["cv"]["cv_top3_tickets"], "cv_top1_tickets": r["cv"]["cv_top1_tickets"], "cv_roc_auc_mean": r["cv"]["cv_roc_auc_mean"],
                        "final_fit_seconds": r["fit_seconds_final_models"], "cv_fit_seconds": r["cv_fit_seconds"]})
        else:
            row.update({"stability_spearman": r["stability_spearman"], "final_fit_seconds": r["detector_fit_and_score_seconds"], "cv_fit_seconds": r["cv_seconds"], "fusion_seconds": r["fusion_seconds"]})
        out.append(row)
    return out


def compare(part: str, cands: Dict[str, Tuple[np.ndarray, np.ndarray, float, str]], built: Tuple[str, np.ndarray, np.ndarray], M: MT.Measures, log=S.log) -> Dict[str, pd.DataFrame]:
    """cands: name -> (raw, cal, fit seconds, setting text). Returns the tables of one part."""
    od = S.report_dir()
    names = list(cands) + [built[0]]
    arr = {n: (v[0], v[1]) for n, v in cands.items()}
    arr[built[0]] = (built[1], built[2])
    fulls = {}
    t0 = time.time()
    for n in names:
        fulls[n] = M.full(n, arr[n][0], arr[n][1])
    main, ra, ew = [], [], []
    for n in names:
        f = fulls[n]
        nm = f["naming"]
        nm = nm[(nm["scope"] == "all tickets") & (nm["issue"] == "TOTAL")]
        g = lambda grp: nm[nm["group"] == grp].iloc[0]
        e = f["early_warning"]
        e1, e5 = e[e["flag_share_pct"] == 1.0].iloc[0], e[e["flag_share_pct"] == 5.0].iloc[0]
        r = f["roc_ap"]
        row = {"algorithm": n, "chosen_setting": cands[n][3] if n in cands else "built choice", "scorable_tickets": int(g("scorable")["tickets"]), "top3_tickets": g("top3")["tickets"], "top3_lo": g("top3")["tickets_lo"], "top3_hi": g("top3")["tickets_hi"],
               "top3_hours": g("top3")["hours"], "top3_hours_lo": g("top3")["hours_lo"], "top3_hours_hi": g("top3")["hours_hi"], "top1_tickets": g("top1")["tickets"], "top1_lo": g("top1")["tickets_lo"], "top1_hi": g("top1")["tickets_hi"],
               "top1_hours": g("top1")["hours"], "top1_hours_lo": g("top1")["hours_lo"], "top1_hours_hi": g("top1")["hours_hi"],
               "alerts_1pct_tickets": e1["tickets_caught"], "alerts_1pct_lo": e1["tickets_caught_lo"], "alerts_1pct_hi": e1["tickets_caught_hi"], "alerts_1pct_hours": e1["hours_caught"], "alerts_1pct_median_days_of_warning": e1["median_warning_days"],
               "alerts_5pct_tickets": e5["tickets_caught"], "alerts_5pct_lo": e5["tickets_caught_lo"], "alerts_5pct_hi": e5["tickets_caught_hi"], "alerts_5pct_hours": e5["hours_caught"], "alerts_5pct_median_days_of_warning": e5["median_warning_days"],
               "roc_auc_mean": float(r["roc_auc"].mean()), "average_precision_mean": float(r["average_precision"].mean()), "fit_seconds": cands[n][2] if n in cands else np.nan}
        rf = f["right_fix"]
        for _, x in rf.iterrows():
            for lab in ("named3_right3", "named3_right1", "named1_right3"):
                row[f"{x['target']}_{lab}_tickets"] = x[f"{lab}_tickets"]
                row[f"{x['target']}_{lab}_tickets_lo"] = x[f"{lab}_tickets_lo"]
                row[f"{x['target']}_{lab}_tickets_hi"] = x[f"{lab}_tickets_hi"]
                row[f"{x['target']}_{lab}_hours"] = x[f"{lab}_hours"]
        main.append(row)
        rr = r.copy()
        rr.insert(0, "algorithm", n)
        ra.append(rr)
        ee = e.copy()
        ee.insert(0, "algorithm", n)
        ew.append(ee)
    out = {"main": pd.DataFrame(main), "roc_ap": pd.concat(ra, ignore_index=True), "early_warning": pd.concat(ew, ignore_index=True),
           "naming": pd.concat([fulls[n]["naming"].assign(algorithm=n) for n in names], ignore_index=True)}
    # paired against the built choice and between every two algorithms
    pv, pall, pw, pr, pa = [], [], [], [], []
    for n in cands:
        p = M.paired(n, arr[n][1], built[0], built[2])
        pv.append(p["naming"].assign(algorithm=n))
        pw.append(p["early_warning"].assign(algorithm=n))
        if "right_fix" in p:
            pr.append(p["right_fix"].assign(algorithm=n))
        pa.append(M.auc_paired(arr[n][0], built[1], f"{n} minus {built[0]}").assign(algorithm=n))
    out["paired_naming_vs_built"] = pd.concat(pv, ignore_index=True)
    out["paired_early_warning_vs_built"] = pd.concat(pw, ignore_index=True)
    out["paired_right_fix_vs_built"] = pd.concat(pr, ignore_index=True) if pr else pd.DataFrame()
    out["paired_roc_auc_vs_built"] = pd.concat(pa, ignore_index=True)
    keys = list(cands)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            p = M.paired(a, arr[a][1], b, arr[b][1])
            t = p["naming"]
            t = t[(t["scope"] == "all tickets") & (t["issue"] == "TOTAL")]
            for _, x in t.iterrows():
                pall.append({"a": a, "b": b, "group": x["group"], "measure": x["measure"], "a_minus_b": x["a_minus_b"], "lo": x["lo"], "hi": x["hi"]})
            for _, x in p["early_warning"].iterrows():
                pall.append({"a": a, "b": b, "group": f"alerts {x['flag_share_pct']:g}%", "measure": x["measure"], "a_minus_b": x["difference"], "lo": x["lo"], "hi": x["hi"]})
    out["paired_all_pairs"] = pd.DataFrame(pall)
    log(f"{part}: tables for {len(names)} algorithms in {time.time() - t0:.0f} s")
    return out


def final_pick(main: pd.DataFrame, built: str) -> str:
    m = main[main["algorithm"] != built]
    m = m.sort_values(["top3_tickets", "top3_hours"], ascending=False)
    return str(m.iloc[0]["algorithm"])


def run_classifiers(log=S.log) -> None:
    od = S.report_dir()
    M = MT.Measures()
    picks = {}
    for arch, built_exp in (("direct", "direct_v1_A4"), ("mixed", "mixed_v2_F3")):
        cands, cv_rows, val_rows = {}, [], []
        for algo in CL.ORDER:
            if algo == "SEQ" and arch == "mixed":
                continue
            ch = chosen_classifier(arch, algo)
            if ch is None:
                continue
            store = SR.Store("clf", arch, algo)
            recs = [store.get(f.stem) for f in sorted(store.dir.glob("*.json"))]
            rows = table_rows(algo, recs, ch["_key"], True)
            cv_rows += rows
            d = CL.cdir(arch, algo, ch["_key"])
            raw, cal = np.load(d / "valid_raw.npy").astype(float), np.load(d / "valid_cal.npy").astype(float)
            cands[CL.NAMES[algo]] = (raw, cal, ch["fit_seconds_final_models"], str(ch["setting"]))
        braw, bcal = built_arrays(built_exp)
        out = compare(f"classifiers {arch}", cands, (f"built choice: {built_exp}", braw, bcal), M, log)
        pd.DataFrame(cv_rows).to_csv(od / f"clf_{arch}_settings_cv_and_validation.csv", index=False)
        for k, v in out.items():
            v.to_csv(od / f"clf_{arch}_{k}.csv", index=False)
        picks[arch] = final_pick(out["main"], f"built choice: {built_exp}")
    json.dump(picks, open(od / "clf_final_picks.json", "w"), indent=1)


def run_detectors(log=S.log) -> None:
    od = S.report_dir()
    M = MT.Measures()
    cands, rows = {}, []
    for algo in DT_.ORDER:
        store = SR.Store("det", algo)
        recs = [store.get(f.stem) for f in sorted(store.dir.glob("*.json"))]
        if not recs:
            continue
        ch = DT_.chosen(algo)
        key = f"{ch['setting_index']}_{SR.tag(ch['setting']) if ch['setting'] else 'default'}"
        rows += table_rows(algo, recs, key, False)
        d = DT_.ddir("settings", algo, key)
        cands[DT_.NAMES[algo]] = (np.load(d / "valid_raw.npy").astype(float), np.load(d / "valid_cal.npy").astype(float), ch["detector_fit_and_score_seconds"] + ch["fusion_seconds"], str(ch["setting"]))
    braw, bcal = built_arrays("mixed_v2_F3")
    out = compare("detectors", cands, ("built choice: mixed_v2 F3", braw, bcal), M, log)
    pd.DataFrame(rows).to_csv(od / "det_settings_stability_and_validation.csv", index=False)
    for k, v in out.items():
        v.to_csv(od / f"det_{k}.csv", index=False)
    json.dump({"detectors": final_pick(out["main"], "built choice: mixed_v2 F3")}, open(od / "det_final_pick.json", "w"), indent=1)
