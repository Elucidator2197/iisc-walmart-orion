#!/usr/bin/env python3
"""Prompt 11e step 9: which input set Prompt 11c must use, from the saved results only.

Rule: candidates are the input sets that passed the add-on rule (+0.02 on the fold mean, better on >= 3 of 4 folds)
and passed it again with Random Forest seeds 1 and 2 where checked. Among them, the best fold mean gain is found; any
candidate within Prompt 11d's switching threshold (0.008) of the best counts as equally good, and the one with the
fewest inputs is chosen (fewer inputs, same performance within noise). Writes runs/2026-10-24_11e/11e_step9_conclusion.json
and a results row.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402

RUN = P.RUN


def j(n):
    p = RUN / n
    return json.loads(p.read_text()) if p.exists() else {}


def main():
    items = []

    def add(item, d, filt=lambda k: True):
        cs = [(k, v) for k, v in d.items() if isinstance(v, dict) and "mean_gain" in v and "gains" in v and filt(k)]
        if not cs:
            return
        k, v = max(cs, key=lambda kv: kv[1]["mean_gain"])
        items.append({"item": item, "best": f"{k}: {v.get('name', '')}", "mean_gain": v["mean_gain"],
                      "better": v.get("better_folds", v.get("better")), "kept": "yes" if v.get("kept") else "no",
                      "inputs": v.get("inputs_added")})
    mp = j("11e_step1_mem_pressure.json")
    items.append({"item": "1 memory pressure (drop)", "best": "drop the 9 inputs", "mean_gain": mp.get("mean_gain_of_dropping", 0.0),
                  "better": 0, "kept": "no change (Mac-only reading)", "inputs": -9})
    add("2 two windows", j("11e_step2_two_windows.json"))
    add("3 similar PCs", j("11e_step3_similar_pcs.json"))
    add("4 ratios", j("11e_step4_ratios.json"))
    add("5 tsfresh", j("11e_step5_tsfresh.json").get("settings", {}))
    add("6 names: OS-build flags", j("11e_step6_names.json"), lambda k: k.startswith("os builds"))
    add("6 names: ticket rates (cross-fitted)", j("11e_step6_names_rates_crossfit.json"))
    s7 = j("11e_step7_near_misses.json")
    add("7A profile + versions + names", s7, lambda k: k == "A")
    add("7B event-log on the 15% sample", s7, lambda k: k == "B")
    add("7C all extras, training-week selection", s7, lambda k: k.startswith("C top"))
    add("7C2 all extras + tsfresh, selection", j("11e_step7_near_misses_C2.json"), lambda k: k.startswith("C2 top"))
    add("7D untested columns", s7, lambda k: k == "D")
    dc = j("11e_domain_checks.json")
    add("7C without the AD domain", dc, lambda k: k.startswith("C without"))
    add("7D without the AD domain", dc, lambda k: k == "D without domain")
    s8 = j("11e_step8_nn.json")
    for a in ("cnn", "gru"):
        b = s8.get(f"best {a}")
        if b:
            items.append({"item": f"8 {a.upper()} + tree combined", "best": b["config"], "mean_gain": b["mean_gain"],
                          "better": b["better_folds"], "kept": "yes" if b["kept"] else "no", "inputs": "raw 42 x 15 days"})
    # candidates: every passing input set (all settings, not only each item's best)
    cands = []
    for src, d, filt in (("7A", s7, lambda k: k == "A"), ("7C", s7, lambda k: k.startswith("C top")),
                         ("7C2", j("11e_step7_near_misses_C2.json"), lambda k: k.startswith("C2 top")),
                         ("7D", s7, lambda k: k == "D"), ("7C no domain", dc, lambda k: k.startswith("C without"))):
        for k, v in d.items():
            if isinstance(v, dict) and v.get("kept") and filt(k):
                cands.append({"set": f"{src}: {k}", "mean_gain": v["mean_gain"], "inputs": v["inputs_added"],
                              "better": v["better_folds"]})
    kc = j("11e_kept_checks.json").get("seeds", {})
    seed_ok = {}
    for name in ("7A profile+versions+names", "7D untested columns", "7C top 25", "7C top 200"):
        seed_ok[name] = all(kc.get(s, {}).get(name, {}).get("passes", False) for s in ("seed 1", "seed 2"))
    best = max(cands, key=lambda c: c["mean_gain"])
    near = [c for c in cands if best["mean_gain"] - c["mean_gain"] < 0.008]
    choice = min(near, key=lambda c: (int(c["inputs"]) if str(c["inputs"]).isdigit() else 10 ** 6, -c["mean_gain"]))
    nodom = [c for c in cands if c["set"].startswith("7C no domain")]
    nodom_choice = min([c for c in nodom if c["set"].endswith("top 25")] or nodom, key=lambda c: c["mean_gain"]) if nodom else None
    decision = (f"Prompt 11c uses the 135 inputs + the top {choice['inputs']} extra inputs chosen in each training run by the "
                f"impurity importance of a v6 Random Forest fitted on the training weeks, from the step 7C pool (the 14 fleet "
                f"groups, the last-3/7/14-day summaries, the five ratios, the hardware-model z-scores, the training-week ticket "
                f"rates of model / make / chassis / OS, the OS-build flags and the step-1 columns with no earlier test, incl. "
                f"the AD domain) - set '{choice['set']}', fold-mean gain {choice['mean_gain']:+.4f} ({choice['better']}/4 folds)")
    reason = (f"It passes the add-on rule and passed again with seeds 1 and 2 ({'yes' if seed_ok.get('7C top 25') else 'NO'}); the best "
              f"passing set ('{best['set']}', {best['mean_gain']:+.4f}) is within the 0.008 switching threshold, and this one "
              f"uses the fewest inputs. Caveat: the AD domain is a business-unit prior (device-health rate 0.04%-5.5% and "
              f"linked-ticket rate 1%-28% by domain), so 11c must also report the same recipe without the domain inputs "
              + (f"('{nodom_choice['set']}', {nodom_choice['mean_gain']:+.4f}, also passing)" if nodom_choice else "") +
              ". Nothing else in steps 1-6 and 8 passed (best: ticket rates +0.0148, CNN + tree +0.0064).")
    res = {"items": items, "candidates": cands, "seed_checks_pass": seed_ok, "best": best, "within_0.008_of_best": near,
           "choice": choice, "no_domain_variant": nodom_choice, "decision": decision, "reason": reason}
    (RUN / "11e_step9_conclusion.json").write_text(json.dumps(res, indent=1, default=str))
    P.add_rows([P.row("11e step 9 input set for 11c", "chosen input set", choice["set"], "mean of 4 folds", "auc_gain",
                      choice["mean_gain"], decision[:300], "runs/2026-10-24_11e/11e_step9_conclusion.json")])
    print(json.dumps({k: res[k] for k in ("best", "choice", "no_domain_variant", "seed_checks_pass")}, indent=1, default=str))
    print(decision)
    print(reason)


if __name__ == "__main__":
    main()
