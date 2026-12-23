"""Metric detector: Half-Space Trees (Tan, Ting and Liu, 2011; EXTENDED_GRIDS) on the 135 inputs. PROJECT IMPLEMENTATION: written in this project in batch form (no outside code
or reference to compare with; the streaming package river needs a newer numpy than the locked 2.1.3, OQ-67). Its only check is the test that planted outliers rank above inliers.

`n_trees` random trees of depth `height`. Inputs are scaled to [0, 1] on the healthy rows; each tree gets a random work space (each input's range is the unit interval widened
around a random point s by 2 * max(s, 1 - s)), splits a randomly chosen input at the midpoint of the node's interval, and the reference sample of the healthy rows (`window` rows,
chosen with the seed) is counted into the nodes. A row falls to the first node at most `size_limit` x window rows deep or to a leaf; its normality is the sum over trees of
mass * 2^depth, and the SCORE is the negative of that (higher = more unusual). Streaming updates are not used: the reference is fixed after the fit, as everywhere else.
"""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews, ScaledInputs


class HalfSpaceTreesDetector(Detector):
    name = "half_space_trees"

    def fit(self, views: RowViews, seed: int):
        rng = np.random.RandomState(seed)
        self.prep = ScaledInputs().fit(views)
        z = self.prep.transform(views)
        self.lo, self.hi = z.min(axis=0), z.max(axis=0)
        u = self._unit(z)
        w = min(int(self.params["window"]), len(u))
        ref = u[np.sort(rng.choice(len(u), w, replace=False))]
        self.limit = max(1.0, float(self.params.get("size_limit", 0.1)) * w)
        self.h, self.t = int(self.params["height"]), int(self.params["n_trees"])
        n_nodes = 2 ** (self.h + 1) - 1
        d = u.shape[1]
        self.feat = np.zeros((self.t, n_nodes), dtype=np.int32)
        self.split = np.zeros((self.t, n_nodes))
        self.mass = np.zeros((self.t, n_nodes))
        for k in range(self.t):
            s = rng.rand(d)
            r = 2.0 * np.maximum(s, 1.0 - s)
            stack = [(0, s - r, s + r)]                 # depth-first: each node carries its own interval per input (memory = depth x inputs)
            while stack:
                node, lo, hi = stack.pop()
                if node >= 2 ** self.h - 1:
                    continue
                q = rng.randint(d)
                mid = 0.5 * (lo[q] + hi[q])
                self.feat[k, node], self.split[k, node] = q, mid
                hi_left, lo_right = hi.copy(), lo.copy()
                hi_left[q], lo_right[q] = mid, mid
                stack.append((2 * node + 1, lo, hi_left))
                stack.append((2 * node + 2, lo_right, hi))
            self._count(k, ref)
        return self

    def _unit(self, z):
        span = np.where(self.hi - self.lo > 1e-12, self.hi - self.lo, 1.0)
        return (z - self.lo) / span

    def _walk(self, k, u, stop_at_limit):
        """Node index each row ends in (the first node whose mass is within the size limit, or a leaf)."""
        node = np.zeros(len(u), dtype=np.int64)
        done = np.zeros(len(u), dtype=bool)
        final = node.copy()
        for depth in range(self.h + 1):
            if stop_at_limit:
                stop = (~done) & ((self.mass[k, node] <= self.limit) | (depth == self.h))
                final[stop] = node[stop]
                done |= stop
                if done.all():
                    break
            if depth < self.h:
                go_right = u[np.arange(len(u)), self.feat[k, node]] > self.split[k, node]
                node = np.where(done, node, 2 * node + 1 + go_right)
        return final, node

    def _count(self, k, ref):
        node = np.zeros(len(ref), dtype=np.int64)
        np.add.at(self.mass[k], node, 1)
        for depth in range(self.h):
            go_right = ref[np.arange(len(ref)), self.feat[k, node]] > self.split[k, node]
            node = 2 * node + 1 + go_right
            np.add.at(self.mass[k], node, 1)

    def score(self, views: RowViews) -> np.ndarray:
        u = self._unit(self.prep.transform(views))
        total = np.zeros(len(u))
        for k in range(self.t):
            final, _ = self._walk(k, u, True)
            depth = np.floor(np.log2(final + 1)).astype(int)
            total += self.mass[k, final] * (2.0 ** depth)
        return -total

    def resolved_params(self):
        return {**self.params, "size_limit_rows": float(self.limit), "nodes_per_tree": int(2 ** (self.h + 1) - 1)}
