"""The tickets of the measures of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits): the tickets of the 8 issues of population P in the Saturday windows [S, S+7) of a block, each counted once under its first issue in the training
order, with hours (resolved minus opened, no cap; a ticket with no usable resolved time has no hours and is still a ticket), the bulk-closed Freezing tickets of one assignment group, the
follow-up flag, and the row of the frame each ticket lands on (scorable tickets have one)."""

from __future__ import annotations

from datetime import timedelta
from typing import List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.issue_b import measures as ME
from ew.frame_v3b import settings as ST

FOLLOW_DAYS = 14


def train_order(P: pd.DataFrame) -> List[int]:
    """Issue indices from the most to the least common issue of the training block (tickets whose Saturday is a training Saturday)."""
    f = ST.fv()
    a, b = f["blocks"]["train"]
    sats = {ST.ref_day(w) for w in range(a, b + 1)}
    t = P[P["any_target"]].copy()
    t["sat"] = ME.saturday_on_or_before(pd.to_datetime(t["opened"]).dt.normalize())
    t = t[t["sat"].isin(sats)]
    n = [int(t[f"t{i}"].sum()) for i in range(len(ST.targets()))]
    return sorted(range(len(n)), key=lambda i: (-n[i], i))


def block_tickets(P: pd.DataFrame, block: str, order: List[int]) -> pd.DataFrame:
    """Tickets of the 8 issues in the windows of the block's Saturdays: tk, pc, opened, resolved, res_hours, t0..t7, sat, wk, prim (first issue in training order)."""
    k = len(ST.targets())
    t = P[P["any_target"]].copy()
    t["opened"] = pd.to_datetime(t["opened"])
    t["resolved"] = pd.to_datetime(t["resolved"])
    t["sat"] = ME.saturday_on_or_before(t["opened"].dt.normalize())
    t["wk"] = t["sat"].dt.isocalendar().week.astype(int)
    a, b = ST.fv()["blocks"][block]
    t = t[t["wk"].between(a, b) & (t["sat"].dt.year == 2026)].reset_index(drop=True)
    pos = {i: n for n, i in enumerate(order)}
    flags = t[[f"t{i}" for i in range(k)]].to_numpy(bool)
    t["prim"] = [min(np.flatnonzero(r), key=lambda i: pos[i]) for r in flags]
    t["n_issues"] = flags.sum(1)
    return t


def bulk_closed(P: pd.DataFrame) -> set:
    """Salted ids of the bulk-closed Freezing tickets of the assignment group named in the contest YAML (opened and resolved in the given date ranges), looked up in the ticket store."""
    c = ST.cfg()["tickets"]["bulk_closed"]
    fr = ST.targets().index(c["issue"])
    want = set(P.loc[P[f"t{fr}"].astype(bool), "tk"])
    out = set()
    for w in range(32, 37):
        x = pd.read_parquet(paths.get_ticket_store() / f"2026-W{w:02d}.parquet", columns=["number", "assignment_group", "opened_at", "resolved_at"])
        x = x[x["assignment_group"] == c["assignment_group"]]
        if x.empty:
            continue
        o = pd.to_datetime(x["opened_at"].astype("object"), errors="coerce", format="mixed")
        r = pd.to_datetime(x["resolved_at"].astype("object"), errors="coerce", format="mixed")
        m = (o >= c["opened_from"]) & (o < pd.Timestamp(c["opened_to"]) + timedelta(days=1)) & (r >= c["resolved_from"]) & (r < pd.Timestamp(c["resolved_to"]) + timedelta(days=1))
        out |= {pc_key(n, "tk") for n in x.loc[m.to_numpy(), "number"]} & want
    return out


def follow_up(t: pd.DataFrame, L: pd.DataFrame) -> np.ndarray:
    """FOLLOW-UP: the same PC had an earlier ticket of an issue the ticket shares that was still open when it opened, or was opened in the previous 14 days."""
    k = len(ST.targets())
    out = np.zeros(len(t), bool)
    flags = t[[f"t{i}" for i in range(k)]].to_numpy(bool)
    by_pc = {pc: g for pc, g in L.groupby("pc")}
    for n, r in enumerate(t.itertuples()):
        g = by_pc.get(r.pc)
        if g is None:
            continue
        g = g[(g["opened"] < r.opened) & g["issue"].isin(np.flatnonzero(flags[n]))]
        if g.empty:
            continue
        recent = g["opened"] >= r.opened - timedelta(days=FOLLOW_DAYS)
        opn = (g["resolved"] > r.opened) | (g["resolved"].isna() & g["forever"])
        out[n] = bool((recent | opn).any())
    return out


def attach_rows(t: pd.DataFrame, rows: pd.DataFrame) -> np.ndarray:
    """Index of the frame row of each ticket (its PC on its Saturday), -1 when the PC has no row (the PC was not scorable)."""
    key = pd.MultiIndex.from_arrays([rows["pc_key"], pd.to_datetime(rows["ref_day"])])
    pos = pd.Series(np.arange(len(rows)), index=key)
    pos = pos[~pos.index.duplicated()]
    return pos.reindex(pd.MultiIndex.from_arrays([t["pc"], t["sat"]])).fillna(-1).astype(int).to_numpy()
