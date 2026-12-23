"""Adds the tiers_v1 parts to docs/build_log/ALGORITHMS.csv and ALGORITHMS.md. The earlier rows are kept."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import pandas as pd

from ew.core import paths
from ew.tiers_v1 import settings as S

MARK = "<!-- tiers_v1 -->"


def rows() -> List[Dict[str, Any]]:
    cfg = S.tiers_config()
    out = []
    base = {"library": "numpy + pandas", "library_version": pd.__version__, "seed": "none (deterministic)", "experiment_example": "tiers_v1_direct"}
    items = [("tier policy", "issue_tiers", [
        ("config", "configs/alert_tiers.yaml (default block): the issue lists and budgets are changed there, not in code", "tiers_v1 brief"),
        ("tier T (technician)", f"the top {cfg['default']['technician']['budgets_pct']}% of the scorable PCs each Saturday by the weekly fleet list (any issue, one issue per PC, open 7 days)", "tiers_v1 brief"),
        ("tier A (automatic)", f"PCs in the top {cfg['default']['automatic']['list_pct']}% of the fleet list whose named issue is in {cfg['default']['automatic']['issues']} and that are not in tier T", "tiers_v1 brief"),
        ("tier R (rare)", f"per issue in {cfg['default']['rare']['issues']} the top {cfg['default']['rare']['budgets_pct']}% of the scorable PCs by that issue's calibrated score, without PCs already in T or A that Saturday and without PCs with the issue open", "tiers_v1 brief"),
        ("sensitivity", f"{cfg['sensitivity']['automatic_plus']} added to the AUTO issues", "tiers_v1 brief"),
        ("sources", "direct: the weekly A4 scores of direct_daily_v1 (calibration W28-W31); mixed: the F3 Saturday scores of mixed_v2 (no triggers)", "tiers_v1 brief")]),
        ("readable reasons", "tree_shap, split in reading and context", [
        ("reading line", "the 3 inputs of the 12 reading families with the largest positive push for the alert's issue (TreeSHAP of the weekly A4 model), with the PC's value and the fleet value of that Saturday", "tiers_v1 brief"),
        ("context line", "the 2 inputs of PRESENCE / PROFILE / HISTORY with the largest positive push, as a short phrase", "tiers_v1 brief"),
        ("rows", "tier T at 0.5% of the PCs and the union of the tier-R watchlists, direct, default AUTO list", "tiers_v1")]),
        ("fleet risk", "rates per 1,000 PC-weeks", [
        ("PC-weeks", "scorable PC-Saturdays of W22-W36 (30 May - 5 Sep 2026)", "tiers_v1 brief"),
        ("tickets", "tickets of the 8 issues of the frame blocks train and validation on a scorable PC-week; per-issue rates count a ticket under each of its issues", "tiers_v1"),
        ("intervals", "95% from 1,000 resamples of PCs (Poisson(1) weights per PC)", "step 16 measures"),
        ("groups", "hardware model (registry), chassis type (registry), age band by days since first seen (device table); at least 200 scorable PCs", "tiers_v1 brief"),
        ("flag", "rate more than twice the fleet rate and the lower end of its interval above 1.5 times the fleet rate", "tiers_v1 brief")])]
    for part, algo, its in items:
        for k, v, src in its:
            out.append({"part": f"{part} (tiers_v1)", "algorithm": algo, **base, "parameter": k, "value": json.dumps(v), "source": src})
    return out


def write() -> None:
    d = paths.get_build_log_dir()
    old = pd.read_csv(d / "ALGORITHMS.csv", keep_default_na=False)
    old = old[~old["part"].astype(str).str.contains("tiers_v1")]
    pd.concat([old, pd.DataFrame(rows())], ignore_index=True).to_csv(d / "ALGORITHMS.csv", index=False)
    md = (d / "ALGORITHMS.md").read_text(encoding="utf-8")
    if MARK in md:
        md = md[:md.index(MARK)].rstrip() + "\n"
    md += f"""
{MARK}
## Added by tiers_v1 (30 Oct 2026): alert tiers by action and the fleet risk report

| part | algorithm | setting |
|---|---|---|
| tier policy | `issue_tiers` (`src/ew/algos/tier_policy/issue_tiers.py`) | T = top 0.1 / 0.25 / 0.5% of the fleet list; A = top-5% list PCs with an AUTO issue (Disk space, Driver reinstall) not in T; R = per issue (Crash, Boot, Freezing, Wi-Fi) the top 0.1 / 0.25% by the issue's score, not in T or A; all in `configs/alert_tiers.yaml` |
| readable reasons | TreeSHAP split in 3 reading reasons and a PC-context line | weekly A4 models |
| fleet risk | tickets per 1,000 PC-weeks by hardware model, chassis type, age band | W22-W36, at least 200 PCs |
"""
    (d / "ALGORITHMS.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    write()
