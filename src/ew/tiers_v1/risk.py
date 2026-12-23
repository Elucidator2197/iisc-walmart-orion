"""Part 2 of tiers_v1: fleet risk by hardware model, chassis type and age band, training and validation weeks only (Saturdays W22-W36, 30 May - 5 Sep 2026).

PC-weeks = scorable PC-Saturdays (the weekly rule: 7 or more days with readings in the 43 days before). Tickets = the tickets of the 8 issues opened in the 7 days from such a Saturday (the tickets of the
frame blocks train and validation, a ticket counted once in the total and under each of its issues in the per-issue rates), on a scorable PC-week. Hours = resolved minus opened, summed, no cap; a ticket with
no resolved time is a ticket with no hours. Rates are tickets per 1,000 PC-weeks; 95% intervals from 1,000 resamples of PCs (Poisson(1) weights per PC). Age band = days since first seen on the Saturday
(under 1 year, 1-2, 2-3, 3 or more; first seen = the date of the last device-table row minus its first_seen_days_ago). A group needs at least 200 scorable PCs. Hardware model names and counts only.
A model is flagged when its rate is more than twice the fleet rate and the lower end of its interval is above 1.5 times the fleet rate.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import duckdb
import numpy as np
import pandas as pd
import scipy.sparse as sp

from ew.core import paths
from ew.direct_daily import eligible as EL
from ew.direct_daily import settings as DS
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.tiers_v1 import settings as S

SAT_AD = [5 + 7 * k for k in range(15)]                 # W22 .. W36
BANDS = ["under 1 year", "1-2 years", "2-3 years", "3 years or more", "age unknown"]
MIN_PCS = 200
NB = 1000


def first_seen_dates(pcs: np.ndarray, col: str = "first_seen_days_ago") -> pd.Series:
    d3 = paths.get_fleet_store() / "extra" / "d3_device_extra__device_extra_daily"
    files = [str(p) for p in sorted(d3.glob("2026-W*.parquet")) if 22 <= int(p.stem[6:8]) <= 36]
    con = duckdb.connect(config={"threads": 8, "memory_limit": "8GB"})
    con.register("pcs_df", pd.DataFrame({"pc_key": pcs}))
    con.execute("CREATE TEMP TABLE pcs AS SELECT * FROM pcs_df")
    parts = []
    for f in files:
        cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
        if col in cols:
            parts.append(f"SELECT t.pc_key, CAST(t.date AS DATE) AS d, try_cast(t.{col} AS DOUBLE) AS fs FROM read_parquet('{f}') t JOIN pcs USING (pc_key)")
    q = " UNION ALL ".join(parts)
    df = con.execute(f"SELECT pc_key, max(d) AS d, arg_max(fs, d) FILTER (WHERE fs IS NOT NULL) AS fs, max(d) FILTER (WHERE fs IS NOT NULL) AS dfs FROM ({q}) GROUP BY pc_key").df()
    con.close()
    first = pd.to_datetime(df["dfs"]) - pd.to_timedelta(df["fs"], unit="D")
    return pd.Series(first.to_numpy(), index=df["pc_key"].to_numpy())


class Table:
    """Per-PC counts by group for the quantities: PC-weeks, tickets (total, issues 0-7), hours."""

    def __init__(self, n_pc: int, n_groups: int):
        self.q = {k: np.zeros((n_pc, n_groups), dtype=np.float32) for k in ["pcweeks", "tickets"] + [f"t{i}" for i in range(S.K)] + ["hours"]}


def boot(M: Dict[str, Any], mult_chunks, groups: int) -> Dict[str, np.ndarray]:
    out = {k: np.zeros((NB, groups), dtype=np.float64) for k in M}
    for c, mult in enumerate(mult_chunks):
        a, b = c * mult.shape[0], (c + 1) * mult.shape[0]
        for k, X in M.items():
            out[k][a:b] = (X.T @ mult.T).T if sp.issparse(X) else mult @ X
    return out


def colsum(X) -> np.ndarray:
    return np.asarray(X.sum(0)).ravel()


def summarize(M: Dict[str, np.ndarray], B: Dict[str, np.ndarray], labels: List[str], n_pcs: np.ndarray, fleet: Dict[str, Any], kind: str) -> pd.DataFrame:
    rows = []
    tot = {k: colsum(M[k]) for k in M}
    pc_share = n_pcs / fleet["pcs"]
    for g, lab in enumerate(labels):
        pw = tot["pcweeks"][g]
        if pw <= 0:
            continue
        rec = {"kind": kind, "group": lab, "scorable_pcs": int(n_pcs[g]), "pc_weeks": pw}
        with np.errstate(all="ignore"):
            rate = lambda k: tot[k][g] / pw * 1000
            rb = lambda k: B[k][:, g] / B["pcweeks"][:, g] * 1000
            rec["tickets"] = tot["tickets"][g]
            rec["tickets_per_1000_pc_weeks"] = rate("tickets")
            rec["rate_lo"], rec["rate_hi"] = float(np.nanpercentile(rb("tickets"), 2.5)), float(np.nanpercentile(rb("tickets"), 97.5))
            rec["rate_vs_fleet"] = rec["tickets_per_1000_pc_weeks"] / fleet["rate"]
            rec["rate_vs_fleet_lo"], rec["rate_vs_fleet_hi"] = rec["rate_lo"] / fleet["rate"], rec["rate_hi"] / fleet["rate"]
            for i in range(S.K):
                rec[f"rate_issue{i}"] = rate(f"t{i}")
                rec[f"rate_issue{i}_lo"], rec[f"rate_issue{i}_hi"] = float(np.nanpercentile(rb(f"t{i}"), 2.5)), float(np.nanpercentile(rb(f"t{i}"), 97.5))
                rec[f"tickets_issue{i}"] = tot[f"t{i}"][g]
            rec["hours"] = tot["hours"][g]
            rec["hours_lo"], rec["hours_hi"] = float(np.percentile(B["hours"][:, g], 2.5)), float(np.percentile(B["hours"][:, g], 97.5))
            rec["mean_hours_per_ticket"] = tot["hours"][g] / tot["tickets"][g] if tot["tickets"][g] else np.nan
            rec["share_of_tickets"] = tot["tickets"][g] / fleet["tickets"]
            rec["share_of_pcs"] = pc_share[g]
            rec["share_of_pc_weeks"] = pw / fleet["pc_weeks"]
            rec["share_of_tickets_vs_share_of_pc_weeks"] = rec["share_of_tickets"] / rec["share_of_pc_weeks"]
            rec["share_of_hours"] = tot["hours"][g] / fleet["hours"]
            rec["flag_more_than_twice_the_fleet_rate_with_interval_above_1_5x"] = bool(rec["rate_vs_fleet"] > 2.0 and rec["rate_vs_fleet_lo"] > 1.5)
        rows.append(rec)
    return pd.DataFrame(rows)


def run(log=S.log) -> Dict[str, pd.DataFrame]:
    t0 = time.time()
    S.check_disk("risk")
    P = FS.load_population()
    order = TK.train_order(P)
    bt = pd.concat([TK.block_tickets(P, "train", order), TK.block_tickets(P, "validation", order)], ignore_index=True)
    u = EL.universe()
    _, scor = EL.scorable()
    scor = scor[:, SAT_AD]                                            # [PC, 15 Saturdays]
    pcw = scor.sum(1)
    keep = np.flatnonzero(pcw > 0)
    log(f"fleet risk: {len(keep):,} PCs with at least one scorable PC-week of W22-W36, {int(scor.sum()):,} PC-weeks, {len(bt):,} tickets of the 8 issues in the frame blocks; estimate about 4 min, 0.1 GB of memory-mapped work, no disk; free disk {S.free_gb():.1f} GB")
    pos_all = pd.Series(np.arange(len(u)), index=u)
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "chassis_type"]).drop_duplicates("pc_key").set_index("pc_key")
    pcs_k = u[keep].to_numpy()
    model = reg["model"].reindex(pcs_k).astype("object").fillna("(no model recorded)").to_numpy()
    chassis = reg["chassis_type"].reindex(pcs_k).astype("object").fillna("(none)").to_numpy()
    sat_dates = np.array([DS.TRAIN_FIRST + pd.Timedelta(days=a) for a in SAT_AD], dtype="datetime64[ns]")

    def bands_of(col: str) -> np.ndarray:
        first = first_seen_dates(pcs_k, col).reindex(pcs_k)
        log(f"{col}: date found for {int(first.notna().sum()):,} of {len(keep):,} PCs; oldest {(pd.Timestamp('2026-09-05') - first.min()).days if first.notna().any() else 'n/a'} days")
        age = (sat_dates[None, :] - first.to_numpy(dtype="datetime64[ns]")[:, None]) / np.timedelta64(1, "D")          # [PC, 15]
        return np.where(np.isnan(age), 4, np.clip(age // 365, 0, 3)).astype(int)

    band = bands_of("first_seen_days_ago")
    band_bios = bands_of("bios_release_days_ago")
    # tickets on scorable PC-weeks
    bt["pos"] = pos_all.reindex(bt["pc"].to_numpy()).to_numpy()
    bt["ad"] = (pd.to_datetime(bt["sat"]) - DS.TRAIN_FIRST).dt.days
    k_of = {a: k for k, a in enumerate(SAT_AD)}
    bt = bt[bt["pos"].notna() & bt["ad"].isin(SAT_AD)].copy()
    bt["pos"] = bt["pos"].astype(int)
    row_of = pd.Series(np.arange(len(keep)), index=keep)
    bt["r"] = row_of.reindex(bt["pos"].to_numpy()).to_numpy()
    bt = bt[bt["r"].notna()]
    bt["r"] = bt["r"].astype(int)
    bt["k"] = bt["ad"].map(k_of).astype(int)
    bt = bt[scor[keep][bt["r"].to_numpy(), bt["k"].to_numpy()]]
    log(f"tickets on scorable PC-weeks: {len(bt):,} of the frame-block tickets")
    H = bt["res_hours"].astype(float).fillna(0.0).to_numpy()
    fl = bt[[f"t{i}" for i in range(S.K)]].to_numpy(bool)
    n = len(keep)
    # group codings
    mcodes, muniq = pd.factorize(model)
    ccodes, cuniq = pd.factorize(chassis)

    def fill(codes: np.ndarray, ng: int, by_week: bool = False) -> Dict[str, Any]:
        r_, k_ = bt["r"].to_numpy(), bt["k"].to_numpy()
        names = ["pcweeks", "tickets"] + [f"t{i}" for i in range(S.K)] + ["hours"]
        if not by_week:
            g = codes[r_]
            M = {"pcweeks": sp.csr_matrix((pcw[keep].astype(np.float32), (np.arange(n), codes)), shape=(n, ng))}
            M["tickets"] = sp.csr_matrix((np.ones(len(r_), dtype=np.float32), (r_, g)), shape=(n, ng))
            M["hours"] = sp.csr_matrix((H.astype(np.float32), (r_, g)), shape=(n, ng))
            for i in range(S.K):
                m = fl[:, i]
                M[f"t{i}"] = sp.csr_matrix((np.ones(int(m.sum()), dtype=np.float32), (r_[m], g[m])), shape=(n, ng))
            return M
        M = {k: np.zeros((n, ng), dtype=np.float32) for k in names}
        for k in range(len(SAT_AD)):
            ok = scor[keep][:, k]
            np.add.at(M["pcweeks"], (np.flatnonzero(ok), codes[ok, k]), 1.0)
        g = codes[r_, k_]
        np.add.at(M["tickets"], (r_, g), 1.0)
        np.add.at(M["hours"], (r_, g), H)
        for i in range(S.K):
            m = fl[:, i]
            np.add.at(M[f"t{i}"], (r_[m], g[m]), 1.0)
        return M

    Mm, Mc, Ma, Mb = fill(mcodes, len(muniq)), fill(ccodes, len(cuniq)), fill(band, 5, True), fill(band_bios, 5, True)
    Mf = {k: np.asarray(v.sum(1)).reshape(-1, 1).astype(np.float32) for k, v in Mm.items()}
    rng = np.random.RandomState(int(FS.fv()["reference_seed"]))
    chunks = [rng.poisson(1.0, size=(100, n)).astype(np.float32) for _ in range(NB // 100)]
    fleet_B = boot(Mf, chunks, 1)
    ft = {k: float(v.sum()) for k, v in Mf.items()}
    fleet = {"rate": ft["tickets"] / ft["pcweeks"] * 1000, "tickets": ft["tickets"], "pc_weeks": ft["pcweeks"], "hours": ft["hours"], "pcs": float(n)}
    rb = fleet_B["tickets"][:, 0] / fleet_B["pcweeks"][:, 0] * 1000
    fleet.update(rate_lo=float(np.percentile(rb, 2.5)), rate_hi=float(np.percentile(rb, 97.5)))
    log(f"fleet: {fleet['pc_weeks']:,.0f} PC-weeks, {fleet['tickets']:,.0f} tickets, {fleet['rate']:.3f} per 1,000 PC-weeks ({fleet['rate_lo']:.3f}-{fleet['rate_hi']:.3f}), {fleet['hours']:,.0f} hours")
    res = {}
    for kind, M, labels, codes in (("hardware model", Mm, list(muniq), mcodes), ("chassis type", Mc, list(cuniq), ccodes), ("age band", Ma, BANDS, band), ("BIOS age band", Mb, BANDS, band_bios)):
        B = boot(M, chunks, len(labels))
        if codes.ndim == 1:
            n_pcs = np.bincount(codes, minlength=len(labels))
        else:
            n_pcs = np.array([int(((codes == b) & scor[keep]).any(1).sum()) for b in range(5)])
        df = summarize(M, B, labels, n_pcs, fleet, kind)
        df = df[df["scorable_pcs"] >= MIN_PCS].reset_index(drop=True)
        res[kind] = df
        df.to_csv(S.report_dir() / f"part2_{kind.replace(' ', '_')}.csv", index=False)
        log(f"  {kind}: {len(df)} groups with at least {MIN_PCS} scorable PCs")
    pd.DataFrame([fleet]).to_csv(S.report_dir() / "part2_fleet_totals.csv", index=False)
    log(f"fleet risk done in {time.time() - t0:.0f} s")
    return res
