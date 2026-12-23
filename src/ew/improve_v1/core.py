"""The engine of improve_v1: BASE (direct A4, the step-16 XGBoost, weekly Saturday list), the per-ticket measure vectors, and `fit_variant` (fit, calibrate, measure, pair against BASE, register).

Measures of a score matrix (validation W32-W36, frame world, weights restore the fleet): per scorable ticket the vectors
  h3, h1            the ticket's issue is among the 3 highest / the highest of its row (issues the PC has open are never offered);
  c025, c1, c5      the ticket is caught by the weekly Saturday list at 0.25%, 1%, 5% of the eligible PCs (one issue per PC: the highest calibrated probability; part of the last row counts as a fraction);
hours = resolved minus opened, no cap (a ticket with no resolved time has no hours). Totals, intervals (1,000 resamples of PCs, paired against BASE with the same resamples), per issue (the ticket's first issue),
median days of warning. A setting is CHOSEN on the training weeks only (cv top-3 tickets over 5 folds by week); validation is scored once.
"""

from __future__ import annotations

import json
import time
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import clf as CL
from ew.compare_v1 import maint as MT
from ew.direct import data as DT
from ew.direct import measures as DM
from ew.direct import pipeline as PL
from ew.direct import registry as RG
from ew.direct.run import get_world
from ew.direct_daily import step0 as S0
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as FS
from ew.improve_v1 import reg
from ew.improve_v1 import settings as S

A4 = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]
VEC = ["h3", "h1", "c025", "c1", "c5"]
SHARE_OF = {"c025": 0.25, "c1": 1.0, "c5": 5.0}
_B: Dict[str, Any] = {}


# ------------------------------------------------------------------------------------------------ BASE
class Base:
    def __init__(self):
        self.world = get_world(1)
        self.ctx = self.world.ctx
        self.H = np.where(np.isnan(self.ctx.H), 0.0, self.ctx.H)
        self.tr = DT.load_block(1, "train", A4).reset_index(drop=True)
        self.va = DT.load_block(1, "validation", A4).reset_index(drop=True)
        self.cols = DT.kept_columns(1, A4)
        self.folds = FS.fv()["oof_folds"]
        self.prim = self.ctx.t["prim"].to_numpy(int)
        r = RG.read_index()
        run = r[(r["experiment"] == "direct_v1_A4") & (r["status"] == "ok")].sort_values("date").iloc[-1]
        self.run_id = run["run_id"]
        sv = pd.read_parquet(RG.runs_root() / self.run_id / "scores_validation.parquet")
        so = pd.read_parquet(RG.runs_root() / self.run_id / "scores_oof.parquet")
        self.base_raw = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
        self.registered_cal = sv[[f"cal_{i}" for i in range(S.K)]].to_numpy(float)          # the step-16 calibration (all ten training weeks); BASE uses W28-W31 as in steps 19-21
        self.base_oof = so[[f"oof_{i}" for i in range(S.K)]].to_numpy(float)
        assert (sv["pc_key"].to_numpy() == self.va["pc_key"].to_numpy()).all() and (so["pc_key"].to_numpy() == self.tr["pc_key"].to_numpy()).all()
        self.base_cal = MT.apply_cal(MT.calibrate(self.base_oof, self.tr, S.CAL_WEEKS), self.base_raw)
        self._tw: Dict[str, Any] = {}

    def train_world(self, rows: pd.DataFrame) -> Tuple[CL.TrainWorld, np.ndarray]:
        """The training tickets of W22-W31 attached to the given rows (rows of W22-W31 only are used); returns the world and the positions of those rows."""
        sel = np.flatnonzero((rows["wk"] >= 22) & (rows["wk"] <= 31))
        key = f"{len(rows)}_{len(sel)}_{rows['pc_key'].iloc[sel[0]]}_{rows['pc_key'].iloc[sel[-1]]}"
        if key not in self._tw:
            self._tw[key] = (CL.TrainWorld(rows.iloc[sel].reset_index(drop=True)), sel)
        return self._tw[key]


def base() -> Base:
    if "b" not in _B:
        _B["b"] = Base()
    return _B["b"]


# ------------------------------------------------------------------------------------------------ vectors and summaries
def vectors(cal: np.ndarray) -> Dict[str, np.ndarray]:
    b = base()
    ctx = b.ctx
    h3, h1 = MS.hits(ctx, MS.rank_rows(cal, ctx.open_m))
    key, named = MS.flag_choice(ctx, cal)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    out = {"h3": h3.astype(float), "h1": h1.astype(float)}
    ok = ctx.flags[np.arange(len(ctx.t)), named[r]] & ctx.has_row
    for k, sh in SHARE_OF.items():
        f = MS.flagged_fraction(ctx, key, sh)
        out[k] = np.where(ctx.has_row, f[r], 0.0) * ok
    return out


def vectors_from_list(on_list_fraction_by_row: np.ndarray, named: np.ndarray) -> np.ndarray:
    b = base()
    ctx = b.ctx
    r = np.where(ctx.has_row, ctx.row_of, 0)
    ok = ctx.flags[np.arange(len(ctx.t)), named[r]] & ctx.has_row
    return np.where(ctx.has_row, on_list_fraction_by_row[r], 0.0) * ok


def _block(vecs: Dict[str, np.ndarray], mask: Optional[np.ndarray] = None) -> np.ndarray:
    b = base()
    cols = []
    for k in VEC:
        cols += [vecs[k], vecs[k] * b.H]
    m = b.ctx.has_row if mask is None else (b.ctx.has_row & mask)
    return np.column_stack(cols) * m[:, None]


def _boot(V: np.ndarray) -> np.ndarray:
    return MS.resample(base().ctx, V)


def summary(vecs: Dict[str, np.ndarray], mask: Optional[np.ndarray] = None) -> Dict[str, Any]:
    b = base()
    ctx = b.ctx
    sc = ctx.has_row if mask is None else (ctx.has_row & mask)
    V = _block(vecs, mask)
    B = _boot(V)
    out = {"scorable_tickets": int(sc.sum()), "scorable_hours": float(b.H[sc].sum())}
    for j, k in enumerate(VEC):
        for m, nm in ((0, "tickets"), (1, "hours")):
            c = 2 * j + m
            out[f"{k}_{nm}"] = float(V[:, c].sum())
            out[f"{k}_{nm}_lo"] = float(np.percentile(B[:, c], 2.5))
            out[f"{k}_{nm}_hi"] = float(np.percentile(B[:, c], 97.5))
        if k in SHARE_OF:
            out[f"{k}_median_days_of_warning"] = MS.warning_days(ctx, vecs[k] * sc)
    for i in range(S.K):
        mi = (b.prim == i) & sc
        out[f"issue{i}_tickets"] = int(mi.sum())
        for k in VEC:
            out[f"issue{i}_{k}"] = float(vecs[k][mi].sum())
    return out


def paired(vecs: Dict[str, np.ndarray], ref: Dict[str, np.ndarray], mask: Optional[np.ndarray] = None) -> Dict[str, Any]:
    """Differences (variant minus reference) in tickets and hours with the paired interval."""
    b = base()
    V = _block({k: vecs[k] - ref[k] for k in VEC}, mask)
    B = _boot(V)
    out = {}
    for j, k in enumerate(VEC):
        for m, nm in ((0, "tickets"), (1, "hours")):
            c = 2 * j + m
            out[f"{k}_{nm}_diff"] = float(V[:, c].sum())
            out[f"{k}_{nm}_diff_lo"] = float(np.percentile(B[:, c], 2.5))
            out[f"{k}_{nm}_diff_hi"] = float(np.percentile(B[:, c], 97.5))
    return out


def base_vectors() -> Dict[str, np.ndarray]:
    if "bv" not in _B:
        _B["bv"] = vectors(base().base_cal)
    return _B["bv"]


# ------------------------------------------------------------------------------------------------ calibration helpers
def calibrate_iso(oof: np.ndarray, train: pd.DataFrame, weeks: Sequence[int] = S.CAL_WEEKS):
    return MT.calibrate(oof, train, weeks)


def apply_platt(oof: np.ndarray, train: pd.DataFrame, raw: np.ndarray, weeks: Sequence[int] = S.CAL_WEEKS) -> np.ndarray:
    """Sigmoid (Platt) calibration per issue: logistic regression of the label on the logit of the out-of-fold score, rows weighted to the whole-fleet rate, fitted on the given weeks."""
    from sklearn.linear_model import LogisticRegression
    out = np.full(raw.shape, np.nan)
    m = train["wk"].isin(list(weeks)).to_numpy()
    w = train["weight"].to_numpy(float)
    for i in range(S.K):
        y = train[f"t{i}"].to_numpy(int)
        ok = m & ~np.isnan(oof[:, i])
        z = _logit(oof[ok, i])
        lr = LogisticRegression(C=1e6, max_iter=1000).fit(z[:, None], y[ok], sample_weight=w[ok])
        okv = ~np.isnan(raw[:, i])
        out[okv, i] = lr.predict_proba(_logit(raw[okv, i])[:, None])[:, 1]
    return out


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def calibration_error(cal: np.ndarray, bins: int = 10) -> pd.DataFrame:
    """Per issue on the validation rows (frame weights): mean predicted / observed rate and the weighted expected calibration error over probability deciles (quantile bins)."""
    b = base()
    rows = b.world.rows_v
    w = rows["weight"].to_numpy(float)
    out = []
    for i in range(S.K):
        y = rows[f"t{i}"].to_numpy(float)
        p = cal[:, i]
        ok = ~np.isnan(p)
        yy, pp, ww = y[ok], p[ok], w[ok]
        q = np.unique(np.quantile(pp, np.linspace(0, 1, bins + 1)))
        g = np.clip(np.searchsorted(q, pp, side="right") - 1, 0, max(len(q) - 2, 0))
        ece = 0.0
        for k in np.unique(g):
            mk = g == k
            ece += ww[mk].sum() / ww.sum() * abs((pp[mk] * ww[mk]).sum() / ww[mk].sum() - (yy[mk] * ww[mk]).sum() / ww[mk].sum())
        out.append({"issue": S.SHORT[i], "mean_predicted": float((pp * ww).sum() / ww.sum()), "observed_rate": float((yy * ww).sum() / ww.sum()), "ratio": float((pp * ww).sum() / max((yy * ww).sum(), 1e-12)), "ece": ece})
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------ cross-validation on the training weeks
def cv_top3(rows: pd.DataFrame, oof: np.ndarray, cal_weeks_rule: str = "other_eight") -> Dict[str, Any]:
    """Tickets of W22-W31 named in the top 3 on held-out folds (calibrated from the other eight weeks), for any training rows (extra weeks are used for fitting only)."""
    b = base()
    tw, sel = b.train_world(rows)
    sub = rows.iloc[sel].reset_index(drop=True)
    o = oof[sel]
    Y = sub[[f"t{i}" for i in range(S.K)]].to_numpy(int)
    odf = pd.DataFrame({"wk": sub["wk"].to_numpy(), "weight": sub["weight"].to_numpy(float), **{f"t{i}": Y[:, i] for i in range(S.K)}, **{f"oof_{i}": o[:, i] for i in range(S.K)}})
    cal = np.full(o.shape, np.nan)
    for fold, weeks in b.folds.items():
        held = np.isin(sub["wk"].to_numpy(), weeks)
        if not held.any():
            continue
        present = set(sub["wk"].to_numpy().tolist())
        others = [w for w in range(22, 32) if w not in weeks and w in present]
        for i in range(S.K):
            iso = S0.fit_iso(odf, i, others)
            ok = held & ~np.isnan(o[:, i])
            if iso is not None and ok.any():
                cal[ok, i] = iso.predict(o[ok, i])
    h3, h1 = MS.hits(tw.ctx, MS.rank_rows(cal, tw.open_m))
    return {"cv_top3_tickets": int(h3.sum()), "cv_top1_tickets": int(h1.sum()), "cv_scorable_tickets": int(tw.ctx.has_row.sum())}


# ------------------------------------------------------------------------------------------------ the variant runner
def vdir(name: str):
    return S.sub("variants", name)


def fit_variant(name: str, *, train: Optional[pd.DataFrame] = None, valid: Optional[pd.DataFrame] = None, cols: Optional[Sequence[str]] = None, algo: str = "xgboost", params: Optional[Dict[str, Any]] = None,
                fit_weight: Optional[Callable[[pd.DataFrame], np.ndarray]] = None, calibrate: str = "isotonic", cal_weeks: Sequence[int] = S.CAL_WEEKS, description: str = "", variant: Optional[Dict[str, Any]] = None,
                log=S.log, force: bool = False, folds: Optional[Dict[str, List[int]]] = None, register: bool = True, seed: int = S.SEED) -> Dict[str, Any]:
    """Fit BASE's pipeline with changes. Returns (and saves) the summary + paired-against-BASE dict. Resumable: a saved variant is returned as it is."""
    d = vdir(name)
    if (d / "result.json").exists() and not force:
        return json.loads((d / "result.json").read_text())
    S.check_disk(name)
    b = base()
    tr = b.tr if train is None else train
    va = b.va if valid is None else valid
    cols = list(b.cols if cols is None else cols)
    params = dict(algos.resolve_params("classifier", algo, "default")) if params is None else dict(params)
    t0 = time.time()
    if (d / "valid_raw.npy").exists() and (d / "oof.npy").exists() and (d / "fit.json").exists():           # the fits were saved, only the measures are missing
        raw, oof = np.load(d / "valid_raw.npy").astype(float), np.load(d / "oof.npy").astype(float)
        fit_s = json.loads((d / "fit.json").read_text())["fit_seconds"]
    else:
        trf = tr
        if fit_weight is not None:
            trf = tr.copy()
            trf["weight"] = fit_weight(tr)
        sc = PL.run_classifier(trf, va, cols, algo, params, seed, folds or b.folds, fit_weight is not None, lambda m: None)
        fit_s = time.time() - t0
        raw, oof = sc.raw, sc.oof
        np.save(d / "valid_raw.npy", raw.astype(np.float32))
        np.save(d / "oof.npy", oof.astype(np.float32))
        (d / "fit.json").write_text(json.dumps({"fit_seconds": fit_s}))
    cal = apply_calibration(calibrate, oof, tr, raw, cal_weeks)
    np.save(d / "valid_cal.npy", cal.astype(np.float32))
    res = finish(name, cal, raw, oof, tr, cols, fit_s, algo, params, description, variant, log, register)
    return res


def apply_calibration(kind: str, oof, train, raw, weeks):
    if kind == "isotonic":
        return MT.apply_cal(MT.calibrate(oof, train, weeks), raw)
    if kind == "platt":
        return apply_platt(oof, train, raw, weeks)
    if kind == "none":
        return raw.copy()
    raise ValueError(kind)


def finish(name, cal, raw, oof, train, cols, fit_s, algo, params, description, variant, log, register=True, extra=None) -> Dict[str, Any]:
    b = base()
    d = vdir(name)
    vec = vectors(cal)
    sm = summary(vec)
    pd_ = paired(vec, base_vectors())
    cv = cv_top3(train, oof) if oof is not None else {}
    res = {"name": name, "description": description, "variant": variant or {}, "algorithm": algo, "n_inputs": len(cols), "n_train_rows": int(len(train)), "fit_seconds": fit_s, **sm, **{f"vs_base_{k}": v for k, v in pd_.items()}, **cv, **(extra or {})}
    res["roc_auc_mean"] = float(np.mean([r["roc_auc"] for r in DM.headline(b.world, raw, cal)["per_issue"]]))
    (d / "result.json").write_text(json.dumps(res, indent=1, default=float))
    np.savez_compressed(d / "vectors.npz", **vec)
    if register:
        reg.register(f"improve_v1_{name}", {"parts": {"classifier": algo}, "variant": {**(variant or {}), "description": description}, "input_set": "A4"},
                     {"scorable_tickets": sm["scorable_tickets"], "scorable_hours": sm["scorable_hours"], "top3_tickets": sm["h3_tickets"], "top3_hours": sm["h3_hours"], "top1_tickets": sm["h1_tickets"], "top1_hours": sm["h1_hours"],
                      "alerts_1pct_tickets": sm["c1_tickets"], "alerts_1pct_hours": sm["c1_hours"], "alerts_5pct_tickets": sm["c5_tickets"], "alerts_5pct_hours": sm["c5_hours"],
                      "median_days_warning_1pct": sm["c1_median_days_of_warning"], "roc_auc_mean": res["roc_auc_mean"], "fit_seconds": fit_s, "n_inputs": len(cols), "n_train_rows": len(train), "n_validation_rows": len(b.va)},
                     {"params": params, "result": {k: res[k] for k in ("h3_tickets", "c1_tickets", "c5_tickets")}})
    log(f"  {name}: top-3 {sm['h3_tickets']:.0f} ({pd_['h3_tickets_diff']:+.0f}), top-1 {sm['h1_tickets']:.0f} ({pd_['h1_tickets_diff']:+.0f}), catch 0.25% {sm['c025_tickets']:.0f} ({pd_['c025_tickets_diff']:+.0f}), "
        f"1% {sm['c1_tickets']:.0f} ({pd_['c1_tickets_diff']:+.0f}), 5% {sm['c5_tickets']:.0f} ({pd_['c5_tickets_diff']:+.0f}); cv top-3 {cv.get('cv_top3_tickets', '')}; {fit_s:.0f} s")
    return res


def base_result() -> Dict[str, Any]:
    """BASE's own summary (the registered direct_v1_A4 scores)."""
    d = vdir("BASE")
    p = d / "result.json"
    if p.exists():
        return json.loads(p.read_text())
    b = base()
    vec = base_vectors()
    sm = summary(vec)
    cv = cv_top3(b.tr, b.base_oof)
    res = {"name": "BASE", "description": "direct A4 (step-16 XGBoost), weekly Saturday list, isotonic calibration on W28-W31", "algorithm": "xgboost", "n_inputs": len(b.cols), "n_train_rows": len(b.tr), "fit_seconds": float("nan"), **sm, **cv}
    res["roc_auc_mean"] = float(np.mean([r["roc_auc"] for r in DM.headline(b.world, b.base_raw, b.base_cal)["per_issue"]]))
    p.write_text(json.dumps(res, indent=1, default=float))
    np.savez_compressed(d / "vectors.npz", **vec)
    return res


def recompute(name: str, log=S.log) -> Optional[Dict[str, Any]]:
    """Rebuild result.json of a saved variant from its saved raw and out-of-fold scores (after BASE or the measures changed). Needs the variant's own training frame: only for variants of the standard
    training rows, see the callers."""
    d = vdir(name)
    return None
