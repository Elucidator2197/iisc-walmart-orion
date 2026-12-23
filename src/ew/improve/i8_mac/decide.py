"""The adoption rule of step 22c, applied to the saved results.

Enable I8 only if BOTH hold:
 (A) the chosen Mac arm (chosen on the training weeks) beats the profile + history baseline (B2) at the same alert count, with a paired 95% interval above zero, on the main measure: tickets caught by the main list at 5% of the Macs;
 (B) the combined list catches more whole-fleet tickets than the Windows-only list at the same total alerts (paired interval above zero at 1% or 5%, no loss at the other), and the Windows catch inside the combined list does not
     fall beyond noise. 'Beyond noise' = a point loss larger than the range of the five single seeds of BASE's main list (top 3: 20, 1%: 33, 5%: 13 tickets, step 22b) AND a paired interval wholly below zero.
Otherwise I8 stays off and the hardware-model list is recommended for Macs as a fleet report."""

from __future__ import annotations

import json
from typing import Any, Dict

import pandas as pd

from ew.improve.i8_mac import frame as FR
from ew.improve.i8_mac import settings as S

SEED_RANGE = {"h3": 20.0, "c1": 33.0, "c5": 13.0}              # largest minus smallest of the five single-seed values of the BASE main list (IMPROVE_V2.md, I6)


def run(log=S.log) -> Dict[str, Any]:
    od = S.report_dir()
    chosen = json.loads((od / "chosen_arm.json").read_text())["chosen"]
    pt = pd.read_csv(od / "table_mac_paired.csv")
    comb = json.loads((S.sub("combined") / "result.json").read_text())
    pooled = json.loads((S.sub("pooled") / "result.json").read_text())
    ch_title, b2 = FR.ARM_TITLE[chosen], FR.ARM_TITLE["B2"]
    r = pt[(pt["a"] == ch_title) & (pt["b"] == b2) & (pt["list"] == "main list")].iloc[0]
    A = {"chosen_arm": chosen, "main_measure": "tickets caught at 5% of the Macs (main list)", "difference_vs_profile_plus_history": float(r["c5_tickets_diff"]), "lo": float(r["c5_tickets_lo"]), "hi": float(r["c5_tickets_hi"]), "passed": bool(r["c5_tickets_lo"] > 0)}
    cc = comb[f"chosen_{chosen}"]
    whole = {k: {"diff": cc[f"{k}_tickets"]["whole_fleet_minus_base"], "ci": cc[f"{k}_tickets"]["whole_fleet_minus_base_ci"]} for k in ("c025", "c1", "c5")}
    winside = {k: {"diff": cc[f"{k}_tickets"]["windows_inside_minus_base"], "ci": cc[f"{k}_tickets"]["windows_inside_minus_base_ci"]} for k in ("c1", "c5")}
    gain = any(whole[k]["ci"][0] > 0 for k in ("c1", "c5")) and all(whole[k]["diff"] >= 0 for k in ("c1", "c5"))
    drop = {k: bool(winside[k]["diff"] < -SEED_RANGE[k] and winside[k]["ci"][1] < 0) for k in ("c1", "c5")}
    B = {"whole_fleet_minus_windows_only": whole, "windows_inside_minus_windows_only": winside, "whole_fleet_gain_with_interval_above_zero": gain, "windows_drop_beyond_noise": drop, "passed": bool(gain and not any(drop.values()))}
    adopt = A["passed"] and B["passed"]
    # information: the best readings arm and the pooled arm on the same two tests
    info: Dict[str, Any] = {}
    for arm in ("A3r_mac", "A4_mac"):
        q = pt[(pt["a"] == FR.ARM_TITLE[arm]) & (pt["b"] == b2) & (pt["list"] == "main list")]
        if len(q):
            q = q.iloc[0]
            info[arm] = {"c5_vs_profile_plus_history": float(q["c5_tickets_diff"]), "lo": float(q["c5_tickets_lo"]), "hi": float(q["c5_tickets_hi"])}
    info["A4_mac_combined_whole_fleet_c5_minus_windows_only"] = comb["A4_mac"]["c5_tickets"]["whole_fleet_minus_base"]
    pw = pooled["windows"]["main_vs_base"]
    info["pooled_windows_vs_base_main_list"] = {k: [pw[f"{k}_tickets_diff"], pw[f"{k}_tickets_diff_lo"], pw[f"{k}_tickets_diff_hi"]] for k in ("h3", "c1", "c5")}
    out = {"adopt_I8": bool(adopt), "A_mac_arm_beats_profile_plus_history": A, "B_combined_list": B, "information": info,
           "recommendation": "enable I8" if adopt else "leave I8 off; recommend the hardware-model list for Macs as a fleet report"}
    (od / "decision.json").write_text(json.dumps(out, indent=1, default=float))
    log(f"decision: {out['recommendation']}; A {A['passed']} ({A['difference_vs_profile_plus_history']:+.0f} [{A['lo']:+.0f}, {A['hi']:+.0f}]), B {B['passed']}")
    return out
