"""Step 0 of seq_v1: are the tickets of the two hardware models with about 38 times the fleet rate (step 19c) automatic? Report only; no label is changed.

The 8-issue tickets of the frame blocks train (W22-W31) and validation (W32-W36) on scorable PC-weeks are compared, for the two models and for the rest, by: who opened the ticket (opened by equal to the caller, or not; accounts that
look like system accounts by their name pattern, counts only, no account is named), contact type, the field `u_opened_from`, category and subcategory, close code, resolution class, assignment group, the share resolved
within 1 hour and within 15 minutes, hours per ticket, tickets per PC-week. Other near-automatic sources are looked for the same way: PC-weeks with 5 or more tickets of one issue, assignment groups and channels whose tickets
mostly close within 15 minutes. `counterfactual` refits the direct A4 model (step-16 setting, one refit) without the PCs of the two models and measures naming and early warning on the remaining validation tickets,
beside the original A4 on the same tickets. Counts, hours and shares only.
"""

from __future__ import annotations

import re
import time
from types import SimpleNamespace
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.direct_daily import eligible as EL
from ew.direct_daily import settings as DS
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.seq_v1 import settings as S

AUTO_MODELS = ["Dell Pro Tower Plus QBT1250", "OptiPlex Tower Plus 7010"]
SAT_AD = [5 + 7 * k for k in range(15)]
SYSTEM_RE = re.compile(r"svc|service|bot|auto|system|integration|monitor|tanium|api|script|robot|orchestr|batch|sync|workflow|import", re.I)
FIELDS = ["number", "opened_by", "caller_id", "contact_type", "u_opened_from", "category", "subcategory", "close_code", "assignment_group", "resolution", "sys_created_by", "state"]


def tickets_table() -> pd.DataFrame:
    P = FS.load_population()
    order = TK.train_order(P)
    parts = []
    for blk in ("train", "validation"):
        t = TK.block_tickets(P, blk, order)
        t["block"] = blk
        parts.append(t)
    bt = pd.concat(parts, ignore_index=True)
    want = set(bt["tk"])
    ts = paths.get_ticket_store()
    st = []
    for w in range(5, 37):
        d = pd.read_parquet(ts / f"2026-W{w:02d}.parquet", columns=FIELDS)
        d["tk"] = [pc_key(n, "tk") for n in d["number"]]
        st.append(d[d["tk"].isin(want)].drop(columns=["number"]))
    st = pd.concat(st, ignore_index=True).drop_duplicates("tk")
    bt = bt.merge(st, on="tk", how="left")
    u = EL.universe()
    _, scor = EL.scorable()
    pos = pd.Series(np.arange(len(u)), index=u)
    bt["pos"] = pos.reindex(bt["pc"].to_numpy()).to_numpy()
    bt["ad"] = (pd.to_datetime(bt["sat"]) - DS.TRAIN_FIRST).dt.days
    ok = bt["pos"].notna() & bt["ad"].isin(SAT_AD)
    bt = bt[ok].copy()
    bt["pos"] = bt["pos"].astype(int)
    k = bt["ad"].map({a: j for j, a in enumerate(SAT_AD)}).astype(int)
    bt = bt[scor[bt["pos"].to_numpy(), bt["ad"].to_numpy()]].copy()
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
    bt["model"] = reg.reindex(bt["pc"].to_numpy()).astype("object").fillna("(no model recorded)").to_numpy()
    bt["auto_model"] = bt["model"].isin(AUTO_MODELS)
    bt["hours"] = bt["res_hours"].astype(float)
    bt["within_1h"] = bt["hours"] < 1.0
    bt["within_15m"] = bt["hours"] < 0.25
    bt["self_opened"] = (bt["opened_by"].astype(str) == bt["caller_id"].astype(str)) & bt["opened_by"].notna()
    bt["system_like"] = bt["opened_by"].astype(str).str.contains(SYSTEM_RE) | bt["sys_created_by"].astype(str).str.contains(SYSTEM_RE)
    return bt


ID_LIKE = re.compile(r"\d{5,}")


def top(s: pd.Series, n: int = 3) -> str:
    """The most frequent values with their shares; a value that looks like an identifier (5 or more digits) is left out of the list and counted as 'identifier-like values'."""
    s = s.dropna().astype(str)
    idl = s.str.contains(ID_LIKE)
    vc = s[~idl].value_counts()
    vc = vc / max(len(s), 1)
    if idl.any():
        vc = pd.concat([vc, pd.Series({"identifier-like values": idl.mean()})]).sort_values(ascending=False)
    return "; ".join(f"{k} {v * 100:.0f}%" for k, v in vc.head(n).items())


def compare(bt: pd.DataFrame, pcweeks: Dict[str, float]) -> pd.DataFrame:
    rows = []
    for lab, g in (("the two models", bt[bt["auto_model"]]), ("all other models", bt[~bt["auto_model"]])):
        n = len(g)
        h = g["hours"].fillna(0.0)
        rec = {"group": lab, "tickets": n, "share_of_all_tickets": n / len(bt), "pc_weeks": pcweeks[lab], "tickets_per_1000_pc_weeks": n / pcweeks[lab] * 1000, "distinct_pcs_with_a_ticket": int(g["pc"].nunique()),
               "tickets_per_ticketing_pc": n / max(g["pc"].nunique(), 1), "opened_by_equals_caller": float(g["self_opened"].mean()), "opened_or_created_by_a_system-like_account": float(g["system_like"].mean()),
               "distinct_openers": int(g["opened_by"].nunique()), "share_of_the_most_frequent_opener": float(g["opened_by"].value_counts(normalize=True).iloc[0]) if g["opened_by"].notna().any() else np.nan,
               "contact_type": top(g["contact_type"]), "opened_from": top(g["u_opened_from"]), "category": top(g["category"]), "subcategory": top(g["subcategory"]), "close_code": top(g["close_code"]),
               "resolution_class": top(g["resolution"]), "assignment_group": top(g["assignment_group"]), "share_with_a_resolved_time": float(g["hours"].notna().mean()),
               "resolved_within_1_hour": float(g["within_1h"].sum() / max(g["hours"].notna().sum(), 1)), "resolved_within_15_minutes": float(g["within_15m"].sum() / max(g["hours"].notna().sum(), 1)),
               "median_hours": float(g["hours"].median()), "mean_hours_per_ticket": float(h.mean()), "total_hours": float(h.sum())}
        rows.append(rec)
    return pd.DataFrame(rows)


def by_issue_block(bt: pd.DataFrame) -> pd.DataFrame:
    rows = []
    g = bt[bt["auto_model"]]
    for blk in ("train", "validation", "both"):
        x = g if blk == "both" else g[g["block"] == blk]
        y = bt if blk == "both" else bt[bt["block"] == blk]
        for i in [-1] + list(range(S.K)):
            fx = x if i < 0 else x[x[f"t{i}"].astype(bool)]
            fy = y if i < 0 else y[y[f"t{i}"].astype(bool)]
            rows.append({"block": blk, "issue": "TOTAL" if i < 0 else S.ISSUES[i], "tickets_of_the_two_models": len(fx), "tickets_all": len(fy), "share": len(fx) / len(fy) if len(fy) else np.nan,
                         "hours_of_the_two_models": float(fx["hours"].fillna(0).sum())})
    return pd.DataFrame(rows)


def other_sources(bt: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    rest = bt[~bt["auto_model"]]
    out: Dict[str, pd.DataFrame] = {}
    rows = []
    for i in range(S.K):
        x = bt[bt[f"t{i}"].astype(bool)]
        c = x.groupby(["pc", "ad"]).size()
        big = c[c >= 5]
        pcs_big = set(big.index.get_level_values(0))
        rows.append({"issue": S.ISSUES[i], "pc_weeks_with_5_or_more_tickets_of_the_issue": len(big), "pcs": len(pcs_big), "tickets": int(big.sum()),
                     "of_those_tickets_on_the_two_models": int(x[x.set_index(["pc", "ad"]).index.isin(big.index) & x["auto_model"].to_numpy()].shape[0])})
    out["pc_weeks"] = pd.DataFrame(rows)
    rows = []
    for col in ("assignment_group", "contact_type", "u_opened_from", "category", "close_code", "resolution"):
        g = rest.groupby(col, dropna=True).agg(tickets=("tk", "size"), within_15m=("within_15m", "sum"), with_time=("hours", lambda x: x.notna().sum()), within_1h=("within_1h", "sum"))
        g = g[(g["tickets"] >= 30) & (g["with_time"] > 0)]
        g["share15"] = g["within_15m"] / g["with_time"]
        g["share1h"] = g["within_1h"] / g["with_time"]
        x = g[g["share15"] >= 0.5].sort_values("tickets", ascending=False)
        rows.append({"field": col, "values_with_30_or_more_tickets": len(g), "values_where_half_or_more_close_within_15_minutes": len(x), "tickets_in_those_values": int(x["tickets"].sum()),
                     "share_of_the_other_tickets": float(x["tickets"].sum() / len(rest)), "largest_such_value_tickets": int(x["tickets"].iloc[0]) if len(x) else 0, "largest_such_value_share_closed_within_15_minutes": float(x["share15"].iloc[0]) if len(x) else np.nan})
    out["fast_close"] = pd.DataFrame(rows)
    # the bulk-closed Freezing tickets of earlier steps
    return out


def run(log=S.log) -> Dict[str, Any]:
    t0 = time.time()
    bt = tickets_table()
    u = EL.universe()
    _, scor = EL.scorable()
    scor = scor[:, SAT_AD]
    pcw = scor.sum(1)
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
    mod = reg.reindex(u).astype("object").fillna("(no model recorded)").to_numpy()
    isA = np.isin(mod, AUTO_MODELS)
    pcweeks = {"the two models": float(pcw[isA].sum()), "all other models": float(pcw[~isA].sum())}
    cmp_ = compare(bt, pcweeks)
    od = S.report_dir()
    cmp_.to_csv(od / "step0_two_models_vs_rest.csv", index=False)
    ib = by_issue_block(bt)
    ib.to_csv(od / "step0_two_models_by_issue_and_block.csv", index=False)
    oth = other_sources(bt)
    oth["pc_weeks"].to_csv(od / "step0_pc_weeks_with_5_tickets.csv", index=False)
    oth["fast_close"].to_csv(od / "step0_fast_closing_values.csv", index=False)
    log(f"step 0: {len(bt):,} tickets, {int(bt['auto_model'].sum()):,} on the two models ({bt['auto_model'].mean() * 100:.1f}%); {time.time() - t0:.0f} s")
    bt.drop(columns=["opened_by", "caller_id", "sys_created_by"]).to_parquet(S.sub("step0") / "tickets_no_names.parquet", index=False)
    return {"cmp": cmp_, "ib": ib, "oth": oth}


# ------------------------------------------------------------------------------------------------ the counterfactual: one refit without the two models
def counterfactual(log=S.log) -> Dict[str, Any]:
    """Direct A4 (step-16 setting) refitted once on the training rows without the PCs of the two models; naming and early warning on the validation tickets of the remaining PCs, beside the original A4 on the same rows and tickets."""
    from ew.direct import data as DT
    from ew.direct import measures as DM
    from ew.direct import registry as RG
    from ew.direct.run import get_world
    from ew.frame_v3b import measures as MS
    from ew.frame_v3b import rows as RW
    from ew.mixed import report as MR
    from ew.seq_v1 import arms as AR
    t0 = time.time()
    w = get_world(1)
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
    excl = lambda keys: reg.reindex(np.asarray(keys)).isin(AUTO_MODELS).to_numpy()
    tr = DT.load_block(1, "train", AR.A4_GROUPS)
    va = DT.load_block(1, "validation", AR.A4_GROUPS)
    cols = DT.kept_columns(1, AR.A4_GROUPS)
    m_t, m_v = ~excl(tr["pc_key"]), ~excl(va["pc_key"])
    log(f"counterfactual: train rows {len(tr):,} -> {int(m_t.sum()):,}, validation rows {len(va):,} -> {int(m_v.sum()):,}; one refit, 8 issues x 6 fits; estimate about 6 min, 10 MB of disk; free disk {S.free_gb():.1f} GB")
    S.check_disk("step 0 refit")
    trs, vas = tr[m_t].reset_index(drop=True), va[m_v].reset_index(drop=True)
    raw, oof, info = AR.xgb_arm(trs, vas, cols, log)
    cal_new = AR.apply_cal(AR.calibrate(oof, trs), raw)
    # the original A4 (calibrated as in the mixed report), restricted to the same rows
    r = MR.latest_run(MR.DIRECT["A4"])
    d = RG.runs_root() / r["run_id"]
    sv, so = pd.read_parquet(d / "scores_validation.parquet"), pd.read_parquet(d / "scores_oof.parquet")
    assert (sv["pc_key"].to_numpy() == w.rows_v["pc_key"].to_numpy()).all()
    raw_o = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
    cal_o = _full_cal(so, raw_o)
    # the reduced validation world: rows, tickets and eligible PCs of the other models only
    t = w.t.reset_index(drop=True)
    m_tk = ~excl(t["pc"])
    t_sub = t[m_tk].reset_index(drop=True)
    rows_sub = w.rows_v[m_v].reset_index(drop=True)
    row_of = TK.attach_rows(t_sub, rows_sub)
    el = RW.load_eligible(1)
    el = el[el["wk"].between(*FS.fv()["blocks"]["validation"]) & ~(el["any_excluded"] & ~el["case"])]
    el = el[~excl(el["pc_key"])]
    ctx = MS.Ctx(rows_sub, t_sub, row_of, w.open_v[m_v], el, TK.bulk_closed(w.P), w.ctx.follow[m_tk], w.order)
    ws = SimpleNamespace(ctx=ctx, mean_hours=w.mean_hours, rows_v=rows_sub, open_v=w.open_v[m_v], L=w.L, order=w.order)
    cal_o = cal_o[m_v]
    names = {"new": "A4 refitted without the two models", "old": "A4 (original) on the same PCs and tickets"}
    hits, nm, fl = {}, [], []
    for key, cal in (("old", cal_o), ("new", cal_new)):
        hits[key] = DM.hits_of(ws, cal)
        nm.append(DM.table1(ws, names[key], *hits[key], {}))
        fl.append(DM.fleet_flag(ws, names[key], cal, {}, shares=(1.0, 5.0), rankings=("probability",)))
    paired = DM.table2(ws, names["new"], names["old"], hits["new"], hits["old"])
    cal_full = _full_cal(so, raw_o)
    nm_full = DM.table1(w, "A4 (original), all PCs", *DM.hits_of(w, cal_full), {})
    fl_full = DM.fleet_flag(w, "A4 (original), all PCs", cal_full, {}, shares=(1.0, 5.0), rankings=("probability",))
    od = S.report_dir()
    nm = pd.concat([nm_full] + nm, ignore_index=True)
    fl = pd.concat([fl_full] + fl, ignore_index=True)
    nm.to_csv(od / "step0_counterfactual_naming.csv", index=False)
    fl.to_csv(od / "step0_counterfactual_early_warning.csv", index=False)
    paired.to_csv(od / "step0_counterfactual_paired.csv", index=False)
    log(f"counterfactual done in {time.time() - t0:.0f} s")
    return {"seconds": time.time() - t0, "info": info}


def _full_cal(so, raw_o):
    from ew.direct_daily import step0 as S0
    from ew.mixed import run as MXR
    cal = np.full(raw_o.shape, np.nan)
    for i in range(S.K):
        iso = S0.fit_iso(so, i, MXR.CAL_WEEKS)
        if iso is not None:
            ok = ~np.isnan(raw_o[:, i])
            cal[ok, i] = iso.predict(raw_o[ok, i])
    return cal


def register_refit(name: str, cfg: Dict[str, Any], log=S.log) -> Dict[str, Any]:
    """Runs the counterfactual and writes one run-registry row (the numbers of the refit without the two models on the remaining PCs and tickets)."""
    import json
    from ew import algos
    from ew.direct import registry as RG
    from ew.direct.run import code_version
    out = counterfactual(log)
    nm = pd.read_csv(S.report_dir() / "step0_counterfactual_naming.csv")
    fl = pd.read_csv(S.report_dir() / "step0_counterfactual_early_warning.csv")
    m = "A4 refitted without the two models"

    def g(group):
        x = nm[(nm["method"] == m) & (nm["group"] == group) & (nm["issue"] == "TOTAL") & (nm["scope"] == "all tickets")].iloc[0]
        return float(x["tickets"]), float(x["hours"])
    sc_t, sc_h = g("scorable")
    t3, h3 = g("top3")
    t1, h1 = g("top1")
    f1 = fl[(fl["method"] == m) & (fl["flag_share_pct"] == 1.0)].iloc[0]
    f5 = fl[(fl["method"] == m) & (fl["flag_share_pct"] == 5.0)].iloc[0]
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    cl = cfg["resolved"]["classifier"]
    algo_json = {p: (v["algo"] if v else None) for p, v in cfg["resolved"].items()}
    params_json = {p: (v["params"] if v else None) for p, v in cfg["resolved"].items()}
    date = time.strftime("%Y-%m-%d %H:%M:%S")
    RG.write_json(d / "run.json", {"run_id": run_id, "experiment": name, "date": date, "architecture": cfg["architecture"], "arm": "step0", "input_set": cfg["input_set"], "seed": cfg["seed"], "fit_seconds_total": out["seconds"],
                                   "note": "direct A4 refitted once without the PCs of the hardware models " + ", ".join(AUTO_MODELS) + "; measures on the validation tickets of the remaining PCs", "info": out["info"],
                                   "library_versions": {**RG.versions(), **algos.library_versions("classifier", cl["algo"])}, "code_version": code_version()})
    row = {"run_id": run_id, "date": date, "kind": "experiment", "experiment": name, "architecture": cfg["architecture"], "input_set": cfg["input_set"], "algorithm_json": RG.json.dumps(algo_json),
           "params_json": RG.json.dumps(params_json, default=str), "alert_setup_json": RG.json.dumps({**dict(cfg.get("alert") or {}), "arm": "step0", "note": "validation world without the PCs of the two hardware models"}),
           "scaling": cfg["scaling"], "seed": cfg["seed"], "status": "ok", "fit_seconds": out["seconds"], "n_inputs": 924, "frame": "frame_v3b + seq_v1 step 0", "code_version": code_version(),
           "scorable_tickets": sc_t, "scorable_hours": sc_h, "top3_tickets": t3, "top3_hours": h3, "top1_tickets": t1, "top1_hours": h1, "alerts_1pct_tickets": float(f1["tickets_caught"]),
           "alerts_1pct_hours": float(f1["hours_caught"]), "alerts_5pct_tickets": float(f5["tickets_caught"]), "alerts_5pct_hours": float(f5["hours_caught"]), "median_days_warning_1pct": float(f1["median_warning_days"])}
    RG.append_index(row)
    log(f"run {run_id} written: A4 without the two models: top-3 {t3:.0f} of {sc_t:.0f}, top-1 {t1:.0f}; 1% list {f1['tickets_caught']:.0f} tickets, 5% list {f5['tickets_caught']:.0f}")
    return {"run_id": run_id, **row}
