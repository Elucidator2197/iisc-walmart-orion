"""Step 6 of link_v2: the second target, HARD FAILURES, independent of any ticket link.

Label of a frame row (PC, Saturday S): the PC has, in the days S .. S+6, an unclean shutdown (Windows event 41, Kernel-Power: column evid_41 of the system-event table) or an Orion system-crash event
(ev_system_crash of the Orion event table). A blue screen (bugcheck event 1001) is NOT in the system-event tables (their numbered events are the 24 kept ones plus 'other'; there is no 1001 column), so it
cannot be a part of the label. Readings dated after 6 Sep 2026 are never read (the frame's rule), so the window of the last validation Saturday (5 Sep) holds 2 of its 7 days: those rows have no complete
label and are left out of every measure of the hard-failure label (they keep their score for the stacking test below). Train rows W22-W31, validation rows W32-W35 for the label measures.
  - weekly rate of the label (frame weights restore the fleet);
  - direct A4 (XGBoost, step-16 setting, the 924 inputs of A4, same frame rows) trained on the label: ROC-AUC and average precision with 95% intervals (1,000 resamples of PCs), the PCs flagged at 1% and 5%
    of the eligible PCs each Saturday, the failures caught and the lift over random;
  - the 8-issue tickets of the validation weeks that follow a hard failure on the same PC in the 14 days before the ticket, against the fleet rate of such 14-day windows;
  - does the hard-failure score as an input improve naming or early warning of the 8 issues? A4 + 1 input (out-of-fold score on the training rows, full-fit score on the validation rows) against A4, paired.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew import algos
from ew.direct import data as DT
from ew.direct import measures as DM
from ew.direct import pipeline as PL
from ew.direct.run import get_world
from ew.direct_daily import features as DF
from ew.frame_v3b import features as FE
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as FS
from ew.link_v2 import settings as S
from ew.mixed import report as MXR
from ew.mixed import run as MXRUN

A4_GROUPS = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]
LAST_DAY = FS.LAST_READ_DAY                       # 6 Sep 2026
HF_COL = "hf_score"


def fdir():
    return S.sub("failures")


def connect(pc_keys):
    tmp = S.sub("_tmp")
    con = duckdb.connect()
    con.execute(f"SET memory_limit='8GB'; SET threads=8; SET temp_directory='{tmp}'; SET max_temp_directory_size='6GB'; SET preserve_insertion_order=false")
    con.register("pcs_df", pd.DataFrame({"pc_key": np.asarray(sorted(set(pc_keys)))}))
    con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT * FROM pcs_df")
    return con


def hits(pc_keys, lo: pd.Timestamp, hi: pd.Timestamp) -> pd.DataFrame:
    """(pc_key, day, e41, crash, any) for the PC-days with an event 41 or an Orion system-crash event, days lo..hi (never after 6 Sep), and the PC-days with any row of the two tables (coverage)."""
    hi = min(pd.Timestamp(hi), LAST_DAY)
    plan = DF.Plan(1)
    con = connect(pc_keys)
    a = FE.read_days(con, plan.specs["system_events"], ["evid_41"], lo, hi, "pcs")
    b = FE.read_days(con, plan.specs["events"], ["ev_system_crash"], lo, hi, "pcs")
    con.close()
    m = a.merge(b, on=["pc_key", "day"], how="outer")
    m["day"] = pd.to_datetime(m["day"]).astype("datetime64[ns]")
    m["e41"] = m["evid_41"].fillna(0) > 0
    m["crash"] = m["ev_system_crash"].fillna(0) > 0
    m["any"] = m["e41"] | m["crash"]
    m["covered"] = m["evid_41"].notna() | m["ev_system_crash"].notna()
    return m[["pc_key", "day", "e41", "crash", "any", "covered"]]


def window_flags(R: pd.DataFrame, H: pd.DataFrame, offset_lo: int, offset_hi: int) -> pd.DataFrame:
    """For each row (pc_key, ref_day): any / e41 / crash in the days ref_day+offset_lo .. ref_day+offset_hi (hits in H), and whether the whole window lies on or before 6 Sep."""
    key = pd.MultiIndex.from_frame(H.loc[H["any"], ["pc_key", "day"]])
    key41 = pd.MultiIndex.from_frame(H.loc[H["e41"], ["pc_key", "day"]])
    keycr = pd.MultiIndex.from_frame(H.loc[H["crash"], ["pc_key", "day"]])
    cov = pd.MultiIndex.from_frame(H.loc[H["covered"], ["pc_key", "day"]])
    n = len(R)
    out = {k: np.zeros(n, bool) for k in ("any", "e41", "crash", "covered")}
    for off in range(offset_lo, offset_hi + 1):
        mi = pd.MultiIndex.from_arrays([R["pc_key"].to_numpy(), (pd.to_datetime(R["ref_day"]) + pd.Timedelta(days=off)).to_numpy().astype("datetime64[ns]")])
        out["any"] |= mi.isin(key)
        out["e41"] |= mi.isin(key41)
        out["crash"] |= mi.isin(keycr)
        out["covered"] |= mi.isin(cov)
    complete = (pd.to_datetime(R["ref_day"]) + pd.Timedelta(days=offset_hi) <= LAST_DAY).to_numpy()
    return pd.DataFrame({**out, "complete": complete}, index=R.index)


def labels(log=S.log) -> pd.DataFrame:
    """The hard-failure label of every train and validation row of the frame, and the 14 days before S (for the base rate)."""
    t0 = time.time()
    if (fdir() / "labels.parquet").exists():
        log("hard-failure label: read from results/link_v2/failures/labels.parquet")
        return pd.read_parquet(fdir() / "labels.parquet")
    parts = []
    for blk in ("train", "validation"):
        r = DT.load_block(1, blk, [])                       # keys, labels, weight
        r["block"] = blk
        parts.append(r[["pc_key", "ref_day", "wk", "weight", "block"] + [f"t{i}" for i in range(S.K)]])
    R = pd.concat(parts, ignore_index=True)
    R["ref_day"] = pd.to_datetime(R["ref_day"]).astype("datetime64[ns]")
    lo, hi = R["ref_day"].min() - pd.Timedelta(days=14), R["ref_day"].max() + pd.Timedelta(days=6)
    log(f"hard-failure label: {len(R):,} rows, {R['pc_key'].nunique():,} PCs; reading event 41 and the Orion system-crash event {lo.date()} .. {min(hi, LAST_DAY).date()}; estimate about 3 min, 0.1 GB; free disk {S.free_gb():.1f} GB")
    H = hits(R["pc_key"].unique(), lo, hi)
    log(f"  {len(H):,} PC-days read, {int(H['any'].sum()):,} with a hard failure ({time.time() - t0:.0f} s)")
    nxt = window_flags(R, H, 0, 6)
    prev = window_flags(R, H, -14, -1)
    R["hf"] = nxt["any"].astype(int)
    R["hf_e41"] = nxt["e41"].astype(int)
    R["hf_crash"] = nxt["crash"].astype(int)
    R["hf_covered"] = nxt["covered"]
    R["hf_complete"] = nxt["complete"]
    R["hf_prev14"] = prev["any"].astype(int)
    R.to_parquet(fdir() / "labels.parquet", index=False)
    return R


def rate_tables(R: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    rows = []
    for (blk, wk), g in R[R["hf_complete"]].groupby(["block", "wk"]):
        w = g["weight"].to_numpy(float)
        rows.append({"block": blk, "week": int(wk), "saturday": str(g["ref_day"].iloc[0].date()), "frame_rows": len(g), "rows_with_a_failure": int(g["hf"].sum()), "weekly_rate_fleet_weighted": float((w * g["hf"]).sum() / w.sum()),
                     "event_41_rate": float((w * g["hf_e41"]).sum() / w.sum()), "orion_system_crash_rate": float((w * g["hf_crash"]).sum() / w.sum()), "rows_with_a_reading_in_the_window": float(g["hf_covered"].mean())})
    out = {"hard_failure_weekly_rate": pd.DataFrame(rows)}
    g = R[R["hf_complete"]]
    sumr = []
    for blk, gg in list(g.groupby("block")) + [("all complete weeks", g)]:
        w = gg["weight"].to_numpy(float)
        sumr.append({"block": blk, "frame_rows": len(gg), "positive_rows": int(gg["hf"].sum()), "rate_fleet_weighted": float((w * gg["hf"]).sum() / w.sum()), "rate_unweighted": float(gg["hf"].mean()),
                     "event_41_only_or_both": float((w * gg["hf_e41"]).sum() / w.sum()), "orion_crash_only_or_both": float((w * gg["hf_crash"]).sum() / w.sum()),
                     "both": float((w * (gg["hf_e41"] & gg["hf_crash"])).sum() / w.sum())})
    out["hard_failure_rate_summary"] = pd.DataFrame(sumr)
    g2 = R[R["hf_complete"]].copy()
    g2["any8"] = g2[[f"t{i}" for i in range(S.K)]].any(axis=1)
    rows2 = []
    for blk, gg in list(g2.groupby("block")) + [("all complete weeks", g2)]:
        w = gg["weight"].to_numpy(float)
        f, a = gg["hf"].to_numpy(bool), gg["any8"].to_numpy(bool)
        tot = w.sum()
        rows2.append({"block": blk, "hard-failure PC-weeks (fleet weighted)": float((w * f).sum()), "PC-weeks with an 8-issue ticket (fleet weighted)": float((w * a).sum()),
                      "hard-failure PC-weeks with an 8-issue ticket the same week": float((w * f * a).sum()), "share of hard-failure PC-weeks with a ticket": float((w * f * a).sum() / (w * f).sum()),
                      "share of PC-weeks without a failure that have a ticket": float((w * ~f * a).sum() / (w * ~f).sum()), "share of ticket PC-weeks that have a hard failure": float((w * f * a).sum() / (w * a).sum()),
                      "lift: ticket rate with a failure over without": float(((w * f * a).sum() / (w * f).sum()) / ((w * ~f * a).sum() / (w * ~f).sum()))})
    out["hard_failure_vs_8_issue_tickets_same_week"] = pd.DataFrame(rows2)
    left = R[(~R["hf_complete"])]
    out["hard_failure_rows_left_out"] = pd.DataFrame([{"rows": len(left), "saturdays": ", ".join(sorted({str(d.date()) for d in left["ref_day"]})), "reason": "the label window runs past 6 Sep 2026, the last day that is ever read"}])
    return out


# ------------------------------------------------------------------------------------------------ the model
def fit_hf(R: pd.DataFrame, log=S.log) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
    """Direct A4 (XGBoost, step-16 setting) on the label: out-of-fold scores of the training rows and full-fit scores of the validation rows."""
    tr = DT.load_block(1, "train", A4_GROUPS)
    va = DT.load_block(1, "validation", A4_GROUPS)
    cols = DT.kept_columns(1, A4_GROUPS)
    lab = R.drop_duplicates(["pc_key", "ref_day", "block"]).set_index(["pc_key", "ref_day", "block"])["hf"]
    for d, b in ((tr, "train"), (va, "validation")):
        d["ref_day"] = pd.to_datetime(d["ref_day"]).astype("datetime64[ns]")
        d["t0"] = lab.reindex(pd.MultiIndex.from_arrays([d["pc_key"], d["ref_day"], np.full(len(d), b)])).to_numpy().astype(int)
    params = algos.resolve_params("classifier", "xgboost", "default")
    log(f"hard-failure model: A4 inputs ({len(cols)}), {len(tr):,} training rows, {int(tr['t0'].sum()):,} positives; 1 issue x 6 fits; estimate about 1 min, 0 MB of disk")
    sc = PL.run_classifier(tr, va, cols, "xgboost", params, S.SEED, FS.fv()["oof_folds"], False, log, issues=[0])
    return sc.raw[:, 0], sc.oof[:, 0], {"fit_seconds": float(sc.fit_seconds[0] + sc.oof_seconds[0]), "resolved": sc.resolved[0]}


def prep_boot(pcs: pd.Series) -> np.ndarray:
    codes, uniq = pd.factorize(pcs)
    W = np.random.RandomState(int(FS.fv()["reference_seed"])).poisson(1.0, size=(1000, len(uniq))).astype(np.float64)
    return W[:, codes]


def metrics(R: pd.DataFrame, score: np.ndarray, split: str = "validation") -> Dict[str, pd.DataFrame]:
    """ROC-AUC, average precision, and the flag at 1% and 5% on the complete validation weeks (W32-W35)."""
    w = get_world(1)
    v = R[R["block"] == split].reset_index(drop=True)
    assert (v["pc_key"].to_numpy() == w.rows_v["pc_key"].to_numpy()).all() and (pd.to_datetime(v["ref_day"]).to_numpy() == pd.to_datetime(w.rows_v["ref_day"]).to_numpy()).all()
    ok = v["hf_complete"].to_numpy()
    y = v["hf"].to_numpy(float)
    wt = v["weight"].to_numpy(float)
    mult = prep_boot(v["pc_key"][ok])
    yy, ww, ss = y[ok], wt[ok], score[ok]
    prep = MS.prep_scores(ss)
    a, p = MS.auc_ap(yy, ww, prep)
    ba, bp = [], []
    for b in range(mult.shape[0]):
        x, z = MS.auc_ap(yy, ww, prep, mult[b])
        ba.append(x), bp.append(z)
    base = float((ww * yy).sum() / ww.sum())
    out = {"roc_ap": pd.DataFrame([{"rows": int(ok.sum()), "positive_rows": int(yy.sum()), "base_rate_fleet_weighted": base, "roc_auc": a, "roc_auc_lo": float(np.nanpercentile(ba, 2.5)), "roc_auc_hi": float(np.nanpercentile(ba, 97.5)),
                                    "average_precision": p, "ap_lo": float(np.nanpercentile(bp, 2.5)), "ap_hi": float(np.nanpercentile(bp, 97.5)), "lift_of_ap_over_base_rate": p / base}])}
    rows = []
    sat = pd.to_datetime(v["ref_day"]).to_numpy()
    n_elig = w.ctx.n_elig
    for share in (1.0, 5.0):
        f = MS.flagged_fraction(w.ctx, np.where(ok, score, -np.inf), share)
        f = np.where(ok, f, 0.0)
        flagged = (f * wt)
        caught = (f * wt * y)
        elig = sum(n for s, n in n_elig.items() if (pd.Timestamp(s) + pd.Timedelta(days=6)) <= LAST_DAY)
        tot_pos = float((wt * y)[ok].sum())
        # resamples of PCs
        Mu = prep_boot(v["pc_key"])
        B_fl, B_ca, B_pos = Mu @ flagged, Mu @ caught, Mu @ (wt * y * ok)
        wsum = float((wt * ok).sum())
        lift = (caught.sum() / flagged.sum()) / (tot_pos / wsum)                         # precision among the flagged over the base rate of the same rows (random flags would catch the base rate)
        bl = (B_ca / B_fl) / (B_pos / (Mu @ (wt * ok)))
        rows.append({"flag_share_pct": share, "eligible_pc_weeks": float(elig), "pcs_flagged": float(flagged.sum()), "failures_caught": float(caught.sum()), "failures_caught_lo": float(np.percentile(B_ca, 2.5)),
                     "failures_caught_hi": float(np.percentile(B_ca, 97.5)), "all_failure_pc_weeks": tot_pos, "share_of_failures_caught": float(caught.sum() / tot_pos),
                     "precision_among_flagged": float(caught.sum() / flagged.sum()), "base_rate": base, "lift_over_random": float(lift), "lift_lo": float(np.percentile(bl, 2.5)), "lift_hi": float(np.percentile(bl, 97.5)),
                     "random_would_catch": float(flagged.sum() * base)})
    out["flag"] = pd.DataFrame(rows)
    return out


# ------------------------------------------------------------------------------------------------ tickets after a failure
def tickets_after(R: pd.DataFrame, log=S.log) -> Dict[str, pd.DataFrame]:
    w = get_world(1)
    t = w.t.reset_index(drop=True)
    opened = pd.to_datetime(t["opened"])
    ok = (opened.dt.normalize() <= LAST_DAY).to_numpy()
    log(f"tickets after a hard failure: {int(ok.sum())} of {len(t)} validation tickets of the 8 issues are opened by 6 Sep (the 14-day look-back is readable); {int((~ok).sum())} later ones are left out")
    lo, hi = opened[ok].min().normalize() - pd.Timedelta(days=14), LAST_DAY
    H = hits(t["pc"][ok].unique(), lo, hi)
    d = opened.dt.normalize()
    rows = pd.DataFrame({"pc_key": t["pc"], "ref_day": d.astype("datetime64[ns]")})
    pf = window_flags(rows, H, -14, -1)
    t["hf14"] = pf["any"].to_numpy()
    t["hf14_41"] = pf["e41"].to_numpy()
    t["hf14_crash"] = pf["crash"].to_numpy()
    t["covered14"] = pf["covered"].to_numpy()
    t["in_scope"] = ok
    ts = t[t["in_scope"]]
    hrs = ts["res_hours"].astype(float)
    # base rate: the same 14-day pre-window for the frame rows of the validation Saturdays W32-W35 (weighted), and for the rows that are tickets' PC-weeks (cases)
    v = R[(R["block"] == "validation") & (R["hf_complete"])]
    wv = v["weight"].to_numpy(float)
    base = float((wv * v["hf_prev14"]).sum() / wv.sum())
    codes, uniq = pd.factorize(ts["pc"])
    Wm = np.random.RandomState(int(FS.fv()["reference_seed"])).poisson(1.0, size=(1000, len(uniq))).astype(np.float64)
    rows_out = []
    groups = [("TOTAL", np.ones(len(ts), bool))] + [(S.SHORT[i], ts[f"t{i}"].to_numpy(bool)) for i in range(S.K)]
    for lab, m in groups:
        x = ts["hf14"].to_numpy(float)
        per_num = np.bincount(codes, weights=x * m, minlength=len(uniq))
        per_den = np.bincount(codes, weights=m.astype(float), minlength=len(uniq))
        r = (Wm @ per_num) / np.maximum(Wm @ per_den, 1)
        n = int(m.sum())
        rows_out.append({"issue (a ticket counts under each issue it fits)": lab, "validation tickets by 6 Sep": n, "after a hard failure within 14 days": int((x * m).sum()), "share": float((x * m).sum() / max(n, 1)),
                         "share_lo": float(np.percentile(r, 2.5)), "share_hi": float(np.percentile(r, 97.5)), "event_41": int((ts["hf14_41"].to_numpy() & m).sum()), "orion_system_crash": int((ts["hf14_crash"].to_numpy() & m).sum()),
                         "fleet_rate_of_a_14_day_window": base, "lift_over_fleet_rate": float((x * m).sum() / max(n, 1) / base),
                         "hours_of_tickets_after_a_failure": float(hrs[(ts["hf14"].to_numpy() & m)].sum()), "hours_of_all_these_tickets": float(hrs[m].sum()),
                         "tickets_with_no_event_reading_in_the_14_days": int((~ts["covered14"].to_numpy() & m).sum())})
    return {"tickets_after_a_hard_failure": pd.DataFrame(rows_out)}


# ------------------------------------------------------------------------------------------------ the score as an input
def full_cal(oof: pd.DataFrame, raw: np.ndarray) -> np.ndarray:
    from ew.direct_daily import step0 as S0
    cal = np.full(raw.shape, np.nan)
    for i in range(S.K):
        iso = S0.fit_iso(oof, i, MXRUN.CAL_WEEKS)
        if iso is not None:
            ok = ~np.isnan(raw[:, i])
            cal[ok, i] = iso.predict(raw[ok, i])
    return cal


def stack_test(R: pd.DataFrame, hf_val: np.ndarray, hf_oof: np.ndarray, log=S.log) -> Dict[str, pd.DataFrame]:
    """A4 + the hard-failure score against A4: naming (top 3 / top 1, tickets and hours), the fleet flag at 1% and 5%, ROC-AUC and AP per issue; paired."""
    from ew.direct import registry as RG
    w = get_world(1)
    tr = DT.load_block(1, "train", A4_GROUPS)
    va = DT.load_block(1, "validation", A4_GROUPS)
    cols = DT.kept_columns(1, A4_GROUPS)
    tr[HF_COL], va[HF_COL] = hf_oof, hf_val
    params = algos.resolve_params("classifier", "xgboost", "default")
    log(f"stack test: A4 + the hard-failure score ({len(cols) + 1} inputs), 8 issues x 6 fits; estimate about 5 min, 0 MB of disk; free disk {S.free_gb():.1f} GB")
    t0 = time.time()
    sc = PL.run_classifier(tr, va, cols + [HF_COL], "xgboost", params, S.SEED, FS.fv()["oof_folds"], False, log)
    from ew.direct_daily import step0 as S0
    o = pd.DataFrame({"wk": tr["wk"].to_numpy(), "weight": tr["weight"].to_numpy(float), **{f"t{i}": tr[f"t{i}"].to_numpy() for i in range(S.K)}, **{f"oof_{i}": sc.oof[:, i] for i in range(S.K)}})
    cal_new = full_cal(o, sc.raw)
    r = MXR.latest_run("direct_v1_A4")
    d = RG.runs_root() / r["run_id"]
    sv, so = pd.read_parquet(d / "scores_validation.parquet"), pd.read_parquet(d / "scores_oof.parquet")
    assert (sv["pc_key"].to_numpy() == w.rows_v["pc_key"].to_numpy()).all()
    raw_old = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
    cal_old = full_cal(so, raw_old)
    names = {"new": "A4 + hard-failure score", "old": "direct A4"}
    hit = {"new": DM.hits_of(w, cal_new), "old": DM.hits_of(w, cal_old)}
    out: Dict[str, pd.DataFrame] = {}
    out["stack_naming"] = pd.concat([DM.table1(w, names[k], *hit[k], {}) for k in ("old", "new")], ignore_index=True)
    out["stack_naming_paired"] = DM.table2(w, names["new"], names["old"], hit["new"], hit["old"])
    out["stack_early_warning"] = pd.concat([DM.fleet_flag(w, names[k], c, {}, shares=(1.0, 5.0), rankings=("probability",)) for k, c in (("old", cal_old), ("new", cal_new))], ignore_index=True)
    H = np.where(np.isnan(w.ctx.H), 0.0, w.ctx.H)
    rows = []
    for sh in (1.0, 5.0):
        caught = {}
        for k, c in (("old", cal_old), ("new", cal_new)):
            key, named = MS.flag_choice(w.ctx, c, None)
            f = MS.flagged_fraction(w.ctx, key, sh)
            rr = np.where(w.ctx.has_row, w.ctx.row_of, 0)
            caught[k] = w.ctx.has_row * f[rr] * w.ctx.flags[np.arange(len(w.ctx.t)), named[rr]]
        D = np.column_stack([caught["new"] - caught["old"], (caught["new"] - caught["old"]) * H])
        B = MS.resample(w.ctx, D)
        for j, m in enumerate(("tickets", "hours")):
            rows.append({"contrast": "A4 + hard-failure score minus direct A4", "flag_share_pct": sh, "measure": m, "difference": float(D[:, j].sum()), "lo": float(np.percentile(B[:, j], 2.5)), "hi": float(np.percentile(B[:, j], 97.5))})
    out["stack_early_warning_paired"] = pd.DataFrame(rows)
    # ROC-AUC and AP per issue, paired
    codes, uniq = pd.factorize(w.rows_v["pc_key"])
    mult = np.random.RandomState(int(FS.fv()["reference_seed"])).poisson(1.0, size=(1000, len(uniq))).astype(np.float32)
    wt = w.rows_v["weight"].to_numpy(float)
    rr_ = []
    for i in range(S.K):
        y = w.rows_v[f"t{i}"].to_numpy(float)
        ok = ~(np.isnan(raw_old[:, i]) | np.isnan(sc.raw[:, i]))
        yy, ww, cd = y[ok], wt[ok], codes[ok]
        pa, pb = MS.prep_scores(sc.raw[ok, i]), MS.prep_scores(raw_old[ok, i])
        xa, xb = MS.auc_ap(yy, ww, pa), MS.auc_ap(yy, ww, pb)
        da, dp = [], []
        for b in range(mult.shape[0]):
            m_ = mult[b][cd]
            ra, rb = MS.auc_ap(yy, ww, pa, m_), MS.auc_ap(yy, ww, pb, m_)
            da.append(ra[0] - rb[0]), dp.append(ra[1] - rb[1])
        rr_.append({"issue": S.SHORT[i], "roc_auc_direct_A4": xb[0], "roc_auc_with_score": xa[0], "roc_auc_diff": xa[0] - xb[0], "roc_lo": float(np.nanpercentile(da, 2.5)), "roc_hi": float(np.nanpercentile(da, 97.5)),
                    "ap_direct_A4": xb[1], "ap_with_score": xa[1], "ap_diff": xa[1] - xb[1], "ap_lo": float(np.nanpercentile(dp, 2.5)), "ap_hi": float(np.nanpercentile(dp, 97.5)), "positive_rows": int(y.sum())})
    out["stack_roc_ap_paired"] = pd.DataFrame(rr_)
    out["stack_info"] = pd.DataFrame([{"fit_seconds": time.time() - t0, "inputs": len(cols) + 1}])
    return out


def run(log=S.log, reuse: bool = False) -> Dict[str, pd.DataFrame]:
    """reuse=True: the scores and the stack-test tables of an earlier run are read, only the measures of the label and of the tickets are redone."""
    t0 = time.time()
    S.check_disk("hard failures")
    R = labels(log)
    out = rate_tables(R)
    log("weekly rate of the hard-failure label:\n" + out["hard_failure_weekly_rate"].round(4).to_string(index=False))
    if reuse and (fdir() / "hf_score_validation.npy").exists():
        hf_val, hf_oof = np.load(fdir() / "hf_score_validation.npy"), np.load(fdir() / "hf_score_oof_train.npy")
    else:
        hf_val, hf_oof, info = fit_hf(R, log)
        np.save(fdir() / "hf_score_validation.npy", hf_val)
        np.save(fdir() / "hf_score_oof_train.npy", hf_oof)
    out.update(metrics(R, hf_val))
    out.update(tickets_after(R, log))
    if reuse:
        for k in ("stack_naming", "stack_naming_paired", "stack_early_warning", "stack_early_warning_paired", "stack_roc_ap_paired", "stack_info"):
            out[k] = pd.read_csv(S.report_dir() / f"hf_{k}.csv")
    else:
        out.update(stack_test(R, hf_val, hf_oof, log))
    for k, v in out.items():
        v.to_csv(S.report_dir() / f"hf_{k}.csv", index=False)
    log(f"step 6 done in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
    return out
