"""GraphH (step 21-L): GraphC with one change. For alert day d the PC, support-team and hardware-model nodes exist only when a ticket of the 8 issues was resolved before d (the same cut as the ticket nodes):
a PC is a node when it has a past ticket, a team when a past ticket was handled by it, a hardware model when the PC of a past ticket has it. The PC, the team and the model links (RAISED, HANDLED_BY, TICKET_MODEL,
HAS_INSTALLED, UNUSUAL_IN now) follow the nodes. Everything else is GraphC (ticket recency 0.5^(age/90), seeds, restart, 41 fix types, 100 drivers, 12 reading families).

The scored PC, when it is not already a node, is added at query time with its driver links (presence in the week before d) and its two unusual-family links (readings before d), seeded as in GraphC (PC 1, issue 1,
2 families 1 each, hardware model w_model when that model is a node, own past tickets: none, the PC has no past ticket), and removed again. It is done exactly, per query, without rebuilding the graph: the
walk on column k uses the degrees of the graph plus that query's own PC, see GraphH.pagerank. A hardware model that is no node (no past ticket on it) cannot be seeded: its seed is left out before the seeds are
normalised (in GraphC that seed sat on an isolated node).
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import scipy.sparse as sp

from ew.compare_v1 import kgw as KW
from ew.compare_v1 import settings as S

BATCH = 400
LINKS = [("pc", "ticket", "RAISED"), ("ticket", "issue", "ABOUT"), ("ticket", "fix", "FIXED_BY"), ("ticket", "team", "HANDLED_BY"), ("ticket", "model", "TICKET_MODEL"), ("issue", "family", "SEEN_IN"),
         ("pc", "family", "UNUSUAL_IN"), ("pc", "software", "HAS_INSTALLED")]
NODE_NAME = {"pc": "PC", "model": "hardware model", "issue": "issue", "ticket": "past ticket", "fix": "fix type", "team": "team", "software": "driver", "family": "reading family"}


class GraphH:
    def __init__(self, inp, day, present_drivers: np.ndarray, fam_pc: np.ndarray, half_life: Optional[float], extra_pcs: Sequence[int] = ()):
        """extra_pcs: PCs (index into inp.pcs) added as ordinary nodes; used only by the exactness test, never by scoring."""
        t0 = time.time()
        self.inp, self.day = inp, pd.Timestamp(day)
        d64 = np.datetime64(self.day)
        n_pc, n_model, n_issue = len(inp.pcs), len(inp.models), S.K
        pt = np.flatnonzero(inp.resolved < d64)
        self.pt, n_t = pt, len(pt)
        age = (d64 - inp.resolved[pt]).astype("timedelta64[s]").astype(float) / 86400.0
        w_t = np.ones(n_t) if half_life is None else 0.5 ** (age / float(half_life))
        self.w_t = w_t
        pc_g = np.array([inp.pc_ix[p] for p in inp.pc_of[pt]], dtype=np.int64)
        tm_g = inp.model_of[pc_g]
        tt_g = inp.team_of[pt]
        self.pc_nodes = np.union1d(np.unique(pc_g), np.asarray(list(extra_pcs), dtype=np.int64))
        self.model_nodes = np.unique(tm_g[tm_g >= 0])
        self.team_nodes = np.unique(tt_g[tt_g >= 0])
        self.pc_map = np.full(n_pc, -1, dtype=np.int64)
        self.pc_map[self.pc_nodes] = np.arange(len(self.pc_nodes))
        self.model_map = np.full(n_model, -1, dtype=np.int64)
        self.model_map[self.model_nodes] = np.arange(len(self.model_nodes))
        n_teams = len(inp.teams)
        self.team_map = np.full(n_teams, -1, dtype=np.int64)
        self.team_map[self.team_nodes] = np.arange(len(self.team_nodes))
        fixes = inp.classes
        sizes = (("pc", len(self.pc_nodes)), ("model", len(self.model_nodes)), ("issue", n_issue), ("ticket", n_t), ("fix", len(fixes)), ("team", len(self.team_nodes)), ("software", present_drivers.shape[1]),
                 ("family", len(inp.families)))
        off, o = {}, 0
        for name, n in sizes:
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

        pc_node = off["pc"][0] + self.pc_map[pc_g]
        tk_node = off["ticket"][0] + np.arange(n_t)
        add(pc_node, tk_node, w_t)                                                                          # RAISED
        for i in range(S.K):                                                                                # ABOUT
            m = inp.flags[pt, i]
            add(tk_node[m], off["issue"][0] + i, w_t[m])
        fx = np.array([fixes.index(f) if f in fixes else -1 for f in inp.fix[pt]], dtype=np.int64)
        add(tk_node, np.where(fx >= 0, off["fix"][0] + fx, -1), w_t)                                         # FIXED_BY
        add(tk_node, np.where(tt_g >= 0, off["team"][0] + self.team_map[np.maximum(tt_g, 0)], -1), w_t)      # HANDLED_BY
        add(tk_node, np.where(tm_g >= 0, off["model"][0] + self.model_map[np.maximum(tm_g, 0)], -1), w_t)    # TICKET_MODEL
        add([off["issue"][0] + i for i, f in inp.seen_in], [off["family"][0] + f for i, f in inp.seen_in], 1.0)   # SEEN_IN
        npc = np.arange(len(self.pc_nodes))
        for j in range(2):                                                                                  # UNUSUAL_IN now (PC nodes only) and at each past ticket
            f = fam_pc[self.pc_nodes, j]
            add(off["pc"][0] + npc, np.where(f >= 0, off["family"][0] + f, -1), 1.0)
            ft = inp.fam_state[pt, j]
            add(pc_node, np.where(ft >= 0, off["family"][0] + ft, -1), w_t)
        pi, si = np.nonzero(present_drivers[self.pc_nodes] > 0)                                             # HAS_INSTALLED, drivers only, PC nodes only
        add(off["pc"][0] + pi, off["software"][0] + si, 1.0)
        s, d, w = np.concatenate(src), np.concatenate(dst), np.concatenate(wt)
        self.src, self.dst, self.w = s, d, w
        self.A = sp.coo_matrix((np.concatenate([w, w]), (np.concatenate([s, d]), np.concatenate([d, s]))), shape=(o, o)).tocsr()
        self.deg = np.asarray(self.A.sum(1)).ravel()
        self.invd = np.where(self.deg > 0, 1.0 / np.maximum(self.deg, 1e-300), 0.0)
        P = sp.diags(self.invd) @ self.A                                                                    # row-stochastic walk; used by the plain PageRank (exactness test)
        self.PT = P.T.tocsr()
        self.max_resolved = inp.resolved[pt].max() if n_t else None
        self.fam_pc, self.present = fam_pc, present_drivers
        self.build_seconds = time.time() - t0
        self.assert_no_future()

    # ---------------------------------------------------------------------------------------------- the date test
    def assert_no_future(self) -> None:
        """No node, link or count of this graph uses a ticket opened or resolved on or after the day."""
        inp, pt = self.inp, self.pt
        d64 = np.datetime64(self.day)
        assert (inp.resolved[pt] < d64).all(), "a ticket node was resolved on or after the day"
        assert (inp.opened[pt] < d64).all(), "a ticket node was opened on or after the day"
        assert (np.asarray(inp.sat)[pt] < d64).all(), "the reading state of a past ticket is from a Saturday on or after the day"
        out = ~np.isin(np.arange(len(inp.resolved)), pt)
        assert (inp.resolved[out] >= d64).all(), "a ticket resolved before the day is missing"
        pc_t = np.unique(np.array([inp.pc_ix[p] for p in inp.pc_of[pt]], dtype=np.int64))
        assert set(self.pc_nodes.tolist()) >= set(pc_t.tolist()), "a PC with a past ticket is no node"
        # every node of the three kinds is justified by a past ticket (extra_pcs excepted: they are the added query PCs)
        tm = inp.model_of[np.array([inp.pc_ix[p] for p in inp.pc_of[pt]], dtype=np.int64)]
        assert set(self.model_nodes.tolist()) == set(np.unique(tm[tm >= 0]).tolist()), "hardware-model nodes differ from the models of the past tickets"
        assert set(self.team_nodes.tolist()) == set(np.unique(inp.team_of[pt][inp.team_of[pt] >= 0]).tolist()), "team nodes differ from the teams of the past tickets"
        # edges: all ticket-block endpoints are in range, and the number of ticket nodes is the number of past tickets
        a, b = self.off["ticket"]
        assert b - a == len(pt)
        for arr in (self.src, self.dst):
            assert arr.min() >= 0 and arr.max() < self.n

    # ---------------------------------------------------------------------------------------------- sizes
    def node_counts(self) -> Dict[str, int]:
        return {NODE_NAME[n]: int(b - a) for n, (a, b) in self.off.items()}

    def link_counts(self) -> Dict[str, int]:
        return link_counts(self)

    # ---------------------------------------------------------------------------------------------- PageRank with one added PC per column
    def pagerank(self, seeds: np.ndarray, alpha: float, max_iter: int, tol: float, extra: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]] = None) -> np.ndarray:
        """Personalised PageRank, columns = queries, x = (1 - alpha) P^T x + alpha seeds, as in GraphC. seeds [n + 1, B]: the last row is the query's added PC. extra = (rows, cols, weights): the links of the added PC
        of each column (node rows, column, weight); a column without an added PC has none. In the column's graph every linked node has its degree raised by the link weight and the added PC has the degree
        sum(weights): the same walk as on the graph with that PC built in, without building it."""
        n = self.n
        x = seeds.astype(float, copy=True)
        B = x.shape[1]
        if extra is not None and len(extra[0]):
            R, C, Wt = extra
            inv_new = 1.0 / (self.deg[R] + Wt)
            dE = np.bincount(C, weights=Wt, minlength=B)
            invE = np.where(dE > 0, 1.0 / np.maximum(dE, 1e-300), 0.0)
        else:
            R = C = Wt = None
        for _ in range(max_iter):
            y = x[:n] * self.invd[:, None]
            if R is not None:
                y[R, C] = x[R, C] * inv_new
            z = self.A @ y
            nx = np.empty_like(x)
            if R is not None:
                z[R, C] += (x[n] * invE)[C] * Wt
                ze = np.bincount(C, weights=Wt * y[R, C], minlength=B)
            else:
                ze = 0.0
            nx[:n] = (1 - alpha) * z + alpha * seeds[:n]
            nx[n] = (1 - alpha) * ze + alpha * seeds[n]
            if np.abs(nx - x).max() < tol:
                x = nx
                break
            x = nx
        return x

    def pagerank_plain(self, seeds: np.ndarray, alpha: float, max_iter: int, tol: float) -> np.ndarray:
        """The same walk on the built graph (GraphC's own iteration); seeds [n, B]."""
        x = seeds.copy()
        for _ in range(max_iter):
            nx_ = (1 - alpha) * (self.PT @ x) + alpha * seeds
            if np.abs(nx_ - x).max() < tol:
                x = nx_
                break
            x = nx_
        return x


def link_counts(g) -> Dict[str, int]:
    """Links of a GraphC or GraphH by type (the block pair of their two ends), PC -> driver on its own."""
    names = list(g.off)
    starts = np.array([g.off[n][0] for n in names])
    blk = lambda x: np.array(names)[np.searchsorted(starts, x, side="right") - 1]
    sb, db = blk(g.src), blk(g.dst)
    cnt = {}
    for a, b, name in LINKS:
        cnt[name] = int(((sb == a) & (db == b)).sum())
    assert sum(cnt.values()) == len(g.src), "an edge fell in no link type"
    return cnt


class WorldH(KW.World):
    """KW.World plus GraphH graphs and their scoring of PageRank queries. The B1, B2, B3 code paths of KW.World are used untouched."""

    @classmethod
    def light(cls, log=S.log, con=None):
        """The world without the evaluation frame (nothing is scored): what the graph needs."""
        import copy
        from types import SimpleNamespace
        from ew.kg import graph as G0
        from ew.kg import groups as GR
        from ew.kg import query as QU
        from ew.kg_v2 import targets as TG2
        D = GR.Data()
        gid = np.load(GR.gdir() / "gid.npy")
        why = QU.Why()
        w = cls.__new__(cls)
        w.log, w.ctx, w.D = log, SimpleNamespace(D=D, gid=gid, why=why), D
        ft = TG2.build(D)["fixtype"]
        labels = np.array([None if (x is None or x in KW.GENERIC) else x for x in ft.labels], dtype=object)
        keep = [c for c in ft.classes if c not in KW.GENERIC]
        pcs_all = list(dict.fromkeys(D.t["pc"].to_numpy()[D.target]))
        w.base = G0.Inputs(D, gid, pcs_all, lambda pc_of, sat: why.top2(pc_of, sat), None, log)
        inp = copy.copy(w.base)
        inp.fix = labels[w.base.rows]
        inp.classes = list(keep)
        w.inp = {"fixtype": inp}
        w._ctx, w._graph, w._day, w._graph_h = {}, {}, {}, {}
        w._con = con
        return w

    def graph_h(self, day, half_life: Optional[float]) -> GraphH:
        if not hasattr(self, "_graph_h"):
            self._graph_h = {}
        key = (str(pd.Timestamp(day).date()), half_life)
        if key not in self._graph_h:
            pres, fam_pc = self.day_state(day)
            self._graph_h[key] = GraphH(self.inp["fixtype"], day, pres, fam_pc, half_life)
        return self._graph_h[key]

    # ---------------------------------------------------------------------------------------------- seeds and scoring
    def _batch(self, g: GraphH, c, pcix: np.ndarray, issue: np.ndarray, p: Dict[str, Any]) -> Tuple[np.ndarray, Tuple[np.ndarray, np.ndarray, np.ndarray]]:
        base = self.base
        n = g.n
        wh, wm = float(p["w_hist"]), float(p["w_model"])
        X = np.zeros((n + 1, len(pcix)))
        R, C, Wt = [], [], []
        off = g.off
        for k in range(len(pcix)):
            pc, iss = int(pcix[k]), int(issue[k])
            w: Dict[int, float] = {}
            if g.pc_map[pc] >= 0:
                w[off["pc"][0] + int(g.pc_map[pc])] = 1.0
            else:                                                       # the scored PC is added for this query: its row is n
                w[n] = 1.0
                nb: Dict[int, float] = {}
                for s_ in np.flatnonzero(g.present[pc] > 0):
                    nb[off["software"][0] + int(s_)] = nb.get(off["software"][0] + int(s_), 0.0) + 1.0
                for f in g.fam_pc[pc]:
                    if f >= 0:
                        nb[off["family"][0] + int(f)] = nb.get(off["family"][0] + int(f), 0.0) + 1.0
                R.append(np.fromiter(nb.keys(), dtype=np.int64, count=len(nb)))
                C.append(np.full(len(nb), k, dtype=np.int64))
                Wt.append(np.fromiter(nb.values(), dtype=float, count=len(nb)))
            w[off["issue"][0] + iss] = 1.0
            m = int(base.model_of[pc])
            if m >= 0 and g.model_map[m] >= 0:
                w[off["model"][0] + int(g.model_map[m])] = wm
            for f in g.fam_pc[pc]:
                if f >= 0:
                    w[off["family"][0] + int(f)] = w.get(off["family"][0] + int(f), 0.0) + 1.0
            own = c.own_positions(pc, iss)
            if len(own) and g.pc_map[pc] >= 0:
                for q_ in own:
                    w[off["ticket"][0] + int(q_)] = wh / len(own)
            tot = sum(w.values())
            for node, v in w.items():
                X[node, k] = v / tot
        ex = (np.concatenate(R), np.concatenate(C), np.concatenate(Wt)) if R else (np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0))
        return X, ex

    def score_pr_h(self, Q: pd.DataFrame, params: Dict[str, Dict[str, Any]], log=None) -> Dict[str, np.ndarray]:
        """GraphH PageRank scores {kind: [queries, labels]} for queries Q (columns pc (key), issue, day); params = chosen setting per kind. Kinds with the same setting share one walk."""
        from ew import algos
        base = self.base
        kinds = list(params)
        outs = {k: np.zeros((len(Q), len(self.target[k].classes)), dtype=np.float32) for k in kinds}
        pcix_all = np.array([base.pc_ix[p] for p in Q["pc"]])
        issue_all = Q["issue"].to_numpy().astype(int)
        by_set: Dict[Tuple, List[str]] = {}
        full = {k: algos.build("kg", "pagerank_design", self._plug_params("PR", params[k]), S.SEED).params for k in kinds}
        for k in kinds:
            by_set.setdefault((params[k]["half_life"], full[k]["alpha"], full[k]["w_hist"], full[k]["w_model"], full[k]["max_iter"], full[k]["tolerance"]), []).append(k)
        t0 = time.time()
        nq = 0
        for (hl, alpha, wh, wm, mi, tol), ks in by_set.items():
            for day, idx in Q.groupby("day").groups.items():
                idx = np.asarray(idx)
                day = pd.Timestamp(day)
                g = self.graph_h(day, hl)
                c = self.context(ks[0], day)
                assert g.max_resolved is None or g.max_resolved < np.datetime64(day)
                for s in range(0, len(idx), BATCH):
                    sub = idx[s:s + BATCH]
                    X, ex = self._batch(g, c, pcix_all[sub], issue_all[sub], {"w_hist": wh, "w_model": wm})
                    x = g.pagerank(X, float(alpha), int(mi), float(tol), ex)
                    for k in ks:
                        a, b = g.off["fix" if k == "fixtype" else "team"]
                        blk = x[a:b].T
                        if k == "team":                                   # absent teams (no past ticket) score 0
                            full_ = np.zeros((len(sub), len(self.target[k].classes)))
                            full_[:, g.team_nodes] = blk
                            blk = full_
                        outs[k][sub] = blk
                nq += len(idx)
            if log:
                log(f"  GraphH PageRank [{'+'.join(ks)}] alpha {alpha} half-life {hl}: {nq:,} queries in {time.time() - t0:.0f} s")
        return outs
