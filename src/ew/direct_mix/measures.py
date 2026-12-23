"""Measures of direct_mix_v1: tickets and hours caught (same definitions as direct_daily_v1.measures), the choice-week universe, and Tables 1 and 2 with paired intervals against two baselines."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.direct_daily import eligible as EL
from ew.direct_daily import measures as MS
from ew.direct_mix import settings as S
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK

ISS = ["TOTAL"] + S.ISSUES


class ChoiceUniverse(MS.Universe):
    """The tickets of the choice weeks, built like the validation universe of step 17: the 8 issues, opened 12 Jul - 2 Aug (the Sunday after the first choice Saturday to the last Sunday), the PC
    scorable on the ticket's Saturday (the frame rows of the training block are a sample, so scorability comes from the daily rule: 7 or more days with readings in the 43 days before),
    each ticket counted once under its first issue in the training order, hours = resolved minus opened. Every ticket has its 7 alert days before it inside the scored choice days."""

    def __init__(self, scor: np.ndarray):
        P = FS.load_population()
        order = TK.train_order(P)
        t = TK.block_tickets(P, "train", order).reset_index(drop=True)
        t["res_hours"] = t["res_hours"].astype(float)
        u = EL.universe()
        pos = pd.Series(np.arange(len(u)), index=u)
        self.t = t
        self.pc = pos.reindex(t["pc"].to_numpy()).fillna(-1).astype(int).to_numpy()
        day = pd.to_datetime(t["opened"]).dt.normalize()
        sat_ad = (pd.to_datetime(t["sat"]) - S.TRAIN_FIRST).dt.days.to_numpy()
        ok = self.pc >= 0
        has = np.zeros(len(t), dtype=bool)
        has[ok] = scor[self.pc[ok], sat_ad[ok]]
        self.has_row = has
        self.m7 = has & (day >= S.CHOICE_T_FIRST).to_numpy() & (day <= S.CHOICE_T_LAST).to_numpy()
        self.m14 = self.m7
        self.ad = (day - S.TRAIN_FIRST).dt.days.to_numpy()
        h = t["res_hours"].to_numpy(float)
        self.H = np.where(np.isnan(h), 0.0, h)
        self.hours_known = ~np.isnan(h)
        self.prim = t["prim"].to_numpy(int)
        self.flags = t[[f"t{i}" for i in range(S.K)]].to_numpy(bool)
        self.n = len(t)
        codes, uniq = pd.factorize(self.pc)
        self.codes, self.n_pc = codes, len(uniq)
        self.ti, self.ii = np.nonzero(self.flags)


def counts(U: MS.Universe, alerts: pd.DataFrame) -> Dict[str, Any]:
    """Tickets and hours caught (TOTAL and by first issue), alerts (TOTAL and by issue)."""
    c, w = U.catch(alerts, 7)
    V, lab = MS.cells(U, c, U.m7)
    out: Dict[str, Any] = {"alerts": float(len(alerts)), "alerts_by_issue": np.bincount(alerts["issue"].astype(int), minlength=S.K).astype(float) if len(alerts) else np.zeros(S.K)}
    for k, name in enumerate(ISS):
        out[name] = {"scorable": V[:, 3 * k].sum(), "caught": V[:, 3 * k + 1].sum(), "hours": V[:, 3 * k + 2].sum()}
    out["_caught"], out["_warn"] = c, w
    return out


def paired(U: MS.Universe, caught_a: np.ndarray, caught_b: np.ndarray) -> Dict[str, Dict[str, float]]:
    """Difference a minus b of tickets and hours caught, TOTAL and by issue, with 2.5 and 97.5 percentiles over the 1,000 PC resamples."""
    Va, lab = MS.cells(U, caught_a, U.m7)
    Vb, _ = MS.cells(U, caught_b, U.m7)
    Bd = U.boot(Va - Vb)
    out = {}
    for k, name in enumerate(ISS):
        j = 3 * k
        out[name] = {"d_tickets": Va[:, j + 1].sum() - Vb[:, j + 1].sum(), "d_tickets_lo": np.percentile(Bd[:, j + 1], 2.5), "d_tickets_hi": np.percentile(Bd[:, j + 1], 97.5),
                     "d_hours": Va[:, j + 2].sum() - Vb[:, j + 2].sum(), "d_hours_lo": np.percentile(Bd[:, j + 2], 2.5), "d_hours_hi": np.percentile(Bd[:, j + 2], 97.5)}
    return out


def table1(U: MS.Universe, setups: List[Dict[str, Any]], res: Dict[str, Dict[str, Any]], base_weekly: Dict[str, str], base_daily: Dict[str, str]) -> pd.DataFrame:
    """One row per (setup, issue). setups: [{name, label, budget, kind}]; base_weekly / base_daily: budget -> setup name of the baselines."""
    rows = []
    for s in setups:
        r = res[s["name"]]
        V, lab = MS.cells(U, r["_caught"], U.m7)
        B = U.boot(V)
        pw = paired(U, r["_caught"], res[base_weekly[s["budget"]]]["_caught"]) if s["name"] != base_weekly[s["budget"]] else None
        pd_ = paired(U, r["_caught"], res[base_daily[s["budget"]]]["_caught"]) if s["name"] != base_daily[s["budget"]] else None
        for k, name in enumerate(ISS):
            j = 3 * k
            n_al = r["alerts"] if name == "TOTAL" else float(r["alerts_by_issue"][S.ISSUES.index(name)])
            row = {"setup": s["label"], "setup_id": s["name"], "kind": s["kind"], "budget": s["budget"], "issue": name, "scorable_tickets": V[:, j].sum(), "tickets_caught": V[:, j + 1].sum(),
                   "tickets_caught_lo": np.percentile(B[:, j + 1], 2.5), "tickets_caught_hi": np.percentile(B[:, j + 1], 97.5), "share_of_tickets": V[:, j + 1].sum() / V[:, j].sum() if V[:, j].sum() else np.nan,
                   "hours_caught": V[:, j + 2].sum(), "hours_caught_lo": np.percentile(B[:, j + 2], 2.5), "hours_caught_hi": np.percentile(B[:, j + 2], 97.5), "alerts": n_al,
                   "tickets_caught_per_1000_alerts": V[:, j + 1].sum() / n_al * 1000 if n_al else np.nan}
            for tag, p in (("weekly", pw), ("best_daily", pd_)):
                if p is not None:
                    row.update({f"vs_{tag}_{k2}": v for k2, v in p[name].items()})
            rows.append(row)
    return pd.DataFrame(rows)


def table2(U: MS.Universe, setups: List[Dict[str, Any]], res: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for s in setups:
        r = res[s["name"]]
        for x in MS.warning_table(U, s["label"], r["_caught"], r["_warn"], {"setup_id": s["name"], "kind": s["kind"], "budget": s["budget"]}):
            rows.append(x)
    return pd.DataFrame(rows)
