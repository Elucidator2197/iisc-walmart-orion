"""The typed knowledge graph of kg_v1, built for one alert day d from tickets resolved BEFORE d only.

Node types: pc, model (hardware model), issue (8), ticket (a past ticket of the 8 issues), fix (fix class of step 0), team (assignment group), software (the 100 most common apps and the 100 most
common drivers of the fleet), family (12 detector families), group (incident group of the vector part).
Edge types (exactly these): IS_MODEL pc-model; HAS_INSTALLED pc-software (presence in the week before d); RAISED pc-ticket; UNUSUAL_IN pc-family (the PC's 2 most unusual families on d, and the
2 it had on the alert Saturday of each of its past tickets); ABOUT ticket-issue; FIXED_BY ticket-fix (known fixes only); HANDLED_BY ticket-team; SEEN_IN issue-family (configs/mixed_families.yaml);
IN_GROUP ticket-group; SIMILAR_TO ticket-older ticket (top 10 per ticket among tickets resolved before it, cosine >= 0.6; the vector edges).
Edges that come from a ticket exist only when the ticket was resolved before d and carry weight 0.5 ** (age / 90 days); the others weigh 1 (SIMILAR_TO: cosine x the recency of its newer ticket).
Edges are walked in both directions. Counts per type and per block (tickets opened before W22, in W22-W31, in W32-W36) are recorded.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import scipy.sparse as sp

from ew.core import paths
from ew.direct_daily import eligible as EL
from ew.kg import groups as GR
from ew.kg import settings as S
from ew.kg import tickets as T

NODE_TYPES = ["pc", "model", "issue", "ticket", "fix", "team", "software", "family", "group"]
EDGE_TYPES = ["IS_MODEL", "HAS_INSTALLED", "RAISED", "UNUSUAL_IN", "ABOUT", "FIXED_BY", "HANDLED_BY", "SEEN_IN", "IN_GROUP", "SIMILAR_TO"]
BLOCKS = ["before W22", "W22-W31 (train)", "W32-W36 (validation)"]


def ticket_block(wk: np.ndarray, year: np.ndarray) -> np.ndarray:
    return np.where((year < 2026) | (wk < S.TRAIN_WEEKS[0]), 0, np.where(wk <= S.TRAIN_WEEKS[1], 1, 2))


class Inputs:
    """Everything static: past tickets (target tickets with a vector), PCs, models, teams, fixes, groups, SEEN_IN, similar-ticket neighbours, family states of the tickets."""

    def __init__(self, D: GR.Data, gid: np.ndarray, extra_pcs: List[str], fam_state, vec_sim: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]] = None, log=S.log):
        self.D = D
        t = D.t
        m = D.target & D.has_vec & t["resolved"].notna().to_numpy()
        self.rows = np.flatnonzero(m)                                   # rows of the tickets table that can be past tickets
        r = self.rows
        self.pc_of = t["pc"].to_numpy()[r]
        self.resolved = t["resolved"].to_numpy()[r]
        self.opened = t["opened"].to_numpy()[r]
        self.flags = D.flags[r]
        self.fix = D.fix[r]
        self.team = t["assignment_group"].to_numpy(dtype=object)[r]
        self.block = ticket_block(D.wk[r], D.year[r])
        self.gid = gid[r]
        self.classes = list(D.keep)
        pcs = list(dict.fromkeys(list(self.pc_of) + [p for p in extra_pcs]))
        self.pcs = pcs
        self.pc_ix = {p: i for i, p in enumerate(pcs)}
        reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
        mod = reg.reindex(pcs).astype("object")
        mod = mod.where(mod.notna() & (mod.astype(str).str.strip() != ""), None)
        self.models = sorted(set(x for x in mod if x is not None))
        mix = {m_: i for i, m_ in enumerate(self.models)}
        self.model_of = np.array([mix[x] if x is not None else -1 for x in mod], dtype=np.int64)
        teams = sorted(set(x for x in self.team if x is not None))
        self.teams = teams
        tix = {x: i for i, x in enumerate(teams)}
        self.team_of = np.array([tix[x] if x is not None else -1 for x in self.team], dtype=np.int64)
        self.n_groups = int(gid.max()) + 1
        fam = S_families()
        self.families = list(fam["families"].keys())
        self.seen_in = [(i, f) for f, spec in enumerate(self.families) for i in fam["families"][spec]["issues"]]
        self.sat = ME_saturday(pd.Series(pd.to_datetime(self.opened)))
        self.fam_state = fam_state(self.pc_of, self.sat)                # [tickets, 2] family indices (-1 none): the PC's top 2 families on the ticket's alert Saturday
        self.vec_sim = vec_sim                                          # (ticket i, older ticket j, cosine) in the numbering of self.rows
        self.names = software_names()
        log(f"graph inputs: {len(self.rows):,} past-ticket candidates, {len(pcs):,} PCs, {len(self.models):,} hardware models, {len(teams):,} teams, {len(self.classes)} fix classes, {self.n_groups} groups, "
            f"{0 if vec_sim is None else len(vec_sim[0]):,} similar-ticket edges")


def S_families() -> Dict[str, Any]:
    import yaml
    return yaml.safe_load((paths.get_root() / "configs" / "mixed_families.yaml").read_text(encoding="utf-8"))


def ME_saturday(d: pd.Series):
    from ew.issue_b import measures as ME
    return ME.saturday_on_or_before(d.dt.normalize()).to_numpy()


def software_names() -> List[str]:
    from ew.frame_v3b import static as SC
    tn = SC.top_names()
    return [f"app:{tn['apps'][r]}" for r in range(1, 101)] + [f"driver:{tn['drivers'][r]}" for r in range(1, 101)]


def similar_edges(V: np.ndarray, resolved: np.ndarray, top: int = 10, min_cos: float = 0.6) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For every ticket (rows of V in any order) its `top` most similar tickets among those resolved earlier, cosine >= min_cos: (i, j, cosine) arrays."""
    n = len(V)
    order = np.argsort(resolved, kind="stable")
    rank = np.empty(n, dtype=np.int64)
    rank[order] = np.arange(n)
    ii, jj, cc = [], [], []
    chunk = 1500
    for a in range(0, n, chunk):
        b = min(n, a + chunk)
        sim = V[a:b] @ V.T
        earlier = resolved[None, :] < resolved[a:b, None]
        sim = np.where(earlier, sim, -1.0)
        k = min(top, n)
        idx = np.argpartition(-sim, k - 1, axis=1)[:, :k]
        val = np.take_along_axis(sim, idx, axis=1)
        ok = val >= min_cos
        r, c = np.nonzero(ok)
        ii.append(a + r)
        jj.append(idx[r, c])
        cc.append(val[r, c])
    return np.concatenate(ii), np.concatenate(jj), np.concatenate(cc).astype(np.float32)


class GraphD:
    """The graph for one alert day: node ranges, the symmetric weighted adjacency, edge counts."""

    def __init__(self, inp: Inputs, day: pd.Timestamp, present: np.ndarray, fam_pc: np.ndarray, half_life: float = 90.0, vector_edges: bool = True):
        """present: [PCs, 200] 0/1 presence of the top software in the week before the day; fam_pc: [PCs, 2] the PC's top-2 families on the day (-1 none)."""
        self.inp, self.day = inp, pd.Timestamp(day)
        n_pc, n_model, n_issue = len(inp.pcs), len(inp.models), S.K
        past = inp.resolved < np.datetime64(self.day)                  # tickets resolved before the day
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
        for j in range(2):                                            # the PC's families on the alert day (weight 1) and on the alert Saturday of each past ticket (recency weight)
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
            ok = (a >= 0) & (b >= 0)                                   # both resolved before the day (j is older than i, so a >= 0 implies b >= 0)
            add("SIMILAR_TO", off["ticket"][0] + a[ok], off["ticket"][0] + b[ok], c_[ok] * w_t[a[ok]], bl_t[a[ok]])
        s, d, w = np.concatenate(src), np.concatenate(dst), np.concatenate(wt)
        self.typ, self.blk = np.concatenate(typ), np.concatenate(blk)
        self.src, self.dst, self.w = s, d, w
        A = sp.coo_matrix((np.concatenate([w, w]), (np.concatenate([s, d]), np.concatenate([d, s]))), shape=(o, o)).tocsr()
        deg = np.asarray(A.sum(1)).ravel()
        self.deg = deg
        self.P = sp.diags(1.0 / np.maximum(deg, 1e-300)) @ A            # row-stochastic (walk); columns used through A.T @ x
        self.PT = self.P.T.tocsr()
        self.max_resolved = inp.resolved[pt].max() if n_t else None

    # ---------------------------------------------------------------------------------------------- counts
    def counts(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        nodes = []
        for name, (a, b) in self.off.items():
            nodes.append({"day": str(self.day.date()), "node_type": name, "nodes": int(b - a)})
        edges = []
        for k, e in enumerate(EDGE_TYPES):
            m = self.typ == k
            rec = {"day": str(self.day.date()), "edge_type": e, "edges": int(m.sum())}
            for b, name in enumerate(BLOCKS):
                rec[name] = int((m & (self.blk == b)).sum())
            rec["no block (not from a ticket)"] = int((m & (self.blk == -1)).sum())
            edges.append(rec)
        return pd.DataFrame(nodes), pd.DataFrame(edges)

    def pagerank(self, seeds: np.ndarray, alpha: float, max_iter: int = 100, tol: float = 1e-9) -> np.ndarray:
        """Personalised PageRank for several queries at once: seeds [n_nodes, Q] columns summing to 1; x = (1 - alpha) * P^T x + alpha * seeds."""
        x = seeds.copy()
        for _ in range(max_iter):
            nx_ = (1 - alpha) * (self.PT @ x) + alpha * seeds
            if np.abs(nx_ - x).max() < tol:
                x = nx_
                break
            x = nx_
        return x
