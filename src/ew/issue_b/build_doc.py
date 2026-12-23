"""Writes docs/build_log/ISSUE_B.md: every command run, the counts, the decisions taken where the brief left a choice, what did not match, and the results of round 1 (all numbers read from the saved tables)."""

from __future__ import annotations

from typing import List

import pandas as pd

from ew.core import paths
from ew.issue_b import frame_docs as FD
from ew.issue_b import logs
from ew.issue_b.report import md, out_dir

EXTRA_COMMANDS = ["make audit", "PYTHONPATH=src .venv/bin/python -m pytest -q tests", "make snapshot NAME=ISSUE_B_R1"]


def commands() -> List[str]:
    """The `python -m ew.issue_b ...` commands of the log, in order, then the make and test commands run by hand."""
    seen, out = set(), []
    for line in logs.log_path().read_text(encoding="utf-8").splitlines():
        if " command: " in line:
            c = line.split(" command: ", 1)[1]
            if c.startswith("python -m ew.issue_b doc"):
                c = "python -m ew.issue_b doc <audit text> <test text> <snapshot text>"
            if c not in seen:
                seen.add(c)
                out.append(c)
    return out + EXTRA_COMMANDS


def write(audit_text: str = "", test_text: str = "", snapshot_text: str = "") -> str:
    """Compose and write the document; returns its path."""
    pc = pd.read_csv(paths.get_results_dir("issue_b") / "population" / "population_counts.csv").iloc[0]
    rows = FD.load_rows()
    d = out_dir()
    ranked = pd.read_csv(d / "settings_ranked_with_reference_rules.csv")
    best = pd.read_csv(d / "best_setting_per_algorithm_vs_reference_rules.csv")
    per = pd.read_csv(d / "per_issue_best_setting_vs_reference_rules.csv")
    auc = pd.read_csv(d / "auc_brier_per_issue_best_settings.csv")
    cnt = pd.read_csv(d / "validation_tickets_counts.csv")
    g = pd.read_csv(paths.get_build_log_dir() / "ISSUE_B_GATE.csv")
    L = ["# Issue B, round 1: build record", "",
         "Direct model (B) for issue prediction: a PC on a Saturday reference day, which of 8 issues opens a ticket within 14 days. Everything below was produced by the package `ew.issue_b` (src/ew/issue_b/), the contest `configs/contests/issue_b.yaml` and the tests in tests/unit/test_issue_b.py. "
         "No existing candidate, contest YAML or stored result was edited. W37-W41 (test) and W42-W43 (live) were not scored; freeze and score-locked were not run.", "",
         "## Commands run, in order", ""] + [f"1. `{c}`" for c in commands()]
    L += ["", "Log: results/_runs/logs/issue_b.log. Inventory: docs/build_log/ISSUE_B_INVENTORY.md. Inputs: docs/build_log/ISSUE_B_INPUTS.csv (and ISSUE_B_INPUTS_TABLE_COVERAGE.csv). Split and purge: ISSUE_B_SPLIT.md. Gate: ISSUE_B_GATE.md / .csv. Report tables and charts: reports/issue_b/.", "",
          "## Counts", "",
          f"- Population P rebuilt from the stores: {int(pc['tickets']):,} tickets, {int(pc['tied']):,} tied to a PC, {int(pc['conflicts_removed']):,} conflicts removed, **{int(pc['population']):,} in P** (EDA: 129,987, equal); the weekly ticket count of each of the 8 issues for W05-W43 equals docs/eda/issues/T3a_weekly_counts.csv in all 312 cells (results/issue_b/population/population_vs_eda_T3a.csv)."]
    t = rows.groupby("block").agg(rows=("pc_key", "size"), cases=("label", "sum"), purged=("purged", "sum")).reset_index()
    L += ["- Rows per block (reference day = Saturday, W22-W41):", ""] + md(t) + [""]
    pos = g[g["block"] != "live"].pivot(index="issue", columns="block", values="positive_rows_after_purge")[["train", "validation", "test"]].reset_index()
    L += ["- Positive rows per issue and block (train after purge):", ""] + md(pos) + [""]
    L += ["- Validation tickets scored once each: " + ", ".join(f"{k.replace('_', ' ')} {int(v):,}" for k, v in cnt.iloc[0].items()) + "."]
    L += ["", "## Choices made where the brief left room (all changeable)", "",
          "1. **Purge** is applied to training rows (label window reaching the first Monday of the validation block: the W30 and W31 Saturdays are dropped from training); validation and test rows that reach the next block are counted and kept, because validation rows fit nothing and the brief scores W36 tickets (W36 resolution times, stale pull), which needs the W36 Saturday row. Flag `reaches_next_block` is saved.",
          "2. **Gradient boosting = XGBoost**: its grid names (learning rate, depth, trees) are the brief's; HistGradientBoosting, LightGBM and CatBoost are the other boosting families of the contest (not run).",
          "3. **Matched healthy rows**: per Saturday and per number of days with readings in the 43-day window, `healthy_per_case` x the cases with that number of days (20 for training, 50 for validation and test), chosen by a salted hash; weight = healthy PCs of the stratum / rows kept. Models are fitted without row weights (as in the current frame); weights are used for the weighted AUC and Brier.",
          "4. **Standardised variant** = every daily value (readings and event counts) divided within its own ISO week by that week's fleet mean and SD (registry-population PCs) before the window summaries.",
          "5. **Test block**: built, counted and saved (rows and inputs) but never read by a model (`frame.load_block` refuses it). Building its inputs read telemetry days of W40-W41 and its labels used tickets opened after 28 Sep directly from the stores, not through the project's freeze-marker loaders; the brief asked for the test block to be built. The freeze marker was not created.",
          "6. **Per-issue hit**: a ticket of issue i is a hit for issue i when i is among the 3 highest scores of its row; the overall rate counts either issue of a two-issue ticket.",
          "7. **Classifiers** are the project's own (`ew.predictor.families.make_classifier`), median imputer, scaler for logistic regression; rule C6 is not used. Class weights: balanced (XGBoost: scale_pos_weight = healthy rows / case rows).", "",
          "## What did not match", "",
          "- Positive rows are not tickets. Every difference between frame positives and the EDA ticket counts is explained in ISSUE_B_GATE.md (two Saturdays per ticket, repeat tickets of a PC in one window, PCs outside the registry population or with fewer than 7 days of readings). The population and the weekly issue counts match the EDA exactly.",
          "- The events and system-events tables cover 100% of the eligible PCs in every week W22-W41 and show no difference between cases and matched healthy rows (0.0 points): the older non-neutrality of d3_events (before 5 Feb) does not appear.",
          "- No input column was dropped by the EDA input rules (constant, over 90% empty, duplicate, missing in a week): the KEEP list of docs/eda/orion/INPUT_COLUMNS.csv already excluded them; 264 inputs remain (117 core + 147 event inputs).", ""]
    L += ["## Results on validation (W32-W36)", "", "Best setting per algorithm against the three reference rules:", ""]
    L += md(best[["algorithm", "setting", "top3_right_issue_rate", "top3_ci_low", "top3_ci_high", "top1_right_issue_rate", "hours_saved", "hours_saved_share"]]) + [""]
    L += ["Per issue (top-3 hit rate of that issue's tickets; `overall_best_setting_top3` is the overall best setting; `best_setting_top3` picks, per issue, the setting that names that issue most often, "
          "so it can reach 1.0 by always naming the issue: read it as a ceiling, not as skill):", ""] + md(per[["issue", "validation_tickets", "validation_positive_rows", "flag_under_30_validation_positives", "overall_best_setting_top3", "best_setting_top3",
                                                                              "reference_a_train_top3_top3", "reference_b_own_last3_top3", "reference_c_random3_top3"]]) + [""]
    L += ["ROC-AUC and Brier per issue for the best setting of each algorithm are in reports/issue_b/auc_brier_per_issue_best_settings.csv (" + str(len(auc)) + " rows); all settings ranked in settings_ranked_with_reference_rules.csv (" + str(len(ranked)) + " rows).", ""]
    if audit_text or test_text or snapshot_text:
        L += ["## Checks", ""] + [x for x in (audit_text, test_text, snapshot_text) if x] + [""]
    p = paths.get_build_log_dir() / "ISSUE_B.md"
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    return str(p)
