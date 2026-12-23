"""What the sequence networks react to (seq_v1, part 5): integrated gradients of the score of each issue, averaged over the validation rows that had a ticket of that issue in the following week AND had the issue among
the network's top 3 (the rows the network 'caught'; when fewer than 30 such rows exist, all rows with a ticket of the issue), up to 300 rows per issue, over the three seeds' final networks.

Baseline = the training mean of every channel (0 in the scaled space; 'day present' channels at 0). 16 steps. The attribution of a (day, channel) is summed over five windows before the Saturday (days 1-3, 4-7, 8-14,
15-28, 29-43) and the top (window, channel) pairs are listed with the share of the issue's total absolute attribution, the mean level of that channel in the window for the caught rows against all validation rows
(in standard deviations of the training weeks) ('day present' channels are 0/1). Counts and shares only.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew import algos
from ew.seq_v1 import channels as CH
from ew.seq_v1 import settings as S
from ew.seq_v1 import train as TR

WINDOWS = [("days 1-3 before the Saturday", 40, 43), ("days 4-7 before", 36, 40), ("days 8-14 before", 29, 36), ("days 15-28 before", 15, 29), ("days 29-43 before", 0, 15)]
MAX_ROWS, STEPS, TOP, MIN_CAUGHT = 300, 16, 6, 30


def load_net(arch: str, seed: int, n_in: int):
    import torch
    m = TR.make(arch, seed)
    net = m._net(n_in, S.K)
    net.load_state_dict(torch.load(TR.sdir() / f"{arch}_seed{seed}.pt", map_location="cpu"))
    net.eval()
    return net


def integrated_gradients(net, x, issue: int):
    """x [rows, days, channels] float tensor; baseline zeros; returns attribution of the logit of `issue`, same shape."""
    import torch
    tot = torch.zeros_like(x)
    for k in range(1, STEPS + 1):
        z = (x * (k / STEPS)).clone().requires_grad_(True)
        out = net(z)[:, issue].sum()
        g, = torch.autograd.grad(out, z)
        tot += g
    return (x * tot / STEPS).detach()


def run(archs=("GRU", "TCN"), log=S.log) -> Dict[str, pd.DataFrame]:
    import torch
    t0 = time.time()
    torch.set_num_threads(4)
    D = TR.Data(light=False)
    names, plain, groups = CH.names(), CH.plain_names(), CH.groups()
    n_in = D.Xs.shape[2]
    plain = plain + [""] * (n_in - len(plain))
    va = D.va
    X_all = D.Xs[va]
    z_all = np.asarray(X_all, dtype=np.float32)
    rows = D.rows.iloc[va].reset_index(drop=True)
    top_rows, win_rows = [], []
    rng = np.random.RandomState(0)
    for arch in archs:
        score = np.load(TR.sdir() / f"{arch}_val.npy")
        rank = (-score).argsort(1).argsort(1)
        nets = [load_net(arch, s, n_in) for s in S.SEEDS]
        for i, issue in enumerate(S.ISSUES):
            m = (rows[f"t{i}"].to_numpy() > 0) & (rank[:, i] < 3)
            idx = np.flatnonzero(m)
            n_caught = len(idx)
            basis = "caught (issue in the top 3)"
            if n_caught < MIN_CAUGHT:                                                                    # too few caught rows (the network hardly ranks this issue in the top 3): all rows with a ticket of the issue
                idx = np.flatnonzero(rows[f"t{i}"].to_numpy() > 0)
                basis = f"all rows with a ticket of the issue (only {n_caught} caught)"
                n_caught = len(idx)
            if n_caught > MAX_ROWS:
                idx = np.sort(rng.choice(idx, MAX_ROWS, replace=False))
            if not len(idx):
                continue
            x = torch.from_numpy(z_all[idx])
            att = np.mean([integrated_gradients(net, x, i).numpy() for net in nets], axis=0)            # [rows, days, channels]
            A = att.mean(0)                                                                              # mean over caught rows
            tot_abs = float(np.abs(A).sum())
            for wname, a, b in WINDOWS:
                win_rows.append({"arch": arch, "issue": issue, "window": wname, "signed_share": float(A[a:b].sum() / tot_abs), "abs_share": float(np.abs(A[a:b]).sum() / tot_abs), "rows_used": len(idx), "rows_caught": n_caught, "basis": basis})
            cand = []
            for wname, a, b in WINDOWS:
                s = A[a:b].sum(0)
                lvl_c = z_all[idx][:, a:b, :].mean((0, 1))
                lvl_a = z_all[:, a:b, :].mean((0, 1))
                for c in np.argsort(-np.abs(s))[:TOP]:
                    cand.append({"arch": arch, "issue": issue, "window": wname, "channel": names[c], "plain": plain[c], "group": groups[c], "signed_share": float(s[c] / tot_abs), "abs_share": float(abs(s[c]) / tot_abs),
                                 "level_caught": float(lvl_c[c]), "level_all": float(lvl_a[c]), "rows_used": len(idx), "rows_caught": n_caught, "basis": basis})
            cand.sort(key=lambda r: -r["abs_share"])
            top_rows += [{**r, "rank": k + 1} for k, r in enumerate(cand[:TOP])]
            log(f"attribution {arch} {issue}: {len(idx)} of {n_caught} caught rows; top: {cand[0]['window']}, {cand[0]['channel']} ({cand[0]['signed_share'] * 100:+.1f}% of the issue's attribution)")
    out = {"top": pd.DataFrame(top_rows), "windows": pd.DataFrame(win_rows)}
    od = S.report_dir()
    out["top"].to_csv(od / "patterns_top_channels.csv", index=False)
    out["windows"].to_csv(od / "patterns_windows.csv", index=False)
    log(f"attribution done in {time.time() - t0:.0f} s")
    return out
