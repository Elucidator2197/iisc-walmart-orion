"""Measures of direct_daily_v1 on the validation alerts (3 Aug to 6 Sep 2026): tickets and hours caught, warning, 14-day view; paired intervals by PC resampling.

Ticket universe U7: scorable tickets (the PC has a frame row on the ticket's Saturday, as in step 16) of the 8 issues opened 9 Aug to 6 Sep (29 days): every one of them has the 7 alert days before
it inside the scored range, for the daily lists and for the weekly list. U14 (Table 4): opened 22 Aug to 6 Sep, every one has 14 alert days before it in range. A ticket is CAUGHT by an alert
when the alert's PC is the ticket's PC, the alert's issue is one of the ticket's issues, and the ticket is opened on the alert day or in the 6 days after it (open 7 days; 14-day view: 13 days after).
A ticket counts once, under its first issue in the training order (as Table 1 of step 16). Hours = resolved minus opened, no cap; a ticket with no resolved time has no hours.
Warning = days from the earliest alert that caught the ticket to the day the ticket was opened. Intervals: 1,000 resamples of PCs (Poisson(1) multiplicities, seed 7), paired for differences.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.direct_daily import eligible as EL
from ew.direct_daily import settings as S
from ew.frame_v3b import settings as FS

U7_FIRST, U14_FIRST, LAST = pd.Timestamp("2026-08-09"), pd.Timestamp("2026-08-22"), pd.Timestamp("2026-09-06")
BINS = [("same day", 0, 0), ("1-2 days", 1, 2), ("3-6 days", 3, 6), ("7+ days", 7, 99)]


class Universe:
    def __init__(self, world):
        t = world.t.reset_index(drop=True)
        ctx = world.ctx
        u = EL.universe()
        pos = pd.Series(np.arange(len(u)), index=u)
        day = pd.to_datetime(t["opened"]).dt.normalize()
        self.t = t
        self.has_row = ctx.has_row
        self.m7 = ctx.has_row & (day >= U7_FIRST).to_numpy() & (day <= LAST).to_numpy()
        self.m14 = ctx.has_row & (day >= U14_FIRST).to_numpy() & (day <= LAST).to_numpy()
        self.pc = pos.reindex(t["pc"].to_numpy()).fillna(-1).astype(int).to_numpy()
        self.ad = (day - S.TRAIN_FIRST).dt.days.to_numpy()
        self.H = np.where(np.isnan(ctx.H), 0.0, ctx.H)
        self.hours_known = ~np.isnan(ctx.H)
        self.prim = ctx.prim
        self.flags = ctx.flags
        self.n = len(t)
        codes, uniq = pd.factorize(self.pc)
        self.codes, self.n_pc = codes, len(uniq)
        rng = np.random.RandomState(7)
        self.W = rng.poisson(1.0, size=(1000, self.n_pc)).astype(np.float64)
        # tickets x issues
        ti, ii = np.nonzero(self.flags)
        self.ti, self.ii = ti, ii

    def catch(self, alerts: pd.DataFrame, horizon: int = 7) -> Tuple[np.ndarray, np.ndarray]:
        """(caught bool [tickets], warning days [tickets], NaN when not caught) for alerts (pc, issue, ad); only tickets of U7 are looked at."""
        caught = np.zeros(self.n, dtype=bool)
        warn = np.full(self.n, np.nan)
        if not len(alerts):
            return caught, warn
        sel = self.m7[self.ti]
        tk = pd.DataFrame({"t": self.ti[sel], "pc": self.pc[self.ti[sel]], "issue": self.ii[sel], "day": self.ad[self.ti[sel]]})
        a = alerts[["pc", "issue", "ad"]].astype({"pc": int, "issue": int, "ad": int})
        m = tk.merge(a, on=["pc", "issue"])
        m = m[(m["day"] >= m["ad"]) & (m["day"] < m["ad"] + horizon)]
        if not len(m):
            return caught, warn
        m["w"] = m["day"] - m["ad"]
        g = m.groupby("t")["w"].max()
        caught[g.index.to_numpy()] = True
        warn[g.index.to_numpy()] = g.to_numpy()
        return caught, warn

    def boot(self, V: np.ndarray) -> np.ndarray:
        per = np.zeros((self.n_pc, V.shape[1]))
        np.add.at(per, self.codes, V)
        return self.W @ per


def cells(U: Universe, caught: np.ndarray, mask: np.ndarray) -> Tuple[np.ndarray, List[str]]:
    """Per-ticket columns: for TOTAL and each issue (first issue): scorable, caught, caught hours."""
    cols, labels = [], []
    for i in [-1] + list(range(S.K)):
        g = mask & ((U.prim == i) if i >= 0 else True)
        name = S.ISSUES[i] if i >= 0 else "TOTAL"
        cols += [g.astype(float), (g & caught).astype(float), (g & caught) * U.H]
        labels += [(name, "scorable"), (name, "caught"), (name, "hours")]
    return np.column_stack(cols), labels


def table1(U: Universe, name: str, caught: np.ndarray, base_caught: Optional[np.ndarray], n_alerts: float, n_alerts_by_issue: np.ndarray, base_alerts: float, meta: Dict[str, Any], mask: Optional[np.ndarray] = None) -> List[Dict[str, Any]]:
    mask = U.m7 if mask is None else mask
    V, labels = cells(U, caught, mask)
    B = U.boot(V)
    Vb = Bb = Bd = None
    if base_caught is not None:
        Vb, _ = cells(U, base_caught, mask)
        Bd = U.boot(V - Vb)
    rows = []
    for j in range(0, len(labels), 3):
        issue = labels[j][0]
        sc, ca, ho = V[:, j].sum(), V[:, j + 1].sum(), V[:, j + 2].sum()
        r = {**meta, "setup": name, "issue": issue, "scorable_tickets": sc, "tickets_caught": ca, "tickets_caught_lo": np.percentile(B[:, j + 1], 2.5), "tickets_caught_hi": np.percentile(B[:, j + 1], 97.5),
             "hours_caught": ho, "hours_caught_lo": np.percentile(B[:, j + 2], 2.5), "hours_caught_hi": np.percentile(B[:, j + 2], 97.5), "share_of_tickets": ca / sc if sc else np.nan}
        if issue == "TOTAL":
            r["alerts"] = n_alerts
            r["tickets_caught_per_1000_alerts"] = ca / n_alerts * 1000 if n_alerts else np.nan
        else:
            i = S.ISSUES.index(issue)
            r["alerts"] = float(n_alerts_by_issue[i])
            r["tickets_caught_per_1000_alerts"] = ca / n_alerts_by_issue[i] * 1000 if n_alerts_by_issue[i] else np.nan
        if Vb is not None:
            bc, bh = Vb[:, j + 1].sum(), Vb[:, j + 2].sum()
            r.update(weekly_tickets_caught=bc, weekly_hours_caught=bh, change_tickets=ca - bc, change_tickets_lo=np.percentile(Bd[:, j + 1], 2.5), change_tickets_hi=np.percentile(Bd[:, j + 1], 97.5),
                     change_hours=ho - bh, change_hours_lo=np.percentile(Bd[:, j + 2], 2.5), change_hours_hi=np.percentile(Bd[:, j + 2], 97.5),
                     weekly_per_1000_alerts=(bc / base_alerts * 1000) if (issue == "TOTAL" and base_alerts) else np.nan)
        rows.append(r)
    return rows


def warning_table(U: Universe, name: str, caught: np.ndarray, warn: np.ndarray, meta: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = []
    for i in [-1] + list(range(S.K)):
        g = U.m7 & caught & ((U.prim == i) if i >= 0 else True)
        w = warn[g]
        r = {**meta, "setup": name, "issue": S.ISSUES[i] if i >= 0 else "TOTAL", "tickets_caught": int(g.sum()), "median_days_of_warning": float(np.median(w)) if len(w) else np.nan,
             "mean_days_of_warning": float(w.mean()) if len(w) else np.nan}
        for lab, lo, hi in BINS:
            r[lab] = int(((w >= lo) & (w <= hi)).sum())
            r[f"{lab} share"] = float(((w >= lo) & (w <= hi)).mean()) if len(w) else np.nan
        rows.append(r)
    return rows


def pool_alerts(alerts: pd.DataFrame) -> Tuple[float, np.ndarray]:
    return float(len(alerts)), np.bincount(alerts["issue"].astype(int), minlength=S.K).astype(float) if len(alerts) else np.zeros(S.K)
