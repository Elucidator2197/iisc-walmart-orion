#!/usr/bin/env python3
"""v5 knowledge graph (run_all stage 14, RQ3): case-based graph on the v5 examples, and its suggested fix against
always giving the most common fix. Writes reports/v5/kg/ and models/v5/kg/ only.

  python3 scripts/v5_kg.py [--run DIR]

Graph: one node per device-health training case (W35-W39, ticket with a known fix category), linked to factor nodes
of its PC as of the window end - hardware model, OS, every driver (name + version) present, and every reading whose
window mean is above the 80th percentile of the training rows (v4 study 4 chose method 'cases', symptom percentile 80,
k = 30). Suggested fix for a scored device-health ticket: the most common fix among its k = 30 training cases with the
most shared factors (Jaccard). Baseline: always the most common fix of the training cases. Scored on the locked test
(W40-W41) and the live check (W42-W43) device-health tickets with a known fix.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

OUT = SP.outputs()
REPORTS, MODELS = OUT["reports"] / "kg", OUT["models"] / "kg"
K, PCT = 30, 80
DRIVERS = f"'{C.DAILY / 'extra' / 'device_drivers_daily_detail'}/*.parquet'"


def factors(cases, thresholds):
    """{row index: set of factor names} for the cases (host, end_day, profile codes, feature means)."""
    con = duckdb.connect(config={"threads": 8})
    k = cases[["host"]].copy()
    k["id"] = np.arange(len(k))
    k["end_date"] = [F.from_day(d) for d in cases["end_day"]]
    con.register("K", k)
    drv = con.execute(f"""SELECT K.id, list(DISTINCT d.driver_name || '|' || coalesce(d.driver_version, '')) AS drivers
        FROM K JOIN {DRIVERS} d ON d.pc_key = K.host
        WHERE TRY_CAST(d.first_seen AS DATE) <= K.end_date AND TRY_CAST(d.last_seen AS DATE) >= K.end_date - INTERVAL 7 DAY
        GROUP BY 1""").df().set_index("id")["drivers"]
    out = []
    for i, r in enumerate(cases.itertuples(index=False)):
        f = {f"model:{getattr(r, 'profile_model')}", f"os:{getattr(r, 'profile_os')}"}
        f |= {f"drv:{d}" for d in (drv.get(i) if i in drv.index else [])}
        f |= {f"sym:{m}" for m, th in thresholds.items() if getattr(r, m.replace("__", "__"), np.nan) > th}
        out.append(f)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_kg"))
    ap.add_argument("--dev", action="store_true", help="development check: memory W35-W38, queries W39 (no test weeks)")
    args = ap.parse_args()
    run = Path(args.run)
    global REPORTS, MODELS
    if args.dev:
        REPORTS, MODELS = run / "dev_reports", run / "dev_models"
    run.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    t = json.loads(OUT["tuned_params"].read_text())["window"] if OUT["tuned_params"].exists() else \
        {"lookback": C.LOOKBACK, "min_coverage": C.MIN_COVERAGE}
    frame, _ = V5.build(lookback=t["lookback"], min_coverage=t["min_coverage"], include_test=not args.dev,
                        log=lambda *x: None)
    if args.dev:                      # W39 training cases play the scored role; the memory is W35-W38
        frame["known_problem"] = False
        frame.loc[frame["week"] == "2026-W39", "role"] = "test"
    frame["end_day"] = [F.to_day(r) - C.GAP for r in frame["ref_date"]]
    means = [c for c in C.FEATURE_COLS if c.endswith("__mean")]
    train = frame[frame["role"] == "train"]
    thresholds = {m: float(np.nanpercentile(train[m], PCT)) for m in means}
    known = lambda d: d[(d["label_hw"] == 1) & ~d["resolution"].isin(["None", "Unresolved / other"])]   # noqa: E731
    cases = known(train).reset_index(drop=True)
    cf = factors(cases, thresholds)
    fix = cases["resolution"].to_numpy()
    common = pd.Series(fix).value_counts().idxmax()
    nodes = set().union(*cf)
    res = {"cases": int(len(cases)), "factor_nodes": int(len(nodes)), "edges": int(sum(len(f) for f in cf)),
           "most_common_fix": common, "k": K, "symptom_percentile": PCT, "groups": {}}
    for role, name in ((("test", "dev check W39 (memory W35-W38)"),) if args.dev else
                       (("test", "locked test W40-W41"), ("live", "live check W42-W43"))):
        q = known(frame[(frame["role"] == role) & ~frame["known_problem"]]).reset_index(drop=True)
        if not len(q):
            continue
        qf = factors(q, thresholds)
        sugg = []
        for f in qf:
            sim = np.array([len(f & c) / max(1, len(f | c)) for c in cf])
            top = np.argsort(-sim, kind="mergesort")[:K]
            sugg.append(pd.Series(fix[top]).value_counts().idxmax())
        y = q["resolution"].to_numpy()
        ok_kg, ok_base = np.asarray(sugg) == y, y == common
        lo, hi = EV.wilson_ci(int(ok_kg.sum()), len(y))
        blo, bhi = EV.wilson_ci(int(ok_base.sum()), len(y))
        res["groups"][name] = {"tickets": int(len(y)), "kg_accuracy": float(ok_kg.mean()), "kg_ci": [lo, hi],
                               "baseline_accuracy": float(ok_base.mean()), "baseline_ci": [blo, bhi],
                               "mcnemar": EV.mcnemar_test(ok_kg, ok_base)}
        print(name, res["groups"][name], flush=True)
    pd.DataFrame({"host": cases["host"], "ref_date": cases["ref_date"], "fix": fix,
                  "factors": [sorted(f) for f in cf]}).to_parquet(MODELS / "kg_cases.parquet", index=False)
    (REPORTS / "results.json").write_text(json.dumps(res, indent=1, default=str))
    (run / "kg.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
