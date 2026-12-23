#!/usr/bin/env python3
"""Prompt 11g step 9: virtual machines with the Feb-May tickets.

(a) Cases: v5 device-health tickets W05-W39 (by the 27 Sep cut-off) linked to a virtual machine of the registry
    (exclusion 'virtual machine' / 'virtual machine (retired)'), per week, tickets and PCs, beside the Windows population.
(b) In-group test (Prompt 11f J_vm): frame R1 with the virtual machines in the population (Saturday and v6 parts) against
    R1, seeds 0, 1, 2, at the final settings: the gain on R1's validation rows (paired bootstrap interval of the
    seed-averaged scores, switching rule), and inside the virtual-machine validation rows of the VM frame: the model
    trained with them against the model trained without them (R1), per fold and pooled.
Writes runs/2026-10-25_11g/step9_vms.json and results rows.
  p11g_step9_vms.py --lookback 45 --mincov 7 [--cfg runs/2026-10-25_11g/final_settings.json]
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402

STUDY = "11g step 9 virtual machines"
SEEDS = (0, 1, 2)
VM = ("virtual machine", "virtual machine (retired)")
SRC = "runs/2026-10-25_11g/step9_vms.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lookback", type=int, default=45)
    ap.add_argument("--mincov", type=int, default=7)
    ap.add_argument("--cfg", default="")
    a = ap.parse_args()
    cfg = json.loads(Path(a.cfg).read_text())["model"] if a.cfg else R.RF
    tm = G.Timer(STUDY)
    res, rows = {"lookback": a.lookback, "mincov": a.mincov, "cfg": cfg}, []
    reg = R.registry()
    vms = set(reg.loc[reg["exclusion"].isin(VM), "pc_key"])
    t = R.tickets()
    t = t[t["dh_v5"] & t["link"].isin(R.LINKS)].copy()
    t["wk"] = R.iso_week(t["opened_at"])
    pop = R.population()
    per = {}
    for wk, g in t.groupby("wk"):
        per[wk] = {"vm_tickets": int(g["pc_key"].isin(vms).sum()), "vm_pcs": int(g.loc[g["pc_key"].isin(vms), "pc_key"].nunique()),
                   "population_tickets": int(g["pc_key"].isin(pop).sum()), "population_pcs": int(g.loc[g["pc_key"].isin(pop), "pc_key"].nunique())}
    res["cases_per_week"] = per
    feb_may = [w for w in per if w <= "2026-W22"]
    res["cases"] = {"W05-W39": {"vm_tickets": int(sum(per[w]["vm_tickets"] for w in per)), "vm_pcs": int(t.loc[t["pc_key"].isin(vms), "pc_key"].nunique())},
                    "W05-W22 (Feb-May)": {"vm_tickets": int(sum(per[w]["vm_tickets"] for w in feb_may)),
                                          "vm_pcs": int(t.loc[t["pc_key"].isin(vms) & t["wk"].isin(feb_may), "pc_key"].nunique())},
                    "W23-W39": {"vm_tickets": int(sum(per[w]["vm_tickets"] for w in per if w > "2026-W22"))}}
    for w, v in per.items():
        for k, n in v.items():
            rows.append(G.row(STUDY, "9a device-health tickets (v5, linked) per week", k, w, "count", n, "information", SRC))
    G.log("9a", res["cases"])
    # (b) in-group test
    f0, x0, _ = R.build_at({}, "R1", a.lookback, a.mincov)
    fv, xv, stv = R.build_at({"pop_extra": VM}, "S9_vm", a.lookback, a.mincov)
    vm_rows = fv["host"].isin(vms).to_numpy()
    res["vm_frame"] = {"rows": int(len(fv)), "device_health": int(fv["label_hw"].sum()), "vm_rows": int(vm_rows.sum()),
                       "vm_cases": int(fv.loc[vm_rows, "label_hw"].sum()),
                       "vm_validation_rows": {v: int((vm_rows & (fv["week"] == v).to_numpy()).sum()) for v in R.VAL_WEEKS},
                       "vm_validation_cases": {v: int(fv.loc[vm_rows & (fv["week"] == v).to_numpy(), "label_hw"].sum()) for v in R.VAL_WEEKS}}
    for sd in SEEDS:
        r_with = R.run("with_vms", fv, xv, ref=(f0, x0), study=STUDY, cfg=cfg, seed=sd, groups={"virtual machines": vms})
        R.log_variant(r_with, STUDY, "9b virtual machines in the population", "with VMs")
        r_wo = R.run("without_vms", f0, x0, ref=(fv, xv), study=STUDY, cfg=cfg, seed=sd)   # ref = the VM frame's rows
        R.log_variant(r_wo, STUDY, "9b R1 (no VMs) scored on the VM frame's validation rows", "without VMs", ev="own")
        r_base = R.run("R1", f0, x0, ref=(f0, x0), study=STUDY, cfg=cfg, seed=sd)
        R.log_variant(r_base, STUDY, "9b R1 baseline", "R1")
    c = R.paired_ci(STUDY, "with_vms", "R1", seeds=SEEDS)
    better = int(sum(g > 0 for g in c["fold_gains"]))
    dec = "switch" if c["mean_gain"] >= 0.008 and better >= 3 and c["ci95"][0] > 0 else "keep the current rule"
    res["on_R1_rows"] = {**c, "better_folds": better, "decision": dec}
    rows += [G.row(STUDY, "9b VMs in the population vs R1 (seed-averaged, R1 validation rows)", "with VMs", k, m, v, dec, SRC)
             for k, m, v in [("mean of 4 folds", "auc_gain", c["mean_gain"]), ("folds better", "count", better),
                             ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]]
    # inside the VM validation rows of the VM frame: with (own) vs without (R1 model, ref)
    d = R.PRED / STUDY.replace(" ", "_")

    def avg(name, ev):
        ps = [pd.read_parquet(d / f"{name}__s{s}.parquet") for s in SEEDS]
        x = ps[0][ps[0]["eval"] == ev].reset_index(drop=True)
        x["score"] = np.mean([p[p["eval"] == ev]["score"].to_numpy() for p in ps], axis=0)
        return x[x["pc_key"].isin(vms)]
    w_, o_ = avg("with_vms", "own"), avg("without_vms", "ref")
    m = w_.merge(o_, on=["pc_key", "ref_date", "week"], suffixes=("_with", "_without"))
    ig = {}
    for v in R.VAL_WEEKS + ["pooled"]:
        q = m if v == "pooled" else m[m["week"] == v]
        y = q["label_with"].to_numpy(int)
        ig[v] = {"rows": int(len(q)), "cases": int(y.sum())}
        if 0 < y.sum() < len(y):
            ig[v].update({"auc_with": float(roc_auc_score(y, q["score_with"])), "auc_without": float(roc_auc_score(y, q["score_without"]))})
            for k in ("auc_with", "auc_without"):
                rows.append(G.row(STUDY, "9b AUC inside the virtual-machine validation rows (seed-averaged)", k.replace("auc_", "trained "), v, "auc", ig[v][k], "information", SRC))
        rows.append(G.row(STUDY, "9b virtual-machine validation rows", "cases", v, "count", ig[v]["cases"], "information", SRC))
    res["in_group"] = ig
    G.add_rows(rows)
    G.save("step9_vms", res)
    G.log("9b", res["on_R1_rows"], ig)
    tm.done()


if __name__ == "__main__":
    main()
