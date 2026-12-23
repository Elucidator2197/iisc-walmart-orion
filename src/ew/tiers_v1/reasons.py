"""Readable reasons for every tier-T and tier-R alert of the direct architecture (tiers_v1): TreeSHAP (`explainer.tree_shap`) of the weekly A4 model of the alert's issue, as in explain_v1, but split in two lines:
  reading line  the 3 inputs of the 12 READING families with the largest positive push (plain meaning, the PC's value, the fleet value of that Saturday);
  context line  the 2 inputs of PRESENCE / PROFILE / HISTORY with the largest positive push, in a short phrase ("last ticket 3 days ago; driver X installed").
Rows: tier T at 0.5% of the PCs (it contains the 0.25% and 0.1% lists) and the union of the tier-R watchlists of every budget combination, direct, default AUTO list. Saved to results/tiers_v1/reasons_tiers.parquet
(salted PC key, day, issue, score, the lines and the parts). Reported: how often a reading reason with a positive push exists, per issue, and the match rate of the reading reasons alone against chance."""

from __future__ import annotations

import json
import pickle
import time
from math import comb
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew import algos
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as DF
from ew.direct_daily import measures as MSR
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as DS
from ew.explain_v1 import why as WY
from ew.mixed import alerts as AL
from ew.tiers_v1 import settings as S

ISSUE_WORD = {0: "Slow", 1: "Freezing", 2: "Crash", 3: "Boot", 4: "Disk space", 5: "Driver reinstall", 6: "Wi-Fi", 7: "Battery"}


def context_text(name: str, plain: str, v: float) -> str:
    """A short phrase for a PRESENCE / PROFILE / HISTORY input and the PC's value."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    if name.startswith("hx_days_since__any"):
        return f"last ticket {v:.0f} days ago" if v < 366 else "no ticket in the past year"
    if name.startswith("hx_days_since__"):
        i = int(name.rsplit("__", 1)[1])
        return f"last {ISSUE_WORD[i]} ticket {v:.0f} days ago" if v < 366 else f"no {ISSUE_WORD[i]} ticket in the past year"
    if name.startswith("hx_n"):
        w, i = name[4:].split("d__")
        return f"{v:.0f} {ISSUE_WORD[int(i)]} ticket(s) in the last {w} days"
    if name.startswith("hx_open__"):
        return f"{ISSUE_WORD[int(name.rsplit('__', 1)[1])]} ticket open" if v >= 0.5 else ""
    if name.startswith("hx_last_issue__"):
        return f"last ticket was {ISSUE_WORD[int(name.rsplit('__', 1)[1])]}" if v >= 0.5 else ""
    if name.startswith("pr_"):
        what = plain.split(": ", 1)[1] if ": " in plain else plain
        kind = "driver" if name.startswith("pr_drivers") else "application"
        return f"{kind} {what} {'installed' if v >= 0.5 else 'not installed'}"
    if name.startswith("pf_"):
        if plain and v in (0.0, 1.0):
            return plain if v >= 0.5 else f"not: {plain}"
        return f"{plain}: {WY.fmt(v, False)}"
    return f"{plain}: {WY.fmt(v, False)}"


def alert_rows() -> pd.DataFrame:
    with open(S.sub("alerts") / "tier_alerts.pkl", "rb") as f:
        st = pickle.load(f)
    T = st[("direct", "default", 0.5, 0.25)]["T"].assign(tier="T")
    parts = [T]
    for k, v in st.items():
        if k[0] == "direct":
            parts.append(v["R"].assign(tier="R"))
    R = pd.concat(parts[1:], ignore_index=True).drop_duplicates(["pc", "issue", "ad"])
    return pd.concat([T, R], ignore_index=True)


def run(log=S.log) -> pd.DataFrame:
    t0 = time.time()
    S.check_disk("reasons")
    from ew.direct.run import get_world
    R = alert_rows()
    log(f"reasons: {int((R['tier'] == 'T').sum()):,} tier-T and {int((R['tier'] == 'R').sum()):,} tier-R alerts to explain (direct); estimate about 4 min, 0.05 GB of disk; free disk {S.free_gb():.1f} GB")
    wb = SCR.WeeklyBoosters("A4")
    names = wb.names
    plan = DF.Plan(1)
    assert names == plan.base_names()
    grp = WY.input_groups(names)
    fam = list(WY.families().keys())
    is_read = np.array([g in fam for g in grp])
    pl = WY.plain_table()
    plain = np.array([pl.loc[c, "plain_name"] if c in pl.index else c for c in names], dtype=object)
    flag = np.array([(pl.loc[c, "kind"] == "flag") if c in pl.index else False for c in names])
    fleet = WY.fleet_values(names, flag)
    iso = json.loads((SCR.wdir("A4") / "isotonic.json").read_text())["last4"]
    exps = {i: algos.build("explainer", "tree_shap", None, S.SEED).fit(wb.b[i], names) for i in range(S.K)}
    con = DF.connect()
    w = get_world(1)
    u = EL.universe()
    out = []
    for ad in sorted(R["ad"].unique()):
        day = DS.TRAIN_FIRST + pd.Timedelta(days=int(ad))
        Rd = R[R["ad"] == ad].reset_index(drop=True)
        pcs = np.unique(Rd["pc"].to_numpy())
        df = DF.build_pairs(plan, con, u[pcs].to_numpy(), pd.DatetimeIndex([day] * len(pcs)), w.L, with_rc=False)[names]
        X = df.to_numpy(np.float32)
        row_of = np.searchsorted(pcs, Rd["pc"].to_numpy())
        Xi = np.where(np.isnan(X), wb.med[None, :], X)
        n = len(Rd)
        contrib = np.zeros((n, len(names) + 1), dtype=np.float32)
        for i in range(S.K):
            m = np.flatnonzero(Rd["issue"].to_numpy() == i)
            if len(m):
                contrib[m] = exps[i].explain(Xi[row_of[m]])
        raw = 1.0 / (1.0 + np.exp(-contrib.sum(1)))
        cal = np.array([np.interp(raw[j], iso[str(int(Rd["issue"].iat[j]))]["x"], iso[str(int(Rd["issue"].iat[j]))]["y"]) for j in range(n)], dtype=np.float32)
        phi = contrib[:, :-1]
        pr = np.where(is_read[None, :], phi, -np.inf)                       # reading inputs only
        order_r = np.argsort(-pr, axis=1)[:, :3]
        pc_ = np.where(~is_read[None, :], phi, -np.inf)                      # PRESENCE / PROFILE / HISTORY only
        order_c = np.argsort(-pc_, axis=1)[:, :2]
        rec: Dict[str, Any] = {"tier": Rd["tier"], "ad": Rd["ad"], "day": day, "pc_key": u[Rd["pc"].to_numpy()].to_numpy(), "issue": Rd["issue"], "score": cal}
        read_lines, npos = [], np.zeros(n, dtype=int)
        for r in range(3):
            j = order_r[:, r]
            push = phi[np.arange(n), j]
            ok = push > 0
            npos += ok
            val = X[row_of, j]
            rec[f"reading{r + 1}_input"] = np.where(ok, np.array(names, dtype=object)[j], None)
            rec[f"reading{r + 1}_family"] = np.where(ok, np.array(grp, dtype=object)[j], None)
            rec[f"reading{r + 1}_push"] = np.where(ok, push, np.nan)
            rec[f"reading{r + 1}_value"] = np.where(ok, val, np.nan)
        for a in range(n):
            parts = []
            for r in range(3):
                j = order_r[a, r]
                if phi[a, j] > 0:
                    v = float(X[row_of[a], j])
                    f = float(fleet[day][j])
                    fl = bool(flag[j])
                    parts.append(f"{plain[j]}: PC {WY.fmt(v, fl)}, fleet {'share ' + format(f * 100, '.0f') + '%' if fl else 'median ' + WY.fmt(f, False)}")
            read_lines.append(" ; ".join(parts))
        ctx = []
        for a in range(n):
            parts = []
            for r in range(2):
                j = order_c[a, r]
                if phi[a, j] > 0:
                    t_ = context_text(names[j], plain[j], float(X[row_of[a], j]))
                    if t_:
                        parts.append(t_)
            ctx.append("; ".join(parts))
        pos_ = np.maximum(phi, 0.0)
        rec["positive_push_share_of_reading_inputs"] = pos_[:, is_read].sum(1) / np.maximum(pos_.sum(1), 1e-12)
        rec["top_reading_push"] = pos_[:, is_read].max(1)
        rec["top_context_push"] = pos_[:, ~is_read].max(1)
        rec["n_reading_reasons_with_positive_push"] = npos
        rec["reading_line"] = read_lines
        rec["context_line"] = ctx
        out.append(pd.DataFrame(rec))
        log(f"  {day.date()}: {n:,} alerts explained")
    W = pd.concat(out, ignore_index=True)
    W.to_parquet(S.root() / "reasons_tiers.parquet", index=False, compression="zstd")
    log(f"reasons_tiers.parquet written: {len(W):,} rows in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
    return W


def chance(m: int, n: int, k: int = 12) -> float:
    return 1.0 - comb(k - m, n) / comb(k, n) if n > 0 else np.nan


def summarize(W: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """How often a reading reason with a positive push exists, per issue; the match rate of the reading reasons alone, against chance and against all alerts, for the tickets the tier alerts catch."""
    from ew.direct.run import get_world
    w = get_world(1)
    U = MSR.Universe(w)
    u = EL.universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    W = W.copy()
    W["pc"] = pos.reindex(W["pc_key"].to_numpy()).to_numpy()
    fam = WY.families()
    keys = list(fam.keys())
    rel = np.zeros((len(keys), S.K), dtype=bool)
    for j, f in enumerate(keys):
        for i in fam[f]["issues"]:
            rel[j, i] = True
    fam_idx = {f: j for j, f in enumerate(keys)}
    exist = []
    for tier in ("T", "R"):
        x = W[W["tier"] == tier]
        for i in [-1] + list(range(S.K)):
            y = x if i < 0 else x[x["issue"] == i]
            if not len(y):
                continue
            exist.append({"tier": tier, "issue": "ALL" if i < 0 else S.ISSUES[i], "alerts": len(y), "with_a_reading_reason_pushing_up": float((y["n_reading_reasons_with_positive_push"] >= 1).mean()),
                          "with_3_reading_reasons": float((y["n_reading_reasons_with_positive_push"] >= 3).mean()), "mean_number_of_reading_reasons": float(y["n_reading_reasons_with_positive_push"].mean()),
                          "median_share_of_the_positive_push_from_reading_inputs": float(y["positive_push_share_of_reading_inputs"].median()),
                          "top_reading_push_at_least_the_top_context_push": float((y["top_reading_push"] >= y["top_context_push"]).mean())})
    # match: for every alert, does one of the reading reasons belong to a family related to the alert's issue?
    fams = [W[f"reading{r}_family"].to_numpy() for r in (1, 2, 3)]
    match = np.zeros(len(W), dtype=bool)
    nreas = W["n_reading_reasons_with_positive_push"].to_numpy()
    chn = np.zeros(len(W))
    for a in range(len(W)):
        i = int(W["issue"].iat[a])
        for r in range(3):
            f = fams[r][a]
            if f is not None and f == f and rel[fam_idx[f], i]:
                match[a] = True
        chn[a] = chance(int(rel[:, i].sum()), int(nreas[a]))
    W["match"], W["chance"] = match, chn
    rows = []
    with open(S.sub("alerts") / "tier_alerts.pkl", "rb") as f:
        st = pickle.load(f)
    T = st[("direct", "default", 0.5, 0.25)]["T"].assign(tier="T")
    parts = [T]
    for k, v in st.items():
        if k[0] == "direct":
            parts.append(v["R"].assign(tier="R"))
    R = pd.concat(parts[1:], ignore_index=True).drop_duplicates(["pc", "issue", "ad"])
    return pd.concat([T, R], ignore_index=True)


def run(log=S.log) -> pd.DataFrame:
    t0 = time.time()
    S.check_disk("reasons")
    from ew.direct.run import get_world
    R = alert_rows()
    log(f"reasons: {int((R['tier'] == 'T').sum()):,} tier-T and {int((R['tier'] == 'R').sum()):,} tier-R alerts to explain (direct); estimate about 4 min, 0.05 GB of disk; free disk {S.free_gb():.1f} GB")
    wb = SCR.WeeklyBoosters("A4")
    names = wb.names
    plan = DF.Plan(1)
    assert names == plan.base_names()
    grp = WY.input_groups(names)
    fam = list(WY.families().keys())
    is_read = np.array([g in fam for g in grp])
    pl = WY.plain_table()
    plain = np.array([pl.loc[c, "plain_name"] if c in pl.index else c for c in names], dtype=object)
    flag = np.array([(pl.loc[c, "kind"] == "flag") if c in pl.index else False for c in names])
    fleet = WY.fleet_values(names, flag)
    iso = json.loads((SCR.wdir("A4") / "isotonic.json").read_text())["last4"]
    exps = {i: algos.build("explainer", "tree_shap", None, S.SEED).fit(wb.b[i], names) for i in range(S.K)}
    con = DF.connect()
    w = get_world(1)
    u = EL.universe()
    out = []
    for ad in sorted(R["ad"].unique()):
        day = DS.TRAIN_FIRST + pd.Timedelta(days=int(ad))
        Rd = R[R["ad"] == ad].reset_index(drop=True)
        pcs = np.unique(Rd["pc"].to_numpy())
        df = DF.build_pairs(plan, con, u[pcs].to_numpy(), pd.DatetimeIndex([day] * len(pcs)), w.L, with_rc=False)[names]
        X = df.to_numpy(np.float32)
        row_of = np.searchsorted(pcs, Rd["pc"].to_numpy())
        Xi = np.where(np.isnan(X), wb.med[None, :], X)
        n = len(Rd)
        contrib = np.zeros((n, len(names) + 1), dtype=np.float32)
        for i in range(S.K):
            m = np.flatnonzero(Rd["issue"].to_numpy() == i)
            if len(m):
                contrib[m] = exps[i].explain(Xi[row_of[m]])
        raw = 1.0 / (1.0 + np.exp(-contrib.sum(1)))
        cal = np.array([np.interp(raw[j], iso[str(int(Rd["issue"].iat[j]))]["x"], iso[str(int(Rd["issue"].iat[j]))]["y"]) for j in range(n)], dtype=np.float32)
        phi = contrib[:, :-1]
        pr = np.where(is_read[None, :], phi, -np.inf)                       # reading inputs only
        order_r = np.argsort(-pr, axis=1)[:, :3]
        pc_ = np.where(~is_read[None, :], phi, -np.inf)                      # PRESENCE / PROFILE / HISTORY only
        order_c = np.argsort(-pc_, axis=1)[:, :2]
        rec: Dict[str, Any] = {"tier": Rd["tier"], "ad": Rd["ad"], "day": day, "pc_key": u[Rd["pc"].to_numpy()].to_numpy(), "issue": Rd["issue"], "score": cal}
        read_lines, npos = [], np.zeros(n, dtype=int)
        for r in range(3):
            j = order_r[:, r]
            push = phi[np.arange(n), j]
            ok = push > 0
            npos += ok
            val = X[row_of, j]
            rec[f"reading{r + 1}_input"] = np.where(ok, np.array(names, dtype=object)[j], None)
            rec[f"reading{r + 1}_family"] = np.where(ok, np.array(grp, dtype=object)[j], None)
            rec[f"reading{r + 1}_push"] = np.where(ok, push, np.nan)
            rec[f"reading{r + 1}_value"] = np.where(ok, val, np.nan)
        for a in range(n):
            parts = []
            for r in range(3):
                j = order_r[a, r]
                if phi[a, j] > 0:
                    v = float(X[row_of[a], j])
                    f = float(fleet[day][j])
                    fl = bool(flag[j])
                    parts.append(f"{plain[j]}: PC {WY.fmt(v, fl)}, fleet {'share ' + format(f * 100, '.0f') + '%' if fl else 'median ' + WY.fmt(f, False)}")
            read_lines.append(" ; ".join(parts))
        ctx = []
        for a in range(n):
            parts = []
            for r in range(2):
                j = order_c[a, r]
                if phi[a, j] > 0:
                    t_ = context_text(names[j], plain[j], float(X[row_of[a], j]))
                    if t_:
                        parts.append(t_)
            ctx.append("; ".join(parts))
        pos_ = np.maximum(phi, 0.0)
        rec["positive_push_share_of_reading_inputs"] = pos_[:, is_read].sum(1) / np.maximum(pos_.sum(1), 1e-12)
        rec["top_reading_push"] = pos_[:, is_read].max(1)
        rec["top_context_push"] = pos_[:, ~is_read].max(1)
        rec["n_reading_reasons_with_positive_push"] = npos
        rec["reading_line"] = read_lines
        rec["context_line"] = ctx
        out.append(pd.DataFrame(rec))
        log(f"  {day.date()}: {n:,} alerts explained")
    W = pd.concat(out, ignore_index=True)
    W.to_parquet(S.root() / "reasons_tiers.parquet", index=False, compression="zstd")
    log(f"reasons_tiers.parquet written: {len(W):,} rows in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
    return W


def chance(m: int, n: int, k: int = 12) -> float:
    return 1.0 - comb(k - m, n) / comb(k, n) if n > 0 else np.nan


def summarize(W: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """How often a reading reason with a positive push exists, per issue; the match rate of the reading reasons alone, against chance and against all alerts, for the tickets the tier alerts catch."""
    from ew.direct.run import get_world
    w = get_world(1)
    U = MSR.Universe(w)
    u = EL.universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    W = W.copy()
    W["pc"] = pos.reindex(W["pc_key"].to_numpy()).to_numpy()
    fam = WY.families()
    keys = list(fam.keys())
    rel = np.zeros((len(keys), S.K), dtype=bool)
    for j, f in enumerate(keys):
        for i in fam[f]["issues"]:
            rel[j, i] = True
    fam_idx = {f: j for j, f in enumerate(keys)}
    exist = []
    for tier in ("T", "R"):
        x = W[W["tier"] == tier]
        for i in [-1] + list(range(S.K)):
            y = x if i < 0 else x[x["issue"] == i]
            if not len(y):
                continue
            exist.append({"tier": tier, "issue": "ALL" if i < 0 else S.ISSUES[i], "alerts": len(y), "with_a_reading_reason_pushing_up": float((y["n_reading_reasons_with_positive_push"] >= 1).mean()),
                          "with_3_reading_reasons": float((y["n_reading_reasons_with_positive_push"] >= 3).mean()), "mean_number_of_reading_reasons": float(y["n_reading_reasons_with_positive_push"].mean()),
                          "median_share_of_the_positive_push_from_reading_inputs": float(y["positive_push_share_of_reading_inputs"].median()),
                          "top_reading_push_at_least_the_top_context_push": float((y["top_reading_push"] >= y["top_context_push"]).mean())})
    # match: for every alert, does one of the reading reasons belong to a family related to the alert's issue?
    fams = [W[f"reading{r}_family"].to_numpy() for r in (1, 2, 3)]
    match = np.zeros(len(W), dtype=bool)
    nreas = W["n_reading_reasons_with_positive_push"].to_numpy()
    chn = np.zeros(len(W))
    for a in range(len(W)):
        i = int(W["issue"].iat[a])
        for r in range(3):
            f = fams[r][a]
            if f is not None and f == f and rel[fam_idx[f], i]:
                match[a] = True
        chn[a] = chance(int(rel[:, i].sum()), int(nreas[a]))
    W["match"], W["chance"] = match, chn
    rows = []
    for tier, kind in (("T", "T"), ("R", "R")):
        for pctlabel in ([0.5, 0.25, 0.1] if tier == "T" else [0.25, 0.1]):
            pass
    with open(S.sub("alerts") / "tier_alerts.pkl", "rb") as f:
        st = pickle.load(f)
    lists = {"T 0.5%": st[("direct", "default", 0.5, 0.25)]["T"], "T 0.25%": st[("direct", "default", 0.25, 0.25)]["T"], "T 0.1%": st[("direct", "default", 0.1, 0.25)]["T"]}
    Rm = pd.concat([v["R"] for k, v in st.items() if k[0] == "direct" and k[3] == 0.25], ignore_index=True).drop_duplicates(["pc", "issue", "ad"])
    Rs = pd.concat([v["R"] for k, v in st.items() if k[0] == "direct" and k[3] == 0.1], ignore_index=True).drop_duplicates(["pc", "issue", "ad"])
    lists["R 0.25%"], lists["R 0.1%"] = Rm, Rs
    key = {(int(p), int(d), int(i)): k for k, (p, d, i) in enumerate(zip(W["pc"], W["ad"], W["issue"]))}
    for name, a in lists.items():
        c, _, which = AL.catch_detail(U, a, 7)
        ts = np.flatnonzero(U.m7 & c)
        al = a.iloc[which[ts]]
        idx = np.array([key.get((int(p), int(d), int(i)), -1) for p, d, i in zip(al["pc"], al["ad"], al["issue"])])
        ok = idx >= 0
        idx, ai = idx[ok], al["issue"].to_numpy()[ok]
        base = W[W["tier"] == name[0]]
        for lab, sel in [("TOTAL", np.ones(len(idx), bool))] + [(S.ISSUES[i], ai == i) for i in range(S.K)]:
            n = int(sel.sum())
            if not n:
                continue
            ii = None if lab == "TOTAL" else S.ISSUES.index(lab)
            b = base if ii is None else base[base["issue"] == ii]
            rows.append({"list": name, "issue": lab, "caught_tickets": n, "reading_reasons_match": int(match[idx[sel]].sum()), "share": float(match[idx[sel]].mean()),
                         "chance_for_the_same_number_of_reasons": float(np.nanmean(chn[idx[sel]])), "same_measure_over_all_alerts_of_the_tier_and_issue": float(b["match"].mean()) if len(b) else np.nan,
                         "caught_with_at_least_one_reading_reason": float((nreas[idx[sel]] >= 1).mean())})
    return {"exist": pd.DataFrame(exist), "match": pd.DataFrame(rows), "W": W}
