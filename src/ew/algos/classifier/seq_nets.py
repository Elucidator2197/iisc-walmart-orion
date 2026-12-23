"""Sequence classifiers on [rows, days, channels] tensors (seq_v1): a GRU and a temporal CNN, one network with one output per issue (8), weighted binary cross-entropy with the frame weights, PyTorch on CPU.

These two Classifier plug-ins are multi-output: `fit(X, Y, weights)` takes Y [rows, 8] and `predict_proba(X)` returns [rows, 8] (the base interface of one issue per model is widened on purpose). Training: Adam,
learning rate 1e-3, batch 256, at most `max_epochs` epochs; with a validation set (X_val, Y_val, w_val) the weighted mean ROC-AUC over the issues is computed after each epoch and training stops when it has not
improved for `patience` epochs (the best epoch is kept in `best_epoch`); with `epochs` given, the network is trained for exactly that many epochs. The weights are divided by their mean over the training rows.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

import numpy as np

from ew.algos import register
from ew.algos.base import Classifier


def _torch():
    import torch
    return torch


class _Base(Classifier):
    arch = ""

    def _net(self, n_in: int, n_out: int):
        raise NotImplementedError

    def _auc(self, Pr: np.ndarray, Y: np.ndarray, w: np.ndarray) -> float:
        from sklearn.metrics import roc_auc_score
        a = []
        for i in range(Y.shape[1]):
            if 0 < Y[:, i].sum() < len(Y):
                a.append(roc_auc_score(Y[:, i], Pr[:, i], sample_weight=w))
        return float(np.mean(a)) if a else 0.5

    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None, X_val: Optional[np.ndarray] = None, y_val: Optional[np.ndarray] = None,
            w_val: Optional[np.ndarray] = None, epochs: Optional[int] = None, log=None) -> "_Base":
        torch = _torch()
        torch.set_num_threads(int(self.params.get("threads", 6)))
        torch.manual_seed(self.seed)
        rng = np.random.RandomState(self.seed)
        Xt = torch.from_numpy(np.ascontiguousarray(X))
        Yt = torch.from_numpy(np.asarray(y, dtype=np.float32))
        w = np.ones(len(X), dtype=np.float32) if weights is None else np.asarray(weights, dtype=np.float32)
        Wt = torch.from_numpy(w / max(float(w.mean()), 1e-12))
        self.net = self._net(X.shape[2], Yt.shape[1])
        opt = torch.optim.Adam(self.net.parameters(), lr=float(self.params["lr"]))
        bs = int(self.params["batch_size"])
        max_ep = int(epochs) if epochs else int(self.params["max_epochs"])
        patience = int(self.params["patience"])
        best, self.best_epoch, bad, self.history, best_state = -1.0, 0, 0, [], None
        for ep in range(1, max_ep + 1):
            self.net.train()
            perm = rng.permutation(len(X))
            tot = 0.0
            for a in range(0, len(perm), bs):
                b = perm[a:a + bs]
                xb = Xt[b].float()
                logit = self.net(xb)
                loss = (torch.nn.functional.binary_cross_entropy_with_logits(logit, Yt[b], reduction="none").mean(1) * Wt[b]).sum() / len(b)
                opt.zero_grad()
                loss.backward()
                opt.step()
                tot += float(loss) * len(b)
            rec = {"epoch": ep, "train_loss": tot / len(perm)}
            if X_val is not None and epochs is None:
                v = self.predict_proba(X_val)
                rec["inner_auc"] = self._auc(v, np.asarray(y_val), np.asarray(w_val))
                if rec["inner_auc"] > best:
                    best, self.best_epoch, bad = rec["inner_auc"], ep, 0
                    best_state = {k: v_.detach().clone() for k, v_ in self.net.state_dict().items()}
                else:
                    bad += 1
            self.history.append(rec)
            if log:
                log(f"    {self.arch} seed {self.seed} epoch {ep}: {rec}")
            if X_val is not None and epochs is None and bad >= patience:
                break
        if best_state is not None:
            self.net.load_state_dict(best_state)
        elif epochs is None:
            self.best_epoch = max_ep
        self.model = self.net
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        torch = _torch()
        self.net.eval()
        out = []
        with torch.no_grad():
            for a in range(0, len(X), 2048):
                xb = torch.from_numpy(np.ascontiguousarray(X[a:a + 2048])).float()
                out.append(torch.sigmoid(self.net(xb)).numpy())
        return np.concatenate(out, axis=0)

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "seed": self.seed, "architecture": self.arch, "loss": "binary cross-entropy with logits, weighted by the frame weights (divided by their mean), mean over the 8 outputs", "optimizer": "Adam"}

    def library_versions(self) -> Dict[str, str]:
        import torch
        return {"torch": torch.__version__, "numpy": np.__version__}


@register("classifier", "gru_seq")
class GRUSeq(_Base):
    arch = "GRU"

    def _net(self, n_in: int, n_out: int):
        torch = _torch()
        h, p = int(self.params["hidden"]), float(self.params["dropout"])

        class Net(torch.nn.Module):
            def __init__(s):
                super().__init__()
                s.gru = torch.nn.GRU(n_in, h, num_layers=int(self.params["layers"]), batch_first=True)
                s.drop = torch.nn.Dropout(p)
                s.out = torch.nn.Linear(h, n_out)

            def forward(s, x):
                _, hn = s.gru(x)
                return s.out(s.drop(hn[-1]))
        return Net()


@register("classifier", "tcn_seq")
class TCNSeq(_Base):
    arch = "TCN"

    def _net(self, n_in: int, n_out: int):
        torch = _torch()
        ch, k = int(self.params["channels"]), int(self.params["kernel"])
        dil = list(self.params["dilations"])

        class Net(torch.nn.Module):
            def __init__(s):
                super().__init__()
                layers, c = [], n_in
                for d in dil:
                    layers += [torch.nn.Conv1d(c, ch, k, dilation=int(d), padding=int(d) * (k - 1) // 2), torch.nn.ReLU()]
                    c = ch
                s.conv = torch.nn.Sequential(*layers)
                s.out = torch.nn.Linear(ch, n_out)

            def forward(s, x):
                z = s.conv(x.transpose(1, 2))
                return s.out(z.max(dim=2).values)
        return Net()
