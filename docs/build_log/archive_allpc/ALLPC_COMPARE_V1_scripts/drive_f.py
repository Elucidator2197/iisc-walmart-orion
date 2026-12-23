"""allpc_compare_v1 driver F: C12 scoring cadence at equal alerts per week (b = 1% and 5% of the eligible PCs per week).
Arms: (1) the weekly Saturday list (the current choice); (2) a DAILY list: every day of the check period a list of b/7 % of that day's eligible PCs; (3) Saturday + daily top-up: the Saturday list at b/2 and
the 6 following days at b/12 each. One model per fold: the weekly-trained A4 XGBoost (step-16 setting, ratio 20, isotonic on the last 4 training weeks) applied to the daily rows (43-day window ending the
day before the alert day); it is NOT retrained on daily rows (REDUCED: retraining on daily rows cost 58 min of fitting in direct_daily_v1). Alert days: from the Saturday of the first check week to the
last day of the check period, at most Sat 12 Sep (no reading after Fri 18 Sep). Tickets scored (same set for all arms): opened from 6 days after the first alert day (so every ticket has its 7 alert days)
to the last alert day. A ticket is caught when an alert of an arm on one of the 7 days up to its opened day flags the PC with the issue named. Daily rows: cases + up to 20 healthy per case and stratum with weights."""
import json, sys
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs/build_log/ALLPC_COMPARE_V1_scripts")); sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd, duckdb
import kit as KT, runner as R, common2 as K, s2_frame as S2
from ew.frame_v3b import build as BU, features as FE, settings as ST, static as SC
from ew.improve.i8_mac import allpc_frame as AF

DD = K.RES / "frame" / "daily"
LAST_ALERT = pd.Timestamp("2026-09-12")
RATIO = 20
ARMS = ("weekly Saturday list", "daily list (b/7 each day)", "Saturday b/2 + daily top-up b/12 (6 days)")


def alert_days():
    out = {}
    for fold, (_, ck) in KT.FOLDS.items():
        a = ST.ref_day(ck[0]); b = min(ST.ref_day(ck[1]) + pd.Timedelta(days=6), LAST_ALERT)
        out[fold] = list(pd.date_range(a, b))
    return out


def base_tickets():
    t = pd.read_parquet(K.DATA / "tickets_p.parquet"); t = t[~t["bulk_closed"]].reset_index(drop=True)
    return t


def build_daily():
    if (DD / "X.parquet").exists():
        return
    K.guard("daily frame")
    DD.mkdir(parents=True, exist_ok=True)
    S2.patch_settings(43, 22, KT.NI)
    t = base_tickets()
    tcols = [f"t{i}" for i in range(KT.NI)]
    con = duckdb.connect()
    con.execute(f"SET memory_limit='14GB'; SET threads=8; SET temp_directory='{K.TMP}'; SET max_temp_directory_size='8GB'; SET preserve_insertion_order=false")
    reg = con.execute(f"SELECT pc_key AS pc, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM' ELSE NULL END AS ptype FROM read_parquet('{K.REG}')").df().dropna()
    con.register("reg_df", reg); con.execute("CREATE OR REPLACE TEMP TABLE regw AS SELECT * FROM reg_df")
    days = [d for v in alert_days().values() for d in v]
    files = sorted(str(p) for p in (ROOT / "data/store/fleet/telemetry").glob("2026-W*.parquet") if int(p.stem[6:8]) <= 38)
    lo, hi = ST.window(min(days), 1)[0], ST.window(max(days), 1)[1]
    con.execute(f"CREATE OR REPLACE TEMP TABLE tdays AS SELECT DISTINCT t.pc_key, CAST(t.date AS DATE) AS day FROM read_parquet({files}) t JOIN regw r ON r.pc = t.pc_key WHERE CAST(t.date AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{hi.date()}'")
    T = np.column_stack([t[c].to_numpy() for c in tcols]); X = np.column_stack([t[f"x{i}"].to_numpy() for i in range(len(S2.LEFT))])
    tt = pd.DataFrame(T, columns=tcols); tt["any_left"] = X.any(1); tt["pc"] = t["pc"].to_numpy(); tt["day"] = pd.to_datetime(t["opened"]).dt.normalize().to_numpy()
    out = []
    for k, D in enumerate(days):
        a, b = ST.window(D, 1)
        cov = con.execute(f"SELECT pc_key AS pc, count(*) AS days FROM tdays WHERE day BETWEEN DATE '{a.date()}' AND DATE '{b.date()}' GROUP BY 1 HAVING count(*) >= {S2.MIN_DAYS}").df().merge(reg, on="pc").sort_values("pc", kind="mergesort").reset_index(drop=True)
        m = (tt["day"] >= D) & (tt["day"] <= D + pd.Timedelta(days=6))
        g = tt[m].groupby("pc")[tcols + ["any_left"]].max()
        d = cov.merge(g, left_on="pc", right_index=True, how="left")
        for c in tcols + ["any_left"]:
            d[c] = d[c].fillna(False).astype(bool)
        d["case"] = d[tcols].any(axis=1); d["wk"] = k; d["ref_day"] = D
        out.append(d)
    el = pd.concat(out, ignore_index=True)
    S2.RMAX = RATIO
    rows = S2.sample_rows(el)
    rows["wk"] = pd.to_datetime(rows["ref_day"]).dt.isocalendar().week.astype(int).to_numpy()
    rows = rows.drop(columns=["case", "any_left"]).reset_index(drop=True)
    rows.to_parquet(DD / "rows.parquet", index=False, compression="zstd")
    K.log(f"daily rows: {len(rows):,} ({int(rows['label'].sum()):,} cases) for {len(days)} alert days")
    L = S2.long_tickets(t)
    np.save(DD / "open.npy", SC.open_matrix(rows, L))
    cols = BU.source_columns()
    caps = json.loads((ST.frame_dir() / "top_process_caps.json").read_text())["caps"]
    bld = FE.Builder(con, cols, caps, K.RES / "frame" / "daystats", 1)
    groups = S2.column_groups()
    o = bld.build(rows, ("CORE", "EVENTS", "NEW"), variants=("raw",), log=lambda m: None)["raw"]
    chg = SC.change_counts(rows, 1, con); pres = SC.presence(rows, 1, con); hist = SC.history(rows, L)
    prof = pd.concat([AF.style_profile(rows, groups["PROFILE"]), SC.device_extra_profile(con, rows, 1).reset_index(drop=True), SC.has_battery_reading(con, rows, 1).reset_index(drop=True)], axis=1)
    data = pd.concat([o["CORE"], o["EVENTS"], o["NEW"], chg, pres, prof, hist], axis=1)
    want = groups["CORE"] + groups["EVENTS"] + groups["NEW"] + groups["PRESENCE"] + groups["PROFILE"] + groups["HISTORY"]
    Xd = pd.DataFrame({c: (data[c].to_numpy(np.float32) if c in data.columns else np.full(len(rows), np.nan, np.float32)) for c in want})
    ptype = pd.read_parquet(K.REG, columns=["pc_key", "exclusion"]).drop_duplicates("pc_key").set_index("pc_key")["exclusion"].reindex(rows["pc_key"]).to_numpy()
    Xd["pf_platform__mac"] = (ptype == "Mac").astype(np.float32); Xd["pf_platform__vm"] = (ptype == "virtual machine").astype(np.float32)
    Xd.to_parquet(DD / "X.parquet", index=False, compression="zstd")
    K.log("daily inputs built")


def fold_model(F, fold, colidx, Xd):
    """A4 XGBoost fits of the fold, as KT.fold_fit, with the daily rows predicted too. Returns calibrated chances of the check rows and of the daily rows."""
    (tlo, thi), (clo, chi) = KT.FOLDS[fold]
    tr = F.sel(tlo, thi, KT.TRAIN_RATIO); ck = F.sel(clo, chi, KT.CHECK_RATIO)
    cols = np.asarray(colidx)
    Xs = np.ascontiguousarray(np.vstack([F.X[np.ix_(np.concatenate([tr, ck]), cols)], Xd[:, cols]]))
    wk_tr = F.wk[tr]; last = sorted(set(wk_tr))[-4:]; pairs = [last[j:j + 2] for j in range(0, 4, 2)]
    Y = np.vstack([F.Y[np.concatenate([tr, ck])], np.zeros((len(Xd), KT.NI), np.int8)])
    KT._G.clear(); KT._G.update(X=Xs, Y=Y, sw=None, fam="xgb", p={}, seed=0, balanced=False)
    pos_tr = np.arange(len(tr)); pos_pred = len(tr) + np.arange(len(ck) + len(Xd))
    tasks = []
    for i in range(KT.NI):
        tasks.append((i, pos_tr, pos_pred, ("full", i)))
        for q, pr in enumerate(pairs):
            held = np.isin(wk_tr, pr)
            tasks.append((i, pos_tr[~held], pos_tr[held], ("oof", i, q)))
    res = KT.run_tasks(tasks, KT.adaptive_nproc())
    raw = np.full((len(pos_pred), KT.NI), np.nan, np.float32); oof = np.full((len(tr), KT.NI), np.nan, np.float32)
    for key, i, out, s in res:
        if key[0] == "full": raw[:, i] = out
        else: oof[np.isin(wk_tr, pairs[key[2]]), i] = out
    KT._G.clear()
    # calibrate() needs raw of the check rows only; the daily rows go through the same isotonic maps, so calibrate the stacked matrix by passing it as 'raw'
    c = KT.calibrate(F, tr, ck, raw, oof, 4, KT.TRAIN_RATIO, 0.0, 0.0)
    return c["cal"][:len(ck)], c["cal"][len(ck):]


def run():
    F = KT.frame("base"); W = R.worlds("base"); A4 = KT.input_set(F, "A4")
    need = any(not (K.RES / f"c12_{f}.npz").exists() for f in KT.FOLDS)
    if need:
        build_daily()
    rows_d = pd.read_parquet(DD / "rows.parquet"); open_all = np.load(DD / "open.npy")
    Xd_all = None
    if need:
        Xd_all = pd.read_parquet(DD / "X.parquet"); assert list(Xd_all.columns) == F.cols
        Xd_all = Xd_all.to_numpy(np.float32)
    # opened day of the scored tickets of the base frame (same order as s2_frame.build: tickets of the 11 issues, S, kept weeks 22..37)
    t = base_tickets(); T = np.column_stack([t[f"t{i}"].to_numpy() for i in range(KT.NI)]); tm = t[T.any(1)].reset_index(drop=True)
    day = pd.to_datetime(tm["opened"]).dt.normalize()
    Sd = day - pd.to_timedelta((day.dt.dayofweek + 2) % 7, unit="D")
    wk = Sd.dt.isocalendar().week.astype(int)
    keepm = ((wk >= 22) & (wk <= S2.LAST_WEEK)).to_numpy()
    opened = day[keepm].to_numpy()
    assert len(opened) == len(F.tick) and (tm["pc"].to_numpy()[keepm] == F.tick["pc"].to_numpy()).all()
    ad = alert_days(); recs = []
    for fold in KT.FOLDS:
        Wf = W[fold]; days = ad[fold]
        m = ((rows_d["ref_day"] >= days[0]) & (rows_d["ref_day"] <= days[-1])).to_numpy(); idx = np.flatnonzero(m)
        z = K.RES / f"c12_{fold}.npz"
        if not z.exists():
            K.guard(f"C12 {fold}")
            cal_ck, cal_d = fold_model(F, fold, A4, Xd_all[idx]); np.savez_compressed(z, cal_ck=cal_ck, cal_d=cal_d, idx=idx)
            K.clean_tmp(); K.guard(f"after C12 {fold}")
        zz = np.load(z); cal_ck, cal_d = zz["cal_ck"], zz["cal_d"]
        # weekly keys
        Mw = Wf.masked(cal_ck); named_w = np.argmax(Mw, axis=1); key_w = Mw[np.arange(len(Mw)), named_w]
        # daily rows
        rd = rows_d.iloc[idx].reset_index(drop=True)
        keep = ((rd["rank"] < 0) | (rd["rank"] < RATIO * rd["n_case_st"])).to_numpy()
        w_d = np.where(rd["rank"] < 0, 1.0, rd["n_heal_st"] / np.maximum(np.minimum(rd["n_heal_st"], RATIO * rd["n_case_st"]), 1)).astype(float)
        Md = np.where(open_all[idx] | np.isnan(cal_d), -np.inf, cal_d); named_d = np.argmax(Md, axis=1); key_d = Md[np.arange(len(Md)), named_d]
        dayv = pd.to_datetime(rd["ref_day"]).to_numpy()
        by_day = {D: np.flatnonzero((dayv == np.datetime64(D)) & keep) for D in days}
        n_el = {D: float(w_d[ix].sum()) for D, ix in by_day.items()}
        pos = {(p, pd.Timestamp(d)): i for i, (p, d, k) in enumerate(zip(rd["pc_key"].to_numpy(), dayv, keep)) if k}      # Timestamp keys: hash by value whatever the unit

        def flag_day(D, share):
            f = np.zeros(len(rd)); ix = by_day[D]; order = ix[np.argsort(-key_d[ix], kind="mergesort")]; order = order[np.isfinite(key_d[order])]
            if not len(order): return f
            budget = share / 100.0 * n_el[D]; cum = np.cumsum(w_d[order]); full = cum <= budget; f[order[full]] = 1.0
            nxt = np.flatnonzero(~full)
            if len(nxt):
                j = nxt[0]; prev = cum[j - 1] if j > 0 else 0.0; f[order[j]] = max(0.0, min(1.0, (budget - prev) / w_d[order[j]]))
            return f
        # the fold's tickets and their opened day
        wkT = F.tick["wk"].to_numpy(); sel = (wkT >= KT.FOLDS[fold][1][0]) & (wkT <= KT.FOLDS[fold][1][1])
        op = opened[sel]; assert len(op) == len(Wf.t)
        use = Wf.has & (op >= np.datetime64(days[0] + pd.Timedelta(days=6))) & (op <= np.datetime64(days[-1]))
        pcs = Wf.t["pc"].to_numpy(); fl = Wf.flags; hrs = np.nan_to_num(Wf.hours)
        for b in (1.0, 5.0):
            fw = Wf.flagged(key_w, b); fw2 = Wf.flagged(key_w, b / 2.0)
            fd = {D: flag_day(D, b / 7.0) for D in days}; fu = {D: flag_day(D, b / 12.0) for D in days}
            cw = np.where(Wf.has, fw[Wf.r0], 0.0) * fl[np.arange(len(Wf.r0)), named_w[Wf.r0]] * use
            cd = np.zeros(len(op)); cu = np.zeros(len(op))
            cu0 = np.where(Wf.has, fw2[Wf.r0], 0.0) * fl[np.arange(len(Wf.r0)), named_w[Wf.r0]]
            for i in np.flatnonzero(use):
                o = pd.Timestamp(op[i]); S_i = pd.Timestamp(Wf.t["S"].iloc[i]); bd, bu = 0.0, float(cu0[i])
                for back in range(0, 7):
                    D = o - pd.Timedelta(days=back)
                    if D not in fd: continue
                    r = pos.get((pcs[i], D))
                    if r is None or not fl[i, named_d[r]]: continue
                    bd = max(bd, fd[D][r])
                    if D > S_i: bu = max(bu, fu[D][r])
                cd[i], cu[i] = bd, bu
            cu = cu * use
            for arm, v in zip(ARMS, (cw, cd, cu)):
                recs.append({"fold": fold, "budget": b, "arm": arm, "tickets": int(use.sum()), "vec": v, "hours": hrs * use, "pcs": pcs})
        K.log(f"C12 {fold}: {int(use.sum())} tickets scored")
    P = R.pair(); rows_out = []; fold_rows = []
    for b in (1.0, 5.0):
        by_arm = {a: {r["fold"]: {"x": r["vec"]} for r in recs if r["budget"] == b and r["arm"] == a} for a in ARMS}
        for a in ARMS:
            s, lo, hi = P.pooled(by_arm[a], "x"); r = {"budget_pct_per_week": b, "arm": a, "caught_pooled": s, "lo": lo, "hi": hi, "tickets": sum(x["tickets"] for x in recs if x["budget"] == b and x["arm"] == a)}
            if a != ARMS[0]:
                d, dl, dh = P.diff(by_arm[a], by_arm[ARMS[0]], "x"); r.update({"diff_vs_weekly": d, "diff_lo": dl, "diff_hi": dh})
            rows_out.append(r)
            for x in recs:
                if x["budget"] == b and x["arm"] == a:
                    v = x["vec"]; h = x["hours"]
                    fold_rows.append({"fold": x["fold"], "budget_pct_per_week": b, "arm": a, "tickets": x["tickets"], "caught": float(v.sum()), "hours_of_caught_tickets": float((v * h).sum()), "median_hours_of_tickets": float(np.median(h[h > 0])) if (h > 0).any() else np.nan})
    K.write_csv(pd.DataFrame(fold_rows), "c12_cadence_by_fold.csv"); K.write_csv(pd.DataFrame(rows_out), "c12_cadence_pooled.csv")
    (DD / "X.parquet").unlink(missing_ok=True)          # the daily inputs are not needed once the three folds are scored
    K.clean_tmp()
    K.log("C12 done")


if __name__ == "__main__":
    run()
