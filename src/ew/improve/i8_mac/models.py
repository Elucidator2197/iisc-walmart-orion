"""Mac arms, baselines and measures (steps 2, 4 and 5 of the brief).

Arms (Mac rows only, XGBoost with the step-16 setting, 5 out-of-fold fits by week, isotonic calibration on W28-W31): A1 profile, A2 history, B2 profile + history (the baseline model), A3r_mac readings + profile + history,
A4_mac = A3r_mac + the Mac-only inputs. Driver reinstall is not fitted (3 training positives). The arm is chosen on the TRAINING weeks only (5 folds by week, tickets named in the top 3 on the Mac training tickets);
the validation weeks W32-W36 are scored once.
Baselines: rule b (the PC's own last 3 issues), B2, and a hardware-model list (score of an issue = the training rate of the issue for the Mac model, smoothed to the Mac rate).
Lists per method: MAIN = per-issue lists whose budgets come from the training yield (as 21b L3), REFERENCE = one fleet list (one issue per Mac); budgets are 0.25%, 1% and 5% of the eligible Macs of each Saturday.
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import maint as MT
from ew.direct import pipeline as PL
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as ST
from ew.improve import lists as LS
from ew.improve.i8_mac import frame as FR
from ew.improve.i8_mac import rows as MR
from ew.improve.i8_mac import settings as S
from ew.improve.i8_mac import world as WD

GRID = LS.GRID
TOTALS = (0.25, 1.0, 5.0)
_W: Dict[str, Any] = {}


def world() -> WD.MacWorld:
    if "w" not in _W:
        _W["w"] = WD.MacWorld()
    return _W["w"]


def xgb_params() -> Dict[str, Any]:
    return dict(algos.resolve_params("classifier", "xgboost", "default"))


# ------------------------------------------------------------------------------------------------ fits
def fit_key(train: pd.DataFrame, cols: Sequence[str], seed: int, extra: str = "") -> str:
    h = hashlib.sha1()
    h.update(pd.util.hash_pandas_object(train[["pc_key", "ref_day"]], index=False).to_numpy().tobytes())
    h.update(("|".join(cols) + f"|{seed}|{extra}|{len(train)}").encode())
    return h.hexdigest()[:16]


def fit_scores(train: pd.DataFrame, valid: pd.DataFrame, cols: Sequence[str], seed: int = S.SEED, issues: Sequence[int] = S.MAC_ISSUES, native: Optional[List[int]] = None, tag: str = "", log=S.log):
    """(raw validation chances, out-of-fold training chances, fit seconds); saved by key (a rerun skips it)."""
    params = xgb_params()
    if native:
        params["native_missing_columns"] = list(native)
    key = fit_key(train, cols, seed, f"{json.dumps(params, sort_keys=True, default=str)}|{list(issues)}|{tag}")
    d = S.sub("fits", key)
    if (d / "fit.json").exists():
        return np.load(d / "raw.npy"), np.load(d / "oof.npy"), json.loads((d / "fit.json").read_text())["fit_seconds"]
    S.check_disk(f"fit {key}")
    log(f"fit {tag} {key}: {len(train):,} training rows, {len(cols)} inputs, {len(issues)} issues; free disk {S.free_gb():.1f} GB")
    t0 = time.time()
    sc = PL.run_classifier(train, valid, list(cols), "xgboost", params, seed, ST.fv()["oof_folds"], False, lambda m: None, issues=list(issues))
    fs = time.time() - t0
    np.save(d / "raw.npy", sc.raw)
    np.save(d / "oof.npy", sc.oof)
    (d / "fit.json").write_text(json.dumps({"fit_seconds": fs, "rows": len(train), "inputs": len(cols), "seed": seed, "tag": tag}))
    log(f"fit {tag}: {fs:.0f} s")
    return sc.raw, sc.oof, fs


def calibrate(oof: np.ndarray, train: pd.DataFrame, raw: np.ndarray) -> np.ndarray:
    return MT.apply_cal(MT.calibrate(oof, train, S.CAL_WEEKS), raw)


# ------------------------------------------------------------------------------------------------ evaluation of a score matrix
def budget_shares(W: WD.MacWorld, rows_t: pd.DataFrame, oof: np.ndarray, n_el: Optional[Dict] = None) -> Dict[float, np.ndarray]:
    cal_tr = LS.cv_calibrated(rows_t, oof)
    Y = WD.training_yield(rows_t, cal_tr, W.train_open(), GRID, W.n_el_train if n_el is None else n_el)
    return {t: WD.allocate_units(Y, GRID, t) for t in TOTALS}


def cv_top3(W: WD.MacWorld, rows_t: pd.DataFrame, oof: np.ndarray) -> Dict[str, Any]:
    """Training weeks only: tickets named in the top 3 / first on the Mac training tickets, from the out-of-fold chances calibrated across folds."""
    tw = W.train_world()
    cal = LS.cv_calibrated(rows_t, oof)
    h3, h1 = MS.hits(tw.ctx, MS.rank_rows(cal, tw.open_m))
    return {"cv_top3_tickets": int(h3.sum()), "cv_top1_tickets": int(h1.sum()), "cv_scorable_tickets": int(tw.ctx.has_row.sum())}


class Eval:
    """Validation results of one method on the Mac world."""

    def __init__(self, name: str, cal: np.ndarray, raw: Optional[np.ndarray], oof: Optional[np.ndarray], shares: Optional[Dict[float, np.ndarray]], lists: Dict[str, np.ndarray], fleet: Dict[str, np.ndarray], extra: Optional[Dict] = None):
        self.name, self.cal, self.raw, self.oof, self.shares, self.lists, self.fleet, self.extra = name, cal, raw, oof, shares, lists, fleet, extra or {}


def evaluate(W: WD.MacWorld, name: str, raw: Optional[np.ndarray], cal: np.ndarray, oof: Optional[np.ndarray], rows_t: Optional[pd.DataFrame], *, shares=None, fleet_only: bool = False, extra=None) -> Eval:
    fleet = W.lw.fleet_vectors(cal)
    if fleet_only:
        return Eval(name, cal, raw, oof, None, dict(fleet), fleet, extra)
    shares = shares if shares is not None else budget_shares(W, rows_t, oof)
    lists = W.lw.per_issue_vectors(cal, shares)
    return Eval(name, cal, raw, oof, shares, lists, fleet, extra)


def save_eval(e: Eval, sub: str) -> None:
    d = S.sub("methods", sub)
    arrs = {f"main_{k}": v for k, v in e.lists.items()}
    arrs.update({f"fleet_{k}": v for k, v in e.fleet.items()})
    np.savez_compressed(d / "vectors.npz", **arrs)
    np.save(d / "cal.npy", np.asarray(e.cal, np.float32))
    if e.raw is not None:
        np.save(d / "raw.npy", np.asarray(e.raw, np.float32))
    if e.shares is not None:
        (d / "shares.json").write_text(json.dumps({str(k): [float(x) for x in v] for k, v in e.shares.items()}))
    (d / "extra.json").write_text(json.dumps(e.extra, default=float, indent=1))


# ------------------------------------------------------------------------------------------------ baselines
def rule_b(W: WD.MacWorld) -> Eval:
    """Rule b: the PC's own last 3 issues (most recent first), then the training order. Lists: a Mac is flagged only when it has an issue in its history; one issue per Mac (the most recent one), as in the Windows measures."""
    B = MS.rule_scores(W.ctx, W.L)["rule b (own last 3)"]
    flag = np.where(B >= 900, B, np.nan)
    fleet = W.lw.fleet_vectors(flag)
    h3, h1 = W.lw.hits(B)
    fleet["h3"], fleet["h1"] = h3, h1
    return Eval("rule b (own last 3)", B, None, None, None, dict(fleet), fleet)


def hardware_scores(W: WD.MacWorld, smooth: float = 2000.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Score of issue i for a Mac row = the training rate of the issue for its Mac model (weighted positives / weighted rows, smoothed to the Mac rate with `smooth` weight units).
    Returns (validation scores, out-of-fold training scores by the five week folds, the model table)."""
    reg = MR.registry().set_index("pc_key")["model"].astype(str)
    tr, va = W.rows_t, W.rows_v
    mt, mv = tr["pc_key"].map(reg).fillna("?").to_numpy(), va["pc_key"].map(reg).fillna("?").to_numpy()
    wt = tr["weight"].to_numpy(float)
    Y = np.column_stack([tr[f"t{i}"].to_numpy(float) for i in range(S.K)])

    def rates(mask):
        g = (wt[mask][:, None] * Y[mask]).sum(0) / wt[mask].sum()
        df = pd.DataFrame(wt[mask][:, None] * Y[mask], columns=range(S.K))
        df["w"], df["m"] = wt[mask], mt[mask]
        s = df.groupby("m").sum()
        return g, s

    def score(models, g, s):
        out = np.full((len(models), S.K), np.nan)
        idx = pd.Index(s.index).get_indexer(models)
        for i in range(S.K):
            num = np.where(idx >= 0, s[i].to_numpy()[np.clip(idx, 0, len(s) - 1)], 0.0)
            den = np.where(idx >= 0, s["w"].to_numpy()[np.clip(idx, 0, len(s) - 1)], 0.0)
            out[:, i] = (num + smooth * g[i]) / (den + smooth)
        out[:, WD.DRIVER] = np.nan
        return out

    g, s = rates(np.ones(len(tr), bool))
    val = score(mv, g, s)
    oof = np.full((len(tr), S.K), np.nan)
    for fold, weeks in ST.fv()["oof_folds"].items():
        held = tr["wk"].isin(weeks).to_numpy()
        g2, s2 = rates(~held)
        oof[held] = score(mt[held], g2, s2)
    table = s.copy()
    return val, oof, table


def hardware_model(W: WD.MacWorld) -> Tuple[Eval, pd.DataFrame]:
    val, oof, table = hardware_scores(W)
    e = evaluate(W, "hardware-model list", val, val, oof, W.rows_t)
    t = table.reset_index().rename(columns={"m": "mac_model"})
    return e, t


# ------------------------------------------------------------------------------------------------ the arms
def arm_data(arm: str):
    cols = FR.kept_columns(FR.ARMS[arm])
    tr = FR.load_block("train", FR.ARMS[arm])
    va = FR.load_block("validation", FR.ARMS[arm])
    return tr, va, cols


def run_arm(W: WD.MacWorld, arm: str, log=S.log) -> Dict[str, Any]:
    d = S.sub("arms", arm)
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text())
    tr, va, cols = arm_data(arm)
    assert (tr["pc_key"].to_numpy() == W.rows_t["pc_key"].to_numpy()).all() and (va["pc_key"].to_numpy() == W.rows_v["pc_key"].to_numpy()).all()
    raw, oof, fs = fit_scores(tr, va, cols, tag=arm, log=log)
    cal = calibrate(oof, tr, raw)
    cv = cv_top3(W, tr, oof)
    e = evaluate(W, FR.ARM_TITLE[arm], raw, cal, oof, tr)
    save_eval(e, f"arm_{arm}")
    res = {"arm": arm, "n_inputs": len(cols), "fit_seconds": fs, **cv}
    (d / "result.json").write_text(json.dumps(res, indent=1))
    log(f"arm {arm}: {len(cols)} inputs; training-week cv top-3 {cv['cv_top3_tickets']} of {cv['cv_scorable_tickets']}; {fs:.0f} s")
    return res


def load_eval(W: WD.MacWorld, sub: str, name: str) -> Eval:
    d = S.sub("methods", sub)
    z = np.load(d / "vectors.npz")
    lists = {k[5:]: z[k] for k in z.files if k.startswith("main_")}
    fleet = {k[6:]: z[k] for k in z.files if k.startswith("fleet_")}
    raw = np.load(d / "raw.npy") if (d / "raw.npy").exists() else None
    sh = None
    if (d / "shares.json").exists():
        sh = {float(k): np.array(v) for k, v in json.loads((d / "shares.json").read_text()).items()}
    return Eval(name, np.load(d / "cal.npy").astype(float), None if raw is None else raw.astype(float), None, sh, lists, fleet, json.loads((d / "extra.json").read_text()))


def choose_arm(results: Dict[str, Dict[str, Any]]) -> str:
    """The Mac arm among A1, A2, A3r_mac, A4_mac (B2 is the baseline model, not a candidate): most training-week cv tickets named in the top 3; a tie goes to the arm with fewer inputs."""
    cand = [a for a in ("A1", "A2", "A3r_mac", "A4_mac") if a in results]
    return sorted(cand, key=lambda a: (-results[a]["cv_top3_tickets"], results[a]["n_inputs"]))[0]


def run(argv=None, log=S.log):
    W = world()
    log(f"Mac world: {int(W.ctx.has_row.sum())} scorable of {len(W.ctx.t)} validation tickets; {len(W.rows_t):,} training rows")
    results = {}
    for arm in ("A1", "A2", "B2", "A3r_mac", "A4_mac"):
        results[arm] = run_arm(W, arm, log)
    chosen = choose_arm(results)
    log(f"chosen Mac arm on the training weeks: {chosen}")
    (S.report_dir() / "chosen_arm.json").write_text(json.dumps({"chosen": chosen, "cv": results}, indent=1))
    rb = rule_b(W)
    save_eval(rb, "rule_b")
    hw, table = hardware_model(W)
    save_eval(hw, "hardware")
    table.to_csv(S.report_dir() / "hardware_model_training_rates.csv", index=False)
    cvh = cv_top3(W, W.rows_t, hw.oof)
    (S.sub("methods", "hardware") / "cv.json").write_text(json.dumps(cvh))
    log(f"hardware-model list: cv top-3 {cvh['cv_top3_tickets']}")
    return results
