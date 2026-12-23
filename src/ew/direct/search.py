"""Generic random search over the grid of configs/algorithms.yaml for ANY part, with 5-fold cross-validation by week on the TRAINING weeks only (the five folds of two weeks of the frame; the
validation weeks W32-W36 are never touched). Step 21 only calls it:

    python -m ew.run --search --experiment direct_v1_A3r --part classifier --algo xgboost --n-iter 30

A part is searched through an adapter that knows how to score one setting on the five folds:
  ClassifierAdapter  one classifier per issue, mean weighted ROC-AUC over issues and folds (the held-out two weeks, fitted on the other eight)
  DetectorAdapter    the detector is fitted on the healthy rows of the other weeks and scored on the held-out weeks; weighted ROC-AUC against 'a ticket of any of the issues followed'
  KG                 needs the graph of tickets and fixes (built in a later step): refused until its adapter exists
The run is registered like any other (results/runs/<run_id>/, one row in the index with kind 'search').
"""

from __future__ import annotations

import itertools
import time
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from ew import algos
from ew.direct import config as CF
from ew.direct import data as DT
from ew.direct import pipeline as PL
from ew.direct import registry as RG
from ew.frame_v3b import settings as ST


def sample_settings(grid: Dict[str, List[Any]], n: int, seed: int, include: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """n distinct random settings from the grid (all of them when the grid is smaller); the setting `include` (the default) is always the first."""
    keys = sorted(grid)
    size = int(np.prod([len(grid[k]) for k in keys])) if keys else 1
    rng = np.random.RandomState(seed)
    out: List[Dict[str, Any]] = []
    seen = set()
    if include:
        out.append(dict(include))
        seen.add(tuple(include.get(k) for k in keys))
    if size <= n:
        combos = [dict(zip(keys, v)) for v in itertools.product(*[grid[k] for k in keys])]
        rng.shuffle(combos)
        for c in combos:
            if tuple(c.get(k) for k in keys) not in seen:
                out.append(c)
                seen.add(tuple(c.get(k) for k in keys))
        return out
    guard = 0
    while len(out) < n and guard < 100 * n:
        guard += 1
        c = {k: grid[k][rng.randint(len(grid[k]))] for k in keys}
        t = tuple(c[k] for k in keys)
        if t in seen:
            continue
        seen.add(t)
        out.append(c)
    return out


class ClassifierAdapter:
    part = "classifier"

    def __init__(self, cfg: Dict[str, Any]):
        self.cfg = cfg
        self.train = DT.load_block(int(cfg["gap"]), "train", cfg["groups"])
        self.cols = PL.input_columns(self.train)
        self.X = self.train[self.cols].to_numpy(float)
        self.folds = ST.fv()["oof_folds"]

    def score(self, algo: str, params: Dict[str, Any], seed: int) -> Dict[str, Any]:
        t0 = time.time()
        w = self.train["weight"].to_numpy(float)
        aucs: List[float] = []
        for i in range(len(ST.targets())):
            y = self.train[f"t{i}"].to_numpy(int)
            for fold, weeks in self.folds.items():
                held = self.train["wk"].isin(weeks).to_numpy()
                if y[held].sum() == 0 or y[~held].sum() < 3:
                    continue
                clf = algos.build("classifier", algo, params, seed).fit(self.X[~held], y[~held], None)
                aucs.append(float(roc_auc_score(y[held], clf.predict_proba(self.X[held]), sample_weight=w[held])))
        return {"cv_roc_auc": float(np.mean(aucs)) if aucs else float("nan"), "n_scored_folds": len(aucs), "seconds": time.time() - t0}


class DetectorAdapter:
    part = "detector"

    def __init__(self, cfg: Dict[str, Any]):
        self.cfg = cfg
        self.train = DT.load_block(int(cfg["gap"]), "train", cfg["groups"])
        self.cols = PL.input_columns(self.train)
        self.X = self.train[self.cols].to_numpy(float)
        self.folds = ST.fv()["oof_folds"]

    def score(self, algo: str, params: Dict[str, Any], seed: int) -> Dict[str, Any]:
        t0 = time.time()
        y = self.train["label"].to_numpy(int)
        w = self.train["weight"].to_numpy(float)
        aucs = []
        for fold, weeks in self.folds.items():
            held = self.train["wk"].isin(weeks).to_numpy()
            healthy = ~held & (y == 0)
            det = algos.build("detector", algo, params, seed).fit(self.X[healthy])
            aucs.append(float(roc_auc_score(y[held], det.score(self.X[held]), sample_weight=w[held])))
        return {"cv_roc_auc": float(np.mean(aucs)), "n_scored_folds": len(aucs), "seconds": time.time() - t0}


ADAPTERS = {"classifier": ClassifierAdapter, "detector": DetectorAdapter}


def run_search(experiment: str, part: str, algo: Optional[str], n_iter: int, seed: int = 0, log=CF.log) -> str:
    if part not in ADAPTERS:
        raise NotImplementedError(f"no search adapter for part '{part}' yet: the knowledge-graph ranker needs the graph (a later step adds KGAdapter)")
    cfg = CF.resolve(experiment, algo=None)
    name = algo or cfg["resolved"][part]["algo"]
    spec = algos.spec(part, name)
    grid = spec.get("grid") or {}
    default = algos.resolve_params(part, name, "default")
    base = {k: v for k, v in default.items() if k in grid}
    fixed = algos.resolve_params(part, name, {})
    settings = sample_settings(grid, n_iter, seed, include=base)
    ST.check_disk(f"search {experiment}")
    log(f"search {part}/{name} on {experiment} (input set {cfg['input_set']}): {len(settings)} settings x 5 folds by week on the training weeks; estimate = settings x folds x issues fits, no validation week is read")
    ad = ADAPTERS[part](cfg)
    rows = []
    for n, s in enumerate(settings):
        params = {**fixed, **s}
        r = ad.score(name, params, int(cfg["seed"]))
        rows.append({"trial": n, **{f"param_{k}": v for k, v in s.items()}, **r})
        log(f"  trial {n}: {s} -> cv ROC-AUC {r['cv_roc_auc']:.4f} ({r['seconds']:.0f} s)")
    df = pd.DataFrame(rows).sort_values("cv_roc_auc", ascending=False).reset_index(drop=True)
    run_id = RG.new_run_id(f"search_{part}_{name}_{experiment}")
    d = RG.run_dir(run_id)
    df.to_csv(d / "trials.csv", index=False)
    best = settings[int(rows[int(df.iloc[0]["trial"])]["trial"])]
    RG.write_json(d / "run.json", {"run_id": run_id, "kind": "search", "part": part, "algorithm": name, "experiment": experiment, "input_set": cfg["input_set"], "n_settings": len(settings), "seed": seed,
                                   "best_setting": best, "best_cv_roc_auc": float(df.iloc[0]["cv_roc_auc"]), "fixed": fixed, "grid": grid, "library_versions": RG.versions()})
    RG.write_yaml(d / "config.yaml", cfg)
    RG.append_index({"run_id": run_id, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "search", "experiment": experiment, "architecture": cfg["architecture"], "input_set": cfg["input_set"],
                     "algorithm_json": RG.json.dumps({part: name}), "params_json": RG.json.dumps({part: best}), "alert_setup_json": RG.json.dumps(cfg.get("alert") or {}), "scaling": cfg["scaling"], "seed": seed,
                     "status": "ok", "roc_auc_mean": float(df.iloc[0]["cv_roc_auc"]), "frame": DT.FRAME})
    log(f"search written to results/runs/{run_id}; best cv ROC-AUC {df.iloc[0]['cv_roc_auc']:.4f} with {best}")
    return run_id
