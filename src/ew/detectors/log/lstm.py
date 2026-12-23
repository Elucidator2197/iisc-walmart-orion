"""Log detector: LSTM next-template model, DeepLog style (PLAN 5.3; Du et al., 2017).

embedding -> LSTM -> softmax over the templates, trained to predict the next template from the `context` previous ones on windows sampled
from the healthy PCs' sequences. A row's score is, over the events of its 7-day window, either the mean surprise (-log P of the true
next template, `mean_surprise`) or the share of events whose true next template is outside the model's top 5 guesses
(`share_outside_top5`); 0 when the window has no event, NaN when the PC has no text.
Fixed values (contest YAML detectors.lstm): Adam, learning rate 3e-3, batch 1024, 300,000 sampled windows, history cap 5000, seed 42.
Torch runs on ONE thread and on the CPU (the device the old code used); the thread count, device and seconds are saved in the
resolved parameters (AG5 decision 6). Ported from _archive/research/rq1_log_anomaly/log_lstm_grid.py (LSTMNext).
"""

from __future__ import annotations

import time
from typing import Dict, List

import numpy as np

from ew.contest.candidate import Skip
from ew.detectors.base import Detector, RowViews
from ew.detectors.log.markov import encode
from ew.detectors.log.seq import SeqData, fit_sequences, window_scores


class LSTMNext:
    def __init__(self, vocab_size: int, emb: int, hidden: int, ctx: int, epochs: int, fixed: Dict, seed: int):
        import torch
        torch.set_num_threads(int(fixed["threads"]))
        torch.manual_seed(seed)
        self.torch, self.v, self.ctx, self.epochs, self.fixed, self.seed = torch, vocab_size, ctx, epochs, fixed, seed
        nn = torch.nn
        v = vocab_size

        class Net(nn.Module):
            def __init__(s):
                super().__init__()
                s.e, s.l, s.o = nn.Embedding(v + 1, emb), nn.LSTM(emb, hidden, batch_first=True), nn.Linear(hidden, v)

            def forward(s, x):
                h, _ = s.l(s.e(x))
                return s.o(h[:, -1])
        self.net = Net()

    def _windows(self, s: np.ndarray, idx: np.ndarray):
        pad = np.r_[np.full(self.ctx, self.v), s]
        return pad[idx[:, None] + np.arange(self.ctx)[None, :]], s[idx]

    def fit(self, seqs: List[np.ndarray]) -> "LSTMNext":
        torch, fx = self.torch, self.fixed
        rng = np.random.default_rng(self.seed)
        lens = np.array([len(s) for s in seqs])
        if not len(lens) or lens.sum() == 0:
            raise Skip("no PC of the training rows has template events (the LSTM needs sequences)")
        owner = rng.choice(len(seqs), int(fx["windows"]), p=lens / lens.sum())
        xs, ys = [], []
        for j in np.unique(owner):
            pos = rng.integers(0, lens[j], int((owner == j).sum()))
            x, y = self._windows(seqs[j], pos)
            xs.append(x); ys.append(y)
        x, y = torch.tensor(np.vstack(xs)), torch.tensor(np.concatenate(ys))
        opt = torch.optim.Adam(self.net.parameters(), lr=float(fx["learning_rate"]))
        loss_f = torch.nn.CrossEntropyLoss()
        g = torch.Generator().manual_seed(self.seed)
        for _ in range(self.epochs):
            perm = torch.randperm(len(y), generator=g)
            for b in range(0, len(y), int(fx["batch_size"])):
                i = perm[b:b + int(fx["batch_size"])]
                opt.zero_grad()
                loss_f(self.net(x[i]), y[i]).backward()
                opt.step()
        return self

    def surprise(self, s: np.ndarray) -> np.ndarray:
        """[events, 2]: -log P(true next) and 1 if the true next template is outside the top guesses."""
        torch, top = self.torch, int(self.fixed["top_guesses"])
        idx = np.arange(len(s))
        out = np.empty((len(s), 2))
        with torch.no_grad():
            for b in range(0, len(idx), 8192):
                x, y = self._windows(s, idx[b:b + 8192])
                lp = torch.log_softmax(self.net(torch.tensor(x)), 1).numpy()
                t = lp[np.arange(len(y)), y]
                out[b:b + 8192, 0] = -t
                out[b:b + 8192, 1] = ((lp > t[:, None]).sum(1) >= top).astype(float)
        return out


class LSTMDetector(Detector):
    name = "lstm"

    def __init__(self, params, seq: SeqData = None):
        super().__init__(params)
        self.seq = seq

    def fit(self, views: RowViews, seed: int):
        fx = views.cfg["lstm"]
        t0 = time.time()
        seqs = fit_sequences(self.seq, views.table)
        codes = sorted({int(c) for s in seqs for c in s})
        self.vocab = {c: i for i, c in enumerate(codes)}
        self.k = len(codes)
        enc = [encode(s, self.vocab, self.k) for s in seqs]
        self.net = LSTMNext(self.k + 1, int(self.params["embedding"]), int(self.params["hidden"]), int(self.params["context"]),
                            int(self.params["epochs"]), fx, int(fx["seed"])).fit(enc)
        self.fit_seconds, self.train_events = time.time() - t0, int(sum(len(s) for s in seqs))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        window = int(views.cfg["count_window_days"])
        both = window_scores(self.seq, views.table, lambda t: self.net.surprise(encode(t, self.vocab, self.k)), window, n_outputs=2)
        return both[:, 0] if self.params["score"] == "mean_surprise" else both[:, 1]

    def resolved_params(self):
        fx = {f"fixed_{k}": v for k, v in self.net.fixed.items()}
        return {**self.params, **fx, "torch_num_threads": int(self.net.torch.get_num_threads()), "device": "cpu",
                "fit_seconds": round(float(self.fit_seconds), 3), "training_events": self.train_events, "templates_in_vocabulary": self.k}
