"""GRU with the two losses (frame-weighted, class-balanced): the project's GRU network with the balanced-loss fit of compare_v1's TCN class; registered as classifier 'gru_seq2'."""

from __future__ import annotations

from ew.algos import register
from ew.algos.classifier.seq_nets import _torch
from ew.algos.classifier.seq_nets2 import _Base2


@register("classifier", "gru_seq2")
class GRUSeq2(_Base2):
    arch = "GRU"

    def _net(self, n_in: int, n_out: int):
        torch = _torch()
        h, p, nl = int(self.params["hidden"]), float(self.params["dropout"]), int(self.params["layers"])

        class Net(torch.nn.Module):
            def __init__(s):
                super().__init__()
                s.gru = torch.nn.GRU(n_in, h, num_layers=nl, batch_first=True)
                s.drop = torch.nn.Dropout(p)
                s.out = torch.nn.Linear(h, n_out)

            def forward(s, x):
                _, hn = s.gru(x)
                return s.out(s.drop(hn[-1]))
        return Net()
