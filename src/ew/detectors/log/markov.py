"""Log detector: Markov chain over the template sequence (PLAN 5.3). Order 1 or 2, add-s smoothing with s in {0.5, 1.0}.

P(next | previous one or two templates) from counts on the healthy PCs' sequences; unseen templates share one UNSEEN code. The surprise of
an event is -log P(event | its predecessors); a row's score is the mean surprise over the events of its 7-day window (0 when the window
has no event, NaN when the PC has no text). Drain3 similarity and depth select the template file. Ported from
_archive/research/rq1_log_anomaly/log_anomaly.py (Markov), extended to order 2.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List, Tuple

import numpy as np

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.seq import SeqData, fit_sequences, window_scores


class MarkovModel:
    """Counts of next-template given the previous `order` templates; row key = tuple of previous codes (start padded with k)."""

    def __init__(self, order: int, smoothing: float, k: int):
        self.order, self.s, self.k = order, float(smoothing), k      # k = number of known templates; code k is UNSEEN
        self.counts: Dict[Tuple[int, ...], Counter] = defaultdict(Counter)
        self.totals: Counter = Counter()

    def fit(self, seqs: List[np.ndarray]) -> "MarkovModel":
        for s in seqs:
            prev = (self.k,) * self.order
            for t in s:
                self.counts[prev][int(t)] += 1
                self.totals[prev] += 1
                prev = prev[1:] + (int(t),)
        return self

    def surprise(self, seq: np.ndarray) -> np.ndarray:
        out = np.empty(len(seq))
        prev = (self.k,) * self.order
        outcomes = self.k + 1
        for i, t in enumerate(seq):
            c = self.counts.get(prev)
            n = self.totals.get(prev, 0)
            p = ((c[int(t)] if c else 0) + self.s) / (n + self.s * outcomes)
            out[i] = -np.log(p)
            prev = prev[1:] + (int(t),)
        return out


def encode(seq_codes: np.ndarray, vocab: Dict[int, int], k: int) -> np.ndarray:
    return np.array([vocab.get(int(c), k) for c in seq_codes], dtype=np.int64)


class MarkovDetector(Detector):
    name = "markov"

    def __init__(self, params, seq: SeqData = None):
        super().__init__(params)
        self.seq = seq

    def fit(self, views: RowViews, seed: int):
        seqs = fit_sequences(self.seq, views.table)
        codes = sorted({int(c) for s in seqs for c in s})
        self.vocab = {c: i for i, c in enumerate(codes)}
        self.k = len(codes)
        enc = [encode(s, self.vocab, self.k) for s in seqs]
        self.model = MarkovModel(int(self.params["order"]), float(self.params["smoothing"]), self.k).fit(enc)
        self.train_events = int(sum(len(s) for s in seqs))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        window = int(views.cfg["count_window_days"])
        return window_scores(self.seq, views.table, lambda t: self.model.surprise(encode(t, self.vocab, self.k)), window)[:, 0]

    def resolved_params(self):
        return {**self.params, "templates_in_vocabulary": self.k, "training_events": self.train_events}
