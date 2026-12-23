"""The generic successive-halving search of the model parts (algo_wide_v1): N random settings (+ the current / reference one) are screened on 2 of the 5 training folds, the best quarter run on all 5,
the best by the cross-validation score (tickets of W22-W31 named in the top 3 on held-out weeks, isotonic from the other weeks) goes to validation once. Every fit is saved as soon as it is done, so a
rerun continues where it stopped. Workers are spawned processes (loky), at most 4, one thread each."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from ew.algo_wide_v1 import data as D
from ew.algo_wide_v1 import fit as F
from ew.algo_wide_v1 import grids as G
from ew.algo_wide_v1 import measure as M
from ew.algo_wide_v1 import settings as S
from ew.direct_daily import step0 as S0
from ew.frame_v3b import measures as MS
from ew.improve_v1 import core as IC

_E: Dict[str, "Engine"] = {}


def engine(arch: str) -> "Engine":
    if arch not in _E:
        _E[arch] = Engine(arch)
    return _E[arch]


class Engine:
    def __init__(self, arch: str, log=S.log):
        self.arch, self.log = arch, log
        self.data = D.Data(arch, log)
        self.b = IC.base()
        self.tw, sel = self.b.train_world(self.b.tr)
        assert len(sel) == len(self.data.train)
        self.fold_names = list(self.data.folds)
        self.fold_weeks = [self.data.folds[k] for k in self.fold_names]
        self.wt = self.data.train["weight"].to_numpy(float)
        self.twk = self.tw.t["wk"].to_numpy()
        odf = {"wk": self.data.wk, "weight": self.wt}
        for i in range(S.K):
            odf[f"t{i}"] = self.data.Y[:, i]
        self.odf0 = odf

    # ------------------------------------------------------------------ fits
    def cdir(self, part: str, fam: str, cid: str) -> Path:
        return S.sub(part, self.arch, fam, cid)

    def run_tasks(self, part: str, fam: str, items: List[Tuple[str, Dict[str, Any]]], folds: Sequence[str], seed: int = 0, issues: Sequence[int] = range(S.K)) -> None:
        """items: [(cid, setting)]; folds: names like 'f1', 'full'. Skips what is saved."""
        todo = []
        for cid, st in items:
            d = self.cdir(part, fam, cid)
            for i in issues:
                for f in folds:
                    if not (d / f"p_{i}_{f}_s{seed}.npy").exists():
                        todo.append((cid, st, i, f))
        if not todo:
            return
        S.check_disk(f"{part} {fam}")
        t0 = time.time()
        self.log(f"  {part} {self.arch} {fam}: {len(todo)} fits ({S.WORKERS} workers)")
        done = 0
        gen = Parallel(n_jobs=S.WORKERS, backend="loky", return_as="generator_unordered")(
            delayed(F.fit_task)(self.data.root, self.arch, fam, st, i, f, seed, str(self.cdir(part, fam, cid)), self.data.folds) for cid, st, i, f in todo)
        for _ in gen:
            done += 1
            if done % 200 == 0:
                self.log(f"    {done}/{len(todo)} fits, {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
                S.check_disk(f"{part} {fam}")
        self.log(f"  {part} {self.arch} {fam}: {len(todo)} fits done in {time.time() - t0:.0f} s")

    def oof(self, part: str, fam: str, cid: str, folds: Sequence[int], seed: int = 0) -> np.ndarray:
        out = np.full((len(self.data.train), S.K), np.nan)
        d = self.cdir(part, fam, cid)
        for k in folds:
            held = np.isin(self.data.wk, self.fold_weeks[k])
            for i in range(S.K):
                out[held, i] = np.load(d / f"p_{i}_f{k}_s{seed}.npy")
        return out

    def seconds(self, part: str, fam: str, cid: str, folds: Sequence[str], seed: int = 0) -> float:
        d = self.cdir(part, fam, cid)
        return float(sum(json.loads((d / f"t_{i}_{f}_s{seed}.json").read_text())["seconds"] for i in range(S.K) for f in folds if (d / f"t_{i}_{f}_s{seed}.json").exists()))

    # ------------------------------------------------------------------ cross-validation score
    def cv(self, oof: np.ndarray, eval_folds: Sequence[int], cal_source: Optional[Dict[int, List[int]]] = None) -> Dict[str, Any]:
        """Tickets of the held-out weeks of `eval_folds` named in the top 3 / top 1. Isotonic for a held-out fold: fitted on the OOF scores of `cal_source[fold]` (default: the other eight weeks)."""
        odf = pd.DataFrame({**self.odf0, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
        cal = np.full(oof.shape, np.nan)
        for k in eval_folds:
            held = np.isin(self.data.wk, self.fold_weeks[k])
            src = cal_source[k] if cal_source else [j for j in range(5) if j != k]
            others = [w for j in src for w in self.fold_weeks[j]]
            for i in range(S.K):
                iso = S0.fit_iso(odf, i, others)
                if iso is not None:
                    cal[held, i] = iso.predict(oof[held, i])
        h3, h1 = MS.hits(self.tw.ctx, MS.rank_rows(cal, self.tw.open_m))
        weeks = [w for k in eval_folds for w in self.fold_weeks[k]]
        m = self.tw.ctx.has_row & np.isin(self.twk, weeks)
        auc = []
        for i in range(S.K):
            held = np.isin(self.data.wk, weeks)
            ok = held & ~np.isnan(oof[:, i])
            auc.append(MS.auc_ap(self.data.Y[ok, i].astype(float), self.wt[ok], MS.prep_scores(oof[ok, i]))[0])
        return {"top3": int((h3 & m).sum()), "top1": int((h1 & m).sum()), "scorable": int(m.sum()), "auc": float(np.mean(auc))}

    # ------------------------------------------------------------------ validation
    def calibrate(self, oof: np.ndarray, raw: np.ndarray, kind: str = "isotonic", weeks: Sequence[int] = S.CAL_WEEKS) -> np.ndarray:
        return IC.apply_calibration(kind, oof, self.data.train, raw, weeks)

    def valid_raw(self, part: str, fam: str, cid: str, seed: int = 0) -> np.ndarray:
        d = self.cdir(part, fam, cid)
        raw = np.zeros((len(self.data.valid), S.K))
        for i in range(S.K):
            raw[:, i] = np.load(d / f"p_{i}_full_s{seed}.npy")
        return raw

    def measure_valid(self, tag: str, cal: np.ndarray, raw: Optional[np.ndarray] = None, ref: Optional[Dict[str, np.ndarray]] = None) -> Dict[str, Any]:
        vec = M.vectors(cal)
        sm = M.summary(vec)
        pr = M.paired(vec, ref or M.base_vectors())
        d = S.sub("val")
        M.save_vec(d / f"{tag}.npz", vec)
        np.save(d / f"{tag}_cal.npy", cal.astype(np.float32))
        if raw is not None:
            np.save(d / f"{tag}_raw.npy", raw.astype(np.float32))
        return {**sm, **{f"vs_ref_{k}": v for k, v in pr.items()}}


# ---------------------------------------------------------------------------------------------- resumable json store
class Store:
    def __init__(self, *parts: str):
        self.dir = S.sub(*parts)

    def path(self, key: str) -> Path:
        return self.dir / f"{key}.json"

    def has(self, key: str) -> bool:
        return self.path(key).exists()

    def get(self, key: str) -> Dict[str, Any]:
        return json.loads(self.path(key).read_text())

    def put(self, key: str, obj: Dict[str, Any]) -> None:
        tmp = self.path(key).with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, default=float, indent=1))
        tmp.replace(self.path(key))

    def all(self) -> Dict[str, Dict[str, Any]]:
        return {p.stem: json.loads(p.read_text()) for p in sorted(self.dir.glob("*.json"))}


# ---------------------------------------------------------------------------------------------- successive halving for one family
def halving(part: str, arch: str, fam: str, n: int = S.N_SETTINGS, log=S.log, seed: int = 0) -> Dict[str, Any]:
    """Returns the record of the family: candidates with screen / cv scores, the chosen one and its validation result."""
    E = engine(arch)
    st = Store(part, arch, fam, "_records")
    if st.has("family"):
        return st.get("family")
    cands = G.candidates(fam, arch, G.n_for(fam, n), seed)
    if S.SMOKE:
        cands = cands[:3] + cands[-1:]
    f_screen = list(S.SCREEN_FOLDS)
    rest = [k for k in range(5) if k not in f_screen]
    items = [(c["id"], c["setting"]) for c in cands]
    t0 = time.time()
    log(f"{part} {arch} {fam}: {len(cands)} candidates, screening on folds {f_screen}")
    E.run_tasks(part, fam, items, [f"f{k}" for k in f_screen])
    recs: Dict[str, Dict[str, Any]] = {}
    for c in cands:
        o = E.oof(part, fam, c["id"], f_screen)
        sc = E.cv(o, f_screen, {f_screen[0]: [f_screen[1]], f_screen[1]: [f_screen[0]]})
        recs[c["id"]] = {"id": c["id"], "setting": c["setting"], "role": c["role"], "screen_top3": sc["top3"], "screen_top1": sc["top1"], "screen_auc": sc["auc"], "screen_scorable": sc["scorable"],
                         "screen_fit_seconds": E.seconds(part, fam, c["id"], [f"f{k}" for k in f_screen])}
    rnd = [c for c in cands if c["role"] == "random"]
    keep_n = max(1, math.ceil(len(rnd) / 4))
    ranked = sorted(rnd, key=lambda c: (-recs[c["id"]]["screen_top3"], -recs[c["id"]]["screen_top1"], -recs[c["id"]]["screen_auc"]))
    kept = [c["id"] for c in ranked[:keep_n]] + [c["id"] for c in cands if c["role"] != "random"]
    for cid in recs:
        recs[cid]["kept_for_all_folds"] = cid in kept
    log(f"  screening done in {time.time() - t0:.0f} s; {len(kept)} settings go on to all 5 folds (best screen top-3 {max(r['screen_top3'] for r in recs.values())})")
    E.run_tasks(part, fam, [(c["id"], c["setting"]) for c in cands if c["id"] in kept], [f"f{k}" for k in rest])
    for cid in kept:
        o = E.oof(part, fam, cid, range(5))
        cv = E.cv(o, range(5))
        recs[cid].update({"cv_top3": cv["top3"], "cv_top1": cv["top1"], "cv_auc": cv["auc"], "cv_scorable": cv["scorable"], "cv_fit_seconds": E.seconds(part, fam, cid, [f"f{k}" for k in range(5)])})
        np.save(E.cdir(part, fam, cid) / "oof.npy", o.astype(np.float32))
    best = sorted(kept, key=lambda c: (-recs[c]["cv_top3"], -recs[c]["cv_top1"], -recs[c]["cv_auc"]))[0]
    cand_best = [c for c in cands if c["id"] == best][0]
    log(f"  chosen {best} {cand_best['setting']}: cv top-3 {recs[best]['cv_top3']} of {recs[best]['cv_scorable']}")
    E.run_tasks(part, fam, [(best, cand_best["setting"])], ["full"])
    raw = E.valid_raw(part, fam, best)
    oof = np.load(E.cdir(part, fam, best) / "oof.npy").astype(float)
    cal = E.calibrate(oof, raw)
    val = E.measure_valid(f"{part}_{arch}_{fam}_{best}_s0", cal, raw)
    val["fit_seconds_full"] = E.seconds(part, fam, best, ["full"])
    out = {"part": part, "arch": arch, "family": fam, "n_random": len(rnd), "candidates": recs, "chosen": best, "chosen_setting": cand_best["setting"], "validation": val, "wall_seconds": time.time() - t0}
    st.put("family", out)
    log(f"{part} {arch} {fam} done in {(time.time() - t0) / 3600:.2f} h: chosen {best}, validation top-3 {val['h3_tickets']:.0f}, 1% list {val['c1_tickets']:.0f}")
    return out
