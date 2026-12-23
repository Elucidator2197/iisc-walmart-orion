"""Measures of the direct architecture on the validation Saturdays W32-W36 (never the test or live weeks). The building blocks are those of contest issue_b2 (ew.frame_v3b.measures: the same
tickets, hours, ranks, PC-resampling intervals), so the numbers compare with the issue_b2 report.

Hours = resolved minus opened, summed over tickets, no cap; a ticket without a resolved time is a ticket with no hours. Intervals: 1,000 resamples of PCs (paired for differences). An issue the PC
already has open at the alert day is never offered. Scores are the isotonic-calibrated probabilities (calibrated on out-of-fold training predictions, weighted to the whole-fleet rate).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew.frame_v3b import measures as MS
from ew.frame_v3b import run as RN
from ew.frame_v3b import settings as ST

SCOPES = ["all tickets", "without the 15 bulk-closed Freezing tickets"]
SHARES_FLEET = [0.1, 0.5, 1.0, 2.0, 5.0]
SHARES_ISSUE = [0.5, 1.0, 5.0]
SPLIT_TOTAL, SPLIT_FLOOR = 1.0, 0.05


def world(gap: int = 1) -> RN.World:
    return RN.World(gap)


# ------------------------------------------------------------------------------------------------ hits and rules
def hits_of(w: RN.World, cal: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    return MS.hits(w.ctx, MS.rank_rows(cal, w.open_v))


def rules(w: RN.World) -> Dict[str, np.ndarray]:
    return MS.rule_scores(w.ctx, w.L)


def rule_hits(w: RN.World) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    return {n: MS.hits(w.ctx, MS.rank_rows(S, w.open_v)) for n, S in rules(w).items()}


# ------------------------------------------------------------------------------------------------ Table 1: named correctly
def table1(w: RN.World, name: str, h3: np.ndarray, h1: np.ndarray, meta: Dict[str, Any]) -> pd.DataFrame:
    rows: List[Dict[str, Any]] = []
    for scope in SCOPES:
        rows += MS.table2_method(w.ctx, name, h3, h1, scope, meta)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ Table 2: paired differences
def table2(w: RN.World, name_a: str, name_b: str, ha: Tuple[np.ndarray, np.ndarray], hb: Tuple[np.ndarray, np.ndarray]) -> pd.DataFrame:
    rows = []
    for scope in SCOPES:
        for r in MS.paired_difference(w.ctx, ha, hb, scope):
            rows.append({"contrast": f"{name_a} minus {name_b}", **r})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ early warning
def fleet_flag(w: RN.World, name: str, cal: np.ndarray, meta: Dict[str, Any], shares: Sequence[float] = SHARES_FLEET, rankings=("probability", "value")) -> pd.DataFrame:
    """The fleet flag each Saturday at `shares` per cent of the eligible PCs: one issue per PC (the highest score, or probability x mean training hours), tickets and hours caught."""
    rows = []
    for rk in rankings:
        key, named = MS.flag_choice(w.ctx, cal, w.mean_hours if rk == "value" else None)
        for sh in shares:
            rows.append(MS.m1_row(w.ctx, name, key, named, sh, {**meta, "ranking": rk}))
    return pd.DataFrame(rows)


def fleet_flag_rules(w: RN.World, shares: Sequence[float] = SHARES_FLEET) -> pd.DataFrame:
    ctx = w.ctx
    R = rules(w)
    pa = np.zeros(ctx.k)
    pa[w.order[0]] = 1.0
    B = MS.SG.mask_open(R["rule b (own last 3)"], w.open_v)
    kb, jb = B.max(1), B.argmax(1)
    kb = np.where(kb >= 900, kb, -np.inf)
    rows = []
    for sh in shares:
        rows.append(MS.m1_row(ctx, "rule b (own last 3)", kb, jb, sh, {"arm": "rule", "ranking": "recency"}))
        rows.append(MS.m1_expect(ctx, "rule a (training top 3): random PCs name the first issue", pa, sh, {"arm": "rule", "ranking": "expected"}))
        rows.append(MS.m1_expect(ctx, "rule c (random 3): random PCs, random issue", np.full(ctx.k, 1.0 / ctx.k), sh, {"arm": "rule", "ranking": "expected"}))
    return pd.DataFrame(rows)


def watchlists(w: RN.World, name: str, cal: np.ndarray, meta: Dict[str, Any], shares: Sequence[float] = SHARES_ISSUE) -> pd.DataFrame:
    """Per-issue watchlists: for each issue the top `share` per cent of the eligible PCs by that issue's score (PCs with the issue open left out); tickets and hours of the issue on those PCs."""
    rows = []
    for i in range(w.ctx.k):
        key = np.where(np.isnan(cal[:, i]), -np.inf, cal[:, i])
        for sh in shares:
            rows.append(MS.watchlist_row(w.ctx, name, i, key, sh, meta))
    return pd.DataFrame(rows)


def watchlists_rules(w: RN.World, shares: Sequence[float] = SHARES_ISSUE) -> pd.DataFrame:
    ctx = w.ctx
    R = rules(w)
    top3 = set(w.order[:3])
    rows = []
    for i in range(ctx.k):
        Bi = np.where(R["rule b (own last 3)"][:, i] >= 900, R["rule b (own last 3)"][:, i], -np.inf)
        for sh in shares:
            rows.append(MS.watchlist_row(ctx, "rule b (own last 3)", i, Bi, sh, {"arm": "rule"}))
            a = MS.watchlist_row(ctx, "rule a (training top 3)", i, np.zeros(len(ctx.rows)), sh, {"arm": "rule"}, random_expect=True)
            if i not in top3:
                a["tickets_caught"], a["hours_caught"], a["share_of_tickets"], a["share_of_hours"] = 0.0, 0.0, 0.0, 0.0
            rows.append(a)
            rows.append(MS.watchlist_row(ctx, "rule c (random 3)", i, np.zeros(len(ctx.rows)), sh, {"arm": "rule"}, random_expect=True))
    return pd.DataFrame(rows)


def split_shares(train_tickets: np.ndarray, total: float = SPLIT_TOTAL, floor: float = SPLIT_FLOOR) -> np.ndarray:
    """Shares of the PCs per issue: `total` per cent shared out in proportion to the training tickets of each issue, at least `floor` per cent each (the floor is paid first, the rest goes to the
    others in proportion; repeated until no share is under the floor)."""
    n = np.asarray(train_tickets, float)
    free = np.ones(len(n), bool)
    share = np.zeros(len(n))
    budget = total
    while True:
        share[free] = budget * n[free] / n[free].sum()
        low = free & (share < floor)
        if not low.any():
            break
        share[low] = floor
        free &= ~low
        budget = total - share[~free].sum()
        if not free.any():
            break
    return share


def split_budget(w: RN.World, name: str, cal: np.ndarray, train_tickets: np.ndarray, meta: Dict[str, Any], total: float = SPLIT_TOTAL, floor: float = SPLIT_FLOOR) -> Tuple[Dict[str, Any], pd.DataFrame]:
    """A split budget: `total` per cent of the PCs in all, each issue gets its own watchlist of the share from `split_shares`. A ticket is caught when its PC is on the watchlist of one of the ticket's
    issues. Returns the total row and the per-issue rows."""
    ctx = w.ctx
    sh = split_shares(train_tickets, total, floor)
    Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    fr = np.zeros((len(ctx.rows), ctx.k))
    per = []
    for i in range(ctx.k):
        key = np.where(np.isnan(cal[:, i]), -np.inf, np.where(ctx.open_m[:, i], -np.inf, cal[:, i]))
        fr[:, i] = MS.flagged_fraction(ctx, key, float(sh[i]))
        m_i = ctx.flags[:, i] & ctx.has_row
        c = m_i * fr[r, i]
        per.append({"method": name, "issue": ST.targets()[i], "share_of_pcs_pct": float(sh[i]), "training_tickets": float(train_tickets[i]), "tickets": float(m_i.sum()), "tickets_caught_on_own_list": float(c.sum()),
                    "hours": float(Hh[m_i].sum()), "hours_caught_on_own_list": float((c * Hh).sum()), **meta})
    caught = ctx.has_row * (ctx.flags * fr[r]).max(1)
    wt = ctx.rows["weight"].to_numpy(float)
    union = float((fr.max(1) * wt).sum())
    n_t, h_t = float(ctx.has_row.sum()), float(Hh[ctx.has_row].sum())
    B = MS.resample(ctx, np.column_stack([caught, caught * Hh]))
    rand_t = total / 100.0 * float((ctx.flags[ctx.has_row].sum(1) / ctx.k).sum())
    row = {"method": name, "budget_pct_total": total, "floor_pct": floor, "pcs_on_a_list": union, "sum_of_list_sizes": float((fr * wt[:, None]).sum()),
           "tickets_caught": float(caught.sum()), "tickets_scorable": n_t, "share_of_tickets": float(caught.sum() / n_t), "tickets_caught_lo": float(np.percentile(B[:, 0], 2.5)), "tickets_caught_hi": float(np.percentile(B[:, 0], 97.5)),
           "hours_caught": float((caught * Hh).sum()), "hours_total": h_t, "share_of_hours": float((caught * Hh).sum() / h_t), "hours_caught_lo": float(np.percentile(B[:, 1], 2.5)), "hours_caught_hi": float(np.percentile(B[:, 1], 97.5)),
           "lift_tickets": float(caught.sum() / rand_t) if rand_t else np.nan, "median_warning_days": MS.warning_days(ctx, caught), **meta}
    return row, pd.DataFrame(per)


# ------------------------------------------------------------------------------------------------ ROC-AUC, average precision, Brier
def boot_multiplicities(w: RN.World) -> Tuple[np.ndarray, np.ndarray]:
    codes, uniq = pd.factorize(w.rows_v["pc_key"])
    rng = np.random.RandomState(int(ST.fv()["reference_seed"]))
    return rng.poisson(1.0, size=(w.ctx.nboot, len(uniq))).astype(np.float32), codes


def roc_ap(w: RN.World, name: str, raw: np.ndarray, meta: Dict[str, Any], mult: Optional[np.ndarray] = None, codes: Optional[np.ndarray] = None) -> pd.DataFrame:
    if mult is None:
        mult, codes = boot_multiplicities(w)
    return pd.DataFrame(MS.m4_rows(w.rows_v, raw, name, mult, codes, meta))


def brier(w: RN.World, name: str, cal: np.ndarray, meta: Dict[str, Any]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    rel, bri = MS.reliability(w.rows_v, cal, name, meta)
    return pd.DataFrame(rel), pd.DataFrame(bri)


# ------------------------------------------------------------------------------------------------ headline numbers of a run (no intervals)
def headline(w: RN.World, raw: np.ndarray, cal: np.ndarray) -> Dict[str, Any]:
    ctx = w.ctx
    h3, h1 = hits_of(w, cal)
    Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    sc = ctx.has_row
    out: Dict[str, Any] = {"scorable_tickets": int(sc.sum()), "scorable_hours": float(Hh[sc].sum()), "top3_tickets": int(h3.sum()), "top3_hours": float(Hh[h3].sum()),
                           "top1_tickets": int(h1.sum()), "top1_hours": float(Hh[h1].sum()), "right_fix_top3": None, "right_fix_top1": None}
    key, named = MS.flag_choice(ctx, cal, None)
    for sh in (1.0, 5.0):
        r = MS.m1_row(ctx, "x", key, named, sh, {})
        tag = f"{int(sh)}pct"
        out[f"alerts_{tag}_tickets"], out[f"alerts_{tag}_hours"] = float(r["tickets_caught"]), float(r["hours_caught"])
        if sh == 1.0:
            out["median_days_warning_1pct"] = r["median_warning_days"]
    per_issue, aucs, aps, brs, brf = [], [], [], [], []
    wt = w.rows_v["weight"].to_numpy(float)
    for i in range(ctx.k):
        y = w.rows_v[f"t{i}"].to_numpy(float)
        ok = ~np.isnan(raw[:, i])
        rec = {"issue": ST.targets()[i], "roc_auc": np.nan, "average_precision": np.nan, "brier_calibrated": np.nan, "brier_fleet_rate": np.nan, "positive_rows": int(y.sum())}
        if ok.sum():
            a, p = MS.auc_ap(y[ok], wt[ok], MS.prep_scores(raw[ok, i]))
            pc, yy, ww = cal[ok, i], y[ok], wt[ok]
            rec.update(roc_auc=a, average_precision=p, brier_calibrated=float((ww * (pc - yy) ** 2).sum() / ww.sum()), brier_fleet_rate=float((ww * (ww.dot(yy) / ww.sum() - yy) ** 2).sum() / ww.sum()))
            aucs.append(a), aps.append(p), brs.append(rec["brier_calibrated"]), brf.append(rec["brier_fleet_rate"])
        per_issue.append(rec)
    out.update(roc_auc_mean=float(np.nanmean(aucs)), average_precision_mean=float(np.nanmean(aps)), brier_mean=float(np.mean(brs)), brier_fleet_rate_mean=float(np.mean(brf)), per_issue=per_issue)
    return out
