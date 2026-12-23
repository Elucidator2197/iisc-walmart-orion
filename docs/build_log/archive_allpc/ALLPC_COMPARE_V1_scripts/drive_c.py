"""allpc_compare_v1 driver C: C9 multi-issue structure, C11 calibration, C13 alert lists. Uses the saved fit of the reference (C00_ref, keep=True) for C13 and for the renormalised any-then-issue."""
import sys, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import numpy as np, pandas as pd
import kit as KT, runner as R, common2 as K, structs as S

what = sys.argv[1:] or ["c9", "c11", "c13"]
F = KT.frame("base")
A4 = KT.input_set(F, "A4")
W = R.worlds("base")
ref = R.evaluate("C00_ref", "A4_current", {}, A4, keep=True)
ymat_any = F.rows["label"].to_numpy(np.int8)[:, None]

if "c9" in what:
    for fold in ("fold1", "fold2", "fold3"):
        pr = {"structure": "multiclass", "ratio": 20}
        if KT.setting_key("C09_structure", "one multiclass model", pr, fold) not in KT.load_scores("C09_structure"):
            out = S.multiclass(F, fold, A4)
            cal = S.calibrate_generic(F, out, F.Y, 20)
            S.record("C09_structure", "one multiclass model", pr, fold, W[fold].vectors(cal), W[fold], out["wall"], len(A4), len(out["tr"]))
        pa = {"structure": "any then issue (renormalised per-issue chances)", "ratio": 20}
        pb = {"structure": "any then issue (multiclass among cases)", "ratio": 20}
        ka, kb = KT.setting_key("C09_structure", "any ticket, then the issue (renormalised)", pa, fold), KT.setting_key("C09_structure", "any ticket, then the issue (multiclass on cases)", pb, fold)
        st = KT.load_scores("C09_structure")
        if ka in st and kb in st:
            continue
        outa = S.generic_binary(F, fold, A4, ymat_any)
        cany = S.calibrate_generic(F, outa, ymat_any, 20)[:, 0]
        calref = np.load(KT.VEC / f"{ref[fold]['key']}_cal.npy")
        sh = np.nan_to_num(calref, nan=0.0)
        tot = sh.sum(1, keepdims=True)
        share = np.where(tot > 0, sh / np.where(tot > 0, tot, 1), 1.0 / KT.NI)
        S.record("C09_structure", "any ticket, then the issue (renormalised)", pa, fold, W[fold].vectors(cany[:, None] * share), W[fold], outa["wall"], len(A4), len(outa["tr"]))
        outb = S.multiclass(F, fold, A4, cases_only=True)
        S.record("C09_structure", "any ticket, then the issue (multiclass on cases)", pb, fold, W[fold].vectors(cany[:, None] * outb["raw"]), W[fold], outa["wall"] + outb["wall"], len(A4), len(outa["tr"]))

if "c11" in what:
    for fold in ("fold1", "fold2", "fold3"):
        done = KT.load_scores("C11_calibration")
        variants = [("isotonic, last 4 weeks (current)", 4, "isotonic", None), ("isotonic, last 6 weeks", 6, "isotonic", None), ("Platt, last 4 weeks", 4, "platt", None), ("Platt, last 6 weeks", 6, "platt", None),
                    ("none (raw chances)", 4, "none", None), ("per-issue choice (isotonic / Platt / none by leave-one-pair-out Brier, last 6 weeks)", 6, "per_issue", None)]
        keys = {n: KT.setting_key("C11_calibration", n, {"cal_weeks": cw, "method": m}, fold) for n, cw, m, _ in variants}
        if all(k in done for k in keys.values()):
            continue
        out = S.generic_binary(F, fold, A4, F.Y, cal_weeks=6)
        np.savez_compressed(KT.VEC / f"c11_{fold}_fit.npz", raw=out["raw"], oof=out["oof"], tr=out["tr"], ck=out["ck"])
        for n, cw, m, _ in variants:
            if m == "per_issue":
                pick = S.choose_per_issue(F, out, F.Y, 20, 6)
                cal = S.calibrate_generic(F, out, F.Y, 20, cal_weeks=cw, per_issue=pick)
                extra = {"picked": dict(zip(KT.ISSUES, pick))}
            else:
                cal = S.calibrate_generic(F, out, F.Y, 20, method=m, cal_weeks=cw)
                extra = {}
            S.record("C11_calibration", n, {"cal_weeks": cw, "method": m, **extra}, fold, W[fold].vectors(cal), W[fold], out["wall"], len(A4), len(out["tr"])) if not extra else None
            if extra:
                rec = S.record("C11_calibration", n, {"cal_weeks": cw, "method": m}, fold, W[fold].vectors(cal), W[fold], out["wall"], len(A4), len(out["tr"]))
                json.dump(extra, open(K.RES / f"c11_picks_{fold}.json", "w"))

if "c13" in what:
    KT.GRID = np.arange(0, 10.0 + 1e-9, 0.025)
    curve = [0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0]
    auto = [KT.ISSUES.index("Disk space / storage"), KT.ISSUES.index("Driver reinstall")]
    rows = []
    vec_store = {}
    for fold in ("fold1", "fold2", "fold3"):
        z = np.load(KT.VEC / f"{ref[fold]['key']}_oof.npz")
        cal = np.load(KT.VEC / f"{ref[fold]['key']}_cal.npy")
        tr = z["tr"]
        last4 = sorted(set(F.wk[tr]))[-4:]
        Y = KT.training_yield(F, tr, z["oof_cal"], 20, last4)
        Wf = W[fold]
        M = Wf.masked(cal)
        named = np.argmax(M, axis=1)
        key = M[np.arange(len(M)), named]
        ok = Wf.flags[np.arange(len(Wf.r0)), named[Wf.r0]] & Wf.has
        nweeks = len(np.unique(Wf.sat))
        for sh in curve:
            ff = Wf.flagged(key, sh)
            caught_fleet = np.where(Wf.has, ff[Wf.r0], 0.0) * ok
            shares = {sh: KT.allocate(Y, sh)}
            caught_pi = Wf.per_issue_vectors(cal, {0.25: shares[sh], 1.0: shares[sh], 5.0: shares[sh]})["c1"]
            alerts_f = float((Wf.w * ff).sum()) / nweeks
            pi_alerts = float(sum((Wf.w * Wf.flagged(M[:, i], shares[sh][i])).sum() for i in range(KT.NI) if shares[sh][i] > 0)) / nweeks
            for lst, cv, al in (("fleet list", caught_fleet, alerts_f), ("per-issue budgets", caught_pi, pi_alerts)):
                rows.append({"fold": fold, "list": lst, "budget_pct": sh, "tickets_caught": float(cv.sum()), "hours_caught": float((cv * np.nan_to_num(Wf.hours)).sum()), "alerts_per_saturday": al, "scorable": int(Wf.has.sum()),
                             "tickets_with_hours": int((cv > 0).sum())})
            vec_store[(fold, sh)] = (caught_fleet, caught_pi)
        # tiers: T = top t% of the fleet list; A = AUTO issues named in the top 5% list, not in T
        f5 = Wf.flagged(key, 5.0)
        for t in (0.1, 0.25, 0.5):
            fT = Wf.flagged(key, t)
            inT = fT > 0
            cT = np.where(Wf.has, fT[Wf.r0], 0.0) * ok
            Arow = (f5 > 0) & np.isin(named, auto) & ~inT
            cA = np.where(Wf.has, (f5 * Arow)[Wf.r0], 0.0) * ok
            for lst, cv, al in ((f"tier T technician {t}%", cT, float((Wf.w * fT).sum()) / nweeks), (f"tier A automatic (Disk, Driver in the 5% list, not in T) with T {t}%", cA, float((Wf.w * f5 * Arow).sum()) / nweeks),
                                (f"T {t}% + A", np.maximum(cT, cA), float((Wf.w * np.maximum(fT, f5 * Arow)).sum()) / nweeks)):
                rows.append({"fold": fold, "list": lst, "budget_pct": t, "tickets_caught": float(cv.sum()), "hours_caught": float((cv * np.nan_to_num(Wf.hours)).sum()), "alerts_per_saturday": al, "scorable": int(Wf.has.sum()),
                             "tickets_with_hours": int((cv > 0).sum())})
    df = pd.DataFrame(rows)
    # pooled paired intervals fleet vs per-issue
    P = R.pair()
    pooled = []
    for sh in curve:
        fl = {f: {"x": vec_store[(f, sh)][0]} for f in ("fold1", "fold2", "fold3")}
        pi = {f: {"x": vec_store[(f, sh)][1]} for f in ("fold1", "fold2", "fold3")}
        s_f, lo_f, hi_f = P.pooled(fl, "x")
        s_p, lo_p, hi_p = P.pooled(pi, "x")
        d, dl, dh = P.diff(pi, fl, "x")
        pooled.append({"budget_pct": sh, "fleet_tickets": s_f, "fleet_lo": lo_f, "fleet_hi": hi_f, "per_issue_tickets": s_p, "per_issue_lo": lo_p, "per_issue_hi": hi_p, "diff_per_issue_minus_fleet": d, "diff_lo": dl, "diff_hi": dh})
    K.write_csv(df, "c13_list_curve_by_fold.csv")
    K.write_csv(pd.DataFrame(pooled), "c13_list_pooled_paired.csv")
if "c13" in what:
    for f in list(KT.VEC.glob("*_oof.npz")) + list(KT.VEC.glob("*_raw.npy")):
        f.unlink()
K.clean_tmp()
K.log("driver C done: " + " ".join(what))
