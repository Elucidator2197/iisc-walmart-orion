#!/usr/bin/env python3
"""Prompt 11g step 0f: frame R1 on the rebuilt data, W05-W39; examples and device-health cases per week, the purge per
fold, and the R1 baseline (v6 Random Forest at 45 / 7, seeds 0, 1, 2). Also confirms the ServiceNow DATE_FILTER.
Writes runs/2026-10-25_11g/step0f_frame.json and results rows."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402
from orion_ew.common import config as C  # noqa: E402

STUDY = "11g step 0f frame R1"


def main():
    tm = G.Timer(STUDY)
    f, x, st = R.build({}, "R1")
    per = f.groupby(["week", "part"]).agg(examples=("host", "size"), cases=("label_hw", "sum"), pcs=("host", "nunique")).reset_index()
    purge = {v: int(f[f"purge_{v}"].sum()) for v in R.VAL_WEEKS}
    sn = C.cfg("servicenow")["DATE_FILTER"]
    res = {"rows": int(len(f)), "cases": int(f["label_hw"].sum()), "per_week": per.to_dict("records"), "purged_rows_per_fold": purge,
           "dropped_low_coverage": st["dropped_low_coverage"], "sat_stats": st["sat"], "v6_stats": st["v6"], "servicenow_DATE_FILTER": sn}
    G.add_rows([G.row(STUDY, "R1 examples per week", r["part"], r["week"], m, int(r[m]), "built", "runs/2026-10-25_11g/step0f_frame.json")
                for r in res["per_week"] for m in ("examples", "cases")]
               + [G.row(STUDY, "Saturday rows left out of the fold (answer window reaches the validation week)", "purge", v, "rows", n, "rule",
                        "runs/2026-10-25_11g/step0f_frame.json") for v, n in purge.items()])
    out = {}
    for sd in (0, 1, 2):
        r = R.run("R1", f, x, ref=(f, x), study=STUDY, seed=sd)
        R.log_variant(r, STUDY, "R1 baseline: 135 inputs, v6 Random Forest, 45 / 7", "R1")
        out[sd] = [fo["ref"]["auc"] for fo in r["folds"]]
    res["baseline_auc_by_seed"] = out
    res["baseline_mean_by_seed"] = {k: float(np.mean(v)) for k, v in out.items()}
    G.save("step0f_frame", res)
    print(per.to_string())
    print(purge, res["baseline_mean_by_seed"], sn)
    tm.done({"rows": res["rows"], "cases": res["cases"]})


if __name__ == "__main__":
    main()
