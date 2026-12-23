#!/usr/bin/env python3
"""Compare the reproduction run (variant v6r, run_all.py examples -> locked_test) with v6 (Prompt 12 step 8).

  python3 scripts/v6_reproduction_check.py

Checks: training examples (keys, labels, the 135 inputs), the tuning studies' decisions and fold scores (windows,
every algorithm's best setting), the settings files, and the locked-test / live-check predictions of the frozen models.
Writes reports/v6/reproduction.json and the measured time per stage (runs/<date>_v6r_<stage>/status.json).
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402

V6 = {"examples": ROOT / "data/examples_v6", "tuning": ROOT / "outputs/tuning_v6", "tuned": ROOT / "artifacts/v6/tuned_params.json",
      "locked": ROOT / "reports/v6/locked_test"}
VR = {"examples": ROOT / "data/examples_v6r_2026-10-23", "tuning": ROOT / "outputs/tuning_v6r_2026-10-23",
      "tuned": ROOT / "artifacts/v6r_2026-10-23/tuned_params.json", "locked": ROOT / "reports/v6r_2026-10-23/locked_test"}
KEY = ["host", "ref_date", "role"]


def last(p, pat):
    c = sorted(p.glob(pat))
    return c[-1] if c else None


def main():
    res = {}
    a = pd.concat([pd.read_parquet(f) for f in sorted(V6["examples"].glob("*.parquet"))])
    b = pd.concat([pd.read_parquet(f) for f in sorted(VR["examples"].glob("*.parquet"))])
    b = b[b["role"] == "train"]
    m = a.merge(b, on=KEY, how="outer", suffixes=("_a", "_b"), indicator=True)
    both = m[m["_merge"] == "both"]
    xa, xb = both[[f"{c}_a" for c in C.FEATURE_COLS]].to_numpy(float), both[[f"{c}_b" for c in C.FEATURE_COLS]].to_numpy(float)
    res["examples"] = {"v6_rows": int(len(a)), "v6r_training_rows": int(len(b)), "in_both": int(len(both)),
                       "only_v6": int((m["_merge"] == "left_only").sum()), "only_v6r": int((m["_merge"] == "right_only").sum()),
                       "labels_equal": bool((both["label_hw_a"] == both["label_hw_b"]).all()),
                       "inputs_equal": bool(np.allclose(xa, xb, equal_nan=True)),
                       "max_abs_input_difference": float(np.nanmax(np.abs(xa - xb))) if len(both) else None}
    ra, rb = last(V6["tuning"] / "runs", "*"), last(VR["tuning"] / "runs", "*")
    res["tuning"] = {"v6_run": str(ra.relative_to(ROOT)), "v6r_run": str(rb.relative_to(ROOT)) if rb else None}
    if rb:
        for k in ("1_windows", "2_predictor", "9_onset", "10_profile", "8_calibration"):
            da, db = json.loads((ra / f"{k}_results.json").read_text()), json.loads((rb / f"{k}_results.json").read_text())
            res["tuning"][k] = {"decision_equal": da["decision"] == db["decision"], "v6": da["decision"], "v6r": db["decision"]}
        pa, pb = json.loads((ra / "2_predictor_results.json").read_text()), json.loads((rb / "2_predictor_results.json").read_text())
        diffs = {n: abs((f["cv_auc"] or 0) - (pb["families"][n]["cv_auc"] or 0)) for n, f in pa["families"].items() if n in pb["families"]}
        res["tuning"]["best_cv_auc_max_difference"] = max(diffs.values())
        res["tuning"]["best_cv_auc_per_family"] = {n: [pa["families"][n]["cv_auc"], pb["families"][n]["cv_auc"]] for n in diffs}
        wa, wb = json.loads((ra / "1_windows_results.json").read_text()), json.loads((rb / "1_windows_results.json").read_text())
        res["tuning"]["windows_max_difference"] = max(abs(x["cv_auc"] - y["cv_auc"]) for x, y in zip(
            sorted(wa["rows"], key=lambda r: (r["lookback"], r["min_coverage"], r["algorithm"])),
            sorted(wb["rows"], key=lambda r: (r["lookback"], r["min_coverage"], r["algorithm"]))))
    ta, tb = json.loads(V6["tuned"].read_text()), json.loads(VR["tuned"].read_text()) if VR["tuned"].exists() else {}
    res["settings_equal"] = {k: ta.get(k) == tb.get(k) for k in ("window", "predictor", "features", "calibration")}
    pa_, pb_ = last(V6["locked"], "2*/predictions.parquet"), last(VR["locked"], "2*/predictions.parquet")
    if pb_:
        x, y = pd.read_parquet(pa_), pd.read_parquet(pb_)
        j = x.merge(y, on=["host", "ref_date", "role"], suffixes=("_a", "_b"))
        d = (j["score_v6"] - j["score_v6r"]).abs()
        from sklearn.metrics import roc_auc_score
        res["test_predictions"] = {"rows_v6": int(len(x)), "rows_v6r": int(len(y)), "matched": int(len(j)),
                                   "max_abs_score_difference": float(d.max()), "mean_abs_score_difference": float(d.mean()),
                                   "identical": bool(d.max() < 1e-9)}
        for role in ("test", "live"):
            q = j[j["role"] == role]
            res["test_predictions"][f"auc_{role}"] = [float(roc_auc_score(q["label_hw_a"], q["score_v6"])),
                                                      float(roc_auc_score(q["label_hw_a"], q["score_v6r"]))]
    times = {}
    for st in ("examples", "input_groups", "choose_settings", "train_freeze", "locked_test"):
        f = last(ROOT / "runs", f"2026-10-23_v6r_{st}*/status.json")
        if f:
            s = json.loads(f.read_text())
            times[st] = {"seconds": round(sum(c.get("seconds", 0) for c in s["commands"]), 1), "check_ok": s.get("check_ok"),
                         "run_dir": str(f.parent.relative_to(ROOT))}
    res["stage_seconds"] = times
    (ROOT / "reports/v6/reproduction.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
