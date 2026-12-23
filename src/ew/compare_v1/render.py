"""`python -m ew.compare_v1 tables`: the classifier and detector comparison tables (ew.compare_v1.final), the ALGORITHMS record (records), the final setup of every part, and reports/compare_v1/tables.md
(every comparison table of the three parts in one file, compact; the full CSVs are beside it). Resumable and light: it reads the saved scores, nothing is refitted."""

from __future__ import annotations

import json
from typing import List, Optional

import numpy as np
import pandas as pd

from ew.compare_v1 import clf as CL
from ew.compare_v1 import det as DT_
from ew.compare_v1 import final as FN
from ew.compare_v1 import kg as K
from ew.compare_v1 import records as RC
from ew.compare_v1 import search as SR
from ew.compare_v1 import settings as S


def fmt(x) -> str:
    if isinstance(x, (float, np.floating)):
        if np.isnan(x):
            return ""
        if abs(x) >= 1000:
            return f"{x:,.0f}"
        if abs(x) >= 100:
            return f"{x:.0f}"
        return f"{x:.3f}" if abs(x) < 10 else f"{x:.1f}"
    if isinstance(x, (int, np.integer)):
        return f"{x:,}"
    return str(x).replace("|", "/")


def md(df: pd.DataFrame, cols: Optional[List[str]] = None) -> str:
    if df is None or len(df) == 0:
        return "(empty)\n"
    cols = [c for c in (cols or list(df.columns)) if c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df[cols].iterrows():
        lines.append("| " + " | ".join(fmt(r[c]) for c in cols) + " |")
    return "\n".join(lines) + "\n"


def rd(name: str) -> Optional[pd.DataFrame]:
    p = S.report_dir() / name
    return pd.read_csv(p, keep_default_na=False, na_values=[""]) if p.exists() else None


def ci(df: pd.DataFrame, v: str, lo: str, hi: str, out: str) -> pd.DataFrame:
    df = df.copy()
    df[out] = [f"{fmt(a)} [{fmt(b)}, {fmt(c)}]" for a, b, c in zip(df[v], df[lo], df[hi])]
    return df


def main_compact(m: pd.DataFrame) -> pd.DataFrame:
    m = m.copy()
    m = ci(m, "top3_tickets", "top3_lo", "top3_hi", "named top 3 (tickets)")
    m = ci(m, "top1_tickets", "top1_lo", "top1_hi", "named top 1 (tickets)")
    m["top3 hours"] = m["top3_hours"]
    m["top1 hours"] = m["top1_hours"]
    for p in (1, 5):
        m = ci(m, f"alerts_{p}pct_tickets", f"alerts_{p}pct_lo", f"alerts_{p}pct_hi", f"alerts {p}% tickets")
        m[f"alerts {p}% hours"] = m[f"alerts_{p}pct_hours"]
        m[f"alerts {p}% days of warning"] = m[f"alerts_{p}pct_median_days_of_warning"]
    m["ROC-AUC"] = m["roc_auc_mean"]
    m["avg precision"] = m["average_precision_mean"]
    m["fit s"] = m["fit_seconds"]
    return m


def right_fix_compact(m: pd.DataFrame) -> pd.DataFrame:
    cols = ["algorithm"] + [c for c in m.columns if c.endswith("_tickets") and ("named3_right3" in c or "named3_right1" in c or "named1_right3" in c) and not c.endswith("_lo_tickets")]
    cols += [c for c in m.columns if c.endswith("_hours") and "named3_right3" in c]
    return m[[c for c in cols if c in m.columns]]


def kg_pick(log=S.log) -> dict:
    e = rd("kg_b_end_to_end.csv")
    out = {}
    if e is None:
        return out
    for tgt in K.KINDS:
        s = e[(e["target"] == tgt) & (e["architecture"] == "direct") & (e["algorithm"].isin(K.ORDER))]
        s = s.sort_values(["right3_top3_tickets", "right3_top3_hours"], ascending=False)
        out[tgt] = {"best": str(s.iloc[0]["algorithm"]), "right_label_top3_tickets": float(s.iloc[0]["right3_top3_tickets"]), "hours": float(s.iloc[0]["right3_top3_hours"])}
    pb = rd("kg_b_paired.csv")
    if pb is not None:
        for tgt in K.KINDS:
            q = pb[(pb["target"] == tgt) & (pb["architecture"] == "direct")]
            d = out[tgt]
            for a, b in (("PR", "B3"), ("LTR", "B3"), ("LTR", "PR")):
                x = q[(q["a"] == a) & (q["b"] == b)]
                if len(x):
                    r = x.iloc[0]
                    d[f"{a}_minus_{b}"] = [float(r["right3_top3_tickets_a_minus_b"]), float(r["lo"]), float(r["hi"])]
                    continue
                x = q[(q["a"] == b) & (q["b"] == a)]
                if len(x):
                    r = x.iloc[0]
                    d[f"{a}_minus_{b}"] = [-float(r["right3_top3_tickets_a_minus_b"]), -float(r["hi"]), -float(r["lo"])]
            pr = d.get("PR_minus_B3")
            d["graph_beats_B3"] = bool(pr is not None and pr[1] > 0)
    return out


def run(argv: List[str], log=S.log) -> None:
    od = S.report_dir()
    log("tables: classifiers (direct, mixed), detectors, the ALGORITHMS record")
    FN.run_classifiers(log)
    FN.run_detectors(log)
    RC.write()
    picks = json.loads((od / "clf_final_picks.json").read_text())
    det_pick = json.loads((od / "det_final_pick.json").read_text())["detectors"]
    kgp = kg_pick(log)
    setup = {"knowledge graph": kgp, "detectors": det_pick, "classifiers, direct": picks["direct"], "classifiers, mixed fusion": picks["mixed"]}
    (od / "final_setup.json").write_text(json.dumps(setup, indent=1))
    t = ["# compare_v1: comparison tables (validation W32-W36; settings chosen on the training weeks W22-W31 only)\n"]
    t.append("Intervals: 95%, 1,000 resamples of PCs. Alerts: the frame-world fleet list (weights restore the fleet rate), not the whole-fleet simulation. Validation numbers of every setting are \"not used for choosing\".\n")
    t.append("## Final setup\n```\n" + json.dumps(setup, indent=1) + "\n```\n")
    t.append("## Part 1: knowledge graph\n")
    for name, title, cols in (
            ("kg_cv_training_weeks.csv", "Cross-validation on the training weeks, every setting", None),
            ("kg_validation_all_settings.csv", "Validation of all settings (not used for choosing)", None),
            ("kg_generic_types_dropped.csv", "Generic fix types dropped", None),
            ("kg_a_given_true_issue.csv", "(a) given the true issue: hit@1, hit@3, MRR (TOTAL rows)", None),
            ("kg_a_paired.csv", "(a) paired differences", None),
            ("kg_b_end_to_end.csv", "(b) end to end: named and right label", None),
            ("kg_b_paired.csv", "(b) paired differences, right label in the top 3", None),
            ("kg_c_alert_lists.csv", "(c) fleet lists at 1% and 5%", None)):
        df = rd(name)
        if df is None:
            continue
        if name == "kg_a_given_true_issue.csv":
            df = df[df["issue"] == "TOTAL"]
        t.append(f"### {title}\n" + md(df, cols))
    for arch, tag in (("direct", "Part 3a: classifiers, direct"), ("mixed", "Part 3b: classifiers, mixed fusion")):
        _part(t, tag, f"clf_{arch}_")
    _part(t, "Part 2: detectors", "det_")
    (od / "tables.md").write_text("\n".join(t), encoding="utf-8")
    log(f"tables written: {od / 'tables.md'}; final setup {json.dumps(setup)[:400]}")


def _part(t: List[str], title: str, pre: str) -> None:
    od = S.report_dir()
    t.append(f"## {title}\n")
    for nm, ttl in ((("settings_cv_and_validation.csv" if pre.startswith("clf") else "settings_stability_and_validation.csv"), "Every setting: training-week selection score and validation (not used for choosing)"),):
        df = rd(pre + nm)
        if df is not None:
            t.append(f"### {ttl}\n" + md(df))
    m = rd(pre + "main.csv")
    if m is not None:
        t.append("### Main table (chosen settings, with the built choice)\n" + md(main_compact(m), ["algorithm", "chosen_setting", "named top 3 (tickets)", "top3 hours", "named top 1 (tickets)", "top1 hours", "alerts 1% tickets",
                                                                                             "alerts 1% hours", "alerts 1% days of warning", "alerts 5% tickets", "alerts 5% hours", "alerts 5% days of warning", "ROC-AUC", "avg precision", "fit s"]))
        t.append("### Right fix and right team (built knowledge graph), tickets and hours\n" + md(right_fix_compact(m)))
    for k, ttl in (("paired_naming_vs_built", "Paired differences against the built choice: naming"), ("paired_early_warning_vs_built", "Paired differences against the built choice: alerts"),
                   ("paired_right_fix_vs_built", "Paired differences against the built choice: right fix"), ("paired_roc_auc_vs_built", "Paired differences against the built choice: ROC-AUC"),
                   ("paired_all_pairs", "Paired differences between every two algorithms"), ("early_warning", "Early warning by budget"), ("roc_ap", "ROC-AUC and average precision per issue")):
        df = rd(pre + k + ".csv")
        if df is not None and len(df):
            t.append(f"### {ttl}\n" + md(df))
