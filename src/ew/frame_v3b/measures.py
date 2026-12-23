"""Measures of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits) on the validation Saturdays W32-W36 (never the test or live weeks).

Everything here works on a `Ctx`: the validation rows (cases and matched healthy rows with their weights), the tickets of the 8 issues in the windows [S, S+7) with hours, the row each ticket
lands on, the issues each row has open at S (never offered), the number of eligible PCs of each Saturday, and the ranking methods' score matrices [rows, 8].
Hours = resolved minus opened, summed over tickets, no cap; a ticket with no resolved time is a ticket with no hours. Intervals: PCs are resampled 1,000 times (Poisson(1) multiplicity per PC,
seed 7); for differences between two methods the same resamples are used (paired). Medians have no interval.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.frame_v3b import scoring as SG
from ew.frame_v3b import settings as ST

OVER7 = 168.0
SHARES_M1 = [0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0]
SHARES_M2 = [0.1, 0.5, 1.0, 5.0]


class Ctx:
    """The validation world of one gap."""

    def __init__(self, rows: pd.DataFrame, t: pd.DataFrame, row_of: np.ndarray, open_m: np.ndarray, eligible: pd.DataFrame, bulk: set, follow: np.ndarray, order: List[int]):
        self.rows, self.t, self.row_of, self.open_m, self.eligible = rows.reset_index(drop=True), t.reset_index(drop=True), row_of, open_m, eligible
        self.k = len(ST.targets())
        self.flags = t[[f"t{i}" for i in range(self.k)]].to_numpy(bool)
        self.H = t["res_hours"].to_numpy(float)
        self.prim = t["prim"].to_numpy(int)
        self.has_row = row_of >= 0
        self.bulk = t["tk"].isin(bulk).to_numpy()
        self.follow = follow
        self.order = order
        self.pc_codes, self.pc_index = pd.factorize(t["pc"])
        self.n_pc = len(self.pc_index)
        self.nboot = int(ST.fv()["bootstrap_resamples"])
        rng = np.random.RandomState(int(ST.fv()["reference_seed"]))
        self.W = rng.poisson(1.0, size=(self.nboot, self.n_pc)).astype(np.float64)          # multiplicity of each PC in each resample
        sat = pd.to_datetime(self.rows["ref_day"])
        self.sats = sorted(sat.unique())
        n_s = eligible.groupby("ref_day").size()
        self.n_elig = {pd.Timestamp(s): int(n_s.get(pd.Timestamp(s), 0)) for s in self.sats}


def hours_stats(H: np.ndarray, m: np.ndarray) -> Dict[str, float]:
    """Tickets of mask m, those without hours, total hours, median hours per ticket, and the tickets open over 7 days with their hours."""
    hh = H[m]
    ok = ~np.isnan(hh)
    x = hh[ok]
    o = x > OVER7
    return {"tickets": int(m.sum()), "no_time": int((~ok).sum()), "hours": float(x.sum()), "median_h": float(np.median(x)) if len(x) else np.nan, "over7_n": int(o.sum()), "over7_hours": float(x[o].sum())}


# ------------------------------------------------------------------------------------------------ ranks for tickets
def rank_rows(S: np.ndarray, open_m: np.ndarray) -> np.ndarray:
    """Ranks [rows, 8] of a score matrix with the issues the PC has open at S removed (they get the last ranks)."""
    return SG.ranks_of(SG.mask_open(S, open_m))


def hits(ctx: Ctx, R: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """(top 3, top 1) hit per ticket: one of the ticket's issues is among the 3 highest / the first choice of its row; tickets with no row are not hits."""
    r = R[np.where(ctx.has_row, ctx.row_of, 0)]
    h3 = ((ctx.flags & (r < 3)).any(1)) & ctx.has_row
    h1 = ((ctx.flags & (r == 0)).any(1)) & ctx.has_row
    return h3, h1


# ------------------------------------------------------------------------------------------------ rules a, b, c
def rule_scores(ctx: Ctx, L: pd.DataFrame) -> Dict[str, np.ndarray]:
    """Score matrices [rows, 8] of the reference rules. a: the training order for every PC. b (own last 3): the issues of the PC's own earlier tickets, most recent first (distinct), then
    the training order. c: 3 random issues per row (seed 7). The issues open at S are removed afterwards by the mask, so each rule names the next one."""
    k = ctx.k
    rows = ctx.rows
    pos_a = np.empty(k)
    for n, i in enumerate(ctx.order):
        pos_a[i] = n
    A = np.tile(8.0 - pos_a, (len(rows), 1))
    B = A.copy()
    for S, idx in rows.groupby("ref_day").groups.items():
        idx = np.asarray(idx)
        before = L[L["opened"] < pd.Timestamp(S)]
        before = before[before["pc"].isin(set(rows.loc[idx, "pc_key"]))]
        if before.empty:
            continue
        before = before.sort_values("opened", ascending=False)
        key = pd.Series(idx, index=rows.loc[idx, "pc_key"].to_numpy())
        key = key[~key.index.duplicated()]
        seen: Dict[Tuple[str, int], int] = {}
        per_pc: Dict[str, int] = {}
        for pc, issue in zip(before["pc"], before["issue"]):
            if (pc, issue) in seen:
                continue
            n = per_pc.get(pc, 0)
            per_pc[pc] = n + 1
            seen[(pc, issue)] = n
            r = key.get(pc)
            if r is not None:
                B[r, issue] = 1000.0 - n
    rng = np.random.RandomState(int(ST.fv()["reference_seed"]))
    C = rng.rand(len(rows), k)
    return {"rule a (training top 3)": A, "rule b (own last 3)": B, "rule c (random 3)": C}


# ------------------------------------------------------------------------------------------------ Table 2 and 3 cells
def cell_matrix(ctx: Ctx, hit3: np.ndarray, hit1: np.ndarray, scope_mask: np.ndarray) -> Tuple[np.ndarray, List[Tuple[str, str, str]]]:
    """Columns of per-ticket values for one method: for each issue group (TOTAL, then each issue by first issue in training order) and each ticket group (scorable, top3, top1): the ticket count
    and the hours. Returns (matrix [tickets, cells], labels [(issue, group, measure)])."""
    cols, labels = [], []
    Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    for gname, gmask in (("scorable", ctx.has_row & scope_mask), ("top3", hit3 & scope_mask), ("top1", hit1 & scope_mask)):
        for i in [-1] + list(range(ctx.k)):
            m = gmask & (ctx.prim == i if i >= 0 else True)
            cols += [m.astype(float), m * Hh]
            labels += [(ST.targets()[i] if i >= 0 else "TOTAL", gname, "tickets"), (ST.targets()[i] if i >= 0 else "TOTAL", gname, "hours")]
    return np.column_stack(cols), labels


def resample(ctx: Ctx, V: np.ndarray) -> np.ndarray:
    """[resamples, cells] sums of the cells with every PC repeated as often as drawn."""
    per_pc = np.zeros((ctx.n_pc, V.shape[1]))
    np.add.at(per_pc, ctx.pc_codes, V)
    return ctx.W @ per_pc


def table2_method(ctx: Ctx, name: str, hit3: np.ndarray, hit1: np.ndarray, scope: str, extra: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Table 2 rows of one method: per issue and total: scorable / top-3 / top-1 groups with tickets, hours, share of the scorable hours, median hours per ticket, tickets open over 7 days and
    their hours, and 95% intervals (tickets, hours and share of hours)."""
    scope_mask = ~ctx.bulk if scope == "without the 15 bulk-closed Freezing tickets" else np.ones(len(ctx.t), bool)
    V, labels = cell_matrix(ctx, hit3, hit1, scope_mask)
    B = resample(ctx, V)
    lo, hi = np.percentile(B, 2.5, axis=0), np.percentile(B, 97.5, axis=0)
    idx = {l: j for j, l in enumerate(labels)}
    out = []
    for i in [-1] + list(range(ctx.k)):
        issue = ST.targets()[i] if i >= 0 else "TOTAL"
        base = ctx.prim == i if i >= 0 else np.ones(len(ctx.t), bool)
        sc = ctx.has_row & scope_mask & base
        s_sc = hours_stats(ctx.H, sc)
        for gname, g in (("scorable", sc), ("top3", sc & hit3), ("top1", sc & hit1)):
            s = hours_stats(ctx.H, g)
            jt, jh = idx[(issue, gname, "tickets")], idx[(issue, gname, "hours")]
            js, jsh = idx[(issue, "scorable", "hours")], idx[(issue, gname, "hours")]
            with np.errstate(all="ignore"):
                share = s["hours"] / s_sc["hours"] if s_sc["hours"] else np.nan
                bs = B[:, jsh] / B[:, js]
            out.append({"method": name, "scope": scope, "issue": issue, "group": gname, "tickets": s["tickets"], "tickets_lo": lo[jt], "tickets_hi": hi[jt], "no_time": s["no_time"],
                        "hours": s["hours"], "hours_lo": lo[jh], "hours_hi": hi[jh], "share_of_scorable_hours": share, "share_lo": float(np.nanpercentile(bs, 2.5)), "share_hi": float(np.nanpercentile(bs, 97.5)),
                        "median_h": s["median_h"], "over7_n": s["over7_n"], "over7_hours": s["over7_hours"], **extra})
    return out


def paired_difference(ctx: Ctx, a: Tuple[np.ndarray, np.ndarray], b: Tuple[np.ndarray, np.ndarray], scope: str) -> List[Dict[str, Any]]:
    """Table 3 rows: tickets and hours named correctly (top 3 and top 1) of method a minus method b, per issue and total, with paired 95% intervals."""
    scope_mask = ~ctx.bulk if scope == "without the 15 bulk-closed Freezing tickets" else np.ones(len(ctx.t), bool)
    Va, labels = cell_matrix(ctx, a[0], a[1], scope_mask)
    Vb, _ = cell_matrix(ctx, b[0], b[1], scope_mask)
    D = Va - Vb
    Bd = resample(ctx, D)
    pt = D.sum(0)
    lo, hi = np.percentile(Bd, 2.5, axis=0), np.percentile(Bd, 97.5, axis=0)
    out = []
    for j, (issue, g, m) in enumerate(labels):
        if g == "scorable":
            continue
        out.append({"issue": issue, "group": g, "measure": m, "a_minus_b": pt[j], "lo": lo[j], "hi": hi[j], "scope": scope})
    return out


# ------------------------------------------------------------------------------------------------ M1: fleet flag curve
def flag_choice(ctx: Ctx, S: np.ndarray, value_w: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Per row: the highest score among the issues not open, and that issue. With `value_w` (mean hours of each issue in training) the score is probability x hours."""
    M = SG.mask_open(S, ctx.open_m)
    if value_w is not None:
        M = np.where(np.isfinite(M), M * value_w[None, :], M)
    j = np.argmax(M, axis=1)
    return M[np.arange(len(M)), j], j


def flagged_fraction(ctx: Ctx, key: np.ndarray, share_pct: float) -> np.ndarray:
    """Fraction of each row flagged (1, 0 or a part for the last row): per Saturday the rows with the highest `key` are flagged until their weights reach share% of that Saturday's eligible PCs."""
    f = np.zeros(len(ctx.rows))
    w = ctx.rows["weight"].to_numpy(float)
    sat = pd.to_datetime(ctx.rows["ref_day"]).to_numpy()
    for S, n in ctx.n_elig.items():
        idx = np.flatnonzero(sat == np.datetime64(S))
        if not len(idx):
            continue
        order = idx[np.argsort(-key[idx], kind="mergesort")]
        order = order[np.isfinite(key[order])]                                  # a row with no usable key (rule b: no history) is never flagged
        if not len(order):
            continue
        budget = share_pct / 100.0 * n
        cum = np.cumsum(w[order])
        full = cum <= budget
        f[order[full]] = 1.0
        nxt = np.flatnonzero(~full)
        if len(nxt):
            j = nxt[0]
            prev = cum[j - 1] if j > 0 else 0.0
            f[order[j]] = max(0.0, min(1.0, (budget - prev) / w[order[j]]))
    return f


def m1_row(ctx: Ctx, name: str, key: np.ndarray, named: np.ndarray, share_pct: float, extra: Dict[str, Any]) -> Dict[str, Any]:
    """One line of the fleet flag curve: PCs flagged, tickets caught (the named issue is one of the ticket's issues), share, hours, lift over random PCs naming a random issue."""
    f = flagged_fraction(ctx, key, share_pct)
    w = ctx.rows["weight"].to_numpy(float)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    caught = ctx.has_row * f[r] * ctx.flags[np.arange(len(ctx.t)), named[r]]
    Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    sc = ctx.has_row
    n_t, h_t = float(sc.sum()), float(Hh[sc].sum())
    rand_t = share_pct / 100.0 * float((ctx.flags[sc].sum(1) / ctx.k).sum())
    rand_h = share_pct / 100.0 * float((Hh[sc] * ctx.flags[sc].sum(1) / ctx.k).sum())
    B = resample(ctx, np.column_stack([caught, caught * Hh]))
    new, fol = ~ctx.follow, ctx.follow
    return {"method": name, "flag_share_pct": share_pct, "pcs_flagged": float((f * w).sum()), "tickets_caught": float(caught.sum()), "tickets_scorable": n_t, "share_of_tickets": caught.sum() / n_t if n_t else np.nan,
            "tickets_caught_lo": float(np.percentile(B[:, 0], 2.5)), "tickets_caught_hi": float(np.percentile(B[:, 0], 97.5)), "hours_caught": float((caught * Hh).sum()), "hours_total": h_t,
            "hours_caught_lo": float(np.percentile(B[:, 1], 2.5)), "hours_caught_hi": float(np.percentile(B[:, 1], 97.5)), "share_of_hours": (caught * Hh).sum() / h_t if h_t else np.nan,
            "lift_tickets": caught.sum() / rand_t if rand_t else np.nan, "lift_hours": (caught * Hh).sum() / rand_h if rand_h else np.nan,
            "caught_new": float(caught[new].sum()), "tickets_new": float((new & sc).sum()), "caught_followup": float(caught[fol].sum()), "tickets_followup": float((fol & sc).sum()),
            "median_warning_days": warning_days(ctx, caught), **extra}


def warning_days(ctx: Ctx, caught: np.ndarray) -> float:
    """Median days from the alert Saturday to the opening of the caught tickets."""
    d = (ctx.t["opened"] - ctx.t["sat"]).dt.total_seconds().to_numpy() / 86400
    m = caught > 0
    return float(np.median(d[m])) if m.any() else np.nan


# ------------------------------------------------------------------------------------------------ M2 / M3: watchlists per issue
def watchlist_row(ctx: Ctx, name: str, issue_i: int, key: np.ndarray, share_pct: float, extra: Dict[str, Any], random_expect: bool = False) -> Dict[str, Any]:
    """Share of the issue's scorable tickets and hours on the PCs of the issue's watchlist (top share% of the eligible PCs by `key`, PCs with the issue open left out)."""
    m_i = ctx.flags[:, issue_i] & ctx.has_row
    Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    n_i, h_i = float(m_i.sum()), float(Hh[m_i].sum())
    if random_expect:
        c_t, c_h, f_w = share_pct / 100.0 * n_i, share_pct / 100.0 * h_i, np.nan
    else:
        kk = np.where(ctx.open_m[:, issue_i], -np.inf, key)
        f = flagged_fraction(ctx, kk, share_pct)
        r = np.where(ctx.has_row, ctx.row_of, 0)
        caught = m_i * f[r]
        c_t, c_h = float(caught.sum()), float((caught * Hh).sum())
        f_w = float((f * ctx.rows["weight"].to_numpy(float)).sum())
    return {"method": name, "issue": ST.targets()[issue_i], "flag_share_pct": share_pct, "pcs_flagged": f_w, "tickets": n_i, "tickets_caught": c_t, "share_of_tickets": c_t / n_i if n_i else np.nan,
            "hours": h_i, "hours_caught": c_h, "share_of_hours": c_h / h_i if h_i else np.nan, "flag_under_30_tickets": bool(n_i < ST.fv()["min_positives"]), **extra}


# ------------------------------------------------------------------------------------------------ M4: ROC-AUC and average precision with PC resampling
def prep_scores(s: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Order (ascending, stable) and tie-group ids of a score vector: computed once, the 1,000 resamples only change the weights."""
    order = np.argsort(s, kind="mergesort")
    s_ = s[order]
    new = np.r_[True, s_[1:] != s_[:-1]]
    return order, np.cumsum(new) - 1


def auc_ap(y: np.ndarray, w: np.ndarray, prep: Tuple[np.ndarray, np.ndarray], mult: Optional[np.ndarray] = None) -> Tuple[float, float]:
    """Weighted ROC-AUC (ties count half) and average precision (descending thresholds, ties together); `mult` multiplies the weights (a PC resample)."""
    order, gid = prep
    ww = (w if mult is None else w * mult)[order]
    y_ = y[order]
    wp = np.bincount(gid, weights=ww * y_)
    wn = np.bincount(gid, weights=ww * (1 - y_))
    P, N = wp.sum(), wn.sum()
    if P <= 0 or N <= 0:
        return np.nan, np.nan
    neg_below = np.cumsum(wn) - wn
    auc = float((wp * (neg_below + 0.5 * wn)).sum() / (P * N))
    tp, fp = np.cumsum(wp[::-1]), np.cumsum(wn[::-1])
    ap = float((wp[::-1] * tp / np.maximum(tp + fp, 1e-300)).sum() / P)
    return auc, ap


def m4_rows(rows: pd.DataFrame, S: np.ndarray, name: str, boot_mult: np.ndarray, pc_codes_rows: np.ndarray, extra: Dict[str, Any]) -> List[Dict[str, Any]]:
    """ROC-AUC and average precision per issue on the validation rows (weighted by the frame weights), with 95% intervals from the PC resamples `boot_mult` [resamples, PCs of the rows]."""
    out = []
    w = rows["weight"].to_numpy(float)
    for i, issue in enumerate(ST.targets()):
        y = rows[f"t{i}"].to_numpy(float)
        ok = ~np.isnan(S[:, i])
        yy, ww, pr = y[ok], w[ok], prep_scores(S[ok, i])
        a, p = auc_ap(yy, ww, pr)
        codes = pc_codes_rows[ok]
        ba, bp = [], []
        for b in range(boot_mult.shape[0]):
            x, z = auc_ap(yy, ww, pr, boot_mult[b][codes])
            ba.append(x)
            bp.append(z)
        out.append({"method": name, "issue": issue, "roc_auc": a, "roc_auc_lo": float(np.nanpercentile(ba, 2.5)), "roc_auc_hi": float(np.nanpercentile(ba, 97.5)),
                    "average_precision": p, "ap_lo": float(np.nanpercentile(bp, 2.5)), "ap_hi": float(np.nanpercentile(bp, 97.5)), "positive_rows": int(y.sum()), **extra})
    return out


# ------------------------------------------------------------------------------------------------ calibration tables
def reliability(rows: pd.DataFrame, P: np.ndarray, name: str, extra: Dict[str, Any], bins: int = 10) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(10-bin reliability rows, Brier rows) per issue on the validation rows: bins are weighted deciles of the predicted probability; the Brier score is weighted."""
    w = rows["weight"].to_numpy(float)
    rel, bri = [], []
    for i, issue in enumerate(ST.targets()):
        y = rows[f"t{i}"].to_numpy(float)
        p = P[:, i]
        ok = ~np.isnan(p)
        yy, pp, ww = y[ok], p[ok], w[ok]
        bri.append({"method": name, "issue": issue, "brier": float((ww * (pp - yy) ** 2).sum() / ww.sum()), "brier_of_the_fleet_rate": float((ww * (ww.dot(yy) / ww.sum() - yy) ** 2).sum() / ww.sum()),
                    "mean_predicted": float(ww.dot(pp) / ww.sum()), "observed_rate": float(ww.dot(yy) / ww.sum()), **extra})
        order = np.argsort(pp, kind="mergesort")
        cw = np.cumsum(ww[order]) / ww.sum()
        b = np.minimum((cw * bins).astype(int), bins - 1)
        for k in range(bins):
            sel = order[b == k]
            if not len(sel):
                continue
            rel.append({"method": name, "issue": issue, "bin": k + 1, "rows": int(len(sel)), "weight": float(ww[sel].sum()), "mean_predicted": float(ww[sel].dot(pp[sel]) / ww[sel].sum()),
                        "observed_rate": float(ww[sel].dot(yy[sel]) / ww[sel].sum()), **extra})
    return rel, bri


def m1_expect(ctx: Ctx, name: str, p_issue: np.ndarray, share_pct: float, extra: Dict[str, Any]) -> Dict[str, Any]:
    """Expected value of random PCs that all name the issues with probabilities `p_issue` (rule a: the first issue of the training order; rule c: every issue 1/8): flag share x tickets x P(the named issue is the ticket's)."""
    Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    sc = ctx.has_row
    q = (ctx.flags * p_issue[None, :]).sum(1)
    n_t, h_t = float(sc.sum()), float(Hh[sc].sum())
    c_t, c_h = share_pct / 100.0 * float(q[sc].sum()), share_pct / 100.0 * float((q * Hh)[sc].sum())
    rand_t = share_pct / 100.0 * float((ctx.flags[sc].sum(1) / ctx.k).sum())
    rand_h = share_pct / 100.0 * float((Hh[sc] * ctx.flags[sc].sum(1) / ctx.k).sum())
    return {"method": name, "flag_share_pct": share_pct, "pcs_flagged": share_pct / 100.0 * float(sum(ctx.n_elig.values())), "tickets_caught": c_t, "tickets_scorable": n_t, "share_of_tickets": c_t / n_t if n_t else np.nan,
            "hours_caught": c_h, "hours_total": h_t, "share_of_hours": c_h / h_t if h_t else np.nan, "lift_tickets": c_t / rand_t if rand_t else np.nan, "lift_hours": c_h / rand_h if rand_h else np.nan, **extra}
