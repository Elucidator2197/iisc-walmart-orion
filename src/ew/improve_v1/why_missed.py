"""Part 1 of step 22: why are tickets missed? (no model fitting; BASE = the registered direct A4 run, its calibrated validation scores).

Every validation ticket (the 1,798 tickets of the 8 issues opened in the validation weeks) gets ONE attribute group, first match in this order:
  (a) the PC has fewer than 7 days of readings in the 43-day window (no frame row: the frame keeps PC-Saturdays with at least 7 days);
  (b) the PC is new: first seen under 43 days before the alert Saturday S (PROFILE input pf_first_seen_days);
  (c) not a device fault: the ticket's resolution class is "Access / account fix" or "User guidance / no fault", or its fix type is one of the request / how-to / account / survey types (list in the table);
  (d) a repeat: the same PC had a ticket of the same issue opened or closed in the 14 days before S, or still open at S;
  (e) nothing unusual: no detector family (the 12 mixed_v2 family scores) above its training-week 95th percentile on any of the 7 days before S;
  (f) something unusual (and not a repeat): split by how far down the weekly list the PC is: rank (share of the eligible PCs one must flag to include it) under 5% (on the list), 5-10%, 10-20%, 20% or more.
A ticket counts as caught by the weekly list (one issue per PC, the highest calibrated probability among the issues not open) at 5% (1%, 0.25%) when its PC is on the list and the named issue is one of the ticket's issues.
Tickets that are not caught at 5% are put in exactly one group: the attribute groups (a)-(e) or (f) by rank, plus "on the 5% list, wrong issue named" (the PC is flagged; the list names another issue). The last row of a Saturday's
list can be part flagged: counts use the fraction, so they are not whole numbers (they sum to the totals of the earlier steps). Reachable ceiling: tickets outside (a), (b), (c), (e) = (d) + (f).
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.compare_v1 import kgw as KW
from ew.direct import data as DT
from ew.direct import registry as RG
from ew.direct.run import get_world
from ew.frame_v3b import measures as MS
from ew.improve_v1 import reg
from ew.improve_v1 import settings as S
from ew.kg_v2 import targets as TG
from ew.mixed import features as FT
from ew.mixed import settings as MS_

NON_DEVICE_CLASSES = ["Access / account fix", "User guidance / no fault"]
NON_DEVICE_TYPES = {"FT03": "access / license / browser requests", "FT12": "chat / recovery confirmation (how-to)", "FT14": "password / login steps", "FT17": "caller closed (no fault)",
                    "FT24": "password / account lock", "FT27": "recovery key / login", "FT47": "customer follow-up (no fault)", "FT49": "survey / opinion", "FT50": "survey / feedback"}
GROUPS = ["a: fewer than 7 days of readings", "b: new PC (first seen under 43 days)", "c: not a device fault", "d: repeat of the same issue (14 days)", "e: nothing unusual", "f: something unusual"]
SHARE_FLAGS = (0.25, 1.0, 5.0)


def base_scores() -> np.ndarray:
    """BASE: the registered direct A4 raw scores, isotonic calibration on the out-of-fold scores of W28-W31 (as in steps 19-21)."""
    from ew.improve_v1 import core as C
    return C.base().base_cal


def rank_share(ctx, key: np.ndarray) -> np.ndarray:
    """Per frame row: the smallest share (%) of the Saturday's eligible PCs one must flag to include the row (cumulative weight up to and including it)."""
    out = np.full(len(ctx.rows), np.inf)
    w = ctx.rows["weight"].to_numpy(float)
    sat = pd.to_datetime(ctx.rows["ref_day"]).to_numpy()
    for s, n in ctx.n_elig.items():
        idx = np.flatnonzero(sat == np.datetime64(s))
        order = idx[np.argsort(-key[idx], kind="mergesort")]
        order = order[np.isfinite(key[order])]
        out[order] = np.cumsum(w[order]) / n * 100.0
    return out


def caught_by_list(ctx, key, named, share):
    f = MS.flagged_fraction(ctx, key, share)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    on = np.where(ctx.has_row, f[r], 0.0)
    ok = ctx.flags[np.arange(len(ctx.t)), named[r]] & ctx.has_row
    return on, on * ok


def attributes(world, kw, log=S.log) -> pd.DataFrame:
    """One line per validation ticket: the attribute flags a-e, rank share, fix type / class (as codes only), issue, hours."""
    ctx = world.ctx
    t = ctx.t
    n = len(t)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    row = ctx.has_row
    # (b) new PC
    val = DT.load_block(1, "validation", ["PROFILE"])
    fs = val["pf_first_seen_days"].to_numpy(float)
    new = row & (fs[r] < 43)
    # (c) not a device fault
    D = kw.D
    T = TG.build(D)
    trow = kw.ctx.row_of_tk.reindex(t["tk"].to_numpy()).to_numpy()
    ok = ~np.isnan(trow)
    ti = np.where(ok, trow, 0).astype(int)
    cls = np.array(T["class"].labels, dtype=object)[ti]
    fix = np.array(T["fixtype"].labels, dtype=object)[ti]
    cls[~ok], fix[~ok] = None, None
    nondev = np.array([(c in NON_DEVICE_CLASSES) or (f in NON_DEVICE_TYPES) for c, f in zip(cls, fix)])
    # (d) repeat: same PC, a ticket of a shared issue opened/closed in the 14 days before S or open at S
    dt = D.t.loc[D.target, ["tk", "pc", "opened", "resolved"] + [f"t{i}" for i in range(S.K)]].copy()
    m = t[["tk", "pc", "sat"] + [f"t{i}" for i in range(S.K)]].merge(dt, on="pc", suffixes=("", "_o"))
    m = m[m["tk"] != m["tk_o"]]
    share = np.zeros(len(m), bool)
    for i in range(S.K):
        share |= m[f"t{i}"].to_numpy(bool) & m[f"t{i}_o"].to_numpy(bool)
    sat, op, rs = m["sat"], m["opened"], m["resolved"]
    lo = sat - pd.Timedelta(days=14)
    rec = share & (op < sat) & (((op >= lo)) | ((rs >= lo) & (rs < sat)) | ((op < lo) & (rs.isna() | (rs >= sat))))
    rep = np.zeros(n, bool)
    rep[np.flatnonzero(t["tk"].isin(m.loc[rec, "tk"]).to_numpy())] = True
    # (e) nothing unusual: the 12 family scores over the 7 days before S against the training-week 95th percentile
    st = FT.Store()
    F = st.day_slice(0, MS_.VAL_AD0 - 1)
    p95 = np.nanpercentile(F.reshape(-1, F.shape[2]), 95, axis=0)
    del F
    rows = ctx.rows
    mx = np.full((len(rows), p95.shape[0]), -np.inf)
    sat_r = pd.to_datetime(rows["ref_day"])
    for d in range(1, 8):
        v = st.lookup(rows["pc_key"].to_numpy(), sat_r - pd.Timedelta(days=d))
        mx = np.fmax(mx, np.where(np.isnan(v), -np.inf, v))
    above = (mx > p95[None, :]).any(1)
    no_score = ~np.isfinite(mx).any(1)
    unusual_row = above
    unusual = row & unusual_row[r]
    out = pd.DataFrame({"tk": t["tk"].to_numpy(), "issue": t["prim"].to_numpy(int), "n_issues": t["n_issues"].to_numpy(int), "hours": np.where(np.isnan(ctx.H), 0.0, ctx.H), "has_row": row, "new": new, "nondevice": nondev,
                        "repeat": rep, "unusual": unusual, "label_known": (cls != None), "class": cls, "fixtype": fix, "week": t["wk"].to_numpy(int)})
    out.attrs["p95"] = p95.tolist()
    out.attrs["rows_without_family_score"] = int(no_score.sum())
    return out


def run(log=S.log) -> None:
    S.check_disk("part 1")
    od = S.report_dir()
    if (od / "part1_ceiling.csv").exists():
        log("part 1: saved, skipped")
        return
    t0 = time.time()
    log(f"part 1 (why tickets are missed): attributes of 1,798 tickets + the 7-day family scores of 65,943 rows; no model fitting; estimate about 5 min, 0.1 GB of disk; free disk {S.free_gb():.1f} GB")
    world = get_world(1)
    kw = KW.World(log)
    ctx = world.ctx
    cal = base_scores()
    key, named = MS.flag_choice(ctx, cal)
    A = attributes(world, kw, log)
    rs = rank_share(ctx, key)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    A["rank_share"] = np.where(ctx.has_row, rs[r], np.inf)
    on5, c5 = caught_by_list(ctx, key, named, 5.0)
    on1, c1 = caught_by_list(ctx, key, named, 1.0)
    on025, c025 = caught_by_list(ctx, key, named, 0.25)
    A["on_5"], A["caught_5"], A["on_1"], A["caught_1"], A["on_025"], A["caught_025"] = on5, c5, on1, c1, on025, c025
    # exclusive attribute group, first match
    g = np.full(len(A), 5)
    for k, m in ((4, ~A["unusual"].to_numpy() & A["has_row"].to_numpy()), (3, A["repeat"].to_numpy() & A["has_row"].to_numpy()), (2, A["nondevice"].to_numpy()), (1, A["new"].to_numpy()), (0, ~A["has_row"].to_numpy())):
        g[m] = k
    A["group"] = [GROUPS[i] for i in g]
    # a repeat or nondevice ticket without a frame row is group a (first match); a ticket with a row and 'nondevice' keeps c unless new
    A.to_pickle(S.sub("part1") / "attributes.pkl")
    # ----- table 1: every ticket once: caught at 5%; on the 5% list but another issue named; not on the list, in its first-matching group (f split by rank)
    def band(s):
        return np.select([s < 10.0, s < 20.0], ["f1: unusual, rank 5-10%", "f2: unusual, rank 10-20%"], "f3: unusual, rank 20%+")
    A["missed_group"] = A["group"]
    isf = (A["group"] == GROUPS[5]).to_numpy()
    A.loc[isf, "missed_group"] = band(A.loc[isf, "rank_share"].to_numpy())
    labels = list(GROUPS[:5]) + ["f1: unusual, rank 5-10%", "f2: unusual, rank 10-20%", "f3: unusual, rank 20%+"]
    rows = []
    wrong_w = (A["on_5"] - A["caught_5"]).to_numpy()
    rec = {"group": "on the 5% list, another issue named", "tickets": float(wrong_w.sum()), "hours": float((wrong_w * A["hours"]).sum())}
    for i in range(S.K):
        rec[S.SHORT[i]] = float(wrong_w[(A["issue"] == i).to_numpy()].sum())
    rows.append(rec)
    for lab in labels:
        w = np.where((A["missed_group"] == lab).to_numpy(), 1.0 - A["on_5"].to_numpy(), 0.0)
        rec = {"group": lab, "tickets": float(w.sum()), "hours": float((w * A["hours"]).sum())}
        for i in range(S.K):
            rec[S.SHORT[i]] = float(w[(A["issue"] == i).to_numpy()].sum())
        rows.append(rec)
    caught = {"group": "caught at 5% (right issue named)", "tickets": float(A["caught_5"].sum()), "hours": float((A["caught_5"] * A["hours"]).sum())}
    for i in range(S.K):
        caught[S.SHORT[i]] = float(A["caught_5"][A["issue"] == i].sum())
    rows.append(caught)
    tab = pd.DataFrame(rows)
    tot = {"group": "all validation tickets", "tickets": float(len(A)), "hours": float(A["hours"].sum())}
    for i in range(S.K):
        tot[S.SHORT[i]] = float((A["issue"] == i).sum())
    tab = pd.concat([tab, pd.DataFrame([tot])], ignore_index=True)
    tab["share_of_tickets"] = tab["tickets"] / len(A)
    tab["share_of_hours"] = tab["hours"] / A["hours"].sum()
    tab.to_csv(od / "part1_missed_groups.csv", index=False)
    # ----- attribute groups for all tickets with the catch of both sides and the reachable ceiling
    rows = []
    for lab in GROUPS:
        m = (A["group"] == lab).to_numpy()
        rec = {"group": lab, "tickets": int(m.sum()), "hours": float(A["hours"][m].sum())}
        for sh, col in ((0.25, "caught_025"), (1.0, "caught_1"), (5.0, "caught_5")):
            rec[f"caught_{sh}pct_tickets"] = float(A[col][m].sum())
            rec[f"caught_{sh}pct_hours"] = float((A[col] * A["hours"])[m].sum())
        rows.append(rec)
    at = pd.DataFrame(rows)
    at["catch_share_5pct"] = at["caught_5.0pct_tickets"] / at["tickets"].replace(0, np.nan)
    at["catch_share_1pct"] = at["caught_1.0pct_tickets"] / at["tickets"].replace(0, np.nan)
    at.to_csv(od / "part1_attribute_groups.csv", index=False)
    reach = A["group"].isin([GROUPS[3], GROUPS[5]]).to_numpy()
    ce = []
    for name, m in (("all tickets", np.ones(len(A), bool)), ("scorable tickets (a frame row)", A["has_row"].to_numpy()), ("reachable from readings (groups d + f)", reach), ("not reachable (a, b, c, e)", ~reach)):
        rec = {"set": name, "tickets": int(m.sum()), "hours": float(A["hours"][m].sum())}
        for sh, col in ((0.25, "caught_025"), (1.0, "caught_1"), (5.0, "caught_5")):
            rec[f"caught_{sh}pct_tickets"] = float(A[col][m].sum())
            rec[f"caught_{sh}pct_share"] = float(A[col][m].sum() / max(m.sum(), 1))
            rec[f"caught_{sh}pct_hours"] = float((A[col] * A["hours"])[m].sum())
            rec[f"caught_{sh}pct_hours_share"] = float((A[col] * A["hours"])[m].sum() / max(A["hours"][m].sum(), 1e-9))
        ce.append(rec)
    pd.DataFrame(ce).to_csv(od / "part1_ceiling.csv", index=False)
    # ----- per issue: attribute groups x issue, ceiling per issue
    pi = []
    for i in range(S.K):
        mi = (A["issue"] == i).to_numpy()
        rec = {"issue": S.SHORT[i], "tickets": int(mi.sum()), "caught_5pct": float(A["caught_5"][mi].sum()), "caught_1pct": float(A["caught_1"][mi].sum())}
        for lab in GROUPS:
            rec[lab] = int((mi & (A["group"] == lab).to_numpy()).sum())
        rr = mi & reach
        rec["reachable_tickets"] = int(rr.sum())
        rec["caught_5pct_share_of_reachable"] = float(A["caught_5"][rr].sum() / max(rr.sum(), 1))
        rec["caught_1pct_share_of_reachable"] = float(A["caught_1"][rr].sum() / max(rr.sum(), 1))
        pi.append(rec)
    pd.DataFrame(pi).to_csv(od / "part1_by_issue.csv", index=False)
    # ----- rank distribution of the unusual-but-not-on-the-list tickets, fix types counted as not a device fault, unscorable split
    f = A[(A["group"] == GROUPS[5])]
    rk = pd.cut(f["rank_share"], [0, 0.25, 1, 5, 10, 20, 50, 100.01], right=True, labels=["<=0.25%", "0.25-1%", "1-5%", "5-10%", "10-20%", "20-50%", "50-100%"])
    rd = pd.DataFrame({"rank_band": rk.value_counts(sort=False).index.astype(str), "tickets": rk.value_counts(sort=False).values, "caught_5pct": f.groupby(rk, observed=False)["caught_5"].sum().values})
    rd.to_csv(od / "part1_rank_distribution.csv", index=False)
    nd = A[A["nondevice"]]
    rows = [{"kind": "resolution class", "label": c, "tickets": int((nd["class"] == c).sum())} for c in NON_DEVICE_CLASSES]
    rows += [{"kind": "fix type (" + d + ")", "label": k, "tickets": int((A["fixtype"] == k).sum())} for k, d in NON_DEVICE_TYPES.items()]
    pd.DataFrame(rows).to_csv(od / "part1_not_a_device_fault_types.csv", index=False)
    # group (a) split: the PC had at least 7 days of readings at some other Saturday of W22-W36 (a gap in its readings) or never
    ela = ctx.eligible[["pc_key", "ref_day"]]
    pcs_ok = set(ela["pc_key"].astype(str))
    ta = A[A["group"] == GROUPS[0]].merge(ctx.t[["tk", "pc", "sat"]], on="tk")
    ever = ta["pc"].astype(str).isin(pcs_ok).to_numpy()
    ga = pd.DataFrame([{"split_of_group_a": "the PC has 7+ days of readings at another Saturday of W22-W36 (gap in its readings this week)", "tickets": int(ever.sum()), "hours": float(ta["hours"][ever].sum())},
                       {"split_of_group_a": "the PC never has 7 days of readings at a Saturday of W22-W36 (or is not in the readings at all)", "tickets": int((~ever).sum()), "hours": float(ta["hours"][~ever].sum())}])
    ga.to_csv(od / "part1_group_a_split.csv", index=False)
    meta = {"rows_without_family_score_share": A.attrs["rows_without_family_score"] / len(ctx.rows), "tickets_with_no_label": int((~A["label_known"]).sum())}
    pd.Series(meta).to_json(od / "part1_meta.json")
    top = tab.set_index("group")
    reg.register("improve_v1_part1_why_missed", {"parts": {"analysis": "why tickets are missed (no model fitted)"}, "variant": {"base": "direct_v1_A4", "list": "weekly Saturday fleet list"}},
                 {"scorable_tickets": float(A["has_row"].sum()), "alerts_1pct_tickets": float(A["caught_1"].sum()), "alerts_1pct_hours": float((A["caught_1"] * A["hours"]).sum()),
                  "alerts_5pct_tickets": float(A["caught_5"].sum()), "alerts_5pct_hours": float((A["caught_5"] * A["hours"]).sum())})
    log(f"part 1 done in {time.time() - t0:.0f} s")
