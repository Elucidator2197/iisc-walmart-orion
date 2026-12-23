"""The knowledge-graph world of compare_v1: targets (the fix types of kg_v2 without the generic types, and the support team), the tickets as of each alert day, the redesigned graph and the scoring of query
batches by any method.

Targets: the 50 fix types of step 19e (results/kg_v2/fixtypes/) after DROPPING the generic types FT01, FT17, FT42, FT44, FT47, FT48 (closing phrases) and FT07, FT49, FT50 (survey templates): a ticket of such
a type has no fix-type label (it is not a query of the fix-type target and adds no FIXED_BY edge); the other 41 types are kept. The support team (assignment group, 205 teams) is the second target.
Edges: RAISED, ABOUT, FIXED_BY, HANDLED_BY, SEEN_IN, UNUSUAL_IN, HAS_INSTALLED for drivers only, and a new TICKET_MODEL (each past ticket to the hardware model of its PC); SIMILAR_TO, IN_GROUP and the PC-model
link are dropped. A graph holds only tickets resolved before its alert day.
"""

from __future__ import annotations

import copy
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import scipy.sparse as sp

from ew import algos
from ew.compare_v1 import settings as S
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.kg import evaluate as EV
from ew.kg import graph as G0
from ew.kg_v2 import context as CX
from ew.kg_v2 import targets as TG2

GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
KINDS = ["fixtype", "team"]
READOUT = {"fixtype": "fix", "team": "team"}


class DayCtx(CX.DayContext):
    """kg_v2's DayContext with the dated own-last label and the positions of the PC's own past tickets."""

    def __init__(self, inp, day, graph=None):
        super().__init__(inp, day, graph)
        order = np.argsort(self.resolved, kind="stable")
        self._own_dated: Dict[Tuple[int, int], Tuple[int, np.datetime64]] = {}
        self._by_pc: Dict[int, List[int]] = {}
        for r in range(len(self.pt)):
            self._by_pc.setdefault(int(self.pc[r]), []).append(r)
        for r in order:
            if self.lab[r] < 0:
                continue
            for i in np.flatnonzero(self.flags[r]):
                self._own_dated[(int(self.pc[r]), int(i))] = (int(self.lab[r]), self.resolved[r])

    def own_last_dated(self, pc: int, issue: int):
        return self._own_dated.get((pc, issue), (-1, np.datetime64("1900-01-01")))

    def own_positions(self, pc: int, issue: int) -> np.ndarray:
        rows = self._by_pc.get(pc, [])
        if not rows:
            return np.zeros(0, dtype=np.int64)
        rows = np.asarray(rows)
        same = rows[self.flags[rows, issue]]
        return same if len(same) else rows


class GraphC(G0.GraphD):
    """The redesigned graph of one alert day (see the module docstring)."""

    def __init__(self, inp, day, present_drivers: np.ndarray, fam_pc: np.ndarray, half_life: Optional[float]):
        t0 = time.time()
        self.inp, self.day = inp, pd.Timestamp(day)
        n_pc, n_model, n_issue = len(inp.pcs), len(inp.models), S.K
        past = inp.resolved < np.datetime64(self.day)
        self.past = past
        pt = np.flatnonzero(past)
        self.pt = pt
        n_t = len(pt)
        age = (np.datetime64(self.day) - inp.resolved[pt]).astype("timedelta64[s]").astype(float) / 86400.0
        w_t = np.ones(n_t) if half_life is None else 0.5 ** (age / float(half_life))
        self.w_t = w_t
        fixes = inp.classes
        off, o = {}, 0
        for name, n in (("pc", n_pc), ("model", n_model), ("issue", n_issue), ("ticket", n_t), ("fix", len(fixes)), ("team", len(inp.teams)), ("software", present_drivers.shape[1]), ("family", len(inp.families))):
            off[name] = (o, o + n)
            o += n
        self.off, self.n = off, o
        src, dst, wt = [], [], []

        def add(a, b, w):
            a = np.asarray(a, dtype=np.int64)
            b = np.broadcast_to(np.asarray(b, dtype=np.int64), a.shape)
            w_ = np.broadcast_to(np.asarray(w, dtype=float), a.shape)
            ok = (a >= 0) & (b >= 0)
            src.append(a[ok]), dst.append(b[ok]), wt.append(w_[ok])

        pc_node = np.array([off["pc"][0] + inp.pc_ix[p] for p in inp.pc_of[pt]])
        tk_node = off["ticket"][0] + np.arange(n_t)
        add(pc_node, tk_node, w_t)                                                                          # RAISED
        for i in range(S.K):                                                                                # ABOUT
            m = inp.flags[pt, i]
            add(tk_node[m], off["issue"][0] + i, w_t[m])
        fx = np.array([fixes.index(f) if f in fixes else -1 for f in inp.fix[pt]], dtype=np.int64)
        add(tk_node, np.where(fx >= 0, off["fix"][0] + fx, -1), w_t)                                         # FIXED_BY
        add(tk_node, np.where(inp.team_of[pt] >= 0, off["team"][0] + inp.team_of[pt], -1), w_t)              # HANDLED_BY
        tm = inp.model_of[np.array([inp.pc_ix[p] for p in inp.pc_of[pt]], dtype=np.int64)]
        add(tk_node, np.where(tm >= 0, off["model"][0] + tm, -1), w_t)                                       # TICKET_MODEL
        add([off["issue"][0] + i for i, f in inp.seen_in], [off["family"][0] + f for i, f in inp.seen_in], 1.0)   # SEEN_IN
        for j in range(2):                                                                                  # UNUSUAL_IN now and at each past ticket
            f = fam_pc[:, j]
            add(off["pc"][0] + np.arange(n_pc), np.where(f >= 0, off["family"][0] + f, -1), 1.0)
            ft = inp.fam_state[pt, j]
            add(pc_node, np.where(ft >= 0, off["family"][0] + ft, -1), w_t)
        pi, si = np.nonzero(present_drivers > 0)                                                            # HAS_INSTALLED, drivers only
        add(off["pc"][0] + pi, off["software"][0] + si, 1.0)
        s, d, w = np.concatenate(src), np.concatenate(dst), np.concatenate(wt)
        self.src, self.dst, self.w = s, d, w
        A = sp.coo_matrix((np.concatenate([w, w]), (np.concatenate([s, d]), np.concatenate([d, s]))), shape=(o, o)).tocsr()
        deg = np.asarray(A.sum(1)).ravel()
        self.deg = deg
        self.P = sp.diags(1.0 / np.maximum(deg, 1e-300)) @ A
        self.PT = self.P.T.tocsr()
        self.max_resolved = inp.resolved[pt].max() if n_t else None
        self.build_seconds = time.time() - t0


class World:
    def __init__(self, log=S.log, fix_override=None, drop_generic=True):
        t0 = time.time()
        self.log = log
        self.ctx = EV.Ctx(log)
        D = self.ctx.D
        self.D = D
        T2 = TG2.build(D)
        ft = T2["fixtype"]
        if fix_override is not None:                                    # improve_v1 (S7): another fix-type label over the same tickets
            ft = fix_override(D, ft)
        drop = GENERIC if drop_generic else []
        labels = np.array([None if (x is None or x in drop) else x for x in ft.labels], dtype=object)
        keep = [c for c in ft.classes if c not in drop]
        self.fix_clean = TG2.Target("fixtype_clean", labels, keep)
        self.team_t = T2["team"]
        self.generic_report = self._generic_report(ft) if drop_generic and fix_override is None else None
        pcs_all = list(dict.fromkeys(D.t["pc"].to_numpy()[D.target]))
        self.base = G0.Inputs(D, self.ctx.gid, pcs_all, lambda pc_of, sat: self.ctx.why.top2(pc_of, sat), None, log)
        b = self.base
        self.team_t.classes = list(b.teams)

        def relabel(lab, classes):
            inp = copy.copy(b)
            inp.fix = lab[b.rows]
            inp.classes = list(classes)
            return inp
        self.inp = {"fixtype": relabel(self.fix_clean.labels, self.fix_clean.classes), "team": relabel(self.team_t.labels, self.team_t.classes)}
        self.target = {"fixtype": self.fix_clean, "team": self.team_t}
        self._ctx: Dict[Tuple, DayCtx] = {}
        self._graph: Dict[Tuple, GraphC] = {}
        self._day: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
        self._con = None
        self.half_life_default = 90.0
        log(f"KG world built in {time.time() - t0:.0f} s: {len(b.rows):,} candidate tickets, {len(b.pcs):,} PCs, {len(b.models)} models, {len(b.teams)} teams, {len(keep)} fix types kept")

    def _generic_report(self, ft) -> pd.DataFrame:
        rows = []
        D = self.D
        res = (D.t["resolved"].notna() & (D.t["resolved"] < S.END_VAL)).to_numpy() & D.target
        lab = np.array(ft.labels, dtype=object)
        n_notes = int(sum(x is not None for x in lab[res]))
        for g in GENERIC:
            rows.append({"fix_type": g, "tickets": int(sum(x == g for x in lab[res])), "share_of_tickets_with_a_fix_type": float(sum(x == g for x in lab[res]) / max(n_notes, 1))})
        out = pd.DataFrame(rows)
        out.loc[len(out)] = {"fix_type": "all dropped types", "tickets": int(out["tickets"].sum()), "share_of_tickets_with_a_fix_type": float(out["tickets"].sum() / max(n_notes, 1))}
        return out

    # ---------------------------------------------------------------------------------------------- per day
    def day_state(self, day) -> Tuple[np.ndarray, np.ndarray]:
        key = str(pd.Timestamp(day).date())
        if key not in self._day:
            from ew.direct_daily import features as F
            from ew.frame_v3b import static as SC
            if self._con is None:
                self._con = F.connect()
            rows = pd.DataFrame({"pc_key": self.base.pcs, "ref_day": pd.Timestamp(day)})
            present = np.nan_to_num(SC.presence(rows, 1, self._con).to_numpy(float), nan=0.0)
            fam_pc = self.ctx.why.top2(self.base.pcs, np.full(len(self.base.pcs), pd.Timestamp(day)))
            self._day[key] = (present[:, 100:200], fam_pc)              # columns 100-199: the 100 most common drivers
        return self._day[key]

    def graph(self, day, half_life: Optional[float]) -> GraphC:
        key = (str(pd.Timestamp(day).date()), half_life)
        if key not in self._graph:
            pres, fam_pc = self.day_state(day)
            g = GraphC(self.inp["fixtype"], day, pres, fam_pc, half_life)
            g.fam_pc = fam_pc
            self._graph[key] = g
        return self._graph[key]

    def context(self, kind: str, day) -> DayCtx:
        key = (kind, str(pd.Timestamp(day).date()))
        if key not in self._ctx:
            c = DayCtx(self.inp[kind], day)
            c.readout = READOUT[kind]
            self._ctx[key] = c
        return self._ctx[key]

    # ---------------------------------------------------------------------------------------------- scoring
    def score(self, method: str, params: Dict[str, Any], kind: str, Q: pd.DataFrame, log=None) -> np.ndarray:
        """Scores [queries, labels] of a method for queries Q (columns pc (key), issue, day)."""
        base = self.base
        n_lab = len(self.target[kind].classes)
        out = np.zeros((len(Q), n_lab), dtype=np.float32)
        name = {"B1": "popularity", "B2": "popularity_model", "B3": "own_last_lookback", "PR": "pagerank_design"}[method]
        pcix_all = np.array([base.pc_ix[p] for p in Q["pc"]])
        for day, idx in Q.groupby("day").groups.items():
            idx = np.asarray(idx)
            day = pd.Timestamp(day)
            c = self.context(kind, day)
            pcix = pcix_all[idx]
            q = {"pc": pcix, "issue": Q["issue"].to_numpy()[idx].astype(int), "model": base.model_of[pcix]}
            if method == "PR":
                hl = params["half_life"]
                g = self.graph(day, hl)
                c.graph = g
                q["fam"] = g.fam_pc[pcix]
            r = algos.build("kg", name, self._plug_params(method, params), S.SEED).fit(c, day)
            out[idx] = r.score(q)
        return out

    @staticmethod
    def _plug_params(method: str, p: Dict[str, Any]) -> Dict[str, Any]:
        if method == "B1":
            return None
        if method == "B2":
            return {"min_tickets": int(p["min_tickets"])}
        if method == "B3":
            return {"lookback_days": p["lookback_days"], "min_tickets": 10}
        return {"alpha": float(p["alpha"]), "w_hist": float(p["w_hist"]), "w_model": float(p["w_model"])}


def hit_arrays(scores: np.ndarray, true: np.ndarray) -> Dict[str, np.ndarray]:
    from ew.kg_v2 import evaluate as E2
    return E2.hit_arrays(scores, true)
