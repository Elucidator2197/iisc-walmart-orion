#!/usr/bin/env python3
"""Pull artefacts in the v5 tests (step 1 of 23 Oct). Uses the SAVED predictions of the one locked-test scoring
(reports/v5/locked_test/<date>/predictions.parquet); nothing is retrained or rescored.

  python3 scripts/v5_pull_artifacts.py [--run DIR]

* Pull of each PC, from the core telemetry's `pulls` column: store = in the store pulls the training PCs come from
  (option_a, option_a_topup, sep_incident_pull, sep_controls); new_or_text = only in the 22 Oct new_pcs / text_pcs
  pulls (PCs pulled because they had new tickets); fresh = fresh_controls.
* Locked test and live check, all PCs vs store PCs only: v5, PC-model baseline and v4 ROC-AUC with 95% bootstrap
  intervals, and DeLong v5 vs v4.
* Live-check pull check: a quick check model (Hist Gradient Boosting, not the product model) on the 135 inputs tells
  new_or_text negatives from store negatives, 5-fold CV ROC-AUC and the 5 inputs that separate them most.
Writes reports/v5/pull_artifacts.json and the run folder.
"""

import argparse
import glob
import json
import sys
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402

STORE = {"option_a", "option_a_topup", "sep_incident_pull", "sep_controls"}


def pull_kind():
    p = duckdb.connect().execute("SELECT pc_key, string_agg(DISTINCT pulls, '+') AS pulls "
                                 "FROM 'data/daily/telemetry/*.parquet' GROUP BY 1").df()

    def kind(s):
        s = set(str(s).split("+"))
        return "store" if s & STORE else "fresh" if "fresh_controls" in s else \
            "new_or_text" if s & {"new_pcs", "text_pcs"} else "other"
    return p.set_index("pc_key")["pulls"].map(kind)


def auc(y, s):
    ok = ~np.isnan(s)
    y, s = y[ok], s[ok]
    if len(np.unique(y)) < 2:
        return None
    a = EV.auc_with_ci(y, s, n_boot=1000)
    return {"auc": round(a["value"], 4), "ci": [round(a["ci_low"], 4), round(a["ci_high"], 4)], "n": int(len(y)),
            "positives": int(y.sum())}


def block(d):
    y = d["label_hw"].to_numpy(int)
    r = {m: auc(y, d[c].to_numpy(float)) for m, c in (("v5", "score_v5"), ("pc_model_baseline", "score_model_rate"),
                                                      ("v4", "score_v4"))}
    ok = d["score_v4"].notna().to_numpy()
    if ok.any() and len(np.unique(y[ok])) == 2:
        t = EV.delong_test(y[ok], d["score_v5"].to_numpy(float)[ok], d["score_v4"].to_numpy(float)[ok])
        r["delong_v5_vs_v4_p"] = t.get("p_value", t.get("p"))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_pull_artifacts"))
    run = Path(ap.parse_args().run)
    run.mkdir(parents=True, exist_ok=True)
    src = sorted(glob.glob(str(ROOT / "reports/v5/locked_test/*/predictions.parquet")))[-1]
    p = pd.read_parquet(src)
    p["pull"] = p["host"].map(pull_kind()).fillna("other")
    res = {"source": str(Path(src).relative_to(ROOT)), "examples_by_role_and_pull": {}, "groups": {}}
    for (role, k), d in p.groupby(["role", "pull"]):
        res["examples_by_role_and_pull"][f"{role} / {k}"] = {"examples": int(len(d)), "device_health": int(d["label_hw"].sum())}
    for role, name in (("test", "locked test W40-W41"), ("live", "live check W42-W43")):
        d = p[p["role"] == role]
        for sub, sel in (("all PCs", d), ("store PCs", d[d["pull"] == "store"])):
            res["groups"][f"{name}: {sub}"] = block(sel)
            res["groups"][f"{name}: {sub}, unseen"] = block(sel[~sel["seen"]])
            res["groups"][f"{name}: {sub}, vs clean negatives"] = block(sel[(sel["label_hw"] == 1) | (sel["label_any"] == 0)])
    # live-check pull check: new_or_text negatives vs store negatives on the 135 inputs
    from build_splits import pull_check
    t = json.loads((ROOT / "artifacts/v5/tuned_params.json").read_text())["window"]
    frame, _ = V5.build(lookback=t["lookback"], min_coverage=t["min_coverage"], include_test=True, log=lambda *x: None)
    live = frame[(frame["role"] == "live") & (frame["label_hw"] == 0) & ~frame["known_problem"]].copy()
    live["pull"] = live["host"].map(pull_kind()).fillna("other")
    pc = pull_check(live[live["pull"] == "new_or_text"], live[live["pull"] == "store"])
    pc = {("new_or_text_negatives" if k == "fresh_negatives" else "store_negatives" if k == "unseen_locked_test_negatives"
           else k): v for k, v in pc.items()}
    res["live_pull_check"] = pc
    (ROOT / "reports/v5/pull_artifacts.json").write_text(json.dumps(res, indent=1, default=str))
    (run / "pull_artifacts.json").write_text(json.dumps(res, indent=1, default=str))
    for k, v in res["examples_by_role_and_pull"].items():
        print(f"{k:<28} {v}")
    for g, v in res["groups"].items():
        print(f"{g:<58} " + " | ".join(f"{m} {x['auc']} {x['ci']}" if isinstance(x, dict) else f"{m} {x}"
                                        for m, x in v.items() if x is not None))
    print("live pull check:", {k: v for k, v in pc.items() if k != "top5_inputs"},
          [(x["input"], x["auc_drop_when_permuted"]) for x in pc["top5_inputs"]])


if __name__ == "__main__":
    main()
