"""Part 4 of step 22: a second alert stream, silent crashes (the step-20 label: an unclean shutdown, Windows event 41, or an Orion system-crash event in S..S+6; results/link_v2/failures/labels.parquet).

With the chosen setup (BASE or the best of parts 2-3: `setup` = keyword arguments of core.fit_variant), the model is fitted on the training rows for this label alone, calibrated (isotonic, W28-W31), and scored on the validation
Saturdays with a complete label (W32-W35: the 5 Sep rows have 2 of 7 days). The weekly 1% list of the eligible PCs (highest calibrated probability): alerts, the PCs that had a hard failure that week, precision and lift over the
base rate, the days from the Saturday to the first failure, and how many of those PCs also raised a ticket of the 8 issues in the same week (and were on the 8-issue 1% list). Reported apart from the ticket results."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import maint as MT
from ew.direct import pipeline as PL
from ew.frame_v3b import measures as MS
from ew.improve_v1 import core as C
from ew.improve_v1 import reg
from ew.improve_v1 import settings as S
from ew.link_v2 import failures as FX


def labels() -> pd.DataFrame:
    b = C.base()
    lab = pd.read_parquet(FX.fdir() / "labels.parquet")
    lab = lab.reset_index(drop=True)
    n = len(b.tr)
    assert (lab["pc_key"].to_numpy()[:n] == b.tr["pc_key"].to_numpy()).all() and (lab["pc_key"].to_numpy()[n:] == b.va["pc_key"].to_numpy()).all()
    return lab


def fit_score(lab: pd.DataFrame, setup: Optional[Dict[str, Any]] = None, log=S.log):
    b = C.base()
    d = S.sub("part4")
    if (d / "valid_cal.npy").exists():
        return np.load(d / "valid_cal.npy"), np.load(d / "valid_raw.npy")
    setup = setup or {}
    algo = setup.get("algo", "xgboost")
    params = dict(setup.get("params") or algos.resolve_params("classifier", algo, "default"))
    n = len(b.tr)
    tr = b.tr.copy()
    tr["t0"] = lab["hf"].to_numpy()[:n]
    t0 = time.time()
    sc = PL.run_classifier(tr, b.va, setup.get("cols") or b.cols, algo, params, S.SEED, b.folds, False, lambda m: None, issues=[0])
    cals = MT.calibrate(sc.oof, tr)
    cal = MT.apply_cal(cals, sc.raw)[:, 0]
    np.save(d / "valid_cal.npy", cal)
    np.save(d / "valid_raw.npy", sc.raw[:, 0])
    np.save(d / "oof.npy", sc.oof[:, 0])
    (d / "fit.json").write_text(json.dumps({"fit_seconds": time.time() - t0, "algo": algo, "params": params}))
    return cal, sc.raw[:, 0]


def first_failure_offset(lab: pd.DataFrame, rows: np.ndarray) -> np.ndarray:
    """Days from S to the first hard-failure day in S..S+6 for the given validation rows (NaN when none)."""
    b = C.base()
    n = len(b.tr)
    R = lab.iloc[n:].reset_index(drop=True).iloc[rows]
    lo, hi = R["ref_day"].min(), R["ref_day"].max() + pd.Timedelta(days=6)
    H = FX.hits(R["pc_key"].unique(), lo, hi)
    H = H[H["any"]]
    key = {(p, pd.Timestamp(d)) for p, d in zip(H["pc_key"], H["day"])}
    out = np.full(len(R), np.nan)
    for off in range(7):
        for j, (p, s) in enumerate(zip(R["pc_key"], pd.to_datetime(R["ref_day"]))):
            if np.isnan(out[j]) and (p, s + pd.Timedelta(days=off)) in key:
                out[j] = off
    return out


def run(setup: Optional[Dict[str, Any]] = None, share: float = 1.0, log=S.log) -> None:
    od = S.report_dir()
    if (od / "part4_silent_crash_stream.csv").exists():
        return
    b = C.base()
    ctx = b.ctx
    lab = labels()
    n = len(b.tr)
    cal, raw = fit_score(lab, setup, log)
    v = lab.iloc[n:].reset_index(drop=True)
    complete = v["hf_complete"].to_numpy(bool)
    key = np.where(complete, cal, -np.inf)
    f = MS.flagged_fraction(ctx, key, share)
    w = v["weight"].to_numpy(float)
    hf = v["hf"].to_numpy(float)
    wk = v["wk"].to_numpy(int)
    any8 = (b.va[[f"t{i}" for i in range(S.K)]].to_numpy(int).sum(1) > 0).astype(float)
    # the 8-issue 1% list of BASE (one issue per PC)
    key8, named = MS.flag_choice(ctx, b.base_cal)
    f8 = MS.flagged_fraction(ctx, key8, 1.0)
    fl = f * w
    caught = fl * hf
    rows_f = np.flatnonzero((f > 0) & (hf > 0) & complete)
    off = first_failure_offset(lab, rows_f)
    warn = np.full(len(v), np.nan)
    warn[rows_f] = off
    # PC bootstrap (1,000 resamples, Poisson multiplicity, seed 7)
    codes, uniq = pd.factorize(v["pc_key"])
    rng = np.random.RandomState(7)
    W = rng.poisson(1.0, size=(1000, len(uniq))).astype(float)

    def agg(*cols):
        M = np.column_stack(cols)
        by_pc = np.zeros((len(uniq), M.shape[1]))
        np.add.at(by_pc, codes, M)
        return M.sum(0), W @ by_pc
    base_rate = float((w * hf * complete).sum() / (w * complete).sum())
    cols = [fl, caught, fl * any8, caught * any8, fl * f8, caught * f8, w * complete, w * hf * complete]
    tot, B = agg(*cols)
    names = ["alerts", "failures_caught", "alerts_with_8issue_ticket", "failures_caught_with_8issue_ticket", "alerts_on_8issue_1pct_list", "failures_caught_on_8issue_1pct_list", "pcs_scored", "failures_in_scored_pcs"]
    row: Dict[str, Any] = {"list_share_pct": share, "weeks": "W32-W35 (complete label)", "weekly_alerts_average": float(tot[0] / len(set(wk[complete])))}
    for j, nm in enumerate(names):
        row[nm] = float(tot[j])
        row[nm + "_lo"] = float(np.percentile(B[:, j], 2.5))
        row[nm + "_hi"] = float(np.percentile(B[:, j], 97.5))
    prec = B[:, 1] / np.maximum(B[:, 0], 1e-9)
    row.update({"precision": float(tot[1] / tot[0]), "precision_lo": float(np.percentile(prec, 2.5)), "precision_hi": float(np.percentile(prec, 97.5)), "base_rate": base_rate, "lift": float(tot[1] / tot[0] / base_rate),
                "share_of_all_failures_caught": float(tot[1] / tot[7]), "median_days_of_warning": float(np.nanmedian(off)) if len(off) else np.nan, "caught_failures_with_a_day": int(len(off)),
                "share_of_caught_failures_also_8issue_ticket": float(tot[3] / tot[1]), "share_of_alerts_also_8issue_ticket": float(tot[2] / tot[0]),
                "base_rate_of_8issue_ticket_among_scored": float((w * any8 * complete).sum() / (w * complete).sum())})
    pd.DataFrame([row]).to_csv(od / "part4_silent_crash_stream.csv", index=False)
    # per week and the curve at other shares
    out = []
    for sh in (0.25, 1.0, 5.0):
        ff = MS.flagged_fraction(ctx, key, sh)
        fl2 = ff * w
        for wkk in sorted(set(wk[complete])):
            m = (wk == wkk) & complete
            out.append({"list_share_pct": sh, "week": f"W{wkk}", "alerts": float(fl2[m].sum()), "failures_caught": float((fl2 * hf)[m].sum()), "precision": float((fl2 * hf)[m].sum() / max(fl2[m].sum(), 1e-9)),
                        "base_rate": float((w * hf)[m].sum() / w[m].sum())})
        m = complete
        out.append({"list_share_pct": sh, "week": "W32-W35", "alerts": float(fl2[m].sum()), "failures_caught": float((fl2 * hf)[m].sum()), "precision": float((fl2 * hf)[m].sum() / max(fl2[m].sum(), 1e-9)),
                    "base_rate": base_rate})
    pd.DataFrame(out).to_csv(od / "part4_silent_crash_by_week_and_share.csv", index=False)
    reg.register("improve_v1_part4_silent_crash", {"parts": {"classifier": "xgboost"}, "variant": {"label": "hard failure (event 41 or Orion system crash) in S..S+6", "list": f"weekly {share}%"}},
                 {"scorable_tickets": float(tot[6]), "alerts_1pct_tickets": float(tot[1]), "fit_seconds": json.loads((S.sub("part4") / "fit.json").read_text())["fit_seconds"], "n_train_rows": n, "n_validation_rows": len(v)}, {"note": "counts are PC-weeks, not tickets"})
    log(f"part 4: 1% list: {tot[0]:.0f} alerts, {tot[1]:.0f} failures caught (precision {tot[1] / tot[0]:.3f}, base rate {base_rate:.3f}), median warning {np.nanmedian(off):.1f} days")
