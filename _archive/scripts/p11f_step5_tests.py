#!/usr/bin/env python3
"""Prompt 11f step 5: train with and without each judgement call (and each rule found broken) on the fleet folds.

Frames (scripts/p11f_common.py): R0 = Prompt 11c's training frame rebuilt on the current data; every variant changes
one rule. All variants are scored on R0's validation rows (W36-W39, the v6 design: the same rows and labels for
every variant) and on their own validation rows; groups added to the population are also scored inside the group.

  A. Bugs and inconsistencies found in step 1 (corrected for correctness; the score change is reported, not used to
     decide): B_asfound (W34 tickets missing, as 11c built it), C_labels_v5, C_serial, C_phys_sat, C_purge (Saturday
     rows whose label window reaches the validation week left out of that fold), R1 = all four corrections.
  B. Judgement calls, each against R1 (switch only if mean gain >= 0.008 and better on >= 3 of 4 folds on R0's
     validation rows - Prompt 11d's switching rule): virtual machines in, other chassis / OS unknown in, retired PCs
     out, clean-PC hold-out 0, every device-health ticket a positive, no text-name links, physical damage not left
     out, known-problem rows out of training, W35-W39 tickets from 1 Jun, healthy hash salted by week, no W23-W34 rows.
  C. Model / window checks behind Prompt 11c's choice (F3: its contest ran Random Forest at depth 10): Random Forest
     depth 10 / unlimited and Extra Trees at 45 and 90 days on R1; Extra Trees 90 days on R0 (leak) vs R1.
Post-hoc on the saved predictions: R0 validation rows without known-problem rows; without text-linked positives;
inside groups pooled over the 4 folds.
Writes runs/2026-10-24_11f/variants/*.json, predictions/11f_step_5/*.parquet, step5_tests.json, results rows.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11f_common as P  # noqa: E402

RUN = P.RUN
STUDY = "11f step 5"
FIX = {"sat_label": "v5", "sat_links": P.V6_LINKS, "sat_phys_excl": True, "sat_purge": True}
NO_TEXT_SAT = ("full name", "short name", "serial")
RF10 = {"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": 10, "clf__max_features": "sqrt",
                                                 "clf__min_samples_leaf": 5, "clf__n_estimators": 400}, "missing": "donor"}
ET = {"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced", "clf__max_depth": None, "clf__min_samples_leaf": 5,
                                             "clf__n_estimators": 400}, "missing": "donor"}


def frames():
    return {
        "R0": ({}, "Prompt 11c's frame rebuilt (W34 tickets restored)"),
        "B_asfound": ({"drop_w34_tickets": True}, "as Prompt 11c built it: W34 tickets (17-23 Aug) missing"),
        "C_labels_v5": ({"sat_label": "v5"}, "W23-W34 labels v5 (as W35-W39) instead of v4"),
        "C_serial": ({"sat_links": P.V6_LINKS}, "W23-W34 serial links added (as W35-W39)"),
        "C_phys_sat": ({"sat_phys_excl": True}, "W23-W34 physical-damage PCs left out (as W35-W39)"),
        "C_purge": ({"sat_purge": True}, "Saturday rows whose label window reaches the validation week left out of that fold"),
        "R1": (FIX, "all four corrections (v5 labels, serial links, physical damage left out, fold-safe label windows)"),
        "J_vm": ({**FIX, "pop_extra": ("virtual machine",)}, "virtual machines in the population"),
        "J_other": ({**FIX, "pop_extra": ("chassis type not among store PCs", "not Windows")},
                    "Windows PCs of the other chassis types and OS-unknown PCs in the population"),
        "J_retired_out": ({**FIX, "sat_pop_base": "in"}, "retired PCs (active Feb-Jul, gone by 27 Jul) out of the population"),
        "J_share0": ({**FIX, "v6_share": 0.0}, "no clean PCs held out for the test pool (clean_pc_test_share 0)"),
        "J_allDH": ({**FIX, "v6_all_dh": True}, "W35-W39: every device-health ticket a positive (one per PC per week)"),
        "J_notext": ({**FIX, "sat_links": NO_TEXT_SAT, "v6_links": NO_TEXT_SAT}, "no text-name links (training labels)"),
        "J_phys_kept": ({**FIX, "sat_phys_excl": False, "v6_phys_excl": False}, "physical-damage PCs kept (as non-device-health)"),
        "J_v6from_jun": ({**FIX, "v6_from": pd.Timestamp("2026-06-01")}, "W35-W39 first tickets judged on tickets from 1 Jun"),
        "J_salt": ({**FIX, "sat_salt_by_week": True}, "W23-W34 healthy sample salted by week (other PCs each week)"),
        "J_nosat": ({**FIX, "no_sat": True}, "no W23-W34 rows (W35-W39 only, as v6)"),
    }


def main():
    tm = P.Timer("11f step 5 tests")
    res = {"variants": {}, "comparisons": {}}
    F = {}
    tb = P.Timer("11f step 5 build frames")
    for name, (o, what) in frames().items():
        f, x, st = P.build(o, name)
        F[name] = (f, x, st, what)
        P.log(f"{name}: {len(f):,} rows, {int(f['label_hw'].sum()):,} device health ({what})")
    tb.done({"frames": len(F)})
    reg = P.registry()
    vm = set(reg.loc[reg["exclusion"] == "virtual machine", "pc_key"])
    oth = set(reg.loc[reg["exclusion"].isin(["chassis type not among store PCs", "not Windows"]), "pc_key"])
    f0, x0 = F["R0"][0], F["R0"][1]
    ref = (f0, x0)
    fv, xv = F["J_vm"][0], F["J_vm"][1]
    fo, xo = F["J_other"][0], F["J_other"][1]
    mv, mo = fv["host"].isin(vm).to_numpy(), fo["host"].isin(oth).to_numpy()
    extra = {"virtual machines": (fv[mv].reset_index(drop=True), xv[mv]), "other chassis / OS unknown": (fo[mo].reset_index(drop=True), xo[mo])}
    out = {}
    for name, (f, x, st, what) in F.items():
        t0 = time.time()
        kw = {}
        if name in ("R1",):
            kw["extra_eval"] = extra
        if name == "J_vm":
            kw["groups"] = {"virtual machines": vm}
        if name == "J_other":
            kw["groups"] = {"other chassis / OS unknown": oth}
        out[name] = P.run_variant(name, f, x, ref=ref, study=STUDY, **kw)
        out[name]["what"] = what
        out[name]["seconds_total"] = round(time.time() - t0, 1)
    # known-problem rows out of training (a training filter on R1)
    f1, x1 = F["R1"][0], F["R1"][1]
    out["J_known_out"] = P.run_variant("J_known_out", f1, x1, ref=ref, study=STUDY,
                                       train_filter=lambda f, v: ~f["known"].to_numpy(bool))
    out["J_known_out"]["what"] = "known-problem rows (a ticket in the 14 days up to the window end) out of training"
    # model / window checks
    for name, cfg, span, base in (("M_rf10_45", RF10, 42, "R1"), ("M_et_45", ET, 42, "R1"), ("M_rf_90", None, 87, "R1"),
                                  ("M_rf10_90", RF10, 87, "R1"), ("M_et_90", ET, 87, "R1"), ("M_et_90_R0", ET, 87, "R0")):
        o = frames()[base][0]
        f, x, st = P.build(o, base, span=span)
        fr, xr, _ = P.build({}, "R0", span=span)
        if span != 42:              # the same rows as at 42 days (rows with >= 7 days in the 43-day window), so gains are paired
            f, x = align(f, x, F[base][0])
            fr, xr = align(fr, xr, F["R0"][0])
        out[name] = P.run_variant(name, f, x, ref=(fr, xr), study=STUDY, cfg=cfg)
        out[name]["what"] = f"{(cfg or P.CFG)['algorithm']} depth {(cfg or P.CFG)['params'].get('clf__max_depth')} at span {span} on {base}"
    # baselines at 90 days for the model checks: R1 RF at span 87 is M_rf_90
    cmp = {}
    pairs = [("B_asfound", "R0"), ("C_labels_v5", "R0"), ("C_serial", "R0"), ("C_phys_sat", "R0"), ("C_purge", "R0"), ("R1", "R0")]
    pairs += [(n, "R1") for n in out if n.startswith("J_")]
    pairs += [("M_rf10_45", "R1"), ("M_et_45", "R1"), ("M_rf_90", "R1"), ("M_rf10_90", "M_rf_90"), ("M_et_90", "M_rf_90"),
              ("M_et_90_R0", "M_et_90")]
    for a, b in pairs:
        what = out[a].get("what", a)
        rule = "correction (reported)" if a.startswith(("B_", "C_")) or a == "R1" else "switch rule (>= 0.008, >= 3/4)"
        c = P.compare(out[a], out[b], a, STUDY, what, a)
        c["rule"] = rule
        if rule.startswith("switch"):
            c["decision"] = "switch" if (c["mean_gain_ref"] >= P.SWITCH and c["better_folds_ref"] >= 3) else "keep the current rule"
        else:
            c["decision"] = "corrected"
        cmp[f"{a} vs {b}"] = c
        P.add_rows([P.row(STUDY, what, f"{a} vs {b}", "decision", "rule", 1, f"{c['decision']} ({rule})",
                          f"runs/2026-10-24_11f/variants/{a}.json")])
    # post-hoc subsets of R0's validation rows
    post = posthoc(out, F)
    res["variants"] = {k: {kk: vv for kk, vv in v.items() if kk != "folds"} | {"folds": v["folds"]} for k, v in out.items()}
    res["comparisons"] = cmp
    res["posthoc"] = post
    P.save("step5_tests", res)
    tm.done({"variants": len(out)})


def align(f, x, g):
    k = ["host", "ref_date", "week"]
    m = f[k].merge(g[k].drop_duplicates().assign(_in=True), on=k, how="left")["_in"].fillna(False).to_numpy(bool)
    return f[m].reset_index(drop=True), x[m]


def posthoc(out, F):
    """AUC on subsets of R0's validation rows from the saved predictions."""
    d = P.PRED / STUDY.replace(" ", "_")
    f0 = F["R0"][0]
    t = P.tickets().set_index("number")
    lab = f0[["host", "ref_date", "week", "incident_number", "known"]].copy()
    lab["link"] = lab["incident_number"].map(t["link"]).fillna("")
    res = {}
    for name in ("R0", "R1", "J_known_out", "J_notext", "C_purge"):
        p = pd.read_parquet(d / f"{name}.parquet")
        p = p[p["eval"] == "ref"].merge(lab, left_on=["pc_key", "ref_date", "week"], right_on=["host", "ref_date", "week"], how="left")
        r = {}
        for v in P.VAL_WEEKS:
            q = p[p["week"] == v]
            nk = q[~q["known"].fillna(False).astype(bool)]
            nt = q[~((q["label"] == 1) & (q["link"] == "text name"))]
            r[v] = {"auc_all": float(roc_auc_score(q["label"], q["score"])),
                    "auc_without_known_problem_rows": float(roc_auc_score(nk["label"], nk["score"])),
                    "known_problem_rows": int(q["known"].fillna(False).sum()),
                    "auc_without_text_linked_positives": float(roc_auc_score(nt["label"], nt["score"])),
                    "text_linked_positives": int(((q["label"] == 1) & (q["link"] == "text name")).sum())}
        res[name] = r
        P.add_rows([P.row(STUDY, "post-hoc subsets of R0's validation rows", f"{name}: {k}", v, "auc" if k.startswith("auc") else "count",
                          vv, "information", "runs/2026-10-24_11f/step5_tests.json") for v, d_ in r.items() for k, vv in d_.items()])
    # groups pooled over folds
    for name, g in (("J_vm", "virtual machines"), ("J_other", "other chassis / OS unknown")):
        p = pd.read_parquet(d / f"{name}.parquet")
        reg = P.registry()
        grp = set(reg.loc[reg["exclusion"].isin(["virtual machine"] if name == "J_vm" else ["chassis type not among store PCs", "not Windows"]), "pc_key"])
        q = p[(p["eval"] == "own") & p["pc_key"].isin(grp)]
        r1 = pd.read_parquet(d / "R1.parquet")
        q1 = r1[r1["eval"] == f"extra {g}"]
        res[f"{name} pooled"] = {"rows": int(len(q)), "dh": int(q["label"].sum()),
                                 "auc_trained_with_group": float(roc_auc_score(q["label"], q["score"])) if 0 < q["label"].sum() < len(q) else None,
                                 "auc_R1_model_trained_without": float(roc_auc_score(q1["label"], q1["score"])) if len(q1) and 0 < q1["label"].sum() < len(q1) else None}
        P.add_rows([P.row(STUDY, f"{g}: inside the group, 4 validation weeks pooled", f"{name}: {k}", "W36-W39 pooled",
                          "auc" if k.startswith("auc") else "count", v, "information", "runs/2026-10-24_11f/step5_tests.json")
                    for k, v in res[f"{name} pooled"].items() if v is not None])
    return res


if __name__ == "__main__":
    main()
