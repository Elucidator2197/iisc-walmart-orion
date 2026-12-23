"""The alert simulator of direct_mix_v1: weekly, daily and the three mixes, on A4 scores (7-day window), same rules as direct_daily_v1.

Rules shared with step 17: an alert is a (PC, issue, day) and stays open 7 days (the alert day and the six after it); a PC with an open alert is not a candidate again (fleet lists: one issue per PC);
a PC is never offered an issue it has a ticket open for; the budget of a week block (Monday to Sunday, the Saturday inside it) is 1% or 5% of the PCs scorable on that Saturday; ties between equal
scores go to the PC with the lower position in the universe. Scores: calibrated probability of the 7-day window (daily model on any day, weekly Saturday model on Saturdays).

    weekly   the whole block budget on Saturday, the highest weekly score of each PC's best issue.
    daily    the block budget spread evenly over Monday to Sunday (cumulative rounding), the highest daily score of each PC's best issue.
    M1       per-issue cadence: issue i has the quota share_i x budget (largest remainder), spent on Saturday with the weekly scores when its cadence is S, spread over Monday to Sunday with the daily
             scores when D; within a day the issues are served in the order of their quota (largest first) and a PC alerted for one issue is not offered to the next.
    M2       Saturday list of round(X% of the block budget) with the weekly scores; the rest spent Monday to Friday of the same block, spread evenly (cumulative rounding over 5 days) on the highest
             daily scores (best issue per PC) of PCs not already alerted. Monday to Friday come first in the block, so the PCs alerted by the Saturday list of the week before are still open and left out.
    M3       as M2, but the Monday-to-Friday alerts go to the PCs whose daily score of an issue rose most against their score of that issue on the Saturday before (weekly score; the issue with the largest
             rise is the alert issue). The first block has no Saturday before it inside the scored days: its Monday-to-Friday alerts are chosen as in M2.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.direct_daily import alerts as AL
from ew.direct_mix import settings as S

OPEN_DAYS = AL.OPEN_DAYS


@dataclass(frozen=True)
class Setup:
    name: str
    kind: str                  # weekly | daily | m1 | m2 | m3
    budget: str                # "1" | "5"
    x: float = 100.0           # m2, m3: per cent of the block budget on the Saturday list
    cadence: Tuple[str, ...] = ()      # m1: per issue "S" (Saturday) or "D" (daily)
    share: Tuple[float, ...] = ()      # m1: per issue share of the block budget (sums to 1)


def spread_n(total: int, j: int, n: int) -> int:
    """New alerts of day j (0..n-1) when `total` is spread evenly over n days (cumulative rounding)."""
    return int(np.rint(total * (j + 1) / n) - np.rint(total * j / n))


def quotas(budget: np.ndarray, share: np.ndarray) -> np.ndarray:
    """Integer quota [blocks, issues] with row sums equal to the block budget (largest remainder)."""
    raw = np.outer(budget, share)
    q = np.floor(raw).astype(int)
    rest = budget - q.sum(1)
    frac = raw - q
    for b in range(len(budget)):
        if rest[b] > 0:
            give = np.argsort(-frac[b], kind="stable")[: rest[b]]
            q[b, give] += 1
    return q


def fleet_pick(C: np.ndarray, om: np.ndarray, elig: np.ndarray, k: int) -> Tuple[np.ndarray, np.ndarray]:
    """(positions, issues) of the k PCs with the highest score of their best issue (issues with a ticket open left out), among eligible PCs."""
    sc = np.where(om, -np.inf, C)
    sc = np.where(np.isnan(sc), -np.inf, sc)
    iss = np.argmax(sc, axis=1)
    key = sc[np.arange(len(sc)), iss]
    key = np.where(elig, key, -np.inf)
    sel = AL.top_k(key, k)
    return sel, iss[sel]


def simulate(setups: List[Setup], src, L: pd.DataFrame, n_sat: np.ndarray, log=S.log) -> Dict[str, pd.DataFrame]:
    """Alerts (pc, issue, ad, window) of every setup over the days of the source."""
    from ew.direct_daily import eligible as EL
    u = EL.universe()
    pos = pd.Series(np.arange(len(u)), index=u)
    n_pc = len(u)
    n_days = len(src.dates)
    budget = {b: np.rint(float(b) / 100.0 * n_sat).astype(int) for b in S.BUDGETS}
    quota = {s.name: quotas(budget[s.budget], np.array(s.share)) for s in setups if s.kind == "m1"}
    order = {s.name: np.argsort(-np.array(s.share), kind="stable") for s in setups if s.kind == "m1"}
    state = {s.name: np.full(n_pc, -1, dtype=np.int16) for s in setups}
    rec: Dict[str, List[pd.DataFrame]] = {s.name: [] for s in setups}
    prev_W = np.full((n_pc, S.K), np.nan, dtype=np.float32)
    have_prev = False
    for j in range(n_days):
        d = src.dates[j]
        ad = src.ad0 + j
        wb, jw = divmod(j, 7)
        sat = jw == 5
        pcs, C7, W = src.day(j)
        om = AL.open_ticket_mask(L, d, pos, pcs)
        for s in setups:
            st = state[s.name]
            B = int(budget[s.budget][wb])
            picks: List[Tuple[np.ndarray, np.ndarray]] = []
            elig = st[pcs] <= ad
            if s.kind == "weekly":
                if sat:
                    sel, iss = fleet_pick(W, om, elig, B)
                    picks.append((sel, iss))
            elif s.kind == "daily":
                k = spread_n(B, jw, 7)
                if k > 0:
                    picks.append(fleet_pick(C7, om, elig, k))
            elif s.kind in ("m2", "m3"):
                a_sat = int(np.rint(s.x / 100.0 * B))
                if sat:
                    picks.append(fleet_pick(W, om, elig, a_sat))
                elif jw <= 4:
                    k = spread_n(B - a_sat, jw, 5)
                    if k > 0:
                        if s.kind == "m3" and have_prev:
                            rise = C7 - prev_W[pcs]
                            picks.append(fleet_pick(rise, om, elig, k))
                        else:
                            picks.append(fleet_pick(C7, om, elig, k))
            elif s.kind == "m1":
                for i in order[s.name]:
                    if s.cadence[i] == "S":
                        k = int(quota[s.name][wb, i]) if sat else 0
                        Ci = W[:, i] if sat else None
                    else:
                        k = spread_n(int(quota[s.name][wb, i]), jw, 7)
                        Ci = C7[:, i]
                    if k <= 0:
                        continue
                    e = (st[pcs] <= ad) & ~om[:, i]
                    key = np.where(e & ~np.isnan(Ci), Ci, -np.inf)
                    sel = AL.top_k(key, k)
                    if len(sel):
                        g = pcs[sel]
                        st[g] = ad + OPEN_DAYS
                        rec[s.name].append(pd.DataFrame({"pc": g, "issue": i, "ad": ad, "window": 7}))
                continue
            for sel, iss in picks:
                if len(sel):
                    g = pcs[sel]
                    st[g] = ad + OPEN_DAYS
                    rec[s.name].append(pd.DataFrame({"pc": g, "issue": iss, "ad": ad, "window": 7}))
        if sat:
            prev_W[:] = np.nan
            prev_W[pcs] = W
            have_prev = True
        if j % 7 == 6:
            log(f"alert simulation: week {wb + 1} of {n_days // 7} done ({len(setups)} setups)")
    return {k: (pd.concat(v, ignore_index=True) if v else pd.DataFrame({"pc": [], "issue": [], "ad": [], "window": []})) for k, v in rec.items()}
