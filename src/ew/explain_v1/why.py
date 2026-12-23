"""Part 2 of explain_v1: a "why" for every alert of the direct architecture.

Model: the weekly A4 XGBoost models of direct_daily_v1 (results/direct_daily_v1/models/weekly_A4: one booster per issue, the step-16 setting, median imputer), the models that produced the weekly fleet lists.
Rows explained: every alert of the weekly A4 fleet list at 5% of the scorable PCs each validation Saturday (the 1% list is a subset: flagged `in_1pct`), for the alert's issue (the highest calibrated score
among the issues the PC does not have open), and the PC of every scorable validation ticket on its Saturday for the ticket's first issue. Inputs are built by the code of the daily scoring
(ew.direct_daily.features). TreeSHAP (`explainer.tree_shap`) gives each input's contribution to the log-odds of the issue; the 3 inputs with the largest positive contribution are the reasons; their plain meaning
is from docs/build_log/ISSUE_B2_INPUTS_PLAIN.csv, their value is the PC's own, the fleet value is the weighted median (share for yes/no inputs) of the frame sample of that Saturday. The 924 inputs are put in the
15 groups: the 12 reading families of configs/mixed_families.yaml (by the source column of each summary input), PROFILE, PRESENCE and HISTORY; the sum of the contributions of a group is its push.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.core import paths
from ew.direct import data as DT
from ew.direct_daily import alerts as DA
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as DF
from ew.direct_daily import measures as MSR
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as DS
from ew.explain_v1 import settings as S
from ew.frame_v3b import static as SC
from ew.mixed import alerts as AL
from ew.mixed import scores as SC1

OTHER_GROUPS = ["PROFILE", "PRESENCE", "HISTORY"]
A4_GROUPS = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]


_FAM: Dict[str, Any] = {}


def families() -> Dict[str, Any]:
    if not _FAM:
        _FAM.update(SC1.S.families_config()["families"])
    return _FAM


def group_names() -> List[str]:
    return list(families().keys()) + OTHER_GROUPS


def input_groups(names: List[str]) -> List[str]:
    """Group of each input: the family of its source column (summary inputs), by name for the change counts, else PROFILE / PRESENCE / HISTORY."""
    plan = DF.Plan(1)
    cf = SC1.column_family()
    fam = SC1.family_keys()
    rec = DT.record(1)["kept"]
    grp = {c: g for g, cs in rec.items() for c in cs}
    out = []
    for c in names:
        if c in plan.src:
            sn, col, _ = plan.src[c]
            out.append(fam[cf[sn][col]])
        elif c.startswith("hc_apps"):
            out.append("app_crash_perf")
        elif c.startswith("hc_drivers"):
            out.append("drivers")
        else:
            g = grp[c]
            if g not in OTHER_GROUPS:
                raise ValueError(f"input {c} of group {g} has no family")
            out.append(g)
    return out


def plain_table() -> pd.DataFrame:
    d = pd.read_csv(paths.get_build_log_dir() / "ISSUE_B2_INPUTS_PLAIN.csv").set_index("input")[["plain_name", "kind"]]
    if "pf_has_battery_reading" not in d.index:                                     # the one kept input the issue_b2 table does not describe
        d.loc["pf_has_battery_reading"] = ["the PC has a battery reading in the window", "flag"]
    return d


def weighted_median(x: np.ndarray, w: np.ndarray) -> float:
    ok = ~np.isnan(x)
    if not ok.any():
        return np.nan
    o = np.argsort(x[ok])
    cw = np.cumsum(w[ok][o])
    return float(x[ok][o][np.searchsorted(cw, 0.5 * cw[-1])])


def fleet_values(names: List[str], kinds: np.ndarray) -> Dict[pd.Timestamp, np.ndarray]:
    """Per validation Saturday and input: the weighted median of the frame sample (the share with the input for yes/no inputs); the weights restore the fleet."""
    v = DT.load_block(1, "validation", A4_GROUPS)
    X = v[names].to_numpy(float)
    w = v["weight"].to_numpy(float)
    sat = pd.to_datetime(v["ref_day"]).to_numpy()
    out = {}
    for d in sorted(set(sat)):
        m = sat == d
        col = np.empty(len(names))
        for j in range(len(names)):
            if kinds[j]:
                ok = ~np.isnan(X[m, j])
                col[j] = float((w[m][ok] * X[m, j][ok]).sum() / w[m][ok].sum()) if ok.any() else np.nan
            else:
                col[j] = weighted_median(X[m, j], w[m])
        out[pd.Timestamp(d)] = col
    return out


def fmt(v: float, flag: bool) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "no reading"
    if flag:
        return "yes" if v >= 0.5 else "no"
    a = abs(v)
    if a >= 1000:
        return f"{v:,.0f}"
    if a >= 100:
        return f"{v:.0f}"
    if a >= 10:
        return f"{v:.1f}"
    if a >= 1:
        return f"{v:.2f}"
    return f"{v:.3g}"


def alert_lists(w, log=S.log):
    """The weekly A4 fleet lists at 1% and 5% (the setup of direct_daily_v1 step 17) and the tickets they catch."""
    U = MSR.Universe(w)
    _, scor = EL.scorable()
    n_sat = np.array([int(scor[:, 70 + 5 + 7 * k].sum()) for k in range(5)])
    src = AL.SatSource.from_recommended("weekly direct A4", DS.sub("recommended") / "validation_scores.parquet")
    out = {}
    for pct in (1.0, 5.0):
        a = AL.simulate(src, None, None, w.L, n_sat, pct, log=log)
        c, wd, which = AL.catch_detail(U, a, 7)
        out[int(pct)] = {"alerts": a, "caught": c, "warn": wd, "which": which}
    return U, out, n_sat


def run(log=S.log) -> pd.DataFrame:
    from ew.mixed import report as MR
    t0 = time.time()
    S.check_disk("why")
    F = MR.Frame(log)
    w = F.w
    ctx = w.ctx
    U, lists, n_sat = alert_lists(w, log)
    a5, a1 = lists[5]["alerts"], lists[1]["alerts"]
    k1 = set(zip(a1["pc"], a1["ad"], a1["issue"]))
    k5 = set(zip(a5["pc"], a5["ad"], a5["issue"]))
    nested = k1 <= k5
    log(f"fleet lists: 1% {len(a1):,} alerts, 5% {len(a5):,} alerts; the 1% list is inside the 5% list: {nested}; {len(k1 - k5)} alerts of the 1% list are not in the 5% list")
    u = EL.universe()
    # rows to explain
    al = pd.DataFrame({"source": "alert", "pc": a5["pc"].to_numpy(), "ad": a5["ad"].to_numpy(), "issue": a5["issue"].to_numpy(), "ticket": -1})
    al["in_1pct"] = [(p, d, i) in k1 for p, d, i in zip(al["pc"], al["ad"], al["issue"])]
    al["in_5pct"] = True
    t = w.t.reset_index(drop=True)
    sel = np.flatnonzero(ctx.has_row)
    tk = pd.DataFrame({"source": "ticket", "pc": U.pc[sel], "ad": (pd.to_datetime(t["sat"]).iloc[sel] - DS.TRAIN_FIRST).dt.days.to_numpy(), "issue": ctx.prim[sel], "ticket": sel})
    tk["in_1pct"] = [(p, d, i) in k1 for p, d, i in zip(tk["pc"], tk["ad"], tk["issue"])]
    tk["in_5pct"] = [(p, d, i) in k5 for p, d, i in zip(tk["pc"], tk["ad"], tk["issue"])]
    R = pd.concat([al, tk], ignore_index=True)
    R = R[R["pc"] >= 0].reset_index(drop=True)
    log(f"rows to explain: {int((R['source'] == 'alert').sum()):,} alerts, {int((R['source'] == 'ticket').sum()):,} tickets; estimate about 6 min, 0.2 GB of disk; free disk {S.free_gb():.1f} GB")
    wb = SCR.WeeklyBoosters("A4")
    names = wb.names
    plan = DF.Plan(1)
    assert names == plan.base_names(), "the weekly A4 columns are not the A4 input set"
    grp = input_groups(names)
    gnames = group_names()
    gidx = np.array([gnames.index(g) for g in grp])
    onehot = np.zeros((len(names), len(gnames)), dtype=np.float32)
    onehot[np.arange(len(names)), gidx] = 1.0
    pl = plain_table()
    plain = np.array([pl.loc[c, "plain_name"] if c in pl.index else c for c in names], dtype=object)
    flag = np.array([(pl.loc[c, "kind"] == "flag") if c in pl.index else False for c in names])
    fleet = fleet_values(names, flag)
    iso = json.loads((SCR.wdir("A4") / "isotonic.json").read_text())["last4"]
    con = DF.connect()
    L = w.L
    exps = {i: algos.build("explainer", "tree_shap", None, S.SEED).fit(wb.b[i], names) for i in range(S.K)}
    out_parts = []
    max_dev = 0.0
    for ad in sorted(R["ad"].unique()):
        day = DS.TRAIN_FIRST + pd.Timedelta(days=int(ad))
        Rd = R[R["ad"] == ad].reset_index(drop=True)
        pcs = np.unique(Rd["pc"].to_numpy())
        df = DF.build_pairs(plan, con, u[pcs].to_numpy(), pd.DatetimeIndex([day] * len(pcs)), L, with_rc=False)[names]
        X = df.to_numpy(np.float32)
        row_of = np.searchsorted(pcs, Rd["pc"].to_numpy())
        Xi = np.where(np.isnan(X), wb.med[None, :], X)
        n = len(Rd)
        contrib = np.zeros((n, len(names) + 1), dtype=np.float32)
        for i in range(S.K):
            m = np.flatnonzero(Rd["issue"].to_numpy() == i)
            if len(m):
                contrib[m] = exps[i].explain(Xi[row_of[m]])
        margin = contrib.sum(1)
        raw = 1.0 / (1.0 + np.exp(-margin))
        cal = np.array([np.interp(raw[j], iso[str(int(Rd["issue"].iat[j]))]["x"], iso[str(int(Rd["issue"].iat[j]))]["y"]) for j in range(n)], dtype=np.float32)
        phi = contrib[:, :-1]
        order = np.argsort(-phi, axis=1)[:, :3]
        gs = phi @ onehot
        rec = {"source": Rd["source"], "ad": Rd["ad"], "day": day, "pc_key": u[Rd["pc"].to_numpy()].to_numpy(), "issue": Rd["issue"], "ticket": Rd["ticket"], "in_1pct": Rd["in_1pct"], "in_5pct": Rd["in_5pct"],
               "raw_probability": raw.astype(np.float32), "score": cal}
        for r in range(3):
            j = order[:, r]
            val = X[row_of, j]
            rec[f"reason{r + 1}_input"] = np.array(names, dtype=object)[j]
            rec[f"reason{r + 1}_meaning"] = plain[j]
            rec[f"reason{r + 1}_group"] = np.array(grp, dtype=object)[j]
            rec[f"reason{r + 1}_push"] = phi[np.arange(n), j]
            rec[f"reason{r + 1}_value"] = val
            rec[f"reason{r + 1}_is_yes_no"] = flag[j]
            rec[f"reason{r + 1}_fleet"] = fleet[day][j]
        for k, g in enumerate(gnames):
            rec[f"push_{g}"] = gs[:, k]
        rec["top_group_by_push"] = np.array(gnames, dtype=object)[np.argmax(gs, axis=1)]
        rec["top_group_of_best_input"] = rec["reason1_group"]
        out_parts.append(pd.DataFrame(rec))
        log(f"  {day.date()}: {n:,} rows explained ({len(pcs):,} PCs)")
    W = pd.concat(out_parts, ignore_index=True)
    # check against the saved calibrated scores of the fleet lists (same models, same inputs)
    rs = pd.read_parquet(DS.sub("recommended") / "validation_scores.parquet")
    rs["day"] = pd.to_datetime(rs["day"])
    a = W[W["source"] == "alert"].merge(rs, on=["pc_key", "day"], how="left")
    dev = np.abs(a["score"].to_numpy() - np.array([a[f"p7d_issue{int(i)}"].iat[k] for k, i in enumerate(a["issue"])], dtype=float))
    log(f"calibrated score from the explained inputs against the saved fleet-list score: median |difference| {np.nanmedian(dev):.2e}, largest {np.nanmax(dev):.2e}, rows with a difference over 1e-3: {int((dev > 1e-3).sum())}")
    W.attrs["max_dev"] = float(np.nanmax(dev))
    W.to_parquet(S.root() / "why_direct.parquet", index=False, compression="zstd")
    meta = {"rows": len(W), "alerts": int((W["source"] == "alert").sum()), "tickets": int((W["source"] == "ticket").sum()), "check_median_abs_diff": float(np.nanmedian(dev)), "check_max_abs_diff": float(np.nanmax(dev)),
            "check_rows_over_1e-3": int((dev > 1e-3).sum()), "nested_1pct_in_5pct": bool(nested), "seconds": time.time() - t0}
    (S.root() / "why_direct_meta.json").write_text(json.dumps(meta, indent=1))
    pd.DataFrame({"input": names, "group": grp, "plain": plain, "yes_no": flag}).to_csv(S.root() / "input_groups.csv", index=False)
    log(f"why_direct.parquet written: {len(W):,} rows in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
    return W
