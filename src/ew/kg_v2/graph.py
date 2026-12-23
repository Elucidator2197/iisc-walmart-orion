"""The typed graph of kg_v1 with two additions for kg_v2: a set of edge types left out (the ablation) and the build time. Same nodes, same edge types, same weights (ew.kg.graph.GraphD); the label nodes
("fix" block) are the labels of the target (11 resolution classes or fix types; for the team target the team nodes are read). Built for one alert day from tickets resolved before it only."""

from __future__ import annotations

import time
from typing import Iterable

import numpy as np
import pandas as pd
import scipy.sparse as sp

from ew.kg import graph as G0
from ew.kg_v2 import settings as S

EDGE_TYPES = G0.EDGE_TYPES
ABLATE = ["HAS_INSTALLED", "SIMILAR_TO", "UNUSUAL_IN", "IS_MODEL", "HANDLED_BY", "IN_GROUP"]


class GraphV2(G0.GraphD):
    def __init__(self, inp, day, present, fam_pc, half_life: float = 90.0, vector_edges: bool = True, drop: Iterable[str] = ()):
        t0 = time.time()
        drop = set(drop)
        if "SIMILAR_TO" in drop:
            vector_edges = False
        self.drop = drop
        self.inp, self.day = inp, pd.Timestamp(day)
        n_pc, n_model, n_issue = len(inp.pcs), len(inp.models), S.K
        past = inp.resolved < np.datetime64(self.day)
        self.past = past
        pt = np.flatnonzero(past)
        self.pt = pt
        n_t = len(pt)
        age = (np.datetime64(self.day) - inp.resolved[pt]).astype("timedelta64[s]").astype(float) / 86400.0
        w_t = 0.5 ** (age / half_life)
        self.w_t = w_t
        fixes = inp.classes
        n_fix, n_team, n_sw, n_fam, n_grp = len(fixes), len(inp.teams), 200, len(inp.families), inp.n_groups
        off, o = {}, 0
        for name, n in (("pc", n_pc), ("model", n_model), ("issue", n_issue), ("ticket", n_t), ("fix", n_fix), ("team", n_team), ("software", n_sw), ("family", n_fam), ("group", n_grp)):
            off[name] = (o, o + n)
            o += n
        self.off, self.n = off, o
        src, dst, wt, typ, blk = [], [], [], [], []

        def add(t: str, a, b, w, bl=None):
            if t in drop:
                return
            a = np.asarray(a, dtype=np.int64)
            b = np.broadcast_to(np.asarray(b, dtype=np.int64), a.shape)
            w_ = np.broadcast_to(np.asarray(w, dtype=float), a.shape)
            ok = (a >= 0) & (b >= 0)
            src.append(a[ok]), dst.append(b[ok]), wt.append(w_[ok])
            typ.append(np.full(int(ok.sum()), EDGE_TYPES.index(t), dtype=np.int8))
            blk.append(np.full(int(ok.sum()), -1, dtype=np.int8) if bl is None else np.asarray(bl)[ok].astype(np.int8))

        pc_node = np.array([off["pc"][0] + inp.pc_ix[p] for p in inp.pc_of[pt]])
        tk_node = off["ticket"][0] + np.arange(n_t)
        bl_t = inp.block[pt]
        add("IS_MODEL", off["pc"][0] + np.arange(n_pc), np.where(inp.model_of >= 0, off["model"][0] + inp.model_of, -1), 1.0)
        pi, si = np.nonzero(present > 0)
        add("HAS_INSTALLED", off["pc"][0] + pi, off["software"][0] + si, 1.0)
        add("RAISED", pc_node, tk_node, w_t, bl_t)
        for j in range(2):
            f = fam_pc[:, j]
            add("UNUSUAL_IN", off["pc"][0] + np.arange(n_pc), np.where(f >= 0, off["family"][0] + f, -1), 1.0)
            ft = inp.fam_state[pt, j]
            add("UNUSUAL_IN", pc_node, np.where(ft >= 0, off["family"][0] + ft, -1), w_t, bl_t)
        for i in range(S.K):
            m = inp.flags[pt, i]
            add("ABOUT", tk_node[m], off["issue"][0] + i, w_t[m], bl_t[m])
            g = inp.gid[pt, i]
            m2 = m & (g >= 0)
            add("IN_GROUP", tk_node[m2], off["group"][0] + g[m2], w_t[m2], bl_t[m2])
        fx = np.array([fixes.index(f) if f in fixes else -1 for f in inp.fix[pt]], dtype=np.int64)
        add("FIXED_BY", tk_node, np.where(fx >= 0, off["fix"][0] + fx, -1), w_t, bl_t)
        add("HANDLED_BY", tk_node, np.where(inp.team_of[pt] >= 0, off["team"][0] + inp.team_of[pt], -1), w_t, bl_t)
        add("SEEN_IN", [off["issue"][0] + i for i, f in inp.seen_in], [off["family"][0] + f for i, f in inp.seen_in], 1.0)
        if vector_edges and inp.vec_sim is not None:
            i_, j_, c_ = inp.vec_sim
            pos = np.full(len(inp.rows), -1, dtype=np.int64)
            pos[pt] = np.arange(n_t)
            a, b = pos[i_], pos[j_]
            ok = (a >= 0) & (b >= 0)
            add("SIMILAR_TO", off["ticket"][0] + a[ok], off["ticket"][0] + b[ok], c_[ok] * w_t[a[ok]], bl_t[a[ok]])
        s, d, w = np.concatenate(src), np.concatenate(dst), np.concatenate(wt)
        self.typ, self.blk = np.concatenate(typ), np.concatenate(blk)
        self.src, self.dst, self.w = s, d, w
        A = sp.coo_matrix((np.concatenate([w, w]), (np.concatenate([s, d]), np.concatenate([d, s]))), shape=(o, o)).tocsr()
        deg = np.asarray(A.sum(1)).ravel()
        self.deg = deg
        self.P = sp.diags(1.0 / np.maximum(deg, 1e-300)) @ A
        self.PT = self.P.T.tocsr()
        self.max_resolved = inp.resolved[pt].max() if n_t else None
        self.build_seconds = time.time() - t0
