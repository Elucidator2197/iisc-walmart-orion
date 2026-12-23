"""Queries of the knowledge graph for alerts (kg_v1): the "why" families of a PC-day from mixed_v2, the graphs of the five validation Saturdays, PageRank for batches of alerts, the issue-popularity
baseline and the vector-neighbour retrieval (v5)."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.kg import graph as G
from ew.kg import groups as GR
from ew.kg import settings as S
from ew.kg import vectors as VC


# ------------------------------------------------------------------------------------------------ the "why" families of mixed_v2
class Why:
    """The two most unusual families of a PC on a day: the highest percentiles of its 12 family scores against the training distribution of each family (the scores the triggers read: mixed_v2
    trigger_scores.npy, the family score with the PC-days at the cap told apart); the same as the "why" of the mixed_v2 report."""

    def __init__(self):
        import os
        os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
        from ew.mixed import features as FT
        from ew.mixed import settings as MS
        from ew.mixed import triggers as TG
        assert MS.CONTEST == "mixed_v2", "set EW_MIXED_CONTEST=mixed_v2"
        self.store = FT.Store("trigger_scores")
        qp = S.sub("tickets") / "family_percentile_table.npy"
        if qp.exists():
            self.q = np.load(qp)
        else:
            self.q = TG.percentile_table(self.store.day_slice(0, MS.VAL_AD0 - 1))
            np.save(qp, self.q)
        self.families = self.store.families

    def top2(self, pc_key, day) -> np.ndarray:
        X = self.store.lookup(np.asarray(pc_key), pd.Series(pd.to_datetime(day))).astype(np.float64)
        out = np.full((len(X), 2), -1, dtype=np.int64)
        pct = np.full(X.shape, -1.0)
        for f in range(X.shape[1]):
            ok = ~np.isnan(X[:, f])
            pct[ok, f] = np.searchsorted(self.q[f], X[ok, f]) / self.q.shape[1]
        top = np.argsort(-pct, axis=1, kind="stable")[:, :2]
        has = (pct > -1).any(1)
        out[has] = top[has]
        out[has, 1] = np.where(pct[has, top[has, 1]] > -1, top[has, 1], -1)
        return out


# ------------------------------------------------------------------------------------------------ the pipeline
class Pipeline:
    def __init__(self, D: GR.Data, gid: np.ndarray, groupers, extra_pcs: List[str], why: Why, vec_sim, log=S.log):
        self.D, self.gid, self.groupers, self.why, self.log = D, gid, groupers, why, log
        t = D.t
        pcs_all = list(dict.fromkeys(list(t["pc"].to_numpy()[D.target]) + list(extra_pcs)))

        def fam_state(pc_of, sat):
            return why.top2(pc_of, sat)

        self.inp = G.Inputs(D, gid, pcs_all, fam_state, vec_sim, log)
        self.graphs: Dict[Tuple[str, bool], G.GraphD] = {}
        self.con = None

    def graph(self, day: pd.Timestamp, vector_edges: bool = True) -> G.GraphD:
        key = (str(pd.Timestamp(day).date()), vector_edges)
        if key not in self.graphs:
            from ew.direct_daily import features as F
            from ew.frame_v3b import static as SC
            t0 = time.time()
            inp = self.inp
            if self.con is None:
                self.con = F.connect()
            rows = pd.DataFrame({"pc_key": inp.pcs, "ref_day": pd.Timestamp(day)})
            pres = SC.presence(rows, 1, self.con)
            present = np.nan_to_num(pres.to_numpy(float), nan=0.0)
            fam_pc = self.why.top2(inp.pcs, np.full(len(inp.pcs), pd.Timestamp(day)))
            g = G.GraphD(inp, day, present, fam_pc, float(algos.spec("kg", "pagerank")["fixed"]["half_life_days"]), vector_edges)
            g.inp = inp
            g.fam_pc = fam_pc
            self.graphs[key] = g
            self.log(f"  graph for {key[0]} ({'with' if vector_edges else 'without'} vector edges): {g.n:,} nodes, {len(g.src):,} edges, {len(g.pt):,} past tickets, built in {time.time() - t0:.0f} s")
        return self.graphs[key]

    def ranker(self, day: pd.Timestamp, vector_edges: bool = True):
        g = self.graph(day, vector_edges)
        return algos.build("kg", "pagerank", None, S.SEED).fit(g, day)

    def query(self, q: pd.DataFrame, vector_edges: bool = True) -> Dict[str, Any]:
        """q: columns pc (key), issue (0..7), day (Timestamp). Returns fix scores [Q, fixes], group scores [Q, groups] and the 5 best past tickets about the issue ([Q, 5] rows of inp.rows, -1 none)."""
        assert isinstance(q.index, pd.RangeIndex), "reset the index of the queries"
        inp = self.inp
        Q = len(q)
        F = np.zeros((Q, len(inp.classes)))
        Gp = np.zeros((Q, inp.n_groups))
        TK = np.full((Q, 5), -1, dtype=np.int64)
        for day, idx in q.groupby("day").groups.items():
            idx = np.asarray(idx)
            r = self.ranker(day, vector_edges)
            g = r.graph
            pcix = np.array([inp.pc_ix[p] for p in q["pc"].to_numpy()[idx]])
            iss = q["issue"].to_numpy()[idx].astype(int)
            fam = g.fam_pc[pcix]
            for a in range(0, len(idx), 400):
                b = min(len(idx), a + 400)
                res = r.rank_batch(pcix[a:b], iss[a:b], fam[a:b])
                F[idx[a:b]] = res["fix"]
                Gp[idx[a:b]] = res["group"]
                tsc = res["ticket"]
                for j in range(b - a):
                    m = inp.flags[g.pt, iss[a + j]]
                    s = np.where(m, tsc[j], -1.0)
                    top = np.argsort(-s, kind="stable")[:5]
                    TK[idx[a + j]] = np.where(s[top] >= 0, g.pt[top], -1)
        return {"fix": F, "group": Gp, "tickets": TK}


# ------------------------------------------------------------------------------------------------ baselines
def popularity(inp: G.Inputs, q: pd.DataFrame) -> np.ndarray:
    """Counts of the fix classes among the tickets of the issue resolved before the day: [Q, fixes] (the issue's most common fixes first when sorted)."""
    out = np.zeros((len(q), len(inp.classes)))
    pos = {c: j for j, c in enumerate(inp.classes)}
    fixj = np.array([pos.get(f, -1) for f in inp.fix])
    for day, idx in q.groupby("day").groups.items():
        past = inp.resolved < np.datetime64(pd.Timestamp(day))
        for i in range(S.K):
            idx = np.asarray(idx)
            sel = idx[q["issue"].to_numpy()[idx] == i]
            if not len(sel):
                continue
            m = past & inp.flags[:, i] & (fixj >= 0)
            cnt = np.bincount(fixj[m], minlength=len(inp.classes)).astype(float)
            out[sel] = cnt
    return out


def rank_hit(scores: np.ndarray, true: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """hit@1, hit@3 and reciprocal rank of the true class index per row (ties by class order)."""
    order = np.argsort(-scores, axis=1, kind="stable")
    rank = np.empty_like(order)
    np.put_along_axis(rank, order, np.arange(scores.shape[1])[None, :].repeat(len(scores), 0), axis=1)
    r = rank[np.arange(len(true)), true]
    return r == 0, r < 3, 1.0 / (r + 1)
