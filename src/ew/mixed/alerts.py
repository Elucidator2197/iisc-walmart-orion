"""Alert simulation of mixed_v1: the Saturday list of a fusion model, the daily event triggers of the family scores, and both within one budget.

Rules (those of direct_daily_v1): an alert is a (PC, issue, day); it stays open 7 days (the day and the six after); a PC with an open alert gets no new alert (fleet list: one issue per PC); a PC
is never offered an issue it already has a ticket open for. Budget = new alerts per ISO week: 1% or 5% of the scorable PCs of the week's Saturday. The Saturday list raises its alerts on the
Saturday; a trigger is raised on the day a family score passes the threshold of its family, and counts against the same budget, capped at the share given to triggers (20%) in each week; when the
cap binds the triggers with the highest percentile (against the training distribution of their family) are raised first within the day, and nothing after the cap is reached. Ties between equal
list scores are broken by the position of the PC. Nothing here reads a test or live week.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from numba import njit

from ew.direct_daily import alerts as DA
from ew.direct_daily import eligible as EL
from ew.mixed import settings as S

OPEN_DAYS = DA.OPEN_DAYS
TRIGGER_SHARE = 0.2
VAL_J = list(range(35))


@njit(cache=True)
def weekly_new_alerts(F, theta, n_weeks):
    """New alerts per 7-day block when a family score above theta raises an alert that stays open 7 days: F [PC, days] (NaN = no score)."""
    cnt = np.zeros(n_weeks)
    for i in range(F.shape[0]):
        free = 0
        for d in range(F.shape[1]):
            if d >= free and F[i, d] > theta:
                cnt[d // 7] += 1
                free = d + OPEN_DAYS
    return cnt


class SatSource:
    """Calibrated scores of a Saturday list: per validation Saturday the universe positions of the scorable PCs and their probabilities [n, 8]."""

    def __init__(self, name: str, pcs: List[np.ndarray], cal: List[np.ndarray]):
        self.name, self.pcs, self.cal = name, pcs, cal

    @classmethod
    def from_parquet(cls, name: str, path, columns: str = "cal") -> "SatSource":
        d = pd.read_parquet(path)
        pcs, cal = [], []
        for ad in sorted(d["ad"].unique()):
            x = d[d["ad"] == ad]
            pcs.append(x["pos"].to_numpy(np.int64))
            cal.append(x[[f"{columns}_{i}" for i in range(S.K)]].to_numpy(np.float32))
        return cls(name, pcs, cal)

    @classmethod
    def from_recommended(cls, name: str, path) -> "SatSource":
        d = pd.read_parquet(path)
        u = EL.universe()
        pos = pd.Series(np.arange(len(u)), index=u)
        d["pos"] = pos.reindex(d["pc_key"].to_numpy()).to_numpy()
        pcs, cal = [], []
        for day in sorted(d["day"].unique()):
            x = d[d["day"] == day]
            pcs.append(x["pos"].to_numpy(np.int64))
            cal.append(x[[f"p7d_issue{i}" for i in range(S.K)]].to_numpy(np.float32))
        return cls(name, pcs, cal)


class Triggers:
    """Thresholds (raw family score) per family, the issue each family names, the percentile tables used to rank them."""

    def __init__(self, theta: np.ndarray, issue: np.ndarray, qtab: np.ndarray, cap_share: float):
        self.theta, self.issue, self.qtab, self.cap_share = theta, issue, qtab, cap_share

    def percentile(self, f: np.ndarray, score: np.ndarray) -> np.ndarray:
        out = np.zeros(len(score))
        for k in np.unique(f):
            m = f == k
            out[m] = np.searchsorted(self.qtab[k], score[m]) / self.qtab.shape[1]
        return out


def budgets(n_sat: np.ndarray, pct: float) -> np.ndarray:
    return np.rint(pct / 100.0 * n_sat).astype(int)


def simulate(sat: Optional[SatSource], trig: Optional[Triggers], store, L: pd.DataFrame, n_sat: np.ndarray, pct: float, list_split: Optional[np.ndarray] = None,
             log=S.log) -> pd.DataFrame:
    """Alerts raised over the 35 validation days (columns pc, issue, ad, src: 0 = Saturday list, 1 = trigger; fam: the family of a trigger, -1 for a list).
    sat None = triggers alone; trig None = the Saturday list alone with the whole budget; both = the list gets the budget minus the trigger cap, the triggers the cap."""
    u = EL.universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    B = budgets(n_sat, pct)
    cap = np.rint(trig.cap_share * B).astype(int) if trig is not None else np.zeros_like(B)
    list_a = B - cap if (sat is not None and trig is not None) else B
    open_until = np.full(len(u), -1, dtype=np.int16)
    used = np.zeros(len(B), dtype=int)
    Fv = store.day_slice(S.VAL_AD0, S.VAL_AD0 + 34) if trig is not None else None            # [PC rows, 35, 12]
    rec = []
    sat_i = 0
    for j in VAL_J:
        ad = S.VAL_AD0 + j
        d = S.VAL_FIRST + pd.Timedelta(days=j)
        wb = j // 7
        if sat is not None and d.weekday() == 5:
            pcs, C = sat.pcs[sat_i], sat.cal[sat_i]
            sat_i += 1
            om = DA.open_ticket_mask(L, d, pos, pcs)
            sc_ = np.where(om, -np.inf, C)
            sc_ = np.where(np.isnan(sc_), -np.inf, sc_)
            iss = np.argmax(sc_, axis=1)
            key = sc_[np.arange(len(pcs)), iss]
            key = np.where(open_until[pcs] <= ad, key, -np.inf)
            a = int(list_a[wb])
            pick = DA.top_k(key, a)
            if len(pick):
                open_until[pcs[pick]] = ad + OPEN_DAYS
                rec.append(pd.DataFrame({"pc": pcs[pick], "issue": iss[pick], "ad": ad, "src": 0, "fam": -1, "score": key[pick]}))
        if trig is not None and used[wb] < cap[wb]:
            X = Fv[:, j, :]
            r, f = np.nonzero(X > trig.theta[None, :])
            if len(r):
                g = store.sel[r]
                ok = open_until[g] <= ad
                r, f, g = r[ok], f[ok], g[ok]
                if len(r):
                    sc = X[r, f]
                    iss = trig.issue[f]
                    ug, inv = np.unique(g, return_inverse=True)
                    om = DA.open_ticket_mask(L, d, pos, ug)[inv]
                    ok = ~om[np.arange(len(g)), iss]
                    r, f, g, sc, iss = r[ok], f[ok], g[ok], sc[ok], iss[ok]
                    if len(r):
                        pct_ = trig.percentile(f, sc)
                        o = np.lexsort((g, -pct_))                         # highest percentile first; one alert per PC (the first of its candidates)
                        g, f, sc, iss, pct_ = g[o], f[o], sc[o], iss[o], pct_[o]
                        _, first = np.unique(g, return_index=True)
                        first.sort()
                        g, f, sc, iss, pct_ = g[first], f[first], sc[first], iss[first], pct_[first]
                        take = min(len(g), int(cap[wb] - used[wb]))
                        if take > 0:
                            open_until[g[:take]] = ad + OPEN_DAYS
                            used[wb] += take
                            rec.append(pd.DataFrame({"pc": g[:take], "issue": iss[:take], "ad": ad, "src": 1, "fam": f[:take], "score": pct_[:take]}))
    out = pd.concat(rec, ignore_index=True) if rec else pd.DataFrame({"pc": [], "issue": [], "ad": [], "src": [], "fam": [], "score": []})
    return out.astype({"pc": np.int64, "issue": np.int64, "ad": np.int64, "src": np.int64, "fam": np.int64})


def simulate_split(sat: SatSource, store, L: pd.DataFrame, n_sat: np.ndarray, shares_pct: np.ndarray) -> pd.DataFrame:
    """The Saturday list with the split budget (1% of the PCs in total shared out by issue, one list per issue; a PC-issue with an open alert is not a candidate)."""
    u = EL.universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    state = np.full((len(u), S.K), -1, dtype=np.int16)
    rec = []
    sat_i = 0
    for j in VAL_J:
        d = S.VAL_FIRST + pd.Timedelta(days=j)
        if d.weekday() != 5:
            continue
        ad = S.VAL_AD0 + j
        pcs, C = sat.pcs[sat_i], sat.cal[sat_i]
        om = DA.open_ticket_mask(L, d, pos, pcs)
        for i in range(S.K):
            a = int(np.rint(n_sat[sat_i] * shares_pct[i] / 100.0))
            if a <= 0:
                continue
            key = np.where((state[pcs, i] <= ad) & ~om[:, i] & ~np.isnan(C[:, i]), C[:, i], -np.inf)
            pick = DA.top_k(key, a)
            if len(pick):
                state[pcs[pick], i] = ad + OPEN_DAYS
                rec.append(pd.DataFrame({"pc": pcs[pick], "issue": i, "ad": ad, "src": 0, "fam": -1, "score": key[pick]}))
        sat_i += 1
    return pd.concat(rec, ignore_index=True).astype({"pc": np.int64, "issue": np.int64, "ad": np.int64, "src": np.int64, "fam": np.int64})


def catch_detail(U, alerts: pd.DataFrame, horizon: int = 7) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(caught, days of warning, index of the earliest alert that caught the ticket in `alerts`, -1 when not caught) per ticket of the universe U7; as direct_daily's Universe.catch."""
    caught = np.zeros(U.n, dtype=bool)
    warn = np.full(U.n, np.nan)
    which = np.full(U.n, -1, dtype=np.int64)
    if not len(alerts):
        return caught, warn, which
    sel = U.m7[U.ti]
    tk = pd.DataFrame({"t": U.ti[sel], "pc": U.pc[U.ti[sel]], "issue": U.ii[sel], "day": U.ad[U.ti[sel]]})
    a = alerts[["pc", "issue", "ad"]].astype({"pc": int, "issue": int, "ad": int}).copy()
    a["aidx"] = np.arange(len(a))
    m = tk.merge(a, on=["pc", "issue"])
    m = m[(m["day"] >= m["ad"]) & (m["day"] < m["ad"] + horizon)]
    if not len(m):
        return caught, warn, which
    m["w"] = m["day"] - m["ad"]
    m = m.sort_values(["t", "w", "aidx"], ascending=[True, False, True]).drop_duplicates("t")
    caught[m["t"].to_numpy()] = True
    warn[m["t"].to_numpy()] = m["w"].to_numpy()
    which[m["t"].to_numpy()] = m["aidx"].to_numpy()
    return caught, warn, which
