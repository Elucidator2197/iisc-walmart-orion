"""Training of the sequence networks of seq_v1 (GRU, temporal CNN), scores for calibration and for the arms.

Per architecture and seed (0, 1, 2):
  stage A  fit on W22-W29, early stopping on the weighted mean ROC-AUC of W30-W31 (the last two training weeks): the best epoch;
  E*       the median of the best epochs of the seeds (the number of epochs of every later fit of that architecture);
  stage B  fit on all training rows W22-W31 for E* epochs: the validation scores (W32-W36);
  stage C  the frame's five folds by week (two weeks each): fit on the other eight weeks for E* epochs: the out-of-fold training scores.
Scores are averaged over the seeds. Files (results/seq_v1/scores/): <arch>_val.npy [validation rows, 8], <arch>_oof.npy [training rows, 8], <arch>_seeds_*.npy, <arch>_record.json, <arch>_seed<k>.pt (stage-B weights).
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.frame_v3b import settings as FS
from ew.seq_v1 import build as B
from ew.seq_v1 import settings as S

ALGO = {"GRU": "gru_seq", "TCN": "tcn_seq"}


def sdir():
    return S.sub("scores")


class Data:
    def __init__(self, sample: int = 0, light: bool = False):
        d = B.tdir()
        self.rows = pd.read_parquet(d / "rows.parquet")
        sc = json.loads((d / "scaler.json").read_text())
        mu, sd = np.array(sc["mean"], dtype=np.float32), np.array(sc["std"], dtype=np.float32)
        self.mu, self.sd = mu, sd
        if light and (d / "Xs.npy").exists():                  # a worker process: the scaled tensor is read from disk (memory-mapped)
            self.Xs = np.load(d / "Xs.npy", mmap_mode="r")
        else:
            X = np.load(d / "X.npy", mmap_mode="r")
            P = np.load(d / "P.npy", mmap_mode="r")
            n, T, F = X.shape
            self.Xs = np.empty((n, T, F + P.shape[2]), dtype=np.float16)
            for a in range(0, n, 10000):
                self.Xs[a:a + 10000, :, :F] = ((np.asarray(X[a:a + 10000], dtype=np.float32) - mu) / sd).astype(np.float16)
                self.Xs[a:a + 10000, :, F:] = P[a:a + 10000]
        self.Y = self.rows[[f"t{i}" for i in range(S.K)]].to_numpy(np.float32)
        self.w = self.rows["weight"].to_numpy(np.float32)
        self.wk = self.rows["wk"].to_numpy()
        self.tr = np.flatnonzero((self.rows["block"] == "train").to_numpy())
        self.va = np.flatnonzero((self.rows["block"] == "validation").to_numpy())
        if sample:
            rng = np.random.RandomState(0)
            self.tr = np.sort(rng.choice(self.tr, sample, replace=False))
            self.va = np.sort(rng.choice(self.va, sample // 2, replace=False))

    def save_scaled(self) -> None:
        p = B.tdir() / "Xs.npy"
        if not p.exists() or p.stat().st_size < self.Xs.nbytes:
            np.save(p, np.asarray(self.Xs))


def make(arch: str, seed: int):
    m = algos.build("classifier", ALGO[arch], None, seed)
    m.params["threads"] = 1                       # small convolutions and recurrences are fastest on one thread; the fits run in parallel processes instead
    return m


_D: Dict[str, Any] = {}


def _data() -> "Data":
    if "d" not in _D:
        _D["d"] = Data(light=True)
    return _D["d"]


def job(spec: Dict[str, Any]) -> Dict[str, Any]:
    """One fit in a worker process: spec = {arch, seed, fit (row indices), inner (row indices or None), epochs (None = early stopping), predict (row indices)}."""
    D = _data()
    t1 = time.time()
    m = make(spec["arch"], spec["seed"])
    fit, inner = spec["fit"], spec.get("inner")
    if inner is not None:
        m.fit(D.Xs[fit], D.Y[fit], D.w[fit], D.Xs[inner], D.Y[inner], D.w[inner])
    else:
        m.fit(D.Xs[fit], D.Y[fit], D.w[fit], epochs=spec["epochs"])
    out = {"key": spec["key"], "best_epoch": m.best_epoch, "history": m.history, "seconds": time.time() - t1}
    pr = spec.get("predict")
    if pr is not None:
        out["pred"] = m.predict_proba(D.Xs[pr])
    if spec.get("save"):
        import torch
        torch.save(m.net.state_dict(), spec["save"])
    return out


def run(arch: str, seeds=S.SEEDS, sample: int = 0, workers: int = 6, log=S.log) -> Dict[str, Any]:
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    t0 = time.time()
    S.check_disk(f"training {arch}")
    D = Data(sample)
    Data.save_scaled(D)
    folds = FS.fv()["oof_folds"]
    rec: Dict[str, Any] = {"arch": arch, "seeds": list(seeds), "stage_a": {}, "seconds": {}}
    a_tr = D.tr[(D.wk[D.tr] >= 22) & (D.wk[D.tr] <= 29)]
    a_in = D.tr[(D.wk[D.tr] >= S.INNER_WEEKS[0]) & (D.wk[D.tr] <= S.INNER_WEEKS[1])]
    log(f"{arch}: stage A on {len(a_tr):,} rows (W22-W29), inner validation {len(a_in):,} rows (W30-W31); {D.Xs.shape[2]} channels, {D.Xs.shape[1]} days; seeds {list(seeds)}; {workers} worker processes of one thread each")
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as ex:
        ja = [{"key": ("A", s), "arch": arch, "seed": s, "fit": a_tr, "inner": a_in} for s in seeds]
        res_a = list(ex.map(job, ja))
        best = []
        for r in res_a:
            best.append(r["best_epoch"])
            rec["stage_a"][str(r["key"][1])] = {"best_epoch": r["best_epoch"], "history": r["history"], "seconds": r["seconds"]}
            log(f"  {arch} seed {r['key'][1]}: best epoch {r['best_epoch']} of {len(r['history'])} run, inner AUC {max(h.get('inner_auc', 0) for h in r['history']):.4f}, {r['seconds']:.0f} s")
        E = int(np.median(best))
        rec["epochs"] = E
        log(f"{arch}: epochs for every later fit E* = {E} (best epochs {best}); stage B and C: {len(seeds) * 6} fits of {E} epochs; estimate about {len(seeds) * 6 / workers * E * 8 / 60:.0f} min")
        jobs = []
        for s in seeds:
            jobs.append({"key": ("B", s, 0), "arch": arch, "seed": s, "fit": D.tr, "epochs": E, "predict": D.va, "save": str(sdir() / f"{arch}_seed{s}.pt")})
            for fi, (fold, weeks) in enumerate(folds.items(), 1):
                held = np.isin(D.wk[D.tr], weeks)
                jobs.append({"key": ("C", s, fi), "arch": arch, "seed": s, "fit": D.tr[~held], "epochs": E, "predict": D.tr[held]})
        res = list(ex.map(job, jobs))
    val = np.zeros((len(seeds), len(D.va), S.K), dtype=np.float32)
    oof = np.zeros((len(seeds), len(D.tr), S.K), dtype=np.float32)
    fold_weeks = list(folds.values())
    for r in res:
        stage, s, fi = r["key"]
        si = list(seeds).index(s)
        if stage == "B":
            val[si] = r["pred"]
        else:
            held = np.isin(D.wk[D.tr], fold_weeks[fi - 1])
            oof[si, held] = r["pred"]
        rec["seconds"][f"{stage}{s}{fi}"] = r["seconds"]
    tag = "_sample" if sample else ""
    np.save(sdir() / f"{arch}_val{tag}.npy", val.mean(0))
    np.save(sdir() / f"{arch}_oof{tag}.npy", oof.mean(0))
    np.save(sdir() / f"{arch}_seeds_val{tag}.npy", val)
    np.save(sdir() / f"{arch}_seeds_oof{tag}.npy", oof)
    rec["params"] = make(arch, 0).resolved_params()
    rec["total_seconds"] = time.time() - t0
    (sdir() / f"{arch}_record{tag}.json").write_text(json.dumps(rec, indent=1, default=str))
    log(f"{arch}: done in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
    return rec
