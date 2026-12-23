"""Sequence networks of compare_v1: the temporal CNN of step 19d (3 dilated 1-D convolutions, kernel 3, dilations 1/2/4, global max pool) with `channels` = the hidden size, a dropout layer on the pooled vector, and a choice
of loss: 'frame' = the weighted binary cross-entropy of step 19d (frame weights), 'balanced' = each issue's positives weighted to equal its negatives (pos_weight = negatives / positives of the issue in the fit rows,
rows unweighted). Multi-output, as the originals (the base interface of one issue per model is widened)."""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np

from ew.algos import register
from ew.algos.classifier.seq_nets import _Base, _torch


class _Base2(_Base):
    def _balanced_fit(self, X, y, epochs, X_val, y_val, w_val):
        torch = _torch()
        torch.set_num_threads(int(self.params.get("threads", 1)))
        torch.manual_seed(self.seed)
        rng = np.random.RandomState(self.seed)
        Xt = torch.from_numpy(np.ascontiguousarray(X))
        Yt = torch.from_numpy(np.asarray(y, dtype=np.float32))
        pos = np.maximum(y.sum(0), 1.0)
        posw = torch.from_numpy(((len(y) - y.sum(0)) / pos).astype(np.float32))
        self.net = self._net(X.shape[2], Yt.shape[1])
        opt = torch.optim.Adam(self.net.parameters(), lr=float(self.params["lr"]))
        bs, max_ep, patience = int(self.params["batch_size"]), int(epochs) if epochs else int(self.params["max_epochs"]), int(self.params["patience"])
        best, self.best_epoch, bad, self.history, best_state = -1.0, 0, 0, [], None
        for ep in range(1, max_ep + 1):
            self.net.train()
            perm = rng.permutation(len(X))
            tot = 0.0
            for a in range(0, len(perm), bs):
                b = perm[a:a + bs]
                loss = torch.nn.functional.binary_cross_entropy_with_logits(self.net(Xt[b].float()), Yt[b], pos_weight=posw)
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
                    best_state = {k: t.detach().clone() for k, t in self.net.state_dict().items()}
                else:
                    bad += 1
            self.history.append(rec)
            if X_val is not None and epochs is None and bad >= patience:
                break
        if best_state is not None:
            self.net.load_state_dict(best_state)
        elif epochs is None:
            self.best_epoch = max_ep
        self.model = self.net
        return self

    def fit(self, X, y, weights=None, X_val=None, y_val=None, w_val=None, epochs=None, log=None):
        if self.params.get("loss") == "balanced":
            return self._balanced_fit(X, np.asarray(y, dtype=np.float32), epochs, X_val, y_val, w_val)
        return super().fit(X, y, weights, X_val, y_val, w_val, epochs, log)


@register("classifier", "tcn_seq2")
class TCNSeq2(_Base2):
    arch = "TCN"

    def _net(self, n_in: int, n_out: int):
        torch = _torch()
        ch, k = int(self.params["hidden"]), int(self.params["kernel"])
        dil = list(self.params["dilations"])
        p = float(self.params["dropout"])

        class Net(torch.nn.Module):
            def __init__(s):
                super().__init__()
                layers, c = [], n_in
                for d in dil:
                    layers += [torch.nn.Conv1d(c, ch, k, dilation=int(d), padding=int(d) * (k - 1) // 2), torch.nn.ReLU()]
                    c = ch
                s.conv = torch.nn.Sequential(*layers)
                s.drop = torch.nn.Dropout(p)
                s.out = torch.nn.Linear(ch, n_out)

            def forward(s, x):
                z = s.conv(x.transpose(1, 2))
                return s.out(s.drop(z.max(dim=2).values))
        return Net()

    def resolved_params(self) -> Dict[str, Any]:
        return {**super().resolved_params(), "channels": int(self.params["hidden"])}
