"""docs/build_log/ALGORITHMS.csv and .md: the algorithm of every part of the build, its library and version, every parameter with its value and where the value comes from, and the seed.
Read from configs/algorithms.yaml, the experiments and the registered runs (run.json); the effective library defaults of XGBoost are read from the booster configuration of a tiny fit."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew import algos
from ew.core import paths
from ew.direct import config as CF
from ew.direct import registry as RG


def xgb_effective(used: Dict[str, Any]) -> Dict[str, Any]:
    """The values in force in the booster for the setting that was run (a 2-tree fit on random data with the same parameters), so that every library default shows next to the set values."""
    import xgboost as xgb
    rng = np.random.RandomState(0)
    X, y = rng.randn(200, 5), (rng.rand(200) < 0.3).astype(int)
    p = {k: v for k, v in used.items() if k not in ("balance", "n_estimators", "n_jobs")}
    m = xgb.XGBClassifier(n_estimators=2, n_jobs=1, **p).fit(X, y)
    cfg = json.loads(m.get_booster().save_config())
    out: Dict[str, Any] = {}
    gb = cfg["learner"]["gradient_booster"]
    for k, v in gb["tree_train_param"].items():
        out[k] = v
    out["booster"] = gb["name"]
    out["objective"] = cfg["learner"]["objective"]["name"]
    out["base_score"] = cfg["learner"]["learner_model_param"]["base_score"]
    for k in ("max_bin", "sampling_method", "grow_policy"):
        pass
    return out


def build() -> pd.DataFrame:
    rows: List[Dict[str, Any]] = []
    idx = RG.read_index()
    idx = idx[(idx["status"] == "ok") & idx["experiment"].astype(str).str.startswith("direct_v1") & (idx["kind"] == "experiment")]
    seen = set()
    for _, r in idx.sort_values("date").iterrows():
        algo = json.loads(r["algorithm_json"])["classifier"]
        if algo in seen:
            continue
        seen.add(algo)
        run = json.loads((RG.runs_root() / r["run_id"] / "run.json").read_text())
        spec = algos.spec("classifier", algo)
        ver = run["library_versions"]
        lib = spec["library"]
        libver = ver.get({"scikit-learn": "sklearn"}.get(lib, lib), "unknown")
        used = run["parts"]["classifier"]["params"]
        resolved = run["resolved_library_parameters_issue_0"]
        src = {k: "fixed (configs/algorithms.yaml)" for k in (spec.get("fixed") or {})}
        src.update({k: "default setting (configs/algorithms.yaml)" for k in (spec.get("default") or {})})
        for k, v in used.items():
            rows.append({"part": "classifier", "algorithm": algo, "library": lib, "library_version": libver, "parameter": k, "value": json.dumps(v), "source": src.get(k, "setting"), "seed": run["seed"],
                         "experiment_example": r["experiment"]})
        done = set(used)
        for k, v in resolved.items():
            kk = k.replace("clf__", "")
            if kk in done:
                continue
            if v is None and algo == "xgboost":
                continue
            if kk == "scale_pos_weight":
                kk, v = "scale_pos_weight (issue 0, Slow / unresponsive; every issue and fit has its own)", v
            rows.append({"part": "classifier", "algorithm": algo, "library": lib, "library_version": libver, "parameter": kk, "value": json.dumps(v), "source": "set by the pipeline or library default (resolved on the fitted object)",
                         "seed": run["seed"], "experiment_example": r["experiment"]})
        if algo == "xgboost":
            for k, v in xgb_effective(used).items():
                rows.append({"part": "classifier", "algorithm": algo, "library": lib, "library_version": libver, "parameter": f"{k} (value in force)", "value": json.dumps(v), "source": "booster configuration of the setting that was run (library default where the setting does not set it)",
                             "seed": run["seed"], "experiment_example": r["experiment"]})
            rows.append({"part": "classifier", "algorithm": algo, "library": lib, "library_version": libver, "parameter": "scale_pos_weight", "value": "\"healthy rows / case rows of each fit\"", "source": "computed in the class from the training labels of each issue",
                         "seed": run["seed"], "experiment_example": r["experiment"]})
            rows.append({"part": "classifier", "algorithm": algo, "library": lib, "library_version": libver, "parameter": "imputer", "value": "\"median (scikit-learn SimpleImputer, keep_empty_features)\"", "source": "pipeline of round 2",
                         "seed": run["seed"], "experiment_example": r["experiment"]})
        rows.append({"part": "classifier", "algorithm": algo, "library": lib, "library_version": libver, "parameter": "seed (random_state)", "value": str(run["seed"]), "source": "experiment seed (project seeds[0])",
                     "seed": run["seed"], "experiment_example": r["experiment"]})
    # direct_daily_v1: the daily models (24 per family: 3 label windows x 8 issues), the same XGBoost setting
    all_idx = RG.read_index()
    all_idx = all_idx[(all_idx["status"] == "ok") & (all_idx["kind"] == "experiment")]
    for r in all_idx[all_idx["experiment"].astype(str).str.startswith("direct_daily_v1_daily_")].sort_values("date").drop_duplicates("experiment", keep="last").itertuples():
        run = json.loads((RG.runs_root() / r.run_id / "run.json").read_text())
        fam = run["family"]
        base = {"part": "classifier (daily, direct architecture)", "algorithm": "xgboost", "library": "xgboost", "library_version": run["library_versions"].get("xgboost", ""), "seed": run["seed"], "experiment_example": r.experiment}
        for k, v, src in (("family", fam, "src/ew/direct_daily/train.py FAMILIES"), ("input set", run["input_set"], "configs/input_sets.yaml"), ("models", "24 = 3 windows (1, 3, 7 days) x 8 issues", "one per issue and window"),
                          ("training rows", run["training_rows"], "25 May - 2 Aug; cases + healthy matched on day and days with readings"), ("healthy per case", run["healthy_per_case"], "the brief says 20; see DIRECT_DAILY_V1.md"),
                          ("learning_rate / max_depth / n_estimators", "0.03 / 3 / 200", "the step-16 setting (configs/algorithms.yaml)"), ("subsample / min_child_weight", "0.8 / 1", "the step-16 setting"),
                          ("scale_pos_weight", "healthy rows / case rows of each fit", "computed per model"), ("imputer", "median of the training rows (all rows, one vector per family); NaN kept for the recent-change inputs (prefix rc_)" if fam.endswith("_rc") else "median of the training rows", "XGBoost handles the kept NaN"),
                          ("purge", "a model of window w is fitted on rows with day + w <= 3 Aug", "no label reaches the validation days"), ("out-of-fold calibration folds", "5 folds of two ISO weeks (W22-23 ... W30-31)", "as step 16"),
                          ("isotonic calibration used", "fitted on the last four training weeks (W28-W31), step 0(b)", "docs/build_log/DIRECT_DAILY_V1.md"), ("weights in the fit", "none (rows unweighted)", "as step 16"),
                          ("shared data matrix", "the 8 models of a window and fold share one quantised matrix; trees identical to the plug-in (max difference 0.0)", "ew.direct_daily.train.selftest")):
            rows.append({**base, "parameter": f"{k} [{fam}]", "value": json.dumps(v), "source": src})
    for part in ("detector", "kg"):
        rows.append({"part": part, "algorithm": "(none yet)", "library": "", "library_version": "", "parameter": "", "value": "", "source": "interface only; added by a later step", "seed": "", "experiment_example": ""})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = build()
    d = paths.get_build_log_dir()
    df.to_csv(d / "ALGORITHMS.csv", index=False)
    print(df.groupby("algorithm").size())
