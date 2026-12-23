"""A DayContext: everything the kg_v2 methods may read for one alert day and one target: the past tickets (resolved BEFORE the day) with their target label, issue flags, PC, hardware model, the typed graph
(for PageRank and node2vec) and the vector neighbour search (for the vote). `max_resolved` is what the KGRanker.fit date test reads."""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from ew.kg_v2 import settings as S


class DayContext:
    def __init__(self, inp, day: pd.Timestamp, graph=None, emb: Optional[np.ndarray] = None, search: Optional[Callable] = None, vi_row: Optional[np.ndarray] = None, n_table_rows: int = 0):
        self.inp, self.day, self.graph, self.emb = inp, pd.Timestamp(day), graph, emb
        self.classes = list(inp.classes)
        self.n_labels = len(self.classes)
        pos = {c: j for j, c in enumerate(self.classes)}
        past = inp.resolved < np.datetime64(self.day)
        self.pt = np.flatnonzero(past)
        pt = self.pt
        self.lab = np.array([pos.get(f, -1) if f is not None else -1 for f in inp.fix[pt]], dtype=np.int64)
        self.flags = inp.flags[pt]
        self.pc = np.array([inp.pc_ix[p] for p in inp.pc_of[pt]], dtype=np.int64)
        self.model = inp.model_of[self.pc]
        self.resolved = inp.resolved[pt]
        self.max_resolved = self.resolved.max() if len(pt) else None
        self.issue_counts = np.zeros((S.K, self.n_labels))
        for i in range(S.K):
            m = self.flags[:, i] & (self.lab >= 0)
            self.issue_counts[i] = np.bincount(self.lab[m], minlength=self.n_labels)
        self._mc: Dict[Tuple[int, int], Optional[np.ndarray]] = {}
        self._own: Dict[Tuple[int, int], int] = {}
        order = np.argsort(self.resolved, kind="stable")
        for r in order:                                                             # later (more recently resolved) tickets overwrite earlier ones
            if self.lab[r] < 0:
                continue
            for i in np.flatnonzero(self.flags[r]):
                self._own[(int(self.pc[r]), int(i))] = int(self.lab[r])
        self.search, self.vi_row = search, vi_row
        self.readout = "fix"                                                         # block of label nodes read by PageRank / node2vec: 'fix' or 'team'
        if n_table_rows:
            self.pos_in_pt = np.full(n_table_rows, -1, dtype=np.int64)
            self.pos_in_pt[inp.rows[pt]] = np.arange(len(pt))

    # ---------------------------------------------------------------------------------------------- queries of the baselines
    def model_counts(self, issue: int, model: int) -> Optional[np.ndarray]:
        key = (issue, model)
        if key not in self._mc:
            if model < 0:
                self._mc[key] = None
            else:
                m = self.flags[:, issue] & (self.lab >= 0) & (self.model == model)
                self._mc[key] = np.bincount(self.lab[m], minlength=self.n_labels).astype(float)
        return self._mc[key]

    def own_last(self, pc: int, issue: int) -> int:
        return self._own.get((pc, issue), -1)

    def neighbours(self, qvec: np.ndarray, issue: np.ndarray, depth: int, k: int) -> Tuple[np.ndarray, np.ndarray]:
        """The k nearest past tickets about the issue among the `depth` nearest past tickets (FAISS, resolved before the day): rows of self.pt (-1 none) and cosines."""
        from ew.kg import vectors as VC
        ids, sims = self.search(qvec, depth, before_day=VC.day_number(self.day))
        rows = np.full((len(qvec), k), -1, dtype=np.int64)
        cos = np.zeros((len(qvec), k), dtype=np.float32)
        for a in range(len(qvec)):
            tr = np.where(ids[a] >= 0, self.vi_row[np.where(ids[a] >= 0, ids[a], 0)], -1)
            p = np.where(tr >= 0, self.pos_in_pt[np.where(tr >= 0, tr, 0)], -1)
            good = (p >= 0)
            good[good] = self.flags[p[good], int(issue[a])]
            sel = np.flatnonzero(good)[:k]
            rows[a, :len(sel)] = p[sel]
            cos[a, :len(sel)] = sims[a][sel]
        return rows, cos

    def single(self, pc_key: str, issue: int) -> Dict[str, np.ndarray]:
        pc = self.inp.pc_ix[pc_key]
        return {"pc": np.array([pc]), "issue": np.array([issue]), "model": np.array([self.inp.model_of[pc]])}
