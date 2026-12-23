"""Metric detector: autoencoder (MLP) on the scaled 135 inputs (PLAN 5.1, Tier 2). Score = reconstruction error.

135 -> hidden -> bottleneck -> hidden -> 135 with ReLU (EXTENDED_GRIDS: `depth` hidden layers on each side, default 1, and `dropout` after each hidden layer, default 0), trained on the healthy rows for 20 or 50 epochs with
Adam on the mean squared error. The optimiser settings are not in the plan (learning rate, batch size): they are in the contest YAML
(detectors.autoencoder) and listed in OPEN_QUESTIONS. Torch runs on one thread (AG5 decision 6); the thread count, device and seconds
are part of the resolved parameters.
"""

from __future__ import annotations

import time

import numpy as np

from ew.detectors.base import Detector, RowViews, ScaledInputs


class AutoencoderDetector(Detector):
    name = "autoencoder"

    def fit(self, views: RowViews, seed: int):
        import torch
        from torch import nn
        torch.set_num_threads(int(views.cfg["autoencoder"]["threads"]))
        torch.manual_seed(seed)
        t0 = time.time()
        self.prep = ScaledInputs().fit(views)
        z = self.prep.transform(views).astype(np.float32)
        d, h, b = z.shape[1], int(self.params["hidden"]), int(self.params["bottleneck"])
        depth, drop = int(self.params.get("depth", 1)), float(self.params.get("dropout", 0.0))
        layers = [nn.Linear(d, h), nn.ReLU()] + ([nn.Dropout(drop)] if drop else [])
        for _ in range(depth - 1):
            layers += [nn.Linear(h, h), nn.ReLU()] + ([nn.Dropout(drop)] if drop else [])
        layers += [nn.Linear(h, b), nn.ReLU(), nn.Linear(b, h), nn.ReLU()] + ([nn.Dropout(drop)] if drop else [])
        for _ in range(depth - 1):
            layers += [nn.Linear(h, h), nn.ReLU()] + ([nn.Dropout(drop)] if drop else [])
        self.net = nn.Sequential(*layers, nn.Linear(h, d))              # depth 1, dropout 0: the first plan's network (135 -> h -> b -> h -> 135)
        ac = views.cfg["autoencoder"]
        opt = torch.optim.Adam(self.net.parameters(), lr=float(ac["learning_rate"]))
        x = torch.from_numpy(z)
        g = torch.Generator().manual_seed(seed)
        for _ in range(int(self.params["epochs"])):
            perm = torch.randperm(len(x), generator=g)
            for i in range(0, len(x), int(ac["batch_size"])):
                idx = perm[i:i + int(ac["batch_size"])]
                opt.zero_grad()
                loss = ((self.net(x[idx]) - x[idx]) ** 2).mean()
                loss.backward()
                opt.step()
        self.fit_seconds, self.threads, self.torch = time.time() - t0, torch.get_num_threads(), torch
        return self

    def score(self, views: RowViews) -> np.ndarray:
        self.net.eval()
        z = self.torch.from_numpy(self.prep.transform(views).astype(np.float32))
        with self.torch.no_grad():
            out = self.net(z)
        return ((out - z) ** 2).sum(dim=1).numpy().astype(float)

    def resolved_params(self):
        return {**self.params, "torch_num_threads": int(self.threads), "device": "cpu", "fit_seconds": round(float(self.fit_seconds), 3),
                "torch_parameters": int(sum(p.numel() for p in self.net.parameters()))}
