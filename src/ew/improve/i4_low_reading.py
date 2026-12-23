"""I4 low-reading PCs (switch I4). BASE scores only PCs with 7 or more days of readings in the 43-day window; a ticket on any other PC (439 of the 1,798 validation tickets, 24%) is never caught. I4 adds the PCs with 0-6 days
of readings that were seen at least once before the Saturday (registry population) as a second population with its own model, and lets both populations compete for the same list places.

Rows: for every Saturday W22-W36 the registry-population PCs with 0-6 reading days in the window and a first reading on or before the day before S (so they exist for the model). Labels as in the frame (a ticket of the 8
issues in [S, S+7); a PC with only an excluded device issue is dropped). All case rows are kept; healthy rows are sampled with the frame's salted hash, 20 per case in training and 50 in validation, weight = healthy PCs / rows kept
(one stratum per Saturday). Inputs: PROFILE and HISTORY (A1 + A2; the kept columns of the frame) plus three coverage inputs known at S: reading days in the window, days since the last reading, days since the first reading.
Model: the step-16 XGBoost per issue, out-of-fold by week, isotonic calibration on all ten training weeks (the case count is small). Lists: BASE's rows and these rows are ranked together on calibrated chance; the budgets
(0.25%, 1%, 5%) are shares of BASE's eligible PCs, so the number of alerts is BASE's. Per-issue shares are set from the training-week yield of the union. Files: results/improve_v2/i4/."""

from __future__ import annotations

import json
import time
from typing import Dict

import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct import data as DT
from ew.frame_v3b import build as BU
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK
from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve import settings as S
from ew.improve.base import ImprovementBase, State

LAST_DAY = "2026-09-06"
COVER = ["cov_days_in_window", "cov_days_since_last_reading", "cov_days_since_first_reading"]


def d4():
    return S.sub("i4")


def universe(log=S.log):
    """(rows train, rows validation, fleet attribute table). Saved."""
    if (d4() / "rows_valid.parquet").exists():
        return pd.read_parquet(d4() / "rows_train.parquet"), pd.read_parquet(d4() / "rows_valid.parquet"), pd.read_parquet(d4() / "never_seven_days.parquet")
    S.check_disk("i4 universe")
    t0 = time.time()
    f = ST.fv()
    tg = ST.targets()
    tcols = [f"t{i}" for i in range(len(tg))]
    pop = sorted(RW.registry_population())
    p = RW.tickets_for_labels()
    con = BU.connect()
    files = [x for x in RW.telemetry_files() if int(x.rsplit("W", 1)[1][:2]) <= 36]
    con.execute(f"CREATE OR REPLACE TEMP TABLE tall AS SELECT DISTINCT pc_key, CAST(date AS DATE) AS day FROM read_parquet({files}) WHERE CAST(date AS DATE) <= DATE '{LAST_DAY}'")
    pops = pd.DataFrame({"pc_key": pop})
    out, best = [], pd.Series(0, index=pops["pc_key"], dtype=int)
    for w in range(22, 37):
        S_ = ST.ref_day(w)
        a, b = ST.window(S_, 1)
        cov = con.execute(f"SELECT pc_key, count(*) FILTER (WHERE day BETWEEN DATE '{a.date()}' AND DATE '{b.date()}') AS days, max(day) FILTER (WHERE day <= DATE '{b.date()}') AS last_seen, min(day) AS first_seen "
                          f"FROM tall GROUP BY 1").df()
        d = pops.merge(cov, on="pc_key", how="left")
        d["days"] = d["days"].fillna(0).astype(int)
        best = np.maximum(best.to_numpy(), d["days"].to_numpy())
        best = pd.Series(best, index=pops["pc_key"])
        seen = d["first_seen"].notna() & (pd.to_datetime(d["first_seen"]) <= pd.Timestamp(b))
        low = d[seen & (d["days"] < int(f["min_days"]))].copy()
        low["cov_days_in_window"] = low["days"]
        low["cov_days_since_last_reading"] = (pd.Timestamp(b) - pd.to_datetime(low["last_seen"])).dt.days
        low["cov_days_since_first_reading"] = (pd.Timestamp(b) - pd.to_datetime(low["first_seen"])).dt.days
        m = (p["day"] >= S_) & (p["day"] <= S_ + pd.Timedelta(days=int(f["horizon_days"]) - 1))
        g = p[m].groupby("pc")[tcols + ["any_excluded"]].max()
        low = low.merge(g, left_on="pc_key", right_index=True, how="left")
        for c in tcols + ["any_excluded"]:
            low[c] = low[c].fillna(False).astype(bool)
        low["case"] = low[tcols].any(axis=1)
        low = low[~(low["any_excluded"] & ~low["case"])]
        per_case = int(f["healthy_per_case"]["train" if w <= 31 else "validation"])
        healthy = low[~low["case"] & ~low["any_excluded"]]
        cases = low[low["case"]].copy()
        k = min(len(healthy), per_case * len(cases))
        salt = f"{f['sample_salt']}|{w}|low"
        u = healthy["pc_key"].map(lambda x: ST.salted_u(x, salt)).to_numpy()
        h = healthy.iloc[np.argsort(u, kind="mergesort")[:k]].copy()
        cases["weight"], cases["part"] = 1.0, "case"
        h["weight"], h["part"] = len(healthy) / max(k, 1), "healthy"
        r = pd.concat([cases, h], ignore_index=True)
        r["wk"], r["ref_day"] = w, S_
        out.append(r)
        log(f"i4 universe W{w}: low-reading PCs {len(low):,}, cases {len(cases)}, healthy kept {len(h):,} of {len(healthy):,}")
    rows = pd.concat(out, ignore_index=True)
    rows = rows.rename(columns={"case": "label"})
    rows["label"] = rows["label"].astype(int)
    for c in tcols + ["any_excluded"]:
        rows[c] = rows[c].astype(int)
    rows["ref_day"] = pd.to_datetime(rows["ref_day"])
    keep = ["pc_key", "ref_day", "wk", "days", "label"] + tcols + ["any_excluded", "weight", "part"] + COVER
    rows = rows[keep].sort_values(["ref_day", "pc_key"], kind="mergesort").reset_index(drop=True)
    tr, va = rows[rows["wk"] <= 31].reset_index(drop=True), rows[rows["wk"] >= 32].reset_index(drop=True)
    # fleet finding: PCs that never send 7 days of readings in any window of W22-W36
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "is_virtual", "model", "manufacturer", "chassis_type", "operating_system", "in_population"])
    reg = reg[reg["in_population"]].set_index("pc_key").reindex(pops["pc_key"]).reset_index()
    reg["max_days_in_any_window"] = best.to_numpy()
    reg["never_seven_days"] = reg["max_days_in_any_window"] < int(f["min_days"])
    reg["no_reading_at_all_in_windows"] = reg["max_days_in_any_window"] == 0
    reg = reg.drop(columns=["in_population"])
    fs_ = con.execute("SELECT pc_key, min(day) AS first_seen FROM tall GROUP BY 1").df()
    reg = reg.merge(fs_, on="pc_key", how="left")
    tr.to_parquet(d4() / "rows_train.parquet", index=False, compression="zstd")
    va.to_parquet(d4() / "rows_valid.parquet", index=False, compression="zstd")
    reg.to_parquet(d4() / "never_seven_days.parquet", index=False, compression="zstd")
    log(f"i4 universe built in {time.time() - t0:.0f} s: train {len(tr):,} rows ({int(tr['label'].sum())} cases), validation {len(va):,} rows ({int(va['label'].sum())} cases)")
    return tr, va, reg


def inputs(rows: pd.DataFrame, name: str, log=S.log) -> pd.DataFrame:
    p = d4() / f"inputs_{name}.parquet"
    if p.exists():
        return pd.read_parquet(p)
    t0 = time.time()
    cols = DT.kept_columns(1, ["PROFILE", "HISTORY"])
    con = BU.connect()
    P = ST.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    r = rows.reset_index(drop=True)
    X = pd.concat([SC.profile(con, r, 1), SC.history(r, L)], axis=1).reindex(columns=cols).astype(np.float32)
    con.close()
    for c in COVER:
        X[c] = r[c].to_numpy(np.float32)
    X.to_parquet(p, index=False, compression="zstd")
    log(f"i4 inputs {name}: {len(X):,} rows x {X.shape[1]} columns in {time.time() - t0:.0f} s")
    return X


class Low:
    """The second population in memory: rows + inputs of both blocks."""

    def __init__(self, log=S.log):
        tr, va, self.fleet = universe(log)
        self.tr = pd.concat([tr.drop(columns=COVER).reset_index(drop=True), inputs(tr, "train", log).reset_index(drop=True)], axis=1)
        self.va = pd.concat([va.drop(columns=COVER).reset_index(drop=True), inputs(va, "valid", log).reset_index(drop=True)], axis=1)
        self.cols = list(DT.kept_columns(1, ["PROFILE", "HISTORY"])) + COVER


def fleet_table(log=S.log) -> pd.DataFrame:
    """Every registry PC (439,223) with the most reading days it has in any 43-day input window of W22-W36 (the windows of the frame, readings up to 6 Sep) and its registry attributes. Saved."""
    p = d4() / "fleet_full.parquet"
    if p.exists():
        return pd.read_parquet(p)
    t0 = time.time()
    con = BU.connect()
    files = [x for x in RW.telemetry_files() if int(x.rsplit("W", 1)[1][:2]) <= 36]
    con.execute(f"CREATE OR REPLACE TEMP TABLE tall AS SELECT DISTINCT pc_key, CAST(date AS DATE) AS day FROM read_parquet({files}) WHERE CAST(date AS DATE) <= DATE '{LAST_DAY}'")
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "exclusion", "in_population", "is_virtual", "model", "chassis_type", "operating_system"]).drop_duplicates("pc_key")
    best = pd.Series(0, index=reg["pc_key"], dtype=int)
    for w in range(22, 37):
        a, b = ST.window(ST.ref_day(w), 1)
        cov = con.execute(f"SELECT pc_key, count(*) AS days FROM tall WHERE day BETWEEN DATE '{a.date()}' AND DATE '{b.date()}' GROUP BY 1").df().set_index("pc_key")["days"]
        best = np.maximum(best, cov.reindex(best.index).fillna(0).astype(int))
    reg["max_days_in_any_window"] = best.reindex(reg["pc_key"]).to_numpy()
    reg["never_seven_days"] = reg["max_days_in_any_window"] < 7
    reg["no_reading_at_all_in_windows"] = reg["max_days_in_any_window"] == 0
    reg["status"] = reg["exclusion"].map(lambda x: "active population" if x == "in" else x).fillna("unknown")
    reg["vm_flag"] = reg["is_virtual"].map(lambda x: "virtual machine" if x == "Yes" else ("physical" if x == "No" else "unknown (empty or sensor error)"))
    reg["os_family"] = reg["operating_system"].map(lambda x: ("sensor error / no result" if (isinstance(x, str) and (x.startswith("TSE-Error") or x.startswith("[no results]"))) else x)).fillna("unknown")
    reg.drop(columns=["is_virtual", "operating_system", "exclusion"]).to_parquet(p, index=False, compression="zstd")
    log(f"i4 fleet table: {len(reg):,} registry PCs in {time.time() - t0:.0f} s")
    return pd.read_parquet(p)


def fleet_finding(d: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Counts of PCs that never send 7 days of readings in any 43-day window of W22-W36. First by registry status; then, for the ACTIVE population (not retired, not Mac, not virtual machine), by chassis, hardware
    model and operating system; and the virtual-machine flag over every registry PC that is not retired."""
    out = {}

    def agg(df, col, name, top=99):
        g = df.assign(**{col: df[col].fillna("unknown").astype(str)}).groupby(col).agg(pcs=("pc_key", "size"), never_7_days=("never_seven_days", "sum"), no_reading_at_all=("no_reading_at_all_in_windows", "sum")).reset_index()
        g["share_never_7_days"] = g["never_7_days"] / g["pcs"]
        g = g.sort_values("never_7_days", ascending=False)
        if len(g) > top:
            rest = g.iloc[top:]
            g = pd.concat([g.iloc[:top], pd.DataFrame([{col: "all other", "pcs": rest["pcs"].sum(), "never_7_days": rest["never_7_days"].sum(), "no_reading_at_all": rest["no_reading_at_all"].sum(), "share_never_7_days": rest["never_7_days"].sum() / max(rest["pcs"].sum(), 1)}])])
        return g.rename(columns={col: name})
    out["by_registry_status"] = agg(d, "status", "registry status")
    act = d[d["status"] == "active population"]
    out["active_by_chassis"] = agg(act, "chassis_type", "chassis")
    out["active_by_hardware_model"] = agg(act, "model", "hardware model", 40)
    out["active_by_operating_system"] = agg(act, "os_family", "operating system")
    out["vm_flag_all_not_retired"] = agg(d[~d["status"].str.contains("retired")], "vm_flag", "virtual-machine flag")
    out["active_total"] = pd.DataFrame([{"group": "active population (not retired, Windows, physical)", "pcs": len(act), "never_7_days": int(act["never_seven_days"].sum()), "no_reading_at_all": int(act["no_reading_at_all_in_windows"].sum()),
                                         "share_never_7_days": float(act["never_seven_days"].mean())}])
    return out


def group_a_breakdown(st: State) -> pd.DataFrame:
    """Why BASE has no row for a validation ticket, and whether I4 can score it: counts of the tickets without a BASE row by the state of their PC at the alert Saturday."""
    b = st.base
    ctx = b.ctx
    low = Low()
    reg = low.fleet.set_index("pc_key")
    t = ctx.t
    nrow = ~ctx.has_row
    pc = t["pc"].to_numpy()
    sat = pd.to_datetime(t["sat"]).to_numpy()
    in_reg = np.array([p in reg.index for p in pc])
    fs = reg["first_seen"].reindex(pc).to_numpy()
    seen_before = np.array([(not pd.isna(f)) and pd.Timestamp(f) <= pd.Timestamp(s) - pd.Timedelta(days=1) for f, s in zip(fs, sat)])
    rowlow = TK.attach_rows(t, low.va) >= 0
    cat = np.where(rowlow, "PC seen before the Saturday with 0-6 reading days (I4 scores it)",
                   np.where(~in_reg, "PC not in the registry population (no row is possible)",
                            np.where(~seen_before, "PC first seen after the alert Saturday or never (nothing to score at alert time)", "other (excluded by the frame rules)")))
    d = pd.DataFrame({"category": cat[nrow], "hours": np.where(np.isnan(ctx.H), 0.0, ctx.H)[nrow]})
    g = d.groupby("category").agg(tickets=("hours", "size"), hours=("hours", "sum")).reset_index()
    g["share_of_tickets_without_a_BASE_row"] = g["tickets"] / max(len(d), 1)
    return g


def not_in_population_reasons(st: State) -> pd.DataFrame:
    """The tickets without a BASE row whose PC is outside the registry population, by the registry's exclusion reason (counts and hours only)."""
    ctx = st.base.ctx
    t = ctx.t
    r = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "exclusion", "in_population"]).drop_duplicates("pc_key").set_index("pc_key")
    nrow = ~ctx.has_row
    pc = t["pc"].to_numpy()[nrow]
    inpop = r["in_population"].reindex(pc).fillna(False).to_numpy(bool)
    reason = r["exclusion"].reindex(pc).fillna("PC not in the registry file").to_numpy()
    h = np.where(np.isnan(ctx.H), 0.0, ctx.H)[nrow]
    d = pd.DataFrame({"registry exclusion": reason[~inpop], "hours": h[~inpop]})
    g = d.groupby("registry exclusion").agg(tickets=("hours", "size"), hours=("hours", "sum")).reset_index().sort_values("tickets", ascending=False)
    g["share_of_tickets_without_a_BASE_row"] = g["tickets"] / max(int(nrow.sum()), 1)
    return g


class Improvement(ImprovementBase):
    id = "I4"

    def build_lists(self, st: State):
        b = st.base
        ctx = b.ctx
        low = Low()
        trL, vaL = low.tr, low.va
        raw, oof, fs = PI.fit_scores(trL, vaL, low.cols, st.seed, extra="low")
        st.fit_seconds += fs
        from ew.compare_v1 import maint as MT
        cal_low = MT.apply_cal(MT.calibrate(oof, trL, list(range(22, 32))), raw)
        # training world of the union: budgets from the yield of both populations
        cal_tr = np.vstack([LS.cv_calibrated(st.tr, st.oof), LS.cv_calibrated(trL, oof)])
        rows_u = pd.concat([st.tr[["wk", "weight", "ref_day"] + [f"t{i}" for i in range(S.K)]], trL[["wk", "weight", "ref_day"] + [f"t{i}" for i in range(S.K)]]], ignore_index=True)
        open_u = np.vstack([PI.train_world_open(st.tr), SC.open_matrix(trL, b.world.L)])
        shares = LS.allocate_shares(rows_u, cal_tr, open_u)
        st.notes["I4_shares"] = {str(k): [float(x) for x in v] for k, v in shares.items()}
        # validation world of the union
        n0 = len(ctx.rows)
        row_low = TK.attach_rows(b.world.t, vaL)
        row_of = np.where(ctx.has_row, ctx.row_of, np.where(row_low >= 0, n0 + row_low, -1))
        wd = LS.ListWorld(np.concatenate([pd.to_datetime(ctx.rows["ref_day"]).to_numpy(), pd.to_datetime(vaL["ref_day"]).to_numpy()]), np.concatenate([ctx.rows["weight"].to_numpy(float), vaL["weight"].to_numpy(float)]),
                          np.vstack([ctx.open_m, SC.open_matrix(vaL, b.world.L)]), dict(ctx.n_elig), row_of, ctx.flags)
        cal_u = np.vstack([st.cal, cal_low])
        st.lists = wd.per_issue_vectors(cal_u, shares)
        st.fleet = wd.fleet_vectors(cal_u)
        st.scorable = row_of >= 0
        st.group_a = (~ctx.has_row) & (row_low >= 0)
        st.notes["I4_low_rows_train"] = int(len(trL))
        st.notes["I4_low_cases_train"] = int(trL["label"].sum())
        st.notes["I4_low_rows_validation"] = int(len(vaL))
        st.notes["I4_low_cases_validation"] = int(vaL["label"].sum())
        st.notes["I4_tickets_with_a_low_row"] = int(st.group_a.sum())
        st.notes["I4_tickets_without_any_row"] = int((~st.scorable).sum())
        # low-model quality on its own rows (weighted ROC-AUC of the 8 issues, validation)
        from sklearn.metrics import roc_auc_score
        aucs = {}
        for i in range(S.K):
            y = vaL[f"t{i}"].to_numpy(int)
            if y.sum() >= 3:
                aucs[S.SHORT[i]] = float(roc_auc_score(y, cal_low[:, i], sample_weight=vaL["weight"].to_numpy(float)))
        st.notes["I4_low_model_weighted_roc_auc_validation"] = aucs

    def extra(self, st: State):
        low = Low()
        st.tables["i4_group_a_breakdown"] = group_a_breakdown(st)
        st.tables["i4_group_a_outside_population_by_reason"] = not_in_population_reasons(st)
        for name, t in fleet_finding(fleet_table()).items():
            st.tables[f"i4_fleet_finding_{name}"] = t
        if hasattr(st, "group_a"):
            sc = st.scorable
            for lst, vec in (("main (per-issue)", st.lists), ("fleet", st.fleet)):
                r = LS.summary(vec, sc, mask=st.group_a)
                rows = st.tables.get("i4_group_a_tickets")
                rec = {"list": lst, "tickets_with_a_low_row": r["scorable_tickets"], **{f"{k}_tickets": r[f"{k}_tickets"] for k in LS.VEC}, **{f"{k}_lo": r[f"{k}_tickets_lo"] for k in LS.VEC}, **{f"{k}_hi": r[f"{k}_tickets_hi"] for k in LS.VEC}}
                st.tables["i4_group_a_tickets"] = pd.concat([rows, pd.DataFrame([rec])], ignore_index=True) if rows is not None else pd.DataFrame([rec])
