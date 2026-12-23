"""Step 21-Q shared code: the 21-R definition (RECONCILE_V1.md) as a module without side effects.

Base = scorable tickets of the 8 issues (the PC was scored on that Saturday) opened day 1 to day 7 after a validation Saturday (Sunday to the next Saturday), cut at 11 Sep because 12 Sep is the
first day of the test block. A ticket is PREDICTED when its PC is on that Saturday's list AND one of the ticket's issues is in the PC's top 3 (issues already open on the PC are never offered).
A list of s% = the top s% of that Saturday's scored PCs by their highest calibrated chance (ties by the order of the PC universe).

Reads only: validation Saturdays W32-W36, training weeks W22-W31, tickets opened before 12 Sep 2026. Nothing of the test weeks is read (the ticket table is cut at CUT on load).
"""
from __future__ import annotations

import json
import shutil
import time
from typing import Dict, List

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from ew.dashboard import build_cache as BC
from ew.dashboard import settings as S

K, SATS = S.K, S.SATURDAYS
ROOT = S.ROOT
OUT = S.REP / "examiner_21q"
RES = S.RES / "examiner_21q"
CUT = pd.Timestamp("2026-09-12")                 # first day of the test block: never read
SHARES = [1.0, 5.0]
t0 = time.time()


def log(m: str) -> None:
    print(f"[{time.time() - t0:6.0f} s] {m}", flush=True)


def need_disk(gb: float = 8.0) -> None:
    assert shutil.disk_usage(ROOT).free / 1e9 >= gb, f"free disk under {gb} GB"


OUT.mkdir(parents=True, exist_ok=True)
RES.mkdir(parents=True, exist_ok=True)


class Base:
    """Tickets, universe, open lines; loaded once."""

    def __init__(self):
        self.uni = pd.read_parquet(BC.UNIVERSE)["pc_key"].to_numpy()
        self.pos_of = pd.Series(np.arange(len(self.uni)), index=self.uni)
        P, order = BC.load_population()
        self.P_all_cols = None
        P = P[P["opened"] < CUT].copy()                          # the test block is dropped here, before anything else
        self.P = P
        self.order = order
        self.forever = set(json.loads(BC.FOREVER.read_text()))
        tt = P[P["any_target"]].copy().reset_index(drop=True)
        self.FL = tt[[f"t{i}" for i in range(K)]].to_numpy(bool)
        tt["hours"] = tt["res_hours"].astype(float)
        tt["n_issues"] = self.FL.sum(1)
        tt["first"] = BC.first_issue(self.FL, order)
        self.tt = tt


def sat_of(day: pd.Series) -> pd.Series:
    return day - pd.to_timedelta((day.dt.weekday - 5) % 7, unit="D")


class Week:
    pass


def make_weeks(B: Base, key_week_scores: Dict[pd.Timestamp, np.ndarray] = None) -> List[Week]:
    """One Week per validation Saturday: PC keys (the order of validation_scores.parquet), positions in the universe, open matrix."""
    out = []
    for s in SATS:
        d = pq.read_table(BC.SCORES, columns=["pc_key", "day"], filters=[("day", "==", s)]).to_pandas()
        W = Week()
        W.s, W.keys = s, d["pc_key"].to_numpy()
        W.n = len(W.keys)
        W.pos = B.pos_of.reindex(W.keys).to_numpy()
        W.O = BC.open_matrix(B.P, B.forever, s, W.keys)
        out.append(W)
    return out


def saved_scores(W: Week) -> np.ndarray:
    d = pq.read_table(BC.SCORES, columns=["pc_key", "day"] + [f"p7d_issue{i}" for i in range(K)], filters=[("day", "==", W.s)]).to_pandas()
    assert (d["pc_key"].to_numpy() == W.keys).all()
    return d[[f"p7d_issue{i}" for i in range(K)]].to_numpy(np.float64)


def list_info(W: Week, C: np.ndarray) -> Dict[str, np.ndarray]:
    """rank in the list, the named issue, the key (highest calibrated chance among issues not open) and the top 3 of every PC."""
    M = np.where(W.O, -np.inf, C)
    key = M.max(1)
    o = np.lexsort((W.pos, -key))
    rank = np.empty(W.n, int)
    rank[o] = np.arange(W.n)
    return dict(C=C, rank=rank, key=key, named=M.argmax(1), top3=np.argsort(-M, axis=1, kind="stable")[:, :3])


def nl(weeks: List[Week], share: float) -> np.ndarray:
    return np.array([int(round(share / 100.0 * w.n)) for w in weeks])


def ticket_table(B: Base, weeks: List[Week], rule: str = "new") -> pd.DataFrame:
    """rule 'new': window day 1-7 after the Saturday (21-R); 'old': day 0-6 (21-P and the frame). One row per ticket of the 8 issues opened 8 Aug .. 11 Sep, any PC; scor = the PC was scored."""
    tt = B.tt
    day = tt["opened"].dt.normalize()
    s = sat_of(day - pd.Timedelta(days=1)) if rule == "new" else sat_of(day)
    d = (day - s).dt.days
    keep = s.isin(SATS) & (tt["opened"] < CUT)
    T = tt[keep].copy()
    T["s"], T["d"] = s[keep], d[keep]
    T["wi"] = T["s"].map({x: i for i, x in enumerate(SATS)}).astype(int)
    r = np.full(len(T), -1)
    for i, W in enumerate(weeks):
        m = (T["wi"] == i).to_numpy()
        r[m] = pd.Series(np.arange(W.n), index=W.keys).reindex(T.loc[m, "pc"]).fillna(-1).to_numpy().astype(int)
    T["row"] = r
    T["scor"] = r >= 0
    T["FLi"] = list(B.FL[np.flatnonzero(keep.to_numpy())])
    return T.reset_index(drop=True)


def flags(T: pd.DataFrame) -> np.ndarray:
    return np.stack(T["FLi"].to_numpy())


def hits(T: pd.DataFrame, weeks: List[Week], infos: List[Dict[str, np.ndarray]]) -> Dict[str, np.ndarray]:
    """Per ticket: rank in the list (-1 not scored), hit3 (an issue of the ticket in the PC's top 3), hit1 (in the first place), named (an issue of the ticket is the list's named issue)."""
    n = len(T)
    rk, h3, h1, nm = np.full(n, -1), np.zeros(n, bool), np.zeros(n, bool), np.zeros(n, bool)
    F = flags(T)
    for i, W in enumerate(weeks):
        m = ((T["wi"] == i) & T["scor"]).to_numpy()
        if not m.any():
            continue
        rr = T.loc[m, "row"].to_numpy()
        f = F[m]
        inf = infos[i]
        rk[m] = inf["rank"][rr]
        ok = np.take_along_axis(f, inf["top3"][rr], axis=1)
        h3[m], h1[m] = ok.any(1), ok[:, 0]
        nm[m] = f[np.arange(len(rr)), inf["named"][rr]]
    return dict(rk=rk, h3=h3, h1=h1, named=nm)


def on_list(T, H, weeks, share):
    return T["scor"].to_numpy() & (H["rk"] >= 0) & (H["rk"] < nl(weeks, share)[T["wi"].to_numpy()])


def predicted(T, H, weeks, share):
    return on_list(T, H, weeks, share) & H["h3"]


class Boot:
    """Poisson(1) PC resamples (1,000, seed 7) over the PCs of a ticket table; ci() of a per-ticket vector and of a paired difference."""

    def __init__(self, T: pd.DataFrame, n: int = 1000, seed: int = 7):
        self.codes, self.pcs = pd.factorize(T["pc"])
        self.BW = np.random.RandomState(seed).poisson(1.0, size=(n, len(self.pcs))).astype(np.float32)

    def dist(self, v):
        return self.BW[:, self.codes] @ np.asarray(v, np.float32)

    def ci(self, v):
        b = self.dist(v)
        return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def fmt_ci(v, bt: Boot, pct_of=None, signed=False):
    lo, hi = bt.ci(v)
    x = float(np.sum(v))
    f = (lambda a: f"{a:+,.0f}") if signed else (lambda a: f"{a:,.0f}")
    return f"{f(x)} [{f(lo)}, {f(hi)}]"
