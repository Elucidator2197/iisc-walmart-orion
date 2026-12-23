"""Step 1 of Issue B: the inventory of the algorithms of the current direct-model contests and the closest implementation of logistic regression, random forest and
gradient boosting. Written to docs/build_log/ISSUE_B_INVENTORY.md from the contest YAMLs (settings are counted with the engine's own grid expansion) and the Orion EDA tables."""

from __future__ import annotations

import collections
from typing import Dict, List

import pandas as pd

from ew.contest.grid import expand_grid
from ew.core import config, paths

DIRECT_CONTESTS = ["predictor", "macs", "a_plus_b", "gap", "window", "addons", "learning_curve", "extras", "variants"]
WANTED = {"logistic regression": ("logistic_regression", "scikit-learn LogisticRegression (liblinear, C, penalty, class_weight)"),
          "random forest": ("random_forest", "scikit-learn RandomForestClassifier (n_estimators, max_depth, min_samples_leaf, class_weight)"),
          "gradient boosting": ("xgboost", "XGBClassifier (learning_rate, max_depth, n_estimators): the grid names of the brief; the other boosting families are hist_gradient_boosting, lightgbm and catboost")}


def counts(contest: str) -> Dict[str, List[int]]:
    """{candidate: [settings, tier-1 settings]} of one contest YAML."""
    cfg = config.load_contest_config(contest)
    out: Dict[str, List[int]] = collections.OrderedDict()
    for s in expand_grid(cfg):
        c = out.setdefault(s.candidate_name, [0, 0])
        c[0] += 1
        c[1] += int(s.tier == 1)
    return out


def md_table(df: pd.DataFrame) -> List[str]:
    """A pipe table from a DataFrame."""
    return ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)]


def write() -> str:
    """Write the inventory; raises if one of the three wanted algorithms is missing (the brief says: stop and report)."""
    pred = counts("predictor")
    missing = [k for k, (fam, _) in WANTED.items() if fam not in pred]
    if missing:
        raise RuntimeError(f"algorithm(s) missing from the predictor contest: {missing}")
    root = paths.get_root()
    iss = config.load_contest_config("issue_b")
    avail = pd.read_csv(root / "docs/eda/orion/8_availability_A_minus_C_tables.csv").set_index("table")
    L = ["# Issue B round 1: inventory of the current direct-model contests", "",
         "Read: docs/PLAN.md (4.1, 4.1a, 2.7), docs/DECISIONS.md, docs/parameters/, docs/eda/orion/SUMMARY.md. Settings are counted with `ew.contest.grid.expand_grid` on the contest YAMLs (explicit settings plus grid blocks, duplicates left out).", "",
         "## 1. Algorithms of the direct-model contest `predictor`", ""]
    rows = [[k, v[0], v[1], int(k in {c[0] for c in WANTED.values()})] for k, v in pred.items()]
    rows = [[n, s, t, "run in Issue B" if n in {w[0] for w in WANTED.values()} else "not run in this study"] for n, s, t, _ in rows]
    L += md_table(pd.DataFrame(rows, columns=["algorithm (family)", "settings", "of which Tier 1", "Issue B"]))
    L += ["", f"Total: {sum(v[0] for v in pred.values())} settings in {len(pred)} algorithms.", "",
          "## 2. The other direct-model contests (B on the same frame, studies of B, and B plus detector scores)", ""]
    other = []
    for c in DIRECT_CONTESTS[1:]:
        cc = counts(c)
        other.append([c, sum(v[0] for v in cc.values()), ", ".join(f"{k}:{v[0]}" for k, v in list(cc.items())[:6]) + (" ..." if len(cc) > 6 else "")])
    L += md_table(pd.DataFrame(other, columns=["contest", "settings", "algorithms (settings)"]))
    L += ["", "`macs` runs random forest, extra trees and XGBoost; `gap`, `window`, `addons` and `learning_curve` run the reference random forest on varied frames; `a_plus_b` lists the 26 families once each as placeholders; `extras` and `variants` are studies. No algorithm appears there that is not in `predictor`.", "",
          "## 3. Closest implementation of the three wanted algorithms", ""]
    L += md_table(pd.DataFrame([[k, v[0], pred[v[0]][0], v[1]] for k, v in WANTED.items()], columns=["wanted", "family in the contest", "settings there", "implementation"]))
    L += ["", "None is missing, so the build goes on. The pipeline of the contest (median imputer, scaler for the linear family, classifier) is reused through `ew.predictor.families.make_classifier`; rule C6 (donor fill) is not used because it is written for the 135 inputs of the old frame (15 readings) and this study has 13 readings.", "",
          "All other algorithms are listed as 'not run in this study' in a comment block of configs/contests/issue_b.yaml.", "",
          "## 4. Input groups: availability bias in the Orion EDA", "",
          "Groups the brief allows: the 13 KEEP telemetry readings, the events table (14 KEEP columns) and the system-events table (35 KEEP columns). Tables the brief excludes: the performance-category columns (all 34 DROP in docs/eda/orion/CAT_COLUMNS_CHECK.md: Windows has no rows 2 May to 20 Sep) and every raw detail table.", ""]
    ev = [["telemetry", "telemetry"], ["events table", "d3_events__events_daily"], ["system-events table", "d3_system_events__system_events_daily"],
          ["event_details (raw, ticket-selected pulls)", "event_details_daily_log"], ["application_performance (raw, ticket-selected pulls)", "application_performance_daily_summary"],
          ["perf_category_detail (raw, ticket-selected pulls)", "device_performance_category_daily_detail"]]
    t = []
    for name, key in ev:
        r = avail.loc[key]
        t.append([name, f"{100 * r['share_any_row_A']:.1f}%", f"{100 * r['share_any_row_C']:.1f}%", f"{r['share_any_row_A_minus_C_pp']:+.1f}", "kept" if name in ("telemetry", "events table", "system-events table") else "dropped (not an allowed group)"])
    L += md_table(pd.DataFrame(t, columns=["group", "share with data, PCs with an issue ticket", "share with data, no ticket", "A minus C (pp)", "Issue B"]))
    L += ["", "The three allowed groups differ by about +14 pp between PCs with and without a ticket, but data is present for 82% of the PCs without a ticket: not 'present mostly for PCs with tickets'. They are kept, and the healthy PCs are matched to each case on the same Saturday and the same number of days with readings (so the difference in days cannot help the model); the gate reports the remaining difference. The three tables whose data exists mostly for ticket-selected PCs (+48 to +62 pp: event_details, application_performance, perf_category_detail) are not allowed inputs and are not used. **No allowed group is dropped.**",
          "", "## 5. Not used (as the brief says)", "", "Performance-category columns, SMART and battery add-on groups, Orion prediction and target tables (slowness, stability, storage predictions, Tanium targets, remediation), raw detail tables, profile codes, any has-data flag or days-with-readings input.",
          "", f"Issues: target {iss['tickets']['target_issues']}; excluded hardware issues {iss['tickets']['excluded_hardware_issues']}.", ""]
    p = paths.get_build_log_dir() / "ISSUE_B_INVENTORY.md"
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    return str(p)
