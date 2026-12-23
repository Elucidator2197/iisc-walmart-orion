"""The alert simulator of direct_daily_v1.

An alert is a (PC, issue, day). It stays open 7 days (the alert day and the six after it) and is not raised again while open. The budget is a number of NEW alerts per week, the same as the weekly
Saturday list: 1% or 5% of the scorable PCs of the week's Saturday (fleet list: one issue per PC, the highest calibrated probability; a PC with an open alert is not a candidate), or the split budget
(1% of the PCs in total shared out between the issues in proportion to their training tickets, at least 0.05% each; one list per issue; a PC-issue with an open alert is not a candidate). A PC is never
offered an issue it already has a ticket open for. The daily lists spread the weekly number evenly over Monday to Sunday (cumulative rounding); the weekly list raises all of it on Saturday.
Scores: the calibrated probability of the window used. Selectors: w1, w3, w7 (the score of that window), `soonest` (the lists of the 1-, 3- and 7-day windows are merged in turn, 1 first: a PC-issue is
raised when it is within the budget of ANY window; the budget is not exceeded).
Ties between equal scores are broken by the position of the PC.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.direct_daily import eligible as EL
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as S
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

OPEN_DAYS = 7


@dataclass(frozen=True)
class Setup:
    name: str
    source: str            # family (A3r_rc, ...) or weekly set (A3r, A4)
    cadence: str           # daily | weekly
    selector: str          # w1 | w3 | w7 | soonest   (weekly: w7)
    budget: str            # 1 | 5 | split


class Store:
    """Raw scores written by score.score_all, read day by day (memory-mapped)."""

    def __init__(self, families: List[str]):
        self.chunks = [c for c in sorted(SCR.sdir().glob("chunk*"), key=lambda p: int(p.name[5:])) if (c / "done").exists()]
        self.families = families
        self.pc = [np.load(c / "pc.npy", mmap_mode="r") for c in self.chunks]
        self.ad = [np.load(c / "ad.npy", mmap_mode="r") for c in self.chunks]
        self.raw = {f: [np.load(c / f"raw_{f}.npy", mmap_mode="r") for c in self.chunks] for f in families}
        self.wrows = [np.load(c / "weekly_rows.npy") for c in self.chunks]
        self.weekly = {s: [np.load(c / f"weekly_{s}.npy", mmap_mode="r") for c in self.chunks] for s in SCR.WEEKLY_SETS}
        self.off = [np.searchsorted(a, np.arange(EL.VAL_AD0, EL.VAL_AD0 + 36)) for a in self.ad]
        self.woff = []
        for a, wr in zip(self.ad, self.wrows):
            self.woff.append(np.searchsorted(np.asarray(a)[wr], np.arange(EL.VAL_AD0, EL.VAL_AD0 + 36)))

    def day(self, j: int) -> np.ndarray:
        return np.concatenate([np.asarray(p[o[j]:o[j + 1]]) for p, o in zip(self.pc, self.off)])

    def day_raw(self, family: str, j: int) -> np.ndarray:
        return np.concatenate([np.asarray(r[o[j]:o[j + 1]]) for r, o in zip(self.raw[family], self.off)])

    def sat_pc(self, j: int) -> np.ndarray:
        return np.concatenate([np.asarray(p)[wr][o[j]:o[j + 1]] for p, wr, o in zip(self.pc, self.wrows, self.woff)])

    def sat_raw(self, s: str, j: int) -> np.ndarray:
        return np.concatenate([np.asarray(r[o[j]:o[j + 1]]) for r, o in zip(self.weekly[s], self.woff)])


class Calibrators:
    """Isotonic functions (np.interp) of the families and the weekly sets, variant 'all' or 'last4'."""

    def __init__(self, variant: str):
        self.variant = variant
        self.fam: Dict[str, Any] = {}
        self.wk: Dict[str, Any] = {}

    def family(self, f: str):
        if f not in self.fam:
            from ew.direct_daily import train as TR
            self.fam[f] = json.loads((TR.mdir(f) / "isotonic.json").read_text())[self.variant]
        return self.fam[f]

    def weekly(self, s: str):
        if s not in self.wk:
            self.wk[s] = json.loads((SCR.wdir(s) / "isotonic.json").read_text())[self.variant]
        return self.wk[s]

    @staticmethod
    def apply(fn: Optional[Dict[str, Any]], x: np.ndarray) -> np.ndarray:
        if fn is None:
            return np.full(x.shape, np.nan, dtype=np.float32)
        return np.interp(x, fn["x"], fn["y"]).astype(np.float32)

    def cal_family(self, f: str, raw: np.ndarray) -> np.ndarray:
        iso = self.family(f)
        out = np.empty_like(raw)
        for wi, w in enumerate(S.WINDOWS):
            for i in range(S.K):
                out[:, wi, i] = self.apply(iso[str(w)][str(i)], raw[:, wi, i])
        return out

    def cal_weekly(self, s: str, raw: np.ndarray) -> np.ndarray:
        iso = self.weekly(s)
        out = np.empty_like(raw)
        for i in range(S.K):
            out[:, i] = self.apply(iso[str(i)], raw[:, i])
        return out


def split_shares_pct(train_tickets: np.ndarray, total: float = 1.0, floor: float = 0.05) -> np.ndarray:
    from ew.direct.measures import split_shares
    return split_shares(train_tickets, total, floor)


def week_budgets(n_sat: np.ndarray, shares: Dict[str, Any]) -> Dict[str, np.ndarray]:
    """New alerts per week block (5 weeks): '1', '5' -> [5]; 'split' -> [5, 8]."""
    return {"1": np.rint(0.01 * n_sat).astype(int), "5": np.rint(0.05 * n_sat).astype(int), "split": np.rint(np.outer(n_sat, shares["split_pct"]) / 100.0).astype(int)}


def spread(total: np.ndarray, j_in_week: int) -> np.ndarray:
    """New alerts of day j (0..6) of the week when `total` is spread evenly (cumulative rounding)."""
    return np.rint(total * (j_in_week + 1) / 7.0).astype(int) - np.rint(total * j_in_week / 7.0).astype(int)


def top_k(key: np.ndarray, k: int) -> np.ndarray:
    """Positions of the k largest finite keys; ties at the cut go to the lowest position."""
    fin = np.isfinite(key)
    n_fin = int(fin.sum())
    k = min(k, n_fin)
    if k <= 0:
        return np.empty(0, dtype=np.int64)
    kk = np.where(fin, key, -np.inf)
    if k == n_fin:
        sel = np.flatnonzero(fin)
        return sel[np.lexsort((sel, -kk[sel]))]
    thr = np.partition(kk, len(kk) - k)[len(kk) - k]
    above = np.flatnonzero(kk > thr)
    eq = np.flatnonzero(kk == thr)[: k - len(above)]
    sel = np.concatenate([above, eq])
    return sel[np.lexsort((sel, -kk[sel]))]


def merge_soonest(lists: List[np.ndarray], k: int) -> List[Tuple[int, int]]:
    """Round robin over the ranked lists (window 1, 3, 7): [(position, list number)] of the first k distinct positions."""
    taken: set = set()
    ptr = [0] * len(lists)
    out: List[Tuple[int, int]] = []
    while len(out) < k:
        progressed = False
        for w, l in enumerate(lists):
            while ptr[w] < len(l) and int(l[ptr[w]]) in taken:
                ptr[w] += 1
            if ptr[w] < len(l):
                p = int(l[ptr[w]])
                taken.add(p)
                out.append((p, w))
                ptr[w] += 1
                progressed = True
                if len(out) >= k:
                    break
        if not progressed:
            break
    return out


def open_ticket_mask(L: pd.DataFrame, d: pd.Timestamp, pos: pd.Series, pc_idx: np.ndarray) -> np.ndarray:
    """[rows, 8] bool: the PC has a ticket of the issue open at the start of day d (not offered)."""
    o = SC.open_at_S(L, d)
    m = np.zeros((len(pc_idx), S.K), dtype=bool)
    if not len(o):
        return m
    o = o.drop_duplicates(["pc", "issue"])
    p = pos.reindex(o["pc"].to_numpy()).to_numpy()
    ok = ~np.isnan(p)
    where = pd.Series(np.arange(len(pc_idx)), index=pc_idx)
    r = where.reindex(p[ok].astype(int)).to_numpy()
    good = ~np.isnan(r)
    m[r[good].astype(int), o["issue"].to_numpy()[ok][good]] = True
    return m


def simulate(setups: List[Setup], store: Store, cal: Calibrators, L: pd.DataFrame, n_sat: np.ndarray, shares: Dict[str, Any], log=S.log) -> Dict[str, pd.DataFrame]:
    """Run all setups over the 35 validation days; returns {setup name: DataFrame(pc, issue, ad, window)} of the alerts raised."""
    u = EL.universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    n_pc = len(u)
    budgets = week_budgets(n_sat, shares)
    state_pc = {s.name: np.full(n_pc, -1, dtype=np.int16) for s in setups}
    state_pi = {s.name: np.full((n_pc, S.K), -1, dtype=np.int16) for s in setups}
    rec: Dict[str, List[pd.DataFrame]] = {s.name: [] for s in setups}
    for j, d in enumerate(SCR.VAL_DAYS):
        ad = EL.VAL_AD0 + j
        wb, jw = divmod(j, 7)
        is_sat = d.weekday() == 5
        day_pc = store.day(j)
        om = open_ticket_mask(L, d, pos, day_pc)
        cal_cache: Dict[str, np.ndarray] = {}
        for s in setups:
            if s.cadence == "weekly" and not is_sat:
                continue
            if s.cadence == "daily":
                if s.source not in cal_cache:
                    cal_cache[s.source] = cal.cal_family(s.source, store.day_raw(s.source, j))
                C = cal_cache[s.source]                                                  # [N, 3, 8]
                pcs = day_pc
                oo = om
            else:
                key_ = f"wk_{s.source}"
                if key_ not in cal_cache:
                    cal_cache[key_] = cal.cal_weekly(s.source, store.sat_raw(s.source, j))[:, None, :]      # [N, 1, 8]
                C = cal_cache[key_]
                pcs = store.sat_pc(j)
                oo = open_ticket_mask(L, d, pos, pcs)
            wins = [0, 1, 2] if s.cadence == "daily" and s.selector == "soonest" else ([S.WINDOWS.index(int(s.selector[1:]))] if s.cadence == "daily" else [0])
            if s.budget in ("1", "5"):
                a = int(spread(budgets[s.budget], jw if s.cadence == "daily" else 0)[wb]) if s.cadence == "daily" else int(budgets[s.budget][wb])
                elig = state_pc[s.name][pcs] <= ad
                lists = []
                best_issue = []
                for wi in wins:
                    sc_ = np.where(oo, -np.inf, C[:, wi, :])
                    sc_ = np.where(np.isnan(sc_), -np.inf, sc_)
                    iss = np.argmax(sc_, axis=1)
                    key = sc_[np.arange(len(pcs)), iss]
                    key = np.where(elig, key, -np.inf)
                    lists.append(top_k(key, 3 * a if len(wins) > 1 else a))
                    best_issue.append(iss)
                if len(wins) == 1:
                    chosen = [(int(p), 0) for p in lists[0][:a]]
                else:
                    chosen = merge_soonest(lists, a)
                if chosen:
                    pp = np.array([c[0] for c in chosen])
                    ww = np.array([c[1] for c in chosen])
                    iss = np.array([best_issue[w][p] for p, w in chosen])
                    g = pcs[pp]
                    state_pc[s.name][g] = ad + OPEN_DAYS
                    rec[s.name].append(pd.DataFrame({"pc": g, "issue": iss, "ad": ad, "window": [S.WINDOWS[wins[w]] if s.cadence == "daily" else 7 for w in ww]}))
            else:                                                                        # split budget: one list per issue
                for i in range(S.K):
                    a = int(spread(budgets["split"][:, i], jw)[wb]) if s.cadence == "daily" else int(budgets["split"][wb, i])
                    if a <= 0:
                        continue
                    elig = (state_pi[s.name][pcs, i] <= ad) & ~oo[:, i]
                    lists = []
                    for wi in wins:
                        key = np.where(elig & ~np.isnan(C[:, wi, i]), C[:, wi, i], -np.inf)
                        lists.append(top_k(key, 3 * a if len(wins) > 1 else a))
                    chosen = [(int(p), 0) for p in lists[0][:a]] if len(wins) == 1 else merge_soonest(lists, a)
                    if chosen:
                        pp = np.array([c[0] for c in chosen])
                        ww = np.array([c[1] for c in chosen])
                        g = pcs[pp]
                        state_pi[s.name][g, i] = ad + OPEN_DAYS
                        rec[s.name].append(pd.DataFrame({"pc": g, "issue": i, "ad": ad, "window": [S.WINDOWS[wins[w]] if s.cadence == "daily" else 7 for w in ww]}))
        if j % 7 == 6:
            log(f"alert simulation: week {wb + 1} of 5 done ({len(setups)} setups)")
    return {k: (pd.concat(v, ignore_index=True) if v else pd.DataFrame({"pc": [], "issue": [], "ad": [], "window": []})) for k, v in rec.items()}
