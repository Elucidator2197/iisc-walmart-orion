"""Checks the selection numbers of every contest YAML against the lines of docs/PLAN.md that state them and writes docs/parameters/rules_check.csv (PREPLAN step 1).
Columns: contest, rule, code value, plan line, plan value, status. status: ok, unused (the contest never applies that rule), not stated (the plan states no number for this use: a question in
docs/OPEN_QUESTIONS.md). Reads configs and docs/PLAN.md only. Run from the project root: `.venv/bin/python docs/parameters/rules_check.py`."""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ew.core import config  # noqa: E402

PLAN = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8").splitlines()


def line_with(pattern: str) -> int:
    for i, t in enumerate(PLAN, 1):
        if re.search(pattern, t):
            return i
    raise SystemExit(f"plan line not found: {pattern}")


L_TIE = line_with(r"A gap under 0\.006 \(seed noise\) is a tie")
L_SWITCH = line_with(r"Changing a setting already in use needs \+0\.008")
L_ADDON = line_with(r"Adding an input group needs \+0\.02")
L_FUSION = line_with(r"\*\*Fusion:\*\* better than the best single detector only if \+0\.02")
L_AB = line_with(r"A set passes only with \+0\.02 mean ROC-AUC")
L_CAL = line_with(r"The simpler method wins within 0\.01")
L_GAP = line_with(r"^\| gap \| Warning gap 1, 3 and 14 days")
L_VARIANT = line_with(r"A replaces the current choice only if it passes the switching rule")
L_VARIANT_ADDON = line_with(r"A\+B replaces B if it passes the add-on rule")
L_DET = line_with(r"\*\*Detectors:\*\* mean ROC-AUC over the 4 forward folds")
L_ADDONS_TABLE = line_with(r"^\| addons \| Each add-on group added to B")

# where a rule is applied in the code: (contest -> rules used)
USES_ADDON = {"addons": L_ADDONS_TABLE, "fusion": L_FUSION, "a_plus_b": L_AB, "variants": L_VARIANT_ADDON}
USES_SWITCH = {"gap": L_GAP, "window": L_GAP, "predictor": L_SWITCH, "a_plus_b": L_SWITCH, "variants": L_VARIANT, "macs": L_SWITCH}
ROC_TIE = {"predictor": L_TIE, "macs": L_TIE, "gap": L_TIE, "window": L_TIE, "learning_curve": L_TIE, "addons": L_TIE, "a_plus_b": L_TIE, "metric_detectors": L_DET,
           "log_detectors": L_DET, "seq_detectors": L_DET, "fusion": L_DET}


def main():
    rows = []
    for e in config.load_project_config()["run_order"]:
        c = e["contest"]
        sel = config.load_contest_config(c).get("selection") or {}
        metric = sel.get("metric")
        # tie margin
        if c == "calibration":
            plan, val, st = L_CAL, 0.01, "ok" if sel["margin"] == 0.01 else "differs"
        elif c in ROC_TIE:
            plan, val, st = ROC_TIE[c], 0.006, "ok" if sel["margin"] == 0.006 else "differs"
        else:
            plan, val, st = "", "", "not stated"
        rows.append([c, f"tie margin ({metric})", sel["margin"], plan, val, st])
        # switching rule
        sw = sel.get("switching") or {}
        if c in USES_SWITCH:
            ok = sw.get("min_gain") == 0.008 and sw.get("folds_better") == 3
            rows.append([c, "switching: min_gain / folds_better of 4", f"{sw.get('min_gain')} / {sw.get('folds_better')}", USES_SWITCH[c], "0.008 / 3", "ok" if ok else "differs"])
        else:
            ok = sw.get("min_gain") == 0.008 and sw.get("folds_better") == 3
            rows.append([c, "switching: min_gain / folds_better of 4", f"{sw.get('min_gain')} / {sw.get('folds_better')}", L_SWITCH, "0.008 / 3",
                         "ok (the general switching rule; the contest has no reference setting that it is applied to)" if ok else "differs"])
        # add-on rule
        ad = sel.get("addon") or {}
        if c in USES_ADDON:
            ok = ad.get("min_gain") == 0.02 and ad.get("folds_better") == 3
            rows.append([c, "add-on: min_gain / folds_better of 4", f"{ad.get('min_gain')} / {ad.get('folds_better')}", USES_ADDON[c], "0.02 / 3", "ok" if ok else "differs"])
        else:
            rows.append([c, "add-on: min_gain / folds_better of 4", f"{ad.get('min_gain')} / {ad.get('folds_better')}", "", "", "unused (the contest never applies the add-on rule)"])
    with (ROOT / "docs" / "parameters" / "rules_check.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["contest", "rule", "code_value", "plan_line", "plan_value", "status"])
        w.writerows(rows)
    bad = [r for r in rows if r[5].startswith("differs")]
    print(f"{len(rows)} rows; differs: {len(bad)}; not stated: {sum(1 for r in rows if r[5] == 'not stated')}")
    for r in bad:
        print(r)


if __name__ == "__main__":
    main()
