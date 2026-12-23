"""Adds the explain_v1 parts (explainer, rules, watchlists) to docs/build_log/ALGORITHMS.csv and ALGORITHMS.md. The earlier rows are kept."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import pandas as pd

from ew import algos
from ew.core import paths

MARK = "<!-- explain_v1 -->"


def rows() -> List[Dict[str, Any]]:
    sp = algos.spec("explainer", "tree_shap")
    import xgboost
    out: List[Dict[str, Any]] = []

    def add(part, algorithm, library, version, items, example):
        for k, v, src in items:
            out.append({"part": part, "algorithm": algorithm, "library": library, "library_version": version, "seed": "none (deterministic)", "experiment_example": example, "parameter": k, "value": json.dumps(v), "source": src})

    add("explainer (explain_v1)", "tree_shap", sp["library"], xgboost.__version__, [(k, v, "configs/algorithms.yaml") for k, v in sp["fixed"].items()] + [
        ("model", "the weekly A4 XGBoost boosters of direct_daily_v1 (results/direct_daily_v1/models/weekly_A4: one per issue, the step-16 setting), the models that produced the weekly fleet lists", "explain_v1 brief"),
        ("inputs", "the 924 A4 inputs built by the code of the daily scoring (ew.direct_daily.features), median-imputed as for the scoring", "explain_v1"),
        ("rows", "every alert of the weekly A4 fleet list at 5% of the scorable PCs (the 1% list is inside it) for the alert's issue, and the PC of every scorable validation ticket on its Saturday for the ticket's first issue", "explain_v1 brief"),
        ("groups", "12 reading families (the family of the source column of each summary input, configs/mixed_families.yaml; change counts: apps -> App crashes and app performance, drivers -> Driver errors and driver changes), PROFILE, PRESENCE, HISTORY", "explain_v1 brief"),
        ("top reason group", "the group with the largest summed push (sum of the contributions of its inputs); also reported: the group of the single input with the largest push", "explain_v1"),
        ("fleet value", "weighted median (share for yes/no inputs) of the frame validation sample of the alert Saturday; the weights restore the fleet", "explain_v1")], "explain_v1_why_direct")
    add("rules for lifts (explain_v1)", "rule a / b / c", "numpy", "", [
        ("rule a", "the 3 issues most common in the training weeks, for every PC (issues the PC has open removed)", "step 16 / issue_b2"),
        ("rule b", "the PC's own last 3 distinct issues, then the training order", "step 16 / issue_b2"),
        ("rule c", "3 issues of 8 at random; the expectation over 300 random score matrices (seed 17), issues the PC has open removed; the one draw of earlier steps is also shown", "explain_v1"),
        ("watchlist", "per issue the top 0.5% and 1% of the eligible PCs each Saturday by the calibrated score of the issue (PCs with the issue open left out); lift over random PCs = caught / (share x tickets)", "step 16 measures")], "explain_v1_part1_direct")
    return out


def write() -> None:
    d = paths.get_build_log_dir()
    old = pd.read_csv(d / "ALGORITHMS.csv", keep_default_na=False)
    old = old[~old["part"].astype(str).str.contains("explain_v1")]
    pd.concat([old, pd.DataFrame(rows())], ignore_index=True).to_csv(d / "ALGORITHMS.csv", index=False)
    md = (d / "ALGORITHMS.md").read_text(encoding="utf-8")
    if MARK in md:
        md = md[:md.index(MARK)].rstrip() + "\n"
    md += f"""
{MARK}
## Added by explain_v1 (30 Oct 2026): per-issue results and the "why" of the direct alerts

| part | algorithm | setting |
|---|---|---|
| explainer | TreeSHAP (`src/ew/algos/explainer/tree_shap.py`, XGBoost `pred_contribs`) | the weekly A4 models of direct_daily_v1; reasons = the 3 inputs with the largest positive contribution to the named issue; 15 groups (12 reading families, PROFILE, PRESENCE, HISTORY) |
| rules | a (training top 3), b (own last 3), c (random 3 of 8, expectation over 300 draws) | lifts with paired intervals; watchlists per issue at 0.5% and 1% |
"""
    (d / "ALGORITHMS.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    write()
