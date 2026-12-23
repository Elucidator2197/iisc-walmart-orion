"""ALLPC_EDA_V1, part 5: can it be predicted? Simple checks, no model.

Rows = PC x Saturday S for the TRAINING Saturdays W22-W31 only (the PC has 7+ days with telemetry in the 43 days ending the day before S: the frame's eligibility); the label of a candidate issue =
the PC has a P ticket of that issue opened in [S, S+7). Per candidate issue and per PC type (ALL PCs = Windows + Mac + VM, then each type):
 - the one-input ROC-AUC of each READING FAMILY SCORE (15 families: telemetry, events, system events and the 12 NEW families). Family score of a row = the mean, over the family's columns that have a
   value, of the within-Saturday percentile rank (over all eligible PCs) of the column's mean over the 7 days S-7 .. S-1, with the direction fixed beforehand (the frame's `bad_low` columns,
   disk_free and perf_score, are bad when low; every other column is bad when high). Nothing is fitted. Rows without any value for the family are not scored; the AUC is on scored rows and the
   share of the issue's cases that are scored is written beside it. Two AUCs are written: the fixed direction (0.5 = no signal, below 0.5 = the other way round) and the best direction
   max(AUC, 1 - AUC).
 - the one-input ROC-AUC of the PC's OWN PAST TICKETS: the number of P tickets of the same issue opened in the 28 (and 90) days before S, and the number of P tickets of any issue in the 28 days.
Cases per block (the 30-case floor): cases = PC x Saturday with at least one ticket of the issue in the next 7 days, for the PCs with readings (train W22-W31, validation W32-W36); test W37-W41 and live
W42-W43 only COUNT tickets (no reading is read, no case is built).
Writes reports/allpc_eda_v1/p5_*.csv. Readings up to 6 Sep only.

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p5_signals.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
from scipy.stats import rankdata

import common as C
import p1_data as P1
import tables as T

TRAIN_W = list(range(22, 32))
ALL_W = list(range(22, 37))
BAD_LOW = set(C.frame_cfg().get("bad_low", []))
FAMILIES = ["telemetry", "events", "system_events", "battery", "hygiene", "perf_summary", "wifi", "netadapter", "dhcp", "crash", "topproc", "appperf", "drverr", "gpu", "perfevent"]
CASE_PTYPES = ["ALL PCs"] + C.WORK


def auc_from_ranks(rank_sum_pos: np.ndarray, n_pos: np.ndarray, n: int) -> np.ndarray:
    n_neg = n - n_pos
    with np.errstate(divide="ignore", invalid="ignore"):
        return (rank_sum_pos - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def hanley_se(auc: np.ndarray, n_pos: np.ndarray, n_neg: np.ndarray) -> np.ndarray:
    q1, q2 = auc / (2 - auc), 2 * auc ** 2 / (1 + auc)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.sqrt((auc * (1 - auc) + (n_pos - 1) * (q1 - auc ** 2) + (n_neg - 1) * (q2 - auc ** 2)) / (n_pos * n_neg))


def pooled_auc(score: np.ndarray, L: np.ndarray, mask: np.ndarray, strata: np.ndarray) -> np.ndarray:
    """AUC inside strata (PC type x has-battery-rows, a laptop proxy), pooled with the weights n_pos x n_neg: the chance that a case outranks a non-case of the SAME stratum.
    Removes the part of the one-input AUC that only says 'laptop or desktop' or 'Mac or Windows'."""
    num = np.zeros(L.shape[1])
    den = np.zeros(L.shape[1])
    for s_ in np.unique(strata[mask]):
        m = mask & (strata == s_) & np.isfinite(score)
        n = int(m.sum())
        if n == 0:
            continue
        r = rankdata(score[m], method="average")
        Lm = L[m].astype(np.float64)
        n_pos = Lm.sum(axis=0)
        auc = auc_from_ranks(r.astype(np.float64) @ Lm, n_pos, n)
        w = n_pos * (n - n_pos)
        ok = np.isfinite(auc) & (w > 0)
        num[ok] += w[ok] * auc[ok]
        den[ok] += w[ok]
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(den > 0, num / den, np.nan)


def score_table(score: np.ndarray, L: np.ndarray, mask: np.ndarray, cand: list, label: dict, strata: np.ndarray | None = None) -> list:
    """AUC (fixed direction, best direction), cases scored, for every candidate (columns of L) on the rows of mask where the score is finite."""
    m = mask & np.isfinite(score)
    n = int(m.sum())
    out = []
    if n == 0:
        return out
    r = rankdata(score[m], method="average")
    Lm = L[m].astype(np.float32)
    n_pos = Lm.sum(axis=0).astype(np.float64)
    rs = r.astype(np.float64) @ Lm.astype(np.float64)
    auc = auc_from_ranks(rs, n_pos, n)
    se = hanley_se(auc, n_pos, n - n_pos)
    tot_pos = L[mask].sum(axis=0)
    wa = pooled_auc(score, L, mask, strata) if strata is not None else np.full(len(cand), np.nan)
    for j, c in enumerate(cand):
        a = float(auc[j]) if np.isfinite(auc[j]) else np.nan
        out.append({**label, "candidate": c, "auc_within_class": round(float(wa[j]), 4) if np.isfinite(wa[j]) else np.nan, "rows_scored": n, "cases_scored": int(n_pos[j]), "cases_in_rows": int(tot_pos[j]), "share_of_cases_scored": round(float(n_pos[j] / tot_pos[j]), 4) if tot_pos[j] else np.nan,
                    "auc_fixed_direction": round(a, 4) if a == a else np.nan, "auc_best_direction": round(max(a, 1 - a), 4) if a == a else np.nan, "auc_se": round(float(se[j]), 4) if np.isfinite(se[j]) else np.nan})
    return out


def main() -> None:
    t0 = time.time()
    C.guard("start p5")
    cand_df = pd.read_parquet(C.TMP / "p_cand.parquet")
    cand = [c[3:] for c in cand_df.columns if c.startswith("c::")]
    flags = cand_df[["c::" + c for c in cand]].to_numpy(dtype=bool)
    C.log(f"{len(cand_df):,} P tickets, {len(cand)} candidates")
    con = C.connect(memory="20GB", threads=6, tmp_limit="5GB")
    C.make_classes(con, with_all=False)
    C.telemetry_counts(con)
    tel = con.execute("SELECT t.*, c.ptype FROM tel_cnt t JOIN reg_cls c USING (pc_key) WHERE c.ptype IN ('Windows', 'Mac', 'VM')").df()
    C.log(f"eligibility table: {len(tel):,} PCs with readings of the three work types")

    # ---------------------------------------------------------------- rows: eligible PC x Saturday
    rows = []
    for w in ALL_W:
        e = tel.loc[tel[f"c{w}"] >= C.MIN_DAYS, ["pc_key", "ptype"]].copy()
        e["w"] = w
        rows.append(e)
    R = pd.concat(rows, ignore_index=True)
    R["row"] = np.arange(len(R))
    C.log(f"eligible PC-Saturdays W22-W36: {len(R):,}")

    # labels: any ticket of the candidate in the window of the Saturday, for P tickets of work-type PCs
    ct = cand_df[cand_df["ptype"].isin(C.WORK)][["pc", "wk"]].copy()
    ct[[f"f{j}" for j in range(len(cand))]] = flags[cand_df["ptype"].isin(C.WORK).to_numpy()]
    cpw = ct.groupby(["pc", "wk"], as_index=False).max()
    Rl = R.merge(cpw, left_on=["pc_key", "w"], right_on=["pc", "wk"], how="left")
    assert len(Rl) == len(R)
    Lall = Rl[[f"f{j}" for j in range(len(cand))]].fillna(False).to_numpy(dtype=bool)
    del Rl, cpw, ct

    # ---------------------------------------------------------------- cases per block and PC type (train W22-W31, validation W32-W36 with readings; tickets for every block)
    blk = np.where(R["w"].between(22, 31), "train W22-W31", "validation W32-W36")
    crow = []
    for c_i, c in enumerate(cand):
        tm = cand_df["c::" + c].to_numpy()
        for g in CASE_PTYPES:
            gm = cand_df["ptype"].isin(C.WORK).to_numpy() if g == "ALL PCs" else (cand_df["ptype"] == g).to_numpy()
            for b in C.BLOCKS:
                bm = (cand_df["block"] == b).to_numpy()
                n_t = int((tm & gm & bm).sum())
                pcs = int(cand_df.loc[tm & gm & bm, "pc"].nunique())
                if b in ("train W22-W31", "validation W32-W36"):
                    rm = (blk == b) & (np.ones(len(R), bool) if g == "ALL PCs" else (R["ptype"] == g).to_numpy())
                    cases = int(Lall[rm, c_i].sum())
                    rows_b = int(rm.sum())
                else:
                    cases, rows_b = np.nan, np.nan
                crow.append({"candidate": c, "ptype": g, "block": b, "tickets": n_t, "distinct_pcs": pcs, "cases_pc_saturday": cases, "eligible_pc_saturdays": rows_b})
    cases = pd.DataFrame(crow)
    cases["tickets_per_1000_pc_weeks"] = np.where(cases["eligible_pc_saturdays"] > 0, 1000 * cases["cases_pc_saturday"] / cases["eligible_pc_saturdays"], np.nan).round(3)
    cases["cases_under_30"] = cases["cases_pc_saturday"] < C.MIN_BLOCK
    cases["tickets_under_30"] = cases["tickets"] < C.MIN_BLOCK
    C.write_csv(cases, "p5_cases_by_block.csv")
    C.log(f"cases written ({time.time() - t0:.0f}s)")

    # ---------------------------------------------------------------- training rows for the AUCs
    tr = (R["w"] <= 31).to_numpy()
    Rt = R[tr].reset_index(drop=True)
    Lt = Lall[tr]
    ptype_t = Rt["ptype"].to_numpy()
    masks = {"ALL PCs": np.ones(len(Rt), bool), **{g: ptype_t == g for g in C.WORK}}
    out = []
    # laptop proxy: the PC has battery-table rows in the training window; strata = PC type x (battery rows or not)
    bspec = [x for x in P1.frame_specs() if x.tid == "battery"][0]
    T.build_view(con, bspec, con)
    batt = set(con.execute(f"SELECT DISTINCT k FROM src WHERE d BETWEEN DATE '{C.FIRST_WINDOW_DAY}' AND DATE '{C.saturday(31)}' AND (isfinite(v0) OR isfinite(v1))").df()["k"])
    strata = np.array([f"{p}|{'battery' if k in batt else 'no battery'}" for p, k in zip(Rt["ptype"], Rt["pc_key"])])
    C.log("strata: " + str(pd.Series(strata).value_counts().to_dict()))

    # ---------------------------------------------------------------- reading family scores
    specs = {s.tid: s for s in P1.frame_specs() if s.tid in FAMILIES}
    key = pd.MultiIndex.from_arrays([Rt["pc_key"], Rt["w"]])
    elig_by_w = {w: Rt.loc[Rt["w"] == w, "pc_key"] for w in TRAIN_W}
    ncols = {}
    for fam in FAMILIES:
        s = specs[fam]
        t1 = time.time()
        recs = T.build_view(con, s, con)
        ncols[fam] = len(recs)
        parts = []
        for chunk in (TRAIN_W[:4], TRAIN_W[4:7], TRAIN_W[7:]):
            aggs = []
            for w in chunk:
                a, b = C.saturday(w) - pd.Timedelta(days=7).to_pytimedelta(), C.saturday(w) - pd.Timedelta(days=1).to_pytimedelta()
                for r in recs:
                    aggs.append(f"avg(v{r['idx']}) FILTER (WHERE d BETWEEN DATE '{a}' AND DATE '{b}') AS s{w}_{r['idx']}")
            df = con.execute(f"SELECT k, {', '.join(aggs)} FROM src GROUP BY k").df()
            for w in chunk:
                cols = [f"s{w}_{r['idx']}" for r in recs]
                sub = df[["k"] + cols].set_index("k")
                names = [r["name"] for r in recs]
                for cc, nm in zip(cols, names):
                    if nm in BAD_LOW:
                        sub[cc] = -sub[cc]
                sub = sub.loc[sub.index.intersection(elig_by_w[w])]
                pct = sub.rank(pct=True, method="average")
                f = pct.mean(axis=1, skipna=True)
                f = f[pct.notna().any(axis=1)]
                parts.append(pd.DataFrame({"pc_key": f.index, "w": w, "score": f.to_numpy(dtype=np.float32)}))
            del df
        S = pd.concat(parts, ignore_index=True)
        Sj = Rt[["pc_key", "w"]].merge(S, on=["pc_key", "w"], how="left")
        score = Sj["score"].to_numpy(dtype=np.float64)
        for g, m in masks.items():
            out += score_table(score, Lt, m, cand, {"input": f"reading family: {fam}", "input_kind": "reading family", "ptype": g}, strata)
        C.log(f"{fam}: {len(recs)} columns, scored rows {int(np.isfinite(score).sum()):,}, {time.time() - t1:.0f}s")
        del S, Sj
        C.write_csv(pd.DataFrame(out), "p5_auc_one_input.csv")
        C.guard(fam)

    # ---------------------------------------------------------------- the PC's own past tickets
    tix = cand_df[cand_df["ptype"].isin(C.WORK)][["pc", "opened"]].copy()
    tix["day"] = pd.to_datetime(tix["opened"]).dt.normalize()
    for j in range(len(cand)):
        tix[f"f{j}"] = flags[cand_df["ptype"].isin(C.WORK).to_numpy()][:, j].astype(np.int8)
    tix["any"] = 1
    con.register("tix_df", tix.drop(columns=["opened"]))
    sat = Rt[["pc_key", "w"]].copy()
    sat["sat"] = pd.to_datetime([C.saturday(w) for w in sat["w"]])
    sat["row"] = np.arange(len(sat))
    con.register("rows_df", sat)
    for days, tag in ((28, "28 days"), (90, "90 days")):
        sums = ", ".join(f"sum(t.f{j}) AS h{j}" for j in range(len(cand))) + ", sum(t.any) AS hany"
        H = con.execute(f"SELECT r.row, {sums} FROM rows_df r JOIN tix_df t ON t.pc = r.pc_key AND t.day >= r.sat - INTERVAL {days} DAY AND t.day < r.sat GROUP BY r.row").df()
        Hm = np.zeros((len(sat), len(cand)), dtype=np.float64)
        Hany = np.zeros(len(sat), dtype=np.float64)
        idx = H["row"].to_numpy()
        for j in range(len(cand)):
            Hm[idx, j] = H[f"h{j}"].to_numpy()
        Hany[idx] = H["hany"].to_numpy()
        for g, m in masks.items():
            # same issue: each candidate has its own score column
            n = int(m.sum())
            Lm = Lt[m].astype(np.float64)
            n_pos = Lm.sum(axis=0)
            for j, c in enumerate(cand):
                r = rankdata(Hm[m, j], method="average")
                auc = float(auc_from_ranks(np.array([r @ Lm[:, j]]), np.array([n_pos[j]]), n)[0])
                se = float(hanley_se(np.array([auc]), np.array([n_pos[j]]), np.array([n - n_pos[j]]))[0]) if auc == auc else np.nan
                wa = float(pooled_auc(Hm[:, j], Lt[:, [j]], m, strata)[0])
                out.append({"input": f"own past tickets of the same issue, {tag} before S", "input_kind": "own past tickets", "ptype": g, "candidate": c, "auc_within_class": round(wa, 4) if wa == wa else np.nan, "rows_scored": n, "cases_scored": int(n_pos[j]),
                            "cases_in_rows": int(n_pos[j]), "share_of_cases_scored": 1.0, "auc_fixed_direction": round(auc, 4), "auc_best_direction": round(max(auc, 1 - auc), 4), "auc_se": round(se, 4)})
            if days == 28:
                out += score_table(Hany, Lt, m, cand, {"input": "own past tickets of any issue, 28 days before S", "input_kind": "own past tickets", "ptype": g}, strata)
        C.log(f"history {tag} done ({time.time() - t0:.0f}s)")
    res = pd.DataFrame(out)
    C.write_csv(res, "p5_auc_one_input.csv")
    C.write_csv(pd.DataFrame([{"family": f, "columns": n} for f, n in ncols.items()]), "p5_family_columns.csv")
    C.write_csv(pd.DataFrame([{"train_rows_all_pcs": len(Rt), **{f"train_rows_{g}": int(m.sum()) for g, m in masks.items() if g != "ALL PCs"}}]), "p5_train_rows.csv")
    C.log(f"p5 finished in {time.time() - t0:.0f}s; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
